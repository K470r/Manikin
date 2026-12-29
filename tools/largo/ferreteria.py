"""La ferretería en largo (sala 12): 5x1 pantallas a la escala de SERA, 32 px = 1 m. Al este del patio de comidas.

Un galpón de techo alto. Detrás de lo que se pisa se ve el resto de la tienda (plano B) en tres capas: el techo con sus
lámparas, los estantes del fondo y los pasillos de en medio.

  0..336      mostrador y tableros de herramientas; por la izquierda, el patio de comidas
  336..848    el pasillo de estantes volcados: se sube por las cajas y se cruza por arriba o por abajo
  848..1136   taller de maderas: la sierra de banco y su cable pelado
  1136..1328  el banco del fondo, con la Barrida
  1328..1424  un estante caído que deja 32 px: solo se pasa con la Barrida, recién tomada
  1424..1600  la salida de emergencia, que da a la escalera y se abre desde aquí

Los estantes van cada 128 px y miden lo mismo: así comparten tiles."""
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
from atrio import vista                            # noqa: E402
from atrio_sala import letrero                     # noqa: E402
from bodega import ZF, per                         # noqa: E402

W, H, PISO = 1600, 224, 24
SUELO = H - PISO
TABLEROS = (64, 320)                            # tableros de herramientas
ESTANTES = (352, 480, 608, 736)                 # x de cada estante, de 112 px cada 128
CAJAS = ((368, 400, 32), (784, 816, 32))        # x0, x1, alto: escalones de cajas
REPISAS = ((416, 512, 72), (544, 656, 104), (688, 768, 72))      # vigas volcadas que se pisan
SIERRA = (976, 1056, 32)
CABLE = (912, 960)
BANCO = (1184, 1264, 24)
CAIDO = (1328, 1424, 32)                        # x0, x1, alto libre
SALIDA = 1504
NARANJA, ACERO = (0.72, 0.25, 0.04), (0.30, 0.31, 0.32)
CARTON = ((0.46, 0.33, 0.20), (0.52, 0.39, 0.25), (0.38, 0.27, 0.17))


def caja(objs, a, b, y0, y1, z0, z1, mat): objs.append(T.Caja((a, y0, z0), (b, y1, z1), mat))


def cartones(seed):
    """Cartón con cinta, borde aplastado y manchas."""
    base = np.array(CARTON[seed % 3])
    def color(p, n, u, v):
        k = 0.72 + 0.5 * ruido.fbm((u % 128) / 6, v / 6, 3, 600 + seed)
        c = base[None] * k[:, None]
        return np.where((ruido.fbm((u % 128) / 11, v / 9, 3, 610 + seed) > 0.62)[:, None], c * 0.7, c)
    return T.Material(color, brillo=0.05)


def estante(objs, x, y0, mats, seed, k=1.0, z=ZF + 4, fondo=30, dx=112):
    """Estante de bodega: postes naranjas con agujeros, vigas, tarimas y cajas. 4 m de alto."""
    poste, viga, cart, lata, rojo = mats
    rng = np.random.default_rng(seed)
    for a in (x, x + dx - 5):
        for zz in (z, z + fondo - 5): caja(objs, a, a + 5, y0, y0 + 132 * k, zz, zz + 5, poste)
        for q in range(4): caja(objs, a + 1, a + 4, y0 + 10 + q * 32, y0 + 12 + q * 32, z + 5, z + fondo - 5, viga)
    for i, h in enumerate((8, 48, 88, 126)):
        caja(objs, x, x + dx, y0 + h - 5, y0 + h, z + fondo - 3, z + fondo, poste); caja(objs, x, x + dx, y0 + h - 2, y0 + h, z, z + fondo - 3, viga)
        if i == 3: continue
        a = x + 8
        while a < x + dx - 20:
            w, hh = int(rng.integers(2, 5)) * 6, int(rng.integers(12, 27))
            r = rng.random()
            if r < 0.18: a += w; continue                                  # hueco: por aquí se ve la tienda
            if r < 0.40:
                for q in range(2): objs.append(T.Cilindro(a + 5 + q * 11, z + 18, 4.6, y0 + h, y0 + h + 11, (lata, rojo)[(q + i) % 2]))
                a += 24; continue
            m = cart[int(rng.integers(3))]
            caja(objs, a, a + w, y0 + h, y0 + h + hh, z + 6, z + fondo - 5, m)
            caja(objs, a + w / 2 - 1.5, a + w / 2 + 1.5, y0 + h, y0 + h + hh + 0.3, z + 8, z + fondo - 4.6, M.liso((0.58, 0.50, 0.34), brillo=0.4))
            if hh > 17: caja(objs, a + 3, a + 9, y0 + h + 4, y0 + h + 9, z + fondo - 5, z + fondo - 4.5, M.liso((0.62, 0.60, 0.54)))
            a += w + int(rng.integers(0, 3))


