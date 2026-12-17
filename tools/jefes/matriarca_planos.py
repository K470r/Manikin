#!/usr/bin/env python3
"""Matriarca Basalto con el arte de Edwin (17 dic): su caverna en el plano A y su criatura en el plano B.

Edwin mandó dos imágenes suyas: la caverna en pixel art ("la podemos precalcular sin necesidad que sea realista") y
la criatura aislada sobre negro, y pidió el reparto: "ese fondo sería el plane A, el bicho alienigena ... podría ser
el plane B". Aquí se pasan a la Genesis: 320x224, paletas de 15 colores, tiles de 8x8 dentro del presupuesto.

Cómo se ve la criatura (plano B) si el plano A va delante: los tiles de la criatura van con prioridad ALTA y los de
la caverna con prioridad BAJA. En la Genesis el orden es: sprites altos, A alto, B alto, sprites bajos, A bajo, B bajo.
Así la criatura queda delante de la caverna, y donde un píxel de la criatura vale 0 se ve la caverna. La roca que
debe tapar a la criatura (cornisas y piso de adelante) se recorta a píxel en la propia criatura: esos píxeles quedan
en 0 y se ve la roca del plano A. Los tiles del plano A que la criatura tapa enteros no se guardan (tile vacío).

Patas que se mueven (sprites, PAL1, prioridad alta): la pata de garfios de la izquierda de la cabeza y la pata
raptora de adelante. Regla de armado de Edwin: cada sprite se lleva una franja de 4 píxeles del cuerpo alrededor de
su unión (el hombro), así al moverse unos píxeles nunca se abre un hueco.

Paletas: PAL0 y PAL3 la caverna (cada tile elige), PAL1 la criatura y sus patas, PAL2 SERA.
Uso: python3 tools/jefes/matriarca_planos.py CAVERNA.png CRIATURA.png SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import conv, sera, sera3d, nitidez, W, H
import realista_fija as R

ent = lambda k, v: int(os.environ.get(k, v))
PRES_A, PRES_B, PRES_P = ent("PRES_A", "650"), ent("PRES_B", "400"), ent("PRES_P", "110")
ESC = float(os.environ.get("ESC", "0.235"))       # escala de la criatura (su imagen a la pantalla)
CX, CY = ent("CX", "66"), ent("CY", "0")          # dónde cae la esquina de arriba a la izquierda de su recorte
ANCLA = 4
# patas que se mueven, en coordenadas de la imagen de Edwin (1188x832)
PATAS = {
    "garfios_izq": [(222, 215), (345, 215), (398, 235), (395, 262), (362, 275), (330, 300), (285, 360), (262, 500), (222, 500)],
    "raptora": [(560, 405), (640, 395), (676, 400), (674, 442), (640, 482), (590, 522), (540, 557), (470, 577), (416, 584),
                (412, 560), (470, 535), (520, 503), (545, 470), (552, 430)],
}
# roca de adelante de la caverna (en píxeles de pantalla): cornisas escalonadas y piso; tapa a la criatura
ROCA = [
    [(0, 104), (72, 104), (75, 114), (62, 133), (70, 150), (104, 151), (113, 171), (84, 179), (84, 224), (0, 224)],
    [(320, 85), (252, 87), (249, 100), (262, 122), (268, 140), (216, 145), (211, 162), (236, 180), (240, 224), (320, 224)],
    [(80, 177), (120, 173), (160, 171), (205, 172), (243, 177), (250, 224), (80, 224)],
]
SUELO_SERA = 152      # fila de la cara de arriba del escalón bajo de la izquierda


def dilatar(m, r):
    g = m.copy()
    for _ in range(r):
        p = np.pad(g, 1)
        g = g | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return g


def erosionar(m, r):
    return ~dilatar(~m, r)


def sin_sueltos(m, minimo=24):
    """Quita los pedacitos sueltos (regla de armado: nada flota): componentes de menos de `minimo` píxeles."""
    m = m.copy()
    visto = np.zeros_like(m)
    h, w = m.shape
    for y0, x0 in zip(*np.nonzero(m)):
        if visto[y0, x0]: continue
        pila, comp = [(y0, x0)], []
        visto[y0, x0] = True
        while pila:
            y, x = pila.pop(); comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                v, u = y + dy, x + dx
                if 0 <= v < h and 0 <= u < w and m[v, u] and not visto[v, u]:
                    visto[v, u] = True; pila.append((v, u))
        if len(comp) < minimo:
            for y, x in comp: m[y, x] = False
    return m


def poligono(shape, pts):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    return np.asarray(im) > 127


def a_pantalla(img, x0, y0):
    """Pega img (h,w,...) en un lienzo de la pantalla con su esquina en (x0, y0), recortando lo que se sale."""
    out = np.zeros((H, W) + img.shape[2:], img.dtype)
    h, w = img.shape[:2]
    ys, xs = max(0, y0), max(0, x0)
    ye, xe = min(H, y0 + h), min(W, x0 + w)
    out[ys:ye, xs:xe] = img[ys - y0:ye - y0, xs - x0:xe - x0]
    return out


def main():
    f_cav, f_cri, out = sys.argv[1], sys.argv[2], sys.argv[3]
    # ---- caverna (plano A): su pixel art bajado a 320x224 por promedio (la trama de su dibujo queda como tono)
    filtro = {"box": Image.BOX, "near": Image.NEAREST, "lanczos": Image.LANCZOS}[os.environ.get("FILTRO", "near")]
    cav = np.asarray(Image.open(f_cav).convert("RGB").resize((W, H), filtro)).astype(float) / 255
    cav = np.clip((cav - 0.01) * 1.08, 0, 1)
    roca = np.zeros((H, W), bool)
    for p in ROCA: roca |= poligono((H, W), p)

    # ---- criatura (plano B): silueta sobre el negro, recortada y escalada
    cri0 = np.asarray(Image.open(f_cri).convert("RGB")).astype(float) / 255
    a0 = cri0.max(-1) > 0.045
    a0 = erosionar(dilatar(a0, 2), 2)               # cierra huecos chicos del contorno
    ys, xs = np.nonzero(a0)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    w, h = int(round((bx1 - bx0) * ESC)), int(round((by1 - by0) * ESC))

    def bajar(img):
        im = Image.fromarray((np.clip(img[by0:by1, bx0:bx1], 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.resize((w, h), Image.BOX)).astype(float) / 255
    al = bajar(np.repeat(a0[..., None].astype(float), 3, -1))[..., 0]
    rgb = bajar(cri0 * a0[..., None]) / np.maximum(al, 1e-3)[..., None]
    rgb = np.clip(rgb, 0, 1)
    rgb = nitidez(rgb, float(os.environ.get("NIT", "0.7")))     # los cantos de las placas se ablandan al bajar
    patas = {}
    for k, pts in PATAS.items():
        m = poligono(cri0.shape[:2], pts) & a0
        patas[k] = a_pantalla(bajar(np.repeat(m[..., None].astype(float), 3, -1))[..., 0] > 0.5, CX, CY)
    rgb = a_pantalla(rgb, CX, CY)
    alfa = a_pantalla(al, CX, CY) > 0.5
    a_p = np.zeros((H, W), bool)
    for m in patas.values(): a_p |= m
    a_p &= alfa
    a_c = alfa & ~a_p                         # cuerpo (plano B)
    union = dilatar(a_p, ANCLA) & a_c         # franja del hombro que se llevan los sprites
    a_ps = a_p | union
    # la roca de adelante tapa a la criatura y a sus patas (a píxel); fuera los pedacitos sueltos
    a_c = sin_sueltos(a_c & ~roca)
    a_ps = sin_sueltos(a_ps & ~roca)

    # ---- paletas
    P0, P3 = conv.paletas_conjuntas([(cav, None)], n=2, k=15, comun=4)
    # negro, la rampa de grises fríos de la obsidiana (sus placas) y la del magma y el ámbar
    fijos = [(0, 0, 0), (0.12, 0.12, 0.14), (0.26, 0.26, 0.3), (0.42, 0.43, 0.48), (0.62, 0.63, 0.68),
             (1.0, 0.86, 0.43), (1.0, 0.57, 0.0), (0.86, 0.29, 0.0), (0.5, 0.12, 0.0)]
    PJ = conv.paleta(rgb[a_c | a_ps], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos], seed=4)
    pals = [P0, PJ, np.zeros((15, 3)), P3]

    # ---- plano B: la criatura, prioridad alta
    i_b, _ = R.convertir(rgb, [PJ], 999, alfa=a_c, base=0.03)
    i_b = np.where(a_c & (i_b > 0), i_b + 16, 0).astype(np.uint8)
    # ---- plano A: la caverna, prioridad baja; los tiles tapados enteros por la criatura se quedan vacíos
    i_a, _ = R.convertir(cav, [P0, P3], 999, base=float(os.environ.get("TRAMA_A", "0.0")))
    i_a = np.where(i_a >= 16, i_a + 32, i_a).astype(np.uint8)
    lleno = (i_b % 16 != 0).reshape(H // 8, 8, W // 8, 8).all((1, 3))
    i_a[np.kron(lleno, np.ones((8, 8), bool))] = 0
    i_a, n_a = conv.reducir(i_a, pals, PRES_A)
    i_b, n_b = conv.reducir(i_b, pals, PRES_B)
    # ---- sprites de las patas: contorno oscuro solo hacia afuera
    pz = rgb.copy()
    anillo = R.anillo(a_ps) & ~a_c & ~roca
    pz[anillo] = 0
    i_p, _ = R.convertir(pz, [PJ], 999, alfa=a_ps | anillo, base=0.03)
    i_p = np.where((a_ps | anillo) & (i_p > 0), i_p + 16, 0).astype(np.uint8)
    i_p, n_p = conv.reducir(i_p, pals, PRES_P)

    def componer(ip, dx=0, dy=0):
        s = conv.a_rgb(i_a, pals)
        s = np.where((i_b % 16 != 0)[..., None], conv.a_rgb(i_b, pals), s)
        ip = np.roll(np.roll(ip, dy, 0), dx, 1)
        return np.where((ip % 16 != 0)[..., None], conv.a_rgb(ip, pals), s)
    scr = componer(i_p)

    # ---- SERA en el escalón bajo de la izquierda, apuntando arriba a la cabeza
    spr = sera3d.dibujar(sera.apunta(ent("APUNTA", "135"))(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    hs, ws = msk.shape
    x0, y0 = ent("SERA_X", "16"), SUELO_SERA - hs + 2
    sub = scr[y0:y0 + hs, x0:x0 + ws]
    scr[y0:y0 + hs, x0:x0 + ws] = np.where(msk[:hs, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)

    # ---- cuentas: tiles (comparten la VRAM) y sprites por línea
    bloques = {(y // 32, x // 32) for y, x in zip(*np.nonzero(i_p))}
    linea = np.zeros(H, int)
    for by, bx in bloques: linea[by * 32:by * 32 + 32] += 1
    linea[y0:y0 + hs] += 2 * ((ws + 31) // 32)
    print(f"tiles: plano A (caverna) {n_a} plano B (criatura) {n_b} patas {n_p} SERA 72 = {n_a + n_b + n_p + 72} de 1147")
    print(f"sprites: patas {len(bloques)} (32x32), máx por línea con SERA {linea.max()}")
    print(f"ancla: {int(union.sum())} píxeles del cuerpo dentro de los sprites de las patas")
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(conv.ajustar(scr[16:176, 60:300]))).resize((240 * 4, 160 * 4), Image.NEAREST).save(
        out.replace(".png", "_detalle.png"))
    # capas por separado (para que Edwin vea qué va en cada plano)
    capa_a = conv.a_rgb(i_a, pals)
    capa_b = np.where((i_b % 16 != 0)[..., None], conv.a_rgb(i_b, pals), np.array([0.2, 0.0, 0.25]))
    capa_p = np.where((i_p % 16 != 0)[..., None], conv.a_rgb(i_p, pals), np.array([0.2, 0.0, 0.25]))
    tri = np.concatenate([capa_a, np.full((H, 4, 3), 1.0), capa_b, np.full((H, 4, 3), 1.0), capa_p], 1)
    Image.fromarray(conv.png(conv.ajustar(tri))).resize((tri.shape[1] * 2, H * 2), Image.NEAREST).save(
        out.replace(".png", "_planos.png"))
    # armado: patas movidas 2 px en cada dirección sobre el cuerpo, para ver que no se abre ningún hueco
    hojas = [conv.png(conv.ajustar(componer(i_p, dx, dy)))[20:150, 60:210]
             for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (2, 2))]
    hoja = np.concatenate([np.concatenate(hojas[:3], 1), np.concatenate(hojas[3:], 1)], 0)
    Image.fromarray(hoja).resize((hoja.shape[1] * 3, hoja.shape[0] * 3), Image.NEAREST).save(out.replace(".png", "_armado.png"))


if __name__ == "__main__":
    main()
