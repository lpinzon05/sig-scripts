# Paso 5: distancias por la red viaria desde los 4 parques, población por edificio, alcance de la autoescala (CTE DB SI 5)
# y búsqueda del mejor emplazamiento del Parque Oeste entre los nodos de la red de Triana y Los Remedios.
# Se guardan distancias en metros; el tiempo se obtiene después con la velocidad calibrada.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import math, heapq, csv
from collections import defaultdict
from qgis.core import (QgsApplication, QgsVectorLayer, QgsSpatialIndex, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField,
    QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateReferenceSystem, QgsCoordinateTransformContext)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
P3 = RAIZ + r"\INPUT\REFUGIOS"; B = RAIZ + r"\BOMBEROS"; H30 = QgsCoordinateReferenceSystem("EPSG:25830")
log = open(B + r"\scripts\05_log.txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
num = lambda x: x if isinstance(x, (int, float)) else None
# anchuras y gálibo por id_tramo
W = {}
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\anchura_calles.gpkg|layername=anchuras", "a", "ogr").getFeatures():
    W[f["id_tramo"]] = num(f["fach_p10"])
G = {}
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\galibo_tramos_triana.gpkg|layername=galibo", "g", "ogr").getFeatures():
    G[f["id_tramo"]] = (num(f["m2_obst"]) or 0) >= 1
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
    a, b = node(pl[0]), node(pl[-1]); Lg = g.length(); w = W.get(f["id_tramo"]); obst = G.get(f["id_tramo"], False)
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
# alcance de la autoescala: distancia del edificio al tramo maniobrable más cercano (anchura >= 5 m y gálibo libre)
im = QgsSpatialIndex(); MG = {}
for k, (a, b, Lg, w, obst, idt, g) in enumerate(E):
    if w is not None and w >= 5 and not obst and (a in DE or b in DE):
        ft = QgsFeature(k); ft.setGeometry(g); im.addFeature(ft); MG[k] = g
def lim(h):
    if h is None or h <= 9: return None
    return 23 if h <= 15 else (18 if h <= 20 else 10)
fl = QgsFields()
for n_, t_ in [("pob", QVariant.Double), ("pob65", QVariant.Double), ("viv", QVariant.Int), ("h_evac", QVariant.Double), ("lim_cte", QVariant.Int),
               ("d_maniobra", QVariant.Double), ("fuera_alcance", QVariant.Int), ("dA_m", QVariant.Double), ("dE_m", QVariant.Double)]: fl.append(QgsField(n_, t_))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "edificios"
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\edificios_poblacion_alcance.gpkg", fl, QgsWkbTypes.MultiPolygon, H30, QgsCoordinateTransformContext(), o)
dem = []
for fid, c, viv, cid, h, geom in bl:
    share = viv / vivcel[cid]; pob = MC[cid][1] * share; p65 = MC[cid][2] * share
    da, na = nearest(c.x(), c.y()); de, ne = nearest(c.x(), c.y(), nodesE)
    dA = DA.get(na, 1e9) + da; dE = DE.get(ne, 1e9) + de
    lm = lim(h); dm = None; fuera = 0
    if lm:
        dm = 999.0
        for k in im.intersects(geom.boundingBox().buffered(lm + 5)):
            dd = MG[k].distance(geom)
            if dd < dm: dm = dd
        fuera = 1 if dm > lm else 0
    o_ = QgsFeature(fl); o_.setGeometry(geom); o_.setAttributes([round(pob, 2), round(p65, 2), viv, h, lm, None if dm is None else round(dm, 1), fuera, round(dA, 1), round(dE, 1)]); w.addFeature(o_)
    dem.append((pob, p65, na, da, ne, de, fuera, lm is not None))
del w; L("edificios con población", len(dem))
# candidatos al Parque Oeste: nodos de la red autoescala en Triana y Los Remedios
dis = [f.geometry() for f in QgsVectorLayer(P3 + r"\distritos.gpkg", "d", "ogr").getFeatures() if f["name"] in ("Triana", "Los Remedios")]
cand = [i for i in nodesE if any(g.contains(QgsGeometry.fromPointXY(QgsPointXY(*XY[i]))) for g in dis)]
cand = cand[::3]; L("candidatos", len(cand))
CUT = 6000.0
res = []
for k, cn in enumerate(cand):
    dA2 = dij([cn], adjA, CUT); dE2 = dij([cn], adjE, CUT)
    gA = gE = 0.0
    for pob, p65, na, da, ne, de, fuera, alto in dem:
        a0 = DA.get(na, 1e9) + da; a1 = dA2.get(na, 1e9) + da
        if a1 < a0: gA += pob * (a0 - a1)
        if alto:
            e0 = DE.get(ne, 1e9) + de; e1 = dE2.get(ne, 1e9) + de
            if e1 < e0: gE += pob * (e0 - e1)
    res.append((cn, XY[cn][0], XY[cn][1], gA, gE))
    if k % 50 == 0: L("cand", k)
with open(B + r"\OUTPUT\resultados\candidatos_parque_oeste.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["nodo", "x", "y", "ahorro_pob_m_primera_salida", "ahorro_pob_m_autoescala"]); wr.writerows(res)
with open(B + r"\OUTPUT\resultados\demanda_base.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["pob", "pob65", "dA_m", "dE_m", "fuera_alcance", "alto"])
    for pob, p65, na, da, ne, de, fuera, alto in dem: wr.writerow([round(pob, 2), round(p65, 2), round(DA.get(na, 1e9) + da, 1), round(DE.get(ne, 1e9) + de, 1), fuera, int(alto)])
L("fin"); qgs.exitQgis()
