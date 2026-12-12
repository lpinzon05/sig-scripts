"""Variante de lámina A3 para mapas altos: mapa a la izquierda, panel a la derecha."""
from lam2 import *
import lam2
def hoja_lado(titulo, subtitulo, serie, bounds, pad=.02):
    fig = plt.figure(figsize=(W, H)); fig.patch.set_facecolor('white')
    fig.add_artist(Rectangle((0.012, 0.016), 0.976, 0.968, transform=fig.transFigure, fill=False, lw=1.8, ec=TINTA))
    fig.add_artist(Rectangle((0.018, 0.024), 0.964, 0.952, transform=fig.transFigure, fill=False, lw=.5, ec=TINTA))
    fig.text(0.045, 0.958, titulo.upper(), fontsize=22, va='top', fontweight='bold', color=TINTA)
    fig.text(0.045, 0.924, subtitulo, fontsize=12.5, va='top', style='italic', color=SEPIA)
    fig.text(0.955, 0.956, serie, fontsize=10, va='top', ha='right', color=TINTA, style='italic')
    for yy, lw in ((0.893, 1.2), (0.888, .4)):
        fig.add_artist(plt.Line2D([0.045, 0.955], [yy, yy], transform=fig.transFigure, color=TINTA, lw=lw))
    x0, y0, x1, y1 = bounds; dx, dy = (x1-x0)*(1+2*pad), (y1-y0)*(1+2*pad)
    h = 0.79; w = min(h * H / W * dx / dy, 0.6)
    ax = fig.add_axes([0.06, 0.065, w, h])
    px = 0.06 + w + 0.045
    fig.add_artist(plt.Line2D([px-.02, px-.02], [0.06, 0.86], transform=fig.transFigure, color=TINTA, lw=.4))
    cx, cy = (x0+x1)/2, (y0+y1)/2; asp = (h*H)/(w*W)
    if dy/dx < asp: dy = dx*asp
    else: dx = dy/asp
    ext = (cx-dx/2, cx+dx/2, cy-dy/2, cy+dy/2)
    return fig, ax, ext, px
def cab2(fig, x, y, t): fig.text(x, y, t.upper(), fontsize=9, fontweight='bold', va='top', color=TINTA)
def leyenda2(fig, px, items, y): return leyenda(fig, items, y=y, col=0, dx=px-COLS[0][0])
def comentario2(fig, px, y, txt, x1=0.955):
    w = int((x1-px) * W * 72 / 4.55)
    t = fig.text(px, y, '\n\n'.join(textwrap.fill(p, w) for p in txt.split('\n')), fontsize=9.2, va='top', linespacing=1.42)
def pie(fig, ax, ext, px, zona, prov, etq, tramos, fuentes, crs):
    """situación a la izquierda y escala/fuentes a la derecha, en la parte baja del panel"""
    mid = px + (0.955-px)*0.46
    old = lam2.COLS
    lam2.COLS = [old[0], old[1], (px, mid-.015), (mid+.01, 0.955)]
    fig.add_artist(plt.Line2D([px, 0.955], [0.29, 0.29], transform=fig.transFigure, color=TINTA, lw=.4))
    lam2.cab(fig, 2, 'Situación', y=0.275); lam2.cab(fig, 3, 'Escala y fuentes', y=0.275)
    a, b = lam2.COLS[2]; w = b - a; hh = w*W/H*0.78
    # reutiliza situacion() desplazando su caja hacia abajo
    lam2.situacion(fig, zona, prov, col=2, etiqueta=etq)
    escala_y_fuentes(fig, ax, ext, tramos, fuentes, col=3, crs=crs)
    lam2.COLS = old
