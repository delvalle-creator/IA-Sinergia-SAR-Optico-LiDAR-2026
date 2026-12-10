# -*- coding: utf-8 -*-
"""Coherencia en banda C por zona en todos los pares HyP3 que cubren la cicatriz (medianas). La Figura 9b usa medias y sale de fig_09_coherencia_por_zona.py."""
from rutas import RAIZ, CAPAS
import sys,glob,os,re
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, geopandas as gpd, rasterio
from rasterio.windows import from_bounds
from rasterio.features import geometry_mask
import pandas as pd
B=RAIZ + "02_Practica/"; T=B+"Tp7_Barrancas_deslizamientos/"
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg")
ctl=gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg")
est=gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg")
cor=gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg")
for n,g in (("cd",cd),("ctl",ctl),("est",est),("cor",cor)):
    h=g.to_crs(5347); print(n,g.crs.to_epsg(),len(g),list(g.columns)[:6],h.area.round().tolist()[:6],h.total_bounds.round())
fs=sorted(glob.glob(B+"00_COMUN/08_Originales_crudos/HYP3/*/*/*_corr.tif"))
rows=[]
for f in fs:
    m=re.search(r"_(\d{8})T(\d{6})_(\d{8})T\d{6}_(VV|HH)\w(\d{3})",os.path.basename(f))
    if not m: print("??",f); continue
    with rasterio.open(f) as r:
        C=cd[cd.tipo=='cicatriz'].to_crs(r.crs); b=C.total_bounds
        try: w=from_bounds(b[0]-3000,b[1]-3000,b[2]+3000,b[3]+3000,r.transform).round_offsets().round_lengths()
        except Exception as e: continue
        if w.col_off<0 or w.row_off<0 or w.col_off+w.width>r.width or w.row_off+w.height>r.height: continue
        a=r.read(1,window=w).astype('f4'); tr=r.window_transform(w); a[a==0]=np.nan
        mk=lambda g,at: ~geometry_mask(g.to_crs(r.crs).geometry,a.shape,tr,all_touched=at)
        d=dict(f=os.path.basename(f)[:60],d1=m[1],h=m[2],d2=m[3],dias=int(m[5]),res=r.res[0],dir=f.split("HYP3")[1][1:25])
        for at,s in ((True,"t"),(False,"c")):
            ci=mk(C,at); an=mk(gpd.GeoDataFrame(geometry=C.buffer(30),crs=r.crs),at)&~mk(C,True)
            es=mk(ctl,at)&~mk(cd,at)&~mk(cor,at); es2=mk(ctl,at)&~mk(cd,at)
            for k,z in (("cic",ci),("an",an),("esc",es),("escT",es2),("cor",mk(cor,at)),("dep",mk(cd[cd.tipo!='cicatriz'],at)),("est",mk(est,at))):
                v=a[z]; v=v[np.isfinite(v)]; d[k+s]=round(float(np.median(v)),3) if v.size else np.nan; d["n_"+k+s]=v.size
        rows.append(d)
R=pd.DataFrame(rows); R.to_csv("coh_c.csv",index=False)
pd.set_option('display.width',250,'display.max_columns',60,'display.max_rows',300)
print(len(fs),len(R)); print(R.groupby(['dir','h','dias','res']).size())
print(R[R.d1<'2019'][[c for c in R if c not in('f','dir')]].T.to_string())
for q in (R[(R.d1>'2019')&(R.dias==12)],):
    print(q[[c for c in R if c[-1] in 'tc' and not c.startswith('n_') and c not in('f',)]].describe(percentiles=[.05,.25,.5,.75,.95]).round(3).to_string())
