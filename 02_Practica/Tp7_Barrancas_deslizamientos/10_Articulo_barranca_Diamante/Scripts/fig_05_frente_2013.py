# -*- coding: utf-8 -*-
"""Figura 5: a) ubicación de los tramos; b–d) frente de barranca de 2013 y transectas. Coordenadas geográficas."""
from rutas import CAPAS, TABLAS
from geo_utils import *
import pandas as pd
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D

FS, FC = 10, 9          # texto general y coordenadas
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS})
PE = [pe.withStroke(linewidth=2, foreground="k")]
c13 = gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(4326)
tl = gpd.read_file(CAPAS + "transectas_20m.gpkg").to_crs(4326)
df = pd.read_csv(TABLAS + "frente_por_transecta.csv"); acc = df[df.acept2013]
gr = grieta().to_crs(4326)
S = 300
wins = [("b", "A_sur", 5438455, 6450870), ("c", "B_Cristo_Pescador", 5438680, 6452640), ("d", "C_norte", 5439770, 6453880)]

fig = plt.figure(figsize=(16 * CM, 17 * CM))
axo = fig.add_axes([0.07, 0.20, 0.44, 0.74])
axd = [fig.add_axes([0.62, y, 0.33, 0.235]) for y in (0.71, 0.42, 0.13)][::-1]   # b abajo? -> reordenar
axd = axd[::-1]   # b arriba (sur abajo sería confuso): b, c, d de arriba hacia abajo

# a) ubicación
with rasterio.open(ORTO) as r: ob = r.bounds
og = transform_bounds("EPSG:5347", GEO, *ob)
o, ext = to_geo(ORTO, [1, 2, 3], 1.0 / 111320, bounds=og, avg=True)
axo.imshow(np.clip(np.moveaxis(o, 0, -1) / 255, 0, 1), extent=ext, aspect=ASP)
c13.plot(ax=axo, color='yellow', lw=1.2, aspect=None)
for lab, tr_, cx, cy in wins:
    xs = [cx - S / 2, cx + S / 2, cx + S / 2, cx - S / 2, cx - S / 2]; ys = [cy - S / 2, cy - S / 2, cy + S / 2, cy + S / 2, cy - S / 2]
    gx, gy = T.transform(xs, ys)
    axo.plot(gx, gy, color='w', lw=1.8, zorder=5)
    tx, ty = T.transform(cx + S / 2 + 40, cy + S / 2)
    axo.text(tx, ty, lab, color='w', fontsize=12, fontweight='bold', va='top', ha='left', path_effects=PE, zorder=7)
axo.set_aspect(ASP)
pad = 8 / 111320
axo.set_xlim(ext[0] + pad, ext[1] - pad); axo.set_ylim(ext[2] + pad, ext[3] - pad)
tx, ty = T.transform(5438030, 6453150)
axo.text(tx, ty, "Río Paraná", color='w', fontsize=FS, style='italic', rotation=62, ha='center', va='center', path_effects=PE)
tx, ty = T.transform(5439450, 6452700)
axo.text(tx, ty, "Diamante", color='w', fontsize=FS, fontweight='bold', ha='center', va='center', path_effects=PE)
tx, ty = T.transform(5438470, 6452470)
axo.text(tx, ty, "Cristo\nPescador", color='w', fontsize=FS, ha='right', va='top', path_effects=PE)
geo_axes(axo, 0.5, dec=0, margen=0.05, margen_y=0.08, fs=FC)
axo.set_title("a", loc='left', fontsize=13, fontweight='bold', pad=4)

# b–d) detalle de cada tramo
for ax, (lab, tr_, cx, cy) in zip(axd, wins):
    x0, y0 = T.transform(cx - S / 2, cy - S / 2); x1, y1 = T.transform(cx + S / 2, cy + S / 2)
    o, ext = to_geo(ORTO, [1, 2, 3], 0.25 / 111320, bounds=(x0 - 0.0003, y0 - 0.0003, x1 + 0.0003, y1 + 0.0003), avg=False)
    ax.imshow(np.clip(np.moveaxis(o, 0, -1) / 255, 0, 1), extent=ext, aspect=ASP)
    tl[tl.id.isin(acc[acc.tramo == tr_].id)].plot(ax=ax, color='w', lw=.5, alpha=.9, aspect=None)
    c13[c13.tramo == tr_].plot(ax=ax, color='yellow', lw=1.3, aspect=None)
    if lab == "c": gr.plot(ax=ax, color='red', lw=1.8, aspect=None)
    ax.set_aspect(ASP); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
    geo_axes(ax, 0.05, dec=1, margen=0.08, margen_y=0.2, fs=FC)
    ax.set_title(lab, loc='left', fontsize=13, fontweight='bold', pad=3)

fig.legend([Line2D([], [], color='yellow', lw=1.3), Line2D([], [], color='0.6', lw=1), Line2D([], [], color='red', lw=1.8),
            plt.Rectangle((0, 0), 1, 1, fill=False, ec='0.6', lw=1.8)],
           ["Frente de barranca de 2013", "Transectas cada 20 m", "Grieta relevada en 2018", "Recuadros b, c y d"],
           loc='lower left', ncol=1, frameon=False, bbox_to_anchor=(0.05, 0.0))
north_arrow(fig, 0.975, 0.91)
scale_bar_geo(fig, axo, 500, 0.33, 0.155, "500 m")
scale_bar_geo(fig, axd[2], 100, 0.80, 0.02, "100 m")
save(fig, "Figura_5")
