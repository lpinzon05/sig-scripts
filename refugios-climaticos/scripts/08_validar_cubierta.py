# Validación de la cubierta sobre la acera (escala ciudad, MDS 2020 a 2 m) con el LiDAR 2024 a 0,5 m del TFG en Triana-Casco.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import datetime, csv
import numpy as np
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"
LOG = B + r"\scripts\08_log.txt"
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
m = (ids > 0) & ~edif & (n != nd)
iv = ids[m]; N = ids.max() + 1
npx = np.bincount(iv, minlength=N); cub = np.bincount(iv, weights=(n[m] > 2.5), minlength=N)
city = {int(r["id_red"]): (float(r["f_cubierta"]), int(r["n_px"])) for r in csv.DictReader(open(B + r"\OUTPUT\resultados\sombra_por_tramo.csv", encoding="utf-8"))}
a, b, w = [], [], []
for i in np.nonzero(npx > 40)[0]:   # tramos con al menos 10 m2 de acera a 0,5 m
    if int(i) in city:
        a.append(cub[i] / npx[i]); b.append(city[int(i)][0]); w.append(npx[i])
a, b, w = np.array(a), np.array(b), np.array(w)
log(f"tramos comparados {len(a)}")
log(f"cubierta media ponderada LiDAR2024 0,5 m: {np.average(a, weights=w):.3f}  |  MDS2020 2 m: {np.average(b, weights=w):.3f}")
log(f"diferencia media (2m - 0,5m): {np.average(b - a, weights=w):.3f}  error absoluto medio: {np.average(abs(b - a), weights=w):.3f}  correlación: {np.corrcoef(a, b)[0,1]:.3f}")
