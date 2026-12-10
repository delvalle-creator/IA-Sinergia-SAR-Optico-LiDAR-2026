# -*- coding: utf-8 -*-
"""Correlación de amplitudes (offset tracking) COSMO-SkyMed Himage, octubre de 2018, barranca de Diamante.
Pares: 15-19/10 (HI_24, HH-HH, 4 dias) y 12-28/10 (HI_09, HH-VV, 16 dias).
Entradas: recortes SLC de 4000 x 4000 pixeles (Datos/CSK_offset_2018_recortes, .npy + .json con los metadatos
del HDF5 original y el origen del recorte r0, c0) y Datos_ceja_2013/brinks.csv (frente 2013/2018 por transecta).
Metodo: geometria de Doppler nulo con los vectores de estado; amplitud de las imagenes complejas sobremuestreadas x2;
correlacion por FFT en ventanas de 32 px (y 16 px), maximo subpixel parabolico; polinomio de 2.o grado del corregistro
ajustado a ventanas con correlacion > 0,3 (exclusion iterativa a 3 NMAD); rango a horizontal = rango / sen(incidencia).
Zonas en ventanas sin superposicion: cicatriz (<= 40 m del frente de las transectas que la cruzan) y nivel aterrazado
(80-300 m del frente). Umbral de deteccion = 2 x NMAD del nivel aterrazado.
Salida: cosmo_correlacion_amplitudes_oct2018.csv.
Uso: python cosmo_correlacion_amplitudes_2018.py <carpeta Manuscrito_INSUGEO>"""
from rutas import TABLAS
import sys, json, numpy as np, pandas as pd
from pathlib import Path
from pyproj import Transformer
from scipy import stats

B = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
R = B / "v3_SAR_multibanda/Datos/CSK_offset_2018_recortes"
names = ['CSKS2_SCS_B_HI_09_HH_20181012', 'CSKS4_SCS_B_HI_24_HH_20181015', 'CSKS1_SCS_B_HI_24_HH_20181019', 'CSKS2_SCS_B_HI_09_VV_20181028']
pairs = [(names[1], names[2]), (names[0], names[3])]
M = {n: json.load(open(R / (n + '.json'))) for n in names}
S = {}
for n in names:
    a = np.load(R / (n + '.npy')); S[n] = a[..., 0].astype(np.float32) + 1j * a[..., 1].astype(np.float32)
c = 299792458.0
tr = Transformer.from_crs(5347, 4979, always_xy=True); ecef = Transformer.from_crs(4979, 4978, always_xy=True)

def orbit(m):
    t = np.array(m['State Vectors Times']); P = np.array(m['ECEF Satellite Position']); V = np.array(m['ECEF Satellite Velocity']); tm = t.mean()
    cp = [np.polyfit(t - tm, P[:, i], 6) for i in range(3)]; cv = [np.polyfit(t - tm, V[:, i], 6) for i in range(3)]
    return (lambda s: np.stack([np.polyval(q, s - tm) for q in cp], -1)), (lambda s: np.stack([np.polyval(q, s - tm) for q in cv], -1))

def geo2rc(m, X):
    pos, vel = orbit(m); t = np.full(len(X), (m['Zero Doppler Azimuth First Time'] + m['Zero Doppler Azimuth Last Time']) / 2)
    for _ in range(20):
        d = pos(t) - X; v = vel(t); t = t - (d * v).sum(1) / (v * v).sum(1)
    Rr = np.linalg.norm(pos(t) - X, axis=1)
    return ((t - m['Zero Doppler Azimuth First Time']) / m['Line Time Interval'] - m['r0'],
            (2 * Rr / c - m['Zero Doppler Range First Time']) / m['Column Time Interval'] - m['c0'])

def ov2(z):
    F = np.fft.fftshift(np.fft.fft2(z)); n, m = z.shape
    P = np.zeros((2 * n, 2 * m), complex); P[n // 2:n // 2 + n, m // 2:m // 2 + m] = F
    return np.abs(np.fft.ifft2(np.fft.ifftshift(P)))

def xcorr_shift(a, b):
    a = a - a.mean(); b = b - b.mean()
    C = np.fft.fftshift(np.real(np.fft.ifft2(np.fft.fft2(a) * np.conj(np.fft.fft2(b)))))
    i, j = np.unravel_index(np.argmax(C), C.shape); pk = C[i, j] / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9)
    par = lambda cm, c0, cp: 0 if (cm - 2 * c0 + cp) == 0 else 0.5 * (cm - cp) / (cm - 2 * c0 + cp)
    di = par(C[i - 1, j], C[i, j], C[i + 1, j]) if 0 < i < C.shape[0] - 1 else 0
    dj = par(C[i, j - 1], C[i, j], C[i, j + 1]) if 0 < j < C.shape[1] - 1 else 0
    return i + di - C.shape[0] // 2, j + dj - C.shape[1] // 2, pk

