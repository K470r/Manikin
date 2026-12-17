#!/usr/bin/env python3
"""Imagen fija del Silo-Hidra en la Genesis, en el estilo realista de los jefes aprobados (centro comercial y
Leviatán Vial).

- Plano B: el plano B aprobado de la base militar (zona_militar.fondo_b_capas, cuadro 0): nubes en franjas, hangares,
  torre de control y columnas de humo, que se ve por la brecha de arriba del silo. Un poco más oscuro para que el
  jefe se lea delante. PAL0 entera para la base.
- Plano A: el silo (muros, pilares del rebote, pasarela con compuertas, agua) con sus grises en PAL3, y el torso del
  jefe con la cúpula de radar en PAL1, con contorno oscuro de 1 píxel.
- Sprites: las tres torretas (PAL1, con contorno), la lluvia de la zona (3 sprites de 32x32 = 48 tiles) y SERA (PAL2).
- Luz de borde en el jefe y sombra suave sobre el fondo. Tramado solo en degradados.

Uso: python3 tools/jefes/silo_fija.py DIR_RENDERS SALIDA.png   (capas de blender_silo_real.py)
"""
import os, sys, pickle, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import cargar, preparar, nitidez, conv, sera, sera3d, W, H, PISO
import realista_fija as R

PRES_B, PRES_A, PRES_T = (int(os.environ.get(k, v)) for k, v in (("PRES_B", "240"), ("PRES_A", "600"), ("PRES_T", "100")))
Y0 = int(os.environ.get("Y0", "32"))         # fila del plano B de la base que queda arriba de la pantalla
X0 = int(os.environ.get("X0", "130"))        # columnas: una columna de humo a cada lado de la cúpula
TILES_LLUVIA = 48


