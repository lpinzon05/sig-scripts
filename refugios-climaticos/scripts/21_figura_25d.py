# Paso 21: figura en 2,5D (edificios levantados con su altura del LiDAR) de la sombra a las 17:00 en el entorno de la
# Fundación Biodiversidad. Sustituye a la vista 3D, que cierra QGIS en este equipo. Se ejecuta dentro de QGIS:
# exec(open(r"%SIG_RAIZ%\REFUGIOS_CLIMATICOS\scripts\21_figura_25d.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
P = QgsProject.instance(); root = P.layerTreeRoot(); M = P.layoutManager()
B = RAIZ + r"/REFUGIOS_CLIMATICOS"; GP = B + "/OUTPUT/resultados/escena3d_17h.gpkg"; TNR = 'Times New Roman'
N = 'Figura 8 - Sombra a las 17:00 junto a la Fundación Biodiversidad'
for nm in (N, 'Figura 3D - Sombra a las 17:00 junto a la Fundación Biodiversidad'):
    old = root.findGroup(nm)
    if old:
        for l in old.findLayers(): P.removeMapLayer(l.layerId())
        root.removeChildNode(old)
grp = root.insertGroup(0, N)
def add(l): P.addMapLayer(l, False); grp.addLayer(l); return l
def tfmt(size, bold=False, color='#1f2937'):
    f = QFont(TNR); f.setBold(bold); t = QgsTextFormat(); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
ref = QgsVectorLayer(B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg", "Refugio climático abierto a las 17:00 (Fundación Biodiversidad)", "ogr"); ref.setSubsetString('"id" = 5')
ref.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.5', 'size': '6.5'})))
arb = QgsVectorLayer(GP + "|layername=arboles", "Árbol (cartografía 1:500)", "ogr")
s = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '#86ad73', 'outline_color': '#5d8a4c', 'outline_width': '0.15', 'size': '5', 'size_unit': 'MapUnit'}); s.setOpacity(0.85)
arb.setRenderer(QgsSingleSymbolRenderer(s))
edi = QgsVectorLayer(GP + "|layername=edificios", "Edificio con su altura del LiDAR", "ogr")
r25 = Qgs25DRenderer(); r25.setRoofColor(QColor('#e4dfd5')); r25.setWallColor(QColor('#a9a297')); r25.setWallShadingEnabled(True)
r25.setShadowEnabled(False); edi.setRenderer(r25)
QgsExpressionContextUtils.setLayerVariable(edi, 'qgis_25d_height', '"altura"')
QgsExpressionContextUtils.setLayerVariable(edi, 'qgis_25d_angle', 70)
tr = QgsVectorLayer(GP + "|layername=tramos", "Fracción del tramo al sol a las 17:00", "ogr")
cls = [(0, 0.2, '#9fc3d4', 'Menos del 20 %'), (0.2, 0.5, '#f2d08b', 'Del 20 al 50 %'), (0.5, 0.8, '#ee9f5c', 'Del 50 al 80 %'), (0.8, 1.0001, '#cf4f2c', 'Más del 80 %')]
tr.setRenderer(QgsGraduatedSymbolRenderer('f_sol_17', [QgsRendererRange(a, b, QgsFillSymbol.createSimple({'color': c, 'outline_style': 'no'}), l) for a, b, c, l in cls]))
sh = QgsRasterLayer(B + "/OUTPUT/resultados/escena3d_sombra17.tif", "Suelo a las 17:00 (LiDAR 0,5 m)")
sh.setRenderer(QgsPalettedRasterRenderer(sh.dataProvider(), 1, [QgsPalettedRasterRenderer.Class(0, QColor('#fbf8f1'), 'Al sol'), QgsPalettedRasterRenderer.Class(1, QColor('#7f8a9c'), 'En sombra de edificio o arbolado')]))
for l in (ref, arb, tr, edi, sh): add(l)
for g in root.children():
    if isinstance(g, QgsLayerTreeGroup) and g.name() != N: g.setItemVisibilityChecked(False)
# km de calle por clase (las franjas tienen 4 m de ancho)
km = [0, 0, 0, 0]
for f in tr.getFeatures():
    v = f["f_sol_17"]; i = 0 if v < 0.2 else 1 if v < 0.5 else 2 if v < 0.8 else 3; km[i] += f.geometry().area() / 4 / 1000
