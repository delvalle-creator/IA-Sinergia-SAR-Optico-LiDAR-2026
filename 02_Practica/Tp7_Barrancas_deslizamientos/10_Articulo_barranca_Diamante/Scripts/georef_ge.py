# -*- coding: utf-8 -*-
"""Georreferencia las imágenes históricas de Google Earth Pro (JPG sin coordenadas, norte arriba, vista cenital)
contra la ortofoto IGN 2013 (0,40 m, EPSG:5347). 1) Escala y posición aproximadas por correlación normalizada de
gradientes a 1 m (escala buscada 0,20-0,24 m por píxel). 2) Ajuste fino con rasgos SIFT dentro de esa huella,
transformación afín por RANSAC (umbral 2 m). 3) GeoTIFF a 0,5 m en EPSG:5347. Informa el error medio cuadrático
de los puntos de control aceptados (m)."""
from rutas import RAIZ
import sys, glob, os, json, numpy as np, cv2, rasterio
from rasterio.enums import Resampling
from affine import Affine
ORTO = RAIZ + "03_Trabajos_futuros/Datos_barranca_Diamante/IGN_Ortofoto_2013/IGN_Ortofoto_2013_Diamante_0p4m_EPSG5347.tif"
GE = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_GoogleEarth_historicas/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "georef/"; os.makedirs(OUT, exist_ok=True)
with rasterio.open(ORTO) as r:
    h, w = int(r.height*r.res[0]), int(r.width*r.res[0])
    o = r.read([1, 2, 3], out_shape=(3, h, w), resampling=Resampling.average)
    To = r.transform*Affine.scale(r.width/w, r.height/h)
og = cv2.cvtColor(np.moveaxis(o, 0, -1).astype(np.uint8), cv2.COLOR_RGB2GRAY)
def grad(a):
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.0); return np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0), cv2.Sobel(a, cv2.CV_32F, 0, 1))
G = grad(og); cl = cv2.createCLAHE(3.0, (8, 8)); ogc = cl.apply(og)
sift = cv2.SIFT_create(20000); bf = cv2.BFMatcher(cv2.NORM_L2)
res = {}
for fn in sorted(glob.glob(GE + "GE_*.jpg")):
    nm = os.path.basename(fn)[:-4]
    im = cv2.imread(fn); gr0 = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    best = None
    for px in np.arange(0.200, 0.2401, 0.0025):
        g = grad(cv2.resize(gr0, None, fx=px, fy=px, interpolation=cv2.INTER_AREA)); Hh, Ww = g.shape
        t = g[Hh//5:4*Hh//5, Ww//3:Ww-20]; rr = cv2.matchTemplate(G, t, cv2.TM_CCOEFF_NORMED); _, mx, _, loc = cv2.minMaxLoc(rr)
        if best is None or mx > best[0]: best = (mx, px, loc[0]-Ww//3, loc[1]-Hh//5)
    ncc, px, ox, oy = best
    # SIFT guiado: imagen GE a 1 m, coordenadas predichas en la ortofoto = (x*1 + ox, y + oy)
    g1 = cl.apply(cv2.resize(gr0, None, fx=px, fy=px, interpolation=cv2.INTER_AREA)); Hh, Ww = g1.shape
    x0, y0 = max(int(ox)-100, 0), max(int(oy)-100, 0); x1, y1 = min(int(ox)+Ww+100, w), min(int(oy)+Hh+100, h)
    ko, do = sift.detectAndCompute(ogc[y0:y1, x0:x1], None); kg, dg = sift.detectAndCompute(g1, None)
    m = bf.knnMatch(dg, do, k=2); good = [a for a, b in m if a.distance < 0.8*b.distance]
    src = np.float32([kg[a.queryIdx].pt for a in good]); dst = np.float32([ko[a.trainIdx].pt for a in good]) + [x0, y0]
    pred = src + [ox, oy]; near = np.hypot(*(pred - dst).T) < 15          # coherentes con la posición aproximada
    if near.sum() >= 6:
        M, inl = cv2.estimateAffine2D(src[near], dst[near], ransacReprojThreshold=2.0, maxIters=20000)
        inl = inl.ravel().astype(bool); p = (np.c_[src[near][inl], np.ones(inl.sum())] @ M.T)
        rms = float(np.sqrt(np.mean(np.sum((p - dst[near][inl])**2, 1)))); npt = int(inl.sum())
    else:
        M = np.array([[1.0, 0, ox], [0, 1.0, oy]]); rms = float('nan'); npt = 0
    # matriz de la imagen completa (píxeles GE) -> píxeles de la ortofoto a 0,5 m
    A = np.vstack([M, [0, 0, 1]]) @ np.diag([px, px, 1.0]); A = np.diag([2.0, 2.0, 1.0]) @ A
    Wo, Ho = w*2, h*2
    warped = cv2.warpAffine(im, A[:2], (Wo, Ho), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    T05 = To*Affine.scale(0.5, 0.5)
    ys, xs = np.where(warped.max(2) > 0); y0c, y1c, x0c, x1c = ys.min(), ys.max()+1, xs.min(), xs.max()+1
    with rasterio.open(OUT + nm + "_EPSG5347_0p5m.tif", "w", driver="GTiff", height=y1c-y0c, width=x1c-x0c, count=3, dtype="uint8",
                       crs="EPSG:5347", transform=T05*Affine.translation(x0c, y0c), compress="deflate", tiled=True) as d:
        d.write(np.moveaxis(warped[y0c:y1c, x0c:x1c, ::-1], -1, 0))
    res[nm] = dict(m_por_pixel=round(float(px), 4), ncc=round(float(ncc), 2), puntos=npt, rms_m=round(rms, 2))
    print(nm, res[nm], flush=True)
json.dump(res, open(OUT + "georef_rms.json", "w"), indent=1)
