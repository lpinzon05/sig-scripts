# Mapa 5: arbolado y obstáculos. Árboles cuya poda desbloquea la escala y tramos con obstáculos por debajo de 4,5 m (gálibo 3D con LiDAR).
# Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\16_mapa5.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
# tramos con obstáculos (gálibo CTE de 4,5 m sobre el carril de 3,5 m); los puentes se excluyen
g = QgsVectorLayer(R + "/galibo_tramos_3d.gpkg|layername=galibo", "g", "ogr")
GL = QgsVectorLayer("MultiLineString?crs=EPSG:25830&field=clase:string&field=long_m:double", "Mapa 5. Tramos con obstáculos bajo 4,5 m", "memory"); ff = []; LG = defaultdict(float); NT = defaultdict(int)
for f in g.getFeatures():
    if f["puente"] == 1: continue
    if f["m2_obst"] is None or f["m2_obst"] < 1: c = "libre"
    else: c = "arbolado" if (f["frac_veg"] or 0) >= 0.5 else "otros"
    q = QgsFeature(GL.fields()); q.setGeometry(f.geometry()); q.setAttributes([c, f["long_m"]]); ff.append(q); LG[c] += f["long_m"]; NT[c] += 1
GL.dataProvider().addFeatures(ff)
def linea(c, w): return QgsLineSymbol.createSimple({'line_color': c, 'line_width': str(w), 'capstyle': 'round'})
GL.setRenderer(QgsCategorizedSymbolRenderer("clase", [QgsRendererCategory("libre", linea("#d4d4d4", 0.25), "Sin obstáculos entre 3,2 y 4,5 m"),
    QgsRendererCategory("arbolado", linea("#5d9b4f", 0.7), "Obstáculo de arbolado (copas)"), QgsRendererCategory("otros", linea("#8a6bb0", 0.7), "Otros obstáculos (balcones, semáforos, cables)")])); GL = añade(GL)
# edificios donde el arbolado bloquea la escala
E = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "Edificios donde el arbolado bloquea la escala", "ogr"); E.setSubsetString("\"estado\" = 'obstruida por arbolado' AND \"pob\" > 0")
E.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '#2f6b2f', 'outline_color': '#1b3f1b', 'outline_width': '0.2'}))); E = añade(E)
# árboles ordenados por prioridad de poda
A = QgsVectorLayer(R + "/arboles_poda.gpkg|layername=arboles", "Árboles cuya poda desbloquea la escala", "ogr")
rng = [(0, 10, 2.2, "Menos de 10 personas"), (10, 30, 3.6, "10 a 30"), (30, 60, 5.2, "30 a 60"), (60, 1000, 7, "Más de 60")]
A.setRenderer(QgsGraduatedSymbolRenderer("pob_liberada", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '#e8a33d', 'outline_color': '#6b3d00', 'outline_width': '0.35', 'size': str(sz)}), lab) for lo, hi, sz, lab in rng]))
pal = QgsPalLayerSettings(); pal.fieldName = "CASE WHEN \"orden\" <= 10 THEN \"orden\" END"; pal.isExpression = True
t_ = tf(8.5, True, "#3a2200"); b_ = QgsTextBufferSettings(); b_.setEnabled(True); b_.setSize(0.8); b_.setColor(QColor("#ffffff")); t_.setBuffer(b_); pal.setFormat(t_)
pal.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint if hasattr(Qgis, "LabelPlacement") else QgsPalLayerSettings.OrderedPositionsAroundPoint; pal.dist = 0.8
A.setLabeling(QgsVectorLayerSimpleLabeling(pal)); A.setLabelsEnabled(True); A = añade(A)
pq = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "Parques de bomberos actuales", "ogr")
pq.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#222222', 'outline_style': 'no', 'size': '3'}))); pq = añade(pq)
# tabla de los diez primeros
arb = sorted(A.getFeatures(), key=lambda f: f["orden"]); tot = sum(f["pob_liberada"] for f in arb); top = sum(f["pob_liberada"] for f in arb[:10])
refs = lambda f: [x for x in str(f["edificios"] or "").replace(";", ",").split(",") if x.strip()]; ned = len({x.strip() for f in arb for x in refs(f)}); ninv = sum(1 for f in arb if f["tipo"].startswith("árbol"))
filas = [["Orden", "Distrito", "Origen del árbol", "Personas que recuperan la escala"]]
for f in arb[:10]:
    filas.append([str(f["orden"]), (distrito(f.geometry()) or "").replace("Distrito ", ""), "Inventario 1:500" if f["tipo"].startswith("árbol") else "Solo LiDAR", fmt(f["pob_liberada"])])
