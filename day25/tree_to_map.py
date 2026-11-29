"""
Day 25 – "Is this a map?"
Turns a photo of a tree (branches against the sky) into a topographic map:
branches become rivers, an invented terrain gets valleys along them,
with hypsometric tints, hillshade, contours, villages, roads and bridges.

Run in the QGIS Python console. Uses only GDAL + numpy (both ship with QGIS).

Creates in OUT_DIR:
  tree_georef.tif   the photo (upright) with a fake RD New georeference
  water.tif / water.gpkg     rivers and lakes
  terrain.tif / hillshade.tif / contours.gpkg
  places.gpkg       invented towns and villages (fields name, class)
  roads.gpkg        invented roads (fields class = main/minor, type = road/bridge)
"""
import os, math, heapq, random
import numpy as np
from osgeo import gdal, ogr, osr

# ------------------------------------------------------------------ settings
PHOTO = os.path.expanduser("~/30DayMapChallenge2026/Day25/2025-12-12_15.50.44.jpg")
OUT_DIR = os.path.expanduser("~/30DayMapChallenge2026/Day25")
ORIGIN = (232000.0, 584000.0)     # RD x, y of the top-left corner (playfully: Groningen)
PIXEL = 1.0                       # metres per pixel
ROTATE = None                     # None = follow the photo's EXIF orientation; or 0/90/180/270 (degrees clockwise)

# water: the whole tree (trunk, bark, branches, twigs) becomes one solid water system
TREE_DARK = 0.25                  # dark branches: darker than this share of the sky brightness
THICK = 4                         # radius (px) defining "thick" parts (trunk, main branches)
THICK_ZONE = 6                    # around thick parts, every pixel that is not sky counts as tree (bark highlights)
NOT_SKY = 0.85                    # ... "not sky" = darker than this share of the sky brightness
MIN_RIVER = 0.00005               # remove loose water patches smaller than this share of the map
FILL_HOLES = 0.00005              # fill tiny land specks enclosed by water

MOUTH = (0.78, 1.05)              # river mouth (fraction of width, height of the upright photo)
RELIEF, SLOPE, NOISE = 4.0, 90.0, 8.0
TERRAIN_SMOOTH = 0.006            # smoothing radius (share of map width): softer ridges, no sharp creases
HILLSHADE_Z = 1.0
CONTOUR, INDEX = 10.0, 50.0

N_TOWNS, N_VILLAGES = 4, 14       # invented places
PLACE_MIN_WATER = 0.010           # min distance of a place to water (share of map width)
PLACE_SPACING = 0.11              # min distance between places (share of map width)
EXTRA_ROADS = 0.35                # extra links on top of the minimum spanning tree (share)
BRIDGE_COST = 25                  # crossing water costs as much as this many land cells
MIN_BRIDGE = 6                    # water crossings shorter than this (px) are culverts: no bridge symbol
LONG_BRIDGE = 0.04                # a road with a bridge longer than this share of the map width becomes a main road
MERGE_GAP = 0.02                  # bridge pieces separated by islets shorter than this share of the map width become one bridge
SEED = 7

TOWN_NAMES = ["Stamwerd", "Takkum", "Schorswolde", "Knoppenzijl"]
VILLAGE_NAMES = ["Twijgum", "Bastwerd", "Lommerhuizen", "Sapmeer", "Nervum", "Kruinsterhorn",
                 "Spinthuizen", "Jaarringa", "Mosterwolde", "Eikelum", "Wortelveen", "Bladerzijl",
                 "Vorkum", "Knotwerd", "Hazelhoorn", "Ritselum", "Groeiwolde", "Nestum"]

os.makedirs(OUT_DIR, exist_ok=True)
P = lambda name: os.path.join(OUT_DIR, name)
srs = osr.SpatialReference(); srs.ImportFromEPSG(28992); WKT = srs.ExportToWkt()
rng = np.random.default_rng(SEED); random.seed(SEED)


def blur(a, r, passes=3):
    """Gaussian-like blur with repeated box filters (numpy only)."""
    out = a.astype(np.float64)
    for _ in range(passes):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]; pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
            out = (c[2 * r + 1:, :] - c[:-2 * r - 1, :]) if axis == 0 else (c[:, 2 * r + 1:] - c[:, :-2 * r - 1])
            out = out / (2 * r + 1)
    return out


