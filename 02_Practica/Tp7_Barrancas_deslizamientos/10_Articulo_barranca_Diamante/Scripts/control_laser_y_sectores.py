# -*- coding: utf-8 -*-
"""Tabla 4: ICESat-2 y GEDI menos el MDE del IGN de 2013, por pendiente y distancia al frente. Además, suelo desnudo y cambio de cota en los dos sectores de la cicatriz."""
from rutas import RAIZ, CAPAS, TABLAS
import numpy as np, pandas as pd, geopandas as gpd, rasterio, glob, os, shapely
from rasterio.features import geometry_mask
from shapely.geometry import MultiPoint
from shapely.ops import nearest_points
from pyproj import Transformer
B=RAIZ; M=B+"03_Trabajos_futuros/Manuscrito_INSUGEO/"; T7=B+"02_Practica/Tp7_Barrancas_deslizamientos/"
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347); C=cd[cd.tipo=='cicatriz'].union_all()
tl=gpd.read_file(CAPAS + "transectas_20m.gpkg").set_index('id').to_crs(5347); gr=gpd.read_file(CAPAS + "grieta_2018.gpkg").to_crs(5347).union_all()
F=gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(5347).union_all()
print("grieta largo",gr.length,"bounds",gr.bounds,"cic bounds",C.bounds, "partes", [round(g.area) for g in C.geoms] if hasattr(C,'geoms') else C.area)
# sector: transecta mas cercana
ids=list(range(137,163)); G=[tl.loc[i].geometry for i in ids]
def sector(P): d=np.array([shapely.distance(P,g) for g in G]); return np.array(ids)[d.argmin(0)]
rows=[]
for f in sorted(glob.glob(M+"Datos_GoogleEarth_historicas/georreferenciadas/GE_*.tif")):
    with rasterio.open(f) as d:
        a=d.read().astype(float); m=~geometry_mask([C],(d.height,d.width),d.transform)&(a.max(0)>0); r,c=np.where(m); x,y=d.transform*(c+.5,r+.5)
        s=sector(shapely.points(x,y)); R,g,b=a[:,r,c]; br=a[:,r,c].mean(0); v=(g-R)/np.where(abs(g+R-b)<1,np.nan,g+R-b); bare=(v<0)&(br>90)
        e=s<=147; rows.append((os.path.basename(f)[3:24],e.sum(),round(bare[e].mean()*100),(~e).sum(),round(bare[~e].mean()*100)))
print(pd.DataFrame(rows,columns=['img','n_SO','SO grieta %','n_NE','NE %']).to_string())
# volumen por sector: dZ 0,5 m del Tp7 (MDS) solo reparto
f=T7+"02_Subsets_SNAP_QGIS/VANT_IGN_2018/E1_DIAMANTE_BARRANCA_dZ_VANT2018_menos_IGN2013_0p5m.tif"
with rasterio.open(f) as d:
    z=d.read(1).astype(float); z[(z<-100)|(z==d.nodata)]=np.nan; print(d.crs,d.tags()); gg=gpd.GeoSeries([C],crs=5347).to_crs(d.crs)
    m=~geometry_mask(list(gg),(d.height,d.width),d.transform); r,c=np.where(m); x,y=d.transform*(c+.5,r+.5); x,y=Transformer.from_crs(d.crs,5347,always_xy=True).transform(x,y); s=sector(shapely.points(x,y)); w=z[r,c]
    for n,e in(("SO",s<=147),("NE",s>147)): print(n,"frac area %.2f media dZ %.2f"%(e.mean(),np.nanmean(w[e])))
# estratos
nm=lambda d:1.4826*np.median(np.abs(d-np.median(d)))
def est(lat,lon):
    x,y=Transformer.from_crs(4326,5347,always_xy=True).transform(np.asarray(lon),np.asarray(lat)); P=shapely.points(x,y)
    with rasterio.open(T7+"02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif") as r:
        z=r.read(1).astype(float); z[z<-100]=np.nan; gy,gx=np.gradient(z); s=np.degrees(np.arctan(np.hypot(gy/(abs(r.transform.e)*110950),gx/(r.transform.a*111320*np.cos(np.radians(32.07))))))
        q,c=rasterio.transform.rowcol(r.transform,np.asarray(lon),np.asarray(lat)); q=np.array(q);c=np.array(c); ok=(q>=0)&(q<r.height)&(c>=0)&(c<r.width)
        return np.where(ok,s[np.clip(q,0,r.height-1),np.clip(c,0,r.width-1)],np.nan), shapely.distance(P,F), shapely.distance(P,C)
g=pd.read_csv(TABLAS + "control_mde_gedi_disparos.csv",low_memory=False)
i=pd.read_csv(TABLAS + "E1_control_mde_icesat2_segmentos.csv"); print(list(i.columns),len(i))
dc=[c for c in i.columns if c in('d','dI','d_ign','d_ign_srvn')]; print(dc)
for n,t,col in(("GEDI",g,'d'),("ICESat-2",i,dc[0] if dc else None)):
    if col is None: continue
    p,df,dcic=est(t.lat,t.lon); d=t[col].values
    for e,m in(("todos",np.ones(len(t),bool)),("<3",p<3),("3-15",(p>=3)&(p<15)),(">=15",p>=15),("<300 m frente",df<300),("300 m y <3",(df<300)&(p<3))):
        q=d[m&np.isfinite(d)]; print(n,e,len(q),round(np.median(q),2),round(nm(q),2),np.round(np.percentile(q,[10,90]),1))
    if n=="GEDI": g['dcic']=dcic; g['pen']=p; print(g[g.dcic<60].sort_values('fecha')[['fecha','haz','d','dcic','pen','ign']].round(2).to_string())


q=i.d_ign_srvn.values; p,_,_=est(i.lat,i.lon); m=(p>=15)&np.isfinite(q); print('PCT',(q[m]<=-15.08).mean()*100, m.sum())
q=g.d.values; m=(g.pen.values>=15); print('PCTG',(q[m]<=-12.63).mean()*100)
