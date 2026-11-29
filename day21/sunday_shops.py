"""
Day 21 – OpenStreetMap: "Closed on Sunday"
Share of shops that open on Sunday, read from the OSM opening_hours tag.

Run in the QGIS Python console. Steps:
  1. downloads all shops with opening_hours in the Netherlands from Overpass (cached to CACHE_FILE)
  2. parses opening_hours -> sunday = open / some / closed
  3. clips to the country boundary and aggregates per hexagon (or per municipality)
  4. styles the result: % of shops open every Sunday

Output layers:
  shops_sunday   – points with fields name, shop, opening_hours, sunday
  sunday_areas   – polygons with n_shops, n_open, n_some, n_closed, pct_open, pct_some
"""
import os, re, csv, json, urllib.request, urllib.parse
from collections import Counter
from qgis.core import (
    QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY, QgsField,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsSpatialIndex,
    QgsGraduatedSymbolRenderer, QgsRendererRange, QgsFillSymbol,
    QgsMarkerSymbol, QgsCategorizedSymbolRenderer, QgsRendererCategory,
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor
import processing

# ------------------------------------------------------------------ settings
CACHE_FILE     = os.path.expanduser("~/30DayMapChallenge2026/Day21/nl_shops_opening_hours.tsv")
BOUNDARY_LAYER = "Nederland"       # CBS country boundary layer in your project (same as Day 20)
AGG_LAYER      = None              # None = hexagons; or e.g. "gemeenten" (CBS municipalities)
AGG_NAME_FIELD = "statnaam"        # name field of AGG_LAYER (for the top/bottom lists)
HEX_SIZE       = 7000              # hexagon spacing in metres
MIN_SHOPS      = 10                # areas with fewer tagged shops get no value (grey)
BBOX           = (50.70, 3.30, 53.60, 7.25)   # south, west, north, east (clipped to boundary later)
OVERPASS       = "https://overpass-api.de/api/interpreter"

import re

DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
WD = r"(?:Mo|Tu|We|Th|Fr|Sa|Su|PH|SH)(?:\[[^\]]*\])?(?:\s*-\s*(?:Mo|Tu|We|Th|Fr|Sa|Su)(?:\[[^\]]*\])?)?"
SEL = re.compile(rf"^\s*({WD}(?:\s*,\s*{WD})*)(?=\s|$|:)")
MONTHS = re.compile(r"^\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|\d{4}|week|easter)\b", re.I)
TIME = re.compile(r"\d{1,2}:\d{2}")


def _days(selector):
    """-> (set of weekday indices, True if Sunday is only some Sundays e.g. Su[1])"""
    days, partial = set(), False
    for tok in re.findall(WD, selector):
        if tok.startswith(("PH", "SH")):
            continue
        m = re.match(r"(Mo|Tu|We|Th|Fr|Sa|Su)(\[[^\]]*\])?(?:\s*-\s*(Mo|Tu|We|Th|Fr|Sa|Su)(\[[^\]]*\])?)?", tok)
        if not m:
            continue
        a, ra, b = DAYS.index(m.group(1)), m.group(2), m.group(3)
        if b is None:
            if ra and a == 6:
                partial = True
            else:
                days.add(a)
        else:
            e = DAYS.index(b)
            i = a
            while True:
                days.add(i)
                if i == e:
                    break
                i = (i + 1) % 7
    return days, partial


def sunday_status(oh):
    """'open' (every Sunday), 'some' (some Sundays, e.g. koopzondag Su[1] or Dec Su),
    'closed', or None when the value can't be read."""
    if not oh:
        return None
    oh = re.sub(r'"[^"]*"', "", oh).strip()           # drop comments
    if not oh:
        return None
    if oh.replace(" ", "") in ("24/7",):
        return "open"
    if oh.lower() in ("closed", "off"):
        return "closed"
    state = [None] * 7
    some = False
    rules = []
    for part in re.split(r";|\|\|", oh):
        rules += re.split(r"(?<=\d)\s*,\s*(?=(?:Mo|Tu|We|Th|Fr|Sa|Su|PH)\b)", part)
    parsed_any = False
    for r in rules:
        r = r.strip()
        if not r:
            continue
        closed = bool(re.search(r"\b(off|closed)\b", r, re.I))
        if MONTHS.match(r):                       # seasonal / date exception
            if re.search(r"\bSu\b", r) and not closed:
                some = True
            parsed_any = True
            continue
        m = SEL.match(r)
        if m:
            days, partial = _days(m.group(1))
            rest = r[m.end():]
        elif TIME.match(r) or r.startswith("24/7"):
            days, partial, rest = set(range(7)), False, r
        else:
            continue
        opened = (not closed) and (bool(TIME.search(rest)) or "24/7" in rest or rest.strip() == "")
        if partial and opened:
            some = True
        if not days:
            parsed_any = parsed_any or partial
            continue
        parsed_any = True
        for d in days:
            state[d] = "open" if opened else "closed"
    if not parsed_any:
        return None
    if state[6] == "open":
        return "open"
    return "some" if some else "closed"



# ------------------------------------------------------------------ 1. download (cached)
def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    req = urllib.request.Request(OVERPASS, data=data,
                                 headers={"User-Agent": "QGIS 30DayMapChallenge Day21"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return r.read().decode("utf-8")

s, w, n, e = BBOX
if not os.path.exists(CACHE_FILE):
    os.makedirs(os.path.dirname(CACHE_FILE), exist_ok=True)
    print("Downloading shops with opening_hours from Overpass (can take a few minutes)…")
    q = f"""[out:csv(::type,::id,::lat,::lon,shop,name,opening_hours;true;"\\t")][timeout:900];
nwr["shop"]["opening_hours"]({s},{w},{n},{e});
out center;"""
    txt = overpass(q)
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        f.write(txt)
else:
    print("Using cached", CACHE_FILE)

# coverage: how many shops are there at all (with or without opening_hours)?
COUNT_FILE = CACHE_FILE.replace(".tsv", "_count.txt")
if not os.path.exists(COUNT_FILE):
    q = f"""[out:csv(::count;false)][timeout:600];
nwr["shop"]({s},{w},{n},{e});
out count;"""
    with open(COUNT_FILE, "w") as f:
        f.write(overpass(q).strip())

# ------------------------------------------------------------------ 2. points + parse
proj = QgsProject.instance()
rd = QgsCoordinateReferenceSystem("EPSG:28992")
tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), rd, proj)

pts = QgsVectorLayer("Point?crs=EPSG:28992", "shops_sunday", "memory")
pr = pts.dataProvider()
pr.addAttributes([QgsField("osm_id", QVariant.String), QgsField("name", QVariant.String),
                  QgsField("shop", QVariant.String), QgsField("opening_hours", QVariant.String),
                  QgsField("sunday", QVariant.String)])
pts.updateFields()

feats, unread, unread_vals = [], 0, Counter()
with open(CACHE_FILE, encoding="utf-8") as f:
    rd_csv = csv.reader(f, delimiter="\t", quotechar='"')   # Overpass quotes values with ; or ,
    header = next(rd_csv)
    for p in rd_csv:
        if len(p) < 7 or not p[2] or not p[3]:
            continue
        status = sunday_status(p[6])
        if status is None:
            unread += 1
            unread_vals[p[6]] += 1
            continue
        g = QgsGeometry.fromPointXY(tr.transform(QgsPointXY(float(p[3]), float(p[2]))))
        ft = QgsFeature(pts.fields()); ft.setGeometry(g)
        ft.setAttributes([f"{p[0][0]}{p[1]}", p[5], p[4], p[6], status])
        feats.append(ft)
pr.addFeatures(feats); pts.updateExtents()

# keep only shops inside the Netherlands
nl = proj.mapLayersByName(BOUNDARY_LAYER)[0]
pts = processing.run("native:extractbylocation", {
    "INPUT": pts, "PREDICATE": [6], "INTERSECT": nl, "OUTPUT": "memory:shops_sunday"})["OUTPUT"]
pts.setName("shops_sunday")

# ------------------------------------------------------------------ 3. aggregate
if AGG_LAYER:
    src = proj.mapLayersByName(AGG_LAYER)[0]
    areas = processing.run("native:reprojectlayer", {"INPUT": src, "TARGET_CRS": rd,
                                                     "OUTPUT": "memory:"})["OUTPUT"]
else:
    grid = processing.run("native:creategrid", {
        "TYPE": 4, "EXTENT": nl.extent(), "HSPACING": HEX_SIZE, "VSPACING": HEX_SIZE,
        "CRS": rd, "OUTPUT": "memory:"})["OUTPUT"]
    areas = processing.run("native:extractbylocation", {
        "INPUT": grid, "PREDICATE": [0], "INTERSECT": nl, "OUTPUT": "memory:"})["OUTPUT"]

idx = QgsSpatialIndex(areas.getFeatures())
geoms = {f.id(): f.geometry() for f in areas.getFeatures()}
cnt = {fid: {"open": 0, "some": 0, "closed": 0} for fid in geoms}
for f in pts.getFeatures():
    pt = f.geometry()
    for fid in idx.intersects(pt.boundingBox()):
        if geoms[fid].contains(pt):
            cnt[fid][f["sunday"]] += 1
            break

out = QgsVectorLayer("Polygon?crs=EPSG:28992", "sunday_areas", "memory")
op = out.dataProvider()
src_fields = [fl for fl in areas.fields()] if AGG_LAYER else []
op.addAttributes(src_fields + [
    QgsField("n_shops", QVariant.Int), QgsField("n_open", QVariant.Int),
    QgsField("n_some", QVariant.Int), QgsField("n_closed", QVariant.Int),
    QgsField("pct_open", QVariant.Double), QgsField("pct_some", QVariant.Double)])
out.updateFields()
new = []
for f in areas.getFeatures():
    c = cnt[f.id()]; nshop = sum(c.values())
    ok = nshop >= MIN_SHOPS
    attrs = (f.attributes() if AGG_LAYER else []) + [
        nshop, c["open"], c["some"], c["closed"],
        round(100 * c["open"] / nshop, 1) if ok else None,
        round(100 * c["some"] / nshop, 1) if ok else None]
    g = QgsFeature(out.fields()); g.setGeometry(f.geometry()); g.setAttributes(attrs)
    new.append(g)
op.addFeatures(new); out.updateExtents()

# ------------------------------------------------------------------ 4. style
RAMP = [  # (lower, upper, colour, label)  – dark = Sunday rest, bright = open
    (0, 15,   "#1b2140", "under 15 %"),
    (15, 25,  "#3d3f6e", "15–25 %"),
    (25, 35,  "#76598d", "25–35 %"),
    (35, 45,  "#b9738a", "35–45 %"),
    (45, 60,  "#ea9a6a", "45–60 %"),
    (60, 101, "#ffd35c", "60 % or more"),
]
ranges = []
for lo, hi, col, lab in RAMP:
    sym = QgsFillSymbol.createSimple({"color": col, "outline_color": "#f6f1e7",
                                      "outline_width": "0.15"})
    ranges.append(QgsRendererRange(lo, hi, sym, lab))
ren = QgsGraduatedSymbolRenderer("pct_open", ranges)
nod = QgsFillSymbol.createSimple({"color": "#d9d4cb", "outline_color": "#f6f1e7", "outline_width": "0.15"})
ren.setSourceSymbol(nod)
out.setRenderer(ren)
proj.addMapLayer(out)

cat = QgsCategorizedSymbolRenderer("sunday", [
    QgsRendererCategory("open",   QgsMarkerSymbol.createSimple({"color": "#ffd35c", "size": "1.2", "outline_style": "no"}), "open every Sunday"),
    QgsRendererCategory("some",   QgsMarkerSymbol.createSimple({"color": "#ea9a6a", "size": "1.2", "outline_style": "no"}), "some Sundays"),
    QgsRendererCategory("closed", QgsMarkerSymbol.createSimple({"color": "#1b2140", "size": "1.2", "outline_style": "no"}), "closed on Sunday"),
])
pts.setRenderer(cat)
proj.addMapLayer(pts)
proj.layerTreeRoot().findLayer(pts.id()).setItemVisibilityChecked(False)

# ------------------------------------------------------------------ report
tot = {"open": 0, "some": 0, "closed": 0}
for c in cnt.values():
    for k in tot: tot[k] += c[k]
N = sum(tot.values())
try:
    all_shops = int(open(COUNT_FILE).read().split()[-1])
except Exception:
    all_shops = None
print(f"shops with readable opening_hours in NL: {N}  (unreadable values skipped: {unread})")
print("most common unreadable values:")
for v, c in unread_vals.most_common(40):
    print(f"  {c:6d}  {v!r}")
with open(CACHE_FILE.replace(".tsv", "_unreadable.txt"), "w", encoding="utf-8") as fu:
    for v, c in unread_vals.most_common():
        fu.write(f"{c}\t{v}\n")
if all_shops:
    print(f"all shops in the bounding box (incl. border strip): {all_shops}  -> tagged ≈ {100*N/all_shops:.0f} %")
print("open every Sunday: {:.1f} %   some Sundays: {:.1f} %   closed: {:.1f} %".format(
    *(100 * tot[k] / N for k in ("open", "some", "closed"))))
def num(v):
    return v if isinstance(v, (int, float)) else None
vals = sorted(v for v in (num(f["pct_open"]) for f in out.getFeatures()) if v is not None)
print(f"areas with a value: {len(vals)} of {out.featureCount()};  median pct_open: {vals[len(vals)//2]:.0f} %")
print("pct_open percentiles (10..90):", [round(vals[int(q / 100 * (len(vals) - 1))]) for q in range(10, 100, 10)])
names_ = out.fields().names()
if AGG_LAYER and AGG_NAME_FIELD not in names_:
    cand = [n for n in names_ if n.lower() in ("statnaam", "naam", "gemeentenaam", "name", "gm_naam")]
    print(f"field '{AGG_NAME_FIELD}' not found; fields are: {names_}")
    AGG_NAME_FIELD = cand[0] if cand else AGG_NAME_FIELD
if AGG_LAYER and AGG_NAME_FIELD in names_:
    rows = sorted((f["pct_open"], f[AGG_NAME_FIELD], f["n_shops"]) for f in out.getFeatures() if num(f["pct_open"]) is not None)
    print("most closed:", [(n, p, s) for p, n, s in rows[:10]])
    print("most open:  ", [(n, p, s) for p, n, s in rows[-10:]])
