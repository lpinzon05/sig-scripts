"""08 - Que parte de la pista se ve desde cada grada.
Linea de vision sobre el MDS LiDAR 0,5 m (ICGC 2021, incluye arboles y edificios) desde el centro de cada
franja de grada (ojo = superficie + 1,2 m) hasta puntos de la trazada cada 10 m (coche = MDT + 1,0 m).
Se ignoran obstaculos a menos de 12 m del espectador y dentro de la huella de su propia grada. Graderia principal cubierta:
ojo a MDT + 60 % de la altura de la cubierta (aprox.).
Uso: python 08_visibilidad_gradas.py <MONTMELO_GEMELO> <telemetria_25831.csv> <salida>"""
import sys, numpy as np, pandas as pd, geopandas as gpd, rasterio
from scipy.ndimage import map_coordinates
from shapely.geometry import LineString, Point
B, TEL, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2], sys.argv[3].rstrip('/')+'/'
def leer(p):
    with rasterio.open(p) as r: return r.read(1).astype('float32'), r.transform
mds, tr = leer(B+'datos/raster/mds_050_circuito.tif'); mdt, _ = leer(B+'datos/raster/mdt_050_circuito.tif')
inv = ~tr
def z(a, x, y):
    c, r = inv * (np.asarray(x), np.asarray(y)); return map_coordinates(a, [r, c], order=1, mode='nearest')

t = pd.read_csv(TEL)
xc, yc = 'x_25831', 'y_25831'
linea = LineString(t[[xc, yc]].values)
dists = np.arange(0, linea.length, 10.0)
pts = np.array([linea.interpolate(d).coords[0] for d in dists])
zt = z(mdt, pts[:, 0], pts[:, 1]) + 1.0

fr = gpd.read_file(B+'resultados/recinto.gpkg', layer='gradas_escalonadas')
cen = fr.geometry.representative_point()
ox, oy = cen.x.values, cen.y.values
zo = z(mds, ox, oy) + 1.2
cub = fr.grada.eq('Graderia principal').values
zo[cub] = z(mdt, ox[cub], oy[cub]) + 0.6 * fr.altura_m.values[cub]

from rasterio import features
gr = gpd.read_file(B+'resultados/recinto.gpkg', layer='gradas')
nombres = sorted(fr.grada.unique()); gid = {n: k+1 for k, n in enumerate(nombres)}
huella = features.rasterize(((g.buffer(3), gid[n]) for n, g in zip(gr.nombre, gr.geometry) if n in gid),
                            out_shape=mds.shape, transform=tr, fill=0, dtype='int32')
def idg(x, y):
    c, r = inv * (x, y); r = np.clip(r.astype(int), 0, mds.shape[0]-1); c = np.clip(c.astype(int), 0, mds.shape[1]-1)
    return huella[r, c]
vis = np.zeros((len(fr), len(pts)), bool)
for i in range(len(fr)):
    dx, dy = pts[:, 0] - ox[i], pts[:, 1] - oy[i]; D = np.hypot(dx, dy)
    ok = D < 1500
    s = np.arange(12.0, 1500, 1.0)                       # muestras a 1 m
    frac = s[None, :] / D[:, None]
    valid = frac < 0.995
    X = ox[i] + dx[:, None] * frac; Y = oy[i] + dy[:, None] * frac
    zr = zo[i] + (zt - zo[i])[:, None] * frac
    zs = z(mds, X.ravel(), Y.ravel()).reshape(X.shape)
    propia = idg(X.ravel(), Y.ravel()).reshape(X.shape) == gid[fr.grada.iloc[i]]
    bloqueado = ((zs > zr + 0.2) & valid & ~propia).any(1)
    vis[i] = ok & ~bloqueado & (D > 12)
fr['pct_pista_visible'] = (vis.mean(1) * 100).round(1)
fr['m_pista_visibles'] = vis.sum(1) * 10
fr.to_file(OUT+'visibilidad_gradas.gpkg', layer='franjas_visibilidad', driver='GPKG')
g = pd.DataFrame({'grada': fr.grada})
rows = []
for n, idx in g.groupby('grada').groups.items():
    v = vis[np.array(idx)]
    rows.append({'grada': n, 'pct_medio_franja': round(v.mean()*100, 1),
                 'pct_union_grada': round(v.any(0).mean()*100, 1),
                 'mejor_franja_pct': round(v.mean(1).max()*100, 1), 'franjas': len(idx)})
rk = pd.DataFrame(rows).sort_values('pct_medio_franja', ascending=False)
rk.to_csv(OUT+'visibilidad_ranking_gradas.csv', index=False)
seg = gpd.GeoDataFrame({'dist_m': dists, 'n_franjas_ven': vis.sum(0),
                        'n_gradas_ven': [len(set(fr.grada[vis[:, j]])) for j in range(len(pts))]},
                       geometry=[Point(p) for p in pts], crs=fr.crs)
seg.to_file(OUT+'visibilidad_gradas.gpkg', layer='pista_cada_10m', driver='GPKG')
print(rk.to_string(index=False)); print('tramos sin ninguna grada:', (seg.n_franjas_ven == 0).mean()*100, '%')
