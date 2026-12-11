# Gemelo digital del circuito de Montmeló

**¿Cuánto se tarda en vaciar el circuito el día de carrera?** Proyecto personal que monta un gemelo digital del Circuit de Barcelona-Catalunya con datos abiertos (telemetría, LiDAR, OpenStreetMap) y lo usa para responder preguntas de geografía aplicada: evacuación del público, sol en las gradas, visibilidad de la pista y ruido.

![Modelo 3D sólido del circuito](img/modelo_3d.jpg)

*English summary below.*

## Qué hace cada script

| Script | Qué hace | Entrada | Salida |
|---|---|---|---|
| `01_descargar_telemetria.py` | Descarga posición (x, y, z) y telemetría (velocidad, marcha, freno, DRS…) de una vuelta desde la API pública OpenF1. Solo librería estándar. | Año, sesión, dorsal | JSON de posición y telemetría |
| `02_georreferenciar.py` | Pasa las coordenadas locales de la telemetría a ETRS89 / UTM 31N con una **transformación de Helmert 2D** ajustada por **ICP** contra el eje de pista de OSM. Solo numpy. | Trazada + eje OSM | Parámetros de Helmert |
| `03_construir_capas.py` | Une posición y telemetría, aplica la transformación y escribe puntos y tramos coloreables por velocidad. | JSON de 01 + OSM | `montmelo_gemelo.gpkg`, CSV en EPSG:25831 |
| `04_recinto_osm.py` | Extrae gradas, edificios, aparcamientos y puertas del recinto desde OpenStreetMap. | JSON de Overpass | `recinto.gpkg` |
| `05_animar_coche_3d.py` | Mueve el coche en la vista 3D de QGIS enlazándolo al controlador temporal (consola Python de QGIS). | Proyecto QGIS | Animación |
| `06_evacuacion.py` | Modelo de evacuación: red peatonal de OSM (networkx), orígenes en gradas, destinos en estaciones, lanzaderas y aparcamientos, y escenarios de reparto modal. Supuestos editables en `supuestos.json`. | Red OSM, recinto, telemetría | `evacuacion.gpkg`, tabla de escenarios |
| `07_sol_sombra_gradas.py` | Sol y sombra en cada grada durante la carrera: posición solar (pvlib) y sombra arrojada sobre el MDS LiDAR 0,5 m. | MDS, gradas | Ráster de horas de sol, % por grada |
| `08_visibilidad_gradas.py` | Qué parte de la pista se ve desde cada grada: líneas de visión sobre el MDS (árboles y edificios incluidos). | MDS, MDT, trazada | `visibilidad_gradas.gpkg`, ranking |
| `09_comparar_vueltas.py` | Compara vueltas rápidas de cuatro pilotos por minisectores y frenadas. | Telemetría OpenF1 | Gráfico y capa de minisectores |
| `10_ruido_relativo.py` | Ruido **relativo** de los coches sobre el entorno (divergencia, absorción del aire y barrera del relieve). Indicativo, no es un mapa de ruido oficial. | MDT 2 m, trazada | Ráster en dB relativos |
| `07b`, `08b`, `09b`, `10b` | Mapas rápidos de cada análisis sobre la ortofoto. | Salidas anteriores | PNG |
| `atlas.py`, `11_mapas_atlas.py`, `12_lamina_evacuacion.py` | Estilo cartográfico propio (marco doble, cuadrícula UTM, norte, escala, leyenda y fuentes) y láminas finales. | Salidas anteriores | Láminas PNG |

## Resultados

![Evacuación del circuito](img/evacuacion.jpg)

- **Evacuación**: a pie hasta la estación de Rodalies de Montmeló se tarda unos 58 minutos de media. Vaciar el recinto (125.902 asistentes el domingo de 2025) lleva entre **8,8 y 10,5 horas** según el reparto entre tren, lanzadera, coche y autocar. Las capacidades son hipótesis a contrastar y están separadas del código en `supuestos.json`.
- **Georreferenciación**: Helmert 2D con escala 0,1001 y giro 0,06°, error medio de 1,96 m frente al eje de OSM. La cota de la telemetría difiere 0,14 m de media del MDT LiDAR.
- **Sol**: solo la Gradería principal (cubierta) está a la sombra; las demás tribunas reciben sol entre el 79 % (T1) y casi el 100 % del tiempo de carrera.
- **Visibilidad**: la Gradería principal es la que más pista ve (52 % del trazado sumando todas sus filas), seguida de las tribunas E y K (36 % y 34 %).

| Sol en las gradas | Visibilidad de la pista |
|---|---|
| ![](img/sol_gradas.jpg) | ![](img/visibilidad_gradas.jpg) |

![Vuelta PIA vs NOR por minisectores](img/vuelta_PIA_NOR.jpg)

## Datos (no incluidos en el repositorio)

- Telemetría: [OpenF1](https://openf1.org) (GP de España 2025). FastF1 dejó de servir datos sin cuenta en octubre de 2026, por eso se usa OpenF1.
- LiDAR territorial del [ICGC](https://www.icgc.cat) (vuelo 2021): MDT, MDS y MDS normalizado a 0,5 m generados con PDAL.
- Ortofoto PNOA (CNIG) / ICGC.
- © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL).

## Cómo ejecutarlo

```bash
pip install -r ../requirements.txt
python scripts/01_descargar_telemetria.py
python scripts/03_construir_capas.py datos resultados
python scripts/06_evacuacion.py red_osm.json recinto.gpkg montmelo_gemelo.gpkg resultados scripts/supuestos.json
```

Cada script indica su uso en la cabecera. `01`, `02` y `05` se pueden ejecutar también en la consola Python de QGIS.

**Herramientas:** Python (numpy, pandas, GeoPandas, rasterio, networkx, pvlib, matplotlib), QGIS 3, PDAL, ArcGIS Online.

---

### English summary

A digital twin of the Circuit de Barcelona-Catalunya built from open data (OpenF1 telemetry, ICGC LiDAR, OpenStreetMap). Telemetry is georeferenced with a 2D Helmert transform fitted by ICP (mean error 1.96 m). The twin is used to model crowd evacuation on race day (8.8 to 10.5 h depending on transport split), sunlight on each grandstand, track visibility from each stand, lap comparison by mini-sectors and relative noise. Each script documents its inputs and outputs in its header.
