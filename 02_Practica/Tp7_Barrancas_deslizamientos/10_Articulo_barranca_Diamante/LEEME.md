# Artículo sobre la barranca de Diamante: scripts, tablas y capas

Material del artículo en preparación que continúa el Tp7: la barranca del río Paraná en
Diamante vista con radar en bandas X, C y L, ortofoto y vehículo aéreo no tripulado (VANT)
del IGN, altimetría láser satelital (ICESat-2 y GEDI), Sentinel-2 e imágenes submétricas,
de 2005 a 2026. **No hace falta para la clase**: sirve para ver cómo sigue el análisis del
práctico y para revisar cada cifra. El texto y las figuras del artículo no están acá.

## Punto de partida

El trabajo se apoya en el estudio geológico y geotécnico de Soffiantini y Brunetto (2023),
que clasifica el proceso como una expansión lateral y da las tasas de retroceso de 1919–2018
y los desplazamientos medidos en 2019. Los datos de satélite y del VANT se comparan con esos
valores, que se citan siempre como de esos autores.

Soffiantini, J. y Brunetto, E. (2023). Retroceso de la barranca del río Paraná en la costa
de la ciudad de Diamante, Entre Ríos. Evidencias geomecánicas, controles y evolución temporal
del proceso de remoción en masa. *Revista de la Asociación Geológica Argentina*, 80(2),
217–239. https://revista.geologica.org.ar/raga/article/view/1656

## Capas (`Capas/`, GeoPackage, EPSG:5347, POSGAR 2007 faja 5)

| Archivo | Qué es |
|---|---|
| `frente_2013.gpkg` | Frente de barranca de 2013, digitalizado sobre la ortofoto del IGN de 0,40 m con apoyo del MDE de 5 m: 5 tramos, 2.127 m |
| `frente_2013_2018_Cristo_Pescador.gpkg` | Frentes de 2013 y 2018 en el tramo del Cristo Pescador |
| `linea_de_base.gpkg`, `transectas_20m.gpkg` | Línea de base (curva de 38 m suavizada) y 258 transectas cada 20 m |
| `E1_cicatriz_y_deposito_VANT2018.gpkg` | Cicatriz y depósito de 2018, trazados sobre el modelo de superficie del VANT del 13/10/2018 |
| `E1_control_escarpa_VANT2018.gpkg`, `E1_zona_estable_VANT2018.gpkg` | Escarpa de control y nivel aterrazado estable |
| `E1_corredor_escarpa_VANT2018.gpkg` | Corredor de ±25 m del frente |
| `grieta_2018.gpkg` | Grieta relevada en el curso de 2018 (107 m) |

## Tablas (`Tablas/`, CSV)

| Archivo | Contenido |
|---|---|
| `frente_por_transecta.csv` | Posición del frente en 2013 y 2018 por transecta, tramo y aceptación (`cic`: cruza la cicatriz; `gri`: cruza la grieta) |
| `retroceso_reanalisis_w10_d3.csv` | Retroceso con el modelo de superficie filtrado de árboles y construcciones (`retf`, en m): es el que usa el artículo |
| `sensibilidad_retroceso_control.csv` | El mismo retroceso con otras ventanas y caídas, y con dos controles |
| `coherencia_por_zona.csv` | Coherencia de los pares X, C y L de 2018 por zona |
| `coh_C_pares12d.csv` | Coherencia en banda C de los 39 pares de 12 días: 2 de 2018 y 37 de 2025–2026 |
| `alos2_por_zona.csv`, `alos2_2022_por_zona.csv` | ALOS-2 ScanSAR, sobre las muestras originales: pares 04/09–16/10/2018 y 15/02–29/03/2022 |
| `alos2_coherencia_2018_2022.csv` | Coherencia ALOS-2 de los dos pares en la grilla de 10 m (`p03`: % de píxeles con 0,3 o más) |
| `cosmo_correlacion_amplitudes_oct2018.csv` | Correlación de amplitudes COSMO-SkyMed y umbral de detección |
| `himage_oct2018_por_zona.csv`, `spotlight_por_zona.csv` | Retrodispersión COSMO-SkyMed de octubre de 2018 |
| `s1gbm_por_zona_5347.csv` | Retrodispersión Sentinel-1 media de 2016–2017 (S1GBM) |
| `saocom_por_zona.csv` | Polarimetría SAOCOM del 22/09/2026 (dB relativos, sin calibración absoluta) |
| `nisar_acumulado_por_zona.csv` | Desplazamiento acumulado de NISAR en la línea de vista, 20/06 al 05/12/2026 (mm, positivo hacia el satélite, relativo al interior) |
| `control_laser_por_pendiente.csv` | ICESat-2 y GEDI menos el MDE del IGN de 2013, por pendiente |
| `E1_control_mde_icesat2_segmentos.csv`, `control_mde_gedi_disparos.csv` | Los segmentos y disparos con los que se hizo la tabla anterior |
| `control_mde_lidar_resumen.csv` | Los mismos datos láser frente a distintos modelos de elevación |
| `suelo_desnudo_por_fecha.csv` | Fracción de suelo desnudo en las imágenes submétricas de 2005 a 2026 |
| `ndvi_serie_zonas.csv` | NDVI de Sentinel-2 por zona y fecha |
| `isla_s2_por_escena.csv`, `isla_s2_por_anio.csv` | Superficie de la isla del cauce frente a la cicatriz |
| `embeddings_por_zona.csv`, `embeddings_semejanza.csv`, `aef_*.csv` | Cambio de las representaciones vectoriales AlphaEarth. La columna `p` de `aef_cambio_razon.csv` no se usa en el artículo: los píxeles vecinos no son independientes |