def create(name, arrs, dtype=gdal.GDT_Float32, nodata=None):
    arrs = arrs if isinstance(arrs, list) else [arrs]
    h, w = arrs[0].shape
    ds = gdal.GetDriverByName("GTiff").Create(P(name), w, h, len(arrs), dtype, ["COMPRESS=DEFLATE"])
    ds.SetGeoTransform((ORIGIN[0], PIXEL, 0, ORIGIN[1], 0, -PIXEL)); ds.SetProjection(WKT)
    for i, a in enumerate(arrs):
        b = ds.GetRasterBand(i + 1); b.WriteArray(a)
        if nodata is not None:
            b.SetNoDataValue(nodata)
    ds.FlushCache()
    return ds


def sieve(mask, min_px):
    """Remove connected patches smaller than min_px from a boolean mask (GDAL SieveFilter)."""
    h, w = mask.shape
    m = gdal.GetDriverByName("MEM").Create("", w, h, 1, gdal.GDT_Byte)
    b = m.GetRasterBand(1); b.WriteArray(mask.astype(np.uint8))
    gdal.SieveFilter(b, None, b, int(min_px), 8)
    return b.ReadAsArray().astype(bool)


def px2rd(r, c):
    return ORIGIN[0] + (c + 0.5) * PIXEL, ORIGIN[1] - (r + 0.5) * PIXEL


# ------------------------------------------------------------------ 1. photo, upright
src = gdal.Open(PHOTO)
bands = [src.GetRasterBand(i + 1).ReadAsArray() for i in range(min(3, src.RasterCount))]
rot = ROTATE
if rot is None:
    o = (src.GetMetadataItem("EXIF_Orientation") or "1").strip()
    rot = {"1": 0, "3": 180, "6": 90, "8": 270}.get(o, 0)
    print(f"EXIF orientation {o} -> rotating {rot}° clockwise")
k = {0: 0, 90: -1, 180: 2, 270: 1}[rot]
bands = [np.rot90(b, k) for b in bands]
create("tree_georef.tif", bands, gdal.GDT_Byte)
grey = sum(b.astype(np.float32) for b in bands) / len(bands)
H, W = grey.shape
NPX = H * W
print(f"photo {W} x {H} px -> {W * PIXEL:.0f} x {H * PIXEL:.0f} m")

# ------------------------------------------------------------------ 2. branches -> water
sky = float(np.percentile(grey, 95))                 # the (uniform) grey sky
dil = lambda m, r: blur(m.astype(np.float32), r, 1) > 0.01      # binary dilation / erosion with box filters
ero = lambda m, r: blur(m.astype(np.float32), r, 1) > 0.99
dark = grey < TREE_DARK * sky                        # dark branches and twigs
core = dil(ero(dark, THICK), THICK)                  # only the thick parts survive an erosion
tree = dark | (dil(core, THICK_ZONE) & (grey < NOT_SKY * sky))   # bark highlights on thick parts are tree too
water = sieve(tree, MIN_RIVER * NPX)
water = ~sieve(~water, FILL_HOLES * NPX)
print(f"water: {100 * water.mean():.1f} % of the map")
ds = create("water.tif", water.astype(np.uint8), gdal.GDT_Byte, nodata=0)
vds = ogr.GetDriverByName("GPKG").CreateDataSource(P("water.gpkg"))
lyr = vds.CreateLayer("water", srs, ogr.wkbPolygon)
lyr.CreateField(ogr.FieldDefn("water", ogr.OFTInteger))
gdal.Polygonize(ds.GetRasterBand(1), ds.GetRasterBand(1), lyr, 0)
vds = None; ds = None

# ------------------------------------------------------------------ 3. invented terrain
mem = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Byte)
mem.GetRasterBand(1).WriteArray(water.astype(np.uint8))
prox = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Float32)
gdal.ComputeProximity(mem.GetRasterBand(1), prox.GetRasterBand(1), ["VALUES=1", "DISTUNITS=PIXEL"])
dist = prox.GetRasterBand(1).ReadAsArray()