G = {}
for m_, s_ in pairs:
    G[(m_, s_)] = xcorr_shift(np.abs(S[s_][1500:2524, 1500:2524]), np.abs(S[m_][1500:2524, 1500:2524]))[:2]

def offsets(m_, s_, rows, cols, W):
    gi, gj = G[(m_, s_)]; ii, jj = int(round(gi)), int(round(gj)); A_, B_ = S[m_], S[s_]; h = W // 2
    out = np.full((len(rows), len(cols), 3), np.nan, np.float32)
    for a, r in enumerate(rows):
        for b_, cc in enumerate(cols):
            if min(r - h, cc - h, r + ii - h, cc + jj - h) < 0 or r + h + abs(ii) + 1 > A_.shape[0] or cc + h + abs(jj) + 1 > A_.shape[1]:
                continue
            di, dj, pk = xcorr_shift(ov2(B_[r + ii - h:r + ii + h, cc + jj - h:cc + jj + h]), ov2(A_[r - h:r + h, cc - h:cc + h]))
            out[a, b_] = (di / 2 + ii, dj / 2 + jj, pk)
    return out

def design(r, c_):
    r = (r - 2000) / 2000; c_ = (c_ - 2000) / 2000
    return np.c_[np.ones_like(r), r, c_, r * c_, r * r, c_ * c_]

br = pd.read_csv(TABLAS + "frente_por_transecta.csv")
x = np.where(br.x2018.notna(), br.x2018, br.x2013); y = np.where(br.y2018.notna(), br.y2018, br.y2013)
z = np.nan_to_num(br.zp2013.values, nan=50) + 16.0          # SRVN16 + ondulacion aproximada del geoide
lon, lat, _ = tr.transform(x, y, np.zeros_like(x)); XYZ = np.c_[ecef.transform(lon, lat, z)]
cic = br.cic.values.astype(bool)

out = []
for p in pairs:
    mm = M[p[0]]; inc = np.radians((mm['Near Incidence Angle'] + mm['Far Incidence Angle']) / 2)
    ls, cs = mm['Line Spacing'], mm['Column Spacing']; gs = cs / np.sin(inc)
    cr = np.arange(64, 3940, 64); CO = offsets(*p, cr, cr, 64)
    RR, CC = np.meshgrid(cr, cr, indexing='ij'); ok = (CO[..., 2] > 0.3) & np.isfinite(CO[..., 0]); X = design(RR[ok], CC[ok]); cf = {}
    for k in (0, 1):
        yv = CO[..., k][ok]; w = np.ones_like(yv, bool)
        for _ in range(5):
            q, *_ = np.linalg.lstsq(X[w], yv[w], rcond=None); e = yv - X @ q; s = 1.4826 * np.median(np.abs(e[w] - np.median(e[w]))); w = np.abs(e) < 3 * s
        cf[k] = q
    r, c_ = geo2rc(mm, XYZ); okp = np.isfinite(r)
    for W in (32, 16):
        r0 = int(np.nanmean(r[cic])); c0 = int(np.nanmean(c_[cic]))
        rows = np.arange(r0 - 360, r0 + 361, W); cols = np.arange(c0 - 360, c0 + 361, W)
        o = offsets(*p, rows, cols, W); Rg, Cg = np.meshgrid(rows, cols, indexing='ij'); Xd = design(Rg.ravel(), Cg.ravel())
        gr = (o[..., 1] - (Xd @ cf[1]).reshape(Rg.shape)) * cs / np.sin(inc)
        def mind(sel):
            rr = r[sel & okp]; cc_ = c_[sel & okp]
            return np.sqrt(((Rg[..., None] - rr) * ls) ** 2 + ((Cg[..., None] - cc_) * gs) ** 2).min(-1)
        dc = mind(cic); dn = mind(~cic); v = np.isfinite(gr) & (o[..., 2] > 0.15)
        zc = v & (dc <= 40); zt = v & (np.minimum(dc, dn) > 80) & (np.minimum(dc, dn) < 300)
        nmad = lambda a: 1.4826 * np.median(np.abs(a - np.median(a)))
        days = (pd.Timestamp(p[1][-8:]) - pd.Timestamp(p[0][-8:])).days
        um = 2 * nmad(gr[zt])
        out.append(dict(par=f"{p[0][-8:]}-{p[1][-8:]}", dias=days, chip_px=W, n_cic=int(zc.sum()), rg_cic_m=np.median(gr[zc]),
                        n_ter=int(zt.sum()), rg_ter_nmad=nmad(gr[zt]), p_MW=stats.mannwhitneyu(gr[zc], gr[zt]).pvalue,
                        umbral_m=um, umbral_mm_dia=um / days * 1000))
T = pd.DataFrame(out); T.round(4).to_csv("cosmo_correlacion_amplitudes_oct2018.csv", index=False); print(T.round(3).to_string())
