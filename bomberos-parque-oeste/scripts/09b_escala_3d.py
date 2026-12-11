# Paso 9b: alcance de la autoescala en 3D con la nube de puntos LiDAR.
# Para cada edificio con altura de evacuación > 9 m (plantas de Catastro) se prueban posiciones del camión en los tramos
# maniobrables a distancia CTE y se comprueba (1) si la escala llega a la ventana de la última planta y (2) si el tramo de
# escala entre la base giratoria y la ventana está libre de puntos LiDAR (arbolado, otros edificios, cables, farolas).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import glob, math, os, json, struct
import numpy as np
from scipy.spatial import cKDTree
from collections import defaultdict
from osgeo import gdal
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsGeometry,
    QgsPointXY, QgsPoint, QgsSpatialIndex, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsLineString, QgsRectangle)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\BOMBEROS"; P3 = RAIZ + r"\INPUT\REFUGIOS"
log = open(B + r"\scripts\09b_log%s.txt" % ("_test" if os.environ.get("ESC_TEST") else ("_" + os.environ.get("ESC_TAG", "") + os.environ.get("ESC_PART", "").replace("/", "de"))), "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
num = lambda x: x if isinstance(x, (int, float)) else None
# parámetros (supuestos explícitos)
LMAX = float(os.environ.get("ESC_LMAX", "30"))      # longitud útil de escala (M32L-AS, 32 m de altura de trabajo)
AMAX = 75.0      # inclinación máxima de la escala (grados)
ZBASE = 3.3      # altura de la base giratoria sobre la calzada (alto del vehículo 3,3 m)
SILL = 1.0       # alfeizar de la ventana sobre el suelo de la última planta
RAD = float(os.environ.get("ESC_RAD", "0.75"))       # radio del pasillo libre alrededor del eje de la escala
NMIN = 3         # vóxeles de 0,5 m que bloquean el pasillo
H29 = QgsCoordinateReferenceSystem("EPSG:25829"); H30 = QgsCoordinateReferenceSystem("EPSG:25830")
T = QgsCoordinateTransform(H30, H29, QgsProject.instance())
# --- nube de puntos (LAS 1.2, formato 0)
def read_las(fn):
    with open(fn, "rb") as fh: d = fh.read()
    off = struct.unpack_from("<I", d, 96)[0]; n = struct.unpack_from("<I", d, 107)[0]
    sc = struct.unpack_from("<3d", d, 131); of = struct.unpack_from("<3d", d, 155)
    rec = np.frombuffer(d, dtype=np.dtype([("x", "<i4"), ("y", "<i4"), ("z", "<i4"), ("i", "<u2"), ("f", "u1"), ("c", "u1"), ("a", "i1"), ("u", "u1"), ("p", "<u2")]), count=n, offset=off)
    return np.c_[rec["x"] * sc[0] + of[0], rec["y"] * sc[1] + of[1], rec["z"] * sc[2] + of[2]], rec["c"] & 31
TL = {}
for fn in glob.glob(B + r"\OUTPUT\resultados\obst3d\obst_*.las"):
    k = os.path.basename(fn)[5:13]; TL[(int(k[:3]), int(k[4:8]))] = fn
L("hojas", len(TL))
# --- MDT 2 m
ds = gdal.Open(P3 + r"\lidar\mdt_sevilla_H29_2m.tif"); gt0 = ds.GetGeoTransform(); nd = ds.GetRasterBand(1).GetNoDataValue()
# solo la ventana de la zona con LiDAR (ahorra memoria)
_xs = [k[0] for k in TL]; _ys = [k[1] for k in TL]; X0, X1, Y0, Y1 = min(_xs) * 1000 - 200, (max(_xs) + 1) * 1000 + 200, (min(_ys) - 1) * 1000 - 200, max(_ys) * 1000 + 200
c0 = max(0, int((X0 - gt0[0]) / gt0[1])); r0 = max(0, int((Y1 - gt0[3]) / gt0[5])); c1 = min(ds.RasterXSize, int((X1 - gt0[0]) / gt0[1])); r1 = min(ds.RasterYSize, int((Y0 - gt0[3]) / gt0[5]))
MDT = ds.GetRasterBand(1).ReadAsArray(c0, r0, c1 - c0, r1 - r0).astype("f4"); gt = (gt0[0] + c0 * gt0[1], gt0[1], 0, gt0[3] + r0 * gt0[5], 0, gt0[5])
def zt(x, y):
    c = int((x - gt[0]) / gt[1]); r = int((y - gt[3]) / gt[5])
    if 0 <= r < MDT.shape[0] and 0 <= c < MDT.shape[1]:
        v = MDT[r, c]
        if nd is None or v != nd: return float(v)
    return None
# --- plantas de Catastro
mx = defaultdict(int)
for f in QgsVectorLayer(B + r"\..\INPUT\BOMBEROS\catastro\buildingpart.gpkg|layername=partes", "p", "ogr").getFeatures():
    n = f["numberOfFloorsAboveGround"]
    if isinstance(n, int): r = f["localId"][:14]; mx[r] = max(mx[r], n)
# --- población por edificio (capa del paso 5, se casa por punto interior)
pobk = {}
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\edificios_poblacion_alcance.gpkg|layername=edificios", "e", "ogr").getFeatures():
    p = f.geometry().pointOnSurface().asPoint(); pobk[(round(p.x(), 1), round(p.y(), 1))] = (num(f["pob"]) or 0, num(f["pob65"]) or 0)
# --- tramos maniobrables (anchura p10 >= 5 m o sin dato, sin obstáculo bajo 4,5 m)
W = {f["id_tramo"]: num(f["fach_p10"]) for f in QgsVectorLayer(B + r"\OUTPUT\resultados\anchura_calles.gpkg|layername=anchuras", "a", "ogr").getFeatures()}
G = {str(f["id_tramo"]): (num(f["m2_obst"]) or 0) >= 2 for f in QgsVectorLayer(B + r"\OUTPUT\resultados\galibo_tramos_3d" + os.environ.get("GAL_TAG", "") + ".gpkg|layername=galibo", "g", "ogr").getFeatures()}
si = QgsSpatialIndex(); TR = {}
for f in QgsVectorLayer(P3 + r"\red_termica.gpkg|layername=red", "r", "ogr").getFeatures():
    w = W.get(f["id_tramo"])
    if G.get(str(f["id_tramo"]), False) or (w is not None and w < 5): continue
    g = QgsGeometry(f.geometry()); g.transform(T)
    ft = QgsFeature(f.id()); ft.setGeometry(g); si.addFeature(ft); TR[f.id()] = (g, 6.0 if w is None else w)
L("tramos maniobrables", len(TR))
def lim(h): return 23 if h <= 15 else (18 if h <= 20 else 10)
# --- edificios dentro de las hojas
eds = []
for f in QgsVectorLayer(B + r"\OUTPUT\resultados\edificios_alturas.gpkg", "e", "ogr").getFeatures():
    n = mx.get(f["localId"])
    if not n: continue
    hev = (n - 1) * 3.0
    if hev <= 9: continue
    g = QgsGeometry(f.geometry()); p = g.pointOnSurface().asPoint(); pb = pobk.get((round(p.x(), 1), round(p.y(), 1)), (0, 0))
    g.transform(T); c = g.centroid().asPoint(); key = (int(c.x() // 1000), int(c.y() // 1000) + 1)
    if key not in TL: continue
    eds.append((f["localId"], n, hev, pb[0], pb[1], g, key, QgsGeometry(f.geometry())))
L("edificios a analizar", len(eds))
byt = defaultdict(list)
for e in eds: byt[e[6]].append(e)
TEST = os.environ.get("ESC_TEST")
if TEST:
    byt = {(764, 4142): byt[(764, 4142)][:60]}
SUF = ("_test" if TEST else "") + os.environ.get("ESC_TAG", "")
BOX = os.environ.get("ESC_BOX")
if BOX:
    x0_, y0_, x1_, y1_ = map(float, BOX.split(",")); rb = QgsRectangle(x0_, y0_, x1_, y1_)
    byt = {k: [e for e in v if rb.contains(e[7].centroid().asPoint())] for k, v in byt.items()}; byt = {k: v for k, v in byt.items() if v}; SUF = "_abanico"
PART = os.environ.get("ESC_PART")
if PART:
    i_, n_ = map(int, PART.split("/")); ks = sorted(byt)[i_::n_]; byt = {k: byt[k] for k in ks}; SUF = os.environ.get("ESC_TAG", "") + "_p%d" % i_
fl = QgsFields()
for n_, t_ in [("refcat", QVariant.String), ("plantas", QVariant.Int), ("h_evac", QVariant.Double), ("lim_cte", QVariant.Int), ("pob", QVariant.Double), ("pob65", QVariant.Double),
               ("pos_cte", QVariant.Int), ("pos_llega", QVariant.Int), ("pos_libre", QVariant.Int), ("frac_veg", QVariant.Double), ("estado", QVariant.String), ("l_escala", QVariant.Double)]:
    fl.append(QgsField(n_, t_))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "edificios"
we = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\escala_3d_v2" + SUF + ".gpkg", fl, QgsWkbTypes.MultiPolygon, H30, QgsCoordinateTransformContext(), o)
fl2 = QgsFields()
for n_, t_ in [("refcat", QVariant.String), ("tipo", QVariant.String), ("n_obst", QVariant.Int), ("l_escala", QVariant.Double)]: fl2.append(QgsField(n_, t_))
o2 = QgsVectorFileWriter.SaveVectorOptions(); o2.driverName = "GPKG"; o2.layerName = "escalas"; 
wl = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\escala_3d_lineas" + SUF + ".gpkg", fl2, QgsWkbTypes.LineStringZ, H29, QgsCoordinateTransformContext(), o2)
tot = defaultdict(float)
HITS = os.environ.get("ESC_HITS")
if HITS: hj = open(B + r"\OUTPUT\resultados\escala_hits" + SUF + ".jsonl", "w", encoding="utf-8")
for key, lst in byt.items():
    pts = []; cls = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k2 = (key[0] + dx, key[1] + dy)
            if k2 in TL:
                xyz, c = read_las(TL[k2])
                m = (xyz[:, 0] > key[0] * 1000 - 80) & (xyz[:, 0] < key[0] * 1000 + 1080) & (xyz[:, 1] > (key[1] - 1) * 1000 - 80) & (xyz[:, 1] < key[1] * 1000 + 80)
                pts.append(xyz[m]); cls.append(c[m])
    P = np.vstack(pts); C = np.concatenate(cls); tree = cKDTree(P)
    L("hoja", key, "edificios", len(lst), "puntos", len(P))
    for refcat, n, hev, pob, p65, g, _, g30 in lst:
        lm = lim(hev); bb = g.boundingBox(); bb.grow(lm + 10); gx = g.buffer(1.5, 4)
        cands = []
        for tid in si.intersects(bb):
            tg, w = TR[tid]; Lg = tg.length(); s = 0.0
            while s <= Lg:
                cp = tg.interpolate(s).asPoint(); s += 3.0
                gp = QgsGeometry.fromPointXY(cp); d = gp.distance(g)
                off = max(0.0, w / 2 - 1.25)
                if d - off - 1.25 > lm or d > lm + 25: continue
                q = g.nearestPoint(gp).asPoint()
                if d > 0:
                    ux, uy = (q.x() - cp.x()) / d, (q.y() - cp.y()) / d; mv = min(off, max(d - 3.0, 0)); px, py = cp.x() + ux * mv, cp.y() + uy * mv
                else: px, py = cp.x(), cp.y()
                cands.append((px, py, q.x(), q.y()))
        cands.sort(key=lambda t: (t[0] - t[2]) ** 2 + (t[1] - t[3]) ** 2); cands = cands[:40]
        npos = len(cands); nll = 0; nlib = 0; fv = []; best = None; zq0 = None
        # puntos de fachada cada 1,5 m: la escala puede girar y apuntar a cualquier ventana del frente, no solo al punto más cercano
        BP = []
        for part in (g.asGeometryCollection() if g.isMultipart() else [g]):
            ring = QgsGeometry.fromPolylineXY(part.asPolygon()[0]) if part.asPolygon() else None
            if ring is None: continue
            s_ = 0.0
            while s_ <= ring.length(): p_ = ring.interpolate(s_).asPoint(); BP.append((p_.x(), p_.y())); s_ += 1.5
        BP = np.array(BP) if BP else np.zeros((0, 2))
        zq = zt(*g.pointOnSurface().asPoint())
        for px, py, qx, qy in cands:
            z0 = zt(px, py)
            if z0 is None or zq is None or len(BP) == 0: continue
            a = np.array([px, py, z0 + ZBASE]); V = zq + hev + SILL - a[2]
            dh = np.hypot(BP[:, 0] - px, BP[:, 1] - py); dmin = dh.min()
            hmin = V / math.tan(math.radians(AMAX))
            ok = (dh <= dmin + 6.0) & (dh >= hmin) & (np.hypot(dh, V) <= LMAX)
            if not ok.any(): continue
            nll += 1; libre = False; hbest = None
            for j in np.argsort(np.where(ok, dh, 1e9))[:3]:
                if not ok[j]: break
                b = np.array([BP[j, 0], BP[j, 1], zq + hev + SILL]); v = b - a; Lt = float(np.linalg.norm(v))
                # pasillo de la escala: de 1 m tras la base a 1 m antes de la ventana; no cuentan los puntos a menos de 1,5 m de la fachada (balcones, cornisas)
                ts = np.arange(1.0, max(Lt - 1.0, 1.0), 0.5) / Lt; S = a + np.outer(ts, v)
                hits = set()
                for lst_i in tree.query_ball_point(S, RAD): hits.update(lst_i)
                hits = [h for h in hits if not gx.contains(QgsGeometry.fromPointXY(QgsPointXY(P[h, 0], P[h, 1])))] if hits else []
                if len(hits) < NMIN:
                    libre = True
                    if best is None or best[2] != "libre" or Lt < best[4]: best = (a, b, "libre", 0, Lt)
                    break
                if hbest is None or len(hits) < len(hbest[0]): hbest = (hits, a, b, Lt)
            if BOX:
                aa, bb_ = (a, b) if libre else (hbest[1], hbest[2])
                f3 = QgsFeature(fl2); f3.setGeometry(QgsGeometry(QgsLineString([QgsPoint(*aa), QgsPoint(*bb_)]))); f3.setAttributes([refcat, "libre" if libre else "obstruida", 0 if libre else len(hbest[0]), 0.0]); wl.addFeature(f3)
            if HITS:
                if libre: hj.write(json.dumps({"r": refcat, "p": round(pob, 1), "l": 1}) + "\n")
                else:
                    hh = hbest[0]; cv = C[hh]; vg = [h for h, c_ in zip(hh, cv) if c_ in (3, 4, 5)]
                    hj.write(json.dumps({"r": refcat, "p": round(pob, 1), "l": 0, "nv": len(hh) - len(vg), "v": [[round(float(P[h, 0]), 1), round(float(P[h, 1]), 1)] for h in vg]}) + "\n")
            if libre: nlib += 1
            else:
                cv = C[hbest[0]]; fv.append(float(np.isin(cv, [3, 4, 5]).mean()))
                if best is None or (best[2] != "libre" and len(hbest[0]) < best[3]): best = (hbest[1], hbest[2], "obstruida", len(hbest[0]), hbest[3])
        if npos == 0: est = "sin espacio de maniobra"
        elif nll == 0: est = "fuera del alcance de la escala"
        elif nlib == 0: est = "obstruida por arbolado" if np.mean(fv) >= 0.5 else "obstruida por otros elementos"
        else: est = "accesible"
        tot[est] += pob; tot[est + "_65"] += p65; tot[est + "_n"] += 1
        f = QgsFeature(fl); f.setGeometry(g30)
        f.setAttributes([refcat, n, hev, lm, round(pob, 2), round(p65, 2), npos, nll, nlib, round(float(np.mean(fv)), 2) if fv else None, est, round(best[4], 1) if best else None])
        we.addFeature(f)
        if best and not BOX:
            ln = QgsLineString([QgsPoint(*best[0]), QgsPoint(*best[1])]); f2 = QgsFeature(fl2); f2.setGeometry(QgsGeometry(ln))
            f2.setAttributes([refcat, best[2], best[3], round(best[4], 1)]); wl.addFeature(f2)
del we, wl
L(json.dumps({k: round(v, 1) for k, v in tot.items()}, ensure_ascii=False)); L("fin"); log.close()
if HITS: hj.close()
os._exit(0)
