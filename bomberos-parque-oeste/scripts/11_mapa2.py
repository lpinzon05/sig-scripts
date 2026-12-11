# Mapa 2: Parque de Bomberos Oeste. Tiempo de llegada por edificio con los puentes de Triana y Los Remedios cortados, sin y con el parque propuesto.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
V = 27.1 / 3.6; SAL = 60.0
def tmin(d): return 99.0 if d >= 1e8 else (d / V + SAL) / 60.0
src = QgsVectorLayer(R + "/edificios_escenarios.gpkg|layername=escenarios", "s", "ogr")
SC = ["base", "gordales", "charco", "esperanza", "tablada", "base_sinpuentes", "gordales_sinpuentes", "charco_sinpuentes"]
cap_t = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=pob:double&field=pob65:double&field=oeste:integer&field=t_sp:double&field=t_esp_sp:double&field=t_base:double&field=t_esp:double", "t", "memory")
fs = []; S = {s: defaultdict(float) for s in SC}
for f in src.getFeatures():
    p = f["pob"] if isinstance(f["pob"], float) else 0
    if p <= 0: continue
    t = {s: tmin(f["dA_" + s]) for s in SC}
    for s in SC:
        for zona in ("c", "o" if f["oeste"] == 1 else None):
            if zona is None: continue
            S[s][zona + "P"] += p; S[s][zona + "T"] += p * min(t[s], 30); S[s][zona + "6"] += p * (t[s] <= 6); S[s][zona + "10"] += p * (t[s] <= 10)
    q = QgsFeature(cap_t.fields()); q.setGeometry(f.geometry()); q.setAttributes([p, f["pob65"], f["oeste"], t["base_sinpuentes"], t["gordales_sinpuentes"], t["base"], t["gordales"]]); fs.append(q)
cap_t.dataProvider().addFeatures(fs)
RAMPA = [(0, 4, "Hasta 4 min", "#e9eef2"), (4, 6, "De 4 a 6 min", "#bccfdc"), (6, 8, "De 6 a 8 min", "#7fa3bd"), (8, 10, "De 8 a 10 min", "#e0a05a"), (10, 100, "Más de 10 min o sin acceso", "#b3261e")]
def capa_t(nombre, campo):
    l = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=t:double&field=pob:double", nombre, "memory"); ff = []
    for f in cap_t.getFeatures():
        q = QgsFeature(l.fields()); q.setGeometry(f.geometry()); q.setAttributes([f[campo], f["pob"]]); ff.append(q)
    l.dataProvider().addFeatures(ff)
    l.setRenderer(QgsGraduatedSymbolRenderer("t", [QgsRendererRange(lo, hi, relleno(c), lab) for lo, hi, lab, c in RAMPA])); return añade(l)
lc = capa_t("Tiempo de llegada con el Parque Oeste en Los Gordales", "t_esp_sp")
ls = capa_t("Tiempo de llegada sin Parque Oeste", "t_sp")
# parques, emplazamientos y puentes
pq = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "Parques de bomberos actuales", "ogr")
pq.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#2d2d2d', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '3.2'}))); pq = añade(pq)
SITES = [("Los Gordales (propuesto)", 233437.0, 4140369.8, 1), ("Charco de la Pava", 232971.4, 4141420.8, 0), ("Esperanza de Triana (óptimo sin suelo libre)", 233869.4, 4141332.8, 0), ("Puerto-Tablada", 233909.2, 4138883.9, 0)]
st = QgsVectorLayer("Point?crs=EPSG:25830&field=nombre:string&field=elegido:integer", "Emplazamientos estudiados para el Parque Oeste", "memory"); ff = []
for n_, x, y, e in SITES:
    q = QgsFeature(st.fields()); q.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y))); q.setAttributes([n_, e]); ff.append(q)
st.dataProvider().addFeatures(ff)
st.setRenderer(QgsCategorizedSymbolRenderer("elegido", [QgsRendererCategory(1, QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#b3261e', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '6'}), "Emplazamiento propuesto"),
    QgsRendererCategory(0, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '#ffffff', 'outline_color': '#2d2d2d', 'outline_width': '0.5', 'size': '2.6'}), "Otros emplazamientos estudiados")]))
