# Mapa 7: edificios anteriores a la NBE-CPI-81 sin acceso de la escala y población de 65 años o más.
# Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\18_mapa7.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
def anio(v):
    try: a = int(str(v.toString("yyyy") if hasattr(v, "toString") else v)[:4])
    except Exception: return None
    return a if 1500 < a < 2030 else None
AN = {f["localId"]: anio(f["beginning"]) for f in QgsVectorLayer(R + "/edificios_alturas.gpkg", "a", "ogr").getFeatures(QgsFeatureRequest().setFlags(QgsFeatureRequest.NoGeometry).setSubsetOfAttributes(["localId", "beginning"], QgsVectorLayer(R + "/edificios_alturas.gpkg", "a", "ogr").fields()))}
CL = [("antiguo sin acceso", "Anterior a 1982 y sin posición útil para la escala", "#7f1d16"),
      ("nuevo sin acceso", "Posterior a 1981 y sin posición útil para la escala", "#e3a35e"),
      ("antiguo accesible", "Anterior a 1982, la escala llega", "#b9c2c9"),
      ("nuevo accesible", "Posterior a 1981, la escala llega", "#dde2e6")]
src = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e", "ogr")
l = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=clase:string&field=anio:integer&field=pob:double&field=pob65:double", "Mapa 7. Edificios antiguos sin acceso de la escala", "memory")
ff = []; D = defaultdict(lambda: defaultdict(float)); cen = defaultdict(lambda: [0, 0, 0]); sin_anio = 0
for f in src.getFeatures():
    if not f["pob"] or f["pob"] <= 0: continue
    a = AN.get(f["refcat"])
    if a is None: sin_anio += 1; continue
    ant = a < 1982; sin = f["estado"] != "accesible"; c = ("antiguo " if ant else "nuevo ") + ("sin acceso" if sin else "accesible")
    p = f.geometry().pointOnSurface(); nm = (distrito(p) or "Otros").replace("Distrito ", "")
    q = QgsFeature(l.fields()); q.setGeometry(f.geometry()); q.setAttributes([c, a, f["pob"], f["pob65"]]); ff.append(q)
    for kk in (nm, "Total"):
        D[kk][c] += f["pob"]; D[kk][c + "65"] += f["pob65"]; D[kk]["tot65"] += f["pob65"]; D[kk]["n " + c] += 1
    if c == "antiguo sin acceso":
        pt_ = p.asPoint(); cc = cen[nm]; cc[0] += pt_.x() * f["pob65"]; cc[1] += pt_.y() * f["pob65"]; cc[2] += f["pob65"]
l.dataProvider().addFeatures(ff)
l.setRenderer(QgsCategorizedSymbolRenderer("clase", [QgsRendererCategory(k, relleno(c), lab) for k, lab, c in CL])); l = añade(l)
pt = QgsVectorLayer("Point?crs=EPSG:25830&field=distrito:string&field=p65:double", "Mayores de 65 años en edificios antiguos sin acceso, por distrito", "memory"); fs = []
for nm, cc in cen.items():
    if cc[2] < 1: continue
    f = QgsFeature(pt.fields()); f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(cc[0] / cc[2], cc[1] / cc[2]))); f.setAttributes([nm, round(cc[2])]); fs.append(f)
pt.dataProvider().addFeatures(fs)
pt.setRenderer(QgsGraduatedSymbolRenderer("p65", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,90', 'outline_color': '#3a3a3a', 'outline_width': '0.4', 'size': str(sz)}), lab)
    for lo, hi, sz, lab in [(0, 250, 3, "Menos de 250"), (250, 750, 5.5, "250 a 750"), (750, 1500, 8, "750 a 1.500"), (1500, 20000, 10.5, "Más de 1.500")]])); pt = añade(pt)
