"""
Stripkaart (strip map / visgraat) generator - QGIS Processing script

A stripkaart pulls a walking route straight into one vertical line (the "strip", read
from bottom to top) and draws every junction as short stubs for the side roads you pass.
This algorithm derives it automatically from a route line and a road network (e.g. OSM).

Install: Processing Toolbox > Scripts (python icon) > Add Script to Toolbox... and pick this file.
It appears under Scripts > Day 30 > Stripkaart from route.

Method
  1. merge the route into one line (metric CRS)
  2. network minus a buffer around the route = everything that branches off the route
  3. every piece that starts at the buffer edge is a side road; its junction is the nearest
     point on the route, its direction the bearing from that point 15 m into the piece
  4. side roads within the merge distance of each other along the route form one junction
  5. the strip: y = distance along the route (or equal spacing), stubs drawn at their
     real angle relative to the walking direction (or snapped to 45 degrees)
Optionally builds a print layout (A4, split into columns for long routes) and a 300 dpi PNG.
Outputs (in the route CRS, the strip starts at the route start plus an offset, so you can
show it next to the real route): strip lines (strip + stubs) and points (start, junctions, end).
"""
import math
from qgis.PyQt.QtCore import QCoreApplication
from qgis.core import (QgsProcessing, QgsProcessingAlgorithm, QgsProcessingException,
                       QgsProcessingParameterFeatureSource, QgsProcessingParameterNumber,
                       QgsProcessingParameterEnum, QgsProcessingParameterBoolean,
                       QgsProcessingParameterFeatureSink, QgsFeature, QgsFeatureSink, QgsFields,
                       QgsField, QgsGeometry, QgsPointXY, QgsWkbTypes, QgsCoordinateTransform,
                       QgsProject, QgsFeatureRequest, QgsProcessingParameterPoint, QgsProcessingUtils,
                       QgsProcessingParameterString, QgsProcessingParameterFileDestination, QgsRectangle,
                       QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutPoint, QgsLayoutSize,
                       QgsLayoutExporter, QgsTextFormat, QgsTextBufferSettings, QgsPalLayerSettings,
                       QgsVectorLayerSimpleLabeling, QgsProperty, QgsLineSymbol, QgsMarkerSymbol,
                       QgsSingleSymbolRenderer, QgsCategorizedSymbolRenderer, QgsRendererCategory,
                       QgsSymbolLayer, QgsUnitTypes)
from qgis.PyQt.QtGui import QFont, QColor
from qgis.PyQt.QtCore import Qt
import processing


def _enum(*names):
    """Return the first enum value that exists (QGIS 4 scoped names first, then QGIS 3 fallbacks)."""
    import qgis.core as qc
    for n in names:
        obj = qc
        try:
            for part in n.split("."):
                obj = getattr(obj, part)
            return obj
        except AttributeError:
            continue
    raise AttributeError(names[0])
try:
    from qgis.PyQt.QtCore import QMetaType
    T_INT, T_DBL, T_STR = QMetaType.Type.Int, QMetaType.Type.Double, QMetaType.Type.QString
except Exception:
    from qgis.PyQt.QtCore import QVariant
    T_INT, T_DBL, T_STR = QVariant.Int, QVariant.Double, QVariant.String


