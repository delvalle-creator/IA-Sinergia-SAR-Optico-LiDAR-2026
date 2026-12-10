# -*- coding: utf-8 -*-
"""Figura 6: retroceso del frente y cambio de cota 2013–2018 en el Cristo Pescador (coordenadas geográficas)."""
from rutas import RAIZ, CAPAS, TABLAS
from geo_utils import *
import pandas as pd, shapely.geometry as sg
from matplotlib.lines import Line2D
import matplotlib.patheffects

FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
MENOS = lambda v, p: f"{v:g}".replace(".", ",").replace("-", "−")
tl = gpd.read_file(CAPAS + "transectas_20m.gpkg")
# reanálisis: frente 2018 sobre el terreno filtrado (apertura 10 m) a 5 m; resolución 0,1 m
B_ = pd.read_csv(TABLAS + "retroceso_reanalisis_w10_d3.csv").dropna(subset=['retf']); B_['ret'] = B_['retf']
tli = tl.set_index('id')
def xy(col): return [tli.loc[i].geometry.interpolate(v).coords[0] for i, v in zip(B_.id, B_[col])]
c13 = gpd.GeoSeries([sg.LineString(xy('s2013u'))], crs=5347).to_crs(4326).iloc[0]
c18 = gpd.GeoSeries([sg.LineString(xy('s2018f'))], crs=5347).to_crs(4326).iloc[0]
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(4326)
gr = grieta().to_crs(4326)
bb = (5438540, 6452450, 5438860, 6452790)
MDS10 = RAIZ + '03_Trabajos_futuros/Diamante_2018/MDS - VANT/MDS_Diamante_10cm.tif'
v = read_win(MDS10, bb, 1, shift=(-1.5, 3.5)).astype(float); v = np.where(v < -100, np.nan, v)
from scipy.ndimage import uniform_filter
print('10 cm', v.shape, np.isnan(v).mean()); v = uniform_filter(np.nan_to_num(v, nan=np.nanmean(v)), 3)
hs = hillshade(np.nan_to_num(v, nan=np.nanmean(v)), 0.1)
from reanalisis_retroceso import terreno_vant, MDE
gT, trT, crsT = terreno_vant(10)
trTs = Affine(trT.a, 0, trT.c - 1.5, 0, trT.e, trT.f + 3.5)
W0 = int((bb[2] - bb[0]) / 0.5); H0 = int((bb[3] - bb[1]) / 0.5); tr0 = Affine(0.5, 0, bb[0], 0, -0.5, bb[3])
gw = np.full((H0, W0), np.nan, np.float32); reproject(gT.astype(np.float32), gw, src_transform=trTs, src_crs=crsT, dst_transform=tr0, dst_crs="EPSG:5347", resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
mw = np.full((H0, W0), np.nan, np.float32)
with rasterio.open(MDE) as r_: reproject(rasterio.band(r_, 1), mw, dst_transform=tr0, dst_crs="EPSG:5347", resampling=Resampling.bilinear, dst_nodata=np.nan)
dz = gw - mw + 1.55     # sesgo de la zona estable (−1,55 m) restado

def a_geo(arr, res=0.5):
    """Reproyecta una ventana en EPSG:5347 (bb, res) a geográficas."""
    src_tr = Affine(res, 0, bb[0], 0, -res, bb[3])
    x0, y0 = T.transform(bb[0], bb[1]); x1, y1 = T.transform(bb[2], bb[3])
    rd = res / 111320; W = int((x1 - x0) / rd * ASP ** -1 * ASP); W = int((x1 - x0) / (rd * ASP)); H = int((y1 - y0) / rd)
    f_ = max(1, int(round(res / 0.2))); W *= f_; H *= f_; dst = np.full((H, W), np.nan, np.float32)
    reproject(arr.astype(np.float32), dst, src_transform=src_tr, src_crs="EPSG:5347", dst_transform=Affine((x1 - x0) / W, 0, x0, 0, -(y1 - y0) / H, y1),
              dst_crs=GEO, resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    return dst, [x0, x1, y0, y1]
hsg, ext = a_geo(hs, 0.1); dzg, _ = a_geo(dz)

fig = plt.figure(figsize=(16 * CM, 19.5 * CM))
a = fig.add_axes([0.09, 0.538, 0.36, 0.41]); b = fig.add_axes([0.50, 0.538, 0.36, 0.41]); c = fig.add_axes([0.09, 0.17, 0.86, 0.22])
a.imshow(hsg, cmap='gray', extent=ext, aspect=ASP)
tl[tl.id.isin(B_.id)].to_crs(4326).clip(gpd.GeoSeries([sg.box(*bb)], crs=5347).to_crs(4326)).plot(ax=a, color='w', lw=1.0, aspect=None)
a.plot(*c13.xy, color='k', lw=1.4); a.plot(*c18.xy, color='magenta', lw=1.3, ls='--'); gr.plot(ax=a, color='red', lw=1.8, aspect=None)
im = b.imshow(dzg, cmap='RdBu', vmin=-10, vmax=10, extent=ext, aspect=ASP)
cd[cd.tipo == 'cicatriz'].boundary.plot(ax=b, color='darkorange', lw=1.2, aspect=None); cd[cd.tipo == 'deposito'].boundary.plot(ax=b, color='deepskyblue', lw=1.2, aspect=None)
b.plot(*c13.xy, color='k', lw=1.4); gr.plot(ax=b, color='red', lw=1.5, aspect=None)
for ax, l in [(a, 'a'), (b, 'b')]:
    ax.set_aspect(ASP); ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3])
    geo_axes(ax, 0.05, dec=1, margen=0.08, margen_y=0.15, fs=FC)
    ax.set_title(l, loc='left', fontsize=13, fontweight='bold', pad=4)
