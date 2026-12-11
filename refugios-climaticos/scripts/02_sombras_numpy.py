# Práctica 3 - Isócronas térmicas. Sombra proyectada sobre el MDS (mismo principio que GRASS r.sunmask).
# Una celda está en sombra si, avanzando hacia el sol, algún punto del MDS supera la recta que sale
# de la celda con la altura solar. Se recorre la dirección del sol en pasos de 1 píxel.
# Uso: python 02_sombras_numpy.py YYYY-MM-DD HH[,HH...] [MDS] [carpeta_salida]
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import sys, os, math, datetime, time
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()

BASE = RAIZ + r"\REFUGIOS_CLIMATICOS"
fecha = sys.argv[1] if len(sys.argv) > 1 else "2026-07-15"
horas = [int(h) for h in (sys.argv[2] if len(sys.argv) > 2 else "11,13,17,19").split(",")]
MDS = sys.argv[3] if len(sys.argv) > 3 else os.path.join(BASE, r"datos\lidar\mds02_sevilla_H29_limpio.tif")
OUT = sys.argv[4] if len(sys.argv) > 4 else os.path.join(BASE, r"resultados\sombras")
LOG = os.path.join(BASE, "scripts", "02_log.txt")
os.makedirs(OUT, exist_ok=True)
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")

LAT, LON, UTC_OFF = 37.385902, -5.967313, 2   # centro de Sevilla; hora oficial de verano (UTC+2)

def posicion_sol(fecha, hora, minuto=0):
    """Algoritmo de la NOAA (ecuación del tiempo y declinación). Devuelve azimut (grados desde el norte, sentido horario) y altura (grados)."""
    y, m, d = map(int, fecha.split("-"))
    n = datetime.date(y, m, d).timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1 + (hora - 12) / 24)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    tst = hora * 60 + minuto + eqt + 4 * LON - 60 * UTC_OFF
    ha = math.radians(tst / 4 - 180)
    lat = math.radians(LAT)
    cosz = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(ha)
    z = math.acos(max(-1, min(1, cosz)))
    az = math.degrees(math.atan2(math.sin(ha), math.cos(ha) * math.sin(lat) - math.tan(dec) * math.cos(lat))) + 180
    return az % 360, 90 - math.degrees(z)

ds = gdal.Open(MDS)
gt = ds.GetGeoTransform(); res = gt[1]
b = ds.GetRasterBand(1); nd = b.GetNoDataValue()
z = b.ReadAsArray().astype(np.float32)
valid = z != nd if nd is not None else np.ones_like(z, bool)
z[~valid] = np.nan
zmax = np.nanmax(z); zmin = np.nanpercentile(z, 1)
log(f"MDS {MDS} {z.shape} res {res} zmin(p1) {zmin:.1f} zmax {zmax:.1f}")

for h in horas:
    t0 = time.time()
    az, el = posicion_sol(fecha, h)
    nombre = os.path.join(OUT, f"sombra_{fecha.replace('-','')}_{h:02d}00.tif")
    if el <= 0:
        log(f"{fecha} {h}:00 sol bajo el horizonte"); continue
    tanel = math.tan(math.radians(el))
    dx, dy = math.sin(math.radians(az)), math.cos(math.radians(az))   # hacia el sol, en coordenadas de mapa
    maxd = (zmax - zmin) / tanel                                        # distancia máxima a la que algo puede dar sombra
    pasos = int(maxd / res) + 1
    sombra = np.zeros(z.shape, bool)
    H, W = z.shape
    for k in range(1, pasos + 1):
        s = k * res
        dc = int(round(s * dx / res)); dr = int(round(-s * dy / res))
        # z desplazado: valor del MDS a distancia s hacia el sol
        zs = np.full(z.shape, np.nan, np.float32)
        r0, r1 = max(0, -dr), min(H, H - dr); c0, c1 = max(0, -dc), min(W, W - dc)
        if r0 >= r1 or c0 >= c1: break
        zs[r0:r1, c0:c1] = z[r0 + dr:r1 + dr, c0 + dc:c1 + dc]
        with np.errstate(invalid="ignore"):
            sombra |= zs > (z + s * tanel)
    out = np.where(valid, sombra.astype(np.uint8), 255).astype(np.uint8)
    drv = gdal.GetDriverByName("GTiff")
    o = drv.Create(nombre, W, H, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
    o.SetGeoTransform(gt); o.SetProjection(ds.GetProjection())
    ob = o.GetRasterBand(1); ob.SetNoDataValue(255); ob.WriteArray(out); o = None
    frac = sombra[valid].mean()
    log(f"OK {fecha} {h:02d}:00 azimut {az:.2f} altura {el:.2f} pasos {pasos} sombra {100*frac:.1f}% en {time.time()-t0:.0f} s")
log("fin")