pl = QgsPalLayerSettings(); pl.fieldName = "nombre"; t_ = tf(8.5, italic=True); b_ = QgsTextBufferSettings(); b_.setEnabled(True); b_.setSize(0.8); b_.setColor(QColor("#ffffff")); t_.setBuffer(b_); pl.setFormat(t_)
pl.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint if hasattr(Qgis, "LabelPlacement") else QgsPalLayerSettings.OrderedPositionsAroundPoint; pl.dist = 1.6; st.setLabeling(QgsVectorLayerSimpleLabeling(pl)); st.setLabelsEnabled(True); st = añade(st)
oeste = None
for f in QgsVectorLayer(P3 + "/distritos.gpkg", "d", "ogr").getFeatures():
    if f["name"] in ("Triana", "Los Remedios"): oeste = f.geometry() if oeste is None else oeste.combine(f.geometry())
borde = QgsGeometry(oeste.constGet().boundary()) if oeste.constGet() else None
AG = next(QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/agua.gpkg", "a", "ogr").getFeatures()).geometry()
pu = QgsVectorLayer("MultiLineString?crs=EPSG:25830", "Puentes cortados en el escenario", "memory"); ff = []
for f in QgsVectorLayer(P3 + "/red_termica.gpkg|layername=red", "r", "ogr").getFeatures():
    if f.geometry().intersects(borde) and f.geometry().intersects(AG):
        q = QgsFeature(); q.setGeometry(f.geometry()); ff.append(q)
pu.dataProvider().addFeatures(ff)
pu.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({'color': '#111111', 'width': '1.1'}))); pu = añade(pu)
# núcleos de población del oeste: residentes por sección censal (símbolos graduados)
sec = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/secciones_2025_sevilla.gpkg", "s", "ogr"); SG = {f.id(): f.geometry() for f in sec.getFeatures()}; si = QgsSpatialIndex(sec.getFeatures()); PS = defaultdict(float)
for f in cap_t.getFeatures():
    if f["oeste"] != 1: continue
    c = f.geometry().pointOnSurface(); h = next((i for i in si.intersects(c.boundingBox()) if SG[i].contains(c)), None)
    if h is not None: PS[h] += f["pob"]
nu = QgsVectorLayer("Point?crs=EPSG:25830&field=pob:double", "Residentes por sección censal (oeste)", "memory"); ff = []
for i, v in PS.items():
    if v < 100: continue
    q = QgsFeature(nu.fields()); q.setGeometry(SG[i].pointOnSurface()); q.setAttributes([round(v)]); ff.append(q)
nu.dataProvider().addFeatures(ff)
nu.setRenderer(QgsGraduatedSymbolRenderer("pob", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,70', 'outline_color': '#3a3a3a', 'outline_width': '0.3', 'size': str(sz)}), lab)
    for lo, hi, sz, lab in [(0, 1000, 2.5, "Menos de 1.000"), (1000, 1500, 4, "1.000 a 1.500"), (1500, 2000, 5.5, "1.500 a 2.000"), (2000, 100000, 7, "Más de 2.000")]])); nu = añade(nu)
