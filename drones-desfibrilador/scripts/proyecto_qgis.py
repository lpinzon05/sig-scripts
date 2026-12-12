# Construye drones_sevilla.qgz: capas de resultados, estilos, un grupo y un tema por mapa y composiciones de los mapas 1-7.
# Se ejecuta fuera de QGIS (python3.12 con PyQGIS) o dentro de la consola de QGIS con exec(open(r"...").read()).
import os, sys
RAIZ = sys.argv[1] if len(sys.argv) > 1 else r"C:\SIGs\DRONES"
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
from qgis.PyQt.QtCore import QSizeF, QPointF
APP = None
if not QgsApplication.instance():
    APP = QgsApplication([], False); APP.initQgis()
P = QgsProject.instance(); P.clear()
P.setCrs(QgsCoordinateReferenceSystem('EPSG:25830'))
P.writeEntryBool('Paths', '/Absolute', False)
P.setTitle('Desfibriladores que vuelan: red de drones con desfibrilador en Sevilla')
G = os.path.join(RAIZ, 'OUTPUT', 'resultados', 'resultados_drones.gpkg')
DE = os.path.join(RAIZ, 'OUTPUT', 'datos_entrada')
FUENTE = 'Times New Roman'
root = P.layerTreeRoot()

def capa(gpkg, layer, nombre):
    l = QgsVectorLayer(f'{gpkg}|layername={layer}', nombre, 'ogr')
    assert l.isValid(), (gpkg, layer)
    P.addMapLayer(l, False); return l

def relleno(l, color, borde=None, ancho=0.0, alfa=1.0):
    s = QgsFillSymbol.createSimple({'color': color, 'outline_color': borde or color, 'outline_width': str(ancho), 'outline_style': 'solid' if borde else 'no'})
    s.setOpacity(alfa); l.setRenderer(QgsSingleSymbolRenderer(s))

def graduado(l, campo, cortes, colores, etiquetas):
    rangos = []
    for (a, b), c, e in zip(zip(cortes[:-1], cortes[1:]), colores, etiquetas):
        s = QgsFillSymbol.createSimple({'color': c, 'outline_color': c, 'outline_width': '0.05'})
        rangos.append(QgsRendererRange(a, b, s, e))
    l.setRenderer(QgsGraduatedSymbolRenderer(campo, rangos))

def puntos(l, color, forma='triangle', tam=4.5, etiqueta=None, buffer_m=None):
    s = QgsMarkerSymbol.createSimple({'name': forma, 'color': color, 'outline_color': 'white', 'outline_width': '0.4', 'size': str(tam)})
    if buffer_m:
        gg = QgsGeometryGeneratorSymbolLayer.create({'geometryModifier': f'buffer($geometry,{buffer_m})', 'SymbolType': 'Fill'})
        gg.setSymbolType(QgsSymbol.Fill)
        gg.subSymbol().changeSymbolLayer(0, QgsSimpleFillSymbolLayer.create({'color': '0,0,0,0', 'outline_color': color, 'outline_width': '0.35', 'outline_style': 'dash'}))
        s.insertSymbolLayer(0, gg)
    l.setRenderer(QgsSingleSymbolRenderer(s))
    if etiqueta:
        pl = QgsPalLayerSettings(); pl.fieldName = etiqueta; pl.isExpression = True
        tf = QgsTextFormat(); tf.setFont(QFont(FUENTE)); tf.setSize(8); tf.setColor(QColor('#1d1d1d'))
        bf = QgsTextBufferSettings(); bf.setEnabled(True); bf.setSize(0.8); bf.setColor(QColor('white')); tf.setBuffer(bf)
        pl.setFormat(tf); pl.placement = QgsPalLayerSettings.OverPoint; pl.yOffset = -3
        l.setLabeling(QgsVectorLayerSimpleLabeling(pl)); l.setLabelsEnabled(True)

CT = [0, 2, 3, 4, 5, 6, 8, 10, 15, 31]
CC = ['#1a9850', '#66bd63', '#a6d96a', '#d9ef8b', '#fee08b', '#fdae61', '#f46d43', '#d73027', '#7f0000']
CE = ['< 2 min', '2-3 min', '3-4 min', '4-5 min', '5-6 min', '6-8 min', '8-10 min', '10-15 min', '> 15 min o sin acceso']

def base_carto(grupo):
    d = capa(os.path.join(DE, 'distritos.gpkg'), 'distritos', 'Distritos')
    relleno(d, '0,0,0,0', '#555555', 0.25)
    a = capa(os.path.join(DE, 'agua.gpkg'), 'agua', 'Río y agua'); relleno(a, '#bcd6e6')
    return [d, a]

