"""Estilo de mapa 'atlas' comun (Times / Liberation Serif, tinta negra, dobles filetes, coordenadas UTM)."""
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, Polygon
from PIL import Image
TINTA, SEPIA, ROJO, AZUL, PAPEL = '#1a1a1a', '#8a5a2b', '#a61e22', '#2f5d8a', '#ffffff'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'Liberation Serif', 'DejaVu Serif'],
                     'text.color': TINTA, 'axes.edgecolor': TINTA, 'axes.labelcolor': TINTA,
                     'xtick.color': TINTA, 'ytick.color': TINTA, 'savefig.facecolor': PAPEL})
HALO = [pe.withStroke(linewidth=2.6, foreground='white')]
HALO_N = [pe.withStroke(linewidth=2.2, foreground='#000000aa')]

def lamina(titulo, subtitulo, ancho=17, alto=11.5, frac_mapa=0.66):
    """Hoja con marco doble, cartela de titulo y panel lateral. Devuelve fig, ax_mapa, x0_panel."""
    fig = plt.figure(figsize=(ancho, alto))
    fig.add_artist(Rectangle((0.012, 0.015), 0.976, 0.97, transform=fig.transFigure, fill=False, lw=1.6, ec=TINTA))
    fig.add_artist(Rectangle((0.018, 0.024), 0.964, 0.952, transform=fig.transFigure, fill=False, lw=0.5, ec=TINTA))
    ax = fig.add_axes([0.05, 0.075, frac_mapa - 0.05, 0.86])
    xp = frac_mapa + 0.025
    fig.text(xp, 0.925, titulo, fontsize=21, va='top', wrap=True)
    import textwrap
    fig.text(xp, 0.872, textwrap.fill(subtitulo, 62), fontsize=11.5, va='top', style='italic', color=SEPIA, linespacing=1.3)
    fig.add_artist(plt.Line2D([xp, 0.965], [0.832, 0.832], transform=fig.transFigure, color=TINTA, lw=1.2))
    fig.add_artist(plt.Line2D([xp, 0.965], [0.827, 0.827], transform=fig.transFigure, color=TINTA, lw=0.4))
    return fig, ax, xp

def marco_utm(ax, ext, paso=200):
    x0, x1, y0, y1 = ext; ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal')
    xt = np.arange(np.floor(x0 / paso + 1) * paso, x1, paso); yt = np.arange(np.floor(y0 / paso + 1) * paso, y1, paso)
    f = lambda v: f"{int(v):,}".replace(',', ' ')
    ax.set_xticks(xt); ax.set_yticks(yt); ax.set_xticklabels([f(v) for v in xt], fontsize=7)
    ax.set_yticklabels([f(v) for v in yt], fontsize=7, rotation=90, va='center')
    ax.tick_params(direction='in', length=5, width=.6, top=True, right=True, labeltop=True, labelright=True, pad=3)
    for s in ax.spines.values(): s.set_linewidth(1.1)
    ax.set_xlabel(''); ax.set_ylabel('')
    # cuadricula de cruces
    X, Y = np.meshgrid(xt, yt); ax.scatter(X, Y, marker='+', s=30, c='white', lw=.6, alpha=.75, zorder=8)
    p = ax.get_position(); fig = ax.figure
    fig.add_artist(Rectangle((p.x0 - .006, p.y0 - .009), p.width + .012, p.height + .018, transform=fig.transFigure, fill=False, lw=.5, ec=TINTA))

def ortofoto(ax, B, gris=True, aclarar=0.25):
    im = np.array(Image.open(B + 'datos/raster/orto_1m_circuito.jpg')).astype(float)
    if gris: im = np.repeat((im @ [.299, .587, .114])[..., None], 3, 2)
    im = im * (1 - aclarar) + 255 * aclarar
    ax.imshow(im.astype('uint8'), extent=[437400, 437400 + im.shape[1], 4603000 - im.shape[0], 4603000], zorder=0, interpolation='lanczos')

def norte(ax, x=.94, y=.89, h=.065):
    t = ax.transAxes
    ax.add_patch(Polygon([[x, y], [x - .016, y - h], [x, y - h * .72]], closed=True, transform=t, fc=TINTA, ec=TINTA, lw=.6, zorder=20))
    ax.add_patch(Polygon([[x, y], [x + .016, y - h], [x, y - h * .72]], closed=True, transform=t, fc='white', ec=TINTA, lw=.6, zorder=20))
    ax.text(x, y + .012, 'N', transform=t, ha='center', va='bottom', fontsize=13, zorder=20, path_effects=HALO)

def escala(ax, x0, y0, tramos=(0, 100, 200, 400), alto=8):
    for i in range(len(tramos) - 1):
        ax.add_patch(Rectangle((x0 + tramos[i], y0), tramos[i + 1] - tramos[i], alto, fc=TINTA if i % 2 == 0 else 'white', ec=TINTA, lw=.6, zorder=20))
    for v in tramos:
        ax.text(x0 + v, y0 + alto * 1.9, f'{v}', ha='center', va='bottom', fontsize=7.5, zorder=20, path_effects=HALO)
    ax.text(x0 + tramos[-1] + 12, y0 + alto / 2, 'm', va='center', fontsize=7.5, zorder=20, path_effects=HALO)

def trazada(ax, xy, lw=1.4):
    ax.plot(xy[:, 0], xy[:, 1], color='white', lw=lw + 2, zorder=3, solid_capstyle='round')
    ax.plot(xy[:, 0], xy[:, 1], color=TINTA, lw=lw, zorder=3.1, solid_capstyle='round')

def leyenda_clases(fig, x, y, clases, titulo, ancho=.028, alto=.022, sep=.006):
    fig.text(x, y, titulo, fontsize=10.5, va='bottom', fontweight='bold')
    for i, (col, txt) in enumerate(clases):
        yy = y - (i + 1) * (alto + sep)
        fig.add_artist(Rectangle((x, yy), ancho, alto, transform=fig.transFigure, fc=col, ec=TINTA, lw=.5))
        fig.text(x + ancho + .008, yy + alto / 2, txt, fontsize=9.5, va='center')
    return y - len(clases) * (alto + sep)

def texto(fig, x, y, s, size=9.5, ancho=58, **kw):
    import textwrap
    s = '\n'.join(textwrap.fill(p, ancho) for p in s.split('\n'))
    return fig.text(x, y, s, fontsize=size, va='top', linespacing=1.35, **kw)

def fuentes(fig, x, s, autora='Elaboración: Laura Pinzón Peña · Diciembre de 2026 · ETRS89 / UTM 31N (EPSG:25831)'):
    fig.add_artist(plt.Line2D([x, .965], [.16, .16], transform=fig.transFigure, color=TINTA, lw=.4))
    texto(fig, x, .152, s, size=7.6, ancho=88, color='#333')
    fig.text(x, .045, autora, fontsize=7.6, style='italic', color=SEPIA)
