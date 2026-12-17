#!/usr/bin/env python3
"""Imagen fija del Leviatán Vial, tercera versión (Edwin, 17 dic 03:55: aprueba la plataforma de SERA y la forma del
jefe; el fondo lejano detrás de la cabeza no, debe parecerse a la sala de la ciudad aprobada, con humo y nubes en
scroll).

- Plano B: el plano B aprobado de la ciudad (zona_ciudad.fondo_b_capas, cuadro 0): tres franjas de nubes con scroll
  propio, bruma, edificios en llamas y las columnas de humo (8 cuadros por DMA). Más oscuro para que el jefe se lea
  delante, sin cambiar su color de atardecer.
- Plano A: el cuerpo del jefe (PAL1) y la autopista donde pelea SERA, con las paletas del fondo (PAL0/PAL3).
- Sprites: antebrazos y garras (PAL1). SERA con PAL2.
- Jefe y autopista como en la versión 2 (aprobados). Tramado solo en degradados.

Uso: python3 tools/jefes/leviatan_ciudad_fija.py DIR_RENDERS SALIDA.png
     (capas de blender_leviatan.py; el plano B sale de /tmp/z2capas.pkl, que hace tools/realista/muestra.py)
"""
import os, sys, pickle, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO
import realista_fija as R
from leviatan_realista_fija import pal_jefe

PRES_B, PRES_A, PRES_GARRAS = (int(os.environ.get(k, v)) for k, v in (("PRES_B", "330"), ("PRES_A", "570"), ("PRES_GARRAS", "130")))
Y0 = int(os.environ.get("Y0", "16"))        # fila del plano B de la ciudad que queda arriba de la pantalla
X0 = int(os.environ.get("X0", "60"))        # columnas: el humo queda a los lados de la cabeza


def plano_ciudad():
    f = "/tmp/z2capas.pkl"
    if not os.path.exists(f):
        import zona_ciudad
        pickle.dump(zona_ciudad.fondo_b_capas(), open(f, "wb"))
    capas = pickle.load(open(f, "rb"))
    return np.clip(capas["marcos"][0], 0, 1), capas


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/lev3"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis_v3.png")
    ciudad, capas = plano_ciudad()
    lejano = ciudad[Y0:Y0 + H, X0:X0 + W]
    cuerpo, a_c = cargar(d, "cuerpo")
    garras, a_g = cargar(d, "garras")
    _, a_j = cargar(d, "solo_jefe")
    a_c, a_g, a_j = (a > 0.5 for a in (a_c, a_g, a_j))
    a_j = a_j & a_c
    a_calle = a_c & ~a_j
    silueta = (a_j | a_g).astype(float)
    # ---- fondo lejano: la ciudad aprobada, más baja de brillo; ventanas, incendios y nubes encendidas se conservan
    f = R.graduar_fondo(lejano, valor=float(os.environ.get("VALOR", "0.86")), sat=0.9, tinte=(1.0, 0.97, 0.98), luces=0.8)
    f = R.aura(f, silueta, radio=8, fuerza=float(os.environ.get("AURA", "0.35")))
    tapado = np.kron(a_c.reshape(H // 8, 8, W // 8, 8).all((1, 3)), np.ones((8, 8))) > 0
    f[tapado] = 0
    # ---- jefe: igual que la versión 2 (aprobada); borde frío arriba a la izquierda, de fuego a la derecha
    def subir(img):
        vivo = ((img[..., 0] - img[..., 1:].max(-1)) > 0.25) | (img.min(-1) > 0.85)
        crudo = img.copy()
        img = preparar(nitidez(img, 0.7), exp=float(os.environ.get("EXP", "1.25")), gamma=0.9, sat=1.0)
        img[vivo] = np.clip(crudo[vivo] * 1.1, 0, 1)
        img = R.borde(img, silueta, (-1, -1), (0.55, 0.75, 1.0), 2, 0.9)
        img = R.borde(img, silueta, (1, 0), (1.0, 0.5, 0.15), 2, 0.7)
        return img
    jefe = subir(cuerpo)
    garras = subir(garras)
    # autopista: la de la versión 2 con la luz cálida de la ciudad
    calle = preparar(cuerpo, exp=1.2, gamma=0.95, sat=0.8) * np.array([float(x) for x in os.environ.get("TINTE_CALLE", "1,1,1").split(",")])
    calle = np.clip(calle, 0, 1)
    PJ = pal_jefe(np.concatenate([jefe[a_j], garras[a_g]]), np.ones(int(a_j.sum() + a_g.sum()), bool))
    planos = [(f, (~tapado).astype(float))]
    if os.environ.get("CALLE_EN_PALETA", "0") == "1":
        planos.append((calle, a_calle.astype(float)))
    if os.environ.get("GRIS", "1") == "1":
        # PAL0: la ciudad (15 colores); PAL3: los grises de la autopista aprobada (también le sirven al humo)
        from leviatan_realista_fija import PAL_FRIA
        pals = [conv.paletas_conjuntas(planos, n=1, k=15, comun=0)[0], PJ, None, PAL_FRIA]
    else:
        pals_f = conv.paletas_conjuntas(planos, n=2, k=15, comun=6)   # como la zona de la ciudad aprobada
        pals = [pals_f[0], PJ, None, pals_f[1]]
    pr = [p if p is not None else np.zeros((15, 3)) for p in pals]
    # plano B
    i_b, _ = R.convertir(f, [pals[0], pals[3]], 999, base=0.05)
    i_b = np.where(i_b >= 16, i_b + 32, i_b).astype(np.uint8)
    i_b, n_b = conv.reducir(i_b, pr, PRES_B)
    # plano A: autopista (PAL0/PAL3) y jefe (PAL1) con contorno oscuro
    anillo = R.anillo(a_j) & ~a_g & ~a_calle
    jefe[anillo] = 0
    if os.environ.get("CALLE_PJ", "0") == "1":        # la autopista con la paleta del jefe (sus grises)
        i_ca, _ = R.convertir(calle, [PJ], 999, alfa=a_calle, base=0.05)
        i_ca = np.where(i_ca > 0, i_ca + 16, 0)
    elif os.environ.get("GRIS", "1") == "1":       # la autopista aprobada: grises de PAL3
        i_ca, _ = R.convertir(calle, [pals[3]], 999, alfa=a_calle, base=0.05)
        i_ca = np.where(i_ca > 0, i_ca + 48, 0)
    else:
        i_ca, _ = R.convertir(calle, [pals[0], pals[3]], 999, alfa=a_calle, base=0.05)
        i_ca = np.where(i_ca >= 16, i_ca + 32, i_ca)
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
    colores = len({tuple(c) for p in (pals[0], pals[3]) for c in np.round(p * 7).astype(int)})
    print("tiles: plano B", n_b, "plano A", n_a, "garras", n_g, "SERA 72 =", n_b + n_a + n_g + 72,
          "| colores del fondo", colores)


if __name__ == "__main__":
    main()