yy, xx = np.mgrid[0:H, 0:W]
mouth = np.hypot(xx / W - MOUTH[0], yy / H - MOUTH[1])
noise = blur(rng.standard_normal((H, W)), max(10, W // 40)); noise /= noise.std()
terrain = RELIEF * np.power(dist, 0.6) + SLOPE * mouth + NOISE * noise
terrain = blur(terrain, max(3, int(TERRAIN_SMOOTH * W)), 3)
terrain[water] = np.minimum(terrain[water], (SLOPE * mouth)[water])
create("terrain.tif", terrain.astype(np.float32))
print(f"terrain {terrain.min():.0f} – {terrain.max():.0f} m")

gdal.DEMProcessing(P("hillshade.tif"), P("terrain.tif"), "hillshade",
                   azimuth=315, altitude=45, zFactor=HILLSHADE_Z, creationOptions=["COMPRESS=DEFLATE"])
# contours only on land: a copy of the terrain with the water masked out
create("terrain_land.tif", np.where(water, -9999, terrain).astype(np.float32), nodata=-9999)
tds = gdal.Open(P("terrain_land.tif"))
cds = ogr.GetDriverByName("GPKG").CreateDataSource(P("contours.gpkg"))
cl = cds.CreateLayer("contours", srs, ogr.wkbLineString)
cl.CreateField(ogr.FieldDefn("id", ogr.OFTInteger)); cl.CreateField(ogr.FieldDefn("elev", ogr.OFTReal))
gdal.ContourGenerate(tds.GetRasterBand(1), CONTOUR, 0, [], 1, -9999, cl, 0, 1)
cl.CreateField(ogr.FieldDefn("index", ogr.OFTInteger))
for f in cl:
    e = f.GetField("elev")
    f.SetField("index", int(abs(e / INDEX - round(e / INDEX)) < 1e-6)); cl.SetFeature(f)
cds = None; tds = None

# ------------------------------------------------------------------ 4. places (on land, away from water)
min_wd = PLACE_MIN_WATER * W
spacing = PLACE_SPACING * W
margin = int(0.04 * W)
cand = np.argwhere((dist >= min_wd) & ~water)
cand = cand[(cand[:, 0] > margin) & (cand[:, 0] < H - margin) & (cand[:, 1] > margin) & (cand[:, 1] < W - margin)]
# prefer low, gentle ground near (but not in) the valleys: weight by inverse elevation
wts = 1.0 / (1.0 + terrain[cand[:, 0], cand[:, 1]] - terrain.min())
wts = wts / wts.sum()
places = []
for idx in rng.choice(len(cand), size=min(len(cand), 6000), replace=False, p=wts):
    r, c = cand[idx]
    if all(math.hypot(r - pr, c - pc) >= spacing for pr, pc, _ in places):
        places.append((int(r), int(c), "town" if len(places) < N_TOWNS else "village"))
    if len(places) >= N_TOWNS + N_VILLAGES:
        break
names_t, names_v = TOWN_NAMES[:], VILLAGE_NAMES[:]
random.shuffle(names_v)
print(f"places: {len(places)}")

# ------------------------------------------------------------------ 5. roads (least-cost paths on a coarse grid)
CS = max(4, W // 320)                                 # coarse cell in pixels
hc, wc = H // CS, W // CS
wfrac = water[:hc * CS, :wc * CS].reshape(hc, CS, wc, CS).mean(axis=(1, 3))
tc = terrain[:hc * CS, :wc * CS].reshape(hc, CS, wc, CS).mean(axis=(1, 3))
gy, gx = np.gradient(tc)
wiggle = blur(rng.standard_normal((hc, wc)), 4); wiggle = (wiggle - wiggle.min()) / (np.ptp(wiggle) + 1e-9)
cost = (1.0 + 0.8 * np.hypot(gx, gy) / max(1e-6, np.hypot(gx, gy).mean())) * (0.6 + 1.2 * wiggle) \
       + (wfrac > 0.35) * BRIDGE_COST            # wiggle: gently curving, less grid-like roads
NB = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]


def least_cost(a, b, cost):
    """A* on the coarse grid from cell a to cell b."""
    h = lambda p: math.hypot(p[0] - b[0], p[1] - b[1])
    g = {a: 0.0}; prev = {}; openq = [(h(a), a)]; done = set()
    while openq:
        _, u = heapq.heappop(openq)
        if u == b:
            break
        if u in done:
            continue
        done.add(u)
        for dr, dc, s in NB:
            v = (u[0] + dr, u[1] + dc)
            if not (0 <= v[0] < hc and 0 <= v[1] < wc):
                continue
            nd = g[u] + s * 0.5 * (cost[u] + cost[v])
            if nd < g.get(v, math.inf):
                g[v] = nd; prev[v] = u
                heapq.heappush(openq, (nd + h(v), v))
    path = [b]
    while path[-1] != a:
        path.append(prev[path[-1]])
    return path[::-1]


def chaikin(pts, n=4):
    pts = pts[::3] + ([pts[-1]] if (len(pts) - 1) % 3 else [])     # thin the grid path first
    for _ in range(n):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            out += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]),
                    (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        out.append(pts[-1]); pts = out
    return pts


# links: minimum spanning tree + a share of the next-shortest extra links + exits to the map edge
pts = [(r, c) for r, c, _ in places]
pairs = sorted(((math.hypot(p[0] - q[0], p[1] - q[1]), i, j)
                for i, p in enumerate(pts) for j, q in enumerate(pts) if i < j))
parent = list(range(len(pts)))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]; i = parent[i]
    return i
