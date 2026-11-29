"""
Day 27 - A new tool  |  FIRE panel, v2: front interpolation
Spread direction and speed of the Palisades fire (January 2025) from NASA FIRMS VIIRS
detections, for the QGIS 4.4 raster vector field renderer (symbol type: traces).

Why v2: detections from one satellite overpass all share (almost) the same time, so a
TIN of detection times is a terraced surface: flat inside each terrace -> random vectors.
v2 builds the burned area after every overpass (the "fronts") and interpolates the
arrival time between successive fronts:
    t = t_prev + (t_next - t_prev) * a / (a + b)
    a = distance to the previous front's burned area, b = distance to the next front
Vectors then point perpendicular to the fronts, and speed = front distance / time step.

Run in the QGIS Python console. Re-uses the CSVs downloaded by v1 (CSV_DIR).
Outputs in OUT_DIR (UTM 11N): fire_uv.tif, fire_magdir.tif, arrival_hours.tif,
fronts.gpkg (burned area polygon after each overpass, with time), detections.gpkg
"""
import os, csv, glob, math, datetime as dt, urllib.request
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions()

OUT_DIR  = "E:/30DayMapChallenge2026/Day27/fire"
CSV_DIR  = os.path.join(OUT_DIR, "firms_csv")
MAP_KEY  = ""                                       # only needed if CSV_DIR is empty
SOURCES  = ["VIIRS_SNPP_SP", "VIIRS_NOAA20_SP", "VIIRS_NOAA21_SP"]
BBOX     = (-118.75, 34.00, -118.45, 34.15)         # W, S, E, N
START    = dt.date(2025, 1, 7)
DAYS     = 15
IGNITION = dt.datetime(2025, 1, 7, 18, 30)          # UTC = 10:30 PST
IGN_XY   = (-118.54453, 34.07022)                   # CAL FIRE incident location (lon, lat)
CELL     = 100      # m
PASS_GAP = 3.0      # h; detections closer in time than this belong to the same overpass group
FOOT     = 100      # m; radius drawn around each detection (VIIRS pixel ~375 m)
CLOSE    = 300      # m; morphological closing to fill gaps between detections
PERIMETER = "E:/30DayMapChallenge2026/Day27/fire/palisades_perimeter.gpkg"   # official final perimeter; "" = no clip
SMOOTH   = 150      # m; light smoothing of the final arrival-time surface
INTERP   = "outward"  # "outward": t grows with distance from the previous front (vectors point away from it)
                      # "between": t from distance to previous AND next front (v2 first version;
                      #            in long, narrow burns the vectors then point at the nearest edge)
MAX_SPEED_PCT = 95
SUFFIX   = "_v3"    # appended to output names, so files still open in QGIS are not overwritten (Windows locks them)
UTC_OFF  = -8       # PST, only for printing local times

# ---------------------------------------------------------------- detections
os.makedirs(CSV_DIR, exist_ok=True)
if MAP_KEY and not glob.glob(os.path.join(CSV_DIR, "*.csv")):
    w, s, e, n = BBOX
    for src in SOURCES:
        d = START
        while d < START + dt.timedelta(days=DAYS):
            rng = min(5, (START + dt.timedelta(days=DAYS) - d).days)
            url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{MAP_KEY}/{src}/{w},{s},{e},{n}/{rng}/{d}"
            txt = urllib.request.urlopen(url, timeout=120).read().decode()
            if txt.startswith("latitude"):
                open(os.path.join(CSV_DIR, f"{src}_{d}.csv"), "w").write(txt)
            d += dt.timedelta(days=rng)

rows = {}
for fn in glob.glob(os.path.join(CSV_DIR, "*.csv")):
    for r in csv.DictReader(open(fn, newline="")):
        try:
            lat, lon = float(r["latitude"]), float(r["longitude"])
        except (KeyError, ValueError):
            continue
        if not (BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]):
            continue
        if str(r.get("confidence", "n")).strip().lower() in ("l", "low"):
            continue
        hhmm = str(r["acq_time"]).replace(":", "").zfill(4)
        t = dt.datetime.fromisoformat(r["acq_date"]) + dt.timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[2:]))
        h = (t - IGNITION).total_seconds() / 3600
        if 0 <= h <= DAYS * 24:
            rows[(round(lon, 4), round(lat, 4), round(h, 2))] = (lon, lat, h, r.get("frp", ""))
