# -*- coding: utf-8 -*-
"""SAOCOM-1B del 22/09/2026: geocodificación, inversión de relieve, sombra y polarimetría (H, A, alfa) por zona; representaciones vectoriales AlphaEarth 2018 y 2025 por zona (Tabla 6)."""
from rutas import RAIZ, CAPAS
import numpy as np, json, rasterio, geopandas as gpd, pandas as pd
from pyproj import Transformer
from scipy.ndimage import uniform_filter, map_coordinates
B=RAIZ
SD=B+"03_Trabajos_futuros/Manuscrito_INSUGEO/Datos_SAOCOM_20260922/"
T7=B+"02_Practica/Tp7_Barrancas_deslizamientos/"
S={p:np.load(SD+f"slc_{p}_crop.npy") for p in ['hh','hv','vh','vv']}
c=json.load(open(SD+"crop.json")); g=np.load(SD+"gcp.npy")
col,row,lon,lat=g[:,0],g[:,1],g[:,3],g[:,4]
sel=(np.abs(lon+60.64)<0.25)&(np.abs(lat+32.065)<0.25)
tr=Transformer.from_crs(4326,5347,always_xy=True)
X,Y=tr.transform(lon[sel],lat[sel])
x0,y0=X.mean(),Y.mean()
def des(x,y):
    u,v=(x-x0)/1e4,(y-y0)/1e4
    return np.c_[np.ones_like(u),u,v,u*u,v*v,u*v,u**3,v**3,u*u*v,u*v*v]
cc=np.linalg.lstsq(des(X,Y),col[sel],rcond=None)[0]; rc=np.linalg.lstsq(des(X,Y),row[sel],rcond=None)[0]
res_c=des(X,Y)@cc-col[sel]; res_r=des(X,Y)@rc-row[sel]
print("ajuste GCP rms col/row",np.sqrt((res_c**2).mean()).round(3),np.sqrt((res_r**2).mean()).round(3), "n",sel.sum())
# range direction on ground: gradient of col wrt x,y
xc,yc=5438700,6452700
e=1.0
dcx=(des(np.array([xc+e]),np.array([yc]))@cc-des(np.array([xc]),np.array([yc]))@cc)[0]
dcy=(des(np.array([xc]),np.array([yc+e]))@cc-des(np.array([xc]),np.array([yc]))@cc)[0]
gr=np.array([dcx,dcy]); pix_gr=1/np.linalg.norm(gr); ur=gr/np.linalg.norm(gr)  # unit vector of increasing range (away from sensor)
print("espaciado rango-terreno m",round(pix_gr,2),"dirección de rango creciente (azimut°)",round(np.degrees(np.arctan2(ur[0],ur[1]))%360,1))
# incidence from idm sampled earlier: 0.3254-0.3362 rad across crop -> linear in col
inc=lambda cl: 0.3254218+(cl-c['c0'])*(0.3362307-0.3254218)/900.0
th=np.degrees(inc(np.array([0,1000])+c['c0'])); print("incidencia °",th.round(2))
# DEM
dem_f=T7+"02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif"
with rasterio.open(dem_f) as r:
    print(r.crs, r.res, r.bounds); H=r.read(1).astype('f8'); H[H<-100]=np.nan; Tdem=r.transform; dcrs=r.crs
