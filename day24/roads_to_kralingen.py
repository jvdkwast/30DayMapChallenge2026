"""
Day 24 – Network: "Zo oud als de weg naar Kralingen"
Fastest route by road from every inhabited CBS neighbourhood (buurt) to Kralingen,
accumulated per road segment and weighted by the number of inhabitants.

Run in the QGIS Python console (pure Python + PyQGIS, no extra packages).

Inputs (load in QGIS first, or set file paths below):
  NWB wegvakken   – Nationaal Wegenbestand GeoPackage (Rijkswaterstaat, CC0)
  CBS buurten     – Wijken en Buurten 2025 GeoPackage, layer 'buurten' (CC BY 4.0)

Output:
  routes_to_kralingen.gpkg  – road segments used, with
       flow       inhabitants whose fastest route passes here
       n_buurten  number of neighbourhoods routed over this segment
       log_flow   log10(flow), handy for styling
  + a point layer 'destination'
"""
import os, math, heapq, json, urllib.request, urllib.parse
from collections import Counter, defaultdict
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY,
                       QgsField, QgsFeatureRequest, QgsSpatialIndex, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransform, QgsVectorFileWriter, QgsFields, QgsWkbTypes)
from qgis.PyQt.QtCore import QVariant

# ------------------------------------------------------------------ settings
OUT_DIR = os.path.expanduser("~/30DayMapChallenge2026/Day24")
NWB = "wegvakken"            # layer name in QGIS, or path to the NWB .gpkg
BUURTEN = "buurten"          # layer name in QGIS, or path like ".../wijkenbuurten_2025.gpkg|layername=buurten"
POP_FIELD = "aantal_inwoners"

# destination: Hoflaankerk, Kralingen. Leave None to look it up with OpenStreetMap Nominatim,
# or fill in RD coordinates yourself, e.g. DEST_RD = (95000.0, 437500.0)
DEST_RD = None
DEST_QUERY = "Hoflaankerk, Rotterdam"

# km/h per road manager type (NWB WEGBEHSRT): R = Rijk, P = provincie, G = gemeente, W = waterschap
SPEED = {"R": 100, "P": 70, "W": 50, "G": 40}
SPEED_OTHER = 30
# road types (NWB BST_CODE) a car can't use: cycle paths, footpaths, bus lanes etc.
EXCLUDE_BST = {"FP", "VP", "VZ", "BU", "BUSB", "CADO", "RP", "VDF", "VDV", "OVB"}

os.makedirs(OUT_DIR, exist_ok=True)
proj = QgsProject.instance()
RD = QgsCoordinateReferenceSystem("EPSG:28992")


def get_layer(name_or_path, label):
    lyr = proj.mapLayersByName(name_or_path)
    if lyr:
        return lyr[0]
    lyr = QgsVectorLayer(name_or_path, label, "ogr")
    if not lyr.isValid():
        raise RuntimeError(f"cannot open {label}: {name_or_path}")
    return lyr


def field(lyr, *names):
    lower = {f.name().lower(): f.name() for f in lyr.fields()}
    for n in names:
        if n.lower() in lower:
            return lower[n.lower()]
    return None


roads = get_layer(NWB, "NWB")
buurten = get_layer(BUURTEN, "buurten")
f_beg, f_end = field(roads, "jte_id_beg"), field(roads, "jte_id_end")
f_beh, f_bst = field(roads, "wegbehsrt"), field(roads, "bst_code")
print("NWB fields used:", f_beg, f_end, f_beh, f_bst)

# ------------------------------------------------------------------ destination
if DEST_RD is None:
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": DEST_QUERY, "format": "json", "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "30DayMapChallenge-QGIS"})
    hit = json.loads(urllib.request.urlopen(req, timeout=30).read())[0]
    tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), RD, proj)
    p = tr.transform(QgsPointXY(float(hit["lon"]), float(hit["lat"])))
    DEST_RD = (p.x(), p.y())
    print(f"destination from Nominatim: {hit['display_name']}")
print(f"destination RD: {DEST_RD[0]:.0f}, {DEST_RD[1]:.0f}")

# ------------------------------------------------------------------ build the graph
print("reading NWB…")
adj = defaultdict(list)          # node -> [(neighbour, cost, fid)]
node_xy = {}
bst_count, skipped = Counter(), 0
req = QgsFeatureRequest()
attrs = [a for a in (f_beg, f_end, f_beh, f_bst) if a]
req.setSubsetOfAttributes(attrs, roads.fields())
for i, f in enumerate(roads.getFeatures(req)):
    bst = (f[f_bst] or "") if f_bst else ""
    bst_count[bst] += 1
    if bst in EXCLUDE_BST:
        skipped += 1
        continue
    g = f.geometry()
    if g.isEmpty():
        continue
    verts = g.asMultiPolyline() if g.isMultipart() else [g.asPolyline()]
    a_pt, b_pt = verts[0][0], verts[-1][-1]
    if f_beg and f_end and f[f_beg] is not None and f[f_end] is not None:
        a, b = int(f[f_beg]), int(f[f_end])
    else:                              # fall back to snapping end points at 1 m
        a = (round(a_pt.x()), round(a_pt.y())); b = (round(b_pt.x()), round(b_pt.y()))
    node_xy.setdefault(a, (a_pt.x(), a_pt.y())); node_xy.setdefault(b, (b_pt.x(), b_pt.y()))
    v = SPEED.get((f[f_beh] or "") if f_beh else "", SPEED_OTHER)
    cost = g.length() / (v / 3.6)                     # seconds
    adj[a].append((b, cost, f.id())); adj[b].append((a, cost, f.id()))
    if i % 300000 == 0 and i:
        print(f"  {i} segments")
