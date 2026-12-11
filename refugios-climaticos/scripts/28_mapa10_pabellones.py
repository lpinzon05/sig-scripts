# Paso 28: Mapa 10, escenario con los 5 pabellones municipales (Plan de Contingencia por Altas Temperaturas, 2025) a las 17:00. Se ejecuta dentro de QGIS.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import csv
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.utils import iface
P = QgsProject.instance(); root = P.layerTreeRoot(); M = P.layoutManager(); B = RAIZ + r"/REFUGIOS_CLIMATICOS"
N = 'Mapa 10 - Escenario con pabellones municipales 17 h'
old = root.findGroup(N)
if old:
    for l in old.findLayers(): P.removeMapLayer(l.layerId())
    root.removeChildNode(old)
grp = root.insertGroup(0, N)
def add(l): P.addMapLayer(l, False); grp.addLayer(l); return l
def tfmt(size, bold=False, color='#1f2937'):
    f = QFont('Times New Roman'); f.setBold(bold); t = QgsTextFormat(); t.setFont(f); t.setSize(size); t.setColor(QColor(color)); return t
src_t = P.mapLayersByName('Tiempo a pie hasta el refugio abierto más cercano (min)')[0]
tl = QgsVectorLayer(B + "/OUTPUT/resultados/escenario_pabellones_17h.gpkg|layername=tiempo_17h_pabellones", "Tiempo a pie hasta el refugio abierto más cercano (min)", "ogr")
r = src_t.renderer().clone(); r.setClassAttribute('min_17'); tl.setRenderer(r)
REF = B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg"
ab = QgsVectorLayer(REF, "Refugio de la red estatal abierto a las 17:00", "ogr"); ab.setSubsetString('"h_ini" <= 17 AND 17 < "h_fin"')
ab.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.3', 'size': '4.4'})))
ce = QgsVectorLayer(REF, "Refugio de la red estatal cerrado a las 17:00", "ogr"); ce.setSubsetString('NOT ("h_ini" <= 17 AND 17 < "h_fin")')
ce.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#ffffff', 'outline_color': '#6b7280', 'outline_width': '0.35', 'size': '3.4'})))
pa = QgsVectorLayer(B + "/../INPUT/REFUGIOS/pabellones_plan_calor_2025.gpkg|layername=pabellones", "Pabellón municipal (de 12:00 a 21:00)", "ogr")
pa.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '3.6'})))
pl = QgsPalLayerSettings(); pl.fieldName = "regexp_replace(\"nombre\", '^Pabellón ([^(]+) \\\\(.*$', '\\\\1')"; pl.isExpression = True
t = tfmt(7, True); bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.8); bf.setColor(QColor('white')); t.setBuffer(bf)
pl.setFormat(t); pl.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint; pl.dist = 0.8
pa.setLabeling(QgsVectorLayerSimpleLabeling(pl)); pa.setLabelsEnabled(True)
dis = QgsVectorLayer(B + "/../INPUT/REFUGIOS/distritos.gpkg", "Distrito", "ogr")
dis.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#1f2937', 'outline_width': '0.4'})))
edi = P.mapLayersByName('Edificación (Catastro)')[0].clone(); edi.setName('Edificación (Catastro)')
for l in (pa, ab, ce, dis, tl, edi): add(l)
for g in root.children():
    if isinstance(g, QgsLayerTreeGroup) and g.name() != N: g.setItemVisibilityChecked(False)
