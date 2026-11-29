"""
Day 13 – Interactions: "Everybody's Downstream"
Traces everything upstream of the Dutch border gauges (Rhine at Lobith, Meuse at Eijsden)
with HydroBASINS level 12, selects the HydroRIVERS network in those basins, dissolves the
basins and calculates the share of each country in the catchment area.

Run in the QGIS Python console. Load first:
  - HydroBASINS Europe level 12   (hybas_eu_lev12_v1c)
  - HydroRIVERS Europe            (HydroRIVERS_v10_eu)
  - Country polygons              (e.g. the UN 'countries' layer, with fields name/iso3)
Then edit the settings below.
"""
from collections import defaultdict, deque
from qgis.core import (QgsProject, QgsFeatureRequest, QgsPointXY, QgsGeometry, QgsRectangle,
                       QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsVectorLayer,
                       QgsFeature, QgsField, QgsVectorFileWriter)
from qgis.PyQt.QtCore import QVariant
import processing

# ---------------- settings ----------------
BASINS_LAYER  = "hybas_eu_lev12_v1c"
RIVERS_LAYER  = "HydroRIVERS_v10_eu"
COUNTRY_LAYER = "countries"
COUNTRY_FIELD = "name"                     # or "iso3"
GAUGES = {                                 # lon, lat (WGS84)
    "Rhine (Lobith)": (6.110, 51.862),
    "Meuse (Eijsden)": (5.718, 50.775),
}
MODE = "upstream"          # "upstream" = only what drains to the gauge (water entering NL)
                           # "whole"    = whole basin incl. the Dutch delta (via MAIN_BAS)
OUT_GPKG = r"E:/30DayMapChallenge2026/Day13/everybodys_downstream.gpkg"   # or None
# ------------------------------------------

P = QgsProject.instance()
bas = P.mapLayersByName(BASINS_LAYER)[0]
riv = P.mapLayersByName(RIVERS_LAYER)[0]
cty = P.mapLayersByName(COUNTRY_LAYER)[0]
wgs = QgsCoordinateReferenceSystem("EPSG:4326")
laea = QgsCoordinateReferenceSystem("EPSG:3035")

# 1) basin topology: upstream lookup (NEXT_DOWN -> list of HYBAS_ID)
print("Reading basin topology …")
req = QgsFeatureRequest().setFlags(QgsFeatureRequest.NoGeometry).setSubsetOfAttributes(
    ["HYBAS_ID", "NEXT_DOWN", "MAIN_BAS"], bas.fields())
upstream = defaultdict(list); main_bas = {}
for f in bas.getFeatures(req):
    upstream[f["NEXT_DOWN"]].append(f["HYBAS_ID"]); main_bas[f["HYBAS_ID"]] = f["MAIN_BAS"]

def basin_at(lon, lat):
    pt = QgsGeometry.fromPointXY(QgsPointXY(lon, lat))
    pt.transform(QgsCoordinateTransform(wgs, bas.crs(), P))
    r = QgsRectangle(pt.asPoint(), pt.asPoint()); r.grow(0.0001)
    for f in bas.getFeatures(QgsFeatureRequest().setFilterRect(r)):
        if f.geometry().contains(pt):
            return f["HYBAS_ID"]
    raise RuntimeError(f"No basin found at {lon}, {lat}")

def trace_up(start):
    seen = {start}; q = deque([start])
    while q:
        b = q.popleft()
        for u in upstream.get(b, []):
            if u not in seen:
                seen.add(u); q.append(u)
    return seen

selected = {}          # river name -> set of HYBAS_IDs
for name, (lon, lat) in GAUGES.items():
    b0 = basin_at(lon, lat)
    if MODE == "whole":
        mb = main_bas[b0]; ids = {h for h, m in main_bas.items() if m == mb}
    else:
        ids = trace_up(b0)
    selected[name] = ids
    print(f"{name}: start basin {b0}, {len(ids)} level-12 basins")

# 2) dissolved catchments (one feature per river), in EPSG:3035
cat = QgsVectorLayer("MultiPolygon?crs=EPSG:3035", "catchments", "memory")
cat.dataProvider().addAttributes([QgsField("river", QVariant.String), QgsField("area_km2", QVariant.Double)])
cat.updateFields()
xf = QgsCoordinateTransform(bas.crs(), laea, P)
for name, ids in selected.items():
    geoms = []
    idlist = ",".join(str(i) for i in ids)
    for f in bas.getFeatures(QgsFeatureRequest().setFilterExpression(f'"HYBAS_ID" IN ({idlist})')):
        g = QgsGeometry(f.geometry()); g.transform(xf); geoms.append(g)
    u = QgsGeometry.unaryUnion(geoms)
    feat = QgsFeature(cat.fields()); feat.setGeometry(u); feat.setAttributes([name, round(u.area() / 1e6, 0)])
    cat.dataProvider().addFeature(feat)
cat.updateExtents(); P.addMapLayer(cat)

# 3) rivers inside the catchments (via HYBAS_L12), as a filtered layer
all_ids = set().union(*selected.values())
riv.setSubsetString(f'"HYBAS_L12" IN ({",".join(str(i) for i in all_ids)})')
print(f"HydroRIVERS filtered to {riv.featureCount()} segments")

# 4) share per country
cty3035 = processing.run("native:reprojectlayer", {"INPUT": cty, "TARGET_CRS": laea, "OUTPUT": "memory:"})["OUTPUT"]
cty3035 = processing.run("native:fixgeometries", {"INPUT": cty3035, "OUTPUT": "memory:"})["OUTPUT"]
inter = processing.run("native:intersection", {"INPUT": cat, "OVERLAY": cty3035,
        "OVERLAY_FIELDS": [COUNTRY_FIELD], "OUTPUT": "memory:catchment_by_country"})["OUTPUT"]
inter.dataProvider().addAttributes([QgsField("area_km2_c", QVariant.Double), QgsField("share_pct", QVariant.Double)])
inter.updateFields()
tot = {f["river"]: f["area_km2"] for f in cat.getFeatures()}
ia, isx = inter.fields().indexOf("area_km2_c"), inter.fields().indexOf("share_pct")
rows = []
inter.startEditing()
for f in inter.getFeatures():
    a = f.geometry().area() / 1e6
    s = 100 * a / tot[f["river"]]
    inter.changeAttributeValue(f.id(), ia, round(a, 0)); inter.changeAttributeValue(f.id(), isx, round(s, 1))
    rows.append((f["river"], f[COUNTRY_FIELD], a, s))
inter.commitChanges(); P.addMapLayer(inter)

print("\nShare of catchment area per country:")
for river in GAUGES:
    print(f"\n{river}  (total {tot[river]:,.0f} km²)")
    agg = defaultdict(float)
    for r, c, a, s in rows:
        if r == river: agg[c] += a
    for c, a in sorted(agg.items(), key=lambda x: -x[1]):
        print(f"  {c:<40} {a:>10,.0f} km²  {100*a/tot[river]:5.1f}%")

# 5) optional: save everything
if OUT_GPKG:
    opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"
    for lyr, lname in [(cat, "catchments"), (inter, "catchment_by_country")]:
        opts.layerName = lname
        opts.actionOnExistingFile = (QgsVectorFileWriter.CreateOrOverwriteLayer
                                     if lname != "catchments" else QgsVectorFileWriter.CreateOrOverwriteFile)
        QgsVectorFileWriter.writeAsVectorFormatV3(lyr, OUT_GPKG, P.transformContext(), opts)
    print(f"\nSaved to {OUT_GPKG}")
