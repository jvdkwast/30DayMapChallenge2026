"""
Day 20 – Hexagons: "Polder Pioneers" board styling
Run in the QGIS Python console AFTER hex_board.py (layer 'hex_board' must exist).

Creates / styles:
  1. board_frame  – a sea-blue frame with a wooden rim around the board
  2. hex_board    – resource tiles: colour + gap lines + 3D bevel + icon + share badge
  3. ferry_ports  – harbour tokens on the sea edge

Icons are SVG files in ICON_DIR (grain, dairy, flowers, wood, brick, sand, water, sea, anchor).
"""
from qgis.core import (
    QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, QgsPointXY, QgsField,
    QgsFillSymbol, QgsMarkerSymbol, QgsSimpleFillSymbolLayer,
    QgsCentroidFillSymbolLayer, QgsFontMarkerSymbolLayer, QgsSvgMarkerSymbolLayer,
    QgsSimpleMarkerSymbolLayer, QgsCategorizedSymbolRenderer, QgsRendererCategory,
    QgsSingleSymbolRenderer, QgsEffectStack, QgsDropShadowEffect,
    QgsInnerShadowEffect, QgsDrawSourceEffect, QgsPalLayerSettings,
    QgsTextFormat, QgsTextBackgroundSettings, QgsTextBufferSettings,
    QgsVectorLayerSimpleLabeling, Qgis, QgsCoordinateReferenceSystem, QgsProperty,
)
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import QSizeF, QPointF, QVariant, Qt
import processing

# ------------------------------------------------------------------ settings
HEX_SIZE   = 10000          # same as in hex_board.py (map units, m)
ICON_DIR   = "/home/jvdkwast/30DayMapChallenge2026/Day20/icons"   # folder with the .svg icons
TEXT_FONT  = "Poppins"
GAP_COLOR  = "#f3e6c4"      # cream "cardboard" between tiles
FRAME_SEA  = "#1f5f8b"
FRAME_RIM  = "#7a4a22"      # wooden rim

S = HEX_SIZE / 10000.0      # scale factor for all map-unit sizes

RESOURCES = {
    #  key        label                      fill       icon
    "grain":   ("Grain – arable fields",    "#e8b923", "grain"),
    "dairy":   ("Dairy – grassland",        "#7cc242", "dairy"),
    "flowers": ("Flowers – bulbs & glass",  "#e85d8a", "flowers"),
    "wood":    ("Wood – forest",            "#2e6b34", "wood"),
    "brick":   ("Brick – built-up",         "#b5532f", "brick"),
    "sand":    ("Sand – dunes & heath",     "#d9b26a", "sand"),
    "water":   ("Water – lakes & marsh",    "#4fa3c7", "water"),
    "sea":     ("Sea",                      "#2a73a8", "sea"),
}

MU = Qgis.RenderUnit.MapUnits
MM = Qgis.RenderUnit.Millimeters

board = QgsProject.instance().mapLayersByName("hex_board")[0]
crs = board.crs()


# ------------------------------------------------------------------ 1. frame
def make_frame():
    for old in QgsProject.instance().mapLayersByName("board_frame"):
        QgsProject.instance().removeMapLayer(old)
    diss = processing.run("native:dissolve",
                          {"INPUT": board, "OUTPUT": "memory:"})["OUTPUT"]
    buf = processing.run("native:buffer", {
        "INPUT": diss, "DISTANCE": 0.9 * HEX_SIZE, "SEGMENTS": 1,
        "JOIN_STYLE": 2, "MITER_LIMIT": 4, "DISSOLVE": True,
        "OUTPUT": "memory:"})["OUTPUT"]
    buf.setName("board_frame")

    sea = QgsSimpleFillSymbolLayer(QColor(FRAME_SEA), strokeColor=QColor(FRAME_RIM))
    sea.setStrokeWidth(0.18 * HEX_SIZE)
    sea.setStrokeWidthUnit(MU)
    sym = QgsFillSymbol([sea])
    fx = QgsEffectStack()
    shadow = QgsDropShadowEffect()
    shadow.setBlurLevel(6); shadow.setOffsetDistance(2.5); shadow.setOpacity(0.55)
    fx.appendEffect(shadow)
    fx.appendEffect(QgsDrawSourceEffect())
    sea.setPaintEffect(fx)
    buf.setRenderer(QgsSingleSymbolRenderer(sym))
    QgsProject.instance().addMapLayer(buf, False)
    QgsProject.instance().layerTreeRoot().addLayer(buf)   # bottom of the TOC
    return buf


