# -*- coding: utf-8 -*-
"""Fracción de suelo desnudo (sin vegetación y sin sombra) en la cicatriz de 2018, el anillo de 30 m y la escarpa
de control en cada imagen submétrica georreferenciada. Desnudo: VARI = (G-R)/(G+R-B) < 0 y brillo medio > 90
(0-255); sombra: brillo < 60. Se informa también la razón cicatriz / escarpa de control."""
from rutas import RAIZ, CAPAS
import glob, json, numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import geometry_mask
T7=RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl=gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
sc=cd[cd.tipo=='cicatriz'].union_all(); ring=sc.buffer(30).difference(sc).difference(cd.union_all())
esc=ctl.union_all().difference(cd.union_all().buffer(30))
rows=[]
for f in sorted(glob.glob('georef/GE_*.tif')):
    nm=f.split('/')[-1][3:].replace('_EPSG5347_0p5m.tif','')
    with rasterio.open(f) as d:
        a=d.read().astype(float); R,G,B=a; br=a.mean(0); valid=a.max(0)>0
        vari=(G-R)/np.where(np.abs(G+R-B)<1,np.nan,G+R-B)
        bare=(vari<0)&(br>90); sh=br<60
        r={'imagen':nm}
        for k,g in [('cicatriz',sc),('anillo30',ring),('escarpa',esc)]:
            m=~geometry_mask([g],(d.height,d.width),d.transform)&valid
            r[k+'_desnudo']=round(float(bare[m].mean()),3) if m.sum() else np.nan
            r[k+'_sombra']=round(float(sh[m].mean()),3) if m.sum() else np.nan
            r[k+'_n']=int(m.sum())
        rows.append(r)
df=pd.DataFrame(rows); df['razon']=(df.cicatriz_desnudo/df.escarpa_desnudo).round(2)
print(df[['imagen','cicatriz_desnudo','anillo30_desnudo','escarpa_desnudo','razon','cicatriz_sombra','escarpa_sombra','cicatriz_n','escarpa_n']].to_string())
df.to_csv('georef/desnudo_por_fecha.csv',index=False)
