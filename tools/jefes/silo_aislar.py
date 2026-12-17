#!/usr/bin/env python3
"""Silo-Hidra (17 dic): saca el jefe de la composición de Edwin sobre negro, para jefe_planos.py.

Edwin mandó el interior del silo solo (plano A) y la composición final (silo + torso + tres cuellos con cabezas +
misiles y láser). El jefe es lo que cambia entre las dos: la diferencia (con 2 píxeles de tolerancia de posición,
porque el fondo de las dos no es idéntico al píxel), cerrada, con los huecos chicos rellenos y sin pedacitos (lluvia
y agua). Abajo, donde el torso sale del agua detrás de la baranda, se cierra menos: la baranda queda en el plano A
delante del torso.
Uso: python3 tools/jefes/silo_aislar.py FONDO.png COMPOSICION.png SALIDA.png
"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter

UMBRAL = 0.15
BANDA = 588          # desde aquí hacia abajo (agua y baranda) se cierra menos y no se rellenan huecos
FONDO_AGUA = 640     # nada del jefe por debajo
HUECO_MAX = 9000     # huecos de menos de esto (píxeles) son del jefe
PEDAZO_MIN = 500     # pedazos de menos de esto son lluvia o salpicaduras
CONTORNO = [(120, 150), (1110, 150), (1110, 520), (980, 530), (840, 470), (800, 520), (790, 580), (775, 640),
            (430, 640), (430, 570), (120, 590)]


def piezas(m):
    """Etiquetas de las piezas conectadas (4 vecinos) con relleno por PIL: cada pieza toma un tono distinto."""
    im = Image.fromarray(m.astype(np.int32) * -1, "I")
    n = 0
    for y, x in zip(*np.nonzero(m)):
        if im.getpixel((int(x), int(y))) == -1:
            n += 1; ImageDraw.floodfill(im, (int(x), int(y)), n)
    return np.asarray(im), n


def main():
    a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float) / 255
    c = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(float) / 255
    d = np.full(a.shape[:2], 9.0)
    for dy in (-2, 0, 2):
        for dx in (-2, 0, 2):
            d = np.minimum(d, np.abs(np.roll(np.roll(a, dy, 0), dx, 1) - c).max(-1))
    env = Image.new("L", d.shape[::-1], 0); ImageDraw.Draw(env).polygon(CONTORNO, fill=255)
    env = np.asarray(env) > 127
    crudo = (d > UMBRAL) & env

    def cerrar(m, r):
        im = Image.fromarray(m.astype(np.uint8) * 255)
        return np.asarray(im.filter(ImageFilter.MaxFilter(r)).filter(ImageFilter.MinFilter(r))) > 127
    m = cerrar(crudo, 11)
    # huecos chicos (que no tocan el borde) -> jefe
    et, n = piezas(~m)
    tam = np.bincount(et.ravel(), minlength=n + 1)
    hueco = (tam[et] < HUECO_MAX) & ~m
    m = m | hueco
    # pedacitos sueltos fuera
    et, n = piezas(m)
    tam = np.bincount(et.ravel(), minlength=n + 1)
    m &= tam[et] >= PEDAZO_MIN
    # abajo: el torso entre los barrotes de la baranda
    abajo = np.zeros_like(m); abajo[BANDA:] = True
    m[abajo] = (cerrar(crudo, 3) & m)[abajo]
    m[FONDO_AGUA:] = False
    out = c * m[..., None]
    out[m] = np.maximum(out[m], 0.06)        # nada del jefe queda tan negro que se confunda con el fondo vacío
    Image.fromarray((out * 255).astype(np.uint8)).save(sys.argv[3])


if __name__ == "__main__":
    main()
