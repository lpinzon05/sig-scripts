# Paso 17: tiempo térmico por hora (9-21 h) a la red actual y a la red propuesta (actual abierta + 10 edificios del Mapa 4),
# mismo método que el paso 10 (beta 1,16; v 1,0 m/s; corte 900 s; población 65+ repartida por portales CDAU).
# Supuesto: los 10 edificios propuestos abren como refugio de 9 a 21 h.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, csv, heapq, math
from collections import defaultdict
from qgis.core import QgsVectorLayer, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsSpatialIndex
from qgis.PyQt.QtCore import QVariant
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; CORTE = 900; HORAS = [9, 11, 13, 15, 17, 19, 21]; P_INI, P_FIN = 9, 21
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
edges = []
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    edges.append((node(pl[0]), node(pl[-1]), g.length(), [f[f"f_sol_{h:02d}"] for h in HORAS], f["id_red"], g))
adj = defaultdict(list)
for ei, e in enumerate(edges): adj[e[0]].append((e[1], ei)); adj[e[1]].append((e[0], ei))
CELL = 50.0; grid = defaultdict(list)
for i, (x, y) in enumerate(coords): grid[(int(x // CELL), int(y // CELL))].append(i)
def nearest(x, y, rmax=400):
    best = (1e18, None); r = 0
    while r * CELL <= rmax:
        gx, gy = int(x // CELL), int(y // CELL)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                if max(abs(dx), abs(dy)) != r: continue
                for i in grid.get((gx + dx, gy + dy), []):
                    d = (coords[i][0] - x) ** 2 + (coords[i][1] - y) ** 2
                    if d < best[0]: best = (d, i)
        if best[1] is not None and math.sqrt(best[0]) <= r * CELL: break
        r += 1
    return (math.sqrt(best[0]), best[1]) if best[1] is not None else (None, None)
refs = []
for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr").getFeatures():
    p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y()); refs.append((f["h_ini"], f["h_fin"], n, d))
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\candidatos_refugio_17h.gpkg", "c", "ogr").getFeatures():
    if f["orden"] is None or str(f["orden"]) == "NULL" or f["orden"] == 0: continue
    p = f.geometry().centroid().asPoint(); d, n = nearest(p.x(), p.y()); refs.append(("P", P_INI, P_FIN, n, d))
refs = [r if len(r) == 5 else ("A",) + r for r in refs]
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); celdas = {}; cidx = QgsSpatialIndex()
for f in malla.getFeatures(): celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0), max(f["POB_TOT"] or 0, 0)); cidx.addFeature(f)
en = defaultdict(list)
for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr").getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
puntos = []
for c, (g, p65, ptot) in celdas.items():
    if p65 <= 0 and ptot <= 0: continue
    pts = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in pts:
        d, n = nearest(x, y); puntos.append((x, y, p65 / len(pts), n, d if d is not None else 9999, c))
def dijkstra(src, hi):
    t = {}; h = list(src); heapq.heapify(h)
    while h:
        tt, u = heapq.heappop(h)
        if u in t: continue
        t[u] = tt
        if tt > CORTE: continue
        for w, ei in adj[u]:
            if w in t: continue
            a, b, L, fs, _, _ = edges[ei]; heapq.heappush(h, (tt + L / V * (1 + (BETA - 1) * fs[hi]), w))
    return t
T = {}; filas = []; celda_cub = defaultdict(dict)
for hi, h in enumerate(HORAS):
    for esc in ("actual", "propuesta"):
        src = [(d / V, n) for (tipo, a, b, n, d) in refs if a <= h < b and (esc == "propuesta" or tipo == "A")]
        t = dijkstra(src, hi) if src else {}; T[(esc, h)] = t
        cub = 0.0; pc = defaultdict(float)
        for x, y, p65, n, acc, c in puntos:
            if n is None or n not in t: continue
            if t[n] + acc / V * BETA <= 600: cub += p65; pc[c] += p65
        celda_cub[(esc, h)] = pc
        filas.append([h, esc, len(src), round(cub)])
with open(B + r"\OUTPUT\resultados\animacion_poblacion_10min.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["hora", "escenario", "refugios_abiertos", "pob65_10min"]); w.writerows(filas)
flds = QgsFields(); flds.append(QgsField("id_red", QVariant.Int))
for esc in ("act", "pro"):
    for h in HORAS: flds.append(QgsField(f"{esc}_{h:02d}", QVariant.Double))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "tiempos"
out = B + r"\OUTPUT\resultados\red_tiempos_propuesta.gpkg"
if os.path.exists(out): os.remove(out)
wr = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
for a, b, L, fs, i, g in edges:
    vals = [i]
    for esc in ("actual", "propuesta"):
        for h in HORAS:
            t = T[(esc, h)]; m = min(t.get(a, 1e9), t.get(b, 1e9)); vals.append(round(m / 60, 2) if m < 1e8 else None)
    o = QgsFeature(flds); o.setGeometry(g); o.setAttributes(vals); wr.addFeature(o)
del wr
# celdas con 65+ cubierta por hora y escenario
cf = QgsFields(); cf.append(QgsField("celda", QVariant.Int)); cf.append(QgsField("pob65", QVariant.Double))
for esc in ("act", "pro"):
    for h in HORAS: cf.append(QgsField(f"c{esc}_{h:02d}", QVariant.Double))
opts.layerName = "celdas"; opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
wr = QgsVectorFileWriter.create(out, cf, QgsWkbTypes.Polygon, red.crs(), QgsCoordinateTransformContext(), opts)
for c, (g, p65, ptot) in celdas.items():
    if p65 <= 0: continue
    vals = [c, p65] + [round(celda_cub[(e, h)].get(c, 0.0), 1) for e in ("actual", "propuesta") for h in HORAS]
    o = QgsFeature(cf); o.setGeometry(g); o.setAttributes(vals); wr.addFeature(o)
del wr
print(filas)
