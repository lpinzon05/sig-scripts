# Mapa 8: áreas de influencia de cada parque por la red viaria y centro medio ponderado de la población (ex-post frente a ex-ante).
# Datos: resultados\areas_influencia.gpkg y resultados\areas_resumen.json (calculados con scripts\20_areas_influencia.py).
# Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\20_mapa8.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
import json
J = json.load(open(R + "/areas_resumen.json", encoding="utf-8"))
GORD = "Parque Oeste (Los Gordales)"
COL = {"Parque Central (San Bernardo)": "#e08214", "Parque Pino Montano": "#1b9e77", "Parque Polígono Sur": "#7570b3",
       "Parque Carretera Amarilla": "#3f8fc4", GORD: "#b3261e", "sin acceso": "#bdbdbd"}
CORTO = {"Parque Central (San Bernardo)": "Central (San Bernardo)", "Parque Pino Montano": "Pino Montano", "Parque Polígono Sur": "Polígono Sur",
         "Parque Carretera Amarilla": "Carretera Amarilla", GORD: "Oeste (Los Gordales)", "sin acceso": "Sin acceso por la red"}
def red(campo, nombre):
    l = QgsVectorLayer(R + "/areas_influencia.gpkg|layername=red_por_parque", nombre, "ogr")
    cats = [QgsRendererCategory(k, QgsLineSymbol.createSimple({'color': c, 'width': '0.35'}), CORTO[k]) for k, c in COL.items() if k != GORD or campo == "p_gordales"]
    l.setRenderer(QgsCategorizedSymbolRenderer(campo, cats)); return añade(l)
