#!/usr/bin/env python3
"""Imagen fija del Leviatán Vial, segunda versión (Edwin, 17 dic: la primera no se distinguía del fondo ni se
reconocía qué era). Estilo realista de las zonas aprobadas, con el jefe separado del fondo por luz y contraste.

- Plano B: cielo de tormenta, ciudad y autopistas lejanas, más oscuros, fríos y con poco contraste (PAL0 fría, PAL3
  con los incendios).
- Plano A: el cuerpo del jefe (PAL1, sus colores: oliva militar, amarillo de grúa, óxido, rojos, faros) y la autopista
  donde pelea SERA (PAL0).
- Sprites: antebrazos y garras (PAL1). SERA con PAL2.
- El jefe lleva luz de borde, sombra suave sobre el cielo y contorno oscuro de 1 píxel. Tramado solo en degradados.

Uso: python3 tools/jefes/leviatan_realista_fija.py DIR_RENDERS SALIDA.png   (capas de blender_leviatan.py)
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO
import realista_fija as R

PRES_B, PRES_A, PRES_GARRAS = 230, 620, 150
# PAL0: azules de tormenta y grises del concreto
PAL_FRIA = np.array([[0, 0, 1], [1, 1, 1], [1, 1, 2], [2, 2, 2], [2, 2, 3], [3, 3, 3], [3, 3, 4], [4, 4, 4],
                     [4, 4, 5], [5, 5, 5], [5, 5, 6], [6, 6, 6], [7, 7, 7], [2, 3, 4], [3, 4, 5]]) / 7.0
# PAL3: incendios y resplandor bajo las nubes
PAL_FUEGO = np.array([[0, 0, 1], [1, 1, 2], [2, 2, 3], [3, 3, 4], [2, 1, 1], [3, 1, 0], [4, 2, 1], [5, 2, 0],
                      [6, 3, 1], [7, 4, 1], [7, 6, 3], [7, 7, 6], [4, 3, 3], [5, 4, 3], [3, 2, 2]]) / 7.0


def pal_jefe(img, m):
    """PAL1: k-medias del jefe con los colores que lo hacen reconocible fijos (rojo de la posesión, faros,
    amarillo de grúa, oliva, negro del contorno)."""
    fijos = [(0, 0, 0), (1.0, 0.14, 0.0), (1.0, 1.0, 0.86), (0.86, 0.57, 0.0), (0.29, 0.43, 0.14), (0.43, 0.57, 0.29),
             (0.14, 0.14, 0.14)]
    return conv.paleta(img[m], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos], seed=4)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/lev2"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis_v2.png")
    fondo, _ = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    garras, a_g = cargar(d, "garras")
    _, a_j = cargar(d, "solo_jefe")
    fondo[:2] = fondo[2]
    a_c, a_g, a_j = (a > 0.5 for a in (a_c, a_g, a_j))
    a_j = a_j & a_c
    a_calle = a_c & ~a_j
    silueta = (a_j | a_g).astype(float)
    # ---- fondo: oscuro, frío, poco contraste; el fuego conserva su color
    fuego = (fondo[..., 0] - fondo[..., 2]) > 0.15
    f = R.graduar_fondo(fondo, valor=float(os.environ.get("VALOR", "1.0")), sat=0.6, tinte=(0.85, 0.95, 1.15), luces=0.7)
    gl = f.mean(-1, keepdims=True)
    f = gl + (f - gl) * 0.85
    f = np.where(fuego[..., None], np.clip(fondo * 1.1, 0, 1), f)
    f = R.aura(f, silueta, radio=10, fuerza=0.55)
    tapado = np.kron(a_c.reshape(H // 8, 8, W // 8, 8).all((1, 3)), np.ones((8, 8))) > 0
    f[tapado] = 0
    # ---- jefe: contraste, luz de borde fría arriba a la izquierda y de fuego a la derecha
    def subir(img, al):
        vivo = ((img[..., 0] - img[..., 1:].max(-1)) > 0.25) | (img.min(-1) > 0.85)
        crudo = img.copy()
        img = preparar(nitidez(img, 0.7), exp=float(os.environ.get("EXP", "1.25")), gamma=0.9, sat=1.0)
        img[vivo] = np.clip(crudo[vivo] * 1.1, 0, 1)
        img = R.borde(img, silueta, (-1, -1), (0.55, 0.75, 1.0), 2, 0.9)
        img = R.borde(img, silueta, (1, 0), (1.0, 0.5, 0.15), 2, 0.7)
        return img
    jefe = subir(cuerpo, a_j)
    garras = subir(garras, a_g)
    calle = preparar(cuerpo, exp=1.2, gamma=0.95, sat=0.8)
    PJ = pal_jefe(np.concatenate([jefe[a_j], garras[a_g]]), np.ones(int(a_j.sum() + a_g.sum()), bool))
    pals = [PAL_FRIA, PJ, None, PAL_FUEGO]
    pr = [p if p is not None else PAL_FRIA for p in pals]
    # plano B
    # solo los tiles con fuego pueden usar PAL3 (si no, el cielo se llena de parches pardos)
    i_b1, _ = R.convertir(f, [PAL_FRIA], 999, base=0.05)
    i_b2, _ = R.convertir(f, [PAL_FRIA, PAL_FUEGO], 999, base=0.05)
    i_b2 = np.where(i_b2 >= 16, i_b2 + 32, i_b2)
    t_fuego = np.kron(fuego.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) > 0.08, np.ones((8, 8))) > 0
    i_b = np.where(t_fuego, i_b2, i_b1).astype(np.uint8)
    i_b, n_b = conv.reducir(i_b, pr, PRES_B)
    # plano A: autopista con PAL0 y jefe con PAL1, contorno oscuro alrededor del jefe
    anillo = R.anillo(a_j) & ~a_g & ~a_calle
    jefe[anillo] = 0
    i_ca, _ = R.convertir(calle, [PAL_FRIA], 999, alfa=a_calle, base=0.05)
    i_je, _ = R.convertir(jefe, [PJ], 999, alfa=a_j | anillo, base=0.04)
    i_a = np.where(i_je > 0, i_je + 16, i_ca).astype(np.uint8)
    i_a, n_a = conv.reducir(i_a, pr, PRES_A)
    anillo_g = R.anillo(a_g)
    garras[anillo_g] = 0
    i_g, n_g = R.convertir(garras, [PJ], PRES_GARRAS, alfa=a_g | anillo_g, base=0.04)
    i_g = np.where(i_g > 0, i_g + 16, 0)
    scr = conv.a_rgb(i_b, pr)
    for i in (i_a, i_g):
        scr = np.where((i % 16 != 0)[..., None], conv.a_rgb(i, pr), scr)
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
    print("tiles: plano B", n_b, "plano A", n_a, "garras", n_g, "SERA 72 =", n_b + n_a + n_g + 72)


if __name__ == "__main__":
    main()
