# -*- coding: utf-8 -*-
"""Par ALOS-2 PALSAR-2 ScanSAR WBD L1.1 del 15/02 y 29/03/2022 (reactivación de marzo de 2022); mismo procedimiento que el par del 04/09 y 16/10/2018 (subfranja F4) sobre la barranca de Diamante.
Entrada: recortes complejos (I, Q) y prefijos de linea hechos con alos2_zip_recorte.py directamente desde los zip.
1) Calibracion: sigma0 = |DN|^2 * 10^(CF/10), CF = -83,0 dB (LED).
2) Corregistro: correlacion de amplitudes (log) en 21 bloques; desplazamiento mediano 1,08 lineas y -0,29 columnas; se
   aplica a la escena del 16/10 con desplazamiento de Fourier.
3) Interferograma A * conj(B); se quita la franja orbital (pico del espectro 2D: -0,00012 ciclos/linea, 0,0013 ciclos/col).
4) Coherencia en ventanas de 21 x 5 muestras (unos 63 x 62 m); HH y HV.
5) Ubicacion de cada muestra con los puntos de enlace de cada linea (interpolacion cuadratica en rango, como
   procesar_alos2_scansar.py), EPSG:5347; incidencia sobre el elipsoide 44,0-44,1 grados en las zonas.
6) Estadisticos por zona (muestras) y grilla de 10 m (promedio de muestras) para la Figura 8 y el Apéndice 2.
Control de ubicacion: el contraste de coherencia agua/tierra (Sentinel-2 2018) es maximo sin desplazar la grilla."""
from rutas import RAIZ, CAPAS
import numpy as np, json, os, struct
import geopandas as gpd, pandas as pd, rasterio
from numpy.fft import fft2, ifft2, fftshift, fftfreq
from scipy.ndimage import uniform_filter
from rasterio.features import rasterize
from pyproj import Transformer
from affine import Affine
D = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_ALOS2_2022/"
A_, B_ = "ALOS2417624250-220215", "ALOS2423834250-220329"
CF = -83.0; K = 10 ** (CF / 10)
def cplx(esc, pol):
    a = np.load(D + f"{esc}_F4_{pol}_iq.npy"); return (a[..., 0] + 1j * a[..., 1]).astype(np.complex64)
amp = lambda z: np.log(np.abs(z) + 1e-3)
def subpix(x, y):
    c = np.abs(fftshift(ifft2(fft2(x - x.mean()) * np.conj(fft2(y - y.mean())))))
    i = np.unravel_index(c.argmax(), c.shape); pk = np.array(i) - np.array(c.shape) // 2
    par = lambda v, k: 0.5 * (v[k - 1] - v[k + 1]) / (v[k - 1] - 2 * v[k] + v[k + 1])
    return pk[0] + par(c[:, i[1]], i[0]), pk[1] + par(c[i[0], :], i[1])
def fshift(z, dy, dx):
    ky = fftfreq(z.shape[0])[:, None]; kx = fftfreq(z.shape[1])[None, :]
    return ifft2(fft2(z) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).astype(np.complex64)
def coh(I, a, b, wy=21, wx=5):
    num = uniform_filter(I.real, (wy, wx)) + 1j * uniform_filter(I.imag, (wy, wx))
    den = np.sqrt(uniform_filter(np.abs(a) ** 2, (wy, wx)) * uniform_filter(np.abs(b) ** 2, (wy, wx)))
    return np.abs(num) / np.maximum(den, 1e-12)