rows = list(rows.values())
n_csv = len(glob.glob(os.path.join(CSV_DIR, "*.csv")))
if not rows:
    raise SystemExit(f"No detections read: {n_csv} CSV files in {CSV_DIR}. "
                     "Check OUT_DIR/CSV_DIR, or set MAP_KEY to download them again.")
print(f"Read {n_csv} CSV files from {CSV_DIR}")
lon, lat, hrs = (np.array([r[i] for r in rows], float) for i in range(3))
print(f"{len(rows)} detections")

wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326)
utm = osr.SpatialReference(); utm.ImportFromEPSG(32611)
for s_ in (wgs, utm): s_.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
to_utm = osr.CoordinateTransformation(wgs, utm)
xy = np.array(to_utm.TransformPoints(np.c_[lon, lat].tolist()))[:, :2]
bb = np.array(to_utm.TransformPoints([(BBOX[0], BBOX[1]), (BBOX[2], BBOX[1]), (BBOX[0], BBOX[3]), (BBOX[2], BBOX[3])]))
x0, x1 = math.floor(bb[:, 0].min() / CELL) * CELL, math.ceil(bb[:, 0].max() / CELL) * CELL
y0, y1 = math.floor(bb[:, 1].min() / CELL) * CELL, math.ceil(bb[:, 1].max() / CELL) * CELL
W, H = int((x1 - x0) / CELL), int((y1 - y0) / CELL)
gt = (x0, CELL, 0, y1, 0, -CELL)
ci = np.clip(((xy[:, 0] - x0) // CELL).astype(int), 0, W - 1)
cj = np.clip(((y1 - xy[:, 1]) // CELL).astype(int), 0, H - 1)

# ---------------------------------------------------------------- overpass groups
order = np.argsort(hrs)
grp = np.zeros(len(hrs), int)
g = 0
for a, b in zip(order[:-1], order[1:]):
    if hrs[b] - hrs[a] > PASS_GAP: g += 1
    grp[b] = g
grp[order[0]] = 0
G = grp.max() + 1
gtime = np.array([np.median(hrs[grp == k]) for k in range(G)])

# ---------------------------------------------------------------- grid helpers
def shift_or(m):
    b = m.copy(); b[1:] |= m[:-1]; b[:-1] |= m[1:]; b[:, 1:] |= m[:, :-1]; b[:, :-1] |= m[:, 1:]; return b
def disk(m, r_cells):
    """dilate with a (roughly) round structuring element"""
    out = m.copy()
    for k in range(r_cells):
        out = shift_or(out)
        if k % 2 == 1:                       # alternate with 8-neighbourhood -> octagon ~ disk
            b = out.copy(); b[1:, 1:] |= out[:-1, :-1]; b[:-1, :-1] |= out[1:, 1:]
            b[1:, :-1] |= out[:-1, 1:]; b[:-1, 1:] |= out[1:, :-1]; out = b
    return out
def erode(m, r_cells):
    return ~disk(~m, r_cells)
def dist_to(mask):
    """distance (m) from every cell to the nearest True cell (GDAL proximity)"""
    drv = gdal.GetDriverByName("MEM")
    src = drv.Create("", W, H, 1, gdal.GDT_Byte); src.SetGeoTransform(gt)
    src.GetRasterBand(1).WriteArray(mask.astype(np.uint8))
    dst = drv.Create("", W, H, 1, gdal.GDT_Float32); dst.SetGeoTransform(gt)
    gdal.ComputeProximity(src.GetRasterBand(1), dst.GetRasterBand(1), ["VALUES=1", "DISTUNITS=GEO"])
    return dst.GetRasterBand(1).ReadAsArray().astype(float)

# ---------------------------------------------------------------- burned area after each overpass
ig = to_utm.TransformPoint(*IGN_XY)
ign = np.zeros((H, W), bool)
ign[int((y1 - ig[1]) // CELL), int((ig[0] - x0) // CELL)] = True
clip = np.ones((H, W), bool)
if PERIMETER and os.path.exists(PERIMETER):
    pds = ogr.Open(PERIMETER); pl = pds.GetLayer(0)
    cds = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Byte)
    cds.SetGeoTransform(gt); cds.SetProjection(utm.ExportToWkt())
    gdal.RasterizeLayer(cds, [1], pl, burn_values=[1])           # reprojects the layer on the fly
    clip = cds.GetRasterBand(1).ReadAsArray() > 0
    print(f"Clipping fronts to the perimeter: {clip.sum() * CELL * CELL / 1e6:.1f} km2")
else:
    print("No perimeter clip (set PERIMETER to the official final perimeter)")
fronts = [ign]
times = [0.0]
burn = ign.copy()
rf, rc = int(round(FOOT / CELL)), int(round(CLOSE / CELL))
print(" pass   hours  local time         detections  burned km2")
for k in range(G):
    m = np.zeros((H, W), bool); sel = grp <= k; m[cj[sel], ci[sel]] = True
    m = erode(disk(disk(m, rf), rc), rc)                      # footprint + closing
    burn = burn | (m & clip)                                  # burned area only grows, inside the perimeter
    fronts.append(burn.copy()); times.append(gtime[k])
    loc = IGNITION + dt.timedelta(hours=gtime[k] + UTC_OFF)
    print(f"  {k + 1:3d}  {gtime[k]:6.1f}  {loc:%a %d %b %H:%M}   {int((grp == k).sum()):6d}     {burn.sum() * CELL * CELL / 1e6:7.1f}")

# ---------------------------------------------------------------- interpolate between fronts
T = np.full((H, W), np.nan)
T[ign] = 0.0
for i in range(1, len(fronts)):
    ring = fronts[i] & ~fronts[i - 1]
    if not ring.any(): continue
    a = dist_to(fronts[i - 1])          # distance to the area burned before
    if INTERP == "between":
        b = dist_to(~fronts[i])         # distance to the unburned land beyond this front
        f = a / np.maximum(a + b, 1e-6)
    else:                               # "outward": constant front speed per interval, away from the previous front
        f = a / max(a[ring].max(), 1e-6)
    T[ring] = times[i - 1] + (times[i] - times[i - 1]) * f[ring]
mask = np.isfinite(T)

def box(a, r):
    k = 2 * r + 1
    p = np.pad(a, r, mode="edge"); c = p.cumsum(0); c = np.vstack([np.zeros((1, c.shape[1])), c])
    a = (c[k:] - c[:-k]) / k
    c = a.cumsum(1); c = np.hstack([np.zeros((c.shape[0], 1)), c])
    return (c[:, k:] - c[:, :-k]) / k
def smooth(a, m, sigma_cells):
    r = max(1, int(round(sigma_cells * 0.8)))
    num, den = np.where(m, a, 0.0), m.astype(float)
    for _ in range(3): num, den = box(num, r), box(den, r)
    return np.where(den > 1e-6, num / np.maximum(den, 1e-6), np.nan)
Ts = smooth(np.nan_to_num(T), mask, SMOOTH / CELL) if SMOOTH else T

# ---------------------------------------------------------------- gradient -> spread vectors
gyr, gx = np.gradient(Ts, CELL); gy = -gyr
gm = np.hypot(gx, gy)
with np.errstate(divide="ignore", invalid="ignore"):
    speed = 1.0 / gm
    cap = np.nanpercentile(speed[mask & np.isfinite(speed)], MAX_SPEED_PCT)
    speed = np.minimum(speed, cap)
    u, v = speed * gx / gm, speed * gy / gm
good = mask & np.isfinite(u) & np.isfinite(v)
direc = (np.degrees(np.arctan2(u, v)) + 360) % 360

def write(path, bands, names):
    ds = gdal.GetDriverByName("GTiff").Create(path, W, H, len(bands), gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
    ds.SetGeoTransform(gt); ds.SetProjection(utm.ExportToWkt())
    for i, (b_, n_) in enumerate(zip(bands, names), 1):
        rb = ds.GetRasterBand(i); rb.WriteArray(np.where(good, b_, -9999).astype(np.float32))
        rb.SetNoDataValue(-9999); rb.SetDescription(n_)
    ds = None
write(os.path.join(OUT_DIR, f"fire_uv{SUFFIX}.tif"), [u, v], ["u_east_m_h", "v_north_m_h"])
write(os.path.join(OUT_DIR, f"fire_magdir{SUFFIX}.tif"), [speed, direc], ["speed_m_h", "direction_to_deg"])
write(os.path.join(OUT_DIR, f"arrival_hours{SUFFIX}.tif"), [Ts], ["hours_after_ignition"])

# ---------------------------------------------------------------- fronts as polygons (for styling/checking)
gp = os.path.join(OUT_DIR, f"fronts{SUFFIX}.gpkg")
if os.path.exists(gp): os.remove(gp)
fds = ogr.GetDriverByName("GPKG").CreateDataSource(gp)
fl = fds.CreateLayer("fronts", utm, ogr.wkbMultiPolygon)
for n_, t_ in (("pass", ogr.OFTInteger), ("hours", ogr.OFTReal), ("local", ogr.OFTString), ("km2", ogr.OFTReal)):
    fl.CreateField(ogr.FieldDefn(n_, t_))
for i in range(1, len(fronts)):
    src = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Byte); src.SetGeoTransform(gt)
    src.SetProjection(utm.ExportToWkt()); src.GetRasterBand(1).WriteArray(fronts[i].astype(np.uint8))
    tmp = ogr.GetDriverByName("Memory").CreateDataSource("t"); tl = tmp.CreateLayer("t", utm, ogr.wkbPolygon)
    tl.CreateField(ogr.FieldDefn("v", ogr.OFTInteger))
    gdal.Polygonize(src.GetRasterBand(1), src.GetRasterBand(1), tl, 0)
    mp = ogr.Geometry(ogr.wkbMultiPolygon)
    for f_ in tl:
        if f_.GetField("v") == 1: mp.AddGeometry(f_.GetGeometryRef().Clone())
    o = ogr.Feature(fl.GetLayerDefn()); o.SetGeometry(mp)
    o.SetField("pass", i); o.SetField("hours", float(times[i]))
    o.SetField("local", f"{IGNITION + dt.timedelta(hours=times[i] + UTC_OFF):%a %d %b %H:%M}")
    o.SetField("km2", fronts[i].sum() * CELL * CELL / 1e6); fl.CreateFeature(o)
fds = None

# ---------------------------------------------------------------- detections layer
gp = os.path.join(OUT_DIR, f"detections{SUFFIX}.gpkg")
if os.path.exists(gp): os.remove(gp)
ds = ogr.GetDriverByName("GPKG").CreateDataSource(gp)
dl = ds.CreateLayer("viirs", utm, ogr.wkbPoint)
for n_, t_ in (("hours", ogr.OFTReal), ("pass", ogr.OFTInteger), ("frp", ogr.OFTReal)):
    dl.CreateField(ogr.FieldDefn(n_, t_))
for (x, y), r, k in zip(xy, rows, grp):
    f_ = ogr.Feature(dl.GetLayerDefn()); f_.SetGeometry(ogr.CreateGeometryFromWkt(f"POINT ({x} {y})"))
    f_.SetField("hours", r[2]); f_.SetField("pass", int(k) + 1)
    try: f_.SetField("frp", float(r[3]))
    except ValueError: pass
    dl.CreateFeature(f_)
ds = None

# ---------------------------------------------------------------- summary
names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
def compass(sel):
    d_ = (direc[sel] + 22.5) % 360
    c = np.histogram(d_, bins=8, range=(0, 360))[0]
    return ", ".join(f"{n} {100 * x / max(c.sum(), 1):.0f}%" for n, x in zip(names, c))
print(f"Grid {W} x {H} cells of {CELL} m; {good.sum()} cells with a spread vector")
print(f"Spread speed: median {np.nanmedian(speed[good]):.0f} m/h, capped at {cap:.0f} m/h (p{MAX_SPEED_PCT})")
print("Direction, first 24 h:", compass(good & (Ts < 24)))
print("Direction, after 24 h:", compass(good & (Ts >= 24)))
print("Final burned area (km2):", round(fronts[-1].sum() * CELL * CELL / 1e6, 1))
print("Done:", OUT_DIR)
