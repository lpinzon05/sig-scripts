# Figura 3D: tres escenas (La Pastora: escalas y arbolado; Los Remedios: torres por encima del alcance; Casco Antiguo: sin espacio de maniobra)
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
exec(open(RAIZ + r"\BOMBEROS\scripts\10_comun.py", encoding="utf-8").read())
ESC = {"pastora": (QgsRectangle(233150, 4141500, 233950, 4142250), (233655, 4141885), 150, 50, 20),
       "remedios": (QgsRectangle(233800, 4140050, 235000, 4140900), (234420, 4140470), 520, 62, 340),
       "casco": (QgsRectangle(234900, 4142150, 235600, 4142800), (235220, 4142470), 260, 55, 200)}
res = QgsVectorLayer(R + "/escala_3d_edificios.gpkg|layername=edificios", "e", "ogr")
C3 = {"accesible": "#c9d3cf", "obstruida por arbolado": "#2f6b2f", "obstruida por otros elementos": "#6d4f86", "sin espacio de maniobra": "#c97a22", "fuera del alcance de la escala": "#9e1f17", "sin analizar": "#efece7", "base torre": "#dcc6c2"}
def edificios3d(nombre, box):
    est = {f["refcat"]: f["estado"] for f in res.getFeatures(QgsFeatureRequest().setFilterRect(box))}
    l = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=altura:double&field=estado:string", nombre, "memory"); fs = []
    for f in QgsVectorLayer(R + "/edificios_alturas.gpkg", "a", "ogr").getFeatures(QgsFeatureRequest().setFilterRect(box)):
        h = f["altura"]
        if not isinstance(h, float) or h < 2: continue
        q = QgsFeature(l.fields()); q.setGeometry(f.geometry()); q.setAttributes([h, est.get(f["localId"], "sin analizar")]); fs.append(q)
    l.dataProvider().addFeatures(fs); root = QgsRuleBased3DRenderer.Rule(None)
    for k, c in C3.items():
        s = QgsPolygon3DSymbol(); m = QgsPhongMaterialSettings(); m.setDiffuse(QColor(c)); m.setAmbient(QColor(c).darker(170)); m.setSpecular(QColor("#000000")); m.setShininess(0); s.setMaterialSettings(m)
        s.setAltitudeClamping(Qgis.AltitudeClamping.Terrain); s.setEdgesEnabled(True); s.setEdgeColor(QColor("#8c877f")); s.setEdgeWidth(0.5)
        dd = s.dataDefinedProperties(); dd.setProperty(QgsAbstract3DSymbol.Property.ExtrusionHeight, QgsProperty.fromField("altura")); s.setDataDefinedProperties(dd)
        root.appendChild(QgsRuleBased3DRenderer.Rule(s, f"\"estado\" = '{k}'"))
    l.setRenderer3D(QgsRuleBased3DRenderer(root)); return añade(l)
def nube(tile):
    n = "Nube LiDAR " + tile; l = capa(n)
    if l:
        sym = QgsClassificationPointCloud3DSymbol(); sym.setAttribute("Classification"); sym.setPointSize(3)
        sym.setCategoriesList([QgsPointCloudCategory(v, QColor(c), lab, True) for v, lab, c in [(3, "Vegetación baja", "#6f9a5e"), (4, "Vegetación media", "#4a7f40"), (5, "Vegetación alta", "#2c6430")]])
        rr = QgsPointCloudLayer3DRenderer(); rr.setSymbol(sym); rr.setMaximumScreenError(1.0); l.setRenderer3D(rr); return l
    fn = TFG + rf"\02_Datos_Originales\LiDAR_PNOA\B3D-15_PNOA_2024_AND_{tile}_H29_NPC02.LAZ"
    if not os.path.exists(fn): fn = RAIZ + rf"\INPUT\BOMBEROS\lidar\PNOA_2024_AND_{tile}_H29_NPC02.LAZ"
    pc = QgsPointCloudLayer(fn, n, "pdal"); sym = QgsClassificationPointCloud3DSymbol(); sym.setAttribute("Classification"); sym.setPointSize(3)
    sym.setCategoriesList([QgsPointCloudCategory(v, QColor(c), lab, True) for v, lab, c in [(3, "Vegetación baja", "#6f9a5e"), (4, "Vegetación media", "#4a7f40"), (5, "Vegetación alta", "#2c6430")]])
    rr = QgsPointCloudLayer3DRenderer(); rr.setSymbol(sym); rr.setMaximumScreenError(1.0); pc.setRenderer3D(rr); return añade(pc)
