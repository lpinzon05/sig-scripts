# -*- coding: utf-8 -*-
"""
05_animar_coche_3d.py  ·  Gemelo digital del circuito de Montmeló
Mueve el coche en la vista 3D de QGIS con el Controlador temporal.

La vista 3D de QGIS no filtra por tiempo esta capa, así que el script
conecta el controlador temporal con un filtro (subset) de la capa
«Coche (animado)»: en cada fotograma solo queda el punto de ese instante.

Uso: abre montmelo_gemelo.qgz, Complementos > Consola de Python > Editor,
abre este archivo y pulsa Ejecutar. Después dale al Play del Controlador
temporal (o graba la animación desde la vista 3D: Animaciones).
"""
from qgis.core import QgsProject, QgsVectorLayer, QgsDateTimeRange, QgsInterval, Qgis
from qgis.PyQt.QtCore import QDateTime, QDate, QTime, Qt
from qgis.utils import iface

GPKG = QgsProject.instance().homePath() + "/resultados/montmelo_gemelo.gpkg"
CAPA = "Coche (animado)"
P = QgsProject.instance()

coche = (P.mapLayersByName(CAPA) or [None])[0]
if coche is None:
    coche = QgsVectorLayer(GPKG + "|layername=telemetria_PIA_v61_puntos", CAPA, "ogr")
    P.addMapLayer(coche)
    orig = P.mapLayersByName("Telemetría (puntos)")
    if orig and orig[0].renderer3D():
        coche.setRenderer3D(orig[0].renderer3D().clone())

nav = iface.mapCanvas().temporalController()
inicio = QDateTime(QDate(2025, 6, 1), QTime(14, 28, 36), Qt.LocalTime)  # hora UTC del dato, tratada como local
nav.setNavigationMode(Qgis.TemporalNavigationMode.Animated)
nav.setTemporalExtents(QgsDateTimeRange(inicio, inicio.addSecs(77)))
nav.setFrameDuration(QgsInterval(0.25))


def mover(rango):
    a = rango.begin().toString("yyyy-MM-ddTHH:mm:ss.zzz")
    b = rango.end().addMSecs(150).toString("yyyy-MM-ddTHH:mm:ss.zzz")
    coche.setSubsetString(f"\"hora_utc\" >= '{a}' AND \"hora_utc\" < '{b}'")


import builtins
if getattr(builtins, "_montmelo_mover", None):
    try:
        nav.updateTemporalRange.disconnect(builtins._montmelo_mover)
    except TypeError:
        pass
builtins._montmelo_mover = mover
nav.updateTemporalRange.connect(mover)
nav.setCurrentFrameNumber(0)
mover(nav.dateTimeRangeForFrameNumber(0))
print("Listo: pulsa Play en el Controlador temporal.")
