# -*- coding: utf-8 -*-
"""Figura 2: cadenas de procesamiento (9), un color por escala temporal.
Genera dos variantes: hoja horizontal (9 columnas) y dos filas de cuatro."""
from figbase import *
import textwrap
from matplotlib.patches import FancyBboxPatch

ESC = {"A": "#1f5f9e", "B": "#b2182b", "C": "#a84a00", "D": "#1b7837", "E": "#5e3c99"}
ESC_F = {"A": "#dde8f4", "B": "#f8dcdc", "C": "#fde3c4", "D": "#dcefdc", "E": "#e7e0f2"}
HEAD = "#3a3a3a"

cols = [
    ("Frente de barranca", "Ortofoto IGN 2013 (0,40 m); MDS del VANT 2018 (0,1 m)",
     "Digitalización asistida; transectas cada 20 m", "Retroceso del frente (m)", "A"),
    ("Topografía", "MDE IGN 2013 (5 m) y MDS del VANT 2018, en SRVN16",
     "Diferencia de modelos; sesgo de zona estable", "Cambio de cota y volumen (m³)", "B"),
    ("Coherencia y fase", "COSMO-SkyMed X (3 y 1 m); Sentinel-1 C; ALOS-2 L (2018 y 2022)",
     "Interferogramas;\nSNAPHU y fusión de decisión", "Coherencia y desplazamiento LOS", "BC"),
    ("Altimetría láser", "ICESat-2 ATL08 (2018–2026); GEDI L2A (2019–2025)",
     "Segmentos y disparos frente al MDE 2013, en SRVN16", "Diferencia de cota (m)", "BC"),
    ("Imágenes submétricas", "Google Earth Pro, 16 fechas de 2005 a 2026 (0,22 m)",
     "Georreferenciación con SIFT; índice VARI", "Suelo desnudo (%)", "BC"),
    ("Óptico", "Sentinel-2 MSI, 2017–2026 (10 m)",
     "NDVI del corredor y del control; MNDWI de la isla", "Anomalía de NDVI; superficie de la isla (ha)", "CE"),
    ("Velocidad", "Sentinel-1 C, 120 pares (2025–2026); NISAR L, 13 pares (2025–2026)",
     "Apilado a 40 m; serie de fase envuelta a 20 m", "Velocidad (mm/año); desplazamiento LOS (mm)", "D"),
    ("Polarimetría", "SAOCOM-1B L, cuádruple pol. (2026)",
     "Matriz T3; H, A, α; incidencia local", "H, α, HV/HH; sombra e inversión", "D"),
    ("Vectores", "AlphaEarth anual, 2017–2025 (10 m)",
     "Máscara de agua y distancia coseno", "Cambio interanual y 2018–2025", "E"),
]

def box(ax, x, y, w, h, txt, fc, ec, bold=False, wrap=18, fs=8, col='k', lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=fc, ec=ec, lw=lw, zorder=2))
    lines = "\n".join(l for part in txt.split("\n") for l in textwrap.wrap(part, wrap, break_on_hyphens=False, break_long_words=False))
    ax.text(x + w / 2, y + h / 2, lines, ha='center', va='center', fontsize=fs,
            fontweight='bold' if bold else 'normal', color=col, zorder=3, linespacing=1.15)

def arrow(ax, x1, y1, x2, y2, c='0.3'):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', color=c, lw=0.9, shrinkA=0, shrinkB=0), zorder=1)

# alturas (cm) de cada fila de cajas y separaciones
HH, HD, HP, HV, HE, G = 0.9, 2.2, 2.2, 1.7, 0.75, 0.5

