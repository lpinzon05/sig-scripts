# Paso 17: área de servicio por red (refugio abierto más cercano) y carga de cada refugio, 13 h y 17 h (v 1,0 m/s, beta 1,16).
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
    a, b = node(pl[0]), node(pl[-1]); E.append((g.length(), {h: f[f"f_sol_{h:02d}"] for h in (13, 17)}))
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
def dij(h):
    t = {}; who = {}; hq = [(r["d"] / V, r["n"], r["id"]) for r in refs if r["h0"] <= h < r["h1"]]; heapq.heapify(hq)
    while hq:
        tt, u, rid = heapq.heappop(hq)
        if u in t: continue
        t[u] = tt; who[u] = rid
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(hq, (tt + E[ei][0] / V * (1 + (BETA - 1) * E[ei][1][h]), w, rid))
    return t, who
T = {h: dij(h) for h in (13, 17)}
# población por portal, con la celda de origen
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures():
    pen = f["PENCJUB_MI"]; celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0), pen if pen and pen > 0 else None); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
pts = []   # x, y, pob, celda, nodo, acceso
for c, (g, p65, pen) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in ps:
        d, n = nearest(x, y); pts.append((x, y, p65 / len(ps), c, n, d))
def tiempo(pt, h):
    t, _ = T[h]; return (t.get(pt[4], 1e9) + pt[5] / V * BETA) / 60
TOT = sum(p[2] for p in pts)
# capa de tramos con su refugio asignado
import os
red2 = list(red.getFeatures()); ends = []
for f in red2:
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    ends.append((nid[key(pl[0])], nid[key(pl[-1])], g, f["id_red"]))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"
OUTG = B + r"\OUTPUT\resultados\area_servicio_refugios.gpkg"
if os.path.exists(OUTG): os.remove(OUTG)
fl = QgsFields()
for n_, t_ in [("id_red", QVariant.Int), ("ref_13", QVariant.Int), ("min_13", QVariant.Double), ("ref_17", QVariant.Int), ("min_17", QVariant.Double)]: fl.append(QgsField(n_, t_))
opts.layerName = "tramos"; w = QgsVectorFileWriter.create(OUTG, fl, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
km = defaultdict(float)
for a, b, g, i in ends:
    at = []
    for h in (13, 17):
        t, who = T[h]; u = a if t.get(a, 1e18) <= t.get(b, 1e18) else b
        at += [who.get(u), round(t.get(u, 1e9) / 60, 1)]; km[(h, who.get(u))] += g.length() / 1000
    o = QgsFeature(fl); o.setGeometry(g); o.setAttributes([i] + at); w.addFeature(o)
del w
# celdas (centroide) con su población de 65+ y el refugio que les toca (mayoritario por población)
fl2 = QgsFields()
for n_, t_ in [("celda", QVariant.Int), ("pob65", QVariant.Double), ("ref_13", QVariant.Int), ("ref_17", QVariant.Int), ("p10_13", QVariant.Double), ("p10_17", QVariant.Double)]: fl2.append(QgsField(n_, t_))
opts.layerName = "celdas"; opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
w = QgsVectorFileWriter.create(OUTG, fl2, QgsWkbTypes.Point, red.crs(), QgsCoordinateTransformContext(), opts)
porc = defaultdict(list)
for p in pts: porc[p[3]].append(p)
for c, ps in porc.items():
    row = [c, round(sum(p[2] for p in ps), 1)]
    for h in (13, 17):
        _, who = T[h]; s = defaultdict(float)
        for p in ps: s[who.get(p[4])] += p[2]
        row.append(max(s, key=s.get))
    for h in (13, 17): row.append(round(sum(p[2] for p in ps if tiempo(p, h) <= 10), 1))
    o = QgsFeature(fl2); o.setGeometry(celdas[c][0].centroid()); o.setAttributes(row); w.addFeature(o)
del w
with open(B + r"\OUTPUT\resultados\carga_refugios.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["hora", "id", "nombre", "aforo", "pob65_asignada", "pob65_10min", "pct_de_65", "km_calle", "pob65_por_plaza"])
    for h in (13, 17):
        t, who = T[h]; carga = defaultdict(float); c10 = defaultdict(float)
        for p in pts:
            rid = who.get(p[4]); carga[rid] += p[2]
            if tiempo(p, h) <= 10: c10[rid] += p[2]
        for r in refs:
            if r["h0"] <= h < r["h1"]:
                wr.writerow([h, r["id"], r["nombre"], r["aforo"] or "", round(carga[r["id"]]), round(c10[r["id"]]), round(100 * carga[r["id"]] / TOT, 1), round(km[(h, r["id"])], 1), round(carga[r["id"]] / r["aforo"]) if r["aforo"] else ""])
print("ok")
qgs.exitQgis()
