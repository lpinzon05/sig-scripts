# Paso 3: anchura de cada tramo del callejero (CDAU) medida con transectos perpendiculares cada 5 m:
# de fachada a fachada (huellas de Catastro) y de bordillo a bordillo (cartografía 1:500 de la Gerencia).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import math
from qgis.core import (QgsApplication, QgsVectorLayer, QgsSpatialIndex, QgsGeometry, QgsPointXY, QgsFeature, QgsFields, QgsField,
    QgsVectorFileWriter, QgsWkbTypes, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsCoordinateTransformContext, QgsFeatureRequest)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
P3 = RAIZ + r"\INPUT\REFUGIOS"; B = RAIZ + r"\BOMBEROS"
log = open(B + r"\scripts\03_log.txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
H30 = QgsCoordinateReferenceSystem("EPSG:25830")
ed = QgsVectorLayer(P3 + r"\catastro_edificios_H29.gpkg|layername=edificios", "e", "ogr")
tr = QgsCoordinateTransform(ed.crs(), H30, QgsProject.instance())
EG = {}; ie = QgsSpatialIndex()
for f in ed.getFeatures():
    g = QgsGeometry(f.geometry()); g.transform(tr); EG[f.id()] = g; nf = QgsFeature(f.id()); nf.setGeometry(g); ie.addFeature(nf)
L("edificios", len(EG))
bo = QgsVectorLayer(P3 + r"\carto1500_sombra_aceras.gpkg|layername=elementos", "b", "ogr"); bo.setSubsetString("tipo = 'bordillo'")
BG = {}; ib = QgsSpatialIndex()
for f in bo.getFeatures():
    BG[f.id()] = QgsGeometry(f.geometry()); ib.addFeature(f)
L("bordillos", len(BG))
def dist_lado(p, v, idx, GG, maxd=25.0):
    end = QgsPointXY(p.x() + v[0] * maxd, p.y() + v[1] * maxd); ray = QgsGeometry.fromPolylineXY([p, end]); best = None
    for i in idx.intersects(ray.boundingBox()):
        g = GG[i]
        if not g.intersects(ray): continue
        x = g.intersection(ray)
        for vx in x.vertices():
            d = math.hypot(vx.x() - p.x(), vx.y() - p.y())
            if best is None or d < best: best = d
    return best
tram = QgsVectorLayer(P3 + r"\cdau\tramos_sevilla.gpkg|layername=tramos_sevilla", "t", "ogr")
fl = QgsFields()
for n, t in [("id_tramo", QVariant.LongLong), ("n_trans", QVariant.Int), ("fach_min", QVariant.Double), ("fach_p10", QVariant.Double), ("fach_med", QVariant.Double),
             ("bord_min", QVariant.Double), ("bord_med", QVariant.Double), ("pct_fach_lt5", QVariant.Double), ("pct_fach_lt35", QVariant.Double), ("pasaje", QVariant.Int)]: fl.append(QgsField(n, t))
o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = "anchuras"
w = QgsVectorFileWriter.create(B + r"\OUTPUT\resultados\anchura_calles.gpkg", fl, QgsWkbTypes.LineString, H30, QgsCoordinateTransformContext(), o)
k = 0
for f in tram.getFeatures():
    g = f.geometry(); Lg = g.length(); fa = []; bd = []; pas = 0
    ds = [Lg / 2] if Lg < 10 else [d for d in [x * 5.0 for x in range(1, int(Lg // 5) + 1)] if 2.5 < d < Lg - 2.5]
    for d in ds:
        p = g.interpolate(d).asPoint(); a = g.interpolateAngle(d); v = (math.cos(a), -math.sin(a))
        pg = QgsGeometry.fromPointXY(p)
        if any(EG[i].contains(pg) for i in ie.intersects(pg.boundingBox())): pas += 1; continue
        l1 = dist_lado(p, v, ie, EG); l2 = dist_lado(p, (-v[0], -v[1]), ie, EG)
        if l1 is not None and l2 is not None: fa.append(l1 + l2)
        b1 = dist_lado(p, v, ib, BG, 15); b2 = dist_lado(p, (-v[0], -v[1]), ib, BG, 15)
        if b1 is not None and b2 is not None: bd.append(b1 + b2)
    fa.sort(); bd.sort()
    q = lambda s, p_: s[min(len(s) - 1, int(len(s) * p_))] if s else None
    o_ = QgsFeature(fl); o_.setGeometry(g)
    o_.setAttributes([f["id_tramo"], len(ds), fa[0] if fa else None, q(fa, 0.1), q(fa, 0.5), bd[0] if bd else None, q(bd, 0.5),
                      round(100 * sum(1 for x in fa if x < 5) / len(fa), 1) if fa else None, round(100 * sum(1 for x in fa if x < 3.5) / len(fa), 1) if fa else None, pas])
    w.addFeature(o_); k += 1
    if k % 1000 == 0: L("tramos", k)
del w; L("fin", k); qgs.exitQgis()
