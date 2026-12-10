# -*- coding: utf-8 -*-
from rutas import RAIZ, CAPAS
import matplotlib as mpl
import matplotlib.patches
# -*- coding: utf-8 -*-
"""Figura 17: polarimetría SAOCOM-1B del 22/09/2026 en coordenadas geográficas (Pauli, entropía, plano H–α)."""
from geo_utils import *
import json
from pyproj import Transformer
from scipy.ndimage import uniform_filter, map_coordinates
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from affine import Affine
from matplotlib.lines import Line2D
B = RAIZ
SD = B + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_SAOCOM_20260922/"
E = B + "02_Practica/00_COMUN/08_Originales_crudos/EMBEDDINGS/E1_DIAMANTE_BARRANCA/"
S = {p: np.load(SD + f"slc_{p}_crop.npy") for p in ['hh', 'hv', 'vh', 'vv']}
c = json.load(open(SD + "crop.json")); g = np.load(SD + "gcp.npy")
col, row, lon, lat = g[:, 0], g[:, 1], g[:, 3], g[:, 4]
sel = (np.abs(lon + 60.64) < 0.25) & (np.abs(lat + 32.065) < 0.25)
X, Y = Transformer.from_crs(4326, 5347, always_xy=True).transform(lon[sel], lat[sel]); x0, y0 = X.mean(), Y.mean()
def des(x, y):
    u, v = (x - x0) / 1e4, (y - y0) / 1e4
    return np.c_[np.ones_like(u), u, v, u * u, v * v, u * v, u ** 3, v ** 3, u * u * v, u * v * v]
cc = np.linalg.lstsq(des(X, Y), col[sel], rcond=None)[0]; rc = np.linalg.lstsq(des(X, Y), row[sel], rcond=None)[0]
xc, yc = 5438700, 6452700
gr = np.array([(des(np.array([xc + 1.]), np.array([yc])) @ cc - des(np.array([xc]), np.array([yc])) @ cc)[0],
               (des(np.array([xc]), np.array([yc + 1.])) @ cc - des(np.array([xc]), np.array([yc])) @ cc)[0]])
ur = gr / np.linalg.norm(gr)
inc = lambda cl: 0.3254218 + (cl - c['c0']) * (0.3362307 - 0.3254218) / 900.0
dem_f = T7 + "02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"
with rasterio.open(dem_f) as r:
    H = r.read(1).astype('f8'); H[H < -100] = np.nan; Tdem = r.transform; dcrs = r.crs
gx = np.arange(5437900, 5440400, 10.0); gy = np.arange(6454300, 6450700, -10.0); GX, GY = np.meshgrid(gx, gy)
DX, DY = Transformer.from_crs(5347, dcrs, always_xy=True).transform(GX, GY)
# El MDE del IGN no cubre el río: allí se usa la cota del agua (9 m, cerca del mínimo del MDE en la costa).
# Antes se usaba la mediana (40,5 m), que corría el río unos 90 m hacia el este, sobre la isla.
Hg = map_coordinates(np.nan_to_num(H, nan=9.0), [(DY - Tdem.f) / Tdem.e, (DX - Tdem.c) / Tdem.a], order=1, mode='nearest')
he = Hg + 15.0
thg = inc((des(GX.ravel(), GY.ravel()) @ cc)).reshape(GX.shape)
sx = -he * ur[0] / np.tan(thg); sy = -he * ur[1] / np.tan(thg)
CI = (des((GX + sx).ravel(), (GY + sy).ravel()) @ cc).reshape(GX.shape) - c['c0']
RI = (des((GX + sx).ravel(), (GY + sy).ravel()) @ rc).reshape(GX.shape) - c['r0']
hh, hv, vh, vv = S['hh'], S['hv'], S['vh'], S['vv']; xv = (hv + vh) / 2
k = np.stack([(hh + vv), (hh - vv), 2 * xv]) / np.sqrt(2)
ml = lambda a: uniform_filter(a.real, (2, 7)) + 1j * uniform_filter(a.imag, (2, 7))
T = np.empty((3, 3) + hh.shape, complex)
for i in range(3):
    for j in range(3): T[i, j] = ml(k[i] * np.conj(k[j]))
w, v = np.linalg.eigh(np.moveaxis(T, (0, 1), (-2, -1))); w = np.clip(w.real, 1e-12, None); p = w / w.sum(-1, keepdims=True)
Hent = -(p * np.log(p) / np.log(3)).sum(-1)
alpha_m = (p * np.degrees(np.arccos(np.clip(np.abs(v[..., 0, :]), 0, 1)))).sum(-1)
geo = lambda a: map_coordinates(a, [RI, CI], order=1, mode='constant', cval=np.nan)
G = {'H': geo(Hent), 'alpha': geo(alpha_m)}
span_db = geo(10 * np.log10(np.maximum((T[0, 0] + T[1, 1] + T[2, 2]).real, 1e-6)))
def otsu(v):
    v = v[np.isfinite(v)]; h, e = np.histogram(v, 256); c_ = (e[:-1] + e[1:]) / 2; w0 = np.cumsum(h); w1 = w0[-1] - w0
    m0 = np.cumsum(h * c_) / np.maximum(w0, 1); m1 = (np.sum(h * c_) - np.cumsum(h * c_)) / np.maximum(w1, 1)
    return c_[np.argmax(w0 * w1 * (m0 - m1) ** 2)]
