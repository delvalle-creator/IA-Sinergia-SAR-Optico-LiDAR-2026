# -*- coding: utf-8 -*-
"""Recorta sobre Diamante (±6 km del centro de la barranca) los productos NISAR L2 GUNW (banda L, HH) y guarda
un .npz por par en Datos_NISAR_GUNW_asc/recortes: fase desenrollada (80 m), coherencia, componentes conexas,
pantalla ionosférica, interferograma envuelto (20 m) y su coherencia, coordenadas, EPSG, fechas y la
geometría (vectores LOS e incidencia) interpolada al centro del recorte.
Uso: python nisar_gunw_recorte.py <carpeta con los .h5>"""
import sys, os, glob, re, json
import numpy as np, h5py
LON, LAT, R = -60.65, -32.067, 6000.0
def utm(lon, lat, epsg):
    # conversión directa lon/lat -> UTM sur (zona del EPSG 327zz), sin pyproj
    zone = epsg - 32700; k0 = 0.9996; a = 6378137.0; f = 1/298.257223563; e2 = f*(2-f); ep2 = e2/(1-e2)
    lon0 = np.radians(-183 + 6*zone); p = np.radians(lat); l = np.radians(lon)
    N = a/np.sqrt(1-e2*np.sin(p)**2); T = np.tan(p)**2; C = ep2*np.cos(p)**2; A = np.cos(p)*(l-lon0)
    M = a*((1-e2/4-3*e2**2/64-5*e2**3/256)*p-(3*e2/8+3*e2**2/32+45*e2**3/1024)*np.sin(2*p)+(15*e2**2/256+45*e2**3/1024)*np.sin(4*p)-(35*e2**3/3072)*np.sin(6*p))
    x = k0*N*(A+(1-T+C)*A**3/6+(5-18*T+T**2+72*C-58*ep2)*A**5/120)+500000
    y = k0*(M+N*np.tan(p)*(A**2/2+(5-T+9*C+4*C**2)*A**4/24+(61-58*T+T**2+600*C-330*ep2)*A**6/720))+10000000
    return x, y
def cut(g, x0, y0):
    x = g['xCoordinates'][:]; y = g['yCoordinates'][:]
    ix = np.where(np.abs(x-x0) <= R)[0]; iy = np.where(np.abs(y-y0) <= R)[0]
    return x[ix], y[iy], slice(iy[0], iy[-1]+1), slice(ix[0], ix[-1]+1)
out = os.path.join(sys.argv[1], 'recortes')
os.makedirs(out, exist_ok=True)
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'NISAR_L2_PR_GUNW_*.h5'))):
    nombre = os.path.basename(f)[:-3]; dst = os.path.join(out, nombre + '_Diamante.npz')
    if os.path.exists(dst): continue
    d = re.findall(r'(\d{8})T\d{6}', nombre); ref, sec = d[0], d[2]
    with h5py.File(f, 'r') as h:
        G = h['science/LSAR/GUNW/grids/frequencyA']
        epsg = int(G['unwrappedInterferogram/projection'][()])
        x0, y0 = utm(LON, LAT, epsg)
        U = G['unwrappedInterferogram']; xu, yu, sy, sx = cut(U, x0, y0)
        W = G['wrappedInterferogram'];  xw, yw, wy, wx = cut(W, x0, y0)
        rg = h['science/LSAR/GUNW/metadata/radarGrid']
        geo = {}
        for k in ('incidenceAngle', 'losUnitVectorX', 'losUnitVectorY'):
            a = rg[k][:]; gx = rg['xCoordinates'][:]; gy = rg['yCoordinates'][:]
            i = np.argmin(np.abs(gy-y0)); j = np.argmin(np.abs(gx-x0)); geo[k] = float(a[a.shape[0]//2, i, j])
        wl = float(h['science/LSAR/GUNW/grids/frequencyA/centerFrequency'][()]); wl = 299792458.0/wl
        np.savez_compressed(dst, unw=U['HH/unwrappedPhase'][sy, sx], coh=U['HH/coherenceMagnitude'][sy, sx],
                            cc=U['HH/connectedComponents'][sy, sx], iono=U['HH/ionospherePhaseScreen'][sy, sx],
                            valid=(U['HH/validDataMask'][sy, sx] if 'validDataMask' in U['HH'] else U['mask'][sy, sx]), xu=xu, yu=yu,
                            ifg20=W['HH/wrappedInterferogram'][wy, wx], coh20=W['HH/coherenceMagnitude'][wy, wx], xw=xw, yw=yw,
                            epsg=epsg, ref=ref, sec=sec, wavelength=wl, **geo)
        print(nombre[:60], ref, sec, epsg, 'unw', len(yu), len(xu), 'ifg20', len(yw), len(xw), {k: round(v, 3) for k, v in geo.items()})
