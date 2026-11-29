# Day 13 – trace Rhine and Meuse from the Dutch border gauges to the sea
# Run in the QGIS Python console. Output: memory layer "downstream_NL".
# v2: ignores any filter (subset string) on the river layer + prints diagnostics
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry,
                       QgsPointXY, QgsRectangle, QgsFeatureRequest,
                       QgsCoordinateTransform, QgsCoordinateReferenceSystem)

RIVERS_LAYER = "HydroRIVERS_v10_eu"
# Optional: full path to the original file if the layer above is a clipped copy
RIVERS_SOURCE = ""   # e.g. r"E:/data/HydroRIVERS_v10_eu_shp/HydroRIVERS_v10_eu.shp"
GAUGES = {"Rhine": (6.110, 51.862),   # Lobith
          "Meuse": (5.718, 50.775)}   # Eijsden

# --- open the rivers WITHOUT any filter --------------------------------------
lyr = QgsProject.instance().mapLayersByName(RIVERS_LAYER)[0]
print("Filter on layer:", repr(lyr.subsetString()))
src = RIVERS_SOURCE or lyr.source().split("|subset=")[0]
riv = QgsVectorLayer(src, "rivers_unfiltered",
                     "ogr" if RIVERS_SOURCE else lyr.providerType())
riv.setSubsetString("")
print("Source:", src, "| valid:", riv.isValid(),
      "| features:", riv.featureCount())

crs = riv.crs()
xf = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), crs,
                            QgsProject.instance())
tol = 0.02 if crs.isGeographic() else 2000

box = xf.transformBoundingBox(QgsRectangle(2.0, 50.3, 8.0, 54.0))
segs = {int(f["HYRIV_ID"]): f for f in
        riv.getFeatures(QgsFeatureRequest().setFilterRect(box))}
print("Segments in delta box:", len(segs))

out = QgsVectorLayer(
    f"LineString?crs={crs.authid()}"
    "&field=river:string&field=HYRIV_ID:integer"
    "&field=DIS_AV_CMS:double&field=DIS_START:double&field=UPLAND_SKM:double",
    "downstream_NL", "memory")
pr = out.dataProvider()

for name, (lon, lat) in GAUGES.items():
    pt = QgsGeometry.fromPointXY(xf.transform(QgsPointXY(lon, lat)))
    near = [f for f in segs.values() if f.geometry().distance(pt) < tol]
    if not near:
        print(f"{name}: no segment near gauge – increase tol")
        continue
    cur = max(near, key=lambda f: f["UPLAND_SKM"])
    print(f"{name}: start HYRIV_ID {cur['HYRIV_ID']}, "
          f"{cur['DIS_AV_CMS']:.0f} m³/s, NEXT_DOWN {cur['NEXT_DOWN']}")
    n, seen = 0, set()
    while cur is not None and int(cur["HYRIV_ID"]) not in seen:
        seen.add(int(cur["HYRIV_ID"]))
        q = cur["DIS_AV_CMS"]
        g = QgsFeature(out.fields())
        g.setGeometry(cur.geometry())
        g.setAttributes([name, int(cur["HYRIV_ID"]), q, q, cur["UPLAND_SKM"]])
        pr.addFeature(g)
        n += 1
        nxt = int(cur["NEXT_DOWN"] or 0)
        if nxt and nxt not in segs:
            print(f"  stopped: NEXT_DOWN {nxt} not in delta box")
        cur = segs.get(nxt) if nxt else None
    print(f"  {n} segments to the sea, mouth discharge {q:.0f} m³/s")

out.updateExtents()
QgsProject.instance().addMapLayer(out)
