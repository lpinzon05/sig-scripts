# Isócronas térmicas: refugios climáticos y población mayor

**¿Qué parte de la población de 65 años o más llega a pie a un refugio climático abierto en 10 minutos, hora a hora en un día de julio?** Las isócronas habituales tratan igual una calle a la sombra que una al sol. Aquí cada tramo de acera se penaliza según la sombra calculada con LiDAR a cada hora, y se recorre la red peatonal real desde 110.974 portales.

![Tiempo a pie hasta el refugio climático más cercano, de azul (menos de 10 min) a rojo (más de 60)](img/tiempo_refugio.jpg)

*Práctica de SIGs Aplicados al Análisis Socioeconómico, Universidad de Sevilla (2026-27). English summary below.*

## Resultados

- **Cobertura a las 17:00 hoy**: solo el **1,1 %** de la población de 65+ tiene un refugio abierto a 10 minutos.
- **Equidad**: 0,8 % en el quintil de pensión más baja frente al 6,0 % en el más alta.
- **Propuesta**: abriendo **10 edificios públicos** elegidos por un algoritmo de máxima cobertura, la cobertura sube al **19,4 %**.

| Pensión mediana y tiempo al refugio | Diez edificios propuestos |
|---|---|
| ![](img/pension_tiempo.jpg) | ![](img/edificios_propuestos.jpg) |

![Calles propuestas para arbolado según el paso de población mayor](img/calles_arbolado.jpg)

## Método

Coste de cada tramo = longitud / v × (1 + (β − 1) × fracción de acera al sol), con v = 1,0 m/s y β = 1,16 (Melnikov et al., 2022). La sombra se calcula por trazado de rayos sobre el MDS LiDAR, se valida con el LiDAR de 0,5 m en una zona de detalle y se resume por tramo de acera.

## Qué hace cada script

**Sombra y aceras**

| Script | Qué hace |
|---|---|
| `01_limpiar_mds_y_sombras.py`, `02_sombras_numpy.py` | Limpieza del MDS y sombra proyectada por hora (mismo principio que GRASS r.sunmask, en numpy). |
| `03_descarga_carto1500.py`, `04_extraer_carto1500.py` | Descarga las 152 hojas de la cartografía 1:500 de la Gerencia de Urbanismo y extrae bordillos y arbolado. |
| `05_aceras.py` | Franjas de acera a partir del bordillo y asignación a cada tramo de la red. |
| `06_sombra_por_tramo.py`, `07_mascara_edificios.py` | Fracción de acera al sol por tramo y hora, excluyendo huellas de edificios. |
| `08_validar_cubierta.py`, `09_detalle_y_calibracion.py` | Validación con LiDAR 2024 a 0,5 m y calibración de la escala ciudad. |

**Accesibilidad y propuesta**

| Script | Qué hace |
|---|---|
| `10_isocronas.py` | Isócronas estándar y térmicas desde los refugios abiertos a cada hora (Dijkstra propio sobre la red). |
| `11_tiempo_refugio_ciudad.py` | Tiempo a pie desde cada portal al refugio abierto más cercano, por distrito. |
| `12_exante_candidatos.py`, `13_red_propuesta.py` | Evaluación ex-ante: candidatos de OSM y selección voraz de máxima cobertura; red actual frente a propuesta. |
| `14_arbolado.py` | Calles con más paso de población mayor, más sol y menos árboles: propuesta de arbolado. |
| `15_expost_complementos.py`, `16_equidad.py`, `17_area_servicio_carga.py` | Equidad por pensión, carga de cada refugio, buffer euclídeo frente a red y centro medio ponderado. |
| `17_animacion_propuesta.py` | Tiempo térmico hora a hora (9-21 h) para animar la propuesta. |
| `22_sensibilidad.py` | Sensibilidad de la cobertura a β y a la velocidad. |
| `23_huff.py` | Modelo de Huff (1964): probabilidad de elegir cada refugio. |
| `25_complementos_presentacion.py`, `27_escenario_pabellones.py` | Escenarios: solape de áreas, horario ampliado y pabellones municipales del plan de calor. |
| `30_descarga_cdau_ciudades.py` | Descarga por WFS del callejero de Málaga y Granada para replicar el método. |

**Cartografía y 3D**

| Script | Qué hace |
|---|---|
| `18_mapa7_composicion.py`, `23b_mapa8_huff.py`, `26_mapa9_centro_medio.py`, `28_mapa10_pabellones.py` | Composiciones de QGIS generadas por código. |
| `19_datos_escena3d.py`, `19b_datos_triana.py`, `20_render_escena3d.py` | Datos y render de la escena 3D de sombra a las 17:00. |
| `21_figura_25d.py`, `21b_figura_25d_triana.py` | Figuras en 2,5D con los edificios levantados a su altura LiDAR. |
| `24_diagrama_flujo.py` | Diagrama de flujo de la metodología. |

## Datos (no incluidos)

Red de Refugios Climáticos (MITECO), LiDAR PNOA (CNIG), Catastro INSPIRE, CDAU (portales y tramos), cartografía 1:500 (Gerencia de Urbanismo de Sevilla), malla estadística de 250 m (IECA), OpenStreetMap, Plan de Contingencia por Altas Temperaturas (Ayuntamiento de Sevilla).

## Cómo ejecutarlo

PyQGIS (QGIS 3.34+) con `python-qgis-ltr.bat`, o dentro de QGIS cuando la cabecera lo indica. La carpeta de trabajo se define con la variable de entorno `SIG_RAIZ` (y `TFG_RAIZ` para el LiDAR de detalle).

**Herramientas:** PyQGIS, GDAL/OGR, numpy, matplotlib.

---

### English summary

Thermal isochrones for older residents in Seville: walking time to the nearest open cooling centre, hour by hour on a July day, over the real pedestrian network from 110,974 building entrances, with each sidewalk segment penalised by its LiDAR-derived sun exposure. Today only 1.1% of people aged 65+ reach an open centre within 10 minutes at 5 pm; opening 10 public buildings chosen by a greedy maximum-coverage algorithm raises it to 19.4%. Includes equity by pension, a Huff model, sensitivity analysis and QGIS layouts generated by code.
