#!/usr/bin/env python3
"""Hoja de estilo realista: 3 zonas de muestra convertidas a lo que la Genesis muestra de verdad.

Cada zona se precalcula (trazador de rayos o relieve), se convierte con conv.py a tiles de 8x8 y paletas de la
Genesis (2 paletas de 15 colores compartidas por los planos A y B, cada tile elige la suya) y se arma la pantalla
desde esos tiles, con SERA encima. También un GIF corto con el paralaje (el plano B a media velocidad).

Uso: python3 tools/realista/muestra.py [--cache]   (--cache reusa los renders de /tmp/zN*.npy)"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import conv

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ZONAS = [("comercial", "1. Centro comercial", 1), ("ciudad", "2. Ciudad destruida", 2), ("cuevas", "5. Cuevas", 5)]
PRES_B, PRES_A = 640, 640        # tiles de VRAM por plano (ver DISENO: Tamaño de los niveles)


def fuente(t):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, t)
    return ImageFont.load_default()


def render(mod, n, cache):
    fb, fa, fl = f"/tmp/z{n}b.npy", f"/tmp/z{n}a.npy", f"/tmp/z{n}al.npy"
    if cache and all(os.path.exists(f) for f in (fb, fa, fl)):
        return np.load(fb), np.load(fa), np.load(fl)
    m = __import__("zona_" + mod)
    a, al = m.sala_a(); b = m.fondo_b()
    np.save(fb, b); np.save(fa, a); np.save(fl, al)
    return b, a, al


def sera():
    im = Image.open(os.path.join(ROOT, "res/sprite/sera.png"))
    pal = np.array(im.getpalette()[:48]).reshape(16, 3) / 255
    idx = np.array(im)[0:72, 0:64]
    return conv.ajustar(pal)[idx], idx > 0


def pantalla(ib, ia, pals, x, xb, spr=None, sx=0, sy=0):
    rb = conv.a_rgb(ib, pals); ra = conv.a_rgb(ia, pals)
    w = 320
    b = np.roll(rb, -xb, axis=1)[16:240, :w]
    a = ra[:, x:x + w]
    scr = np.where((ia[:, x:x + w] % 16 == 0)[..., None], b, a)
    if spr is not None:
        s, m = spr
        h, ww = m.shape
        sub = scr[sy:sy + h, sx:sx + ww]
        scr[sy:sy + h, sx:sx + ww] = np.where(m[..., None], s, sub)
    return scr


def main():
    cache = "--cache" in sys.argv
    f12, f14, f20 = fuente(12), fuente(14), fuente(20)
    S = 2
    filas = []
    gifs = []
    spr = sera()
    for mod, nombre, n in ZONAS:
        b, a, al = render(mod, n, cache)
        pals = conv.paletas_conjuntas([(b, None), (a, al)], 2)
        ib, nb = conv.plano_multi(b, pals, PRES_B, 0.06)
        ia, na = conv.plano_multi(a, pals, PRES_A, 0.06, alfa=al)
        piso = {1: 32, 2: 24, 5: 38}[n]
        scr = pantalla(ib, ia, pals, 96, 48, spr, 150, 224 - piso - 72 + 3)
        filas.append((nombre, scr, a, b, al, pals, nb, na))
        cuadros = [conv.png(pantalla(ib, ia, pals, x, x // 2)) for x in range(0, 192, 4)]
        cuadros += cuadros[::-1]
        gifs.append((mod, cuadros))
        Image.fromarray(conv.png(scr)).resize((640, 448), Image.NEAREST).save(
            os.path.join(ROOT, f"docs/img/realista_{mod}.png"))
    # hoja: por zona, el render original y la pantalla de Genesis (lo que se verá) lado a lado
    W = 40 + 640 * 2 + 40 + 260
    H = 70 + len(filas) * (448 + 50)
    hoja = Image.new("RGB", (W, H), (16, 16, 20))
    d = ImageDraw.Draw(hoja)
    d.text((40, 20), "SERA - Manikin: estilo realista precalculado [muestra para aprobar]", fill=(240, 240, 240),
           font=f20)
    y = 70
    for nombre, scr, a, b, al, pals, nb, na in filas:
        orig = np.where(al[:, 96:416, None] > 0.5, a[:, 96:416], np.roll(b, -48, 1)[16:240, :320])
        d.text((40, y), f"{nombre}: render precalculado (izquierda) y lo que muestra la Genesis (derecha)",
               fill=(220, 220, 220), font=f14)
        hoja.paste(Image.fromarray(conv.png(orig)).resize((640, 448), Image.LANCZOS), (40, y + 22))
        hoja.paste(Image.fromarray(conv.png(scr)).resize((640, 448), Image.NEAREST), (40 + 640 + 10, y + 22))
        x0 = 40 + 1290 + 10
        d.text((x0, y + 22), "2 paletas x 15 colores", fill=(200, 200, 200), font=f12)
        for p, pal in enumerate(pals):
            for i, c in enumerate(pal):
                cc = tuple(int(v * 255) for v in c)
                d.rectangle([x0 + i * 15, y + 42 + p * 18, x0 + i * 15 + 13, y + 42 + p * 18 + 15], fill=cc)
        d.text((x0, y + 90), f"plano B: {nb} tiles\nplano A: {na} tiles\ntope 640 + 640\nde 2048 en VRAM",
               fill=(200, 200, 200), font=f12)
        y += 448 + 50
    hoja.save(os.path.join(ROOT, "docs/img/estilo_realista.png"))
    for mod, cuadros in gifs:
        ims = [Image.fromarray(c).resize((640, 448), Image.NEAREST) for c in cuadros]
        ims[0].save(os.path.join(ROOT, f"docs/img/realista_{mod}.gif"), save_all=True, append_images=ims[1:],
                    duration=50, loop=0)
    print("hoja lista:", [(f[0], f[6], f[7]) for f in filas])


if __name__ == "__main__":
    main()
