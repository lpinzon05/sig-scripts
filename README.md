# Scripts de SIG · Laura Pinzón Peña

Automatizaciones en Python para análisis territorial, hechas durante el Grado en Geografía (Universidad de Sevilla) y en proyectos personales. Cada carpeta es un proyecto con su propio README: qué pregunta responde, qué hace cada script, qué datos usa y qué resultados da.

Portfolio: **https://lpinzon05.github.io/**

| Proyecto | Pregunta | Herramientas |
|---|---|---|
| [Gemelo digital de Montmeló](montmelo-gemelo-digital/) | ¿Cuánto se tarda en vaciar el circuito el día de carrera? Sol, visibilidad y ruido en las gradas. | GeoPandas, rasterio, networkx, pvlib, LiDAR ICGC, OpenF1 |

## Criterios

- **Sin datos en bruto**: el repositorio solo contiene código e imágenes de resultados. Las fuentes (todas abiertas) se citan en cada proyecto.
- **Rutas por argumento**: ningún script depende de carpetas de mi ordenador; cada uno indica su uso en la cabecera.
- **Supuestos separados del código** cuando el modelo depende de hipótesis (por ejemplo `supuestos.json` en Montmeló).

## Instalación

```bash
pip install -r requirements.txt
```

---

**English:** Python automations for spatial analysis (QGIS, GeoPandas, LiDAR, network analysis), built during my Geography degree at the University of Seville and in personal projects. Each folder is a self-contained project with its own README. No raw data is published; all sources are open and cited.
