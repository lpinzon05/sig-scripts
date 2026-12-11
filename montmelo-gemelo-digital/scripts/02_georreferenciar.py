# -*- coding: utf-8 -*-
"""
02_georreferenciar.py  ·  Gemelo digital del circuito de Montmeló
------------------------------------------------------------------
Pasa las posiciones de FastF1 (sistema local, décimas de metro) a
ETRS89 / UTM 31N (EPSG:25831) con una transformación de Helmert 2D
(4 parámetros: escala, giro, desplazamiento X, desplazamiento Y).

Dos formas de obtener los puntos de control:
  A) MANUAL: un CSV de puntos homólogos (id, x_f1, y_f1, x_utm, y_utm),
     por ejemplo línea de salida, vértices de curvas y entrada a boxes
     digitalizados sobre la ortofoto.
  B) AUTOMÁTICA: ajuste por ICP (Iterative Closest Point) entre la
     trazada de una vuelta y el eje de la pista en EPSG:25831
     (digitalizado o sacado de OpenStreetMap, highway=raceway).

Solo usa numpy y la librería estándar: se puede ejecutar en la consola
Python de QGIS sin instalar nada.

Fuentes: telemetría de FastF1 (github.com/theOehrly/Fast-F1);
cartografía PNOA (CNIG) / ICGC.
"""
import csv
import math
import numpy as np


# ---------------------------------------------------------------- Helmert
def ajustar_helmert(src, dst):
    """Helmert 2D por mínimos cuadrados (similaridad).
    src, dst: arrays (n,2). Devuelve dict con a, b, tx, ty, escala,
    giro_grados y el RMSE en metros.  x' = a*x - b*y + tx ; y' = b*x + a*y + ty
    """
    src = np.asarray(src, float)
    dst = np.asarray(dst, float)
    n = len(src)
    if n < 2:
        raise ValueError("Hacen falta al menos 2 puntos de control (mejor 6 o más).")
    A = np.zeros((2 * n, 4))
    L = np.zeros(2 * n)
    A[0::2, 0] = src[:, 0]; A[0::2, 1] = -src[:, 1]; A[0::2, 2] = 1
    A[1::2, 0] = src[:, 1]; A[1::2, 1] = src[:, 0];  A[1::2, 3] = 1
    L[0::2] = dst[:, 0]; L[1::2] = dst[:, 1]
    p, *_ = np.linalg.lstsq(A, L, rcond=None)
    a, b, tx, ty = p
    res = aplicar_helmert(src, dict(a=a, b=b, tx=tx, ty=ty)) - dst
    return dict(a=a, b=b, tx=tx, ty=ty,
                escala=math.hypot(a, b),
                giro_grados=math.degrees(math.atan2(b, a)),
                rmse_m=float(np.sqrt((res ** 2).sum(axis=1).mean())),
                residuos_m=np.sqrt((res ** 2).sum(axis=1)))


def aplicar_helmert(xy, p):
    xy = np.asarray(xy, float)
    x, y = xy[:, 0], xy[:, 1]
    return np.column_stack((p["a"] * x - p["b"] * y + p["tx"],
                            p["b"] * x + p["a"] * y + p["ty"]))