def herramientas(objs, x, y, mats):
    """Un tablero perforado de 128 px con sus herramientas colgadas."""
    acero, mango, madera, negro, _ = mats
    def tab(p, n, u, v):
        i, j = u % 8 - 4, v % 8 - 4
        c = np.array([0.33, 0.30, 0.25])[None] * (0.68 + 0.5 * ruido.fbm((u % 64) / 16, v / 14, 4, 620))[:, None]
        c = np.where((i * i + j * j < 1.7)[:, None], c * 0.3, c)
        for cx, cy, r in ((45, 109, 5.5), (56, 110, 4)):                    # discos de sierra
            q = u % 64 - cx; w = v - PISO - cy; d = np.hypot(q, w); an = np.arctan2(w, q)
            dentro = d < r - 0.9 * ((an * 10 / np.pi) % 1)
            br = 0.55 + 0.55 * np.abs(np.cos(an + 0.7)) ** 6 + 0.06 * np.sin(d * 3)
            c = np.where((np.hypot(q - 1, w + 1.4) < r)[:, None], c * 0.45, c)
            c = np.where(dentro[:, None], np.array([0.44, 0.45, 0.46]) * br[:, None], c)
            c = np.where((d < 1.1)[:, None], np.array([0.03, 0.03, 0.03]), c)
        return c
    caja(objs, x, x + 128, y + 40, y + 122, ZF, ZF + 2, T.Material(tab, brillo=0.12))
    caja(objs, x, x + 128, y + 122, y + 125, ZF, ZF + 5, acero)
    z0, z1 = ZF + 3, ZF + 6
    # a su tamaño: un martillo mide 35 cm (11 px); por eso son muchas y en filas. Se repiten cada 64 px
    for w in (x, x + 64):
        for k in range(7):                                                  # llaves, de mayor a menor
            a, h = w + 5 + k * 5, 15 - k * 1.4
            caja(objs, a, a + 1.6, y + 114 - h, y + 112, z0, z1, acero)
            for q in (y + 113 - h, y + 111): caja(objs, a - 0.9, a + 2.5, q, q + 2.4, z0, z1, acero)
        for k in range(3):                                                  # martillos
            a = w + 7 + k * 10
            caja(objs, a, a + 1.6, y + 78, y + 87, z0, z1, (madera, mango, madera)[k]); caja(objs, a - 3, a + 4, y + 86, y + 89.4, z0 - 1, z1 + 1, acero)
        for q in range(2):                                                  # serruchos
            for k in range(7): caja(objs, w + 38 + k * 2, w + 40 + k * 2, y + 78 + q * 13 + k * 0.3, y + 84 + q * 13 - k * 0.3, z0, z0 + 1.4, acero)
            caja(objs, w + 52, w + 58, y + 77 + q * 13, y + 85 + q * 13, z0, z1, madera); caja(objs, w + 54, w + 56, y + 79 + q * 13, y + 83 + q * 13, z1, z1 + 0.5, negro)
        for k in range(8):                                                  # destornilladores
            a = w + 5 + k * 4; caja(objs, a, a + 0.9, y + 58, y + 64, z0, z0 + 1.4, acero); caja(objs, a - 0.6, a + 1.6, y + 64, y + 68, z0, z1, (mango, negro)[k % 2])
        caja(objs, w + 40, w + 58, y + 59, y + 62, z0, z1 + 1, M.liso((0.62, 0.40, 0.05), brillo=0.5)); caja(objs, w + 47, w + 51, y + 59.6, y + 61.4, z1 + 1, z1 + 1.5, M.liso((0.10, 0.30, 0.10)))      # nivel
    # el mostrador de abajo: cajonera de acero con tapa de madera, y cajas de tornillos
    caja(objs, x, x + 128, y, y + 30, ZF, ZF + 24, M.liso((0.30, 0.016, 0.008), brillo=0.3))
    for q in range(4):
        for r in range(3):
            caja(objs, x + 2 + q * 32, x + 30 + q * 32, y + 3 + r * 9, y + 10.5 + r * 9, ZF + 24, ZF + 25, mats[4]); caja(objs, x + 10 + q * 32, x + 22 + q * 32, y + 7 + r * 9, y + 8.6 + r * 9, ZF + 25, ZF + 27, acero)
    caja(objs, x, x + 128, y + 30, y + 34, ZF, ZF + 28, madera)
    for k, w in enumerate((14, 10, 18, 12)): caja(objs, x + 8 + k * 30, x + 8 + k * 30 + w, y + 34, y + 40 + k % 3 * 2, ZF + 8, ZF + 20, (mango, acero, mats[4], mango)[k])


