"""
Day 27 - A new tool  |  WIND panel
ERA5 10 m wind (+ mean sea level pressure) for one hour of a storm, prepared for the
QGIS 4.4 raster vector field renderer (symbol type: wind barbs).

Input: one ERA5 NetCDF from the Copernicus Climate Data Store with u10, v10 and msl.
Output (in OUT_DIR):
  wind_uv_4326.tif        u, v (m/s) on the original ERA5 grid (EPSG:4326)
  wind_uv_<EPSG>.tif      u, v (m/s) warped to DST_EPSG AND rotated into that map grid
  wind_uv_kt_<EPSG>.tif   the same in knots (for wind barbs without a multiplier)
  wind_speed_<EPSG>.tif   wind speed (m/s), for a background colour ramp
  msl_hPa_<EPSG>.tif      mean sea level pressure (hPa)
  isobars_<EPSG>.gpkg     isobars every ISO_STEP hPa (field "hPa")
Set the QGIS project CRS to DST_EPSG for the rotated layers.
Run in the QGIS Python console.
"""
import os, math, re, datetime as dt
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions()

NC       = "E:/30DayMapChallenge2026/Day27/wind/era5_eunice.nc"
OUT_DIR  = "E:/30DayMapChallenge2026/Day27/wind"
TARGET   = dt.datetime(2022, 2, 18, 13, 0)     # UTC (= 14:00 CET); Eunice reached the Dutch coast 14-15 h local
DST_EPSG = 3035                                # ETRS89 / LAEA Europe
CELL     = 25000                               # m; ERA5 is 0.25° (~17-28 km)
ISO_STEP = 4                                   # hPa
KNOTS    = 1.943844                            # m/s -> kt
LOW_BOX  = (-10, 48, 15, 62)                   # lon/lat box to search for the storm's low (W, S, E, N)

os.makedirs(OUT_DIR, exist_ok=True)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326)
dst = osr.SpatialReference(); dst.ImportFromEPSG(DST_EPSG)
for s in (wgs, dst): s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

# ---------------------------------------------------------------- read one time step
def parse_units(u):
    m = re.match(r"\s*(\w+)\s+since\s+(\d{4}-\d{1,2}-\d{1,2})(?:[ T](\d{1,2}:\d{2}(?::\d{2})?))?", u)
    step = {"seconds": 1, "second": 1, "minutes": 60, "hours": 3600, "hour": 3600, "days": 86400}[m.group(1).lower()]
    t0 = dt.datetime.fromisoformat(m.group(2) + (" " + m.group(3) if m.group(3) else " 00:00"))
    return step, t0

def load(var):
    ds = gdal.Open(f'NETCDF:"{NC}":{var}')
    md = ds.GetMetadata()
    dim = "valid_time" if any(k.startswith("valid_time#") for k in md) else "time"
    step, t0 = parse_units(md[f"{dim}#units"])
    times = []
    for i in range(1, ds.RasterCount + 1):
        v = ds.GetRasterBand(i).GetMetadata().get(f"NETCDF_DIM_{dim}")
        times.append(t0 + dt.timedelta(seconds=float(v) * step))
    k = min(range(len(times)), key=lambda i: abs((times[i] - TARGET).total_seconds()))
    b = ds.GetRasterBand(k + 1)
    a = b.ReadAsArray().astype(float)
    nd = b.GetNoDataValue()
    if nd is not None: a[a == nd] = np.nan
    a = a * (b.GetScale() or 1.0) + (b.GetOffset() or 0.0)
    gt = list(ds.GetGeoTransform())
    if gt[0] > 180: gt[0] -= 360                      # 0..360 longitudes -> -180..180
    print(f"{var}: using {times[k]:%Y-%m-%d %H:%M} UTC (band {k + 1} of {ds.RasterCount})")
    return a, tuple(gt)

u, gt = load("u10"); v, _ = load("v10"); msl, _ = load("msl")
msl = msl / 100.0                                      # Pa -> hPa
H, W = u.shape

def write(path, bands, names, gt_, srs, dtype=gdal.GDT_Float32):
    d = gdal.GetDriverByName("GTiff").Create(path, bands[0].shape[1], bands[0].shape[0], len(bands), dtype, ["COMPRESS=DEFLATE"])
    d.SetGeoTransform(gt_); d.SetProjection(srs.ExportToWkt())
    for i, (b, n) in enumerate(zip(bands, names), 1):
        rb = d.GetRasterBand(i); rb.WriteArray(np.nan_to_num(b, nan=-9999).astype(np.float32))
        rb.SetNoDataValue(-9999); rb.SetDescription(n)
    d.FlushCache(); d = None; return path

src_uv = os.path.join(OUT_DIR, "wind_uv_4326.tif")
write(src_uv, [u, v], ["u_east_m_s", "v_north_m_s"], gt, wgs)
src_p = os.path.join(OUT_DIR, "msl_hPa_4326.tif")
write(src_p, [msl], ["msl_hPa"], gt, wgs)
print(f"ERA5 grid {W} x {H}, lon {gt[0]:.2f}..{gt[0] + W * gt[1]:.2f}, lat {gt[3] + H * gt[5]:.2f}..{gt[3]:.2f}")

# ---------------------------------------------------------------- warp to the map CRS
tag = str(DST_EPSG)
def warp(src, name):
    out = os.path.join(OUT_DIR, f"{name}_{tag}.tif")
    gdal.Warp(out, src, dstSRS=f"EPSG:{DST_EPSG}", xRes=CELL, yRes=CELL, resampleAlg="bilinear",
              srcNodata=-9999, dstNodata=-9999, creationOptions=["COMPRESS=DEFLATE"])
    return out
