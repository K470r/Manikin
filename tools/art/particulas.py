#!/usr/bin/env python3
"""Sprites de partículas (paleta de objetos, PAL3):
  res/sprite/lluvia.png  8x32, 2 cuadros: gotas inclinadas por el viento (base militar)
  res/sprite/brasa.png   8x8, 8 cuadros: 0-3 brasa que parpadea (magma, incendios), 4-7 pulso cian (estación de recarga)
Uso: python3 tools/art/particulas.py   (desde la raíz del repo)"""
from PIL import Image

PAL = Image.open("res/sprite/cable.png").getpalette()[:48]   # la paleta de objetos (PAL3)
GRIS, CLARO, BLANCO = 3, 4, 5
ROJO_OSC, ROJO, NARANJA, AMARILLO = 6, 7, 8, 9
CIAN, CIAN_CLARO = 14, 15


def png(w, h, pix, ruta):
    im = Image.new("P", (w, h), 0)
    im.putpalette(PAL + [0] * (768 - len(PAL)))
    for (x, y), c in pix.items():
        im.putpixel((x, y), c)
    im.save(ruta)


def lluvia():
    pix = {}
    gotas = [[(6, 1, 8), (2, 14, 7), (5, 22, 6)], [(4, 4, 7), (7, 12, 6), (1, 21, 8)]]
    for k, fr in enumerate(gotas):
        for (x0, y0, largo) in fr:
            for i in range(largo):
                x = x0 - i // 3
                if 0 <= x < 8 and y0 + i < 32:
                    pix[(k * 8 + x, y0 + i)] = CLARO if i >= largo - 2 else GRIS
    png(16, 32, pix, "res/sprite/lluvia.png")


def brasa():
    pix = {}
    def punto(k, cx, cy, nucleo, halo, r):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if abs(dx) + abs(dy) <= r:
                    pix[(k * 8 + cx + dx, cy + dy)] = halo
        pix[(k * 8 + cx, cy)] = nucleo
    punto(0, 4, 4, AMARILLO, NARANJA, 1)
    punto(1, 4, 4, AMARILLO, NARANJA, 2); pix[(1 * 8 + 4, 4)] = BLANCO
    punto(2, 4, 4, NARANJA, ROJO, 1)
    punto(3, 4, 4, ROJO, ROJO_OSC, 1)
    punto(4, 4, 4, CIAN_CLARO, CIAN, 1)
    punto(5, 4, 4, BLANCO, CIAN, 2); pix[(5 * 8 + 4, 3)] = CIAN_CLARO; pix[(5 * 8 + 4, 5)] = CIAN_CLARO
    punto(6, 4, 4, CIAN_CLARO, CIAN, 1)
    punto(7, 4, 4, CIAN, CIAN, 0)
    png(64, 8, pix, "res/sprite/brasa.png")


if __name__ == "__main__":
    lluvia(); brasa()