def volcado(objs, a, b, y, mats, seed):
    """Una viga de estante caída con su tarima: se pisa la cara de arriba, en y. La sostienen postes doblados."""
    poste, viga, cart, lata, rojo = mats
    caja(objs, a, b, y - 3, y, -44, 6, M.metal((0.40, 0.40, 0.38), panel=16, seed=630, brillo=0.7, oxido=0.2))
    caja(objs, a, b, y - 8, y - 3, 1, 5, poste); caja(objs, a, b, y - 8, y - 3, -44, -40, poste)
    for x in range(a + 5, b - 3, 8): caja(objs, x, x + 2, y - 6.5, y - 4.5, 5, 5.5, M.liso((0.04, 0.03, 0.03)))
    for s, x in ((1, a + 2), (-1, b - 6)):                                  # postes: bajan torcidos, por detrás de SERA
        n = int((y - PISO) // 4)
        for k in range(n): q = x + s * 7 * np.sin(k / n * 3.1); caja(objs, q, q + 4, PISO + k * 4, PISO + (k + 1) * 4, -40, -35, poste)


def tubo(objs, x, encendido=True):
    """Lámpara de galpón: campana de chapa colgada, con su foco."""
    neg = M.metal((0.10, 0.11, 0.11), 999, seed=640, brillo=0.8)
    caja(objs, x - 0.7, x + 0.7, PISO + 158, PISO + 180, -31, -29.6, neg)
    for k in range(5): objs.append(T.Cilindro(x, -30, 3 + k * 2.4, PISO + 158 - k * 2, PISO + 160 - k * 2, neg))
    objs.append(T.Cilindro(x, -30, 10.5, PISO + 148.5, PISO + 150, M.emisor((1.35, 1.10, 0.72), 1.0 if encendido else 0.05)))


LAMPARAS = ((128, 1), (256, 1), (408, 1), (536, 0), (664, 1), (792, 1), (920, 0), (1048, 1), (1224, 1), (1480, 0))


def escena():
    objs, luces = [], []
    negro = M.liso((0.025, 0.024, 0.024), brillo=0.3)
    acero = M.metal((0.40, 0.41, 0.42), panel=999, seed=601, brillo=1.4)
    poste = per(M.metal(NARANJA, panel=999, seed=602, brillo=0.5, oxido=0.22), 128)
    viga = per(M.metal((0.22, 0.23, 0.24), panel=999, seed=603, brillo=0.6), 128)
    mango = M.liso((0.48, 0.035, 0.012), brillo=0.7); amar = M.liso((0.72, 0.47, 0.05), brillo=0.5)
    def veta(p, n, u, v):
        q = ruido.fbm((u % 128) / 28, (v + p[:, 2]) / 2.2, 4, 604)
        return np.array([0.44, 0.28, 0.14])[None] * (0.55 + 0.85 * q)[:, None]
    madera = T.Material(veta, brillo=0.2)
    mats = (poste, viga, [cartones(k) for k in range(3)], M.metal((0.44, 0.45, 0.44), 999, seed=605, brillo=1.3), mango)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.78, 0.52, 0.05]), np.array([0.04, 0.04, 0.04])) * (0.7 + 0.5 * ruido.fbm((u % 64) / 6, v / 6, 3, 606))[:, None], brillo=0.2)
    muro = per(M.concreto((0.31, 0.30, 0.28), seed=607), 128)
    # piso de concreto pulido, con juntas y la raya amarilla del pasillo
    def suelo(p, n, u, v):
        z = p[:, 2]; g = 0.62 + 0.62 * ruido.fbm((u % 128) / 19, z / 13, 4, 608)
        c = np.array([0.30, 0.295, 0.28])[None] * g[:, None]
        c = np.where((ruido.fbm((u % 128) / 9, z / 7, 3, 609) > 0.63)[:, None], c * 0.62, c)
        c = np.where(((z > -14) & (z < -8) & (ruido.fbm((u % 128) / 5, z / 3, 2, 611) < 0.6))[:, None], np.array([0.62, 0.42, 0.06]) * g[:, None], c)
        return np.where(((u % 64) < 0.9)[:, None], c * 0.4, c)
    caja(objs, -40, W + 40, -30, PISO, -120, 40, T.Material(suelo, brillo=0.6, dureza=45, reflejo=0.14))
    # viga del techo, con sus tirantes, por delante
    caja(objs, -40, W + 40, PISO + 178, 260, -40, 6, per(M.metal((0.19, 0.20, 0.21), panel=32, seed=612, brillo=0.6), 128))
    caja(objs, -40, W + 40, PISO + 176, PISO + 178.5, -44, 8, viga)
    for x, on in LAMPARAS:
        tubo(objs, x, on)
        if on: luces.append(T.Luz((1.25, 0.98, 0.66), pos=(x, PISO + 140, 14), radio=74, corte=170))
    # --- entrada y tableros
    caja(objs, -40, 64, PISO, 240, ZF - 8, ZF, muro); caja(objs, -40, 40, PISO, PISO + 80, ZF, ZF + 0.8, M.liso((0.015, 0.014, 0.014)))
    caja(objs, 38, 44, PISO, PISO + 84, ZF, ZF + 12, viga); caja(objs, -40, 44, PISO + 80, PISO + 86, ZF, ZF + 12, viga); caja(objs, -40, 16, PISO + 80, 240, ZF, 6, muro)
    a, b = TABLEROS
    for x in range(a, b, 128): herramientas(objs, x, PISO, (acero, mango, madera, negro, M.liso((0.36, 0.022, 0.010), brillo=0.4)))
    caja(objs, a, b, PISO + 34, PISO + 40, ZF, ZF + 1, muro)
    caja(objs, a, a + 96, PISO + 130, PISO + 150, ZF, ZF + 5, viga); letrero(objs, "FERRETERIA", a + 48, PISO + 136, ZF + 5, (1.5, 0.55, 0.15))
    luces.append(T.Luz((0.42, 0.15, 0.04), pos=(a + 48, PISO + 138, -30), radio=26, sombra=False, corte=80))
    caja(objs, b, b + 8, PISO, PISO + 150, ZF, ZF + 16, muro)
    # --- pasillo de estantes, y lo volcado
    for k, x in enumerate(ESTANTES): estante(objs, x, PISO, mats, (650, 651)[k % 2])
    for a, b, h in REPISAS: volcado(objs, a, b, PISO + h, mats, a)
    for a, b, h in CAJAS:
        caja(objs, a, b, PISO, PISO + h, -44, 4, mats[2][1]); caja(objs, a + 14, a + 18, PISO, PISO + h + 0.4, -44.4, 4.4, M.liso((0.58, 0.50, 0.34), brillo=0.4)); caja(objs, a, b, PISO + h / 2 - 0.6, PISO + h / 2 + 0.6, 4, 4.3, negro)
    rng = np.random.default_rng(652)
    for x in (438, 468, 560, 590, 628, 706, 740):                           # cajas y latas por el piso, detrás de SERA
        w, h = int(rng.integers(10, 20)), int(rng.integers(7, 15)); caja(objs, x, x + w, PISO, PISO + h, -50, -36, mats[2][int(rng.integers(3))])
        objs.append(T.Cilindro(x + w + 5, -42, 3.4, PISO, PISO + 8, mats[3 + x % 2]))
    # --- taller: tablones de pie, la sierra de banco y su cable
    a = 864
    caja(objs, a, 1136, PISO, PISO + 4, ZF, ZF + 26, viga); caja(objs, a, 1136, PISO + 96, PISO + 100, ZF + 14, ZF + 18, poste)
    for x in range(a, 1137, 68): caja(objs, x - 2, x + 3, PISO, PISO + 134, ZF, ZF + 5, poste)
    rng = np.random.default_rng(653)
    for q in range(2):
        for k in range(16):
            h = (118, 124, 110, 128, 121, 114, 126, 119)[k % 8]; x = a + 4 + q * 136 + k * 8
            tono = (1.0, 0.82, 1.12, 0.7)[k % 4]
            caja(objs, x, x + 7.4, PISO + 4, PISO + h, ZF + 5, ZF + 9 + k % 3 * 2, T.Material(lambda p, n, u, v, t=tono, s=k: veta(p, n, v * 1.0 + s * 9, u * 1.0) * t, brillo=0.15))
    a, b, h = SIERRA
    chapa = M.metal((0.30, 0.34, 0.31), panel=999, seed=654, brillo=1.0, oxido=0.12)
    caja(objs, a, b, PISO + h - 4, PISO + h, -46, 6, acero); caja(objs, a + 4, b - 4, PISO + 6, PISO + h - 4, -42, 0, chapa); caja(objs, a + 6, b - 6, PISO, PISO + 6, -40, -4, negro)
    caja(objs, a + 10, a + 24, PISO + 12, PISO + 22, 0, 1.5, negro); caja(objs, a + 13, a + 17, PISO + 15, PISO + 19, 1.5, 3, M.emisor((1.6, 0.14, 0.05), 0.9)); caja(objs, a + 19, a + 22, PISO + 15, PISO + 19, 1.5, 3, M.liso((0.05, 0.25, 0.08)))
    caja(objs, b - 34, b - 8, PISO + 11, PISO + 23, 0, 0.6, raya)
    for k in range(-11, 12): caja(objs, 1016 + k, 1017 + k, PISO + h, PISO + h + max(1, np.sqrt(max(0, 132 - k * k)) + (k % 3) * 0.9), -26, -24.6, acero)      # el disco
    caja(objs, a + 2, b - 2, PISO + h, PISO + h + 5, -42, -39, amar)
    a, b = CABLE
    caja(objs, a - 4, b + 14, PISO, PISO + 0.6, -34, -30, negro); caja(objs, a, b, PISO, PISO + 1.6, -10, -6, negro)
    for x in range(a, b - 4, 12): caja(objs, x + 3, x + 8, PISO + 1, PISO + 3, -10.5, -5.5, M.emisor((1.5, 0.75, 0.2), 0.8))
    luces.append(T.Luz((0.55, 0.28, 0.08), pos=((a + b) / 2, PISO + 12, 0), radio=18, sombra=False, corte=60))
    # --- el banco del fondo: aquí está la Barrida
    caja(objs, 1136, 1328, PISO, PISO + 134, ZF - 6, ZF, muro); caja(objs, 1136, 1144, PISO, PISO + 150, ZF, ZF + 16, muro)
    caja(objs, 1160, 1288, PISO + 60, PISO + 108, ZF, ZF + 1, M.liso((0.05, 0.10, 0.17), brillo=0.4))                       # un plano azul de las piernas
    def plano(p, n, u, v):
        i, j = u - 1160, v - PISO - 60; c = np.broadcast_to(np.array([0.045, 0.12, 0.24]), (len(u), 3)).copy()
        c = np.where((((i % 8) < 0.7) | ((j % 8) < 0.7))[:, None], np.array([0.07, 0.18, 0.32]), c)
        lin = np.zeros(len(u), bool)
        for x0, y0, x1, y1, g in ((20, 38, 44, 30, 3), (44, 30, 78, 12, 2.6), (78, 12, 92, 10, 2.6), (44, 30, 30, 10, 2.4), (30, 10, 40, 8, 2.4)):
            dx, dy = x1 - x0, y1 - y0; t = np.clip(((i - x0) * dx + (j - y0) * dy) / (dx * dx + dy * dy), 0, 1)
            d = np.hypot(i - x0 - t * dx, j - y0 - t * dy); lin |= (d < g) & (d > g - 1.2)
        lin |= (i > 100) & (i < 120) & ((j % 7) < 1.4) & (j > 8) & (j < 38)
        return np.where(lin[:, None], np.array([0.50, 0.66, 0.74]), c)
    caja(objs, 1162, 1286, PISO + 62, PISO + 106, ZF + 1, ZF + 1.5, T.Material(plano))
    a, b, h = BANCO
    caja(objs, a, b, PISO + h - 4, PISO + h, -44, 6, madera)
    for x in (a + 3, b - 9): caja(objs, x, x + 6, PISO, PISO + h - 4, -4, 2, viga)
    caja(objs, a + 6, b - 6, PISO + 6, PISO + 8, -40, 0, viga); caja(objs, a + 14, a + 34, PISO + 8, PISO + 17, -30, -8, mats[4]); caja(objs, a + 42, a + 60, PISO + 8, PISO + 15, -30, -8, mats[3])
    caja(objs, a + 2, a + 12, PISO + h, PISO + h + 9, -40, -30, acero); caja(objs, a + 4, a + 18, PISO + h + 9, PISO + h + 13, -39, -31, acero)       # la prensa
    # --- el estante caído: tapa el paso menos 32 px
    a, b, h = CAIDO; y = PISO + h
    caja(objs, a, b, y, y + 5, -120, 6, raya); caja(objs, a, b, y + 5, 240, -120, -30, M.liso((0.02, 0.018, 0.018)))
    for i, q in enumerate((y + 5, y + 41, y + 77, y + 113)):
        caja(objs, a, b, q, q + 5, 0, 5, poste); caja(objs, a, b, q + 3, q + 5, -34, 0, viga)
        if i == 3: continue
        x = a + 6; rng = np.random.default_rng(660 + i)
        while x < b - 14:
            w = int(rng.integers(14, 26)); w = min(w, b - 6 - x); hh = int(rng.integers(18, 31))
            caja(objs, x, x + w, q + 5, q + 5 + hh, -26, -3, mats[2][int(rng.integers(3))]); caja(objs, x + w / 2 - 1.5, x + w / 2 + 1.5, q + 5, q + 5.3 + hh, -26.4, -2.6, M.liso((0.58, 0.50, 0.34), brillo=0.4)); x += w + 1
    for x in (a, b - 6): caja(objs, x, x + 6, y, 240, 0, 6, poste)
    caja(objs, a, b, PISO, y, -52, -50, M.liso((0.035, 0.032, 0.03)))
    luces.append(T.Luz((0.60, 0.44, 0.24), pos=((a + b) / 2, PISO + 20, 10), radio=26, sombra=False, corte=80))
    # --- la salida de emergencia
    caja(objs, CAIDO[1], W + 40, PISO, 240, ZF - 8, ZF, muro)
    caja(objs, CAIDO[1], W + 40, PISO, PISO + 34, ZF, ZF + 0.8, per(M.yeso((0.44, 0.31, 0.07), 0.6, seed=661), 64))
    for q in (0, 1): caja(objs, 1440 + q * 26, 1462 + q * 26, PISO + 46, PISO + 96, ZF, ZF + 10, M.liso((0.36, 0.022, 0.010) if q else (0.26, 0.27, 0.27), brillo=0.4))      # extintor y tablero
    caja(objs, 1470, 1484, PISO + 52, PISO + 88, ZF + 10, ZF + 11, negro); objs.append(T.Cilindro(1477, ZF + 14, 4.5, PISO + 54, PISO + 78, mango)); objs.append(T.Cilindro(1477, ZF + 14, 2, PISO + 78, PISO + 84, acero))
    for q in range(3): caja(objs, 1444, 1458, PISO + 54 + q * 12, PISO + 62 + q * 12, ZF + 10, ZF + 11, viga)
    caja(objs, 1456, 1462, PISO + 100, PISO + 176, ZF, ZF + 5, acero); caja(objs, 1444, 1448, PISO + 96, PISO + 176, ZF, ZF + 4, viga)
    caja(objs, SALIDA, 1600, PISO + 96, PISO + 112, ZF, ZF + 5, viga); letrero(objs, "SALIDA", 1552, PISO + 100, ZF + 5, (0.35, 1.5, 0.55))
    luces.append(T.Luz((0.12, 0.55, 0.20), pos=(1552, PISO + 96, -30), radio=36, sombra=False, corte=120))
    caja(objs, 1562, W + 40, PISO, PISO + 80, ZF, ZF + 0.9, M.liso((0.015, 0.016, 0.016))); caja(objs, 1556, 1562, PISO, PISO + 84, ZF, ZF + 12, raya); caja(objs, 1556, W + 40, PISO + 80, PISO + 86, ZF, ZF + 12, raya)
    caja(objs, W - 16, W + 40, PISO + 80, 240, ZF, 6, muro)
    luces.append(T.Luz((0.85, 0.68, 0.48), pos=(1500, PISO + 120, 24), radio=70, corte=150))
    ls = [T.Luz((0.40, 0.375, 0.34), dir=(0.0, -0.52, -0.85))]
    return T.Escena(objs, ls + luces, ambiente=(0.055, 0.052, 0.05), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.55, sat=1.12), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: el resto del galpón, en tres capas que se repiten cada 128 o 256 px ---
