# -*- coding: utf-8 -*-
"""Serie temporal NISAR L2 GUNW (banda L, HH, ascendente, órbita 089, cuadro 162) sobre Diamante a 20 m.
Usa el interferograma envuelto de 20 m de cada par consecutivo de 12 o 24 días (20/06 al 05/12/2026), con la pantalla
ionosférica (80 m, interpolada) restada, referido a la media compleja del nivel aterrazado entre 600 y 1.200 m del
frente de 2013. Como la deformación relativa en 12 días es mucho menor que lambda/4 (6 cm), la fase relativa no
necesita desenrollado. Signo (convención ISCE: ref * conj(sec), ref anterior): fase positiva = alejamiento del
satélite; se informa d_LOS = -lambda/(4 pi) * fase, positivo hacia el satélite."""
from rutas import RAIZ, CAPAS
import glob, re, json, numpy as np, pandas as pd, geopandas as gpd, shapely, rasterio
from rasterio.warp import reproject, Resampling
from affine import Affine
from scipy.interpolate import RegularGridInterpolator
from scipy import ndimage
R = RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_NISAR_GUNW_asc/recortes/"
B = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
MDE = RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"
F = sorted(glob.glob(R + "*_Diamante.npz"))
pares = [f for f in F if "_004_" not in f]; largo = [f for f in F if "_004_" in f]
d0 = np.load(pares[0]); xw, yw = d0["xw"], d0["yw"]; wl = float(d0["wavelength"])
H, W = len(yw), len(xw); res = float(xw[1]-xw[0])
tr = Affine(res, 0, xw[0]-res/2, 0, yw[1]-yw[0], yw[0]-(yw[1]-yw[0])/2)
z = np.full((H, W), np.nan, np.float32)
with rasterio.open(MDE) as r:
    reproject(rasterio.band(r, 1), z, dst_transform=tr, dst_crs="EPSG:32720", resampling=Resampling.average, src_nodata=r.nodata, dst_nodata=np.nan)
X, Y = np.meshgrid(xw, yw); P = shapely.points(X.ravel(), Y.ravel())
front = gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(32720).geometry.union_all()
dfr = shapely.distance(P, front).reshape(H, W)
tb = B + "04_Tablas_de_trabajo/"
cd = gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(32720)
ctl = gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(32720)
est = gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(32720)
gr = gpd.read_file(CAPAS + "grieta_2018.gpkg").to_crs(32720)
from rasterio.features import geometry_mask
mk = lambda g: ~geometry_mask(list(g.geometry), (H, W), tr)
sc = mk(cd[cd.tipo == 'cicatriz']); dep = mk(cd[cd.tipo != 'cicatriz'])
ring = mk(gpd.GeoSeries([cd[cd.tipo == 'cicatriz'].union_all().buffer(30)], crs=32720)) & ~sc
esc = mk(ctl) & ~sc & ~dep; estm = mk(est)
dgr = shapely.distance(P, gr.geometry.union_all()).reshape(H, W)
fechas = []; fases = []; cohs = []
for f in pares:
    d = np.load(f); zc = d["ifg20"].astype(np.complex64)
    io = RegularGridInterpolator((d["yu"][::-1], d["xu"]), d["iono"][::-1].astype(float), bounds_error=False, fill_value=np.nan)
    ion = io(np.c_[Y.ravel(), X.ravel()]).reshape(H, W); ion = np.where(np.isfinite(ion), ion, 0)
    zc = zc * np.exp(-1j*ion); fechas.append((str(d["ref"]), str(d["sec"]))); cohs.append(d["coh20"].astype(float))
    fases.append(zc)
coh = np.mean(cohs, 0)
land = (z > 15) & np.isfinite(z)
refm = land & (dfr >= 600) & (dfr < 1200) & (coh >= 0.3)
fin_ = np.all([np.isfinite(x) for x in fases],0); refm &= fin_; land = land & fin_; print('sin dato',(~fin_).sum())
ph = []
for zc in fases:
    zr = np.nansum(zc[refm] / np.maximum(np.abs(zc[refm]), 1e-6)); ph.append(np.angle(zc * np.conj(zr)))
ph = np.array(ph)
k = -wl/(4*np.pi)*1000  # mm, + hacia el satélite
cum = np.concatenate([np.zeros((1, H, W)), np.cumsum(ph*k, 0)])
t = pd.to_datetime([fechas[0][0]] + [s for _, s in fechas]); ty = (t - t[0]).days.values/365.25
A = np.c_[ty, np.ones_like(ty)]; coef = np.linalg.pinv(A) @ cum.reshape(len(ty), -1).astype(float)
vel = coef[0].reshape(H, W)  # mm/año LOS
ok = land & (coh >= 0.3)
vi = np.median(vel[refm])
np.savez_compressed("nisar_serie_20m.npz", vel=vel, coh=coh, cum=cum, dias=(t - t[0]).days.values, xw=xw, yw=yw, z=z, dfr=dfr,
                    sc=sc, dep=dep, ring=ring, esc=esc, est=estm, dgr=dgr, ok=ok, refm=refm)
