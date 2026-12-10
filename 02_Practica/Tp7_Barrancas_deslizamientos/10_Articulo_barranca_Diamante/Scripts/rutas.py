# -*- coding: utf-8 -*-
"""Carpeta raíz del curso. Cámbiela aquí o con la variable de entorno CURSO_SAR_RAIZ (con / al final)."""
import os
RAIZ = os.environ.get("CURSO_SAR_RAIZ", "G:/CURSOS_CEREGEO_2026/")
_A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(os.sep, "/")
CAPAS = _A + "/Capas/"      # capas publicadas con el artículo
TABLAS = _A + "/Tablas/"    # tablas publicadas con el artículo
