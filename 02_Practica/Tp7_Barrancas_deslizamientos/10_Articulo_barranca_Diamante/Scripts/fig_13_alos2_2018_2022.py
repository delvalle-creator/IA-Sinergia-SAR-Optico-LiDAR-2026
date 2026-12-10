# -*- coding: utf-8 -*-
"""Figura 13: coherencia ALOS-2 PALSAR-2 ScanSAR HH (42 días, misma geometría) en el evento de 2018 y en la
reactivación de marzo de 2022, y su distribución por zona (coordenadas geográficas)."""
from rutas import CAPAS
from geo_utils import *
import rasterio.mask, matplotlib.patches as mpa
from scipy import ndimage
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
bb = (5438350, 6452150, 5439150, 6453050)
gx0, gy0 = T.transform(bb[0], bb[1]); gx1, gy1 = T.transform(bb[2], bb[3])
rd = 0.5 / 111320; W = int((gx1 - gx0) / (rd * ASP)); H = int((gy1 - gy0) / rd)
trg = Affine((gx1 - gx0) / W, 0, gx0, 0, -(gy1 - gy0) / H, gy1)
def rp(f):
    with rasterio.open(f) as r:
        a = r.read(1).astype('f4'); t = r.transform; crs = r.crs
    m = ~np.isfinite(a); idx = ndimage.distance_transform_edt(m, return_distances=False, return_indices=True); a = a[tuple(idx)]
    o = np.full((H, W), np.nan, 'f4')
    reproject(a, o, src_transform=t, src_crs=crs, dst_transform=trg, dst_crs=GEO, resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    o[o <= 0] = np.nan; return o
P = [("a", "Evento de 2018", "04/09–16/10/2018 (42 días)", "alos2_coh_HH_10m.tif"),
     ("b", "Reactivación de 2022", "15/02–29/03/2022 (42 días)", "alos2_2022_coh_HH_10m.tif")]
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg")
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg")
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg")
cor = gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg")
gr = grieta().to_crs(4326)
SC = '#ff7f00'; HK = [pe.withStroke(linewidth=2.8, foreground='k')]
fig = plt.figure(figsize=(16 * CM, 19 * CM))
axs = [fig.add_axes(p) for p in ([0.08, 0.52, 0.36, 0.40], [0.51, 0.52, 0.36, 0.40])]
for ax, (l, t1, t2, f) in zip(axs, P):
    im = ax.imshow(rp(f), cmap='gray', vmin=0, vmax=1, extent=[gx0, gx1, gy0, gy1], aspect=ASP, interpolation='nearest')
    ctl.to_crs(4326).plot(ax=ax, facecolor='#ffd400', edgecolor='k', lw=0.35, aspect=None)
    est.to_crs(4326).boundary.plot(ax=ax, color='magenta', lw=0.9, aspect=None)
    cd[cd.tipo == 'cicatriz'].to_crs(4326).boundary.plot(ax=ax, color=SC, lw=1.4, aspect=None, path_effects=HK)
    cd[cd.tipo == 'deposito'].to_crs(4326).boundary.plot(ax=ax, color='deepskyblue', lw=1.4, aspect=None)
    gr.plot(ax=ax, color='red', lw=1.4, aspect=None)
    ax.set_aspect(ASP); ax.set_xlim(gx0, gx1); ax.set_ylim(gy0, gy1)
    geo_axes(ax, 0.1, dec=1, margen=0.08, margen_y=0.12, fs=FC, ylabels=(l == "a"))
    ax.set_title(l, loc='left', fontsize=13, fontweight='bold', pad=4); ax.set_title(f"{t1}\n{t2}", loc='center', fontsize=FS, pad=4)
cax = fig.add_axes([0.885, 0.55, 0.015, 0.34]); cb = fig.colorbar(im, cax=cax); cb.set_label("Coherencia")
cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace(".", ",")))
# c) distribución por zona
zones = [("Cicatriz", cd[cd.tipo == 'cicatriz']), ("Depósito\nal pie", cd[cd.tipo == 'deposito']), ("Corredor\nde 433 m", cor),
         ("Escarpa\nde control", ctl), ("Nivel aterrazado\nestable", est)]
c = fig.add_axes([0.10, 0.17, 0.86, 0.22])
cols = ['0.75', 'tab:blue']; S = {}
for j, (_, _, _, f) in enumerate(P):
    with rasterio.open(f) as r:
        for i, (k, g) in enumerate(zones):
            a, _ = rasterio.mask.mask(r, g.to_crs(r.crs).geometry, crop=True, filled=False); a = a[0].compressed(); a = a[np.isfinite(a) & (a > 0)]
            S[(j, i)] = a
    bp = c.boxplot([S[(j, i)] for i in range(len(zones))], positions=np.arange(len(zones)) * 3.6 + j * 1.3, widths=0.9, patch_artist=True, showfliers=False, medianprops=dict(color='k'))
    for b_ in bp['boxes']: b_.set_facecolor(cols[j])
c.axhline(0.3, color='k', ls=':', lw=.9)
c.set_xticks(np.arange(len(zones)) * 3.6 + 0.65); c.set_xticklabels([k for k, _ in zones], fontsize=FC); c.tick_params(axis='x', length=0)
c.set_ylabel("Coherencia"); c.set_ylim(0, 1); c.set_xlim(-0.8, 4 * 3.6 + 2.1); c.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace(".", ",")))
for s_ in ('top', 'right'): c.spines[s_].set_visible(False)
for (j, i), a in S.items():
    c.text(i * 3.6 + j * 1.3, 1.02, f"{len(a):,}".replace(",", "."), transform=c.get_xaxis_transform(), ha='center', va='baseline', fontsize=FC)
c.text(-0.55, 1.02, "n", transform=c.get_xaxis_transform(), ha='right', va='baseline', fontsize=FC, style='italic')
pc = c.get_position(); fig.text(pc.x0 - 0.07, pc.y1 + 0.02 * pc.height, "c", fontsize=13, fontweight='bold', va='baseline')
fig.legend([Line2D([], [], color=SC, lw=1.4, path_effects=HK), Line2D([], [], color='deepskyblue', lw=1.4), Line2D([], [], color='red', lw=1.4),
            mpa.Patch(facecolor='#ffd400', edgecolor='k', lw=0.35), Line2D([], [], color='magenta', lw=0.9),
            mpa.Patch(facecolor='0.75', edgecolor='k'), mpa.Patch(facecolor='tab:blue', edgecolor='k'), Line2D([], [], color='k', ls=':', lw=.9)],
           ["Cicatriz de 2018", "Depósito al pie", "Grieta relevada en 2018", "Escarpa de control", "Nivel aterrazado estable",
            "2018 (en c)", "2022 (en c)", "Umbral de 0,3 (en c)"], loc='lower center', bbox_to_anchor=(0.5, 0.0), ncol=3, frameon=False, fontsize=FC, labelspacing=0.35, handlelength=1.6, columnspacing=1.2)
north_arrow(fig, 0.965, axs[1].get_position().y1 - 0.045)
scale_bar_geo(fig, axs[1], 200, axs[1].get_position().x0, 0.465, "200 m")
fig.savefig("figs/Figura_13.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"}); fig.savefig("figs/f18_v1.png", dpi=110)
