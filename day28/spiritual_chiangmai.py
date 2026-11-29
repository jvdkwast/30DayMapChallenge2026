"""
Day 28 - Feeling  |  Spiritual places of Chiang Mai as glowing light sources

1. downloads spiritual places from OpenStreetMap (Overpass API)
     - places of worship of every religion, monasteries
     - shrines and spirit houses, sacred trees
     - "mind & wellness": meditation centres, yoga, reiki, tarot/astrology, esoteric shops
2. classifies them into categories (also when the religion tag is missing, using Thai/English names)
3. writes spiritual_places.gpkg (points, UTM 47N) and prints the counts per category
4. builds one glowing heatmap layer per category: black background, colour ramp
   transparent -> colour -> white, blending mode Addition ("one place = one light")

Run in the QGIS Python console (QGIS 3.30+ / 4.x).
"""
import os, json, re, urllib.request, urllib.parse
from collections import Counter
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsField, QgsFields, QgsGeometry, QgsPointXY,
                       QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsVectorFileWriter,
                       QgsHeatmapRenderer, QgsGradientColorRamp, QgsGradientStop, Qgis)
try:                                              # QGIS 3.38+ / 4.x (Qt6): QMetaType; older: QVariant
    from qgis.PyQt.QtCore import QMetaType
    STR = QMetaType.Type.QString
except Exception:
    from qgis.PyQt.QtCore import QVariant
    STR = QVariant.String
from qgis.PyQt.QtGui import QColor, QPainter

OUT_DIR = "E:/30DayMapChallenge2026/Day28"
BBOX    = (18.70, 98.90, 18.86, 99.08)          # S, W, N, E: Chiang Mai city incl. the foot of Doi Suthep
RADIUS  = 500                                    # m, glow radius of one place
MAX_VAL = {"buddhist": 6.0}                      # heatmap value at the top of the ramp, per category
MAX_DEF = 1.5                                    #   (1 = centre of one lone place); higher = calmer, less white
CENTER  = (18.7880, 98.9860)                     # lat, lon: centre of the old city (Wat Chedi Luang)
R_KM    = 7.5                                    # only places within this circle: the map becomes a mandala
BG      = "#05040a"
OVERPASS = "https://overpass-api.de/api/interpreter"

# category -> (colour, label for the legend); order = drawing order (first = bottom)
CATS = {
    "buddhist":  ("#ffb43a", "Buddhist temples"),
    "chinese":   ("#ff3b30", "Chinese shrines & temples"),
    "other":     ("#ff4fd8", "Other faiths: Hindu, Sikh & unspecified"),
    "christian": ("#7f6bff", "Churches"),
    "muslim":    ("#2fe37a", "Mosques"),
    "mind":      ("#36d6ff", "Mind & wellness: meditation, yoga, tarot"),
}
SHRINE_LABEL = "Shrines & spirit houses (few mapped in OSM)"

S, W, N, E = BBOX
bb = f"({S},{W},{N},{E})"
MIND_RE = "meditation|vipassana|yoga|reiki|tarot|astrolog|chakra|spiritual|mindfulness|สมาธิ|วิปัสสนา|วิปัสนา|โยคะ|ดูดวง"
query = f"""[out:json][timeout:180];
(
  nwr["amenity"="place_of_worship"]{bb};
  nwr["amenity"="monastery"]{bb};
  nwr["historic"="wayside_shrine"]{bb};
  nwr["man_made"="spirit_house"]{bb};
  nwr["natural"="tree"]["religion"]{bb};
  nwr["natural"="tree"]["denotation"~"religious|sacred"]{bb};
  nwr["shop"~"^(esoteric|psychic)$"]{bb};
  nwr["sport"="yoga"]{bb};
  nwr["amenity"~"^(meditation_centre|retreat)$"]{bb};
  nwr["name"~"{MIND_RE}",i]{bb};
  nwr["name:en"~"{MIND_RE}",i]{bb};
);
out center tags;"""

os.makedirs(OUT_DIR, exist_ok=True)
raw = os.path.join(OUT_DIR, "overpass_spiritual.json")
if not os.path.exists(raw):
    print("Querying Overpass ...")
    req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": query}).encode(),
                                 headers={"User-Agent": "30DayMapChallenge-QGIS-script"})
    open(raw, "wb").write(urllib.request.urlopen(req, timeout=240).read())
els = json.load(open(raw, encoding="utf-8"))["elements"]
print(f"{len(els)} OSM elements")