tot = sum(km)
# composición
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
lay = M.duplicateLayout(M.layoutByName('Mapa 2 - Tiempo al refugio más cercano'), N)
def lab(prefix): return [i for i in lay.items() if isinstance(i, QgsLayoutItemLabel) and (i.text().startswith(prefix) or prefix in i.text()[:40])][0]
mp = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)][0]
mp.setLayers([ref, arb, tr, edi, sh]); mp.setKeepLayerSet(True)
mp.zoomToExtent(QgsRectangle(234750, 4141420, 235560, 4142180)); mp.setScale(4500)
mp.setCrs(QgsCoordinateReferenceSystem("EPSG:25830"))
sb = [i for i in lay.items() if isinstance(i, QgsLayoutItemScaleBar)][0]
sb.setUnits(Qgis.DistanceUnit.Meters); sb.setUnitLabel('m'); sb.setNumberOfSegments(2); sb.setUnitsPerSegment(100); sb.setMapUnitsPerScaleBarUnit(1)
sb.setNumberOfSegmentsLeft(0); sb.setNumericFormat(QgsBasicNumericFormat()) ; fm = QgsBasicNumericFormat(); fm.setNumberDecimalPlaces(0); fm.setShowTrailingZeros(False); sb.setNumericFormat(fm); sb.update()
lab('Tiempo a pie').setText('Sombra en el suelo y fracción de cada calle al sol a las 17:00 en el entorno del refugio climático de la Fundación Biodiversidad (Sevilla, 15/07/2026)')
lab('Persona de 65').setText('Sombra proyectada con la posición del sol a las 17:00 sobre el modelo de superficies LiDAR de 0,5 m. Los edificios se levantan en perspectiva con su altura del LiDAR (mediana de 13 m); el suelo y las calles son los del cálculo.')
lab('Mediana: la ').setText('A las 17:00 este refugio es el más cercano para 88.269 personas de 65 años o más; 957 viven a 10 minutos o menos.')
fmt = lambda v: f"{v:.1f}".replace(".", ",")
h = "<div style='font-family:Times New Roman;font-size:7.4pt;color:#111827'><b style='font-size:8pt'>Calles de la zona según su fracción al sol a las 17:00</b><table cellspacing='0' cellpadding='1' width='100%' style='font-size:7.2pt'>"
h += "<tr><td width='60%'><i>Fracción del tramo al sol</i></td><td width='20%' align='right'><i>km de calle</i></td><td width='20%' align='right'><i>%</i></td></tr>"
for (a, b, c, l), k in zip(cls, km): h += f"<tr><td>{l}</td><td align='right'>{fmt(k)}</td><td align='right'>{fmt(100 * k / tot)}</td></tr>"
h += f"<tr><td><b>Total</b></td><td align='right'><b>{fmt(tot)}</b></td><td align='right'><b>100,0</b></td></tr></table></div>"
lab("<div style=").setText(h)
lab('propia con datos').setText('Elaboración propia con datos de: MITECO, Red de Refugios Climáticos (27/07/2026); CNIG, LiDAR PNOA 2024 y MDT 2 m; Gerencia de Urbanismo de Sevilla, cartografía 1:500 (2026); Catastro INSPIRE (2026); Callejero Digital de Andalucía Unificado (2026); IECA, malla estadística de 250 m (1/1/2024). ETRS89 / UTM 30N.\nLaura Pinzón. SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla, 2026-27.')
leg = [i for i in lay.items() if isinstance(i, QgsLayoutItemLegend)][0]
leg.setAutoUpdateModel(False); rg = leg.model().rootGroup(); rg.removeAllChildren()
for l in (ref, tr, sh, arb): rg.addLayer(l)
nsh = rg.findLayer(sh); leg.model().refreshLayerLegend(nsh); nn = leg.model().layerLegendNodes(nsh)
QgsMapLayerLegendUtils.setLegendNodeOrder(nsh, [i for i, n_ in enumerate(nn) if str(n_.data(0)) in ('Al sol', 'En sombra de edificio o arbolado')]); leg.model().refreshLayerLegend(nsh)
leg.setResizeToContents(True); leg.adjustBoxSize(); leg.refresh()
lab("<div style=").attemptMove(QgsLayoutPoint(206, 100)); lab('A las 17:00 este').attemptMove(QgsLayoutPoint(206, 140))
print("km", [round(k, 2) for k in km], round(tot, 2))
