# -*- coding: utf-8 -*-
"""Superficie de la isla del cauce frente a Diamante con Sentinel-2 (2017-2026).
Entrada: agua_AAAA.npz de s2_agua_por_escena.py (mascaras de agua MNDWI > 0 y de validos SCL por fecha).
Cauce de 2017: agua en >= 90 % de las escenas utiles de 2017, dentro de la caja filas 430-730, columnas 420-575
de la grilla del recorte E1_DIAMANTE_BARRANCA (EPSG:32720, 10 m, origen 716010, 6455610).
Por escena (cauce >= 98 % valido): superficie no cubierta por agua. Por anio: superficie con frecuencia de agua < 0,5."""
from rutas import RAIZ
import numpy as np, pandas as pd
from scipy import ndimage
A = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/_agua/"
sh = (1358, 1304); n = sh[0] * sh[1]
def cargar(y):
    q = np.load(A + f"agua_{y}.npz")
    ag = np.unpackbits(q["agua"], axis=1)[:, :n].reshape(-1, *sh).astype(bool)
    va = np.unpackbits(q["validos"], axis=1)[:, :n].reshape(-1, *sh).astype(bool)
    return q["fechas"], ag, va
F = {}
for y in range(2017, 2027):
    f, ag, va = cargar(y); k = va.mean((1, 2)) > 0.8
    F[y] = ag[k].sum(0) / np.maximum(va[k].sum(0), 1)
box = np.zeros(sh, bool); box[430:730, 420:575] = True
roi = ndimage.binary_fill_holes(box & (F[2017] >= 0.9)) & box
rows = []
for y in range(2017, 2027):
    f, ag, va = cargar(y)
    for fe, a, v in zip(f, ag, va):
        if v[roi].mean() < 0.98: continue
        rows.append(dict(fecha=pd.to_datetime(str(fe)), anio=y, tierra_ha=((~a) & v & roi).sum() * 0.01))
d = pd.DataFrame(rows)
an = d.groupby("anio").agg(escenas=("tierra_ha", "size"), mediana_ha=("tierra_ha", "median"), min_ha=("tierra_ha", "min"), max_ha=("tierra_ha", "max"))
an["emergida_ha"] = [((F[y] < 0.5) & roi).sum() * 0.01 for y in an.index]
d.to_csv("isla_s2_por_escena.csv", index=False); an.round(2).to_csv("isla_s2_por_anio.csv")
print(an.round(1))
