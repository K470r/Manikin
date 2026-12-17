#!/usr/bin/env python3
"""El título muestra el fondo del planeta aprobado por Edwin (docs/img/menu/fondo_menu.png) sin cambios y las letras
del menú encima.

Compara la captura del emulador con el PNG en los 3 bits por canal que tiene la Genesis: la parte de arriba, donde no
hay letras, tiene que salir igual; en la fila de EMPEZAR (la elegida, en blanco) tiene que haber letras blancas.
Uso: python3 tests/check_menu.py CAPTURA.ppm [CAPTURA2.ppm ...]"""
import os
import sys
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
fondo = np.array(Image.open(os.path.join(ROOT, "docs/img/menu/fondo_menu.png")).convert("RGB")).astype(int) >> 5

for ruta in sys.argv[1:]:
    cap = np.array(Image.open(ruta).convert("RGB")).astype(int)
    if cap.shape[:2] != fondo.shape[:2]:
        cap = cap[:fondo.shape[0], :fondo.shape[1]]
    cap >>= 5
    arriba = (cap[:144] == fondo[:144]).all(axis=2).mean()
    if arriba < 0.97:
        sys.exit(f"FAIL: {ruta}: el fondo del título no coincide con fondo_menu.png ({arriba:.1%} de píxeles iguales)")
    fila = cap[24 * 8:25 * 8]
    blancos = (fila == 7).all(axis=2).sum()
    if blancos < 40:
        sys.exit(f"FAIL: {ruta}: no se ve EMPEZAR en blanco en la fila 24 ({blancos} píxeles blancos)")
    print(f"OK: {ruta}: fondo del planeta {arriba:.1%} igual, {blancos} píxeles de letra blanca")
