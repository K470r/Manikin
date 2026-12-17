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
PRES_FONDO, PRES_CUERPO, PRES_BRAZOS = 420, 560, 120
_G = [[g, g, g] for g in range(8)]
PAL_FRIA = np.array(_G + [[1, 2, 3], [2, 3, 4], [3, 4, 5], [4, 5, 6], [5, 6, 7], [4, 1, 1], [1, 3, 2]]) / 7.0
PAL_CALIDA = np.array(_G + [[3, 2, 1], [4, 3, 2], [5, 4, 3], [6, 5, 4], [3, 3, 2], [5, 5, 4], [2, 0, 0]]) / 7.0


def cargar(d, nombre):
    im = Image.open(os.path.join(d, nombre + ".png")).convert("RGBA")
    im = im.resize((W, H), Image.BOX)
    a = np.asarray(im).astype(float) / 255
    rgb = a[..., :3]
    al = a[..., 3]
    # el render guarda el color premultiplicado por el alfa en los bordes: lo deshacemos
    rgb = np.where(al[..., None] > 0.02, rgb / np.maximum(al[..., None], 1e-3), rgb)
    return np.clip(rgb, 0, 1), al


def preparar(img, exp=1.3, gamma=0.85, sat=1.0):
    """La Genesis tiene 8 niveles por canal y los oscuros saltan mucho: se levantan un poco las sombras para que el
    sombreado caiga en niveles que sí existen."""
    x = np.clip(img * exp, 0, 1) ** gamma
    g = x.mean(-1, keepdims=True)
    return np.clip(g + (x - g) * sat, 0, 1)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe3d"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/jefe3d/genesis.png"
    fondo, _ = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    brazos, a_b = cargar(d, "brazos")
    fondo[:2] = fondo[2]           # las dos primeras filas del render traen ruido
    m_c = a_c > 0.5
    m_b = a_b > 0.5
    # tiles del fondo que el cuerpo tapa del todo: no se ven, quedan negros y no gastan VRAM
    tapado = np.kron(a_c.reshape(H // 8, 8, W // 8, 8).min((1, 3)) > 0.5, np.ones((8, 8))) > 0
    fondo = preparar(fondo, exp=1.8, gamma=0.8, sat=1.4)
    fondo[tapado] = 0
    cuerpo = preparar(cuerpo)
    brazos = preparar(brazos)
    # PAL0 y PAL3 para la tienda, a mano: las dos comparten la rampa de 8 grises (sin costuras entre tiles) y cada
    # una suma sus tonos: PAL0 el local azul y la ropa, PAL3 el local ámbar y los grises cálidos (el rosado del
    # piso y los pilares queda gris: con un malva en la paleta salían manchas).
    # Con solo 8 niveles por canal, el k-medias tiñe los tonos suaves (paredes moradas o verdes); a mano no.
    pals = [PAL_FRIA, None, PAL_CALIDA]
    # PAL1 para el jefe: fibra crema, grietas magenta, pantallas y los negros de uniones y televisores
    pj = np.vstack([cuerpo[m_c], brazos[m_b]])
    pals[1] = conv.paleta(pj, 15, fijos=[(0, 0, 0)], seed=5)
    i_f, n_f = conv.plano_multi(fondo, [PAL_FRIA, PAL_CALIDA], PRES_FONDO, 0.035)
    i_f = np.where(i_f >= 16, i_f + 16, i_f)      # la segunda paleta del fondo es PAL3 (índice 2 en pals)
    # Jefe: la fibra (torso, cabeza, brazos) usa solo PAL1; si sus tiles eligen entre paletas queda con parches.
    # El montón (vitrinas, televisores, cables) elige entre PAL1 y PAL0, que le da los grises y el vidrio azulado.
    i_c1, _ = conv.plano_multi(cuerpo, [pals[1]], 2000, 0.04, alfa=m_c.astype(float))
    i_c2, _ = conv.plano_multi(cuerpo, [pals[0], pals[1]], 2000, 0.04, alfa=m_c.astype(float))
    t = cuerpo.reshape(H // 8, 8, W // 8, 8, 3)
    lum = t.mean((1, 3, 4)); calido = (t[..., 0] - t[..., 2]).mean((1, 3))
    arriba = (np.arange(H // 8) < 16)[:, None]      # sobre el montón: solo hay fibra, letrero y uniones
    fibra = np.kron(arriba | ((lum > 0.45) & (calido > 0.04)), np.ones((8, 8))) > 0
    i_c = np.where(fibra, np.where(i_c1 > 0, i_c1 + 16, 0), i_c2)
    n_c = len({conv._canon(x) for x in conv._tiles(i_c)})
    i_b, n_b = conv.plano_multi(brazos, [pals[1]], PRES_BRAZOS, 0.04, alfa=m_b.astype(float))
    i_b = np.where(i_b > 0, i_b + 16, 0)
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
