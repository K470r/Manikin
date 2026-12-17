#!/usr/bin/env python3
"""Imagen fija de la Matriarca Basalto (jefe de las Cuevas) en la Genesis, en el estilo realista de los jefes
aprobados.

- Plano B: el fondo aprobado de las cuevas (zona_cuevas.fondo_b_capas) más oscuro y cálido, como la cámara abisal
  alumbrada por el magma. Encima, las estalactitas y las paredes que enmarcan, del render (capa fondo.png). PAL0.
- Plano A: las cornisas de roca (PAL3) y el cuerpo de la bestia colgado de la bóveda (PAL1), con contorno oscuro.
- Sprites: las dos pinzas (PAL1) y SERA (PAL2).

Armado coherente (regla de Edwin, 17 dic): cada pinza se ancla dentro del cuerpo. El sprite de la pinza se queda con
una franja de 4 píxeles del cuerpo alrededor de la unión (el hombro), así, cuando la pinza se mueve unos píxeles en la
animación, nunca se abre un hueco entre el sprite y el plano. El contorno oscuro del cuerpo no se dibuja en la unión.

Uso: python3 tools/jefes/matriarca_fija.py DIR_RENDERS SALIDA.png   (capas de blender_matriarca.py)
"""
import os, sys, pickle, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO
import realista_fija as R

PRES_B, PRES_A, PRES_P = (int(os.environ.get(k, v)) for k, v in (("PRES_B", "340"), ("PRES_A", "575"), ("PRES_P", "170")))
Y0 = int(os.environ.get("Y0", "16"))
X0 = int(os.environ.get("X0", "120"))
ANCLA = 4          # píxeles del cuerpo que el sprite de la pinza se lleva alrededor de la unión


def plano_cuevas():
    f = "/tmp/z5capas.pkl"
    if not os.path.exists(f):
        import zona_cuevas
        pickle.dump(zona_cuevas.fondo_b_capas(), open(f, "wb"))
    return pickle.load(open(f, "rb"))


def cafe(c):
    """Color cálido y oscuro que la Genesis (8 niveles por canal) no vuelva granate ni verde oliva: si al redondear
    rojo y verde quedan iguales con poco azul, sale oliva, así que el verde baja un nivel; si el rojo queda solo
    (36,0,0), sale granate, así que pasa a gris."""
    q = np.round(np.clip(c, 0, 1) * 7) / 7
    if q[0] > 0 and q[1] == 0 and q[2] == 0:
        return np.full(3, q[0])
    if q[0] == q[1] and q[2] < q[1] and q.max() < 0.75 and c[0] > c[2] + 0.05:
        q = np.array([q[0], q[1] - 1 / 7, min(q[2], q[1] - 1 / 7)])
        if q[1] == 0: q = np.full(3, q[0])
    return conv.ajustar(q)


