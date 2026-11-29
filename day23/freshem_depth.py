"""
Day 23 – Taste: FRESHEM Zeeland inset
Depth below ground surface to brackish groundwater (chloride >= 1000 mg/l),
derived from the FRESHEM Zeeland 3D voxel model (50 x 50 m, 0.5 m slices).

Run in the QGIS Python console (or any Python with GDAL + numpy).

Outputs (in OUT_DIR):
  freshem_depth_brak_m.tif   depth (m below surface) of the first voxel with Cl >= THRESH
  freshem_depth_class.tif    same, in the 6 RIVM classes (1: 0-5 m ... 6: >100 m)
  freshem_section.csv        optional cross-section along the first line in SECTION_LAYER
"""
import os, re, glob, math
import numpy as np

ASC_DIR = os.path.expanduser("~/30DayMapChallenge2026/Day23/FRESHEM_Zeeland_3D/3D/asc")
OUT_DIR = os.path.expanduser("~/30DayMapChallenge2026/Day23")
VARIANT = "midden"          # laag (p25) / midden (p50) / hoog (p75)
THRESH = 1000               # mg Cl/l, same boundary as the national RIVM map
SECTION_LAYER = "section_line"   # name of a line layer in QGIS for a cross-section, or None
NODATA = -9999
BREAKS = [5, 10, 25, 50, 100]    # RIVM classes: 1 = 0-5 m ... 6 = > 100 m

try:
    from osgeo import gdal
except ImportError:
    gdal = None


def read_asc(path):
    if gdal:
        ds = gdal.Open(path)
        a = ds.GetRasterBand(1).ReadAsArray().astype(np.float32)
        gt = ds.GetGeoTransform()
        return a, gt
    with open(path) as f:
        hdr = {}
        for _ in range(6):
            k, v = f.readline().split()
            hdr[k.lower()] = float(v)
        a = np.loadtxt(f, dtype=np.float32)
    cs = hdr["cellsize"]
    gt = (hdr["xllcorner"], cs, 0, hdr["yllcorner"] + cs * hdr["nrows"], 0, -cs)
    return a, gt


# ---------------------------------------------------------------- slices, top -> bottom
files = glob.glob(os.path.join(ASC_DIR, f"chloride_{VARIANT}_*.asc"))
def z_of(p):                       # file name number = slice centre in cm relative to NAP
    return int(re.search(rf"chloride_{VARIANT}_(-?\d+)\.asc$", os.path.basename(p)).group(1)) / 100.0
files.sort(key=z_of, reverse=True)
zs = [z_of(p) for p in files]
print(f"{len(files)} slices, {zs[0]:+.2f} to {zs[-1]:+.2f} m NAP")

surface = None        # top of the highest voxel with data (m NAP)
boundary = None       # top of the first voxel with Cl >= THRESH (m NAP)
bottom = None         # bottom of the deepest voxel with data (m NAP)
for i, (p, z) in enumerate(zip(files, zs)):
    a, gt = read_asc(p)
    if surface is None:
        shape = a.shape
        surface = np.full(shape, np.nan, np.float32)
        boundary = np.full(shape, np.nan, np.float32)
        bottom = np.full(shape, np.nan, np.float32)
        GT = gt
    valid = a != NODATA
    top_now = valid & np.isnan(surface)
    surface[top_now] = z + 0.25
    hit = valid & (a >= THRESH) & np.isnan(boundary)
    boundary[hit] = z + 0.25
    bottom[valid] = z - 0.25
    if i % 40 == 0:
        print(f"  slice {z:+7.2f} m NAP  ({i + 1}/{len(files)})")

depth = surface - boundary                     # m below surface; NaN = no brackish water found
col = surface - bottom                         # thickness of the surveyed column
has_data = ~np.isnan(surface)
no_hit = has_data & np.isnan(boundary)

cls = np.zeros(surface.shape, np.uint8)        # 0 = no data
d = np.where(np.isnan(depth), np.inf, depth)
cls[has_data] = 1 + np.searchsorted(BREAKS, d[has_data], side="right")
# fresh down to the base of the survey: only certain for class 6 when the column is >= 100 m
shallow_base = no_hit & (col < 100)
cls[shallow_base] = 1 + np.searchsorted(BREAKS, col[shallow_base], side="right")
cls[cls > 6] = 6

# ---------------------------------------------------------------- write GeoTIFFs
def write_tif(name, arr, dtype, nodata):
    path = os.path.join(OUT_DIR, name)
    if gdal is None:
        np.save(path.replace(".tif", ".npy"), arr); return path
    drv = gdal.GetDriverByName("GTiff")
    ds = drv.Create(path, arr.shape[1], arr.shape[0], 1, dtype, ["COMPRESS=DEFLATE"])
    ds.SetGeoTransform(GT)
    from osgeo import osr
    srs = osr.SpatialReference(); srs.ImportFromEPSG(28992)
    ds.SetProjection(srs.ExportToWkt())
    b = ds.GetRasterBand(1); b.WriteArray(arr); b.SetNoDataValue(nodata)
    ds = None
    return path

dep_out = np.where(np.isnan(depth), -9999, depth).astype(np.float32)
p1 = write_tif("freshem_depth_brak_m.tif", dep_out, gdal.GDT_Float32 if gdal else None, -9999)
p2 = write_tif("freshem_depth_class.tif", cls, gdal.GDT_Byte if gdal else None, 0)

n = int(has_data.sum())
print(f"\ncells with data: {n}  ({n * 0.0025:.0f} km²)")
for k, lab in enumerate(["0-5 m", "5-10 m", "10-25 m", "25-50 m", "50-100 m", "> 100 m"], 1):
    c = int((cls == k).sum())
    print(f"  class {k} {lab:9s}: {c * 0.0025:7.1f} km²  ({100 * c / n:4.1f} %)")
print(f"  no brackish water within the survey: {int(no_hit.sum()) * 0.0025:.1f} km² "
      f"(of which survey < 100 m deep: {int(shallow_base.sum()) * 0.0025:.1f} km²)")

try:
    from qgis.core import QgsProject, QgsRasterLayer
    for p in (p1, p2):
        QgsProject.instance().addMapLayer(QgsRasterLayer(p, os.path.basename(p)[:-4]))
except Exception:
    pass

# ---------------------------------------------------------------- optional cross-section
if SECTION_LAYER:
    try:
        from qgis.core import QgsProject
        lyr = QgsProject.instance().mapLayersByName(SECTION_LAYER)[0]
        geom = next(lyr.getFeatures()).geometry()
        L = geom.length()
        step = 25.0                                    # m along the line
        dists = np.arange(0, L + step / 2, step)
        pts = [geom.interpolate(float(s)).asPoint() for s in dists]
        x0, cs, _, y0, _, _ = GT
        rc = [(int((y0 - p.y()) // cs), int((p.x() - x0) // cs)) for p in pts]
        out = os.path.join(OUT_DIR, "freshem_section.csv")
        with open(out, "w") as f:
            f.write("dist_m,x,y,z_nap,chloride,surface_nap\n")
            for pth, z in zip(files, zs):
                a, _ = read_asc(pth)
                for s, p, (r, c) in zip(dists, pts, rc):
                    if 0 <= r < a.shape[0] and 0 <= c < a.shape[1] and a[r, c] != NODATA:
                        f.write(f"{s:.0f},{p.x():.0f},{p.y():.0f},{z:.2f},{a[r, c]:.0f},{surface[r, c]:.2f}\n")
        print(f"cross-section ({L / 1000:.1f} km) written to {out}")
    except IndexError:
        print(f"no layer '{SECTION_LAYER}' found: skipped the cross-section")
