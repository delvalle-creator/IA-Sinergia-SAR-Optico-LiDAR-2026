# -*- coding: utf-8 -*-
"""Serie Sentinel-2: diferencia de NDVI de la cicatriz de 2018 y del corredor del frente respecto de la escarpa de control."""
from rutas import TABLAS
from figbase import *
FS = 10
mpl.rcParams.update({"font.size": FS, "legend.fontsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS, "axes.labelsize": FS})
import os, pandas as pd, matplotlib.dates as mdates
from matplotlib.lines import Line2D
S = pd.read_csv(os.environ.get("NDVI_CSV", TABLAS + "ndvi_serie_zonas.csv"), parse_dates=["fecha"])
S = S[S.clear > 0.8].copy()
S["cic"] = S["Cicatriz 2018"] - S["Escarpa de control"]
S["cor"] = S["Corredor del frente (433 m)"] - S["Escarpa de control"]
a18 = S[S.fecha.dt.year == 2018]; b = S[S.fecha.dt.year >= 2024]
fig = plt.figure(figsize=(16 * CM, 8.5 * CM))
ax1 = fig.add_axes([0.115, 0.25, 0.085, 0.70]); ax2 = fig.add_axes([0.22, 0.25, 0.76, 0.70], sharey=ax1)
c_cic, c_cor = '#d95f02', '#1b7837'
for y_ in (2024, 2025, 2026):
    ax2.axvspan(pd.Timestamp(f'{y_}-06-01'), pd.Timestamp(f'{y_}-08-31'), color='0.88', lw=0, zorder=0)
for ax, d in ((ax1, a18), (ax2, b)):
    ax.axhline(0, color='0.5', lw=0.6)
    ax.plot(d.fecha, d.cic, '-o', color=c_cic, ms=3, lw=0.9)
    ax.plot(d.fecha, d.cor, '-s', color=c_cor, ms=3, lw=0.9)
ax1.set_xlim(pd.Timestamp("2018-09-25"), pd.Timestamp("2018-10-28"))
ax1.xaxis.set_major_locator(mdates.MonthLocator()); ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m/%Y'))
ax1.set_xticks([pd.Timestamp("2018-10-10")]); ax1.set_xticklabels(["10/2018"])
ax2.set_xlim(pd.Timestamp("2024-06-01"), pd.Timestamp("2026-12-10"))
ax2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); ax2.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[4, 10])); ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m/%Y'))
for s_ in ['top', 'right']: ax1.spines[s_].set_visible(False); ax2.spines[s_].set_visible(False)
ax2.spines['left'].set_visible(False); ax2.tick_params(axis='y', left=False, labelleft=False)
ax1.set_ylabel("ΔNDVI con la escarpa de control", fontsize=9, labelpad=2)
ax1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:.2f}".replace('.', ',').replace('-', '−')))
ax2.axvline(pd.Timestamp("2025-05-03"), color='#b2182b', ls='--', lw=0.8)
ax2.text(pd.Timestamp("2025-05-08"), 0.07, "Grieta de 2025", color='#b2182b', fontsize=FS, va='top')
ax1.set_ylim(-0.26, 0.09)
for x in (1.0,):
    ax1.plot([1, 1], [0, 1], transform=ax1.transAxes, color='k', lw=0.6, clip_on=False)
ax1.text(1.08, -0.02, "//", transform=ax1.transAxes, fontsize=FS, ha='center', va='center')
fig.legend([Line2D([], [], color=c_cic, marker='o', ms=3, lw=0.9), Line2D([], [], color=c_cor, marker='s', ms=3, lw=0.9), plt.Rectangle((0, 0), 1, 1, fc='0.88')],
           ["Cicatriz de 2018 − escarpa de control", "Corredor del frente (433 m) − escarpa de control", "Invierno (junio a agosto)"], loc='lower center', ncol=2, frameon=False, bbox_to_anchor=(0.54, -0.01), columnspacing=1.2)
fig.savefig("figs/Figura_14.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"}); plt.close(fig)