links, extra = [], []
for d_, i, j in pairs:
    if find(i) != find(j):
        parent[find(i)] = find(j); links.append((i, j))
    elif d_ < 2.2 * spacing:
        extra.append((i, j))
links += extra[:int(EXTRA_ROADS * len(links))]
exits = []
for i, (r, c, cls) in enumerate(places):
    if cls == "town":
        er, ec = min([(0, c), (H - 1, c), (r, 0), (r, W - 1)], key=lambda e: math.hypot(e[0] - r, e[1] - c))
        exits.append((i, (er, ec)))

roads = []    # (list of (r, c) px, class)
for (i, j) in links:
    a = (pts[i][0] // CS, pts[i][1] // CS); b = (pts[j][0] // CS, pts[j][1] // CS)
    cls = "main" if "town" in (places[i][2], places[j][2]) else "minor"
    roads.append(([(r * CS + CS / 2, c * CS + CS / 2) for r, c in least_cost(a, b, cost)], cls))
    for r, c in least_cost(a, b, cost):            # later roads like to follow earlier ones
        cost[r, c] = max(1.0, cost[r, c] * 0.5) if cost[r, c] < BRIDGE_COST else cost[r, c] * 0.6
for i, (er, ec) in exits:
    a = (pts[i][0] // CS, pts[i][1] // CS); b = (min(er // CS, hc - 1), min(ec // CS, wc - 1))
    roads.append(([(r * CS + CS / 2, c * CS + CS / 2) for r, c in least_cost(a, b, cost)], "main"))

# split into road / bridge pieces by sampling the fine water mask
rds = ogr.GetDriverByName("GPKG").CreateDataSource(P("roads.gpkg"))
rl = rds.CreateLayer("roads", srs, ogr.wkbLineString)
for fn, ft in (("class", ogr.OFTString), ("type", ogr.OFTString)):
    rl.CreateField(ogr.FieldDefn(fn, ft))
n_bridges = 0
for path, cls in roads:
    sm = chaikin(path)
    dense = []
    for p, q in zip(sm, sm[1:]):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1])))
        dense += [(p[0] + (q[0] - p[0]) * t / n, p[1] + (q[1] - p[1]) * t / n) for t in range(n)]
    dense.append(sm[-1])
    wet = [bool(water[min(H - 1, max(0, int(r))), min(W - 1, max(0, int(c)))]) for r, c in dense]
    k0 = 0                                           # tiny streams (culverts) are not bridges
    while k0 < len(wet):
        if wet[k0]:
            k1 = k0
            while k1 < len(wet) and wet[k1]:
                k1 += 1
            if k1 - k0 < MIN_BRIDGE:
                wet[k0:k1] = [False] * (k1 - k0)
            k0 = k1
        else:
            k0 += 1
    gap = int(MERGE_GAP * W)                         # join bridge pieces across small islets
    k0 = 0
    while k0 < len(wet):
        if not wet[k0] and k0 > 0 and wet[k0 - 1]:
            k1 = k0
            while k1 < len(wet) and not wet[k1]:
                k1 += 1
            if k1 < len(wet) and k1 - k0 <= gap:
                wet[k0:k1] = [True] * (k1 - k0)
            k0 = k1
        else:
            k0 += 1
    longest, run = 0, 0                              # a long bridge makes the whole link a main road
    for wv in wet:
        run = run + 1 if wv else 0
        longest = max(longest, run)
    if longest >= LONG_BRIDGE * W:
        cls = "main"
    # pad bridges by 3 px on both banks
    wet = [any(wet[max(0, k - 3):k + 4]) for k in range(len(wet))]
    start = 0
    for k in range(1, len(dense) + 1):
        if k == len(dense) or wet[k] != wet[start]:
            seg = dense[max(0, start - 1):k]
            if len(seg) >= 2:
                line = ogr.Geometry(ogr.wkbLineString)
                for r, c in seg:
                    line.AddPoint_2D(*px2rd(r, c))
                f = ogr.Feature(rl.GetLayerDefn()); f.SetGeometry(line)
                f.SetField("class", cls); f.SetField("type", "bridge" if wet[start] else "road")
                rl.CreateFeature(f)
                n_bridges += wet[start]
            start = k
