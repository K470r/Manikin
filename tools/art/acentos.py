#!/usr/bin/env python3
"""Letras con tilde para los textos en español: á é í ó ú ñ Á É Í Ó Ú Ñ ¿ ¡ ü Ü.

Salen de res/gfx/fuente.png (la fuente de SGDK con fondo opaco): se toma la letra base y se le pone el acento.
Las minúsculas tienen dos filas libres arriba; a las mayúsculas se les quita una fila del medio para que quepa.
Sale res/gfx/acentos.png (16 tiles en fila, mismo orden que ACENTOS en src/textos.c).
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
src = Image.open(os.path.join(ROOT, "res/gfx/fuente.png"))
F = np.array(src)
FONDO, TINTA = 1, 5


def letra(c):
    i = ord(c) - 32
    r, k = divmod(i, 16)
    return F[r * 8:r * 8 + 8, k * 8:k * 8 + 8].copy()


def marca(g, filas, patron):
    for f, p in zip(filas, patron):
        for x, ch in enumerate(p):
            if ch == "#": g[f, x] = TINTA
    return g


AGUDO = ["....##..", "...##..."]
TILDE = ["..##.#..", ".#.##..."]
DIER = [".##..##."]


def minus(c, acento):
    g = letra(c)
    g[0:2] = FONDO
    if acento is DIER: return marca(g, [0], DIER)
    return marca(g, [0, 1], acento)


def mayus(c, acento):
    g = letra(c)
    filas = [r for r in range(1, 7)]
    # se quita una fila repetida (igual a la de al lado) para que la letra quepa en 5 filas
    quitar = next((r for r in range(2, 7) if (g[r] == g[r - 1]).all()), 3)
    cuerpo = g[[r for r in filas if r != quitar]]
    out = np.full((8, 8), FONDO, np.uint8)
    out[2:7] = cuerpo
    patron = {id(AGUDO): ["....##.."], id(TILDE): ["..####.."], id(DIER): [".##..##."]}[id(acento)]
    return marca(out, [0], patron)


def invertida(c):
    g = np.flipud(np.fliplr(letra(c))) if c == "?" else np.flipud(letra(c))
    return g


g = [minus("a", AGUDO), minus("e", AGUDO), minus("i", AGUDO), minus("o", AGUDO), minus("u", AGUDO), minus("n", TILDE),
     mayus("A", AGUDO), mayus("E", AGUDO), mayus("I", AGUDO), mayus("O", AGUDO), mayus("U", AGUDO), mayus("N", TILDE),
     invertida("?"), invertida("!"), minus("u", DIER), mayus("U", DIER)]
# la "i" con tilde va sin su punto
gi = letra("i"); gi[0:3] = FONDO; g[2] = marca(gi, [0, 1], AGUDO)
img = Image.fromarray(np.hstack(g).astype(np.uint8), "P")
img.putpalette(src.getpalette())
img.save(os.path.join(ROOT, "res/gfx/acentos.png"))
for k, gl in enumerate(g):
    print("áéíóúñÁÉÍÓÚÑ¿¡üÜ"[k]); print("\n".join("".join("#" if v == TINTA else "." for v in row) for row in gl))
