# Paso 9a: puntos LiDAR por encima de 2,5 m sobre el suelo (todo salvo suelo, ruido y agua), aclarados a 0,5 m, en LAS sin comprimir
import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import glob, json, subprocess, os
PD = r"C:\Program Files\QGIS 3.44.10\bin\pdal.exe"; B = RAIZ + r"\BOMBEROS"
import sys
I, N = int(sys.argv[1]), int(sys.argv[2])
tiles = sorted(glob.glob(TFG + r"\02_Datos_Originales\LiDAR_PNOA\B3D-15_*.LAZ") + glob.glob(B + r"\..\INPUT\BOMBEROS\lidar\PNOA_2024_*.LAZ"))[I::N]
O = B + r"\OUTPUT\resultados\obst3d"; os.makedirs(O, exist_ok=True)
log = open(B + r"\scripts\09a_log_%d.txt" % I, "w", encoding="utf-8")
for t in tiles:
    k = t.split("AND_")[1][:8]
    out = O + "\\obst_" + k + ".las"
    if os.path.exists(out) and os.path.getsize(out) > 1000 and os.path.exists(out + ".ok"): continue
    pipe = {"pipeline": [t,
        {"type": "filters.hag_nn"},
        {"type": "filters.range", "limits": "Classification![2:2],Classification![7:7],Classification![9:9],HeightAboveGround[2.5:60]"},
        {"type": "filters.voxelcenternearestneighbor", "cell": 0.5},
        {"type": "writers.las", "filename": out, "minor_version": 2, "dataformat_id": 0, "scale_x": 0.01, "scale_y": 0.01, "scale_z": 0.01, "offset_x": "auto", "offset_y": "auto", "offset_z": "auto"}]}
    r = subprocess.run([PD, "pipeline", "--stdin"], input=json.dumps(pipe), capture_output=True, text=True, creationflags=0x08000000)
    open(out + ".ok", "w").close() if r.returncode == 0 else None
    log.write(k + " " + str(r.returncode) + " " + r.stderr[:200] + "\n"); log.flush()
log.write("fin\n"); log.close()
