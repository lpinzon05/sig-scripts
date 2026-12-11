# Paso 30: descarga del CDAU (tramos y portales) de Málaga y Granada por WFS, paginado. Proceso aparte.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import json, urllib.request, urllib.parse, os, time
from qgis.core import QgsApplication, QgsVectorLayer
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; W = "https://www.callejerodeandalucia.es/servicios/cdau/wfs"
log = open(B + r"\OUTPUT\comparativa\30_log.txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
cap = urllib.request.urlopen(urllib.request.Request(W + "?service=WFS&request=GetCapabilities", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
import re
names = re.findall(r"<(?:wfs:)?Name>([^<]*v_(?:tramo|portalpk))</(?:wfs:)?Name>", cap); L("capas", names)
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\ieca\mep24_250.shp", "m", "ogr")
for ciudad, cmun in [("malaga", "29067"), ("granada", "18087")]:
    malla.setSubsetString(f"\"CMUN\" LIKE '%{cmun}%' AND \"POB_TOT\" > 0")
    ext = malla.extent(); L(ciudad, malla.featureCount(), ext.toString(0))
    bbox = f"{ext.xMinimum()-300},{ext.yMinimum()-300},{ext.xMaximum()+300},{ext.yMaximum()+300},EPSG:25830"
    for tn in names:
        feats = []; start = 0
        while True:
            q = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": tn, "outputFormat": "application/json", "srsName": "EPSG:25830", "bbox": bbox, "count": 5000, "startIndex": start, "sortBy": "id_tramo" if "tramo" in tn else "id_por_pk"}
            for k in range(5):
                try:
                    d = json.load(urllib.request.urlopen(urllib.request.Request(W + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "Mozilla/5.0"}), timeout=180)); break
                except Exception as ex:
                    L("reintento", ciudad, tn, start, ex); time.sleep(5)
            f = d.get("features", []); feats += f; L(ciudad, tn, start, len(f))
            if len(f) < 5000: break
            start += 5000
        out = B + rf"\OUTPUT\comparativa\{ciudad}_{tn.split(':')[-1]}.geojson"
        json.dump({"type": "FeatureCollection", "features": feats}, open(out, "w", encoding="utf-8")); L("guardado", out, len(feats))
L("fin"); qgs.exitQgis()
