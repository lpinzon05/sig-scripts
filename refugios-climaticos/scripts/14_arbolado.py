# Paso 14: propuesta de arbolado. Calles con más paso de población de 65+ hacia su refugio, más sol a las 17 h y menos árboles.
# Flujo: cada persona (portal) sigue su camino de mínimo coste al refugio más cercano (red propuesta, 17 h, beta 1,16, v 1,0),
# y se suma su población a cada tramo del camino. Escenario: las calles elegidas pasan a tener un 70 % menos de acera al sol.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, csv, heapq, math
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsSpatialIndex
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; H = 17; CORTE = 600; KM_OBJ = 25.0; REDUC = 0.7
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
E = []; adj = defaultdict(list)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); E.append({"a": a, "b": b, "L": g.length(), "fs": f[f"f_sol_{H}"], "id": f["id_red"], "g": g})
for i, e in enumerate(E): adj[e["a"]].append((e["b"], i)); adj[e["b"]].append((e["a"], i))
CELL = 50.0; grid = defaultdict(list)
for i, (x, y) in enumerate(coords): grid[(int(x // CELL), int(y // CELL))].append(i)
def nearest(x, y):
    best = (1e18, None)
    for r in range(0, 20):
        gx, gy = int(x // CELL), int(y // CELL)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if max(abs(dx), abs(dy)) != r: continue
                for i in grid.get((gx + dx, gy + dy), []):
                    d = (coords[i][0] - x) ** 2 + (coords[i][1] - y) ** 2
                    if d < best[0]: best = (d, i)
        if best[1] is not None and math.sqrt(best[0]) <= r * CELL: break
    return math.sqrt(best[0]), best[1]
def dijkstra(src, fsol, corte=1e9):
    t = {}; pred = {}; h = [(d / V, n, -1) for n, d in src]; heapq.heapify(h)
    while h:
        tt, u, pe = heapq.heappop(h)
        if u in t or tt > corte: continue
        t[u] = tt; pred[u] = pe
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(h, (tt + E[ei]["L"] / V * (1 + (BETA - 1) * fsol[ei]), w, ei))
    return t, pred
src = []
for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr").getFeatures():
    if f["h_ini"] <= H < f["h_fin"]:
        p = f.geometry().asPoint(); src.append(nearest(p.x(), p.y())[::-1])
for f in QgsVectorLayer(B + rf"\OUTPUT\resultados\candidatos_refugio_{H}h.gpkg", "c", "ogr").getFeatures():
    if str(f["orden"]) not in ("NULL", "None"):
        p = f.geometry().asPoint(); src.append(nearest(p.x(), p.y())[::-1])
# población por nodo (portales)
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures(): celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0)); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
pts = []
for c, (g, p65) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in ps:
        d, n = nearest(x, y); pts.append((n, d / V * BETA, p65 / len(ps)))
popnodo = defaultdict(float)
for n, acc, p in pts: popnodo[n] += p
fs0 = [e["fs"] for e in E]
t, pred = dijkstra(src, fs0)
# flujo por tramo (solo personas a <= 30 min, para no dar peso a caminos irreales)
flujo = [0.0] * len(E); acum = defaultdict(float)
for n in sorted(t, key=lambda n: -t[n]):
    acum[n] += popnodo.get(n, 0) if t[n] <= 1800 else 0
    pe = pred[n]
    if pe >= 0:
        flujo[pe] += acum[n]; o = E[pe]["a"] if E[pe]["b"] == n else E[pe]["b"]; acum[o] += acum[n]
# árboles por tramo
arb = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\arboles_carto1500.gpkg", "a", "ogr"); aidx = QgsSpatialIndex(arb.getFeatures()); apt = {f.id(): f.geometry() for f in arb.getFeatures()}
dens = []
for e in E:
    zona = e["g"].buffer(10, 4); n = sum(1 for i in aidx.intersects(zona.boundingBox()) if zona.contains(apt[i]))
    dens.append(100 * n / max(e["L"], 1))
score = [flujo[i] * fs0[i] * (1.0 if dens[i] < 4 else 0.25) for i in range(len(E))]
orden = sorted(range(len(E)), key=lambda i: -score[i]); elegidos = set(); km = 0
for i in orden:
    if km >= KM_OBJ or score[i] <= 0: break
    elegidos.add(i); km += E[i]["L"] / 1000
# cobertura antes y después
def cobertura(fs):
    tt, _ = dijkstra(src, fs, CORTE)
    return sum(p for n, acc, p in pts if n in tt and tt[n] + acc <= CORTE)
c0 = cobertura(fs0); fs1 = [fs0[i] * (1 - REDUC) if i in elegidos else fs0[i] for i in range(len(E))]; c1 = cobertura(fs1)
flds = QgsFields()
for n_, t_ in [("id_red", QVariant.Int), ("flujo65", QVariant.Double), ("f_sol_17", QVariant.Double), ("arboles_100m", QVariant.Double), ("prioridad", QVariant.Double), ("elegido", QVariant.Int)]: flds.append(QgsField(n_, t_))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "arbolado"
out = B + r"\OUTPUT\resultados\propuesta_arbolado_17h.gpkg"
if os.path.exists(out): os.remove(out)
w = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
for i, e in enumerate(E):
    o = QgsFeature(flds); o.setGeometry(e["g"]); o.setAttributes([e["id"], round(flujo[i], 1), round(fs0[i], 3), round(dens[i], 1), round(score[i], 1), 1 if i in elegidos else 0]); w.addFeature(o)
del w
with open(B + r"\OUTPUT\resultados\propuesta_arbolado_resumen.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["km_elegidos", "tramos", "reduccion_sol", "cobertura_10min_sin", "cobertura_10min_con", "ganancia"])
    wr.writerow([round(km, 1), len(elegidos), REDUC, round(c0), round(c1), round(c1 - c0)])
print(round(km, 1), len(elegidos), round(c0), round(c1))
