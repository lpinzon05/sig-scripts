# Paso 23: modelo de Huff (1964) a las 13:00. Probabilidad de que la población de 65+ de cada celda elija cada refugio:
# P_ij = A_j * t_ij^-lambda / sum_k(A_k * t_ik^-lambda); t_ij = tiempo térmico por red (beta 1,16; v 1,0 m/s); lambda = 2.
# Atractivo A_j = 1 para todos: no hay aforo publicado y la superficie de Catastro no sirve (la Subdelegación y la CHG comparten la parcela de la Plaza de España, 58.089 m2).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import csv, heapq, math, faulthandler, sys
faulthandler.enable(file=sys.stdout)
print('inicio', flush=True)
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
from qgis.core import QgsCoordinateTransform, QgsFeatureRequest, QgsProject, QgsCoordinateReferenceSystem
LAMBDA = 2.0; H = 13
def dij1(r):
    t = {}; hq = [(r["d"] / V, r["n"])]
    while hq:
        tt, u = heapq.heappop(hq)
        if u in t: continue
        t[u] = tt
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(hq, (tt + E[ei][0] / V * (1 + (BETA - 1) * E[ei][1][H]), w))
    return t
abiertos = [r for r in refs if r["h0"] <= H < r["h1"]]
# atractivo: superficie construida del edificio de Catastro que contiene el refugio (o el más cercano a menos de 60 m)
ed = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\catastro_edificios_H29.gpkg|layername=edificios", "e", "ogr")
to29 = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:25830"), ed.crs(), QgsProject.instance())
for r in abiertos:
    p = to29.transform(QgsPointXY(r["x"], r["y"])); gp = QgsGeometry.fromPointXY(p); best = None
    for f in ed.getFeatures(QgsFeatureRequest().setFilterRect(gp.buffer(60, 4).boundingBox())):
        d = f.geometry().distance(gp)
        if best is None or d < best[0]: best = (d, f)
    g = best[1].geometry(); fl = best[1]["numberOfFloorsAboveGround"]
    try: fl = max(int(fl), 1)
    except: fl = 1
    sup = best[1]["value"] if best[1]["value"] else g.area() * fl
    r["A"] = 1.0; r["sup"] = float(sup); r["dist_ed"] = round(best[0], 1); r["plantas"] = fl
    print(r["id"], r["nombre"][:40], "A", round(r["A"]), "m2; plantas", fl, "; dist", r["dist_ed"], flush=True)
T = {r["id"]: dij1(r) for r in abiertos}; print('dijkstra ok', flush=True)
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures(): celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0)); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
dem_huff = defaultdict(float); dem_near = defaultdict(float); cel_out = []
for c, (g, p65) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    pc = defaultdict(float)
    for x, y in ps:
        d, n = nearest(x, y); w = p65 / len(ps)
        tt = {r["id"]: max((T[r["id"]].get(n, 1e12) + d / V * BETA) / 60, 1.0) for r in abiertos}
        u = {k: next(r["A"] for r in abiertos if r["id"] == k) * t_ ** -LAMBDA for k, t_ in tt.items()}; s = sum(u.values())
        for k in u: pc[k] += w * u[k] / s; dem_huff[k] += w * u[k] / s
        dem_near[min(tt, key=tt.get)] += w
    k1 = max(pc, key=pc.get); cel_out.append((c, p65, k1, pc[k1] / p65, {k: pc[k] / p65 for k in pc}))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "huff"
fl_ = QgsFields()
for n_, t_ in [("pob65", QVariant.Double), ("ref_max", QVariant.Int), ("p_max", QVariant.Double)] + [(f"p_{r['id']}", QVariant.Double) for r in abiertos]: fl_.append(QgsField(n_, t_))
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\huff_13h.gpkg", fl_, QgsWkbTypes.Polygon, malla.crs(), QgsCoordinateTransformContext(), opts)
for c, p65, k1, pm, pr in cel_out:
    o = QgsFeature(fl_); o.setGeometry(celdas[c][0]); o.setAttributes([p65, k1, round(pm, 3)] + [round(pr.get(r["id"], 0), 3) for r in abiertos]); w.addFeature(o)
del w
with open(B + r"\OUTPUT\resultados\huff_13h_demanda.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["id", "nombre", "sup_construida_m2", "plantas", "dist_edificio_m", "demanda_mas_cercano", "demanda_huff", "diferencia"])
    for r in abiertos:
        wr.writerow([r["id"], r["nombre"], round(r["sup"]), r["plantas"], r["dist_ed"], round(dem_near[r["id"]]), round(dem_huff[r["id"]]), round(dem_huff[r["id"]] - dem_near[r["id"]])])
        print(r["id"], round(dem_near[r["id"]]), round(dem_huff[r["id"]]), flush=True)
print("ok"); qgs.exitQgis()
