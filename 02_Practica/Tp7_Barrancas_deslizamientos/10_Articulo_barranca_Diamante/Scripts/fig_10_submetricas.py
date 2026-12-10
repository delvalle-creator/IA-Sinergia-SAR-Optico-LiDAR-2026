# -*- coding: utf-8 -*-
"""Figura 10: imágenes submétricas históricas (Google Earth Pro, georreferenciadas contra la ortofoto IGN 2013)
sobre la cicatriz de 2018: a-f) seis fechas; g) fracción de suelo desnudo en la cicatriz, el anillo de 30 m y la
escarpa de control por fecha (desnudo.py)."""
from rutas import RAIZ, CAPAS, TABLAS
from geo_utils import *
import matplotlib.patheffects as pe, pandas as pd, glob
from matplotlib.lines import Line2D
FS, FC = 10, 9
def halo(gdf, a, efectos, **k):
    n = len(a.collections); gdf.plot(ax=a, aspect=None, **k)
    for q in a.collections[n:]: q.set_path_effects(efectos)
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
GR = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_GoogleEarth_historicas/georreferenciadas/"
T7t = T7 + "04_Tablas_de_trabajo/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg"); front = gpd.read_file(CAPAS + "frente_2013.gpkg")
c = cd[cd.tipo == 'cicatriz'].to_crs(4326).union_all().centroid
dy = 0.00105; dx = dy * ASP * 1.25
gx0, gx1, gy0, gy1 = c.x - dx, c.x + dx, c.y - dy, c.y + dy
rdg = 1/111320*0.15; Wg = int((gx1-gx0)/(rdg*ASP)); Hg = int((gy1-gy0)/rdg)
trg = Affine((gx1-gx0)/Wg, 0, gx0, 0, -(gy1-gy0)/Hg, gy1)
SEL = [("2017-01-05", "05/01/2017, Maxar"), ("2018-10-16", "16/10/2018, CNES/Airbus"), ("2020-07-27", "27/07/2020, CNES/Airbus"),
       ("2023-01-04", "04/01/2023, Airbus"), ("2023-02-04", "04/02/2023, CNES/Airbus"), ("2026-09-15", "15/09/2026, Airbus")]
SC = '#ff7f00'; HK = [pe.withStroke(linewidth=2.6, foreground='k')]; HN = [pe.withStroke(linewidth=2.2, foreground='w')]
fig = plt.figure(figsize=(16*CM, 19*CM))
axs = []
for i, (s, tt) in enumerate(SEL):
    r_, c_ = divmod(i, 3)
    a = fig.add_axes([0.085 + c_*0.305, 0.69 - r_*0.30, 0.285, 0.235]); axs.append(a)
    f = glob.glob(GR + f"GE_{s}*.tif")[0]
    o = np.zeros((3, Hg, Wg), np.uint8)
    with rasterio.open(f) as d:
        for b in range(3): reproject(rasterio.band(d, b+1), o[b], dst_transform=trg, dst_crs=GEO, resampling=Resampling.cubic)
    a.imshow(np.moveaxis(o, 0, -1), extent=[gx0, gx1, gy0, gy1], aspect=ASP)
    halo(front.to_crs(4326), a, HN, color='k', lw=0.9, ls='--')
    halo(cd[cd.tipo == 'cicatriz'].to_crs(4326).boundary, a, [pe.withStroke(linewidth=1.3, foreground='k')], color=SC, lw=0.6)
    a.set_aspect(ASP); a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
    geo_axes(a, 0.05, dec=2, margen=0.12, margen_y=0.12, fs=FC, ylabels=(c_ == 0))
    a.set_title(tt, fontsize=FC, pad=3)
    fig.canvas.draw(); p_ = a.get_position(); fig.text(p_.x0 - 0.012, p_.y1 + 0.022, "abcdef"[i], fontsize=13, fontweight='bold', va='bottom', ha='right')
D = pd.read_csv(TABLAS + "suelo_desnudo_por_fecha.csv"); D = D[~D.imagen.str.contains("pancrom|2005")]
D['fecha'] = pd.to_datetime(D.imagen.str[:10])
g = fig.add_axes([0.10, 0.065, 0.52, 0.17])
for k, col, mk, lab in (("cicatriz", SC, 'o', "Cicatriz de 2018"), ("anillo30", '0.35', 's', "Anillo de 30 m"), ("escarpa", '#c9a400', '^', "Escarpa de control")):
    g.plot(D.fecha, D[k + "_desnudo"]*100, marker=mk, color=col, ms=4, lw=1.1, mec='k' if col == SC else col, mew=0.5, label=lab)
for x_, t_ in ((pd.Timestamp("2018-09-26"), "Evento\nde 2018"), (pd.Timestamp("2022-03-15"), "Reactivación\nde 2022"), (pd.Timestamp("2025-05-03"), "Grieta\nde 2025")):
    g.axvline(x_, color='#e6c200', lw=5, alpha=0.35, zorder=0); g.text(x_, 1.02, t_, transform=g.get_xaxis_transform(), ha='center', va='bottom', fontsize=FC)
g.set_ylabel("Suelo desnudo (%)", labelpad=2); g.set_ylim(0, 55)
g.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}"))
fig.text(0.10 - 0.07, 0.235 + 0.035, "g", fontsize=13, fontweight='bold', va='bottom')
h = [Line2D([], [], color=SC, lw=0.8, path_effects=[pe.withStroke(linewidth=1.6, foreground='k')]), Line2D([], [], color='k', lw=0.9, ls=(0, (3, 2)), path_effects=HN)]
l = ["Cicatriz de 2018 (en a–f)", "Frente de barranca de 2013"]
hg, lg = g.get_legend_handles_labels()
fig.legend(h + hg, l + [x + " (en g)" for x in lg], loc='upper left', bbox_to_anchor=(0.645, 0.245), frameon=False, labelspacing=0.4, handlelength=1.8, fontsize=FC)
north_arrow(fig, 0.975, 0.93)
scale_bar_geo(fig, axs[3], 50, axs[3].get_position().x0, 0.33, "50 m")
fig.savefig("figs/Figura_10.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f17_v1.png", dpi=110)
