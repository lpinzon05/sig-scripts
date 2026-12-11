# Mapa 4: prioridad de rescate (sin acceso de la escala o llegada de la autoescala en más de 8 min) y puntos calientes Gi*, hoy y con el Parque Oeste.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
import numpy as np, processing
from scipy.spatial import cKDTree
V = 27.1 / 3.6; SAL = 60.0
K = lambda g: (round(g.pointOnSurface().asPoint().x(), 1), round(g.pointOnSurface().asPoint().y(), 1))
dE = {K(f.geometry()): (f["dE_base"], f["dE_gordales"]) for f in QgsVectorLayer(R + "/edificios_escenarios.gpkg|layername=escenarios", "s", "ogr").getFeatures()}
E = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e", "ogr"); E.setSubsetString('"pob" > 0')
CL = ["sin problema detectado", "llegada de la autoescala en más de 8 min", "sin acceso de la escala", "sin acceso y llegada tardía"]
def clase(f, j):
    d = dE[K(f.geometry())][j]; t = 99 if d >= 1e8 else (min(d, 10000) / V + SAL) / 60
    sin = f["estado"] != "accesible"; tard = t > 8
    return CL[3] if sin and tard else (CL[2] if sin else (CL[1] if tard else CL[0]))
capas = {}; TOT = {0: defaultdict(float), 1: defaultdict(float)}
for j, nom in [(0, "Prioridad de rescate con los cuatro parques actuales"), (1, "Prioridad de rescate con el Parque Oeste")]:
    l = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=clase:string&field=pob:double&field=pob65:double", nom, "memory"); ff = []
    for f in E.getFeatures():
        c = clase(f, j); q = QgsFeature(l.fields()); q.setGeometry(f.geometry()); q.setAttributes([c, f["pob"], f["pob65"]]); ff.append(q); TOT[j][c] += f["pob"]; TOT[j][c + "65"] += f["pob65"]
    l.dataProvider().addFeatures(ff); capas[j] = l