out = {}
def resumen(nombre, m):
    m = m & ok; v = vel[m]
    if m.sum() == 0: return
    serie = [float(np.median(cum[i][m])) for i in range(len(ty))]
    out[nombre] = dict(n=int(m.sum()), coh=round(float(np.median(coh[m])), 2), v_med=round(float(np.median(v)), 1),
                       p25=round(float(np.percentile(v, 25)), 1), p75=round(float(np.percentile(v, 75)), 1), acum_mm=round(serie[-1], 1))
for nm_, m in [("cicatriz 2018", sc), ("anillo 30 m", ring), ("depósito", dep), ("escarpa de control", esc), ("nivel aterrazado estable", estm),
               ("grieta 2018 <100 m", dgr < 100), ("frente 0-150 m", (dfr < 150)), ("frente 150-300 m", (dfr >= 150) & (dfr < 300)),
               ("300-600 m", (dfr >= 300) & (dfr < 600)), ("interior 600-1200 m", refm)]:
    resumen(nm_, m & land)
print("lambda", round(wl, 4), "dias", (t - t[0]).days.values.tolist())
print(pd.DataFrame(out).T.to_string())
# ruido: dispersión de la velocidad en el interior
print("desvío robusto interior", round(1.4826*np.median(np.abs(vel[refm]-vi)), 1))
json.dump(out, open("nisar_resumen.json", "w"), ensure_ascii=False, indent=1)
# --- par largo 004 (04/11/2025-15/01/2026) como control independiente
d4 = np.load(largo[0]); zc = d4["ifg20"].astype(np.complex64)
io = RegularGridInterpolator((d4["yu"][::-1], d4["xu"]), d4["iono"][::-1].astype(float), bounds_error=False, fill_value=np.nan)
ion = io(np.c_[Y.ravel(), X.ravel()]).reshape(H, W); zc = zc*np.exp(-1j*np.where(np.isfinite(ion), ion, 0))
zr = np.nansum(zc[refm]/np.maximum(np.abs(zc[refm]), 1e-6)); p4 = np.angle(zc*np.conj(zr))*k
p4 = p4 - np.median(p4[refm]); c4 = d4["coh20"]
dias4 = (pd.to_datetime(str(d4["sec"])) - pd.to_datetime(str(d4["ref"]))).days
for nm_, m in [("cicatriz", sc), ("anillo", ring), ("escarpa", esc), ("interior", refm)]:
    m = m & land & (c4 >= 0.2)
    print("par 004", nm_, int(m.sum()), "coh %.2f" % np.median(c4[m]), "LOS %.1f mm en %d días (%.0f mm/año)" % (np.median(p4[m]), dias4, np.median(p4[m])/dias4*365.25))
np.save("par004_los_mm.npy", p4)

print("=== por par (mm, relativo a la mediana del interior)")
k2=ph*k; k2=k2-np.median(k2[:,refm],axis=1)[:,None,None]; dd=np.diff((t-t[0]).days.values)
for i,(a_,b_) in enumerate(fechas): print(a_,b_,dd[i],"cic %.1f anillo %.1f esc %.1f f150 %.1f | coh cic %.2f esc %.2f"%(*[np.median(k2[i][m&ok]) for m in (sc,ring,esc,dfr<150)],np.median(cohs[i][sc&ok]),np.median(cohs[i][esc&ok])))
c12=dd==12; rng=np.random.default_rng(1)
for nom,sel in (("todos",np.ones(12,bool)),("sin 24 d",c12)):
    A_=k2[sel].sum(0); d_=dd[sel].sum(); print(nom,"dias",d_,{n:round(float(np.median(A_[m&ok])),1) for n,m in (("cic",sc),("anillo",ring),("esc",esc),("f150",dfr<150),("int",refm))},"4px cic",np.round(A_[sc&ok],1), "mm/dia cic",round(float(np.median(A_[sc&ok]))/d_,3))
    e=A_[esc&ok]; n4=int((sc&ok).sum()); rr=np.median(e[rng.integers(0,e.size,(20000,n4))],axis=1); print("  p escarpa", (rr<=np.median(A_[sc&ok])).mean(), "n",n4)
    an=A_[ring&ok]; rr=np.median(an[rng.integers(0,an.size,(20000,n4))],axis=1); print("  p anillo",(rr<=np.median(A_[sc&ok])).mean())
fin=k2[4:];
