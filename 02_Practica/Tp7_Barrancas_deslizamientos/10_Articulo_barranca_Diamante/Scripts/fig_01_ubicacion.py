# -*- coding: utf-8 -*-
from rutas import CAPAS
from figbase import *
from rasterio.warp import reproject, Resampling, transform_bounds
from affine import Affine
from matplotlib.ticker import FixedLocator, FuncFormatter
import matplotlib.patheffects as pe

# --- coordenadas geográficas (POSGAR 2007, EPSG:5340 ~ WGS84) ---
GEO = "EPSG:4326"
LAT0 = -32.07
KX = 111320 * np.cos(np.radians(abs(LAT0)))  # m por grado de longitud

def to_geo(src_path, bands, res_deg, bounds=None, decim=1):
    with rasterio.open(src_path) as r:
        l, b, rr, t = bounds or transform_bounds(r.crs, GEO, *r.bounds)
        W = int((rr - l) / res_deg); H = int((t - b) / res_deg)
        tr = Affine(res_deg, 0, l, 0, -res_deg, t)
        out = np.zeros((len(bands), H, W), np.float32)
        for k, bi in enumerate(bands):
            reproject(rasterio.band(r, bi), out[k], dst_transform=tr, dst_crs=GEO,
                      resampling=Resampling.cubic if decim == 1 else Resampling.average)
    return out, [l, l + W * res_deg, t - H * res_deg, t]

def dms(v, hemi_pos, hemi_neg):
    h = hemi_neg if v < 0 else hemi_pos
    v = abs(v); d = int(v); m = (v - d) * 60
    sec = int(round((m - int(m)) * 60 + 1e-9)); mi = int(m)
    if sec == 60: mi += 1; sec = 0
    if mi == 60: d += 1; mi = 0
    return f"{d}° {mi:02d}′ {h}"

def geo_axes(ax, step_min, ylabel=True):
    """Marcas cada step_min minutos; rótulo una sí y una no (las otras quedan como guion)."""
    st = step_min / 60
    for axis, lim, fmt in ((ax.xaxis, ax.get_xlim(), lambda v: dms(v, "E", "O")),
                           (ax.yaxis, ax.get_ylim(), lambda v: dms(v, "N", "S"))):
        lo, hi = lim
        ticks = np.arange(np.ceil(lo / st) * st, hi, st)
        # rotular las que caen en múltiplos de 2*step
        lab = [t for t in ticks if abs(round(t / (2 * st)) - t / (2 * st)) < 1e-6]
        unl = [t for t in ticks if t not in lab]
        m = 0.03 * (hi - lo)   # sin rótulos pegados a las esquinas
        unl += [t for t in lab if not (lo + m < t < hi - m)]
        lab = [t for t in lab if lo + m < t < hi - m]
        axis.set_major_locator(FixedLocator(lab))
        axis.set_minor_locator(FixedLocator(unl))
        axis.set_major_formatter(FuncFormatter(lambda v, p, f=fmt: f(v)))
    ax.tick_params(which='major', length=4, width=0.6)
    ax.tick_params(which='minor', length=4, width=0.6)
    for t in ax.get_yticklabels(): t.set_rotation(90); t.set_rotation_mode('anchor'); t.set_ha('center'); t.set_va('bottom')
    for t in ax.get_xticklabels(): t.set_ha('center')
    ax.set_xlabel(""); ax.set_ylabel("")

def scale_bar_geo(fig, ax, length_m, x, y, label, h=0.006):
    x0, x1 = ax.get_xlim(); bb = ax.get_position()
    frac = (length_m / KX) / (x1 - x0) * bb.width
    fig.patches.append(mpl.patches.Rectangle((x, y), frac / 2, h, transform=fig.transFigure, facecolor='k', edgecolor='k', lw=.5))
    fig.patches.append(mpl.patches.Rectangle((x + frac / 2, y), frac / 2, h, transform=fig.transFigure, facecolor='w', edgecolor='k', lw=.5))
    fig.text(x, y + h + 0.004, "0", ha='center', va='bottom'); fig.text(x + frac, y + h + 0.004, label, ha='center', va='bottom')

def stretch(a, p=(2, 98)):
    out = np.zeros_like(a)
    for k in range(3):
        v = a[k][a[k] > 0]; lo, hi = np.percentile(v, p); out[k] = np.clip((a[k] - lo) / (hi - lo), 0, 1)
    return np.moveaxis(out, 0, -1)

ASP = 1 / np.cos(np.radians(abs(LAT0)))
S2 = T7 + "02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_S2_20181019.tif"
rgb, ext1 = to_geo(S2, [3, 2, 1], 4 / 111320)
img = stretch(rgb)

