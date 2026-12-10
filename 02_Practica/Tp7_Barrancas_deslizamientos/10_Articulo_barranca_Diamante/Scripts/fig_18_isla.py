# -*- coding: utf-8 -*-
"""Figura 18: isla del cauce frente a Diamante (Sentinel-2, 2017-2026), en coordenadas geográficas.
Frecuencia anual de agua (MNDWI > 0, escenas con más del 80 % válido) de agua_AAAA.npz (s2_agua_por_escena.py);
sobre el nivel aterrazado (cota > 20 m en el MDE del IGN) no se muestra: allí los píxeles oscuros de la ciudad
(sombras, techos) superan el umbral en alguna escena. Serie de superficies: isla_s2.py."""
from rutas import RAIZ, CAPAS, TABLAS
from geo_utils import *
import pandas as pd, matplotlib.patheffects as pe
from matplotlib.lines import Line2D
import matplotlib.patches as mpa
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
B = RAIZ
A = B + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/_agua/"
DAT = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/v3_SAR_multibanda/Datos/"
MDE = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"
sh = (1358, 1304); n = sh[0] * sh[1]; Ts = Affine(10, 0, 716010, 0, -10, 6455610)
def frec(y):
    q = np.load(A + f"agua_{y}.npz")
    ag = np.unpackbits(q["agua"], axis=1)[:, :n].reshape(-1, *sh).astype(bool)
    va = np.unpackbits(q["validos"], axis=1)[:, :n].reshape(-1, *sh).astype(bool)
    k = va.mean((1, 2)) > 0.8
    return (ag[k].sum(0) / np.maximum(va[k].sum(0), 1)).astype('f4')
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
cic = cd[cd.tipo == 'cicatriz']
x0, y0, x1, y1 = cic.total_bounds; cx, cy = (x0 + x1) / 2 - 700, (y0 + y1) / 2 + 100; h = 1600
gx0, gy0, gx1, gy1 = transform_bounds(5347, GEO, cx - h, cy - h, cx + h, cy + h)
rdg = 2 / 111320; Wg = int((gx1 - gx0) / (rdg * ASP)); Hg = int((gy1 - gy0) / rdg)
trg = Affine((gx1 - gx0) / Wg, 0, gx0, 0, -(gy1 - gy0) / Hg, gy1)
def rp(a, src_t, src_crs, rs=Resampling.nearest):
    o = np.full((Hg, Wg), np.nan, 'f4')
    reproject(a.astype('f4'), o, src_transform=src_t, src_crs=src_crs, dst_transform=trg, dst_crs=GEO, resampling=rs, src_nodata=np.nan, dst_nodata=np.nan)
    return o
with rasterio.open(MDE) as r:
    z = r.read(1).astype('f4'); z[z < -100] = np.nan; zt, zc = r.transform, r.crs
terr = rp(z, zt, zc, Resampling.average) > 20
F = {y: np.where(terr, np.nan, rp(frec(y), Ts, "EPSG:32720")) for y in (2018, 2025)}
d = pd.read_csv(TABLAS + "isla_s2_por_escena.csv", parse_dates=["fecha"]); an = pd.read_csv(TABLAS + "isla_s2_por_anio.csv")
ext = [gx0, gx1, gy0, gy1]
SC = '#ff7f00'; HK = [pe.withStroke(linewidth=3.0, foreground='k')]
fig = plt.figure(figsize=(16 * CM, 14 * CM))
axs = [fig.add_axes([0.085 + i * 0.395, 0.44, 0.37, 0.50]) for i in range(2)]
for i, (a, y) in enumerate(zip(axs, (2018, 2025))):
    im = a.imshow(F[y], extent=ext, cmap='Blues', vmin=0, vmax=1, interpolation='nearest', aspect=ASP)
    cic.to_crs(4326).boundary.plot(ax=a, color=SC, lw=1.8, aspect=None, path_effects=HK)
    a.set_aspect(ASP); a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
    geo_axes(a, 0.5, dec=0, margen=0.08, margen_y=0.08, fs=FC, ylabels=(i == 0))
    a.set_title(str(y), fontsize=FS, pad=4)
gc = cic.to_crs(4326).geometry.union_all().centroid
a = axs[1]
a.text(gc.x - 0.0085, gc.y + 0.0010, "Isla", fontsize=FS, ha='center', va='center', path_effects=[pe.withStroke(linewidth=2.5, foreground='w')])   # rótulo dentro de la isla, sin línea
a.annotate("Cicatriz\nde 2018", xy=(gc.x, gc.y), xytext=(gc.x - 0.0012, gc.y - 0.0098), fontsize=FS, arrowprops=dict(arrowstyle='-', lw=0.7))
fig.canvas.draw()
for l_, ax in zip("ab", axs):
    p_ = ax.get_position(); fig.text(p_.x0 - (0.07 if l_ == "a" else 0.015), p_.y1 + 0.01, l_, fontsize=13, fontweight='bold', va='bottom')
p1 = axs[1].get_position()
cb = fig.colorbar(im, cax=fig.add_axes([p1.x1 + 0.012, p1.y0 + 0.04, 0.014, p1.height - 0.08])); cb.set_label("Frecuencia anual de agua")
cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:.1f}".replace(".", ",")))
north_arrow(fig, 0.975, 0.925)
scale_bar_geo(fig, axs[1], 1000, 0.56, 0.37, "1 km")
b = fig.add_axes([0.10, 0.075, 0.56, 0.25])
an26 = an.anio == 2026
xb = pd.to_datetime(an.anio.astype(str) + "-07-02")
b.bar(xb[~an26], an.emergida_ha[~an26], width=300, color='#9ecae1', edgecolor='none', zorder=1)
b.bar(xb[an26], an.emergida_ha[an26], width=300, color='#9ecae1', edgecolor='#4a90c2', hatch='///', lw=0.6, zorder=1)
b.plot(d.fecha, d.tierra_ha, 'o', ms=2.6, color='0.25', zorder=2)
b.axvspan(pd.Timestamp("2019-06-01"), pd.Timestamp("2023-03-01"), color='0.92', lw=0, zorder=0)
b.text(pd.Timestamp("2021-04-15"), 209, "Bajante del Paraná", ha='center', va='top', fontsize=FC, color='0.3')
b.set_ylim(0, 212); b.set_xlim(pd.Timestamp('2016-11-01'), pd.Timestamp('2026-12-31')); b.set_ylabel("Superficie emergida (ha)")
b.xaxis.set_major_locator(mpl.dates.YearLocator()); b.xaxis.set_major_formatter(mpl.dates.DateFormatter('%Y'))
for t in b.get_xticklabels(): t.set_rotation(0)
for s_ in ('top', 'right'): b.spines[s_].set_visible(False)
pb = b.get_position(); fig.text(pb.x0 - 0.085, pb.y1 + 0.02, "c", fontsize=13, fontweight='bold', va='bottom')
H_ = [Line2D([], [], color='0.25', marker='o', ls='none', ms=3), mpa.Patch(facecolor='#9ecae1'),
      mpa.Patch(facecolor='#9ecae1', edgecolor='#4a90c2', hatch='///', lw=0.6), Line2D([], [], color=SC, lw=1.8, path_effects=HK)]
fig.legend(H_, ["Escena despejada", "Emergida más\nde medio año", "Ídem, 2026 hasta\nnoviembre", "Cicatriz de 2018"],
           loc='upper left', bbox_to_anchor=(0.69, 0.33), frameon=False, labelspacing=0.8)
fig.savefig("figs/Figura_18.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f14_v4.png", dpi=110)