pq = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/parques_bomberos.gpkg|layername=parques", "Parques de bomberos actuales", "ogr")
pq.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'square', 'color': '#222222', 'outline_style': 'no', 'size': '3'}))); pq = añade(pq)
T = D["Total"]; k = "antiguo sin acceso"
lay = nueva_composicion("Mapa 7 Edificios antiguos con mayores")
etiqueta(lay, f"{fmt(T[k + '65'])} personas de 65 años o más viven en edificios anteriores a la primera norma de incendios a los que la escala de bomberos no accede (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Edificios con más de 9 m de altura de evacuación según el año de construcción (antes o después de la NBE-CPI-81) y el acceso de la autoescala: {fmt(T[k])} residentes en {fmt(T['n ' + k])} edificios antiguos sin posición útil para la escala", 10, 18, 400, 7, 12)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
mp.setLayers([pq, pt, l, ed, agua]); mp.setKeepLayerSet(True); mp.zoomToExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); lay.addLayoutItem(mp)
m2 = QgsLayoutItemMap(lay); m2.attemptMove(QgsLayoutPoint(250, 36)); m2.attemptResize(QgsLayoutSize(78, 78))
m2.setLayers([l, ed, agua]); m2.setKeepLayerSet(True); m2.zoomToExtent(QgsRectangle(234900, 4141900, 235700, 4142700)); m2.setFrameEnabled(True); m2.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m2)
etiqueta(lay, "Detalle: Casco Antiguo (Alfalfa y San Bartolomé)", 250, 30, 100, 6, 11, True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(l); n1.setCustomProperty("legend/title-label", "Edificios con más de 9 m de|altura de evacuación")
n2 = rt.addLayer(pt); n2.setCustomProperty("legend/title-label", "Mayores de 65 años en edificios|antiguos sin acceso, por distrito")
n3 = rt.addLayer(pq); n3.setName("Parque de bomberos actual")
for n_ in (n1, n2): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
QgsLegendRenderer.setNodeLegendStyle(n3, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setWrapString("|"); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5)
lg.attemptMove(QgsLayoutPoint(334, 36)); lay.addLayoutItem(lg); lg.adjustBoxSize()
pc = lambda a, b: (f"{100 * a / b:.1f}".replace(".", ",") + " %") if b else "-"
filas = [["Distrito", "Edificios", "Residentes", "65 o más", "% de sus mayores"]]
for nm in sorted([x for x in D if x != "Total"], key=lambda x: -D[x][k + "65"]):
    if D[nm][k] < 1: continue
    filas.append([nm, fmt(D[nm]["n " + k]), fmt(D[nm][k]), fmt(D[nm][k + "65"]), pc(D[nm][k + "65"], D[nm]["tot65"])])
filas.append(["Total", fmt(T["n " + k]), fmt(T[k]), fmt(T[k + "65"]), pc(T[k + "65"], T["tot65"])])
etiqueta(lay, "Edificios anteriores a 1982 sin posición útil para la escala, por distrito", 250, 142, 160, 6, 9.5, True)
tabla(lay, filas, 250, 149, 160, 48, [50, 22, 26, 24, 38])
etiqueta(lay, f"«% de sus mayores»: parte de los residentes de 65 años o más en edificios altos del distrito que vive en un edificio antiguo sin acceso. "
         f"Los edificios anteriores a la NBE-CPI-81 se construyeron sin exigencias de evacuación ni de acceso de bomberos y muchos carecen de escalera protegida; para sus vecinos mayores, con menos movilidad, la fachada puede ser la única vía de rescate. "
         f"Sin acceso de la escala: falta de espacio de maniobra a distancia CTE, última planta por encima del alcance o escala bloqueada.", 250, 202, 160, 34, 9.5, italic=True)
etiqueta(lay, f"El año procede del Catastro y en algunos edificios corresponde a la última reforma, por lo que el número de edificios antiguos es un mínimo. " + (f"{sin_anio} edificios con población no tienen año y no se incluyen." if sin_anio else ""), 250, 238, 160, 14, 9.5, italic=True)
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), Catastro INSPIRE (Dirección General del Catastro, 2026, ETRS89 UTM 30N), Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N) y malla de población (IECA, 2024, ETRS89 UTM 30N). Proyección: ETRS89 UTM 30N. NBE-CPI-81: Real Decreto 2059/1981.", 250, 266, 160, 22, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
print({kk: round(v) for kk, v in T.items()}, sin_anio)
print("mapa 7", exporta(lay, B + "/OUTPUT/mapas/mapa7_edificios_antiguos.png"))
