#!/usr/bin/env python3
"""Rastreador terrestre (idea y dibujo de Edwin, 17 dic 15:24): imagen fija para aprobar, sin animar.

Parte del sprite que dibujó Edwin (art/edwin/rastreador_terrestre_chico.png, 72x56) y lo lleva a la Genesis sin
cambiar el dibujo: cada color pasa al color más cercano de PAL1, la paleta de 15 colores que comparten los enemigos
del nivel 1 (así cabe en la misma paleta que los otros cinco). Revisa el armado (una sola pieza, nada suelto), cuenta
tiles de 8x8 no vacíos y piezas de 32x32, y arma una hoja: dibujo de Edwin, sprite de Genesis y tamaño de juego junto
a SERA y al rastreador volador.

Uso: python3 tools/enemigos/rastreador_terrestre.py SALIDA_DIR
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..", "..")
OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/rt"
os.makedirs(OUT, exist_ok=True)

L8 = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
PAL1 = ["000", "101", "102", "212", "213", "324", "435", "657", "200", "400", "610", "721", "753", "433", "765"]
pal = np.array([[L8[int(ch)] for ch in t] for t in PAL1], float)


# Cada color del dibujo de Edwin va a un tono de PAL1 elegido a mano, en el mismo orden de claro a oscuro, para no
# perder su sombreado (el color más cercano a secas oscurecía la cabeza y el lomo).
A_MANO = {(12, 8, 18): "101", (28, 18, 39): "102", (48, 31, 65): "212", (48, 42, 58): "212", (70, 43, 91): "213",
          (96, 62, 119): "324", (128, 91, 151): "435", (173, 137, 188): "435", (73, 0, 0): "200", (146, 1, 0): "400",
          (219, 36, 0): "610", (255, 70, 32): "721", (255, 182, 109): "753", (255, 222, 190): "765"}


def a_pal1(rgba):
    rgb = rgba[..., :3]; al = rgba[..., 3] > 127
    idx = a_pal1_cercano(rgba)
    for c, t in A_MANO.items():
        idx = np.where(al & (rgb == np.array(c)).all(-1), PAL1.index(t), idx)
    return idx


def a_pal1_cercano(rgba):
    """Índice de PAL1 por píxel (0 = transparente). Distancia con pesos de luminancia, sin el índice 0."""
    rgb = rgba[..., :3].astype(float); al = rgba[..., 3] > 127
    w = np.array([0.30, 0.59, 0.11]) * 3
    d = (((rgb[..., None, :] - pal[None, None, 1:, :]) ** 2) * w).sum(-1)
    idx = d.argmin(-1) + 1
    return np.where(al, idx, 0)


def piezas(m):
    """Componentes conectadas (8 vecinos) de la máscara."""
    vis = np.zeros_like(m); n = 0
    for y, x in zip(*np.nonzero(m)):
        if vis[y, x]: continue
        n += 1; pila = [(y, x)]; vis[y, x] = True
        while pila:
            cy, cx = pila.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = cy + dy, cx + dx
                    if 0 <= yy < m.shape[0] and 0 <= xx < m.shape[1] and m[yy, xx] and not vis[yy, xx]:
                        vis[yy, xx] = True; pila.append((yy, xx))
    return n


def tiles(idx, t):
    h, w = idx.shape
    return sum(1 for y in range(0, h, t) for x in range(0, w, t) if (idx[y:y + t, x:x + t] > 0).any())


def rgb(idx):
    o = np.zeros((*idx.shape, 4), np.uint8)
    o[..., :3] = pal[idx].astype(np.uint8); o[..., 3] = np.where(idx > 0, 255, 0)
    return Image.fromarray(o)


if __name__ == "__main__":
    src = np.asarray(Image.open(os.path.join(RAIZ, "art/edwin/rastreador_terrestre_chico.png")).convert("RGBA"))
    idx = a_pal1(src)
    h, w = idx.shape
    assert h % 8 == 0 and w % 8 == 0
    n_t, n_p, n_pz = tiles(idx, 8), tiles(idx, 32), piezas(idx > 0)
    usados = sorted(set(np.unique(idx)) - {0})
    # cambio de color medio entre el dibujo y la versión Genesis (0..255)
    dif = np.abs(src[..., :3].astype(float) - pal[idx])[idx > 0].mean()
    print("rastreador_terrestre", (w, h), "tiles", n_t, "piezas32", n_p, "partes", n_pz,
          "colores", len(usados), "dif %.1f" % dif)
    spr = rgb(idx); spr.save(os.path.join(OUT, "enemigo_rastreador_terrestre.png"))

    # hoja
    FU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    F = ImageFont.truetype(FU, 15); FB = ImageFont.truetype(FU.replace("Sans", "Sans-Bold"), 18)
    FONDO = (34, 35, 42); PANEL = (52, 54, 64)
    E = 6
    W, H = 2 * (w * E + 40) + 60, 900
    hoja = Image.new("RGB", (W, H), FONDO); dr = ImageDraw.Draw(hoja)
    dr.text((20, 14), "Rastreador terrestre (idea y dibujo de Edwin): imagen fija, sin animar", font=FB, fill=(235, 235, 235))
    dr.text((20, 40), "Izquierda: tu dibujo. Derecha: el sprite de Genesis en PAL1, la paleta de los otros enemigos del nivel 1.",
            font=F, fill=(190, 190, 190))
    for k, (titulo, im) in enumerate([("Tu dibujo", Image.fromarray(src)), ("Sprite de Genesis (x6, rejilla de 8x8)", spr)]):
        x0, y0 = 20 + k * (w * E + 60), 80
        dr.rectangle((x0, y0, x0 + w * E + 20, y0 + h * E + 20), fill=PANEL)
        hoja.paste(im.resize((w * E, h * E), Image.NEAREST), (x0 + 10, y0 + 10), im.resize((w * E, h * E), Image.NEAREST))
        if k == 1:
            for gx in range(0, w + 1, 8):
                c = (110, 140, 190) if gx % 32 == 0 else (75, 80, 95)
                dr.line((x0 + 10 + gx * E, y0 + 10, x0 + 10 + gx * E, y0 + 10 + h * E), fill=c)
            for gy in range(0, h + 1, 8):
                c = (110, 140, 190) if gy % 32 == 0 else (75, 80, 95)
                dr.line((x0 + 10, y0 + 10 + gy * E, x0 + 10 + w * E, y0 + 10 + gy * E), fill=c)
        dr.text((x0, y0 + h * E + 28), titulo, font=F, fill=(220, 220, 220))
    yy = 80 + h * E + 56
    dr.text((20 + w * E + 60, yy), "%dx%d px, %d tiles, %d piezas de 32x32, %d colores de PAL1" % (w, h, n_t, n_p, len(usados)),
            font=F, fill=(200, 200, 200))
    dr.text((20 + w * E + 60, yy + 20), "cuerpo en 1 pieza" if n_pz == 1 else "%d piezas sueltas" % n_pz, font=F,
            fill=(130, 210, 130) if n_pz == 1 else (230, 120, 110))

    # a tamaño de juego (x2) junto a SERA y al rastreador volador
    yj = yy + 60
    dr.text((20, yj), "A tamaño del juego (x2): SERA, rastreador volador y rastreador terrestre", font=F, fill=(220, 220, 220))
    escena = Image.new("RGBA", (300, 100), (52, 54, 64, 255))
    piso = 92
    ImageDraw.Draw(escena).rectangle((0, piso, 300, 100), fill=(90, 86, 80, 255))
    otros = os.path.join(RAIZ, "docs/img/enemigos")
    # SERA quieta, con su paleta (PAL2), recortada a lo que tiene píxeles
    sys.path.insert(0, os.path.join(AQUI, "..", "art"))
    import sera, sera3d
    si = sera3d.dibujar(sera.quieto(0)); lut = np.array(sera.PAL_A, np.uint8)
    ys, xs = np.nonzero(si > 0); si = si[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    so = np.zeros((*si.shape, 4), np.uint8); so[..., :3] = lut[si]; so[..., 3] = np.where(si > 0, 255, 0)
    Image.fromarray(so).save(os.path.join(OUT, "sera.png"))
    x = 16
    for f in [os.path.join(OUT, "sera.png"), os.path.join(otros, "enemigo_rastreador.png")]:
        if os.path.exists(f):
            im = Image.open(f).convert("RGBA")
            dy = piso - im.height - (30 if "rastreador" in f else 0)
            escena.alpha_composite(im, (x, dy)); x += im.width + 24
    escena.alpha_composite(spr.convert("RGBA"), (x, piso - h))
    hoja.paste(escena.resize((600, 200), Image.NEAREST), (20, yj + 26))
    hoja = hoja.crop((0, 0, W, yj + 26 + 200 + 20))
    hoja.save(os.path.join(OUT, "hoja_rastreador_terrestre.png"))
    print("listo", OUT)
