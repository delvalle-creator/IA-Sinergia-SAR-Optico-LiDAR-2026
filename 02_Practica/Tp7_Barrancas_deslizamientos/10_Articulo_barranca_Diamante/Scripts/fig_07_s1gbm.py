# -*- coding: utf-8 -*-
from rutas import CAPAS
import matplotlib as mpl
import matplotlib.patches
# -*- coding: utf-8 -*-
"""Figura 7: retrodispersión media Sentinel-1 2016–2017 (S1GBM) previa al evento, en RGB VV-VH-VV/VH y coordenadas geográficas."""
from geo_utils import *
from rasterio.windows import from_bounds
from rasterio.features import geometry_mask
from matplotlib.lines import Line2D
import matplotlib.patheffects
import pandas as pd

FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
F = {p: "E:/CURSO_SAR_CEREGEO_2023/PRACTICAL EXERCISES/X C S L SAR BANDS/02 C-BAND/SENTINEL-1 MOSAIC/2016-2017 ENTRE RIOS/" + f"S1_{p}/E072N035T1/M20160202_20171228_TMENSIG38_S1-IWGRDH1{p}-_---_B0104_SA010M_E072N035T1.tif" for p in ("VV", "VH")}
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
cor = gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg").to_crs(5347)
x0, x1, y0, y1 = 5438050, 5439450, 6451950, 6453450

# --- estadística por zona en la grilla POSGAR 2007 de 10 m (igual que antes)
tr = Affine(10, 0, x0, 0, -10, y1); sh = (int((y1 - y0) / 10), int((x1 - x0) / 10))
D = {}; G = {}
gx0, gy0 = T.transform(x0, y0); gx1, gy1 = T.transform(x1, y1)
rd = 1 / 111320; Wg = int((gx1 - gx0) / (rd * ASP)); Hg = int((gy1 - gy0) / rd)
trg = Affine((gx1 - gx0) / Wg, 0, gx0, 0, -(gy1 - gy0) / Hg, gy1)
for p, f in F.items():
    with rasterio.open(f) as r:
        b = transform_bounds(5347, r.crs, x0 - 300, y0 - 300, x1 + 300, y1 + 300); w = from_bounds(*b, r.transform)
        a = r.read(1, window=w).astype('f4'); a[a == r.nodata] = np.nan; a /= 10.0
        o = np.full(sh, np.nan, 'f4'); reproject(a, o, src_transform=r.window_transform(w), src_crs=r.crs, dst_transform=tr, dst_crs="EPSG:5347", resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan); D[p] = o
        og = np.full((Hg, Wg), np.nan, 'f4'); reproject(a, og, src_transform=r.window_transform(w), src_crs=r.crs, dst_transform=trg, dst_crs=GEO, resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan); G[p] = og
mk = lambda g: ~geometry_mask(g.geometry, sh, tr, all_touched=AT)
AT = False
cic = mk(cd[cd.tipo == 'cicatriz'])
Z = {"Cicatriz de 2018": cic, "Anillo de 30 m": mk(cd[cd.tipo == 'cicatriz'].buffer(30)) & ~cic,
     "Escarpa de control": mk(ctl) & ~mk(cd) & ~mk(cor), "Nivel aterrazado": mk(est)}

# --- RGB VV - VH - VV/VH (dB)
def st(a, lo, hi): return np.clip((a - lo) / (hi - lo), 0, 1)
RGB = np.dstack([st(G["VV"], -18, -2), st(G["VH"], -26, -10), st(G["VV"] - G["VH"], 2, 12)])
RGB[~np.isfinite(G["VV"])] = 1
extg = [gx0, gx1, gy0, gy1]