# output grid 10 m in EPSG:5347
tdem=Transformer.from_crs(5347,dcrs,always_xy=True)
gx=np.arange(5437900,5440400,10.0); gy=np.arange(6454300,6450700,-10.0)
GX,GY=np.meshgrid(gx,gy)
DX,DY=tdem.transform(GX,GY)
ci=(DX-Tdem.c)/Tdem.a; ri=(DY-Tdem.f)/Tdem.e
Hg=map_coordinates(np.nan_to_num(H,nan=np.nanmedian(H)),[ri,ci],order=1,mode='nearest')
N=15.0  # ondulación aproximada GEOIDE-Ar16 (m) para pasar a altura elipsoidal
he=Hg+N
# ground-range shift toward sensor: h*cot(theta)
cimg0=des(GX.ravel(),GY.ravel())@cc
thg=inc(cimg0).reshape(GX.shape)
sx=-he*ur[0]/np.tan(thg); sy=-he*ur[1]/np.tan(thg)
CI=(des((GX+sx).ravel(),(GY+sy).ravel())@cc).reshape(GX.shape)-c['c0']
RI=(des((GX+sx).ravel(),(GY+sy).ravel())@rc).reshape(GX.shape)-c['r0']
# polarimetric covariance (Pauli T3) with multilook 2 az x 7 rg on SLC grid
hh,hv,vh,vv=S['hh'],S['hv'],S['vh'],S['vv']; xv=(hv+vh)/2
k=np.stack([(hh+vv),(hh-vv),2*xv])/np.sqrt(2)
def ml(a): return uniform_filter(a.real,(2,7))+1j*uniform_filter(a.imag,(2,7)) if np.iscomplexobj(a) else uniform_filter(a,(2,7))
T=np.empty((3,3)+hh.shape,complex)
for i in range(3):
    for j in range(3): T[i,j]=ml(k[i]*np.conj(k[j]))
P={'HH':ml(np.abs(hh)**2),'HV':ml(np.abs(xv)**2),'VV':ml(np.abs(vv)**2)}
Tm=np.moveaxis(T,(0,1),(-2,-1))
w,v=np.linalg.eigh(Tm); w=np.clip(w.real,1e-12,None); p=w/w.sum(-1,keepdims=True)
Hent=-(p*np.log(p)/np.log(3)).sum(-1)
alpha=np.degrees(np.arccos(np.clip(np.abs(v[...,0,:]),0,1)))
alpha_m=(p*alpha).sum(-1)
Aani=(w[...,1]-w[...,0])/(w[...,1]+w[...,0])
span=w.sum(-1)
def geo(a):
    return map_coordinates(a,[RI,CI],order=1,mode='constant',cval=np.nan)
G={k_:geo(10*np.log10(v_)) for k_,v_ in P.items()}
G['HV_HH']=G['HV']-G['HH']; G['H']=geo(Hent); G['alpha']=geo(alpha_m); G['A']=geo(Aani)
# layover/shadow from DEM slope toward range direction
gyH,gxH=np.gradient(Hg,-10,10)  # dH/dy (north), dH/dx
slope_rng=gxH*ur[0]+gyH*ur[1]   # dH per m in increasing-range direction (>0 terrain rises away from sensor = faces sensor)
beta=np.degrees(np.arctan(slope_rng))
lay=beta>np.degrees(thg); sha=beta< -(90-np.degrees(thg))
locinc=np.degrees(thg)-beta
print("escarpa: pendiente hacia el sensor p95 °",np.nanpercentile(beta[Hg>20],95).round(1))
np.savez("saocom_geo.npz",gx=gx,gy=gy,lay=lay,sha=sha,locinc=locinc,Hg=Hg,**G)
# zones
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl=gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
est=gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
from rasterio.features import geometry_mask
from affine import Affine
At=Affine(10,0,gx[0]-5,0,-10,gy[0]+5)
def mk(gdf): return ~geometry_mask(gdf.geometry,GX.shape,At)
Z={"Cicatriz 2018":mk(cd[cd.tipo=='cicatriz']),"Escarpa de control":mk(ctl)&~mk(cd),"Meseta estable":mk(est)}
rows=[]
for zn,m in Z.items():
    mm=m&np.isfinite(G['HH'])
    d=dict(zona=zn,n_10m=int(mm.sum()),layover_pct=round(100*lay[mm].mean(),1),sombra_pct=round(100*sha[mm].mean(),1),inc_local_med=round(np.nanmedian(locinc[mm]),1))
    for kk in ['HH','HV','VV','HV_HH','H','alpha','A']: d[kk]=round(float(np.nanmedian(G[kk][mm])),2)
    rows.append(d)
df=pd.DataFrame(rows); print(df.to_string()); df.to_csv("saocom_por_zona.csv",index=False)
E=B+"02_Practica/00_COMUN/08_Originales_crudos/EMBEDDINGS/E1_DIAMANTE_BARRANCA/"
from rasterio.warp import reproject, Resampling
from rasterio.features import geometry_mask
with rasterio.open(E+"AEF_E1_DIAMANTE_BARRANCA_2018.tif") as r:
    a18=r.read().astype('f4'); Te=r.transform; ce=r.crs; print(r.crs,r.res,r.count,r.dtypes[0],r.nodata, r.bounds)
