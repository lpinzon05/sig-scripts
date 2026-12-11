# Paso 12: gálibo de 4,5 m sobre el carril de aproximación (3,5 m de ancho) en toda la zona con LiDAR.
# Obstáculo: punto LiDAR entre 3,2 y 4,5 m sobre el terreno, a menos de 1,75 m del eje del tramo y fuera de la huella de los edificios.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import glob, os, struct, json
import numpy as np
from scipy.spatial import cKDTree
from osgeo import gdal
from qgis.core import (QgsApplication, QgsVectorLayer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsGeometry, QgsPointXY,
    QgsSpatialIndex, QgsFeature, QgsFields, QgsField, QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateTransformContext, QgsRectangle, QgsFeatureRequest)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
B = RAIZ + r"\BOMBEROS"; P3 = RAIZ + r"\INPUT\REFUGIOS"
log = open(B + r"\scripts\12_log" + os.environ.get("GAL_TAG", "") + ".txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
H29 = QgsCoordinateReferenceSystem("EPSG:25829"); H30 = QgsCoordinateReferenceSystem("EPSG:25830")
T = QgsCoordinateTransform(H30, H29, QgsProject.instance())
def read_las(fn):
    with open(fn, "rb") as fh: d = fh.read()
    off = struct.unpack_from("<I", d, 96)[0]; n = struct.unpack_from("<I", d, 107)[0]
    sc = struct.unpack_from("<3d", d, 131); of = struct.unpack_from("<3d", d, 155)
    rec = np.frombuffer(d, dtype=np.dtype([("x", "<i4"), ("y", "<i4"), ("z", "<i4"), ("i", "<u2"), ("f", "u1"), ("c", "u1"), ("a", "i1"), ("u", "u1"), ("p", "<u2")]), count=n, offset=off)
    return np.c_[rec["x"] * sc[0] + of[0], rec["y"] * sc[1] + of[1], rec["z"] * sc[2] + of[2]], rec["c"] & 31
ds = gdal.Open(P3 + r"\lidar\mdt_sevilla_H29_2m.tif"); gt = ds.GetGeoTransform(); MDT = ds.GetRasterBand(1).ReadAsArray().astype("f4")
def hag(xyz):
    c = ((xyz[:, 0] - gt[0]) / gt[1]).astype(int); r = ((xyz[:, 1] - gt[3]) / gt[5]).astype(int)
    ok = (r >= 0) & (r < MDT.shape[0]) & (c >= 0) & (c < MDT.shape[1]); h = np.full(len(xyz), -99.0); h[ok] = xyz[ok, 2] - MDT[r[ok], c[ok]]; return h
# huellas de edificios (H29) para descartar puntos sobre tejados
fp = QgsVectorLayer(P3 + r"\catastro_edificios_H29.gpkg|layername=edificios", "e", "ogr"); fi = QgsSpatialIndex(fp.getFeatures()); FG = {f.id(): f.geometry() for f in fp.getFeatures()}
def en_edificio(x, y):
    p = QgsGeometry.fromPointXY(QgsPointXY(x, y))
    return any(FG[i].contains(p) for i in fi.intersects(QgsRectangle(x - 0.1, y - 0.1, x + 0.1, y + 0.1)))
TR = []
for f in QgsVectorLayer(P3 + r"\red_termica.gpkg|layername=red", "r", "ogr").getFeatures():
    g = QgsGeometry(f.geometry()); g.transform(T); TR.append((f["id_tramo"], g))
res = {}
for fn in sorted(glob.glob(B + r"\OUTPUT\resultados\obst3d\obst_*.las")):
    k = os.path.basename(fn)[5:13]; x0 = int(k[:3]) * 1000; y1 = int(k[4:8]) * 1000; rect = QgsRectangle(x0, y1 - 1000, x0 + 1000, y1)
    xyz, cl = read_las(fn); h = hag(xyz); m = (h >= float(os.environ.get("GAL_MIN", "3.2"))) & (h <= float(os.environ.get("GAL_MAX", "4.5"))); P = xyz[m]; C = cl[m]
    if len(P) == 0: continue
    tree = cKDTree(P[:, :2]); n_t = 0
    for idt, g in TR:
        if not g.boundingBox().intersects(rect): continue
        gi = g.intersection(QgsGeometry.fromRect(rect))
        if gi.isEmpty(): continue
        Lg = gi.length(); s = 0.0; S = []
        while s <= Lg: p = gi.interpolate(s).asPoint(); S.append((p.x(), p.y())); s += 1.0
        if not S: continue
        hits = set()
        for lst in tree.query_ball_point(np.array(S), 1.75): hits.update(lst)
        hits = [i for i in hits if not en_edificio(P[i, 0], P[i, 1])]
        a = res.setdefault(idt, [0, 0, 0.0])
        a[0] += len(hits); a[1] += int(np.isin(C[hits], [3, 4, 5]).sum()) if hits else 0; a[2] += Lg; n_t += 1
    L(k, "puntos", len(P), "tramos", n_t)
fl = QgsFields()
for n_, t_ in [("id_tramo", QVariant.String), ("m2_obst", QVariant.Double), ("frac_veg", QVariant.Double), ("long_m", QVariant.Double)]: fl.append(QgsField(n_, t_))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "galibo"
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\galibo_tramos_3d" + os.environ.get("GAL_TAG", "") + ".gpkg", fl, QgsWkbTypes.MultiLineString, H30, QgsCoordinateTransformContext(), o)
for f in QgsVectorLayer(P3 + r"\red_termica.gpkg|layername=red", "r", "ogr").getFeatures():
    a = res.get(f["id_tramo"])
    if not a: continue
    q = QgsFeature(fl); q.setGeometry(f.geometry()); q.setAttributes([str(f["id_tramo"]), a[0] * 0.25, (a[1] / a[0]) if a[0] else None, round(a[2], 1)]); w.addFeature(q)
del w; L("fin", len(res)); log.close(); os._exit(0)
