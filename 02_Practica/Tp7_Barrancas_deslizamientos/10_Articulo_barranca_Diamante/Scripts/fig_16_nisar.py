# -*- coding: utf-8 -*-
"""Figura 16: NISAR banda L (GUNW, HH, ascendente), 20/06 al 05/12/2026: a) velocidad en la línea de vista a 20 m,
relativa a la mediana del nivel aterrazado entre 600 y 1.200 m del frente de 2013 (positivo = hacia el satélite);
b) desplazamiento acumulado por zona; c) distribución de la velocidad por zona. Datos: nisar_serie.py."""
from rutas import CAPAS
from geo_utils import *
import matplotlib.patheffects as pe, matplotlib.patches as mpa, pandas as pd
from matplotlib.lines import Line2D
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
D = np.load("nisar_serie_20m.npz"); ok = D['ok']; refm = D['refm']
vel = D['vel'] - np.median(D['vel'][refm]); cum = D['cum'] - np.median(D['cum'][:, refm], axis=1)[:, None, None]
xw, yw = D['xw'], D['yw']; res = float(xw[1] - xw[0])
tru = Affine(res, 0, xw[0] - res/2, 0, -res, yw[0] + res/2)
T7t = T7 + "04_Tablas_de_trabajo/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg"); ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg")
front = gpd.read_file(CAPAS + "frente_2013.gpkg")
gx0, gx1, gy0, gy1 = -60.6598, -60.6337, -32.0836, -32.0468
rdg = 1/111320*1.5; Wg = int((gx1-gx0)/(rdg*ASP)); Hg = int((gy1-gy0)/rdg)
trg = Affine((gx1-gx0)/Wg, 0, gx0, 0, -(gy1-gy0)/Hg, gy1)
def rg(a, rs=Resampling.nearest):
    o = np.full((Hg, Wg), np.nan, np.float32)
    reproject(a.astype(np.float32), o, src_transform=tru, src_crs="EPSG:32720", dst_transform=trg, dst_crs=GEO, resampling=rs, src_nodata=np.nan, dst_nodata=np.nan)
    return o
vg = rg(np.where(ok, vel, np.nan))
with rasterio.open(ORTO) as r:
    orto = np.zeros((3, Hg, Wg), np.float32)
    for i in range(3): reproject(rasterio.band(r, i+1), orto[i], dst_transform=trg, dst_crs=GEO, resampling=Resampling.average)
ext = [gx0, gx1, gy0, gy1]
SC, SCTL = '#ff7f00', '#ffd400'; HK = [pe.withStroke(linewidth=2.8, foreground='k')]; HN = [pe.withStroke(linewidth=2.6, foreground='w')]
fig = plt.figure(figsize=(16*CM, 17*CM))
a = fig.add_axes([0.075, 0.17, 0.42, 0.77]); b = fig.add_axes([0.665, 0.66, 0.31, 0.21]); c = fig.add_axes([0.665, 0.36, 0.31, 0.23])
a.imshow(np.clip(np.moveaxis(orto, 0, -1)/255, 0, 1), extent=ext, aspect=ASP)
im = a.imshow(np.ma.masked_invalid(vg), cmap='RdBu', vmin=-80, vmax=80, extent=ext, alpha=.85, interpolation='nearest', aspect=ASP)
ctl.to_crs(4326).plot(ax=a, facecolor='none', edgecolor='k', lw=0.35, aspect=None)
front.to_crs(4326).plot(ax=a, color='k', lw=1.0, aspect=None, path_effects=HN)
cd[cd.tipo == 'cicatriz'].to_crs(4326).boundary.plot(ax=a, color=SC, lw=1.5, aspect=None, path_effects=HK)
a.set_aspect(ASP); a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
geo_axes(a, 0.5, dec=0, margen=0.08, margen_y=0.06, fs=FC)
fig.canvas.draw(); pa = a.get_position()
cax = fig.add_axes([pa.x0, pa.y0 - 0.07, pa.width, 0.016]); cb = fig.colorbar(im, cax=cax, orientation='horizontal')
cb.set_label("Velocidad en la línea de vista (mm/año)", labelpad=2)
cb.ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace("-", "−")))
fmt = FuncFormatter(lambda v, p: f"{v:g}".replace('.', ',').replace("-", "−"))
# zonas
Z = [("Cicatriz de 2018", D['sc'] & ok, SC, 'o'), ("Anillo de 30 m", D['ring'] & ok, '0.35', 's'),
     ("Escarpa de control", D['esc'] & ok, '#c9a400', '^'), ("Interior (600–1.200 m)", refm, '0.6', None)]
