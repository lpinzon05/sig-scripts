# -*- coding: utf-8 -*-
"""
01_descargar_telemetria.py  ·  Gemelo digital del circuito de Montmeló
---------------------------------------------------------------------
Descarga la posición (x, y, z) y la telemetría (velocidad, marcha,
acelerador, freno, DRS, rpm) de una vuelta desde la API pública OpenF1.

Por qué OpenF1 y no FastF1 directamente: desde mediados de octubre de 2026
el archivo livetiming.formula1.com/static responde 401 sin cuenta de F1 TV
(issue #978 de FastF1). OpenF1 sirve los mismos datos de cronometraje
(mismo sistema de coordenadas: décimas de metro) para 2023 en adelante.
Si tienes FastF1 con caché o el problema se arregla, el resto del flujo
es idéntico: columnas X, Y, Z.

Se ejecuta en la consola Python de QGIS (Complementos > Consola de Python
> Editor > Abrir > Ejecutar) o con cualquier Python 3, sin instalar nada.
"""
import datetime as dt
import json
import os
import urllib.request

# ---------------------------------------------------------------- parámetros
CARPETA = os.path.join("datos", "telemetria")   # carpeta de salida (relativa al proyecto)
AÑO = 2025            # 2023, 2024, 2025 o 2026
SESION = "Race"       # "Race", "Qualifying", "Practice 1"...
PILOTO = 81           # dorsal
VUELTA = None         # None = la vuelta más rápida de ese piloto
MARGEN_S = 2          # segundos de margen antes y después de la vuelta

API = "https://api.openf1.org/v1/"


def get(ruta):
    req = urllib.request.Request(API + ruta, headers={"User-Agent": "montmelo-gemelo"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


os.makedirs(CARPETA, exist_ok=True)
ses = [s for s in get(f"sessions?country_name=Spain&year={AÑO}&session_name={SESION}")
       if s["circuit_short_name"] == "Catalunya"][0]
key = ses["session_key"]
laps = [l for l in get(f"laps?session_key={key}&driver_number={PILOTO}") if l.get("lap_duration")]
if VUELTA is None:
    v = min((l for l in laps if not l.get("is_pit_out_lap")), key=lambda l: l["lap_duration"])
else:
    v = [l for l in laps if l["lap_number"] == VUELTA][0]
t0 = dt.datetime.fromisoformat(v["date_start"])
t1 = t0 + dt.timedelta(seconds=v["lap_duration"])
fmt = lambda t: t.astimezone(dt.timezone.utc).replace(tzinfo=None).isoformat()
q = (f"session_key={key}&driver_number={PILOTO}"
     f"&date>={fmt(t0 - dt.timedelta(seconds=MARGEN_S))}&date<={fmt(t1 + dt.timedelta(seconds=MARGEN_S))}")
loc = get("location?" + q)
car = get("car_data?" + q)
base = os.path.join(CARPETA, f"{AÑO}_{SESION}_{PILOTO}_v{v['lap_number']}")
json.dump(loc, open(base + "_location.json", "w"))
json.dump(car, open(base + "_car_data.json", "w"))
json.dump(v, open(base + "_vuelta.json", "w"))
print(f"Sesión {key}, vuelta {v['lap_number']} ({v['lap_duration']} s): "
      f"{len(loc)} posiciones y {len(car)} registros de telemetría en {base}_*.json")
