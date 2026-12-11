# Paso 11: tiempo a pie (sin límite) desde cada tramo y cada persona de 65+ hasta el refugio abierto más cercano,
# con penalización por sol (beta 1,16; v 1,0 m/s), a las 13 h y a las 17 h. Resumen por distrito.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, csv, heapq, math, datetime
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsSpatialIndex
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; HORAS = {13: "f_sol_13", 17: "f_sol_17"}
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
edges = []; adj = defaultdict(list)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); edges.append((a, b, g.length(), {h: f[c] for h, c in HORAS.items()}, f["id_red"], g))
for ei, e in enumerate(edges): adj[e[0]].append((e[1], ei)); adj[e[1]].append((e[0], ei))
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
ref = [f for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr").getFeatures()]
T = {}
for h in HORAS:
    src = []
    for f in ref:
        if f["h_ini"] <= h < f["h_fin"]:
            p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y()); src.append((d / V, n))
    t = {}; hq = list(src); heapq.heapify(hq)
    while hq:
        tt, u = heapq.heappop(hq)
        if u in t: continue
        t[u] = tt
        for w, ei in adj[u]:
            if w not in t:
                a, b, L, fs, _, _ = edges[ei]; heapq.heappush(hq, (tt + L / V * (1 + (BETA - 1) * fs[h]), w))
    T[h] = t
flds = QgsFields(); flds.append(QgsField("id_red", QVariant.Int)); [flds.append(QgsField(f"min_{h}", QVariant.Double)) for h in HORAS]
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "tiempo_refugio"
out = B + r"\OUTPUT\resultados\tiempo_refugio_ciudad.gpkg"
if os.path.exists(out): os.remove(out)
w = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
for a, b, L, fs, i, g in edges:
    o = QgsFeature(flds); o.setGeometry(g)
    o.setAttributes([i] + [round(min(T[h].get(a, 1e9), T[h].get(b, 1e9)) / 60, 1) for h in HORAS]); w.addFeature(o)
del w
# población 65+ por portal (como en el paso 10) y tiempo por distrito
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures(): celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0)); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
dist = [(f["name"].replace("Distrito ", ""), f.geometry()) for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\distritos.gpkg", "d", "ogr").getFeatures()]
filas = defaultdict(list)
for c, (g, p65) in celdas.items():
    if p65 <= 0: continue
    pts = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in pts:
        d, n = nearest(x, y); dn = next((nm for nm, gg in dist if gg.contains(QgsGeometry.fromPointXY(QgsPointXY(x, y)))), "Fuera")
        for h in HORAS:
            filas[(dn, h)].append(((T[h].get(n, 1e9) + d / V * BETA) / 60, p65 / len(pts)))
            filas[("Sevilla", h)].append(((T[h].get(n, 1e9) + d / V * BETA) / 60, p65 / len(pts)))
def mediana(v):
    v = sorted(v); tot = sum(w for _, w in v); acc = 0
    for t, w in v:
        acc += w
        if acc >= tot / 2: return t
with open(B + r"\OUTPUT\resultados\tiempo_refugio_distritos.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["distrito", "hora", "pob65", "mediana_min", "pct_10min", "pct_20min", "pct_30min"])
    for (dn, h), v in sorted(filas.items()):
        tot = sum(w for _, w in v)
        wr.writerow([dn, h, round(tot), round(mediana(v), 1)] + [round(100 * sum(w for t, w in v if t <= u) / tot, 1) for u in (10, 20, 30)])
qgs.exitQgis()
