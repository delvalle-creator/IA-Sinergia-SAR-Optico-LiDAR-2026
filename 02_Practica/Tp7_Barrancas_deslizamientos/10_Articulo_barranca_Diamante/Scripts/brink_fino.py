# -*- coding: utf-8 -*-
"""Detección del frente con resolución sub-métrica: misma regla (cota 3 m por debajo de la mediana
de los primeros 30 m, sostenida 12 m), perfiles muestreados cada 0,1 m con interpolación bilineal
y cruce del umbral interpolado linealmente."""
from rutas import CAPAS, TABLAS
from brink import *
import pandas as pd
from pyproj import Transformer
from scipy.ndimage import map_coordinates
MDE = T7 + "02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"

def perfil(f, pts, shift=(0, 0)):
    with rasterio.open(f) as r:
        xs = pts[:, 0] - shift[0]; ys = pts[:, 1] - shift[1]
        if r.crs.to_epsg() != 5347:
            xs, ys = Transformer.from_crs(5347, r.crs, always_xy=True).transform(xs, ys)
        a = r.read(1).astype(float)
        if r.nodata is not None: a[a == r.nodata] = np.nan
        a[a < -100] = np.nan
        inv = ~r.transform
        c, rr = inv * (np.asarray(xs), np.asarray(ys))
        return map_coordinates(a, [rr - 0.5, c - 0.5], order=1, mode='constant', cval=np.nan)

def brink_fino(z, ds, drop=3.0, plateau_m=30, stay=12):
    n0 = int(round(plateau_m / ds)); ns = int(round(stay / ds))
    if np.isnan(z[:n0]).mean() > .3: return np.nan
    zp = np.nanmedian(z[:n0]); thr = zp - drop; below = z < thr
    for i in range(n0, len(z) - ns):
        if below[i] and np.all(below[i:i + ns] | np.isnan(z[i:i + ns])):
            if np.isfinite(z[i - 1]) and z[i - 1] != z[i]:
                f = (z[i - 1] - thr) / (z[i - 1] - z[i])
                return (i - 1 + f) * ds
            return i * ds
    return np.nan

if __name__ == "__main__":
    df = pd.read_csv(TABLAS + "frente_por_transecta.csv"); tl = gpd.read_file(CAPAS + "transectas_20m.gpkg").set_index('id')
    ds = 0.1; out = []
    for _, row in df[df.tramo == 'B_Cristo_Pescador'].iterrows():
        g = tl.loc[row.id].geometry; s = np.arange(0, g.length, ds)
        pts = np.array([g.interpolate(t).coords[0] for t in s])
        a = brink_fino(perfil(MDE, pts), ds); b = brink_fino(perfil(VANT, pts, (-1.5, 3.5)), ds)
        out.append(dict(id=row.id, s2013=row.s2013, s2013f=a, s2018=row.s2018, s2018f=b))
    o = pd.DataFrame(out); o['retf'] = o.s2013f - o.s2018f
    print(o.round(2).to_string())
