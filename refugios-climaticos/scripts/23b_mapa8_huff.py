# Paso 23b: capas y composición del Mapa 8 (modelo de Huff a las 13:00). Se ejecuta dentro de QGIS.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import csv
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
P = QgsProject.instance(); root = P.layerTreeRoot(); M = P.layoutManager(); B = RAIZ + r"/REFUGIOS_CLIMATICOS"
N = 'Mapa 8 - Modelo de Huff a las 13 h'
old = root.findGroup(N)
if old:
    for l in old.findLayers(): P.removeMapLayer(l.layerId())
    root.removeChildNode(old)
grp = root.insertGroup(0, N)
def add(l): P.addMapLayer(l, False); grp.addLayer(l); return l
def tfmt(size, bold=False, color='#1f2937'):
    f = QFont('Times New Roman'); f.setBold(bold); t = QgsTextFormat(); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
NOM = {1: 'TGSS, Dirección Provincial', 2: 'UGT Andalucía', 3: 'Subdelegación del Gobierno', 4: 'Confederación Hidrográfica', 5: 'Fundación Biodiversidad', 6: 'Archivo de Indias (Lonja)', 7: 'Archivo de Indias (Cilla)'}
PAL = {1: '#b08a52', 2: '#6f9a5a', 3: '#4f86a6', 4: '#8a6fa6', 5: '#c0674f', 6: '#a69a3f', 7: '#4f9a8f'}
ref = QgsVectorLayer(B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg", "Refugio climático (abiertos los 7 a las 13:00)", "ogr")
ref.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.3', 'size': '4.2'})))
pl = QgsPalLayerSettings(); pl.fieldName = 'id'; t = tfmt(7.5, True); bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.8); bf.setColor(QColor('white')); t.setBuffer(bf)
pl.setFormat(t); pl.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; pl.dist = 0.5
ref.setLabeling(QgsVectorLayerSimpleLabeling(pl)); ref.setLabelsEnabled(True)
hf = QgsVectorLayer(B + "/OUTPUT/resultados/huff_13h.gpkg|layername=huff", "Refugio más probable para la población de 65+ de cada celda", "ogr")
cats = []
for k, c in PAL.items():
    s = QgsFillSymbol.createSimple({'color': c, 'outline_style': 'no'})
    s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.Property.FillColor, QgsProperty.fromExpression(
        f"set_color_part('{c}', 'alpha', scale_linear(\"p_max\", 0.2, 0.9, 50, 255))"))
    cats.append(QgsRendererCategory(k, s, f"{k}. {NOM[k]}"))
hf.setRenderer(QgsCategorizedSymbolRenderer('ref_max', cats))
dis = QgsVectorLayer(B + "/../INPUT/REFUGIOS/distritos.gpkg", "Distrito", "ogr")
dis.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#6b7280', 'outline_width': '0.3'})))
dsrc = [l for l in P.mapLayersByName('Distrito') if l.labelsEnabled()]
if dsrc: dis.setLabeling(dsrc[0].labeling().clone()); dis.setLabelsEnabled(True)
for l in (ref, dis, hf): add(l)
for g in root.children():
    if isinstance(g, QgsLayerTreeGroup) and g.name() != N: g.setItemVisibilityChecked(False)
# cifras
dem = {int(r["id"]): r for r in csv.DictReader(open(B + "/OUTPUT/resultados/huff_13h_demanda.csv", encoding="utf-8"))}
tot = 0; lo = 0
for f in hf.getFeatures():
    tot += f["pob65"]
    if f["p_max"] < 0.4: lo += f["pob65"]
pct_lo = 100 * lo / tot
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
lay = M.duplicateLayout(M.layoutByName('Mapa 2 - Tiempo al refugio más cercano'), N)
def lab(prefix): return [i for i in lay.items() if isinstance(i, QgsLayoutItemLabel) and (i.text().startswith(prefix) or prefix in i.text()[:40])][0]
mp = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)][0]; mp.setLayers([ref, dis, hf]); mp.setKeepLayerSet(True)
lab('Tiempo a pie').setText('Probabilidad de elección de cada refugio climático por la población de 65 años o más según el modelo de Huff (Sevilla, 15/07/2026, 13:00)')
lab('Persona de 65').setText('P = t⁻² / Σ t⁻², con t el tiempo a pie por la red con penalización por sol (1,0 m/s; β = 1,16) y el mismo atractivo para los 7 refugios. El color indica el refugio más probable; la intensidad, su probabilidad.')
fmt = lambda v: f"{int(round(float(v))):,}".replace(",", ".")
h = "<div style='font-family:Times New Roman;font-size:7.4pt;color:#111827'><b style='font-size:8pt'>Población de 65 años o más que corresponde a cada refugio</b><table cellspacing='0' cellpadding='1' width='100%' style='font-size:7.2pt'>"
h += "<tr><td width='52%'><i>Refugio</i></td><td width='24%' align='right'><i>El más cercano</i></td><td width='24%' align='right'><i>Huff (esperada)</i></td></tr>"
for k in range(1, 8):
    h += f"<tr><td>{k}. {NOM[k]}</td><td align='right'>{fmt(dem[k]['demanda_mas_cercano'])}</td><td align='right'>{fmt(dem[k]['demanda_huff'])}</td></tr>"
sn = sum(float(dem[k]['demanda_mas_cercano']) for k in dem); sh = sum(float(dem[k]['demanda_huff']) for k in dem)
h += f"<tr><td><b>Sevilla</b></td><td align='right'><b>{fmt(sn)}</b></td><td align='right'><b>{fmt(sh)}</b></td></tr></table></div>"
lab("<div style=").setText(h)
lab('Mediana: la ').setText(f"El {pct_lo:.0f} % de la población de 65 años o más vive en celdas donde ningún refugio supera el 40 % de probabilidad: lejos del centro, los siete quedan a tiempos parecidos.".replace(".", ",", 1) if False else f"El {round(pct_lo)} % de la población de 65 años o más vive en celdas donde ningún refugio supera el 40 % de probabilidad: lejos del centro, los siete quedan a tiempos parecidos.")
lab('propia con datos').setText('Elaboración propia con datos de: MITECO, Red de Refugios Climáticos (27/07/2026); IECA, malla estadística de 250 m (1/1/2024) y Callejero Digital de Andalucía Unificado (2026); CNIG, MDS02 2015-2021 (CC-BY 4.0 scne.es) y LiDAR PNOA 2024; Gerencia de Urbanismo de Sevilla, cartografía 1:500 (2026); Catastro INSPIRE (2026); OpenStreetMap (2026). Modelo: Huff (1964). ETRS89 / UTM 30N.\nLaura Pinzón. SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla, 2026-27.')
leg = [i for i in lay.items() if isinstance(i, QgsLayoutItemLegend)][0]
leg.setAutoUpdateModel(False); rg = leg.model().rootGroup(); rg.removeAllChildren()
for l in (ref, hf, dis): rg.addLayer(l)
leg.setResizeToContents(True); leg.adjustBoxSize(); leg.refresh()
lab("<div style=").attemptMove(QgsLayoutPoint(206, 96)); lab('El ').attemptMove(QgsLayoutPoint(206, 140)) if False else None
print("pct p_max<0,4:", round(pct_lo, 1))
