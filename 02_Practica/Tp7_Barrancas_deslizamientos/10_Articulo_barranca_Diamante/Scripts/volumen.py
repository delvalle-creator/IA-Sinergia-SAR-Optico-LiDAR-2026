# -*- coding: utf-8 -*-
"""Cambio de cota y volumen 2013–2018 con el MDS crudo y con el terreno filtrado (ventana 10 m)."""
from rutas import CAPAS
from reanalisis_retroceso import *
from affine import Affine
from rasterio.features import geometry_mask
BB = (5438346, 6451900, 5439330, 6453314); RES = 5
T_ = Affine(RES, 0, BB[0], 0, -RES, BB[3]); H = int((BB[3] - BB[1]) / RES); W = int((BB[2] - BB[0]) / RES)
def a_grilla(a, tr, crs, rs):
    o = np.full((H, W), np.nan, np.float32)
    reproject(a.astype(np.float32), o, src_transform=tr, src_crs=crs, dst_transform=T_, dst_crs="EPSG:5347", resampling=rs, src_nodata=np.nan, dst_nodata=np.nan)
    return o
with rasterio.open(MDE) as r:
    a = r.read(1).astype(float); a[a < -100] = np.nan; m13 = a_grilla(a, r.transform, r.crs, Resampling.bilinear)
with rasterio.open(VANT) as r:
    z = r.read(1).astype(float); trv = r.transform; crs = r.crs
z[z < -100] = np.nan
trs = Affine(trv.a, trv.b, trv.c - 1.5, trv.d, trv.e, trv.f + 3.5)
g, _, _ = terreno_vant(10)
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
def vals(dz, geom):
    m = ~geometry_mask(list(geom), dz.shape, T_); v = dz[m]; return v[np.isfinite(v)]
out = {}
for nm, arr in [("crudo", z), ("filtrado", g)]:
    dz = a_grilla(arr, trs, crs, Resampling.average) - m13
    b = np.median(vals(dz, est.geometry)); dz = dz - b
    sc = vals(dz, cd[cd.tipo == 'cicatriz'].geometry); de = vals(dz, cd[cd.tipo == 'deposito'].geometry); c = vals(dz, ctl.geometry)
    out[nm] = dz
    print(f"{nm}: sesgo {b:.2f} | cicatriz n={len(sc)} media {sc.mean():.2f} vol {sc.sum()*25:.0f} | depósito n={len(de)} media {de.mean():.2f} vol {de.sum()*25:.0f} | control med {np.median(c):.2f} NMAD {1.4826*np.median(np.abs(c-np.median(c))):.2f}")
print("áreas", cd.area.round(0).tolist(), cd.tipo.tolist())

# ---- Tabla 5: para los dos terrenos
def nmad(v): return 1.4826 * np.median(np.abs(v - np.median(v)))
A = RES * RES
for nm, dz in out.items():
    st = vals(dz, est.geometry); s_st = nmad(st)
    c = vals(dz, ctl.geometry); thr = 2 * nmad(c)
    print(f"\n{nm}: σ zona estable {s_st:.2f} m | umbral 2 desvíos control {thr:.2f} m")
    for k, g_, sg_ in (("Cicatriz", cd[cd.tipo == 'cicatriz'].geometry, -1), ("Depósito", cd[cd.tipo == 'deposito'].geometry, +1), ("Control", ctl.geometry, -1)):
        v = vals(dz, g_); n = len(v)
        det = v[np.abs(v) > thr].sum() * A
        esp = 100 * (sg_ * v > thr).mean(); con = 100 * (-sg_ * v > thr).mean()
        print(f"  {k}: área {n*A:.0f} m² | cambio medio {v.mean():+.2f} | vol {v.sum()*A:+.0f} | detectable {det:+.0f} ± {1.96*s_st*A*np.sqrt(n):.0f} | común ± {s_st*A*n:.0f} | píxeles {esp:.0f} / {con:.0f}")

# ---- incertidumbre con el desvío robusto de la escarpa de control (misma pendiente y cobertura que la cicatriz)
dz = out["filtrado"]; c = vals(dz, ctl.geometry); s_c = nmad(c)
print(f"\nσ escarpa de control (terreno filtrado) {s_c:.3f} m")
for k, g_ in (("Cicatriz", cd[cd.tipo == 'cicatriz'].geometry), ("Depósito", cd[cd.tipo == 'deposito'].geometry)):
    v = vals(dz, g_); n = len(v)
    print(f"  {k}: n {n} | ± indep {1.96*s_c*A*np.sqrt(n):.0f} | común {s_c*A*n:.0f} | depósito/cicatriz")
v1 = vals(dz, cd[cd.tipo == 'cicatriz'].geometry).sum(); v2 = vals(dz, cd[cd.tipo == 'deposito'].geometry).sum()
print("fracción depósito/cicatriz", v2 / -v1)
