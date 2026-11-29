"""
Day 29 - Raster  |  builds the graphical model "Burn river and extract channel network"
and saves it as a .model3 file (in your Processing models folder and in OUT_DIR).

Chain:  DEM ─ Fill NoData ─ burn river (−depth, all touched) ─ Fill sinks (Wang & Liu)
        ─ Strahler order from DEM and flow direction ─ Channel network and drainage basins

Run once in the QGIS Python console (QGIS 4.4). The model then appears in the
Processing Toolbox under Models > Hydrology, and opens in the Model Designer.
"""
import os
from qgis.core import (QgsApplication, QgsProcessingModelAlgorithm, QgsProcessingModelParameter,
                       QgsProcessingModelChildAlgorithm, QgsProcessingModelChildParameterSource as Src,
                       QgsProcessingModelOutput, QgsProcessingParameterRasterLayer,
                       QgsProcessingParameterVectorLayer, QgsProcessingParameterNumber, QgsProcessing)
from qgis.PyQt.QtCore import QPointF

OUT_DIR = "E:/30DayMapChallenge2026/Day29"
NAME = "Burn river and extract channel network"

m = QgsProcessingModelAlgorithm(NAME, "Hydrology", "day29_burn_channels")
m.setHelpContent({"ALG_DESC": "Burns a river line into a DEM so D8 flow follows the real river, "
                              "then fills sinks and derives flow direction, Strahler order, "
                              "channel network and drainage basins with the native QGIS 4.4 tools."})

# ---------------------------------------------------------------- model inputs
def add_param(defn, x, y):
    mp = QgsProcessingModelParameter(defn.name()); mp.setPosition(QPointF(x, y))
    m.addModelParameter(defn, mp)

add_param(QgsProcessingParameterRasterLayer("dem", "DEM"), 120, 60)
add_param(QgsProcessingParameterVectorLayer("river", "River line to burn in",
                                            [QgsProcessing.SourceType.TypeVectorLine]), 420, 60)
add_param(QgsProcessingParameterNumber("burn_depth", "Burn depth (m)",
                                       QgsProcessingParameterNumber.Type.Double, 5.0, False, 0.0), 720, 60)
add_param(QgsProcessingParameterNumber("fill_distance", "Max. distance for NoData filling (pixels)",
                                       QgsProcessingParameterNumber.Type.Integer, 100, False, 1), 120, 140)
add_param(QgsProcessingParameterNumber("min_slope", "Minimum slope for Fill sinks (degrees)",
                                       QgsProcessingParameterNumber.Type.Double, 0.01, False, 0.0), 420, 140)
add_param(QgsProcessingParameterNumber("channel_threshold", "Minimum Strahler order for channels",
                                       QgsProcessingParameterNumber.Type.Integer, 6, False, 1), 720, 140)

# ---------------------------------------------------------------- helper for child algorithms
def child(alg_id, cid, desc, x, y, sources, outputs=None):
    c = QgsProcessingModelChildAlgorithm(alg_id)
    c.setChildId(cid); c.setDescription(desc); c.setPosition(QPointF(x, y))
    for pname, src in sources.items():
        c.addParameterSources(pname, [src])
    if outputs:
        outs = {}
        for out_name, label in outputs.items():
            o = QgsProcessingModelOutput(label)
            o.setChildId(cid); o.setChildOutputName(out_name); o.setDescription(label)
            outs[label] = o
        c.setModelOutputs(outs)
    m.addChildAlgorithm(c)
    return cid

# 1. fill NoData (water surfaces, quarries) - also makes the copy we burn into
child("gdal:fillnodata", "fillnodata", "Fill NoData", 120, 260, {
    "INPUT": Src.fromModelParameter("dem"),
    "BAND": Src.fromStaticValue(1),
    "DISTANCE": Src.fromModelParameter("fill_distance"),
    "ITERATIONS": Src.fromStaticValue(0),
})

# 2. burn the river in: add −depth to every pixel the line touches (in place)
child("gdal:rasterize_over_fixed_value", "burn", "Burn river into DEM", 420, 340, {
    "INPUT": Src.fromModelParameter("river"),
    "INPUT_RASTER": Src.fromChildOutput("fillnodata", "OUTPUT"),
    "BURN": Src.fromExpression("-1 * @burn_depth"),
    "ADD": Src.fromStaticValue(True),
    "EXTRA": Src.fromStaticValue("-at"),
}, {"OUTPUT": "Burned DEM"})

# 3. fill sinks + flow direction
child("native:fillsinkswangliu", "fillsinks", "Fill sinks (Wang & Liu)", 420, 440, {
    "INPUT": Src.fromChildOutput("burn", "OUTPUT"),
    "BAND": Src.fromStaticValue(1),
    "MIN_SLOPE": Src.fromModelParameter("min_slope"),
}, {"OUTPUT_FILLED_DEM": "Filled DEM", "OUTPUT_FLOW_DIRECTIONS": "Flow direction"})

# 4. Strahler order (raw orders, threshold 1)
child("native:strahlerorderfromflowdirection", "strahler", "Strahler order", 420, 540, {
    "INPUT": Src.fromChildOutput("fillsinks", "OUTPUT_FILLED_DEM"),
    "INPUT_FLOW_DIRECTION": Src.fromChildOutput("fillsinks", "OUTPUT_FLOW_DIRECTIONS"),
    "THRESHOLD": Src.fromStaticValue(1),
}, {"OUTPUT": "Strahler order"})

# 5. channel network and drainage basins
child("native:channelnetworkfromflowdirandorder", "channels", "Channel network and drainage basins", 420, 640, {
    "INPUT_DEM": Src.fromChildOutput("fillsinks", "OUTPUT_FILLED_DEM"),
    "INPUT_FLOW_DIR": Src.fromChildOutput("fillsinks", "OUTPUT_FLOW_DIRECTIONS"),
    "INPUT_STRAHLER": Src.fromChildOutput("strahler", "OUTPUT"),
    "THRESHOLD": Src.fromModelParameter("channel_threshold"),
    "SUBBASINS": Src.fromStaticValue(True),
}, {"CHANNELS": "Channels", "BASINS": "Drainage basins"})

# ---------------------------------------------------------------- save
ok, errors = m.validate()
if not ok:
    print("Model validation messages:", errors)
targets = [os.path.join(QgsApplication.qgisSettingsDirPath(), "processing", "models", "day29_burn_channels.model3"),
           os.path.join(OUT_DIR, "day29_burn_channels.model3")]
for t in targets:
    os.makedirs(os.path.dirname(t), exist_ok=True)
    print(("Saved: " if m.toFile(t) else "Could not save: ") + t)
prov = QgsApplication.processingRegistry().providerById("model")
if prov: prov.refreshAlgorithms()
print("Find it under Processing Toolbox > Models > Hydrology >", NAME)
