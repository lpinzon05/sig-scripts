# Paso 6: fracción de acera al sol por tramo y hora (procesado por bloques de filas para ahorrar memoria).
# Se excluyen los píxeles dentro de huellas de edificio del Catastro (no son acera).
# Píxel de acera en sombra = sombra proyectada (sombra_*.tif) o cubierta por encima (MDS normalizado > 2,5 m).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, glob, datetime, csv
import numpy as np
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"
LOG = B + r"\scripts\06_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
log("inicio v3 (por bloques, sin huellas de edificio)")
ref = gdal.Open(B + r"\..\INPUT\REFUGIOS\lidar\nmds_sevilla_H29_2m.tif")
edif = gdal.Open(B + r"\..\INPUT\REFUGIOS\lidar\edificios_catastro_H29_2m.tif")
gt, W, H, prj = ref.GetGeoTransform(), ref.RasterXSize, ref.RasterYSize, ref.GetProjection()
acer29 = B + r"\..\INPUT\REFUGIOS\aceras_H29.gpkg"
gdal.VectorTranslate(acer29, B + r"\..\INPUT\REFUGIOS\aceras.gpkg", layers=["aceras"], dstSRS="EPSG:25829", format="GPKG", accessMode="overwrite", layerName="aceras")
src = ogr.Open(acer29); lyr = src.GetLayer(0)
N = max(f.GetField("id_red") for f in lyr) + 1; lyr.ResetReading()
sombras = {os.path.basename(f)[-8:-6]: gdal.Open(f) for f in sorted(glob.glob(B + r"\OUTPUT\resultados\sombras\sombra_20260715_*.tif"))}
npx = np.zeros(N); ncub = np.zeros(N); nsomb = {h: np.zeros(N) for h in sombras}
BL = 1000
for r0 in range(0, H, BL):
    h = min(BL, H - r0)
    mem = gdal.GetDriverByName("MEM").Create("", W, h, 1, gdal.GDT_Int32)
    mem.SetGeoTransform((gt[0], gt[1], 0, gt[3] + r0 * gt[5], 0, gt[5])); mem.SetProjection(prj)
    gdal.RasterizeLayer(mem, [1], lyr, options=["ATTRIBUTE=id_red"])
    ids = mem.GetRasterBand(1).ReadAsArray(); mem = None
    m = (ids > 0) & (edif.GetRasterBand(1).ReadAsArray(0, r0, W, h) != 1)
    if not m.any(): continue
    iv = ids[m]
    cub = (ref.GetRasterBand(1).ReadAsArray(0, r0, W, h) > 2.5)[m]
    npx += np.bincount(iv, minlength=N); ncub += np.bincount(iv, weights=cub, minlength=N)
    for hh, ds in sombras.items():
        s = (ds.GetRasterBand(1).ReadAsArray(0, r0, W, h) == 1)[m] | cub
        nsomb[hh] += np.bincount(iv, weights=s, minlength=N)
    log(f"filas {r0}-{r0+h}")
out = B + r"\OUTPUT\resultados\sombra_por_tramo.csv"
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); hs = sorted(sombras)
    w.writerow(["id_red", "n_px", "f_cubierta"] + [f"f_sol_{hh}" for hh in hs])
    for i in np.nonzero(npx)[0]:
        w.writerow([int(i), int(npx[i]), round(ncub[i] / npx[i], 4)] + [round(1 - nsomb[hh][i] / npx[i], 4) for hh in hs])
log("fin " + out)
