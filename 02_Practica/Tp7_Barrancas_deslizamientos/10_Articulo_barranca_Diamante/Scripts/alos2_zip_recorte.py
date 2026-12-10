# -*- coding: utf-8 -*-
"""Recorte de ALOS-2 PALSAR-2 ScanSAR WBD L1.1 (CEOS) directamente desde el zip (miembros sin compresion):
ubica las subfranjas y lineas que tocan el sitio con los puntos de enlace de cada linea (como procesar_alos2_scansar.py)
y guarda el recorte complejo (I, Q float32), los prefijos de 216 bytes de cada linea y el LED."""
import zipfile, struct, sys, os, json
import numpy as np
LON0, LAT0, LON1, LAT1 = -60.71, -32.135, -60.575, -32.015
class Miembro:
    def __init__(self, zf, nombre):
        self.zf = zf; self.info = zf.getinfo(nombre)
        f = zf.fp; f.seek(self.info.header_offset); h = f.read(30)
        n, e = struct.unpack("<HH", h[26:30]); self.off = self.info.header_offset + 30 + n + e
        assert self.info.compress_type == 0
        fd = self.leer(0, 720); self.nlin = int(fd[180:186]); self.lrec = int(fd[186:192]); self.npix = (self.lrec - 544) // 8
    def leer(self, pos, n):
        f = self.zf.fp; f.seek(self.off + pos); return f.read(n)
    def prefijo(self, l):
        r = self.leer(720 + l * self.lrec, 216)
        la = [x / 1e6 for x in struct.unpack(">3i", r[192:204])]; lo = [x / 1e6 for x in struct.unpack(">3i", r[204:216])]
        return la, lo
def main(zipruta, salida, modo):
    zf = zipfile.ZipFile(zipruta); esc = os.path.basename(zipruta).split("-WBD")[0]
    res = {}
    for f in range(1, 6):
        nom = [n for n in zf.namelist() if n.startswith("IMG-HH") and n.endswith("-F%d" % f)][0]
        m = Miembro(zf, nom)
        lin = np.arange(0, m.nlin, 200); dentro = []
        for l in lin:
            la, lo = m.prefijo(int(l))
            if la[1] == 0: dentro.append(False); continue
            dentro.append(min(la) <= LAT1 + 0.03 and max(la) >= LAT0 - 0.03 and min(lo) <= LON1 + 0.03 and max(lo) >= LON0 - 0.03)
        idx = np.nonzero(dentro)[0]
        if len(idx) == 0:
            print("F%d no toca" % f); continue
        u = np.linspace(0, 1, m.npix); cq = lambda f0, f5, f1: (f0, -3 * f0 + 4 * f5 - f1, 2 * f0 - 4 * f5 + 2 * f1)
        fino = []
        for l in range(max(0, int(lin[idx[0]]) - 200), min(m.nlin, int(lin[idx[-1]]) + 200), 25):
            la, lo = m.prefijo(l)
            if la[1] == 0: continue
            a_, b_, c_ = cq(*lo); LO = a_ + b_ * u + c_ * u * u; a_, b_, c_ = cq(*la); LA = a_ + b_ * u + c_ * u * u
            if ((LO >= LON0 - 0.03) & (LO <= LON1 + 0.03) & (LA >= LAT0 - 0.03) & (LA <= LAT1 + 0.03)).any(): fino.append(l)
        l0 = max(0, fino[0] - 100); l1 = min(m.nlin, fino[-1] + 100)
        # columnas: ubicar con la interpolacion cuadratica de los puntos de enlace en una linea central
        la, lo = m.prefijo((l0 + l1) // 2)
        u = np.linspace(0, 1, m.npix)
        c = lambda f0, f5, f1: (f0, -3 * f0 + 4 * f5 - f1, 2 * f0 - 4 * f5 + 2 * f1)
        a, b, cc = c(*lo); LON = a + b * u + cc * u * u
        cols = np.nonzero((LON >= LON0 - 0.04) & (LON <= LON1 + 0.04))[0]
        res["F%d" % f] = dict(lineas=[l0, l1], cols=[int(cols.min()), int(cols.max())] if len(cols) else None, nlin=m.nlin, npix=m.npix)
        print("F%d lineas %d-%d de %d; columnas %s de %d" % (f, l0, l1, m.nlin, res["F%d" % f]["cols"], m.npix))
        if modo == "recortar" and len(cols):
            c0, c1 = max(0, cols.min() - 300), min(m.npix, cols.max() + 300)
            for pol in ("HH", "HV"):
                mm = Miembro(zf, nom.replace("IMG-HH", "IMG-" + pol))
                raw = np.frombuffer(mm.leer(720 + l0 * m.lrec, (l1 - l0) * m.lrec), dtype=np.uint8).reshape(l1 - l0, m.lrec)
                iq = raw[:, 544 + 8 * c0:544 + 8 * c1].copy().view(">f4").astype("float32").reshape(l1 - l0, c1 - c0, 2)
                np.save(os.path.join(salida, "%s_F%d_%s_iq.npy" % (esc, f, pol)), iq)
                if pol == "HH": np.save(os.path.join(salida, "%s_F%d_prefijos.npy" % (esc, f)), raw[:, :216].copy())
            res["F%d" % f]["c0c1"] = [int(c0), int(c1)]
    if modo == "recortar":
        led = [n for n in zf.namelist() if n.startswith("LED")][0]
        open(os.path.join(salida, led), "wb").write(zf.read(led))
        open(os.path.join(salida, esc + "_summary.txt"), "wb").write(zf.read("summary.txt"))
        json.dump(res, open(os.path.join(salida, esc + "_recorte.json"), "w"), indent=1)
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