grupos = {}
def grupo(nombre, capas):
    g = root.addGroup(nombre)
    for l in capas: g.addLayer(l)
    grupos[nombre] = capas
    return g

def edif(campo, nombre, cortes=CT, cols=CC, etq=CE):
    l = capa(G, 'edificios_tiempos', nombre); graduado(l, campo, cortes, cols, etq); return l

def hosp():
    l = capa(G, 'hospitales', 'Hospitales con urgencias'); puntos(l, '#c00000', 'cross_fill', 4.5, '"nombre"'); return l
def bases(etq=True, buf=True):
    l = capa(G, 'bases_drones', 'Bases de drones (4 parques y Los Gordales propuesto)')
    puntos(l, '#0077b6', 'triangle', 4.5, '"nombre"' if etq else None, 2500 if buf else None)
    # Los Gordales en otro color: es una propuesta
    r = QgsRuleBasedRenderer(QgsMarkerSymbol())
    rr = r.rootRule(); rr.removeChildAt(0) if rr.children() else None
    for expr, col, lab in [("\"tipo\"='existente'", '#0077b6', 'Parque de bomberos existente'), ("\"tipo\"='propuesta'", '#e07a00', 'Parque Oeste propuesto (Los Gordales)')]:
        s = QgsMarkerSymbol.createSimple({'name': 'triangle', 'color': col, 'outline_color': 'white', 'outline_width': '0.4', 'size': '4.5'})
        if buf:
            gg = QgsGeometryGeneratorSymbolLayer.create({'geometryModifier': 'buffer($geometry,2500)', 'SymbolType': 'Fill'}); gg.setSymbolType(QgsSymbol.Fill)
            gg.subSymbol().changeSymbolLayer(0, QgsSimpleFillSymbolLayer.create({'color': '0,0,0,0', 'outline_color': col, 'outline_width': '0.35', 'outline_style': 'dash'}))
            s.insertSymbolLayer(0, gg)
        rr.appendChild(QgsRuleBasedRenderer.Rule(s, 0, 0, expr, lab))
    l.setRenderer(r); return l

# ---------------- grupos ----------------
M = {}
M['Mapa 1'] = ('Mapa 1. Tiempo de llegada de la ambulancia (ex ante)', 'Minutos hasta el desfibrilador', [hosp(), edif('tA_normal', 'Ambulancia: minutos (día normal)')])
M['Mapa 2'] = ('Mapa 2. Tiempo de llegada del dron desde los 4 parques y Los Gordales (propuesto)', 'Minutos hasta el desfibrilador', [bases(), edif('tD_5bases', 'Dron: minutos (5 bases)')])
gl = capa(G, 'edificios_tiempos', 'Minutos que gana el dron')
graduado(gl, 'ganancia', [-30, 0, 2, 4, 6, 8, 10, 40], ['#bdbdbd', '#fde0c5', '#facba6', '#f59e72', '#e8604c', '#c8394a', '#7a1338'],
         ['Gana la ambulancia', '0-2 min', '2-4 min', '4-6 min', '6-8 min', '8-10 min', '> 10 min'])
M['Mapa 3'] = ('Mapa 3. Minutos que gana el dron frente a la ambulancia', 'Ventaja del dron', [hosp(), bases(False, False), gl])
bo = capa(G, 'bases_optimas', 'Bases óptimas'); puntos(bo, '#0077b6', 'triangle', 5, 'left("nombre",2)', 2500)
M['Mapa 4'] = ('Mapa 4. Red óptima de cuatro bases de drones (ex post)', 'Minutos hasta el desfibrilador', [bo, edif('tD_optimas', 'Dron: minutos (4 bases óptimas)')])
ai = capa(G, 'edificios_tiempos', 'Área de influencia de cada base óptima')
cats = []
for n, c in zip(['B1 Nervión', 'B2 Sevilla Este', 'B3 Distrito Sur', 'B4 Distrito Norte'], ['#C2457A', '#2a9d8f', '#e9c46a', '#3a6ea5']):
    s = QgsFillSymbol.createSimple({'color': c, 'outline_color': c, 'outline_width': '0.05'})
    s.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyFillColor, QgsProperty.fromExpression(f"if(\"tD_optimas\">4, set_color_part('{c}','alpha',90), '{c}')"))
    cats.append(QgsRendererCategory(n, s, n))
