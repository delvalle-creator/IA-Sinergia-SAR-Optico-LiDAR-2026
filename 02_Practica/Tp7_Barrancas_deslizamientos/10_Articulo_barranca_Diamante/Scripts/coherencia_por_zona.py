# -*- coding: utf-8 -*-
"""Coherencia por zona (cicatriz, depósito, corredor, escarpa de control y nivel aterrazado) en los pares X, C y L de 2018."""
from rutas import CAPAS
from figbase import *
import glob, rasterio.mask, pandas as pd
from rasterio.warp import reproject, Resampling
from affine import Affine
D=B+"02_Practica/"
X=D+"Tp7_Barrancas_deslizamientos/02_Subsets_SNAP_QGIS/COSMO_InSAR_HI_2018/subset_CSKS_SCS_HI_HH_RD_15-191018_Stack_ifg_dinsar_flt_TC.data/coh_15Oct2018_19Oct2018_HH.img"
C1=glob.glob(D+"00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*D357/*_corr.tif")[0]
C2=glob.glob(D+"00_COMUN/08_Originales_crudos/HYP3/E1_DIAMANTE_BARRANCA/*AF13/*_corr.tif")[0]
L="alos2_coh_HH_10m.tif"  # ALOS-2 PALSAR-2 ScanSAR WBD F4, 04/09 y 16/10/2018 (alos2_scansar_par.py)
bb=(5438350,6452150,5439150,6453050); res=2
tr=Affine(res,0,bb[0],0,-res,bb[3]); H=int((bb[3]-bb[1])/res); W=int((bb[2]-bb[0])/res)
def rp(f):
    o=np.full((H,W),np.nan,np.float32)
    with rasterio.open(f) as r:
        reproject(rasterio.band(r,1),o,dst_transform=tr,dst_crs="EPSG:5347",resampling=Resampling.nearest,dst_nodata=np.nan)
    o[o<=0]=np.nan; return o
def rpL(f):
    from scipy import ndimage
    with rasterio.open(f) as r: a=r.read(1); t=r.transform
    m=~np.isfinite(a); idx=ndimage.distance_transform_edt(m,return_distances=False,return_indices=True); a=a[tuple(idx)]
    o=np.full((H,W),np.nan,np.float32)
    reproject(a,o,src_transform=t,src_crs="EPSG:5347",dst_transform=tr,dst_crs="EPSG:5347",resampling=Resampling.nearest,dst_nodata=np.nan); return o
ims=[("a","X, COSMO-SkyMed HH, 15–19/10/2018 (4 días)",rp(X)),("b","C, Sentinel-1 VV, 18–30/09/2018 (12 días)",rp(C1)),("c","C, Sentinel-1 VV, 12–24/10/2018 (12 días)",rp(C2)),("d","L, ALOS-2 HH, 04/09–16/10/2018 (42 días)",rpL(L))]
cd=gpd.read_file(CAPAS + "E1_cicatriz_y_deposito_VANT2018.gpkg").to_crs(5347)
ctl=gpd.read_file(CAPAS + "E1_control_escarpa_VANT2018.gpkg").to_crs(5347)
est=gpd.read_file(CAPAS + "E1_zona_estable_VANT2018.gpkg").to_crs(5347)
fig=plt.figure(figsize=(16*CM,7.6*CM))
axs=[fig.add_axes([0.075+k*0.205,0.25,0.19,0.55]) for k in range(4)]
for ax,(l,t,a) in zip(axs,ims):
    im=ax.imshow(a,cmap='gray',vmin=0,vmax=1,extent=[bb[0],bb[2],bb[1],bb[3]],interpolation='nearest')
    ctl.boundary.plot(ax=ax,color='cyan',lw=.6); est.boundary.plot(ax=ax,color='lime',lw=.6)
    cd[cd.tipo=='cicatriz'].boundary.plot(ax=ax,color='darkorange',lw=1.2); cd[cd.tipo=='deposito'].boundary.plot(ax=ax,color='deepskyblue',lw=1.2)
    grieta().plot(ax=ax,color='red',lw=1.2)
    ax.set_xlim(bb[0],bb[2]); ax.set_ylim(bb[1],bb[3]); coord_axes(ax,step=400,xstep=400,ylabel=(l=='a'))
    ax.set_xticks([5438600,5439000])
    if l!='a': ax.set_yticklabels([])
    ax.set_title(l+"\n"+t.replace(", 1","\n1").replace(", 0","\n0").replace(" (","\n("),fontsize=8)
