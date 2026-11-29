"""
Day 12 – Power: place TenneT stations from the capaciteitskaart export on the map.
Run in the QGIS Python console after loading OSM substations with QuickOSM
(key=power, value=substation, in Netherlands). Edit the paths/layer name below.
"""
import csv, re, difflib
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsField, QgsGeometry,
                       QgsCoordinateTransform, QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QVariant
import processing

CSV_STATIONS = r"E:/30DayMapChallenge2026/Day12/tennetcongestie.csv"
CSV_REGIONS  = r"E:/30DayMapChallenge2026/Day12/tennetgebieden.csv"
OSM_LAYER    = "power_substation"        # name of the QuickOSM layer in the Layers panel
NL_LAYER     = "Nederland"               # country outline (for clipping the Voronoi cells)
MIN_SCORE    = 0.75                      # below this: listed as 'check by hand'

def norm(s):
    s = (s or "").lower()
    s = re.sub(r"\bstation\b|\bonderstation\b|\bschakelstation\b|\(cbl\)|tennet", " ", s)
    s = re.sub(r"\d+\s*/?\s*\d*\s*kv\b|\b\d{3}\b", " ", s)      # 150 kV, 110, 220/20
    s = s.replace("a/d", "aan den").replace("'s ", "s ").replace("’", "'")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

# --- OSM substations -> name lookup (centroids in RD New)
osm = QgsProject.instance().mapLayersByName(OSM_LAYER)[0]
rd = QgsCoordinateReferenceSystem("EPSG:28992")
xf = QgsCoordinateTransform(osm.crs(), rd, QgsProject.instance())
cands = {}
for f in osm.getFeatures():
    name = f["name"] if "name" in f.fields().names() else None
    if not name: continue
    g = QgsGeometry(f.geometry()); g.transform(xf)
    key = norm(name)
    # prefer TenneT-operated stations when names collide
    op = (f["operator"] if "operator" in f.fields().names() else "") or ""
    if key not in cands or "tennet" in str(op).lower():
        cands[key] = (name, g.centroid())

# --- region table (MW, year solved)
regions = {}
with open(CSV_REGIONS, encoding="utf-8-sig") as fh:
    for r in csv.DictReader(fh, delimiter=";"):
        regions[r["congestiegebied"].strip()] = r

def num(x):
    try: return float(str(x).replace(",", "."))
    except: return None

# --- output layer
out = QgsVectorLayer("Point?crs=EPSG:28992", "tennet_stations", "memory")
pr = out.dataProvider()
flds = [("tennet_id", QVariant.String), ("afname", QVariant.Int), ("opwek", QVariant.Int),
        ("gebied_afname", QVariant.String), ("gebied_opwek", QVariant.String),
        ("opgelost_afname", QVariant.Int), ("opgelost_opwek", QVariant.Int),
        ("osm_name", QVariant.String), ("score", QVariant.Double)]
pr.addAttributes([QgsField(n, t) for n, t in flds]); out.updateFields()

unmatched = []
with open(CSV_STATIONS, encoding="utf-8-sig") as fh:
    for r in csv.DictReader(fh, delimiter=";"):
        key = norm(r["tennet_id"])
        best = difflib.get_close_matches(key, cands.keys(), n=1, cutoff=0)
        score = difflib.SequenceMatcher(None, key, best[0]).ratio() if best else 0
        if not best or score < MIN_SCORE:
            unmatched.append((r["tennet_id"], best[0] if best else "", round(score, 2)))
            continue
        name, geom = cands[best[0]]
        ga, go = r["congestiegebied_afname"].strip(), r["congestiegebied_opwek"].strip()
        ya = num(regions.get(ga, {}).get("jaartal_opgelost_afname"))
        yo = num(regions.get(go, {}).get("jaartal_opgelost_invoeding"))
        f = QgsFeature(out.fields()); f.setGeometry(geom)
        f.setAttributes([r["tennet_id"], int(r["afname"]), int(r["opwek"]), ga, go,
                         int(ya) if ya else None, int(yo) if yo else None, name, round(score, 2)])
        pr.addFeature(f)
out.updateExtents(); QgsProject.instance().addMapLayer(out)
print(f"Matched: {out.featureCount()}  –  check by hand: {len(unmatched)}")
for u in unmatched: print("  ", u)

# --- approximate service areas: Voronoi cells around the stations, clipped to NL
vor = processing.run("native:voronoipolygons", {"INPUT": out, "BUFFER": 20, "OUTPUT": "memory:"})["OUTPUT"]
nl = QgsProject.instance().mapLayersByName(NL_LAYER)[0]
cells = processing.run("native:clip", {"INPUT": vor, "OVERLAY": nl, "OUTPUT": "memory:tennet_areas_approx"})["OUTPUT"]
QgsProject.instance().addMapLayer(cells)
print("Added 'tennet_areas_approx' (Voronoi cells – approximate service areas, not official boundaries)")