# ---------------------------------------------------------------- classification
REL = {"buddhist": "buddhist", "muslim": "muslim", "christian": "christian", "taoist": "chinese",
       "chinese_folk": "chinese", "confucian": "chinese", "shinto": "other", "hindu": "other", "sikh": "other"}
def classify(t):
    name = " ".join(t.get(k, "") for k in ("name", "name:en", "name:th")).strip()
    low = name.lower()
    rel = t.get("religion", "").lower()
    is_pow = t.get("amenity") in ("place_of_worship", "monastery")
    # 1. explicit small sacred places
    if t.get("historic") == "wayside_shrine" or t.get("man_made") == "spirit_house" or t.get("natural") == "tree":
        return "shrine"
    if t.get("place_of_worship") in ("shrine", "lararium") and rel in ("", "buddhist", "animist", "thai_folk"):
        return "shrine"
    # 2. religion tag
    if rel in REL and (is_pow or rel): return REL[rel]
    if rel and is_pow: return "other"
    # 3. names (Thai and English) for places of worship without a religion tag
    if is_pow:
        if re.search(MIND_RE, low + " " + name, re.I): return "mind"            # meditation centres
        if "kingdom hall" in low or "jehovah" in low or "christian" in low or "คริสต" in name: return "christian"
        if "จีน" in name: return "chinese"
        if low.startswith("wat ") or "วัด" in name or "temple" in low and "chinese" not in low: return "buddhist"
        if "ศาลเจ้า" in name or "chinese" in low or "joss" in low: return "chinese"
        if "มัสยิด" in name or "mosque" in low or "masjid" in low: return "muslim"
        if "โบสถ์คริสต์" in name or "church" in low or "คริสตจักร" in name or "chapel" in low: return "christian"
        if "ศาล" in name or "shrine" in low: return "shrine"
        if "gurdwara" in low: return "other"
        if "hindu" in low or "devi" in low or "mandir" in low: return "other"
        return "other"                                    # foundations without a clear cue, unnamed places
    # 4. everything else came in through the mind & wellness part of the query
    if t.get("sport") == "yoga" or t.get("shop") in ("esoteric", "psychic") or re.search(MIND_RE, low + name, re.I):
        return "mind"
    return "unknown"

wgs = QgsCoordinateReferenceSystem("EPSG:4326"); utm = QgsCoordinateReferenceSystem("EPSG:32647")
tr = QgsCoordinateTransform(wgs, utm, QgsProject.instance())
CPT = tr.transform(QgsPointXY(CENTER[1], CENTER[0]))
rows, seen = [], set()
for e in els:
    t = e.get("tags", {})
    lat, lon = (e["lat"], e["lon"]) if "lat" in e else (e.get("center", {}).get("lat"), e.get("center", {}).get("lon"))
    if lat is None: continue
    cat = classify(t)
    p = tr.transform(QgsPointXY(lon, lat))
    if p.distance(CPT) > R_KM * 1000: continue                 # outside the mandala circle
    key = (cat, round(p.x() / 40), round(p.y() / 40))           # drop duplicates (temple area + node, ~40 m)
    if key in seen: continue
    seen.add(key)
    src = next((f"{k}={t[k]}" for k in ("amenity", "historic", "man_made", "natural", "shop", "sport") if k in t), "name")
    rows.append((p, cat, t.get("name", ""), t.get("name:en", ""), t.get("name:th", ""), t.get("religion", ""), src))

cnt = Counter(r[1] for r in rows)
print("\nCount per category:")
for c in list(CATS) + ["unknown"]:
    if cnt[c]: print(f"  {c:10s} {cnt[c]:5d}   {CATS.get(c, ('', 'not classified'))[1]}")
unk = [r for r in rows if r[1] == "unknown"]
if unk:
    print("\nExamples of unclassified places (check the names/tags):")
    for r in unk[:15]: print("   ", r[2] or r[3] or r[4] or "(no name)", "|", r[6])

# ---------------------------------------------------------------- write the GeoPackage
gpkg = os.path.join(OUT_DIR, "spiritual_places.gpkg")
_p = QgsProject.instance()
for _l in list(_p.mapLayers().values()):
    if "spiritual_places.gpkg" in _l.source(): _p.removeMapLayer(_l.id())
_g = _p.layerTreeRoot().findGroup("Spiritual glow (Addition)")
if _g: _p.layerTreeRoot().removeChildNode(_g)
if os.path.exists(gpkg):
    try: os.remove(gpkg)
    except OSError: print("Could not delete the old GeoPackage; close other programs using it.")
fields = QgsFields()
for n in ("category", "name", "name_en", "name_th", "religion", "source"):
    fields.append(QgsField(n, STR))