with rasterio.open(E+"AEF_E1_DIAMANTE_BARRANCA_2025.tif") as r:
    a25=r.read().astype('f4'); assert r.transform==Te
print(np.nanmin(a18),np.nanmax(a18), np.nanmean(np.linalg.norm(a18,axis=0)))
dot=(a18*a25).sum(0)/(np.linalg.norm(a18,axis=0)*np.linalg.norm(a25,axis=0))
dcos=1-dot
def mke(gdf): return ~geometry_mask(gdf.to_crs(ce).geometry,dcos.shape,Te)
Ze={"Cicatriz 2018":mke(cd[cd.tipo=='cicatriz']),"Depósito 2018":mke(cd[cd.tipo=='deposito']),"Escarpa de control":mke(ctl)&~mke(cd),"Meseta estable":mke(est)}
rows=[]
for zn,m in Ze.items():
    v=dcos[m&np.isfinite(dcos)]
    rows.append(dict(zona=zn,n=v.size,mediana=round(float(np.median(v)),3),p25=round(float(np.percentile(v,25)),3),p75=round(float(np.percentile(v,75)),3)))
dfe=pd.DataFrame(rows); print(dfe.to_string())
# full-scene percentile of scar median
vall=dcos[np.isfinite(dcos)]
print("percentil escena de la mediana de cicatriz:",round((vall<dfe.mediana[0]).mean()*100,1), "mediana escena",round(np.median(vall),3))
from scipy.stats import mannwhitneyu
print(mannwhitneyu(dcos[Ze["Cicatriz 2018"]],dcos[Ze["Escarpa de control"]],alternative='greater'))
dfe.to_csv("embeddings_por_zona.csv",index=False)
np.save("aef_dcos.npy",dcos); json.dump(dict(T=list(Te)[:6],crs=str(ce)),open("aef_meta.json","w"))
def deq(q):
    q=q.astype('f4'); m=(q==-128); v=np.sign(q)*(np.abs(q)/127.5)**2; v[m]=np.nan; return v
with rasterio.open(E+"AEF_E1_DIAMANTE_BARRANCA_2018.tif") as r: e18=deq(r.read())
with rasterio.open(E+"AEF_E1_DIAMANTE_BARRANCA_2025.tif") as r: e25=deq(r.read())
print("norma media",np.nanmean(np.linalg.norm(e18,axis=0)).round(3))
dcos=1-(e18*e25).sum(0)/(np.linalg.norm(e18,axis=0)*np.linalg.norm(e25,axis=0))
rows=[]
for zn,m in Ze.items():
    v=dcos[m&np.isfinite(dcos)]
    rows.append(dict(zona=zn,n=v.size,mediana=round(float(np.median(v)),3),p25=round(float(np.percentile(v,25)),3),p75=round(float(np.percentile(v,75)),3)))
dfe=pd.DataFrame(rows); print(dfe.to_string())
vall=dcos[np.isfinite(dcos)]; print("mediana escena",round(float(np.median(vall)),3),"p90",round(float(np.percentile(vall,90)),3))
print(mannwhitneyu(dcos[Ze["Cicatriz 2018"]],dcos[Ze["Escarpa de control"]],alternative='two-sided'))
def cen(e,m): v=e[:,m].mean(1); return v/np.linalg.norm(v)
sim=[]
for yr,e in [(2018,e18),(2025,e25)]:
    s=cen(e,Ze["Cicatriz 2018"]); 
    sim.append(dict(anio=yr,sim_escarpa=round(float(s@cen(e,Ze["Escarpa de control"])),3),sim_meseta=round(float(s@cen(e,Ze["Meseta estable"])),3),sim_deposito=round(float(s@cen(e,Ze["Depósito 2018"])),3)))
print(pd.DataFrame(sim).to_string())
dfe.to_csv("embeddings_por_zona.csv",index=False); pd.DataFrame(sim).to_csv("embeddings_semejanza.csv",index=False)
np.save("aef_dcos.npy",dcos)
