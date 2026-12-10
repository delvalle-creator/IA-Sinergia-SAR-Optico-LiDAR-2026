# -*- coding: utf-8 -*-
"""Figura 11: fase envuelta X, componentes conexas de SNAPHU y desplazamiento LOS en C (coordenadas geográficas)."""
from rutas import RAIZ, CAPAS
from geo_utils import *
import glob
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.lines import Line2D
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
PH = T7 + "02_Subsets_SNAP_QGIS/COSMO_InSAR_HI_2018/subset_CSKS_SCS_HI_HH_RD_15-191018_Stack_ifg_dinsar_flt_TC.data/Phase_ifg_15Oct2018_19Oct2018_HH.img"
CC = RAIZ + "02_Practica/00_COMUN/09_Herramientas/desarrollo_docente/Tp7/E1_X_componentes_snaphu_15-19Oct2018.tif"
LOS = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*AF13/*_los_disp.tif")[0]; COR = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*AF13/*_corr.tif")[0]
bb = (5438350, 6452150, 5439150, 6453050)
gx0, gy0 = T.transform(bb[0], bb[1]); gx1, gy1 = T.transform(bb[2], bb[3])
rd = 0.5 / 111320; W = int((gx1 - gx0) / (rd * ASP)); H = int((gy1 - gy0) / rd)
trg = Affine((gx1 - gx0) / W, 0, gx0, 0, -(gy1 - gy0) / H, gy1)
def rp(f, zero_nan=True):
    o = np.full((H, W), np.nan, np.float32)
    with rasterio.open(f) as r:
        reproject(rasterio.band(r, 1), o, dst_transform=trg, dst_crs=GEO, resampling=Resampling.nearest, dst_nodata=np.nan)
    if zero_nan: o[o == 0] = np.nan
    return o
ph = rp(PH); cc = rp(CC, zero_nan=False); los = rp(LOS); cor = rp(COR)
cc = np.where(cc > 1, np.nan, cc)
los = np.where(cor >= 0.3, los, np.nan) * 1000; los = los - np.nanmedian(los)
datos_los = np.isfinite(rp(LOS))          # cobertura del par (para distinguir "sin dato" de "coherencia baja")
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(4326); gr = grieta().to_crs(4326)
ext = [gx0, gx1, gy0, gy1]

fig = plt.figure(figsize=(16 * CM, 19.5 * CM))
a = fig.add_axes([0.09, 0.60, 0.36, 0.33]); b = fig.add_axes([0.54, 0.60, 0.36, 0.33]); c = fig.add_axes([0.09, 0.07, 0.36, 0.33])
i0 = a.imshow(ph, cmap='twilight', vmin=-np.pi, vmax=np.pi, extent=ext, aspect=ASP, interpolation='nearest')
cmb = ListedColormap(['0.72', 'tab:blue']); nmb = BoundaryNorm([-0.5, 0.5, 1.5], 2)
b.imshow(cc, cmap=cmb, norm=nmb, extent=ext, aspect=ASP, interpolation='nearest')
c.imshow(np.where(datos_los & ~np.isfinite(los), 1.0, np.nan), cmap=ListedColormap(['0.80']), extent=ext, aspect=ASP, interpolation='nearest')
i2 = c.imshow(los, cmap='RdBu', vmin=-15, vmax=15, extent=ext, aspect=ASP, interpolation='nearest')
tit = [("a", "X: fase envuelta", "COSMO-SkyMed HH, 15–19/10/2018"), ("b", "X: componentes conexas de SNAPHU", "15–19/10/2018"), ("c", "C: desplazamiento LOS", "Sentinel-1 VV, 12–24/10/2018")]
for ax, (l, t1, t2) in zip((a, b, c), tit):
    cd[cd.tipo == 'cicatriz'].boundary.plot(ax=ax, color='k', lw=1.3, aspect=None)
    cd[cd.tipo == 'deposito'].boundary.plot(ax=ax, color='k', lw=1.3, ls='--', aspect=None)
    gr.plot(ax=ax, color='red', lw=1.4, aspect=None)
    ax.set_aspect(ASP); ax.set_xlim(gx0, gx1); ax.set_ylim(gy0, gy1)
    geo_axes(ax, 0.1, dec=1, margen=0.08, margen_y=0.12, fs=FC)
    pos_ = ax.get_position(); fig.text(pos_.x0 - 0.075, pos_.y1 + 0.005, l, fontsize=13, fontweight='bold', va='bottom'); ax.set_title(f"{t1}\n{t2}", loc='center', fontsize=FS, pad=4)
# barra de a (horizontal, debajo)
ca = fig.add_axes([0.09, 0.53, 0.36, 0.012]); cb = fig.colorbar(i0, cax=ca, orientation='horizontal', ticks=[-np.pi, 0, np.pi])
cb.set_ticklabels(["−π", "0", "π"]); cb.set_label("Fase (rad)")
# leyenda de b (dos categorías)
b.legend([plt.Rectangle((0, 0), 1, 1, fc='0.72'), plt.Rectangle((0, 0), 1, 1, fc='tab:blue')], ["Componente 0 (sin confianza)", "Componente 1"],
         loc='upper left', bbox_to_anchor=(0, -0.07), frameon=False, ncol=1)
# barra de c (vertical, a la derecha)
cc_ax = fig.add_axes([0.48, 0.10, 0.015, 0.27]); cb2 = fig.colorbar(i2, cax=cc_ax)
cb2.set_label("LOS respecto de la mediana (mm)"); cb2.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace("-", "−")))
fig.legend([Line2D([], [], color='k', lw=1.3), Line2D([], [], color='k', lw=1.3, ls='--'), Line2D([], [], color='red', lw=1.4), plt.Rectangle((0, 0), 1, 1, fc='0.80')],
           ["Cicatriz", "Depósito al pie", "Grieta relevada en 2018", "Coherencia < 0,3 (c)"], loc='upper left', bbox_to_anchor=(0.61, 0.40), frameon=False)
fig.text(0.61, 0.20, "c: positivo, hacia el satélite;\nnegativo, alejándose del satélite", fontsize=FC, va='top')
north_arrow(fig, 0.965, 0.92)
scale_bar_geo(fig, b, 200, 0.62, 0.075, "200 m")
fig.savefig("figs/Figura_11.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
