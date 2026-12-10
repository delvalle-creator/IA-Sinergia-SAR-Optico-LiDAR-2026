# -*- coding: utf-8 -*-
"""Disparos de GEDI frente al MDE del IGN de 2013: resumen por pendiente y por distancia al frente y a la cicatriz."""
from rutas import RAIZ, CAPAS, TABLAS
import pandas as pd, numpy as np, geopandas as gpd, rasterio
from pyproj import Transformer
import shapely
M=RAIZ + "03_Trabajos_futuros/Manuscrito_INSUGEO/"; T=RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
g=pd.read_csv(TABLAS + "control_mde_gedi_disparos.csv",low_memory=False); print(g.shape, list(g.columns))
x,y=Transformer.from_crs(4326,5347,always_xy=True).transform(g.lon.values,g.lat.values); P=shapely.points(x,y)
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
C=cd[cd.tipo=='cicatriz'].union_all(); F=gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(5347).union_all()
g['dc']=shapely.distance(P,C); g['df']=shapely.distance(P,F)
nm=lambda d:1.4826*np.median(np.abs(d-np.median(d)))
with rasterio.open(T+"02_Subsets_SNAP_QGIS/QGIS_GeoTIFF/E1_DIAMANTE_BARRANCA_IGN_MDE_5m.tif") as r:
    z=r.read(1).astype(float); z[z<-100]=np.nan; gy,gx=np.gradient(z); gy/=abs(r.transform.e)*111320; gx/=r.transform.a*111320*np.cos(np.radians(32.07)); s=np.degrees(np.arctan(np.hypot(gx,gy)))
    c=((g.lon-r.transform.c)/r.transform.a).astype(int).values; q=((g.lat-r.transform.f)/r.transform.e).astype(int).values
    ok=(c>=0)&(c<r.width)&(q>=0)&(q<r.height); g['pen']=np.where(ok,s[np.clip(q,0,r.height-1),np.clip(c,0,r.width-1)],np.nan)
def L(n,m):
    d=g.d[m].dropna(); print("%-28s n=%5d med %.2f NMAD %.2f p10 %.1f p90 %.1f"%(n,len(d),d.median(),nm(d),*np.percentile(d,[10,90])) if len(d) else n+" n=0")
L("todos",g.d.notna()); L("pendiente<3",g.pen<3); L("pendiente>15",g.pen>15); L("<50 m del frente",g.df<50); L("<100 m frente",g.df<100); L("<300 m frente",g.df<300); L("<100 m cicatriz",g.dc<100); L("<300 m cicatriz",g.dc<300)
k=[c for c in g.columns if 'fecha' in c.lower() or 'haz' in c.lower() or 'beam' in c.lower()]; print(k); print(g.sort_values('dc').head(14)[k+['lat','lon','h_srvn16','ign','d','dc','df','pen']].to_string())
if k: f=pd.to_datetime(g[k[0]].astype(str).str[:10]); print(f.min(),f.max(),f.nunique())
