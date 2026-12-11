# Paso 19: datos para la escena 3D de la zona de detalle a las 17:00 (alrededor de la Fundación Biodiversidad).
# Edificios de Catastro con altura = mediana del MDS normalizado; árboles de la cartografía 1:500 con altura del MDS normalizado;
# tramos de la red con su fracción al sol a las 17:00. Salida en EPSG:25830.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, statistics
from osgeo import gdal
import numpy as np
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsRectangle,
    QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsFeatureRequest, QgsGeometry, QgsPointXY)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; OUT = B + r"\OUTPUT\resultados\escena3d_17h.gpkg"
C30 = QgsCoordinateReferenceSystem("EPSG:25830"); C29 = QgsCoordinateReferenceSystem("EPSG:25829")
to30 = QgsCoordinateTransform(C29, C30, QgsProject.instance()); to29 = QgsCoordinateTransform(C30, C29, QgsProject.instance())
BOX30 = QgsRectangle(234700, 4141400, 235600, 4142200); BOX29 = to29.transformBoundingBox(BOX30)
ds = gdal.Open(B + r"\..\INPUT\REFUGIOS\lidar\nmds_sevilla_H29_2m.tif"); gt = ds.GetGeoTransform(); band = ds.GetRasterBand(1)
x0 = int((BOX29.xMinimum() - gt[0]) / gt[1]) - 5; y0 = int((BOX29.yMaximum() - gt[3]) / gt[5]) - 5
nx = int(BOX29.width() / gt[1]) + 10; ny = int(BOX29.height() / -gt[5]) + 10
A = band.ReadAsArray(x0, y0, nx, ny).astype(float); ox = gt[0] + x0 * gt[1]; oy = gt[3] + y0 * gt[5]
def val(x, y):
    c = int((x - ox) / gt[1]); r = int((y - oy) / gt[5])
    return A[r, c] if 0 <= r < ny and 0 <= c < nx else np.nan
if os.path.exists(OUT): os.remove(OUT)
def writer(name, flds, wkb, first):
    o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = name
    if not first: o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    return QgsVectorFileWriter.create(OUT, flds, wkb, C30, QgsCoordinateTransformContext(), o)
# edificios
f1 = QgsFields(); f1.append(QgsField("altura", QVariant.Double)); f1.append(QgsField("plantas", QVariant.Int))
w = writer("edificios", f1, QgsWkbTypes.MultiPolygon, True); n = 0; alt_all = []
ed = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\catastro_edificios_H29.gpkg|layername=edificios", "e", "ogr")
for f in ed.getFeatures(QgsFeatureRequest().setFilterRect(BOX29)):
    g = QgsGeometry(f.geometry()); bb = g.boundingBox(); vs = []
    xs = np.arange(bb.xMinimum() + 1, bb.xMaximum(), 2.0); ys = np.arange(bb.yMinimum() + 1, bb.yMaximum(), 2.0)
    for x in xs:
        for y in ys:
            if g.contains(QgsPointXY(x, y)):
                v = val(x, y)
                if v == v and v > 0.5: vs.append(v)
    try: pl = int(f["numberOfFloorsAboveGround"] or 0)
    except: pl = 0
    h = statistics.median(vs) if len(vs) >= 2 else (pl * 3.2 if pl else 6.0)
    h = min(max(h, 3.0), 60.0); alt_all.append(h)
    g.transform(to30); o = QgsFeature(f1); o.setGeometry(g); o.setAttributes([round(h, 1), pl]); w.addFeature(o); n += 1
del w; print("edificios", n, "altura mediana", round(statistics.median(alt_all), 1))
# árboles
f2 = QgsFields(); f2.append(QgsField("altura", QVariant.Double))
w = writer("arboles", f2, QgsWkbTypes.Point, False); n = 0
ar = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\arboles_carto1500.gpkg", "a", "ogr")
src29 = ar.crs().authid() == "EPSG:25829"; req = QgsFeatureRequest().setFilterRect(BOX29 if src29 else BOX30)
for f in ar.getFeatures(req):
    g = QgsGeometry(f.geometry()); p29 = g.asPoint() if src29 else to29.transform(g.asPoint())
    vals = [val(p29.x() + dx, p29.y() + dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2)]
    vals = [v for v in vals if v == v]; h = max(vals) if vals else 6.0
    h = min(max(h, 3.0), 18.0)
    if src29: g.transform(to30)
    if not BOX30.contains(g.asPoint()): continue
    o = QgsFeature(f2); o.setGeometry(g); o.setAttributes([round(h, 1)]); w.addFeature(o); n += 1
del w; print("arboles", n, "crs", ar.crs().authid())
# tramos con su sol a las 17:00, como franjas de 4 m
f3 = QgsFields(); [f3.append(QgsField(k, QVariant.Double)) for k in ("f_sol_17", "f_sol_13")]; f3.append(QgsField("origen_sol", QVariant.String))
w = writer("tramos", f3, QgsWkbTypes.MultiPolygon, False); n = 0
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "r", "ogr")
bx = BOX30 if red.crs().authid() == "EPSG:25830" else BOX29
for f in red.getFeatures(QgsFeatureRequest().setFilterRect(bx)):
    g = QgsGeometry(f.geometry())
    if red.crs().authid() != "EPSG:25830": g.transform(to30)
    g = g.buffer(2.0, 4).intersection(QgsGeometry.fromRect(BOX30))
    if g.isEmpty(): continue
    o = QgsFeature(f3); o.setGeometry(g); o.setAttributes([f["f_sol_17"], f["f_sol_13"], f["origen_sol"]]); w.addFeature(o); n += 1
del w; print("tramos", n, "crs red", red.crs().authid())
for p in (r"\OUTPUT\resultados\sombras_05m_detalle\sombra_20260715_1700.tif", r"\..\INPUT\REFUGIOS\lidar\mdt05_ign_sevilla_25830.tif"):
    d = gdal.Open(B + p); g2 = d.GetGeoTransform(); print(p, g2[0], g2[3], d.RasterXSize, d.RasterYSize, g2[1])
qgs.exitQgis()
