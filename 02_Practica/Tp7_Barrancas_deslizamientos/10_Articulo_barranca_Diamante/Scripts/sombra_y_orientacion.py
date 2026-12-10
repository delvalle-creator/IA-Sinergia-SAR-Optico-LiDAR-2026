# -*- coding: utf-8 -*-
"""Orientación y pendiente de cada zona, y sombra e inversión de relieve con la geometría de cada sensor (MDE del IGN, 5 m)."""
from rutas import RAIZ, CAPAS
import numpy as np, rasterio, geopandas as gpd
from rasterio.features import geometry_mask
from scipy.ndimage import uniform_filter
T=RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
with rasterio.open(T+"02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif") as r: z=r.read(1).astype(float); tr=r.transform; crs=r.crs
from rasterio.warp import reproject,Resampling
from affine import Affine
z[z<-100]=np.nan
t2=Affine(5,0,5437500,0,-5,6454500); z2=np.full((800,640),np.nan)
reproject(z,z2,src_transform=tr,src_crs=crs,dst_transform=t2,dst_crs='EPSG:5347',resampling=Resampling.bilinear,src_nodata=np.nan,dst_nodata=np.nan)
z,tr=z2,t2
from rasterio.crs import CRS
crs=CRS.from_epsg(5347)
print(crs.to_epsg(),tr.a,z.shape)
g=lambda f:gpd.read_file(CAPAS+f).to_crs(crs)
cd=g("E1_cicatriz_y_deposito_VANT2018.gpkg"); ctl=g("E1_control_escarpa_VANT2018.gpkg"); C=cd[cd.tipo=='cicatriz']
mk=lambda q:~geometry_mask(q.geometry,z.shape,tr)
sc=mk(C); an=mk(gpd.GeoDataFrame(geometry=C.buffer(30),crs=crs))&~sc; es=mk(ctl)&~mk(cd)
for lab,zz in (("5 m",z),):
    gy,gx=np.gradient(zz,5); gy=-gy
    asp=(np.degrees(np.arctan2(-gx,-gy)))%360; slo=np.degrees(np.arctan(np.hypot(gx,gy)))
    for n,m in (("cic",sc),("anillo",an),("esc",es)):
        a=asp[m&np.isfinite(slo)]; w=((a>=225)&(a<=337.5)).mean(); ns=(((a>=337.5)|(a<45))|((a>=135)&(a<225))).mean()
        print(lab,n,m.sum(),"pend med %.1f"%np.nanmedian(slo[m]),"mira O-NO %.0f%%  N o S %.0f%% E %.0f%%"%(100*w,100*ns,100*((a>=45)&(a<135)).mean()),"circ %.0f"%(np.degrees(np.angle(np.exp(1j*np.radians(a)).mean()))%360))
    for s,th,az in (("X HI24",59.6,281),("X HI09",40.1,281),("C",38.9,282),("SAOCOM",19,283),("ALOS2",44,282),("NISAR",37.9,260.7)):
        # vector de mira (sensor->terreno) horizontal az; vector terreno->sat
        e,nn=-np.sin(np.radians(az)),-np.cos(np.radians(az)); t=np.radians(th)
        N=np.sqrt(1+gx**2+gy**2); c=(-gx*e*np.sin(t)-gy*nn*np.sin(t)+np.cos(t))/N; li=np.degrees(np.arccos(c))
        # inversion: pendiente hacia el sensor > th
        sl=np.degrees(np.arctan(gx*-e+gy*-nn))
        print(s,{n:("sombra %.1f%% loc %.1f inv %.1f%%"%(100*(li[m]>=90).mean(),np.nanmedian(li[m]),100*(sl[m]>th).mean())) for n,m in (("cic",sc),("an",an),("esc",es))})