# ------------------------------------------------------------------ 2. tiles
def tile_symbol(fill_hex, icon):
    # base tile: colour + thick cream stroke = gap between tiles
    base = QgsSimpleFillSymbolLayer(QColor(fill_hex), strokeColor=QColor(GAP_COLOR))
    base.setStrokeWidth(0.07 * HEX_SIZE)
    base.setStrokeWidthUnit(MU)
    base.setPenJoinStyle(Qt.PenJoinStyle.RoundJoin)
    fx = QgsEffectStack()
    ds = QgsDropShadowEffect()
    ds.setBlurLevel(3); ds.setOffsetDistance(1.0); ds.setOpacity(0.45)
    fx.appendEffect(ds)
    fx.appendEffect(QgsDrawSourceEffect())
    inner = QgsInnerShadowEffect()        # bevel: dark lower-right edge
    inner.setBlurLevel(4); inner.setOffsetDistance(1.2)
    inner.setOffsetAngle(315); inner.setOpacity(0.45)
    fx.appendEffect(inner)
    base.setPaintEffect(fx)

    # icon at the centroid, lifted a bit so the badge fits below
    fm = QgsSvgMarkerSymbolLayer(f"{ICON_DIR}/{icon}.svg")
    fm.setSize(0.42 * HEX_SIZE); fm.setSizeUnit(MU)
    fm.setOffset(QPointF(0, -0.14 * HEX_SIZE)); fm.setOffsetUnit(MU)
    centroid = QgsCentroidFillSymbolLayer()
    centroid.setPointOnSurface(True)
    centroid.setSubSymbol(QgsMarkerSymbol([fm]))
    return QgsFillSymbol([base, centroid])


def style_tiles():
    cats = []
    for key, (label, col, icon) in RESOURCES.items():
        cats.append(QgsRendererCategory(key, tile_symbol(col, icon), label))
    board.setRenderer(QgsCategorizedSymbolRenderer("resource", cats))

    # share badge: round cream token with the dominance % (land tiles only)
    s = QgsPalLayerSettings()
    s.isExpression = True
    s.fieldName = ("CASE WHEN \"resource\" = 'sea' THEN NULL "
                   "WHEN \"share\" <= 1 THEN round(\"share\" * 100) "
                   "ELSE round(\"share\") END")
    s.placement = Qgis.LabelPlacement.OverPoint
    s.yOffset = 0.26 * HEX_SIZE
    s.offsetUnits = MU
    s.displayAll = True
    s.obstacle = False

    tf = QgsTextFormat()
    f = QFont(TEXT_FONT); f.setBold(True)
    tf.setFont(f)
    tf.setSize(0.15 * HEX_SIZE); tf.setSizeUnit(MU)
    tf.setColor(QColor("#3b2a1a"))
    bg = QgsTextBackgroundSettings()
    bg.setEnabled(True)
    bg.setType(QgsTextBackgroundSettings.ShapeType.ShapeCircle)
    bg.setSizeType(QgsTextBackgroundSettings.SizeType.SizeBuffer)
    bg.setSize(QSizeF(0.05 * HEX_SIZE, 0.05 * HEX_SIZE)); bg.setSizeUnit(MU)
    bg.setFillColor(QColor("#fff6dc"))
    bg.setStrokeColor(QColor("#7a4a22"))
    bg.setStrokeWidth(0.012 * HEX_SIZE); bg.setStrokeWidthUnit(MU)
    tf.setBackground(bg)
    s.setFormat(tf)

    board.setLabeling(QgsVectorLayerSimpleLabeling(s))
    board.setLabelsEnabled(True)
    board.triggerRepaint()


