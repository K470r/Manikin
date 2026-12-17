#!/usr/bin/env python3
"""Imagen fija del jefe del centro comercial (La Estrella del Escaparate, visor rojo, sin capa: aprobado por Edwin)
en el estilo realista de la zona 1 aprobada (pedido de Edwin, 17 dic: el fondo cómic parecía de los Simpsons).

- Plano B: el atrio de la zona 1 tal como se aprobó (tools/realista/zona_comercial.py, render en /tmp/z1b.npy),
  más oscuro, menos saturado y un poco frío, para que el jefe se separe.
- Plano A: el pasillo de la zona 1 (piso de mármol y columnas, /tmp/z1a.npy) y el cuerpo del jefe.
- Sprites: brazos del jefe (PAL1) y SERA (PAL2).
- El jefe lleva luz de borde, sombra suave sobre el fondo y contorno oscuro de 1 píxel.
- Tramado solo en degradados suaves.

Uso: python3 tools/jefes/estrella_realista_fija.py DIR_JEFE SALIDA.png   (DIR_JEFE: capas de blender_estrella2.py)
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO, PAL_JEFE
import realista_fija as R

X0 = int(os.environ.get("X0", "48"))           # columna del atrio (512 de ancho) donde empieza la pantalla
PRES_B, PRES_A, PRES_BRAZOS = 470, 400, 90


def borde(rgb, alfa, direccion, color, grosor=2, fuerza=0.9):
    """Luz de borde en 2D: ilumina la franja de la silueta que mira hacia `direccion` (dx, dy)."""
    m = alfa > 0.5
    dx, dy = direccion
    salida = np.zeros(m.shape)
    for k in range(1, grosor + 1):
        sh = np.zeros_like(m)
        ys, xs = slice(max(0, -dy * k), m.shape[0] - max(0, dy * k)), slice(max(0, -dx * k), m.shape[1] - max(0, dx * k))
        yd, xd = slice(max(0, dy * k), m.shape[0] - max(0, -dy * k)), slice(max(0, dx * k), m.shape[1] - max(0, -dx * k))
        sh[ys, xs] = m[yd, xd]                         # sh[y,x] = m[y+dy*k, x+dx*k]: el vecino hacia la luz
        salida = np.maximum(salida, (m & ~sh) * (1.0 - (k - 1) / grosor))
    l = R.lum(rgb)[..., None]
    return np.clip(rgb + salida[..., None] * np.array(color) * fuerza * (0.5 + l), 0, 1)


def main():
    dj = sys.argv[1] if len(sys.argv) > 1 else "/tmp/est4f"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/estr/genesis.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    zb, za, zal = np.load("/tmp/z1b.npy"), np.load("/tmp/z1a.npy"), np.load("/tmp/z1al.npy")
    atrio = zb[16:16 + H, X0:X0 + W]
    pasillo, a_p = za[:, X0:X0 + W], zal[:, X0:X0 + W].copy()
    a_p[:PISO - 12] *= 0                               # del pasillo solo el piso (letrero, jardinera y banca enredaban al jefe)
    cuerpo, a_c = cargar(dj, "cuerpo"); brazos, a_b = cargar(dj, "brazos")
    a_c = (a_c > 0.5).astype(float); a_b = (a_b > 0.5).astype(float)
    a_j = np.maximum(a_c, a_b)
    # ---- fondo: el atrio aprobado, más bajo
    fondo = R.graduar_fondo(atrio, valor=float(os.environ.get("VALOR", "0.66")), sat=0.95, tinte=(0.93, 0.96, 1.06), luces=0.9)
    piso = R.graduar_fondo(pasillo, valor=0.75, sat=0.8, tinte=(0.92, 0.95, 1.05))
    fondo = R.aura(fondo, a_j, radio=9, fuerza=0.6)
    piso = R.aura(piso, a_j, radio=6, fuerza=0.45)
    # ---- jefe: más contraste, luz de borde fría desde arriba a la izquierda (claraboyas) y rosa a la derecha
    rojo_c = (cuerpo[..., 0] - cuerpo[..., 1:].max(-1)) > 0.25
    crudo = cuerpo.copy()
    cuerpo = preparar(nitidez(cuerpo, 0.8), exp=1.8, gamma=0.8)
    cuerpo[rojo_c] = np.clip(crudo[rojo_c] * 1.2, 0, 1)
    brazos = preparar(nitidez(brazos, 0.8), exp=1.8, gamma=0.8)
    for img, al in ((cuerpo, a_c), (brazos, a_b)):
        img[:] = borde(img, a_j, (-1, -1), (0.55, 0.8, 1.0), 2, 0.8)
        img[:] = borde(img, a_j, (1, 0), (1.0, 0.45, 0.6), 1, 0.6)
    # ---- paletas: fondo y piso comparten PAL0 y PAL3; el jefe usa PAL1 (la aprobada)
    pals_f = conv.paletas_conjuntas([(fondo, None), (piso, a_p)], n=2, k=15, comun=3, rampa=4)
    pals = [pals_f[0], PAL_JEFE, None, pals_f[1]]
    i_b, n_b = R.convertir(fondo, [pals[0], pals[3]], PRES_B, base=0.06)
    i_b = np.where(i_b >= 16, i_b + 32, i_b)          # segunda paleta del fondo = PAL3
    # plano A: piso (PAL0/PAL3) y cuerpo del jefe (PAL1) con el contorno oscuro
    anillo = R.anillo(a_c) & ~(a_b > 0.5)
    plano_a = np.where(a_c[..., None] > 0.5, cuerpo, piso)
    m_a = (a_c > 0.5) | (a_p > 0.5) | anillo
    plano_a[anillo] = PAL_JEFE[0]
    i_pi, _ = R.convertir(np.where(m_a[..., None], plano_a, 0), [pals[0], pals[3]], 999, alfa=(a_p > 0.5) & (a_c < 0.5), base=0.05)
    i_pi = np.where(i_pi >= 16, i_pi + 32, i_pi)
    i_cu, _ = R.convertir(plano_a, [PAL_JEFE], 999, alfa=(a_c > 0.5) | anillo, base=0.04)
    i_cu = np.where(i_cu > 0, i_cu + 16, 0)
    i_a = np.where(i_cu > 0, i_cu, i_pi).astype(np.uint8)
    # reducir el plano A entero a su presupuesto (cada tile ya tiene su paleta)
    i_a, n_a = conv.reducir(i_a, [p if p is not None else np.zeros((15, 3)) for p in pals], PRES_A)
    # brazos (sprites) con su contorno
    anillo_b = R.anillo(a_b)
    brazos[anillo_b] = PAL_JEFE[0]
    i_br, n_br = R.convertir(brazos, [PAL_JEFE], PRES_BRAZOS, alfa=(a_b > 0.5) | anillo_b, base=0.04)
    i_br = np.where(i_br > 0, i_br + 16, 0)
    pals_r = [p if p is not None else np.zeros((15, 3)) for p in pals]
    scr = conv.a_rgb(i_b, pals_r)
    r_a = conv.a_rgb(i_a, pals_r)
    scr = np.where((i_a % 16 != 0)[..., None], r_a, scr)
    r_br = conv.a_rgb(i_br, pals_r)
    scr = np.where((i_br % 16 != 0)[..., None], r_br, scr)
    # SERA a la izquierda apuntando al jefe (el sprite de siempre, contorno gris)
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = 30, PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 60:300])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    colores = len({tuple(c) for p in (pals[0], pals[3]) for c in np.round(p * 7).astype(int)})
    print("tiles: plano B", n_b, "plano A", n_a, "brazos", n_br, "SERA 72 =", n_b + n_a + n_br + 72,
          "| colores del fondo", colores)


if __name__ == "__main__":
    main()
