# -*- coding: utf-8 -*-
"""Representaciones vectoriales AlphaEarth 2017-2025 en la barranca de Diamante: ACP y cambio interanual.
Mascara: se excluye todo pixel con frecuencia de agua Sentinel-2 >= 0,2 en cualquier anio 2017-2026, en manchas de al menos 0,5 ha (s2_frec_agua.npz,
misma grilla EPSG:32720 de 10 m) y todo pixel sin dato en algun anio.
ACP: 10 componentes ajustados con 20.000 pixeles de tierra firme por anio (9 anios juntos).
Separacion por zona: (mediana de la zona - mediana de la escarpa de control) / rango intercuartil de la escarpa.
Cambio interanual: 1 - similitud coseno entre anios consecutivos; razon = mediana de la zona / mediana de la escarpa de control;
prueba de Mann-Whitney unilateral (zona > escarpa).
Salidas: aef_pca_sep.csv, aef_cambio_interanual.csv, aef_cambio_razon.csv."""
from rutas import RAIZ, CAPAS
# El codigo corrido esta en el cuaderno de la sesion (celdas "ACP de AlphaEarth 2017-2025..." y "Mapas del cambio interanual...").
import numpy as np, rasterio, geopandas as gpd, pandas as pd
from rasterio.features import geometry_mask
from sklearn.decomposition import PCA
from scipy.stats import mannwhitneyu
E = RAIZ + "02_Practica/00_COMUN/08_Originales_crudos/EMBEDDINGS/E1_DIAMANTE_BARRANCA/"
T7 = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/04_Tablas_de_trabajo/"
def deq(q):
    q = q.astype('f4'); m = (q == -128); v = np.sign(q) * (np.abs(q) / 127.5) ** 2; v[m] = np.nan; return v
Y = list(range(2017, 2026)); EM = {}
for y in Y:
    with rasterio.open(E + f"AEF_E1_DIAMANTE_BARRANCA_{y}.tif") as r:
        EM[y] = deq(r.read())[:, :1358, :]; T = r.transform; crs = r.crs
w = np.load("s2_frec_agua.npz"); agua = np.zeros((1358, 1304), bool)
for y in range(2017, 2027): agua |= w[f"f{y}"] >= 0.2
from scipy import ndimage
lab, _n = ndimage.label(agua); _sz = np.bincount(lab.ravel()); _k = _sz >= 50; _k[0] = False
agua = _k[lab]  # manchas de agua de al menos 0,5 ha (50 pixeles); se descartan las sombras urbanas aisladas
ok = ~agua
for y in Y: ok &= np.isfinite(EM[y]).all(0)
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(crs)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(crs)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(crs)
sh = (1358, 1304); mk = lambda g: ~geometry_mask(g.geometry, sh, T)
cic = mk(cd[cd.tipo == 'cicatriz']); dep = mk(cd[cd.tipo == 'deposito'])
ring = mk(gpd.GeoDataFrame(geometry=[cd[cd.tipo == 'cicatriz'].buffer(30).union_all().difference(cd[cd.tipo == 'cicatriz'].union_all())], crs=crs))
Z = {"Cicatriz": cic & ok, "Depósito": dep & ok, "Anillo de 30 m": ring & ok & ~dep,
     "Escarpa de control": mk(ctl) & ~cic & ~dep & ok, "Nivel aterrazado": mk(est) & ok}
rng = np.random.default_rng(0); idx = np.flatnonzero(ok.ravel())
pca = PCA(10).fit(np.vstack([EM[y].reshape(64, -1)[:, rng.choice(idx, 20000, replace=False)].T for y in Y]))
rows = []
for y in Y:
    P = np.full((10,) + sh, np.nan, 'f4'); P[:, ok] = pca.transform(EM[y][:, ok].T).T
    for k in range(10):
        c = P[k][Z["Escarpa de control"]]; iqr = np.subtract(*np.percentile(c, [75, 25]))
        for zk in ("Cicatriz", "Depósito", "Anillo de 30 m", "Nivel aterrazado"):
            rows.append(dict(anio=y, cp=k + 1, zona=zk, sep=(np.median(P[k][Z[zk]]) - np.median(c)) / iqr))
pd.DataFrame(rows).to_csv("aef_pca_sep.csv", index=False)
dcos = lambda a, b: 1 - (a * b).sum(0) / (np.linalg.norm(a, axis=0) * np.linalg.norm(b, axis=0))
ch, ra = [], []
for y0, y1 in zip(Y[:-1], Y[1:]):
    d = dcos(EM[y0], EM[y1]); d[~ok] = np.nan; esc = d[Z["Escarpa de control"]]; ref = np.median(esc)
    ch.append({"par": f"{y0}–{y1}", **{zk: float(np.median(d[m])) for zk, m in Z.items()}})
    for zk in ("Cicatriz", "Anillo de 30 m", "Depósito"):
        v = d[Z[zk]]; ra.append(dict(par=f"{y0}–{y1}", zona=zk, razon=np.median(v) / ref, p=mannwhitneyu(v, esc, alternative='greater').pvalue))
pd.DataFrame(ch).round(3).to_csv("aef_cambio_interanual.csv", index=False)
pd.DataFrame(ra).to_csv("aef_cambio_razon.csv", index=False)

np.savez_compressed("aef_mascara.npz", ok=ok, **{"Z_" + k: v for k, v in Z.items()})
