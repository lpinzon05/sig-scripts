# Mapa 6: qué vehículo necesita el Parque Oeste. Alcance con la autoescala actual (30 m útiles) frente a una de 42 m (40 m útiles).
# Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\17_mapa6.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
import math
E30 = {f["refcat"]: f for f in QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e30", "ogr").getFeatures()}
E40 = {f["refcat"]: f["estado"] for f in QgsVectorLayer(R + "/escala_3d_v2_g3d_L40_p0.gpkg|layername=edificios", "e40", "ogr").getFeatures()}
CL = [("rescatable", "La escala de 32 m ya llega a la última planta", "#cfd6dc"),
      ("recuperado", "Recuperado con una escala de 42 m", "#2b7bba"),
      ("sigue fuera", "Sigue por encima del alcance con 42 m", "#b3261e"),
      ("otra causa", "Sin acceso por otra causa (espacio o bloqueo)", "#d9a066")]
def clase(e30, e40):
    if e30 == "accesible": return "rescatable"
    if e30 == "fuera del alcance de la escala": return "recuperado" if e40 == "accesible" else ("sigue fuera" if e40 == "fuera del alcance de la escala" else "otra causa")
    return "otra causa"
l = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=clase:string&field=plantas:integer&field=pob:double&field=pob65:double&field=distrito:string", "Mapa 6. Alcance con escala de 42 m", "memory")
ff = []; D = defaultdict(lambda: defaultdict(float)); cen = defaultdict(lambda: [0, 0, 0])
for k, f in E30.items():
    if not f["pob"] or f["pob"] <= 0: continue
    c = clase(f["estado"], E40.get(k)); g = f.geometry(); p = g.pointOnSurface(); nm = (distrito(p) or "Otros").replace("Distrito ", "")
    q = QgsFeature(l.fields()); q.setGeometry(g); q.setAttributes([c, f["plantas"], f["pob"], f["pob65"], nm]); ff.append(q)
    for kk in (nm, "Total"):
        D[kk][c] += f["pob"]; D[kk][c + "65"] += f["pob65"]
        if f["estado"] == "fuera del alcance de la escala": D[kk]["f30"] += f["pob"]
    if c == "recuperado":
        pt = p.asPoint(); cc = cen[nm]; cc[0] += pt.x() * f["pob"]; cc[1] += pt.y() * f["pob"]; cc[2] += f["pob"]
l.dataProvider().addFeatures(ff)
l.setRenderer(QgsCategorizedSymbolRenderer("clase", [QgsRendererCategory(k, relleno(c), lab) for k, lab, c in CL])); l = añade(l)
# círculos graduados: personas recuperadas por distrito
pt = QgsVectorLayer("Point?crs=EPSG:25830&field=distrito:string&field=recuperados:double", "Personas recuperadas con la escala de 42 m, por distrito", "memory"); fs = []
for nm, cc in cen.items():
    if cc[2] < 1: continue
    f = QgsFeature(pt.fields()); f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(cc[0] / cc[2], cc[1] / cc[2]))); f.setAttributes([nm, round(cc[2])]); fs.append(f)
pt.dataProvider().addFeatures(fs)
pt.setRenderer(QgsGraduatedSymbolRenderer("recuperados", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,90', 'outline_color': '#1d4f7a', 'outline_width': '0.4', 'size': str(sz)}), lab)
    for lo, hi, sz, lab in [(0, 500, 3, "Menos de 500"), (500, 1500, 5.5, "500 a 1.500"), (1500, 3000, 8, "1.500 a 3.000"), (3000, 20000, 10.5, "Más de 3.000")]])); pt = añade(pt)
pq = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "Parques de bomberos actuales", "ogr")
pq.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#222222', 'outline_style': 'no', 'size': '3'}))); pq = añade(pq)
esp = QgsVectorLayer("Point?crs=EPSG:25830", "Parque Oeste propuesto (Los Gordales)", "memory"); q = QgsFeature(); q.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(233437.0, 4140369.8))); esp.dataProvider().addFeatures([q])
esp.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#b3261e', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '6'}))); esp = añade(esp)
# sensibilidad a la longitud de la escala y al pasillo libre
SENS = []
for etq, fn in [("28 m útiles (escala de 30 m)", "escala_3d_v2_g3d_L28_p0"), ("30 m útiles (Magirus M32L-AS, caso base)", None), ("40 m útiles (escala de 42 m)", "escala_3d_v2_g3d_L40_p0"),
                ("30 m, pasillo libre de 0,5 m", "escala_3d_v2_g3d_R05_p0"), ("30 m, pasillo libre de 1,0 m", "escala_3d_v2_g3d_R10_p0")]:
    src = QgsVectorLayer(R + "/" + (fn or "escala_3d_edificios") + ".gpkg|layername=edificios", "s", "ogr"); t = defaultdict(float)
    for f in src.getFeatures():
        if not f["pob"] or f["pob"] <= 0: continue
        t[f["estado"]] += f["pob"]
    SENS.append([etq, fmt(t["fuera del alcance de la escala"]), fmt(t["obstruida por arbolado"] + t["obstruida por otros elementos"]), fmt(t["sin espacio de maniobra"]), fmt(sum(v for k, v in t.items() if k != "accesible"))])
