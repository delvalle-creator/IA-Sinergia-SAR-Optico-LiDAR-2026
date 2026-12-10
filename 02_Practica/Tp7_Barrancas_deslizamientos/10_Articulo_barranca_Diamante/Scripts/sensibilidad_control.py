# -*- coding: utf-8 -*-
"""Retroceso 2013–2018: misma regla y sensibilidad (ventana 6, 10, 14 m; caída 2, 3, 4 m), con el control
corregido: se excluyen de las transectas de control las que cruzan la grieta de 2018 (columna gri: 141 y 142)."""
import itertools, numpy as np, pandas as pd
from scipy.stats import mannwhitneyu
from reanalisis_retroceso import correr

nmad = lambda x: 1.4826 * np.median(np.abs(x - np.median(x)))
filas = []
for w, drop in itertools.product((6, 10, 14), (2.0, 3.0, 4.0)):
    B = correr(w, drop); v = B.dropna(subset=['retf'])
    cic = v.cic.astype(bool); gri = v.gri.astype(bool)
    c = v[cic].retf
    for nombre, k in (("control con 141 y 142", v[~cic].retf), ("control sin la grieta", v[~cic & ~gri].retf)):
        lim = np.median(k) + 1.96 * nmad(k)
        filas.append(dict(ventana=w, caida=drop, control=nombre, n_cic=len(c), n_ctl=len(k), cic_med=np.median(c), cic_media=c.mean(),
                          cic_min=c.min(), cic_max=c.max(), ctl_med=np.median(k), ctl_nmad=nmad(k), u196=1.96 * nmad(k), lim=lim,
                          sobre_lim=int((c > lim).sum()), positivas=int((c > 0).sum()),
                          p=mannwhitneyu(c, k, alternative='greater').pvalue))
    if (w, drop) == (10, 3.0): B.to_csv("retroceso_reanalisis_w10_d3.csv", index=False)
R = pd.DataFrame(filas); R.to_csv("sensibilidad_retroceso_control.csv", index=False)
pd.set_option('display.width', 250)
print(R.round(3).to_string())
