"""
Day 27 - A new tool  |  EARTH panel
Plate velocities (NNR-MORVEL56, Argus, Gordon & DeMets 2011) as a 2-band raster
for the QGIS 4.4 raster vector field renderer (symbol type: arrows).

Run in the QGIS Python console (Plugins > Python Console > Show Editor > Run).
Needs: PB2002_plates.json (Bird 2003 plate polygons), e.g. from
https://github.com/fraxen/tectonicplates  (GeoJSON/PB2002_plates.json)

Output (in OUT_DIR):
  plates_uv_mm_yr.tif      band 1 = u (grid-east, mm/yr), band 2 = v (grid-north, mm/yr)
  plates_magdir.tif        band 1 = speed (mm/yr), band 2 = direction TO (deg clockwise from grid north)
  plates_8857.gpkg         plate polygons in the target CRS, with code, name and mean speed
The vectors are already rotated into the grid of TARGET_CRS, so set the QGIS project
CRS to the same CRS (no on-the-fly reprojection of the vectors).
"""
import os, math, json, urllib.request
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions()

OUT_DIR    = "E:/30DayMapChallenge2026/Day27/earth"
PLATES     = os.path.join(OUT_DIR, "PB2002_plates.json")
PLATES_URL = "https://raw.githubusercontent.com/fraxen/tectonicplates/master/GeoJSON/PB2002_plates.json"
BOUNDS     = os.path.join(OUT_DIR, "PB2002_boundaries.json")
BOUNDS_URL = "https://raw.githubusercontent.com/fraxen/tectonicplates/master/GeoJSON/PB2002_boundaries.json"
TARGET_CRS = 8857          # Equal Earth (world). Use 3035 for a Europe-only panel, etc.
CELL       = 25000         # m; arrows are drawn per tile anyway, so this can be coarse
R_EARTH    = 6371008.8     # m

# NNR-MORVEL56 (Argus et al. 2011, Table 1): pole lat (°N), pole lon (°E), rate (°/Myr),
# keyed by the PB2002 plate codes. Note: PB2002 "AF" = MORVEL Nubia, "SO" = Somalia,
# "YA" = Yangtze. Capricorn, Lwandle, Macquarie and Sur are not separate plates in PB2002.
POLES = {
    "AM": (63.17, -122.82, 0.297),  "AN": (65.42, -118.11, 0.250),  "AR": (48.88,   -8.49, 0.559),
    "AU": (33.86,   37.94, 0.632),  "CA": (35.20,  -92.62, 0.286),  "CO": (26.93, -124.31, 1.198),
    "EU": (48.85, -106.50, 0.223),  "IN": (50.37,   -3.29, 0.544),  "JF": (-38.31,  60.04, 0.951),
    "NZ": (46.23, -101.06, 0.696),  "NA": (-4.85,  -80.64, 0.209),  "AF": (47.68,  -68.44, 0.292),
    "PA": (-63.58, 114.70, 0.651),  "PS": (-46.02, -31.36, 0.910),  "RI": (20.25, -107.29, 4.536),
    "SW": (-29.94, -36.87, 1.362),  "SC": (22.52, -106.15, 0.146),  "SO": (49.95,  -84.52, 0.339),
    "SA": (-22.62, -112.83, 0.109), "SU": (50.06,  -95.02, 0.337),  "YA": (63.03, -116.62, 0.334),
    "AS": (19.43,  122.87, 0.124),  "AP": (-6.58,  -83.98, 0.488),  "AT": (40.11,   26.66, 1.210),
    "BR": (-63.74, 142.06, 0.490),  "BS": (-1.49,  121.64, 2.475),  "BH": (-40.00, 100.50, 0.799),
    "BU": (-6.13,  -78.10, 2.229),  "CL": (-72.78,  72.05, 0.607),  "CR": (-20.40, 170.53, 3.923),
    "EA": (24.97,   67.53, 11.334), "FT": (-16.33, 178.07, 5.101),  "GP": (2.53,    81.18, 5.487),
    "JZ": (34.25,   70.74, 22.368), "KE": (39.99,    6.46, 2.347),  "MN": (-3.67,  150.27, 51.569),
    "MO": (14.25,   92.67, 0.774),  "MA": (11.05,  137.84, 1.306),  "MS": (2.15,   -56.09, 3.566),
    "NH": (0.57,    -6.60, 2.469),  "NI": (-3.29, -174.49, 3.314),  "ND": (17.73, -122.68, 0.116),
    "NB": (-45.04, 127.64, 0.856),  "OK": (30.30,  -92.28, 0.229),  "ON": (36.12,  137.92, 2.539),
    "PM": (31.35, -113.90, 0.317),  "SL": (50.71, -143.47, 0.268),  "SS": (-2.87,  130.62, 1.703),
    "SB": (6.88,   -31.89, 8.111),  "TI": (-4.44,  113.50, 1.864),  "TO": (25.87,    4.48, 8.942),
    "WL": (0.10,   128.52, 1.744),
}