def plano_base():
    f = "/tmp/z3capas.pkl"
    if not os.path.exists(f):
        import zona_militar
        pickle.dump(zona_militar.fondo_b_capas(), open(f, "wb"))
    return pickle.load(open(f, "rb"))


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/silo_r"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "genesis.png")
    capas = plano_base()
    base = np.clip(capas["marcos"][0], 0, 1)
    lejano = base[Y0:Y0 + H, X0:X0 + W]
    cuerpo, a_c = cargar(d, "cuerpo")
    torr, a_t = cargar(d, "torretas")
    _, a_j = cargar(d, "solo_jefe")
    a_c, a_t, a_j = (a > 0.5 for a in (a_c, a_t, a_j))
    # el render sale tibio por el óxido y las luces rojas: el blindaje vuelve a su gris verdoso frío; las luces
    # rojas (ojo, juntas, troneras) y el amarillo de las franjas se quedan como están
    def enfriar(img):
        vivo = ((img[..., 0] > 0.5) & (img[..., 0] > 1.8 * img[..., 1:].max(-1))) | ((img[..., 0] > 0.3) & (img[..., 1] > 0.55 * img[..., 0]) & (img[..., 2] < 0.4 * img[..., 1]))
        # brillo rosado de las juntas y franjas encendidas (el óxido es naranja: azul mucho menor que verde)
        glow = (img[..., 0] > 0.5) & (img[..., 0] > 1.4 * img[..., 1]) & (img[..., 2] > 0.7 * img[..., 1])
        r_ = img[..., 0:1]
        img = np.where(glow[..., None], np.clip(np.concatenate([r_ * 1.05, r_ * 0.12 + np.clip(r_ - 0.85, 0, 1) * 2.5, r_ * 0.06 + np.clip(r_ - 0.85, 0, 1) * 1.8], -1), 0, 1), img)
        vivo |= glow
        g = img.mean(-1, keepdims=True)
        x = g + (img - g) * float(os.environ.get("DESAT", "0.35"))
        x = x * np.array([float(v) for v in os.environ.get("TINTE", "0.95,0.98,1.02").split(",")])
        return np.where(vivo[..., None], img, np.clip(x, 0, 1))
    cuerpo, torr = enfriar(cuerpo), enfriar(torr)
    # el ojo-radar: la emisión sale blanca quemada en el render; se vuelve rojo con el centro claro
    ys, xs = np.nonzero(a_j & (cuerpo.min(-1) > 0.8))
    sel = ys < 90
    if sel.any():
        # el ojo es la mancha brillante más cercana a donde cae en pantalla (la cúpula blanca también brilla)
        oy_, ox_ = (float(v) for v in os.environ.get("OJO", "41,196").split(","))
        dd = np.hypot(ys - oy_, xs - ox_)
        sel &= dd < 9
        cy, cx = np.median(ys[sel]), np.median(xs[sel])
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot(yy - cy, xx - cx)
        ojo = a_j & (r < 7)
        t = np.clip(1 - r / 7, 0, 1)[..., None]
        rojo = np.array([0.95, 0.12, 0.05]) * (1 - t) + np.array([1.0, 0.75, 0.55]) * t ** 2
        cuerpo = np.where(ojo[..., None], np.clip(rojo, 0, 1), cuerpo)
        halo = a_j & (r >= 7) & (r < 14)
        k = np.clip(1 - (r - 7) / 7, 0, 1)[..., None] * 0.45
        cuerpo = np.where(halo[..., None], np.clip(cuerpo * (1 - k) + np.array([0.9, 0.15, 0.08]) * k, 0, 1), cuerpo)
    a_j = a_j & a_c
    a_silo = a_c & ~a_j
    silueta = (a_j | a_t).astype(float)
    # ---- fondo: la base aprobada, algo más baja de brillo, con sombra suave del jefe
    f = R.graduar_fondo(lejano, valor=float(os.environ.get("VALOR", "0.85")), sat=0.9, tinte=(1.0, 1.0, 1.0), luces=0.8)
    f = R.aura(f, silueta, radio=8, fuerza=0.35)
    tapado = np.kron(a_c.reshape(H // 8, 8, W // 8, 8).all((1, 3)), np.ones((8, 8))) > 0
    f[tapado] = 0

    # ---- jefe y torretas: contraste, luz de borde fría arriba a la izquierda (relámpago), cálida a la derecha
    def subir(img):
        vivo = ((img[..., 0] > 0.5) & (img[..., 0] > 1.8 * img[..., 1:].max(-1))) | (img.min(-1) > 0.85)
        crudo = img.copy()
        img = preparar(nitidez(img, float(os.environ.get("NIT", "0.4"))), exp=float(os.environ.get("EXP", "1.3")), gamma=0.9, sat=float(os.environ.get("SAT", "0.75")))
        img[vivo] = np.clip(crudo[vivo] * 1.1, 0, 1)
        img = R.borde(img, silueta, (-1, -1), (0.6, 0.78, 1.0), 2, 0.9)
        img = R.borde(img, silueta, (1, 0), (1.0, 0.55, 0.2), 1, 0.6)
        return img
    # el óxido y los remaches salen como ruido de un píxel: se alisan (mediana 3x3) fuera de las luces rojas,
    # así el blindaje queda en placas limpias y los tiles se repiten más
    def alisar(img):
        from PIL import Image, ImageFilter
        vivo = (img[..., 0] > 0.45) & (img[..., 0] > 1.8 * img[..., 1:].max(-1))
        m = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(int(os.environ.get("MEDIANA", "3"))))) / 255.0
        return np.where(vivo[..., None], img, m)
    cuerpo, torr = alisar(cuerpo), alisar(torr)
    jefe = subir(cuerpo)
    torr = subir(torr)
    silo = preparar(cuerpo, exp=1.1, gamma=0.95, sat=0.8)
    # ---- paletas
    PB = conv.paletas_conjuntas([(f, (~tapado).astype(float))], n=1, k=15, comun=0)[0]
    fijos_j = [(0, 0, 0), (1.0, 0.14, 0.0), (1.0, 0.86, 0.71), (0.71, 0.04, 0.0), (0.43, 0.02, 0.0), (0.86, 0.29, 0.14)]
    todo = np.concatenate([jefe[a_j], torr[a_t]])
    rojo_ = (todo[:, 0] > 0.45) & (todo[:, 0] > 1.8 * todo[:, 1:].max(1))
    PJ = conv.paleta(todo[~rojo_], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos_j], seed=4)
    # los grises oscuros con un poco de rojo se redondean en la Genesis a granate puro (36,0,0): se dejan neutros
    for i, c in enumerate(PJ):
        if c.max() < 0.5 and not (c[0] > 0.3 and c[0] > 2.5 * c[1:].max()):
            PJ[i] = conv.ajustar(np.full(3, c.mean()) * np.array([0.97, 1.0, 1.04]))
    fijos_s = [(0, 0, 0), (0.86, 0.57, 0.0), (1.0, 0.57, 0.14)]
    PS = conv.paleta(silo[a_silo], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos_s], seed=5)
    pals = [PB, PJ, None, PS]
    pr = [p if p is not None else np.zeros((15, 3)) for p in pals]
    # plano B
    i_b, _ = R.convertir(f, [PB], 999, base=0.05)
    i_b, n_b = conv.reducir(i_b.astype(np.uint8), pr, PRES_B)
    # plano A: silo (PAL3) y jefe (PAL1) con contorno oscuro (no sobre lo del silo que lo tapa)
    anillo = R.anillo(a_j) & ~a_t & ~a_silo
    jefe[anillo] = 0
    i_si, _ = R.convertir(silo, [PS], 999, alfa=a_silo, base=0.05)
    i_si = np.where(i_si > 0, i_si + 48, 0)
    i_je, _ = R.convertir(jefe, [PJ], 999, alfa=a_j | anillo, base=0.025)
    i_a = np.where(i_je > 0, i_je + 16, i_si).astype(np.uint8)
    i_a, n_a = conv.reducir(i_a, pr, PRES_A)
    # torretas (sprites) con su contorno
    anillo_t = R.anillo(a_t)
    torr[anillo_t] = 0
    i_t, n_t = R.convertir(torr, [PJ], PRES_T, alfa=a_t | anillo_t, base=0.025)
    i_t = np.where(i_t > 0, i_t + 16, 0)
    scr = conv.a_rgb(i_b, pr)
    for i in (i_a, i_t):
        scr = np.where((i % 16 != 0)[..., None], conv.a_rgb(i, pr), scr)
    # SERA a la izquierda, sobre la pasarela, apuntando a las torretas
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = 30, PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    # lluvia de la zona: sprites encima de todo, con el gris azulado más cercano de PAL3
    import zona_militar
    gotas = zona_militar.gota_sprites()
    for (x, y, k) in zona_militar.lluvia(0):
        rgb, m = gotas[k]
        c = PS[np.argmin(((PS - rgb[m].mean(0)) ** 2).sum(1))]
        for yy, xx in zip(*np.nonzero(m)):
            Y, X = y + yy, x + xx
            if 0 <= Y < H and 0 <= X < W: scr[Y, X] = c
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 40:280])).resize((240 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    total = n_b + n_a + n_t + 72 + TILES_LLUVIA
    print("tiles: plano B", n_b, "plano A", n_a, "torretas", n_t, "SERA 72, lluvia", TILES_LLUVIA, "=", total)


if __name__ == "__main__":
    main()
