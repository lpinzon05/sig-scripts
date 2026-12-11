"""09 - Comparar la vuelta rapida de PIA (v61, 1:15.743) con NOR, VER y LEC. GP 2025, sesion 9971 (OpenF1).
Distancia = integral de la velocidad (car_data ~3,7 Hz) reescalada a la longitud de la trazada georreferenciada.
Posicion en el mapa: por distancia sobre la trazada de PIA (Helmert/ICP, fase 1).
Uso: python 09_comparar_vueltas.py <carpeta telemetria> <telemetria_PIA_v61_25831.csv> <salida>"""
import sys, json, numpy as np, pandas as pd, geopandas as gpd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import LineString, Point
T, CSV, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2], sys.argv[3].rstrip('/')+'/'
plt.rcParams['font.family'] = 'serif'
pia = pd.read_csv(CSV); pia = pia[(pia.t_s >= 0) & (pia.t_s <= 75.743)]; linea = LineString(pia[['x_25831', 'y_25831']].values); L = linea.length

def cargar(car, t0, dur):
    c = pd.DataFrame(car); c['date'] = pd.to_datetime(c['date'], format='ISO8601'); c = c.sort_values('date')
    t0 = pd.Timestamp(t0); c['t'] = (c.date - t0).dt.total_seconds()
    c = c[(c.t >= -1) & (c.t <= dur + 1)]
    v = c.speed.values / 3.6; t = c.t.values
    d = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * np.diff(t))]
    d -= np.interp(0, t, d); d *= L / np.interp(dur, t, d)       # 0 en la salida, L en la llegada
    return pd.DataFrame(dict(t=t, d=d, v=c.speed.values, freno=c.brake.values, marcha=c.n_gear.values, acel=c.throttle.values))

laps = json.load(open(T+'laps_81_2025.json')); l81 = [l for l in laps if l['lap_number'] == 61][0]
V = {'PIA': cargar(json.load(open(T+'car_data_81_vuelta61.json')), l81['date_start'], l81['lap_duration'])}
dur = {'PIA': l81['lap_duration']}; num = {'PIA': 61}
for n, cod in [(4, 'NOR'), (1, 'VER'), (16, 'LEC')]:
    j = json.load(open(T+f'2025_Race_{n}_vrapida.json')); v = j['vuelta']
    V[cod] = cargar(j['car_data'], v['date_start'], v['lap_duration']); dur[cod] = v['lap_duration']; num[cod] = v['lap_number']
D = np.arange(0, L, 5.0)
tt = {k: np.interp(D, v.d, v.t) for k, v in V.items()}
vv = {k: np.interp(D, v.d, v.v) for k, v in V.items()}
fmt = lambda s: f"{int(s//60)}:{s%60:06.3f}"
res = pd.DataFrame([dict(piloto=k, vuelta=num[k], tiempo=fmt(dur[k]), dif_vs_PIA_s=round(dur[k]-dur['PIA'], 3),
                         vmax_kmh=int(V[k].v.max()), vmin_kmh=int(V[k][(V[k].d > 0) & (V[k].d < L)].v.min())) for k in V])
res.to_csv(OUT+'comparacion_vueltas_resumen.csv', index=False); print(res.to_string(index=False))

# frenadas: inicio de cada frenada (freno 0->1) por piloto
fr = []
for k in ['PIA', 'NOR']:
    v = V[k]; on = np.where((v.freno.values[1:] >= 1) & (v.freno.values[:-1] < 1))[0] + 1
    for i in on:
        if 0 <= v.d.iloc[i] < L:
            p = linea.interpolate(v.d.iloc[i]); fr.append(dict(piloto=k, dist_m=round(v.d.iloc[i], 1), vel_kmh=int(v.v.iloc[i]), geometry=p))
frg = gpd.GeoDataFrame(fr, crs=25831); frg.to_file(OUT+'comparacion_vueltas.gpkg', layer='frenadas_PIA_NOR', driver='GPKG')

# minisectores de 100 m: quien gana y cuanto (PIA vs NOR)
ms = []
for a in np.arange(0, L, 100.0):
    b = min(a+100, L); seg = LineString([linea.interpolate(x).coords[0] for x in np.linspace(a, b, 11)])
    tp = np.interp(b, D, tt['PIA']) - np.interp(a, D, tt['PIA']); tn = np.interp(b, D, tt['NOR']) - np.interp(a, D, tt['NOR'])
    ms.append(dict(desde_m=int(a), hasta_m=int(b), t_PIA_s=round(tp, 3), t_NOR_s=round(tn, 3), gana_PIA_s=round(tn-tp, 3),
                   vmed_PIA=round(np.mean(vv['PIA'][(D >= a) & (D < b)]), 1), vmed_NOR=round(np.mean(vv['NOR'][(D >= a) & (D < b)]), 1), geometry=seg))
msg = gpd.GeoDataFrame(ms, crs=25831); msg.to_file(OUT+'comparacion_vueltas.gpkg', layer='minisectores_PIA_vs_NOR', driver='GPKG')

json.dump(dict(D=D.tolist(), v={k: list(map(float, a)) for k, a in vv.items()}, tt={k: list(map(float, a)) for k, a in tt.items()},
               num=num, t={k: fmt(d) for k, d in dur.items()}), open(OUT+'_curvas.json', 'w'))
# grafico
col = {'PIA': '#a61e22', 'NOR': '#1f4e79', 'VER': '#8a8a8a', 'LEC': '#c9a227'}
fig, (a1, a2) = plt.subplots(2, 1, figsize=(13, 8), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
for k in ['LEC', 'VER', 'NOR', 'PIA']:
    a1.plot(D, vv[k], color=col[k], lw=1.6 if k in ('PIA', 'NOR') else .9, label=f"{k} v{num[k]}  {fmt(dur[k])}")
    if k != 'PIA': a2.plot(D, tt[k]-tt['PIA'], color=col[k], lw=1.6 if k == 'NOR' else .9)
a2.axhline(0, color=col['PIA'], lw=1); a1.set_ylabel('Velocidad (km/h)'); a2.set_ylabel('Diferencia con PIA (s)\n(+ = va por detrás)')
a2.set_xlabel('Distancia desde la línea de meta (m)'); a1.legend(frameon=False, ncol=4, loc='lower center')
for ax in (a1, a2): ax.spines[['top', 'right']].set_visible(False); ax.grid(alpha=.25)
a1.set_title('Vuelta rápida de cada piloto, carrera del 1 de junio de 2025 en Montmeló', fontsize=13)
fig.text(0.01, -0.01, 'Datos: OpenF1 (api.openf1.org), car_data ~3,7 Hz. Distancia por integración de la velocidad. Elaboración: Laura Pinzón.', fontsize=8)
plt.tight_layout(); plt.savefig(OUT+'grafico_comparacion_vueltas.png', dpi=130, bbox_inches='tight')
print('PIA gana en', (msg.gana_PIA_s > 0).sum(), 'de', len(msg), 'minisectores; top:', msg.nlargest(3, 'gana_PIA_s')[['desde_m', 'gana_PIA_s']].values.tolist(),
      'pierde:', msg.nsmallest(3, 'gana_PIA_s')[['desde_m', 'gana_PIA_s']].values.tolist())
