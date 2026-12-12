"""Láminas A3 estilo atlas del proyecto 'Desfibriladores que vuelan' (drones DEA en Sevilla)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # lam2.py, lam3.py y atlas.py del repositorio de láminas
from lam3 import *
import lam2
from matplotlib.colors import ListedColormap, BoundaryNorm
from shapely.geometry import box as bx

R = os.environ.get('SIG_RAIZ', 'C:/SIGs') + '/DRONES/OUTPUT/'
G = R + 'resultados/resultados_drones.gpkg'
ED = gpd.read_file(G, layer='edificios_tiempos')
BASES = gpd.read_file(G, layer='bases_drones')
OPT = gpd.read_file(G, layer='bases_optimas')
HOSP = gpd.read_file(G, layer='hospitales')
ENA = gpd.read_file(G, layer='zonas_enaire_uas')
ALC = gpd.read_file(G, layer='alcance_4min_bases')
DIST = gpd.read_file(R + 'datos_entrada/distritos.gpkg')
AGUA = gpd.read_file(R + 'datos_entrada/agua.gpkg')
MUN = DIST.dissolve()
P = ED.pob.sum()
PROV = gpd.read_file(os.environ.get('SIG_RAIZ', 'C:/SIGs') + '/INPUT/400.000/PROVIN.SHP').set_crs(23030, allow_override=True).to_crs(25830)

SERIE = 'SIGs Aplicados al Análisis Socioeconómico · Desfibriladores que vuelan'
FU_BASE = ('Catastro INSPIRE 2026; INE, secciones 2025; Callejero Digital de Andalucía Unificado (IECA); '
           'OpenStreetMap (hospitales, parques, distritos y agua). Cálculos propios.')
CRS = 'ETRS89 / UTM huso 30N (EPSG:25830)'
B = MUN.total_bounds
fmt = lambda v, d=1: f'{v:.{d}f}'.replace('.', ',')
pct = lambda m: 100 * ED.pob[m].sum() / P


def situacion_and(fig, zona, prov_iso=None, col=2, etiqueta=''):
    """Situación en Andalucía (provincias IECA 1:400.000) en lugar de Natural Earth."""
    a, b = lam2.COLS[col]; w = b - a; hh = w * W / H * 0.62
    ax = fig.add_axes([a, 0.232 - hh, w, hh]); ax.set_facecolor('#dfe7ee')
    PROV.plot(ax=ax, fc='white', ec='#b5afa3', lw=.35)
    PROV[PROV.NOMBRE == 'SEVILLA'].plot(ax=ax, fc='#e3cfae', ec=SEPIA, lw=.6)
    PROV.dissolve().boundary.plot(ax=ax, color=TINTA, lw=.6)
    zona.plot(ax=ax, fc=ROJO, ec=ROJO, lw=.6)
    c = zona.unary_union.centroid
    ax.add_patch(plt.Circle((c.x, c.y), 16000, fill=False, ec=ROJO, lw=1))
    x0, y0, x1, y1 = PROV.total_bounds; ax.set_xlim(x0 - 8000, x1 + 8000); ax.set_ylim(y0 - 8000, y1 + 8000)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect('auto'); ax.set_xlabel(''); ax.set_ylabel('')
    for s in ax.spines.values(): s.set_linewidth(.7)
    if etiqueta: fig.text(a, 0.232 - hh - .012, etiqueta, fontsize=8, style='italic', va='top', color='#333')
lam2.situacion = situacion_and


def base_mapa(titulo, sub):
    fig, ax, ext, px = hoja_lado(titulo, sub, SERIE, B, .015)
    ax.set_facecolor('#efebe2')
    MUN.plot(ax=ax, fc='white', ec='none', zorder=0)
    AGUA.plot(ax=ax, fc='#bcd3e6', ec='#8fb3d1', lw=.3, zorder=1)
    return fig, ax, ext, px


def acabar(fig, ax, ext, px, nombre, fuentes=FU_BASE, distritos=True):
    if distritos:
        DIST.boundary.plot(ax=ax, color='#555', lw=.45, zorder=4)
    MUN.boundary.plot(ax=ax, color=TINTA, lw=1.1, zorder=4.1)
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); marco_utm(ax, ext, paso=2000)
    norte(ax, .955, .93, .06); limpia(ax)
    pie(fig, ax, ext, px, MUN, 'ES-SE', 'Término municipal de Sevilla', (0, 1, 2, 4), fuentes, CRS)
    fig.savefig(O + nombre, dpi=200); plt.close(fig); print('ok', nombre)


def rotulos(ax, cuales=None):
    nombres = {'Casco Antiguo': (235400, 4142900), 'Triana': (233300, 4141700), 'Los Remedios': (234100, 4139300),
               'Nervión': (238400, 4141300), 'Macarena': (236000, 4145200), 'Norte': (238600, 4147300),
               'Este-Alcosa-\nTorreblanca': (245200, 4143400), 'Cerro-Amate': (240600, 4139300), 'Sur': (237300, 4137300),
               'Bellavista-\nLa Palmera': (236500, 4134600), 'San Pablo-\nSanta Justa': (240000, 4143900)}
    for _, d in DIST.iterrows():
        t = ETQ.get(d['name'], d['name'])
        if cuales and t.replace('\n', ' ') not in cuales and t not in cuales: continue
        c = d.geometry.representative_point() if t not in POS else POS[t]
        x, y = (c.x, c.y) if hasattr(c, 'x') else c
        rot(ax, x, y, t, 8, ha='center', va='center', style='italic', color='#333')
    rot(ax, 232600, 4146200, 'Río Guadalquivir', 8.5, style='italic', color='#1d4f80', rotation=72, ha='center')


ETQ = {'Distrito San Pablo-Santa Justa': 'San Pablo-\nSanta Justa', 'Distrito Macarena': 'Macarena', 'Distrito Norte': 'Norte',
       'Distrito Este-Alcosa-Torreblanca': 'Este-Alcosa-\nTorreblanca', 'Distrito Cerro-Amate': 'Cerro-Amate', 'Distrito Sur': 'Sur',
       'Distrito Bellavista-La Palmera': 'Bellavista-\nLa Palmera'}
POS = {'Triana': (233650, 4142350), 'Los Remedios': (234350, 4139350)}
# --- clases de tiempo comunes a ambulancia y dron
TC = [0, 2, 3, 4, 5, 6, 8, 10, 15, 99]
TCOL = ['#0f5a3a', '#3d8f4f', '#8cbf6a', '#f1e7a0', '#f6c86b', '#ec9346', '#d65a31', '#a8261e', '#5c1010']
TLAB = ['< 2', '2 – 3', '3 – 4', '4 – 5', '5 – 6', '6 – 8', '8 – 10', '10 – 15', '> 15']
CM, NM = ListedColormap(TCOL), BoundaryNorm(TC, len(TCOL))


def leyenda_tiempo(fig, px, campo, y=.83):
    items = [('head', None, 'Minutos hasta el desfibrilador (población)')]
    for i, t in enumerate(TLAB):
        m = (ED[campo] >= TC[i]) & (ED[campo] < TC[i + 1])
        items.append(('fill', {'fc': TCOL[i], 'ec': '#555'}, f'{t}   ({fmt(pct(m))} %)'))
    return leyenda2(fig, px, items, y)


# ---------------------------------------------------------------- 1. Ambulancia
fig, ax, ext, px = base_mapa('El desfibrilador hoy: la ambulancia',
                             'Minutos hasta que llega la ambulancia a cada edificio residencial desde los hospitales con urgencias (ex ante)')
ED.plot(ax=ax, column='tA_normal', cmap=CM, norm=NM, edgecolor='face', lw=.25, zorder=2)
HOSP.plot(ax=ax, marker='P', color='white', markersize=170, zorder=6)
HOSP.plot(ax=ax, marker='P', color=ROJO, markersize=95, edgecolor=TINTA, lw=.5, zorder=6.1)
for _, r in HOSP.iterrows():
    rot(ax, r.geometry.x + 350, r.geometry.y + 250, r.nombre, 8.5, fontweight='bold', color=ROJO)
rotulos(ax)
cab2(fig, px, .86, 'Leyenda'); y = leyenda_tiempo(fig, px, 'tA_normal')
y = leyenda2(fig, px, [('point', {'m': 'P', 'fc': ROJO, 'ms': 8}, 'Hospital público con urgencias (origen)')], y - .005)
cab2(fig, px, y - .015, 'Comentario')
comentario2(fig, px, y - .042,
            f'Ruta más corta por la red viaria (Dijkstra) desde el Virgen del Rocío, el Virgen Macarena y el Virgen de Valme, '
            f'a 27,1 km/h de media urbana y con 60 s de activación.\n'
            f'Solo el {fmt(pct(ED.tA_normal <= 4))} % de los sevillanos tiene el desfibrilador a cuatro minutos o menos; '
            f'el tiempo medio es de {fmt((ED.tA_normal * ED.pob).sum() / P)} min. Sevilla Este, Alcosa y Torreblanca superan los 10 min, '
            'y Triana y Los Remedios, al otro lado del río, no tienen a nadie dentro del umbral.')
acabar(fig, ax, ext, px, 'drones_1_ambulancia.png')

# ---------------------------------------------------------------- 2. Dron
fig, ax, ext, px = base_mapa('El desfibrilador en el aire: la red de drones',
                             'Minutos hasta que llega el dron desde los cuatro parques de bomberos y el Parque Oeste propuesto en Los Gordales')
ED.plot(ax=ax, column='tD_5bases', cmap=CM, norm=NM, edgecolor='face', lw=.25, zorder=2)
ALC.boundary.plot(ax=ax, color=AZUL, lw=1, ls=(0, (5, 3)), zorder=5)
ex, pr = BASES[BASES.tipo == 'existente'], BASES[BASES.tipo != 'existente']
ex.plot(ax=ax, marker='^', color=AZUL, markersize=130, edgecolor='white', lw=1, zorder=6)
pr.plot(ax=ax, marker='^', color='white', markersize=130, edgecolor=AZUL, lw=1.6, zorder=6)
off = {0: (300, -650), 1: (350, 200), 2: (350, 200), 3: (350, 200), 4: (0, -900)}
for i, r in BASES.iterrows():
    t = r.nombre.replace('Parque Oeste propuesto (Los Gordales)', 'Los Gordales\n(Parque Oeste propuesto)').replace('Parque ', '')
    dx, dy = off[i]
    rot(ax, r.geometry.x + dx, r.geometry.y + dy, t, 8.3, fontweight='bold', color=AZUL, ha='left' if dx > 0 else 'center')
rotulos(ax, ['Casco Antiguo', 'Triana', 'Los Remedios'])
cab2(fig, px, .86, 'Leyenda'); y = leyenda_tiempo(fig, px, 'tD_5bases')
y = leyenda2(fig, px, [('point', {'m': '^', 'fc': AZUL, 'ms': 8}, 'Base en parque de bomberos existente'),
                       ('point', {'m': '^', 'fc': 'white', 'ms': 8}, 'Base en el Parque Oeste propuesto'),
                       ('line', {'c': AZUL, 'lw': 1, 'ls': (0, (5, 3))}, 'Alcance en 4 min (2,5 km)')], y - .005)
cab2(fig, px, y - .015, 'Comentario')
comentario2(fig, px, y - .042,
            'Vuelo en línea recta desde la base más cercana a 60 km/h y 60 m sobre el suelo, con 45 s para despegar y 45 s para bajar y soltar el desfibrilador.\n'
            f'Con estas cinco bases, el {fmt(pct(ED.tD_5bases <= 4))} % de la población queda a cuatro minutos o menos y el tiempo medio baja a '
            f'{fmt((ED.tD_5bases * ED.pob).sum() / P)} min. Solo quedan fuera los bordes de Sevilla Este, Bellavista y algunos núcleos del norte.')
acabar(fig, ax, ext, px, 'drones_2_dron.png')

# ---------------------------------------------------------------- 3. Ganancia
GC = [-99, 0, 2, 4, 6, 8, 10, 99]
GCOL = ['#8c2d2d', '#e8e1cf', '#c6dbea', '#8fb8d8', '#4f8cc0', '#22609c', '#0d3466']
GLAB = ['La ambulancia llega antes', '0 – 2', '2 – 4', '4 – 6', '6 – 8', '8 – 10', '> 10']
fig, ax, ext, px = base_mapa('Los minutos que gana el dron',
                             'Diferencia entre el tiempo de la ambulancia y el del dron desde las cinco bases, por edificio residencial')
ED.plot(ax=ax, column='ganancia', cmap=ListedColormap(GCOL), norm=BoundaryNorm(GC, len(GCOL)), edgecolor='face', lw=.25, zorder=2)
HOSP.plot(ax=ax, marker='P', color=ROJO, markersize=80, edgecolor='white', lw=.6, zorder=6)
BASES.plot(ax=ax, marker='^', color=AZUL, markersize=100, edgecolor='white', lw=1, zorder=6)
rotulos(ax)
items = [('head', None, 'Minutos de ventaja del dron (población)')]
for i, t in enumerate(GLAB):
    m = (ED.ganancia >= GC[i]) & (ED.ganancia < GC[i + 1])
    items.append(('fill', {'fc': GCOL[i], 'ec': '#555'}, f'{t}   ({fmt(pct(m))} %)'))
items += [('point', {'m': 'P', 'fc': ROJO, 'ms': 8}, 'Hospital con urgencias'), ('point', {'m': '^', 'fc': AZUL, 'ms': 8}, 'Base de drones')]
cab2(fig, px, .86, 'Leyenda'); y = leyenda2(fig, px, items, .83)
cab2(fig, px, y - .015, 'Comentario')
comentario2(fig, px, y - .042,
            f'El dron llega antes que la ambulancia al {fmt(pct(ED.ganancia > 0))} % de la población. La ambulancia solo gana en las manzanas que rodean '
            'los hospitales, donde sale casi en la puerta.\n'
            'Por distritos, la ventaja media es máxima en Este-Alcosa-Torreblanca (11,9 min), Triana (6,7) y Cerro-Amate (6,3): '
            'la periferia este y el oeste del río, justo donde hoy la ambulancia es más lenta.')
acabar(fig, ax, ext, px, 'drones_3_ganancia.png')

# ---------------------------------------------------------------- 4. Red óptima
OC = {'B1 Nervión': '#c9a26b', 'B2 Sevilla Este': '#8fae8b', 'B3 Distrito Sur': '#b48bab', 'B4 Distrito Norte': '#88a9c4'}
fig, ax, ext, px = base_mapa('La red óptima: cuatro bases',
                             'Modelo de máxima cobertura a 4 minutos y área de influencia de cada base (ex post)')
for k, c in OC.items():
    s = ED[ED.base_optima == k]
    s.plot(ax=ax, color=c, edgecolor=c, lw=.25, zorder=2)
    s[s.tD_optimas > 4].plot(ax=ax, color='white', alpha=.55, lw=0, zorder=2.1)
BASES.plot(ax=ax, marker='^', color='white', markersize=70, edgecolor='#666', lw=.9, zorder=5.5)
OPT.plot(ax=ax, marker='o', color=ROJO, markersize=150, edgecolor='white', lw=1.4, zorder=6)
for _, r in OPT.iterrows():
    rot(ax, r.geometry.x + 380, r.geometry.y + 280, r.nombre, 9.5, fontweight='bold', color=ROJO)
rotulos(ax, ['Triana', 'Los Remedios'])
items = [('head', None, 'Área de influencia (edificios a los que llega antes)')]
items += [('fill', {'fc': c, 'ec': '#555'}, k) for k, c in OC.items()]
items += [('fill', {'fc': '#e6e2da', 'ec': '#555'}, 'Tono claro: más de 4 min desde su base'),
          ('point', {'m': 'o', 'fc': ROJO, 'ms': 8}, 'Base óptima'),
          ('point', {'m': '^', 'fc': 'white', 'ms': 7}, 'Parque de bomberos o Los Gordales')]
cab2(fig, px, .86, 'Leyenda'); y = leyenda2(fig, px, items, .83)
# tabla
cab2(fig, px, y - .012, 'Umbral y alcance de cada base')
cols = [px, px + .085, px + .145, px + .2, px + .25]
y -= .04
for x, t in zip(cols, ['Base', 'Población', 'Paradas/año', '≤ 4 min', 'Alcance']):
    fig.text(x, y, t, fontsize=8, style='italic', color=SEPIA, va='center')
for _, r in OPT.iterrows():
    y -= .019
    vals = [r.nombre, f'{r.poblacion:,}'.replace(',', '.'), fmt(r.paradas_ano), f'{fmt(r.pct_4min)} %', f'{fmt(r.alcance_km)} km']
    for x, t in zip(cols, vals): fig.text(x, y, t, fontsize=8.4, va='center')
fig.add_artist(plt.Line2D([px, 0.955], [y - .011, y - .011], transform=fig.transFigure, color=TINTA, lw=.35))
comentario2(fig, px, y - .02,
            f'Una sola base bien situada cubre el 46,4 % de la población; cuatro, el {fmt(pct(ED.tD_optimas <= 4))} %, más que las cinco bases de la lámina anterior. '
            'Tres de las cuatro quedan a menos de 610 m de un parque existente: la red se puede montar casi entera sobre los parques actuales, con una sola base nueva en Sevilla Este.')
acabar(fig, ax, ext, px, 'drones_4_red_optima.png', distritos=False)

# ---------------------------------------------------------------- 5. Espacio aéreo
fig, ax, ext, px = base_mapa('El límite real: el espacio aéreo',
                             'Zonas geográficas para drones (UAS) de ENAIRE sobre la población y las bases de la red')
dens = ED.pob / ED.area * 10000
DC = [0, 50, 150, 400, 1e9]; DCOL = ['#e4e0d8', '#c4bdb1', '#968d80', '#5f574d']
ED.plot(ax=ax, color=[DCOL[np.searchsorted(DC, v, side='right') - 1] for v in dens], edgecolor='face', lw=.25, zorder=2)
ZC = {'Aeropuerto de Sevilla (zona interior)': ROJO, 'Helipuerto Isla de la Cartuja': '#d9822b',
      'Helipuerto Hospital Muñoz Cariñanos': '#d9822b', 'Helipuerto El Copero': '#d9822b', 'Aeropuerto (anillo exterior, 45 m)': '#7a4c8f'}
ext_ring = ENA[ENA.zona.str.contains('exterior')]
inn = ENA[~ENA.zona.str.contains('exterior')]
for _, r in inn.iterrows():
    gpd.GeoSeries([r.geometry], crs=ENA.crs).plot(ax=ax, fc=ZC[r.zona], alpha=.18, ec='none', zorder=3)
    gpd.GeoSeries([r.geometry], crs=ENA.crs).boundary.plot(ax=ax, color=ZC[r.zona], lw=1.2, zorder=4.6)
    c = r.geometry.intersection(MUN.unary_union).representative_point() if r.geometry.intersects(MUN.unary_union) else r.geometry.representative_point()
    t = r.zona.replace(' (zona interior)', '').replace('Helipuerto Hospital ', 'Helipuerto\n').replace('Helipuerto Isla de la ', 'Helipuerto\n').replace('Helipuerto El', 'Helipuerto\nEl')
    rot(ax, c.x, c.y, t, 8.3, ha='center', va='center', fontweight='bold', color=ZC[r.zona])
BASES.plot(ax=ax, marker='^', color=AZUL, markersize=110, edgecolor='white', lw=1, zorder=6)
cab2(fig, px, .86, 'Leyenda')
y = leyenda2(fig, px, [('head', None, 'Zonas geográficas UAS (ENAIRE)'),
                       ('fill', {'fc': '#e9b8b3', 'ec': ROJO}, 'Aeropuerto, zona interior: no se vuela sin coordinación'),
                       ('fill', {'fc': '#f2d3b3', 'ec': '#d9822b'}, 'Helipuertos: no se vuela sin coordinación'),
                       ('head', None, 'Habitantes por hectárea construida (edificio)')] +
             [('fill', {'fc': c, 'ec': '#555'}, t) for c, t in zip(DCOL, ['< 50', '50 – 150', '150 – 400', '> 400'])] +
             [('point', {'m': '^', 'fc': AZUL, 'ms': 8}, 'Base de drones (cinco bases)')], .83)
inside = ED.geometry.centroid.within(inn.unary_union)
nb = int(BASES.within(inn.unary_union).sum()); print('bases dentro', nb)
NB = {3: 'Tres', 4: 'Cuatro', 2: 'Dos', 5: 'Las cinco', 1: 'Una'}[nb]
cab2(fig, px, y - .015, 'Comentario')
comentario2(fig, px, y - .042,
            f'El {fmt(pct(inside))} % de los sevillanos vive bajo una zona en la que no se puede volar sin coordinación previa, '
            'y toda la ciudad está dentro de la zona de control del aeropuerto. ' + f'{NB} de las cinco bases quedan dentro.\n'
            'El clima no es el problema (se podría volar el 98,2 % de las horas de 2023-2025): la red solo es viable con un protocolo '
            'permanente de emergencias acordado con AENA, ENAIRE y los helipuertos.')
acabar(fig, ax, ext, px, 'drones_5_espacio_aereo.png',
       fuentes='ENAIRE, zonas geográficas UAS (Drones_ZG), dic. 2026; Catastro INSPIRE 2026; INE 2025; OpenStreetMap. Cálculos propios.')
