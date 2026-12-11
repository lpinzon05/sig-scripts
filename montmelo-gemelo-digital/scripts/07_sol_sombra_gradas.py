"""07 - Sol y sombra en las gradas el dia de carrera (GP 2025, 1-jun-2025).
Sombra arrojada por trazado de rayos sobre el MDS LiDAR ICGC 0,5 m (vuelo 2021).
Cielo despejado supuesto. Hora oficial (CEST, UTC+2).
Uso: python 07_sol_sombra_gradas.py <carpeta MONTMELO_GEMELO> <carpeta salida>"""
import sys, numpy as np, pandas as pd, geopandas as gpd, rasterio, pvlib
from rasterio import features
B, OUT = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
LAT, LON = 41.5700, 2.2611
CARRERA = pd.date_range('2025-06-01 15:00', '2025-06-01 16:30', freq='15min', tz='Europe/Madrid')
DIA = pd.date_range('2025-06-01 10:00', '2025-06-01 18:00', freq='30min', tz='Europe/Madrid')
CUBIERTAS = {'Graderia principal'}   # tribuna con cubierta (MDS = tejado): asientos a la sombra

with rasterio.open(B + 'datos/raster/mds_050_circuito.tif') as r:
    z = r.read(1).astype('float32'); tr = r.transform; prof = r.profile; nod = r.nodata
if nod is not None: z[z == nod] = np.nan
z = np.where(np.isfinite(z), z, -9999).astype('float32')
res = tr.a; H, W = z.shape

def sombra(az, el, dmax=150.0):
    """True = en sombra. az grados desde el norte (horario), el elevacion solar."""
    t = np.tan(np.radians(el)); dx, dy = np.sin(np.radians(az)), np.cos(np.radians(az))
    dmax = min(dmax, (np.nanmax(z) - np.nanmin(z[z > -9999])) / t + 1)
    sh = np.zeros_like(z, bool); prev = None
    for d in np.arange(res, dmax, res / 2):
        c, rr = int(round(dx * d / res)), int(round(-dy * d / res))   # columna, fila hacia el sol
        if (c, rr) == prev: continue
        prev = (c, rr)
        if abs(c) >= W or abs(rr) >= H: break
        src = z[max(rr, 0):H + min(rr, 0), max(c, 0):W + min(c, 0)]
        dst = (slice(max(-rr, 0), H + min(-rr, 0)), slice(max(-c, 0), W + min(-c, 0)))
        sh[dst] |= src > z[dst] + d * t + 0.3
    return sh

def soles(times):
    sp = pvlib.solarposition.get_solarposition(times, LAT, LON)
    return sp[['azimuth', 'apparent_elevation']]

franjas = gpd.read_file(B + 'resultados/recinto.gpkg', layer='gradas_escalonadas').reset_index(drop=True)
ids = features.rasterize(((g, i + 1) for i, g in enumerate(franjas.geometry)), out_shape=z.shape, transform=tr, fill=0, dtype='int32')
n = np.bincount(ids.ravel(), minlength=len(franjas) + 1)

def pct_sol(times, tag, guardar_mapa=False):
    sp = soles(times); acc = np.zeros(len(franjas) + 1); mapa = np.zeros(z.shape, 'float32')
    for t, (az, el) in sp.iterrows():
        if el <= 0: continue
        sun = ~sombra(az, el)
        acc += np.bincount(ids.ravel(), weights=sun.ravel(), minlength=len(franjas) + 1)
        if guardar_mapa: mapa += sun
        print(tag, t.strftime('%H:%M'), f'az {az:.0f} el {el:.0f}', flush=True)
    frac = acc[1:] / np.maximum(n[1:], 1) / len(sp) * 100
    if guardar_mapa:
        p = prof.copy(); p.update(dtype='float32', nodata=-1, count=1, compress='deflate')
        with rasterio.open(OUT + f'horas_sol_{tag}.tif', 'w', **p) as dst: dst.write(mapa / len(sp) * 100, 1)
    return frac, sp

f_car, sp_car = pct_sol(CARRERA, 'carrera', True)
f_dia, sp_dia = pct_sol(DIA, 'dia')
franjas['pct_sol_carrera'] = f_car.round(1); franjas['pct_sol_dia'] = f_dia.round(1)
franjas['cubierta'] = franjas.grada.isin(CUBIERTAS).map({True: 'si', False: 'no'})
franjas.loc[franjas.cubierta == 'si', ['pct_sol_carrera', 'pct_sol_dia']] = 0.0
franjas['area_m2'] = franjas.area.round(1)
franjas.to_file(OUT + 'sol_sombra_gradas.gpkg', layer='franjas_sol', driver='GPKG')
w = lambda d, c: np.average(d[c], weights=d.area_m2)
res_g = franjas.groupby('grada').apply(lambda d: pd.Series({
    'pct_sol_carrera': round(w(d, 'pct_sol_carrera'), 1), 'pct_sol_dia': round(w(d, 'pct_sol_dia'), 1),
    'cubierta': d.cubierta.iloc[0], 'franjas': len(d)})).sort_values('pct_sol_carrera')
res_g.to_csv(OUT + 'sol_sombra_por_grada.csv')
pd.concat([sp_car.assign(periodo='carrera'), sp_dia.assign(periodo='dia')]).round(1).to_csv(OUT + 'posicion_solar_1jun2025.csv')
print(res_g.to_string())
