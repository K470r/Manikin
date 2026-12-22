#!/usr/bin/env python3
"""Pasa los 6 enemigos aprobados del nivel 1 (docs/img/enemigos/*.png, imagen fija) a sprites del juego en PAL3.

En el juego, PAL0 y PAL1 son de la sala y PAL2 de SERA; los enemigos van en PAL3, la de los objetos y el HUD. De
PAL3 se quedan fijos los colores que usan el HUD (1, 2, 3, 5, 7, 9, 11) y el cable (13, 14, 15); los cinco libres
(4, 6, 8, 10, 12; el 4 era de la toma, que no hay en el nivel 1) se eligen aquí para que las rampas de quitina morada, el rojo invasor y el hueso de
los enemigos se parezcan lo más posible a la imagen aprobada. Esa PAL3 del nivel 1 sale en inc/pal_n1.h.

No se redibuja nada: cada píxel va al color más cercano de la paleta. Sale además una hoja que pone la imagen
aprobada al lado de cómo queda en el juego (docs/img/enemigos_en_juego.png), para revisar.

Uso: python3 tools/enemigos/sprites_juego.py"""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
ENEM = ["rastreador", "terrestre", "roedor", "maniqui", "vaina", "soldado"]
ARCH = {"terrestre": "rastreador_terrestre"}
L = np.array([0, 36, 73, 109, 146, 182, 219, 255])
OBJ = [0x000, 0x000, 0x422, 0x866, 0xCAA, 0xEEE, 0x006, 0x22C, 0x08E, 0x4EE, 0x262, 0x4C6, 0xC4A, 0xA60, 0xEC2, 0xEEA]
LIBRES = [4, 6, 8, 10, 12]


def a_rgb(v): return np.array([L[(v >> 1) & 7], L[(v >> 5) & 7], L[(v >> 9) & 7]], float)
def a_vdp(c):
    k = [int(np.argmin(abs(L - x))) for x in c]
    return (k[2] << 9) | (k[1] << 5) | (k[0] << 1)


def cargar():
    out = {}
    for e in ENEM:
        im = np.array(Image.open(os.path.join(R, "docs/img/enemigos", f"enemigo_{ARCH.get(e, e)}.png")).convert("RGBA"))
        out[e] = im
    return out


def paleta(imgs):
    cols, peso = [], []
    for im in imgs.values():
        px = im[..., :3][im[..., 3] > 0].reshape(-1, 3)
        u, n = np.unique(px, axis=0, return_counts=True)
        cols += list(u); peso += list(n)
    cols, peso = np.array(cols, float), np.array(peso, float)
    pal = np.array([a_rgb(v) for v in OBJ])
    # arranque a mano: quitina media, rojo oscuro, quitina clara, hueso
    for i, c in zip(LIBRES, [(146, 109, 182), (73, 36, 109), (109, 0, 0), (109, 73, 146), (255, 182, 109)]): pal[i] = c
    for _ in range(20):
        d = ((cols[:, None, :] - pal[None, 1:, :]) ** 2).sum(-1)
        asig = d.argmin(1) + 1
        for i in LIBRES:
            m = asig == i
            if m.any():
                c = (cols[m] * peso[m, None]).sum(0) / peso[m].sum()
                pal[i] = a_rgb(a_vdp(c))
    return pal


def convertir(im, pal):
    rgb, a = im[..., :3].astype(float), im[..., 3] > 0
    d = ((rgb[..., None, :] - pal[None, None, 1:, :]) ** 2).sum(-1)
    idx = (d.argmin(-1) + 1).astype(np.uint8)
    idx[~a] = 0
    return idx


def main():
    imgs = cargar()
    pal = paleta(imgs)
    vdp = [a_vdp(c) for c in pal]
    for i in range(16):
        if i not in LIBRES: vdp[i] = OBJ[i]
    with open(os.path.join(R, "inc/pal_n1.h"), "w") as f:
        f.write("/* Generado por tools/enemigos/sprites_juego.py: PAL3 en las salas del nivel 1 (objetos, HUD y enemigos). */\n")
        f.write("#pragma once\n#include <genesis.h>\n\n")
        f.write("static const u16 pal_n1_obj[16] = {" + ", ".join(f"0x{v:03X}" for v in vdp) + "};\n")
    plano = [int(x) for c in pal for x in c]
    os.makedirs(os.path.join(R, "res/sprite"), exist_ok=True)
    filas = []
    for e, im in imgs.items():
        idx = convertir(im, pal)
        p = Image.fromarray(idx, "P"); p.putpalette(plano)
        p.save(os.path.join(R, "res/sprite", f"en_{e}.png"), transparency=0)
        juego = np.zeros(im.shape, np.uint8)
        juego[..., :3] = pal[idx].astype(np.uint8); juego[..., 3] = (idx > 0) * 255
        tiles = sum(1 for y in range(0, idx.shape[0], 8) for x in range(0, idx.shape[1], 8) if idx[y:y + 8, x:x + 8].any())
        filas.append((e, im, juego, tiles))
        print(f"{e}: {im.shape[1]}x{im.shape[0]}, {tiles} tiles")
    # hoja de revisión: aprobada | en el juego, x4
    Z = 4
    W = max(f[1].shape[1] for f in filas) * Z
    H = sum(f[1].shape[0] * Z + 30 for f in filas) + 20
    hoja = Image.new("RGB", (W * 2 + 60, H), (40, 40, 48))
    dr = ImageDraw.Draw(hoja)
    fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    dr.text((20, 2), "aprobada", fill=(230, 230, 230), font=fnt); dr.text((W + 40, 2), "en el juego (PAL3)", fill=(230, 230, 230), font=fnt)
    y = 26
    for e, im, juego, tiles in filas:
        for k, a in enumerate((im, juego)):
            b = Image.fromarray(a, "RGBA").resize((a.shape[1] * Z, a.shape[0] * Z), Image.NEAREST)
            hoja.paste(b, (20 + k * (W + 20), y), b)
        dr.text((20, y + im.shape[0] * Z + 2), f"{e} ({tiles} tiles)", fill=(200, 200, 200), font=fnt)
        y += im.shape[0] * Z + 30
    hoja.save(os.path.join(R, "docs/img/enemigos_en_juego.png"))
    print("paleta:", " ".join(f"{v:03X}" for v in vdp))


if __name__ == "__main__":
    main()
