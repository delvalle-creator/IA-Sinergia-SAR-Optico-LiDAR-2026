# -*- coding: utf-8 -*-
"""Rutas de la ortofoto, el MDS del VANT y la grieta, y funciones comunes (lectura de ventanas, sombreado)."""
from rutas import RAIZ, CAPAS
import rasterio, numpy as np, geopandas as gpd
from rasterio.windows import from_bounds
B=RAIZ
T7=B+"02_Practica/Tp7_Barrancas_deslizamientos/"
ORTO=B+"03_Trabajos_futuros/Datos_barranca_Diamante/IGN_Ortofoto_2013/IGN_Ortofoto_2013_Diamante_0p4m_EPSG5347.tif"
VANT=T7+"02_Subsets_SNAP_QGIS/VANT_IGN_2018/E1_DIAMANTE_BARRANCA_MDS_VANT_IGN_20181013_SRVN16_0p5m.tif"
DZ=T7+"02_Subsets_SNAP_QGIS/VANT_IGN_2018/E1_DIAMANTE_BARRANCA_dZ_VANT2018_menos_IGN2013_0p5m.tif"
def grieta():
    return gpd.read_file(CAPAS + "grieta_2018.gpkg").to_crs(5347)
def read_win(f,bounds,bands=None,shift=(0,0)):
    """shift: (dx,dy) added to raster coordinates"""
    with rasterio.open(f) as r:
        l,b,rr,t=bounds
        w=from_bounds(l-shift[0],b-shift[1],rr-shift[0],t-shift[1],r.transform)
        a=r.read(bands,window=w,boundless=True,fill_value=0 if r.dtypes[0]=='uint8' else np.nan) if bands else r.read(1,window=w,boundless=True)
        return a
def hillshade(z,res,az=315,alt=45):
    gy,gx=np.gradient(z,res)
    slope=np.arctan(np.hypot(gx,gy)); aspect=np.arctan2(-gx,gy)
    a=np.radians(360-az+90); e=np.radians(alt)
    return np.sin(e)*np.cos(slope)+np.cos(e)*np.sin(slope)*np.cos(a-aspect)
