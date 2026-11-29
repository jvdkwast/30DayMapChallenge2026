# Day 19 – Smell: draw "smell plumes" downwind of odour sources, weighted by the local wind climate.
# Run in the QGIS Python console with the merged odour-source layer selected (points or polygons).
#
# Input 1: active layer with a text field SMELL_FIELD (e.g. 'industry', 'sewage', 'waste', 'food')
# Input 2: KNMI hourly data for station 344 Rotterdam (uurgeg_344_2021-2030.txt)
# Output : memory layer "smell_plumes" (EPSG:28992) – one fading wedge per source and wind direction,
#          plus a printed wind rose (share of hours per 10° direction) for the poster.

import math
from collections import Counter
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY, QgsField,
                       QgsCoordinateTransform, QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QVariant
from qgis.utils import iface

KNMI_FILE = r"E:/30DayMapChallenge2026/Day19/uurgeg_344_2021-2030.txt"
YEARS = (2021, 2025)                # period for the wind climate (inclusive)
SMELL_FIELD = "smell"
# maximum plume length (m) for the most frequent wind direction, per smell category
LMAX = {"industry": 12000, "waste": 6000, "sewage": 3000, "food": 600}
LMAX_DEFAULT = 2000
RINGS = 20                          # fading steps along each plume
HALF_WIDTH = 6.0                    # half opening angle of a 10° wind sector, slightly wider to overlap
CRS = "EPSG:28992"

# ---- 1. wind climate from KNMI hourly data --------------------------------------------------
counts, total = Counter(), 0
with open(KNMI_FILE, encoding="latin-1") as fh:
    header = None
    for line in fh:
        if line.startswith("#"):
            if "YYYYMMDD" in line:
                header = [c.strip() for c in line.lstrip("# ").split(",")]
            continue
        if not header or not line.strip():
            continue
        row = dict(zip(header, [c.strip() for c in line.split(",")]))
        try:
            year = int(row["YYYYMMDD"][:4]); dd = int(row["DD"])
        except (KeyError, ValueError):
            continue
        if not (YEARS[0] <= year <= YEARS[1]):
            continue
        total += 1
        if 10 <= dd <= 360:                 # 0 = calm, 990 = variable -> no direction
            counts[dd % 360] += 1
share = {d: counts[d] / total for d in range(0, 360, 10)}   # wind FROM direction d
smax = max(share.values())
print(f"{total} hours {YEARS[0]}–{YEARS[1]}; most frequent wind from {max(share, key=share.get)}°")
print("WIND ROSE (from-direction : % of hours)")
print(", ".join(f"{d}:{100 * share[d]:.1f}" for d in range(0, 360, 10)))

# ---- 2. plumes ------------------------------------------------------------------------------
src = iface.activeLayer()
xf = QgsCoordinateTransform(src.crs(), QgsCoordinateReferenceSystem(CRS), QgsProject.instance())
out = QgsVectorLayer(f"Polygon?crs={CRS}", "smell_plumes", "memory")
pr = out.dataProvider()
pr.addAttributes([QgsField("name", QVariant.String), QgsField("smell", QVariant.String),
                  QgsField("dir_to", QVariant.Int), QgsField("share", QVariant.Double),
                  QgsField("ring", QVariant.Int), QgsField("rings", QVariant.Int)])
out.updateFields()

def wedge(c, r0, r1, a0, a1, step=1.0):
    n = max(2, int((a1 - a0) / step))
    angs = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    outer = [QgsPointXY(c.x() + r1 * math.sin(a), c.y() + r1 * math.cos(a)) for a in angs]
    inner = [QgsPointXY(c.x() + r0 * math.sin(a), c.y() + r0 * math.cos(a)) for a in reversed(angs)]
    ring = (outer + inner) if r0 > 0 else ([c] + outer)
    ring.append(ring[0])
    return QgsGeometry.fromPolygonXY([ring])

names = [f.name() for f in src.fields()]
nf = 0
for f in src.getFeatures():
    g = f.geometry()
    if g.isEmpty():
        continue
    g.transform(xf)
    c = g.centroid().asPoint()
    smell = str(f[SMELL_FIELD]) if SMELL_FIELD in names else "other"
    name = str(f["name"]) if "name" in names and f["name"] else ""
    L = LMAX.get(smell, LMAX_DEFAULT)
    for d_from in range(0, 360, 10):
        s = share[d_from]
        if s <= 0:
            continue
        d_to = (d_from + 180) % 360               # smell travels downwind
        R = L * s / smax
        for k in range(RINGS):
            feat = QgsFeature(out.fields())
            feat.setGeometry(wedge(c, R * k / RINGS, R * (k + 1) / RINGS, d_to - HALF_WIDTH, d_to + HALF_WIDTH))
            feat.setAttributes([name, smell, d_to, round(s, 4), k, RINGS])
            pr.addFeature(feat); nf += 1
out.updateExtents()
QgsProject.instance().addMapLayer(out)
print(f"smell_plumes: {nf} features from {src.featureCount()} sources")