filas.append(["Total", "", f"{len(arb)} árboles", fmt(tot)])
lay = nueva_composicion("Mapa 5 Arbolado y obstáculos")
etiqueta(lay, f"Podar diez árboles devolvería la escala de bomberos a {fmt(top)} vecinos; las copas bajas estorban a la autoescala en {fmt(LG['arbolado'] / 1000)} km de calles (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Árboles cuyas copas cortan el recorrido de la escala hacia la última planta y tramos de calle con obstáculos entre 3,2 y 4,5 m sobre el carril de 3,5 m de la autoescala, medidos con la nube de puntos LiDAR", 10, 18, 400, 7, 12)
EXT = QgsRectangle(231900, 4137950, 236950, 4144060)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
mp.setLayers([pq, A, E, GL, ed, agua]); mp.setKeepLayerSet(True); mp.zoomToExtent(EXT); lay.addLayoutItem(mp)
# detalle en Triana alrededor del árbol 2
a2 = arb[1].geometry().asPoint()
m2 = QgsLayoutItemMap(lay); m2.attemptMove(QgsLayoutPoint(250, 36)); m2.attemptResize(QgsLayoutSize(78, 78))
m2.setLayers([A, E, GL, ed, agua]); m2.setKeepLayerSet(True); m2.zoomToExtent(QgsRectangle(a2.x() - 300, a2.y() - 300, a2.x() + 300, a2.y() + 300)); m2.setFrameEnabled(True); m2.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m2)
etiqueta(lay, "Detalle: entorno del árbol 2 (Triana)", 250, 30, 90, 6, 11, True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(A); n1.setCustomProperty("legend/title-label", "Árboles cuya poda desbloquea|la escala (personas que la|recuperan; número: orden)")
n2 = rt.addLayer(E); n2.setName("Edificio con la escala bloqueada|por arbolado")
n3 = rt.addLayer(GL); n3.setCustomProperty("legend/title-label", "Gálibo de la autoescala|(tramos de calle)")
n4 = rt.addLayer(pq); n4.setName("Parque de bomberos actual")
for n_ in (n1, n3): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
for n_ in (n2, n4): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setWrapString("|"); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5)
lg.attemptMove(QgsLayoutPoint(334, 36)); lay.addLayoutItem(lg); lg.adjustBoxSize()
etiqueta(lay, "Los diez árboles con más vecinos afectados", 250, 124, 160, 6, 9.5, True)
tabla(lay, filas, 250, 131, 160, 64, [18, 50, 42, 50])
km = lambda v: f"{v / 1000:.1f}".replace(".", ",")
etiqueta(lay, f"{len(arb)} copas bloquean la escala en {ned} edificios con {fmt(tot)} residentes; {ninv} de esos árboles están en el inventario de la cartografía 1:500 y el resto solo aparece en el LiDAR. "
         f"Gálibo: {fmt(NT['arbolado'] + NT['otros'])} de {fmt(sum(NT.values()))} tramos ({km(LG['arbolado'] + LG['otros'])} km) tienen al menos 1 m² de obstáculo entre 3,2 y 4,5 m; en {fmt(NT['arbolado'])} tramos ({km(LG['arbolado'])} km) son sobre todo copas de árboles.", 250, 200, 160, 24, 9.5, italic=True)
etiqueta(lay, "La poda se propone solo donde el árbol impide el rescate: el arbolado también es la principal sombra de la calle en verano. La altura sobre el carril se mide respecto al terreno; sobre los puentes da obstáculos falsos y por eso se excluyen.", 250, 228, 160, 16, 9.5, italic=True)
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), cartografía 1:500 de la Gerencia de Urbanismo de Sevilla (2026, ETRS89 UTM 30N), Catastro INSPIRE (Dirección General del Catastro, 2026, ETRS89 UTM 30N), Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N) y malla de población (IECA, 2024, ETRS89 UTM 30N). Proyección: ETRS89 UTM 30N.", 250, 264, 160, 24, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
print(dict(NT), {k: round(v) for k, v in LG.items()}, round(tot), round(top), ned, ninv)
print("mapa 5", exporta(lay, B + "/OUTPUT/mapas/mapa5_arbolado_galibo.png"))