t1 = otsu(span_db); thr = otsu(np.where(span_db < t1, span_db, np.nan)); agua = span_db < thr
print('percentiles span', np.nanpercentile(span_db, [5, 25, 50, 75, 95]).round(1), 't1', round(float(t1), 1))
print("umbral de agua (dB relativos):", round(float(thr), 1), "fraccion de agua:", round(float(np.nanmean(agua)), 3))
# Agua: máscara óptica de Sentinel-2 L2A del 17/09/2026, cinco días antes de la escena SAOCOM (MNDWI > 0, sólo
# píxeles válidos según SCL; de s2_agua_por_escena.py, grilla EPSG:32720 de 10 m con origen 716010, 6455610).
# El radar solo no separa el agua rizada por el viento de las islas vegetadas.
from scipy import ndimage as ndi
_q = np.load(B + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/_agua/agua_2026.npz")
_sh = (1358, 1304); _n = _sh[0] * _sh[1]; _i = list(_q["fechas"]).index("20260917")
_ag = np.unpackbits(_q["agua"], axis=1)[_i, :_n].reshape(_sh); _va = np.unpackbits(_q["validos"], axis=1)[_i, :_n].reshape(_sh)
_s2 = np.where(_va == 1, _ag, 0).astype('f4'); _o = np.zeros(GX.shape, 'f4')
reproject(_s2, _o, src_transform=Affine(10, 0, 716010, 0, -10, 6455610), src_crs="EPSG:32720",
          dst_transform=Affine(10, 0, gx[0] - 5, 0, -10, gy[0] + 5), dst_crs="EPSG:5347", resampling=Resampling.nearest)
_lab, _nn = ndi.label(_o > 0.5); _sz = ndi.sum(_o > 0.5, _lab, range(1, _nn + 1))
agua = np.isin(_lab, 1 + np.flatnonzero(_sz >= 5))           # sin manchas sueltas de menos de 5 píxeles
print("fraccion de cauces:", round(float(agua.mean()), 3))
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
At = Affine(10, 0, gx[0] - 5, 0, -10, gy[0] + 5)
mk = lambda gdf: ~geometry_mask(gdf.geometry, GX.shape, At)
Z = {"Cicatriz 2018": mk(cd[cd.tipo == 'cicatriz']), "Escarpa de control": mk(ctl) & ~mk(cd), "Nivel aterrazado estable": mk(est)}
ext = [gx[0] - 5, gx[-1] + 5, gy[-1] - 5, gy[0] + 5]
rgb = np.stack([geo(10 * np.log10(np.maximum(q.real, 1e-6))) for q in (T[1, 1], T[2, 2], T[0, 0])], -1)
for i in range(3):
    lo, hi = np.nanpercentile(rgb[..., i], [2, 98]); rgb[..., i] = np.clip((rgb[..., i] - lo) / (hi - lo), 0, 1)
rgb = np.nan_to_num(rgb, nan=1.0)
import matplotlib.patheffects as pe, matplotlib.patches as mpa
from matplotlib.lines import Line2D
fmt1 = FuncFormatter(lambda v_, p_: f"{v_:.1f}".replace('.', ','))
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
TG = Transformer.from_crs(5347, 4326, always_xy=True)
# ---- pasar las grillas de 10 m (EPSG:5347) a geográficas
gx0, gy0, gx1, gy1 = transform_bounds(5347, GEO, ext[0], ext[2], ext[1], ext[3])
rdg = 2.5 / 111320; Wg = int((gx1 - gx0) / (rdg * ASP)); Hg_ = int((gy1 - gy0) / rdg)
trg = Affine((gx1 - gx0) / Wg, 0, gx0, 0, -(gy1 - gy0) / Hg_, gy1)
def g4(a, rs=Resampling.bilinear):
    o = np.full((Hg_, Wg), np.nan, 'f4')
    reproject(a.astype('f4'), o, src_transform=At, src_crs="EPSG:5347", dst_transform=trg, dst_crs=GEO, resampling=rs, src_nodata=np.nan, dst_nodata=np.nan)
    return o
rgbg = np.dstack([g4(rgb[..., i]) for i in range(3)]); rgbg = np.nan_to_num(np.clip(rgbg, 0, 1), nan=1.0)
Hgeo = g4(np.where(agua, np.nan, G['H'])); Ageo = g4(agua.astype('f4'), Resampling.nearest)
gext = [gx0, gx1, gy0, gy1]
# ---- estilos coherentes con las Figuras 7 y 10
SC, SCTL, SEST = '#ff7f00', '#ffd400', '#e7298a'
HK = [pe.withStroke(linewidth=2.8, foreground='k')]
def outl(ax):
    est.to_crs(4326).boundary.plot(ax=ax, color=SEST, lw=1.1, aspect=None, path_effects=[pe.withStroke(linewidth=2.2, foreground='w')])
    ctl.to_crs(4326).plot(ax=ax, facecolor=SCTL, edgecolor='k', lw=0.35, aspect=None)
    cd[cd.tipo == 'cicatriz'].to_crs(4326).boundary.plot(ax=ax, color=SC, lw=1.6, aspect=None, path_effects=HK)
fig = plt.figure(figsize=(16 * CM, 17.5 * CM))
a = fig.add_axes([0.085, 0.40, 0.35, 0.56]); b = fig.add_axes([0.50, 0.40, 0.35, 0.56]); cx = fig.add_axes([0.10, 0.07, 0.40, 0.27])
a.imshow(rgbg, extent=gext, aspect=ASP)
b.imshow(np.where(Ageo > 0.5, 1.0, np.nan), extent=gext, cmap='Greys', vmin=0, vmax=4, aspect=ASP, interpolation='nearest')
im = b.imshow(Hgeo, extent=gext, cmap='viridis', vmin=0.2, vmax=1.0, aspect=ASP)
for ax in (a, b):
    outl(ax); ax.set_aspect(ASP); ax.set_xlim(gx0, gx1); ax.set_ylim(gy0, gy1)
    geo_axes(ax, 0.25, dec=1, step_x=0.5, margen=0.10, margen_y=0.08, fs=FC, ylabels=(ax is a))
fig.canvas.draw()
pa, pb = a.get_position(), b.get_position()
cb = fig.colorbar(im, cax=fig.add_axes([pb.x1 + 0.015, pb.y0 + 0.10, 0.016, pb.height - 0.20])); cb.set_label("Entropía H")
cb.ax.yaxis.set_major_formatter(fmt1)
# ---- plano H–α con las zonas de Cloude y Pottier (1997)
for zn, m in Z.items():
    idx = np.flatnonzero((m & np.isfinite(G['H'])).ravel())
    if idx.size > 400: idx = np.random.default_rng(1).choice(idx, 400, replace=False)
    big = zn == "Cicatriz 2018"
    col = {"Cicatriz 2018": SC, "Escarpa de control": '#c9a800', "Nivel aterrazado estable": SEST}[zn]
    cx.scatter(G['H'].ravel()[idx], G['alpha'].ravel()[idx], s=18 if big else 6, color=col, alpha=0.95 if big else 0.5,
               lw=0.4 if big else 0, edgecolor='k' if big else 'none', zorder=3 if big else 2)
kz = dict(color='0.45', lw=0.6, ls=':')
cx.axvline(0.5, **kz); cx.axvline(0.9, **kz)
for y_ in (42.5, 47.5): cx.plot([0, 0.5], [y_, y_], **kz)
for y_ in (40, 50): cx.plot([0.5, 0.9], [y_, y_], **kz)
for y_ in (40, 55): cx.plot([0.9, 1.0], [y_, y_], **kz)
for x_, y_, t_ in ((0.25, 70, "Z7"), (0.12, 45, "Z8"), (0.25, 20, "Z9"), (0.7, 70, "Z4"), (0.7, 53, "Z5"), (0.7, 20, "Z6"), (0.95, 70, "Z1"), (0.95, 47.5, "Z2"), (0.95, 20, "Z3")):
    cx.text(x_, y_, t_, ha='center', va='center', fontsize=FC, color='0.3', zorder=5, path_effects=[pe.withStroke(linewidth=2.5, foreground='w')])
cx.set_xlim(0, 1); cx.set_ylim(0, 90); cx.set_xlabel("Entropía H"); cx.set_ylabel("Ángulo α medio (°)"); cx.xaxis.set_major_formatter(fmt1)
cx.yaxis.set_major_locator(mpl.ticker.MultipleLocator(15))
for s_ in ['top', 'right']: cx.spines[s_].set_visible(False)
for l_, ax, dx in (("a", a, 0.075), ("b", b, 0.02), ("c", cx, 0.085)):
    p_ = ax.get_position(); fig.text(p_.x0 - dx, p_.y1 + 0.008, l_, fontsize=13, fontweight='bold', va='bottom')
H_ = [Line2D([], [], color=SC, lw=1.6, path_effects=HK), mpl.patches.Patch(facecolor='#ffd400', edgecolor='k', lw=0.35),
      Line2D([], [], color=SEST, lw=1.1, path_effects=[pe.withStroke(linewidth=2.2, foreground='0.7')]),
      mpa.Patch(facecolor=plt.cm.Greys(0.25), edgecolor='0.5', lw=0.5)]
fig.legend(H_, ["Cicatriz de 2018", "Escarpa de control", "Nivel aterrazado estable", "Agua según Sentinel-2,\n17/09/2026 (en b)"],
           loc='upper left', frameon=False, bbox_to_anchor=(0.565, 0.33), labelspacing=0.6)
north_arrow(fig, 0.965, 0.925)
scale_bar_geo(fig, b, 500, 0.60, 0.075, "500 m")
fig.savefig("figs/Figura_17.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f13_v7.png", dpi=110)