mem = QgsVectorLayer("Point?crs=EPSG:32647", "tmp", "memory"); mem.dataProvider().addAttributes(fields); mem.updateFields()
feats = []
for p, cat, nm, ne, nt, rel, src in rows:
    f = QgsFeature(mem.fields()); f.setGeometry(QgsGeometry.fromPointXY(p))
    f.setAttributes([cat, nm, ne, nt, rel, src]); feats.append(f)
mem.dataProvider().addFeatures(feats)
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "places"
QgsVectorFileWriter.writeAsVectorFormatV3(mem, gpkg, QgsProject.instance().transformContext(), opts)
print("\nWritten:", gpkg)

# ---------------------------------------------------------------- glowing layers
proj = QgsProject.instance()
proj.setCrs(utm)
proj.setBackgroundColor(QColor(BG))
root = proj.layerTreeRoot()
grp = root.insertGroup(0, "Spiritual glow (Addition)")
for cat in reversed(list(CATS)):                      # first category ends up at the bottom
    if not cnt[cat]: continue
    col, lab = CATS[cat]
    lyr = QgsVectorLayer(f"{gpkg}|layername=places", f"{lab} ({cnt[cat]})", "ogr")
    lyr.setSubsetString(f"\"category\" = '{cat}'")
    r = QgsHeatmapRenderer()
    r.setRadius(RADIUS); r.setRadiusUnit(Qgis.RenderUnit.MapUnits)
    r.setMaximumValue(MAX_VAL.get(cat, MAX_DEF)); r.setRenderQuality(1)
    c = QColor(col); c0 = QColor(c); c0.setAlpha(0)
    def ca(a): q = QColor(c); q.setAlpha(a); return q
    v1 = 1.0 / MAX_VAL.get(cat, MAX_DEF)                           # ramp position of the centre of ONE place
    ramp = QgsGradientColorRamp(c0, c, False,                       # full colour at one place, stays that colour in clusters;
                                [QgsGradientStop(0.15 * v1, ca(40)),   # white only where different colours add up
                                 QgsGradientStop(0.50 * v1, ca(170)),
                                 QgsGradientStop(min(v1, 0.999), c)])
    r.setColorRamp(ramp)
    lyr.setRenderer(r)
    lyr.setBlendMode(QPainter.CompositionMode.CompositionMode_Plus if hasattr(QPainter, "CompositionMode")
                     else QPainter.CompositionMode_Plus)
    proj.addMapLayer(lyr, False); grp.addLayer(lyr)
print("Layers added. Zoom to the group; tune RADIUS and MAX_VAL at the top if needed.")


# ---------------------------------------------------------------- base map: moat, walls, river, main roads
import math
from qgis.core import QgsLineSymbol, QgsFillSymbol, QgsSingleSymbolRenderer, QgsSimpleLineSymbolLayer
braw = os.path.join(OUT_DIR, "overpass_base.json")
if not os.path.exists(braw):
    bq = f"""[out:json][timeout:180];
(
  way["waterway"="river"]["name"~"Ping|ปิง"]{bb};
  way["water"="moat"]{bb}; way["natural"="water"]["name"~"คูเมือง|[Mm]oat"]{bb};
  way["barrier"="city_wall"]{bb}; way["historic"="city_wall"]{bb};
  way["highway"~"^(trunk|primary|secondary)$"]{bb};
);
out geom;"""
    req = urllib.request.Request(OVERPASS, data=urllib.parse.urlencode({"data": bq}).encode(),
                                 headers={"User-Agent": "30DayMapChallenge-QGIS-script"})
    open(braw, "wb").write(urllib.request.urlopen(req, timeout=240).read())
bel = json.load(open(braw, encoding="utf-8"))["elements"]
kinds = {"river": [], "moat": [], "wall": [], "road": []}
for e in bel:
    t = e.get("tags", {}); g = e.get("geometry")
    if not g: continue
    k = ("river" if t.get("waterway") == "river" else "wall" if "city_wall" in (t.get("barrier"), t.get("historic"))
         else "road" if "highway" in t else "moat")
    kinds[k].append([tr.transform(QgsPointXY(p["lon"], p["lat"])) for p in g])
base = os.path.join(OUT_DIR, "base.gpkg")
for _l in list(proj.mapLayers().values()):
    if "base.gpkg" in _l.source() or _l.name() == "mandala grid": proj.removeMapLayer(_l.id())
for _name in ("Base", "Old city"):
    _g = root.findGroup(_name)
    if _g: root.removeChildNode(_g)
if os.path.exists(base):
    try: os.remove(base)
    except OSError: pass
