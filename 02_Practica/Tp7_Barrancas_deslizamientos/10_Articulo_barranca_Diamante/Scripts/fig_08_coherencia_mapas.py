# -*- coding: utf-8 -*-
from rutas import RAIZ, CAPAS
import matplotlib as mpl
import matplotlib.patches
# -*- coding: utf-8 -*-
"""Figura 8: coherencia interferométrica sobre la barranca en bandas X, C y L (coordenadas geográficas)."""
from geo_utils import *
import glob
from scipy import ndimage
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe

FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
X = T7 + "02_Subsets_SNAP_QGIS/COSMO_InSAR_HI_2018/subset_CSKS_SCS_HI_HH_RD_15-191018_Stack_ifg_dinsar_flt_TC.data/coh_15Oct2018_19Oct2018_HH.img"
C1 = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*D357/*_corr.tif")[0]; C2 = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*AF13/*_corr.tif")[0]
L = "alos2_coh_HH_10m.tif"   # ALOS-2 PALSAR-2 ScanSAR, 04/09 y 16/10/2018
bb = (5438350, 6452150, 5439150, 6453050)
gx0, gy0 = T.transform(bb[0], bb[1]); gx1, gy1 = T.transform(bb[2], bb[3])
rd = 0.5 / 111320; W = int((gx1 - gx0) / (rd * ASP)); H = int((gy1 - gy0) / rd)
trg = Affine((gx1 - gx0) / W, 0, gx0, 0, -(gy1 - gy0) / H, gy1)

def rp(f, rellenar=False):
    with rasterio.open(f) as r:
        a = r.read(1).astype('f4'); t = r.transform; crs = r.crs
        if r.nodata is not None: a[a == r.nodata] = np.nan
    if rellenar:      # ALOS-2: los huecos se completan con el vecino más cercano (igual que antes)
        m = ~np.isfinite(a); idx = ndimage.distance_transform_edt(m, return_distances=False, return_indices=True); a = a[tuple(idx)]
    o = np.full((H, W), np.nan, 'f4')
    reproject(a, o, src_transform=t, src_crs=crs, dst_transform=trg, dst_crs=GEO, resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    o[o <= 0] = np.nan; return o

ims = [("a", "X, COSMO-SkyMed HH", "15–19/10/2018 (4 días)", rp(X)),
       ("b", "C, Sentinel-1 VV", "18–30/09/2018 (12 días)", rp(C1)),
       ("c", "C, Sentinel-1 VV", "12–24/10/2018 (12 días)", rp(C2)),
       ("d", "L, ALOS-2 HH", "04/09–16/10/2018 (42 días)", rp(L, True))]
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(4326)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(4326)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(4326)
gr = grieta().to_crs(4326)
SOMBRA = [pe.withStroke(linewidth=2.4, foreground='0.25')]

fig = plt.figure(figsize=(16 * CM, 20 * CM))
pos = [[0.08, 0.585, 0.36, 0.34], [0.51, 0.585, 0.36, 0.34], [0.08, 0.135, 0.36, 0.34], [0.51, 0.135, 0.36, 0.34]]
axs = [fig.add_axes(p) for p in pos]
for ax, (l, t1, t2, a) in zip(axs, ims):
    im = ax.imshow(a, cmap='gray', vmin=0, vmax=1, extent=[gx0, gx1, gy0, gy1], aspect=ASP, interpolation='nearest')
    ctl.plot(ax=ax, facecolor='#ffd400', edgecolor='k', lw=0.35, aspect=None)
    est.boundary.plot(ax=ax, color='magenta', lw=0.9, aspect=None)
    cd[cd.tipo == 'cicatriz'].boundary.plot(ax=ax, color='#ff7f00', lw=1.4, aspect=None, path_effects=[pe.withStroke(linewidth=2.8, foreground='k')])
    cd[cd.tipo == 'deposito'].boundary.plot(ax=ax, color='deepskyblue', lw=1.4, aspect=None)
    gr.plot(ax=ax, color='red', lw=1.4, aspect=None)
    ax.set_aspect(ASP); ax.set_xlim(gx0, gx1); ax.set_ylim(gy0, gy1)
    geo_axes(ax, 0.1, dec=1, margen=0.08, margen_y=0.12, fs=FC)
    ax.set_title(l, loc='left', fontsize=13, fontweight='bold', pad=4)
    ax.set_title(f"{t1}\n{t2}", loc='center', fontsize=FS, pad=4)
cax = fig.add_axes([0.885, 0.33, 0.015, 0.40]); cb = fig.colorbar(im, cax=cax); cb.set_label("Coherencia")
cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace(".", ",")))
fig.legend([Line2D([], [], color='#ff7f00', lw=1.4, path_effects=[pe.withStroke(linewidth=2.8, foreground='k')]), Line2D([], [], color='deepskyblue', lw=1.4), Line2D([], [], color='red', lw=1.4),
            mpl.patches.Patch(facecolor='#ffd400', edgecolor='k', lw=0.35), Line2D([], [], color='magenta', lw=0.9)],
           ["Cicatriz", "Depósito al pie", "Grieta relevada en 2018", "Escarpa de control", "Nivel aterrazado estable"],
           loc='lower left', ncol=3, frameon=False, bbox_to_anchor=(0.03, 0.0), columnspacing=1.0, handlelength=1.6)
north_arrow(fig, 0.965, 0.92)
scale_bar_geo(fig, axs[3], 200, 0.70, 0.075, "200 m")
fig.savefig("figs/Figura_8.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
