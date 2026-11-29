# Day 14 – Borgesian map: style the BGT Downloader layers in one go
# Run in the QGIS Python console. Sizes are in METRES (map units), so trees,
# lamp posts and walls keep their real size at any scale – the map stays 1:1.
from qgis.core import (QgsProject, QgsCategorizedSymbolRenderer, QgsRendererCategory,
                       QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol,
                       QgsSimpleMarkerSymbolLayer)
from qgis.PyQt.QtGui import QColor

def dark(c, k=140):
    return QColor(c).darker(k).name()

# key in layer name : (field candidates, [(keyword in value, colour, size)], default colour, kind)
STYLE = {
    "ondersteunendwaterdeel": (["type", "fysiek"], [("oever", "#d6e4d8"), ("slik", "#cfd9cf")], "#d6e4d8", "poly"),
    "waterdeel":              (["type"], [("zee", "#9fc6dd"), ("watervlakte", "#a9cfe3"), ("waterloop", "#a9cfe3"),
                                          ("greppel", "#bcd9e8")], "#a9cfe3", "poly"),
    "begroeidterreindeel":    (["fysiek"], [("bos", "#8fbf7f"), ("struik", "#a3c98c"), ("heester", "#a3c98c"),
                                            ("riet", "#c7d8b0"), ("grasland", "#c8e0a8"), ("groenvoorziening", "#b9d7a0"),
                                            ("bouwland", "#dfe2b8"), ("moeras", "#bcd3b5")], "#bcd8a4", "poly"),
    "onbegroeidterreindeel":  (["fysiek"], [("gesloten", "#e3ddd2"), ("open verharding", "#e8e1d4"),
                                            ("half", "#ece4cf"), ("zand", "#efe2bf"), ("onverhard", "#ede3c8"),
                                            ("erf", "#e9e4da")], "#e6e0d5", "poly"),
    "ondersteunendwegdeel":   (["fysiek", "functie"], [("groen", "#c5dcae"), ("gras", "#c5dcae"),
                                                       ("berm", "#d3e2bf")], "#e4dfd4", "poly"),
    "wegdeel":                (["functie"], [("fietspad", "#efc3b0"), ("voetgangers", "#ece6db"), ("voetpad", "#ece6db"),
                                             ("parkeer", "#e2ddd3"), ("ov-baan", "#d9d3e6"), ("spoor", "#d9d3e6"),
                                             ("inrit", "#efe9df"), ("rijbaan", "#fbfaf7")], "#f7f5f0", "poly"),
    "pand":                   ([], [], "#cdbfb2", "poly"),
    "scheiding":              (["type"], [("kademuur", "#5e554d", 0.35), ("muur", "#6b6158", 0.25),
                                          ("damwand", "#5e554d", 0.3), ("geluid", "#7a7166", 0.25)], "#8c8478", "line"),
    "straatmeubilair":        (["type"], [("lichtmast", "#f2b134", 0.7), ("bank", "#8a6d4b", 0.8),
                                          ("afvalbak", "#555555", 0.5), ("paal", "#777777", 0.3),
                                          ("bord", "#4f6d8f", 0.5)], "#666666", "point"),
    "vegetatieobject":        (["type"], [("boom", "#7fb069", 5.0), ("haag", "#8fbf7f", 1.5)], "#8fbf7f", "tree"),
}
DEFAULT_SIZE = {"line": 0.15, "point": 0.4, "tree": 2.0}

def find_field(lyr, cands):
    for c in cands:
        for f in lyr.fields():
            if c in f.name().lower():
                return f.name()
    return None

def symbol(kind, col, size=None):
    if kind == "poly":
        return QgsFillSymbol.createSimple({"color": col, "outline_color": dark(col),
                                           "outline_width": "0.08", "outline_width_unit": "MM"})
    if kind == "line":
        return QgsLineSymbol.createSimple({"line_color": col, "line_width": str(size),
                                           "line_width_unit": "MapUnit", "capstyle": "round"})
    if kind == "point":
        return QgsMarkerSymbol.createSimple({"name": "circle", "color": col, "size": str(size),
                                             "size_unit": "MapUnit", "outline_color": dark(col, 170),
                                             "outline_width": "0.05", "outline_width_unit": "MM"})
    # tree: translucent crown + small trunk dot
    c = QColor(col)
    sym = QgsMarkerSymbol.createSimple({"name": "circle", "color": f"{c.red()},{c.green()},{c.blue()},150",
                                        "size": str(size), "size_unit": "MapUnit",
                                        "outline_color": dark(col), "outline_width": "0.1",
                                        "outline_width_unit": "MM"})
    trunk = QgsSimpleMarkerSymbolLayer.create({"name": "circle", "color": dark(col, 220),
                                               "size": "0.35", "size_unit": "MapUnit",
                                               "outline_style": "no"})
    sym.appendSymbolLayer(trunk)
    return sym

keys = sorted(STYLE, key=len, reverse=True)   # 'ondersteunendwegdeel' before 'wegdeel'
for lyr in QgsProject.instance().mapLayers().values():
    if not hasattr(lyr, "uniqueValues"):      # skip rasters / point clouds
        continue
    name = lyr.name().lower()
    key = next((k for k in keys if k in name), None)
    if not key:
        continue
    cands, rules, default, kind = STYLE[key]
    field = find_field(lyr, cands)
    dsize = DEFAULT_SIZE.get(kind)
    if not field:
        lyr.renderer().setSymbol(symbol(kind, default, dsize))
        print(f"{lyr.name()}: single symbol")
    else:
        cats = []
        values = sorted(str(v) for v in lyr.uniqueValues(lyr.fields().indexOf(field)) if v not in (None, ""))
        for v in values:
            col, size = default, dsize
            for r in rules:
                if r[0] in v.lower():
                    col = r[1]; size = r[2] if len(r) > 2 else dsize
                    break
            cats.append(QgsRendererCategory(v, symbol(kind, col, size), v))
        cats.append(QgsRendererCategory("", symbol(kind, default, dsize), "other"))
        lyr.setRenderer(QgsCategorizedSymbolRenderer(field, cats))
        print(f"{lyr.name()}: '{field}' -> {values}")
    lyr.triggerRepaint()
    lyr.emitStyleChanged()
