# Descarga de la cartografía municipal 1:500 (Gerencia de Urbanismo de Sevilla), formato shapefile, todas las hojas.
# Fuente: https://map4.urbanismosevilla.org/IDE.Sevilla/Visor_Cartografia/Descarga.html
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import urllib.request, json, os, time, datetime
BASE = RAIZ + r"\INPUT\REFUGIOS\cartografia_1500"
LOG = RAIZ + r"\REFUGIOS_CLIMATICOS\scripts\03_log.txt"
U = "https://map4.urbanismosevilla.org/IDE.Sevilla/Visor_Cartografia/DataSet/"
H = {"User-Agent": "Mozilla/5.0 (practica universitaria US)"}
def log(m):
    with open(LOG, "a", encoding="utf-8") as f: f.write(f"{datetime.datetime.now():%H:%M:%S} {m}\n")
os.makedirs(BASE, exist_ok=True)
g = urllib.request.urlopen(urllib.request.Request(U + "Carto_Lineas.geojson", headers=H), timeout=60).read()
open(os.path.join(BASE, "cuadricula_hojas.geojson"), "wb").write(g)
hojas = [f["properties"]["Nombre"] for f in json.loads(g)["features"]]
log(f"{len(hojas)} hojas")
tot = 0
for i, h in enumerate(hojas, 1):
    dst = os.path.join(BASE, f"{h}.zip")
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        continue
    for intento in range(3):
        try:
            d = urllib.request.urlopen(urllib.request.Request(U + f"ShapeFile/{h}.zip", headers=H), timeout=180).read()
            open(dst, "wb").write(d); tot += len(d)
            log(f"{i}/{len(hojas)} {h} {len(d)/1e6:.1f} MB"); break
        except Exception as e:
            log(f"{h} intento {intento+1} error {e!r}"); time.sleep(10)
    time.sleep(2)
log(f"fin, {tot/1e6:.0f} MB")
