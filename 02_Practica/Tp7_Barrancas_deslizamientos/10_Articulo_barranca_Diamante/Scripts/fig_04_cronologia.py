# -*- coding: utf-8 -*-
"""Figura 4: cronología de los datos procesados y de los eventos, con detalle de sep–oct 2018."""
from figbase import *
from datetime import date
import matplotlib.dates as mdates
from matplotlib.lines import Line2D

FS = 10
mpl.rcParams.update({'font.size': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'legend.fontsize': FS})
def d(y, m, dd): return mdates.date2num(date(y, m, dd))
col = '#1f5f8b'; ROJO = '#b2182b'
INI18, GR25, RE22 = d(2018, 9, 26), d(2025, 5, 3), d(2022, 3, 5)
BAJ0, BAJ1 = d(2019, 6, 1), d(2023, 2, 28)

rows = [("Ortofoto y MDE IGN (0,4 y 5 m)", [("p", d(2013, 8, 15))]),
        ("Sentinel-1 GBM, σ⁰ (10 m)", [("b", d(2016, 2, 2), d(2017, 12, 28))]),
        ("VANT IGN (0,1 m)", [("p", d(2018, 10, 13))]),
        ("Sentinel-2 MSI (10 m)", [("b", d(2017, 1, 1), d(2026, 11, 30))]),
        ("COSMO-SkyMed X Himage (3 m)", [("p", d(2018, 10, x)) for x in (12, 15, 18, 19, 28)]),
        ("COSMO-SkyMed X Spotlight (1 m)", [("p", d(2018, 10, 20))]),
        ("Sentinel-1 C", [("p", d(2018, 9, 18)), ("p", d(2018, 9, 30)), ("p", d(2018, 10, 12)), ("p", d(2018, 10, 24)),
                                 ("b", d(2025, 6, 1), d(2026, 7, 31))]),
        ("ALOS-2 ScanSAR L", [("p", d(2018, 9, 4)), ("p", d(2018, 10, 16)), ("p", d(2022, 2, 15)), ("p", d(2022, 3, 29))]),
        ("SAOCOM-1 L (cuádruple pol.)", [("p", d(2026, 9, 22))]),
        ("NISAR L (GUNW, ascendente)", [("p", d(2025, 11, 4)), ("p", d(2026, 1, 15))] + [("p", d(2026, m_, dd_)) for m_, dd_ in
            ((6, 20), (7, 2), (7, 14), (7, 26), (8, 19), (8, 31), (9, 12), (9, 24), (10, 6), (10, 18), (11, 11), (11, 23), (12, 5))]),
        ("ICESat-2 ATL08", [("b", d(2018, 10, 14), d(2026, 12, 1))]),
        ("GEDI L2A", [("b", d(2019, 11, 20), d(2025, 6, 11))]),
        ("Imágenes submétricas (Google Earth)", [("p", d(y_, m_, dd_)) for y_, m_, dd_ in
            ((2005, 10, 28), (2012, 8, 15), (2012, 12, 30), (2013, 3, 29), (2013, 10, 22), (2016, 1, 14), (2016, 2, 27), (2017, 1, 5),
             (2018, 10, 16), (2018, 11, 7), (2018, 11, 15), (2018, 11, 18), (2020, 7, 27), (2023, 1, 4), (2023, 2, 4), (2026, 9, 15))]),
        ("AlphaEarth, vectores", [("b", d(2017, 1, 1), d(2025, 12, 31))])]
n = len(rows)

def dibujar(ax, sub=None):
    lista = rows if sub is None else [r for r in rows if r[0] in sub]
    m = len(lista)
    for i, (lab, items) in enumerate(lista):
        y = m - 1 - i
        for it in items:
            if it[0] == "b":
                ax.add_patch(plt.Rectangle((it[1], y - 0.2), it[2] - it[1], 0.4, facecolor=col, edgecolor=col, lw=0.7, zorder=3))
            else:
                ax.plot(it[1], y, marker='o', ms=6, mfc=col, mec='white', mew=0.6, zorder=4, ls='none')
    ax.set_yticks(range(m)); ax.set_yticklabels([r[0] for r in lista][::-1])
    ax.set_ylim(-0.6, m - 0.4)
    for s_ in ['top', 'right']: ax.spines[s_].set_visible(False)
    return m