fig = plt.figure(figsize=(16 * CM, 18 * CM))
a = fig.add_axes([0.08, 0.50, 0.40, 0.45]); b = fig.add_axes([0.56, 0.50, 0.40, 0.45]); c = fig.add_axes([0.30, 0.06, 0.66, 0.25])
scg = cd[cd.tipo == 'cicatriz'].to_crs(4326); ctg = ctl.to_crs(4326)
for ax in (a, b):
    ax.imshow(RGB, extent=extg, aspect=ASP, interpolation='nearest')
    if ax is a: scg.boundary.plot(ax=ax, color='w', lw=2.4, aspect=None)
    scg.boundary.plot(ax=ax, color='#ff7f00', lw=1.4 if ax is a else 1.2, aspect=None, path_effects=[mpl.patheffects.withStroke(linewidth=2.8 if ax is a else 2.4, foreground='k')])
    ctg.plot(ax=ax, facecolor='#ffd400', edgecolor='k', lw=0.35, aspect=None)
    ax.set_aspect(ASP)
a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
geo_axes(a, 0.25, dec=1, margen=0.06, margen_y=0.1, fs=FC)
# detalle alrededor de la cicatriz
cx, cy = 5438700, 6452650; S = 450
bx0, by0 = T.transform(cx - S / 2, cy - S / 2); bx1, by1 = T.transform(cx + S / 2, cy + S / 2)
a.plot([bx0, bx1, bx1, bx0, bx0], [by0, by0, by1, by1, by0], color='w', lw=1.6)
b.set_xlim(bx0, bx1); b.set_ylim(by0, by1)
geo_axes(b, 0.05, dec=1, margen=0.08, margen_y=0.15, fs=FC)
for ax, l in ((a, 'a'), (b, 'b'), (c, 'c')): ax.set_title(l, loc='left', fontsize=13, fontweight='bold', pad=4)

# --- c) distribución por zona
vals = {p: [D[p][m] for m in Z.values()] for p in ("VV", "VH")}
pos = np.arange(len(Z)) * 2.6
for j, (p, col) in enumerate((("VV", '0.35'), ("VH", '0.75'))):
    bp = c.boxplot([v[np.isfinite(v)] for v in vals[p]], positions=pos + j * 0.9, widths=0.75, showfliers=False, patch_artist=True, vert=False, medianprops=dict(color='k', lw=1))
    for x_ in bp['boxes']: x_.set_facecolor(col)
c.set_yticks(pos + 0.45); c.set_yticklabels(list(Z.keys())); c.invert_yaxis()
c.set_xlabel("σ⁰ medio 2016–2017 (dB)")
c.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace("-", "−")))
for s_ in ('top', 'right'): c.spines[s_].set_visible(False)
c.legend([plt.Rectangle((0, 0), 1, 1, fc='0.35'), plt.Rectangle((0, 0), 1, 1, fc='0.75')], ["VV", "VH"], loc='upper right', frameon=False)

fig.legend([Line2D([], [], color='#ff7f00', lw=1.4, path_effects=[mpl.patheffects.withStroke(linewidth=2.8, foreground='k')]), mpl.patches.Patch(facecolor='#ffd400', edgecolor='k', lw=0.35), plt.Rectangle((0, 0), 1, 1, fill=False, ec='0.6', lw=1.6)],
           ["Cicatriz de 2018", "Escarpa de control", "Recuadro b"], loc='center left', ncol=3, frameon=False, bbox_to_anchor=(0.05, 0.375))
fig.text(0.06, 0.345, "RGB: VV (−18 a −2 dB), VH (−26 a −10 dB), VV/VH (2 a 12 dB)", fontsize=FC)
north_arrow(fig, 0.975, 0.905)
scale_bar_geo(fig, a, 300, 0.33, 0.425, "300 m"); scale_bar_geo(fig, b, 100, 0.82, 0.425, "100 m")
fig.savefig("figs/Figura_7.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
_t = pd.DataFrame([dict(zona=k, n=int(m.sum()), VV=float(np.nanmedian(D["VV"][m])), VH=float(np.nanmedian(D["VH"][m]))) for k, m in Z.items()]).round(1)
print(_t); _t.to_csv("s1gbm_por_zona_5347.csv", index=False)   # medianas en dB, grilla geográfica de la figura

import scipy.stats as st_
for k,m in Z.items(): print(k, int(m.sum()), {p:[round(float(x),1) for x in np.nanpercentile(D[p][m],[25,50,75])] for p in D})
