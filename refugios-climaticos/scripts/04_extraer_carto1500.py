# Extrae de las 152 hojas de la cartografía 1:500 los elementos útiles para la sombra y la acera.
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import os, glob, json, datetime
from osgeo import ogr, osr, gdal
gdal.UseExceptions(); ogr.UseExceptions()
BASE = RAIZ + r"\INPUT\REFUGIOS\cartografia_1500"
OUT = RAIZ + r"\INPUT\REFUGIOS\carto1500_sombra_aceras.gpkg"
LOG = RAIZ + r"\REFUGIOS_CLIMATICOS\scripts\04_log.txt"
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
CODIGOS = {
 "160101": "bordillo",
 "168153": "arbol", "198157": "alcorque_arbol", "198156": "alcorque_circular_arbol", "198177": "palmera",
 "167202": "masa_arborea", "167151": "marquesina", "190331": "pergola", "200331": "pergola_interior",
}
fechas = {f["properties"]["Nombre"]: f["properties"]["update"] for f in json.load(open(os.path.join(BASE, "cuadricula_hojas.geojson"), encoding="utf-8"))["features"]}
srs = osr.SpatialReference(); srs.ImportFromEPSG(25830)
if os.path.exists(OUT): os.remove(OUT)
ds = ogr.GetDriverByName("GPKG").CreateDataSource(OUT)
lyr = ds.CreateLayer("elementos", srs, ogr.wkbMultiLineString)
for n, t in [("hoja", ogr.OFTString), ("fecha_hoja", ogr.OFTString), ("codigo", ogr.OFTString), ("capa", ogr.OFTString), ("tipo", ogr.OFTString)]:
    lyr.CreateField(ogr.FieldDefn(n, t))
defn = lyr.GetLayerDefn()
total = 0
for z in sorted(glob.glob(os.path.join(BASE, "*.zip"))):
    hoja = os.path.basename(z)[:-4]
    try:
        names = gdal.ReadDir(f"/vsizip/{z}") or []
        shp = [x for x in names if x.lower().endswith(".shp")]
        if not shp: log(f"{hoja} sin shp: {names}"); continue
        src = ogr.Open(f"/vsizip/{z}/{shp[0]}")
        sl = src.GetLayer(0)
        filtro = " OR ".join(f"Layer LIKE '{c}%'" for c in CODIGOS)
        sl.SetAttributeFilter(filtro)
        lyr.StartTransaction(); k = 0
        for f in sl:
            capa = f.GetField("Layer") or ""; cod = capa[:6]
            g = f.GetGeometryRef()
            if g is None: continue
            g = g.Clone(); g.FlattenTo2D()
            g = ogr.ForceToMultiLineString(g)
            o = ogr.Feature(defn); o.SetGeometry(g)
            o.SetField("hoja", hoja); o.SetField("fecha_hoja", fechas.get(hoja, "")); o.SetField("codigo", cod)
            o.SetField("capa", capa); o.SetField("tipo", CODIGOS.get(cod, "")); lyr.CreateFeature(o); k += 1
        lyr.CommitTransaction(); total += k
        log(f"{hoja} {k}")
        src = None
    except Exception as e:
        log(f"{hoja} ERROR {e!r}")
ds = None
log(f"fin {total} elementos")
