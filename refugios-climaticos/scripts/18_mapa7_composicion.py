# Paso 18: capas y composición del Mapa 7 (área de servicio y carga de cada refugio). Se ejecuta dentro de QGIS:
# exec(open(r"%SIG_RAIZ%\REFUGIOS_CLIMATICOS\scripts\18_mapa7_composicion.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
P = QgsProject.instance(); root = P.layerTreeRoot(); M = P.layoutManager()
N = 'Mapa 7 - Área de servicio y carga por refugio'
B = RAIZ + r"/REFUGIOS_CLIMATICOS"; GP = B + "/OUTPUT/resultados/area_servicio_refugios.gpkg"; REF = B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg"
COLC = {4: '#9fbfd0', 5: '#e8c9a4'}; COLP = {4: '#3f7896', 5: '#b8743a'}
NOM = {4: 'Sede de la Confederación Hidrográfica del Guadalquivir (4)', 5: 'Sede de la Fundación Biodiversidad (5)'}
TNR = 'Times New Roman'
def tfmt(size, bold=False, color='#1f2937'):
    f = QFont(TNR); f.setBold(bold); t = QgsTextFormat(); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
# ---------- capas ----------
old = root.findGroup(N)
if old:
    for l in old.findLayers(): P.removeMapLayer(l.layerId())
    root.removeChildNode(old)
grp = root.insertGroup(0, N)
def add(l): P.addMapLayer(l, False); grp.addLayer(l); return l
ref = QgsVectorLayer(REF, "Refugio climático abierto a las 17:00", "ogr"); ref.setSubsetString('"h_ini" <= 17 AND 17 < "h_fin"')
ref.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.3', 'size': '4.4'})))
pl = QgsPalLayerSettings(); pl.fieldName = 'id'; t = tfmt(8, True); bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.8); bf.setColor(QColor('white')); t.setBuffer(bf)
pl.setFormat(t); pl.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; pl.dist = 0.6
ref.setLabeling(QgsVectorLayerSimpleLabeling(pl)); ref.setLabelsEnabled(True)
cer = QgsVectorLayer(REF, "Refugio cerrado a las 17:00", "ogr"); cer.setSubsetString('NOT ("h_ini" <= 17 AND 17 < "h_fin")')
cer.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#ffffff', 'outline_color': '#6b7280', 'outline_width': '0.35', 'size': '3.4'})))
cel = QgsVectorLayer(GP + "|layername=celdas", "Población de 65 años o más según el refugio que le corresponde", "ogr"); cel.setSubsetString('"pob65" >= 1')
expr = 'scale_linear(sqrt("pob65"),0,sqrt(800),0,4.2)'
def csym(color):
    s = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': color, 'outline_color': '#ffffff', 'outline_width': '0.15', 'size': '2'}); s.setOpacity(0.8)
    s.setDataDefinedSize(QgsProperty.fromExpression(expr)); return s
