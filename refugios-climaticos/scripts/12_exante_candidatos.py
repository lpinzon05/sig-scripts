# Paso 12: evaluación ex-ante. Candidatos a refugio (OSM) y selección voraz de máxima cobertura.
# Cobertura = población de 65+ a <= 10 min a pie (1,0 m/s) con penalización por sol (beta 1,16) a la hora indicada.
# Supuesto de la propuesta: los nuevos refugios abren de 9 a 21 h.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, sys, csv, json, re, heapq, math, datetime
from collections import defaultdict
from qgis.core import QgsApplication, QgsVectorLayer, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsSpatialIndex, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; V = 1.0; BETA = 1.16; CORTE = 600; NSEL = 10
HORA = int(sys.argv[1]) if len(sys.argv) > 1 else 17
LOG = B + r"\scripts\12_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
# --- candidatos
j = json.load(open(B + r"\..\INPUT\REFUGIOS\candidatos_osm.json", encoding="utf-8"))
tr = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:4326"), QgsCoordinateReferenceSystem("EPSG:25830"), QgsProject.instance())
cand = []
for e in j["elements"]:
    t = e["tags"]; nom = t.get("name", "").strip(); am = t.get("amenity", ""); hc = t.get("healthcare", "")
    if not nom: continue
    tipo = None
    if am == "library" and not re.search(r"sala de estudio|centros de la salud|archivo", nom, re.I): tipo = "Biblioteca"
    elif am in ("community_centre", "social_centre", "social_facility") and re.search(r"centro c[ií]vico|participaci[oó]n activa|\bCPA\b|hogar del pensionista|centro de mayores|centro social", nom, re.I): tipo = "Centro cívico o de mayores"
    elif am == "marketplace" and re.search(r"mercado", nom, re.I): tipo = "Mercado de abastos"
    elif (am in ("clinic", "doctors") or hc in ("centre", "clinic")) and (re.search(r"centro de salud|^c\.? ?s\.? |consultorio", nom, re.I) or re.search(r"andaluz de salud|SAS", t.get("operator", ""))): tipo = "Centro de salud"
    if not tipo: continue
    lat, lon = (e["lat"], e["lon"]) if "lat" in e else (e["center"]["lat"], e["center"]["lon"])
    p = tr.transform(QgsPointXY(lon, lat)); cand.append({"osm": f"{e['type']}/{e['id']}", "nombre": nom, "tipo": tipo, "x": p.x(), "y": p.y()})
log(f"candidatos válidos {len(cand)}")
# --- red
red = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\red_termica.gpkg|layername=red", "red", "ogr")
key = lambda p: (round(p.x(), 1), round(p.y(), 1)); nid = {}; coords = []
def node(p):
    k = key(p)
    if k not in nid: nid[k] = len(coords); coords.append(k)
    return nid[k]
edges = []; adj = defaultdict(list); col = f"f_sol_{HORA:02d}"
for f in red.getFeatures():
    g = f.geometry(); pl = g.asPolyline() if not g.isMultipart() else g.asMultiPolyline()[0]
    a, b = node(pl[0]), node(pl[-1]); c = g.length() / V * (1 + (BETA - 1) * f[col])
    adj[a].append((b, c)); adj[b].append((a, c))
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
def dijkstra(n0, t0):
    t = {}; h = [(t0, n0)]
    while h:
        tt, u = heapq.heappop(h)
        if u in t or tt > CORTE: continue
        t[u] = tt
        for w, c in adj[u]:
            if w not in t: heapq.heappush(h, (tt + c, w))
    return t
