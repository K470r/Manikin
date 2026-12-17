#!/usr/bin/env python3
"""Imagen fija del Leviatán Vial (jefe de la ciudad destruida, idea de Edwin) tal como queda en la Genesis.
Regla de Edwin: todo enemigo se aprueba como imagen fija antes de animarlo.

Toma las capas de blender_leviatan.py y las pasa a 320 x 224 con los límites de la consola:
- Plano B: cielo de tormenta, ciudad en ruinas, autopistas lejanas y humo (PAL0 fría y PAL3 de incendios).
- Plano A: el cuerpo del jefe y la autopista donde pelea SERA (cada tile elige PAL1 del jefe o PAL0 del concreto).
- Sprites: antebrazos y garras con PAL1 (son lo que se mueve). SERA con PAL2.

Uso: python3 tools/jefes/leviatan_fija.py DIR_RENDERS SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO

PRES_FONDO, PRES_CUERPO, PRES_GARRAS = 380, 560, 140
# PAL0: grises de tormenta y azulados del humo (con marrones, el cielo se llenaba de parches)
PAL_FRIA = np.array([[g, g, g] for g in range(8)] + [[0, 0, 1], [1, 1, 2], [2, 2, 3], [3, 3, 4], [4, 4, 5],
                                                      [5, 5, 6], [6, 6, 7]]) / 7.0
# PAL1, a mano: verde oliva militar, óxido, amarillo de grúa, rojos de la posesión y luz de faros
PAL_JEFE = np.array([[0, 0, 0], [1, 1, 1], [2, 2, 2], [3, 3, 3], [4, 4, 4], [6, 6, 6],
                     [1, 2, 1], [2, 3, 1], [3, 4, 2], [3, 1, 0], [5, 3, 1], [6, 4, 1],
                     [4, 0, 0], [7, 1, 0], [7, 6, 4]]) / 7.0
# PAL3: incendios, resplandor naranja bajo las nubes y ventanas encendidas
PAL_FUEGO = np.array([[g, g, g] for g in range(5)] + [[2, 1, 0], [3, 1, 0], [4, 2, 1], [5, 2, 0], [6, 3, 1],
                                                       [7, 4, 1], [7, 6, 3], [5, 4, 3], [3, 2, 2], [6, 5, 4]]) / 7.0


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/leviatan"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis.png")
    fondo, _ = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    garras, a_g = cargar(d, "garras")
    fondo[:2] = fondo[2]
    m_c, m_g = a_c > 0.5, a_g > 0.5
    tapado = np.kron(a_c.reshape(H // 8, 8, W // 8, 8).min((1, 3)) > 0.5, np.ones((8, 8))) > 0
    # cielo y humo casi grises (si no, cada tile elige paleta y salen parches marrones); el fuego conserva su color
    fuego = (fondo[..., 0] - fondo[..., 2]) > 0.2
    g = fondo.mean(-1, keepdims=True)
    fondo = np.where(fuego[..., None], fondo, g)
    fondo = preparar(fondo, exp=1.25, gamma=0.9, sat=1.1)
    fondo[tapado] = 0

    def subir(img):
        vivo = ((img[..., 0] - img[..., 1:].max(-1)) > 0.25) | (img.min(-1) > 0.85)   # rojos y faros: no se queman
        crudo = img.copy()
        img = preparar(nitidez(img, 0.8), exp=1.5, gamma=0.85, sat=1.15)
        img[vivo] = np.clip(crudo[vivo] * 1.1, 0, 1)
        return img
    cuerpo, garras = subir(cuerpo), subir(garras)
    pals = [PAL_FRIA, PAL_JEFE, None, PAL_FUEGO]
    # solo los tiles con fuego pueden usar PAL3; el resto va con PAL0 (si no, el cielo sale con parches rojizos)
    i_f1, _ = conv.plano_multi(fondo, [PAL_FRIA], 230, 0.035)
    i_f2, _ = conv.plano_multi(fondo, [PAL_FRIA, PAL_FUEGO], PRES_FONDO // 2, 0.035)
    i_f2 = np.where(i_f2 >= 16, i_f2 + 32, i_f2)                # la segunda paleta del fondo es PAL3
    t_fuego = np.kron(fuego.reshape(H // 8, 8, W // 8, 8).any((1, 3)), np.ones((8, 8))) > 0
    i_f = np.where(t_fuego, i_f2, i_f1)
    n_f = len({conv._canon(x) for x in conv._tiles(i_f)})
    i_c, n_c = conv.plano_multi(cuerpo, [PAL_FRIA, PAL_JEFE], PRES_CUERPO, 0.05, alfa=m_c.astype(float))
    i_g, n_g = conv.plano_multi(garras, [PAL_JEFE], PRES_GARRAS, 0.04, alfa=m_g.astype(float))
    i_g = np.where(i_g > 0, i_g + 16, 0)
    pals_rgb = [p if p is not None else PAL_FRIA for p in pals]
    r_f, r_c, r_g = (conv.a_rgb(i, pals_rgb) for i in (i_f, i_c, i_g))
    scr = r_f.copy()
    scr = np.where((m_c & (i_c % 16 != 0))[..., None], r_c, scr)
    scr = np.where((m_g & (i_g % 16 != 0))[..., None], r_g, scr)
    # SERA en la autopista, a la izquierda, apuntando al núcleo (su sprite de siempre)
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = 26, PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 40:280])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    print("tiles distintos: fondo", n_f, "cuerpo", n_c, "garras", n_g, "SERA 72 =", n_f + n_c + n_g + 72)


if __name__ == "__main__":
    main()
