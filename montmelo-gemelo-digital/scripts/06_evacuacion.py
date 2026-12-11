# -*- coding: utf-8 -*-
"""06_evacuacion.py · ¿Cuánto se tarda en vaciar Montmeló?
Red peatonal de OSM + orígenes (gradas y zonas de pie) + destinos (estaciones,
lanzaderas, aparcamientos) + supuestos de capacidad editables (supuestos.json).
Salida: capas en evacuacion.gpkg y tabla de escenarios."""
import json, sys, math, numpy as np, pandas as pd, geopandas as gpd, networkx as nx
from shapely.geometry import LineString, Point
from pyproj import Transformer
RED, REC, TEL, OUT, SUP = sys.argv[1:6]
S = json.load(open(SUP, encoding='utf-8'))
tr = Transformer.from_crs(4326, 25831, always_xy=True)

# ---------------- red peatonal
osm = json.load(open(RED))
NO_PIE = {'motorway', 'motorway_link', 'trunk', 'trunk_link', 'raceway', 'construction', 'proposed'}
G = nx.Graph(); aristas = []
for e in osm['elements']:
    if e['type'] != 'way': continue
    t = e['tags']; hw = t.get('highway')
    if hw in NO_PIE or t.get('foot') == 'no' or t.get('access') in ('no', 'private') and hw not in ('service', 'track', 'footway', 'path'):
        continue
    xy = [tr.transform(g['lon'], g['lat']) for g in e['geometry']]
    for a, b in zip(xy[:-1], xy[1:]):
        ka = (round(a[0], 1), round(a[1], 1)); kb = (round(b[0], 1), round(b[1], 1))
        d = math.dist(a, b)
        G.add_edge(ka, kb, w=d, hw=hw)
G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
nodos = np.array(list(G.nodes))
def nodo(p):
    i = ((nodos - np.array(p)) ** 2).sum(1).argmin(); return tuple(nodos[i]), float(np.sqrt(((nodos[i] - np.array(p)) ** 2).sum()))

# ---------------- orígenes
gr = gpd.read_file(REC, layer='gradas')
con = gr[gr.altura_m >= S['altura_min_grada_m']].copy()
con['personas'] = (con.area_m2 / S['m2_por_asiento']).round()
asientos = int(con.personas.sum())
pie_total = S['asistentes_domingo'] - asientos
eje = gpd.read_file(TEL, layer='telemetria_PIA_v61_tramos')
linea = LineString([c for g in eje.geometry for c in g.coords])
pts = [linea.interpolate(d) for d in np.arange(0, linea.length, S['paso_zonas_pie_m'])]
# zonas de pie: puntos a lo largo de la pista, desplazados 40 m hacia fuera del recinto
cx, cy = linea.centroid.x, linea.centroid.y
pie = []
for p in pts:
    v = np.array([p.x - cx, p.y - cy]); v = v / np.linalg.norm(v)
    q = Point(p.x + v[0] * 40, p.y + v[1] * 40)
    if min(q.distance(g) for g in con.geometry) > 60:  # no duplicar donde ya hay grada
        pie.append(q)
orig = [dict(nombre=r.nombre, tipo='grada', personas=r.personas, geometry=r.geometry.centroid) for r in con.itertuples()]
orig += [dict(nombre=f'Zona de pie {i+1}', tipo='pie', personas=round(pie_total / len(pie)), geometry=q) for i, q in enumerate(pie)]
O = gpd.GeoDataFrame(orig, crs=25831)

# ---------------- destinos
dest = []
for n, v_ in S['destinos'].items():
    x, y = v_['xy'] if 'xy' in v_ else tr.transform(*v_['lonlat']); dest.append(dict(nombre=n, modo=v_['modo'], geometry=Point(x, y)))
PU = gpd.GeoDataFrame([dict(nombre=k, precision=v_['precision'], geometry=Point(v_['xy'])) for k, v_ in S['puertas'].items() if not k.startswith('_')], crs=25831)
ap = gpd.read_file(REC, layer='aparcamientos')
ap = ap[~ap.nombre.isin(S['aparcamientos_excluidos'])]
for r in ap.itertuples():
    dest.append(dict(nombre='Aparcamiento ' + (r.nombre or str(r.osm_id)), modo='coche', geometry=r.geometry.centroid, plazas=round(r.area_m2 / S['m2_por_plaza'])))
D = gpd.GeoDataFrame(dest, crs=25831)

# ---------------- tiempos a pie (Dijkstra desde cada destino)
v = S['velocidad_pie_ms']
dist = {}
for j, d in D.iterrows():
    n, off = nodo((d.geometry.x, d.geometry.y))
    dist[j] = (nx.single_source_dijkstra_path_length(G, n, weight='w'), off, n)
