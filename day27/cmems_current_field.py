"""
Day 27 - A new tool  |  WATER panel
Copernicus Marine surface currents (uo, vo) for one day, prepared for the
QGIS 4.4 raster vector field renderer (symbol type: streamlines).

Input: one NetCDF from Copernicus Marine, dataset cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m
       (variables uo, vo; surface level only).
Output (in OUT_DIR):
  cur_uv_4326.tif     u, v (m/s) on the original 1/12° grid
  cur_uv_map.tif      u, v (m/s) warped to DST_CRS AND rotated into that map grid
  cur_speed_map.tif   current speed (m/s), for a background colour ramp
In QGIS: right-click cur_uv_map.tif > Layer CRS > Set Project CRS from Layer.
Run in the QGIS Python console.
"""
import os, re, datetime as dt
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()

NC      = "E:/30DayMapChallenge2026/Day27/water/gulfstream.nc"
OUT_DIR = "E:/30DayMapChallenge2026/Day27/water"
TARGET  = dt.datetime(2026, 11, 1)                   # the day to map (daily mean)
# Lambert azimuthal equal-area centred on the Gulf Stream (shapes and areas both close to true)
DST_CRS = "+proj=laea +lat_0=38 +lon_0=-62 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
CELL    = 8000                                        # m; the model grid is 1/12° (~7-9 km)

os.makedirs(OUT_DIR, exist_ok=True)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326)
dst = osr.SpatialReference(); dst.ImportFromProj4(DST_CRS)
for s in (wgs, dst): s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

def parse_units(u):
    m = re.match(r"\s*(\w+)\s+since\s+(\d{4}-\d{1,2}-\d{1,2})(?:[ T](\d{1,2}:\d{2}(?::\d{2})?))?", u)
    step = {"seconds": 1, "second": 1, "minutes": 60, "hours": 3600, "hour": 3600, "days": 86400, "day": 86400}[m.group(1).lower()]
    return step, dt.datetime.fromisoformat(m.group(2) + " " + (m.group(3) or "00:00"))

def load(var):
    ds = gdal.Open(f'NETCDF:"{NC}":{var}')
    md = ds.GetMetadata()
    tdim = next((d for d in ("time", "valid_time") if f"{d}#units" in md), None)
    step, t0 = parse_units(md[f"{tdim}#units"]) if tdim else (None, None)
    best = None
    for i in range(1, ds.RasterCount + 1):
        bm = ds.GetRasterBand(i).GetMetadata()
        t = t0 + dt.timedelta(seconds=float(bm[f"NETCDF_DIM_{tdim}"]) * step) if tdim else TARGET
        z = float(bm.get("NETCDF_DIM_depth", 0))
        key = (abs((t - TARGET).total_seconds()), z)        # nearest day, then the shallowest level
        if best is None or key < best[0]: best = (key, i, t, z)
    _, i, t, z = best
    b = ds.GetRasterBand(i)
    a = b.ReadAsArray().astype(float)
    nd = b.GetNoDataValue()
    if nd is not None: a[a == nd] = np.nan
    a = a * (b.GetScale() or 1.0) + (b.GetOffset() or 0.0)
    a[np.abs(a) > 20] = np.nan                               # fill values that slipped through
    gt = list(ds.GetGeoTransform())
    if gt[0] > 180: gt[0] -= 360
    if gt[5] > 0:                                            # south-up grid -> flip to north-up
        a = a[::-1]; gt[3] = gt[3] + gt[5] * a.shape[0]; gt[5] = -gt[5]
    print(f"{var}: {t:%Y-%m-%d} at depth {z:.2f} m (band {i} of {ds.RasterCount})")
    return a, tuple(gt)

u, gt = load("uo"); v, _ = load("vo")
H, W = u.shape
print(f"Model grid {W} x {H}, lon {gt[0]:.2f}..{gt[0] + W * gt[1]:.2f}, lat {gt[3] + H * gt[5]:.2f}..{gt[3]:.2f}")

