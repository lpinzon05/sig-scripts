"""11 - Laminas finales (estilo atlas) de los analisis 07-10.
Uso: python 11_mapas_atlas.py <MONTMELO_GEMELO> <carpeta resultados analisis> <telemetria_PIA_v61_25831.csv> <salida>"""
import sys, os, numpy as np, pandas as pd, geopandas as gpd, rasterio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas import *
from matplotlib.colors import ListedColormap, BoundaryNorm, LightSource
from pyproj import Transformer
B, R, CSV, OUT = [a.rstrip('/') + '/' for a in sys.argv[1:3]] + [sys.argv[3], sys.argv[4].rstrip('/') + '/']
EXT = (437400, 438800, 4601450, 4602950)
tel = pd.read_csv(CSV); tel = tel[(tel.t_s >= 0) & (tel.t_s <= 75.743)]; XY = tel[['x_25831', 'y_25831']].values
XY = np.vstack([XY, XY[:1]])
DPI = 220
def etiqueta(ax, x, y, s, dx=14, dy=8, size=9, ha='left'):
    ax.annotate(s, (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=size, ha=ha, zorder=15,
                path_effects=HALO, arrowprops=dict(arrowstyle='-', lw=.6, color=TINTA, shrinkA=0, shrinkB=2))
corto = lambda n: n.replace('Graderia principal', 'Gradería principal').replace('Tribuna ', 'Tribuna ')

# ------------------------------------------------------------------ 1 SOL
f = gpd.read_file(R + 'sol_sombra_gradas.gpkg'); g = pd.read_csv(R + 'sol_sombra_por_grada.csv').set_index('grada')
sp = pd.read_csv(R + 'posicion_solar_1jun2025.csv')
fig, ax, xp = lamina('Sol en las gradas el día de carrera', 'Circuito de Montmeló · Gran Premio del 1 de junio de 2025, 15:00–16:30 h')
ortofoto(ax, B)
bins = [-1, 1, 85, 95, 98, 100.1]; cols = ['#6d8fb3', '#f6d58e', '#efa04a', '#d9622b', ROJO]
cl = ['Bajo cubierta (sombra)', '< 85 % del tiempo al sol', '85–95 %', '95–98 %', '98–100 %']
f['c'] = pd.cut(f.pct_sol_carrera, bins, labels=False)
for i in range(5): f[f.c == i].plot(ax=ax, color=cols[i], edgecolor='none', zorder=4)
f.dissolve('grada').boundary.plot(ax=ax, color=TINTA, lw=.5, zorder=5)
trazada(ax, XY)
pos = {'Graderia principal': (-30, 0, 'right'), 'Tribuna T1': (16, -14, 'left'), 'Tribuna N': (-16, 6, 'right'), 'Tribuna B': (-14, -14, 'right')}
for n, p in f.dissolve('grada').representative_point().items():
    dx, dy, ha = pos.get(n, (16, 6, 'left')); v = g.loc[n]
    etiqueta(ax, p.x, p.y, f"{corto(n)}\n{'cubierta' if v.cubierta == 'si' else f'{v.pct_sol_carrera:.0f} % al sol'}", dx, dy, 8.5, ha)
marco_utm(ax, EXT); norte(ax, .07, .94); escala(ax, 437450, 4601490)
y = leyenda_clases(fig, xp, .79, list(zip(cols, cl)), 'Tiempo al sol durante la carrera')
# diagrama solar
ia = fig.add_axes([xp + .01, y - .245, .125, .19], projection='polar'); ia.set_theta_zero_location('N'); ia.set_theta_direction(-1)
dia = sp[sp.periodo == 'dia']; car = sp[sp.periodo == 'carrera']
ia.plot(np.radians(dia.azimuth), 90 - dia.apparent_elevation, color=SEPIA, lw=1)
ia.plot(np.radians(car.azimuth), 90 - car.apparent_elevation, color=ROJO, lw=3)
for (_, r), h in zip(car.iloc[[0, -1]].iterrows(), ['15:00', '16:30']):
    ia.text(np.radians(r.azimuth), 90 - r.apparent_elevation + 14, h, fontsize=7, ha='center', color=ROJO)
ia.set_rlim(0, 90); ia.set_rticks([30, 60]); ia.set_yticklabels(['60°', '30°'], fontsize=6.5); ia.set_xticks(np.radians([0, 90, 180, 270]))
ia.set_xticklabels(['N', 'E', 'S', 'O'], fontsize=8); ia.grid(lw=.4, color='#999'); ia.spines['polar'].set_linewidth(.6)
texto(fig, xp + .165, y - .035, 'Recorrido del sol el 1 de junio (10–18 h) y, en rojo, durante la carrera. '
      'El sol estuvo entre 65° y 51° de altura: las sombras de las gradas apenas alcanzan los asientos.', size=8.8, ancho=30)
# tabla
yt = y - .285
fig.text(xp, yt, 'Tribuna', fontsize=9, fontweight='bold'); fig.text(xp + .21, yt, '% al sol, carrera', fontsize=9, fontweight='bold', ha='right')
fig.text(xp + .275, yt, 'todo el día', fontsize=9, ha='right', fontweight='bold')
gg = g.sort_values('pct_sol_carrera', ascending=False)
for k, (n, v) in enumerate(gg.iterrows()):
    yy = yt - .0165 * (k + 1)
    fig.text(xp, yy, corto(n), fontsize=8.8); fig.text(xp + .21, yy, 'cubierta' if v.cubierta == 'si' else f'{v.pct_sol_carrera:.0f}', fontsize=8.8, ha='right')
    fig.text(xp + .275, yy, '—' if v.cubierta == 'si' else f'{v.pct_sol_dia:.0f}', fontsize=8.8, ha='right')
fuentes(fig, xp, 'Método: sombra arrojada sobre el modelo digital de superficies LiDAR de 0,5 m, con la posición solar cada 15 min (pvlib) y cielo despejado. '
        '"Día": 10–18 h cada 30 min. La cubierta de la Gradería principal se asigna a partir de la ortofoto. No se incluyen las tribunas temporales o en talud (A, G, L, M).\n'
        'Fuentes: LiDAR territorial y ortofoto, Institut Cartogràfic i Geològic de Catalunya (vuelo de 2021). Gradas: © colaboradores de OpenStreetMap. Trazada: OpenF1.')
fig.savefig(OUT + 'lamina_1_sol_gradas.png', dpi=DPI); plt.close(fig)

# ------------------------------------------------------------------ 2 VISIBILIDAD
fv = gpd.read_file(R + 'visibilidad_gradas.gpkg', layer='franjas_visibilidad'); fv = fv[fv.grada != 'Tribuna T1']
pv = gpd.read_file(R + 'visibilidad_gradas.gpkg', layer='pista_cada_10m')
rk = pd.read_csv(R + 'visibilidad_ranking_gradas.csv'); rk = rk[rk.grada != 'Tribuna T1'].sort_values('pct_medio_franja')
fig, ax, xp = lamina('Cuánta pista se ve desde cada grada', 'Circuito de Montmeló · líneas de visión sobre el modelo LiDAR (árboles y edificios incluidos)')
ortofoto(ax, B)
gc = ['#e8e3d9', '#c9d7e6', '#8fb0d1', '#4f7fae', '#1f4e79']; gb = [-1, 15, 20, 25, 30, 101]
fv['c'] = pd.cut(fv.pct_pista_visible, gb, labels=False)
for i in range(5): fv[fv.c == i].plot(ax=ax, color=gc[i], edgecolor='none', zorder=4)
fv.dissolve('grada').boundary.plot(ax=ax, color=TINTA, lw=.5, zorder=5)
tc = ['#1a1a1a', '#6b3d1e', SEPIA, '#d08a3c', '#f2c14e']; tb = [-1, 0, 1, 2, 4, 99]
pv['c'] = pd.cut(pv.n_gradas_ven, tb, labels=False)
ax.plot(XY[:, 0], XY[:, 1], color='white', lw=7, zorder=5.5, solid_capstyle='round')
for i in range(5):
    q = pv[pv.c == i]; ax.scatter(q.geometry.x, q.geometry.y, s=22, c=tc[i], marker='o', lw=0, zorder=6)
for n, p in fv.dissolve('grada').representative_point().items():
    dx, dy, ha = {'Graderia principal': (24, -4, 'left'), 'Tribuna N': (-16, 6, 'right'), 'Tribuna B': (-14, -14, 'right')}.get(n, (16, 6, 'left'))
    etiqueta(ax, p.x, p.y, corto(n), dx, dy, 8.5, ha)
marco_utm(ax, EXT); norte(ax, .07, .94); escala(ax, 437450, 4601490)
y = leyenda_clases(fig, xp, .79, list(zip(gc, ['< 15 % de la vuelta', '15–20 %', '20–25 %', '25–30 %', '> 30 %'])), 'Gradas: pista visible desde un asiento')
fig.text(xp + .17, .79, 'Pista: gradas desde las que se ve', fontsize=10.5, fontweight='bold')
for i, (c, t) in enumerate(zip(tc, ['Ninguna', '1', '2', '3–4', '5 o más'])):
    yy = .79 - (i + 1) * .028 + .011
    fig.add_artist(plt.Circle((xp + .184, yy), .0065, transform=fig.transFigure, fc=c, ec='white', lw=.8))
    fig.text(xp + .2, yy, t, fontsize=9.5, va='center')
bx = fig.add_axes([xp + .085, y - .33, .2, .28])
bx.barh(range(len(rk)), rk.pct_medio_franja, color=AZUL, height=.62)
bx.scatter(rk.pct_union_grada, range(len(rk)), marker='|', s=160, color=ROJO, lw=2, zorder=3)
bx.set_yticks(range(len(rk))); bx.set_yticklabels([corto(n) for n in rk.grada], fontsize=8.8)
bx.set_xlim(0, 60); bx.set_xticks([0, 20, 40, 60]); bx.set_xticklabels(['0', '20', '40', '60 %'], fontsize=8)
bx.spines[['top', 'right']].set_visible(False); bx.tick_params(length=2, width=.5); [s.set_linewidth(.6) for s in bx.spines.values()]
bx.grid(axis='x', lw=.4, color='#ccc'); bx.set_axisbelow(True)
fig.text(xp, y - .025, 'Ranking', fontsize=10.5, fontweight='bold')
texto(fig, xp, y - .37, 'Barra azul: % de la vuelta (4,6 km) visible desde un asiento medio. Trazo rojo: visible desde algún punto de la grada. '
      'El 18 % del trazado no se ve desde ninguna grada fija.', size=8.8, ancho=62)
fuentes(fig, xp, 'Método: línea de visión desde el centro de cada franja de grada (ojo a 1,2 m) hasta la pista cada 10 m (coche a 1 m sobre el terreno), sobre el modelo digital de superficies LiDAR de 0,5 m. '
        'Se ignora la estructura de la propia grada. Sin pantallas de TV. Tribuna T1 excluida: su contorno de OpenStreetMap no coincide con el LiDAR de 2021.\n'
        'Fuentes: LiDAR y ortofoto, ICGC (2021). Gradas: © colaboradores de OpenStreetMap. Trazada: OpenF1, georreferenciada con Helmert 2D (error medio 2 m).')
fig.savefig(OUT + 'lamina_2_visibilidad_gradas.png', dpi=DPI); plt.close(fig)

# ------------------------------------------------------------------ 3 VUELTAS
m = gpd.read_file(R + 'comparacion_vueltas.gpkg', layer='minisectores_PIA_vs_NOR'); fr = gpd.read_file(R + 'comparacion_vueltas.gpkg', layer='frenadas_PIA_NOR')
res = pd.read_csv(R + 'comparacion_vueltas_resumen.csv')
fig, ax, xp = lamina('Dónde se ganó la vuelta rápida', 'Piastri (1:15,743) frente a Norris (1:16,187) · vuelta 61 del Gran Premio del 1 de junio de 2025')
ortofoto(ax, B, aclarar=.35)
dc = ['#1f4e79', '#8fb0d1', '#e8e3d9', '#efa04a', ROJO]; db = [-1, -.04, -.01, .01, .04, 1]
db_t = ['Norris más rápido (> 0,04 s)', 'Norris, 0,01–0,04 s', 'Igualados (± 0,01 s)', 'Piastri, 0,01–0,04 s', 'Piastri más rápido (> 0,04 s)']
m['c'] = pd.cut(m.gana_PIA_s, db, labels=False)
ax.plot(XY[:, 0], XY[:, 1], color=TINTA, lw=9.5, zorder=3, solid_capstyle='round')
for i in range(5): m[m.c == i].plot(ax=ax, color=dc[i], lw=7, zorder=4, capstyle='butt')
for k, c, mk in [('PIA', ROJO, 'v'), ('NOR', AZUL, '^')]:
    q = fr[fr.piloto == k]; ax.scatter(q.geometry.x, q.geometry.y, marker=mk, s=55, c=c, edgecolor='white', lw=.8, zorder=7)
# numeros de curva aproximados por distancia
for d, t in [(780, '1'), (3380, '10'), (100, 'Salida / meta')]:
    p = m.geometry.iloc[0].interpolate(0) if False else None
lin = __import__('shapely').geometry.LineString(XY)
for d, t in [(0, 'Meta'), (800, 'Curva 1'), (3330, 'Curva 10')]:
    p = lin.interpolate(d); etiqueta(ax, p.x, p.y, t, 18, -14 if d else 12, 9)
marco_utm(ax, EXT); norte(ax, .07, .94); escala(ax, 437450, 4601490)
y = leyenda_clases(fig, xp, .79, list(zip(dc, db_t)), 'Tiempo ganado en cada tramo de 100 m')
fig.text(xp, y - .03, '▼', color=ROJO, fontsize=11, va='center'); fig.text(xp + .02, y - .03, 'Inicio de frenada de Piastri', fontsize=9.5, va='center')
fig.text(xp, y - .055, '▲', color=AZUL, fontsize=11, va='center'); fig.text(xp + .02, y - .055, 'Inicio de frenada de Norris', fontsize=9.5, va='center')
yt = y - .1; fig.text(xp, yt, 'Vuelta más rápida de cada piloto', fontsize=10.5, fontweight='bold')
nom = {'PIA': 'Oscar Piastri', 'NOR': 'Lando Norris', 'VER': 'Max Verstappen', 'LEC': 'Charles Leclerc'}
for k, r in res.iterrows():
    yy = yt - .022 * (k + 1)
    fig.text(xp, yy, nom[r.piloto], fontsize=9.3); fig.text(xp + .14, yy, f'vuelta {r.vuelta}', fontsize=9.3, ha='right', style='italic')
    fig.text(xp + .21, yy, r.tiempo.replace('.', ','), fontsize=9.3, ha='right'); fig.text(xp + .275, yy, '—' if r.dif_vs_PIA_s == 0 else f'+{r.dif_vs_PIA_s:.3f} s'.replace('.', ','), fontsize=9.3, ha='right', color=ROJO if r.dif_vs_PIA_s else TINTA)
texto(fig, xp, yt - .13, 'Piastri saca casi la mitad de su ventaja (unas 0,18 s) en la frenada de la curva 1, tras la recta de 1 km. '
      'Norris recupera 0,13 s en la frenada de la curva 10. En el resto de la vuelta las diferencias son de centésimas.', size=9.3, ancho=60)
fuentes(fig, xp, 'Método: distancia recorrida por integración de la velocidad (telemetría a ~3,7 Hz) y diferencias de tiempo acumuladas cada 100 m. '
        'Inicio de frenada: primer registro con el freno pisado. La posición sobre el mapa sigue la trazada de Piastri.\n'
        'Fuentes: OpenF1 (api.openf1.org), sesión 9971. Ortofoto: ICGC (2021).')
fig.savefig(OUT + 'lamina_3_vuelta_PIA_NOR.png', dpi=DPI); plt.close(fig)

# ------------------------------------------------------------------ 4 RUIDO
with rasterio.open(B + 'datos/raster/mds_2m_zona.tif') as r: mds = r.read(1).astype(float)
mds[mds == -9999] = np.nan; mds = np.where(np.isnan(mds), np.nanmean(mds), mds)
with rasterio.open(R + 'ruido_relativo_25m.tif') as r: nz = r.read(1)
EZ = (436000, 439000, 4600000, 4604000)
fig, ax, xp = lamina('El ruido de la carrera en el entorno', 'Circuito de Montmeló · nivel relativo de los coches en pista según la distancia y el relieve')
hs = LightSource(315, 40).hillshade(mds, vert_exag=1.5, dx=2, dy=2)
ax.imshow(.35 + .65 * hs, cmap='Greys_r', vmin=0, vmax=1, extent=EZ, zorder=0)
nb = [-40, -30, -25, -20, -15, -10, -5, 0.01]; nc = ['#fff1c9', '#fdd49e', '#fdbb84', '#fc8d59', '#e34a33', '#b30000', '#7f0000']
ax.imshow(np.ma.masked_less(nz, -40), extent=EZ, cmap=ListedColormap(nc), norm=BoundaryNorm(nb, 7), alpha=.68, zorder=1, interpolation='bilinear')
cs = ax.contour(np.flipud(nz), levels=[-30, -20, -10], extent=EZ, origin='lower', colors=TINTA, linewidths=.5, zorder=2)
ax.clabel(cs, fmt='%d dB', fontsize=7)
trazada(ax, XY, 1.1)
tr = Transformer.from_crs(4326, 25831, always_xy=True)
for n, (lo, la) in {'Estación de Montmeló': (2.2453803, 41.5497166)}.items():
    x, y0 = tr.transform(lo, la); ax.plot(x, y0, 's', ms=7, mfc='white', mec=TINTA, mew=1, zorder=9)
    with rasterio.open(R + 'ruido_relativo_25m.tif') as r: v = list(r.sample([(x, y0)]))[0][0]
    etiqueta(ax, x, y0, f'{n}\n{v:.0f} dB'.replace('-', '−'), -16, 22, 9, 'right')
for n, (x, y0) in {'MONTMELÓ': (437300, 4600400), 'PARETS DEL VALLÈS': (436500, 4602800), 'CIRCUITO': (438450, 4601650)}.items():
    ax.text(x, y0, n, fontsize=10.5, ha='center', zorder=10, path_effects=HALO, color=TINTA if n != 'CIRCUITO' else SEPIA, style='italic' if n == 'CIRCUITO' else 'normal')
marco_utm(ax, EZ, paso=500); norte(ax, .08, .95); escala(ax, 437800, 4600120, (0, 250, 500, 1000), alto=20)
y = leyenda_clases(fig, xp, .79, list(zip(nc[::-1], ['0 a −5 dB (junto a la pista)', '−5 a −10 dB', '−10 a −15 dB', '−15 a −20 dB', '−20 a −25 dB', '−25 a −30 dB', '−30 a −40 dB'])),
                   'Nivel respecto al punto más expuesto')
texto(fig, xp, y - .025, 'Cada 10 dB menos se perciben, más o menos, como la mitad de ruido. En la estación de Montmeló llega unos 52 dB menos que junto a la pista: '
      'el relieve del valle y la distancia hacen de pantalla. El mapa no muestra decibelios absolutos.', size=9.3, ancho=60)
texto(fig, xp, y - .14, 'Límite: el mapa acaba en el borde de las hojas LiDAR descargadas (x = 439 000); al este del circuito el ruido continúa.', size=8.8, ancho=62, style='italic', color=SEPIA)
fuentes(fig, xp, 'Método (simplificado e indicativo): fuentes cada 20 m sobre la trazada, con potencia relativa según la velocidad (30·log v) y el tiempo en el tramo; '
        'divergencia esférica, absorción del aire (0,005 dB/m) y difracción del relieve (Maekawa, 500 Hz, máx. 20 dB). Receptores cada 25 m a 4 m del suelo. '
        'Sin edificios, vegetación ni viento. No sustituye a un mapa estratégico de ruido.\nFuentes: MDT y MDS LiDAR, ICGC (2021). Velocidades: OpenF1.')
fig.savefig(OUT + 'lamina_4_ruido_relativo.png', dpi=DPI); plt.close(fig)

# ------------------------------------------------------------------ 5 GRAFICO VUELTAS
import json
from importlib import import_module
c9 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '09_comparar_vueltas.py'), encoding='utf-8').read()
fig = plt.figure(figsize=(17, 9.5))
fig.add_artist(Rectangle((0.012, 0.018), 0.976, 0.964, transform=fig.transFigure, fill=False, lw=1.6, ec=TINTA))
fig.add_artist(Rectangle((0.018, 0.028), 0.964, 0.944, transform=fig.transFigure, fill=False, lw=0.5, ec=TINTA))
fig.text(.05, .925, 'Una vuelta rápida, metro a metro', fontsize=21, va='top')
fig.text(.05, .865, 'Velocidad y diferencia de tiempo acumulada respecto a Piastri · Gran Premio del 1 de junio de 2025, Circuito de Montmeló', fontsize=11.5, style='italic', color=SEPIA, va='top')
fig.add_artist(plt.Line2D([.05, .95], [.835, .835], transform=fig.transFigure, color=TINTA, lw=1.2))
fig.add_artist(plt.Line2D([.05, .95], [.83, .83], transform=fig.transFigure, color=TINTA, lw=.4))
a1 = fig.add_axes([.07, .42, .86, .34]); a2 = fig.add_axes([.07, .14, .86, .23], sharex=a1)
V = json.load(open(OUT + '_curvas.json'))
D = np.array(V['D']); col = {'PIA': ROJO, 'NOR': AZUL, 'VER': '#7a7a7a', 'LEC': SEPIA}
nom = {'PIA': 'Piastri', 'NOR': 'Norris', 'VER': 'Verstappen', 'LEC': 'Leclerc'}
for k in ['LEC', 'VER', 'NOR', 'PIA']:
    w = 2 if k in ('PIA', 'NOR') else 1.1
    a1.plot(D, V['v'][k], color=col[k], lw=w, label=f"{nom[k]} · vuelta {V['num'][k]} · {V['t'][k].replace('.', ',')}")
    if k != 'PIA': a2.plot(D, np.array(V['tt'][k]) - np.array(V['tt']['PIA']), color=col[k], lw=w)