CAPAS = ((0, 80), (80, 136), (136, 256))
FOCO = (40, 48, 32)                             # fila, columna y ancho de las lámparas lejanas
PULSO = (1, 1, .25, 1, .1, .1, .7, 1)           # la que falla


def capas():
    b = np.zeros((256, 512, 3))
    gris = M.metal((0.30, 0.31, 0.34), 999, seed=670, brillo=0.6)
    # el techo: cerchas de acero y chapa acanalada, 128x80; escala 1:2
    objs = []
    chapa = T.Material(lambda p, n, u, v: np.array([0.17, 0.18, 0.21])[None] * (0.6 + 0.5 * (np.abs((u % 16) - 8) / 8) + 0.35 * (ruido.fbm((u % 256) / 30, v / 20, 3, 671) - 0.5))[:, None])
    caja(objs, -300, 600, -40, 200, -90, -80, chapa)
    for y in (150, 96): caja(objs, -300, 600, y, y + 7, -10, 0, gris)
    for x in range(-256, 512, 64):
        caja(objs, x, x + 5, 96, 150, -10, -1, gris)
        for k in range(12): caja(objs, x + 5 + k * 4.9, x + 11 + k * 4.9, 100 + (k if (x // 64) % 2 else 11 - k) * 4.2, 106 + (k if (x // 64) % 2 else 11 - k) * 4.2, -8, -3, gris)
    for x in range(-256, 512, 256):
        for q in (100, 156): caja(objs, x + q, x + q + 2, 80, 98, 0, 2, gris)
        caja(objs, x + 94, x + 162, 70, 82, -6, 8, gris)
    luz = [T.Luz((0.75, 0.72, 0.70), dir=(0.3, -0.5, -0.8)), T.Luz((0.5, 0.38, 0.24), dir=(-0.2, 0.7, -0.6))]
    t = T.tono(vista(T.Escena(objs, luz, ambiente=(0.10, 0.10, 0.12), ao=(4, 20), ao_fija=True), 128, 80, 0, 0, 2, 2, inclina=0.0, ss=2), 0.62, contraste=0.4)
    f, c, w = FOCO; tub = np.zeros((8, w, 3)); tub[:] = t[f:f + 8, c:c + w]
    tub[3:6, 1:-1] = (1.0, 0.86, 0.60); tub[2, 2:-2] = tub[6, 2:-2] = (0.62, 0.42, 0.22)
    t[f:f + 8, c:c + w] = tub; b[0:80] = np.tile(t, (1, 4, 1))
    # estantes del fondo (a media escala, 128 px) y pasillo de en medio (256 px)
    for (y0, y1), k, per_, osc, seed in ((CAPAS[1], 2.0, 128, 0.42, 680), (CAPAS[2], 1.45, 256, 0.55, 690)):
        objs = []; an = int(per_ * k); alto = 64 if y0 == 136 else y1 - y0
        nar = M.metal((0.55, 0.23, 0.06), 999, seed=672, brillo=0.3); mats = (nar, gris, [cartones(q) for q in range(3)], M.liso((0.36, 0.38, 0.40), brillo=0.6), M.liso((0.45, 0.10, 0.05), brillo=0.4))
        caja(objs, -600, 1200, -40, 260, -90, -80, M.liso((0.05, 0.05, 0.06)))
        n = 2 if per_ == 128 else 3
        for r in range(-1, 2):
            for q in range(n): estante(objs, r * an + q * an / n + 3, -16 if per_ == 128 else -34, mats, seed + q, z=-60, dx=int(an / n) - 6)
        im = T.tono(vista(T.Escena(objs, [T.Luz((0.95, 0.86, 0.74), dir=(0.25, -0.55, -0.8))], ambiente=(0.08, 0.08, 0.10), ao=(4, 20), ao_fija=True), per_, alto, 0, 0, k, k, inclina=0.0, ss=3), osc, contraste=0.35)
        b[y0:y0 + alto] = np.tile(im, (1, 512 // per_, 1))
    b[200:] = b[196:200].mean((0, 1))
    pulso = np.array([tub * np.where((tub.max(-1, keepdims=True) > 0.6), 0.25 + 0.75 * q, 1) for q in PULSO])
    return [np.clip(b, 0, 1), np.clip(pulso, 0, 1)]


BANDAS = [(0, 80, 28, 0), (80, 136, 60, 0), (136, 256, 104, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "321", "432", "543", "654", "300", "410", "520", "631", "740")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    import atrio
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_ferreteria_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, pulso = (z[n] for n in z.files)
    s = Sala("FERRETERIA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, B.PAL_FRIA)]
    s.bandas = BANDAS
    s.anim, s.anim_cada = [(pulso, [(FOCO[0] // 8, (FOCO[1] + 128) // 8)])], atrio.CADA
    s.fondo_max = 170
    s.img, s.al = im, al
    s.kit_max = 700
    s.nitido = [(64, 160, 40, 72), (1160, 1288, 88, 144), (1504, 1600, 80, 112), (SIERRA[0], SIERRA[1], 152, 200), (BANCO[0], BANCO[1], 160, 200), (1440, 1488, 96, 152), (CAIDO[0], CAIDO[1], 160, 176), (1552, 1568, 112, 200)]
    s.fija = np.zeros((H // 8, W // 8), int)    # todo con la primera paleta, menos lo frío: el plano, el letrero de la salida y las lámparas
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    libre(1160, 1288, 88, 128, 1); libre(1504, 1600, 72, 128); libre(64, 1328, 24, 56)
    s.humo = dict(zonas=((336, 1), (864, 3), (1328, 1), (W + 1, 2)), y0=26, y1=70, bocas=[(x, 46) for x in (352, 480, 608, 736)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    # colisión
    y = lambda alto: (SUELO - alto) / 16
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y(y1), x1 / 16, y(y0), v)
    s.solido(0, 0, W / 16, 1.5); s.solido(0, y(0), W / 16, H / 16)
    pon(0, 16, 80, 200); pon(W - 16, W, 80, 200)
    for a, b, h in CAJAS + (SIERRA, BANCO): pon(a, b, 0, h)
    for a, b, h in REPISAS: pon(a, b, h - 8, h)
    pon(CAIDO[0], CAIDO[1], CAIDO[2], 200)
    s.puertas = [dict(lado="izq", r0=15, r1=24, c0=0, c1=1), dict(lado="der", r0=15, r1=24, c0=W // 8 - 2, c1=W // 8 - 1)]
    s.como = "ferreteria"
    s.inicio = (60, SUELO)
    s.lugares = [("ENTRADA", 60, SUELO), ("SIERRA", 880, SUELO), ("BANCO", 1160, SUELO), ("SALIDA", 1450, SUELO)]
    s.cosas = [("COSA_BARRIDA", 0, 1224, SUELO - BANCO[2]), ("COSA_ROEDOR", 0, 260, SUELO), ("COSA_ROEDOR", 0, 600, SUELO - 104), ("COSA_ROEDOR", 0, 600, SUELO),
               ("COSA_RASTREADOR", 0, 850, 84), ("COSA_MANIQUI", 0, 1110, SUELO), ("COSA_CABLE_PELADO", CABLE[1], CABLE[0], SUELO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 ferreteria.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0][:H], (1, 4, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :800], v[:, 800:]], 0)).resize((1600, 896), 0).save(sys.argv[1])
