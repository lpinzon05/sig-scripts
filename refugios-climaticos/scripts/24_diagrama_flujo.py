# Paso 24: diagrama de flujo de la metodología (Times New Roman).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams.update({"font.family": "Times New Roman"})
B = RAIZ + r"\REFUGIOS_CLIMATICOS\OUTPUT\mapas\Figura11_diagrama_metodologia"
fig = plt.figure(figsize=(10.5, 7.2)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 105); ax.set_ylim(0, 72); ax.axis("off")
STY = {"dato": ("#f3f4f6", "#9ca3af"), "proc": ("#e8f0f5", "#7aa3bb"), "prod": ("#fbf3e6", "#d2a46a"), "res": ("#1f2937", "#1f2937")}
box = {}
def B_(k, x, y, w, h, txt, kind, fs=8.2, bold_first=True):
    fc, ec = STY[kind]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.8", fc=fc, ec=ec, lw=0.8))
    lines = txt.split("\n"); col = "white" if kind == "res" else "#111827"
    if kind == "res":
        ax.text(x + w / 2, y + h - 2.6, lines[0], ha="center", va="center", fontsize=fs + 1.2, color=col, fontweight="bold")
        ax.text(x + w / 2, y + (h - 3.5) / 2, "\n".join(lines[1:]), ha="center", va="center", fontsize=fs, color=col, linespacing=1.3)
    else:
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, color=col, linespacing=1.25)
    box[k] = (x, y, w, h)
def A(a, b, side_a="b", side_b="t", rad=0.0):
    xa, ya, wa, ha = box[a]; xb, yb, wb, hb = box[b]
    pa = {"b": (xa + wa / 2, ya - 0.3), "t": (xa + wa / 2, ya + ha + 0.3), "r": (xa + wa + 0.3, ya + ha / 2), "l": (xa - 0.3, ya + ha / 2)}[side_a]
    pb = {"b": (xb + wb / 2, yb - 0.3), "t": (xb + wb / 2, yb + hb + 0.3), "r": (xb + wb + 0.3, yb + hb / 2), "l": (xb - 0.3, yb + hb / 2)}[side_b]
    ax.add_patch(FancyArrowPatch(pa, pb, arrowstyle="-|>", mutation_scale=8, lw=0.7, color="#6b7280", connectionstyle=f"arc3,rad={rad}"))
# fila de fuentes
Y0 = 61; H0 = 8
B_("lid", 1, Y0, 15, H0, "LiDAR PNOA\nMDS 2 m (2015-2021)\ny 0,5 m (2024)", "dato")
B_("cat", 17.5, Y0, 12, H0, "Catastro\nINSPIRE\nedificios", "dato")
B_("c15", 31, Y0, 14, H0, "Cartografía 1:500\nGUMA: bordillos\ny árboles", "dato")
B_("cda", 46.5, Y0, 14, H0, "CDAU\ntramos de calle\ny portales", "dato")
B_("iec", 62, Y0, 14, H0, "IECA, malla 250 m\npoblación de 65+\ny pensión", "dato")
B_("mit", 77.5, Y0, 14, H0, "MITECO\n7 refugios\n(horario, aforo)", "dato")
B_("osm", 88.5, 23, 15.5, 7.5, "OSM\nedificios públicos\n(candidatos)", "dato")
# procesos
B_("som", 1, 47, 28, 9, "Sombra proyectada cada 2 h (9-21 h, 15/07)\nposición solar NOAA + cubierta\n(MDS normalizado > 2,5 m)", "proc")
B_("red", 31, 47, 29.5, 9, "Red peatonal: corrección topológica\n(19.760 tramos) y aceras como\nfranja de 2 m desde el bordillo", "proc")
B_("pob", 62, 47, 14, 9, "Población de 65+\nrepartida por\nportales", "proc")
B_("fso", 10, 34, 40, 8, "Fracción de cada tramo al sol (f_sol, 9-21 h)\ncalibrada de 2 m a 0,5 m", "prod")
B_("cos", 10, 23, 40, 7.5, "Coste térmico del tramo\nt = L / v · (1 + (β − 1) · f_sol);  β = 1,16;  v = 1,0 m/s", "prod")
B_("dij", 55, 23, 30, 7.5, "Dijkstra multiorigen desde los\nrefugios abiertos a cada hora", "proc")
# resultados
B_("ep", 1, 2, 33, 14, "Ex-post\nisócronas térmicas (Mapa 1), tiempo al refugio (2),\nsecuencia horaria (3), equidad por pensión (6),\nárea de servicio y carga (7), modelo de Huff", "res", fs=7.8)
B_("ea", 36, 2, 31, 14, "Ex-ante\nnuevos refugios por cobertura máxima\n(Mapa 4) y calles para arbolar\npor flujo de recorridos (Mapa 5)", "res", fs=7.8)
B_("se", 69, 2, 35, 14, "Validación y detalle\nsensibilidad a β y v (Figura 9),\nbuffer frente a red, figuras 2,5D\nde la sombra (Figuras 8 y 10)", "res", fs=7.8)
for a, b in [("lid", "som"), ("cat", "som"), ("c15", "red"), ("cda", "red"), ("cda", "pob"), ("iec", "pob"), ("som", "fso"), ("red", "fso"), ("fso", "cos"), ("cos", "dij"), ("pob", "dij"), ("dij", "ep"), ("dij", "ea"), ("dij", "se")]:
    sa, sb = ("r", "l") if (a, b) == ("cos", "dij") else ("b", "t")
    A(a, b, sa, sb)
ax.add_patch(FancyArrowPatch((84.5, Y0 - 0.3), (80, 30.8), arrowstyle="-|>", mutation_scale=8, lw=0.7, color="#6b7280"))
A("osm", "ea", "b", "t", rad=-0.1)
# leyenda
for i, (k, t) in enumerate([("dato", "Fuente"), ("proc", "Proceso"), ("prod", "Producto intermedio"), ("res", "Resultado")]):
    fc, ec = STY[k]; ax.add_patch(FancyBboxPatch((89, 44 - i * 3.0), 3, 2, boxstyle="round,pad=0.1,rounding_size=0.3", fc=fc, ec=ec, lw=0.7))
    ax.text(93.5, 45 - i * 3.0, t, va="center", fontsize=8)
fig.savefig(B + ".png", dpi=300); fig.savefig(B + ".pdf")
print("ok")
