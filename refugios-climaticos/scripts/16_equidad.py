# Paso 15: complementos del ex-post (red actual, v 1,0 m/s, beta 1,16).
# a) equidad por pensión de jubilación (quintiles de celdas)  b) carga de cada refugio  c) buffer euclídeo vs red  d) centro medio ponderado
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import csv, heapq, math
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsSpatialIndex, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsCoordinateReferenceSystem
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; OUT = B + r"\OUTPUT\resultados\expost_complementos_v2.txt"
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

# tiempo por celda: mediana ponderada de los portales de la celda (13 h y 17 h), y clase bivariante pensión x tiempo (terciles)
def med(v):
    v=sorted(v); tot=sum(w for _,w in v); a=0
    for t_,w in v:
        a+=w
        if a>=tot/2: return t_
porc=defaultdict(list)
for p in pts: porc[p[3]].append(p)
out=B+r"\OUTPUT\resultados\malla_equidad.gpkg"
import os
if os.path.exists(out): os.remove(out)
flds=QgsFields()
for n_,t_ in [("pob65",QVariant.Double),("pension",QVariant.Double),("t13",QVariant.Double),("t17",QVariant.Double),("c_pen",QVariant.Int),("c_t13",QVariant.Int),("bivar",QVariant.String)]: flds.append(QgsField(n_,t_))
vals=[]
for c,(g,p65,pen) in celdas.items():
    if p65<=0 or c not in porc: continue
    t13=med([(tiempo(p,13),p[2]) for p in porc[c]]); t17=med([(tiempo(p,17),p[2]) for p in porc[c]])
    vals.append((c,g,p65,pen,t13,t17))
def terc(xs):
    xs=sorted(x for x in xs if x is not None); return xs[len(xs)//3], xs[2*len(xs)//3]
pa,pb=terc([v[3] for v in vals]); ta,tb=terc([v[4] for v in vals])
opts=QgsVectorFileWriter.SaveVectorOptions(); opts.driverName="GPKG"; opts.layerName="equidad"
w=QgsVectorFileWriter.create(out,flds,QgsWkbTypes.Polygon,QgsCoordinateReferenceSystem("EPSG:25830"),QgsCoordinateTransformContext(),opts)
for c,g,p65,pen,t13,t17 in vals:
    cp=None if pen is None else (1 if pen<pa else 2 if pen<pb else 3)
    ct=1 if t13<ta else 2 if t13<tb else 3
    o=QgsFeature(flds); o.setGeometry(g); o.setAttributes([p65,pen,round(t13,1),round(t17,1),cp,ct,f"{cp}{ct}" if cp else None]); w.addFeature(o)
del w
txt.append(f"#TERCILES;pension {pa:.0f} {pb:.0f};t13 {ta:.1f} {tb:.1f}")
TOT = sum(p[2] for p in pts)
# a) equidad: quintiles de celdas según mediana de pensión de jubilación, ponderados por población de 65+
cel = [(c, v[2], v[1]) for c, v in celdas.items() if v[2] and v[1] > 0]
cel.sort(key=lambda z: z[1]); tot = sum(z[2] for z in cel); acc = 0; quint = {}
for c, pen, p in cel:
    quint[c] = min(5, int(acc / tot * 5) + 1); acc += p
P("A) EQUIDAD POR PENSIÓN DE JUBILACIÓN (quintiles de población de 65+ según la mediana de pensión de su celda)")
for h in (13, 17):
    P(f"  {h} h:  quintil | pensión mediana de las celdas (€) | pob65 | % a <=10 min | mediana de minutos")
    for q in range(1, 6):
        sel = [p for p in pts if quint.get(p[3]) == q]; pq = sum(p[2] for p in sel)
        pens = sorted(celdas[c][2] for c in quint if quint[c] == q)
        ts = sorted((tiempo(p, h), p[2]) for p in sel); a2 = 0; med = None
        for tt, w in ts:
            a2 += w
            if a2 >= pq / 2: med = tt; break
        P(f"    Q{q} | {pens[0]:.0f}-{pens[-1]:.0f} | {pq:.0f} | {100*sum(w for tt, w in ts if tt <= 10)/pq:.1f} | {med:.1f}")
# b) carga de cada refugio (personas de 65+ para las que es el más cercano) y a <=10 min
P("B) CARGA DE CADA REFUGIO (65+ para los que es el refugio abierto más cercano | de ellos a <=10 min)")
for h in (13, 17):
    t, who = T[h]; carga = defaultdict(float); c10 = defaultdict(float)
    for p in pts:
        rid = who.get(p[4])
        if rid is None: continue
        carga[rid] += p[2]
        if tiempo(p, h) <= 10: c10[rid] += p[2]
    for r in refs:
        if r["h0"] <= h < r["h1"]:
            P(f"  {h} h | {r['id']} {r['nombre'][:55]} | aforo {r['aforo'] or 's/d'} | {carga[r['id']]:.0f} | {c10[r['id']]:.0f}")
# c) buffer euclídeo de 600 m frente a red (13 h, sin sol y con sol)
P("C) BUFFER EUCLÍDEO DE 600 m FRENTE A ISÓCRONA POR RED (10 min a 1,0 m/s), 13 h")
ab = [r for r in refs if r["h0"] <= 13 < r["h1"]]
bu = sum(p[2] for p in pts if any(math.hypot(p[0] - r["x"], p[1] - r["y"]) <= 600 for r in ab))
red_t = sum(p[2] for p in pts if tiempo(p, 13) <= 10)
P(f"  buffer 600 m: {bu:.0f} | red con sol: {red_t:.0f} | el buffer sobrestima {100*(bu/red_t-1):.0f} %")
# d) centro medio ponderado de la población de 65+ sin cobertura a 17 h y de toda la población de 65+
for nombre, sel in [("toda la población de 65+", pts), ("65+ sin refugio a <=10 min a las 17 h", [p for p in pts if tiempo(p, 17) > 10])]:
    w = sum(p[2] for p in sel); cx = sum(p[0] * p[2] for p in sel) / w; cy = sum(p[1] * p[2] for p in sel) / w
    dmin = min(math.hypot(cx - r["x"], cy - r["y"]) for r in refs)
    P(f"D) centro medio ponderado de {nombre}: X {cx:.0f} Y {cy:.0f} | refugio más cercano a {dmin:.0f} m en línea recta")
    txt.append(f"#CMP;{nombre};{cx};{cy}")
open(OUT, "w", encoding="utf-8").write("\n".join(txt))
# capa de centros medios
flds = QgsFields(); flds.append(QgsField("nombre", QVariant.String))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "cmp"
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\centros_medios_ponderados.gpkg", flds, QgsWkbTypes.Point, QgsCoordinateReferenceSystem("EPSG:25830"), QgsCoordinateTransformContext(), opts)
for l in txt:
    if l.startswith("#CMP"):
        _, n, x, y = l.split(";"); o = QgsFeature(flds); o.setAttributes([n]); o.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(float(x), float(y)))); w.addFeature(o)
del w
print("ok")