def write(path, bands, names, gt_, srs):
    d = gdal.GetDriverByName("GTiff").Create(path, bands[0].shape[1], bands[0].shape[0], len(bands), gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
    d.SetGeoTransform(gt_); d.SetProjection(srs.ExportToWkt())
    for i, (b, n) in enumerate(zip(bands, names), 1):
        rb = d.GetRasterBand(i); rb.WriteArray(np.nan_to_num(b, nan=-9999).astype(np.float32))
        rb.SetNoDataValue(-9999); rb.SetDescription(n)
    d.FlushCache(); d = None; return path

src = write(os.path.join(OUT_DIR, "cur_uv_4326.tif"), [u, v], ["u_east_m_s", "v_north_m_s"], gt, wgs)

# ---------------------------------------------------------------- warp to the map CRS
tmp = os.path.join(OUT_DIR, "tmp_cur.tif")
gdal.Warp(tmp, src, dstSRS=dst.ExportToWkt(), xRes=CELL, yRes=CELL, resampleAlg="bilinear",
          srcNodata=-9999, dstNodata=-9999, creationOptions=["COMPRESS=DEFLATE"])
d = gdal.Open(tmp); g2 = d.GetGeoTransform(); W2, H2 = d.RasterXSize, d.RasterYSize
uw = d.GetRasterBand(1).ReadAsArray().astype(float); vw = d.GetRasterBand(2).ReadAsArray().astype(float)
d = None; os.remove(tmp)
bad = (uw <= -9998) | (vw <= -9998)

# ---------------------------------------------------------------- rotate east/north -> grid x/y
cols, rows = np.meshgrid(np.arange(W2), np.arange(H2))
X = g2[0] + (cols + 0.5) * g2[1]; Y = g2[3] + (rows + 0.5) * g2[5]
inv = osr.CoordinateTransformation(dst, wgs); fwd = osr.CoordinateTransformation(wgs, dst)
ll = np.array(inv.TransformPoints(np.c_[X.ravel(), Y.ravel()].tolist()))[:, :2]
dd = 0.01
pe = np.array(fwd.TransformPoints(np.c_[ll[:, 0] + dd, ll[:, 1]].tolist()))[:, :2]
pn = np.array(fwd.TransformPoints(np.c_[ll[:, 0], ll[:, 1] + dd].tolist()))[:, :2]
p0 = np.c_[X.ravel(), Y.ravel()]
e = pe - p0; e /= np.hypot(*e.T)[:, None]
n = pn - p0; n /= np.hypot(*n.T)[:, None]
uu, vv = uw.ravel(), vw.ravel()
gx = uu * e[:, 0] + vv * n[:, 0]; gy = uu * e[:, 1] + vv * n[:, 1]
spd = np.hypot(uu, vv); k = spd / np.maximum(np.hypot(gx, gy), 1e-12)
gx, gy, spd = (gx * k).reshape(H2, W2), (gy * k).reshape(H2, W2), spd.reshape(H2, W2)
rot = np.degrees(np.arctan2(n[:, 0], n[:, 1])).reshape(H2, W2)
for a in (gx, gy, spd): a[bad] = np.nan

write(os.path.join(OUT_DIR, "cur_uv_map.tif"), [gx, gy], ["u_grid_m_s", "v_grid_m_s"], g2, dst)
write(os.path.join(OUT_DIR, "cur_speed_map.tif"), [spd], ["speed_m_s"], g2, dst)

# ---------------------------------------------------------------- summary
i, j = np.unravel_index(np.nanargmax(spd), spd.shape)
lo, la = ll[i * W2 + j]
print(f"Grid {W2} x {H2} cells of {CELL / 1000:.0f} km")
print(f"Max surface current: {np.nanmax(spd):.2f} m/s = {np.nanmax(spd) * 3.6:.1f} km/h at {la:.1f}N {lo:.1f}E")
print(f"Median over the ocean: {np.nanmedian(spd):.2f} m/s; cells > 1 m/s: {int(np.nansum(spd > 1))}")
print(f"Grid rotation over the data: {np.nanmin(np.where(bad, np.nan, rot)):.1f}° .. {np.nanmax(np.where(bad, np.nan, rot)):.1f}°")
print("Done:", OUT_DIR)
