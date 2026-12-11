# Paso 25: complementos para la presentación. a) población a <=10 min de dos o más refugios (solape de áreas de influencia, 13 h)
# b) escenario de ampliar horario: los 7 refugios actuales abiertos a todas las horas (v 1,0 m/s; beta 1,16).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import csv, heapq, math
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsSpatialIndex, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsCoordinateReferenceSystem
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16
txt = []
def P(*a): txt.append(" ".join(str(x) for x in a))
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
E = []; adj = defaultdict(list)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); E.append((g.length(), {h: f[f"f_sol_{h:02d}"] for h in (9, 11, 13, 15, 17, 19, 21)}))
    adj[a].append((b, len(E) - 1)); adj[b].append((a, len(E) - 1))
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
refs = []
for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr").getFeatures():
    p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y())
    refs.append({"id": f["id"], "nombre": f["nombre"], "h0": f["h_ini"], "h1": f["h_fin"], "aforo": f["aforo"], "n": n, "d": d, "x": p.x(), "y": p.y()})
def dij(h, fuentes):
    t = {}; hq = [(r["d"] / V, r["n"]) for r in fuentes]; heapq.heapify(hq)
    while hq:
        tt, u = heapq.heappop(hq)
        if u in t: continue
        if tt > 900: break
        t[u] = tt
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(hq, (tt + E[ei][0] / V * (1 + (BETA - 1) * E[ei][1][h]), w))
    return t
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
        d, n = nearest(x, y); pts.append((p65 / len(ps), n, d))
out = []
# a) solape a las 13 h
ab = [r for r in refs if r["h0"] <= 13 < r["h1"]]; T1 = {r["id"]: dij(13, [r]) for r in ab}
cnt = defaultdict(float); ind = defaultdict(float)
for w, n, d in pts:
    k = 0
    for r in ab:
        if (T1[r["id"]].get(n, 1e9) + d / V * BETA) / 60 <= 10: k += 1; ind[r["id"]] += w
    cnt[k] += w
out.append("A) SOLAPE 13 h: personas de 65+ segun el numero de refugios a <=10 min")
for k in sorted(cnt): out.append(f"  {k} refugios: {cnt[k]:.0f}")
out.append(f"  suma de los umbrales individuales: {sum(ind.values()):.0f} | poblacion distinta cubierta: {sum(v for k, v in cnt.items() if k >= 1):.0f} | en dos o mas: {sum(v for k, v in cnt.items() if k >= 2):.0f}")
for r in ab: out.append(f"  umbral {r['id']} {r['nombre'][:40]}: {ind[r['id']]:.0f}")
# b) horario ampliado
out.append("B) HORARIO: hora | abiertos hoy | 65+ a <=10 min hoy | con los 7 abiertos")
for h in (9, 11, 13, 15, 17, 19, 21):
    res = []
    for fu in ([r for r in refs if r["h0"] <= h < r["h1"]], refs):
        if not fu: res.append(0); continue
        t = dij(h, fu); res.append(sum(w for w, n, d in pts if (t.get(n, 1e9) + d / V * BETA) / 60 <= 10))
    out.append(f"  {h} | {sum(1 for r in refs if r['h0'] <= h < r['h1'])} | {res[0]:.0f} | {res[1]:.0f}")
open(B + r"\OUTPUT\resultados\complementos_presentacion.txt", "w", encoding="utf-8").write("\n".join(out))
qgs.exitQgis()
