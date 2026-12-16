#!/usr/bin/env python3
"""Hoja de tamaño de SERA antes y después (16 dic) y GIF de los ciclos nuevos.

  docs/img/sera_tamano.png   arriba: la pantalla de 320x224 antes y ahora, en el mismo lugar de la sala;
                             abajo: los cuadros a escala x3 sobre la misma línea de piso, con las cajas de colisión
                             (antes 12x42, ahora 16x56) y un rectángulo gris de 10x42, la caja del personaje de
                             referencia que leímos en el decomp (solo el rectángulo, nada de su arte)
  docs/img/sera_ciclos.gif   quieta (respira), camina, corre, arranca, frena, gira, despega y aterriza, x3, con las
                             esperas de cada cuadro tal como las usa el juego

Uso: python3 tools/art/comparar_tamano.py PANTALLA_ANTES.ppm PANTALLA_AHORA.ppm
La hoja vieja se lee del commit 2124600 (último con SERA de 48x56)."""
import io, os, subprocess, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__)); import sera
ROOT = sera.ROOT
Z = 3
FONDO = (22, 30, 44)
lut = np.array([FONDO] + sera.PAL_A[1:], np.uint8)

vieja = np.array(Image.open(io.BytesIO(subprocess.run(
    ["git", "-C", ROOT, "show", "2124600:res/sprite/sera.png"], capture_output=True, check=True).stdout)))
nueva = np.array(Image.open(os.path.join(ROOT, "res/sprite/sera.png")))

def cuadro(hoja, fw, fh, fila, k):
    return Image.fromarray(lut[hoja[fila * fh:(fila + 1) * fh, k * fw:(k + 1) * fw]])

def hoja_tamano(antes, ahora):
    W = 2 * 320 * 2 + 30
    piso_y = 520 + 80 * Z
    im = Image.new("RGB", (W, piso_y + 70), FONDO)
    d = ImageDraw.Draw(im)
    d.text((10, 8), "SERA - Manikin: medidas antes y ahora (pantalla de 320x224, ampliada x2)", fill=(150, 230, 255))
    for i, (ruta, rot) in enumerate(((antes, "ANTES: caja 12x42, cuadro 48x56"), (ahora, "AHORA: caja 16x56, cuadro 64x72"))):
        p = Image.open(ruta).convert("RGB").resize((640, 448), Image.NEAREST)
        x = 10 + i * (640 + 10)
        im.paste(p, (x, 40))
        d.text((x, 492), rot, fill=(230, 230, 230))
    # abajo: a escala x3 sobre el mismo piso
    d.text((10, 512 - 0), "Mismo piso, ampliado x3. Los marcos son las cajas de choque. Gris: caja de referencia 10x42 "
           "(la del decomp, en pantalla de 256 de ancho y 224 de alto)", fill=(200, 210, 220))
    def caja(cx, w, h, col, rot):
        d.rectangle((cx - w * Z // 2, piso_y - h * Z, cx + w * Z // 2, piso_y), outline=col, width=2)
        d.text((cx - w * Z // 2, piso_y + 8), rot, fill=col)
    x = 80
    caja(x, 10, 42, (150, 150, 150), "referencia\n10x42"); x += 150
    c = cuadro(vieja, 48, 56, 0, 0).resize((48 * Z, 56 * Z), Image.NEAREST)
    im.paste(c, (x - 24 * Z, piso_y - 56 * Z + Z))
    caja(x, 12, 42, (255, 170, 120), "SERA antes\n12x42"); x += 230
    for fila, k in ((0, 0), (2, 3), (1, 6)):
        c = cuadro(nueva, 64, 72, fila, k).resize((64 * Z, 72 * Z), Image.NEAREST)
        im.paste(c, (x - 32 * Z, piso_y - 72 * Z + Z))
        if fila == 0: caja(x, 16, 56, (120, 230, 255), "SERA ahora\n16x56")
        else: d.text((x - 30, piso_y + 8), "corre" if fila == 2 else "camina", fill=(200, 210, 220))
        x += 230
    d.line((0, piso_y + 1, W, piso_y + 1), fill=(90, 110, 140), width=2)
    im.save(os.path.join(ROOT, "docs/img/sera_tamano.png"))

def gif_ciclos():
    nombres = {a[0]: i for i, a in enumerate(sera.ANIMS)}
    orden = [("QUIETO", 2), ("ARRANCA", 1), ("CAMINA", 2), ("CORRE", 2), ("FRENA", 1), ("GIRA", 1), ("QUIETO", 1),
             ("DESPEGA", 1), ("SUBE", 1), ("CAE", 1), ("ATERRIZA_SUAVE", 1)]
    cuadros, tiempos = [], []
    for nombre, vueltas in orden:
        r = nombres[nombre]; _, _, n, esperas, _ = sera.ANIMS[r]
        for _ in range(vueltas):
            for k in range(n):
                im = Image.new("RGB", (64 * Z + 20, 72 * Z + 34), FONDO)
                im.paste(cuadro(nueva, 64, 72, r, k).resize((64 * Z, 72 * Z), Image.NEAREST), (10, 24))
                ImageDraw.Draw(im).text((8, 6), nombre.replace("_", " "), fill=(255, 230, 120))
                cuadros.append(im)
                tiempos.append(max(20, round(esperas[k] * 1000 / 60)))
    cuadros[0].save(os.path.join(ROOT, "docs/img/sera_ciclos.gif"), save_all=True, append_images=cuadros[1:],
                    duration=tiempos, loop=0)

if __name__ == "__main__":
    hoja_tamano(sys.argv[1], sys.argv[2])
    gif_ciclos()
    print("listo")
