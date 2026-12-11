# Mapa 3: equidad. Renta por persona (ADRH 2023) frente a la población sin posición útil para la autoescala, por sección censal.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
import numpy as np, matplotlib, matplotlib.ticker
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "Times New Roman"
eq0 = QgsVectorLayer(R + "/equidad_secciones.gpkg|layername=equidad", "e0", "ogr")
ZG = next(capa("Límite de la zona analizada").getFeatures()).geometry()
import processing
_res = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "r", "ogr"); _res.setSubsetString('"pob" > 0')
_bf = processing.run("native:buffer", {"INPUT": _res, "DISTANCE": 35, "SEGMENTS": 4, "DISSOLVE": True, "OUTPUT": "TEMPORARY_OUTPUT"})["OUTPUT"]
ZG = ZG.intersection(next(_bf.getFeatures()).geometry())
eq = QgsVectorLayer("MultiPolygon?crs=EPSG:25830", "Secciones censales: renta y población sin posición útil", "memory"); eq.dataProvider().addAttributes(eq0.fields().toList()); eq.updateFields(); ff = []
for f in eq0.getFeatures():
    g_ = f.geometry().intersection(ZG)
    if g_.isEmpty(): continue
    q_ = QgsFeature(eq.fields()); q_.setGeometry(g_); q_.setAttributes(f.attributes()); ff.append(q_)
eq.dataProvider().addFeatures(ff)
BIV = {"11": "#e8e8e8", "12": "#e4acac", "13": "#c85a5a", "21": "#b0d5df", "22": "#ad9ea5", "23": "#985356", "31": "#64acbe", "32": "#627f8c", "33": "#574249"}
eq.setRenderer(QgsCategorizedSymbolRenderer("bivar", [QgsRendererCategory(k, QgsFillSymbol.createSimple({'color': v, 'outline_color': '#ffffff', 'outline_width': '0.15'}), k) for k, v in BIV.items()])); eq = añade(eq)
ci = QgsVectorLayer("Point?crs=EPSG:25830&field=pob_sin:double", "Personas sin posición útil para la autoescala, por sección", "memory"); ff = []
for f in eq.getFeatures():
    if f["pob_sin"] >= 1:
        q = QgsFeature(ci.fields()); q.setGeometry(f.geometry().pointOnSurface()); q.setAttributes([f["pob_sin"]]); ff.append(q)
ci.dataProvider().addFeatures(ff)
ci.setRenderer(QgsGraduatedSymbolRenderer("pob_sin", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,0', 'outline_color': '#2d2d2d', 'outline_width': '0.3', 'size': str(sz)}), lab)
    for lo, hi, sz, lab in [(1, 100, 1.6, "Menos de 100"), (100, 300, 3, "100 a 300"), (300, 600, 4.6, "300 a 600"), (600, 5000, 6.5, "Más de 600")]])); ci = añade(ci)
# datos por quintil de renta
res = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e", "ogr")
S = QgsVectorLayer(RAIZ + "/INPUT/BOMBEROS/secciones_2025_sevilla.gpkg", "s", "ogr"); si = QgsSpatialIndex(S.getFeatures()); SG = {f.id(): (f["CUSEC"], f.geometry()) for f in S.getFeatures()}
REN = {f["cusec"]: f["renta"] for f in eq.getFeatures()}
q = np.percentile(list(REN.values()), [20, 40, 60, 80]); Q = defaultdict(lambda: defaultdict(float))
for f in res.getFeatures():
    if not f["pob"]: continue
    c = f.geometry().pointOnSurface(); cs = next((SG[i][0] for i in si.intersects(c.boundingBox()) if SG[i][1].contains(c)), None)
    if cs not in REN: continue
    k = int(np.digitize(REN[cs], q)); e = f["estado"]; e = "obstruida" if e.startswith("obstruida") else e
    Q[k][e] += f["pob"]; Q[k]["tot"] += f["pob"]; Q[k]["p65"] += f["pob65"] * (e != "accesible")
lims = [min(REN.values())] + list(q) + [max(REN.values())]
labs = [f"Q{k + 1}\n{fmt(lims[k])}-{fmt(lims[k + 1])} €" for k in range(5)]
fig, ax = plt.subplots(figsize=(5.6, 3.2), dpi=300)
bot = np.zeros(5)
for e, lab, c in [("sin espacio de maniobra", "Sin espacio de maniobra", "#d9892b"), ("fuera del alcance de la escala", "Por encima del alcance de la escala", "#b3261e"), ("obstruida", "Escala bloqueada", "#7a5a96")]:
    v = np.array([Q[k][e] / Q[k]["tot"] * 100 for k in range(5)]); ax.bar(range(5), v, bottom=bot, color=c, label=lab, width=0.62); bot += v
for k in range(5): ax.text(k, bot[k] + 0.3, f"{bot[k]:.1f} %".replace(".", ","), ha="center", fontsize=8.5)
ax.set_xticks(range(5)); ax.set_xticklabels(labs, fontsize=7.5); ax.set_ylabel("% de residentes en edificios de más de 9 m", fontsize=8.5); ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(4)); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:.0f}"))
ax.spines[["top", "right"]].set_visible(False); ax.legend(fontsize=8, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.12)); ax.tick_params(labelsize=8)
ax.set_ylim(0, max(bot) * 1.2); fig.tight_layout(); fig.savefig(B + "/OUTPUT/mapas/grafico_equidad.png"); plt.close(fig)
# leyenda bivariada
fig, ax = plt.subplots(figsize=(2.3, 2.1), dpi=300)
for i in range(3):
    for j in range(3): ax.add_patch(plt.Rectangle((j, i), 1, 1, color=BIV[f"{i + 1}{j + 1}"]))
