# Huellas de edificios del Catastro INSPIRE (municipio 41900 Sevilla) rasterizadas a la malla del MDS (H29, 2 m).
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import datetime
from osgeo import gdal, ogr
gdal.UseExceptions(); ogr.UseExceptions()
B = RAIZ + r"\REFUGIOS_CLIMATICOS"
LOG = B + r"\scripts\07_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
z = "/vsizip/" + TFG + r"\02_Datos_Originales\B3D-01_catastro_inspire_edificios_41900_sevilla.zip/A.ES.SDGC.BU.41900.building.gml"
out_v = B + r"\..\INPUT\REFUGIOS\catastro_edificios_H29.gpkg"
log("convirtiendo GML")
gdal.VectorTranslate(out_v, z, dstSRS="EPSG:25829", format="GPKG", accessMode="overwrite", layerName="edificios", geometryType="MULTIPOLYGON", makeValid=True)
v = ogr.Open(out_v); l = v.GetLayer(0); log(f"edificios {l.GetFeatureCount()}")
ref = gdal.Open(B + r"\..\INPUT\REFUGIOS\lidar\nmds_sevilla_H29_2m.tif")
out_r = B + r"\..\INPUT\REFUGIOS\lidar\edificios_catastro_H29_2m.tif"
d = gdal.GetDriverByName("GTiff").Create(out_r, ref.RasterXSize, ref.RasterYSize, 1, gdal.GDT_Byte, ["COMPRESS=DEFLATE", "TILED=YES"])
d.SetGeoTransform(ref.GetGeoTransform()); d.SetProjection(ref.GetProjection())
gdal.RasterizeLayer(d, [1], l, burn_values=[1])
d = None
log("fin " + out_r)