T29 = QgsCoordinateTransform(QgsCoordinateReferenceSystem("EPSG:25830"), QgsCoordinateReferenceSystem("EPSG:25829"), P)
def tiles(box):
    r = T29.transformBoundingBox(box); out = []
    for x in range(int(r.xMinimum() // 1000), int(r.xMaximum() // 1000) + 1):
        for y in range(int(r.yMinimum() // 1000) + 1, int(r.yMaximum() // 1000) + 2): out.append(f"{x}-{y}")
    return out
dem = capa("MDT 2 m (terreno 3D)") or añade(QgsRasterLayer(P3 + "/lidar/mdt_sevilla_H29_2m.tif", "MDT 2 m (terreno 3D)"))
# plano de alcance máximo de la escala (base a 3,3 m + 30 m a 75°)
pl = QgsVectorLayer("Polygon?crs=EPSG:25830", "Altura máxima de rescate de la autoescala (32,3 m)", "memory"); q = QgsFeature(); q.setGeometry(QgsGeometry.fromRect(ESC["remedios"][0])); pl.dataProvider().addFeatures([q])
s = QgsPolygon3DSymbol(); m = QgsPhongMaterialSettings(); m.setDiffuse(QColor("#e3a35e")); m.setAmbient(QColor("#e3a35e")); m.setOpacity(0.35); s.setMaterialSettings(m)
s.setAltitudeClamping(Qgis.AltitudeClamping.Relative); s.setOffset(3.3 + 30 * 0.9659); s.setExtrusionHeight(0.4); pl.setRenderer3D(QgsVectorLayer3DRenderer(s)); pl = añade(pl)
ab = capa("Abanico de escalas")
def ajustes(nombre):
    box, c, dist, pitch, head = ESC[nombre]; ls = [edificios3d("Edificios 3D " + nombre, box)] + [nube(t) for t in tiles(box)]
    if nombre == "pastora" and ab: ls.append(ab)
    if nombre == "remedios":
        base = ls[0]; HR = 3.3 + 30 * 0.9659
        top = QgsVectorLayer("MultiPolygon?crs=EPSG:25830&field=exceso:double", "Plantas por encima del alcance", "memory"); ff = []
        base.startEditing()
        for f in base.getFeatures():
            if f["altura"] > HR:
                q = QgsFeature(top.fields()); q.setGeometry(f.geometry()); q.setAttributes([f["altura"] - HR]); ff.append(q); base.changeAttributeValue(f.id(), 0, HR); base.changeAttributeValue(f.id(), 1, "base torre")
        base.commitChanges(); top.dataProvider().addFeatures(ff)
        s2 = QgsPolygon3DSymbol(); m2 = QgsPhongMaterialSettings(); m2.setDiffuse(QColor("#c0261b")); m2.setAmbient(QColor("#7a1510")); m2.setSpecular(QColor("#000000")); s2.setMaterialSettings(m2)
        s2.setAltitudeClamping(Qgis.AltitudeClamping.Terrain); s2.setOffset(HR); s2.setEdgesEnabled(True); s2.setEdgeColor(QColor("#5a120d")); s2.setEdgeWidth(0.5)
        dd = s2.dataDefinedProperties(); dd.setProperty(QgsAbstract3DSymbol.Property.ExtrusionHeight, QgsProperty.fromField("exceso")); s2.setDataDefinedProperties(dd)
        top.setRenderer3D(QgsVectorLayer3DRenderer(s2)); ls.append(añade(top))
    ms = Qgs3DMapSettings(); ms.setCrs(P.crs()); e = QgsRectangle(box); e.grow(300); ms.setExtent(e); ms.setOrigin(QgsVector3D(c[0], c[1], 0))
    ts = QgsDemTerrainSettings(); ts.setLayer(dem); ts.setResolution(64); ms.setTerrainSettings(ts); ms.setBackgroundColor(QColor("#ffffff")); ms.setLayers(ls)
    ms.setTransformContext(P.transformContext()); ms.setPathResolver(P.pathResolver()); ms.setMapThemeCollection(P.mapThemeCollection())
    lz = QgsDirectionalLightSettings(); lz.setDirection(QgsVector3D(-0.6, -1.0, -0.5)); lz.setIntensity(0.9); lp = QgsPointLightSettings(); lp.setPosition(QgsVector3D(0, 1500, 0)); lp.setIntensity(0.6); ms.setLightSources([lz, lp])
    pose = QgsCameraPose(); pose.setCenterPoint(QgsVector3D(0, 0, 14)); pose.setDistanceFromCenterPoint(dist); pose.setPitchAngle(pitch); pose.setHeadingAngle(head); return ms, pose
lay = nueva_composicion("Figura 3D escenas")
etiqueta(lay, "Tres situaciones en las que la autoescala no llega a la última planta, vistas con LiDAR PNOA 2024 (Sevilla)", 10, 8, 400, 9, 17, True)
etiqueta(lay, "Edificios de Catastro con la altura del LiDAR coloreados según el resultado del análisis; en verde, la vegetación de la nube de puntos", 10, 18, 400, 7, 12)
PAN = [("pastora", 10, 30, 196, 128, "Arbolado. Calle San Vicente de Paúl, núcleo residencial La Pastora (Triana). Cada línea es una posición de la autoescala hacia la ventana de la última planta: azul, pasillo libre; rojo, el pasillo atraviesa copas de árboles u otros elementos. En el edificio verde todas las posiciones quedan bloqueadas."),
       ("remedios", 214, 30, 196, 128, "Altura. Torres de 12 a 16 plantas en Los Remedios (entorno de la calle Virgen de la Antigua). En rojo intenso, la parte de cada torre que queda por encima de la altura máxima de rescate de una escala de 32 m de altura de trabajo (32,3 m sobre la calle: base a 3,3 m y 30 m útiles a 75°)."),
       ("casco", 10, 172, 196, 100, "Espacio. Casco Antiguo, barrio de la Alfalfa (entorno de la calle Celinda). En naranja, edificios sin ningún punto de calle con 5 m de anchura libre, sin obstáculos bajo 4,5 m y a la distancia que exige el CTE DB SI 5 para colocar el camión.")]
for nm, x, y, w, h, txt in PAN:
    ms, pose = ajustes(nm); it = QgsLayoutItem3DMap(lay); it.attemptMove(QgsLayoutPoint(x, y)); it.attemptResize(QgsLayoutSize(w, h)); it.setMapSettings(ms); it.setCameraPose(pose)
    it.setFrameEnabled(True); it.setFrameStrokeColor(QColor("#bdbdbd")); it.setFrameStrokeWidth(QgsLayoutMeasurement(0.2)); lay.addLayoutItem(it)
    etiqueta(lay, txt, x, y + h + 1, w, 13, 9.5, italic=True)
filas = [["Color del edificio", "Situación"], ["Gris verdoso", "La escala llega a la última planta"], ["Naranja", "Sin espacio para colocar la autoescala a distancia CTE"], ["Rojo", "Última planta por encima del alcance de la escala"], ["Verde", "Escala bloqueada por arbolado"], ["Morado", "Escala bloqueada por otros elementos"], ["Blanco", "Edificio de 9 m o menos de altura de evacuación, o sin uso residencial"]]
t_ = tabla(lay, filas, 214, 175, 196, 50, [40, 156], 9.5)
cc_ = t_.tableContents()
for r_ in cc_: r_[1].setHorizontalAlignment(Qt.AlignLeft)
t_.setTableContents(cc_)
etiqueta(lay, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG, 2024, ETRS89 UTM 29N), MDT de 2 m derivado del LiDAR (ETRS89 UTM 29N), Catastro INSPIRE de edificios (Dirección General del Catastro, 2026, ETRS89 UTM 30N) y Callejero Digital de Andalucía Unificado (IECA, 2026, ETRS89 UTM 30N). Proyección de la escena: ETRS89 UTM 30N.", 214, 266, 196, 20, 8, color="#444444")
P.write(); print("figura", exporta(lay, B + "/OUTPUT/mapas/figura_3d_escenas.png", 130))