# ---------------------------------------------------------------- utilidades
def densificar(linea, paso=1.0):
    """Densifica una polilínea (n,2) cada 'paso' metros."""
    linea = np.asarray(linea, float)
    out = [linea[0]]
    for p0, p1 in zip(linea[:-1], linea[1:]):
        d = np.linalg.norm(p1 - p0)
        k = max(1, int(d // paso))
        for t in np.arange(1, k + 1) / k:
            out.append(p0 + (p1 - p0) * t)
    return np.array(out)


def _vecino_mas_cercano(a, b, bloque=2000):
    """Para cada punto de a, índice y distancia del más cercano en b (fuerza bruta por bloques)."""
    idx = np.empty(len(a), int)
    dist = np.empty(len(a))
    for i in range(0, len(a), bloque):
        d2 = ((a[i:i + bloque, None, :] - b[None, :, :]) ** 2).sum(-1)
        j = d2.argmin(1)
        idx[i:i + bloque] = j
        dist[i:i + bloque] = np.sqrt(d2[np.arange(len(j)), j])
    return idx, dist


# ---------------------------------------------------------------- ICP
def ajustar_icp(traza_f1, eje_utm, escala_inicial=0.1, iteraciones=60, paso_giro=2.0):
    """Ajuste automático de la trazada FastF1 al eje de la pista en UTM.
    traza_f1: (n,2) posiciones X,Y de FastF1 (décimas de metro) de UNA vuelta.
    eje_utm:  (m,2) eje de la pista en EPSG:25831 (metros), mejor densificado a 1 m.
    Devuelve los parámetros de Helmert y la distancia media final (m).
    """
    src = np.asarray(traza_f1, float)
    dst = np.asarray(eje_utm, float)
    # submuestreo para la búsqueda gruesa
    s_src = src[:: max(1, len(src) // 400)]
    s_dst = dst[:: max(1, len(dst) // 1500)]
    c_src, c_dst = s_src.mean(0), s_dst.mean(0)

    # 1) búsqueda gruesa del giro (también en espejo no: FastF1 no invierte ejes)
    mejor = None
    for g in np.arange(0, 360, paso_giro):
        r = math.radians(g)
        a, b = escala_inicial * math.cos(r), escala_inicial * math.sin(r)
        p = dict(a=a, b=b, tx=0, ty=0)
        q = aplicar_helmert(s_src - c_src, p) + c_dst
        _, d = _vecino_mas_cercano(q, s_dst)
        if mejor is None or d.mean() < mejor[0]:
            mejor = (d.mean(), g)
    r = math.radians(mejor[1])
    a, b = escala_inicial * math.cos(r), escala_inicial * math.sin(r)
    # pasar a parámetros absolutos: x' = R s (x - c_src) + c_dst
    tx = c_dst[0] - (a * c_src[0] - b * c_src[1])
    ty = c_dst[1] - (b * c_src[0] + a * c_src[1])
    p = dict(a=a, b=b, tx=tx, ty=ty)

    # 2) refinado ICP con todos los puntos
    for _ in range(iteraciones):
        q = aplicar_helmert(src, p)
        j, d = _vecino_mas_cercano(q, dst)
        corte = np.percentile(d, 90)          # descarta el 10 % peor (boxes, errores)
        m = d <= corte
        p = ajustar_helmert(src[m], dst[j[m]])
    q = aplicar_helmert(src, p)
    _, d = _vecino_mas_cercano(q, dst)
    p["dist_media_m"] = float(d.mean())
    p["dist_p95_m"] = float(np.percentile(d, 95))
    return p


# ---------------------------------------------------------------- E/S CSV
def leer_csv(ruta, sep=","):
    with open(ruta, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=sep))


def georreferenciar_csv(ruta_in, ruta_out, params, col_x="X", col_y="Y"):
    """Añade columnas x_25831, y_25831 a un CSV de telemetría de FastF1."""
    filas = leer_csv(ruta_in)
    xy = np.array([[float(r[col_x]), float(r[col_y])] for r in filas])
    utm = aplicar_helmert(xy, params)
    campos = list(filas[0].keys()) + ["x_25831", "y_25831"]
    with open(ruta_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for r, (x, y) in zip(filas, utm):
            r["x_25831"] = f"{x:.3f}"
            r["y_25831"] = f"{y:.3f}"
            w.writerow(r)
    return len(filas)


if __name__ == "__main__":
    import argparse, json
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gcp", help="CSV de puntos de control: id,x_f1,y_f1,x_utm,y_utm")
    ap.add_argument("--vuelta", help="CSV de una vuelta (columnas X,Y) para el ICP")
    ap.add_argument("--eje", help="CSV del eje de la pista en EPSG:25831 (columnas x,y, en orden)")
    ap.add_argument("--entrada", required=True, help="CSV de telemetría a transformar")
    ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    if a.gcp:
        g = leer_csv(a.gcp)
        par = ajustar_helmert([[float(r["x_f1"]), float(r["y_f1"])] for r in g],
                              [[float(r["x_utm"]), float(r["y_utm"])] for r in g])
    else:
        v = leer_csv(a.vuelta); e = leer_csv(a.eje)
        par = ajustar_icp([[float(r["X"]), float(r["Y"])] for r in v],
                          densificar([[float(r["x"]), float(r["y"])] for r in e]))
    n = georreferenciar_csv(a.entrada, a.salida, par)
    par.pop("residuos_m", None)
    print(json.dumps({k: float(v) for k, v in par.items()}, indent=2))
    print(f"{n} puntos escritos en {a.salida}")
