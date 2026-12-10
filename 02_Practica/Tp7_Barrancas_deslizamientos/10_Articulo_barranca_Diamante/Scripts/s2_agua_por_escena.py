# -*- coding: utf-8 -*-
"""Mascara de agua por escena Sentinel-2 L2A (R067, T20HQK) en el recorte E1_DIAMANTE_BARRANCA.
Agua: MNDWI = (B03 - B11) / (B03 + B11) > 0, con B11 llevado a 10 m por repeticion; pixeles validos
segun SCL (se descartan 0 sin dato, 1 saturado, 3 sombra de nube, 8-10 nubes y cirros).
Se resta el desplazamiento de 1000 en las escenas con linea de base >= 04.00.
Si una fecha tiene dos procesamientos, se usa el de linea de base mas alta.
Salida: un .npz por anio con, por fecha, la mascara de agua y la de validos (empaquetadas)."""
from rutas import RAIZ
import os, sys, json, glob, re
import numpy as np
from PIL import Image
G = RAIZ
DIRS = sorted(glob.glob(G + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/*/")) + \
       sorted(glob.glob(G + "02_Practica/00_COMUN/08_Originales_crudos/PLANETARY/E1_DIAMANTE_BARRANCA/sentinel-2-l2a/*/"))
OUT = G + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/_agua/"
os.makedirs(OUT, exist_ok=True)
def base(d):
    for f in ("propiedades.json", "item_STAC.json"):
        p = os.path.join(d, f)
        if os.path.exists(p):
            j = json.load(open(p)); j = j.get("properties", j)
            return float(j.get("s2:processing_baseline", "0"))
    return 0.0
porfecha = {}
for d in DIRS:
    if not os.path.exists(os.path.join(d, ".completo")):
        continue
    f = os.path.basename(d.rstrip("/"))[:8]; b = base(d)
    if f not in porfecha or b > porfecha[f][1]:
        porfecha[f] = (d, b)
print("fechas:", len(porfecha))
anios = {}
for f, (d, b) in sorted(porfecha.items()):
    rd = lambda n: np.array(Image.open(os.path.join(d, n + ".tif"))).astype("f4")
    g = rd("B03"); s = np.kron(rd("B11"), np.ones((2, 2), "f4"))[:g.shape[0], :g.shape[1]]
    scl = np.kron(rd("SCL"), np.ones((2, 2), "f4"))[:g.shape[0], :g.shape[1]]
    if b >= 4.0:
        g = g - 1000; s = s - 1000
    if g.shape != (1358, 1304):
        print("forma distinta", f, g.shape); continue
    m = (g + s) > 0
    mndwi = np.where(m, (g - s) / np.where(m, g + s, 1), np.nan)
    val = ~np.isin(scl, [0, 1, 3, 8, 9, 10]) & np.isfinite(mndwi) & (g > -500)
    agua = (mndwi > 0) & val
    anios.setdefault(f[:4], []).append((f, np.packbits(agua), np.packbits(val), b))
for y, L in anios.items():
    np.savez_compressed(OUT + "agua_%s.npz" % y, fechas=np.array([x[0] for x in L]), agua=np.stack([x[1] for x in L]),
                        validos=np.stack([x[2] for x in L]), base=np.array([x[3] for x in L]), forma=np.array([1358, 1304]))
    print(y, len(L))