fig = plt.figure(figsize=(16 * CM, 20.5 * CM))
axa = fig.add_axes([0.40, 0.47, 0.57, 0.44])
axb = fig.add_axes([0.40, 0.10, 0.57, 0.24])

# a) período completo
axa.axvspan(BAJ0, BAJ1, color='0.88', lw=0, zorder=0)
for x in (INI18, RE22, GR25): axa.axvline(x, color=ROJO, lw=0.9, ls='--', zorder=1)
dibujar(axa)
axa.set_xlim(d(2004, 9, 1), d(2027, 3, 1))
axa.xaxis.set_major_locator(mdates.YearLocator(4)); axa.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
axa.xaxis.set_minor_locator(mdates.YearLocator(1))
# recuadro del detalle
Z0, Z1 = d(2018, 8, 25), d(2018, 11, 5)
tr = axa.get_xaxis_transform()
axa.text(INI18 + 60, 1.01, "Fractura\nde 2018", ha='right', va='bottom', color=ROJO, transform=tr)
# (rótulo en la leyenda) axa.text((BAJ0 + RE22) / 2, n - 2.1, "Bajante\ndel\nParaná", ha='center', va='center', color='0.25', zorder=2)
axa.text(GR25 - 110, 1.01, "Grieta\nde 2025", ha='left', va='bottom', color=ROJO, transform=tr)
axa.text(RE22, 1.10, "Reactivación\nde 2022", ha='center', va='bottom', color=ROJO, transform=tr)
fig.text(0.02, 0.955, "a", fontsize=13, fontweight='bold')

# b) detalle sep–oct 2018
sub = ["VANT IGN (0,1 m)", "COSMO-SkyMed X Himage (3 m)", "COSMO-SkyMed X Spotlight (1 m)",
       "Sentinel-1 C", "ALOS-2 ScanSAR L", "ICESat-2 ATL08", "Imágenes submétricas (Google Earth)"]
axb.axvline(INI18, color=ROJO, lw=0.9, ls='--', zorder=1)
dibujar(axb, sub)
axb.set_xlim(Z0, Z1)
axb.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15]))
meses = {8: 'ago', 9: 'sep', 10: 'oct', 11: 'nov'}
axb.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{mdates.num2date(v).day:d} {meses[mdates.num2date(v).month]}"))
axb.xaxis.set_minor_locator(mdates.DayLocator())
axb.tick_params(axis='x', which='minor', length=2)
axb.text(INI18, 1.01, "Primeras fotos de la fractura, 26/09/2018", ha='center', va='bottom', color=ROJO, transform=axb.get_xaxis_transform())
fig.text(0.02, 0.365, "b", fontsize=13, fontweight='bold')
fig.text(0.40 + 0.57 / 2, 0.05, "2018", ha="center", va="center", fontsize=FS)

h = [Line2D([], [], marker='o', ms=6, mfc=col, mec='white', ls='none'), plt.Rectangle((0, 0), 1, 1, facecolor=col, edgecolor=col),
     Line2D([], [], color=ROJO, ls='--', lw=0.9), plt.Rectangle((0, 0), 1, 1, facecolor='0.88', edgecolor='none')]
fig.legend(h, ["Fecha de adquisición", "Serie o período", "Evento", "Bajante del Paraná"], loc='lower center', ncol=4,
           frameon=False, bbox_to_anchor=(0.5, 0.0), handlelength=1.4, columnspacing=1.2)
save(fig, "Figura_4"); plt.close(fig)