os.makedirs(OUT_DIR, exist_ok=True)
if not os.path.exists(PLATES):
    print("Downloading PB2002 plates ...")
    urllib.request.urlretrieve(PLATES_URL, PLATES)

# ---------------------------------------------------------------- plates -> target CRS
dst_srs = osr.SpatialReference(); dst_srs.ImportFromEPSG(TARGET_CRS)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326)
for s in (dst_srs, wgs): s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

src = ogr.Open(PLATES); lyr = src.GetLayer()
fields = [lyr.GetLayerDefn().GetFieldDefn(i).GetName() for i in range(lyr.GetLayerDefn().GetFieldCount())]
code_f = next((f for f in fields if f.lower() == "code"), None)
name_f = next((f for f in fields if "name" in f.lower()), None)
if code_f is None:  # fall back: the field whose values look like 2-letter plate codes
    f0 = lyr.GetNextFeature(); lyr.ResetReading()
    code_f = next(f for f in fields if isinstance(f0.GetField(f), str) and len(f0.GetField(f)) == 2)
print("Plate code field:", code_f, "| name field:", name_f)

ct = osr.CoordinateTransformation(wgs, dst_srs)
mem = ogr.GetDriverByName("Memory").CreateDataSource("p")
pl = mem.CreateLayer("plates", dst_srs, ogr.wkbMultiPolygon)
for fd in (ogr.FieldDefn("pid", ogr.OFTInteger), ogr.FieldDefn("code", ogr.OFTString), ogr.FieldDefn("name", ogr.OFTString)):
    pl.CreateField(fd)
codes = sorted(POLES)
missing = set()
for f in lyr:
    c = (f.GetField(code_f) or "").strip().upper()
    if c not in POLES:
        missing.add(c); continue
    g = f.GetGeometryRef().Clone(); g.Segmentize(0.5); g.Transform(ct)   # densify first: edges along 180° curve in Equal Earth
    o = ogr.Feature(pl.GetLayerDefn()); o.SetGeometry(g)
    o.SetField("pid", codes.index(c) + 1); o.SetField("code", c)
    o.SetField("name", f.GetField(name_f) if name_f else c); pl.CreateFeature(o)
if missing:
    print("WARNING: no pole for plate codes", sorted(missing), "-> left empty")

# ---------------------------------------------------------------- rasterise plate ids
xmin, xmax, ymin, ymax = pl.GetExtent()
W = int(math.ceil((xmax - xmin) / CELL)); H = int(math.ceil((ymax - ymin) / CELL))
gt = (xmin, CELL, 0, ymax, 0, -CELL)
mds = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Int16)
mds.SetGeoTransform(gt); mds.SetProjection(dst_srs.ExportToWkt())
gdal.RasterizeLayer(mds, [1], pl, options=["ATTRIBUTE=pid", "ALL_TOUCHED=FALSE"])
pid = mds.GetRasterBand(1).ReadAsArray()
print(f"Grid {W} x {H} cells of {CELL/1000:.0f} km")

# ---------------------------------------------------------------- cell centres -> lon/lat
cols, rows = np.meshgrid(np.arange(W), np.arange(H))
X = gt[0] + (cols + 0.5) * CELL; Y = gt[3] - (rows + 0.5) * CELL
inv = osr.CoordinateTransformation(dst_srs, wgs)
ok = pid > 0
pts = np.c_[X[ok], Y[ok]]
ll = np.array(inv.TransformPoints(pts.tolist()))[:, :2]
lon, lat = np.radians(ll[:, 0]), np.radians(ll[:, 1])

# ---------------------------------------------------------------- v = omega x r  (east/north, m/yr)
pole = np.array([POLES[codes[i - 1]] for i in pid[ok]])
plat, plon, rate = np.radians(pole[:, 0]), np.radians(pole[:, 1]), np.radians(pole[:, 2]) / 1e6  # rad/yr
w = np.c_[np.cos(plat) * np.cos(plon), np.cos(plat) * np.sin(plon), np.sin(plat)] * rate[:, None]
r = R_EARTH * np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
v = np.cross(w, r)
e_hat = np.c_[-np.sin(lon), np.cos(lon), np.zeros_like(lon)]
n_hat = np.c_[-np.sin(lat) * np.cos(lon), -np.sin(lat) * np.sin(lon), np.cos(lat)]
ve, vn = (v * e_hat).sum(1), (v * n_hat).sum(1)          # m/yr
speed = np.hypot(ve, vn) * 1000                          # mm/yr