rc = QgsCategorizedSymbolRenderer('ref_17', [QgsRendererCategory(k, csym(COLP[k]), NOM[k]) for k in (4, 5)])
rc.setSourceSymbol(csym('#9ca3af'))
dl = QgsDataDefinedSizeLegend(); dl.setLegendType(QgsDataDefinedSizeLegend.LegendSeparated)
dl.setClasses([QgsDataDefinedSizeLegend.SizeClass(4.2 * (v / 800) ** 0.5, f"{v:,}".replace(",", ".")) for v in (700, 300, 50)])
dl.setSymbol(QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,0', 'outline_color': '#4b5563', 'outline_width': '0.25'}))
dl.setTextFormat(tfmt(7.5)) if hasattr(dl, 'setTextFormat') else dl.setFont(QFont(TNR, 7))
rc.setDataDefinedSizeLegend(dl)
cel.setRenderer(rc)
tr = QgsVectorLayer(GP + "|layername=tramos", "Área de servicio por la red peatonal (17:00)", "ogr")
tr.setRenderer(QgsCategorizedSymbolRenderer('ref_17', [QgsRendererCategory(k, QgsLineSymbol.createSimple({'line_color': COLC[k], 'line_width': '0.3'}), NOM[k]) for k in (4, 5)]))
PAL = {1: '#d9c6a5', 2: '#b9cfa8', 3: '#a9c4d6', 4: '#c7b7d6', 5: '#e6b8a8', 6: '#d6d0a0', 7: '#a8d0c8'}
tr13 = QgsVectorLayer(GP + "|layername=tramos", "Área de servicio a las 13:00", "ogr")
tr13.setRenderer(QgsCategorizedSymbolRenderer('ref_13', [QgsRendererCategory(k, QgsLineSymbol.createSimple({'line_color': c, 'line_width': '0.3'}), str(k)) for k, c in PAL.items()]))
ref13 = QgsVectorLayer(REF, "Refugios a las 13:00", "ogr")
ref13.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.2', 'size': '2.4'})))
dis = QgsVectorLayer(B + "/../INPUT/REFUGIOS/distritos.gpkg", "Distrito", "ogr")
dis.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#6b7280', 'outline_width': '0.3'})))
dsrc = P.mapLayersByName('Distrito')
if dsrc and dsrc[0].labeling(): dis.setLabeling(dsrc[0].labeling().clone()); dis.setLabelsEnabled(dsrc[0].labelsEnabled())
dis13 = QgsVectorLayer(B + "/../INPUT/REFUGIOS/distritos.gpkg", "Distrito (13:00)", "ogr")
dis13.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#9ca3af', 'outline_width': '0.15'})))
edi = P.mapLayersByName('Edificación (Catastro)')[0].clone(); edi.setName('Edificación (Catastro)')
for l in (cer, ref, cel, dis, tr, edi, ref13, dis13, tr13): add(l)
for l in (ref13, dis13, tr13): grp.findLayer(l.id()).setItemVisibilityChecked(False)
for g in root.children():
    if isinstance(g, QgsLayerTreeGroup) and g.name().startswith('Mapa ') and g.name() != N: g.setItemVisibilityChecked(False)
# ---------- composición ----------
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
lay = M.duplicateLayout(M.layoutByName('Mapa 2 - Tiempo al refugio más cercano'), N)
def lab(prefix): return [i for i in lay.items() if isinstance(i, QgsLayoutItemLabel) and i.text().startswith(prefix)][0]
mp = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)][0]
mp.setLayers([cer, ref, cel, dis, tr, edi]); mp.setKeepLayerSet(True)
lab('Tiempo a pie').setText('Área de servicio y carga de los refugios climáticos abiertos a las 17:00 para la población de 65 años o más (Sevilla, 15/07/2026)')
lab('Persona de 65').setText('Cada calle y cada persona de 65 años o más se asigna al refugio abierto al que llega antes a pie por la red peatonal (1,0 m/s; el tramo al sol cuenta un 16 % más, β = 1,16). A las 17:00 siguen abiertos 2 de los 7 refugios.')
lab('Mediana: la ').setText('Aforo publicado solo para la Confederación Hidrográfica del Guadalquivir: 6 plazas, que a las 17:00 equivalen a 7.236 personas de 65 años o más por plaza. El total asignado (131.687) es menor que la población del municipio (131.719) porque 32 personas viven junto a tramos sin conexión con el resto de la red.')
rows = [(1, 'TGSS (Dirección Provincial)', 76333, 896, None, None), (2, 'UGT Andalucía', 14456, 1798, None, None), (3, 'Subdelegación del Gobierno', 15955, 83, None, None),
        (4, 'Confederación Hidrográfica', 8087, 430, 43418, 430), (5, 'Fundación Biodiversidad', 3137, 575, 88269, 957),
        (6, 'Archivo de Indias (Lonja)', 12766, 1090, None, None), (7, 'Archivo de Indias (Cilla)', 953, 247, None, None)]
