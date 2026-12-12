"""Láminas A3 estilo atlas: mapa arriba a todo ancho, banda inferior con leyenda, comentario, situación y escala."""
import sys, glob, warnings, textwrap; warnings.filterwarnings('ignore')
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlas import TINTA, SEPIA, ROJO, AZUL, HALO, marco_utm, norte
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import box
import geopandas as gpd, numpy as np
O = os.environ.get('LAMINAS_SALIDA', 'laminas') + '/'
import os; os.makedirs(O, exist_ok=True)

PAPEL_FUERA = '#efebe2'
plt.rcParams['hatch.linewidth'] = .5
IBE = None


W, H = 16.54, 11.69
MAP = [0.045, 0.325, 0.91, 0.55]   # x, y, w, h
BAND = (0.045, 0.045, 0.955, 0.28)

def hoja(titulo, subtitulo, serie):
    fig = plt.figure(figsize=(W, H)); fig.patch.set_facecolor('white')
    fig.add_artist(Rectangle((0.012, 0.016), 0.976, 0.968, transform=fig.transFigure, fill=False, lw=1.8, ec=TINTA))
    fig.add_artist(Rectangle((0.018, 0.024), 0.964, 0.952, transform=fig.transFigure, fill=False, lw=.5, ec=TINTA))
    fig.text(0.045, 0.958, titulo.upper(), fontsize=22, va='top', fontweight='bold', color=TINTA)
    fig.text(0.045, 0.924, subtitulo, fontsize=12.5, va='top', style='italic', color=SEPIA)
    fig.text(0.955, 0.956, serie, fontsize=10, va='top', ha='right', color=TINTA, style='italic')
    ax = fig.add_axes(MAP)
    # banda inferior
    x0, y0, x1, y1 = BAND
    for yy, lw in ((y1, 1.2), (y1 - .005, .4)):
        fig.add_artist(plt.Line2D([x0, x1], [yy, yy], transform=fig.transFigure, color=TINTA, lw=lw))
    return fig, ax

COLS = [(0.045, 0.30), (0.315, 0.565), (0.58, 0.745), (0.76, 0.955)]
def separadores(fig):
    for a, _ in COLS[1:]:
        fig.add_artist(plt.Line2D([a - .0075, a - .0075], [0.05, 0.255], transform=fig.transFigure, color=TINTA, lw=.4))

def cab(fig, col, txt, y=0.252):
    fig.text(COLS[col][0], y, txt.upper(), fontsize=9, fontweight='bold', va='top', color=TINTA)

def leyenda(fig, items, y=0.225, col=0, dx=0):
    """items: (tipo, estilo, texto) tipo en fill/line/point/hatch/head"""
    x = COLS[col][0] + dx
    for tipo, st, t in items:
        if tipo == 'head':
            fig.text(x, y - .004, t, fontsize=8.6, style='italic', color=SEPIA, va='center'); y -= .02; continue
        if tipo == 'fill':
            fig.add_artist(Rectangle((x, y - .006), .022, .013, transform=fig.transFigure, fc=st.get('fc'), ec=st.get('ec', TINTA), lw=.5, hatch=st.get('hatch')))
        elif tipo == 'line':
            fig.add_artist(plt.Line2D([x, x + .022], [y, y], transform=fig.transFigure, color=st['c'], lw=st.get('lw', 1.5), ls=st.get('ls', '-')))
            if st.get('casing'): fig.add_artist(plt.Line2D([x, x + .022], [y, y], transform=fig.transFigure, color='white', lw=st['lw'] + 2, zorder=-1))
        elif tipo == 'point':
            fig.add_artist(plt.Line2D([x + .011], [y], transform=fig.transFigure, marker=st.get('m', 'o'), ms=st.get('ms', 5), mfc=st.get('fc', 'white'), mec=TINTA, mew=.8, ls=''))
        fig.text(x + .03, y, t, fontsize=8.8, va='center')
        y -= .0205
    return y

def comentario(fig, txt, col=1, y=0.225):
    w = int((COLS[col][1] - COLS[col][0]) * W * 72 / 4.55)
    fig.text(COLS[col][0], y, '\n\n'.join(textwrap.fill(p, w) for p in txt.split('\n')), fontsize=9.2, va='top', linespacing=1.42)

