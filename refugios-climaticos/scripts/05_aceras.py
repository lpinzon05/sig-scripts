# Paso 5: franjas de acera a partir del bordillo de la cartografía 1:500 y asignación a cada tramo de la red.
# La acera está al lado del bordillo contrario al eje de la calle. Franja de ANCHO m.
# Donde no hay bordillo a menos de BUSQ m del eje (calles peatonales o de plataforma única), la franja es el propio eje con un búfer de 3 m.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import sys, os, datetime, math
from qgis.core import (QgsApplication, QgsVectorLayer, QgsSpatialIndex, QgsGeometry, QgsPointXY, QgsFeature,
                       QgsField, QgsFields, QgsVectorFileWriter, QgsCoordinateReferenceSystem, QgsCoordinateTransformContext, QgsWkbTypes, QgsFeatureRequest)
from qgis.PyQt.QtCore import QVariant
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
BASE = RAIZ + r"\INPUT\REFUGIOS"
LOG = RAIZ + r"\REFUGIOS_CLIMATICOS\scripts\05_log.txt"
ANCHO, BUSQ = 2.0, 15.0
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
red = QgsVectorLayer(BASE + r"\red_peatonal_sevilla.gpkg", "red", "ogr")
bord = QgsVectorLayer(BASE + r"\carto1500_sombra_aceras.gpkg|layername=elementos", "b", "ogr")
bord.setSubsetString("tipo='bordillo'")
ejes = {f["id_red"]: f.geometry() for f in red.getFeatures()}
idx = QgsSpatialIndex()
for f in red.getFeatures():
    g = QgsFeature(f.id()); g.setGeometry(f.geometry()); g.setId(f["id_red"]); idx.addFeature(g)
log(f"red {len(ejes)} tramos")
campos = QgsFields(); campos.append(QgsField("id_red", QVariant.Int)); campos.append(QgsField("origen", QVariant.String))
out = BASE + r"\aceras.gpkg"
if os.path.exists(out): os.remove(out)
opts = QgsVectorFileWriter.SaveVectorOptions(); opts.driverName = "GPKG"; opts.layerName = "aceras"
w = QgsVectorFileWriter.create(out, campos, QgsWkbTypes.Polygon, QgsCoordinateReferenceSystem("EPSG:25830"), QgsCoordinateTransformContext(), opts)
con_bord = set(); n = 0
for f in bord.getFeatures():
    g = f.geometry()
    for parte in g.constParts():
        pl = QgsGeometry(parte.clone())
        if pl.length() < 1: continue
        mid = pl.interpolate(pl.length() / 2)
        cand = idx.nearestNeighbor(mid.asPoint(), 1, BUSQ)
        if not cand: continue
        eje = ejes[cand[0]]
        # lado del eje respecto al bordillo: producto vectorial con el tramo de bordillo en su punto medio
        p = pl.asPolyline() if not pl.isMultipart() else pl.asMultiPolyline()[0]
        d0 = pl.lineLocatePoint(mid)
        a = pl.interpolate(max(0, d0 - 0.5)).asPoint(); b = pl.interpolate(min(pl.length(), d0 + 0.5)).asPoint()
        e = eje.nearestPoint(mid).asPoint(); m = mid.asPoint()
        cruz = (b.x() - a.x()) * (e.y() - m.y()) - (b.y() - a.y()) * (e.x() - m.x())
        # eje a la izquierda (cruz>0) -> acera a la derecha
        lado = QgsGeometry.SideRight if cruz > 0 else QgsGeometry.SideLeft
        franja = pl.singleSidedBuffer(ANCHO, 4, lado, QgsGeometry.JoinStyleMiter, 2.0)
        if franja.isEmpty(): continue
        for pg in (franja.asGeometryCollection() if franja.isMultipart() else [franja]):
            o = QgsFeature(campos); o.setGeometry(pg); o.setAttributes([int(cand[0]), "bordillo"]); w.addFeature(o); n += 1
        con_bord.add(int(cand[0]))
    if n and n % 50000 == 0: log(f"{n} franjas")
sin = 0
for k, eje in ejes.items():
    if k in con_bord: continue
    o = QgsFeature(campos); o.setGeometry(eje.buffer(3, 4)); o.setAttributes([int(k), "eje_3m"]); w.addFeature(o); sin += 1
del w
log(f"fin: {n} franjas de bordillo en {len(con_bord)} tramos; {sin} tramos sin bordillo con búfer de eje")
qgs.exitQgis()
