# -*- coding: utf-8 -*-
"""Figura 12: COSMO-SkyMed Enhanced Spotlight HH del 20/10/2018 sobre la cicatriz (coordenadas geográficas)."""
from rutas import CAPAS
from geo_utils import *
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
S = "E:/CURSO_SAR_CEREGEO_2023/PRACTICAL EXERCISES/InSAR/02 IMAGES/CSKS SCS/DIAMANTE/SpotLight/Processing/subset_CSKS1_SCS_S2_HH_RD_201018_Cal_ML_TC.data/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
gr = gpd.read_file(CAPAS + "grieta_2018.gpkg").to_crs(4326)
x0, y0, x1, y1 = cd.total_bounds; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h = 230
gx0, gy0 = T.transform(cx - h, cy - h); gx1, gy1 = T.transform(cx + h, cy + h)
rd = 0.3 / 111320; W = int((gx1 - gx0) / (rd * ASP)); H = int((gy1 - gy0) / rd)
trg = Affine((gx1 - gx0) / W, 0, gx0, 0, -(gy1 - gy0) / H, gy1)
def rp(path, band=1):
    o = np.full((H, W), np.nan, 'f4')
    with rasterio.open(path) as r:
        reproject(rasterio.band(r, band), o, dst_transform=trg, dst_crs=GEO, resampling=Resampling.bilinear, dst_nodata=np.nan)
    return o
sp = rp(S + "Sigma0_HH_dB.img"); sp[sp == 0] = np.nan
inc = rp(S + "projectedLocalIncidenceAngle.img"); inc[inc == 0] = np.nan
orto = np.dstack([rp(ORTO, b) for b in (1, 2, 3)])
ext = [gx0, gx1, gy0, gy1]; cic = cd[cd.tipo == 'cicatriz'].to_crs(4326)
SOM = [pe.withStroke(linewidth=2.8, foreground='k')]

fig = plt.figure(figsize=(16 * CM, 15.5 * CM))
a = fig.add_axes([0.09, 0.555, 0.36, 0.37]); b = fig.add_axes([0.52, 0.555, 0.36, 0.37]); c = fig.add_axes([0.09, 0.07, 0.36, 0.37])
a.imshow(np.clip(orto / 255, 0, 1), extent=ext, aspect=ASP)
im1 = b.imshow(sp, extent=ext, cmap='gray', vmin=-22, vmax=0, aspect=ASP)
im2 = c.imshow(inc, extent=ext, cmap='viridis', vmin=0, vmax=90, aspect=ASP)
tit = [("a", "Ortofoto del IGN, 2013"), ("b", "σ⁰ HH, 20/10/2018 (1 m)"), ("c", "Ángulo de incidencia local")]
for ax, (l, t) in zip((a, b, c), tit):
    cic.boundary.plot(ax=ax, color='#ff7f00', lw=1.6, aspect=None, path_effects=SOM)
    gr.plot(ax=ax, color='#e41a1c', lw=1.6, aspect=None, path_effects=[pe.withStroke(linewidth=2.8, foreground='w')])
    ax.set_aspect(ASP); ax.set_xlim(gx0, gx1); ax.set_ylim(gy0, gy1)
    geo_axes(ax, 0.05, dec=1, margen=0.08, margen_y=0.15, fs=FC)
    p_ = ax.get_position(); fig.text(p_.x0 - 0.075, p_.y1 + 0.005, l, fontsize=13, fontweight='bold', va='bottom')
    ax.set_title(t, fontsize=FS, pad=4)
cb1 = fig.colorbar(im1, cax=fig.add_axes([0.895, 0.58, 0.015, 0.32])); cb1.set_label("σ⁰ HH (dB)")
cb1.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace("-", "−")))
cb2 = fig.colorbar(im2, cax=fig.add_axes([0.465, 0.095, 0.015, 0.32])); cb2.set_label("Incidencia local (°)")
fig.legend([Line2D([], [], color='#ff7f00', lw=1.6, path_effects=SOM), Line2D([], [], color='#e41a1c', lw=1.6, path_effects=[pe.withStroke(linewidth=2.8, foreground='0.6')])],
           ["Cicatriz de 2018 (VANT)", "Grieta relevada en 2018"], loc='upper left', bbox_to_anchor=(0.60, 0.42), frameon=False)
north_arrow(fig, 0.965, 0.90)
scale_bar_geo(fig, b, 100, 0.62, 0.24, "100 m")
fig.savefig("figs/Figura_12.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
