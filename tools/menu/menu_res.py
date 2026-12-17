#!/usr/bin/env python3
"""Recursos de la pantalla de título y de opciones a partir del fondo aprobado por Edwin (17 dic).

El fondo (docs/img/menu/fondo_menu.png, 320x224, índice = paleta x 16 + color; lo hace tools/menu/fondo_menu.py
desde art/edwin/menu_fondo.png) se copia tal cual a res/gfx/menu_fondo.png: el arte no cambia. Sus paletas 0 a 2
son del fondo y la 3 es la del texto (blanco, cian y gris).

Para que las letras se lean encima del dibujo, la fuente del juego (res/gfx/fuente.png y acentos.png, con fondo
opaco) se pasa a una fuente transparente con contorno negro y sombra, en tres colores de la paleta 3:
  variante 0 blanco (la fila elegida), 1 cian (títulos), 2 gris (el resto)
cada una con 96 letras ASCII y 16 con tilde (112 tiles), en res/gfx/fuente_menu.png. El nombre SERA va al doble de
tamaño en res/gfx/menu_sera.png. inc/menu_gen.h lleva las 4 paletas.

Uso: python3 tools/menu/menu_res.py"""
import os
import shutil
import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FONDO = os.path.join(RAIZ, "docs/img/menu/fondo_menu.png")
COLORES = (1, 2, 3)          # blanco, cian, gris en la paleta 3
NEGRO = 4


def glifos():
    f = np.array(Image.open(os.path.join(RAIZ, "res/gfx/fuente.png")))
    a = np.array(Image.open(os.path.join(RAIZ, "res/gfx/acentos.png")))
    t = [f[r * 8:r * 8 + 8, c * 8:c * 8 + 8] == 5 for r in range(f.shape[0] // 8) for c in range(16)]
    t += [a[0:8, c * 8:c * 8 + 8] == 5 for c in range(16)]
    return t


def con_borde(m, color, sombra=1):
    """Letra (máscara) -> índices: la letra en su color, contorno negro de 1 px y sombra abajo a la derecha."""
    h, w = m.shape
    p = np.pad(m, 1)
    borde = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            borde |= p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    sp = np.pad(m, sombra)[0:h, 0:w]                     # desplazada abajo a la derecha
    out = np.zeros(m.shape, np.uint8)
    out[(borde | sp) & ~m] = NEGRO
    out[m] = color
    return out


def guardar(idx, pal, ruta):
    im = Image.fromarray(idx, "P")
    flat = [c for rgb in pal for c in rgb]
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(ruta)


def main():
    fondo = Image.open(FONDO)
    shutil.copyfile(FONDO, os.path.join(RAIZ, "res/gfx/menu_fondo.png"))
    pal = np.array(fondo.getpalette()[:192]).reshape(64, 3)
    pal16 = [tuple(int(v) for v in c) for c in pal[48:64]]
    g = glifos()
    tiles = [con_borde(m, c) for c in COLORES for m in g]
    n = len(tiles)
    filas = (n + 15) // 16
    img = np.zeros((filas * 8, 128), np.uint8)
    for i, t in enumerate(tiles):
        img[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8] = t
    guardar(img, pal16, os.path.join(RAIZ, "res/gfx/fuente_menu.png"))
    # SERA al doble: cada letra de 16x16 con 2 px entre letras, contorno y sombra de 2 px
    letras = [g[ord(ch) - 32] for ch in "SERA"]
    W, H = 9 * 8, 3 * 8
    m = np.zeros((H, W), bool)
    for k, l in enumerate(letras):
        big = np.kron(l, np.ones((2, 2), bool))
        m[2:18, 1 + k * 18:17 + k * 18] |= big
    sera = con_borde(m, 1, sombra=2)
    guardar(sera, pal16, os.path.join(RAIZ, "res/gfx/menu_sera.png"))
    h = ["/* Generado por tools/menu/menu_res.py: no editar a mano. Solo lo incluye src/main.c. */", "#pragma once",
         f"#define MENU_FUENTE_VARIANTE {len(g)}   /* tiles por color de la fuente del menú */",
         f"#define MENU_SERA_TW {W // 8}", f"#define MENU_SERA_TH {H // 8}",
         "static const u16 pal_menu[64] = {"]
    for p in range(4):
        h.append("    " + ", ".join("0x%03X" % (((b >> 5) << 9) | ((gg >> 5) << 5) | ((r >> 5) << 1))
                                     for (r, gg, b) in pal[p * 16:p * 16 + 16]) + ",")
    h.append("};")
    open(os.path.join(RAIZ, "inc/menu_gen.h"), "w").write("\n".join(h) + "\n")
    print(n, "tiles de fuente;", "paleta 3:", pal16[:5])


if __name__ == "__main__":
    main()