# ------------------------------------------------------------------ 3. ports
PORTS = [  # name, RD x, RD y  (approximate harbour mouths)
    ("Den Helder",        113000, 553500),
    ("Harlingen",         156500, 577000),
    ("Eemshaven",         252500, 608000),
    ("IJmuiden",           99500, 497500),
    ("Hoek van Holland",   67500, 445500),
    ("Vlissingen",         30500, 385000),
]


WEST_PORTS = ["Den Helder", "IJmuiden", "Hoek van Holland", "Vlissingen"]


def make_ports():
    for old in QgsProject.instance().mapLayersByName("ferry_ports"):
        QgsProject.instance().removeMapLayer(old)
    lyr = QgsVectorLayer(f"Point?crs={crs.authid()}", "ferry_ports", "memory")
    pr = lyr.dataProvider()
    pr.addAttributes([QgsField("name", QVariant.String)])
    lyr.updateFields()

    # snap each port to the nearest sea tile (or the board edge)
    sea_tiles = [f.geometry() for f in board.getFeatures()
                 if f["resource"] == "sea"]
    feats = []
    for name, x, y in PORTS:
        p = QgsGeometry.fromPointXY(QgsPointXY(x, y))
        if sea_tiles:
            best = min(sea_tiles, key=lambda g: g.distance(p))
            if best.distance(p) < 2.5 * HEX_SIZE:
                p = best.centroid()
        f = QgsFeature(lyr.fields()); f.setGeometry(p); f["name"] = name
        feats.append(f)
    pr.addFeatures(feats)

    token = QgsSimpleMarkerSymbolLayer(Qgis.MarkerShape.Circle)
    token.setSize(0.40 * HEX_SIZE); token.setSizeUnit(MU)
    token.setColor(QColor("#fff6dc")); token.setStrokeColor(QColor(FRAME_RIM))
    token.setStrokeWidth(0.02 * HEX_SIZE); token.setStrokeWidthUnit(MU)
    anchor = QgsSvgMarkerSymbolLayer(f"{ICON_DIR}/anchor.svg")
    anchor.setSize(0.24 * HEX_SIZE); anchor.setSizeUnit(MU)
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol([token, anchor])))

    s = QgsPalLayerSettings()
    s.fieldName = "name"
    # label on the sea side of the token: left for the west-coast ports, right for the others
    s.placement = Qgis.LabelPlacement.OverPoint
    s.offsetUnits = MU
    P = getattr(QgsPalLayerSettings, "Property", QgsPalLayerSettings)
    left = "\"name\" IN (" + ", ".join(f"'{n}'" for n in WEST_PORTS) + ")"
    dd = s.dataDefinedProperties()
    dd.setProperty(P.OffsetQuad, QgsProperty.fromExpression(
        f"CASE WHEN {left} THEN 3 ELSE 5 END"))
    off = 0.26 * HEX_SIZE
    dd.setProperty(P.OffsetXY, QgsProperty.fromExpression(
        f"CASE WHEN {left} THEN '-{off},0' ELSE '{off},0' END"))
    s.setDataDefinedProperties(dd)
    tf = QgsTextFormat()
    f = QFont(TEXT_FONT); f.setBold(True); tf.setFont(f)
    tf.setSize(0.16 * HEX_SIZE); tf.setSizeUnit(MU)
    tf.setColor(QColor("white"))
    buf = QgsTextBufferSettings(); buf.setEnabled(True)
    buf.setSize(0.02 * HEX_SIZE); buf.setSizeUnit(MU)
    buf.setColor(QColor("#123a57")); tf.setBuffer(buf)
    s.setFormat(tf)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(s))
    lyr.setLabelsEnabled(True)
    QgsProject.instance().addMapLayer(lyr)
    return lyr


make_frame()
style_tiles()
make_ports()
print("Board styled: board_frame, hex_board, ferry_ports")