def dilatar(m, r):
    g = m.copy()
    for _ in range(r):
        p = np.pad(g, 1)
        g = g | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return g


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mat_r"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis.png")
    capas = plano_cuevas()
    base = np.clip(capas["marcos"][0], 0, 1)[Y0:Y0 + H, X0:X0 + W]
    fondo, a_f = cargar(d, "fondo")
    cuerpo, a_c = cargar(d, "cuerpo")
    pinzas, a_p = cargar(d, "pinzas")
    _, a_j = cargar(d, "solo_jefe")
    a_f, a_c, a_p, a_j = (a > 0.5 for a in (a_f, a_c, a_p, a_j))
    a_j = a_j & a_c
    a_s = a_c & ~a_j                     # cornisas y bóveda
    # ancla: la franja del cuerpo pegada a cada pinza pasa al sprite (la pinza "entra" en el hombro)
    union = dilatar(a_p, ANCLA) & a_j & ~a_p
    a_ps = a_p | union
    pinzas = np.where(union[..., None], cuerpo, pinzas)
    silueta = (a_j | a_p).astype(float)

    # ---- plano B: la cueva aprobada, oscura y cálida (el magma de abajo); las estalactitas del render encima
    lej = R.graduar_fondo(base, valor=float(os.environ.get("VALOR", "0.5")), sat=0.12, tinte=(1.2, 0.97, 0.74), luces=0.4)
    yy = np.linspace(0, 1, H)[:, None, None]
    lej = np.clip(lej * (1 - 0.5 * np.clip(yy - 0.7, 0, 1)) + np.array([0.85, 0.3, 0.02]) * np.clip((yy - 0.8) / 0.2, 0, 1) ** 2 * 0.6, 0, 1)   # resplandor de lava abajo
    # los cristales ámbar alumbran la roca de alrededor (halo cálido sobre el plano B)
    escena, _ = cargar(d, "escena")
    cri = ((escena[..., 0] > 0.55) & (escena[..., 0] > 1.6 * escena[..., 2] + 0.1) & (escena[..., 1] > 0.25)).astype(float)
    halo = np.clip(R.desenfocar(cri, 9) * 2.5, 0, 1)[..., None] * (yy < 0.8)
    lej = np.clip(lej + halo * np.array([0.42, 0.2, 0.03]), 0, 1)
    est = preparar(fondo, exp=1.1, gamma=1.0, sat=0.6) * np.array([0.95, 0.85, 0.78])
    lej = np.stack([R.desenfocar(lej[..., k], 1.2) for k in range(3)], -1)    # lejos: un poco desenfocado
    f = np.where(a_f[..., None], est, lej)
    f = R.aura(f, silueta, radio=10, fuerza=0.5)
    tapado = np.kron((a_c | a_ps).reshape(H // 8, 8, W // 8, 8).all((1, 3)), np.ones((8, 8))) > 0
    f[tapado] = 0

    # ---- la bestia: obsidiana con luz de borde fría arriba a la izquierda y el magma naranja abajo a la derecha
    def vivo_de(img):
        l = img.max(-1)
        return (img[..., 0] > 0.45) & (img[..., 0] > 1.5 * img[..., 2] + 0.08) & (img[..., 0] > 1.15 * img[..., 1])

    def subir(img, alfa):
        vivo = vivo_de(img)
        crudo = img.copy()
        img = preparar(nitidez(img, float(os.environ.get("NIT", "0.55"))), exp=float(os.environ.get("EXP", "1.25")),
                       gamma=0.9, sat=float(os.environ.get("SAT", "1.0")))
        img[vivo] = np.clip(crudo[vivo] * 1.0, 0, 1)
        img = R.borde(img, alfa.astype(float), (-1, -1), (0.6, 0.75, 1.0), 2, 0.7)
        img = R.borde(img, alfa.astype(float), (1, 1), (1.0, 0.45, 0.1), 1, 0.5)
        return img
    jefe = subir(cuerpo, a_j | a_p)
    pz = subir(pinzas, a_j | a_p)
    suelo = preparar(cuerpo, exp=1.15, gamma=0.95, sat=0.8)

    # ---- paletas: PJ con negro, grises fríos de la obsidiana, rampa de magma y ámbar de los ojos y cristales
    PB = conv.paletas_conjuntas([(f, (~tapado).astype(float))], n=1, k=15, comun=0)[0]
    PB = np.array([cafe(c) for c in PB])
    fijos_j = [(0, 0, 0), (1.0, 0.86, 0.43), (1.0, 0.57, 0.0), (0.86, 0.29, 0.0), (0.43, 0.07, 0.0), (1.0, 0.71, 0.14), (0.71, 0.43, 0.0)]
    todo = np.concatenate([jefe[a_j], pz[a_ps]])
    PJ = conv.paleta(todo[~vivo_de(todo)], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos_j], seed=4)
    for i, c in enumerate(PJ[len(fijos_j):], len(fijos_j)):      # grises oscuros neutros, nunca granate
        if c.max() < 0.5:
            PJ[i] = conv.ajustar(np.full(3, c.mean()) * np.array([0.96, 1.0, 1.06]))
    fijos_s = [(0, 0, 0), (1.0, 0.57, 0.0), (1.0, 0.86, 0.43)]
    PS = conv.paleta(suelo[a_s], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos_s], seed=5)
    for i, c in enumerate(PS[len(fijos_s):], len(fijos_s)):
        if c.max() < 0.35:
            PS[i] = conv.ajustar(np.full(3, c.mean()) * np.array([1.0, 0.98, 0.96]))
    pals = [PB, PJ, None, PS]
    pr = [p if p is not None else np.zeros((15, 3)) for p in pals]

    i_b, _ = R.convertir(f, [PB], 999, base=0.05)
    i_b, n_b = conv.reducir(i_b.astype(np.uint8), pr, PRES_B)
    # plano A: el contorno oscuro rodea el cuerpo pero no la unión con las pinzas ni lo que tapa la roca
    anillo = R.anillo(a_j) & ~a_s & ~a_ps
    jefe[anillo] = 0
    i_s, _ = R.convertir(suelo, [PS], 999, alfa=a_s, base=0.05)
    i_s = np.where(i_s > 0, i_s + 48, 0)
    i_j, _ = R.convertir(jefe, [PJ], 999, alfa=a_j | anillo, base=0.03)
    i_a = np.where(i_j > 0, i_j + 16, i_s).astype(np.uint8)
    if os.environ.get("REDUCIR_RGB", "0") == "1":
        # agrupa los tiles por su imagen y los vuelve a tramar: sin escalones de tiles copiados (el saco grande)
        rgb_a = np.where(a_j[..., None] | anillo[..., None], jefe, suelo)
        pr_a = [PB, PJ, np.full((15, 3), 9.0), PS]
        i_a, n_a = conv.reducir_rgb(i_a, rgb_a, pr_a, PRES_A, fuerza=0.06)
    else:
        i_a, n_a = conv.reducir(i_a, pr, PRES_A)
    # sprites de las pinzas: contorno solo hacia afuera, nunca hacia el cuerpo
    anillo_p = R.anillo(a_ps) & ~a_j
    pz[anillo_p] = 0
    i_p, n_p = R.convertir(pz, [PJ], PRES_P, alfa=a_ps | anillo_p, base=0.03)
    i_p = np.where(i_p > 0, i_p + 16, 0)
    scr = conv.a_rgb(i_b, pr)
    scr = np.where((i_a % 16 != 0)[..., None], conv.a_rgb(i_a, pr), scr)
    scr = np.where((i_p % 16 != 0)[..., None], conv.a_rgb(i_p, pr), scr)

    # SERA en la cornisa de la izquierda, apuntando arriba a la cabeza
    spr = sera3d.dibujar(sera.apunta(int(os.environ.get("APUNTA", "135")))(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = int(os.environ.get("SERA_X", "8")), PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)

    # cuentas de sprites por línea (pinzas + SERA) y en total
    def por_linea(m, x0=0):
        ys, xs = np.nonzero(m)
        cuenta = np.zeros(H, int)
        if len(ys) == 0: return cuenta, 0
        tiles = set(zip(ys // 8, (xs - x0) // 8))
        # sprites de 32x32 (4x4 tiles) en rejilla de 8: cada bloque 32x32 con algo es un sprite
        bloques = set((ty // 4, tx // 4) for ty, tx in tiles)
        for by, bx in bloques:
            cuenta[by * 32:by * 32 + 32] += 1
        return cuenta, len(bloques)
    c_p, n_sp = por_linea(i_p > 0)
    c_s, n_ss = por_linea(msk.astype(bool))
    linea = c_p.copy()
    linea[y0:y0 + h] += c_s[:h].max() if n_ss else 0
    total = n_b + n_a + n_p + 72
    print(f"tiles: plano B {n_b} plano A {n_a} pinzas {n_p} SERA 72 = {total}")
    print(f"sprites: pinzas {n_sp} (32x32), máx por línea con SERA {linea.max()}")
    print(f"ancla: {int(union.sum())} píxeles del hombro dentro del sprite de las pinzas")
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 0:240])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    # hoja de armado: pinzas movidas 2 px en cada dirección sobre el cuerpo, para ver que no se abre ningún hueco
    hojas = []
    for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (2, 2)):
        s2 = conv.a_rgb(i_b, pr)
        s2 = np.where((i_a % 16 != 0)[..., None], conv.a_rgb(i_a, pr), s2)
        ip = np.roll(np.roll(i_p, dy, 0), dx, 1)
        s2 = np.where((ip % 16 != 0)[..., None], conv.a_rgb(ip, pr), s2)
        hojas.append(conv.png(conv.ajustar(s2))[30:180, 10:210])     # las dos hoces y sus hombros
    hoja = np.concatenate([np.concatenate(hojas[:3], 1), np.concatenate(hojas[3:], 1)], 0)
    Image.fromarray(hoja).resize((hoja.shape[1] * 2, hoja.shape[0] * 2), Image.NEAREST).save(out.replace(".png", "_armado.png"))


if __name__ == "__main__":
    main()