# hexágonos y Gi*
hx = processing.run("native:creategrid", {"TYPE": 4, "EXTENT": QgsRectangle(231650, 4137950, 236950, 4144060), "HSPACING": 150, "VSPACING": 150, "CRS": "EPSG:25830", "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
hi = QgsSpatialIndex(hx.getFeatures()); HG = {f.id(): f.geometry() for f in hx.getFeatures()}
COLS = {"punto caliente 99 %": "#b3261e", "punto caliente 95 %": "#e3957a", "no significativo": "#efedea", "punto frío 95 %": "#b5c8d6"}
gi = {}
for j, l in capas.items():
    val = defaultdict(float); tot = defaultdict(float)
    for f in l.getFeatures():
        c = f.geometry().pointOnSurface(); h = next((i for i in hi.intersects(c.boundingBox()) if HG[i].contains(c)), None)
        if h is None: continue
        tot[h] += f["pob"]
        if f["clase"] != CL[0]: val[h] += f["pob"]
    ids = list(tot); X = np.array([val[i] for i in ids]); XY = np.array([[HG[i].centroid().asPoint().x(), HG[i].centroid().asPoint().y()] for i in ids])
    n = len(X); tr = cKDTree(XY); xb = X.mean(); s = np.sqrt((X ** 2).mean() - xb ** 2)
    g = QgsVectorLayer("Polygon?crs=EPSG:25830&field=riesgo:double&field=z:double&field=clase:string", ("Puntos calientes hoy" if j == 0 else "Puntos calientes con el Parque Oeste"), "memory"); ff = []; cnt = defaultdict(int); pc = 0
    for k, i in enumerate(ids):
        nb = tr.query_ball_point(XY[k], 400); w = len(nb); z = (X[nb].sum() - xb * w) / (s * np.sqrt((n * w - w * w) / (n - 1)))
        c = "punto caliente 99 %" if z >= 2.58 else ("punto caliente 95 %" if z >= 1.96 else ("punto frío 95 %" if z <= -1.96 else "no significativo"))
        q = QgsFeature(g.fields()); q.setGeometry(HG[i]); q.setAttributes([float(X[k]), float(z), c]); ff.append(q); cnt[c] += 1; pc += X[k] if z >= 1.96 else 0
    g.dataProvider().addFeatures(ff)
    g.setRenderer(QgsCategorizedSymbolRenderer("clase", [QgsRendererCategory(k, QgsFillSymbol.createSimple({'color': v, 'outline_color': '#ffffff', 'outline_width': '0.15'}), k[0].upper() + k[1:]) for k, v in COLS.items()]))
    g = añade(g); gi[j] = (g, dict(cnt), pc)
BC = {CL[0]: "#d8dde1", CL[1]: "#e3a35e", CL[2]: "#b3261e", CL[3]: "#5c1410"}
for j, l in capas.items():
    l.setRenderer(QgsCategorizedSymbolRenderer("clase", [QgsRendererCategory(k, relleno(v), k[0].upper() + k[1:]) for k, v in BC.items()])); capas[j] = añade(l)
pq = capa("Parques de bomberos actuales"); st = capa("Emplazamientos estudiados para el Parque Oeste")
esp = QgsVectorLayer("Point?crs=EPSG:25830", "Parque Oeste propuesto", "memory"); q = QgsFeature(); q.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(233437.0, 4140369.8))); esp.dataProvider().addFeatures([q])
esp.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#b3261e', 'outline_color': '#ffffff', 'outline_width': '0.4', 'size': '6'}))); esp = añade(esp)
lay = nueva_composicion("Mapa 4 Prioridad de rescate")
r0 = sum(TOT[0][c] for c in CL[1:]); r1 = sum(TOT[1][c] for c in CL[1:])
etiqueta(lay, "Triana concentra el principal punto caliente de edificios donde la escala no llega o la autoescala tarda más de 8 minutos (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Con el Parque Oeste, los residentes en edificios altos a más de 8 minutos de la autoescala pasan de {fmt(TOT[0][CL[1]] + TOT[0][CL[3]])} a {fmt(TOT[1][CL[1]] + TOT[1][CL[3]])}, pero el punto caliente de Triana se mantiene: allí la escala tampoco encuentra dónde colocarse o no llega a la última planta", 10, 18, 400, 7, 12)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
mp.setLayers([pq, capas[0], gi[0][0], ed, agua]); mp.setKeepLayerSet(True); mp.zoomToExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); lay.addLayoutItem(mp)
etiqueta(lay, "Hoy, con los cuatro parques actuales", 14, 31, 140, 6, 11, True)
m2 = QgsLayoutItemMap(lay); m2.attemptMove(QgsLayoutPoint(250, 36)); m2.attemptResize(QgsLayoutSize(80, 92))
m2.setLayers([esp, pq, gi[1][0], ed, agua]); m2.setKeepLayerSet(True); m2.zoomToExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); m2.setFrameEnabled(True); m2.setFrameStrokeColor(QColor("#bdbdbd")); lay.addLayoutItem(m2)
etiqueta(lay, "Con el Parque Oeste en Los Gordales", 250, 30, 90, 6, 11, True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(gi[0][0]); n1.setCustomProperty("legend/title-label", "Concentración de residentes en riesgo|(Gi*, hexágonos de 150 m, vecindad de 400 m)")
n2 = rt.addLayer(capas[0]); n2.setCustomProperty("legend/title-label", "Edificios con más de 9 m de|altura de evacuación")
n3 = rt.addLayer(pq); n4 = rt.addLayer(esp)
for n_ in (n1, n2): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
for n_ in (n3, n4): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setWrapString("|"); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5)
lg.attemptMove(QgsLayoutPoint(334, 36)); lay.addLayoutItem(lg); lg.adjustBoxSize()
filas = [["Situación del edificio", "Hoy", "Con parque", "65 o más, hoy", "65 o más, con parque"]]
for c in CL: filas.append([c[0].upper() + c[1:], fmt(TOT[0][c]), fmt(TOT[1][c]), fmt(TOT[0][c + "65"]), fmt(TOT[1][c + "65"])])
filas.append(["Total", fmt(sum(TOT[0][c] for c in CL)), fmt(sum(TOT[1][c] for c in CL)), fmt(sum(TOT[0][c + "65"] for c in CL)), fmt(sum(TOT[1][c + "65"] for c in CL))])
etiqueta(lay, "Residentes en edificios con más de 9 m de altura de evacuación según su situación (zona con LiDAR)", 250, 140, 160, 6, 9.5, True)
tabla(lay, filas, 250, 147, 160, 40, [62, 20, 22, 26, 30])
h0 = gi[0][1]; h1 = gi[1][1]
etiqueta(lay, f"Hexágonos en punto caliente (95 % o más): {h0.get('punto caliente 99 %', 0) + h0.get('punto caliente 95 %', 0)} hoy y {h1.get('punto caliente 99 %', 0) + h1.get('punto caliente 95 %', 0)} con el Parque Oeste. Residentes en riesgo dentro de ellos: {fmt(gi[0][2])} hoy y {fmt(gi[1][2])} con el parque. Riesgo: sin posición útil para la escala o llegada de la autoescala en más de 8 min por la red apta para el vehículo (anchura de 3,5 m y sin obstáculos LiDAR por debajo de 3,6 m sobre el carril; los puentes se excluyen de esta comprobación).", 250, 192, 160, 22, 9.5, italic=True)
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), Catastro INSPIRE (Dirección General del Catastro, 2026, ETRS89 UTM 30N), Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N), malla de población (IECA, 2024, ETRS89 UTM 30N) y OpenStreetMap (2026, WGS84). Proyección: ETRS89 UTM 30N. Gi* de Getis y Ord calculado con la población en riesgo de cada hexágono.", 250, 268, 160, 22, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
P.write(); print({j: {k: round(v) for k, v in TOT[j].items()} for j in TOT}, gi[0][1], gi[1][1], round(gi[0][2]), round(gi[1][2]))
print("mapa 4", exporta(lay, B + "/OUTPUT/mapas/mapa4_prioridad_rescate.png"))