STY = {"road": ("#3a3150", 0.18, 70), "river": ("#2b5d86", 0.9, 80), "moat": ("#ffb43a", 0.45, 75), "wall": ("#ffd27a", 0.35, 75)}
CIRCLE = QgsGeometry.fromPointXY(CPT).buffer(R_KM * 1000, 72)
bgrp = root.addGroup("Base")
for k, lines in kinds.items():
    if not lines: continue
    m = QgsVectorLayer("MultiLineString?crs=EPSG:32647", k, "memory")
    fs = []
    for pts in lines:
        gcl = QgsGeometry.fromPolylineXY(pts).intersection(CIRCLE)          # clip to the mandala circle
        if gcl.isEmpty(): continue
        f = QgsFeature(); f.setGeometry(gcl); fs.append(f)
    m.dataProvider().addFeatures(fs)
    o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = k
    o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer if os.path.exists(base) else QgsVectorFileWriter.CreateOrOverwriteFile
    QgsVectorFileWriter.writeAsVectorFormatV3(m, base, proj.transformContext(), o)
    lyr = QgsVectorLayer(f"{base}|layername={k}", k, "ogr")
    col, w, op = STY[k]
    if k in ("moat", "wall"):                                       # old city frame: on top of the glow
        sym = QgsLineSymbol.createSimple({"color": "#05040a", "width": "0.9", "capstyle": "round"})
        sym.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor("#ffcf6a"), 0.3))
        lyr.setRenderer(QgsSingleSymbolRenderer(sym))
        top = root.findGroup("Old city") or root.insertGroup(0, "Old city")
        proj.addMapLayer(lyr, False); top.addLayer(lyr)
    else:
        lyr.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": col, "width": str(w), "capstyle": "round"})))
        lyr.setOpacity(op / 100)
        proj.addMapLayer(lyr, False); bgrp.addLayer(lyr)
    print(f"base {k}: {len(lines)} lines")

# ---------------------------------------------------------------- mandala grid: rings every km + 12 radial lines
mg = QgsVectorLayer("LineString?crs=EPSG:32647", "mandala grid", "memory")
fs = []
for rk in range(1, int(R_KM) + 1):
    ring = [QgsPointXY(CPT.x() + rk * 1000 * math.cos(a / 180 * math.pi), CPT.y() + rk * 1000 * math.sin(a / 180 * math.pi)) for a in range(0, 361, 2)]
    f = QgsFeature(); f.setGeometry(QgsGeometry.fromPolylineXY(ring)); fs.append(f)
for a in range(0, 360, 30):
    f = QgsFeature(); f.setGeometry(QgsGeometry.fromPolylineXY([QgsPointXY(CPT.x() + 1000 * math.cos(math.radians(a)), CPT.y() + 1000 * math.sin(math.radians(a))),
                                                               QgsPointXY(CPT.x() + R_KM * 1000 * math.cos(math.radians(a)), CPT.y() + R_KM * 1000 * math.sin(math.radians(a)))]))
    fs.append(f)
mg.dataProvider().addFeatures(fs)
mg.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#ffb43a", "width": "0.12"})))
mg.setOpacity(0.18)
proj.addMapLayer(mg, False); bgrp.insertLayer(0, mg)
print("Mandala circle: radius", R_KM, "km around", CENTER)


# ---------------------------------------------------------------- markers: every non-Buddhist place findable on top
from qgis.core import QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsMarkerSymbol
for _l in list(proj.mapLayers().values()):
    if _l.name() == "Markers (minority faiths, shrines)": proj.removeMapLayer(_l.id())
mk = QgsVectorLayer(f"{gpkg}|layername=places", "Markers (minority faiths, shrines)", "ogr")
mk.setSubsetString("\"category\" <> 'buddhist'")
cats = []
for cat, (col, lab) in CATS.items():
    if cat == "buddhist": continue
    sym = QgsMarkerSymbol.createSimple({"name": "circle", "color": col, "outline_color": "#05040a",
                                        "outline_width": "0.35", "size": "1.6"})
    cats.append(QgsRendererCategory(cat, sym, lab))
star = QgsMarkerSymbol.createSimple({"name": "star_diamond", "color": "#ffffff", "outline_color": "#05040a",
                                     "outline_width": "0.3", "size": "3.0"})
cats.append(QgsRendererCategory("shrine", star, SHRINE_LABEL))
mk.setRenderer(QgsCategorizedSymbolRenderer("category", cats))
proj.addMapLayer(mk, False); root.insertLayer(0, mk)
print("Marker layer added on top")