cax = fig.add_axes([0.875, 0.582, 0.015, 0.314]); cb = fig.colorbar(im, cax=cax)
cb.set_label("Cambio de cota 2013–2018 (m)"); cb.ax.yaxis.set_major_formatter(FuncFormatter(MENOS))
fig.legend([Line2D([], [], color='k', lw=1.4), Line2D([], [], color='magenta', lw=1.3, ls='--'), Line2D([], [], color='w', lw=1.0, path_effects=[mpl.patheffects.withStroke(linewidth=2, foreground='0.5')]),
            Line2D([], [], color='red', lw=1.8), Line2D([], [], color='darkorange', lw=1.2), Line2D([], [], color='deepskyblue', lw=1.2)],
           ["Frente de 2013", "Frente de 2018", "Transectas cada 20 m", "Grieta relevada en 2018", "Cicatriz", "Depósito al pie"],
           loc='center left', ncol=3, frameon=False, bbox_to_anchor=(0.03, 0.481), columnspacing=0.8, handlelength=1.6, handletextpad=0.5)
north_arrow(fig, 0.955, 0.891)
scale_bar_geo(fig, a, 100, 0.845, 0.468, "100 m")

def nmad(x): x = np.asarray(x); return 1.4826 * np.median(np.abs(x - np.median(x)))
cic_ = B_.cic.astype(bool); gri_ = B_.gri.astype(bool)
ctl = B_[~cic_ & ~gri_]; ev = B_[cic_]; exc = B_[~cic_ & gri_]
U = 1.96 * nmad(ctl.ret); m0 = ctl.ret.median(); d0 = B_.dist.min()
c.axhspan(m0 - U, m0 + U, color='0.85', lw=0, label=f"Control: mediana ± 1,96 NMAD ({str(round(m0, 1)).replace('.', ',').replace('-', '−')} ± {str(round(U, 1)).replace('.', ',')} m)")
c.bar(ctl.dist - d0, ctl.ret, width=14, color='0.45', label="Transectas de control")
c.bar(exc.dist - d0, exc.ret, width=14, color='white', edgecolor='0.35', hatch='///', lw=0.8, label="Sobre la grieta (excluidas del control)")
c.bar(ev.dist - d0, ev.ret, width=14, color='firebrick', label="Transectas en la cicatriz")
c.axhline(0, color='k', lw=.6)
c.set_xlabel("Distancia a lo largo de la barranca, de sur a norte (m)"); c.set_ylabel("Retroceso del frente (m)")
c.set_title("c", loc='left', fontsize=13, fontweight='bold', pad=4)
h_, l_ = c.get_legend_handles_labels(); fig.legend(h_, l_, loc='upper center', bbox_to_anchor=(0.52, 0.085), ncol=2, frameon=False, columnspacing=1.2, handlelength=1.6)
c.yaxis.set_major_formatter(FuncFormatter(MENOS)); c.set_ylim(-6, 12)
for s_ in ['top', 'right']: c.spines[s_].set_visible(False)
fig.savefig("figs/Figura_6.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
print("U", U, "m0", m0, len(ctl), len(ev)); print(sorted(B_.ret.round(2).unique())[:20])
