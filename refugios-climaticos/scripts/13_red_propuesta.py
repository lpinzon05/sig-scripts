# Paso 13: tiempo por tramo a la red actual y a la red propuesta (actual abierta + 10 seleccionados), 17 h, beta 1,16, v 1,0.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, heapq, math
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; H = 17; CORTE = 900
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
E = []; adj = defaultdict(list)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); c = g.length() / V * (1 + (BETA - 1) * f[f"f_sol_{H}"])
    adj[a].append((b, c)); adj[b].append((a, c)); E.append((a, b, g))
def nearest(x, y):
    return min(range(len(coords)), key=lambda i: (coords[i][0] - x) ** 2 + (coords[i][1] - y) ** 2)
def multi(src):
    t = {}; h = [(d / V, n) for n, d in src]; heapq.heapify(h)
    while h:
        tt, u = heapq.heappop(h)
        if u in t or tt > CORTE: continue
        t[u] = tt
        for w, c in adj[u]:
            if w not in t: heapq.heappush(h, (tt + c, w))
    return t
def src_of(layer, filtro):
    out = []
    for f in layer.getFeatures():
        if filtro(f):
            p = f.geometry().asPoint(); n = nearest(p.x(), p.y())
            out.append((n, math.hypot(coords[n][0] - p.x(), coords[n][1] - p.y())))
    return out
ref = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr")
cand = QgsVectorLayer(B + rf"\OUTPUT\resultados\candidatos_refugio_{H}h.gpkg", "c", "ogr")
act = src_of(ref, lambda f: f["h_ini"] <= H < f["h_fin"])
new = src_of(cand, lambda f: f["orden"] not in (None, 0) and str(f["orden"]) != "NULL")
ta = multi(act); tp = multi(act + new)
flds = QgsFields(); flds.append(QgsField("t_actual", QVariant.Double)); flds.append(QgsField("t_propuesta", QVariant.Double))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "red"
out = B + rf"\OUTPUT\resultados\red_propuesta_{H}h.gpkg"
if os.path.exists(out): os.remove(out)
w = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
for a, b, g in E:
    o = QgsFeature(flds); o.setGeometry(g)
    va = min(ta.get(a, 1e9), ta.get(b, 1e9)); vp = min(tp.get(a, 1e9), tp.get(b, 1e9))
    o.setAttributes([round(va / 60, 2) if va < 1e8 else None, round(vp / 60, 2) if vp < 1e8 else None]); w.addFeature(o)
del w
print("ok", len(act), len(new))