rds = None

pds = ogr.GetDriverByName("GPKG").CreateDataSource(P("places.gpkg"))
pl = pds.CreateLayer("places", srs, ogr.wkbPoint)
for fn in ("name", "class"):
    pl.CreateField(ogr.FieldDefn(fn, ogr.OFTString))
for r, c, cls in places:
    pt = ogr.Geometry(ogr.wkbPoint); pt.AddPoint_2D(*px2rd(r, c))
    f = ogr.Feature(pl.GetLayerDefn()); f.SetGeometry(pt)
    f.SetField("name", names_t.pop(0) if cls == "town" else names_v.pop(0)); f.SetField("class", cls)
    pl.CreateFeature(f)
pds = None
print(f"roads: {len(roads)} links, {n_bridges} bridges")

# ------------------------------------------------------------------ 6. load and style in QGIS
try:
    from qgis.core import (QgsProject, QgsRasterLayer, QgsVectorLayer, QgsColorRampShader, QgsRasterShader,
                           QgsSingleBandPseudoColorRenderer, QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol,
                           QgsRuleBasedRenderer, QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings,
                           QgsVectorLayerSimpleLabeling, QgsSimpleLineSymbolLayer, Qgis)
    from qgis.PyQt.QtGui import QColor, QPainter, QFont
    proj = QgsProject.instance()
    for name in ("places", "roads", "water", "contours", "hillshade", "terrain"):
        for l in proj.mapLayersByName(name):
            proj.removeMapLayer(l)

    t = QgsRasterLayer(P("terrain.tif"), "terrain")
    lo, hi = float(np.percentile(terrain, 1)), float(np.percentile(terrain, 99.5))
    stops = [(0.0, "#aacd96"), (0.2, "#c4dca0"), (0.4, "#e6e8b2"), (0.6, "#ead6a0"), (0.8, "#d8b88a"), (1.0, "#c4a07a")]
    sh = QgsColorRampShader(); sh.setColorRampType(QgsColorRampShader.Interpolated)
    sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(lo + s * (hi - lo), QColor(c)) for s, c in stops])
    rs = QgsRasterShader(); rs.setRasterShaderFunction(sh)
    t.setRenderer(QgsSingleBandPseudoColorRenderer(t.dataProvider(), 1, rs))

    hs = QgsRasterLayer(P("hillshade.tif"), "hillshade")
    hs.setBlendMode(QPainter.CompositionMode_Multiply); hs.renderer().setOpacity(0.35)

    cont = QgsVectorLayer(P("contours.gpkg") + "|layername=contours", "contours", "ogr")
    root = QgsRuleBasedRenderer.Rule(None)
    for expr, w, a in (('"index" = 0', "0.15", 90), ('"index" = 1', "0.35", 170)):
        root.appendChild(QgsRuleBasedRenderer.Rule(
            QgsLineSymbol.createSimple({"line_color": f"120,85,50,{a}", "line_width": w}), filterExp=expr))
    cont.setRenderer(QgsRuleBasedRenderer(root))
    ls = QgsPalLayerSettings(); ls.fieldName = 'if("index" = 1, round("elev"), NULL)'; ls.isExpression = True
    ls.placement = Qgis.LabelPlacement.Line
    tf = QgsTextFormat(); tf.setFont(QFont("Poppins")); tf.setSize(6); tf.setColor(QColor(120, 85, 50))
    bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.6); bf.setColor(QColor(240, 235, 210)); tf.setBuffer(bf)
    ls.setFormat(tf); cont.setLabeling(QgsVectorLayerSimpleLabeling(ls)); cont.setLabelsEnabled(True)

    wat = QgsVectorLayer(P("water.gpkg") + "|layername=water", "water", "ogr")
    wat.renderer().setSymbol(QgsFillSymbol.createSimple(
        {"color": "#5c96cd", "outline_color": "#2d64a0", "outline_width": "0.15"}))

    rd = QgsVectorLayer(P("roads.gpkg") + "|layername=roads", "roads", "ogr")
    rroot = QgsRuleBasedRenderer.Rule(None)
    def road_symbol(fill, w, bridge):
        layers = []
        if bridge:     # black parapets, white deck
            layers.append(QgsSimpleLineSymbolLayer(QColor("#1e1e1e"), w + 0.9))
            layers.append(QgsSimpleLineSymbolLayer(QColor("#ffffff"), w + 0.45))
        else:
            layers.append(QgsSimpleLineSymbolLayer(QColor("#5a4a3a"), w + 0.3))
        layers.append(QgsSimpleLineSymbolLayer(QColor(fill), w))
        for l in layers:
            l.setPenCapStyle(0x00 if bridge else 0x20)   # flat caps on bridges, round on roads
        return QgsLineSymbol(layers)
    for cls, fill, w in (("minor", "#ffffff", 0.35), ("main", "#f6c85f", 0.6)):
        for typ in ("road", "bridge"):
            rroot.appendChild(QgsRuleBasedRenderer.Rule(road_symbol(fill, w, typ == "bridge"),
                              filterExp=f"\"class\" = '{cls}' AND \"type\" = '{typ}'"))
    rd.setRenderer(QgsRuleBasedRenderer(rroot))

    pls = QgsVectorLayer(P("places.gpkg") + "|layername=places", "places", "ogr")
    proot = QgsRuleBasedRenderer.Rule(None)
    proot.appendChild(QgsRuleBasedRenderer.Rule(QgsMarkerSymbol.createSimple(
        {"name": "square", "color": "#b03a2e", "outline_color": "#ffffff", "size": "2.4"}), filterExp="\"class\" = 'town'"))
    proot.appendChild(QgsRuleBasedRenderer.Rule(QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#3a3a3a", "outline_color": "#ffffff", "size": "1.6"}), filterExp="\"class\" = 'village'"))
    pls.setRenderer(QgsRuleBasedRenderer(proot))
    pl_ = QgsPalLayerSettings(); pl_.fieldName = "name"; pl_.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
    pl_.dist = 1.2
    tf2 = QgsTextFormat(); tf2.setFont(QFont("Poppins")); tf2.setSize(8); tf2.setColor(QColor("#222222"))
    b2 = QgsTextBufferSettings(); b2.setEnabled(True); b2.setSize(0.8); b2.setColor(QColor(255, 255, 255, 220)); tf2.setBuffer(b2)
    pl_.setFormat(tf2); pls.setLabeling(QgsVectorLayerSimpleLabeling(pl_)); pls.setLabelsEnabled(True)

    rootg = proj.layerTreeRoot()
    for l in (pls, rd, wat, cont, hs, t):          # top to bottom
        proj.addMapLayer(l, False); rootg.addLayer(l)
    print("layers added: places, roads, water, contours, hillshade, terrain")
except Exception as e:
    print("(styling skipped:", e, ")")
print("done ->", OUT_DIR)
