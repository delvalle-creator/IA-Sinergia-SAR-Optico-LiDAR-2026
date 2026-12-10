# -*- coding: utf-8 -*-
from rutas import RAIZ, CAPAS, TABLAS
import matplotlib as mpl
import matplotlib.patches
# -*- coding: utf-8 -*-
"""Figura 19: cambio interanual de las representaciones vectoriales AlphaEarth (coordenadas geográficas).
Mapas: 1 - similitud coseno entre años consecutivos, dividido por la mediana de la escarpa de control del par.
Máscara por par: se excluye el agua (frecuencia Sentinel-2 >= 0,2 en manchas de al menos 0,5 ha) de cualquiera de
los dos años del par; así la isla emergida aparece en 2021-2022 y 2024-2025. El panel d usa aef_cambio_razon.csv
(aef_serie_2017_2025.py, máscara de toda la serie)."""
from geo_utils import *
import pandas as pd, matplotlib.patheffects as pe, matplotlib.patches as mpa
from matplotlib.lines import Line2D
from rasterio.features import geometry_mask
from scipy import ndimage
FS, FC = 10, 9
mpl.rcParams.update({'font.size': FS, 'legend.fontsize': FS, 'xtick.labelsize': FC, 'ytick.labelsize': FC, 'axes.labelsize': FS})
E = RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/EMBEDDINGS/E1_DIAMANTE_BARRANCA/"
A = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_S2_isla/_agua/"
DAT = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/v3_SAR_multibanda/Datos/"
sh = (1358, 1304); n = sh[0] * sh[1]; Te = Affine(10, 0, 716010, 0, -10, 6455610)
def deq(q):
    q = q.astype('f4'); m = (q == -128); v = np.sign(q) * (np.abs(q) / 127.5) ** 2; v[m] = np.nan; return v
def emb(y):
    with rasterio.open(E + f"AEF_E1_DIAMANTE_BARRANCA_{y}.tif") as r: return deq(r.read())[:, :1358, :]
def agua(y):
    q = np.load(A + f"agua_{y}.npz")
    ag = np.unpackbits(q["agua"], axis=1)[:, :n].reshape(-1, *sh).astype(bool); va = np.unpackbits(q["validos"], axis=1)[:, :n].reshape(-1, *sh).astype(bool)
    k = va.mean((1, 2)) > 0.8; f = ag[k].sum(0) / np.maximum(va[k].sum(0), 1)
    lab, _ = ndimage.label(f >= 0.2); sz = np.bincount(lab.ravel()); kk = sz >= 50; kk[0] = False
    return kk[lab]
T7t = T7 + "04_Tablas_de_trabajo/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(32720)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(32720)
mk = lambda g: ~geometry_mask(g.geometry, sh, Te)
zesc = mk(ctl) & ~mk(cd)
dcos = lambda a, b: 1 - (a * b).sum(0) / (np.linalg.norm(a, axis=0) * np.linalg.norm(b, axis=0))
# ventana: centrada al oeste de la cicatriz para incluir la isla
c5 = cd.to_crs(5347); x0, y0, x1, y1 = c5.total_bounds; cx, cy = (x0 + x1) / 2 - 400, (y0 + y1) / 2 + 50; h = 950
gx0, gy0, gx1, gy1 = transform_bounds(5347, GEO, cx - h, cy - h, cx + h, cy + h)
rdg = 2 / 111320; Wg = int((gx1 - gx0) / (rdg * ASP)); Hg = int((gy1 - gy0) / rdg)
trg = Affine((gx1 - gx0) / Wg, 0, gx0, 0, -(gy1 - gy0) / Hg, gy1)
PARES = ((2018, 2019), (2021, 2022), (2024, 2025)); W_ = {y: agua(y) for y in sorted({y for p in PARES for y in p})}
mapas = []
for ya, yb in PARES:
    ea, eb = emb(ya), emb(yb); d = dcos(ea, eb)
    ok = ~W_[ya] & ~W_[yb] & np.isfinite(d)
    ref = np.nanmedian(d[zesc & ok]); r_ = np.where(ok, d / ref, np.nan).astype('f4')
    o = np.full((Hg, Wg), np.nan, 'f4')
    reproject(r_, o, src_transform=Te, src_crs="EPSG:32720", dst_transform=trg, dst_crs=GEO, resampling=Resampling.nearest, src_nodata=np.nan, dst_nodata=np.nan)
    mapas.append(o); print(ya, yb, "ref escarpa", round(float(ref), 4))