ax.set_xlim(0, 3); ax.set_ylim(0, 3); ax.set_xticks([0.5, 1.5, 2.5]); ax.set_xticklabels(["0 %", "hasta\n15 %", "más de\n15 %"], fontsize=6.5)
ax.set_yticks([0.5, 1.5, 2.5]); ax.set_yticklabels(["baja", "media", "alta"], fontsize=6.5)
ax.set_xlabel("Residentes sin posición útil", fontsize=7); ax.set_ylabel("Renta por persona", fontsize=7)
for s_ in ax.spines.values(): s_.set_visible(False)
ax.tick_params(length=0); fig.tight_layout(); fig.savefig(B + "/OUTPUT/mapas/leyenda_bivariada.png", transparent=True); plt.close(fig)
# composición
lay = nueva_composicion("Mapa 3 Equidad")
tq = Q
pc = lambda k, e=None: (sum(Q[k][x] for x in ("sin espacio de maniobra", "fuera del alcance de la escala", "obstruida")) if e is None else Q[k][e]) / Q[k]["tot"] * 100
etiqueta(lay, "La falta de acceso de la autoescala es mayor en las secciones de renta más alta de Sevilla", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"En el quintil de mayor renta, el {pc(4):.1f} % de los residentes en edificios de más de 9 m no tiene posición útil para la escala ({pc(4, 'sin espacio de maniobra'):.1f} % por falta de espacio y {pc(4, 'fuera del alcance de la escala'):.1f} % por torres por encima de su alcance); en el de menor renta, el {pc(0):.1f} %".replace(".", ","), 10, 18, 400, 7, 12)
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
zona = capa("Límite de la zona analizada")
lays_ = [ci] + ([zona] if zona else []) + [eq, ed, agua]
mp.setLayers(lays_); mp.setKeepLayerSet(True); mp.zoomToExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); lay.addLayoutItem(mp)
pic = QgsLayoutItemPicture(lay); pic.setPicturePath(B + "/OUTPUT/mapas/leyenda_bivariada.png"); pic.attemptMove(QgsLayoutPoint(250, 34)); pic.attemptResize(QgsLayoutSize(48, 44)); lay.addLayoutItem(pic)
etiqueta(lay, "Secciones censales recortadas al entorno de los edificios residenciales analizados. Renta neta media por persona en 2023 (terciles de las secciones analizadas: hasta 18.108 €, de 18.108 a 20.890 € y más de 20.890 €) frente al porcentaje de residentes en edificios de más de 9 m sin posición útil para la autoescala.", 300, 36, 110, 30, 9.5)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(ci); n1.setCustomProperty("legend/title-label", "Personas sin posición útil|para la autoescala, por sección"); QgsLegendRenderer.setNodeLegendStyle(n1, QgsLegendStyle.Subgroup)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setWrapString("|"); lg.attemptMove(QgsLayoutPoint(300, 66)); lay.addLayoutItem(lg); lg.adjustBoxSize()
etiqueta(lay, "Residentes sin posición útil para la autoescala según el quintil de renta de su sección censal", 250, 112, 160, 6, 9.5, True)
g = QgsLayoutItemPicture(lay); g.setPicturePath(B + "/OUTPUT/mapas/grafico_equidad.png"); g.attemptMove(QgsLayoutPoint(250, 119)); g.attemptResize(QgsLayoutSize(160, 91)); lay.addLayoutItem(g)
filas = [["Quintil de renta", "Residentes", "Sin espacio", "Sobre el alcance", "Bloqueada", "Mayores de 65"]]
for k in range(5):
    x = Q[k]; filas.append([f"Q{k + 1} ({fmt(lims[k])} a {fmt(lims[k + 1])} €)", fmt(x["tot"]), fmt(x["sin espacio de maniobra"]), fmt(x["fuera del alcance de la escala"]), fmt(x["obstruida"]), fmt(x["p65"])])
etiqueta(lay, "Población por quintil de renta (secciones con al menos 100 residentes en edificios de más de 9 m)", 250, 213, 160, 6, 9.5, True)
tabla(lay, filas, 250, 220, 160, 36, [40, 20, 22, 26, 20, 32])
etiqueta(lay, "Elaboración propia con datos del Atlas de Distribución de Renta de los Hogares (INE, 2023), Seccionado censal (INE, 2025, ETRS89 UTM 30N), LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), Catastro INSPIRE (Dirección General del Catastro, 2026, ETRS89 UTM 30N), malla de población (IECA, 2024, ETRS89 UTM 30N) y OpenStreetMap (2026, WGS84). La renta de 2023 se asigna al seccionado de 2025 por código de sección.", 250, 266, 160, 22, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
P.write(); print({k: {e: round(v) for e, v in Q[k].items()} for k in range(5)})
print("mapa 3", exporta(lay, B + "/OUTPUT/mapas/mapa3_equidad.png"))
