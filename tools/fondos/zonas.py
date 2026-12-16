"""Los fondos de ejemplo de las 9 zonas de SERA - Manikin [propuesta]. Todo dibujado por código, arte propio.

Cada función devuelve un dict con:
  pal_b, b      paleta y plano B (512x256, índices 1..15: el plano B es opaco)
  bandas        [(fila0, fila1, factor, deriva)]: franjas del plano B (filas del plano). En cada línea el
                desplazamiento es  -(cámara_x * factor + cuadro * deriva)  -> capas de paralaje
  pal_a, a      paleta y plano A (512x224, índice 0 = transparente): un trozo del primer plano de la zona
  anims         tiles animados [{plano, frames:[img], pos:[(x,y)], cada}] (la consola copia el cuadro nuevo a los
                mismos tiles de la VRAM)
  ciclos        cambios de colores [{plano, idx:[...], pasos:[[colores]], cada}]
  ondas         [{plano: 'A'|'B'|'AB', y0, y1, amp, largo, vel}]: ondulación por línea (calor, agua)
  agua          {'y': línea de pantalla, 'f': (r,g,b), 'suma': (r,g,b)} -> debajo se cambian las paletas
  relampago     {'cada', 'dur'}: destello de la paleta del plano B
"""
import random
import numpy as np
from genesis import g
from dibujo import Capa, sobre, degradado, tramar, nube, edificio

W, H = 512, 256
WA, HA = 512, 224


def fuego(w, h, n, c, semilla):
    """n cuadros de llamas (w x h); c = (oscuro, rojo, naranja, amarillo). Fondo 0."""
    rnd = np.random.default_rng(semilla)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    out = []
    for k in range(n):
        alto = np.zeros(w)
        for x in range(w):
            base = 1 - abs(x - w / 2 + 0.5) / (w / 2)
            alto[x] = h * (0.35 + 0.65 * base) * (0.75 + 0.25 * np.sin(k * 1.7 + x * 0.9 + semilla))
        alto += rnd.uniform(-2, 2, w)
        f = np.clip((yy - (h - alto[None, :])) / np.maximum(alto[None, :], 1), 0, 1)
        img = np.zeros((h, w), np.uint8)
        img[f > 0] = c[0]
        img[f > 0.15] = c[1]
        img[f > 0.45] = c[2]
        img[(f > 0.72) & (np.abs(xx - w / 2 + 0.5) < w * 0.3)] = c[3]
        out.append(img)
    return out


