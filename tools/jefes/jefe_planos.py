#!/usr/bin/env python3
"""Jefes con el arte de Edwin (17 dic): su fondo en el plano A y su jefe en el plano B.

Primero la Matriarca Basalto (caverna y criatura); después el androide del centro comercial (atrio y androide).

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
Uso: python3 tools/jefes/jefe_planos.py NOMBRE FONDO.png JEFE.png SALIDA.png   (NOMBRE: matriarca o centro)
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
from estrella2_fija import conv, sera, sera3d, nitidez, W, H
import realista_fija as R

ent = lambda k, v: int(os.environ.get(k, v))
ANCLA = 4
# Por jefe: escala y esquina del recorte del jefe, presupuestos de tiles, partes que se mueven (sprites, en
# coordenadas de la imagen de Edwin), roca de adelante que tapa al jefe (en la pantalla), piso de SERA y recortes.
JEFES = {
    "matriarca": dict(
        esc=0.235, cx=66, cy=0, pres_a=650, pres_b=400, pres_p=110, sera_x=16, suelo=152, apunta=135,
        grises=[(0.12, 0.12, 0.14), (0.26, 0.26, 0.3), (0.42, 0.43, 0.48), (0.62, 0.63, 0.68)],
        acentos=[(1.0, 0.86, 0.43), (1.0, 0.57, 0.0), (0.86, 0.29, 0.0), (0.5, 0.12, 0.0)],
        sprites={   # la pata de garfios a la izquierda de la cabeza y la pata raptora de adelante
            "garfios_izq": [(222, 215), (345, 215), (398, 235), (395, 262), (362, 275), (330, 300), (285, 360), (262, 500), (222, 500)],
            "raptora": [(560, 405), (640, 395), (676, 400), (674, 442), (640, 482), (590, 522), (540, 557), (470, 577),
                        (416, 584), (412, 560), (470, 535), (520, 503), (545, 470), (552, 430)]},
        roca=[   # cornisas escalonadas y piso de su caverna
            [(0, 104), (72, 104), (75, 114), (62, 133), (70, 150), (104, 151), (113, 171), (84, 179), (84, 224), (0, 224)],
            [(320, 85), (252, 87), (249, 100), (262, 122), (268, 140), (216, 145), (211, 162), (236, 180), (240, 224), (320, 224)],
            [(80, 177), (120, 173), (160, 171), (205, 172), (243, 177), (250, 224), (80, 224)]],
        detalle=(16, 176, 60, 300), armado=(20, 150, 60, 210)),
    "centro": dict(
        esc=0.25, cx=112, cy=18, pres_a=630, pres_b=330, pres_p=113, filtro="box", red_a="rgb", motas_a=1,
        un_cuerpo=True, motas=int(os.environ.get("MOTAS", 1)), sera_x=22, suelo=212, apunta=135,
        pal_a=["111 221 222 332 333 432 443 444 543 554 555 654 665 666 321",      # concreto beige y gris tibio, óxido
               "000 111 112 222 223 233 333 334 344 444 455 555 566 666 777"],     # pizarra, vidrio y cielo gris azul
        grises=[(0.14, 0.14, 0.15), (0.3, 0.3, 0.32), (0.5, 0.5, 0.52), (0.72, 0.71, 0.7), (0.9, 0.89, 0.86)],
        acentos=[(1.0, 0.14, 0.1), (0.55, 0.3, 0.18), (0.6, 0.85, 1.0)],
        sprites={   # los dos antebrazos con sus manos: se mueven desde el codo
            "brazo_izq": [(565, 395), (585, 428), (545, 440), (500, 480), (470, 515), (470, 655), (338, 655), (338, 560),
                          (380, 520), (410, 470), (450, 430), (510, 395)],
            "brazo_der": [(960, 272), (1010, 258), (1062, 300), (1078, 350), (1062, 420), (1092, 470), (1090, 655),
                          (922, 655), (922, 520), (958, 450), (955, 380), (945, 320)]},
        roca=[],
        detalle=(8, 168, 96, 336), armado=(10, 210, 100, 320)),
    "leviatan": dict(
        esc=0.235, cx=58, cy=12, pres_a=560, pres_b=430, pres_p=120, filtro="box", red_a="rgb", motas_a=1, solo_fondo=True, desat=0.25, motas_b=1,
        un_cuerpo=True, motas=1, sera_x=10, suelo=200, apunta=135,
        pal_a=["000 111 221 222 332 333 443 444 554 555 665 666 776 777 112",      # cielo, humo y concreto tibio, óxido
               "000 111 112 222 223 333 334 444 555 666 777 332 520 730 752"],     # asfalto, acero y el fuego
        grises=[(0.14, 0.14, 0.14), (0.34, 0.34, 0.34), (0.58, 0.58, 0.57), (0.82, 0.82, 0.8)],
        acentos=[(1.0, 0.3, 0.1), (0.62, 0.1, 0.05), (0.95, 0.72, 0.2), (1.0, 0.92, 0.55), (0.3, 0.34, 0.18),
                 (0.45, 0.48, 0.28)],     # brasas, faros, la excavadora amarilla y el blindaje verde oliva
        sprites={   # el brazo de excavadora desde el codo
            "brazo_excavadora": [(455, 468), (472, 520), (472, 600), (400, 645), (330, 700), (255, 748), (165, 748),
                                 (85, 722), (30, 680), (30, 575), (90, 518), (150, 480), (260, 466)],
            },
        fuera=[[(480, 0), (1000, 0), (1000, 40), (850, 62), (830, 58), (790, 62), (760, 70), (700, 40), (600, 45),
                (560, 70), (480, 70)]],
        roca=[],
        detalle=(30, 150, 100, 260), armado=(100, 200, 50, 200)),
    "silo": dict(   # jefe sacado de su composición con tools/jefes/silo_aislar.py; misma escala y lugar que el fondo
        alinear=True, marco=(110, 110, 1130, 824), esc=0, cx=0, cy=0, pres_a=540, pres_b=240, pres_p=290, filtro="box", red_a="rgb", motas_a=1, solo_fondo=True,
        desat=0.15, motas_b=1, un_cuerpo=True, motas=1, sera_x=78, suelo=178, apunta=135,
        pal_a=["000 111 221 222 321 332 333 432 443 444 543 554 555 665 666",      # concreto, óxido y baranda
               "000 111 112 222 223 233 333 334 344 445 555 556 666 677 777"],     # cielo de tormenta, agua y cascadas
        grises=[(0.12, 0.12, 0.12), (0.3, 0.3, 0.3), (0.52, 0.52, 0.52), (0.72, 0.72, 0.72), (0.9, 0.9, 0.88)],
        acentos=[(1.0, 0.15, 0.1), (0.6, 0.05, 0.05), (1.0, 0.62, 0.2), (0.3, 0.33, 0.2), (0.46, 0.48, 0.3),
                 (0.52, 0.32, 0.18)],    # ojos y núcleo rojos, llama, blindaje verde oliva y óxido
        sprites={   # cada cuello con su cabeza, desde el hombro
            "cuello_izq_arriba": [(190, 160), (400, 160), (410, 240), (440, 285), (468, 330), (492, 368), (478, 400),
                                  (452, 395), (430, 360), (400, 330), (330, 362), (245, 358), (195, 300)],
            "cuello_izq_abajo": [(195, 415), (340, 415), (400, 440), (450, 415), (486, 398), (500, 420), (498, 450),
                                 (470, 470), (430, 490), (350, 505), (320, 580), (200, 580)],
            "cuello_der": [(845, 215), (1055, 215), (1060, 430), (960, 430), (900, 400), (860, 420), (830, 455),
                           (800, 460), (792, 420), (815, 395), (845, 360), (850, 300)]},
        disparos={   # misiles, láser y orbes: sprites sueltos, sin ancla
            "misiles": [(125, 205), (245, 205), (245, 420), (125, 420)],
            "laser": [(165, 505), (250, 505), (250, 570), (165, 570)],
            "orbes": [(960, 370), (1110, 370), (1110, 510), (960, 510)]},
        fuera=[[(1000, 270), (1070, 270), (1070, 310), (1000, 310)], [(1000, 360), (1035, 360), (1035, 385), (1000, 385)]],
        roca=[], detalle=(40, 170, 40, 300), armado=(40, 170, 40, 300)),
}
J = None



def reducir_hasta(idx, pals, meta):
    """conv.reducir devuelve más tiles que el presupuesto cuando hay huecos (cada borde de recorte queda distinto).
    Se baja el presupuesto interno hasta que la cuenta real quepa en la meta."""
    pres = meta
    while True:
        r, n = conv.reducir(idx, pals, pres)
        if n <= meta or pres <= 8: return r, n
        pres = max(8, pres - max(1, (n - meta) // 2))

def dilatar(m, r):
    g = m.copy()
    for _ in range(r):
        p = np.pad(g, 1)
        g = g | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return g


def erosionar(m, r):
    return ~dilatar(~m, r)


def sin_motas(idx, veces=1):
    """Píxel de un color que no tiene ningún vecino (8) de su mismo color -> el color más común de sus vecinos.
    Los huecos (0) no se tocan ni se usan: el contorno queda limpio y los dedos no se llenan de puntitos."""
    idx = idx.copy()
    h, w = idx.shape
    for _ in range(veces):
        pad = np.pad(idx, 1)
        vec = np.stack([pad[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                        if dy or dx], 0)
        solo = (idx != 0) & ~(vec == idx[None]).any(0)
        for y, x in zip(*np.nonzero(solo)):
            v = vec[:, y, x]; v = v[v != 0]
            if len(v): idx[y, x] = np.bincount(v).argmax()
    return idx


def componentes(m):
    """Listas de píxeles (y, x) de cada pieza conectada (8 vecinos)."""
    visto = np.zeros_like(m)
    h, w = m.shape
    out = []
    for y0, x0 in zip(*np.nonzero(m)):
        if visto[y0, x0]: continue
        pila, comp = [(y0, x0)], []
        visto[y0, x0] = True
        while pila:
            y, x = pila.pop(); comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v, u = y + dy, x + dx
                    if 0 <= v < h and 0 <= u < w and m[v, u] and not visto[v, u]:
                        visto[v, u] = True; pila.append((v, u))
        out.append(comp)
    return out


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
    global J
    J = JEFES[sys.argv[1]]
    f_cav, f_cri, out = sys.argv[2], sys.argv[3], sys.argv[4]
    PRES_A, PRES_B, PRES_P = ent("PRES_A", J["pres_a"]), ent("PRES_B", J["pres_b"]), ent("PRES_P", J["pres_p"])
    ESC = float(os.environ.get("ESC", J["esc"]))
    CX, CY = ent("CX", J["cx"]), ent("CY", J["cy"])
    # ---- caverna (plano A): su pixel art bajado a 320x224 por promedio (la trama de su dibujo queda como tono)
    filtro = {"box": Image.BOX, "near": Image.NEAREST, "lanczos": Image.LANCZOS}[os.environ.get("FILTRO", J.get("filtro", "near"))]
    marco = J.get("marco")      # recorte de las dos imágenes de Edwin (acerca la cámara al jefe)
    im_cav = Image.open(f_cav).convert("RGB")
    if marco: im_cav = im_cav.crop(marco)
    cav = np.asarray(im_cav.resize((W, H), filtro)).astype(float) / 255
    cav = np.clip((cav - 0.01) * 1.08, 0, 1)
    desat = float(os.environ.get("DESAT", J.get("desat", 0)))
    if desat:       # grises tibios que en la Genesis se van a rosado: se les quita algo de color
        gris = cav.mean(-1, keepdims=True)
        cav = gris + (cav - gris) * (1 - desat)
    suave = float(os.environ.get("SUAVE", J.get("suave", 0)))
    if suave:       # un fondo muy cargado de detalle se suaviza un poco: menos motas y los tiles se juntan mejor
        cav = np.stack([R.desenfocar(cav[..., k], suave) for k in range(3)], -1) * 0.6 + cav * 0.4
    roca = np.zeros((H, W), bool)
    for p in J["roca"]: roca |= poligono((H, W), p)

    # ---- criatura (plano B): silueta sobre el negro, recortada y escalada
    im_cri = Image.open(f_cri).convert("RGB")
    if marco: im_cri = im_cri.crop(marco)
    cri0 = np.asarray(im_cri).astype(float) / 255
    a0 = cri0.max(-1) > 0.045
    mv = (lambda pts: [(x - marco[0], y - marco[1]) for x, y in pts]) if marco else (lambda pts: pts)
    for pts in J.get("fuera", []): a0 &= ~poligono(a0.shape, mv(pts))   # humo o chispas del dibujo que no son del jefe
    a0 = erosionar(dilatar(a0, 2), 2)               # cierra huecos chicos del contorno
    ys, xs = np.nonzero(a0)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    if J.get("alinear"):     # el jefe sale de la composición: misma escala y lugar que el fondo
        ESC = W / cri0.shape[1]
        CX, CY = int(round(bx0 * ESC)), int(round(by0 * H / cri0.shape[0]))
    w, h = int(round((bx1 - bx0) * ESC)), int(round((by1 - by0) * ESC))

    def bajar(img):
        im = Image.fromarray((np.clip(img[by0:by1, bx0:bx1], 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.resize((w, h), Image.BOX)).astype(float) / 255
    al = bajar(np.repeat(a0[..., None].astype(float), 3, -1))[..., 0]
    rgb = bajar(cri0 * a0[..., None]) / np.maximum(al, 1e-3)[..., None]
    rgb = np.clip(rgb, 0, 1)
    rgb = nitidez(rgb, float(os.environ.get("NIT", "0.7")))     # los cantos de las placas se ablandan al bajar
    patas = {}
    for k, pts in J["sprites"].items():
        m = poligono(cri0.shape[:2], mv(pts)) & a0
        patas[k] = a_pantalla(bajar(np.repeat(m[..., None].astype(float), 3, -1))[..., 0] > 0.5, CX, CY)
    rgb = a_pantalla(rgb, CX, CY)
    alfa = a_pantalla(al, CX, CY) > 0.5
    a_p = np.zeros((H, W), bool)
    for m in patas.values(): a_p |= m
    a_p &= alfa
    a_d = np.zeros((H, W), bool)              # disparos: sprites sueltos (misiles, láser, orbes), sin ancla
    for pts in J.get("disparos", {}).values():
        m = poligono(cri0.shape[:2], mv(pts)) & a0
        a_d |= a_pantalla(bajar(np.repeat(m[..., None].astype(float), 3, -1))[..., 0] > 0.5, CX, CY)
    a_d &= alfa & ~a_p
    a_c = alfa & ~a_p & ~a_d                  # cuerpo (plano B)
    union = dilatar(a_p, ANCLA) & a_c         # franja del hombro que se llevan los sprites
    a_ps = a_p | union
    # la roca de adelante tapa a la criatura y a sus patas (a píxel); fuera los pedacitos sueltos
    a_c = sin_sueltos(a_c & ~roca)
    a_ps = sin_sueltos(a_ps & ~roca)
    if J.get("un_cuerpo"):   # el plano B queda en una sola pieza: lo que cuelga de un brazo se va con su sprite
        for comp in sorted(componentes(a_c), key=len)[:-1]:
            pieza = np.zeros_like(a_c)
            pieza[tuple(np.array(comp).T)] = True
            if (dilatar(pieza, 1) & a_ps).any(): a_ps |= pieza
            a_c &= ~pieza
        # y cada brazo es una sola pieza: lo suelto que toca el cuerpo pasa al plano B, lo demás se quita
        for m in patas.values():
            mb = a_ps & dilatar(m, ANCLA + 1)
            for comp in sorted(componentes(mb), key=len)[:-1]:
                pieza = np.zeros_like(a_c)
                pieza[tuple(np.array(comp).T)] = True
                if (dilatar(pieza, 1) & a_c).any(): a_c |= pieza
                a_ps &= ~pieza

    if a_d.any(): a_ps |= sin_sueltos(a_d, 8)

    # ---- paletas
    P0, P3 = conv.paletas_conjuntas([(cav, None)], n=2, k=15, comun=ent("COMUN", J.get("comun", 4)),
                                    croma=bool(ent("CROMA", J.get("croma", 0))),
                                    rampa=ent("RAMPA", J.get("rampa", 0)))
    # negro, la rampa de grises fríos de la obsidiana (sus placas) y la del magma y el ámbar
    fijos = [(0, 0, 0)] + J["grises"] + J["acentos"]
    PJ = conv.paleta(rgb[a_c | a_ps], 15, fijos=[conv.ajustar(np.array(c)) for c in fijos], seed=4)
    if J.get("pal_a") and not os.environ.get("SIN_PAL_A"):   # paletas del fondo dadas a mano (rampas del dibujo, sin grises teñidos que se van a rosado)
        filas = [os.environ.get("PAL_A0", J["pal_a"][0]), os.environ.get("PAL_A1", J["pal_a"][1])]
        P0, P3 = [np.array([[int(d) / 7 for d in t] for t in fila.split()]) for fila in filas]
        P0, P3 = conv.ajustar(P0), conv.ajustar(P3)
    pals = [P0, PJ, np.zeros((15, 3)), P3]
    if os.environ.get("DEPURA"):
        for nom, P in (("P0", P0), ("P3", P3)): print(nom, " ".join("%d%d%d" % tuple(np.round(c * 7).astype(int)) for c in P))

    # ---- plano B: la criatura, prioridad alta
    i_b, _ = R.convertir(rgb, [PJ], 999, alfa=a_c, base=0.03)
    i_b = np.where(a_c & (i_b > 0), i_b + 16, 0).astype(np.uint8)
    if ent("MOTAS_B", J.get("motas_b", 0)): i_b = sin_motas(i_b, ent("MOTAS_B", J.get("motas_b", 0)))
    # ---- plano A: la caverna, prioridad baja; los tiles tapados enteros por la criatura se quedan vacíos
    i_a, _ = R.convertir(cav, [P0, P3], 999, base=float(os.environ.get("TRAMA_A", "0.0")))
    i_a = np.where(i_a >= 16, i_a + 32, i_a).astype(np.uint8)
    if ent("MOTAS_A", J.get("motas_a", 0)): i_a = sin_motas(i_a, ent("MOTAS_A", J.get("motas_a", 0)))
    lleno = (i_b % 16 != 0).reshape(H // 8, 8, W // 8, 8).all((1, 3))
    i_a[np.kron(lleno, np.ones((8, 8), bool))] = 0
    if os.environ.get("RED_A", J.get("red_a", "")) == "rgb":    # junta tiles por su imagen y los redibuja: menos escalones
        # pals_a: con "solo_fondo" el fondo no toma la paleta del jefe (los tiles del cielo salían oliva y óxido)
        lejos = np.full((15, 3), 9.0)
        pals_a = [P0, lejos, lejos, P3] if J.get("solo_fondo") else pals
        i_a, n_a = conv.reducir_rgb(i_a, cav, pals_a, PRES_A, quietos=lleno, fuerza=0.0)
    else:
        i_a, n_a = conv.reducir(i_a, pals, PRES_A)
    i_b, n_b = reducir_hasta(i_b, pals, PRES_B)
    if J.get("un_cuerpo"):   # juntar tiles puede dejar un píxel aislado: fuera también
        i_b = np.where(sin_sueltos(i_b % 16 != 0), i_b, 0).astype(np.uint8)
    # ---- sprites de las patas: contorno oscuro solo hacia afuera
    pz = rgb.copy()
    anillo = R.anillo(a_ps) & ~a_c & ~roca
    pz[anillo] = 0
    i_p, _ = R.convertir(pz, [PJ], 999, alfa=a_ps | anillo, base=0.03)
    i_p = np.where((a_ps | anillo) & (i_p > 0), i_p + 16, 0).astype(np.uint8)
    if J.get("motas"): i_p = sin_motas(i_p, J["motas"])
    i_p, n_p = reducir_hasta(i_p, pals, PRES_P)
    if J.get("un_cuerpo"):
        i_p = np.where(sin_sueltos(i_p % 16 != 0), i_p, 0).astype(np.uint8)
        if os.environ.get("DEPURA"): print("piezas sprites", sorted(len(c) for c in componentes(i_p % 16 != 0)))

    if os.environ.get("EXPORTAR"):   # para la ROM (tools/jefes/centro_rom.py): planos, sprites y paletas
        i_af, _ = R.convertir(cav, [P0, P3], 999, base=float(os.environ.get("TRAMA_A", "0.0")))
        i_af = np.where(i_af >= 16, i_af + 32, i_af).astype(np.uint8)
        if ent("MOTAS_A", J.get("motas_a", 0)): i_af = sin_motas(i_af, ent("MOTAS_A", J.get("motas_a", 0)))
        if os.environ.get("RED_A", J.get("red_a", "")) == "rgb":
            lejos = np.full((15, 3), 9.0)
            i_af, n_af = conv.reducir_rgb(i_af, cav, [P0, lejos, lejos, P3] if J.get("solo_fondo") else pals,
                                          ent("PRES_AF", 860), fuerza=0.0)
        else:
            i_af, n_af = conv.reducir(i_af, pals, ent("PRES_AF", 860))
        np.savez(os.environ["EXPORTAR"], i_a=i_a, i_af=i_af, i_b=i_b, i_p=i_p, p0=P0, pj=PJ, p3=P3)
        print(f"exportado: plano A con el jefe {n_a}, sin el jefe {n_af}, plano B {n_b}, brazos {n_p}")

    def componer(ip, dx=0, dy=0):
        s = conv.a_rgb(i_a, pals)
        s = np.where((i_b % 16 != 0)[..., None], conv.a_rgb(i_b, pals), s)
        ip = np.roll(np.roll(ip, dy, 0), dx, 1)
        return np.where((ip % 16 != 0)[..., None], conv.a_rgb(ip, pals), s)
    scr = componer(i_p)

    # ---- SERA en el escalón bajo de la izquierda, apuntando arriba a la cabeza
    spr = sera3d.dibujar(sera.apunta(ent("APUNTA", J["apunta"]))(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    hs, ws = msk.shape
    x0, y0 = ent("SERA_X", J["sera_x"]), J["suelo"] - hs + 2
    sub = scr[y0:y0 + hs, x0:x0 + ws]
    scr[y0:y0 + hs, x0:x0 + ws] = np.where(msk[:hs, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)

    # ---- cuentas: tiles (comparten la VRAM) y sprites por línea
    bloques = {(y // 32, x // 32) for y, x in zip(*np.nonzero(i_p))}
    linea = np.zeros(H, int)
    for by, bx in bloques: linea[by * 32:by * 32 + 32] += 1
    linea[y0:y0 + hs] += 2 * ((ws + 31) // 32)
    pix = np.zeros(H, int)    # píxeles de sprite por línea (la Genesis dibuja hasta 320 en modo de 40 columnas)
    for by, bx in bloques:
        cols = np.nonzero((i_p[by * 32:by * 32 + 32, bx * 32:bx * 32 + 32] % 16 != 0).any(0))[0]
        pix[by * 32:by * 32 + 32] += ((cols.max() - cols.min()) // 8 + 1) * 8
    pix[y0:y0 + hs] += ws
    print(f"tiles: plano A (caverna) {n_a} plano B (criatura) {n_b} patas {n_p} SERA 72 = {n_a + n_b + n_p + 72} de 1147")
    print(f"sprites: patas {len(bloques)} (32x32), máx por línea con SERA {linea.max()}, píxeles por línea {pix.max()} de 320")
    print(f"ancla: {int(union.sum())} píxeles del cuerpo dentro de los sprites de las patas")
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    d0, d1, d2, d3 = J["detalle"]
    Image.fromarray(conv.png(conv.ajustar(scr[d0:d1, d2:d3]))).resize(((d3 - d2) * 4, (d1 - d0) * 4), Image.NEAREST).save(
        out.replace(".png", "_detalle.png"))
    # capas por separado (para que Edwin vea qué va en cada plano)
    capa_a = conv.a_rgb(i_a, pals)
    capa_b = np.where((i_b % 16 != 0)[..., None], conv.a_rgb(i_b, pals), np.array([0.2, 0.0, 0.25]))
    capa_p = np.where((i_p % 16 != 0)[..., None], conv.a_rgb(i_p, pals), np.array([0.2, 0.0, 0.25]))
    tri = np.concatenate([capa_a, np.full((H, 4, 3), 1.0), capa_b, np.full((H, 4, 3), 1.0), capa_p], 1)
    Image.fromarray(conv.png(conv.ajustar(tri))).resize((tri.shape[1] * 2, H * 2), Image.NEAREST).save(
        out.replace(".png", "_planos.png"))
    # armado: patas movidas 2 px en cada dirección sobre el cuerpo, para ver que no se abre ningún hueco
    a0_, a1_, a2_, a3_ = J["armado"]
    hojas = [conv.png(conv.ajustar(componer(i_p, dx, dy)))[a0_:a1_, a2_:a3_]
             for dx, dy in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2), (2, 2))]
    hoja = np.concatenate([np.concatenate(hojas[:3], 1), np.concatenate(hojas[3:], 1)], 0)
    Image.fromarray(hoja).resize((hoja.shape[1] * 3, hoja.shape[0] * 3), Image.NEAREST).save(out.replace(".png", "_armado.png"))


if __name__ == "__main__":
    main()
