# -*- coding: utf-8 -*-
"""Figura 3: integración por escala temporal (colores iguales a la Figura 2)."""
from figbase import *
import textwrap
from matplotlib.patches import FancyBboxPatch

ESC = {"A": "#1f5f9e", "B": "#b2182b", "C": "#a84a00", "D": "#1b7837", "E": "#5e3c99"}
ESC_F = {"A": "#dde8f4", "B": "#f8dcdc", "C": "#fde3c4", "D": "#dcefdc", "E": "#e7e0f2"}
FS = 9.5

def wrap(t, w):
    return "\n".join(l for part in t.split("\n") for l in textwrap.wrap(part, w, break_on_hyphens=False, break_long_words=False))

def caja(ax, x, y, w, h, fc, ec, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=lw, zorder=2))

def box(ax, x, y, w, h, txt, fc, ec, bold=False, wr=40, col='k', fs=FS, lw=0.8):
    caja(ax, x, y, w, h, fc, ec, lw)
    ax.text(x + w / 2, y + h / 2, wrap(txt, wr), ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal', color=col, zorder=3, linespacing=1.15)

def arrow(ax, x1, y1, x2, y2, c='0.3'):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle='-|>', color=c, lw=0.9, shrinkA=0, shrinkB=0), zorder=1)

esc = [("A", "Multidecenal, 2013–2018", "Frente de barranca"),
       ("B", "Evento de 2018", "Retrodispersión, topografía, imágenes submétricas, coherencia, fase, LiDAR satelital"),
       ("C", "Eventos de 2022 y 2025", "ALOS-2 L (2022); ICESat-2; GEDI; imágenes submétricas; Sentinel-2"),
       ("D", "Entre eventos, 2025–2026", "Velocidad (Sentinel-1 y NISAR); polarimetría"),
       ("E", "Paisaje, 2017–2026", "Isla del cauce; vectores")]

Wf = 16.0
HS, G, HI, HH, HM = 4.6, 0.45, 1.5, 1.6, 0.8
Hf = 0.1 + HS + G + HI + G + HH + G + HM + 0.1
fig = plt.figure(figsize=(Wf * CM, Hf * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wf); ax.set_ylim(0, Hf); ax.axis('off')
x0 = 0.9; ancho = Wf - 0.1 - x0
ys = Hf - 0.1 - HS
ew = (ancho - 4 * 0.25) / 5
for i, (k, t, f) in enumerate(esc):
    x = x0 + i * (ew + 0.25)
    caja(ax, x, ys, ew, HS, ESC_F[k], ESC[k], lw=1.1)
    ax.text(x + ew / 2, ys + HS - 0.35, k, ha='center', va='center', fontsize=12, fontweight='bold', color=ESC[k], zorder=3)
    ax.text(x + ew / 2, ys + HS - 0.7, wrap(t, 16), ha='center', va='top', fontsize=FS, fontweight='bold', color=ESC[k], zorder=3, linespacing=1.15)
    nt = wrap(t, 16).count('\n') + 1
    ax.text(x + ew / 2, ys + HS - 0.7 - nt * 0.45 - 0.2, wrap(f, 15), ha='center', va='top', fontsize=FS, color='k', zorder=3, linespacing=1.15)
    arrow(ax, x + ew / 2, ys, x + ew / 2, ys - G)
ax.text(0.45, ys + HS / 2, "Escala temporal", rotation=90, ha='center', va='center', fontsize=9, fontweight='bold')
yi = ys - G - HI
box(ax, x0, yi, ancho, HI, "Integración: cada escala con su sensor. La coherencia y la topografía miden los eventos; la fase busca la deformación lenta; la geometría de observación decide la visibilidad; los vectores dan el contexto del paisaje", '#e8eef7', '#2166ac', wr=80)
yh = yi - G - HH
wh = (ancho - 0.3) / 2
box(ax, x0, yh, wh, HH, "Hipótesis 1 a 5: frecuencia y tasa, geometría, escala temporal, integración y vectores", 'white', '0.3', wr=44)
box(ax, x0 + wh + 0.3, yh, wh, HH, "Validación: escarpa de control, zona estable, transectas de control, ICESat-2, GEDI y mojones GNSS de 2019", 'white', '0.3', wr=44)
xa, xb = x0 + wh / 2, x0 + wh + 0.3 + wh / 2
arrow(ax, xa, yi, xa, yh + HH); arrow(ax, xb, yi, xb, yh + HH)
ym = yh - G - HM
box(ax, x0 + 2.0, ym, ancho - 4.0, HM, "Diseño del monitoreo operativo del retroceso", '#2166ac', '#2166ac', bold=True, col='w', wr=80)
arrow(ax, xa, yh, xa, ym + HM); arrow(ax, xb, yh, xb, ym + HM)
save(fig, "Figura_3"); plt.close(fig)