class StripkaartAlgorithm(QgsProcessingAlgorithm):
    START, END, OUT_ROUTE = "START", "END", "OUT_ROUTE"
    ROUTE, NETWORK, TOL, MINLEN, MERGE = "ROUTE", "NETWORK", "TOL", "MINLEN", "MERGE"
    SPACING, STEP, SCALE, STUB, SNAP, OFFX = "SPACING", "STEP", "SCALE", "STUB", "SNAP", "OFFX"
    OUT_LINES, OUT_POINTS = "OUT_LINES", "OUT_POINTS"
    LAYOUT, TITLE, COLUMNS, PNG = "LAYOUT", "TITLE", "COLUMNS", "PNG"

    def tr(self, s): return QCoreApplication.translate("Stripkaart", s)
    def createInstance(self): return StripkaartAlgorithm()
    def name(self): return "stripkaart"
    def displayName(self): return self.tr("Stripkaart from route")
    def group(self): return self.tr("Day 30")
    def groupId(self): return "day30"
    def shortHelpString(self):
        return self.tr("Creates a scouting stripkaart (strip map / visgraat): the route as one straight "
                       "line read from bottom to top, with a stub for every side road at each junction. "
                       "Give a start and end point (the shortest walking route over the network is computed), or an existing route line. "
                       "Use a road/path network (e.g. OSM highway=*) in a metric CRS.")

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(self.NETWORK, self.tr("Road and path network (lines)"),
                                                              [QgsProcessing.SourceType.TypeVectorLine]))
        self.addParameter(QgsProcessingParameterPoint(self.START, self.tr("Start point (route is computed over the network)"), optional=True))
        self.addParameter(QgsProcessingParameterPoint(self.END, self.tr("End point"), optional=True))
        self.addParameter(QgsProcessingParameterFeatureSource(self.ROUTE, self.tr("…or use an existing route (line) instead of start/end"),
                                                              [QgsProcessing.SourceType.TypeVectorLine], optional=True))
        self.addParameter(QgsProcessingParameterNumber(self.TOL, self.tr("Route buffer / snapping tolerance (m)"),
                                                       QgsProcessingParameterNumber.Type.Double, 6.0, False, 0.5))
        self.addParameter(QgsProcessingParameterNumber(self.MINLEN, self.tr("Ignore side roads shorter than (m)"),
                                                       QgsProcessingParameterNumber.Type.Double, 15.0, False, 0.0))
        self.addParameter(QgsProcessingParameterNumber(self.MERGE, self.tr("Merge side roads closer than (m along route) into one junction"),
                                                       QgsProcessingParameterNumber.Type.Double, 12.0, False, 0.0))
        self.addParameter(QgsProcessingParameterEnum(self.SPACING, self.tr("Junction spacing on the strip"),
                                                     [self.tr("Equal spacing (classic)"), self.tr("Proportional to distance")], False, 0))
        self.addParameter(QgsProcessingParameterNumber(self.STEP, self.tr("Equal spacing: distance between junctions on the strip (map units)"),
                                                       QgsProcessingParameterNumber.Type.Double, 40.0, False, 1.0))
        self.addParameter(QgsProcessingParameterNumber(self.SCALE, self.tr("Proportional: strip length per metre of route"),
                                                       QgsProcessingParameterNumber.Type.Double, 0.25, False, 0.001))
        self.addParameter(QgsProcessingParameterNumber(self.STUB, self.tr("Stub length (map units)"),
                                                       QgsProcessingParameterNumber.Type.Double, 15.0, False, 1.0))
        self.addParameter(QgsProcessingParameterBoolean(self.SNAP, self.tr("Snap stub angles to 45° (classic look)"), True))
        self.addParameter(QgsProcessingParameterNumber(self.OFFX, self.tr("Place the strip this far east of the route start (map units)"),
                                                       QgsProcessingParameterNumber.Type.Double, 500.0))
        self.addParameter(QgsProcessingParameterBoolean(self.LAYOUT, self.tr("Create a print layout in the project"), True))
        self.addParameter(QgsProcessingParameterString(self.TITLE, self.tr("Title (also the layout name)"), "Stripkaart"))
        self.addParameter(QgsProcessingParameterNumber(self.COLUMNS, self.tr("Number of columns on the page (0 = automatic)"),
                                                       QgsProcessingParameterNumber.Type.Integer, 0, False, 0, 8))
        self.addParameter(QgsProcessingParameterFileDestination(self.PNG, self.tr("Export the layout as PNG (300 dpi, optional)"),
                                                                "PNG files (*.png)", optional=True, createByDefault=False))
        self.addParameter(QgsProcessingParameterFeatureSink(self.OUT_ROUTE, self.tr("Route used"),
                                                            QgsProcessing.SourceType.TypeVectorLine, optional=True))
        self.addParameter(QgsProcessingParameterFeatureSink(self.OUT_LINES, self.tr("Stripkaart lines")))
        self.addParameter(QgsProcessingParameterFeatureSink(self.OUT_POINTS, self.tr("Stripkaart points")))

    def processAlgorithm(self, parameters, context, feedback):
        route_src = self.parameterAsSource(parameters, self.ROUTE, context)
        net_src = self.parameterAsSource(parameters, self.NETWORK, context)
        crs = route_src.sourceCrs() if route_src else net_src.sourceCrs()
        if crs.isGeographic():
            raise QgsProcessingException(self.tr("Use layers in a metric (projected) CRS, e.g. EPSG:28992."))
        tol = self.parameterAsDouble(parameters, self.TOL, context)
        minlen = self.parameterAsDouble(parameters, self.MINLEN, context)
        merge = self.parameterAsDouble(parameters, self.MERGE, context)
        proportional = self.parameterAsEnum(parameters, self.SPACING, context) == 1
        step = self.parameterAsDouble(parameters, self.STEP, context)
        scale = self.parameterAsDouble(parameters, self.SCALE, context)
        stub = self.parameterAsDouble(parameters, self.STUB, context)
        snap = self.parameterAsBool(parameters, self.SNAP, context)
        offx = self.parameterAsDouble(parameters, self.OFFX, context)

        # ---------------------------------------------------------------- 1. route as one line
        if route_src:
            parts = [f.geometry() for f in route_src.getFeatures() if f.hasGeometry()]
        else:
            if parameters.get(self.START) in (None, "") or parameters.get(self.END) in (None, ""):
                raise QgsProcessingException(self.tr("Give a start and end point, or a route layer."))
            p0 = self.parameterAsPoint(parameters, self.START, context, crs)
            p1 = self.parameterAsPoint(parameters, self.END, context, crs)
            feedback.pushInfo("Computing the shortest route over the network…")
            res = processing.run("native:shortestpathpointtopoint", {
                "INPUT": parameters[self.NETWORK], "STRATEGY": 0, "DEFAULT_DIRECTION": 2,
                "START_POINT": f"{p0.x()},{p0.y()} [{crs.authid()}]",
                "END_POINT": f"{p1.x()},{p1.y()} [{crs.authid()}]",
                "TOLERANCE": tol, "OUTPUT": "TEMPORARY_OUTPUT"},
                context=context, feedback=feedback, is_child_algorithm=True)
            rl = QgsProcessingUtils.mapLayerFromString(res["OUTPUT"], context)
            parts = []
            for f in rl.getFeatures():
                g = QgsGeometry(f.geometry())
                if rl.crs() != crs:
                    g.transform(QgsCoordinateTransform(rl.crs(), crs, QgsProject.instance()))
                parts.append(g)
        if not parts or all(p.isEmpty() for p in parts):
            raise QgsProcessingException(self.tr("No route found: check that start and end lie near the network."))
        route = QgsGeometry.unaryUnion(parts).mergeLines()
        if route.isMultipart():
            lines = route.asMultiPolyline()
            if len(lines) != 1:
                raise QgsProcessingException(self.tr(f"The route consists of {len(lines)} separate pieces; "
                                                     "make it one continuous line first."))
            route = QgsGeometry.fromPolylineXY(lines[0])
        L = route.length()
        feedback.pushInfo(f"Route length: {L:.0f} m")
        rf = QgsFields(); rf.append(QgsField("length_m", T_DBL))
        rsink, rid = self.parameterAsSink(parameters, self.OUT_ROUTE, context, rf, QgsWkbTypes.Type.LineString, crs)
        if rsink:
            f = QgsFeature(rf); f.setGeometry(route); f.setAttributes([L]); rsink.addFeature(f, QgsFeatureSink.Flag.FastInsert)

        # ---------------------------------------------------------------- 2. network minus route buffer
        zone = route.buffer(tol, 8)
        near = route.buffer(tol * 2, 4)
        to_crs = QgsCoordinateTransform(net_src.sourceCrs(), crs, QgsProject.instance())
        rect = zone.boundingBox().buffered(50)
        if net_src.sourceCrs() != crs:
            rect = to_crs.transformBoundingBox(rect, QgsCoordinateTransform.TransformDirection.ReverseTransform)
        req = QgsFeatureRequest().setFilterRect(rect)
        branches = []                                   # (m along route, bearing relative to walking direction)
        for f in net_src.getFeatures(req):
            if feedback.isCanceled(): break
            g = QgsGeometry(f.geometry())
            if g.isEmpty(): continue
            if net_src.sourceCrs() != crs: g.transform(to_crs)
            if not g.intersects(near): continue
            rest = g.difference(zone)
            if rest.isEmpty(): continue
            pieces = rest.asMultiPolyline() if rest.isMultipart() else [rest.asPolyline()]
            for pl in pieces:
                if len(pl) < 2: continue
                piece = QgsGeometry.fromPolylineXY(pl)
                if piece.length() < minlen: continue
                for end_pt, sign in ((pl[0], 1), (pl[-1], -1)):
                    if route.distance(QgsGeometry.fromPointXY(end_pt)) > tol * 1.6: continue
                    m = route.lineLocatePoint(QgsGeometry.fromPointXY(end_pt))
                    if m < 1 or m > L - 1: continue                       # ignore the route ends themselves
                    jp = route.interpolate(m).asPoint()
                    far = piece.interpolate(min(15.0, piece.length() * 0.9) if sign == 1
                                            else max(0.0, piece.length() - 15.0)).asPoint()
                    a = route.interpolate(max(0.0, m - 5)).asPoint(); b = route.interpolate(min(L, m + 5)).asPoint()
                    fwd = math.atan2(b.x() - a.x(), b.y() - a.y())                 # bearing of walking direction
                    br = math.atan2(far.x() - jp.x(), far.y() - jp.y())            # bearing of side road
                    rel = (math.degrees(br - fwd) + 540) % 360 - 180               # -180..180, + = right
                    branches.append((m, rel))

        # ---------------------------------------------------------------- 3. group into junctions
        branches.sort()
        junctions = []
        for m, rel in branches:
            if junctions and m - junctions[-1]["m"][-1] <= merge:
                j = junctions[-1]
                if all(abs(((rel - r) + 180) % 360 - 180) > 20 for r in j["rel"]):   # skip near-duplicate stubs
                    j["rel"].append(rel)
                j["m"].append(m)
            else:
                junctions.append({"m": [m], "rel": [rel]})
        feedback.pushInfo(f"{len(junctions)} junctions, {sum(len(j['rel']) for j in junctions)} side roads")

        # ---------------------------------------------------------------- 4. build the strip
        x0, y0 = route.interpolate(0).asPoint().x() + offx, route.interpolate(0).asPoint().y()
        def ypos(i, m):
            return y0 + (m * scale if proportional else (i + 1) * step)
        top = y0 + (L * scale if proportional else (len(junctions) + 1) * step)

        lf = QgsFields()
        for n, t in (("type", T_STR), ("junction", T_INT), ("dist_m", T_DBL), ("side", T_STR), ("angle", T_DBL)):
            lf.append(QgsField(n, t))
        lsink, lid = self.parameterAsSink(parameters, self.OUT_LINES, context, lf, QgsWkbTypes.Type.LineString, crs)
        pf = QgsFields()
        for n, t in (("type", T_STR), ("junction", T_INT), ("dist_m", T_DBL), ("label", T_STR)):
            pf.append(QgsField(n, t))
        psink, pid = self.parameterAsSink(parameters, self.OUT_POINTS, context, pf, QgsWkbTypes.Type.Point, crs)

        def add_line(pts, attrs):
            f = QgsFeature(lf); f.setGeometry(QgsGeometry.fromPolylineXY(pts)); f.setAttributes(attrs)
            lsink.addFeature(f, QgsFeatureSink.Flag.FastInsert)
        def add_point(p, attrs):
            f = QgsFeature(pf); f.setGeometry(QgsGeometry.fromPointXY(p)); f.setAttributes(attrs)
            psink.addFeature(f, QgsFeatureSink.Flag.FastInsert)

        add_line([QgsPointXY(x0, y0), QgsPointXY(x0, top)], ["strip", None, L, None, None])
        add_point(QgsPointXY(x0, y0), ["start", 0, 0.0, "start"])
        add_point(QgsPointXY(x0, top), ["end", len(junctions) + 1, L, f"end · {L / 1000:.1f} km"])
        for i, j in enumerate(junctions):
            m = sum(j["m"]) / len(j["m"]); y = ypos(i, m)
            add_point(QgsPointXY(x0, y), ["junction", i + 1, m, f"{i + 1}"])
            for rel in j["rel"]:
                a = round(rel / 45.0) * 45.0 if snap else rel
                if abs(a) < 1:                    # a side road straight ahead cannot be drawn on a strip: tilt it
                    a = 20.0 if rel >= 0 else -20.0
                ex, ey = x0 + stub * math.sin(math.radians(a)), y + stub * math.cos(math.radians(a))
                side = "right" if a > 0 else "left" if a < 0 else "back"
                add_line([QgsPointXY(x0, y), QgsPointXY(ex, ey)], ["stub", i + 1, m, side, a])
        # remember what the layout step (main thread, after the run) needs
        self._lay = dict(
            make=self.parameterAsBool(parameters, self.LAYOUT, context),
            title=self.parameterAsString(parameters, self.TITLE, context) or "Stripkaart",
            cols=self.parameterAsInt(parameters, self.COLUMNS, context),
            png=self.parameterAsFileOutput(parameters, self.PNG, context) if parameters.get(self.PNG) else "",
            lid=lid, pid=pid, crs=crs, x0=x0, y0=y0, top=top, stub=stub, L=L, nj=len(junctions),
            ys=[ypos(i, sum(j["m"]) / len(j["m"])) for i, j in enumerate(junctions)])
        return {self.OUT_ROUTE: rid, self.OUT_LINES: lid, self.OUT_POINTS: pid}

    # ==================================================================== print layout + PNG
    def postProcessAlgorithm(self, context, feedback):
        d = getattr(self, "_lay", None)
        if not d or not (d["make"] or d["png"]):
            return {}
        src_l = QgsProcessingUtils.mapLayerFromString(d["lid"], context)
        src_p = QgsProcessingUtils.mapLayerFromString(d["pid"], context)
        if not src_l or not src_p:
            feedback.reportError("Could not find the stripkaart layers for the layout.")
            return {}
        proj = QgsProject.instance()
        title = d["title"]

        # --- own styled copies, so the layout keeps working whatever happens to the outputs
        lines = src_l.materialize(QgsFeatureRequest()); lines.setName(f"{title} – lines (print layout)")
        pts = src_p.materialize(QgsFeatureRequest()); pts.setName(f"{title} – points (print layout)")
        PROP_W = _enum("QgsSymbolLayer.Property.StrokeWidth", "QgsSymbolLayer.PropertyStrokeWidth")
        ls = QgsLineSymbol.createSimple({"color": "0,0,0,255", "width": "0.8", "capstyle": "round", "joinstyle": "round"})
        ls.symbolLayer(0).setDataDefinedProperty(PROP_W, QgsProperty.fromExpression(
            "CASE WHEN \"type\" = 'strip' THEN 1.2 ELSE 0.8 END"))
        lines.setRenderer(QgsSingleSymbolRenderer(ls))
        start = QgsMarkerSymbol.createSimple({"name": "circle", "color": "0,0,0,255", "size": "3.6",
                                             "outline_style": "no"})
        end = QgsMarkerSymbol.createSimple({"name": "circle", "color": "255,255,255,255", "size": "4.2",
                                           "outline_color": "0,0,0,255", "outline_width": "0.8"})
        pts.setRenderer(QgsCategorizedSymbolRenderer("type", [
            QgsRendererCategory("start", start, "start"), QgsRendererCategory("end", end, "end")]))
        # labels: junction number + distance on the left, start below, end above
        fmt = QgsTextFormat(); fmt.setFont(QFont("Poppins")); fmt.setSize(8.5)
        fmt.setColor(QColor(0, 0, 0))
        buf = QgsTextBufferSettings(); buf.setEnabled(True); buf.setSize(0.8); buf.setColor(QColor(255, 255, 255))
        fmt.setBuffer(buf)
        pal = QgsPalLayerSettings()
        pal.isExpression = True
        pal.fieldName = ("CASE WHEN \"type\" = 'junction' THEN \"label\" || '   ' || "
                         "format_number(\"dist_m\", 0) || ' m' ELSE \"label\" END")
        pal.setFormat(fmt)
        pal.placement = _enum("Qgis.LabelPlacement.OverPoint", "QgsPalLayerSettings.OverPoint")
        P = lambda n: _enum(f"QgsPalLayerSettings.Property.{n}", f"QgsPalLayerSettings.{n}")
        pal.dataDefinedProperties().setProperty(P("OffsetQuad"), QgsProperty.fromExpression(
            "CASE WHEN \"type\" = 'start' THEN 7 WHEN \"type\" = 'end' THEN 1 ELSE 3 END"))
        pal.dataDefinedProperties().setProperty(P("OffsetXY"), QgsProperty.fromExpression(
            "CASE WHEN \"type\" = 'start' THEN '0,2.5' WHEN \"type\" = 'end' THEN '0,-2.8' ELSE '-2.5,0' END"))
        pal.offsetUnits = _enum("Qgis.RenderUnit.Millimeters", "QgsUnitTypes.RenderMillimeters")
        pts.setLabeling(QgsVectorLayerSimpleLabeling(pal)); pts.setLabelsEnabled(True)
        proj.addMapLayer(lines, False); proj.addMapLayer(pts, False)
        grp = proj.layerTreeRoot().insertGroup(0, f"{title} – print layout")
        for lyr in (pts, lines):
            grp.addLayer(lyr).setItemVisibilityChecked(False)    # only drawn in the layout
        grp.setExpanded(False)

        # --- page geometry: split the strip into columns, same scale everywhere
        x0, y0, top, stub = d["x0"], d["y0"], d["top"], d["stub"]
        pad = stub * 1.2
        T = (top - y0) + 2 * pad
        target = 9.0 / stub                                   # mm on paper per map unit: stubs ~9 mm long
        cols = d["cols"]
        if cols <= 0:
            cols = max(1, min(6, math.ceil(T * target / 230.0)))
        landscape = cols >= 4
        PW, PH = (297.0, 210.0) if landscape else (210.0, 297.0)
        M, HEAD, FOOT = 12.0, 26.0, 12.0
        avail_h = PH - 2 * M - HEAD - FOOT
        col_w = (PW - 2 * M) / cols
        # section boundaries: equal heights, moved into the gap between neighbouring junctions
        ys = d["ys"]
        bounds = [y0 - pad]
        for k in range(1, cols):
            b = y0 + k * (top - y0) / cols
            below = [y for y in ys if y <= b]; above = [y for y in ys if y > b]
            if below and above:
                b = (below[-1] + above[0]) / 2
            bounds.append(b)
        bounds.append(top + pad)
        hmax = max(bounds[k + 1] - bounds[k] for k in range(cols))
        mpu = min(avail_h / hmax, col_w / (4.5 * stub))       # mm per map unit, keep room for labels
        layout = QgsPrintLayout(proj); layout.initializeDefaults(); layout.setName(title)
        layout.pageCollection().page(0).setPageSize(QgsLayoutSize(PW, PH))

        def label(text, x, y, w, h, family="Poppins", size=9.0, bold=False, italic=False,
                  colour=(0, 0, 0), align=Qt.AlignmentFlag.AlignLeft):
            it = QgsLayoutItemLabel(layout)
            f = QFont(family); f.setBold(bold); f.setItalic(italic)
            tf = QgsTextFormat(); tf.setFont(f); tf.setSize(size); tf.setColor(QColor(*colour))
            it.setTextFormat(tf); it.setText(text); it.setHAlign(align)
            it.attemptMove(QgsLayoutPoint(x, y)); it.attemptResize(QgsLayoutSize(w, h))
            layout.addLayoutItem(it)
            return it

        label(title, M, M, PW - 2 * M, 12, family="Lora", size=24, bold=True, italic=True)
        label(f"{d['L'] / 1000:.2f} km  ·  {d['nj']} junctions  ·  read from bottom (start) to top (end)",
              M, M + 12, PW - 2 * M, 7, size=9, colour=(90, 90, 90))
        base = PH - M - FOOT                                   # all columns share the bottom line
        for k in range(cols):
            hu = bounds[k + 1] - bounds[k]
            wu = col_w / mpu
            mp = QgsLayoutItemMap(layout)
            mp.attemptMove(QgsLayoutPoint(M + k * col_w, base - hu * mpu))
            mp.attemptResize(QgsLayoutSize(col_w, hu * mpu))
            mp.setCrs(d["crs"])
            mp.zoomToExtent(QgsRectangle(x0 - wu * 0.55, bounds[k], x0 + wu * 0.45, bounds[k + 1]))
            mp.setLayers([pts, lines]); mp.setKeepLayerSet(True)
            mp.setFrameEnabled(False); mp.setBackgroundEnabled(False)
            layout.addLayoutItem(mp)
            if cols > 1:
                label(f"part {k + 1}/{cols}", M + k * col_w, base + 1.5, col_w, 5, size=7,
                      colour=(120, 120, 120), align=Qt.AlignmentFlag.AlignHCenter)
        label("Made with QGIS", M, PH - M - 4, PW - 2 * M, 5, size=7, colour=(120, 120, 120),
              align=Qt.AlignmentFlag.AlignRight)

        out = {}
        if d["make"]:
            mgr = proj.layoutManager()
            old = mgr.layoutByName(title)
            if old: mgr.removeLayout(old)
            mgr.addLayout(layout)
            out[self.LAYOUT] = title
            feedback.pushInfo(f"Print layout '{title}' created ({cols} column(s), "
                              f"{'A4 landscape' if landscape else 'A4 portrait'}).")
        if d["png"]:
            st = QgsLayoutExporter.ImageExportSettings(); st.dpi = 300
            res = QgsLayoutExporter(layout).exportToImage(d["png"], st)
            if res == QgsLayoutExporter.ExportResult.Success:
                feedback.pushInfo(f"PNG written: {d['png']}"); out[self.PNG] = d["png"]
            else:
                feedback.reportError(f"PNG export failed (code {res}).")
        return out