uv_w = warp(src_uv, "tmp_uv")
p_w = warp(src_p, "msl_hPa")
d = gdal.Open(uv_w); g2 = d.GetGeoTransform(); W2, H2 = d.RasterXSize, d.RasterYSize
uw = d.GetRasterBand(1).ReadAsArray().astype(float); vw = d.GetRasterBand(2).ReadAsArray().astype(float)
d = None; os.remove(uv_w)
bad = (uw <= -9998) | (vw <= -9998)

# ---------------------------------------------------------------- rotate east/north -> grid x/y
cols, rows = np.meshgrid(np.arange(W2), np.arange(H2))
X = g2[0] + (cols + 0.5) * g2[1]; Y = g2[3] + (rows + 0.5) * g2[5]
inv = osr.CoordinateTransformation(dst, wgs); fwd = osr.CoordinateTransformation(wgs, dst)
ll = np.array(inv.TransformPoints(np.c_[X.ravel(), Y.ravel()].tolist()))[:, :2]
dd = 0.01                                              # degrees
pe = np.array(fwd.TransformPoints(np.c_[ll[:, 0] + dd, ll[:, 1]].tolist()))[:, :2]
pn = np.array(fwd.TransformPoints(np.c_[ll[:, 0], ll[:, 1] + dd].tolist()))[:, :2]
p0 = np.c_[X.ravel(), Y.ravel()]
e = pe - p0; e /= np.hypot(*e.T)[:, None]              # direction of geographic east in the grid
n = pn - p0; n /= np.hypot(*n.T)[:, None]              # direction of geographic north in the grid
uu, vv = uw.ravel(), vw.ravel()
gx = uu * e[:, 0] + vv * n[:, 0]; gy = uu * e[:, 1] + vv * n[:, 1]
spd = np.hypot(uu, vv); k = spd / np.maximum(np.hypot(gx, gy), 1e-9)   # keep the true speed
gx, gy = (gx * k).reshape(H2, W2), (gy * k).reshape(H2, W2)
spd = spd.reshape(H2, W2)
rot = np.degrees(np.arctan2(n[:, 0], n[:, 1])).reshape(H2, W2)          # grid convergence (info)
for a in (gx, gy, spd): a[bad] = np.nan

write(os.path.join(OUT_DIR, f"wind_uv_{tag}.tif"), [gx, gy], ["u_grid_m_s", "v_grid_m_s"], g2, dst)
write(os.path.join(OUT_DIR, f"wind_uv_kt_{tag}.tif"), [gx * KNOTS, gy * KNOTS], ["u_grid_kt", "v_grid_kt"], g2, dst)
write(os.path.join(OUT_DIR, f"wind_speed_{tag}.tif"), [spd], ["speed_m_s"], g2, dst)

# ---------------------------------------------------------------- isobars
iso = os.path.join(OUT_DIR, f"isobars_{tag}.gpkg")
if os.path.exists(iso): os.remove(iso)
pds = gdal.Open(p_w)
ods = ogr.GetDriverByName("GPKG").CreateDataSource(iso)
ol = ods.CreateLayer("isobars", dst, ogr.wkbLineString)
ol.CreateField(ogr.FieldDefn("id", ogr.OFTInteger)); ol.CreateField(ogr.FieldDefn("hPa", ogr.OFTReal))
pa = pds.GetRasterBand(1).ReadAsArray(); pa = pa[pa > 0]
base = math.floor(pa.min() / ISO_STEP) * ISO_STEP
gdal.ContourGenerate(pds.GetRasterBand(1), ISO_STEP, base, [], 1, -9999, ol, 0, 1)
ods = None; pds = None

# ---------------------------------------------------------------- summary
i, j = np.unravel_index(np.nanargmax(spd), spd.shape)
lo, la = inv.TransformPoint(g2[0] + (j + 0.5) * g2[1], g2[3] + (i + 0.5) * g2[5])[:2]
pds = gdal.Open(p_w); pm = pds.GetRasterBand(1).ReadAsArray().astype(float); pds = None; pm[pm <= 0] = np.nan
lon2, lat2 = ll[:, 0].reshape(H2, W2), ll[:, 1].reshape(H2, W2)
inbox = (lon2 >= LOW_BOX[0]) & (lon2 <= LOW_BOX[2]) & (lat2 >= LOW_BOX[1]) & (lat2 <= LOW_BOX[3])
pi_, pj = np.unravel_index(np.nanargmin(np.where(inbox, pm, np.nan)), pm.shape)
plo, pla = inv.TransformPoint(g2[0] + (pj + 0.5) * g2[1], g2[3] + (pi_ + 0.5) * g2[5])[:2]
print(f"Grid {W2} x {H2} cells of {CELL / 1000:.0f} km in EPSG:{DST_EPSG}")
print(f"Max 10 m wind (hourly mean): {np.nanmax(spd):.1f} m/s = {np.nanmax(spd) * 3.6:.0f} km/h at {la:.1f}N {lo:.1f}E")
print(f"Lowest pressure in LOW_BOX: {pm[pi_, pj]:.1f} hPa at {pla:.1f}N {plo:.1f}E  (whole area: {np.nanmin(pm):.1f} hPa)")
print(f"Grid rotation over the data: {np.nanmin(np.where(bad, np.nan, rot)):.1f}° .. {np.nanmax(np.where(bad, np.nan, rot)):.1f}°")
print("Done:", OUT_DIR)