def bloque(ax, chains, x0s, W_, ytop, wrap, etiquetas=True, xlab=0.4, fs=8):
    y_h = ytop - HH
    y_d = y_h - G - HD
    y_p = y_d - G - HP
    y_v = y_p - G - HV
    y_e = y_v - G - HE
    if etiquetas:
        for lab, y, h in (("Datos", y_d, HD), ("Procesa-\nmiento", y_p, HP), ("Variable\nmedida", y_v, HV)):
            ax.text(xlab, y + h / 2, lab, rotation=90, ha='center', va='center', fontsize=min(fs, 9), fontweight='bold')
    for (t, d_, p, v, e), x in zip(chains, x0s):
        xm = x + W_ / 2
        box(ax, x, y_h, W_, HH, t, HEAD, HEAD, bold=True, col='w', wrap=wrap, fs=fs)
        box(ax, x, y_d, W_, HD, d_, 'white', '0.45', wrap=wrap, fs=fs)
        box(ax, x, y_p, W_, HP, p, 'white', '0.45', wrap=wrap, fs=fs)
        box(ax, x, y_v, W_, HV, v, '#f2f2f2', '0.45', wrap=wrap, fs=fs)
        # una o dos cajas de escala, con el color de cada escala
        n = len(e); ew = 1.0; tot = n * ew + (n - 1) * 0.4
        xs = [xm - tot / 2 + i * (ew + 0.4) for i in range(n)]
        for k, xe in zip(e, xs):
            box(ax, xe, y_e, ew, HE, k,
                ESC_F[k], ESC[k], bold=True, col=ESC[k], wrap=22, lw=1.1, fs=fs)
            arrow(ax, xe + ew / 2, y_v, xe + ew / 2, y_e + HE)
        arrow(ax, xm, y_h, xm, y_d + HD); arrow(ax, xm, y_d, xm, y_p + HP); arrow(ax, xm, y_p, xm, y_v + HV)
    return y_e

LH = 0.75
def leyenda(ax, x0, y, ancho, wr=30, fs=8):
    ax.text(x0 - 0.45, y + 0.375, 'Escalas\ntemporales', ha='center', va='center', fontsize=8, fontweight='bold', rotation=0) if False else None
    txt = {"A": "A: multidecenal (2013–2018)", "B": "B: evento de 2018", "C": "C: eventos de 2022 y 2025", "D": "D: entre eventos (2025–2026)", "E": "E: paisaje (2017–2026)"}
    w = (ancho - 4 * 0.2) / 5
    for i, k in enumerate("ABCDE"):
        box(ax, x0 + i * (w + 0.2), y, w, LH, txt[k], ESC_F[k], ESC[k], col=ESC[k], wrap=wr, lw=1.1, fs=fs)

# ---- Variante 1: hoja horizontal (ancho útil A4 apaisada ~24 cm)
Wf = 24.0; Hf = HH + HD + HP + HV + HE + 4 * G + 0.1 + 0.35 + 0.75 + 0.1
fig = plt.figure(figsize=(Wf * CM, Hf * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wf); ax.set_ylim(0, Hf); ax.axis('off')
W_ = 2.35; gap = (Wf - 0.1 - 0.9 - 9 * W_) / 8; x0s = [0.9 + i * (W_ + gap) for i in range(9)]
ye = bloque(ax, cols, x0s, W_, Hf - 0.1, wrap=15)
leyenda(ax, 0.9, 0.1, Wf - 1.0, wr=30)
save(fig, "Figura_2_horizontal"); plt.close(fig)

# ---- Variante 2: dos filas de cuatro (16 cm de ancho)
HD, HP, HV, LH, G = 2.3, 1.9, 1.9, 0.95, 0.5
Wf = 16.0
alto_bloque = HH + HD + HP + HV + HE + 4 * G
Hf = 2 * alto_bloque + 0.8 + 0.1 + 0.35 + LH + 0.1
fig = plt.figure(figsize=(Wf * CM, Hf * CM))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, Wf); ax.set_ylim(0, Hf); ax.axis('off')
W_ = 2.84; gap = (Wf - 0.1 - 0.9 - 5 * W_) / 4; x0s = [0.9 + i * (W_ + gap) for i in range(5)]
y1 = bloque(ax, cols[:5], x0s, W_, Hf - 0.1, wrap=14, fs=8.5)
bloque(ax, cols[5:], x0s[:4], W_, y1 - 0.8, wrap=14, fs=8.5)
leyenda(ax, 0.9, 0.1, Wf - 1.0, wr=16, fs=8.5)
save(fig, "Figura_2"); plt.close(fig)
