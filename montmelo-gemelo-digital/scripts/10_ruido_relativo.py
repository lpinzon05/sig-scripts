"""10 - Ruido RELATIVO de los coches en carrera sobre el entorno (indicativo, no es un mapa de ruido oficial).
Fuentes: puntos de la trazada cada 20 m. Potencia relativa ~ 30*log10(v) + 10*log10(tiempo en el tramo)
(mas rapido = mas ruido, pero menos tiempo). Propagacion: divergencia esferica 20*log10(r), absorcion del
aire 0,005 dB/m y barrera del relieve (Maekawa, 500 Hz, max 20 dB) sobre el MDT LiDAR 2 m. Sin edificios,
vegetacion ni viento. Resultado en dB respecto al punto mas expuesto (0 dB).
Uso: python 10_ruido_relativo.py <MONTMELO_GEMELO> <telemetria_PIA_v61_25831.csv> <salida>"""
import sys, numpy as np, pandas as pd, rasterio
from scipy.ndimage import map_coordinates
from shapely.geometry import LineString
B, CSV, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2], sys.argv[3].rstrip('/')+'/'
with rasterio.open(B+'datos/raster/mdt_2m_zona.tif') as r: mdt = r.read(1).astype('float32'); tr = r.transform; prof = r.profile
mdt[mdt == -9999] = np.nan; mdt = np.where(np.isnan(mdt), np.nanmean(mdt), mdt); inv = ~tr
zf = lambda x, y: map_coordinates(mdt, [(inv*(x, y))[1], (inv*(x, y))[0]], order=1, mode='nearest')
t = pd.read_csv(CSV); t = t[(t.t_s >= 0) & (t.t_s <= 75.743)]
ln = LineString(t[['x_25831', 'y_25831']].values); dd = np.r_[0, np.cumsum(np.hypot(np.diff(t.x_25831), np.diff(t.y_25831)))]
ds = np.arange(10, ln.length, 20.0); S = np.array([ln.interpolate(d).coords[0] for d in ds])
v = np.interp(ds, dd, t.vel_kmh.values); dt = 20 / (v / 3.6)
Lw = 30*np.log10(v) + 10*np.log10(dt); Lw -= Lw.max()
zs = zf(S[:, 0], S[:, 1]) + 0.5
paso = 25.0
gx = np.arange(436000 + paso/2, 439000, paso); gy = np.arange(4604000 - paso/2, 4600000, -paso)
GX, GY = np.meshgrid(gx, gy); R = np.c_[GX.ravel(), GY.ravel()]; zr = zf(R[:, 0], R[:, 1]) + 4.0   # receptor ~ 1.er piso
lam = 343/500; f = np.linspace(0.02, 0.98, 40)
E = np.zeros(len(R))
for k in range(len(S)):
    dx, dy = R[:, 0]-S[k, 0], R[:, 1]-S[k, 1]; d = np.maximum(np.hypot(dx, dy), 5.0)
    X = S[k, 0] + dx[:, None]*f; Y = S[k, 1] + dy[:, None]*f
    zl = zs[k] + (zr - zs[k])[:, None]*f
    h = zf(X.ravel(), Y.ravel()).reshape(X.shape) - zl
    j = h.argmax(1); hm = h[np.arange(len(R)), j]; d1 = d*f[j]; d2 = d - d1
    delta = np.where(hm > 0, np.sqrt(d1**2+hm**2) + np.sqrt(d2**2+hm**2) - d, 0)
    N = 2*delta/lam; Ab = np.where(hm > 0, np.minimum(10*np.log10(3 + 20*N), 20), 0)
    L = Lw[k] - 20*np.log10(d) - 11 - 0.005*d - Ab
    E += 10**(L/10)
Lrel = 10*np.log10(E).reshape(GX.shape); Lrel -= Lrel.max()
p = prof.copy(); p.update(width=len(gx), height=len(gy), transform=rasterio.transform.from_origin(436000, 4604000, paso, paso), nodata=None, compress='deflate', dtype='float32')
with rasterio.open(OUT+'ruido_relativo_25m.tif', 'w', **p) as dst: dst.write(Lrel.astype('float32'), 1)
np.save(OUT+'_ruido_fuentes.npy', np.c_[S, v, Lw])
print('rango', Lrel.min(), Lrel.max())