ext = [gx0, gx1, gy0, gy1]
SC, SCTL = '#ff7f00', '#ffd400'; HK = [pe.withStroke(linewidth=2.8, foreground='k')]
cm_ = plt.get_cmap('Blues').copy(); cm_.set_bad('0.80')
fig = plt.figure(figsize=(16 * CM, 13.2 * CM))
axs = [fig.add_axes([0.085 + i * 0.275, 0.50, 0.255, 0.34]) for i in range(3)]
for i, (a, m, (ya, yb)) in enumerate(zip(axs, mapas, PARES)):
    im = a.imshow(m, extent=ext, cmap=cm_, vmin=0, vmax=4, interpolation='nearest', aspect=ASP)
    ctl.to_crs(4326).plot(ax=a, facecolor=SCTL, edgecolor='k', lw=0.35, aspect=None)
    cd[cd.tipo == 'cicatriz'].to_crs(4326).boundary.plot(ax=a, color=SC, lw=1.5, aspect=None, path_effects=HK)
    a.set_aspect(ASP); a.set_xlim(gx0, gx1); a.set_ylim(gy0, gy1)
    geo_axes(a, 0.5, dec=0, margen=0.08, margen_y=0.08, fs=FC, ylabels=(i == 0))
    a.set_title(f"{ya}–{yb}", fontsize=FS, pad=4)
fig.canvas.draw()
for l_, a in zip("abc", axs):
    p_ = a.get_position(); fig.text(p_.x0 - (0.07 if l_ == "a" else 0.012), p_.y1 + 0.012, l_, fontsize=13, fontweight='bold', va='bottom')
p2 = axs[2].get_position()
cb = fig.colorbar(im, cax=fig.add_axes([p2.x1 + 0.012, p2.y0 + 0.02, 0.013, p2.height - 0.04])); cb.set_label("Cambio / escarpa de control", fontsize=9)
north_arrow(fig, 0.975, p2.y1 + 0.035)
scale_bar_geo(fig, axs[2], 500, 0.62, p2.y0 - 0.085, "500 m")
# ---- panel d
R = pd.read_csv(TABLAS + "aef_cambio_razon.csv")
b = fig.add_axes([0.10, 0.10, 0.50, 0.28])
pares = list(dict.fromkeys(R.par)); xs = np.arange(len(pares))
est = {"Cicatriz": (SC, 'o', '-', "Cicatriz"), "Anillo de 30 m": ('0.35', 's', '--', "Anillo de 30 m"), "Depósito": ('#1b9e77', '^', ':', "Depósito al pie")}
for zk, (c, mk_, ls, lab) in est.items():
    v = R[R.zona == zk].set_index("par").loc[pares, "razon"].values
    b.plot(xs, v, color=c, marker=mk_, ms=4, lw=1.1, ls=ls, label=lab, mec='k' if zk == "Cicatriz" else c, mew=0.5)
b.axhline(1, color='0.5', lw=0.6)
for k in (1, 4, 7): b.axvspan(k - 0.35, k + 0.35, color='#fdf1c7', lw=0, zorder=0)
for k, t in ((1, "Evento\nde 2018"), (4, "Reactivación\nde 2022"), (7, "Grieta\nde 2025")): b.text(k, 3.05, t, ha='center', va='top', fontsize=FC)
b.set_xticks(xs); b.set_xticklabels([p.replace("–", "–\n") for p in pares])
b.set_ylim(0.6, 3.1); b.set_ylabel("Cambio / escarpa de control", fontsize=9)
b.yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:.1f}".replace('.', ',')))
for s_ in ('top', 'right'): b.spines[s_].set_visible(False)
pb = b.get_position(); fig.text(pb.x0 - 0.085, pb.y1 + 0.02, "d", fontsize=13, fontweight='bold', va='bottom')
h1, l1 = b.get_legend_handles_labels()
h1 += [mpl.patches.Patch(facecolor='#ffd400', edgecolor='k', lw=0.35), mpa.Patch(facecolor='0.80')]
l1 += ["Escarpa de control (en a–c)", "Agua en alguno de los\ndos años (en a–c)"]
fig.legend(h1, l1, loc='upper left', bbox_to_anchor=(0.635, 0.39), frameon=False, labelspacing=0.55)
fig.savefig("figs/Figura_19.tif", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
fig.savefig("figs/f15_v4.png", dpi=110)
