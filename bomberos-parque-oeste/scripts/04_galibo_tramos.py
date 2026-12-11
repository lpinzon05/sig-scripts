# Paso 4: tramos de calle con obstáculos por debajo del gálibo de 4,5 m (CTE DB SI 5) en Triana, con la nube de puntos PNOA 2024.
# Obstáculo: celda de 0,5 m con 2 o más puntos de vegetación o edificación (clases 3-6) entre 3,2 y 4,5 m sobre el suelo,
# fuera de las huellas de los edificios de Catastro y a menos de 1,5 m del eje del tramo (ancho del camión).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import numpy as np
from osgeo import gdal, ogr, osr
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsVectorFileWriter,
    QgsCoordinateTransformContext, QgsFields, QgsField, QgsFeature, QgsWkbTypes, QgsGeometry)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\BOMBEROS"; P3 = RAIZ + r"\INPUT\REFUGIOS"
log = open(B + r"\scripts\04_log.txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
vrt = gdal.BuildVRT("/vsimem/o.vrt", [B + rf"\OUTPUT\resultados\galibo\obst_veg_edif_{t}.tif" for t in ("764-4141", "764-4142")])
gt = vrt.GetGeoTransform(); nx, ny = vrt.RasterXSize, vrt.RasterYSize
A = vrt.GetRasterBand(1).ReadAsArray(); A[A == 65535] = 0
L("raster", nx, ny, gt)
def rasterize(path, layer, burn=None, attr=None, where=None, buffer=None):
    drv = gdal.GetDriverByName("MEM"); ds = drv.Create("", nx, ny, 1, gdal.GDT_Int32); ds.SetGeoTransform(gt)
    sr = osr.SpatialReference(); sr.ImportFromEPSG(25829); ds.SetProjection(sr.ExportToWkt())
    src = ogr.Open(path); lyr = src.GetLayerByName(layer)
    if where: lyr.SetAttributeFilter(where)
    opts = ["ALL_TOUCHED=TRUE"] + ([f"ATTRIBUTE={attr}"] if attr else [])
    gdal.RasterizeLayer(ds, [1], lyr, burn_values=[burn] if burn else None, options=opts)
    return ds.GetRasterBand(1).ReadAsArray()
EDI = rasterize(P3 + r"\catastro_edificios_H29.gpkg", "edificios", burn=1) > 0
L("edificios rasterizados", EDI.sum())
# tramos: reproyectar a H29 y bufferar 1,5 m
tr = QgsVectorLayer(P3 + r"\cdau\tramos_sevilla.gpkg|layername=tramos_sevilla", "t", "ogr")
ct = QgsCoordinateTransform(tr.crs(), QgsCoordinateReferenceSystem("EPSG:25829"), QgsProject.instance())
fl = QgsFields(); fl.append(QgsField("tid", QVariant.Int)); fl.append(QgsField("id_tramo", QVariant.LongLong))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "buf"
tmp = B + r"\OUTPUT\resultados\galibo\tramos_buf_H29.gpkg"
w = QgsVectorFileWriter.create(tmp, fl, QgsWkbTypes.Polygon, QgsCoordinateReferenceSystem("EPSG:25829"), QgsCoordinateTransformContext(), o)
x0, y1 = gt[0], gt[3]; x1, y0 = x0 + nx * gt[1], y1 + ny * gt[5]
from qgis.core import QgsRectangle
ext = QgsRectangle(x0, y0, x1, y1); n = 0; geoms = {}
for f in tr.getFeatures():
    g = QgsGeometry(f.geometry()); g.transform(ct)
    if not g.boundingBox().intersects(ext): continue
    n += 1; geoms[n] = (f["id_tramo"], g)
    b = g.buffer(1.5, 4); o_ = QgsFeature(fl); o_.setGeometry(b); o_.setAttributes([n, f["id_tramo"]]); w.addFeature(o_)
del w; L("tramos en la zona", n)
TID = rasterize(tmp, "buf", attr="tid")
OB = (A >= 2) & (~EDI) & (TID > 0)
L("celdas obstaculo en calzada", int(OB.sum()))
ids, cnt = np.unique(TID[OB], return_counts=True); obs = dict(zip(ids.tolist(), cnt.tolist()))
tot = dict(zip(*np.unique(TID[TID > 0], return_counts=True)))
fl2 = QgsFields()
for nm, t in [("id_tramo", QVariant.LongLong), ("celdas_obst", QVariant.Int), ("m2_obst", QVariant.Double), ("pct_obst", QVariant.Double)]: fl2.append(QgsField(nm, t))
o2 = QgsVectorFileWriter.SaveVectorOptions(); o2.driverName = "GPKG"; o2.layerName = "galibo"
w2 = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\galibo_tramos_triana.gpkg", fl2, QgsWkbTypes.LineString, QgsCoordinateReferenceSystem("EPSG:25830"), QgsCoordinateTransformContext(), o2)
back = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:25829"), QgsCoordinateReferenceSystem("EPSG:25830"), QgsProject.instance())
for k, (idt, g) in geoms.items():
    c = int(obs.get(k, 0)); tt = int(tot.get(k, 0)); g2 = QgsGeometry(g); g2.transform(back)
    o_ = QgsFeature(fl2); o_.setGeometry(g2); o_.setAttributes([idt, c, c * 0.25, round(100 * c / tt, 1) if tt else None]); w2.addFeature(o_)
del w2
# raster de obstáculos para mapas
drv = gdal.GetDriverByName("GTiff"); ds = drv.Create(B + r"\OUTPUT\resultados\galibo\obstaculos_calzada.tif", nx, ny, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE"])
ds.SetGeoTransform(gt); sr = osr.SpatialReference(); sr.ImportFromEPSG(25829); ds.SetProjection(sr.ExportToWkt()); ds.GetRasterBand(1).WriteArray(OB.astype(np.uint8)); ds.GetRasterBand(1).SetNoDataValue(0); ds = None
L("fin", len(obs)); qgs.exitQgis()
