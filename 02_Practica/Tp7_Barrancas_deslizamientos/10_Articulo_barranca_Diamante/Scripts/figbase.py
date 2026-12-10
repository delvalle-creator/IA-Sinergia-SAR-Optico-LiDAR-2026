# -*- coding: utf-8 -*-
"""Estilo común de las figuras: tipografía, escala gráfica, norte y guardado a 600 ppp en RGB."""
from rutas import RAIZ
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib as mpl
from matplotlib.ticker import FuncFormatter
from common import *
import glob as _g
from matplotlib import font_manager as _fm
for _f in _g.glob(RAIZ + '03_Trabajos_futuros/Manuscrito_INSUGEO/fuentes/arial*.ttf'): _fm.fontManager.addfont(_f)
mpl.rcParams.update({'font.family':'Arial','font.size':8,'axes.titlesize':8,'axes.labelsize':8,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'axes.linewidth':0.6,'xtick.major.width':0.6,'ytick.major.width':0.6})
CM=1/2.54
def miles(v,pos=None):
    s=f"{int(round(v)):,}".replace(",",".")
    return s
def coord_axes(ax,step=500,xlabel=True,ylabel=True,yrot=90,xstep=None):
    x0,x1=ax.get_xlim(); y0,y1=ax.get_ylim(); xstep=xstep or step
    xt=np.arange(np.ceil(x0/xstep)*xstep,x1,xstep); w=x1-x0; ax.set_xticks(xt[(xt>x0+0.12*w)&(xt<x1-0.12*w)]); ax.set_yticks(np.arange(np.ceil(y0/step)*step,y1,step))
    ax.xaxis.set_major_formatter(FuncFormatter(miles)); ax.yaxis.set_major_formatter(FuncFormatter(miles))
    for t in ax.get_yticklabels(): t.set_rotation(yrot); t.set_va('center')
    ax.set_xlabel("Este (m)" if xlabel else "",fontsize=8); ax.set_ylabel("Norte (m)" if ylabel else "",fontsize=8)
def north_arrow(fig,x,y,h=0.035):
    fig.patches.append(mpl.patches.FancyArrow(x,y,0,h,width=0.004,head_width=0.016,head_length=0.016,transform=fig.transFigure,color='k'))
    fig.text(x,y+h+0.022,"N",ha='center',va='bottom',fontsize=9,fontweight='bold')
def scale_bar(fig,ax,length,x,y,label=None,h=0.006):
    # length in map units; draw on figure coords below/beside map using ax scale
    x0,x1=ax.get_xlim(); bb=ax.get_position(); frac=length/(x1-x0)*bb.width
    fig.patches.append(mpl.patches.Rectangle((x,y),frac/2,h,transform=fig.transFigure,facecolor='k',edgecolor='k',lw=.5))
    fig.patches.append(mpl.patches.Rectangle((x+frac/2,y),frac/2,h,transform=fig.transFigure,facecolor='w',edgecolor='k',lw=.5))
    fig.text(x,y+h+0.004,"0",ha='center',va='bottom'); fig.text(x+frac,y+h+0.004,label or f"{miles(length)} m",ha='center',va='bottom')
def save(fig,name):
    for _a in fig.axes:
        _a.xaxis.label.set_size(8); _a.yaxis.label.set_size(8); _a.title.set_size(8)
    fig.savefig(f"figs/{name}.tif",dpi=300,pil_kwargs={'compression':'tiff_lzw'})
    fig.savefig(f"figs/{name}_vista.png",dpi=110)

# ---- salida a 600 dpi en RGB; la N de la flecha no se corta
from matplotlib.figure import Figure as _F
import io as _io
from PIL import Image as _I
_I.MAX_IMAGE_PIXELS=None
_sv=_F.savefig
def _savefig(self,fname,**k):
    if str(fname).endswith('.png'): return
    b=_io.BytesIO(); _sv(self,b,format='png',dpi=600); b.seek(0)
    _I.open(b).convert('RGB').save(fname,compression='tiff_lzw',dpi=(600,600)); print('OK',fname)
_F.savefig=_savefig
def north_arrow(fig,x,y,h=0.035):
    ht=0.40/(fig.get_size_inches()[1]*2.54); y=min(y,0.992-ht-h-0.022)
    fig.patches.append(mpl.patches.FancyArrow(x,y,0,h,width=0.004,head_width=0.016,head_length=0.016,transform=fig.transFigure,color='k'))
    fig.text(x,y+h+0.022,"N",ha='center',va='bottom',fontsize=9,fontweight='bold')
