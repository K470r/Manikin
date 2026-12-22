#!/usr/bin/env python3
"""Sprites de los objetos del nivel 1 en PAL3 del nivel 1 (inc/pal_n1.h): fragmento de código, celda de batería,
Chispa y Barrida (las mejoras de las vitrinas), orbe de energía, tiro del soldado, espora de la vaina, chorro de
vapor y chispazos del cable pelado. Se dibujan píxel a píxel con contorno negro; las piezas de cada uno van juntas.

Uso: python3 tools/objetos/sprites_objetos.py   (escribe res/sprite/ob_*.png y docs/img/objetos_nivel1.png)"""
import os, re, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
L = [0, 36, 73, 109, 146, 182, 219, 255]
pal = [int(v, 16) for v in re.search(r"\{(.*)\}", open(os.path.join(R, "inc/pal_n1.h")).read()).group(1).split(",")]
RGB = [(L[(v >> 1) & 7], L[(v >> 5) & 7], L[(v >> 9) & 7]) for v in pal]
K, OSC, GRIS, LILA, BLANCO, MORADO, ROJO, ROJO_O, AMAR, MORADO_M, VERDE, HUESO, AZUL, CIAN, CIAN_C = range(1, 16)


def contorno(a):
    """borde negro de un píxel alrededor de lo dibujado (sin tocar lo que ya hay)"""
    m = a > 0
    b = np.zeros_like(m)
    b[1:] |= m[:-1]; b[:-1] |= m[1:]; b[:, 1:] |= m[:, :-1]; b[:, :-1] |= m[:, 1:]
    a[b & ~m] = K
    return a


def fragmento(f):
    a = np.zeros((16, 16), np.uint8)
    for y in range(2, 14):                    # rombo alargado de cristal
        w = min(y - 1, 14 - y, 4)
        a[y, 8 - w:8 + w] = AZUL
        a[y, 8 - w:8] = CIAN
        if w > 1: a[y, 8 - w + 1:8 - 1] = CIAN_C if y < 8 else CIAN
    a[4:12, 7] = BLANCO if f == 0 else CIAN_C   # veta de datos
    a[6, 9] = a[9, 6] = CIAN_C
    if f == 0: a[3, 6] = a[2, 7] = BLANCO        # destello
    else: a[12, 9] = BLANCO
    return contorno(a)


def celda():
    a = np.zeros((24, 16), np.uint8)
    a[4:22, 4:12] = GRIS; a[4:22, 4:6] = LILA; a[4:22, 10:12] = OSC
    a[2:4, 6:10] = GRIS; a[2, 7:9] = BLANCO      # borne
    for y in (8, 12, 16): a[y:y + 2, 5:11] = VERDE
    a[8, 5:7] = a[12, 5:7] = a[16, 5:7] = BLANCO
    a[20:22, 4:12] = OSC
    return contorno(a)


def chispa(f):
    a = np.zeros((16, 16), np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    d = np.hypot(yy - 7.5, xx - 7.5)
    a[d < 5.5] = AMAR; a[d < 3.5] = BLANCO
    rayos = [(1, 7), (3, 12), (7, 14), (12, 12), (14, 8), (12, 3), (8, 1), (3, 3)]
    for k, (y, x) in enumerate(rayos):
        if (k + f) % 2 == 0: a[y, x] = AMAR
    return contorno(a)


def barrida():
    a = np.zeros((16, 16), np.uint8)
    a[3:13, 2:14] = GRIS; a[3:5, 2:14] = LILA; a[11:13, 2:14] = OSC
    for i, x in enumerate((4, 8)):                # dos flechas hacia adelante
        a[6:10, x:x + 2] = CIAN
        a[7:9, x + 2:x + 4] = CIAN_C
    a[5, 12] = a[10, 12] = BLANCO
    return contorno(a)


def orbe(f):
    a = np.zeros((8, 8), np.uint8)
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(yy - 3.5, xx - 3.5)
    a[d < 3.2] = VERDE; a[d < 1.6] = BLANCO if f == 0 else VERDE
    a[2, 2] = BLANCO
    return contorno(a)


def tiro(f):
    a = np.zeros((8, 8), np.uint8)
    a[3:5, 0:7] = ROJO; a[3:5, 4:7] = HUESO if f == 0 else ROJO
    a[2, 2:6] = ROJO_O; a[5, 2:6] = ROJO_O
    return contorno(a)


def espora(f):
    a = np.zeros((8, 8), np.uint8)
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(yy - 3.5, xx - 3.5)
    a[d < 3.0] = ROJO_O; a[d < 2.0] = HUESO if f == 0 else ROJO
    a[1, 4] = a[6, 3] = ROJO
    return contorno(a)


def vapor(f):
    a = np.zeros((64, 16), np.uint8)
    rng = np.random.default_rng(7 + f)
    for y in range(64):
        w = 2 + (63 - y) * 6 // 63                 # se abre hacia arriba
        c = 8 + int(round(np.sin((y + f * 5) / 6.0) * 1.5))
        x0, x1 = max(0, c - w), min(16, c + w)
        a[y, x0:x1] = CIAN_C
        a[y, max(0, c - w // 2):min(16, c + w // 2)] = BLANCO
        # se deshilacha arriba
        if y < 24:
            m = rng.random(x1 - x0) < (24 - y) / 30
            a[y, x0:x1][m] = 0
    return a


def chispazo(f):
    a = np.zeros((16, 16), np.uint8)
    pts = [(14, 4), (11, 6), (9, 4), (6, 7), (4, 5), (2, 8)] if f == 0 else [(14, 11), (12, 9), (9, 11), (7, 8), (4, 10), (2, 7)]
    for (y0, x0), (y1, x1) in zip(pts, pts[1:]):
        for t in np.linspace(0, 1, 8):
            a[int(round(y0 + (y1 - y0) * t)), int(round(x0 + (x1 - x0) * t))] = AMAR
    a[pts[2]] = BLANCO; a[pts[4]] = BLANCO
    return contorno(a)


HOJAS = {
    "ob_fragmento": [fragmento(0), fragmento(1)],
    "ob_celda": [celda()],
    "ob_chispa": [chispa(0), chispa(1)],
    "ob_barrida": [barrida()],
    "ob_orbe": [orbe(0), orbe(1)],
    "ob_tiro": [tiro(0), tiro(1)],
    "ob_espora": [espora(0), espora(1)],
    "ob_vapor": [vapor(0), vapor(1)],
    "ob_chispazo": [chispazo(0), chispazo(1)],
}


def main():
    plano = [c for rgb in RGB for c in rgb]
    filas = []
    for nom, cuadros in HOJAS.items():
        tira = np.concatenate(cuadros, axis=1)
        im = Image.fromarray(tira, "P"); im.putpalette(plano)
        im.save(os.path.join(R, "res/sprite", nom + ".png"), transparency=0)
        filas.append(tira)
        print(nom, tira.shape)
    W = max(t.shape[1] for t in filas) + 8
    H = sum(t.shape[0] + 8 for t in filas)
    hoja = np.full((H, W, 3), 48, np.uint8); y = 4
    lut = np.array(RGB, np.uint8)
    for t in filas:
        c = lut[t]; m = t > 0
        hoja[y:y + t.shape[0], 4:4 + t.shape[1]][m] = c[m]; y += t.shape[0] + 8
    Image.fromarray(hoja).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(R, "docs/img/objetos_nivel1.png"))


if __name__ == "__main__":
    main()