a2.axhline(0, color=ROJO, lw=1.2)
for ax in (a1, a2):
    ax.spines[['top', 'right']].set_visible(False); ax.grid(lw=.4, color='#d9d9d9'); ax.set_axisbelow(True)
    for s_ in ax.spines.values(): s_.set_linewidth(.7)
    ax.tick_params(labelsize=9, length=3, width=.6)
for d, t in [(800, 'Curva 1'), (3330, 'Curva 10')]:
    a1.axvline(d, color=TINTA, lw=.5, ls=(0, (3, 3))); a1.text(d + 25, 322, t, fontsize=9, style='italic')
a1.set_ylim(90, 330); a1.set_ylabel('Velocidad (km/h)', fontsize=10); plt.setp(a1.get_xticklabels(), visible=False)
a1.legend(frameon=False, ncol=4, loc='lower center', fontsize=10, bbox_to_anchor=(.5, 1.04))
a2.set_ylabel('Segundos por detrás\nde Piastri', fontsize=10); a2.set_xlabel('Distancia desde la línea de meta (m)', fontsize=10)
a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:.2f}'.replace('.', ',')))
a2.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{int(v):,}'.replace(',', ' ')))
fig.text(.05, .06, 'Fuente: OpenF1 (api.openf1.org), sesión 9971; telemetría a ~3,7 Hz. Distancia por integración de la velocidad, ajustada a la longitud de la trazada georreferenciada.', fontsize=8, color='#333')
fig.text(.95, .06, 'Elaboración: Laura Pinzón Peña · Diciembre de 2026', fontsize=8, style='italic', color=SEPIA, ha='right')
fig.savefig(OUT + 'lamina_5_grafico_vueltas.png', dpi=DPI); plt.close(fig)
print('ok')
