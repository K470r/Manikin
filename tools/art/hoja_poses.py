#!/usr/bin/env python3
"""Hoja de poses de SERA ordenada como los dibujos de Edwin, para comparar (docs/img/sera_poses.png).
Lee res/sprite/sera.png y las paletas de tools/art/sera.py. Uso: python3 tools/art/hoja_poses.py"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__)); import sera
ROOT = sera.ROOT
fila = {n: i for i, (n, _, _) in enumerate(sera.ANIMS)}
GRUPOS = [
    ("QUIETO Y MOVIMIENTO", [("QUIETO", 0, "quieto"), ("CAMINA", 1, "caminar"), ("CAMINA", 5, ""),
                             ("CORRE", 1, "correr"), ("CORRE", 6, ""), ("DERRAPE", 0, "derrape / giro")]),
    ("COMBATE Y APUNTADO", [("APUNTA", 0, "adelante"), ("CORRE_APUNTA", 2, "corriendo"),
                            ("APUNTA_DIAG_ARR", 0, "diagonal arriba"), ("APUNTA_ARRIBA", 0, "arriba"),
                            ("APUNTA_DIAG_ABA", 0, "diagonal abajo"), ("AGACHADO_APUNTA", 0, "agachado")]),
    ("SALTO Y EMBESTIDA", [("SUBE", 0, "sube"), ("CAE", 1, "cae"), ("ATERRIZA", 0, "aterriza"),
                           ("PARED", 0, "pared"), ("DASH", 0, "embestida"), ("AGACHADO", 0, "agachado")]),
]
Z = 4; CW, CH = sera.FW * Z + 16, sera.FH * Z + 22
hoja = np.array(Image.open(os.path.join(ROOT, "res/sprite/sera.png")))
def cuadro(n, k, pal):
    r = fila[n]; t = hoja[r*sera.FH:(r+1)*sera.FH, k*sera.FW:(k+1)*sera.FW]
    lut = np.array([(22, 30, 44)] + pal[1:], np.uint8)
    return Image.fromarray(lut[t]).resize((sera.FW * Z, sera.FH * Z), Image.NEAREST)
W = 6 * CW + 20
for sufijo, pal, titulo in (("", sera.PAL_A, "PALETA A (normal)"), ("_danada", sera.PAL_B, "PALETA B (dañado)")):
    im = Image.new("RGB", (W, 40 + len(GRUPOS) * (CH + 24)), (12, 18, 30))
    d = ImageDraw.Draw(im)
    d.text((10, 10), f"SERA - Manikin: poses del sprite ({titulo}), 48x56 por cuadro, ampliado x{Z}", fill=(150, 230, 255))
    y = 40
    for nombre, items in GRUPOS:
        d.text((10, y), nombre, fill=(230, 230, 230)); y += 18
        for i, (n, k, et) in enumerate(items):
            x = 10 + i * CW
            d.rectangle((x, y, x + CW - 6, y + CH - 4), outline=(40, 70, 100))
            im.paste(cuadro(n, k, pal), (x + 5, y + 2))
            d.text((x + 6, y + CH - 18), et, fill=(200, 210, 220))
        y += CH + 6
    im.save(os.path.join(ROOT, f"docs/img/sera_poses{sufijo}.png"))
print("listo")
