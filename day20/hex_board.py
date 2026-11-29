# Day 20 – Hexagons: turn the Netherlands into a hex board game ("Polder Pioneers")
# Run in the QGIS Python console. Needs the LGN land-use raster (25 m) loaded in the project.
#
# Output: memory layer "hex_board" (EPSG:28992) with per tile:
#   resource  – grain / dairy / flowers / wood / brick / sand / water / sea
#   share     – % of the tile covered by that resource (use it for the number badge)
#   second    – the runner-up resource (nice for tooltips or a small secondary icon)
#   land_pct  – % of the tile with LGN data (tiles with little data become 'sea')
# The console also prints which LGN codes were found but not mapped – check those!

import processing
from collections import defaultdict
from qgis.core import (QgsProject, QgsField, QgsFeature, QgsCoordinateReferenceSystem,
                       QgsVectorLayer)
from qgis.PyQt.QtCore import QVariant

LGN_LAYER = "LGN2022"          # name of the LGN raster layer in your project
HEX_SIZE = 9000                # hexagon spacing in metres (8000–10000 gives ~400–600 tiles)
MIN_LAND = 35                  # tiles with less LGN coverage than this (%) become 'sea'
ISLAND_MIN = 15                # % dry land that turns a sea tile into a land tile (Wadden islands)
DROP_INLAND_EDGE = True        # drop low-coverage tiles without salt water (land border)
BOUNDARY_LAYER = None          # optional: e.g. "Nederland" polygon layer to keep only tiles touching NL

# LGN2025 class codes -> resource (legend: LGN2025.qlr / .sld)
LGN_TO_RESOURCE = {
    # arable land
    2: "grain", 3: "grain", 4: "grain", 5: "grain", 6: "grain",
    # grassland
    1: "dairy", 45: "dairy", 47: "dairy",
    # horticulture: greenhouses, orchards, bulbs, tree and fruit nurseries
    8: "flowers", 9: "flowers", 10: "flowers", 61: "flowers", 62: "flowers",
    # forest and tall shrubs
    11: "wood", 12: "wood", 20: "wood", 22: "wood", 40: "wood", 43: "wood",
    331: "wood", 332: "wood", 333: "wood",
    # built-up
    18: "brick", 19: "brick", 23: "brick", 26: "brick", 28: "brick",
    # salt marsh, beach, dunes, heath, bog and low shrubs
    30: "sand", 31: "sand", 32: "sand", 33: "sand", 34: "sand", 35: "sand", 36: "sand",
    37: "sand", 38: "sand", 39: "sand", 46: "sand", 321: "sand", 323: "sand",
    # fresh water and wetland = "water"; salt water (17: Wadden, Zeeland, North Sea) = "sea"
    16: "water", 17: "sea", 41: "water", 42: "water", 322: "water",
}
# Classes that don't say anything about the 'resource' of a tile: they are left out of the
# dominance calculation (but still count as land for land_pct)
IGNORE = {
    251,  # main roads and railways
    252,  # semi-paved roads, cycle paths, other infrastructure
    253,  # narrow roads
    27,   # other land use in rural areas (farmyards, plots)
    29,   # solar parks (never dominant at this tile size)
}

proj = QgsProject.instance()
lgn = proj.mapLayersByName(LGN_LAYER)[0]
crs = QgsCoordinateReferenceSystem("EPSG:28992")

# 1. hexagon grid over the raster extent
grid = processing.run("native:creategrid", {
    "TYPE": 4, "EXTENT": lgn.extent(), "HSPACING": HEX_SIZE, "VSPACING": HEX_SIZE,
    "CRS": crs, "OUTPUT": "memory:"})["OUTPUT"]
if BOUNDARY_LAYER:
    nl = proj.mapLayersByName(BOUNDARY_LAYER)[0]
    grid = processing.run("native:extractbylocation", {
        "INPUT": grid, "PREDICATE": [0], "INTERSECT": nl, "OUTPUT": "memory:"})["OUTPUT"]
print("tiles:", grid.featureCount())

# 2. count raster cells per class per tile (fields HISTO_<code>, plus HISTO_NODATA)
hist = processing.run("native:zonalhistogram", {
    "INPUT_RASTER": lgn, "RASTER_BAND": 1, "INPUT_VECTOR": grid,
    "COLUMN_PREFIX": "HISTO_", "OUTPUT": "memory:"})["OUTPUT"]

codes = {}
for f in hist.fields():
    n = f.name()
    if n.startswith("HISTO_") and n[6:].lstrip("-").isdigit():
        codes[n] = int(n[6:])
nodata_field = "HISTO_NODATA" if hist.fields().indexOf("HISTO_NODATA") >= 0 else None

# 3. dominant resource per tile
out = QgsVectorLayer("Polygon?crs=EPSG:28992", "hex_board", "memory")
pr = out.dataProvider()
pr.addAttributes([QgsField("tile_id", QVariant.Int), QgsField("resource", QVariant.String),
                  QgsField("share", QVariant.Int), QgsField("second", QVariant.String),
                  QgsField("land_pct", QVariant.Int)])
out.updateFields()

unmapped = defaultdict(int)
counts_total = defaultdict(int)
feats = []
for i, f in enumerate(hist.getFeatures()):
    per_res = defaultdict(float)
    for fld, code in codes.items():
        v = f[fld] or 0
        if not v:
            continue
        res = LGN_TO_RESOURCE.get(code)
        if res is None:
            if code not in IGNORE:
                unmapped[code] += v
            continue
        per_res[res] += v
    land = sum(per_res.values())
    nodata = (f[nodata_field] or 0) if nodata_field else 0
    total = land + nodata + sum(f[fld] or 0 for fld, c in codes.items() if c not in LGN_TO_RESOURCE)
    land_pct = round(100 * (total - nodata) / total) if total else 0
    salt = per_res.get("sea", 0)
    if land_pct < MIN_LAND or not per_res:
        if salt == 0 and DROP_INLAND_EDGE:
            continue                      # border tile over Germany/Belgium: leave it out
        resource, share, second = "sea", 100 - land_pct, ""
    else:
        ranked = sorted(per_res.items(), key=lambda kv: kv[1], reverse=True)
        resource = ranked[0][0]
        share = round(100 * ranked[0][1] / land)
        second = ranked[1][0] if len(ranked) > 1 else ""
        if resource == "sea":
            # island rule: a sea tile with enough dry land becomes a land tile
            # (Wadden islands, Zeeland, coastal strip); dominance is then judged
            # on the land part only
            dry = {r: v for r, v in per_res.items() if r not in ("sea", "water")}
            dry_cells = sum(dry.values())
            if total and 100 * dry_cells / total >= ISLAND_MIN:
                ranked = sorted(dry.items(), key=lambda kv: kv[1], reverse=True)
                resource = ranked[0][0]
                share = round(100 * ranked[0][1] / dry_cells)
                second = ranked[1][0] if len(ranked) > 1 else ""
            else:
                second = ""
    counts_total[resource] += 1
    nf = out.fields()
    g = QgsFeature(nf); g.setGeometry(f.geometry())
    g.setAttributes([i + 1, resource, share, second, land_pct])
    feats.append(g)
pr.addFeatures(feats)
out.updateExtents()
proj.addMapLayer(out)

print("tiles per resource:", dict(sorted(counts_total.items(), key=lambda kv: -kv[1])))
if unmapped:
    print("LGN codes found but NOT mapped (cells):",
          dict(sorted(unmapped.items(), key=lambda kv: -kv[1])))
    print("-> add them to LGN_TO_RESOURCE and run again")