d1 = lambda v: f"{v:.1f}".replace(".", ",")
h30 = 3.3 + 30 * math.sin(math.radians(75)); h40 = 3.3 + 40 * math.sin(math.radians(75))
T = D["Total"]; fuera30 = T["f30"]
lay = nueva_composicion("Mapa 6 Escala de 42 m")
etiqueta(lay, "Con una autoescala de 42 m en el Parque Oeste, la escala llegaría a la última planta de casi todas las torres de Triana y Los Remedios (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Residentes en edificios cuya última planta queda por encima del alcance de la escala: {fmt(fuera30)} con la escala actual de 32 m (rescate hasta {d1(h30)} m) y {fmt(T['sigue fuera'])} con una de 42 m (hasta {d1(h40)} m)", 10, 18, 400, 7, 12)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
mp.setLayers([esp, pq, pt, l, ed, agua]); mp.setKeepLayerSet(True); mp.zoomToExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); lay.addLayoutItem(mp)
# detalle de Los Remedios
m2 = QgsLayoutItemMap(lay); m2.attemptMove(QgsLayoutPoint(250, 36)); m2.attemptResize(QgsLayoutSize(78, 78))
m2.setLayers([esp, pq, l, ed, agua]); m2.setKeepLayerSet(True); m2.zoomToExtent(QgsRectangle(233550, 4140250, 234650, 4141350)); m2.setFrameEnabled(True); m2.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m2)
etiqueta(lay, "Detalle: torres de Los Remedios", 250, 30, 90, 6, 11, True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(l); n1.setCustomProperty("legend/title-label", "Edificios con más de 9 m de|altura de evacuación")
n2 = rt.addLayer(pt); n2.setCustomProperty("legend/title-label", "Personas recuperadas con la|escala de 42 m, por distrito")
n3 = rt.addLayer(pq); n4 = rt.addLayer(esp)
for n_ in (n1, n2): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
for n_ in (n3, n4): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setWrapString("|"); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5)
lg.attemptMove(QgsLayoutPoint(334, 36)); lay.addLayoutItem(lg); lg.adjustBoxSize()
filas = [["Distrito", "Por encima, 32 m", "Por encima, 42 m", "Recuperados", "65 o más recuperados"]]
for nm in sorted([k for k in D if k != "Total"], key=lambda k: -D[k]["f30"]):
    if D[nm]["f30"] < 1: continue
    filas.append([nm, fmt(D[nm]["f30"]), fmt(D[nm]["sigue fuera"]), fmt(D[nm]["recuperado"]), fmt(D[nm]["recuperado65"])])
filas.append(["Total", fmt(fuera30), fmt(T["sigue fuera"]), fmt(T["recuperado"]), fmt(T["recuperado65"])])
etiqueta(lay, "Residentes en edificios cuya última planta queda por encima del alcance, por distrito", 250, 142, 160, 6, 9.5, True)
tabla(lay, filas, 250, 149, 160, 45, [50, 27, 27, 25, 31])
etiqueta(lay, "Sensibilidad: residentes sin posición útil para la escala según la longitud de la escala y el pasillo libre", 250, 200, 160, 6, 9.5, True)
tabla(lay, [["Supuesto", "Por encima", "Bloqueada", "Sin espacio", "Sin posición útil"]] + SENS, 250, 207, 160, 34, [62, 22, 22, 22, 32])
etiqueta(lay, "La longitud de la escala decide el resultado; el pasillo libre apenas lo cambia. No se ha modelado que un vehículo más largo necesita más espacio de maniobra, por lo que la columna «Sin espacio» no varía. La altura de evacuación sale de las plantas del Catastro, (plantas − 1) × 3 m; en las torres de 12 plantas o más el LiDAR da alturas algo menores, así que «Por encima» es un máximo.", 250, 244, 160, 18, 9.5, italic=True)
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), Catastro INSPIRE (Dirección General del Catastro, 2026, ETRS89 UTM 30N), Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N) y malla de población (IECA, 2024, ETRS89 UTM 30N). Proyección: ETRS89 UTM 30N. Supuestos: base giratoria a 3,3 m, inclinación máxima de 75° y distancias de maniobra del CTE DB SI 5. Escala de 42 m: 40 m útiles.", 250, 262, 160, 26, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
print({k: round(v) for k, v in T.items()})
print("mapa 6", exporta(lay, B + "/OUTPUT/mapas/mapa6_escala_42m.png"))
