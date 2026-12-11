# Práctica 3 - Isócronas térmicas. Paso 1 y 2: limpieza del MDS y cálculo de sombras.
# Ejecutar con python-qgis-ltr.bat. Registra todo en scripts/01_log.txt
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import sys, os, time, datetime
BASE = RAIZ + r"\REFUGIOS_CLIMATICOS"
LOG = os.path.join(BASE, "scripts", "01_log.txt")
def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")

log("inicio")
from osgeo import gdal
import numpy as np
gdal.UseExceptions()

src = os.path.join(BASE, r"datos\lidar\mds02_sevilla_H29.tif")
limpio = os.path.join(BASE, r"datos\lidar\mds02_sevilla_H29_limpio.tif")

# 1. Limpieza: nodata original (-32767) y valores imposibles (< -5 m) pasan a nodata y se rellenan por interpolación
if not os.path.exists(limpio):
    ds = gdal.Open(src)
    a = ds.GetRasterBand(1).ReadAsArray().astype("float32")
    nd = -32767
    malos = (a < -5) & (a != nd)
    log(f"celdas nodata originales: {(a==nd).sum()}, celdas < -5 m: {malos.sum()}")
    a[(a == nd) | malos] = nd
    drv = gdal.GetDriverByName("GTiff")
    out = drv.Create(limpio, ds.RasterXSize, ds.RasterYSize, 1, gdal.GDT_Float32,
                     ["COMPRESS=DEFLATE", "TILED=YES", "PREDICTOR=3", "BIGTIFF=IF_SAFER"])
    out.SetGeoTransform(ds.GetGeoTransform()); out.SetProjection(ds.GetProjection())
    b = out.GetRasterBand(1); b.SetNoDataValue(nd); b.WriteArray(a)
    gdal.FillNodata(b, None, maxSearchDist=50, smoothingIterations=0)
    b.FlushCache(); out = None; ds = None
    log("MDS limpio escrito")

# 2. Sombras con GRASS r.sunmask
from qgis.core import QgsApplication
QgsApplication.setPrefixPath(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr", True)
qgs = QgsApplication([], False); qgs.initQgis()
sys.path.append(r"C:\PROGRA~1\QGIS34~1.10\apps\qgis-ltr\python\plugins")
import processing
from processing.core.Processing import Processing
Processing.initialize()
log("QGIS y processing iniciados")

os.makedirs(os.path.join(BASE, r"resultados\sombras"), exist_ok=True)
horas = [int(h) for h in (sys.argv[1].split(",") if len(sys.argv) > 1 else ["17", "11", "13", "19"])]
for h in horas:
    out = os.path.join(BASE, rf"resultados\sombras\sombra_20260715_{h:02d}00.tif")
    if os.path.exists(out):
        log(f"{h}:00 ya existe"); continue
    t0 = time.time(); log(f"calculando sombra 15/07 {h}:00 (UTC+2)")
    try:
        processing.run("grass:r.sunmask.datetime", {
            "elevation": limpio, "year": 2026, "month": 7, "day": 15,
            "hour": h, "minute": 0, "second": 0, "timezone": 2, "east": "768500", "north": "4142000",
            "-z": True, "-s": False, "output": out,
            "GRASS_REGION_CELLSIZE_PARAMETER": 0,
            "GRASS_RASTER_FORMAT_OPT": "COMPRESS=DEFLATE|TILED=YES"})
        log(f"OK {h}:00 en {time.time()-t0:.0f} s")
    except Exception as e:
        log(f"ERROR {h}:00 {e!r}")
log("fin")
qgs.exitQgis()
