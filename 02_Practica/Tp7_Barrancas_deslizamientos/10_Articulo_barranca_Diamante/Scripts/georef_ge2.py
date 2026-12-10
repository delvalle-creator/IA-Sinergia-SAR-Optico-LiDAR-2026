# -*- coding: utf-8 -*-
"""Georreferenciación final de las 16 imágenes de Google Earth Pro. Todas se exportaron con la misma vista
(centro, altura y orientación fijos), de modo que comparten la geometría de pantalla. Se usa la transformación
afín de la imagen del 29/03/2013 (57 puntos SIFT contra la ortofoto IGN 2013, error medio cuadrático 0,77 m) y
se corrige para cada fecha el corrimiento residual del mosaico de Google respecto de esa imagen por correlación
de fase de gradientes (a 0,44 m). Salida: GeoTIFF a 0,5 m en EPSG:5347."""
import sys, glob, os, json, numpy as np, cv2, rasterio
from rasterio.enums import Resampling
from affine import Affine
exec(open('georef_ge.py').read().split('res = {}')[0])
def ajuste(fn):
    im = cv2.imread(fn); gr0 = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); px = 0.22
    g1 = cl.apply(cv2.resize(gr0, None, fx=px, fy=px, interpolation=cv2.INTER_AREA))
    best = None
    for p in np.arange(0.200, 0.2401, 0.0025):
        g = grad(cv2.resize(gr0, None, fx=p, fy=p, interpolation=cv2.INTER_AREA)); Hh, Ww = g.shape
        t = g[Hh//5:4*Hh//5, Ww//3:Ww-20]; rr = cv2.matchTemplate(G, t, cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(rr)
        if best is None or mx > best[0]: best = (mx, p, loc[0]-Ww//3, loc[1]-Hh//5)
    _, px, ox, oy = best; g1 = cl.apply(cv2.resize(gr0, None, fx=px, fy=px, interpolation=cv2.INTER_AREA)); Hh, Ww = g1.shape
    x0, y0 = max(int(ox)-100, 0), max(int(oy)-100, 0); x1, y1 = min(int(ox)+Ww+100, w), min(int(oy)+Hh+100, h)
    ko, do = sift.detectAndCompute(ogc[y0:y1, x0:x1], None); kg, dg = sift.detectAndCompute(g1, None)
    m = bf.knnMatch(dg, do, k=2); good = [a for a, b in m if a.distance < 0.8*b.distance]
    src = np.float32([kg[a.queryIdx].pt for a in good]); dst = np.float32([ko[a.trainIdx].pt for a in good]) + [x0, y0]
    near = np.hypot(*((src + [ox, oy]) - dst).T) < 15
    M, inl = cv2.estimateAffine2D(src[near], dst[near], ransacReprojThreshold=2.0, maxIters=20000)
    inl = inl.ravel().astype(bool); p = np.c_[src[near][inl], np.ones(inl.sum())] @ M.T
    rms = float(np.sqrt(np.mean(np.sum((p - dst[near][inl])**2, 1))))
    return np.vstack([M, [0, 0, 1]]) @ np.diag([px, px, 1.0]), int(inl.sum()), rms
REF = GE + "GE_2013-03-29_Maxar.jpg"
Aref, npt, rms = ajuste(REF); print("referencia 29/03/2013:", npt, "puntos, RMS", round(rms, 2), "m")
def gsmall(fn, f=0.5):
    a = cv2.cvtColor(cv2.imread(fn), cv2.COLOR_BGR2GRAY); a = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    return grad(cl.apply(a))
gref = gsmall(REF); win = cv2.createHanningWindow(gref.shape[::-1], cv2.CV_32F)
res = {}
for fn in sorted(glob.glob(GE + "GE_*.jpg")):
    nm = os.path.basename(fn)[:-4]; im = cv2.imread(fn)
    (dx, dy), resp = cv2.phaseCorrelate(gref, gsmall(fn), win) if fn != REF else ((0.0, 0.0), 1.0)
    dx, dy = dx/0.5, dy/0.5      # píxeles GE: la fecha está corrida (dx, dy) respecto de la referencia
    if np.hypot(dx, dy)*0.22 > 10: dx, dy = 0.0, 0.0   # correlación sin pico claro (2005): sin corrección
    A = Aref @ np.array([[1, 0, -dx], [0, 1, -dy], [0, 0, 1.0]]); A = np.diag([2.0, 2.0, 1.0]) @ A
    Wo, Ho = w*2, h*2; warped = cv2.warpAffine(im, A[:2], (Wo, Ho), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    ys, xs = np.where(warped.max(2) > 0); y0c, y1c, x0c, x1c = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    T05 = To*Affine.scale(0.5, 0.5)
    with rasterio.open(OUT + nm + "_EPSG5347_0p5m.tif", "w", driver="GTiff", height=y1c-y0c, width=x1c-x0c, count=3, dtype="uint8",
                       crs="EPSG:5347", transform=T05*Affine.translation(x0c, y0c), compress="deflate", tiled=True) as d:
        d.write(np.moveaxis(warped[y0c:y1c, x0c:x1c, ::-1], -1, 0))
    res[nm] = dict(corrimiento_m=round(float(np.hypot(dx, dy)*Aref[0, 0]), 2), respuesta=round(float(resp), 2))
    print(nm, res[nm], flush=True)
res["_referencia"] = dict(imagen="GE_2013-03-29_Maxar", puntos=npt, rms_m=round(rms, 2), m_por_pixel=round(float(Aref[0, 0]), 4))
json.dump(res, open(OUT + "georef_rms.json", "w"), indent=1, ensure_ascii=False)