def lluvia(n, c, semilla=3):
    """Parche de 16x16 con gotas en diagonal que caen 4 px por cuadro (se repite sin costura)."""
    rnd = random.Random(semilla)
    gotas = [(rnd.randrange(16), rnd.randrange(16)) for _ in range(5)]
    out = []
    for k in range(n):
        img = np.zeros((16, 16), np.uint8)
        for gx, gy in gotas:
            for s in range(4):
                y = (gy + k * 4 + s) % 16
                x = (gx - (k * 4 + s) // 4) % 16
                img[y, x] = c
        out.append(img)
    return out


def poner_anim(plano, anim):
    for (x, y) in anim["pos"]:
        f = anim["frames"][0]
        h, w = f.shape
        zona = plano[y:y + h, x:x + w]
        m = f != 0
        zona[m] = f[m]


def cielo_estrellas(b, y1, c, rnd, n=60):
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(y1)
        b[y, x] = c


# ---------------------------------------------------------------------------------------------------------------
def centro_comercial():
    """Atrio del centro comercial de noche: tragaluz con el cielo de la invasión, dos pisos de tiendas al fondo."""
    rnd = random.Random(1)
    pal_b = [g(0, 0, 0), g(0, 0, 1), g(1, 0, 2), g(2, 1, 3), g(4, 2, 3), g(1, 1, 2), g(2, 2, 3), g(3, 3, 4),
             g(5, 5, 5), g(6, 5, 3), g(7, 6, 4), g(0, 4, 4), g(1, 6, 6), g(6, 1, 4), g(3, 1, 1), g(7, 7, 6)]
    b = np.zeros((H, W), np.uint8)
    b[:] = degradado(H, W, 0, 56, [1, 2, 3, 4])
    cielo_estrellas(b, 24, 15, rnd, 30)
    nubes = Capa(W, H)
    for i in range(6):
        nube(nubes, rnd, i * 88 + rnd.randint(0, 30), rnd.randint(34, 46), rnd.randint(40, 70), 12, 4, 3, 2)
    sobre(b[:56], nubes.plegar()[:56])
    # naves de la horda cruzando el cielo (puntos con estela)
    for i in range(5):
        x, y = rnd.randrange(W), rnd.randint(8, 26)
        b[y, x:x + 3] = 12; b[y, x + 3:x + 8] = 11
    # viga del tragaluz
    b[56:64] = 6; b[56] = 8; b[63] = 5
    for x in range(0, W, 32): b[56:64, x:x + 2] = 7
    # piso alto: fachadas de tiendas (franja 64..127)
    alto = Capa(W, H)
    alto.rect(0, 64, W, 127, 5)
    for i, x in enumerate(range(0, W, 64)):
        alto.rect(x + 4, 76, x + 59, 115, 1 if i % 3 else 2)           # vitrina oscura
        alto.rect(x + 4, 68, x + 59, 73, 6)                            # letrero apagado
        alto.rect(x + 8 + (i * 7) % 20, 69, x + 30 + (i * 7) % 20, 72, 13 if i % 2 else 12)   # letrero de neón
        for k in range(x + 8, x + 56, 8): alto.rect(k, 78, k + 1, 113, 6)                    # persiana
        alto.rect(x, 64, x + 3, 127, 7)                                # columna
    alto.rect(0, 116, W, 119, 8); alto.rect(0, 120, W, 127, 6)         # baranda y losa
    for x in range(0, W, 8): alto.rect(x, 108, x, 115, 7)
    sobre(b, alto.plegar())
    # piso bajo (128..223): más cerca, tiendas más grandes, escalera eléctrica detenida
    bajo = Capa(W, H)
    bajo.rect(0, 128, W, H, 6)
    for i, x in enumerate(range(0, W, 128)):
        bajo.rect(x + 8, 150, x + 112, 223, 1)
        bajo.rect(x + 8, 136, x + 112, 145, 7)
        bajo.rect(x + 16, 138, x + 64, 143, 9 if i % 2 else 10)
        for k in range(x + 12, x + 110, 16): bajo.rect(k, 152, k + 1, 223, 5)
        bajo.rect(x, 128, x + 5, H, 7)
    bajo.poly([(300, 223), (380, 150), (396, 150), (316, 223)], 8)       # escalera
    bajo.linea([(300, 221), (380, 148)], 15)
    sobre(b, bajo.plegar())
    b[224:] = b[192:224]
    # pantalla de publicidad con estática (tiles animados) en el piso alto
    ruido = np.random.default_rng(5)
    pantalla = []
    for k in range(4):
        f = ruido.choice([5, 6, 7, 15, 12], size=(24, 32), p=[.3, .25, .2, .1, .15]).astype(np.uint8)
        f[0, :] = f[-1, :] = 8; f[:, 0] = f[:, -1] = 8
        pantalla.append(f)
    anims = [{"plano": "B", "frames": pantalla, "pos": [(128 + 16, 80), (384 + 16, 80)], "cada": 4}]
    bandas = [(0, 24, 0.0625, 0.0), (24, 56, 0.125, 0.15), (56, 128, 0.375, 0.0), (128, 256, 0.5, 0.0)]
    ciclos = [{"plano": "B", "idx": [13], "pasos": [[g(6, 1, 4)], [g(6, 1, 4)], [g(2, 0, 1)], [g(6, 1, 4)],
                                                     [g(2, 0, 1)], [g(6, 1, 4)], [g(6, 1, 4)], [g(6, 1, 4)]], "cada": 6}]
    a, pal_a = primer_plano_tienda()
    return dict(nombre="Centro comercial", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=anims,
                ciclos=ciclos, ondas=[], agua=None, relampago=None)


def primer_plano_tienda():
    """Primer plano de ejemplo: piso de baldosas, columnas y la vitrina rota de una tienda."""
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 1, 2), g(2, 2, 3), g(3, 3, 4), g(5, 5, 6), g(6, 6, 6), g(7, 7, 7),
             g(4, 3, 2), g(6, 5, 3), g(0, 3, 4), g(1, 6, 7), g(6, 6, 3), g(2, 1, 1), g(5, 2, 2), g(3, 5, 6)]
    a = np.zeros((HA, WA), np.uint8)
    a[192:200] = 6; a[192] = 7; a[199] = 4
    for y in range(200, HA, 8):
        for x in range(0, WA, 16):
            a[y:y + 8, x:x + 16] = 3 if ((x // 16 + y // 8) % 2) else 4
            a[y, x:x + 16] = 5
    c = Capa(WA, HA)
    for x in (24, 280):
        c.rect(x, 0, x + 23, 191, 4); c.rect(x + 2, 0, x + 5, 191, 5); c.rect(x + 19, 0, x + 23, 191, 3)
        c.rect(x - 4, 176, x + 27, 191, 3); c.rect(x - 4, 176, x + 27, 177, 5)
    c.rect(96, 120, 248, 191, 2); c.rect(96, 120, 248, 123, 9); c.rect(100, 188, 244, 191, 8)    # mostrador
    c.linea([(120, 150), (160, 140), (200, 162)], 15)                                      # vidrio roto
    c.poly([(130, 191), (150, 176), (168, 191)], 15)
    c.rect(330, 150, 345, 191, 13); c.rect(352, 166, 380, 191, 14)                         # cajas
    sobre(a, c.plegar())
    return a, pal_a


# ---------------------------------------------------------------------------------------------------------------
def ciudad_destruida():
    """La ciudad de noche: naves de la horda, tres capas de nubes y humo, edificios en llamas."""
    rnd = random.Random(2)
    pal_b = [g(0, 0, 0), g(0, 0, 1), g(1, 0, 1), g(2, 0, 1), g(3, 1, 1), g(5, 2, 1), g(1, 1, 1), g(2, 1, 1),
             g(3, 2, 2), g(4, 3, 2), g(7, 3, 0), g(7, 6, 1), g(6, 1, 0), g(0, 5, 3), g(5, 4, 3), g(7, 7, 5)]
    b = degradado(H, W, 0, 112, [1, 2, 3, 4, 5])
    b[112:] = 5
    cielo_estrellas(b, 30, 15, rnd, 40)
    for i in range(7):                                    # naves de la horda (bajan en fila)
        x, y = 40 + i * 70 + rnd.randint(0, 20), 10 + (i % 3) * 6
        b[y:y + 2, x:x + 6] = 13; b[y + 2, x + 1:x + 5] = 15; b[y - 1, x + 2:x + 4] = 13
    for fila0, alto_n, cl, cm, cs, n in ((32, 10, 8, 7, 6, 5), (56, 12, 9, 8, 7, 6), (80, 12, 8, 7, 6, 7)):
        cap = Capa(W, H)
        for i in range(n):
            nube(cap, rnd, i * (W // n) + rnd.randint(0, 30), fila0 + 12, rnd.randint(40, 80), alto_n, cl, cm, cs)
        sobre(b[fila0:fila0 + 24], cap.plegar()[fila0:fila0 + 24])
    # skyline lejano (104..151)
    lej = Capa(W, H)
    x = 0
    while x < W - 8:
        aw = rnd.choice([24, 32, 40]); top = rnd.randint(108, 132)
        edificio(lej, x, aw, top, 151, 6, 7, (0.25, 9, 11), rnd, roto=rnd.random() < 0.5)
        x += aw + rnd.choice([0, 8])
    sobre(b, lej.plegar())
    b[148:152] = 6
    # ruinas cercanas (152..223)
    cer = Capa(W, H)
    x = 0
    while x < W - 8:
        aw = rnd.choice([48, 56, 64]); top = rnd.randint(158, 184)
        edificio(cer, x, aw, top, 255, 7, 8, (0.2, 10, 12), rnd, roto=True)
        x += aw + 8
    sobre(b, cer.plegar())
    b[216:] = 6; b[216] = 8
    fuegos_b = fuego(16, 24, 4, (4, 12, 10, 11), 2)
    pos_lej = [(x0, 128) for x0 in (40, 168, 296, 424)]
    pos_cer = [(x0, 176) for x0 in (96, 224, 352, 480)]
    anims = [{"plano": "B", "frames": fuegos_b, "pos": pos_lej + pos_cer, "cada": 5}]
    # humo: columnas que salen de los fuegos (la franja 80..103 se mueve con el viento)
    hum = Capa(W, H)
    for i in range(10):
        cx = i * 52 + rnd.randint(0, 20)
        for k in range(5): hum.elipse(cx - 10 + k * 5, 84 + k * 3, cx + 12 + k * 6, 100 + k, 6 if k % 2 else 7)
    sobre(b[80:104], hum.plegar()[80:104])
    b[224:] = b[192:224]
    bandas = [(0, 32, 0.03, -0.25), (32, 56, 0.06, 0.12), (56, 80, 0.1, 0.25), (80, 104, 0.16, 0.6),
              (104, 152, 0.25, 0.0), (152, 256, 0.5, 0.0)]
    # primer plano: calle con escombros, auto quemado y un barril con fuego
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 1, 1), g(2, 2, 2), g(3, 3, 3), g(4, 4, 4), g(2, 1, 1), g(4, 2, 1),
             g(6, 3, 1), g(7, 6, 2), g(5, 5, 4), g(1, 1, 2), g(3, 3, 4), g(6, 1, 0), g(7, 4, 0), g(7, 7, 4)]
    a = np.zeros((HA, WA), np.uint8)
    a[192:] = 3; a[192] = 5; a[193:196] = 4
    for x in range(0, WA, 32): a[205:207, x:x + 16] = 9
    c = Capa(WA, HA)
    c.poly([(60, 192), (80, 168), (150, 166), (176, 180), (182, 192)], 2)                  # auto quemado
    c.rect(90, 172, 140, 180, 11); c.elipse(70, 182, 92, 200, 4); c.elipse(150, 182, 172, 200, 4)
    c.poly([(220, 192), (236, 160), (262, 178), (300, 150), (330, 192)], 4)                # escombros
    c.poly([(236, 192), (250, 176), (276, 186), (290, 172), (312, 192)], 5)
    c.rect(400, 0, 408, 192, 3); c.rect(400, 0, 440, 6, 3); c.rect(432, 6, 440, 12, 10)      # farol
    c.rect(456, 168, 476, 192, 6); c.rect(456, 168, 476, 170, 7)                           # barril
    sobre(a, c.plegar())
    fuego_a = fuego(16, 24, 4, (6, 13, 14, 15), 7)
    anims.append({"plano": "A", "frames": fuego_a, "pos": [(456, 144)], "cada": 4})
    return dict(nombre="Ciudad destruida", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=anims,
                ciclos=[], ondas=[], agua=None, relampago=None)


# ---------------------------------------------------------------------------------------------------------------
def base_militar():
    """Base militar bajo tormenta: nubes bajas, humo de los hangares, lluvia en el primer plano y relámpagos."""
    rnd = random.Random(3)
    pal_b = [g(0, 0, 0), g(0, 0, 1), g(1, 1, 1), g(1, 1, 2), g(2, 2, 2), g(2, 2, 3), g(3, 3, 3), g(1, 1, 1),
             g(2, 2, 1), g(3, 3, 2), g(6, 2, 0), g(7, 5, 1), g(3, 1, 1), g(4, 4, 4), g(0, 0, 0), g(6, 7, 7)]
    b = degradado(H, W, 0, 150, [1, 3, 5])
    b[150:] = 5
    for fila0, n, cl, cm, cs in ((0, 5, 6, 5, 4), (32, 6, 5, 4, 3), (56, 7, 4, 3, 2)):
        cap = Capa(W, H)
        for i in range(n):
            nube(cap, rnd, i * (W // n) + rnd.randint(0, 30), fila0 + 14, rnd.randint(70, 110), 16, cl, cm, cs)
        sobre(b[fila0:fila0 + 32], cap.plegar()[fila0:fila0 + 32])
    hum = Capa(W, H)
    for i in range(8):
        cx = i * 64 + 20
        for k in range(6): hum.elipse(cx + k * 7, 92 - k * 2, cx + 26 + k * 9, 110 - k, 7 if k % 2 else 2)
    sobre(b[88:112], hum.plegar()[88:112])
    lej = Capa(W, H)
    for x in range(0, W, 128):                      # hangares con techo curvo, torre de radar
        lej.elipse(x + 8, 120, x + 104, 184, 8); lej.rect(x + 8, 152, x + 104, 167, 8)
        lej.rect(x + 40, 140, x + 72, 167, 7)
        lej.rect(x + 114, 116, x + 118, 167, 9); lej.poly([(x + 104, 118), (x + 128, 112), (x + 128, 122)], 9)
    lej.rect(0, 160, W, 167, 7)
    sobre(b[112:168], lej.plegar()[112:168])
    cer = Capa(W, H)
    cer.rect(0, 200, W, 255, 7)
    for x in range(0, W, 16): cer.rect(x, 172, x + 1, 200, 9)       # alambrada
    for y in (176, 186, 196): cer.rect(0, y, W, y, 9)
    for x in range(0, W, 256):                                       # helicóptero caído
        cer.poly([(x + 60, 200), (x + 80, 180), (x + 140, 182), (x + 150, 200)], 2)
        cer.linea([(x + 70, 178), (x + 170, 168)], 6, 2)
    sobre(b, cer.plegar())
    b[224:] = b[192:224]
    fb = fuego(16, 24, 4, (12, 10, 11, 15), 4)
    anims = [{"plano": "B", "frames": fb, "pos": [(x + 48, 136) for x in range(0, W, 128)], "cada": 5}]
    bandas = [(0, 32, 0.06, 0.3), (32, 56, 0.1, 0.55), (56, 88, 0.14, 0.8), (88, 112, 0.2, 1.0),
              (112, 168, 0.3, 0.0), (168, 256, 0.6, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 1, 1), g(2, 2, 1), g(3, 3, 2), g(4, 4, 3), g(2, 3, 2), g(3, 4, 2),
             g(1, 2, 1), g(5, 5, 5), g(5, 6, 7), g(3, 4, 5), g(6, 5, 1), g(1, 1, 2), g(4, 1, 1), g(7, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    a[192:] = 3; a[192] = 5; a[193] = 4
    for x in range(0, WA, 64): a[194:196, x + 8:x + 40] = 11          # charcos
    c = Capa(WA, HA)
    for x in range(0, WA, 128):                                       # sacos de arena
        for k in range(4): c.elipse(x + 20 + k * 16, 176, x + 38 + k * 16, 192, 4 if k % 2 else 5)
        for k in range(3): c.elipse(x + 28 + k * 16, 164, x + 46 + k * 16, 180, 5)
    c.rect(300, 120, 316, 192, 2); c.rect(296, 116, 320, 120, 9); c.rect(300, 124, 316, 128, 12)   # poste de luz
    sobre(a, c.plegar())
    gotas = lluvia(4, 10)
    pos = [(x, y) for y in range(0, 176, 16) for x in range(0, WA, 16) if not a[y:y + 16, x:x + 16].any()]
    anims.append({"plano": "A", "frames": gotas, "pos": pos, "cada": 1})
    return dict(nombre="Base militar destruida", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=anims,
                ciclos=[], ondas=[], agua=None, relampago={"cada": 150, "dur": 5})


# ---------------------------------------------------------------------------------------------------------------
def selva():
    """Selva al atardecer: montañas, niebla que se mueve, tres capas de árboles y una cascada."""
    rnd = random.Random(4)
    pal_b = [g(0, 0, 0), g(5, 3, 2), g(6, 4, 2), g(7, 6, 3), g(3, 2, 3), g(2, 2, 3), g(5, 4, 4), g(1, 2, 1),
             g(1, 3, 1), g(2, 4, 2), g(3, 5, 2), g(0, 1, 1), g(3, 6, 6), g(6, 7, 7), g(1, 1, 2), g(7, 7, 5)]
    b = degradado(H, W, 0, 88, [3, 2, 1, 6])
    b[88:] = 6
    cap = Capa(W, H)
    for i in range(5): nube(cap, rnd, i * 102 + 20, 26, rnd.randint(50, 80), 10, 3, 6, 4)
    sobre(b[:48], cap.plegar()[:48])
    mon = Capa(W, H)
    pts = [(0, 100)]
    for x in range(0, W + 1, 32): pts.append((x, rnd.randint(52, 86)))
    pts += [(W, 120), (0, 120)]
    mon.poly(pts, 4)
    pts2 = [(0, 112)] + [(x, rnd.randint(78, 98)) for x in range(0, W + 1, 24)] + [(W, 120), (0, 120)]
    mon.poly(pts2, 5)
    sobre(b[48:120], mon.plegar()[48:120])
    b[96:112] = np.where(b[96:112] == 5, b[96:112], b[96:112])
    niebla = tramar(np.tile(0.5 + 0.4 * np.sin(np.arange(W) / 40.0)[None, :], (16, 1)), 5, 6)
    b[104:120] = niebla
    for fila0, fila1, c0, c1 in ((120, 168, 7, 8), (168, 256, 8, 9)):
        arb = Capa(W, H)
        paso = 24 if fila0 == 120 else 40
        for x in range(0, W, paso):
            r = paso * 0.75
            top = fila0 + rnd.randint(2, 14)
            arb.elipse(x - r, top, x + r, top + r * 1.6, c1)
            arb.elipse(x - r * 0.7, top + 6, x + r * 0.9, top + r * 1.8, c0)
            arb.rect(x - 2, top + r, x + 2, fila1, 11)
        arb.rect(0, fila0 + 30, W, fila1, c0)
        sobre(b[fila0:fila1], arb.plegar()[fila0:fila1])
    # cascada (tiles animados) en la capa media
    casc = []
    for k in range(4):
        f = np.zeros((48, 16), np.uint8)
        f[:, 2:14] = 12
        for y in range(48):
            for x in range(2, 14):
                if (y + k * 4 + x * 3) % 12 < 3: f[y, x] = 13
        casc.append(f)
    anims = [{"plano": "B", "frames": casc, "pos": [(200, 120), (456, 120)], "cada": 2}]
    b[224:] = b[192:224]
    bandas = [(0, 48, 0.04, 0.1), (48, 104, 0.08, 0.0), (104, 120, 0.12, 0.35), (120, 168, 0.25, 0.0),
              (168, 256, 0.5, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(0, 1, 0), g(1, 2, 0), g(1, 3, 1), g(2, 4, 1), g(3, 5, 2), g(2, 1, 1),
             g(3, 2, 1), g(4, 3, 2), g(5, 1, 5), g(7, 3, 6), g(6, 6, 2), g(1, 1, 1), g(2, 2, 1), g(4, 6, 3)]
    a = np.zeros((HA, WA), np.uint8)
    a[196:] = 8; a[196] = 6; a[197:200] = 5
    c = Capa(WA, HA)
    c.rect(120, 0, 160, 196, 7); c.rect(124, 0, 130, 196, 9); c.rect(150, 0, 160, 196, 13)     # tronco grande
    c.poly([(100, 196), (120, 170), (122, 196)], 7); c.poly([(160, 170), (182, 196), (158, 196)], 7)
    for x in range(0, WA, 40):                                                              # lianas
        largo = 30 + (x * 7) % 60
        c.linea([(x + 10, 0), (x + 14, largo)], 4, 2)
        c.elipse(x + 8, largo - 4, x + 20, largo + 6, 5)
    for x in range(230, WA, 70):                                                            # helechos
        for k in range(-3, 4): c.linea([(x, 196), (x + k * 9, 172 + abs(k) * 4)], 5 if k % 2 else 6, 2)
    c.elipse(380, 170, 396, 186, 10); c.elipse(384, 174, 392, 182, 11)                      # flor alienígena
    sobre(a, c.plegar())
    return dict(nombre="Selva", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=anims,
                ciclos=[{"plano": "A", "idx": [11], "pasos": [[g(7, 3, 6)], [g(6, 2, 7)], [g(7, 5, 7)], [g(6, 2, 7)]],
                         "cada": 10}], ondas=[], agua=None, relampago=None)


# ---------------------------------------------------------------------------------------------------------------
def cueva_base(rnd, pal_b, c_lej, c_med, c_cer, cristal):
    b = np.full((H, W), c_lej[0], np.uint8)
    lej = Capa(W, H)
    for x in range(0, W, 16):                                       # estalactitas lejanas
        l = rnd.randint(10, 50)
        lej.poly([(x, 0), (x + 16, 0), (x + 9, l)], c_lej[1])
    for x in range(0, W, 24):
        l = rnd.randint(20, 60)
        lej.poly([(x, 255), (x + 24, 255), (x + 12, 255 - l)], c_lej[1])
    sobre(b, lej.plegar())
    med = Capa(W, H)
    for x in range(0, W, 64):                                       # columnas con vetas de cristal
        med.poly([(x + 6, 0), (x + 30, 0), (x + 26, 80), (x + 32, 160), (x + 4, 160), (x + 10, 80)], c_med[0])
        med.poly([(x + 10, 0), (x + 16, 0), (x + 14, 160), (x + 8, 160)], c_med[1])
        for k in range(3):
            y = 40 + k * 40 + rnd.randint(0, 10)
            med.poly([(x + 20, y), (x + 34, y - 10), (x + 30, y + 4)], cristal)
    sobre(b[64:224], med.plegar()[0:160])
    cer = Capa(W, H)
    for x in range(0, W, 128):
        cer.poly([(x, 0), (x + 40, 0), (x + 30, 24), (x + 20, 40), (x + 8, 20)], c_cer)
        cer.poly([(x + 64, 0), (x + 120, 0), (x + 100, 30), (x + 80, 18)], c_cer)
    sobre(b[0:64], cer.plegar()[0:64])
    b[224:] = b[192:224]
    return b


def cuevas():
    rnd = random.Random(5)
    pal_b = [g(0, 0, 0), g(1, 0, 1), g(2, 1, 2), g(2, 1, 3), g(3, 2, 4), g(1, 1, 1), g(0, 4, 5), g(2, 6, 7),
             g(5, 7, 7), g(1, 0, 2), g(4, 2, 5), g(6, 4, 7), g(3, 3, 4), g(0, 0, 1), g(1, 1, 2), g(7, 7, 7)]
    b = cueva_base(rnd, pal_b, (1, 2), (3, 2), 9, 6)
    bandas = [(0, 64, 0.5, 0.0), (64, 224, 0.375, 0.0), (224, 256, 0.25, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 0, 1), g(2, 1, 2), g(3, 2, 3), g(4, 3, 4), g(1, 1, 2), g(0, 3, 4),
             g(1, 6, 7), g(6, 7, 7), g(5, 3, 6), g(7, 5, 7), g(2, 2, 3), g(3, 3, 4), g(1, 0, 2), g(7, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    c = Capa(WA, HA)
    pts = [(0, 224)] + [(x, 188 + (x * 37) % 14) for x in range(0, WA + 1, 16)] + [(WA, 224)]
    c.poly(pts, 3)
    c.poly([(0, 0)] + [(x, 18 + (x * 53) % 22) for x in range(0, WA + 1, 16)] + [(WA, 0)], 3)
    c.poly([(180, 188), (196, 140), (212, 188)], 8); c.poly([(190, 188), (198, 156), (206, 188)], 9)   # cristal
    c.poly([(380, 30), (392, 70), (404, 30)], 7)
    sobre(a, c.plegar())
    a[(a == 3) & (np.roll(a, 1, axis=0) == 0)] = 5
    return dict(nombre="Cuevas", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=[],
                ciclos=[{"plano": "B", "idx": [6, 7, 8], "pasos": [[g(0, 4, 5), g(2, 6, 7), g(5, 7, 7)],
                                                                 [g(2, 6, 7), g(5, 7, 7), g(0, 4, 5)],
                                                                 [g(5, 7, 7), g(0, 4, 5), g(2, 6, 7)]], "cada": 12},
                        {"plano": "A", "idx": [8, 9], "pasos": [[g(1, 6, 7), g(6, 7, 7)], [g(6, 7, 7), g(1, 6, 7)]],
                         "cada": 16}],
                ondas=[], agua=None, relampago=None)


def cuevas_inundadas():
    rnd = random.Random(6)
    pal_b = [g(0, 0, 0), g(0, 1, 1), g(0, 1, 2), g(1, 2, 3), g(1, 3, 3), g(1, 1, 1), g(0, 4, 4), g(1, 6, 6),
             g(5, 7, 7), g(0, 1, 1), g(2, 3, 4), g(4, 5, 6), g(2, 2, 3), g(0, 0, 1), g(1, 1, 2), g(7, 7, 7)]
    b = cueva_base(rnd, pal_b, (1, 2), (3, 4), 9, 7)
    bandas = [(0, 64, 0.5, 0.0), (64, 224, 0.375, 0.0), (224, 256, 0.25, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(0, 1, 1), g(1, 2, 2), g(2, 3, 3), g(3, 4, 4), g(1, 1, 2), g(2, 5, 5),
             g(5, 7, 7), g(7, 7, 7), g(3, 5, 6), g(1, 3, 4), g(2, 2, 3), g(3, 3, 4), g(1, 0, 2), g(6, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    c = Capa(WA, HA)
    c.poly([(0, 224)] + [(x, 196 + (x * 37) % 12) for x in range(0, WA + 1, 16)] + [(WA, 224)], 3)
    c.poly([(0, 0)] + [(x, 14 + (x * 53) % 20) for x in range(0, WA + 1, 16)] + [(WA, 0)], 3)
    c.rect(200, 100, 300, 112, 4); c.rect(200, 100, 300, 101, 5)                          # repisa
    for x in range(40, WA, 96): c.elipse(x, 186, x + 30, 200, 7)                           # algas
    sobre(a, c.plegar())
    sup = []
    for k in range(4):                                     # superficie del agua (tiles animados, 16x8)
        f = np.zeros((8, 16), np.uint8)
        for x in range(16):
            y = int(3 + 1.5 * np.sin((x + k * 4) * np.pi / 8))
            f[y, x] = 9; f[y + 1:, x] = 8
        f[6:, :] = 0
        sup.append(f)
    pos = [(x, 128) for x in range(0, WA, 16)]
    return dict(nombre="Cuevas inundadas", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a,
                anims=[{"plano": "A", "frames": sup, "pos": pos, "cada": 3}], ciclos=[],
                ondas=[{"plano": "AB", "y0": 134, "y1": 224, "amp": 2.0, "largo": 22, "vel": 0.08}],
                agua={"y": 134, "f": (0.4, 0.7, 1.0), "suma": (0, 12, 40)}, relampago=None)


def cavernas_magma():
    rnd = random.Random(7)
    pal_b = [g(0, 0, 0), g(1, 0, 0), g(2, 0, 0), g(2, 1, 1), g(3, 1, 1), g(1, 1, 1), g(5, 1, 0), g(7, 3, 0),
             g(7, 6, 2), g(2, 1, 0), g(3, 2, 1), g(4, 2, 1), g(6, 2, 0), g(0, 0, 0), g(1, 0, 1), g(7, 7, 5)]
    b = cueva_base(rnd, pal_b, (1, 3), (10, 11), 9, 7)
    lago = degradado(H, W, 184, 224, [12, 6, 2])
    b[184:224] = lago[184:224]
    for x in range(0, W, 32): b[184:186, x + 4:x + 20] = 8
    b[224:] = b[192:224]
    bandas = [(0, 64, 0.5, 0.0), (64, 184, 0.375, 0.0), (184, 256, 0.25, 0.1)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 0, 0), g(2, 1, 1), g(3, 1, 1), g(4, 2, 1), g(5, 3, 2), g(3, 0, 0),
             g(6, 1, 0), g(7, 3, 0), g(7, 6, 1), g(7, 7, 4), g(1, 1, 1), g(2, 2, 2), g(5, 1, 0), g(7, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    c = Capa(WA, HA)
    c.poly([(0, 224), (0, 180), (90, 176), (120, 196), (130, 224)], 4)                    # orilla izquierda
    c.poly([(330, 224), (340, 186), (420, 172), (512, 180), (512, 224)], 4)
    c.rect(170, 150, 270, 162, 5); c.rect(170, 150, 270, 151, 6)                          # roca flotante
    c.poly([(0, 0)] + [(x, 16 + (x * 53) % 20) for x in range(0, WA + 1, 16)] + [(WA, 0)], 3)
    sobre(a, c.plegar())
    magma = []
    for k in range(4):                                     # magma (tiles animados, 16x24)
        f = np.zeros((24, 16), np.uint8)
        for x in range(16):
            y = int(2 + 1.5 * np.sin((x + k * 4) * np.pi / 8))
            f[y:, x] = 9; f[y, x] = 11; f[y + 1, x] = 10
            for yy in range(y + 4, 24):
                f[yy, x] = 8 if (yy + x + k) % 7 else 9
        magma.append(f)
    pos = [(x, 200) for x in range(128, 336, 16)]
    return dict(nombre="Cavernas de magma", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a,
                anims=[{"plano": "A", "frames": magma, "pos": pos, "cada": 4}],
                ciclos=[{"plano": "B", "idx": [7, 8], "pasos": [[g(7, 3, 0), g(7, 6, 2)], [g(7, 4, 0), g(7, 7, 3)],
                                                               [g(6, 2, 0), g(7, 5, 1)]], "cada": 8}],
                ondas=[{"plano": "AB", "y0": 120, "y1": 200, "amp": 1.0, "largo": 9, "vel": 0.25}],
                agua=None, relampago=None)


def nucleo_abisal():
    rnd = random.Random(8)
    pal_b = [g(0, 0, 0), g(0, 0, 1), g(1, 0, 2), g(2, 0, 3), g(3, 1, 4), g(1, 1, 2), g(4, 0, 4), g(6, 1, 6),
             g(7, 4, 7), g(0, 3, 3), g(1, 5, 4), g(3, 7, 6), g(2, 1, 1), g(0, 0, 0), g(5, 3, 7), g(7, 7, 7)]
    yy, xx = np.mgrid[0:H, 0:W]
    k = 2 * np.pi / 64                                      # patrón que se repite cada 64 px: pocos tiles
    campo = 0.5 + 0.25 * np.sin(xx * k + np.sin(yy * k) * 2) + 0.25 * np.sin(yy * k * 2)
    b = tramar(campo, 2, 3)
    b[campo > 0.8] = 4
    venas = Capa(W, H)
    for i in range(10):
        x = i * 51 + rnd.randint(0, 20)
        pts = [(x + 12 * np.sin(y / 20.0 + i), y) for y in range(0, H, 8)]
        venas.linea(pts, 7, 3); venas.linea(pts, 8, 1)
    for i in range(14):
        cx, cy = rnd.randrange(W), rnd.randrange(H)
        venas.elipse(cx - 6, cy - 6, cx + 6, cy + 6, 10); venas.elipse(cx - 3, cy - 3, cx + 3, cy + 3, 11)
    sobre(b, venas.plegar())
    bandas = [(0, 112, 0.25, 0.0), (112, 256, 0.4, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 0, 1), g(2, 1, 2), g(3, 1, 3), g(4, 2, 4), g(0, 2, 2), g(1, 4, 3),
             g(2, 6, 5), g(6, 7, 7), g(5, 0, 4), g(7, 2, 6), g(1, 1, 1), g(2, 2, 2), g(3, 3, 3), g(7, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    c = Capa(WA, HA)
    for x in range(0, WA, 128):                                     # plataformas orgánicas con luces
        c.elipse(x + 10, 170, x + 120, 230, 4); c.elipse(x + 16, 174, x + 114, 200, 5)
        for k in range(4): c.elipse(x + 30 + k * 20, 182, x + 38 + k * 20, 190, 8)
    c.elipse(200, 70, 300, 110, 3); c.elipse(214, 76, 286, 96, 4)
    sobre(a, c.plegar())
    return dict(nombre="Núcleo abisal", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=[],
                ciclos=[{"plano": "B", "idx": [7, 8], "pasos": [[g(6, 1, 6), g(7, 4, 7)], [g(7, 2, 7), g(7, 6, 7)],
                                                               [g(5, 0, 5), g(6, 3, 7)], [g(3, 0, 3), g(5, 1, 5)]],
                         "cada": 9},
                        {"plano": "A", "idx": [8], "pasos": [[g(2, 6, 5)], [g(4, 7, 6)], [g(1, 4, 4)]], "cada": 11}],
                ondas=[{"plano": "B", "y0": 0, "y1": 224, "amp": 6.0, "largo": 40, "vel": 0.04}],
                agua=None, relampago=None)


def nave_nodriza():
    rnd = random.Random(9)
    pal_b = [g(0, 0, 0), g(0, 0, 1), g(1, 1, 2), g(2, 2, 3), g(1, 2, 2), g(2, 3, 3), g(3, 4, 4), g(0, 6, 5),
             g(4, 7, 7), g(0, 2, 2), g(5, 1, 4), g(7, 3, 6), g(1, 1, 1), g(0, 3, 2), g(3, 2, 4), g(7, 7, 7)]
    b = np.full((H, W), 1, np.uint8)
    def conducto(y0, y1):
        b[y0:y1] = 9
        b[y0] = 5; b[y1 - 1] = 4
        for x in range(0, W, 32):
            b[y0 + 2:y1 - 2, x:x + 12] = 7
            b[y0 + 3:y1 - 3, x + 3:x + 7] = 8
    conducto(0, 24); conducto(96, 120)
    pan = Capa(W, H)
    for x in range(0, W, 64):
        for y in (32, 64):
            pan.rect(x + 2, y, x + 61, y + 27, 3); pan.rect(x + 4, y + 2, x + 59, y + 25, 2)
            pan.poly([(x + 20, y + 6), (x + 44, y + 6), (x + 52, y + 20), (x + 12, y + 20)], 14)
    sobre(b[24:96], pan.plegar()[24:96])
    mot = Capa(W, H)
    for x in range(0, W, 256):
        mot.elipse(x + 40, 132, x + 216, 300, 2); mot.elipse(x + 64, 150, x + 192, 280, 6)
        mot.elipse(x + 96, 172, x + 160, 236, 10); mot.elipse(x + 112, 188, x + 144, 220, 11)
    mot.rect(0, 216, W, 255, 12)
    sobre(b[120:256], mot.plegar()[120:256])
    bandas = [(0, 24, 0.25, 2.0), (24, 96, 0.25, 0.0), (96, 120, 0.25, -1.5), (120, 256, 0.5, 0.0)]
    pal_a = [g(0, 0, 0), g(0, 0, 0), g(1, 1, 2), g(2, 2, 3), g(3, 3, 4), g(4, 5, 5), g(6, 7, 7), g(0, 4, 3),
             g(1, 7, 6), g(4, 1, 4), g(7, 3, 6), g(1, 1, 1), g(2, 2, 2), g(5, 5, 6), g(3, 4, 5), g(7, 7, 7)]
    a = np.zeros((HA, WA), np.uint8)
    a[192:] = 3; a[192] = 5; a[193] = 4
    for x in range(0, WA, 32): a[192:224, x] = 2; a[200, x + 4:x + 28] = 8
    c = Capa(WA, HA)
    for x in range(0, WA, 256):
        c.rect(x + 20, 0, x + 52, 192, 2); c.rect(x + 24, 0, x + 28, 192, 4); c.rect(x + 44, 0, x + 48, 192, 8)
        c.poly([(x + 150, 192), (x + 170, 150), (x + 210, 150), (x + 230, 192)], 3)
        c.elipse(x + 180, 160, x + 200, 180, 10)
    sobre(a, c.plegar())
    return dict(nombre="Nave nodriza", pal_b=pal_b, b=b, bandas=bandas, pal_a=pal_a, a=a, anims=[],
                ciclos=[{"plano": "B", "idx": [10, 11], "pasos": [[g(5, 1, 4), g(7, 3, 6)], [g(6, 2, 5), g(7, 5, 7)],
                                                                 [g(7, 3, 6), g(7, 7, 7)], [g(6, 2, 5), g(7, 5, 7)]],
                         "cada": 6},
                        {"plano": "A", "idx": [8], "pasos": [[g(1, 7, 6)], [g(0, 4, 3)]], "cada": 20}],
                ondas=[], agua=None, relampago=None)


ZONAS = [centro_comercial, ciudad_destruida, base_militar, selva, cuevas, cuevas_inundadas, cavernas_magma,
         nucleo_abisal, nave_nodriza]
