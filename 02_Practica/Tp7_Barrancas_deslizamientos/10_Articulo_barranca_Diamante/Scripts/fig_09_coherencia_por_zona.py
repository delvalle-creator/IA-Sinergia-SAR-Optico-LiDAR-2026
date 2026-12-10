# -*- coding: utf-8 -*-
"""Figura 9: distribución de la coherencia por zona y par, con el número de píxeles."""
from rutas import RAIZ, CAPAS
from figbase import *
import glob, os, rasterio.mask, pandas as pd
FS = 10
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
X = T7 + "02_Subsets_SNAP_QGIS/COSMO_InSAR_HI_2018/subset_CSKS_SCS_HI_HH_RD_15-191018_Stack_ifg_dinsar_flt_TC.data/coh_15Oct2018_19Oct2018_HH.img"
C1 = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*D357/*_corr.tif")[0]; C2 = glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*AF13/*_corr.tif")[0]; L = "alos2_coh_HH_10m.tif"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
cor = gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg").to_crs(5347)
zones = [("Cicatriz", cd[cd.tipo == 'cicatriz']), ("Depósito al pie", cd[cd.tipo == 'deposito']), ("Corredor de 433 m", cor),
         ("Escarpa de control", ctl), ("Nivel aterrazado estable", est)]
pares = [("X, 15–19/10/2018", X, 'firebrick'), ("C, 18–30/09/2018", C1, '0.35'), ("C, 12–24/10/2018", C2, '0.68'), ("L, 04/09–16/10/2018", L, 'tab:blue')]
S = {}; rows = []
for nm, f, _ in pares:
    with rasterio.open(f) as r:
        for k, g in zones:
            a, _ = rasterio.mask.mask(r, g.to_crs(r.crs).geometry, crop=True, filled=False, all_touched=(r.res[0] >= 40))
            a = a[0].compressed(); a = a[np.isfinite(a) & (a > 0)]; S[(nm, k)] = a
            rows.append(dict(par=nm, zona=k, n=len(a), media=a.mean(), p03=100 * (a >= 0.3).mean()))
T_ = pd.DataFrame(rows); print(T_.round(2).to_string())
fig = plt.figure(figsize=(16 * CM, 16.5 * CM)); ax = fig.add_axes([0.10, 0.545, 0.88, 0.365])
for j, (nm, f, col) in enumerate(pares):
    p = np.arange(len(zones)) * 5 + j
    bp = ax.boxplot([S[(nm, k)] for k, _ in zones], positions=p, widths=0.8, patch_artist=True, showfliers=False, medianprops=dict(color='k'))
    for bx in bp['boxes']: bx.set_facecolor(col)
ax.plot([-1, 25], [0.3, 0.3], color='k', ls=':', lw=.9); ax.set_xlim(-1, 24)
def etiqueta(k):
    ns = [len(S[(nm, k)]) for nm, _, _ in pares]
    base = k.replace("aterrazado ", "aterrazado\n").replace("al pie", "\nal pie").replace("de control", "\nde control").replace("de 433 m", "\nde 433 m")
    return base
ax.set_xticks(np.arange(len(zones)) * 5 + 1.5); ax.set_xticklabels([etiqueta(k) for k, _ in zones]); ax.tick_params(axis='x', length=0)
ax.set_ylabel("Coherencia"); ax.set_ylim(-0.27, 1); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1]); ax.spines['left'].set_bounds(0, 1); ax.spines['bottom'].set_visible(False)
ax.axhline(0, color='k', lw=0.8)
for j, (nm, f, col) in enumerate(pares):
    for i, (k, _) in enumerate(zones):
        ax.text(i * 5 + j, -0.025, f"{len(S[(nm, k)]):,}".replace(",", "."), rotation=90, ha='center', va='top', fontsize=9)
ax.text(-0.9, -0.025, "n", ha='right', va='top', fontsize=9, style='italic')
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace(".", ",")))
for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
h = [plt.Rectangle((0, 0), 1, 1, fc=c, ec='k', lw=.6) for _, _, c in pares] + [mpl.lines.Line2D([], [], color='k', ls=':', lw=.9)]
ax.legend(h, [nm for nm, _, _ in pares] + ["Umbral de 0,3"], loc="lower left", bbox_to_anchor=(0, 1.02), frameon=False, ncol=3, columnspacing=1.0, handlelength=1.6)
fig.text(0.10, 0.435, "n: número de píxeles de cada zona en cada par", fontsize=9)
# b) pares Sentinel-1 de 12 días de 2025-2026, sin evento, misma órbita 141 y mismos píxeles
R = []
for f in sorted(glob.glob(RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/HYP3/*/*VVP012*/*_corr.tif")):
    q = os.path.basename(f).split('_'); d1, d2 = pd.Timestamp(q[1][:8]), pd.Timestamp(q[2][:8])
    with rasterio.open(f) as r:
        o = dict(d1=d1, d2=d2)
        for k, g in zones[:1] + zones[3:4]:
            a, _ = rasterio.mask.mask(r, g.to_crs(r.crs).geometry, crop=True, filled=False, all_touched=True)
            a = a[0].compressed(); a = a[np.isfinite(a) & (a > 0)]; o[k] = a.mean() if len(a) else np.nan; o['n' + k] = len(a)
    R.append(o)
R = pd.DataFrame(R).dropna().sort_values('d1'); R['r'] = R['Cicatriz'] / R['Escarpa de control']; R.to_csv("coh_C_pares12d.csv", index=False)
e_, s_e = R[R.d1.dt.year == 2018], R[R.d1.dt.year > 2018]
print(e_.round(3).to_string()); print(len(s_e), s_e[['Cicatriz', 'Escarpa de control', 'r']].describe(percentiles=[.05,.25,.5,.75,.95]).round(3).to_string())
print('pares <= 0,215:', (s_e.Cicatriz <= e_.Cicatriz.max()).sum(), 'razon <= ', e_.r.max(), (s_e.r <= e_.r.max()).sum())
b1 = fig.add_axes([0.10, 0.12, 0.10, 0.26]); b2 = fig.add_axes([0.235, 0.12, 0.745, 0.26], sharey=b1)
for q, dd in ((b1, e_), (b2, s_e)):
    xm = dd.d1 + (dd.d2 - dd.d1) / 2
    q.plot(xm, dd['Escarpa de control'], '-^', color='#c9a400', ms=4.5, lw=0.9, mec='k', mew=0.4)
    q.plot(xm, dd['Cicatriz'], '-o', color='#ff7f00', ms=4.5, lw=0.9, mec='k', mew=0.4)
    q.axhline(0.3, color='k', ls=':', lw=.9)
    q.spines['top'].set_visible(False); q.spines['right'].set_visible(False)
b1.set_ylim(0, 0.8); b1.set_xlim(pd.Timestamp('2018-09-12'), pd.Timestamp('2018-10-30')); b1.set_xticks([pd.Timestamp('2018-09-24'), pd.Timestamp('2018-10-18')]); b1.set_xticklabels(['09', '10'])
b1.set_xlabel('2018'); b1.set_ylabel('Coherencia media'); b1.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:.1f}".replace(".", ",")))
b2.spines['left'].set_visible(False); b2.tick_params(axis='y', left=False, labelleft=False)
b2.set_xlim(pd.Timestamp('2025-09-12'), pd.Timestamp('2026-07-08')); import matplotlib.dates as md_
b2.xaxis.set_major_locator(md_.MonthLocator()); b2.xaxis.set_major_formatter(md_.DateFormatter('%m')); b2.set_xlabel('2025–2026')
b1.set_facecolor('#fdf1c7')
fig.text(0.012, 0.955, "a", fontsize=13, fontweight='bold'); fig.text(0.012, 0.39, "b", fontsize=13, fontweight='bold')
fig.legend([mpl.lines.Line2D([], [], color='#ff7f00', marker='o', ms=4.5, mec='k', mew=.4), mpl.lines.Line2D([], [], color='#c9a400', marker='^', ms=4.5, mec='k', mew=.4), plt.Rectangle((0, 0), 1, 1, fc='#fdf1c7')],
           ["Cicatriz", "Escarpa de control", "Pares del evento de 2018"], loc='lower center', bbox_to_anchor=(0.54, 0.0), ncol=3, frameon=False)
fig.savefig("figs/Figura_9.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
