# Paso 8: altura LiDAR de cada parte de edificio del Catastro (numberOfFloorsAboveGround) para validar las alturas del nMDS
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
from qgis.core import QgsApplication, QgsCoordinateReferenceSystem
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
import sys; sys.path.append(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr\python\plugins")
import processing
from processing.core.Processing import Processing; Processing.initialize()
P3 = RAIZ + r"\INPUT\REFUGIOS"; B = RAIZ + r"\BOMBEROS"
log = open(B + r"\scripts\08_log.txt", "w", encoding="utf-8")
p = processing.run("native:reprojectlayer", {"INPUT": B + r"\..\INPUT\BOMBEROS\catastro\buildingpart.gpkg|layername=partes", "TARGET_CRS": QgsCoordinateReferenceSystem("EPSG:25829"), "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
p = processing.run("native:extractbyexpression", {"INPUT": p, "EXPRESSION": "\"numberOfFloorsAboveGround\" > 0", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
log.write(f"partes {p.featureCount()}\n"); log.flush()
r = processing.run("native:zonalstatisticsfb", {"INPUT": p, "INPUT_RASTER": P3 + r"\lidar\nmds_sevilla_H29_2m.tif", "RASTER_BAND": 1, "COLUMN_PREFIX": "h_", "STATISTICS": [0, 3, 6, 9], "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
processing.run("native:reprojectlayer", {"INPUT": r, "TARGET_CRS": QgsCoordinateReferenceSystem("EPSG:25830"), "OUTPUT": B + r"\OUTPUT\resultados\partes_catastro_alturas.gpkg"})
log.write("fin\n"); log.close(); qgs.exitQgis()
