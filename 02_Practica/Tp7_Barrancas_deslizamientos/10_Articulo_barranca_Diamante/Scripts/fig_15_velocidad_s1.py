# -*- coding: utf-8 -*-
"""Figura 15: velocidad vertical 2025-2026 relativa al nivel aterrazado interior (coordenadas geográficas):
b) por franjas de distancia al frente de barranca de 2013; c) frente (< 300 m) e interior (> 600 m) comparados
a igual distancia del borde del área coherente (el borde desciende en todo el contorno, también hacia los campos).
La referencia del apilado (Tp10_05) está en Paraná, a 37 km: el nivel absoluto en Diamante cambia ~15 mm/año
si se quita el único par con salto de desenrollado (22/04-09/06/2026). Por eso se informa la velocidad
relativa a la mediana del nivel aterrazado entre 600 y 1.200 m del frente."""
from rutas import RAIZ, CAPAS
from geo_utils import *
import shapely, matplotlib.patheffects as pe
from matplotlib.lines import Line2D
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FS, 'ytick.labelsize': FS, 'axes.labelsize': FS})
U = RAIZ + "02_Practica/Tp10_Impacto_urbano/05_Resultados/02_Rasters/"
VS = {'todos': U + "E_PARANA_DIAMANTE_velocidad_vertical.tif",
      'sin_salto': U + "E_PARANA_DIAMANTE_velocidad_vertical_sin_pares_con_salto.tif"}
MDE = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"
BINS = [0, 150, 300, 600, 900, 1200]

# ---- estadística en grilla métrica de 10 m (EPSG:5347) sobre la ortofoto
with rasterio.open(ORTO) as r: ob = r.bounds
res = 10; tr = Affine(res, 0, ob.left, 0, -res, ob.top)
H = int((ob.top - ob.bottom) / res); W = int((ob.right - ob.left) / res)
def rd(f, band=1, rs=Resampling.nearest, crs="EPSG:5347", trf=tr, shape=(H, W)):
    o = np.full(shape, np.nan, np.float32)
    with rasterio.open(f) as r:
        reproject(rasterio.band(r, band), o, dst_transform=trf, dst_crs=crs, resampling=rs, src_nodata=r.nodata, dst_nodata=np.nan)
    return o
land = rd(MDE, rs=Resampling.average) > 40                      # nivel aterrazado (cota > 40 m)
ceja = gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(5347)
xs = ob.left + res * (np.arange(W) + .5); ys = ob.top - res * (np.arange(H) + .5); X, Y = np.meshgrid(xs, ys)
d = shapely.distance(shapely.points(X.ravel(), Y.ravel()), ceja.geometry.union_all()).reshape(H, W)
gr5 = grieta(); dg = shapely.distance(shapely.points(X.ravel(), Y.ravel()), gr5.geometry.union_all()).reshape(H, W)
from scipy import ndimage as ndi
EDG = [0, 40, 80, 120, 200]
stats, VI, emp = {}, {}, {}
for k, f in VS.items():
    v = rd(f); ok = land & np.isfinite(v)
    vi = np.median(v[ok & (d >= 600) & (d < 1200)]); VI[k] = vi
    rows = []
    for a_, b_ in zip(BINS[:-1], BINS[1:]):
        m = ok & (d >= a_) & (d < b_)
        rows.append((a_, b_, m.sum() / 16, *(np.percentile(v[m], [25, 50, 75]) - vi)))   # /16: píxeles de 40 m
    stats[k] = rows
    de = ndi.distance_transform_edt(np.isfinite(v)) * res          # distancia al borde del área coherente
    emp[k] = []
    for e0, e1 in zip(EDG[:-1], EDG[1:]):
        F = ok & (d < 300) & (de >= e0) & (de < e1); I = ok & (d >= 600) & (de >= e0) & (de < e1)
        emp[k].append([(m.sum() / 16, *(np.percentile(v[m], [25, 50, 75]) - vi)) for m in (F, I)])
    g = ok & (dg < 100)
    print(k, "interior", round(vi, 1), "grieta<100 m rel", round(np.median(v[g]) - vi, 1),
          [(r_[0], round(r_[2]), np.round(r_[3:], 1)) for r_ in rows])

# ---- mapa en coordenadas geográficas
gx0, gy0, gx1, gy1 = transform_bounds(5347, GEO, *ob)
rdg = 1 / 111320 * 1.5; Wg = int((gx1 - gx0) / (rdg * ASP)); Hg = int((gy1 - gy0) / rdg)
trg = Affine((gx1 - gx0) / Wg, 0, gx0, 0, -(gy1 - gy0) / Hg, gy1)
vg = rd(VS['todos'], crs=GEO, trf=trg, shape=(Hg, Wg)) - VI['todos']
lg = rd(MDE, rs=Resampling.average, crs=GEO, trf=trg, shape=(Hg, Wg)) > 40
with rasterio.open(ORTO) as r:
    orto = np.zeros((3, Hg, Wg), np.float32)
    for i in range(3): reproject(rasterio.band(r, i + 1), orto[i], dst_transform=trg, dst_crs=GEO, resampling=Resampling.average)
ext = [gx0, gx1, gy0, gy1]

