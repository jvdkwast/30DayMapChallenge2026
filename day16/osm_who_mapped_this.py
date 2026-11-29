# Day 16 – Collaborative map: "Who mapped this?"
# For a hexagon grid over the current map extent, ask the ohsome API (OSM full history,
# HeiGIT) per cell:
#   n_users  – number of different OSM contributors who ever edited mapped features here
#   n_edits  – total number of edits (contributions)
#   n_now    – number of mapped features today
#   year50   – year in which the cell reached half of today's features ("the year it was mapped")
#   peak     – year with the most edits
# Only counts – no user names are requested or stored.
# Run in the QGIS Python console with the map zoomed to your area (a few km wide).

import json, urllib.request, urllib.parse
from datetime import date
import processing
from qgis.core import (QgsProject, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsField, QgsVectorLayer, QgsJsonUtils)
from qgis.PyQt.QtCore import QVariant
from qgis.utils import iface

CELL = 150            # hexagon size in metres (vertex spacing); 100–250 m works well for a city centre
GRID_CRS = "EPSG:28992"
FILTER = ("building=* or highway=* or landuse=* or natural=* or leisure=* or amenity=* "
          "or shop=* or waterway=* or barrier=* or man_made=*")
API = "https://api.ohsome.org/v1"
OUT = None            # e.g. r"E:/30DayMapChallenge2026/Day16/osm_history.gpkg" to save to disk

def post(endpoint, **params):
    data = urllib.parse.urlencode({k: v for k, v in params.items() if v}).encode()
    req = urllib.request.Request(API + endpoint, data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode())

# --- 1. hexagon grid over the current map extent ------------------------------------------
proj = QgsProject.instance()
canvas = iface.mapCanvas()
xf = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(),
                            QgsCoordinateReferenceSystem(GRID_CRS), proj)
ext = xf.transformBoundingBox(canvas.extent())
grid = processing.run("native:creategrid", {
    "TYPE": 4, "EXTENT": ext, "HSPACING": CELL, "VSPACING": CELL,
    "CRS": QgsCoordinateReferenceSystem(GRID_CRS), "OUTPUT": "memory:"})["OUTPUT"]
print("cells:", grid.featureCount())

# --- 2. grid as GeoJSON in WGS84 for the API (feature id = cell id) -----------------------
to4326 = QgsCoordinateTransform(grid.crs(), QgsCoordinateReferenceSystem("EPSG:4326"), proj)
feats = []
for f in grid.getFeatures():
    g = f.geometry(); g.transform(to4326)
    feats.append({"type": "Feature", "id": str(f.id()), "properties": {},
                  "geometry": json.loads(g.asJson(7))})
bpolys = json.dumps({"type": "FeatureCollection", "features": feats})

# --- 3. time range from the API metadata ----------------------------------------------------
meta = json.loads(urllib.request.urlopen(API + "/metadata", timeout=60).read().decode())
end = meta["extractRegion"]["temporalExtent"]["toTimestamp"][:10]
start = "2008-01-01"
years = list(range(2008, int(end[:4]) + 1))
yearly = ",".join([f"{y}-01-01" for y in years] + [end])
print("OSM history until", end)

# --- 4. queries -----------------------------------------------------------------------------
users = post("/users/count/groupBy/boundary", bpolys=bpolys, filter=FILTER, time=f"{start},{end}")
contr = post("/contributions/count/groupBy/boundary", bpolys=bpolys, filter=FILTER, time=yearly)
elems = post("/elements/count/groupBy/boundary", bpolys=bpolys, filter=FILTER, time=yearly)

def by_cell(res): return {g["groupByObject"]: g["result"] for g in res["groupByResult"]}
U, C, E = by_cell(users), by_cell(contr), by_cell(elems)

# --- 5. write results to the grid -----------------------------------------------------------
pr = grid.dataProvider()
pr.addAttributes([QgsField("n_users", QVariant.Int), QgsField("n_edits", QVariant.Int),
                  QgsField("n_now", QVariant.Int), QgsField("year50", QVariant.Int),
                  QgsField("peak", QVariant.Int)])
grid.updateFields()
idx = {n: grid.fields().indexOf(n) for n in ("n_users", "n_edits", "n_now", "year50", "peak")}
changes = {}
for f in grid.getFeatures():
    k = str(f.id())
    n_users = int(U.get(k, [{"value": 0}])[0]["value"])
    cser = [r["value"] for r in C.get(k, [])]              # edits per interval (year)
    eser = [r["value"] for r in E.get(k, [])]              # features at each 1 January (+ end)
    n_now = int(eser[-1]) if eser else 0
    year50 = next((years[i] for i, v in enumerate(eser[:len(years)]) if n_now and v >= 0.5 * n_now), None)
    if n_now and year50 is None: year50 = int(end[:4])
    peak = years[max(range(len(cser)), key=lambda i: cser[i])] if cser and max(cser) > 0 else None
    changes[f.id()] = {idx["n_users"]: n_users, idx["n_edits"]: int(sum(cser)),
                       idx["n_now"]: n_now, idx["year50"]: year50, idx["peak"]: peak}
pr.changeAttributeValues(changes)
grid.setName("osm_who_mapped_this")

if OUT:
    processing.run("native:savefeatures", {"INPUT": grid, "OUTPUT": OUT})
    grid = QgsVectorLayer(OUT, "osm_who_mapped_this", "ogr")
proj.addMapLayer(grid)
tot = sum(v[idx["n_edits"]] for v in changes.values())
print(f"done – {len(changes)} cells, {tot:,} edits in total")
print("max contributors in one cell:", max(v[idx['n_users']] for v in changes.values()))
