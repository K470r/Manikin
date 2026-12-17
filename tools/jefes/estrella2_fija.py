#!/usr/bin/env python3
"""Imagen fija de La Estrella del Escaparate (tercera versión: androide gigante en el centro comercial abandonado)
tal como queda en la Genesis (regla de Edwin: todo enemigo se aprueba
como imagen fija antes de animarlo).

Toma las capas que deja blender_estrella2.py y las pasa a 320 x 224 con los límites de la consola:
- Fondo de la tienda en el plano A, cuerpo del jefe (torso, cabeza, letrero y montón) en el plano B y brazos como
  sprites. Los tres comparten PAL0, PAL1 y PAL3 (cada tile de 8x8 elige una), 45 colores en total.
- SERA: sprite con PAL2.
- Cada plano con su tope de tiles distintos.

Uso: python3 tools/jefes/estrella2_fija.py DIR_RENDERS SALIDA.png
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
# PAL1, a mano: rampa de 8 grises neutros para las placas (con tinte salían verdosas), marrones de la gabardina y rojos de la posesión
# (con k-medias todo el jefe salía rosado).
PAL_JEFE = np.array([[g, g, g] for g in range(8)] + [[3, 2, 1], [4, 3, 2], [2, 0, 0], [4, 0, 1], [6, 1, 2],
                                                      [7, 3, 3], [7, 5, 5]]) / 7.0
# PAL3: grises y los colores de los letreros y neones (sin ellos el lugar no se reconoce como centro comercial).
PAL_CALIDA = np.array(_G + [[4, 3, 2], [7, 2, 4], [2, 6, 7], [2, 6, 3], [6, 4, 1], [5, 1, 1], [1, 2, 4]]) / 7.0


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


def nitidez(img, k=0.6):
    """Máscara de enfoque: al bajar a 320x224 los cantos de las placas se ablandan; esto los recupera."""
    from PIL import ImageFilter
    im = Image.fromarray(conv.png(img)).filter(ImageFilter.GaussianBlur(1.0))
    b = np.asarray(im).astype(float) / 255
    return np.clip(img + (img - b) * k, 0, 1)


def sprite_sera(ruta, w=64, h=72):
    """Render de SERA (256x288, fondo transparente) a un sprite de 64x72 con 15 colores (PAL2)."""
    im = Image.open(ruta).convert("RGBA").resize((w, h), Image.BOX)
    a = np.asarray(im).astype(float) / 255
    al = a[..., 3]; rgb = np.where(al[..., None] > 0.02, a[..., :3] / np.maximum(al[..., None], 1e-3), 0)
    rgb = preparar(nitidez(np.clip(rgb, 0, 1), 0.5), exp=1.05, gamma=0.95, sat=1.1)
    m = al > 0.5
    pal = conv.paleta(rgb[m], 15, fijos=[(0, 0, 0)], seed=3)
    i, _ = conv.plano_multi(rgb, [pal], 999, 0.0, alfa=m.astype(float))
    return conv.a_rgb(i, [pal]), (i % 16 != 0)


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
    vivo = (fondo.max(-1) - fondo.min(-1)) > 0.25          # neones y letreros: no se levantan, si no se queman a blanco
    crudo_f = fondo.copy()
    fondo = preparar(fondo, exp=1.45, gamma=0.8, sat=1.3)
    fondo[vivo] = preparar(crudo_f[vivo], exp=0.95, gamma=0.9, sat=1.2)
    fondo[tapado] = 0
    rojo_vivo = (cuerpo[..., 0] - cuerpo[..., 1:].max(-1)) > 0.25     # visor y venas: no se levantan, si no se queman a blanco
    crudo = cuerpo.copy()
    cuerpo = preparar(nitidez(cuerpo, 0.8), exp=1.7, gamma=0.8)
    cuerpo[rojo_vivo] = np.clip(crudo[rojo_vivo] * 1.15, 0, 1)
    brazos = preparar(nitidez(brazos, 0.8), exp=1.7, gamma=0.8)
    # PAL0 y PAL3 para el centro comercial, a mano (gris frío y gris cálido sobre la misma rampa de 8 grises).
    pals = [PAL_FRIA, None, PAL_CALIDA]
    pals[1] = PAL_JEFE
    i_f, n_f = conv.plano_multi(fondo, [PAL_FRIA, PAL_CALIDA], PRES_FONDO, 0.035)
    i_f = np.where(i_f >= 16, i_f + 16, i_f)      # la segunda paleta del fondo es PAL3 (índice 2 en pals)
    # Jefe entero con PAL1: si cada tile elige paleta, las placas quedan con parches de otro tono.
    i_c, _ = conv.plano_multi(cuerpo, [pals[1]], PRES_CUERPO, 0.07, alfa=m_c.astype(float))
    i_c = np.where(i_c > 0, i_c + 16, 0)
    n_c = len({conv._canon(x) for x in conv._tiles(i_c)})
    i_b, n_b = conv.plano_multi(brazos, [pals[1]], PRES_BRAZOS, 0.04, alfa=m_b.astype(float))
    i_b = np.where(i_b > 0, i_b + 16, 0)
    r_f = conv.a_rgb(i_f, pals)
    r_c = conv.a_rgb(i_c, pals)
    r_b = conv.a_rgb(i_b, pals)
    scr = r_f.copy()
    scr = np.where((m_c & (i_c % 16 != 0))[..., None], r_c, scr)
    scr = np.where((m_b & (i_b % 16 != 0))[..., None], r_b, scr)
    # SERA a la izquierda, mirando al jefe: el sprite de la etapa 1 de la hoja de etapas, si está
    ruta = os.environ.get("SERA_PNG")
    if ruta:
        img, msk = sprite_sera(ruta)
    else:
        spr = sera3d.dibujar(sera.apunta(135)(0))
        lut = np.array(sera.PAL_A, float) / 255.0
        img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = 30, PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    # recorte del jefe a 4 veces, para ver el detalle de los píxeles
    Image.fromarray(conv.png(scr[0:200, 60:300])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    print("tiles distintos: fondo", n_f, "cuerpo", n_c, "brazos", n_b, "SERA 72 =", n_f + n_c + n_b + 72)


if __name__ == "__main__":
    main()
