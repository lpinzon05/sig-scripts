# Paso 10: isócronas estándar y térmicas desde los refugios abiertos a cada hora del 15/07/2026 (miércoles).
# Coste de un tramo = longitud / v * (1 + (beta - 1) * f_sol)   [Melnikov et al., 2022: coste = sombra + beta * sol]
# Población de 65+ de la malla IECA 2024 repartida a partes iguales entre los portales CDAU de cada celda.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, sys, csv, json, heapq, math, datetime
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsSpatialIndex
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"
LOG = B + r"\scripts\10_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
V_BASE = 1.0                      # m/s, provisional (Bohannon y Andrews, 2011), hasta tener la velocidad medida en campo
BETAS = [1.0, 1.16, 1.5, 1.84]    # 1.0 = isócrona estándar
VELS = [0.9, 1.0, 1.2]
HORAS = [9, 11, 13, 15, 17, 19, 21]
UMBRALES = [300, 600, 900]        # s
# --- red
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1))
nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
edges = []   # (a, b, L, [fsol por hora], id_red)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1])
    edges.append((a, b, g.length(), [f[f"f_sol_{h:02d}"] for h in HORAS], f["id_red"]))
adj = defaultdict(list)
for ei, (a, b, L, fs, _) in enumerate(edges):
    adj[a].append((b, ei)); adj[b].append((a, ei))
log(f"red: {len(coords)} nodos, {len(edges)} tramos")
# índice de nodos en rejilla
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
# --- refugios
ref = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "ref", "ogr")
refugios = []
for f in ref.getFeatures():
    p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y())
    refugios.append({"id": f["id"], "nombre": f["nombre"], "h_ini": f["h_ini"], "h_fin": f["h_fin"], "nodo": n, "acc": d})
log("refugios: " + "; ".join(f"{r['id']} {r['h_ini']}-{r['h_fin']} acceso {r['acc']:.0f} m" for r in refugios))
# --- población en portales
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr")
dist = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\distritos.gpkg", "d", "ogr")
dgeo = [(f["name"].replace("Distrito ", ""), f.geometry()) for f in dist.getFeatures()]
celdas = {}; cidx = QgsSpatialIndex()
for f in malla.getFeatures():
    celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0), max(f["POB_TOT"] or 0, 0)); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr")
en_celda = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint()
    for c in cidx.intersects(QgsGeometry.fromPointXY(p).boundingBox()):
        if celdas[c][0].contains(QgsGeometry.fromPointXY(p)): en_celda[c].append((p.x(), p.y())); break
puntos = []   # (x, y, pob65, pob_tot, distrito, nodo, acceso_m)
for c, (g, p65, ptot) in celdas.items():
    if p65 <= 0 and ptot <= 0: continue
    pts = en_celda.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for (x, y) in pts:
        d, n = nearest(x, y)
        dn = next((nm for nm, gg in dgeo if gg.contains(QgsGeometry.fromPointXY(QgsPointXY(x, y)))), "Fuera")
        puntos.append((x, y, p65 / len(pts), ptot / len(pts), dn, n, d if d is not None else 9999))
log(f"puntos de población: {len(puntos)}; 65+ total {sum(p[2] for p in puntos):.0f}")
def dijkstra(fuentes, hi, beta, v, corte):
    t = {}; h = []
    for n, t0 in fuentes: heapq.heappush(h, (t0, n))
    while h:
        tt, u = heapq.heappop(h)
        if u in t: continue
        t[u] = tt
        if tt > corte: continue
        for w, ei in adj[u]:
            if w in t: continue
            a, b, L, fs, _ = edges[ei]
            heapq.heappush(h, (tt + L / v * (1 + (beta - 1) * fs[hi]), w))
    return t
res = []; tiempos_mapa = {}
for hi, hora in enumerate(HORAS):
    abiertos = [r for r in refugios if r["h_ini"] <= hora < r["h_fin"]]
    for v in VELS:
        for beta in BETAS:
            if v != V_BASE and beta not in (1.0, 1.16): continue
            fuentes = [(r["nodo"], r["acc"] / v) for r in abiertos]
            t = dijkstra(fuentes, hi, beta, v, max(UMBRALES)) if fuentes else {}
            if v == V_BASE and beta in (1.0, 1.16): tiempos_mapa[(hora, beta)] = t
            agg = defaultdict(lambda: [0.0] * len(UMBRALES)); tot65 = defaultdict(float)
            for (x, y, p65, ptot, dn, n, acc) in puntos:
                tot65[dn] += p65; tot65["Sevilla"] += p65
                if n is None or n not in t: continue
                tp = t[n] + acc / v * (beta if beta > 1 else 1)   # el último tramo hasta el portal se supone al sol
                for k, u in enumerate(UMBRALES):
                    if tp <= u: agg[dn][k] += p65; agg["Sevilla"][k] += p65
            for dn in tot65:
                res.append([hora, v, beta, len(abiertos), dn, round(tot65[dn])] + [round(x) for x in agg[dn]])
    log(f"{hora}:00 hecho, refugios abiertos {len(abiertos)}")
with open(B + r"\OUTPUT\resultados\isocronas_poblacion.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["hora", "v_ms", "beta", "refugios_abiertos", "distrito", "pob65_total", "pob65_5min", "pob65_10min", "pob65_15min"]); w.writerows(res)
# capa de tramos con tiempo de acceso (v = 1 m/s), estándar y térmica (beta 1,16), para los mapas
flds = QgsFields(); flds.append(QgsField("id_red", QVariant.Int))
for hora in HORAS:
    flds.append(QgsField(f"t_std_{hora:02d}", QVariant.Double)); flds.append(QgsField(f"t_ter_{hora:02d}", QVariant.Double))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "tiempos"
out = B + r"\OUTPUT\resultados\red_tiempos_refugios.gpkg"
if os.path.exists(out): os.remove(out)
wr = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.LineString, red.crs(), QgsCoordinateTransformContext(), opts)
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = nid[key(pl[0])], nid[key(pl[-1])]
    vals = [f["id_red"]]
    for hora in HORAS:
        for beta in (1.0, 1.16):
            t = tiempos_mapa[(hora, beta)]; m = min(t.get(a, 1e9), t.get(b, 1e9))
            vals.append(round(m / 60, 2) if m < 1e8 else None)
    o = QgsFeature(flds); o.setGeometry(g); o.setAttributes(vals); wr.addFeature(o)
del wr
log("fin")
qgs.exitQgis()
