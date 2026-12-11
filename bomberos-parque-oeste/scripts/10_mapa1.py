# Mapa 1: alcance de la autoescala en 3D. Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\10_mapa1.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
# --- capas 2D
res = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "Edificios con más de 9 m de altura de evacuación", "ogr"); res.setSubsetString('"pob" > 0')
CATS = [("accesible", "La escala llega a la última planta", "#a9b8c4"), ("sin espacio de maniobra", "Sin espacio para colocar la autoescala a distancia CTE", "#d9892b"),
        ("fuera del alcance de la escala", "Última planta por encima del alcance de la escala (32 m)", "#b3261e"), ("obstruida por arbolado", "Escala bloqueada por arbolado", "#3f7d3a"),
        ("obstruida por otros elementos", "Escala bloqueada por otros elementos (cables, farolas, cornisas)", "#7a5a96")]
res.setRenderer(QgsCategorizedSymbolRenderer("estado", [QgsRendererCategory(k, relleno(c), lab) for k, lab, c in CATS])); res = añade(res)
A = defaultdict(lambda: defaultdict(float)); cen = defaultdict(lambda: [0, 0, 0])
for f in res.getFeatures():
    c = f.geometry().pointOnSurface(); nm = distrito(c)
    if not nm: continue
    nm = nm.replace("Distrito ", ""); e = f["estado"]
    for k in (nm, "Total"):
        A[k]["tot"] += f["pob"]
        if e != "accesible": A[k]["sin"] += f["pob"]; A[k]["65"] += f["pob65"]
        if e == "sin espacio de maniobra": A[k]["esp"] += f["pob"]
        if e == "fuera del alcance de la escala": A[k]["alc"] += f["pob"]
        if e.startswith("obstruida"): A[k]["obs"] += f["pob"]
    if e != "accesible":
        p = c.asPoint(); w = f["pob"]; cc = cen[nm]; cc[0] += p.x() * w; cc[1] += p.y() * w; cc[2] += w
pt = QgsVectorLayer("Point?crs=EPSG:25830&field=distrito:string&field=sin_acceso:double", "Personas sin posición útil para la autoescala, por distrito", "memory"); fs = []
for nm, cc in cen.items():
    f = QgsFeature(pt.fields()); f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(cc[0] / cc[2], cc[1] / cc[2]))); f.setAttributes([nm, round(cc[2])]); fs.append(f)
pt.dataProvider().addFeatures(fs)
pt.setRenderer(QgsGraduatedSymbolRenderer("sin_acceso", [QgsRendererRange(lo, hi, QgsMarkerSymbol.createSimple({'name': 'circle', 'color': '255,255,255,90', 'outline_color': '#3a3a3a', 'outline_width': '0.35', 'size': str(sz)}), lab)
    for lo, hi, sz, lab in [(0, 1000, 3, "Menos de 1.000"), (1000, 3000, 5, "1.000 a 3.000"), (3000, 6000, 7.5, "3.000 a 6.000"), (6000, 20000, 10, "Más de 6.000")]])); pt = añade(pt)
g = None
for fn in glob.glob(R + "/obst3d/obst_*.las"):
    k = os.path.basename(fn)[5:13]; x = int(k[:3]) * 1000; y = int(k[4:8]) * 1000
    r = QgsGeometry.fromRect(QgsRectangle(x, y - 1000, x + 1000, y)); g = r if g is None else g.combine(r)
