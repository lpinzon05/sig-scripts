"""12 - Lamina de evacuacion (estilo atlas). Uso: python 12_lamina_evacuacion.py <MONTMELO_GEMELO> <evacuacion.gpkg> <telemetria csv> <salida>"""
import sys, os, numpy as np, pandas as pd, geopandas as gpd, rasterio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas import *
from matplotlib.colors import LightSource
B, EV, CSV, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2], sys.argv[3], sys.argv[4].rstrip('/') + '/'
base = os.path.dirname(EV) + '/'
tel = pd.read_csv(CSV); tel = tel[(tel.t_s >= 0) & (tel.t_s <= 75.743)]; XY = tel[['x_25831', 'y_25831']].values; XY = np.vstack([XY, XY[:1]])
EXT = (436950, 438900, 4599950, 4603050)
with rasterio.open(B + 'datos/raster/mds_2m_zona.tif') as r: m = r.read(1).astype(float)
m[m == -9999] = np.nan; m = np.where(np.isnan(m), np.nanmean(m), m)
hs = LightSource(315, 40).hillshade(m, vert_exag=1.5, dx=2, dy=2)
C = gpd.read_file(EV, layer='carga_red'); D = gpd.read_file(EV, layer='destinos'); PU = gpd.read_file(EV, layer='puertas'); R = gpd.read_file(EV, layer='rutas')
gr = gpd.read_file(B + 'resultados/recinto.gpkg', layer='gradas'); ap = gpd.read_file(B + 'resultados/recinto.gpkg', layer='aparcamientos')
E = pd.read_csv(base + 'evacuacion_escenarios.csv'); T = pd.read_csv(base + 'evacuacion_tiempos.csv')

fig, ax, xp = lamina('¿Cuánto se tarda en vaciar Montmeló?', 'Recorridos a pie de 125.902 personas hacia el tren y las lanzaderas al acabar la carrera (escenario B: 30 % en tren)', frac_mapa=.6)
ax.imshow(.38 + .62 * hs, cmap='Greys_r', vmin=0, vmax=1, extent=(436000, 439000, 4600000, 4604000), zorder=0)
ap.plot(ax=ax, color='#c9d7e6', edgecolor=AZUL, lw=.4, zorder=1)
for _, a in ap[ap.area > 6000].iterrows():
    p = a.geometry.representative_point()
    if not (EXT[0] < p.x < EXT[1] and EXT[2] < p.y < EXT[3]): continue
    ax.text(p.x, p.y, 'P', fontsize=7, color=AZUL, ha='center', va='center', fontweight='bold', zorder=2)
gr.plot(ax=ax, color='#d8b48a', edgecolor=SEPIA, lw=.5, zorder=2)
trazada(ax, XY, 1.2)
cb = [300, 1000, 5000, 15000, 40000]; cw = [.8, 1.8, 3.4, 5.6]; cc = ['#e8a27c', '#d0603a', '#a61e22', '#6b0f12']
for i in range(4):
    q = C[(C.personas >= cb[i]) & (C.personas < cb[i + 1])]
    q.plot(ax=ax, color='white', lw=cw[i] + 1.6, zorder=3 + i * .1, capstyle='round')
    q.plot(ax=ax, color=cc[i], lw=cw[i], zorder=3.05 + i * .1, capstyle='round')
st = D[D.modo.str.startswith('tren')]; la = D[D.modo == 'lanzadera']
for _, s in st.iterrows():
    if EXT[0] < s.geometry.x < EXT[1] and EXT[2] < s.geometry.y < EXT[3]:
        ax.add_patch(Rectangle((s.geometry.x - 28, s.geometry.y - 28), 56, 56, fc=ROJO, ec='white', lw=1.2, zorder=9))
        ax.text(s.geometry.x, s.geometry.y, 'R', color='white', fontsize=9, ha='center', va='center', fontweight='bold', zorder=10)
        ax.annotate('Estación de Rodalies\nde Montmeló\nR2 · R2 Nord · R8 · R11', (s.geometry.x, s.geometry.y), xytext=(42, 14), textcoords='offset points', fontsize=8.5, va='center', arrowprops=dict(arrowstyle='-', lw=.6, color=TINTA), zorder=10, path_effects=HALO)
ax.annotate('← Estación de Parets del Vallès (R3),\na 1,6 km al oeste', (EXT[0] + 25, 4600770), xytext=(0, 0), textcoords='offset points', fontsize=8, style='italic', zorder=10, path_effects=HALO, va='center')
ax.scatter(la.geometry.x, la.geometry.y, marker='^', s=110, c=AZUL, edgecolor='white', lw=1, zorder=9)
for _, s in la.iterrows():
    ax.annotate('Lanzadera', (s.geometry.x, s.geometry.y), xytext=(9, -12), textcoords='offset points', fontsize=8, color=AZUL, zorder=10, path_effects=HALO)
