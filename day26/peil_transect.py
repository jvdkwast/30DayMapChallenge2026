"""
Day 26 – Water: sample the water-level raster along a transect -> CSV for the poster.
Run in the QGIS Python console. Draw or define the line yourself (see START / END),
or set LINE_LAYER to a line layer in your project.
"""
import os, math
from qgis.core import QgsProject, QgsRaster, QgsPointXY, QgsGeometry

RASTER = "peil_zh"                      # layer name of the water-level raster
LINE_LAYER = None                       # e.g. "transect" (first feature is used); None = use START/END
START, END = (73500, 451000), (110500, 446000)   # RD: Kijkduin (dunes) -> Zuidplaspolder -> Gouda/Krimpenerwaard
STEP = 25                               # m between samples
OUT = os.path.expanduser("~/30DayMapChallenge2026/Day26/peil_transect.csv")

proj = QgsProject.instance()
rl = proj.mapLayersByName(RASTER)[0]
if LINE_LAYER:
    geom = next(proj.mapLayersByName(LINE_LAYER)[0].getFeatures()).geometry()
else:
    geom = QgsGeometry.fromPolylineXY([QgsPointXY(*START), QgsPointXY(*END)])

L = geom.length()
prov = rl.dataProvider()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
n_ok = 0
with open(OUT, "w") as f:
    f.write("dist_m,x,y,peil\n")
    d = 0.0
    while d <= L:
        p = geom.interpolate(d).asPoint()
        v, ok = prov.sample(QgsPointXY(p), 1)
        if ok and v is not None and v > -9000:
            f.write(f"{d:.0f},{p.x():.0f},{p.y():.0f},{v:.2f}\n"); n_ok += 1
        else:
            f.write(f"{d:.0f},{p.x():.0f},{p.y():.0f},\n")           # no level area (river, town gap)
        d += STEP
print(f"transect {L / 1000:.1f} km, {n_ok} samples with a level -> {OUT}")