ai.setRenderer(QgsCategorizedSymbolRenderer('base_optima', cats))
bo2 = capa(G, 'bases_optimas', 'Bases óptimas '); puntos(bo2, '#1d1d1d', 'triangle', 5, '"nombre"')
M['Mapa 5'] = ('Mapa 5. Área de influencia de cada base óptima (tono claro: más de 4 minutos)', 'Área de influencia', [bo2, ai])
ze = capa(G, 'zonas_enaire_uas', 'Zonas geográficas UAS (ENAIRE)')
cz = []
for v, col, a in [('No permitido salvo coordinación', '#e63946', 0.35), ('Coordinación por encima de 45 m', '#f4a261', 0.2)]:
    s = QgsFillSymbol.createSimple({'color': col, 'outline_color': col, 'outline_width': '0.3'}); s.setOpacity(a); cz.append(QgsRendererCategory(v, s, v))
ze.setRenderer(QgsCategorizedSymbolRenderer('condicion', cz))
eg = capa(G, 'edificios_tiempos', 'Edificios residenciales'); relleno(eg, '#9aa3ad')
M['Mapa 6'] = ('Mapa 6. Zonas geográficas UAS de ENAIRE sobre la población y las bases', 'Espacio aéreo', [bases(True, False), ze, eg])
M['Mapa 7a'] = ('Mapa 7. Ambulancia con los puentes cortados', 'Minutos hasta el desfibrilador', [hosp(), edif('tA_puentes', 'Ambulancia: puentes cortados')])
M['Mapa 7b'] = ('Mapa 7. Ambulancia en la Madrugá', 'Minutos hasta el desfibrilador', [hosp(), edif('tA_madruga', 'Ambulancia: Madrugá')])
rv = capa(G, 'rutas_visor', 'Rutas del visor 3D')
crv = []
for v, col in [('ambulancia', '#ff4b3e'), ('dron', '#00b4d8')]:
    s = QgsLineSymbol.createSimple({'line_color': col, 'line_width': '0.6'}); crv.append(QgsRendererCategory(v, s, v.capitalize()))
rv.setRenderer(QgsCategorizedSymbolRenderer('vehiculo', crv))
pv = capa(G, 'paradas_visor', 'Paradas del visor 3D'); puntos(pv, '#ffffff', 'circle', 3.5, '"destino"')
pv.renderer().symbol().symbolLayer(0).setStrokeColor(QColor('black'))
cs = capa(G, 'centros_salud_favorable', 'Centros de salud (escenario favorable)'); puntos(cs, '#c00000', 'circle', 2.5, '"nombre"')
for k, (tit, ley, cl) in M.items():
    grupo(k, cl + base_carto(k))
grupo('Visor 3D y escenario favorable', [pv, rv, cs, hosp()] + base_carto('v'))
red = capa(os.path.join(DE, 'red_termica.gpkg'), 'red', 'Red viaria CDAU (rutas de la ambulancia)')
red.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'line_color': '#8c8c8c', 'line_width': '0.15'})))
pq = capa(os.path.join(DE, 'parques_bomberos.gpkg'), 'parques', 'Parques de bomberos (datos de entrada)')
grupo('Datos de entrada', [red, pq])

# ---------------- temas y visibilidad ----------------
nodos = {g.name(): g for g in root.children()}
temas = P.mapThemeCollection()
for k in list(M) + ['Visor 3D y escenario favorable']:
    for n, g in nodos.items():
        g.setItemVisibilityChecked(n == k)
        for c in g.findLayers(): c.setItemVisibilityChecked(True)
    temas.insert(k, QgsMapThemeCollection.createThemeFromCurrentState(root, QgsLayerTreeModel(root)))
for n, g in nodos.items(): g.setItemVisibilityChecked(n == 'Mapa 1'); g.setExpanded(n == 'Mapa 1')

# ---------------- composiciones ----------------
ext = None
for l in grupos['Mapa 1']:
    if l.name() == 'Distritos': ext = l.extent()
ext.grow(500)
def texto(lay, txt, x, y, w, h, tam, negrita=False, color='#1d1d1d'):
    t = QgsLayoutItemLabel(lay); t.setText(txt)
    f = QgsTextFormat(); fo = QFont(FUENTE); fo.setBold(negrita); f.setFont(fo); f.setSize(tam); f.setColor(QColor(color)); t.setTextFormat(f)
    t.attemptMove(QgsLayoutPoint(x, y)); t.attemptResize(QgsLayoutSize(w, h)); lay.addLayoutItem(t); return t
def mapa_item(lay, tema, x, y, w, h, e):
    m = QgsLayoutItemMap(lay); m.attemptMove(QgsLayoutPoint(x, y)); m.attemptResize(QgsLayoutSize(w, h))
    m.setFollowVisibilityPreset(False); m.setLayers([l for l in grupos[tema]]); m.setKeepLayerSet(True)
    m.setExtent(e); m.setFrameEnabled(True); m.setBackgroundColor(QColor('#f4f1ec')); lay.addLayoutItem(m); return m