# --- población por portal
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures(): celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0)); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
dist = [(f["name"].replace("Distrito ", ""), f.geometry()) for f in QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\distritos.gpkg", "d", "ogr").getFeatures()]
pts = []   # (nodo, acceso_s, pob65, distrito)
for c, (g, p65) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in ps:
        d, n = nearest(x, y); dn = next((nm for nm, gg in dist if gg.contains(QgsGeometry.fromPointXY(QgsPointXY(x, y)))), "Fuera")
        pts.append((n, d / V * BETA, p65 / len(ps), dn))
por_nodo = defaultdict(list)
for i, (n, acc, p, dn) in enumerate(pts): por_nodo[n].append(i)
def cubiertos(t):
    s = set()
    for n, tt in t.items():
        for i in por_nodo.get(n, []):
            if tt + pts[i][1] <= CORTE: s.add(i)
    return s
# --- situación actual a esa hora
ref = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\refugios_actuales.gpkg", "r", "ogr")
base = set()
for f in ref.getFeatures():
    if f["h_ini"] <= HORA < f["h_fin"]:
        p = f.geometry().asPoint(); d, n = nearest(p.x(), p.y()); base |= cubiertos(dijkstra(n, d / V))
pob = lambda s: sum(pts[i][2] for i in s)
log(f"{HORA} h: cobertura actual {pob(base):.0f}")
cov = {}
for k, c in enumerate(cand):
    d, n = nearest(c["x"], c["y"]); c["acceso"] = d; cov[k] = cubiertos(dijkstra(n, d / V))
    c["pob_sola"] = pob(cov[k])
# --- selección voraz
sel = []; actual = set(base)
for r in range(NSEL):
    mejor = max((k for k in cov if k not in [s[0] for s in sel]), key=lambda k: pob(cov[k] - actual))
    gan = pob(cov[mejor] - actual); actual |= cov[mejor]; sel.append((mejor, gan, pob(actual)))
    log(f"  {r+1}. {cand[mejor]['nombre']} ({cand[mejor]['tipo']}) +{gan:.0f} -> {pob(actual):.0f}")
rank = {k: (i + 1, g, a) for i, (k, g, a) in enumerate(sel)}
# --- salidas
flds = QgsFields()
for n, t in [("osm", QVariant.String), ("nombre", QVariant.String), ("tipo", QVariant.String), ("acceso_m", QVariant.Double), ("pob65_sola", QVariant.Double), ("orden", QVariant.Int), ("pob65_nueva", QVariant.Double), ("pob65_acum", QVariant.Double)]:
    flds.append(QgsField(n, t))
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = f"candidatos_{HORA}h"
out = B + rf"\OUTPUT\resultados\candidatos_refugio_{HORA}h.gpkg"
if os.path.exists(out): os.remove(out)
w = QgsVectorFileWriter.create(out, flds, QgsWkbTypes.Point, QgsCoordinateReferenceSystem("EPSG:25830"), QgsCoordinateTransformContext(), opts)
for k, c in enumerate(cand):
    o = QgsFeature(flds); o.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(c["x"], c["y"])))
    rk = rank.get(k, (None, None, None))
    o.setAttributes([c["osm"], c["nombre"], c["tipo"], round(c["acceso"], 1), round(c["pob_sola"]), rk[0], round(rk[1]) if rk[1] is not None else None, round(rk[2]) if rk[2] is not None else None]); w.addFeature(o)
del w
with open(B + rf"\OUTPUT\resultados\seleccion_voraz_{HORA}h.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["orden", "nombre", "tipo", "pob65_nueva", "pob65_acumulada"]); wr.writerow([0, "Red actual", "", "", round(pob(base))])
    for i, (k, g, a) in enumerate(sel): wr.writerow([i + 1, cand[k]["nombre"], cand[k]["tipo"], round(g), round(a)])
# cobertura por distrito antes y después
agg = defaultdict(lambda: [0, 0, 0])
for i, (n, acc, p, dn) in enumerate(pts):
    agg[dn][0] += p
    if i in base: agg[dn][1] += p
    if i in actual: agg[dn][2] += p
with open(B + rf"\OUTPUT\resultados\exante_distritos_{HORA}h.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["distrito", "pob65", "cubierta_actual", "cubierta_propuesta"])
    for dn, (a, b, c) in sorted(agg.items()): wr.writerow([dn, round(a), round(b), round(c)])
log("fin")