if M.layoutByName(N): M.removeLayout(M.layoutByName(N))
lay = M.duplicateLayout(M.layoutByName('Mapa 2 - Tiempo al refugio más cercano'), N)
def lab(prefix): return [i for i in lay.items() if isinstance(i, QgsLayoutItemLabel) and (i.text().startswith(prefix) or prefix in i.text()[:40])][0]
mp = [i for i in lay.items() if isinstance(i, QgsLayoutItemMap)][0]; mp.setLayers([pa, ab, ce, dis, tl, edi]); mp.setKeepLayerSet(True)
lab('Tiempo a pie').setText('Tiempo a pie al refugio abierto más cercano con la red estatal y 5 pabellones municipales (Sevilla, 15/07/2026, 17:00)')
lab('Persona de 65').setText('Escenario: a los 2 refugios estatales abiertos a las 17:00 se suman los 5 pabellones del IMD que el Ayuntamiento abrió de 12:00 a 21:00 en su Plan de Contingencia de 2025. Persona de 65 años o más a 1,0 m/s; el tramo al sol cuenta un 16 % más.')
rows = list(csv.DictReader(open(B + "/OUTPUT/resultados/escenario_pabellones_distritos_17h.csv", encoding="utf-8")))
d = {}
for r_ in rows: d.setdefault(r_["distrito"], {})[r_["escenario"]] = r_
orden = sorted(d, key=lambda k: float(d[k]["con pabellones"]["mediana_min"]))
td = lambda v, b=False: f"<td width='15%' align='right'>{'<b>' if b else ''}{v}{'</b>' if b else ''}</td>"
h = "<div style='font-family:Times New Roman;font-size:7.4pt;color:#111827'><b style='font-size:8pt'>Población de 65 años o más por distrito, 17:00</b><table cellspacing='0' cellpadding='1' width='100%' style='font-size:7.2pt'>"
h += "<tr><td width='40%'></td><td colspan='2' width='30%' align='center'><i>Mediana (min)</i></td><td colspan='2' width='30%' align='center'><i>A ≤10 min (%)</i></td></tr>"
h += "<tr><td width='40%'><i>Distrito</i></td>" + td("<i>Estatal</i>") + td("<i>Con pab.</i>") + td("<i>Estatal</i>") + td("<i>Con pab.</i>") + "</tr>"
f1 = lambda v: f"{float(v):.0f}"; f2 = lambda v: f"{float(v):.1f}".replace(".", ",")
for k in orden:
    a, b = d[k]["red estatal"], d[k]["con pabellones"]
    h += f"<tr><td width='40%'>{k.replace('San Pablo-Santa Justa', 'San Pablo-Sta. Justa')}</td>" + td(f1(a["mediana_min"])) + td(f1(b["mediana_min"]), True) + td(f2(a["pct_10min"])) + td(f2(b["pct_10min"]), True) + "</tr>"
h += "<tr><td><b>Sevilla</b></td>" + td("51", True) + td("32", True) + td("1,1", True) + td("4,2", True) + "</tr></table></div>"
lab("<div style=").setText(h)
lab('Mediana: la ').setText('Personas de 65 años o más a 10 minutos o menos: 1.386 con la red estatal y 5.525 con los pabellones. En el quintil de pensión más baja la cobertura pasa del 0,6 % al 6,3 %. Greenpeace (2026) cuenta 4 centros deportivos municipales en 2026, sin nombrarlos.')
lab('propia con datos').setText('Elaboración propia con datos de: MITECO, Red de Refugios Climáticos (27/07/2026); Ayuntamiento de Sevilla, Plan de Contingencia por Altas Temperaturas (30/05/2025) e IMD, direcciones de los centros deportivos (2026); IECA, malla estadística de 250 m (1/1/2024) y Callejero Digital de Andalucía Unificado (2026); CNIG, MDS02 y LiDAR PNOA 2024; Catastro INSPIRE (2026); OpenStreetMap (2026). ETRS89 / UTM 30N.\nLaura Pinzón. SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla, 2026-27.')
leg = [i for i in lay.items() if isinstance(i, QgsLayoutItemLegend)][0]
leg.setAutoUpdateModel(False); rg = leg.model().rootGroup(); rg.removeAllChildren()
for l in (tl, pa, ab, ce, dis): rg.addLayer(l)
leg.setResizeToContents(True); leg.adjustBoxSize(); leg.refresh()
lab("<div style=").attemptMove(QgsLayoutPoint(206, 86)); lab('Personas de 65 años o más a 10').attemptMove(QgsLayoutPoint(206, 143))
print("ok", len(orden))
