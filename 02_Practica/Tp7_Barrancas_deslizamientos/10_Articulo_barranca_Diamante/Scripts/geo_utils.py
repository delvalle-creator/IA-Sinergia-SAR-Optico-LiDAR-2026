# -*- coding: utf-8 -*-
"""Utilidades comunes para mapas en coordenadas geográficas (grados y minutos)."""
from figbase import *
from rasterio.warp import reproject, Resampling, transform_bounds
from affine import Affine
from matplotlib.ticker import FixedLocator, FuncFormatter
from pyproj import Transformer

GEO = "EPSG:4326"
LAT0 = -32.07
KX = 111320 * np.cos(np.radians(abs(LAT0)))   # m por grado de longitud
ASP = 1 / np.cos(np.radians(abs(LAT0)))
T = Transformer.from_crs(5347, 4326, always_xy=True)

def to_geo(src_path, bands, res_deg, bounds=None, avg=False):
    with rasterio.open(src_path) as r:
        l, b, rr, t = bounds or transform_bounds(r.crs, GEO, *r.bounds)
        W = int((rr - l) / res_deg); H = int((t - b) / res_deg)
        tr = Affine(res_deg, 0, l, 0, -res_deg, t)
        out = np.zeros((len(bands), H, W), np.float32)
        for k, bi in enumerate(bands):
            reproject(rasterio.band(r, bi), out[k], dst_transform=tr, dst_crs=GEO,
                      resampling=Resampling.average if avg else Resampling.bilinear)
    return out, [l, l + W * res_deg, t - H * res_deg, t]

def dm(v, hp, hn, dec):
    h = hn if v < 0 else hp
    v = abs(v); d = int(v); m = (v - d) * 60
    m = round(m, dec)
    if m >= 60: d += 1; m -= 60
    s = f"{m:0{3 + dec if dec else 2}.{dec}f}".replace(".", ",")
    return f"{d}° {s}′ {h}"

def geo_axes(ax, step_min, dec=0, margen=0.03, ylabels=True, margen_y=None, fs=None, step_x=None):
    """Marcas cada step_min minutos; rótulo una sí y una no (la otra queda como guion).
    Sólo grados y minutos (dec = decimales de minuto cuando la ventana es chica)."""
    for axis, lim, hp, hn, mg in ((ax.xaxis, ax.get_xlim(), "E", "O", margen), (ax.yaxis, ax.get_ylim(), "N", "S", margen if margen_y is None else margen_y)):
        lo, hi = lim
        st = ((step_x or step_min) if axis is ax.xaxis else step_min) / 60
        k0 = int(np.ceil(lo / st - 1e-9)); k1 = int(np.floor(hi / st + 1e-9))
        ticks = [k * st for k in range(k0, k1 + 1)]
        lab = [t for k, t in zip(range(k0, k1 + 1), ticks) if k % 2 == 0]
        unl = [t for t in ticks if t not in lab]
        m = mg * (hi - lo)
        unl += [t for t in lab if not (lo + m < t < hi - m)]
        lab = [t for t in lab if lo + m < t < hi - m]
        axis.set_major_locator(FixedLocator(lab)); axis.set_minor_locator(FixedLocator(unl))
        axis.set_major_formatter(FuncFormatter(lambda v, p, hp=hp, hn=hn: dm(v, hp, hn, dec)))
    ax.tick_params(which='both', length=4, width=0.6)
    if fs: ax.tick_params(which='major', labelsize=fs)
    if not ylabels: ax.set_yticklabels([])
    for t in ax.get_yticklabels():
        t.set_rotation(90); t.set_rotation_mode('anchor'); t.set_ha('center'); t.set_va('bottom')
    ax.set_xlabel(""); ax.set_ylabel("")

def scale_bar_geo(fig, ax, length_m, x, y, label, h=0.006):
    x0, x1 = ax.get_xlim(); bb = ax.get_position()
    frac = (length_m / KX) / (x1 - x0) * bb.width
    fig.patches.append(mpl.patches.Rectangle((x, y), frac / 2, h, transform=fig.transFigure, facecolor='k', edgecolor='k', lw=.5))
    fig.patches.append(mpl.patches.Rectangle((x + frac / 2, y), frac / 2, h, transform=fig.transFigure, facecolor='w', edgecolor='k', lw=.5))
    fig.text(x, y + h + 0.004, "0", ha='center', va='bottom'); fig.text(x + frac, y + h + 0.004, label, ha='center', va='bottom')
