# Funciones comunes para las composiciones (se ejecuta dentro de QGIS con exec)
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
from qgis.core import *
from qgis._3d import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import Qt
from collections import defaultdict
import glob, os
P = QgsProject.instance(); B = RAIZ + "/BOMBEROS"; R = B + "/OUTPUT/resultados"; P3 = RAIZ + "/INPUT/REFUGIOS"
TNR = "Times New Roman"
def tf(size, bold=False, color="#222222", italic=False):
    t = QgsTextFormat(); f = QFont(TNR); f.setBold(bold); f.setItalic(italic); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
def capa(nombre):
    ls = [l for l in P.mapLayers().values() if l.name() == nombre]; return ls[0] if ls else None
def usadas():
    # capas que usa alguna composición: no se borran, para no dejar vacíos otros mapas
    u = set()
    for lo in P.layoutManager().layouts():
        for it in lo.items():
            if isinstance(it, QgsLayoutItemMap): u |= {l.id() for l in it.layers()}
    return u
def quita(nombre):
    u = usadas()
    for l in [l for l in P.mapLayers().values() if l.name() == nombre and l.id() not in u]: P.removeMapLayer(l.id())
import re, unicodedata, hashlib
CAPAS = B + "/OUTPUT/resultados/capas_mapas.gpkg"
def _tabla(nombre):
    t = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "_", t).strip("_")
    return t[:45] + "_" + hashlib.md5(nombre.encode()).hexdigest()[:6]
def persiste(l):
    # guarda una capa en memoria en capas_mapas.gpkg para que no se pierda al cerrar QGIS
    if not isinstance(l, QgsVectorLayer) or l.providerType() != "memory": return l
    t = _tabla(l.name()); fl = QgsFields()
    for x in l.fields(): fl.append(x)
    o = QgsVectorFileWriter.SaveVectorOptions(); o.driverName = "GPKG"; o.layerName = t
    o.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer if os.path.exists(CAPAS) else QgsVectorFileWriter.CreateOrOverwriteFile
    w = QgsVectorFileWriter.create(CAPAS, fl, l.wkbType(), l.crs(), QgsCoordinateTransformContext(), o)
    for f in l.getFeatures():
        q = QgsFeature(fl); q.setGeometry(f.geometry()); q.setAttributes(f.attributes()); w.addFeature(q)
    del w
    n = QgsVectorLayer(CAPAS + "|layername=" + t, l.name(), "ogr")
    n.setRenderer(l.renderer().clone())
    if l.renderer3D(): n.setRenderer3D(l.renderer3D().clone())
    if l.labeling(): n.setLabeling(l.labeling().clone()); n.setLabelsEnabled(l.labelsEnabled())
    return n
def añade(l, visible=False):
    l = persiste(l)
    quita(l.name()); P.addMapLayer(l, False); n = P.layerTreeRoot().insertLayer(0, l); n.setItemVisibilityChecked(visible); return l
def relleno(c): return QgsFillSymbol.createSimple({'color': c, 'outline_style': 'no'})
def etiqueta(lay, txt, x, y, w, h, size, bold=False, italic=False, color="#222222"):
    l = QgsLayoutItemLabel(lay); l.setText(txt); l.setTextFormat(tf(size, bold, color, italic)); l.attemptMove(QgsLayoutPoint(x, y)); l.attemptResize(QgsLayoutSize(w, h)); lay.addLayoutItem(l); return l
def nueva_composicion(nombre, w=420, h=297):
    M = P.layoutManager(); o = M.layoutByName(nombre)
    if o: M.removeLayout(o)
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(nombre); M.addLayout(lay)
    lay.pageCollection().page(0).setPageSize(QgsLayoutSize(w, h, QgsUnitTypes.LayoutMillimeters)); return lay
def escala_norte(lay, mp, xs, ys, xn, yn, seg=1.0):
    sb = QgsLayoutItemScaleBar(lay); sb.setLinkedMap(mp); sb.setStyle("Single Box"); sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setUnitLabel("km")
    sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(seg); sb.setTextFormat(tf(9)); sb.setHeight(1.5)
    nf = QgsBasicNumericFormat(); nf.setNumberDecimalPlaces(0); sb.setNumericFormat(nf); sb.setFillColor(QColor("#444444")); sb.setFillColor2(QColor("#ffffff"))
    sb.attemptMove(QgsLayoutPoint(xs, ys)); lay.addLayoutItem(sb); sb.update()
    na = QgsLayoutItemPicture(lay); na.setPicturePath(QgsApplication.svgPaths()[0] + "/arrows/NorthArrow_02.svg"); na.attemptResize(QgsLayoutSize(6, 9)); na.attemptMove(QgsLayoutPoint(xn, yn))
    na.setSvgFillColor(QColor("#666666")); na.setSvgStrokeColor(QColor("#666666")); lay.addLayoutItem(na)
def tabla(lay, filas, x, y, w, h, anchos, size=8.5):
    t = QgsLayoutItemManualTable.create(lay); cells = []
    for i, r in enumerate(filas):
        row = []
        for j, v in enumerate(r):
            c = QgsTableCell(v); c.setTextFormat(tf(size, bold=(i == 0 or r[0] == "Total"))); c.setHorizontalAlignment(Qt.AlignLeft if j == 0 else Qt.AlignRight); row.append(c)
        cells.append(row)
    t.setTableContents(cells); t.setIncludeTableHeader(False); t.setGridStrokeWidth(0.1); t.setGridColor(QColor("#c8c8c8")); t.setHorizontalGrid(True); t.setVerticalGrid(False)
    t.setCellMargin(0.8); t.setColumnWidths(anchos); lay.addMultiFrame(t)
    fr = QgsLayoutFrame(lay, t); fr.attemptMove(QgsLayoutPoint(x, y)); fr.attemptResize(QgsLayoutSize(w, h)); t.addFrame(fr); return t
def exporta(lay, ruta, dpi=300):
    # exporta PNG a la resolución indicada y PDF con el mismo nombre, para que los dos estén siempre al día
    ex = QgsLayoutExporter(lay); s = QgsLayoutExporter.ImageExportSettings(); s.dpi = dpi; r = ex.exportToImage(ruta, s)
    pdf = QgsLayoutExporter.PdfExportSettings(); pdf.dpi = dpi; pdf.rasterizeWholeImage = False
    return r, ex.exportToPdf(ruta[:-4] + ".pdf", pdf)
fmt = lambda v: f"{round(v):,}".replace(",", ".")
DIS = [(f["name"], f.geometry()) for f in QgsVectorLayer(P3 + "/distritos.gpkg", "d", "ogr").getFeatures()]
def distrito(g):
    return next((a for a, gg in DIS if gg.contains(g)), None)
# capas base
agua = capa("Agua")
if agua is None: agua = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/agua.gpkg", "Agua", "ogr"); agua.setRenderer(QgsSingleSymbolRenderer(relleno('#dbe7ec'))); agua = añade(agua)
ed = capa("Resto de la edificación")
if ed is None: ed = QgsVectorLayer(R + "/edificios_alturas.gpkg", "Resto de la edificación", "ogr"); ed.setRenderer(QgsSingleSymbolRenderer(relleno('#e7e3dd'))); ed = añade(ed)
