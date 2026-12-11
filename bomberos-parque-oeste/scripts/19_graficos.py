# Gráficos del trabajo de bomberos: validación de alturas (LiDAR frente a Catastro) y sensibilidad de la ubicación del Parque Oeste.
# Se ejecuta fuera de QGIS con Python, geopandas y matplotlib:  python 19_graficos.py  [carpeta BOMBEROS]
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import sys, os, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
B = sys.argv[1] if len(sys.argv) > 1 else RAIZ + r"\BOMBEROS"; R = os.path.join(B, "OUTPUT", "resultados"); M = os.path.join(B, "OUTPUT", "mapas")
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"], "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#555555", "axes.labelcolor": "#222222", "xtick.color": "#444444", "ytick.color": "#444444", "axes.titleweight": "bold", "axes.titlesize": 11})
coma = lambda v, n=1: f"{v:.{n}f}".replace(".", ",")
mil = lambda v: f"{round(v):,}".replace(",", ".")
banda = lambda h: pd.cut(h, [-1e9, 9, 15, 20, 1e9], labels=False)
# ---------------- Figura A: validación de alturas
P = gpd.read_file(os.path.join(R, "partes_catastro_alturas.gpkg"), columns=["numberOfFloorsAboveGround", "h_count", "h_median"], ignore_geometry=True)
P = P[(P.h_count >= 4) & P.h_median.notna() & (P.numberOfFloorsAboveGround > 0)]
E = gpd.read_file(os.path.join(R, "escala_3d_edificios.gpkg"), ignore_geometry=True)
A = gpd.read_file(os.path.join(R, "edificios_alturas.gpkg"), columns=["localId", "h_evac"], ignore_geometry=True)
m = E.merge(A, left_on="refcat", right_on="localId", suffixes=("_cat", "_lid")); m = m[m.h_evac_lid.notna()]
d = m.h_evac_lid - m.h_evac_cat; med = d.median(); mad = 1.4826 * np.median(np.abs(d - med)); igual = (banda(m.h_evac_lid) == banda(m.h_evac_cat)).mean() * 100
fig, ax = plt.subplots(1, 2, figsize=(11.7, 4.9), gridspec_kw={"width_ratios": [1.25, 1]})
pl = list(range(1, 16)); datos = [P.h_median[P.numberOfFloorsAboveGround == k].values for k in pl]
bp = ax[0].boxplot(datos, positions=pl, widths=0.6, showfliers=False, patch_artist=True, medianprops={"color": "#b3261e", "lw": 1.4}, whiskerprops={"color": "#777777"}, capprops={"color": "#777777"})
for b in bp["boxes"]: b.set(facecolor="#d7dde2", edgecolor="#777777")
ax[0].plot([0.5, 15.5], [1.5, 46.5], color="#1f5fa8", lw=1, ls="--", label="3 m por planta")
ax[0].set_xlabel("Plantas sobre rasante según el Catastro"); ax[0].set_ylabel("Altura LiDAR de la cubierta (m, mediana en la huella)")
ax[0].set_title("a) Altura LiDAR de cada parte de edificio según su número de plantas", loc="left"); ax[0].legend(frameon=False, loc="upper left")
r49 = (P.h_median / P.numberOfFloorsAboveGround)[(P.numberOfFloorsAboveGround >= 4) & (P.numberOfFloorsAboveGround <= 9)].median()
ax[0].text(15.3, 1, f"{mil(len(P))} partes de edificio con al menos 4 píxeles LiDAR.\nEntre 4 y 9 plantas: {coma(r49, 2)} m por planta (mediana).", ha="right", va="bottom", fontsize=8.5, color="#444444")
hb = ax[1].hexbin(m.h_evac_cat, m.h_evac_lid, gridsize=34, extent=(9, 45, 0, 45), mincnt=1, cmap="Greys", bins="log", linewidths=0.2)
ax[1].plot([0, 45], [0, 45], color="#1f5fa8", lw=1, ls="--")
for v in (15, 20): ax[1].axvline(v, color="#d9892b", lw=0.7, ls=":"); ax[1].axhline(v, color="#d9892b", lw=0.7, ls=":")
ax[1].set_xlim(9, 45); ax[1].set_ylim(0, 45)
ax[1].set_xlabel("Altura de evacuación según el Catastro, (plantas − 1) × 3 m"); ax[1].set_ylabel("Altura de evacuación según el LiDAR, cubierta − 3 m")
ax[1].set_title("b) Edificios analizados (más de 9 m según el Catastro)", loc="left")
ax[1].text(44, 1, f"{mil(len(m))} edificios. Diferencia mediana LiDAR − Catastro: {coma(med).replace('-', '−')} m;\ndesviación robusta: {coma(mad)} m. Misma banda del CTE: {coma(igual)} %.\nLíneas naranjas: límites de banda del CTE (15 y 20 m).", ha="right", va="bottom", fontsize=8.5, color="#444444")
fig.suptitle("Las alturas del LiDAR y las plantas del Catastro coinciden en la banda del Código Técnico en la mayoría de los edificios altos", x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.text(0.01, 0.01, "Elaboración propia con datos de LiDAR PNOA 2024 (CNIG; MDS normalizado de 2 m) y Catastro INSPIRE, partes de edificio (Dirección General del Catastro, 2026).", fontsize=8, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 0.95)); fig.savefig(os.path.join(M, "grafico_validacion_alturas.png"), dpi=300); fig.savefig(os.path.join(M, "grafico_validacion_alturas.pdf")); plt.close(fig)
print("validación", len(P), len(m), round(med, 2), round(mad, 2), round(igual, 1), round(r49, 2))
# ---------------- Figura B: sensibilidad a la velocidad y al tiempo de salida
S = gpd.read_file(os.path.join(R, "edificios_escenarios.gpkg"), layer="escenarios", ignore_geometry=True)
def tiempo(dist, V, SAL):
    dist = np.asarray(dist, float); t = (np.minimum(dist, 1e7) / (V / 3.6) + SAL) / 60; return np.where(dist >= 1e8, 30.0, t)
