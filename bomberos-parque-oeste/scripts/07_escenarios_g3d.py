import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os
# Paso 7: distancias por edificio en varios escenarios: red actual, con cada emplazamiento propuesto del Parque Oeste
# y con los puentes que unen Triana y Los Remedios con el resto de la ciudad cortados.
# Se guardan distancias en metros; el tiempo se obtiene después con la velocidad calibrada.
import math, heapq, csv
from collections import defaultdict
from qgis.core import (QgsApplication, QgsVectorLayer, QgsSpatialIndex, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField,
    QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateReferenceSystem, QgsCoordinateTransformContext)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
P3 = RAIZ + r"\INPUT\REFUGIOS"; B = RAIZ + r"\BOMBEROS"; H30 = QgsCoordinateReferenceSystem("EPSG:25830")
log = open(B + r"\scripts\07_g3d_log" + os.environ.get("GAL_TAG", "") + ".txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
num = lambda x: x if isinstance(x, (int, float)) else None
# anchuras y gálibo por id_tramo
W = {}
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\anchura_calles.gpkg|layername=anchuras", "a", "ogr").getFeatures():
    W[f["id_tramo"]] = num(f["fach_p10"])
G = {}
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\galibo_tramos_3d" + os.environ.get("GAL_TAG", "") + ".gpkg|layername=galibo", "g", "ogr").getFeatures():
    G[str(f["id_tramo"])] = (num(f["m2_obst"]) or 0) >= 2   # gálibo 3D (paso 12): 8 o más vóxeles de 0,5 m entre 3,2 y 4,5 m sobre el carril
# red corregida de la práctica 3
red = QgsVectorLayer(P3 + r"\red_termica.gpkg|layername=red", "r", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; XY = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(XY); XY.append(k)
    return nid[k]
adjA = defaultdict(list); adjE = defaultdict(list); E = []
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); Lg = g.length(); w = W.get(f["id_tramo"]); obst = G.get(str(f["id_tramo"]), False)
    E.append((a, b, Lg, w, obst, f["id_tramo"], g))
    adjA[a].append((b, Lg)); adjA[b].append((a, Lg))                       # primera salida: toda la red
    if (w is None or w >= 3.5) and not obst:                                 # autoescala: vial de 3,5 m y gálibo libre
        adjE[a].append((b, Lg)); adjE[b].append((a, Lg))
L("nodos", len(XY), "tramos", len(E))
CELL = 50.0; grid = defaultdict(list)
for i, (x, y) in enumerate(XY): grid[(int(x // CELL), int(y // CELL))].append(i)
def nearest(x, y, ok=None):
    best = (1e18, None)
    for r in range(0, 30):
        gx, gy = int(x // CELL), int(y // CELL)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if max(abs(dx), abs(dy)) != r: continue
                for i in grid.get((gx + dx, gy + dy), []):
                    if ok is not None and i not in ok: continue
                    d = (XY[i][0] - x) ** 2 + (XY[i][1] - y) ** 2
                    if d < best[0]: best = (d, i)
        if best[1] is not None and math.sqrt(best[0]) <= r * CELL: break
    return math.sqrt(best[0]), best[1]
def dij(src, adj, cutoff=1e18):
    d = {}; hq = [(0.0, s) for s in src]; heapq.heapify(hq)
    while hq:
        t, u = heapq.heappop(hq)
        if u in d or t > cutoff: continue
        d[u] = t
        for v, l in adj[u]:
            if v not in d: heapq.heappush(hq, (t + l, v))
    return d
pq = [f for f in QgsVectorLayer(B + r"\..\INPUT\BOMBEROS\parques_bomberos.gpkg|layername=parques", "p", "ogr").getFeatures()]
nodesE = set(adjE.keys())
srcA = [nearest(f.geometry().asPoint().x(), f.geometry().asPoint().y())[1] for f in pq]
srcE = [nearest(f.geometry().asPoint().x(), f.geometry().asPoint().y(), nodesE)[1] for f in pq]
DA = dij(srcA, adjA); DE = dij(srcE, adjE)
L("alcanzados primera salida", len(DA), "autoescala", len(DE))
# población por edificio: población de la celda repartida según las viviendas de Catastro
malla = QgsVectorLayer(P3 + r"\malla_sevilla.gpkg", "m", "ogr"); mi = QgsSpatialIndex(); MC = {}
for f in malla.getFeatures(): MC[f.id()] = (f.geometry(), max(f["POB_TOT"] or 0, 0), max(f["EDAD65_"] or 0, 0)); mi.addFeature(f)
ed = QgsVectorLayer(B + r"\OUTPUT\resultados\edificios_alturas.gpkg", "e", "ogr")
bl = []; vivcel = defaultdict(float)
for f in ed.getFeatures():
    viv = f["numberOfDwellings"] or 0
    if viv <= 0: continue
    c = f.geometry().pointOnSurface().asPoint(); cid = None
    for i in mi.intersects(QgsGeometry.fromPointXY(c).boundingBox()):
        if MC[i][0].contains(QgsGeometry.fromPointXY(c)): cid = i; break
    if cid is None: continue
    bl.append([f.id(), c, viv, cid, num(f["h_evac"]), f.geometry()]); vivcel[cid] += viv

dis = {f["name"]: f.geometry() for f in QgsVectorLayer(P3 + r"\distritos.gpkg", "d", "ogr").getFeatures()}
oeste = [dis["Triana"], dis["Los Remedios"]]
def es_oeste(i): 
    p = QgsGeometry.fromPointXY(QgsPointXY(*XY[i])); return any(g.contains(p) for g in oeste)
OE = {i: es_oeste(i) for i in range(len(XY))}
puentes = set(k for k, e in enumerate(E) if OE[e[0]] != OE[e[1]])
L("tramos puente", len(puentes), sorted(set(E[k][5] for k in puentes))[:30])
def adj_sin(adj_kind):
    A2 = defaultdict(list)
    for k, (a, b, Lg, w, obst, idt, g) in enumerate(E):
        if k in puentes: continue
        if adj_kind == "E" and not ((w is None or w >= 3.5) and not obst): continue
        A2[a].append((b, Lg)); A2[b].append((a, Lg))
    return A2
adjA_np = adj_sin("A"); adjE_np = adj_sin("E")
SITES = {"esperanza": (233869.4, 4141332.8), "sanjacinto": (234085.2, 4141828.1), "remeros": (234752.0, 4139893.9), "tablada": (233909.2, 4138883.9)}
def src_of(xy, ok=None): return nearest(xy[0], xy[1], ok)[1]
SC = {}
SC["base"] = (DA, DE)
for n, xy in SITES.items():
    SC[n] = (dij(srcA + [src_of(xy)], adjA), dij(srcE + [src_of(xy, nodesE)], adjE))
SC["base_sinpuentes"] = (dij(srcA, adjA_np), dij(srcE, adjE_np))
SC["esperanza_sinpuentes"] = (dij(srcA + [src_of(SITES["esperanza"])], adjA_np), dij(srcE + [src_of(SITES["esperanza"], nodesE)], adjE_np))
fl = QgsFields()
for n_, t_ in [("pob", QVariant.Double), ("pob65", QVariant.Double), ("h_evac", QVariant.Double), ("oeste", QVariant.Int)]: fl.append(QgsField(n_, t_))
for sc in SC: fl.append(QgsField("dA_" + sc, QVariant.Double)); fl.append(QgsField("dE_" + sc, QVariant.Double))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "escenarios"
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\edificios_escenarios_g3d" + os.environ.get("GAL_TAG", "") + ".gpkg", fl, QgsWkbTypes.MultiPolygon, H30, QgsCoordinateTransformContext(), o)
for fid, c, viv, cid, h, geom in bl:
    share = viv / vivcel[cid]; da, na = nearest(c.x(), c.y()); de, ne = nearest(c.x(), c.y(), nodesE)
    p = QgsGeometry.fromPointXY(c); oe = 1 if any(g.contains(p) for g in oeste) else 0
    vals = [round(MC[cid][1] * share, 2), round(MC[cid][2] * share, 2), h, oe]
    for sc, (DAx, DEx) in SC.items(): vals += [round(min(DAx.get(na, 1e9) + da, 1e9), 1), round(min(DEx.get(ne, 1e9) + de, 1e9), 1)]
    f = QgsFeature(fl); f.setGeometry(geom); f.setAttributes(vals); w.addFeature(f)
del w; L("fin"); log.close(); import os; os._exit(0)