# ---------------------------------------------------------------- rotate into the map grid
# step 20 km along the velocity on the sphere, project both points, take the grid direction
step = 20000.0
d_lat = (vn / np.maximum(np.hypot(ve, vn), 1e-12)) * step / R_EARTH
d_lon = (ve / np.maximum(np.hypot(ve, vn), 1e-12)) * step / (R_EARTH * np.maximum(np.cos(lat), 1e-6))
ll2 = np.c_[np.degrees(lon + d_lon), np.degrees(lat + d_lat)]
ll2[:, 0] = (ll2[:, 0] + 180) % 360 - 180
p2 = np.array(ct.TransformPoints(ll2.tolist()))[:, :2]
dx, dy = p2[:, 0] - pts[:, 0], p2[:, 1] - pts[:, 1]
bad = np.hypot(dx, dy) > 10 * step                      # crossed the map edge (antimeridian)
dn = np.maximum(np.hypot(dx, dy), 1e-9)
u_g = np.where(bad, ve * 1000, speed * dx / dn)
v_g = np.where(bad, vn * 1000, speed * dy / dn)

def to_grid(vals):
    a = np.full((H, W), -9999.0, np.float32); a[ok] = vals; return a
U, V, S = to_grid(u_g), to_grid(v_g), to_grid(speed)
D = to_grid((np.degrees(np.arctan2(u_g, v_g)) + 360) % 360)

def write(path, bands, names):
    ds = gdal.GetDriverByName("GTiff").Create(path, W, H, len(bands), gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
    ds.SetGeoTransform(gt); ds.SetProjection(dst_srs.ExportToWkt())
    for i, (b, n) in enumerate(zip(bands, names), 1):
        rb = ds.GetRasterBand(i); rb.WriteArray(b); rb.SetNoDataValue(-9999); rb.SetDescription(n)
    ds = None
write(os.path.join(OUT_DIR, "plates_uv_mm_yr.tif"), [U, V], ["u_east_mm_yr", "v_north_mm_yr"])
write(os.path.join(OUT_DIR, "plates_magdir.tif"), [S, D], ["speed_mm_yr", "direction_to_deg"])

# ---------------------------------------------------------------- plates with mean speed
gp = os.path.join(OUT_DIR, "plates_8857.gpkg")
if os.path.exists(gp): os.remove(gp)
out = ogr.GetDriverByName("GPKG").CopyDataSource(mem, gp); lo = out.GetLayer(0)
lo.CreateField(ogr.FieldDefn("speed_mm_yr", ogr.OFTReal))
for f in lo:
    sel = pid[ok] == f.GetField("pid")
    f.SetField("speed_mm_yr", float(speed[sel].mean()) if sel.any() else None); lo.SetFeature(f)
out = None

# ---------------------------------------------------------------- plate boundaries as lines (no map-edge or pole lines)
try:
    if not os.path.exists(BOUNDS):
        urllib.request.urlretrieve(BOUNDS_URL, BOUNDS)
    bsrc = ogr.Open(BOUNDS); bl = bsrc.GetLayer()
    bp = os.path.join(OUT_DIR, "boundaries_8857.gpkg")
    if os.path.exists(bp): os.remove(bp)
    bds = ogr.GetDriverByName("GPKG").CreateDataSource(bp)
    ol = bds.CreateLayer("boundaries", dst_srs, ogr.wkbMultiLineString)
    bdefn = bl.GetLayerDefn()
    for i in range(bdefn.GetFieldCount()):
        ol.CreateField(bdefn.GetFieldDefn(i))
    for f in bl:
        g = f.GetGeometryRef().Clone(); g.Segmentize(0.5); g.Transform(ct)
        o = ogr.Feature(ol.GetLayerDefn()); o.SetGeometry(g)
        for i in range(bdefn.GetFieldCount()):
            o.SetField(i, f.GetField(i))
        ol.CreateFeature(o)
    bds = None
    print("Plate boundaries written:", bp)
except Exception as e:
    print("Could not write plate boundaries:", e)

# ---------------------------------------------------------------- sanity checks
def at(lat_d, lon_d, code):
    la, lo_ = math.radians(lat_d), math.radians(lon_d)
    pl_, pn, rt = POLES[code]
    w_ = np.array([math.cos(math.radians(pl_)) * math.cos(math.radians(pn)),
                   math.cos(math.radians(pl_)) * math.sin(math.radians(pn)), math.sin(math.radians(pl_))]) * math.radians(rt) / 1e6
    r_ = R_EARTH * np.array([math.cos(la) * math.cos(lo_), math.cos(la) * math.sin(lo_), math.sin(la)])
    v_ = np.cross(w_, r_)
    e = np.array([-math.sin(lo_), math.cos(lo_), 0]); n = np.array([-math.sin(la) * math.cos(lo_), -math.sin(la) * math.sin(lo_), math.cos(la)])
    ve_, vn_ = v_ @ e * 1000, v_ @ n * 1000
    print(f"  {code} at ({lat_d}, {lon_d}): {math.hypot(ve_, vn_):5.1f} mm/yr towards {(math.degrees(math.atan2(ve_, vn_)) + 360) % 360:5.1f}°")
print("Sanity checks (NNR frame):")
at(52.0, 5.0, "EU"); at(19.7, -155.5, "PA"); at(28.6, 77.2, "IN"); at(-33.9, 151.2, "AU")
print(f"Speed range: {speed.min():.1f} - {speed.max():.1f} mm/yr; median {np.median(speed):.1f}")
print("Done:", OUT_DIR)
