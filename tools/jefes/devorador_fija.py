#!/usr/bin/env python3
"""Imagen fija del Devorador de Esporas (jefe de la Selva) en la Genesis, en el estilo realista de los jefes
aprobados.

- Plano B: la selva aprobada (zona_selva.fondo_b_capas, cuadro 0) mucho más oscura y con niebla verde: el bosque
  está mutado por el vapor del jefe (idea de Edwin). Encima, los troncos retorcidos y las lianas del render (capa
  fondo.png). PAL0 entera para el bosque.
- Plano A: el suelo del claro (lodo, escalones con musgo, raíces, espinas clavadas) en PAL3 y el cuerpo de la bestia
  en PAL1, con contorno oscuro de 1 píxel.
- Sprites: la cabeza con las mandíbulas (PAL1, con contorno), las esporas que flotan y SERA (PAL2).
- El jefe se separa del fondo por la luz de sus sacos de esporas y del musgo, y por un borde frío de luna.

Uso: python3 tools/jefes/devorador_fija.py DIR_RENDERS SALIDA.png   (capas de blender_devorador.py)
"""
import os, sys, pickle, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO
import realista_fija as R

PRES_B, PRES_A, PRES_C = (int(os.environ.get(k, v)) for k, v in (("PRES_B", "300"), ("PRES_A", "600"), ("PRES_C", "110")))
Y0 = int(os.environ.get("Y0", "20"))
X0 = int(os.environ.get("X0", "96"))
N_ESPORAS = 24          # sprites de 8x8, un tile cada uno (4 formas)


def plano_selva():
    f = "/tmp/z4capas.pkl"
    if not os.path.exists(f):
        import zona_selva
        pickle.dump(zona_selva.fondo_b_capas(), open(f, "wb"))
    return pickle.load(open(f, "rb"))