carga_p = R.groupby('puerta').personas.sum()
for _, p in PU.iterrows():
    aprox = 'aprox' in p.precision
    ax.scatter(p.geometry.x, p.geometry.y, s=190, c='white', edgecolor=TINTA, lw=1.1, linestyle='--' if aprox else '-', zorder=11)
    ax.text(p.geometry.x, p.geometry.y, p.nombre.split()[-1], fontsize=8.5, ha='center', va='center', zorder=12, fontweight='bold')
marco_utm(ax, EXT, paso=500); norte(ax, .1, .95); escala(ax, 437700, 4600060, (0, 250, 500, 1000), alto=22)
ax.text(437900, 4602980, 'CIRCUITO', fontsize=10, style='italic', color=SEPIA, ha='center', path_effects=HALO, zorder=10)
ax.text(437350, 4600350, 'MONTMELÓ', fontsize=11, ha='center', path_effects=HALO, zorder=10)
# --- panel
y = leyenda_clases(fig, xp, .77, [], 'Personas que pasan por cada calle')
for i in range(4):
    yy = y - (i + 1) * .026 + .011
    fig.add_artist(plt.Line2D([xp, xp + .03], [yy, yy], transform=fig.transFigure, color=cc[i], lw=cw[i] * 1.3, solid_capstyle='butt'))
    fig.text(xp + .04, yy, f"{cb[i]:,} – {cb[i+1]:,}".replace(',', '.'), fontsize=9.5, va='center')
yy0 = y - .135
sim = [('R', ROJO, 's', 'Estación de Rodalies'), ('', AZUL, '^', 'Parada de lanzadera gratuita'), ('1', 'white', 'o', 'Puerta del recinto (discontinua: aproximada)'),
       ('', '#d8b48a', 's', 'Grada'), ('P', '#c9d7e6', 's', 'Aparcamiento (OpenStreetMap)')]
for k, (t, c, mk, lab) in enumerate(sim):
    yy = yy0 - k * .025
    fig.add_artist(plt.Line2D([xp + .012], [yy], transform=fig.transFigure, marker=mk, ms=11, mfc=c, mec=TINTA if c == 'white' else 'white', ls=''))
    fig.text(xp + .012, yy, t, fontsize=7, ha='center', va='center', color='white' if c in (ROJO,) else TINTA, fontweight='bold')
    fig.text(xp + .035, yy, lab, fontsize=9.5, va='center')
# tabla tiempos a pie
yt = yy0 - .15; fig.text(xp, yt, 'Tiempo a pie (1 m/s)', fontsize=10.5, fontweight='bold')
fig.text(xp + .22, yt, 'media', fontsize=9, ha='right', style='italic'); fig.text(xp + .29, yt, 'máximo', fontsize=9, ha='right', style='italic')
nom = {'tren_a_pie': 'Hasta la estación de Montmeló', 'lanzadera': 'Hasta una lanzadera', 'coche': 'Hasta el aparcamiento', 'tren_parets': 'Hasta la estación de Parets'}
for k, md in enumerate(['tren_a_pie', 'lanzadera', 'coche', 'tren_parets']):
    t = T[T.modo == md]; mm = np.average(t.min_a_pie, weights=t.personas); yy = yt - .021 * (k + 1)
    fig.text(xp, yy, nom[md], fontsize=9.3); fig.text(xp + .22, yy, f'{mm:.0f} min', fontsize=9.3, ha='right'); fig.text(xp + .29, yy, f'{t.min_a_pie.max():.0f} min', fontsize=9.3, ha='right')
ye = yt - .13; fig.text(xp, ye, 'Hasta que sale la última persona', fontsize=10.5, fontweight='bold')
for k, r in E.iterrows():
    yy = ye - .021 * (k + 1); txt = r.escenario.replace(' · ', ': ')
    fig.text(xp, yy, f'Escenario {txt}', fontsize=9.3, color=ROJO if r.escenario.startswith('B') else TINTA)
    fig.text(xp + .29, yy, f'{r.vaciado_h:.1f} h'.replace('.', ','), fontsize=9.3, ha='right', fontweight='bold' if r.escenario.startswith('B') else 'normal')
texto(fig, xp, ye - .09, 'El cuello de botella es la salida en coche: unos 25.000 vehículos para unas 8.800 plazas cartografiadas. '
      'Las capacidades del tren, las lanzaderas y las salidas de vehículos son supuestos (no se publican): el resultado es un orden de magnitud.', size=8.9, ancho=66)
fuentes(fig, xp, 'Método: red peatonal de OpenStreetMap; cada persona sale por la puerta que le da el camino más corto hasta su destino (Dijkstra). Aforo: 0,5 m² por asiento en gradas y el resto repartido en 27 zonas de pie. '
        'Puertas: plano oficial del circuito (2022) georreferenciado (error ~20 m) y nodos de OSM.\nFuentes: asistencia del domingo, Circuit de Barcelona-Catalunya (2025); estaciones, Rodalies de Catalunya; relieve, LiDAR ICGC (2021); trazada, OpenF1; red, gradas y aparcamientos, © colaboradores de OpenStreetMap.')
fig.savefig(OUT + 'lamina_0_evacuacion.png', dpi=220); print('ok')
