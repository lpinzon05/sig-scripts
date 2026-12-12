# Desfibriladores que vuelan: una red de drones para Sevilla

**¿Puede un dron llevar el desfibrilador a cualquier punto de Sevilla en menos de cuatro minutos?** En una parada cardiaca, cada minuto sin desfibrilar resta entre un 7 y un 10 % de probabilidad de sobrevivir. Este proyecto mide cuánto tarda hoy la ambulancia en llegar a cada uno de los 48.728 edificios residenciales de la ciudad (ex ante) y lo compara con una red de drones que despega de los parques de bomberos (ex post), con un modelo de máxima cobertura para elegir las bases y las zonas geográficas de ENAIRE como límite del vuelo.

![Minutos que gana el dron frente a la ambulancia en cada edificio residencial](img/lamina_3_ganancia.jpg)

*Práctica de SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla (2026-27). English summary below.*

## Resultados

| Población a cada tiempo del desfibrilador | Ambulancia (hoy) | Dron, 5 bases | Dron, 4 bases óptimas |
|---|---|---|---|
| ≤ 4 min | 15,7 % | 87,0 % | 91,8 % |
| ≤ 6 min | 36,7 % | 99,7 % | 99,8 % |
| Tiempo medio | 8,0 min | 3,2 min | 3,1 min |

- **Red óptima**: con cuatro bases (Nervión, Sevilla Este, Distrito Sur y Distrito Norte) el 91,8 % de la población queda a cuatro minutos o menos. Tres de ellas están a menos de 610 m de un parque de bomberos existente.
- **Clima**: con los datos horarios de 2023-2025, el viento y la lluvia permitirían volar el 98,2 % de las horas.
- **Espacio aéreo**: el 81,6 % de la población vive bajo zonas de ENAIRE en las que no se puede volar sin coordinación previa. Es el verdadero límite de la propuesta.
- **Vidas**: entre 0,5 y 3,6 vidas salvables al año, según de dónde salga la ambulancia (hospitales o también centros de salud).
- **Escenarios**: en la Madrugá la ambulancia tarda el doble en el Casco Antiguo; con los puentes cortados, los 71.424 vecinos de Triana y Los Remedios se quedan sin ambulancia desde los hospitales del este, y el dron de Los Gordales sigue llegando en menos de cuatro minutos.

| Ambulancia hoy | Red de drones |
|---|---|
| ![](img/lamina_1_ambulancia.jpg) | ![](img/lamina_2_dron.jpg) |
| **Red óptima de cuatro bases** | **Zonas de ENAIRE** |
| ![](img/lamina_4_red_optima.jpg) | ![](img/lamina_5_espacio_aereo.jpg) |

**Visor 3D**: [la carrera del desfibrilador](https://lpinzon05.github.io/visores/carrera-desfibrilador.html), una ambulancia por las calles frente a un dron en línea recta, con siete destinos, tres redes de drones y tres escenarios.

![Visor 3D de la carrera dron frente a ambulancia](img/visor_carrera.jpg)

## Qué hace cada script

Se ejecutan en este orden, desde una carpeta de trabajo donde se van guardando los ficheros intermedios (`t1.npz`, `tA_*.npy`, `*.json`).

| Script | Qué hace |
|---|---|
| `t1.py` | Grafo de la red viaria (CDAU) y tiempos base: ambulancia por Dijkstra desde los tres hospitales con urgencias (27,1 km/h + 60 s) y dron en línea recta desde la base más cercana (60 km/h + 90 s). |
| `esc.py` | Escenarios de la ambulancia: día normal, Madrugá (Casco Antiguo a 6 km/h) y puentes cortados entre Triana-Los Remedios y el resto de la ciudad. |
| `sens.py` | Escenario favorable a la ambulancia (sale también de nueve centros de salud) y sensibilidad del dron a la velocidad (40-80 km/h) y al tiempo de despegue y aterrizaje (60-120 s). |
| `mapas.py`, `extra.py`, `graficos.py` | Mapas y gráficos de la memoria: tiempos, ganancia, red óptima, áreas de influencia con umbral y alcance, zonas de ENAIRE, operabilidad y vidas. |
| `capas_qgis.py` | Exporta todos los resultados a un GeoPackage (`edificios_tiempos`, `bases_drones`, `bases_optimas`, `zonas_enaire_uas`, rutas del visor...). |
| `proyecto_qgis.py` | Construye el proyecto de QGIS con PyQGIS: estilos, un grupo y un tema por mapa y una composición por mapa. |
| `escena2.py` | Prepara los datos del visor 3D (edificios con altura LiDAR, calles, río y rutas de cada escenario). |
| `laminas_atlas.py` | Las cinco láminas A3 de esta página, en estilo atlas (usa `lam2.py`, `lam3.py` y `atlas.py`). |

La localización óptima (algoritmo voraz de máxima cobertura sobre una malla de 250 m, `optimas.json`) y la descarga de las zonas de ENAIRE (`zonas_enaire.json`) se hicieron en pasos previos que no están en esta carpeta.

## Datos (no incluidos)

Catastro INSPIRE 2026 y secciones censales del INE 2025 (población por edificio), LiDAR PNOA 2024 (CNIG), Callejero Digital de Andalucía Unificado (IECA), OpenStreetMap (hospitales, parques de bomberos, distritos, agua), ENAIRE (zonas geográficas UAS, servicio Drones_ZG), Open-Meteo (viento y lluvia horarios 2023-2025), Registro Andaluz de Parada Cardiorrespiratoria (incidencia) y Atlas de Distribución de Renta de los Hogares (INE). Límites provinciales de Andalucía 1:400.000 para el mapa de situación.

## Cómo ejecutarlo

```bash
export SIG_RAIZ=/ruta/a/SIGs          # carpeta con INPUT/, BOMBEROS_GRL9992/ y DRONES/
python t1.py && python esc.py && python sens.py
python mapas.py && python extra.py && python graficos.py
python capas_qgis.py && python escena2.py
LAMINAS_SALIDA=laminas python laminas_atlas.py
```

`proyecto_qgis.py` se lanza con el Python de QGIS o desde su consola: `exec(open(r"C:\SIGs\DRONES\scripts\proyecto_qgis.py", encoding="utf-8").read())`.

---

**English summary.** *Flying defibrillators* measures how long an ambulance takes to bring a defibrillator to each of Seville's 48,728 residential buildings and compares it with a network of drones launched from fire stations. Today only 15.7% of residents are within 4 minutes; five drone bases raise that to 87.0% and an optimal four-base network (maximal covering location model) to 91.8%, with mean arrival falling from 8.0 to 3.1 minutes. Weather would allow flights 98.2% of hours, but 81.6% of residents live under ENAIRE airspace zones that require prior coordination, which is the real constraint. Built with Python (GeoPandas, scipy, shapely), PyQGIS and a deck.gl 3D viewer.