# composición
lay = nueva_composicion("Mapa 2 Parque Oeste")
o = S["gordales_sinpuentes"]; b = S["base_sinpuentes"]
etiqueta(lay, "Un parque de bomberos en el solar de Los Gordales mantiene la llegada en menos de 6 minutos al oeste de Sevilla aunque se corten los puentes", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Tiempo de llegada a cada edificio residencial con los puentes cortados. Sin parque, ninguno de los {fmt(b['oP'])} habitantes de Triana y Los Remedios queda a 10 minutos o menos; con el parque, {fmt(o['o6'])} quedan a 6 o menos", 10, 18, 400, 7, 12)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(250, 258))
mp.setLayers([st, pq, nu, pu, lc, ed, agua]); mp.setKeepLayerSet(True); mp.zoomToExtent(QgsRectangle(231900, 4137400, 237600, 4143900)); lay.addLayoutItem(mp); mp.setId("mapa")
etiqueta(lay, "Con el Parque Oeste en el solar de Los Gordales (calle Alfredo Kraus)", 14, 31, 160, 6, 11, True)
m2 = QgsLayoutItemMap(lay); m2.attemptMove(QgsLayoutPoint(268, 36)); m2.attemptResize(QgsLayoutSize(142, 72))
m2.setLayers([pq, pu, ls, ed, agua]); m2.setKeepLayerSet(True); m2.zoomToExtent(QgsRectangle(231900, 4138800, 236300, 4142800)); m2.setFrameEnabled(True); m2.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m2)
etiqueta(lay, "Sin Parque Oeste", 268, 30, 72, 6, 11, True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(lc); n1.setCustomProperty("legend/title-label", "Tiempo de llegada de la primera salida|(velocidad media 27,1 km/h y 1 min de salida)")
n2 = rt.addLayer(st); n3 = rt.addLayer(pq); n4 = rt.addLayer(pu); n5 = rt.addLayer(nu); n5.setCustomProperty("legend/title-label", "Residentes por sección|censal (Triana y Los Remedios)")
QgsLegendRenderer.setNodeLegendStyle(n1, QgsLegendStyle.Subgroup); QgsLegendRenderer.setNodeLegendStyle(n5, QgsLegendStyle.Subgroup); n2.setCustomProperty("legend/column-break", "1")
for n_ in (n2, n3, n4): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5); lg.setWrapString("|")
lg.setColumnCount(2); lg.setSplitLayer(False)
lg.attemptMove(QgsLayoutPoint(268, 112)); lay.addLayoutItem(lg); lg.adjustBoxSize()
NOM = {"base": "Red actual, cuatro parques", "gordales": "Parque en Los Gordales", "charco": "Parque en Charco de la Pava", "esperanza": "Esperanza de Triana (sin suelo libre)", "tablada": "Parque en Puerto-Tablada",
       "base_sinpuentes": "Puentes cortados, sin parque", "gordales_sinpuentes": "Puentes cortados, parque en Los Gordales", "charco_sinpuentes": "Puentes cortados, Charco de la Pava"}
filas = [["Escenario", "Medio ciudad", "Medio oeste", "Oeste, 6 min", "Oeste, 10 min"]]
for s in SC:
    x = S[s]; mo = "sin acceso" if x['o10'] == 0 else f"{x['oT'] / x['oP']:.1f} min".replace(".", ","); filas.append([NOM[s], f"{x['cT'] / x['cP']:.1f} min".replace(".", ","), mo, fmt(x["o6"]), fmt(x["o10"])])
etiqueta(lay, f"Población alcanzada en cada escenario (oeste: Triana y Los Remedios, {fmt(b['oP'])} habitantes; ciudad: {fmt(b['cP'])})", 268, 183, 142, 10, 9.5, True)
tabla(lay, filas, 268, 194, 142, 58, [50, 22, 22, 24, 24])
etiqueta(lay, "Oeste, 6 min y 10 min: habitantes de Triana y Los Remedios a ese tiempo o menos. Sin acceso cuenta como 30 min. Velocidad calibrada para que la red actual dé 6 min de media (CSIF, 2026). Los Gordales y Charco de la Pava son solares sin edificar del Catastro; Esperanza de Triana es el óptimo del modelo, pero allí no hay suelo libre.", 268, 254, 142, 17, 8.5, italic=True)
etiqueta(lay, "Elaboración propia con datos de Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N), Catastro INSPIRE de edificios y parcelas (Dirección General del Catastro, 2026, ETRS89 UTM 30N), malla de población (IECA, 2024, ETRS89 UTM 30N) y OpenStreetMap (2026, WGS84). Proyección: ETRS89 UTM 30N.", 268, 272, 142, 18, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 250, 31)
P.write()
print({s: {k: round(v) for k, v in S[s].items()} for s in SC})
print("mapa 2", exporta(lay, B + "/OUTPUT/mapas/mapa2_parque_oeste.png"))