rh = red("p_base", "Área de influencia de cada parque hoy")
rg = red("p_gordales", "Área de influencia con el Parque Oeste en Los Gordales")
pq0 = {f["nombre"]: f.geometry().asPoint() for f in QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "p", "ogr").getFeatures()}
pq0[GORD] = QgsPointXY(233437.0, 4140369.8)
RANG = [(0, 100000, 5, "Menos de 100.000"), (100000, 150000, 7.5, "100.000 a 150.000"), (150000, 200000, 10, "150.000 a 200.000"), (200000, 400000, 12.5, "Más de 200.000")]
def pob_parque(sc, nombre):
    l = QgsVectorLayer("Point?crs=EPSG:25830&field=parque:string&field=pob:double", nombre, "memory"); fs = []
    for r in J[sc]["parques"]:
        if r["parque"] not in pq0: continue
        f = QgsFeature(l.fields()); f.setGeometry(QgsGeometry.fromPointXY(pq0[r["parque"]])); f.setAttributes([r["parque"], r["pob"]]); fs.append(f)
    l.dataProvider().addFeatures(fs)
    l.setRenderer(QgsGraduatedSymbolRenderer("pob", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,110', 'outline_color': '#222222', 'outline_width': '0.45', 'size': str(sz)}), lab) for lo, hi, sz, lab in RANG]))
    return añade(l)
ph = pob_parque("base", "Población servida por cada parque hoy")
pg = pob_parque("gordales", "Población servida con el Parque Oeste")
pk = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "Parques de bomberos (mapa 8)", "ogr")
pk.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#222222', 'outline_style': 'no', 'size': '2.6'}))); pk = añade(pk)
go = QgsVectorLayer("Point?crs=EPSG:25830", "Parque Oeste propuesto (mapa 8)", "memory"); q = QgsFeature(); q.setGeometry(QgsGeometry.fromPointXY(pq0[GORD])); go.dataProvider().addFeatures([q])
go.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#b3261e', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '6'}))); go = añade(go)
cm = QgsVectorLayer(R + "/areas_influencia.gpkg|layername=centros_medios", "Centro medio ponderado de la población", "ogr")
MK = {"Ciudad, toda la población": ('cross2', '#000000', 6, "Toda la ciudad"), "Ciudad, 65 años o más": ('cross2', '#7a0177', 6, "Toda la ciudad, 65 años o más"),
      "Oeste (Triana y Los Remedios)": ('triangle', '#000000', 4.5, "Triana y Los Remedios")}
cm.setRenderer(QgsCategorizedSymbolRenderer("nombre", [QgsRendererCategory(k, QgsMarkerSymbol.createSimple({'name': m, 'color': c, 'outline_color': c if m == 'cross2' else '#ffffff', 'outline_width': '0.7' if m == 'cross2' else '0.3', 'size': str(s)}), lab) for k, (m, c, s, lab) in MK.items()])); cm = añade(cm)
ext = rh.extent(); ext.grow(300)
d1 = lambda v: f"{v:.1f}".replace(".", ",")
lay = nueva_composicion("Mapa 8 Areas de influencia")
etiqueta(lay, "El Parque Oeste en Los Gordales asumiría 71.521 vecinos del Parque Central; Carretera Amarilla sigue siendo el parque más lento", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Área de influencia de cada parque por la red viaria: cada tramo se asigna al parque que llega antes. Tiempo medio de llegada en la ciudad: {d1(J['base']['media_ciudad'])} min hoy y {d1(J['gordales']['media_ciudad'])} min con el Parque Oeste", 10, 18, 400, 7, 12)
def mapa(x, capas, titulo):
    m = QgsLayoutItemMap(lay); m.attemptMove(QgsLayoutPoint(x, 34)); m.attemptResize(QgsLayoutSize(198, 186))
    m.setLayers(capas); m.setKeepLayerSet(True); m.zoomToExtent(ext); m.setFrameEnabled(True); m.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m)
    etiqueta(lay, titulo, x, 27.5, 198, 6, 12, True); return m
m1 = mapa(10, [cm, pk, ph, rh, agua], "Situación ex ante: los cuatro parques actuales")
m2 = mapa(212, [cm, go, pk, pg, rg, agua], "Situación ex post: con el Parque Oeste en Los Gordales")
escala_norte(lay, m1, 14, 212, 200, 200, seg=2.0)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(m2); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(rg); n1.setCustomProperty("legend/title-label", "Parque que llega antes")
n2 = rt.addLayer(pg); n2.setCustomProperty("legend/title-label", "Población servida por cada parque")
n3 = rt.addLayer(cm); n3.setCustomProperty("legend/title-label", "Centro medio ponderado de la población")
n4 = rt.addLayer(pk); n4.setName("Parque de bomberos actual"); n5 = rt.addLayer(go); n5.setName("Parque Oeste propuesto (Los Gordales)")
for n_ in (n1, n2, n3): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
for n_ in (n4, n5): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(9.5, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(8.5)); lg.setSymbolWidth(6); lg.setSymbolHeight(2.6); lg.setColumnCount(3); lg.setSplitLayer(True); lg.setEqualColumnWidth(False)
lg.attemptMove(QgsLayoutPoint(10, 225)); lay.addLayoutItem(lg); lg.adjustBoxSize()
d1 = lambda v: f"{v:.1f}".replace(".", ",")
B_ = {r["parque"]: r for r in J["base"]["parques"]}; G_ = {r["parque"]: r for r in J["gordales"]["parques"]}
filas = [["Parque", "Población hoy", "Min. hoy", "≤ 6 min hoy", "Con P. Oeste", "Min.", "≤ 6 min"]]
for k in ["Parque Central (San Bernardo)", "Parque Carretera Amarilla", "Parque Pino Montano", "Parque Polígono Sur", GORD]:
    b = B_.get(k); g = G_.get(k)
    filas.append([CORTO[k], fmt(b["pob"]) if b else "–", d1(b["t_medio"]) if b else "–", (d1(b["pct6"]) + " %") if b else "–", fmt(g["pob"]), d1(g["t_medio"]), d1(g["pct6"]) + " %"])
etiqueta(lay, "Población y tiempo medio de llegada en el área de influencia de cada parque", 212, 225, 198, 6, 9.5, True)
tabla(lay, filas, 212, 231, 198, 34, [52, 25, 18, 24, 27, 18, 20], size=8.5)
C = J["centros"]
etiqueta(lay, f"El centro medio ponderado de la población de la ciudad está a {d1(C['Ciudad, toda la población']['dist_m']/1000)} km del Parque Central; el de Triana y Los Remedios, a {d1(C['Oeste (Triana y Los Remedios)']['dist_m']/1000)} km del Parque Central y a {d1(C['Oeste (Triana y Los Remedios)']['dist_gordales_m']/1000)} km de Los Gordales. Velocidad 27,1 km/h y 1 min de salida.", 212, 270, 198, 10, 8.5, italic=True).attemptMove(QgsLayoutPoint(212, 267))
etiqueta(lay, "Elaboración propia con datos del Callejero Digital de Andalucía Unificado (IECA, 2026), malla de población (IECA, 2024), Catastro INSPIRE (2026) y OpenStreetMap (2026). Proyección: ETRS89 UTM 30N.", 212, 281, 198, 9, 7.5, color="#444444")
print("mapa 8", exporta(lay, B + "/OUTPUT/mapas/mapa8_areas_influencia.png"))
