# Ordena el panel de capas para la entrega: un grupo y un tema de mapa por composición, más Figura 3D, Análisis intermedio y Base cartográfica.
# Borra las copias de capas que ya no usa ninguna composición cuando hay otra capa con el mismo nombre. Guarda el proyecto con rutas relativas.
# Ejecutar dentro de QGIS: exec(open(r"%SIG_RAIZ%\BOMBEROS\scripts\21_ordenar_proyecto.py", encoding="utf-8").read())
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
from qgis.core import *
from qgis.utils import iface
from collections import defaultdict
P = QgsProject.instance(); root = P.layerTreeRoot()
LG = [("Mapa 1 Alcance autoescala 3D", "Mapa 1. Alcance de la autoescala en 3D"), ("Mapa 2 Parque Oeste", "Mapa 2. Parque de Bomberos Oeste en Los Gordales"),
      ("Mapa 3 Equidad", "Mapa 3. Equidad por renta"), ("Mapa 4 Prioridad de rescate", "Mapa 4. Prioridad de rescate"),
      ("Mapa 5 Arbolado y obstáculos", "Mapa 5. Arbolado y gálibo"), ("Mapa 6 Escala de 42 m", "Mapa 6. Autoescala de 42 m"),
      ("Mapa 7 Edificios antiguos con mayores", "Mapa 7. Edificios antiguos y mayores"), ("Mapa 8 Areas de influencia", "Mapa 8. Áreas de influencia y centro medio")]
FIG = "Figura 3D. Escenas"; BASE = "Base cartográfica"; INT = "Análisis intermedio"; ALT = "Alternativas estudiadas"
uses = defaultdict(set)
for lo, g in LG:
    L = P.layoutManager().layoutByName(lo)
    if not L: continue
    for it in L.items():
        if isinstance(it, QgsLayoutItemMap):
            for l in it.layers(): uses[l.id()].add(g)
# copias huérfanas con el mismo nombre que otra capa
byname = defaultdict(list)
for l in P.mapLayers().values(): byname[l.name()].append(l)
for nm, ls in byname.items():
    if len(ls) > 1 and any(l.id() in uses for l in ls):
        for l in ls:
            if l.id() not in uses: P.removeMapLayer(l.id())
fig_ids = set()
g = root.findGroup(FIG)
if g: fig_ids = {n.layerId() for n in g.findLayers()}
for n in root.findLayers():
    if n.name() in ("Abanico de escalas", "Plantas por encima del alcance") or n.name().startswith("Edificios 3D"): fig_ids.add(n.layerId())
def destino(n):
    lid, nm = n.layerId(), n.name()
    if lid in fig_ids: return FIG
    if nm in ("Agua", "Resto de la edificación", "Ortofoto PNOA (IGN)"): return BASE
    if "Esperanza de Triana" in nm or nm.startswith("Parcelas candidatas"): return ALT
    if nm == "Prioridad de rescate con el Parque Oeste": return "Mapa 4. Prioridad de rescate"
    gs = uses.get(lid)
    if gs: return sorted(gs)[0] if len(gs) == 1 else BASE
    return INT
plan = [(n, destino(n)) for n in root.findLayers()]
orden = [g for _, g in LG] + [FIG, INT, BASE]
nuevos = {g: root.insertGroup(i, g + " ·n") for i, g in enumerate(orden)}
nuevos[ALT] = nuevos["Mapa 2. Parque de Bomberos Oeste en Los Gordales"].addGroup(ALT + " ·n")
for n, d in plan:
    c = n.clone(); nuevos[d].addChildNode(c); n.parent().removeChildNode(n)
for c in list(root.children()):
    if isinstance(c, QgsLayerTreeGroup) and not c.name().endswith(" ·n"): root.removeChildNode(c)
for d, gnode in nuevos.items(): gnode.setName(d)
alt = nuevos[ALT]; par = alt.parent(); cl = alt.clone(); par.addChildNode(cl); par.removeChildNode(alt)
base = root.findGroup(BASE)
for n in list(base.children()):
    if n.name() == "Ortofoto PNOA (IGN)": c = n.clone(); base.addChildNode(c); base.removeChildNode(n)
for gnode in root.findGroups(True):
    if not gnode.children(): gnode.parent().removeChildNode(gnode)
# temas de mapa
mtc = P.mapThemeCollection(); model = iface.layerTreeView().layerTreeModel()
for t in list(mtc.mapThemes()): mtc.removeMapTheme(t)
def todo(v):
    for n in root.findLayers(): n.setItemVisibilityChecked(v)
    for gg in root.findGroups(True): gg.setItemVisibilityChecked(v)
for lo, g in LG:
    L = P.layoutManager().layoutByName(lo)
    if not L: continue
    todo(False); ids = set()
    for it in L.items():
        if isinstance(it, QgsLayoutItemMap): ids |= {l.id() for l in it.layers()}
    for n in root.findLayers():
        if n.layerId() in ids: n.setItemVisibilityCheckedParentRecursive(True)
    mtc.insert(g, QgsMapThemeCollection.createThemeFromCurrentState(root, model))
todo(False); mtc.applyTheme(LG[1][1], root, model)
for gg in root.children():
    if isinstance(gg, QgsLayerTreeGroup): gg.setExpanded(gg.name() == LG[1][1])
P.setFilePathStorage(Qgis.FilePathType.Relative)
for gg in root.children(): print(gg.name(), len(gg.findLayers()) if isinstance(gg, QgsLayerTreeGroup) else "")
print("guardado", P.write())