cax=fig.add_axes([0.905,0.32,0.013,0.45]); cb=fig.colorbar(im,cax=cax); cb.set_label("Coherencia")
cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: f"{v:g}".replace(".",",")))
from matplotlib.lines import Line2D
fig.legend([Line2D([],[],color='darkorange',lw=1.2),Line2D([],[],color='deepskyblue',lw=1.2),Line2D([],[],color='red',lw=1.2),Line2D([],[],color='cyan',lw=.8),Line2D([],[],color='lime',lw=.8)],
 ["Cicatriz","Depósito","Grieta 2018","Escarpa de control","Nivel aterrazado estable"],loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(0.42,-0.01))
north_arrow(fig,0.955,0.86); scale_bar(fig,axs[3],200,0.80,0.075,"200 m")
save(fig,"coherencia_mapas_control")
# ---- statistics and Fig 5
cor=gpd.read_file(CAPAS + "E1_corredor_escarpa_VANT2018.gpkg").to_crs(5347)
zones=[("Cicatriz",cd[cd.tipo=='cicatriz']),("Depósito",cd[cd.tipo=='deposito']),("Corredor de 433 m",cor),("Escarpa de control",ctl),("Nivel aterrazado estable",est)]
rows=[];samples={}
for nm,f in [("X 15–19/10",X),("C 18–30/09",C1),("C 12–24/10",C2),("L 04/09–16/10",L)]:
    with rasterio.open(f) as r:
        for k,g in zones:
            a,_=rasterio.mask.mask(r,g.to_crs(r.crs).geometry,crop=True,filled=False,all_touched=(r.res[0]>=40))
            a=a[0].compressed(); a=a[np.isfinite(a)&(a>0)]
            samples[(nm,k)]=a
            rows.append(dict(par=nm,zona=k,n=len(a),media=a.mean(),mediana=np.median(a),p_ge03=100*(a>=0.3).mean()))
T=pd.DataFrame(rows); T.to_csv("coherencia_por_zona.csv",index=False); print(T.round(2).to_string())
fig=plt.figure(figsize=(16*CM,7.5*CM)); ax=fig.add_axes([0.08,0.2,0.9,0.66])
cols=['firebrick','0.35','0.65','tab:blue']; pos=[]
for j,(nm,col) in enumerate(zip(["X 15–19/10","C 18–30/09","C 12–24/10","L 04/09–16/10"],cols)):
    data=[samples[(nm,k)] for k,_ in zones]; p=np.arange(len(zones))*5+j
    bp=ax.boxplot(data,positions=p,widths=0.8,patch_artist=True,showfliers=False,medianprops=dict(color='k'))
    for bx in bp['boxes']: bx.set_facecolor(col)
    ax.plot([],[],'s',color=col,label=nm.replace("X","X (COSMO-SkyMed)").replace("C ","C (Sentinel-1) ") if False else nm)
ax.axhline(0.3,color='k',ls=':',lw=.8)
ax.set_xticks(np.arange(len(zones))*5+1.5); ax.set_xticklabels([k.replace("aterrazado ","aterrazado\n") for k,_ in zones])
ax.set_ylabel("Coherencia"); ax.set_ylim(0,1)
ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: f"{v:g}".replace(".",",")))
ax.legend([plt.Rectangle((0,0),1,1,color=c) for c in cols],["X, 15–19/10/2018","C, 18–30/09/2018","C, 12–24/10/2018","L, 04/09–16/10/2018"],loc="lower left",bbox_to_anchor=(0,1.01),frameon=False,ncol=4)
save(fig,"coherencia_zonas_control")