g.transform(QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:25829"), QgsCoordinateReferenceSystem("EPSG:25830"), P))
zona = QgsVectorLayer("Polygon?crs=EPSG:25830", "Límite de la zona analizada", "memory"); f = QgsFeature(); f.setGeometry(g); zona.dataProvider().addFeatures([f])
zona.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({'color': '0,0,0,0', 'outline_color': '#6b6b6b', 'outline_width': '0.3', 'outline_style': 'dash'}))); zona = añade(zona)
# --- capas 3D (escena de la calle San Vicente de Paúl)
box = QgsRectangle(233150, 4141500, 233950, 4142250)
est = {f["refcat"]: f["estado"] for f in QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e", "ogr").getFeatures(QgsFeatureRequest().setFilterRect(box))}
e3 = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=altura:double&field=estado:string", "Edificios 3D", "memory"); fs = []
for f in QgsVectorLayer(R + "/edificios_alturas.gpkg", "a", "ogr").getFeatures(QgsFeatureRequest().setFilterRect(box)):
    h = f["altura"]
    if not isinstance(h, float) or h < 2: continue
    q = QgsFeature(e3.fields()); q.setGeometry(f.geometry()); q.setAttributes([h, est.get(f["localId"], "sin analizar")]); fs.append(q)
e3.dataProvider().addFeatures(fs)
C3 = {"accesible": "#c9d3cf", "obstruida por arbolado": "#2f6b2f", "obstruida por otros elementos": "#6d4f86", "sin espacio de maniobra": "#b86f1c", "fuera del alcance de la escala": "#9e1f17", "sin analizar": "#efece7"}
root = QgsRuleBased3DRenderer.Rule(None)
for k, c in C3.items():
    s = QgsPolygon3DSymbol(); m = QgsPhongMaterialSettings(); m.setDiffuse(QColor(c)); m.setAmbient(QColor(c).darker(170)); m.setSpecular(QColor("#000000")); m.setShininess(0); s.setMaterialSettings(m)
    s.setAltitudeClamping(Qgis.AltitudeClamping.Terrain); s.setEdgesEnabled(True); s.setEdgeColor(QColor("#8c877f")); s.setEdgeWidth(0.5)
    dd = s.dataDefinedProperties(); dd.setProperty(QgsAbstract3DSymbol.Property.ExtrusionHeight, QgsProperty.fromField("altura")); s.setDataDefinedProperties(dd)
    root.appendChild(QgsRuleBased3DRenderer.Rule(s, f"\"estado\" = '{k}'"))
e3.setRenderer3D(QgsRuleBased3DRenderer(root)); e3.setRenderer(QgsCategorizedSymbolRenderer("estado", [QgsRendererCategory(k, relleno(v), k) for k, v in C3.items()])); e3 = añade(e3)
ab = QgsVectorLayer(R + "/escala_3d_lineas_abanico.gpkg|layername=escalas", "Abanico de escalas", "ogr"); r2 = QgsRuleBased3DRenderer.Rule(None)
for k, c, w in [("libre", "#1f5fa8", 2.0), ("obstruida", "#d7301f", 3.0)]:
    s = QgsLine3DSymbol(); s.setRenderAsSimpleLines(True); s.setWidth(w); s.setAltitudeClamping(Qgis.AltitudeClamping.Absolute)
    m = QgsSimpleLineMaterialSettings(); m.setAmbient(QColor(c)); s.setMaterialSettings(m); r2.appendChild(QgsRuleBased3DRenderer.Rule(s, f"\"tipo\" = '{k}'"))
ab.setRenderer3D(QgsRuleBased3DRenderer(r2)); ab = añade(ab)
nubes = []
for t in ["764-4142", "764-4143"]:
    pc = QgsPointCloudLayer(TFG + rf"\02_Datos_Originales\LiDAR_PNOA\B3D-15_PNOA_2024_AND_{t}_H29_NPC02.LAZ", "Nube LiDAR " + t, "pdal")
    sym = QgsClassificationPointCloud3DSymbol(); sym.setAttribute("Classification"); sym.setPointSize(3)
    sym.setCategoriesList([QgsPointCloudCategory(v, QColor(c), lab, True) for v, lab, c in [(3, "Vegetación baja", "#6f9a5e"), (4, "Vegetación media", "#4a7f40"), (5, "Vegetación alta", "#2c6430")]])
    rr = QgsPointCloudLayer3DRenderer(); rr.setSymbol(sym); rr.setMaximumScreenError(1.0); pc.setRenderer3D(rr); añade(pc); nubes.append(pc)
dem = QgsRasterLayer(P3 + "/lidar/mdt_sevilla_H29_2m.tif", "MDT 2 m (terreno 3D)"); dem = añade(dem)
ms = Qgs3DMapSettings(); ms.setCrs(P.crs()); ms.setExtent(QgsRectangle(232900, 4141250, 234200, 4142500)); ms.setOrigin(QgsVector3D(233550, 4141875, 0))
ts = QgsDemTerrainSettings(); ts.setLayer(dem); ts.setResolution(64); ms.setTerrainSettings(ts); ms.setBackgroundColor(QColor("#ffffff"))
ms.setLayers([e3, ab] + nubes); ms.setTransformContext(P.transformContext()); ms.setPathResolver(P.pathResolver()); ms.setMapThemeCollection(P.mapThemeCollection())
lz = QgsDirectionalLightSettings(); lz.setDirection(QgsVector3D(-0.6, -1.0, -0.5)); lz.setIntensity(0.9)
lp = QgsPointLightSettings(); lp.setPosition(QgsVector3D(0, 1500, 0)); lp.setIntensity(0.6)
ms.setLightSources([lz, lp])
# --- composición
lay = nueva_composicion("Mapa 1 Alcance autoescala 3D")
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(10, 30)); mp.attemptResize(QgsLayoutSize(232, 258))
mp.setLayers([pt, zona, res, ed, agua]); mp.setKeepLayerSet(True); mp.setExtent(QgsRectangle(231900, 4137950, 236950, 4144060)); mp.setBackgroundColor(QColor("#ffffff")); lay.addLayoutItem(mp); mp.setId("mapa")
tot = A["Total"]
etiqueta(lay, "Edificios residenciales donde la autoescala de bomberos no llega a la última planta en Triana, Los Remedios, el Casco Antiguo y su entorno (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, f"Análisis tridimensional con LiDAR PNOA 2024: {fmt(tot['sin'])} de las {fmt(tot['tot'])} personas que viven en edificios con más de 9 m de altura de evacuación no tienen una posición útil para la autoescala", 10, 18, 400, 7, 12)
m3 = QgsLayoutItem3DMap(lay); m3.attemptMove(QgsLayoutPoint(250, 30)); m3.attemptResize(QgsLayoutSize(160, 98)); m3.setMapSettings(ms)
pose = QgsCameraPose(); pose.setCenterPoint(QgsVector3D(233655 - 233550, 4141885 - 4141875, 14)); pose.setDistanceFromCenterPoint(150); pose.setPitchAngle(50); pose.setHeadingAngle(20); m3.setCameraPose(pose)
m3.setFrameEnabled(True); m3.setFrameStrokeColor(QColor("#bdbdbd")); m3.setFrameStrokeWidth(QgsLayoutMeasurement(0.2)); lay.addLayoutItem(m3)
etiqueta(lay, "Vista tridimensional en Triana (calle San Vicente de Paúl, núcleo residencial La Pastora). Cada línea es una posición de la autoescala hacia la ventana de la última planta: azul, pasillo libre; rojo, el pasillo de la escala atraviesa arbolado u otros elementos. Puntos verdes: vegetación de la nube LiDAR.", 250, 129, 160, 13, 9.5, italic=True)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False); lg.setTitle(""); rt = lg.model().rootGroup(); rt.removeAllChildren()
n1 = rt.addLayer(res); n3 = rt.addLayer(zona); n4 = rt.addLayer(ed); n2 = rt.addLayer(pt)
n2.setCustomProperty("legend/title-label", "Personas sin posición útil para|la autoescala, por distrito"); n2.setCustomProperty("legend/column-break", "1")
for n_ in (n1, n2): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Subgroup)
for n_ in (n3, n4): QgsLegendRenderer.setNodeLegendStyle(n_, QgsLegendStyle.Hidden)
for s_ in (QgsLegendStyle.Group, QgsLegendStyle.Subgroup): lg.rstyle(s_).setTextFormat(tf(10, True))
lg.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(tf(9.5)); lg.setSymbolWidth(6); lg.setSymbolHeight(3.5); lg.setWrapString("|"); lg.setColumnCount(2); lg.setSplitLayer(False)
lg.attemptMove(QgsLayoutPoint(250, 145)); lay.addLayoutItem(lg); lg.adjustBoxSize()
order = [k for k, _ in sorted(((k, v["sin"]) for k, v in A.items() if k != "Total"), key=lambda x: -x[1])] + ["Total"]
filas = [["Distrito", "Residentes", "Sin espacio", "Sobre el alcance", "Bloqueada", "Sin posición útil", "65 años o más"]] + [[k] + [fmt(A[k][c]) for c in ("tot", "esp", "alc", "obs", "sin", "65")] for k in order]
etiqueta(lay, "Personas en edificios con más de 9 m de altura de evacuación, por distrito (zona con LiDAR)", 250, 209, 160, 6, 9.5, True)
tabla(lay, filas, 250, 216, 160, 52, [30, 19, 18, 22, 17, 22, 20])
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), Catastro INSPIRE de edificios (Dirección General del Catastro, 2026, ETRS89 UTM 30N), Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N), malla de población (IECA, 2024, ETRS89 UTM 30N) y OpenStreetMap (2026, WGS84). Proyección: ETRS89 UTM 30N. Supuestos: escala de 30 m útiles (Magirus M32L-AS), inclinación máxima de 75°, base giratoria a 3,3 m, pasillo libre de 0,75 m de radio y distancias de maniobra del CTE DB SI 5.", 250, 272, 160, 20, 8, color="#444444")
escala_norte(lay, mp, 14, 276, 230, 31)
P.write()
print("mapa 1", exporta(lay, B + "/OUTPUT/mapas/mapa1_autoescala_3d.png"))
