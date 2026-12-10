# -*- coding: utf-8 -*-
"""Regla del frente de barranca sobre perfiles: primer punto con cota 3 m por debajo del nivel aterrazado, sostenida 12 m."""
from rutas import CAPAS
from common import *
import shapely.geometry as sg
from scipy import ndimage as ndi
def baseline():
    # curva de 38 m del MDE del IGN suavizado, simplificada a 10 m, orientada de sur a norte y suavizada (media móvil de 45 m)
    return gpd.read_file(CAPAS + "linea_de_base.gpkg").geometry.iloc[0]
def transects(bl,step=20,land=120,river=100):
    out=[]
    for i,t in enumerate(np.arange(10,bl.length-10,step)):
        p=np.array(bl.interpolate(t).coords[0]); q=np.array(bl.interpolate(t+1).coords[0])
        tg=(q-p)/np.linalg.norm(q-p); n=np.array([tg[1],-tg[0]])  # right of S->N direction = east = land
        out.append(dict(id=i,dist=t,p0=p+n*land,p1=p-n*river,n=n))
    return out
def sample(f,pts,shift=(0,0)):
    with rasterio.open(f) as r:
        xs=pts[:,0]-shift[0]; ys=pts[:,1]-shift[1]
        rows,cols=rasterio.transform.rowcol(r.transform,xs,ys)
        rows=np.array(rows); cols=np.array(cols); a=r.read(1)
        ok=(rows>=0)&(rows<r.height)&(cols>=0)&(cols<r.width)
        v=np.full(len(pts),np.nan); v[ok]=a[rows[ok],cols[ok]]
        if r.nodata is not None and not np.isnan(r.nodata): v[v==r.nodata]=np.nan
        return v
def find_brink(z,drop=3.0,plateau_m=30,stay=12):
    # z sampled every 1 m from land to river
    if np.isnan(z[:plateau_m]).mean()>.3: return None,None
    zp=np.nanmedian(z[:plateau_m])
    below=z<zp-drop
    for i in range(plateau_m,len(z)-stay):
        if below[i] and np.all(below[i:i+stay]|np.isnan(z[i:i+stay])):
            return i,zp
    return None,zp