fmt = lambda v: f"{v:,}".replace(",", ".")
def td(t, b=False): return f"<td width='14%' align='right'>{'<b>' if b else ''}{t}{'</b>' if b else ''}</td>"
h = "<div style='font-family:Times New Roman;font-size:7.4pt;color:#111827'><b style='font-size:8pt'>Población de 65 años o más asignada a cada refugio</b><table cellspacing='0' cellpadding='1' width='100%' style='font-size:7pt'>"
h += "<tr><td width='44%'></td><td colspan='2' align='center'><i>13:00</i></td><td colspan='2' align='center'><i>17:00</i></td></tr>"
h += "<tr><td width='44%'><i>Refugio</i></td>" + "".join(td('<i>' + x + '</i>') for x in ('Asignada', 'A ≤10 min', 'Asignada', 'A ≤10 min')) + "</tr>"
for i, n, a13, b13, a17, b17 in rows:
    h += f"<tr><td width='44%'>{i}. {n}</td>" + td(fmt(a13)) + td(fmt(b13)) + (td(fmt(a17), True) + td(fmt(b17)) if a17 else td('cerrado') + td('')) + "</tr>"
h += "<tr><td><b>Sevilla</b></td>" + td('131.687', True) + td('5.118', True) + td('131.687', True) + td('1.386', True) + "</tr></table></div>"
lab("<div style=").setText(h)
# leyenda
leg = [i for i in lay.items() if isinstance(i, QgsLayoutItemLegend)][0]
leg.setAutoUpdateModel(False); rg = leg.model().rootGroup(); rg.removeAllChildren()
for l, ttl in [(ref, None), (cer, None), (tr, 'Calle según el refugio abierto al que se llega antes'), (cel, 'Personas de 65 años o más por celda de 250 m, con el color de su refugio'), (dis, None)]:
    nd = rg.addLayer(l)
    if ttl: nd.setCustomProperty('legend/title-label', ttl)
nl = rg.findLayer(cel); leg.model().refreshLayerLegend(nl)
nodes = leg.model().layerLegendNodes(nl)
QgsMapLayerLegendUtils.setLegendNodeOrder(nl, [i for i, nd_ in enumerate(nodes) if str(nd_.data(0)) in ('700', '300', '50')]); leg.model().refreshLayerLegend(nl)
leg.setWrapString('|'); leg.setResizeToContents(True); leg.adjustBoxSize(); leg.refresh()
ybot = leg.positionWithUnits().y() + leg.sizeWithUnits().height()
tab = lab("<div style="); tab.attemptMove(QgsLayoutPoint(206, 92))
na = lab('Aforo publicado'); na.attemptMove(QgsLayoutPoint(206, 137)); na.attemptResize(QgsLayoutSize(84, 22))
# mapa de las 13:00
ins = QgsLayoutItemMap(lay); lay.addLayoutItem(ins); ins.setId('mapa_13h')
ins.attemptMove(QgsLayoutPoint(137, 162)); ins.attemptResize(QgsLayoutSize(62, 37))
ins.setLayers([ref13, dis13, tr13]); ins.setKeepLayerSet(True)
ex = QgsCoordinateTransform(dis.crs(), P.crs(), P).transformBoundingBox(dis.extent()); ex.grow(300); ins.zoomToExtent(ex); ins.setScale(ins.scale() * 1.02)
ins.setFrameEnabled(True); ins.setFrameStrokeColor(QColor('#9ca3af')); ins.setFrameStrokeWidth(QgsLayoutMeasurement(0.2)); ins.setBackgroundColor(QColor('white'))
ins.setLabelMargin(QgsLayoutMeasurement(0)) if hasattr(ins, 'setLabelMargin') else None
cap = QgsLayoutItemLabel(lay); lay.addLayoutItem(cap)
cap.setText('A las 13:00 los 7 refugios abiertos se reparten la ciudad (un color por refugio)'); cap.setTextFormat(tfmt(7, False, '#374151'))
cap.attemptMove(QgsLayoutPoint(137, 155)); cap.attemptResize(QgsLayoutSize(62, 7)); cap.setBackgroundEnabled(True); cap.setBackgroundColor(QColor('white'))
iface.mapCanvas().refresh()
print("Mapa 7 montado; leyenda", round(leg.sizeWithUnits().height(), 1), "mm de alto")
