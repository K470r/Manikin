#!/usr/bin/env python3
"""Imagen fija de La Estrella del Escaparate tal como queda en la Genesis (regla de Edwin: todo enemigo se aprueba
como imagen fija antes de animarlo).

Toma las capas que deja blender_estrella.py y las pasa a 320 x 224 con los límites de la consola:
- Fondo de la tienda en el plano A, cuerpo del jefe (torso, cabeza, letrero y montón) en el plano B y brazos como
  sprites. Los tres comparten PAL0, PAL1 y PAL3 (cada tile de 8x8 elige una), 45 colores en total.
- SERA: sprite con PAL2.
- Cada plano con su tope de tiles distintos.

Uso: python3 tools/jefes/estrella_fija.py DIR_RENDERS SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
sys.path.insert(0, os.path.join(AQUI, "..", "art"))
import conv
import sera, sera3d

W, H, PISO = 320, 224, 196
PRES_FONDO, PRES_CUERPO, PRES_BRAZOS = 380, 470, 220


def cargar(d, nombre):
    im = Image.open(os.path.join(d, nombre + ".png")).convert("RGBA")
    im = im.resize((W, H), Image.BOX)
    a = np.asarray(im).astype(float) / 255
    rgb = a[..., :3]
    al = a[..., 3]
    # el render guarda el color premultiplicado por el alfa en los bordes: lo deshacemos
    rgb = np.where(al[..., None] > 0.02, rgb / np.maximum(al[..., None], 1e-3), rgb)
    return np.clip(rgb, 0, 1), al


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe3d"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/jefe3d/genesis.png"
    fondo, _ = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    brazos, a_b = cargar(d, "brazos")
    m_c = a_c > 0.5
    m_b = a_b > 0.5
    # tres paletas (PAL0, PAL1, PAL3) que comparten el fondo, el cuerpo y los brazos: cada tile elige la suya
    pals = conv.paletas_conjuntas([(fondo, None), (cuerpo, m_c.astype(float)), (brazos, m_b.astype(float))], 3,
                                  comun=3, oscuro_gris=False, iters=6)
    i_f, n_f = conv.plano_multi(fondo, pals, PRES_FONDO, 0.04)
    i_c, n_c = conv.plano_multi(cuerpo, pals, PRES_CUERPO, 0.04, alfa=m_c.astype(float))
    i_b, n_b = conv.plano_multi(brazos, pals, PRES_BRAZOS, 0.04, alfa=m_b.astype(float))
    r_f = conv.a_rgb(i_f, pals)
    r_c = conv.a_rgb(i_c, pals)
    r_b = conv.a_rgb(i_b, pals)
    scr = r_f.copy()
    scr = np.where((m_c & (i_c % 16 != 0))[..., None], r_c, scr)
    scr = np.where((m_b & (i_b % 16 != 0))[..., None], r_b, scr)
    # SERA apuntando hacia arriba, a la derecha, en el piso
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr][:, ::-1], (spr > 0)[:, ::-1]
    x0, y0 = 262, PISO - sera.FH + 4
    h, w = msk.shape
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    # recorte del jefe a 4 veces, para ver el detalle de los píxeles
    Image.fromarray(conv.png(scr[0:200, 40:280])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    print("tiles distintos: fondo", n_f, "cuerpo", n_c, "brazos", n_b, "SERA 72 =", n_f + n_c + n_b + 72)


if __name__ == "__main__":
    main()