# salida obligatoria por una puerta: distancia = origen -> puerta -> destino
dpu = {}
for k, pu in PU.iterrows():
    n_, off_ = nodo((pu.geometry.x, pu.geometry.y))
    dpu[k] = (nx.single_source_dijkstra_path_length(G, n_, weight='w'), off_, n_)
rutas = []
filas = []
for i, o in O.iterrows():
    n, off = nodo((o.geometry.x, o.geometry.y))
    for modo in ('tren_a_pie', 'lanzadera', 'coche', 'tren_parets'):
        cand = [(dpu[k][0].get(n, np.inf) + off + 2 * dpu[k][1] + dist[j][0].get(dpu[k][2], np.inf) + dist[j][1], j, k)
                for j in D.index if D.at[j, 'modo'] == modo for k in PU.index]
        if not cand: continue
        m, j, k = min(cand)
        filas.append(dict(origen=o.nombre, tipo=o.tipo, personas=o.personas, modo=modo, destino=D.at[j, 'nombre'], puerta=PU.at[k, 'nombre'], dist_m=round(m), min_a_pie=round(m / v / 60, 1)))
        if modo in ('tren_a_pie', 'lanzadera'):
            path = nx.shortest_path(G, n, dpu[k][2], weight='w')[:-1] + nx.shortest_path(G, dpu[k][2], dist[j][2], weight='w')
            cuota = S['escenarios'][S['escenario_mapa']]['tren' if modo == 'tren_a_pie' else modo]
            rutas.append(dict(origen=o.nombre, modo=modo, puerta=PU.at[k, 'nombre'], personas=round(o.personas * cuota), min_a_pie=round(m / v / 60, 1), geometry=LineString(path)))
T = pd.DataFrame(filas)

# ---------------- carga de la red (personas por tramo, si todos los de tren van andando o a la lanzadera)
R = gpd.GeoDataFrame(rutas, crs=25831)
carga = {}
for r in R.itertuples():
    c = list(r.geometry.coords)
    for a, b in zip(c[:-1], c[1:]):
        k = tuple(sorted([a, b])); carga[k] = carga.get(k, 0) + r.personas
C = gpd.GeoDataFrame([dict(personas=p, geometry=LineString(k)) for k, p in carga.items()], crs=25831)

# ---------------- escenarios
cap = S['capacidad_personas_hora']
plazas = int(D.plazas.fillna(0).sum())
esc = []
for nombre, rep in S['escenarios'].items():
    fila = dict(escenario=nombre)
    peor = 0
    for modo, cuota in rep.items():
        pers = S['asistentes_domingo'] * cuota
        tt = T[T.modo == (modo if modo != 'tren' else 'tren_a_pie')]
        # tiempo a pie del 95 % de las personas de ese modo (ponderado)
        tt = tt.sort_values('min_a_pie'); cum = tt.personas.cumsum() / tt.personas.sum()
        pie95 = float(tt.min_a_pie[cum >= 0.95].iloc[0]) if len(tt) else 0
        if modo == 'tren':
            h = pers / cap['rodalies_montmelo'] + 0  # cola en la estación
        elif modo == 'lanzadera':
            h = pers / cap['lanzaderas']
        elif modo == 'coche':
            h = pers / S['ocupantes_por_coche'] / cap['salida_vehiculos_vh']
        else:
            h = pers / cap['autocares']
        tot = pie95 / 60 + h
        fila[f'{modo}_personas'] = round(pers); fila[f'{modo}_h'] = round(tot, 1); peor = max(peor, tot)
        if modo == 'coche':
            fila['coches'] = round(pers / S['ocupantes_por_coche']); fila['plazas_osm'] = plazas
    fila['vaciado_h'] = round(peor, 1)
    esc.append(fila)
E = pd.DataFrame(esc)

for lyr, df in (('origenes', O), ('destinos', D), ('puertas', PU), ('rutas', R), ('carga_red', C)):
    df.to_file(OUT, layer=lyr, driver='GPKG')
T.to_csv(OUT.replace('.gpkg', '_tiempos.csv'), index=False)
E.to_csv(OUT.replace('.gpkg', '_escenarios.csv'), index=False)
print('asientos', asientos, 'pie', pie_total, 'zonas pie', len(pie), 'plazas', plazas, 'nodos', G.number_of_nodes())
print(T.groupby('modo').apply(lambda t: pd.Series(dict(min_med=np.average(t.min_a_pie, weights=t.personas), min_max=t.min_a_pie.max()))).round(1).to_string())
print(E.to_string())
print(T.groupby('puerta').personas.sum().div(4).round().to_string())
print(T[T.modo=='tren_a_pie'].groupby('puerta').personas.sum().to_string())
