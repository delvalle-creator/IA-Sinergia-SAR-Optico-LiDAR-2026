# -*- coding: utf-8 -*-
"""Control del MDE IGN 5 m (2013, SRVN16) con GEDI L2A (disparos válidos, cota del suelo).
La cota elipsoidal se pasa a SRVN16 con la ondulación GEOIDE-Ar16, ajustada como plano lat/lon a partir de los
segmentos ICESat-2 ATL08 del área (residuo < 4 mm). Diferencia = GEDI (SRVN16) - IGN 5 m en el centro del disparo.
Uso: python gedi_control_mde.py <GEDI.csv> <E1_control_mde_icesat2_segmentos.csv> <IGN_MDE_5m.tif> <salida.csv>"""
import sys, numpy as np, pandas as pd, rasterio
from rasterio.warp import transform
g = pd.read_csv(sys.argv[1]); s = pd.read_csv(sys.argv[2])
A = np.c_[np.ones(len(s)), s.lat, s.lon]; ok = s.N_ar16.notna(); c, *_ = np.linalg.lstsq(A[ok], s.N_ar16[ok], rcond=None)
g['N_ar16'] = c[0] + c[1]*g.lat + c[2]*g.lon; g['h_srvn16'] = g.elev_suelo_elips - g.N_ar16
with rasterio.open(sys.argv[3]) as r:
    xs, ys = transform('EPSG:4326', r.crs, g.lon.tolist(), g.lat.tolist())
    v = np.array([x[0] for x in r.sample(list(zip(xs, ys)))], float); v[v < -100] = np.nan
g['ign'] = v; g['d'] = g.h_srvn16 - g.ign
m = g.valido_L2A & g.d.notna(); d = g.d[m]
nmad = 1.4826*np.median(np.abs(d - d.median()))
print('GEDI - IGN 5 m: n=%d mediana %.2f media %.2f NMAD %.2f' % (len(d), d.median(), d.mean(), nmad))
g[m].to_csv(sys.argv[4], index=False)
