# Paso 20: render 3D fuera de la sesión de QGIS (proceso aparte). Entorno de la Fundación Biodiversidad a las 17:00.
# Terreno: MDT 2 m; textura: sombra en el suelo (LiDAR 0,5 m) y fracción de cada tramo al sol; edificios de Catastro
# extruidos con la altura del LiDAR; árboles de la cartografía 1:500. Luz direccional con la posición del sol a las 17:00.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import sys, math, traceback
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QMatrix4x4
from qgis.PyQt.QtCore import QSize
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
app = QgsApplication([], True); app.initQgis()
from qgis._3d import *
B = RAIZ + r"/REFUGIOS_CLIMATICOS"; GP = B + "/OUTPUT/resultados/escena3d_17h.gpkg"; OUT = B + "/OUTPUT/mapas/"
log = open(B + "/scripts/20_log.txt", "w", encoding="utf-8")
def L(*a): log.write(" ".join(map(str, a)) + "\n"); log.flush()
try:
    P = QgsProject.instance(); crs = QgsCoordinateReferenceSystem("EPSG:25830"); P.setCrs(crs)
    ref = QgsVectorLayer(B + "/../INPUT/REFUGIOS/refugios_actuales.gpkg", "ref", "ogr"); ref.setSubsetString('"id" = 5')
    ps = QgsPoint3DSymbol(); ps.setShape(Qgis.Point3DShape.Billboard)
    ps.setBillboardSymbol(QgsMarkerSymbol.createSimple({'name': 'star', 'color': '#1f2937', 'outline_color': '#ffffff', 'outline_width': '0.8', 'size': '12'}))
    ps.setAltitudeClamping(Qgis.AltitudeClamping.Relative); m = QMatrix4x4(); m.translate(0, 0, 38); ps.setTransform(m)
    ref.setRenderer3D(QgsVectorLayer3DRenderer(ps))
    arb = QgsVectorLayer(GP + "|layername=arboles", "arb", "ogr")
    ts = QgsPoint3DSymbol(); ts.setShape(Qgis.Point3DShape.Sphere); ts.setShapeProperties({'radius': 2.8})
    mt = QgsPhongMaterialSettings(); mt.setAmbient(QColor('#55804a')); mt.setDiffuse(QColor('#86ad73')); mt.setSpecular(QColor('#111111')); ts.setMaterialSettings(mt)
    ts.setAltitudeClamping(Qgis.AltitudeClamping.Relative); m = QMatrix4x4(); m.translate(0, 0, 7); ts.setTransform(m)
    arb.setRenderer3D(QgsVectorLayer3DRenderer(ts))
    edi = QgsVectorLayer(GP + "|layername=edificios", "edi", "ogr")
    es = QgsPolygon3DSymbol(); es.setAltitudeClamping(Qgis.AltitudeClamping.Relative); es.setExtrusionHeight(10)
    dd = es.dataDefinedProperties(); dd.setProperty(QgsAbstract3DSymbol.Property.ExtrusionHeight, QgsProperty.fromField('altura')); es.setDataDefinedProperties(dd)
    me = QgsPhongMaterialSettings(); me.setAmbient(QColor('#8f897f')); me.setDiffuse(QColor('#eeeae3')); me.setSpecular(QColor('#0a0a0a')); es.setMaterialSettings(me)
    es.setEdgesEnabled(True); es.setEdgeColor(QColor('#8d877d')); es.setEdgeWidth(0.8)
    edi.setRenderer3D(QgsVectorLayer3DRenderer(es))
    tr = QgsVectorLayer(GP + "|layername=tramos", "tr", "ogr")
    cls = [(0, 0.2, '#9fc3d4'), (0.2, 0.5, '#f2d08b'), (0.5, 0.8, '#ee9f5c'), (0.8, 1.0001, '#cf4f2c')]
    tr.setRenderer(QgsGraduatedSymbolRenderer('f_sol_17', [QgsRendererRange(a, b, QgsFillSymbol.createSimple({'color': c, 'outline_style': 'no'}), '') for a, b, c in cls]))
    sh = QgsRasterLayer(B + "/OUTPUT/resultados/escena3d_sombra17.tif", "sh")
    sh.setRenderer(QgsPalettedRasterRenderer(sh.dataProvider(), 1, [QgsPalettedRasterRenderer.Class(0, QColor('#f5efe4'), 'sol'), QgsPalettedRasterRenderer.Class(1, QColor('#b4b9c1'), 'sombra')]))
    dem = QgsRasterLayer(B + "/OUTPUT/resultados/escena3d_mdt.tif", "dem")
    for l in (ref, arb, edi, tr, sh, dem): P.addMapLayer(l)
    L("capas", [l.isValid() for l in (ref, arb, edi, tr, sh, dem)])
    S = Qgs3DMapSettings(); S.setCrs(crs)
    ext = QgsRectangle(234620, 4141320, 235680, 4142280)
    if hasattr(S, "setExtent"): S.setExtent(ext)
    S.setOrigin(QgsVector3D(ext.center().x(), ext.center().y(), 0))
    S.setLayers([ref, arb, edi, tr, sh])
    import qgis._3d as q3
    L("3d api", [n for n in dir(q3) if 'Terrain' in n])
    if hasattr(q3, "QgsDemTerrainSettings") and hasattr(S, "setTerrainSettings"):
        tsett = q3.QgsDemTerrainSettings(); tsett.setLayer(dem); tsett.setResolution(64); S.setTerrainSettings(tsett)
    else:
        gen = q3.QgsDemTerrainGenerator(); gen.setCrs(crs, P.transformContext()); gen.setLayer(dem); gen.setResolution(64); S.setTerrainGenerator(gen)
    S.setBackgroundColor(QColor('#ffffff'))
    alt, az = math.radians(54), math.radians(245)
    sun = QgsVector3D(math.sin(az) * math.cos(alt), math.cos(az) * math.cos(alt), math.sin(alt))
    dl = QgsDirectionalLightSettings(); dl.setDirection(QgsVector3D(-sun.x(), -sun.y(), -sun.z())); dl.setIntensity(0.9)
    S.setLightSources([dl])
    if hasattr(S, "setOutputDpi"): S.setOutputDpi(150)
    views = [("sureste", 140, 52, 760), ("este", 95, 50, 760), ("sur", 180, 55, 760)]
    import qgis._3d as q3
    for nm, head, pitch, dist in views:
        lay = QgsPrintLayout(P); lay.initializeDefaults()
        pg = lay.pageCollection().page(0); pg.setPageSize(QgsLayoutSize(240, 170))
        it = q3.QgsLayoutItem3DMap(lay); lay.addLayoutItem(it)
        it.attemptMove(QgsLayoutPoint(0, 0)); it.attemptResize(QgsLayoutSize(240, 170))
        it.setMapSettings(S.clone() if hasattr(S, "clone") else Qgs3DMapSettings(S))
        cp = q3.QgsCameraPose(); cp.setCenterPoint(QgsVector3D(235163 - ext.center().x(), 4141802 - ext.center().y(), 10))
        cp.setDistanceFromCenterPoint(dist); cp.setPitchAngle(pitch); cp.setHeadingAngle(head); it.setCameraPose(cp)
        ex = QgsLayoutExporter(lay); st = QgsLayoutExporter.ImageExportSettings(); st.dpi = 150
        r = ex.exportToImage(OUT + f"_prev3d_{nm}.png", st); L(nm, r)
except Exception:
    L(traceback.format_exc())
log.close(); app.exitQgis()
