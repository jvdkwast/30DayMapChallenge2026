# Fix sites_all: run in the QGIS Python console with the 'sites_all' layer loaded.
from qgis.core import QgsProject, QgsGeometry, QgsPointXY, edit

layer = QgsProject.instance().mapLayersByName('sites_all')[0]

# 1) wrong geocodes -> corrected (lon, lat), EPSG:4326
MOVE = {
    'Santa Fe':                     (-60.70, -31.63),   # was province centroid
    'Middle Paraná River wetlands': (-60.58, -31.62),   # floodplain east of Santa Fe city
    'Msimbazi':                     (39.26, -6.83),     # was a shop in Kilimanjaro; Msimbazi valley, Dar es Salaam
    'La Paz Bay':                   (-110.40, 24.25),   # was a road near Cabo San Lucas
    'Niger Delta':                  (6.20, 4.90),       # was a road in Akure
    'Atrato River Delta':           (-76.95, 8.05),     # was Atrato municipality inland
    'Kilifi':                       (39.85, -3.63),     # was county centroid; Kilifi town/creek
    'Yamuna floodplain, Delhi':     (77.27, 28.62),     # was a building near Raisina Hill
    'Pearl River Delta':            (113.45, 22.60),    # was an expressway near Macau
}
# 2) resolve 'mixed' classes (majority/topic of the papers)
CLASS = {'Mombasa': 'administrative',   # 2 of 3 cases are city studies
         'Tiko': 'natural'}             # both papers are about mangroves near Tiko
# 3) points to remove (wrong place, add by hand later)
REMOVE = {"Pu'an"}                      # geocoded to Guizhou, should be Yangtze River Delta

idx_class = layer.fields().indexOf('case_class')
with edit(layer):
    n_null = n_move = n_cls = n_rm = 0
    for f in layer.getFeatures():
        g = f.geometry(); place = f['place']
        if g is None or g.isNull() or g.isEmpty():
            layer.deleteFeature(f.id()); n_null += 1; continue
        if place in REMOVE:
            layer.deleteFeature(f.id()); n_rm += 1; continue
        if place in MOVE:
            layer.changeGeometry(f.id(), QgsGeometry.fromPointXY(QgsPointXY(*MOVE[place]))); n_move += 1
        if place in CLASS and str(f['case_class']).startswith('mixed'):
            layer.changeAttributeValue(f.id(), idx_class, CLASS[place]); n_cls += 1
print(f"deleted empty: {n_null}, moved: {n_move}, class fixed: {n_cls}, removed: {n_rm}")
print("Remaining features:", layer.featureCount())
