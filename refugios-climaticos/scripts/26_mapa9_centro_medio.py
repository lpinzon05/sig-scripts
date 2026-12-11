# Paso 26: Mapa 9, centro medio ponderado de la población de 65 años o más y distancia a cada refugio. Se ejecuta dentro de QGIS.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import math
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
P = QgsProject.instance(); root = P.layerTreeRoot(); M = P.layoutManager(); B = RAIZ + r"/REFUGIOS_CLIMATICOS"
N = 'Mapa 9 - Centro medio ponderado'
old = root.findGroup(N)
if old:
    for l in old.findLayers(): P.removeMapLayer(l.layerId())
    root.removeChildNode(old)
grp = root.insertGroup(0, N)
def add(l): P.addMapLayer(l, False); grp.addLayer(l); return l
def tfmt(size, bold=False, color='#1f2937'):
    f = QFont('Times New Roman'); f.setBold(bold); t = QgsTextFormat(); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
NOM = {1: 'TGSS, Dirección Provincial', 2: 'UGT Andalucía', 3: 'Subdelegación del Gobierno', 4: 'Confederación Hidrográfica', 5: 'Fundación Biodiversidad', 6: 'Archivo de Indias (Lonja)', 7: 'Archivo de Indias (Cilla)'}
cm = QgsVectorLayer(B + "/OUTPUT/resultados/centros_medios_ponderados.gpkg", "Centro medio ponderado de la población de 65 años o más", "ogr")
cm.setSubsetString("\"nombre\" LIKE 'toda%'")
cm.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'cross2', 'color': '#b3261e', 'outline_color': '#b3261e', 'outline_width': '0.9', 'size': '5'})))
c = next(cm.getFeatures()).geometry().asPoint()
ref = QgsVectorLayer(B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg", "Refugio climático (MITECO)", "ogr")
ref.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.3', 'size': '4.2'})))
pl = QgsPalLayerSettings(); pl.fieldName = 'id'; t = tfmt(7.5, True); bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.8); bf.setColor(QColor('white')); t.setBuffer(bf)
pl.setFormat(t); pl.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; pl.dist = 0.5
ref.setLabeling(QgsVectorLayerSimpleLabeling(pl)); ref.setLabelsEnabled(True)
dist = sorted((math.hypot(f.geometry().asPoint().x() - c.x(), f.geometry().asPoint().y() - c.y()), f["id"]) for f in ref.getFeatures())
ln = QgsVectorLayer("LineString?crs=EPSG:25830", "Línea recta al refugio más cercano", "memory")
near = [f for f in ref.getFeatures() if f["id"] == dist[0][1]][0].geometry().asPoint()
ft = QgsFeature(); ft.setGeometry(QgsGeometry.fromPolylineXY([c, near])); ln.dataProvider().addFeatures([ft])
QgsVectorFileWriter.writeAsVectorFormat(ln, B + "/OUTPUT/resultados/centro_medio_linea.gpkg", "utf-8", ln.crs(), "GPKG")
ln = QgsVectorLayer(B + "/OUTPUT/resultados/centro_medio_linea.gpkg", "Línea recta al refugio más cercano", "ogr")
ln.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'line_color': '#b3261e', 'line_width': '0.4', 'line_style': 'dash'})))
ma = QgsVectorLayer(B + "/../INPUT/REFUGIOS/malla_sevilla.gpkg", "Población de 65 años o más por celda de 250 m", "ogr"); ma.setSubsetString('"EDAD65_" > 0')
cls = [(1, 49, '#f6efe2', '1-49'), (50, 149, '#ecdcc0', '50-149'), (150, 299, '#dfc59a', '150-299'), (300, 499, '#cfab76', '300-499'), (500, 9999, '#b88f57', '500 o más')]
ma.setRenderer(QgsGraduatedSymbolRenderer('EDAD65_', [QgsRendererRange(a, b + 0.999, QgsFillSymbol.createSimple({'color': col, 'outline_style': 'no'}), lb) for a, b, col, lb in cls]))
dis = QgsVectorLayer(B + "/../INPUT/REFUGIOS/distritos.gpkg", "Distrito", "ogr")
dis.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#6b7280', 'outline_width': '0.3'})))
dsrc = [l for l in P.mapLayersByName('Distrito') if l.labelsEnabled()]
if dsrc: dis.setLabeling(dsrc[0].labeling().clone()); dis.setLabelsEnabled(True)
for l in (cm, ref, ln, dis, ma): add(l)
for g in root.children():
    if isinstance(g, QgsLayerTreeGroup) and g.name() != N: g.setItemVisibilityChecked(False)
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
lay = M.duplicateLayout(M.layoutByName('Mapa 2 - Tiempo al refugio más cercano'), N)
def lab(prefix): return [i for i in lay.items() if isinstance(i, QgsLayoutItemLabel) and (i.text().startswith(prefix) or prefix in i.text()[:40])][0]
mp = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)][0]; mp.setLayers([cm, ref, ln, dis, ma]); mp.setKeepLayerSet(True)
lab('Tiempo a pie').setText('Centro medio ponderado de la población de 65 años o más y distancia en línea recta a los refugios climáticos (Sevilla, 2024)')
lab('Persona de 65').setText('El centro medio es la media de las coordenadas de los portales, ponderada por la población de 65 años o más que se reparte a cada portal. Es la ubicación óptima si solo contara la distancia euclídea.')
h = "<div style='font-family:Times New Roman;font-size:7.4pt;color:#111827'><b style='font-size:8pt'>Distancia en línea recta del centro medio a cada refugio</b><table cellspacing='0' cellpadding='1' width='100%' style='font-size:7.2pt'>"
h += "<tr><td width='70%'><i>Refugio</i></td><td width='30%' align='right'><i>Distancia (km)</i></td></tr>"
for d, k in dist: h += f"<tr><td>{k}. {NOM[k]}</td><td align='right'>{d/1000:.2f}</td></tr>".replace(".", ",").replace(f"{k}, ", f"{k}. ")
h += "</table><br>Población de 65 años o más del municipio: 131.719 personas.</div>"
lab("<div style=").setText(h)
lab('Mediana: la ').setText(f"El centro medio queda en San Pablo-Santa Justa, a {dist[0][0]:.0f} m del refugio de la TGSS. El de la población sin refugio a 10 minutos a las 17:00 está a 17 m del anterior: los refugios quedan cerca del centro medio, pero lejos de la mayoría de la población.")
lab('propia con datos').setText('Elaboración propia con datos de: MITECO, Red de Refugios Climáticos (27/07/2026); IECA, malla estadística de 250 m (1/1/2024) y Callejero Digital de Andalucía Unificado, portales (2026); OpenStreetMap, distritos (2026). ETRS89 / UTM 30N.\nLaura Pinzón. SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla, 2026-27.')
leg = [i for i in lay.items() if isinstance(i, QgsLayoutItemLegend)][0]
leg.setAutoUpdateModel(False); rg = leg.model().rootGroup(); rg.removeAllChildren()
for l in (cm, ln, ref, ma, dis): rg.addLayer(l)
leg.setResizeToContents(True); leg.adjustBoxSize(); leg.refresh()
yb = leg.positionWithUnits().y() + leg.sizeWithUnits().height()
lab("<div style=").attemptMove(QgsLayoutPoint(206, max(96, yb + 4)))
print("dist", [(k, round(d)) for d, k in dist], "leg bottom", round(yb), "distrito del centro:", [f["name"] for f in dis.getFeatures() if f.geometry().contains(QgsGeometry.fromPointXY(c))])