## Scripts (`Scripts/`)

| Paso | Scripts |
|---|---|
| Comunes | `rutas.py`, `common.py`, `figbase.py`, `geo_utils.py` |
| Frente de barranca y retroceso | `brink.py`, `brink_fino.py`, `reanalisis_retroceso.py`, `sensibilidad_control.py` |
| Cambio de cota y volumen | `volumen.py` |
| Control con láser | `control_laser_y_sectores.py`, `gedi_control_mde.py`, `gedi_cerca_de_la_cicatriz.py`, `icesat2_segmentos_2025.py` |
| Coherencia X, C y L | `coherencia_por_zona.py`, `coherencia_C_todos_los_pares.py`, `alos2_zip_recorte.py`, `alos2_scansar_par.py`, `alos2_scansar_par_2022.py` |
| Amplitud y geometría | `cosmo_oct2018.py`, `cosmo_correlacion_amplitudes_2018.py`, `s1gbm_por_zona.py`, `sombra_y_orientacion.py` |
| Deformación lenta (NISAR) | `nisar_gunw_recorte.py`, `nisar_serie.py` |
| SAOCOM y AlphaEarth | `saocom_y_representaciones_por_zona.py`, `aef_serie_2017_2025.py` |
| Óptico | `georef_ge.py`, `georef_ge2.py`, `desnudo.py`, `s2_agua_por_escena.py`, `isla_s2.py` |
| Figuras | `fig_01_…` a `fig_19_…`, con el número de la figura en el artículo |

**Cómo correrlos.** En el entorno `sar`, desde una carpeta de trabajo propia que tenga una
subcarpeta `figs`: los resultados se escriben ahí. La carpeta raíz del curso se cambia en
`rutas.py` o con la variable de entorno `CURSO_SAR_RAIZ`. Las capas y tablas de arriba se
leen de esta misma carpeta. Varios scripts leen además lo que escribe un paso anterior
(por ejemplo, `fig_16_nisar.py` necesita la salida de `nisar_serie.py`).

**Qué no está acá.** Las imágenes: ortofoto, MDE y modelo del VANT del IGN, COSMO-SkyMed
(ASI), SAOCOM (CONAE), ALOS-2 (JAXA), NISAR, HyP3, Sentinel-2, S1GBM e imágenes de Google
Earth. Parte viene en el disco externo del curso; el resto se pide o se baja de cada
proveedor, con sus condiciones de uso. Sin ellas no corren la mayoría de los scripts.
Tampoco está el programa con el que se extrajo la serie de NDVI de Sentinel-2: se publica
su resultado, `ndvi_serie_zonas.csv`.

## Para tener en cuenta

- La cicatriz mide unos 10 m de ancho: en banda C (40 m) toca 14 píxeles y en NISAR (20 m)
  tiene 4. El desplazamiento de NISAR es un indicio por confirmar, no una medición firme.
- El volumen y el retroceso son los del período 2013–2018, no sólo los del evento.
- Las cifras pueden cambiar con la revisión del artículo.