def leyenda(lay, m, capas, titulo, x, y):
    lg = QgsLayoutItemLegend(lay); lay.addLayoutItem(lg); lg.setLinkedMap(m); lg.setAutoUpdateModel(False); lg.setTitle(titulo)
    mdl = lg.model().rootGroup(); mdl.removeAllChildren()
    for l in capas:
        if l.name() not in ('Río y agua',): mdl.addLayer(l)
    for st in (QgsLegendStyle.Title, QgsLegendStyle.Group, QgsLegendStyle.Subgroup, QgsLegendStyle.SymbolLabel):
        tf = QgsTextFormat(lg.rstyle(st).textFormat()); fo = QFont(FUENTE); fo.setBold(st == QgsLegendStyle.Title); tf.setFont(fo); tf.setSize(10 if st == QgsLegendStyle.Title else 8.5); lg.rstyle(st).setTextFormat(tf)
    lg.attemptMove(QgsLayoutPoint(x, y)); return lg
def adornos(lay, m, x, y):
    sb = QgsLayoutItemScaleBar(lay); sb.setLinkedMap(m); sb.setStyle('Single Box'); sb.setUnits(QgsUnitTypes.DistanceKilometers)
    sb.setUnitLabel('km'); sb.setUnitsPerSegment(1); sb.setNumberOfSegments(2); sb.setNumberOfSegmentsLeft(0)
    tf = sb.textFormat(); tf.setFont(QFont(FUENTE)); tf.setSize(8); sb.setTextFormat(tf); sb.attemptMove(QgsLayoutPoint(x, y)); lay.addLayoutItem(sb)
    na = QgsLayoutItemPicture(lay); na.setMode(QgsLayoutItemPicture.FormatSVG)
    na.setPicturePath(os.path.join(QgsApplication.svgPaths()[0] if QgsApplication.svgPaths() else '', 'arrows/NorthArrow_02.svg')); na.attemptResize(QgsLayoutSize(10, 12))
    na.attemptMove(QgsLayoutPoint(m.pos().x() + m.rect().width() - 16, m.pos().y() + 4)); lay.addLayoutItem(na)
FTE = 'Fuente: elaboración propia a partir de Catastro, LiDAR PNOA 2024, CDAU, INE 2025, OpenStreetMap y ENAIRE 2026. ETRS89 / UTM 30N. Autora: Laura Pinzón.'
mgr = P.layoutManager()
def nueva(nombre):
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(nombre)
    lay.pageCollection().page(0).setPageSize('A4', QgsLayoutItemPage.Landscape); mgr.addLayout(lay); return lay
for k in ['Mapa 1', 'Mapa 2', 'Mapa 3', 'Mapa 4', 'Mapa 5', 'Mapa 6']:
    tit, ley, cl = M[k]
    lay = nueva(k)
    texto(lay, tit, 10, 6, 277, 10, 15, True)
    m = mapa_item(lay, k, 10, 18, 200, 178, ext)
    leyenda(lay, m, cl + [grupos[k][-2]], ley, 215, 18)
    adornos(lay, m, 215, 175)
    texto(lay, FTE, 10, 198, 277, 8, 7.5, False, '#444444')
lay = nueva('Mapa 7')
texto(lay, 'Mapa 7. Tiempo de llegada de la ambulancia en los escenarios de puentes cortados y Madrugá', 10, 6, 277, 10, 15, True)
m1 = mapa_item(lay, 'Mapa 7a', 10, 24, 120, 150, ext); m2 = mapa_item(lay, 'Mapa 7b', 133, 24, 120, 150, ext)
texto(lay, 'Puentes cortados', 10, 17, 120, 7, 11, True); texto(lay, 'Madrugá (Casco Antiguo a 6 km/h)', 133, 17, 120, 7, 11, True)
leyenda(lay, m1, M['Mapa 7a'][2], 'Minutos', 256, 24); adornos(lay, m1, 10, 177)
texto(lay, FTE, 10, 198, 277, 8, 7.5, False, '#444444')

salida = os.path.join(RAIZ, 'drones_sevilla.qgz')
ok = P.write(salida); print('guardado', ok, salida)
if len(sys.argv) > 2:  # exportar composiciones a PNG para comprobar
    for lay in mgr.printLayouts():
        ex = QgsLayoutExporter(lay); s = QgsLayoutExporter.ImageExportSettings(); s.dpi = 110
        r = ex.exportToImage(os.path.join(sys.argv[2], lay.name().replace(' ', '_') + '.png'), s); print(lay.name(), r)
