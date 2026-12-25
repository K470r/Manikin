#!/usr/bin/env python3
"""Las bocanadas de humo (res/sprite/humo.png): 4 cuadros de 32x32. 0 y 1, humo iluminado (color 14: aclara lo de atrás);
2 y 3, humo oscuro (color 15: lo oscurece). El borde se deshace con trama. Ver src/humo.c.

Uso: python3 tools/art/humo.py"""
import os
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32


def cuadro(bolas, tope):
    """Suma de bolas (x, y, radio x, radio y) -> dónde hay humo."""
    y, x = np.mgrid[0:32, 0:32] + 0.5
    d = np.zeros((32, 32))
    for cx, cy, rx, ry in bolas: d = np.maximum(d, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)
    return np.clip(d * 1.6, 0, tope) > np.tile(B4, (8, 8))


CHICA = [(12, 17, 12, 5), (21, 14, 10, 4)]
GRANDE = [(9, 18, 11, 6), (17, 13, 14, 7), (24, 19, 10, 6), (14, 23, 9, 5)]


def main():
    v = np.zeros((32, 128), np.uint8)
    for i, (b, tope, c) in enumerate(((CHICA, 0.3, 14), (GRANDE, 0.45, 14), (CHICA, 0.45, 15), (GRANDE, 0.75, 15))):
        v[:, i * 32:i * 32 + 32] = cuadro(b, tope) * c
    p = os.path.join(RAIZ, "res", "sprite", "brasa.png")            # la paleta de los objetos
    im = Image.fromarray(v, "P"); im.putpalette(Image.open(p).getpalette()); im.save(os.path.join(RAIZ, "res", "sprite", "humo.png"))


if __name__ == "__main__":
    main()
