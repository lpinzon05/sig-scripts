# Zona de detalle (LiDAR 2024, 0,5 m): fracción de acera al sol por tramo y hora, y calibración de la escala ciudad (MDS 2020, 2 m).
# Se excluyen los tramos a menos de BORDE m del límite del recorte LiDAR (les faltarían sombras de edificios de fuera).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, glob, datetime, csv
import numpy as np
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"; BORDE = 150
LOG = B + r"\scripts\09_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
ref = gdal.Open(TFG + r"\03_Datos_Procesados\LiDAR_2024\lidar2024_mdsn_05m.tif")
gt, W, H, prj = ref.GetGeoTransform(), ref.RasterXSize, ref.RasterYSize, ref.GetProjection()
def rast(path, layer, attr=None):
    mem = gdal.GetDriverByName("MEM").Create("", W, H, 1, gdal.GDT_Int32)
    mem.SetGeoTransform(gt); mem.SetProjection(prj)
    v = ogr.Open(path); l = v.GetLayerByName(layer)
    gdal.RasterizeLayer(mem, [1], l, options=[f"ATTRIBUTE={attr}"] if attr else [], burn_values=[] if attr else [1])
    return mem.GetRasterBand(1).ReadAsArray()
ids = rast(B + r"\..\INPUT\REFUGIOS\aceras_H29.gpkg", "aceras", "id_red")
edif = rast(B + r"\..\INPUT\REFUGIOS\catastro_edificios_H29.gpkg", "edificios") == 1
n = ref.GetRasterBand(1).ReadAsArray(); nd = ref.GetRasterBand(1).GetNoDataValue()
b = int(BORDE / gt[1]); interior = np.zeros(ids.shape, bool); interior[b:-b, b:-b] = True
m = (ids > 0) & ~edif & (n != nd)
iv = ids[m]; N = ids.max() + 1
npx = np.bincount(iv, minlength=N)
fuera = np.bincount(ids[(ids > 0) & ~interior], minlength=N) > 0   # tramo que toca el borde
cub = n[m] > 2.5
res = {"n_px05": npx, "f_cubierta05": np.bincount(iv, weights=cub, minlength=N) / np.maximum(npx, 1)}
for f in sorted(glob.glob(B + r"\OUTPUT\resultados\sombras_05m_detalle\sombra_20260715_*.tif")):
    hh = os.path.basename(f)[-8:-6]
    ds_s = gdal.Open(f); s = ds_s.GetRasterBand(1).ReadAsArray()[m] == 1; ds_s = None
    res[f"f_sol05_{hh}"] = 1 - np.bincount(iv, weights=(s | cub), minlength=N) / np.maximum(npx, 1)
city = {int(r["id_red"]): r for r in csv.DictReader(open(B + r"\OUTPUT\resultados\sombra_por_tramo.csv", encoding="utf-8"))}
sel = [i for i in np.nonzero(npx >= 40)[0] if not fuera[i] and int(i) in city]
log(f"tramos de detalle válidos: {len(sel)}")
with open(B + r"\OUTPUT\resultados\sombra_por_tramo_detalle05.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); ks = list(res); w.writerow(["id_red"] + ks)
    for i in sel: w.writerow([int(i)] + [round(float(res[k][i]), 4) if k != "n_px05" else int(res[k][i]) for k in ks])
# calibración lineal por hora: f05 = a + b * f2, ponderada por superficie de acera
cal = []
wts = np.array([npx[i] for i in sel], float)
for k in [k for k in res if k.startswith("f_sol05_")]:
    hh = k[-2:]
    y = np.array([res[k][i] for i in sel]); x = np.array([float(city[int(i)][f"f_sol_{hh}"]) for i in sel])
    A = np.vstack([np.ones_like(x), x]).T * np.sqrt(wts)[:, None]
    a_, b_ = np.linalg.lstsq(A, y * np.sqrt(wts), rcond=None)[0]
    pred = np.clip(a_ + b_ * x, 0, 1)
    mae0 = np.average(abs(x - y), weights=wts); mae1 = np.average(abs(pred - y), weights=wts)
    cal.append([hh, round(a_, 4), round(b_, 4), round(np.average(x, weights=wts), 3), round(np.average(y, weights=wts), 3), round(mae0, 3), round(mae1, 3), round(np.corrcoef(x, y)[0, 1], 3)])
    log(f"{hh}:00 al sol 2m {cal[-1][3]} vs 0,5m {cal[-1][4]} | EAM sin corregir {mae0:.3f} corregido {mae1:.3f} | r {cal[-1][7]} | f05 = {a_:.3f} + {b_:.3f}*f2")
with open(B + r"\OUTPUT\resultados\calibracion_2m_a_05m.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["hora", "a", "b", "media_2m", "media_05m", "EAM_sin_corregir", "EAM_corregido", "r"]); w.writerows(cal)
log("fin")
