# Paso 2: altura de cada edificio de Catastro con el MDS normalizado LiDAR de 2 m (mediana dentro de la huella)
# y altura de evacuación estimada (CTE DB SI: altura de la planta más alta respecto a la salida; aquí altura - 3 m).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os
from qgis.core import QgsApplication, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem, QgsVectorFileWriter, QgsCoordinateTransformContext, QgsField, QgsFeature, QgsFields
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
import sys; sys.path.append(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr\python\plugins")
import processing
from processing.core.Processing import Processing; Processing.initialize()
P3 = RAIZ + r"\INPUT\REFUGIOS"; B = RAIZ + r"\BOMBEROS"
log = open(B + r"\scripts\02_log.txt", "w", encoding="utf-8")
r = processing.run("native:zonalstatisticsfb", {"INPUT": P3 + r"\catastro_edificios_H29.gpkg|layername=edificios", "INPUT_RASTER": P3 + r"\lidar\nmds_sevilla_H29_2m.tif",
    "RASTER_BAND": 1, "COLUMN_PREFIX": "h_", "STATISTICS": [0, 3, 6, 9], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
log.write(f"zonal ok {r.featureCount()}\n"); log.flush()
out = processing.run("native:reprojectlayer", {"INPUT": r, "TARGET_CRS": QgsCoordinateReferenceSystem("EPSG:25830"), "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
out = processing.run("native:fieldcalculator", {"INPUT": out, "FIELD_NAME": "altura", "FIELD_TYPE": 0, "FIELD_LENGTH": 10, "FIELD_PRECISION": 1,
    "FORMULA": "CASE WHEN \"h_count\" >= 2 AND \"h_median\" IS NOT NULL THEN round(max(\"h_median\", 0), 1) ELSE NULL END", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
out = processing.run("native:fieldcalculator", {"INPUT": out, "FIELD_NAME": "h_evac", "FIELD_TYPE": 0, "FIELD_LENGTH": 10, "FIELD_PRECISION": 1,
    "FORMULA": "CASE WHEN \"altura\" IS NULL THEN NULL ELSE round(max(\"altura\" - 3, 0), 1) END", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
out = processing.run("native:fieldcalculator", {"INPUT": out, "FIELD_NAME": "banda_cte", "FIELD_TYPE": 2, "FIELD_LENGTH": 20, "FIELD_PRECISION": 0,
    "FORMULA": "CASE WHEN \"h_evac\" IS NULL THEN 'sin dato' WHEN \"h_evac\" <= 9 THEN 'hasta 9 m' WHEN \"h_evac\" <= 15 THEN '9-15 m (23 m)' WHEN \"h_evac\" <= 20 THEN '15-20 m (18 m)' ELSE 'más de 20 m (10 m)' END", "OUTPUT": B + r"\OUTPUT\resultados\edificios_alturas.gpkg"})["OUTPUT"]
log.write("fin\n"); log.close(); qgs.exitQgis()