t = pd.to_datetime("2026-06-20") + pd.to_timedelta(D['dias'], 'D')
p25, p75 = np.percentile(cum[:, refm], [25, 75], axis=1)
b.fill_between(t, p25, p75, color='0.85', lw=0)
for nm, m, col, mk in Z[:3]:
    b.plot(t, np.median(cum[:, m], axis=1), marker=mk, color=col, ms=4, lw=1.2, mec='k' if col == SC else col, mew=0.5)
for u0_, u1_ in (("2026-07-26","2026-08-19"),("2026-10-18","2026-11-11")): b.axvspan(pd.Timestamp(u0_), pd.Timestamp(u1_), color='#fdf1c7', lw=0, zorder=0)
b.axhline(0, color='0.5', lw=.6); b.set_ylabel("Desplazamiento\nacumulado (mm)", labelpad=2)
b.set_xticks(pd.to_datetime(["2026-07-01", "2026-09-01", "2026-11-01"])); b.set_xticklabels(["07/2026", "09/2026", "11/2026"])
b.yaxis.set_major_formatter(fmt)
bx = [vel[m] for _, m, _, _ in Z]
bp = c.boxplot(bx, orientation='vertical', widths=0.55, whis=(5, 95), showfliers=False, patch_artist=True, medianprops=dict(color='k'))
for p_, (_, _, col, _) in zip(bp['boxes'], Z): p_.set_facecolor(col); p_.set_alpha(0.8)
c.set_xticks([1, 2, 3, 4]); c.set_xticklabels(["Cicatriz", "Anillo\n30 m", "Escarpa\ncontrol", "Interior"], fontsize=FC)
c.axhline(0, color='0.5', lw=.6); c.set_ylabel("Velocidad (mm/año)", labelpad=2); c.yaxis.set_major_formatter(fmt)
for i_, (_, m, _, _) in enumerate(Z):
    c.text(i_+1, 1.03, f"{int(m.sum()):,}".replace(",", "."), transform=c.get_xaxis_transform(), ha='center', va='baseline', fontsize=FC)
c.text(0.0, 1.03, "n", transform=c.transAxes, ha='right', va='baseline', fontsize=FC, style='italic')
ya = a.get_position().y1 + 0.005
for l_, ax in (("a", a), ("b", b), ("c", c)):
    p_ = ax.get_position()
    if l_ == "c":
        fig.text(p_.x0 - 0.115, p_.y1 + 0.03 * p_.height, l_, fontsize=13, fontweight='bold', va='baseline')
    else:
        fig.text(p_.x0 - (0.07 if l_ == "a" else 0.115), ya, l_, fontsize=13, fontweight='bold', va='bottom')
h = [Line2D([], [], color=SC, lw=1.5, path_effects=HK), mpa.Patch(facecolor='none', edgecolor='k', lw=0.6), Line2D([], [], color='k', lw=1.0, path_effects=HN),
     Line2D([], [], color='0.35', marker='s', ms=4), Line2D([], [], color='#c9a400', marker='^', ms=4), mpa.Patch(facecolor='0.85'), mpa.Patch(facecolor='#fdf1c7')]
l = ["Cicatriz de 2018", "Escarpa de control (en a)", "Frente de barranca de 2013", "Anillo de 30 m (en b)", "Escarpa de control (en b)", "Interior, rango intercuartil (en b)", "Pares de 24 días (en b)"]
fig.legend(h, l, loc='upper left', bbox_to_anchor=(0.60, 0.25), frameon=False, ncol=1, handlelength=1.6, labelspacing=0.35, columnspacing=1.0, fontsize=FC)
north_arrow(fig, 0.975, 0.875)
scale_bar_geo(fig, a, 500, pa.x0, 0.03, "500 m")
fig.savefig("figs/Figura_16.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f16_v1.png", dpi=110)