def situacion(fig, zona, prov_iso, col=2, etiqueta=''):
    a, b = COLS[col]; w = b - a; hh = w * W / H * 0.78
    ax = fig.add_axes([a, 0.232 - hh, w, hh]); ax.set_facecolor('#dfe7ee')
    IBE[IBE.admin != 'Spain'].plot(ax=ax, fc='#f3f1ec', ec='#b5afa3', lw=.25)
    esp = IBE[IBE.admin == 'Spain']
    esp.plot(ax=ax, fc='white', ec='#c9c2b5', lw=.25)
    esp.dissolve().boundary.plot(ax=ax, color=TINTA, lw=.6)
    esp[esp.iso_3166_2 == prov_iso].plot(ax=ax, fc='#e3cfae', ec=SEPIA, lw=.6)
    zona.plot(ax=ax, fc=ROJO, ec=ROJO, lw=.6)
    c = zona.unary_union.centroid
    ax.add_patch(plt.Circle((c.x, c.y), 42000, fill=False, ec=ROJO, lw=1))
    ax.set_xlim(-60000, 1130000); ax.set_ylim(3960000, 4880000); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_linewidth(.7)
    ax.set_xlabel(''); ax.set_ylabel('')
    if etiqueta: fig.text(a, 0.232 - hh - .012, etiqueta, fontsize=8, style='italic', va='top', color='#333')

def escala_y_fuentes(fig, ax, ext, tramos_km, fuentes, col=3, crs='ETRS89 / UTM huso 30N (EPSG:25830)'):
    a, b = COLS[col]; limpia(ax)
    # escala numérica a partir del ancho real del mapa
    bb = ax.get_position(); ancho_m = (ext[1] - ext[0]); ancho_papel = bb.width * W * 0.0254
    den = ancho_m / ancho_papel; den_r = int(round(den / 5000) * 5000)
    fig.text(a, 0.225, f'Escala 1:{den_r:,}'.replace(',', ' ') + '  (en A3)', fontsize=8.8, va='center')
    # escala gráfica
    tot = tramos_km[-1] * 1000; L = (tot / den) / 0.0254 / W   # fracción de figura
    y = 0.197
    for i in range(len(tramos_km) - 1):
        xa = a + L * tramos_km[i] / tramos_km[-1]; xb = a + L * tramos_km[i + 1] / tramos_km[-1]
        fig.add_artist(Rectangle((xa, y), xb - xa, .007, transform=fig.transFigure, fc=TINTA if i % 2 == 0 else 'white', ec=TINTA, lw=.6))
    for v in tramos_km:
        fig.text(a + L * v / tramos_km[-1], y + .012, f'{v:g}'.replace('.', ','), fontsize=7.8, ha='center', va='bottom')
    fig.text(a + L + .006, y + .0035, 'km', fontsize=7.8, va='center')
    fig.text(a, 0.172, crs, fontsize=7.8, va='center', color='#333')
    fig.add_artist(plt.Line2D([a, b], [0.157, 0.157], transform=fig.transFigure, color=TINTA, lw=.35))
    w = int((b - a) * W * 72 / 4.1)
    fig.text(a, 0.148, textwrap.fill(fuentes, w), fontsize=7.6, va='top', linespacing=1.35, color='#333')
    fig.text(a, 0.058, 'Elaboración: Laura Pinzón Peña', fontsize=8.6, style='italic', color=SEPIA, va='bottom')

def ajusta(ax, b, pad=0.035):
    x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0; x0 -= w * pad; x1 += w * pad; y0 -= h * pad; y1 += h * pad
    bb = ax.get_position(); asp = (bb.height * H) / (bb.width * W)
    w, h = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if h / w < asp: h = w * asp
    else: w = h / asp
    return cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2

def limpia(ax):
    ax.set_xlabel(''); ax.set_ylabel('')
    for t in ax.get_xticklabels() + ax.get_yticklabels(): t.set_fontsize(6.8); t.set_color('#333')

def rot(ax, x, y, s, size=8.5, **kw):
    return ax.text(x, y, s, fontsize=size, zorder=15, path_effects=HALO, **kw)
