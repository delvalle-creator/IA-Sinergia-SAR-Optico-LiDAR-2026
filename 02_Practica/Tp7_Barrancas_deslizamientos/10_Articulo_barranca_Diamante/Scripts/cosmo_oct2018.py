# -*- coding: utf-8 -*-
"""Retrodispersion COSMO-SkyMed de octubre de 2018 por zona (Himage 12, 15, 18 y 19/10; Spotlight 20/10).
Entradas: productos SNAP calibrados y corregidos por el terreno con el MDE del IGN (carpeta CRACK DETECTION,
HImage/Processsing y SpotLight/Processing), reproyectados a EPSG:5347 (3 m Himage, 1 m Spotlight, bilineal).
Zonas: cicatriz, deposito, escarpa de control y nivel aterrazado del VANT 2018 (Tp7); anillo de 15 m alrededor de la cicatriz.
Medias en lineal pasadas a dB; cociente 19/10 - 15/10 (misma geometria HI_24) como mediana por zona.
Salidas: himage_oct2018_por_zona.csv y spotlight_por_zona.csv."""