print(f"graph: {len(node_xy)} nodes, {sum(len(v) for v in adj.values()) // 2} edges "
      f"({skipped} excluded); most common BST_CODE: {bst_count.most_common(12)}")

# spatial index of nodes for snapping
nodes = list(node_xy.keys())
nidx = QgsSpatialIndex()
for k, n in enumerate(nodes):
    ft = QgsFeature(k); ft.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*node_xy[n])))
    nidx.addFeature(ft)
def nearest(x, y):
    return nodes[nidx.nearestNeighbor(QgsPointXY(x, y), 1)[0]]

dest = nearest(*DEST_RD)
print("destination snapped to node", dest, "at", [round(c) for c in node_xy[dest]])

# ------------------------------------------------------------------ one Dijkstra from Kralingen
print("shortest-path tree…")
dist = {dest: 0.0}
pred = {}                          # node -> (parent node, fid of the segment)
heap = [(0.0, dest)]
done = set()
while heap:
    dcur, u = heapq.heappop(heap)
    if u in done:
        continue
    done.add(u)
    for w, c, fid in adj[u]:
        nd = dcur + c
        if nd < dist.get(w, math.inf):
            dist[w] = nd; pred[w] = (u, fid)
            heapq.heappush(heap, (nd, w))
print(f"  reached {len(done)} of {len(node_xy)} nodes")

# ------------------------------------------------------------------ origins: inhabited buurten
tr_b = QgsCoordinateTransform(buurten.crs(), RD, proj)
f_pop = field(buurten, POP_FIELD, "aantalInwoners", "a_inw")
weight = defaultdict(float); nb = defaultdict(int)
total_pop, n_orig, unreached = 0, 0, 0
for f in buurten.getFeatures():
    pop = f[f_pop] if f_pop else 1
    try:
        pop = float(pop)
    except (TypeError, ValueError):
        continue
    if pop <= 0:                   # secret / empty (-99995 etc.)
        continue
    g = f.geometry(); g.transform(tr_b)
    c = g.pointOnSurface().asPoint()
    n = nearest(c.x(), c.y())
    if n not in done:
        unreached += 1
        continue
    weight[n] += pop; nb[n] += 1
    total_pop += pop; n_orig += 1
print(f"origins: {n_orig} buurten, {total_pop:,.0f} inhabitants ({unreached} unreachable)")

# ------------------------------------------------------------------ accumulate along the tree
flow_node = defaultdict(float, weight)
nb_node = defaultdict(int, nb)
edge_flow = defaultdict(float); edge_nb = defaultdict(int)
for u in sorted(pred, key=lambda n: dist[n], reverse=True):      # far to near
    if flow_node[u] <= 0:
        continue
    parent, fid = pred[u]
    edge_flow[fid] += flow_node[u]; edge_nb[fid] += nb_node[u]
    flow_node[parent] += flow_node[u]; nb_node[parent] += nb_node[u]
print(f"segments with flow: {len(edge_flow)}")

# ------------------------------------------------------------------ write output
fields = QgsFields()
for name, t in (("wvk_fid", QVariant.LongLong), ("flow", QVariant.Double),
                ("n_buurten", QVariant.Int), ("log_flow", QVariant.Double)):
    fields.append(QgsField(name, t))
out_path = os.path.join(OUT_DIR, "routes_to_kralingen.gpkg")
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "routes"
w = QgsVectorFileWriter.create(out_path, fields, QgsWkbTypes.MultiLineString, RD,
                               proj.transformContext(), opts)
for f in roads.getFeatures(QgsFeatureRequest().setFilterFids(list(edge_flow.keys()))):
    o = QgsFeature(fields); g = f.geometry(); g.convertToMultiType(); o.setGeometry(g)
    fl = edge_flow[f.id()]
    o.setAttributes([f.id(), fl, edge_nb[f.id()], math.log10(fl)])
    w.addFeature(o)
del w
routes = QgsVectorLayer(out_path + "|layername=routes", "routes_to_kralingen", "ogr")
proj.addMapLayer(routes)

dl = QgsVectorLayer("Point?crs=EPSG:28992", "destination", "memory")
df_ = QgsFeature(); df_.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(*node_xy[dest])))
dl.dataProvider().addFeatures([df_]); proj.addMapLayer(dl)

mx = max(edge_flow.values())
print(f"\nmax flow {mx:,.0f} inhabitants (the last metres into Kralingen = everyone routed)")
print("written:", out_path)
