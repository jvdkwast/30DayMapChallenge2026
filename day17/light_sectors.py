# Day 17 – Light and dark: draw the beams of nautical lights from OSM seamark tags
# Select the QuickOSM point layer (lighthouses / light_major / light_minor) and run this
# in the QGIS Python console. Output: memory layer "light_beams" in EPSG:28992 with
# annular wedges ("rings") that fade with distance – style with data-defined colour.
#
# OSM convention: sector_start / sector_end are bearings FROM SEAWARD (as seen from a ship
# looking at the light). The light therefore shines towards bearing + 180°.

import math, re
from qgis.core import (QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY,
                       QgsField, QgsCoordinateTransform, QgsCoordinateReferenceSystem)
from qgis.PyQt.QtCore import QVariant
from qgis.utils import iface

CRS = "EPSG:28992"
NM = 1852.0
RINGS = 12                    # number of fading rings per beam
RANGE_SCALE = 1.0             # set e.g. 0.5 if the big lights cover too much of the map
DEFAULT_RANGE = {"lighthouse": 15, "light_major": 15, "light_minor": 5}
STEP = 1.0                    # degrees per vertex along arcs

src = iface.activeLayer()
xf = QgsCoordinateTransform(src.crs(), QgsCoordinateReferenceSystem(CRS), QgsProject.instance())
names = [f.name() for f in src.fields()]

def tags(f):
    """All tags of a feature: real fields plus anything left in QuickOSM's other_tags."""
    t = {n: f[n] for n in names if f[n] not in (None, "") and str(f[n]) != "NULL"}
    if "other_tags" in t:   # hstore: "key"=>"value","key2"=>"value2"
        for k, v in re.findall(r'"([^"]+)"=>"([^"]*)"', str(t["other_tags"])):
            t.setdefault(k, v)
    return t

def num(v, default=None):
    try: return float(str(v).split(";")[0].replace(",", "."))
    except Exception: return default

def lights(t):
    """List of (colour, range_nm, start_bearing_from_light, end_bearing_from_light)."""
    out = []
    stype = t.get("seamark:type", "")
    base_rng = num(t.get("seamark:light:range"), DEFAULT_RANGE.get(stype, 5))
    for i in range(1, 41):                                     # numbered sectors
        p = f"seamark:light:{i}:"
        if not any(k.startswith(p) for k in t):
            continue
        col = str(t.get(p + "colour", t.get("seamark:light:colour", "white"))).split(";")[0]
        rng = num(t.get(p + "range"), base_rng)
        s, e = num(t.get(p + "sector_start")), num(t.get(p + "sector_end"))
        ori = num(t.get(p + "orientation"))
        if s is not None and e is not None:
            out.append((col, rng, (s + 180) % 360, (e + 180) % 360))
        elif ori is not None:                                  # directional light
            out.append((col, rng, (ori + 180 - 2) % 360, (ori + 180 + 2) % 360))
        else:
            out.append((col, rng, 0, 360))
    if not out:                                                # single, all-round light
        col = str(t.get("seamark:light:colour", "white")).split(";")[0]
        ori = num(t.get("seamark:light:orientation"))
        if ori is not None:
            out.append((col, base_rng, (ori + 180 - 2) % 360, (ori + 180 + 2) % 360))
        else:
            out.append((col, base_rng, 0, 360))
    return out

def annular_sector(c, r0, r1, a0, a1):
    if a1 <= a0: a1 += 360
    if a1 - a0 >= 359.9: a0, a1 = 0, 360
    n = max(2, int((a1 - a0) / STEP))
    angs = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    outer = [QgsPointXY(c.x() + r1 * math.sin(a), c.y() + r1 * math.cos(a)) for a in angs]
    inner = [QgsPointXY(c.x() + r0 * math.sin(a), c.y() + r0 * math.cos(a)) for a in reversed(angs)]
    if r0 == 0:
        ring = ([c] if a1 - a0 < 360 else []) + outer
    else:
        ring = outer + inner
    ring.append(ring[0])
    return QgsGeometry.fromPolygonXY([ring])

def character(t):
    ch = t.get("seamark:light:character") or t.get("seamark:light:1:character") or ""
    grp = t.get("seamark:light:group") or t.get("seamark:light:1:group") or ""
    per = t.get("seamark:light:period") or t.get("seamark:light:1:period") or ""
    s = ch + (f"({grp})" if grp else "")
    return (s + (f" {per}s" if per else "")).strip()

out = QgsVectorLayer(f"Polygon?crs={CRS}", "light_beams", "memory")
pr = out.dataProvider()
pr.addAttributes([QgsField("name", QVariant.String), QgsField("stype", QVariant.String),
                  QgsField("colour", QVariant.String), QgsField("range_nm", QVariant.Double),
                  QgsField("charac", QVariant.String), QgsField("ring", QVariant.Int),
                  QgsField("rings", QVariant.Int)])
out.updateFields()

nlights = nfeat = 0
for f in src.getFeatures():
    g = f.geometry()
    if g.isEmpty(): continue
    g.transform(xf)
    c = g.centroid().asPoint()
    t = tags(f)
    for col, rng, a0, a1 in lights(t):
        R = rng * NM * RANGE_SCALE
        nlights += 1
        for k in range(RINGS):
            r0, r1 = R * k / RINGS, R * (k + 1) / RINGS
            feat = QgsFeature(out.fields())
            feat.setGeometry(annular_sector(c, r0, r1, a0, a1))
            feat.setAttributes([t.get("name", t.get("seamark:name", "")), t.get("seamark:type", ""),
                                col.lower(), rng, character(t), k, RINGS])
            pr.addFeature(feat); nfeat += 1

out.updateExtents()
QgsProject.instance().addMapLayer(out)
print(f"{nlights} light beams from {src.featureCount()} lights -> {nfeat} ring features")
