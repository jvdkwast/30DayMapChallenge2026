"""
Day 22 – Projections: "The perfect circle of RD"
Point scale error of RD New (EPSG:28992, oblique stereographic, k0 = 0.9999079)
in cm per km, plus the line where the projection is exactly true to scale.

Run in the QGIS Python console. Creates:
  rd_scale_cm_per_km.tif   – raster (1 km cells): (k - 1) * 100 000  -> cm per km
  rd_scale_contours        – isolines every CONTOUR_STEP cm/km (field 'cm_km')
  rd_perfect_circle        – the 0 cm/km line (k = 1)
  rd_points                – Amersfoort origin + a few places with their scale error
"""
import os, math
import numpy as np
from osgeo import gdal, osr
from qgis.core import (QgsProject, QgsRasterLayer, QgsVectorLayer, QgsFeature,
                       QgsGeometry, QgsPointXY, QgsField)
from qgis.PyQt.QtCore import QVariant
import processing

OUT_DIR = os.path.expanduser("~/30DayMapChallenge2026/Day22")
CELL = 1000                                   # m
XMIN, XMAX, YMIN, YMAX = -20000, 320000, 280000, 650000   # RD New, NL + margin for the full circle
CONTOUR_STEP = 2                              # cm per km
K0 = 0.9999079
X0, Y0 = 155000, 463000                       # false origin = Amersfoort, Onze Lieve Vrouwetoren
os.makedirs(OUT_DIR, exist_ok=True)

xs = np.arange(XMIN + CELL / 2, XMAX, CELL)
ys = np.arange(YMAX - CELL / 2, YMIN, -CELL)
X, Y = np.meshgrid(xs, ys)

# ------------------------------------------------------------------ scale factor
try:
    from pyproj import Proj
    rd = Proj("EPSG:28992")
    lon, lat = rd(X, Y, inverse=True)
    k = np.asarray(rd.get_factors(lon, lat).parallel_scale)   # conformal: same in all directions
    method = "pyproj get_factors (Bessel ellipsoid)"
except Exception as e:
    # fallback: stereographic on the Gaussian sphere, k = k0 + r^2 / (4 k0 R^2)
    R = 6382644.571                                           # Gaussian radius at Amersfoort
    r2 = (X - X0) ** 2 + (Y - Y0) ** 2
    k = K0 + r2 / (4 * K0 * R ** 2)
    method = f"spherical formula (pyproj not available: {e})"
cm_km = (k - 1) * 1e5

# ------------------------------------------------------------------ write GeoTIFF
tif = os.path.join(OUT_DIR, "rd_scale_cm_per_km.tif")
drv = gdal.GetDriverByName("GTiff")
ds = drv.Create(tif, len(xs), len(ys), 1, gdal.GDT_Float32, ["COMPRESS=DEFLATE"])
ds.SetGeoTransform((XMIN, CELL, 0, YMAX, 0, -CELL))
srs = osr.SpatialReference(); srs.ImportFromEPSG(28992); ds.SetProjection(srs.ExportToWkt())
ds.GetRasterBand(1).WriteArray(cm_km.astype(np.float32))
ds = None
proj = QgsProject.instance()
rl = QgsRasterLayer(tif, "rd_scale_cm_per_km"); proj.addMapLayer(rl)

# ------------------------------------------------------------------ contours + perfect circle
cont = processing.run("gdal:contour", {
    "INPUT": tif, "BAND": 1, "INTERVAL": CONTOUR_STEP, "FIELD_NAME": "cm_km",
    "OUTPUT": os.path.join(OUT_DIR, "rd_scale_contours.gpkg")})["OUTPUT"]
cl = QgsVectorLayer(cont, "rd_scale_contours", "ogr"); proj.addMapLayer(cl)
zero = processing.run("native:extractbyexpression", {
    "INPUT": cl, "EXPRESSION": "abs(\"cm_km\") < 0.001",
    "OUTPUT": os.path.join(OUT_DIR, "rd_perfect_circle.gpkg")})["OUTPUT"]
zl = QgsVectorLayer(zero, "rd_perfect_circle", "ogr"); proj.addMapLayer(zl)

# ------------------------------------------------------------------ points of interest
def k_at(x, y):
    try:
        lo, la = rd(x, y, inverse=True)
        return float(rd.get_factors(lo, la).parallel_scale)
    except Exception:
        R = 6382644.571
        return K0 + ((x - X0) ** 2 + (y - Y0) ** 2) / (4 * K0 * R ** 2)

POI = [("Amersfoort (origin)", 155000, 463000), ("Cadzand", 13500, 381500),
       ("Eemshaven", 254500, 607500), ("Vaals", 200500, 307500),
       ("Den Helder", 113000, 553000), ("Delft", 84500, 447000),
       ("Schiermonnikoog", 206000, 609000), ("Zwolle", 203000, 502500)]
pl = QgsVectorLayer("Point?crs=EPSG:28992", "rd_points", "memory")
pp = pl.dataProvider()
pp.addAttributes([QgsField("name", QVariant.String), QgsField("cm_km", QVariant.Double),
                  QgsField("dist_km", QVariant.Double)])
pl.updateFields()
print("scale error  (positive = map distances too long)")
for n, x, y in POI:
    v = (k_at(x, y) - 1) * 1e5
    dist = math.hypot(x - X0, y - Y0) / 1000
    f = QgsFeature(pl.fields()); f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
    f.setAttributes([n, round(v, 1), round(dist, 1)]); pp.addFeatures([f])
    print(f"  {n:22s} {v:+6.1f} cm/km   ({dist:5.1f} km from Amersfoort)")
proj.addMapLayer(pl)

# radius of the perfect circle (along each axis, from the grid)
row = cm_km[np.argmin(abs(ys - Y0))]
east = xs[(xs > X0) & (row >= 0)][0] if ((xs > X0) & (row >= 0)).any() else None
print(f"\nmethod: {method}")
print(f"min {cm_km.min():+.1f} cm/km   max inside grid {cm_km.max():+.1f} cm/km")
if east is not None:
    print(f"perfect circle radius ≈ {(east - X0) / 1000:.0f} km")
