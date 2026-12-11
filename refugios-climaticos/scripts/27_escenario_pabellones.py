# Paso 27: escenario con los 5 pabellones municipales del Plan de Contingencia por Altas Temperaturas (Ayuntamiento de Sevilla, 2025),
# abiertos de 12:00 a 21:00, sumados a los 7 refugios de la red estatal (v 1,0 m/s; beta 1,16).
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
import csv, statistics
for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\pabellones_plan_calor_2025.gpkg|layername=pabellones", "p", "ogr").getFeatures():
    p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y())
    refs.append({"id": f["id"], "nombre": f["nombre"], "h0": f["h_ini"], "h1": f["h_fin"], "aforo": None, "n": n, "d": d, "x": p.x(), "y": p.y()})
ESTATAL = [r for r in refs if r["id"] <= 7]; TODOS = refs
# distritos y quintiles de pensión por punto
dist = [(f["name"].replace("Distrito ", ""), f.geometry()) for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\distritos.gpkg", "d", "ogr").getFeatures()]
pen = {f.id(): (f["PENCJUB_MI"] if f["PENCJUB_MI"] and f["PENCJUB_MI"] > 0 else None) for f in malla.getFeatures()}
cel = sorted([(c, pen[c], celdas[c][1]) for c in celdas if pen[c] and celdas[c][1] > 0], key=lambda z: z[1]); tot = sum(z[2] for z in cel); acc = 0; quint = {}
for c, pe, p in cel: quint[c] = min(5, int(acc / tot * 5) + 1); acc += p
pts2 = []
for c, (g, p65) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in ps:
        d, n = nearest(x, y); dn = next((nm for nm, gg in dist if gg.contains(QgsGeometry.fromPointXY(QgsPointXY(x, y)))), "Fuera")
        pts2.append((p65 / len(ps), n, d, dn, quint.get(c)))
def dij_full(h, fuentes):
    t = {}; hq = [(r["d"] / V, r["n"]) for r in fuentes]; heapq.heapify(hq)
    while hq:
        tt, u = heapq.heappop(hq)
        if u in t: continue
        t[u] = tt
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(hq, (tt + E[ei][0] / V * (1 + (BETA - 1) * E[ei][1][h]), w))
    return t
def med(l):
    l = sorted(l); s = sum(w for _, w in l); a = 0
    for t_, w in l:
        a += w
        if a >= s / 2: return t_
filas = []; dfil = []
for h in (9, 11, 13, 15, 17, 19, 21):
    for esc, fu in (("red estatal", ESTATAL), ("con pabellones", TODOS)):
        ab = [r for r in fu if r["h0"] <= h < r["h1"]]
        if not ab: filas.append([h, esc, 0, 0, 0, "", "", ""]); continue
        t = dij_full(h, ab); tm = [((t.get(n, 1e9) + d / V * BETA) / 60, w, dn, q) for w, n, d, dn, q in pts2]
        c10 = sum(w for x, w, dn, q in tm if x <= 10)
        pq = lambda k: 100 * sum(w for x, w, dn, q in tm if q == k and x <= 10) / sum(w for x, w, dn, q in tm if q == k)
        filas.append([h, esc, len(ab), round(c10), round(med([(x, w) for x, w, dn, q in tm]), 1), round(pq(1), 2), round(pq(5), 2), round(med([(x, w) for x, w, dn, q in tm if q == 1]), 1)])
        if h == 17:
            for dn in sorted(set(z[2] for z in tm)):
                sel = [(x, w) for x, w, d_, q in tm if d_ == dn]; s = sum(w for _, w in sel)
                if s > 0: dfil.append([dn, esc, round(s), round(med(sel), 1), round(100 * sum(w for x, w in sel if x <= 10) / s, 1)])
            if esc == "con pabellones":
                fl = QgsFields(); fl.append(QgsField("min_17", QVariant.Double))
                o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "tiempo_17h_pabellones"
                wr = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\escenario_pabellones_17h.gpkg", fl, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), o)
                for f in red.getFeatures():
                    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
                    a_, b_ = nid[key(pl[0])], nid[key(pl[-1])]; ft = QgsFeature(fl); ft.setGeometry(g); ft.setAttributes([round(min(t.get(a_, 1e9), t.get(b_, 1e9)) / 60, 1)]); wr.addFeature(ft)
                del wr
with open(B + r"\OUTPUT\resultados\escenario_pabellones_horas.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["hora", "escenario", "abiertos", "pob65_10min", "mediana_min", "pct10_Q1", "pct10_Q5", "mediana_Q1"]); w.writerows(filas)
with open(B + r"\OUTPUT\resultados\escenario_pabellones_distritos_17h.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["distrito", "escenario", "pob65", "mediana_min", "pct_10min"]); w.writerows(dfil)
qgs.exitQgis()