# mismos encuadres que la versión en metros, pasados a geográficas
from pyproj import Transformer
T = Transformer.from_crs(5347, 4326, always_xy=True)
with rasterio.open(S2) as r:
    l, b, rr, t = transform_bounds(r.crs, "EPSG:5347", *r.bounds)
H10 = int((t - b) / 10)
cx, cy = 5438900, 6452500
ax_lo, ay_lo = T.transform(cx - 5200, t - H10 * 10 + 200)
ax_hi, ay_hi = T.transform(cx + 3800, t - 300)
with rasterio.open(ORTO) as r: ob = r.bounds
ob_g = transform_bounds("EPSG:5347", GEO, *ob)

mpl.rcParams.update({'font.size': 10, 'legend.fontsize': 10, 'xtick.labelsize': 9, 'ytick.labelsize': 9})
fig = plt.figure(figsize=(16 * CM, 13 * CM))
ax1 = fig.add_axes([0.08, 0.22, 0.40, 0.72]); ax2 = fig.add_axes([0.56, 0.22, 0.34, 0.72])
ax1.imshow(img, extent=ext1, aspect=ASP)
ax1.set_xlim(ax_lo, ax_hi); ax1.set_ylim(ay_lo, ay_hi)
# recuadro de la ortofoto (polígono exacto)
xs = [ob.left, ob.right, ob.right, ob.left, ob.left]; ys = [ob.bottom, ob.bottom, ob.top, ob.top, ob.bottom]
gx, gy = T.transform(xs, ys); ax1.plot(gx, gy, color='yellow', lw=1)
PE = [pe.withStroke(linewidth=2, foreground="k")]
tx, ty = T.transform(cx + 1250, cy + 1400); ax1.text(tx, ty, "Diamante", color='w', fontsize=10, fontweight='bold', path_effects=PE)
lat_rp = -(32 + 4.20 / 60); lon_rp = -(60 + 39.97 / 60)
ax1.text(lon_rp, lat_rp, "Río Paraná", color='w', fontsize=10, rotation=78, style='italic', ha='center', va='center', path_effects=PE)
geo_axes(ax1, 1)

# panel b: ortofoto en geográficas
o, ext2 = to_geo(ORTO, [1, 2, 3], 1.0 / 111320, bounds=ob_g, decim=6)
ax2.imshow(np.clip(np.moveaxis(o, 0, -1) / 255, 0, 1), extent=ext2, aspect=ASP)
with rasterio.open(VANT) as r: vb = r.bounds
xs = [vb.left - 1.5, vb.right - 1.5, vb.right - 1.5, vb.left - 1.5, vb.left - 1.5]
ys = [vb.bottom + 3.5, vb.bottom + 3.5, vb.top + 3.5, vb.top + 3.5, vb.bottom + 3.5]
gx, gy = T.transform(xs, ys); ax2.plot(gx, gy, color='cyan', lw=1, ls='--')
gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(4326).plot(ax=ax2, color='yellow', lw=1.2, aspect=None)
grieta().to_crs(4326).plot(ax=ax2, color='red', lw=2, aspect=None)
ax2.set_aspect(ASP)
# recorte interior para no ver los bordes inclinados de la reproyección
pad = 8 / 111320
ax2.set_xlim(ext2[0] + pad, ext2[1] - pad); ax2.set_ylim(ext2[2] + pad, ext2[3] - pad)
geo_axes(ax2, 0.5, ylabel=False)
tx, ty = T.transform(5438560, 6452540)
ax2.text(tx, ty, "Cristo\nPescador", color='w', fontsize=10, ha='right', va='top', path_effects=PE)

from matplotlib.lines import Line2D
h = [plt.Rectangle((0, 0), 1, 1, fill=False, ec='yellow', lw=1), Line2D([], [], color='yellow', lw=1.2),
     plt.Rectangle((0, 0), 1, 1, fill=False, ec='cyan', lw=1, ls='--'), Line2D([], [], color='red', lw=2)]
fig.legend(h, ["Ortofoto IGN 2013 (b)", "Frente de barranca de 2013", "Huella del VANT (13/10/2018)", "Grieta relevada en 2018"],
           loc='lower center', ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0))
fig.canvas.draw()
for l_, ax_ in (("a", ax1), ("b", ax2)):
    p_ = ax_.get_position(); fig.text(p_.x0 - 0.06, p_.y1 + 0.01, l_, fontsize=13, fontweight='bold', va='bottom')
north_arrow(fig, 0.955, 0.84)
scale_bar_geo(fig, ax1, 2000, 0.30, 0.105, "2 km"); scale_bar_geo(fig, ax2, 500, 0.80, 0.105, "500 m")
save(fig, "Figura_1")
