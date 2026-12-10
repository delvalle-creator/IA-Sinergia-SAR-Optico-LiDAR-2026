# -*- coding: utf-8 -*-
"""Distancia a la cicatriz y al frente de los segmentos de ICESat-2 del 11/05/2025, y cambio de cota del VANT en ellos."""
from rutas import RAIZ, CAPAS
import geopandas as gpd, rasterio
from shapely.geometry import Point
T=RAIZ + "02_Practica/Tp7_Barrancas_deslizamientos/"
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347); C=cd[cd.tipo=='cicatriz'].union_all()
f=gpd.read_file(CAPAS + "frente_2013.gpkg").to_crs(5347).union_all()
for la,lo,d in ((-32.065720,-60.649433,-13.4),(-32.065540,-60.649452,-2.6),(-32.066326,-60.650200,-3.7),(-32.066078,-60.649387,-.3)):
    p=gpd.GeoSeries([Point(lo,la)],crs=4326).to_crs(5347)[0]; print(d,"dist cicatriz %.1f  dist frente %.1f"%(p.distance(C),p.distance(f)),round(p.x),round(p.y))
    with rasterio.open(T+"02_Subsets_SNAP_QGIS/VANT_IGN_2018/E1_DIAMANTE_BARRANCA_dZ_VANT2018_menos_IGN2013_0p5m.tif") as r: print("   dZ VANT",[round(float(v[0]),2) for v in r.sample([(p.x,p.y)])],r.res)
