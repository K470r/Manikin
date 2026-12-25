"""El piso de ventas en largo (sala 3): 5 pantallas a la escala de SERA, 32 px = 1 m. Sigue donde termina la bodega.

  0..56       bajo la persiana de la bodega
  56..760     ropa: maniquíes en tarima, percheros, góndola, probadores y, encima, el altillo con el panel de fusibles
              chamuscado y la escotilla de la bodega trasera
  760..1104   el techo roto: por el hueco se ve el piso de electrónica, con sus televisores y la vitrina de la Chispa
              chisporroteando; abajo, el escombro y el cable pelado
  1104..1480  cajas y escaparate de vidrio hacia el atrio; en el piso, la boca de la tubería de las calderas
  1480..1600  el frente de neón y la salida al atrio

Usa los mismos recursos que tools/largo/bodega.py: materiales que se repiten, luz general pareja y luces cortas."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from bodega import CIAN, H, PISO, ZF, maniqui, per          # noqa: E402

W = 1600
ENTRA = 56                                      # hasta aquí llega el local de la persiana
TARIMA = (80, 160, 8)                           # x0, x1, alto
GONDOLA = (336, 400, 32)
ALTILLO = (432, 592, 80, 88)                    # x0, x1, alto de abajo y de arriba (2,75 m)
ESCOTILLA = (480, 544)
LOSA = (760, 1104, 128, 144)                    # el piso de arriba, a 4 m
HUECO = (880, 1008)
ESCOMBRO = ((920, 1008, 0, 8), (936, 992, 8, 16), (952, 976, 16, 24))
CABLE = (808, 864)                              # donde quema
TUBO = (1136, 1168)                             # boca de la tubería, solo esfera
MOSTRADOR = (1200, 1264, 32)
VIDRIO = (1184, 1472)
SALE = (1488, 1536)                             # el frente con su puerta

CREMA, VINO = (0.50, 0.40, 0.29), (0.36, 0.085, 0.10)
TELAS = [(0.55, 0.10, 0.10), (0.16, 0.20, 0.36), (0.70, 0.60, 0.50), (0.13, 0.09, 0.09), (0.70, 0.36, 0.12), (0.62, 0.24, 0.24)]
ROSA = (1.5, 0.28, 0.85)
AZUL = (0.30, 0.75, 1.35)


def caja(objs, x0, x1, y0, y1, z0, z1, mat):
    """Una caja con el alto contado desde el piso."""
    objs.append(T.Caja((x0, PISO + y0, z0), (x1, PISO + y1, z1), mat))


def perchero(objs, a, b, z, seed):
    """Perchero de 1,5 m con ropa colgada."""
    rng = np.random.default_rng(seed)
    cromo = M.metal((0.6, 0.6, 0.63), 999, seed=110, brillo=1.4)
    caja(objs, a, b, 47, 49, z - 1, z + 1, cromo)
    for x in (a + 1, b - 3): caja(objs, x, x + 2, 0, 48, z - 1, z + 1, cromo)
    for x in (a - 1, b - 5): caja(objs, x, x + 6, 0, 2, z - 8, z + 8, cromo)
    x = a + 5
    while x < b - 8:
        w = int(rng.integers(3, 6))
        if rng.random() < 0.85:
            caja(objs, x, x + w, 47 - int(rng.integers(20, 34)), 46, z - 7, z + 7, M.liso(TELAS[int(rng.integers(len(TELAS)))], brillo=0.06))
        x += w + 1


def caido(objs, x, z, mat, y0=0, s=1):
    """Un maniquí tirado, de lado: cabeza, cuello, torso y piernas separadas. s = -1: la cabeza a la derecha."""
    for a, b, h0, h1, dz in ((0, 7, 2, 7, 2.5), (1, 6, 1, 8, 3), (7, 10, 3, 6, 1.5), (10, 13, 1, 8, 4), (13, 23, 0, 8, 4), (23, 29, 1, 7, 3),
                             (29, 44, 1, 5, 2), (44, 56, 0, 4, 1.8), (29, 41, 5, 8.5, 1.6), (41, 53, 7, 10.5, 1.6), (12, 26, 7, 10, 1.4)):
        xa, xb = sorted((x + s * a, x + s * b))
        caja(objs, xa, xb, y0 + h0, y0 + h1, z - dz, z + dz, mat)


def prendas(objs, a, b, y, z, seed):
    """Ropa doblada en pilas."""
    rng = np.random.default_rng(seed)
    x = a
    while x < b - 9:
        c = TELAS[int(rng.integers(len(TELAS)))]
        for k in range(int(rng.integers(1, 5))): caja(objs, x, x + 10, y + k * 2, y + k * 2 + 1.7, z - 12, z, M.liso(np.array(c) * (1 - 0.12 * (k % 2)), brillo=0.05))
        x += 13


def pared():
    """Crema arriba, vino hasta un metro y medio, con su moldura: la pared del piso de ventas de siempre."""
    yeso = M.yeso(CREMA, 0.12, seed=203); tela = M.yeso(VINO, 0.1, seed=204)
    def color(p, n, u, v):
        a = v - PISO
        c = np.where((a < 46)[:, None], tela.color(p, n, u, v), yeso.color(p, n, u, v))
        c = np.where(((a >= 46) & (a < 49))[:, None], np.array([0.62, 0.52, 0.38]), c)
        return np.where((a < 5)[:, None], np.array([0.12, 0.09, 0.08]), c)
    return per(T.Material(color, brillo=0.08), 64)


def losa_rota(objs, luces, hitos):
    """El techo roto: la losa del piso de arriba con sus puntas quebradas y, detrás, electrónica."""
    x0, x1, y0, y1 = LOSA
    h0, h1 = HUECO
    canto = per(M.concreto((0.40, 0.37, 0.34), seed=210, grietas=False), 64)
    hierro = M.metal((0.34, 0.20, 0.13), 999, seed=211, brillo=0.5)
    for a, b in ((x0, h0), (h1, x1)):
        caja(objs, a, b, y0, y1 - 3, ZF, 6, canto)
        caja(objs, a, b, y1 - 3, y1, ZF, 8, per(M.marmol((0.42, 0.44, 0.48), (0.2, 0.2, 0.24), losa=16, seed=212, reflejo=0.0), 64))
        caja(objs, a, b, y0 - 2, y0, ZF, 6, per(M.yeso((0.44, 0.38, 0.32), 0.4, seed=213), 64))
    rng = np.random.default_rng(214)
    for s, h in ((1, h0), (-1, h1)):                                       # la punta quebrada: cascotes y varillas dobladas
        for k in range(7):
            w = int(rng.integers(3, 15)); y = y0 + int(rng.integers(0, 12)); z = -50 + k * 8
            a, b = sorted((h, h + s * w))
            caja(hitos, a, b, y, y + int(rng.integers(3, 6)), z, z + 8, canto)
        for y, w in ((y0 + 3, 20), (y0 + 8, 27), (y0 + 11, 15)):
            a, b = sorted((h, h + s * w)); caja(hitos, a, b, y, y + 1.2, -6, -4.8, hierro)
            a, b = sorted((h + s * w, h + s * (w - 1.3))); caja(hitos, a, b, y - 8, y + 1, -6, -4.8, hierro)
    caja(objs, h0, h1, y0 - 4, y1, ZF - 6, ZF + 5, per(M.concreto((0.24, 0.23, 0.24), seed=218), 64))   # el canto de la losa, al fondo
    # electrónica, detrás: pared azul oscura con televisores
    fondo = per(M.yeso((0.13, 0.15, 0.22), 0.3, seed=215), 64)
    caja(objs, x0, x1, y1, 210, ZF - 6, ZF, fondo)
    marco = M.liso((0.05, 0.05, 0.06), brillo=0.6)
    for x in range(x0 + 14, x1 - 30, 32):
        if h0 - 34 < x < h1 + 4: continue
        for y in (y1 + 4, y1 + 26):
            caja(objs, x, x + 26, y, y + 17, ZF, ZF + 4, marco)
            if (x // 32 + y) % 3:
                caja(objs, x + 2, x + 24, y + 2, y + 15, ZF + 4, ZF + 4.5, M.emisor((0.10, 0.22, 0.36), 0.7, lambda u, v: 0.4 + 0.6 * (v % 4 < 2)))
    for k, (x, y, w, h, c) in enumerate(((884, 4, 26, 17, 1), (884, 26, 26, 17, 0), (913, 4, 22, 15, 0), (976, 4, 30, 20, 1), (980, 28, 24, 15, 1))):
        caja(hitos, x, x + w, y1 + y, y1 + y + h, ZF, ZF + 5, marco)
        if c: caja(hitos, x + 2, x + w - 2, y1 + y + 2, y1 + y + h - 2, ZF + 5, ZF + 5.5, M.emisor(AZUL, 0.75,
                   lambda u, v, s=k: 0.25 + 0.75 * ruido.valor(np.floor(u / 2), np.floor(v / 2), 40 + s)))
    # la vitrina de la Chispa: vidrio con marco y la luz que chisporrotea dentro
    metal = M.metal((0.5, 0.5, 0.54), 999, seed=216, brillo=1.2)
    caja(hitos, 942, 972, y1, y1 + 12, ZF + 2, ZF + 22, M.liso((0.16, 0.16, 0.19), brillo=0.5))
    caja(hitos, 944, 970, y1 + 12, y1 + 40, ZF + 2, ZF + 3, M.emisor((0.12, 0.42, 0.62), 0.55))
    for a, b, c, d in ((942, 944, 12, 42), (970, 972, 12, 42), (942, 972, 40, 43)): caja(hitos, a, b, y1 + c, y1 + d, ZF + 2, ZF + 22, metal)
    caja(hitos, 954, 960, y1 + 22, y1 + 30, ZF + 8, ZF + 12, M.emisor((0.9, 1.5, 1.6), 1.3))
    for a, b, c, d in ((947, 954, 27, 28), (960, 967, 24, 25), (950, 951, 28, 34), (963, 964, 18, 24), (956, 957, 30, 37)):
        caja(hitos, a, b, y1 + c, y1 + d, ZF + 9, ZF + 10, M.emisor(CIAN, 1.5))
    luces.append((T.Luz((0.56, 0.58, 0.62), pos=(944, PISO + 122, 10), radio=70, corte=170), False))
    luces.append((T.Luz(np.array(CIAN) * 0.7, pos=(957, PISO + y1 + 26, -20), radio=36, corte=80, sombra=False), True))
    # el cable pelado cuelga de la punta de la izquierda y sigue por el piso
    negro = M.liso((0.035, 0.035, 0.04), brillo=0.5)
    caja(objs, 866, 868.2, 1, y0 + 6, -8, -6, negro)
    caja(objs, CABLE[0], 868, 0, 2.2, -8, -5, negro)
    for x in (812, 828, 845): caja(objs, x, x + 5, 0, 2.8, -8.4, -4.6, M.liso((0.75, 0.40, 0.16), brillo=1.0))
    # escombro: trozos de losa apilados, 25 a 75 cm
    for a, b, c, d in ESCOMBRO:
        x = a
        while x < b:
            w = min(int(rng.integers(12, 26)), b - x)
            if b - x - w < 8: w = b - x
            caja(hitos, x, x + w - 1, c, d - (rng.random() < 0.4), -34 + int(rng.integers(0, 8)), 3 + int(rng.integers(0, 4)), canto)
            x += w
    for _ in range(16):
        x, w = rng.uniform(896, 1026), rng.integers(3, 9)
        caja(objs, x, x + w, 0, int(rng.integers(2, 5)), -40 + rng.uniform(0, 30), -8 + rng.uniform(0, 14), canto)
    caja(hitos, 984, 1006, 8, 21, -26, -10, marco); caja(hitos, 986, 1004, 10, 19, -10, -9.5, M.vidrio((0.08, 0.12, 0.15), roto=1.0, seed=217))   # un televisor caído


def escena(con_hitos=True):
    objs, hitos, luces = [], [], []
    marco = M.metal((0.22, 0.22, 0.24), panel=999, seed=104, brillo=1.0)
    car = M.liso((0.72, 0.64, 0.52), brillo=0.45)
    madera = M.metal((0.34, 0.2, 0.11), panel=20, seed=105, brillo=0.25)
    # piso: el vinilo de la bodega hasta el frente, y el mármol del centro comercial afuera
    t0, t1 = TUBO
    vinilo = per(M.marmol((0.42, 0.34, 0.26), (0.22, 0.17, 0.13), losa=16, seed=101, reflejo=0.0), 64)
    objs.append(T.Caja((-40, 0, -120), (t0, PISO, 40), vinilo)); objs.append(T.Caja((t1, 0, -120), (SALE[0], PISO, 40), vinilo))
    objs.append(T.Caja((t0, 0, -120), (t1, PISO, -34), vinilo))
    objs.append(T.Caja((SALE[0], 0, -120), (W + 40, PISO, 40), per(M.marmol((0.34, 0.33, 0.33), (0.12, 0.11, 0.13), losa=32, seed=102, reflejo=0.0), 64)))
    oxido = M.metal((0.34, 0.27, 0.22), 999, seed=220, brillo=0.7, oxido=0.4)                # la boca de la tubería
    objs.append(T.Caja((t0, -4, -34), (t1, 6, 40), M.liso((0.012, 0.012, 0.016))))
    for a, b in ((t0, t0 + 3), (t1 - 3, t1)): objs.append(T.Caja((a, 0, -34), (b, PISO + 2, 40), oxido))
    objs.append(T.Caja((t0, PISO - 2, -36), (t1, PISO + 2, -32), oxido))
    for x in range(t0 + 3, t1 - 3, 4): objs.append(T.Caja((x, PISO - 3, -34), (x + 2, PISO, 40), oxido))      # rejilla: solo la esfera cae por ahí
    # la persiana por la que se viene de la bodega (la misma del pasillo, del otro lado)
    objs.append(T.Caja((-40, PISO + 84, -40), (ENTRA, 240, 10), per(M.yeso((0.32, 0.31, 0.32), 0.5, seed=122), 64)))
    objs.append(T.Caja((-40, PISO + 68, -40), (ENTRA, PISO + 84, 6), M.metal((0.38, 0.39, 0.4), panel=999, seed=123, brillo=0.7)))
    for y in range(PISO + 70, PISO + 82, 4): objs.append(T.Caja((-40, y, 6), (ENTRA, y + 1.5, 7), M.metal((0.24, 0.25, 0.26), panel=999, seed=124)))
    objs.append(T.Caja((-40, PISO + 66, -40), (ENTRA, PISO + 69, 9), marco))
    objs.append(T.Caja((-40, PISO + 80, -40), (ENTRA + 8, PISO + 86, 8), M.metal((0.26, 0.26, 0.28), panel=40, seed=113, brillo=0.8)))
    objs.append(T.Caja((-40, 0, -120), (ENTRA, 112, -116), M.yeso((0.2, 0.19, 0.19), 0.5, seed=125)))
    # paredes: ventanas altas en la parte de ropa
    par, xl = pared(), LOSA[0]
    va, vb = 132, 164
    caja(objs, ENTRA - 8, xl, 0, va, ZF - 6, ZF, par); caja(objs, ENTRA - 8, xl, vb, 210, ZF - 6, ZF, par)
    vs = [(x, x + 80) for x in B_VENT]
    borde = [ENTRA - 8] + [v for q in vs for v in q] + [xl]
    for a, b in zip(borde[0::2], borde[1::2]): caja(objs, a, b, va, vb, ZF - 6, ZF, par)
    for a, b in vs:
        for q in ((a - 2, b + 2, va - 2, va), (a - 2, b + 2, vb, vb + 2), (a - 2, a, va, vb), (b, b + 2, va, vb), (a + 26, a + 28, va, vb),
                  (a + 53, a + 55, va, vb)): caja(objs, *q, ZF, ZF + 2, marco)
    caja(objs, xl, LOSA[1], 0, LOSA[2], ZF - 6, ZF, par)
    g0, g1, ya, yb, yc, yd = VIDRIO + (12, 84, 94, 160)
    caja(objs, LOSA[1], g0, 0, 210, ZF - 6, ZF, par)
    for y0, y1 in ((0, ya), (yb, yc), (yd, 210)): caja(objs, g0, g1, y0, y1, ZF - 6, ZF, par)
    caja(objs, g1, SALE[0], 0, 210, ZF - 6, ZF, par)
    for k in range(5):
        x = g0 + (g1 - g0) * k / 4; caja(objs, x - 1.5, x + 1.5, ya, yd, ZF, ZF + 3, marco)
    for y in (ya - 2, yb, yc - 2, yd): caja(objs, g0 - 2, g1 + 2, y, y + 2, ZF, ZF + 3, marco)
    # pilares de la tienda
    col = M.yeso((0.50, 0.43, 0.35), 0.25, seed=221)
    for x in (ENTRA, 300, 744, LOSA[1]):
        caja(objs, x, x + 12, 0, 210, ZF, ZF + 18, col); caja(objs, x - 1, x + 13, 0, 8, ZF, ZF + 20, M.liso((0.12, 0.09, 0.08), brillo=0.3))
    # maniquíes en su tarima, con el letrero de neón encima
    a, b, h = TARIMA
    caja(objs, a, b, 0, h - 1.5, -48, 0, M.liso((0.12, 0.10, 0.10), brillo=0.5)); caja(objs, a - 1, b + 1, h - 1.5, h, -49, 1, M.liso((0.52, 0.42, 0.30), brillo=0.4))
    for x in (94, 120, 146): maniqui(hitos, x, -26, PISO + h, car)
    for x, c in ((94, TELAS[0]), (146, TELAS[1])):                           # vestidos
        hitos.append(T.Cilindro(x, -26, 5.8, PISO + h + 20, PISO + h + 46, M.liso(c, brillo=0.08)))
    caja(hitos, 81, 159, 88, 108, ZF, ZF + 3, M.liso((0.07, 0.03, 0.06), brillo=0.4))
    letras = _letras("MODA")
    caja(hitos, 84, 156, 90, 106, ZF + 3, ZF + 4, M.emisor(ROSA, 0.95, lambda u, v: _texto(letras, u - 88, PISO + 106 - v, 2)))
    perchero(objs, 208, 272, -34, 230)
    caido(objs, 224, -8, car)
    # góndola con ropa doblada (se sube para alcanzar el altillo)
    a, b, h = GONDOLA
    caja(objs, a, b, 0, h - 3, -34, 2, madera); caja(objs, a - 2, b + 2, h - 3, h, -36, 4, M.liso((0.58, 0.50, 0.40), brillo=0.5))
    prendas(objs, a + 3, b - 2, h, -22, 231)
    # altillo con baranda; abajo, los probadores con sus cortinas
    a, b, y0, y1 = ALTILLO
    caja(objs, a, b, y0, y1 - 2, ZF, 4, M.metal((0.30, 0.26, 0.24), panel=32, seed=222, brillo=0.6)); caja(objs, a, b, y1 - 2, y1, ZF, 5, per(M.liso((0.55, 0.45, 0.33), brillo=0.3), 64))
    for x in range(a, b, 32):
        caja(objs, x, x + 2, y1, y1 + 30, ZF + 6, ZF + 8, marco)
    caja(objs, a, b, y1 + 28, y1 + 31, ZF + 6, ZF + 8, marco); caja(objs, a, b, y1 + 14, y1 + 15.5, ZF + 6, ZF + 7.5, marco)
    for x in (a, b - 5): caja(objs, x, x + 5, 0, y0, -14, -9, marco)
    for k in range(4):
        x = a + 2 + k * 40
        caja(objs, x, x + 36, 0, 72, ZF, ZF + 3, M.liso((0.05, 0.035, 0.035)))
        c = (0.42, 0.07, 0.10)
        tela = T.Material(lambda p, n, u, v, c=c: np.array(c)[None] * (0.62 + 0.38 * np.sin(u * np.pi / 2))[:, None], brillo=0.05)
        caja(objs, x + (0 if k != 2 else 20), x + 36, 7, 69, ZF + 3, ZF + 6, tela)
        caja(objs, x - 2, x, 0, 74, ZF, ZF + 10, madera)
    caja(objs, a + 6, b - 4, 70, 73, ZF, ZF + 9, madera)
    # el panel de fusibles chamuscado, y la escotilla en el techo con su escalera de mano
    caja(objs, 560, 584, y1 + 10, y1 + 44, ZF, ZF + 6, M.metal((0.24, 0.25, 0.25), 999, seed=223, brillo=0.6))
    for k in range(6):
        caja(objs, 563 + (k % 3) * 6, 567 + (k % 3) * 6, y1 + 16 + (k // 3) * 12, y1 + 24 + (k // 3) * 12, ZF + 6, ZF + 7,
             M.emisor((1.4, 0.45, 0.12), 0.8) if k in (1, 5) else M.liso((0.03, 0.03, 0.03)))
    objs.append(T.Caja((556, PISO + y1 + 44, ZF), (588, PISO + y1 + 62, ZF + 0.6), M.liso((0.05, 0.04, 0.04))))      # hollín
    e0, e1 = ESCOTILLA
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 12) < 6)[:, None], np.array([0.62, 0.46, 0.08]), np.array([0.05, 0.05, 0.05])), brillo=0.2)
    caja(objs, e0, e1, 170, 176, -50, 5, raya); caja(objs, e0 + 5, e1 - 5, 169, 170, -46, 0, M.metal((0.36, 0.37, 0.4), 16, seed=224, brillo=1.0))
    for x in (e0 + 20, e0 + 40): caja(objs, x, x + 2, 132, 170, ZF + 9, ZF + 11, marco)
    for y in range(136, 170, 8): caja(objs, e0 + 20, e0 + 42, y, y + 2, ZF + 9, ZF + 11, marco)
    # del altillo al techo roto: perchero, espejo y repisas
    perchero(objs, 656, 720, -34, 230)
    caja(objs, 600, 620, 4, 66, ZF, ZF + 4, madera); caja(objs, 602, 618, 6, 64, ZF + 4, ZF + 4.5, M.vidrio((0.20, 0.24, 0.28), reflejo=0.3, roto=1.0, seed=225))
    maniqui(objs, 638, -34, PISO, car)
    caido(objs, 648, -8, car, s=-1)
    for y in (22, 46, 70):                                                    # repisas bajo la losa, a la derecha del hueco
        caja(objs, 1030, 1100, y, y + 2, ZF, ZF + 18, madera); prendas(objs, 1034, 1098, y + 2, ZF + 16, 233)
    losa_rota(objs, luces, hitos)
    caja(objs, 1124, 1164, 56, 116, ZF, ZF + 2, M.metal((0.12, 0.12, 0.13), 999, brillo=1.0))      # cartel, sobre la tubería
    letras3 = _letras("-50%")
    caja(objs, 1127, 1161, 59, 113, ZF + 2, ZF + 3, M.emisor((1.0, 0.62, 0.46), 0.42, lambda u, v: np.where(_texto(letras3, u - 1128, PISO + 86 - v, 1) > 0.5, 0.06,
         np.where(np.abs(v - PISO - 70) < 1.2, 0.25, 0.55 + 0.45 * (v - PISO - 59) / 54))))
    # las cajas, delante del escaparate, y los maniquíes de la vitrina vistos por detrás
    m0, m1, mh = MOSTRADOR
    caja(objs, m0, m1, 0, mh - 3, -30, 2, madera); caja(objs, m0 - 2, m1 + 2, mh - 3, mh, -32, 4, M.liso((0.58, 0.50, 0.42), brillo=0.6))
    caja(objs, m0 + 36, m0 + 50, mh, mh + 8, -22, -10, M.liso((0.12, 0.12, 0.13), brillo=0.4))
    caja(objs, m0 + 38, m0 + 48, mh + 2, mh + 6, -10, -9.5, M.emisor((0.3, 1.3, 0.6), 0.8))
    caja(objs, 1288, 1464, 0, 6, -56, -26, M.liso((0.30, 0.2, 0.13), brillo=0.3))
    for x in (1308, 1340, 1436): maniqui(objs, x, -40, PISO + 6, car)
    objs.append(T.Cilindro(1340, -40, 5.8, PISO + 26, PISO + 52, M.liso(TELAS[0], brillo=0.08)))
    caido(objs, 1366, -38, car, y0=6)
    # cartel colgante de rebajas, a la altura de los ojos de quien compra
    letras2 = _letras("REBAJAS")
    for x in (1316, 1420): caja(objs, x, x + 1.4, 156, 178, -4, -2.6, marco)
    caja(objs, 1304, 1432, 132, 156, -4, 0, M.liso((0.50, 0.07, 0.09), brillo=0.3))
    caja(objs, 1312, 1424, 136, 152, 0, 0.1, T.Material(lambda p, n, u, v: np.where(_texto(letras2, u - 1312, PISO + 152 - v, 2)[:, None] > 0.5,
         np.array([0.90, 0.82, 0.66]), np.array([0.50, 0.07, 0.09])), emision=lambda p, n, u, v: _texto(letras2, u - 1312, PISO + 152 - v, 2)[:, None] * np.array([0.25, 0.22, 0.17])))
    # el frente: puerta de 2,2 m abierta, letrero de neón y, afuera, la columna del atrio
    a, b = SALE
    fach = M.metal((0.31, 0.25, 0.22), panel=40, seed=113, brillo=0.8)
    caja(objs, a, b, 74, 210, ZF - 6, 8, fach)
    for x in (a, b - 4): caja(objs, x, x + 4, 0, 74, ZF - 6, 8, fach)
    caja(objs, a + 4, b - 4, 88, 102, 8, 9, M.emisor(ROSA, 0.8, lambda u, v: 0.12 + 0.88 * ((np.floor(u / 2) % 4) != 3)))
    vid = M.vidrio((0.1, 0.14, 0.16), reflejo=0.3, seed=115)
    for k, h in enumerate((14, 22, 9, 17, 6)): caja(objs, a + 6 + k * 7, a + 12 + k * 7, 74 - h, 74, -14, -12, vid)
    objs.append(T.Cilindro(1572, -20, 12, PISO, 204, M.metal((0.6, 0.61, 0.66), panel=36, seed=117, brillo=1.4)))
    objs.append(T.Cilindro(1572, -20, 16, PISO, PISO + 14, M.metal((0.25, 0.25, 0.27), 999, seed=118, brillo=1.0)))
    # techos y plafones
    techo = per(M.yeso((0.3, 0.28, 0.27), 0.3, seed=106), 64)
    for a, b in ((ENTRA, e0), (e1, xl), (LOSA[1], SALE[0])): objs.append(T.Caja((a, 200, -120), (b, 240, 4), techo))
    objs.append(T.Caja((SALE[1], 204, -10), (W + 40, 240, 4), per(M.yeso((0.36, 0.34, 0.34), 0.5, seed=116), 64)))
    tubos = [(144, 200, 1), (336, 200, 1), (656, 200, 1), (1168, 200, 1), (1232, 200, 1)]
    for x, y, _ in tubos: objs.append(T.Caja((x, y - 1, -40), (x + 40, y, 20), M.emisor((1.0, 0.92, 0.8), 0.9)))
    for x in (780, 1048): caja(objs, x, x + 40, LOSA[2] - 3, LOSA[2] - 2, -40, 4, M.emisor((1.0, 0.92, 0.8), 0.35))
    ls = [T.Luz((0.42, 0.36, 0.32), dir=(0.22, -0.52, -0.82))]
    for x, y, k in tubos: ls.append(T.Luz((1.45, 1.08, 0.78), pos=(x + 20, 186, 26), radio=90, corte=150))
    ls.append(T.Luz((0.5, 0.36, 0.26), pos=(1060, PISO + 112, 20), radio=60, corte=110))
    ls.append(T.Luz(np.array(ROSA) * 0.45, pos=(120, PISO + 98, -36), radio=34, sombra=False, corte=80))
    ls.append(T.Luz((0.9, 0.3, 0.08), pos=(572, PISO + ALTILLO[3] + 26, -44), radio=20, sombra=False, corte=46))
    ls.append(T.Luz((0.95, 0.84, 0.78), pos=(1590, 186, 20), radio=90, corte=130))
    ls += [l for l, h in luces if con_hitos or not h]
    if con_hitos: objs += hitos
    return T.Escena(objs, ls, ambiente=(0.05, 0.05, 0.062), ao=(6, 24), ao_fija=True)


B_VENT = (88, 216, 344, 600)                   # ventanas altas, de 80 px; como los plafones, en la misma cuadrícula de 64


def _letras(cadena):
    from PIL import Image
    f = np.array(Image.open(os.path.join(AQUI, "..", "..", "res", "gfx", "fuente.png")))
    m = np.zeros((8, 8 * len(cadena)), bool)
    for i, ch in enumerate(cadena):
        g = ord(ch) - 32
        m[:, i * 8:i * 8 + 8] = f[(g // 16) * 8:(g // 16) * 8 + 8, (g % 16) * 8:(g % 16) * 8 + 8] == 5
    return m


def _texto(m, u, v, k):
    """La máscara de letras a escala k; u, v en px desde su esquina de arriba."""
    c, f = np.floor(u / k).astype(int), np.floor(v / k).astype(int)
    ok = (c >= 0) & (c < m.shape[1]) & (f >= 0) & (f < 8)
    r = np.zeros(len(u)); r[ok] = m[f[ok], c[ok]]
    return r


def _franja(q):
    x, w, con, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(con), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.6, sat=1.2), a


HITOS = ((5, 5, 5, 8), (55, 0, 9, 13))          # en bloques: los maniquíes con su letrero; el techo roto con su escombro


def trazar(ss=2, cuales=(False, True)):
    """-> (imagen sin hitos, alfa, imagen con hitos, alfa). Con hitos se traza solo donde los hay."""
    n = 40
    cerca = lambda x: len(cuales) == 1 or any(x + n > bx * 16 and x < (bx + bw) * 16 for bx, _, bw, _ in HITOS)
    q = [(x, n, c, ss) for c in cuales for x in range(0, W, n) if not c or cerca(x)]
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = dict(zip(((c, x) for x, _, c, _ in q), p.map(_franja, q, chunksize=1)))
    une = lambda c, i: np.concatenate([r.get((c, x), r.get((False, x)))[i] for x in range(0, W, n)], 1)
    return sum(((une(c, 0), une(c, 1)) for c in cuales), ())


# --- hasta aquí, lo que cambia el trazado (en_cache) ---
# Los cremas y el vino del piso de ventas; la fría es la de la bodega, para que el atrio se vea igual desde las dos salas
PAL_CALIDA = ("000", "111", "211", "321", "322", "433", "432", "543", "655", "766", "300", "411", "522", "642", "200")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    import atrio
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_ventas_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar())
    z = np.load(ruta); i0, a0, i1, a1 = (z[n] for n in z.files)
    fondo, letreros = B.en_cache("atrio", atrio.capas, atrio.__file__, atrio.ZC.__file__)
    s = Sala("VENTAS", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL_CALIDA, B.PAL_FRIA)]
    s.bandas = atrio.BANDAS
    s.anim, s.anim_cada = atrio.animados(letreros), atrio.CADA
    s.fondo_max = 285
    s.img, s.al = i0, a0
    s.kit_max = 636                             # sus hitos ocupan menos que el máximo: esos tiles son para la sala
    # lo que hay que leer bien no se junta con nada (x0, x1, y0, y1 en la pantalla)
    s.nitido = [(1304, 1432, 40, 72), (208, 280, 136, 200), (224, 280, 184, 200), (336, 400, 152, 176), (808, 872, 192, 208), (1128, 1176, 192, 224), (560, 592, 64, 104),
                (1128, 1160, 96, 112), (480, 544, 16, 32), (1360, 1424, 176, 200), (584, 656, 184, 200), (1032, 1104, 112, 176)]
    for bx, by, bw, bh in HITOS:
        q = np.s_[by * 16:(by + bh) * 16, bx * 16:(bx + bw) * 16]
        dif = np.abs(i1[q] - i0[q]).max(-1) + np.abs(a1[q] - a0[q])
        toca = dif.reshape(bh * 2, 8, bw * 2, 8).max((1, 3)) > 0.10
        s.hitos.append((i1[q], np.kron(toca, np.ones((8, 8))) * a1[q], bx, by, bw, bh))
    # humo: baja por el techo roto y se reparte; entra también por las ventanas altas
    s.humo = dict(zonas=((240, 1), (700, 2), (1120, 3), (1400, 2), (W + 1, 1)), y0=26, y1=78,
                  bocas=[(x + 40, H - PISO - 150) for x in B_VENT] + [(944, H - PISO - 136)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    s.sombra[:3, LOSA[0] // 8:LOSA[1] // 8] = False                        # electrónica tiene su propia luz
    # colisión
    y = lambda alto: (200 - alto) / 16
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y(y1), x1 / 16, y(y0), v)
    s.solido(0, 0, 100, 1.5); s.solido(0, y(0), 100, 14)
    pon(0, ENTRA, 72, 200)
    pon(*GONDOLA[:2], 0, GONDOLA[2]); pon(*ALTILLO); pon(*MOSTRADOR[:2], 0, MOSTRADOR[2])
    pon(LOSA[0], HUECO[0], *LOSA[2:]); pon(HUECO[1], LOSA[1], *LOSA[2:])
    for e in ESCOMBRO: pon(*e)
    pon(*SALE, 72, 200)
    cae = (928, 992)                                                       # por aquí se cae desde electrónica
    for a, b in (ESCOTILLA, cae): s.solido(a / 16, 0, b / 16, 1.5, 0)
    s.solido(TUBO[0] / 16, y(0), TUBO[1] / 16, 14, 0)
    # las mismas cinco puertas y en el mismo orden que la sala 3 (tools/nivel1/mapa.py): así las demás la encuentran
    arr = lambda q: dict(lado="arr", r0=0, r1=2, c0=q[0] // 8, c1=q[1] // 8 - 1)
    s.puertas = [dict(lado="izq", r0=16, r1=24, c0=0, c1=1), arr(ESCOTILLA), arr(cae), dict(lado="der", r0=10, r1=24, c0=198, c1=199),
                 dict(lado="aba", r0=25, r1=27, c0=TUBO[0] // 8, c1=TUBO[1] // 8 - 1)]
    s.como = "ventas"
    s.inicio = (100, 200)
    s.lugares = [("INICIO", 100, 200), ("PROBADORES", 500, 200), ("TECHO ROTO", 900, 200), ("SALIDA", 1500, 200)]
    # extra 1: los maniquíes poseídos solo están al volver con la Chispa, y no se mueven hasta que SERA se acerca
    s.cosas = [("COSA_CABLE_PELADO", CABLE[1], CABLE[0], 200), ("COSA_MANIQUI", 1, 700, 200), ("COSA_MANIQUI", 1, 1290, 200)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 ventas.py salida.png
    from PIL import Image
    i, a = trazar(1, (True,))
    import atrio
    b = np.tile(atrio.capas()[0][:H], (1, 4, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :800], v[:, 800:]], 0)).resize((1600, 896), 0).save(sys.argv[1])
