# Paso 22: análisis de sensibilidad de la cobertura a la penalización por sol (beta) y a la velocidad (v).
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
def dij(h, beta, v):
    t = {}; hq = [(r["d"] / v, r["n"]) for r in refs if r["h0"] <= h < r["h1"]]; heapq.heapify(hq)
    while hq:
        tt, u = heapq.heappop(hq)
        if u in t: continue
        t[u] = tt
        for w, ei in adj[u]:
            if w not in t: heapq.heappush(hq, (tt + E[ei][0] / v * (1 + (beta - 1) * E[ei][1][h]), w))
    return t
malla = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\malla_sevilla.gpkg", "m", "ogr"); cidx = QgsSpatialIndex(); celdas = {}
for f in malla.getFeatures():
    pen = f["PENCJUB_MI"]; celdas[f.id()] = (f.geometry(), max(f["EDAD65_"] or 0, 0), pen if pen and pen > 0 else None); cidx.addFeature(f)
por = QgsVectorLayer(B + r"\..\INPUT\REFUGIOS\cdau\portales_sevilla.geojson", "p", "ogr"); en = defaultdict(list)
for f in por.getFeatures():
    if f["tipo_portal_pk"] != "PORTAL": continue
    p = f.geometry().asPoint(); gp = QgsGeometry.fromPointXY(p)
    for c in cidx.intersects(gp.boundingBox()):
        if celdas[c][0].contains(gp): en[c].append((p.x(), p.y())); break
pts = []
for c, (g, p65, pen) in celdas.items():
    if p65 <= 0: continue
    ps = en.get(c) or [(g.centroid().asPoint().x(), g.centroid().asPoint().y())]
    for x, y in ps:
        d, n = nearest(x, y); pts.append((x, y, p65 / len(ps), c, n, d))
TOT = sum(p[2] for p in pts); print('puntos', len(pts), flush=True)
cel = [(c, v[2], v[1]) for c, v in celdas.items() if v[2] and v[1] > 0]
cel.sort(key=lambda z: z[1]); tot = sum(z[2] for z in cel); acc = 0; quint = {}
for c, pen, p in cel:
    quint[c] = min(5, int(acc / tot * 5) + 1); acc += p
def med(lst):
    lst = sorted(lst); w = sum(x[1] for x in lst); a = 0
    for t, ww in lst:
        a += ww
        if a >= w / 2: return t
rows = []
for h in (13, 17):
    for beta in (1.0, 1.16, 1.5, 1.84):
        for v in (0.9, 1.0, 1.2):
            t = dij(h, beta, v)
            tm = [((t.get(p[4], 1e9) + p[5] / v * beta) / 60, p[2], quint.get(p[3])) for p in pts]
            cub = sum(w for x, w, q in tm if x <= 10)
            q1 = [(x, w) for x, w, q in tm if q == 1]; q5 = [(x, w) for x, w, q in tm if q == 5]
            pc = lambda L_: 100 * sum(w for x, w in L_ if x <= 10) / sum(w for x, w in L_)
            rows.append([h, beta, v, round(cub), round(100 * cub / TOT, 2), round(med([(x, w) for x, w, q in tm]), 1), round(pc(q1), 2), round(pc(q5), 2), round(med(q1), 1), round(med(q5), 1)])
            print(rows[-1], flush=True)
with open(B + r"\OUTPUT\resultados\sensibilidad_beta_v.csv", "w", newline="", encoding="utf-8") as fh:
    wr = csv.writer(fh); wr.writerow(["hora", "beta", "v", "pob65_10min", "pct_10min", "mediana_min", "pct10_Q1", "pct10_Q5", "mediana_Q1", "mediana_Q5"]); wr.writerows(rows)
# gráfico
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 9})
fig, axs = plt.subplots(1, 2, figsize=(7.5, 3.3), sharey=False)
col = {0.9: "#b8743a", 1.0: "#1f2937", 1.2: "#3f7896"}
for ax, h in zip(axs, (13, 17)):
    for v in (0.9, 1.0, 1.2):
        sel = [r for r in rows if r[0] == h and r[2] == v]
        ax.plot([r[1] for r in sel], [r[3] for r in sel], marker="o", ms=3.5, lw=1.4 if v == 1.0 else 1, color=col[v], label=f"{str(v).replace('.', ',')} m/s")
    ax.axvline(1.16, color="#9ca3af", lw=0.6, ls="--"); ax.set_xticks([1.0, 1.16, 1.5, 1.84]); ax.set_xticklabels(["1,00", "1,16", "1,50", "1,84"])
    ax.set_xlabel("Penalización por sol (β)"); ax.set_title(f"{h}:00 ({7 if h == 13 else 2} refugios abiertos)", fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", ".")))
    for s_ in ("top", "right"): ax.spines[s_].set_visible(False)
    ax.grid(axis="y", color="#e5e7eb", lw=0.6); ax.set_ylim(bottom=0)
axs[0].set_ylabel("Personas de 65 años o más a ≤10 min"); axs[0].legend(frameon=False, title="Velocidad", fontsize=8, title_fontsize=8)
fig.tight_layout(); fig.savefig(B + r"\OUTPUT\mapas\Figura9_sensibilidad_beta_v.png", dpi=300); fig.savefig(B + r"\OUTPUT\mapas\Figura9_sensibilidad_beta_v.pdf")
print("ok")
qgs.exitQgis()