A0, B0 = cplx(A_, "HH"), cplx(B_, "HH"); nl = min(len(A0), len(B0)); nc = min(A0.shape[1], B0.shape[1])
A1, B1 = A0[:nl, :nc], B0[:nl, :nc]
O = np.array([subpix(amp(A1[r:r + 512, q:q + 256]), amp(B1[r:r + 512, q:q + 256])) for r in range(500, 7500, 1000) for q in (300, 900, 1500)])
dl, dc = np.median(O, axis=0); print("corregistro", round(dl,2), round(dc,2))
Bs = fshift(B1, dl, dc); I = A1 * np.conj(Bs)
F = np.abs(fftshift(fft2(I[::4, :]))); i = np.unravel_index(F.argmax(), F.shape)
fy = (i[0] - F.shape[0] // 2) / F.shape[0] / 4; fx = (i[1] - F.shape[1] // 2) / F.shape[1]
yy, xx = np.mgrid[0:nl, 0:nc]; ramp = np.exp(-2j * np.pi * (fy * yy + fx * xx)).astype(np.complex64)
G = coh(I * ramp, A1, Bs)
Ahv = cplx(A_, "HV")[:nl, :nc]; Bhv = fshift(cplx(B_, "HV")[:nl, :nc], dl, dc); Ghv = coh(Ahv * np.conj(Bhv) * ramp, Ahv, Bhv)
ja = json.load(open(D + A_ + "_recorte.json"))["F4"]
pre = np.load(D + A_ + "_F4_prefijos.npy")[:nl]
la = np.array([struct.unpack(">3i", r[192:204].tobytes()) for r in pre], 'f8') / 1e6
lo = np.array([struct.unpack(">3i", r[204:216].tobytes()) for r in pre], 'f8') / 1e6
u = (ja["c0c1"][0] + np.arange(nc)) / (ja["npix"] - 1); cq = lambda f0, f5, f1: (f0, -3 * f0 + 4 * f5 - f1, 2 * f0 - 4 * f5 + 2 * f1)
a0, b0, c0 = cq(la[:, 0:1], la[:, 1:2], la[:, 2:3]); LAT = a0 + b0 * u + c0 * u * u
a0, b0, c0 = cq(lo[:, 0:1], lo[:, 1:2], lo[:, 2:3]); LON = a0 + b0 * u + c0 * u * u
X, Y = Transformer.from_crs(4326, 5347, always_xy=True).transform(LON, LAT)
x0, y0, x1, y1, px = 5436000, 6450000, 5442000, 6456000, 10; W, H = (x1 - x0) // px, (y1 - y0) // px; T = Affine(px, 0, x0, 0, -px, y1)
c = ((X - x0) / px).astype(int); r = ((y1 - Y) / px).astype(int); ok = (c >= 0) & (c < W) & (r >= 0) & (r < H); k = (r * W + c)[ok]; n = np.bincount(k, minlength=W * H)
def grid(v):
    s = np.bincount(k, weights=v[ok].astype('f8'), minlength=W * H); return np.where(n > 0, s / np.maximum(n, 1), np.nan).reshape(H, W).astype('f4')
for nm, v in {"coh_HH": G, "coh_HV": Ghv, "HH_A": np.abs(A1) ** 2 * K, "HH_B": np.abs(Bs) ** 2 * K, "HV_A": np.abs(Ahv) ** 2 * K, "HV_B": np.abs(Bhv) ** 2 * K}.items():
    with rasterio.open(f"alos2_2022_{nm}_10m.tif", "w", driver="GTiff", width=W, height=H, count=1, dtype="float32", crs="EPSG:5347", transform=T, nodata=np.nan, compress="deflate") as d:
        d.write(grid(v), 1)
# estadisticos por zona sobre las muestras (alos2_por_zona.csv); el Apéndice 2 sale de la grilla de 10 m (coherencia_por_zona.py)
T7 = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
zones = [("Cicatriz", cd[cd.tipo == 'cicatriz']), ("Depósito", cd[cd.tipo == 'deposito']),
         ("Corredor de 433 m", gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg").to_crs(5347)),
         ("Escarpa de control", gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)),
         ("Nivel aterrazado estable", gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347))]
b = np.array([g.total_bounds for _, g in zones]); zx0, zy1 = b[:, 0].min() - 100, b[:, 3].max() + 100; zW, zH = int((b[:, 2].max() + 100 - zx0) / 2), int((zy1 - b[:, 1].min() + 100) / 2)
code = np.zeros((zH, zW), 'u1')
for j, (_, g) in enumerate(zones, 1):
    m = rasterize(g.geometry, (zH, zW), transform=Affine(2, 0, zx0, 0, -2, zy1), fill=0, default_value=1).astype(bool); code[(code == 0) & m] = j
cc = ((X - zx0) / 2).astype(int); rr = ((zy1 - Y) / 2).astype(int); inb = (cc >= 0) & (cc < zW) & (rr >= 0) & (rr < zH)
Z = np.zeros(X.shape, 'u1'); Z[inb] = code[rr[inb], cc[inb]]
lin = lambda v: 10 * np.log10(np.mean(v))
rows = [dict(zona=nm, muestras=int((Z == j).sum()), coh_HH_med=float(np.median(G[Z == j])), coh_HV_med=float(np.median(Ghv[Z == j])),
             HH_1502=lin(np.abs(A1[Z == j]) ** 2 * K), HH_2903=lin(np.abs(Bs[Z == j]) ** 2 * K)) for j, (nm, _) in enumerate(zones, 1)]
R = pd.DataFrame(rows); R["dHH"] = R.HH_2903 - R.HH_1502; R.round(3).to_csv("alos2_2022_por_zona.csv", index=False); print(R.round(2))