def niebla(img, fuerza, color=(0.16, 0.3, 0.14)):
    """Niebla verde que sube del suelo: más espesa abajo y en el medio de la pantalla."""
    yy = np.linspace(0, 1, img.shape[0])[:, None, None]
    k = fuerza * (0.35 + 0.65 * yy)
    return img * (1 - k) + np.array(color) * k


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/dev_r"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis.png")
    capas = plano_selva()
    base = np.clip(capas["marcos"][0], 0, 1)[Y0:Y0 + H, X0:X0 + W]
    fondo, a_f = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    cab, a_h = cargar(d, "cabeza")
    _, a_j = cargar(d, "solo_jefe")
    a_f, a_c, a_h, a_j = (a > 0.5 for a in (a_f, a_c, a_h, a_j))
    a_j = a_j & a_c
    a_s = a_c & ~a_j                     # suelo del claro
    silueta = (a_j | a_h).astype(float)

    # ---- plano B: la selva de día pasa a un bosque oscuro con niebla verde; los troncos del render encima
    lej = R.graduar_fondo(base, valor=float(os.environ.get("VALOR", "0.32")), sat=0.6, tinte=(0.8, 1.0, 0.85), luces=0.3)
    lej = niebla(lej, 0.35)
    tr = niebla(preparar(fondo, exp=1.0, gamma=1.0, sat=0.7) * 0.75, 0.25)
    f = np.where(a_f[..., None], tr, lej)
    f = R.aura(f, silueta, radio=10, fuerza=0.45)
    tapado = np.kron((a_c | a_h).reshape(H // 8, 8, W // 8, 8).all((1, 3)), np.ones((8, 8))) > 0
    f[tapado] = 0

    # ---- la bestia: contraste, luz de borde fría arriba a la izquierda (luna) y verde atrás a la derecha
    def subir(img):
        # sacos de esporas y ojos: amarillo-verde claro (azul bajo); se pasan a un brillo amarillo-verde saturado
        vivo = (img[..., 1] > 0.45) & (img[..., 2] < 0.62 * img[..., 1]) & (img[..., 0] < 1.15 * img[..., 1])
        l = img.max(-1, keepdims=True)
        brillo = np.clip(np.concatenate([l * 0.85, l * 1.0, l * 0.18], -1) * 1.15, 0, 1)
        brillo = np.where(l > 0.85, np.clip(brillo + (l - 0.85) * np.array([1.5, 0.5, 2.5]), 0, 1), brillo)
        img = np.where(vivo[..., None], brillo, img)
        crudo = img.copy()
        img = preparar(nitidez(img, float(os.environ.get("NIT", "0.5"))), exp=float(os.environ.get("EXP", "1.0")),
                       gamma=0.9, sat=float(os.environ.get("SAT", "1.0")))
        img[vivo] = np.clip(crudo[vivo] * 1.05, 0, 1)
        img = R.borde(img, silueta, (-1, -1), (0.65, 0.85, 1.0), 2, 0.8)
        img = R.borde(img, silueta, (1, 0), (0.55, 1.0, 0.35), 1, 0.5)
        return img
    jefe = subir(cuerpo)
    cab = subir(cab)
    suelo = preparar(cuerpo, exp=1.1, gamma=0.95, sat=0.8)

    # ---- paletas
    PB = conv.paletas_conjuntas([(f, (~tapado).astype(float))], n=1, k=15, comun=0)[0]
    fijos_j = [(0, 0, 0), (0.86, 1.0, 0.29), (1.0, 1.0, 0.71), (0.57, 0.71, 0.14), (0.71, 0.29, 0.29), (0.86, 0.71, 0.43)]
    PJ = conv.paleta(np.concatenate([jefe[a_j], cab[a_h]]), 15, fijos=[conv.ajustar(np.array(c)) for c in fijos_j], seed=4)
    PS = conv.paleta(suelo[a_s], 15, fijos=[conv.ajustar(np.zeros(3))], seed=5)
    ESP = np.array([[0.86, 1.0, 0.29], [0.57, 0.86, 0.14], [0.29, 0.57, 0.0]])
    pals = [PB, PJ, None, PS]
    pr = [p if p is not None else np.zeros((15, 3)) for p in pals]

    i_b, _ = R.convertir(f, [PB], 999, base=0.05)
    i_b, n_b = conv.reducir(i_b.astype(np.uint8), pr, PRES_B)
    anillo = R.anillo(a_j) & ~a_h & ~a_s
    jefe[anillo] = 0
    i_s, _ = R.convertir(suelo, [PS], 999, alfa=a_s, base=0.05)
    i_s = np.where(i_s > 0, i_s + 48, 0)
    i_j, _ = R.convertir(jefe, [PJ], 999, alfa=a_j | anillo, base=0.03)
    i_a = np.where(i_j > 0, i_j + 16, i_s).astype(np.uint8)
    i_a, n_a = conv.reducir(i_a, pr, PRES_A)
    anillo_h = R.anillo(a_h)
    cab[anillo_h] = 0
    i_h, n_h = R.convertir(cab, [PJ], PRES_C, alfa=a_h | anillo_h, base=0.03)
    i_h = np.where(i_h > 0, i_h + 16, 0)
    scr = conv.a_rgb(i_b, pr)
    for i in (i_a, i_h):
        scr = np.where((i % 16 != 0)[..., None], conv.a_rgb(i, pr), scr)

    # SERA a la izquierda, al pie de los escalones, apuntando a la boca
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = int(os.environ.get("SERA_X", "18")), PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)

    # esporas que flotan: puntitos de 1 a 3 píxeles con el amarillo-verde de los sacos (sprites de un tile)
    rnd = np.random.default_rng(3)
    for _ in range(N_ESPORAS):
        x, y = rnd.integers(8, W - 8), rnd.integers(20, PISO - 10)
        r = rnd.integers(0, 2)
        c = ESP[rnd.integers(0, 3)]
        scr[y - r:y + r + 1, x] = c
        scr[y, x - r:x + r + 1] = c
    scr = conv.ajustar(scr)
    total = n_b + n_a + n_h + 72 + 4
    print(f"tiles: plano B {n_b} plano A {n_a} cabeza {n_h} SERA 72, esporas 4 = {total}")
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 0:240])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))


if __name__ == "__main__":
    main()
