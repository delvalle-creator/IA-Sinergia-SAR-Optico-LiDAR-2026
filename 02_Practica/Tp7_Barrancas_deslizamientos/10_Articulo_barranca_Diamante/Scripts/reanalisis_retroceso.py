# -*- coding: utf-8 -*-
"""Reanálisis del retroceso del frente 2013–2018 en el tramo del Cristo Pescador.
1) Terreno 2018: filtro morfológico progresivo (apertura) sobre el MDS del VANT (0,5 m) para quitar
   árboles y casas; la apertura conserva el borde de un nivel aterrazado más ancho que la ventana.
2) El terreno 2018 se promedia a la grilla del MDE IGN de 5 m (misma resolución que 2013).
3) Frente: regla de 3 m bajo la mediana de los primeros 30 m, sostenida 12 m, sobre perfiles cada 0,1 m
   con interpolación bilineal y cruce del umbral interpolado.
4) Sensibilidad: ventana del filtro y umbral de caída."""
from rutas import CAPAS, TABLAS
from brink_fino import *
from scipy import ndimage as ndi
from scipy.stats import mannwhitneyu
from rasterio.warp import reproject, Resampling
import itertools, json

def terreno_vant(win_m, dh=0.5, res=0.5):
    with rasterio.open(VANT) as r:
        z = r.read(1).astype(float); tr = r.transform; crs = r.crs
    z[z < -100] = np.nan
    fill = np.where(np.isfinite(z), z, np.nanmax(z) + 50)       # sin dato: alto, no entra al mínimo
    g = fill.copy()
    for w in [w for w in (2, 4, 6, 8, 10, 12, 14, 16) if w <= win_m]:
        k = int(round(w / res)) | 1
        yy, xx = np.ogrid[-(k // 2):k // 2 + 1, -(k // 2):k // 2 + 1]
        fp = (xx ** 2 + yy ** 2) <= (k // 2) ** 2
        op = ndi.grey_opening(g, footprint=fp)
        g = np.where(g - op > dh, op, g)        # sólo se reemplaza lo que sobresale (vegetación, casas)
    g[~np.isfinite(z)] = np.nan
    return g, tr, crs

def a_5m(g, tr, crs):
    with rasterio.open(MDE) as m:
        dst = np.full((m.height, m.width), np.nan, np.float32)
        reproject(g.astype(np.float32), dst, src_transform=tr, src_crs=crs, dst_transform=m.transform, dst_crs=m.crs,
                  resampling=Resampling.average, src_nodata=np.nan, dst_nodata=np.nan)
        prof = m.profile
    prof.update(dtype='float32', nodata=np.nan, count=1)
    return dst, prof

def correr(win_m, drop, guardar=False):
    g, tr, crs = terreno_vant(win_m)
    g5, prof = a_5m(g, tr, crs)
    f = f"terreno_VANT2018_w{win_m}_5m.tif"
    with rasterio.open(f, 'w', **prof) as d: d.write(g5, 1)
    df = pd.read_csv(TABLAS + "frente_por_transecta.csv"); tl = gpd.read_file(CAPAS + "transectas_20m.gpkg").set_index('id')
    B = df[(df.tramo == 'B_Cristo_Pescador') & df.acept2013].copy()
    ds = 0.1; r13, r18 = [], []
    for _, row in B.iterrows():
        geom = tl.loc[row.id].geometry; s = np.arange(0, geom.length, ds)
        pts = np.array([geom.interpolate(t).coords[0] for t in s])
        r13.append(brink_fino(perfil(MDE, pts), ds, drop=drop))
        # el MDS original está corrido +1,5 m E y −3,5 m N respecto del MDE 2013: se aplica el mismo corrimiento
        r18.append(brink_fino(perfil(f, pts, (-1.5, 3.5)), ds, drop=drop))
    B['s2013f'] = r13; B['s2018f'] = r18
    # 2013: se conserva la posición revisada sobre la ortofoto; el valor fino sólo si coincide (±2 m)
    B['s2013u'] = np.where(np.abs(B.s2013f - B.s2013) <= 2, B.s2013f, B.s2013)
    B['retf'] = B.s2013u - B.s2018f
    return B

if __name__ == "__main__":
    res = {}
    for w, drop in itertools.product((6, 10, 14), (2.0, 3.0, 4.0)):
        B = correr(w, drop); v = B.dropna(subset=['retf'])
        c = v[v.cic.astype(bool)].retf; k = v[~v.cic.astype(bool)].retf
        nm = 1.4826 * np.median(np.abs(k - np.median(k)))
        p = mannwhitneyu(c, k, alternative='greater').pvalue
        res[(w, drop)] = (len(c), len(k), np.median(c), c.mean(), c.min(), c.max(), np.median(k), nm, 1.96 * nm, (c > np.median(k) + 1.96 * nm).sum(), p)
        print(w, drop, " cic n=%d ctl n=%d | cic med %.2f media %.2f rango %.2f..%.2f | ctl med %.2f NMAD %.2f lim %.2f | sobre lim %d | p %.4f" % res[(w, drop)])
        if (w, drop) == (10, 3.0): B.to_csv("retroceso_reanalisis_w10_d3.csv", index=False)