fig = plt.figure(figsize=(16 * CM, 17 * CM))
a = fig.add_axes([0.075, 0.175, 0.40, 0.765]); b = fig.add_axes([0.61, 0.665, 0.33, 0.235]); c = fig.add_axes([0.61, 0.245, 0.33, 0.235])
a.imshow(np.clip(np.moveaxis(orto, 0, -1) / 255, 0, 1), extent=ext, aspect=ASP)
im = a.imshow(np.ma.masked_invalid(np.where(lg, vg, np.nan)), cmap='RdBu', vmin=-15, vmax=15, extent=ext,
              alpha=.85, interpolation='nearest', aspect=ASP)
HN = [pe.withStroke(linewidth=2.6, foreground='w')]; HG = [pe.withStroke(linewidth=3.6, foreground='k')]
ceja.to_crs(4326).plot(ax=a, color='k', lw=1.2, aspect=None, path_effects=HN)
gr5.to_crs(4326).plot(ax=a, color='#ffd400', lw=2.0, aspect=None, path_effects=HG)
a.set_aspect(ASP); a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
geo_axes(a, 0.5, dec=0, margen=0.08, margen_y=0.06, fs=FC)
fig.canvas.draw(); pa = a.get_position()
cax = fig.add_axes([pa.x0, pa.y0 - 0.055, pa.width, 0.016]); cb = fig.colorbar(im, cax=cax, orientation='horizontal')
cb.set_label("Velocidad relativa al interior, 2025–2026 (mm/año)", labelpad=2)
cb.ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:g}".replace("-", "−")))
fmt = FuncFormatter(lambda v, p: f"{v:g}".replace('.', ',').replace("-", "−"))
# b: por franja de distancia al frente
R = stats['todos']; mid = np.arange(len(R))
b.errorbar(mid, [r_[4] for r_ in R], yerr=[[r_[4] - r_[3] for r_ in R], [r_[5] - r_[4] for r_ in R]], fmt='o', color='k', capsize=3, ms=4.5, lw=1)
b.set_xticks(mid); b.set_xticklabels([f"{r_[0]}–{r_[1]}".replace("1200", "1.200") for r_ in R], rotation=30, ha='right', rotation_mode='anchor', fontsize=FC)
b.set_xlabel("Distancia al frente de 2013 (m)", labelpad=1)
for m_, r_ in zip(mid, R):
    b.text(m_, 1.02, f"{int(round(r_[2]))}", transform=b.get_xaxis_transform(), ha='center', va='bottom', fontsize=FC)
# c: emparejado por distancia al borde del área coherente
E = emp['todos']; mid2 = np.arange(len(E))
for j, (off, mk, col) in enumerate(((-0.12, 'o', 'k'), (0.12, 's', '0.55'))):
    b_med = [e[j][2] for e in E]
    c.errorbar(mid2 + off, b_med, yerr=[[e[j][2] - e[j][1] for e in E], [e[j][3] - e[j][2] for e in E]], fmt=mk, color=col, ecolor=col, capsize=3, ms=4.5, lw=1)
c.set_xticks(mid2); c.set_xticklabels([f"{e0}–{e1}" for e0, e1 in zip(EDG[:-1], EDG[1:])], fontsize=FC)
c.set_xlabel("Distancia al borde del área coherente (m)", labelpad=4)
for m_, e in zip(mid2, E):
    c.text(m_, 1.10, f"{int(round(e[0][0]))}", transform=c.get_xaxis_transform(), ha='center', va='bottom', fontsize=FC, color='k')
    c.text(m_, 1.02, f"{int(round(e[1][0]))}", transform=c.get_xaxis_transform(), ha='center', va='bottom', fontsize=FC, color='0.45')
for ax in (b, c):
    ax.axhline(0, color='0.5', lw=.6); ax.set_xlim(-0.6, len(ax.get_xticks()) - 0.4); ax.set_ylim(-20, 5)
    ax.yaxis.set_major_locator(mpl.ticker.MultipleLocator(5)); ax.yaxis.set_major_formatter(fmt)
    ax.text(-0.03, 1.02, "n", transform=ax.transAxes, ha='right', va='bottom', fontsize=FC, style='italic')
    ax.set_ylabel("Velocidad relativa (mm/año)", labelpad=2); ax.tick_params(labelsize=FC)
for l_, ax in (("a", a), ("b", b), ("c", c)):
    p_ = ax.get_position(); fig.text(p_.x0 - (0.07 if l_ == "a" else 0.095), p_.y1 + (0.005 if l_ == "a" else 0.045), l_, fontsize=13, fontweight='bold', va='bottom')
h = [Line2D([], [], color='k', marker='o', ls='none', ms=4.5), Line2D([], [], color='0.55', marker='s', ls='none', ms=4.5),
     Line2D([], [], color='k', lw=1.2, path_effects=HN), Line2D([], [], color='#ffd400', lw=2.0, path_effects=HG)]
l = ["A menos de 300 m del frente", "A más de 600 m del frente", "Frente de barranca de 2013", "Grieta relevada en 2018"]
fig.legend(h, l, loc='upper left', bbox_to_anchor=(0.535, 0.135), frameon=False, ncol=1, handlelength=1.8, labelspacing=0.3)
north_arrow(fig, 0.975, 0.915)
scale_bar_geo(fig, a, 1000, pa.x0, 0.025, "1 km")
fig.savefig("figs/Figura_15.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f12_v4.png", dpi=110)