SUP = [(22.0, 60), (22.5, 0), (27.1, 60), (30.1, 90), (32.0, 60)]
SIT = [("base", "Sin Parque Oeste", "#9a9a9a", "o"), ("gordales", "Los Gordales", "#b3261e", "*"), ("charco", "Charco de la Pava", "#2b7bba", "s"), ("esperanza", "Esperanza de Triana (sin suelo)", "#e3957a", "D"), ("tablada", "Puerto-Tablada", "#3f7d3a", "^")]
w = S.pob.values; o = (S.oeste == 1).values; filas = []
for V, SAL in SUP:
    for k, *_ in SIT:
        t = tiempo(S["dA_" + k], V, SAL); filas.append({"V": V, "SAL": SAL, "sitio": k, "ciudad": (t * w).sum() / w.sum(), "oeste": (t[o] * w[o]).sum() / w[o].sum(), "p6": w[t <= 6].sum()})
F = pd.DataFrame(filas); F.to_csv(os.path.join(R, "sensibilidad_velocidad.csv"), index=False, sep=";", decimal=",")
fig, ax = plt.subplots(1, 2, figsize=(11.7, 4.6)); xs = np.arange(len(SUP)); lab = [f"{coma(V)} km/h\n{SAL} s de salida" for V, SAL in SUP]
for j, (col, tit) in enumerate([("ciudad", "a) Tiempo medio de llegada, toda la ciudad"), ("oeste", "b) Tiempo medio de llegada, Triana y Los Remedios")]):
    for k, nom, c, mk in SIT:
        y = F[F.sitio == k][col].values; ax[j].plot(xs, y, color=c, marker=mk, ms=9 if mk == "*" else 6, lw=0, label=nom)
    ax[j].set_xticks(xs); ax[j].set_xticklabels(lab, fontsize=8.5); ax[j].set_ylabel("Minutos (media ponderada por población)"); ax[j].set_title(tit, loc="left")
    ax[j].axvline(2, color="#cccccc", lw=6, zorder=0, alpha=0.5)
ax[1].text(2, ax[1].get_ylim()[1], "caso base", ha="center", va="top", fontsize=8, color="#666666")
fig.legend(*ax[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.925))
fig.suptitle("Los Gordales y Charco de la Pava bajan el tiempo de llegada al oeste a unos 4 minutos con cualquier velocidad y tiempo de salida", x=0.01, ha="left", fontsize=13, fontweight="bold")
fig.text(0.01, 0.01, "Primera salida por la red viaria. El caso base (27,1 km/h y 60 s) está calibrado para que la media de la ciudad sea de 6 minutos (CSIF, 2026). Elaboración propia con el Callejero Digital\nde Andalucía Unificado (IECA, 2026) y la malla de población (IECA, 2024). Los supuestos se ordenan de más lento a más rápido.", fontsize=8, color="#555555")
fig.tight_layout(rect=(0, 0.06, 1, 0.88)); fig.savefig(os.path.join(M, "grafico_sensibilidad_velocidad.png"), dpi=300); fig.savefig(os.path.join(M, "grafico_sensibilidad_velocidad.pdf")); plt.close(fig)
print(F.round(2).to_string())
