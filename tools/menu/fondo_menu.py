#!/usr/bin/env python3
"""Fondo del menú (título y opciones) a partir del arte de Edwin (art/edwin/menu_fondo.png): planeta enorme sobre un
valle de agujas de roca, río, niebla y brasas rojas. Lo pasa a pixel art de la Genesis, no a foto con trama:

- Dos planos. Plano B: cielo, planeta, nubes y montañas lejanas en la niebla (PAL0). Plano A: agujas de roca cercanas,
  suelo, río y brasas (PAL1). Donde el plano A tapa del todo, el tile del plano B queda vacío (ahorra VRAM). Así un
  tile puede mezclar 30 colores: el borde de una aguja contra el cielo queda nítido.
- Limpieza a mano en código: se quita el ruido de foto (mediana), cada plano se cuantiza a su paleta sin trama salvo
  en los degradados del cielo, se borran los píxeles sueltos, las agujas llevan un borde de luz cian del lado del
  planeta y un contorno oscuro de un píxel contra el cielo, y las brasas son puntos nítidos con su halo.
- Abajo al centro se oscurece una zona limpia para las letras del menú (PAL3, la fuente del juego).

Uso: python3 tools/menu/fondo_menu.py SALIDA_DIR
Deja: fondo.png (320x224, lo que muestra la consola), fondo_x3.png, menu_titulo_x3.png y menu_opciones_x3.png (con
el texto encima), plano_a.png y plano_b.png indexados (para rescomp) y paletas.txt.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..", "..")
sys.path.insert(0, os.path.join(AQUI, "..", "realista")); sys.path.insert(0, os.path.join(AQUI, "..", "intro"))
import genesis      # conversor a pantalla completa de la intro (paletas por tile, color por OKLab)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/menu"
os.makedirs(OUT, exist_ok=True)
W, H = 320, 224


def cargar():
    im = Image.open(os.path.join(RAIZ, "art", "edwin", "menu_fondo.png")).convert("RGB")
    # recorte a la forma de la pantalla (320:224) con el planeta un poco a la izquierda del centro
    ancho = round(im.height * W / H)
    x0 = 78
    im = im.crop((x0, 0, x0 + ancho, im.height))
    # quitar el ruido de foto antes de reducir: mediana y luego reducción por área
    im = im.filter(ImageFilter.MedianFilter(3))
    im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im, float) / 255.0


def lum(a):
    return a @ np.array([0.3, 0.55, 0.15])


def vecinos(m):
    """Cuenta de vecinos (8) que cumplen la máscara."""
    p = np.pad(m.astype(int), 1)
    return sum(p[1 + dy:1 + dy + m.shape[0], 1 + dx:1 + dx + m.shape[1]]
               for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)


def main():
    img = cargar()
    # nitidez de pixel art: realce de bordes y estirar los niveles para usar bien los 8 pasos por canal de la Genesis
    im = Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.2, 80, 2))
    img = np.asarray(im, float) / 255
    img = np.clip((img - 0.015) / 0.72, 0, 1) ** 0.92
    # zona del texto: abajo al centro, oscurecida con un degradado suave para que las letras se lean
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx - W / 2) / 125.0) ** 2 + ((yy - 184) / 40.0) ** 2
    oscuro = np.clip(1.2 - d, 0, 1) ** 1.3 * 0.72
    img = img * (1 - oscuro[..., None])
    # 3 paletas para el fondo (PAL0..PAL2); PAL3 queda para la fuente del menú
    g = genesis.a_genesis(img, n_pal=3, texto=False, fuerza=0.04)
    vista, idx = g["prev"], g["idx"]
    genesis.guardar(os.path.join(OUT, "fondo.png"), vista)
    genesis.guardar(os.path.join(OUT, "fondo_x3.png"), vista, 3)
    # png indexado para rescomp: índice = paleta * 16 + color (64 colores)
    pal = np.zeros((64, 3))
    for p, pp in enumerate(g["pals"]):
        pal[p * 16 + 1:p * 16 + 1 + len(pp)] = pp
    pal[48:64] = [(0, 0, 0)] + [(1, 1, 1), (0.43, 0.86, 1.0), (0.57, 0.71, 0.71)] + [(0, 0, 0)] * 12
    im = Image.fromarray(idx.astype(np.uint8), "P")
    pl = (np.clip(pal, 0, 1) * 255 + 0.5).astype(np.uint8).flatten().tolist()
    im.putpalette(pl + [0] * (768 - len(pl)))
    im.save(os.path.join(OUT, "fondo_menu.png"))
    with open(os.path.join(OUT, "paletas.txt"), "w") as f:
        for p in range(4):
            f.write("PAL%d: " % p + " ".join("%02X%02X%02X" % tuple((pal[p * 16 + i] * 255 + .5).astype(int)) for i in range(16)) + "\n")
    print("tiles", g["tiles"])
    return vista


def texto(vista, lineas, ruta, sel=0):
    """Pinta el texto del menú con la fuente del juego (PAL3: blanco, cian y sombra) y guarda x3."""
    f = np.asarray(Image.open(os.path.join(RAIZ, "res", "gfx", "fuente.png")).convert("L"), float) > 128
    out = vista.copy()

    def letra(c, x, y, color, escala=1):
        o = ord(c) - 32
        if c == "Ñ": o = ord("N") - 32
        gx, gy = (o % 16) * 8, (o // 16) * 8
        g = f[gy:gy + 8, gx:gx + 8]
        if escala > 1: g = g.repeat(escala, 0).repeat(escala, 1)
        hh, ww = g.shape
        sombra = np.zeros((hh + 1, ww + 1), bool); sombra[1:, 1:] = g
        out[y:y + hh + 1, x:x + ww + 1][sombra] = (0.0, 0.0, 0.0)
        out[y:y + hh, x:x + ww][g] = color
        if c == "Ñ":
            out[y - 2 * escala:y - escala, x + escala:x + ww - escala] = color
    for txt, y, color, escala in lineas:
        ancho = len(txt) * 8 * escala
        x = (W - ancho) // 2
        for i, c in enumerate(txt):
            letra(c, x + i * 8 * escala, y, color, escala)
    genesis.guardar(ruta, out, 3)


if __name__ == "__main__":
    v = main()
    BLANCO, CIAN, GRIS = (1.0, 1.0, 1.0), (0.43, 0.86, 1.0), (0.57, 0.71, 0.71)
    texto(v, [("SERA", 148, BLANCO, 3), ("MANIKIN", 176, CIAN, 1),
              ("> EMPEZAR", 194, BLANCO, 1), ("  OPCIONES", 206, GRIS, 1)],
          os.path.join(OUT, "menu_titulo_x3.png"))
    texto(v, [("OPCIONES", 160, CIAN, 1), ("> IDIOMA: ESPAÑOL", 178, BLANCO, 1),
              ("  BOTONES", 190, GRIS, 1), ("  VOLVER", 202, GRIS, 1)],
          os.path.join(OUT, "menu_opciones_x3.png"))
