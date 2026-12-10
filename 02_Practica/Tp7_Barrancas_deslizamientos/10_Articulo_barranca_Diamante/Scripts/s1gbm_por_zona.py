# -*- coding: utf-8 -*-
"""Retrodispersión media de 2016-2017 (S1GBM) por zona, con los píxeles tocados y con los de centro en la zona (este es el que usa el artículo)."""
from rutas import RAIZ, CAPAS
import numpy as np, pandas as pd, geopandas as gpd, rasterio, glob
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from affine import Affine
T=RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/04_Tablas_de_trabajo/"
G="E:/CURSO_SAR_CEREGEO_2023/PRACTICAL EXERCISES/X C S L SAR BANDS/02 C-BAND/SENTINEL-1 MOSAIC/2016-2017 ENTRE RIOS/"
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347); ct=gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347); es=gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
c=cd[cd.tipo=='cicatriz'].union_all(); b=ct.total_bounds
x0,y0,x1,y1=[int(v//10*10) for v in (min(b[0],es.total_bounds[0])-100,min(b[1],es.total_bounds[1])-100,max(b[2],es.total_bounds[2])+100,max(b[3],es.total_bounds[3])+100)]
W,H=(x1-x0)//10,(y1-y0)//10; tr=Affine(10,0,x0,0,-10,y1); V={}
for p in("VV","VH"):
    f=glob.glob(G+f"S1_{p}/E072N035T1/M*.tif")[0]; a=np.full((H,W),np.nan,np.float32)
    with rasterio.open(f) as r:
        print(p,r.crs.to_string()[:60],r.nodata,r.dtypes,r.scales); reproject(rasterio.band(r,1),a,dst_transform=tr,dst_crs="EPSG:5347",resampling=Resampling.bilinear,src_nodata=r.nodata,dst_nodata=np.nan)
    V[p]=a/10
m=lambda g,at: ~geometry_mask(list(g),(H,W),tr,all_touched=at)
for at in(True,False):
    s=m([c],at); Z=dict(cic=s,anillo=m([c.buffer(30)],at)&~s,esc=m(ct.geometry,at)&~s,niv=m(es.geometry,at))
    print("tocados" if at else "centro",{k:(int(q.sum()),round(float(np.nanmedian(V['VV'][q])),1),round(float(np.nanmedian(V['VH'][q])),1)) for k,q in Z.items()})
