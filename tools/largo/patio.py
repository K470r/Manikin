"""El patio de comidas en largo (sala 11): 3x2 pantallas a la escala de SERA, 32 px = 1 m. Al este del atrio.

Dos pisos de 7 m con locales a los lados y el vacío en medio, bajo el tragaluz roto. Detrás del vacío, el ventanal
entero deja ver la ciudad en la noche (plano B): cielo con humo, horizonte, edificios y azoteas, cada uno a su paso.

  0..352      locales; por la izquierda se va al atrio, arriba y abajo
  352..608    el vacío: la fuente seca, y las cerchas caídas del tragaluz por las que se sube y se cruza
  608..960    locales; arriba a la derecha, la ferretería; abajo, la reja de seguridad (pide la luz)

Todos los locales miden lo mismo y caen en múltiplos de 144 px: así comparten tiles y el arte cabe en la VRAM."""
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
from atrio_sala import letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402

W, H = 960, 448
F = (424, 200)                                  # y (px de la sala) del piso de abajo y del de arriba
VACIO = (352, 608)
LOCALES = (56, 200, 616, 760)                   # x de cada local, de 144 px
LETREROS = ("PIZZA", "TACOS", "HELADOS", "CAFE", "SUSHI", "BURGER", "POLLO", "JUGOS")
NEON = dict(PIZZA=(1.5, 0.35, 0.15), TACOS=(1.4, 1.0, 0.25), HELADOS=(1.4, 0.45, 0.9), CAFE=(1.5, 0.55, 0.2),
            SUSHI=(1.5, 0.30, 0.15), BURGER=(1.4, 1.0, 0.25), POLLO=(1.5, 0.55, 0.2), JUGOS=(0.4, 1.3, 0.5))
CERRADO = (1, 3, 4)                             # con la persiana abajo
FUENTE = (432, 528, 24)                         # x0, x1, alto
CERCHAS = ((368, 416, 72), (544, 592, 72), (440, 520, 144))      # x0, x1, alto sobre el piso de abajo
CHARCO = (224, 288)                             # el neón caído: la parte que quema
VERDE, CREMA = (0.11, 0.25, 0.18), (0.55, 0.50, 0.38)
AMARILLO = (0.85, 0.62, 0.08)


def caja(objs, a, b, y0, y1, z0, z1, mat): objs.append(T.Caja((a, y0, z0), (b, y1, z1), mat))


def azulejo():
    """Azulejo de metro crema de 16x8 con su zócalo verde, viejo. v se cuenta desde el piso de cada planta (224 px)."""
    def color(p, n, u, v):
        a = (v - 24) % 224
        f = np.floor(a / 8); w = u + (f % 2) * 8
        verde = (a < 40) | ((a >= 96) & (a < 104))
        r = ruido.valor(np.floor(w / 16) % 9, f, 501)
        c = np.where(verde[:, None], np.array(VERDE), np.array(CREMA)) * (0.80 + 0.32 * r)[:, None]
        s = ruido.fbm(u / 13, a / 38, 4, 502)
        c = c * (0.62 + 0.62 * s)[:, None]
        e = ((a % 8) > 6.6) | ((w % 16) < 1.0)
        luz = ((a % 8) > 5.4) & ~e
        c = np.where(luz[:, None], c * 1.28, c); c = np.where(e[:, None], c * 0.38, c)
        cae = r < 0.05
        c = np.where((cae & ~e)[:, None], np.array([0.17, 0.15, 0.13]), c)
        return np.where((a < 6)[:, None], np.array([0.05, 0.05, 0.05]), c)
    return per(T.Material(color, relieve=lambda u, v: ruido.fbm(u / 3, v / 3, 2, 503) * 0.3, escala_relieve=0.3, brillo=0.35, dureza=30), 144)


def acero(seed, k=1.0):
    """Inoxidable cepillado, con su reflejo a lo ancho y grasa."""
    def color(p, n, u, v):
        q = 0.75 + 0.45 * np.exp(-((((u % 48) - 17) / 9) ** 2)) + 0.12 * (ruido.valor(u * 0.4, v * 2.2, seed) - 0.5)
        m = (ruido.fbm(u / 9, v / 7, 4, seed + 1) * 1.7 - 0.75).clip(0, 1) * 0.6
        return np.array([0.34, 0.345, 0.33])[None] * (k * q * (1 - m))[:, None] + np.array([0.05, 0.035, 0.02])[None] * m[:, None]
    return per(T.Material(color, brillo=0.9, dureza=40), 144)


def local(objs, luces, x, y, nombre, cerrado, mats):
    """Un local de 144 px: pilares, mostrador de acero con bandejas, cocina al fondo, tablero de precios, toldo y letrero."""
    ac, acl, negro, toldo, persiana, baldosa = mats
    n = np.array(NEON[nombre])
    a, b = x + 8, x + 136
    caja(objs, a, b, y + 6, y + 120, ZF, ZF + 0.6, M.liso((0.035, 0.03, 0.03)))
    for q in (x, b): caja(objs, q, q + 8, y, y + 128, ZF, ZF + 22, acl)
    if cerrado:
        caja(objs, a, b, y + 34, y + 116, ZF + 4, ZF + 8, persiana)
        caja(objs, a, b, y + 34, y + 37, ZF + 8, ZF + 11, acl)
    else:
        # la cocina: azulejo oscuro, campana, repisa con frascos y ollas
        caja(objs, a, b, y + 34, y + 84, ZF + 0.6, ZF + 1, M.liso((0.12, 0.10, 0.075)))
        caja(objs, a + 36, b - 36, y + 66, y + 84, ZF + 1, ZF + 12, ac); caja(objs, a + 44, b - 44, y + 60, y + 66, ZF + 1, ZF + 9, ac)
        for s in (0, 1):
            p, q = (a + 4, a + 32) if not s else (b - 32, b - 4)
            caja(objs, p, q, y + 58, y + 60, ZF + 1, ZF + 9, acl)
            for k in range(4):
                h = (9, 6, 11, 7)[k]; xx = p + 3.5 + k * 7 if not s else q - 3.5 - k * 7
                objs.append(T.Cilindro(xx, ZF + 5, 2.5, y + 60, y + 60 + h, M.liso(((0.50, 0.13, 0.06), (0.52, 0.47, 0.35), (0.14, 0.30, 0.20), (0.55, 0.32, 0.10))[k], brillo=0.7)))
        for xx, r, h in ((a + 50, 6, 10), (b - 50, 6, 10)): objs.append(T.Cilindro(xx, ZF + 7, r, y + 40, y + 40 + h, ac))
        # tres tableros de precios con luz: foto del plato y renglones
        for k in range(3):
            p = a + 2 + k * 42
            caja(objs, p, p + 40, y + 88, y + 114, ZF + 1, ZF + 8, negro)
            def menu(q, m, u, v, p=p, k=k):
                i, j = u - p - 2, v - y - 90
                pl = np.hypot((i - 9) / 1.0, (j - 11) / 0.8)
                c = np.broadcast_to(np.array([0.60, 0.43, 0.20]), (len(u), 3)).copy() * (0.65 + 0.35 * np.exp(-((i - 18) / 16) ** 2))[:, None]
                c = np.where((pl < 8)[:, None], np.array([0.75, 0.70, 0.55]), c)
                c = np.where((pl < 5.6)[:, None], np.array([0.62, 0.16, 0.05]) * (0.6 + 0.8 * ruido.fbm(u / 2.5, v / 2.5, 3, 510))[:, None], c)
                ren = (i > 20) & (i < 34) & ((j % 5) < 2) & (j > 2) & (j < 20)
                return np.where(ren[:, None], np.array([0.10, 0.05, 0.03]), c)
            caja(objs, p + 2, p + 38, y + 90, y + 112, ZF + 8, ZF + 8.5, T.Material(lambda q, m, u, v: np.zeros((len(u), 3)), emision=menu))
        luces.append(T.Luz((1.00, 0.72, 0.40), pos=(x + 72, y + 92, ZF + 40), radio=44, sombra=False, corte=120))
    # mostrador: baldosa abajo, tapa de acero, vidrio de las bandejas y riel
    caja(objs, a, b, y, y + 30, ZF + 8, ZF + 26, baldosa); caja(objs, a, b, y, y + 5, ZF + 26, ZF + 26.6, negro)
    caja(objs, a - 1, b + 1, y + 30, y + 34, ZF + 6, ZF + 29, acl)
    if not cerrado:
        for q in (a + 12, b - 14): caja(objs, q, q + 2, y + 34, y + 50, ZF + 20, ZF + 22, acl)
        caja(objs, a + 10, b - 10, y + 49, y + 51, ZF + 14, ZF + 24, acl)
        for k in range(4): caja(objs, a + 17 + k * 24, a + 38 + k * 24, y + 34, y + 38, ZF + 12, ZF + 20, M.liso(((0.40, 0.16, 0.05), (0.42, 0.34, 0.16))[k in (1, 2)], brillo=0.5))
    # toldo a rayas, inclinado: escalones cortos hacia el frente
    for k in range(6): caja(objs, x + 2, x + 142, y + 116 + (5 - k) * 2.2, y + 119 + (5 - k) * 2.2, ZF + k * 4.6, ZF + (k + 1) * 4.6, toldo)
    for k in range(9): caja(objs, x + 2 + k * 16, min(x + 142, x + 16 + k * 16), y + 110, y + 117, ZF + 26, ZF + 27.6, toldo)
    # la viga del letrero
    caja(objs, x, x + 144, y + 132, y + 156, ZF, ZF + 5, acl)
    letrero(objs, nombre, x + 72, y + 140, ZF + 5, n if not cerrado else n * 0.45)
    if not cerrado: luces.append(T.Luz(n * 0.30, pos=(x + 72, y + 142, ZF + 26), radio=26, sombra=False, corte=80))


def mesa(objs, x, y, mats, caida=False):
    """Mesa redonda de 75 cm con dos bancos."""
    tapa, pata, asiento = mats
    if caida:                                    # volcada: el disco de canto y la pata acostada
        caja(objs, x - 2, x + 2, y, y + 30, -30, -4, tapa); caja(objs, x + 2, x + 24, y + 13, y + 16, -18, -15, pata); caja(objs, x + 22, x + 25, y + 4, y + 26, -26, -8, pata)
        caja(objs, x + 32, x + 44, y, y + 3, -26, -14, asiento); caja(objs, x + 44, x + 58, y + 4, y + 6, -21, -19, pata)
        return
    objs.append(T.Cilindro(x, -18, 15, y + 22, y + 24.5, tapa)); objs.append(T.Cilindro(x, -18, 1.8, y, y + 22, pata)); objs.append(T.Cilindro(x, -18, 7, y, y + 1.6, pata))
    for s in (-1, 1):
        objs.append(T.Cilindro(x + s * 25, -18, 6, y + 13, y + 15.5, asiento)); objs.append(T.Cilindro(x + s * 25, -18, 1.4, y, y + 13, pata)); objs.append(T.Cilindro(x + s * 25, -18, 4.5, y, y + 1.4, pata))


def cercha(objs, a, b, y, mat, canto):
    """Un tramo del armazón del tragaluz, colgado de sus cables: se pisa la cara de arriba, en y."""
    caja(objs, a, b, y - 3, y, -46, 6, canto)
    for z in (-44, 3): caja(objs, a, b, y - 15, y - 12.4, z, z + 2.4, mat); caja(objs, a, b, y - 5, y - 3, z, z + 2.4, mat)
    for x in range(a, b, 16):
        for k in range(6):
            for s in (0, 1): caja(objs, x + (k * 1.35 if not s else 16 - (k + 1) * 1.35), x + ((k + 1) * 1.35 + 0.7 if not s else 16 - k * 1.35 + 0.7), y - 12.4 + k * 1.5, y - 10.6 + k * 1.5, 3, 4.6, mat)
    for x in (a, b - 2): caja(objs, x, x + 2, y - 15, y, 2, 5.4, mat)
    for x in (a + 6, b - 7.4): caja(objs, x, x + 1.4, y, y + 70, -40, -38.6, M.liso((0.05, 0.05, 0.05)))


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.3)
    ac, acl = acero(520), acero(523, 1.15)
    marco = M.metal((0.17, 0.18, 0.19), panel=999, seed=104, brillo=0.9)
    hierro = M.metal((0.34, 0.20, 0.13), 999, seed=211, brillo=0.5)
    canto = per(M.concreto((0.34, 0.325, 0.29), seed=210), 48)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array(AMARILLO), np.array([0.05, 0.05, 0.05])), brillo=0.2)
    def toldo(p, n, u, v):
        k = np.floor((u - 2) / 16) % 2 == (LOCALES[0] // 16) % 2
        return np.where(k[:, None], np.array([0.52, 0.075, 0.045]), np.array([0.56, 0.50, 0.37])) * (0.72 + 0.5 * ruido.fbm((u % 48) / 6, v / 9, 3, 530))[:, None]
    toldo = T.Material(toldo, brillo=0.08)
    corta = per(M.metal((0.27, 0.28, 0.27), panel=999, seed=123, brillo=0.7, oxido=0.25), 48)
    persiana = T.Material(lambda p, n, u, v: corta.color(p, n, u, v) * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.35)
    def baldosa(p, n, u, v):
        i, j = u % 8, (v - 24) % 8; e = (i < 0.8) | (j < 0.8)
        q = (np.floor(u / 8) + np.floor((v - 24) / 8)) % 2
        c = np.where(q[:, None] > 0, np.array(VERDE) * 1.15, np.array(CREMA) * 0.85) * (0.65 + 0.6 * ruido.fbm((u % 48) / 7, v / 7, 3, 531))[:, None]
        return np.where(e[:, None], c * 0.4, c)
    baldosa = T.Material(baldosa, brillo=0.45, dureza=30)
    def damero(p, n, u, v):
        q = (np.floor(u / 16) + np.floor(p[:, 2] / 16)) % 2
        c = np.where(q[:, None] > 0, np.array([0.12, 0.23, 0.17]), np.array([0.44, 0.41, 0.32])) * (0.6 + 0.65 * ruido.fbm((u % 48) / 9, p[:, 2] / 9, 4, 532))[:, None]
        return np.where((((u % 16) < 0.7) | ((p[:, 2] % 16) < 0.9))[:, None], c * 0.4, c)
    piso = T.Material(damero, brillo=0.5, dureza=40, reflejo=0.16)
    mats = (ac, acl, negro, toldo, persiana, baldosa)
    muebles = (M.liso((0.52, 0.47, 0.35), brillo=0.6), M.metal((0.33, 0.34, 0.34), 999, seed=533, brillo=1.2), M.liso((0.46, 0.09, 0.05), brillo=0.7))
    par = azulejo(); v0, v1 = VACIO
    for k in range(2):
        y = H - F[k]; techo = y + (200 if k == 0 else 176)
        for a, b in ((-40, v0 - 8), (v1 + 8, W + 40)):
            caja(objs, a, b, y, techo, ZF - 8, ZF, par)
        # el piso: arriba, dos losas rotas hacia el vacío
        if k == 0: caja(objs, -40, W + 40, -30, 21, -120, 38, canto); caja(objs, -40, W + 40, 21, 24, -120, 40, piso)
        else:
            for a, b, s in ((-40, v0, 1), (v1, W + 40, -1)):
                caja(objs, a, b, y - 24, y - 3, -120, 6, canto); caja(objs, a, b, y - 3, y, -120, 8, piso)
                caja(objs, a, b, y - 20, y - 18.4, 6, 7, marco)
                rota(objs, v0 if s > 0 else v1, s, y - 24, y - 1, canto, hierro, 540 + s)
        # la viga del techo y sus plafones
        for a, b in ((-40, v0 - 8), (v1 + 8, W + 40)): caja(objs, a, b, techo - 6, techo + (0 if k == 0 else 40), ZF, 6, canto)
        for i, x in enumerate(LOCALES):
            caja(objs, x + 52, x + 92, techo - 7.4, techo - 6, -36, -4, M.emisor((1.0, 0.92, 0.74), 0.7 if i % 2 == k else 0.06))
            n = LETREROS[k * 4 + i]; local(objs, luces, x, y, n, k * 4 + i in CERRADO, mats)
            if i % 2 == k: luces.append(T.Luz((0.95, 0.86, 0.68), pos=(x + 72, techo - 18, 26), radio=80, corte=190))
        # columnas al borde del vacío, y baranda arriba
        for x, s in ((v0 - 12, 1), (v1 + 12, -1)):
            objs.append(T.Cilindro(x, -46, 8, y, techo, acl)); objs.append(T.Cilindro(x, -46, 10.5, y, y + 9, marco)); objs.append(T.Cilindro(x, -46, 10.5, techo - 16, techo - 6, marco))
        # el paso de cada lado: el muro se corta a 2,5 m
        for a, b, der in ((-40, 40, 0), (920, W + 40, 1)):
            if k == 0 and der: continue
            caja(objs, a, b, y, y + 80, ZF, ZF + 0.8, M.liso((0.018, 0.016, 0.018))); c = b if not der else a
            caja(objs, c - 3, c + 3, y, y + 84, ZF, ZF + 12, marco); caja(objs, a, b, y + 80, y + 86, ZF, ZF + 12, marco)
            caja(objs, a, 16 if not der else b, y + 80, techo, ZF, 6, canto) if not der else caja(objs, W - 16, b, y + 80, techo, ZF, 6, canto)
        # mesas frente a los locales, unas volcadas
        for i, (x, c) in enumerate((((128, 0), (680, 0), (832, 1)), ((126, 1), (272, 0), (688, 0), (832, 0)))[k]): mesa(objs, x, y, muebles, c)
    y = 24
    # la reja de seguridad del paso de abajo a la derecha, con su luz roja
    caja(objs, 920, W + 40, y, y + 80, ZF, ZF + 0.8, M.liso((0.02, 0.02, 0.022))); caja(objs, 944, W + 40, y, 224, ZF, 6, canto)
    for q in range(922, 944, 6): caja(objs, q, q + 2, y, y + 80, ZF + 14, ZF + 16, ac)
    for q in (y + 2, y + 40, y + 76): caja(objs, 918, 944, q, q + 3, ZF + 13, ZF + 17, ac)
    caja(objs, 912, 944, y + 80, y + 88, ZF, 2, raya); caja(objs, 926, 932, y + 90, y + 95, ZF, ZF + 8, M.emisor((1.8, 0.12, 0.06), 1.0))
    luces.append(T.Luz((0.8, 0.07, 0.04), pos=(928, y + 88, -16), radio=20, sombra=False, corte=70))
    # la fuente seca: taza de azulejo, monedas y su pilar
    a, b, h = FUENTE
    caja(objs, a, b, y, y + h - 4, -50, 4, baldosa); caja(objs, a - 3, b + 3, y + h - 4, y + h, -52, 6, M.marmol((0.44, 0.41, 0.33), (0.18, 0.16, 0.13), losa=32, seed=541, reflejo=0.0))
    objs.append(T.Cilindro(480, -36, 7, y + h, y + 60, acl)); objs.append(T.Cilindro(480, -36, 20, y + 46, y + 50, M.concreto((0.36, 0.34, 0.29), seed=542, grietas=False))); objs.append(T.Cilindro(480, -36, 11, y + 60, y + 63, acl))
    # el ventanal: muro bajo y marco de acero; la ciudad se ve por el plano B
    caja(objs, v0 - 8, v1 + 8, y, y + 14, ZF - 6, ZF, canto); caja(objs, v0 - 8, v1 + 8, y + 14, y + 17, ZF - 6, ZF + 5, marco)
    for x in range(v0 + 32, v1, 64): caja(objs, x - 2, x + 2, y + 14, H - 24, ZF - 4, ZF, marco)
    for q in (y + 86, y + 150, y + 214, y + 278, y + 342): caja(objs, v0 - 8, v1 + 8, q, q + 3, ZF - 4, ZF - 1, marco)
    # el tragaluz: la viga del borde y varillas torcidas
    for q in (0, 1): caja(objs, v0 - 8, v1 + 8, H - 30 + q * 14, H - 26 + q * 14, -50 + q * 22, -46 + q * 22, marco)
    for x in range(v0, v1 + 1, 32): caja(objs, x - 1.2, x + 1.2, H - 30 - (x * 7) % 23, H, -46, -44, marco)
    # cerchas caídas: de una cuelga el letrero del patio
    for a, b, h in CERCHAS: cercha(objs, a, b, y + h, marco, per(M.metal((0.30, 0.31, 0.30), panel=16, seed=543, brillo=0.8), 16))
    caja(objs, 444, 516, y + 100, y + 128, -44, -41, acl); letrero(objs, "COMIDAS", 480, y + 107, -41, (1.5, 0.55, 0.2))
    luces.append(T.Luz((0.45, 0.17, 0.06), pos=(480, y + 112, -20), radio=26, sombra=False, corte=90))
    # el neón caído sobre el charco
    a, b = CHARCO
    caja(objs, a - 8, b + 8, y - 0.5, y + 0.7, -50, 8, T.Material(lambda p, n, u, v: np.array([0.02, 0.05, 0.055])[None] + (ruido.fbm(u / 6, p[:, 2] / 4, 3, 544) > 0.56)[:, None] * np.array([0.08, 0.17, 0.18]), brillo=1.4, dureza=60, reflejo=0.5))
    caja(objs, a + 4, b - 4, y + 1, y + 15, -34, -28, negro); caja(objs, a + 8, b - 8, y + 4, y + 6, -28, -26.5, M.emisor((0.3, 1.1, 1.3), 0.9)); caja(objs, a + 8, a + 30, y + 9, y + 11, -28, -26.5, M.emisor((1.5, 0.35, 0.15), 0.8))
    for x, q in ((a + 12, 0), (b - 14, 3)): objs.append(T.Cilindro(x, -31, 0.9, y + 12, y + 96 + q, negro))
    luces.append(T.Luz((0.10, 0.42, 0.50), pos=((a + b) / 2, y + 16, -10), radio=24, sombra=False, corte=70))
    # cascotes al pie del vacío
    rng = np.random.default_rng(545)
    for _ in range(26):
        x = rng.choice((rng.uniform(356, 424), rng.uniform(536, 600))); w = rng.uniform(2, 9); z = rng.uniform(-48, -10)
        caja(objs, x, x + w, y, y + rng.uniform(1.5, 6), z, z + rng.uniform(3, 9), canto)
    ls = [T.Luz((0.40, 0.385, 0.345), dir=(0.0, -0.52, -0.85))]
    luces.append(T.Luz((0.32, 0.26, 0.46), pos=(480, 330, 60), radio=120, sombra=False, corte=260))      # la noche por el tragaluz
    return T.Escena(objs, ls + luces, ambiente=(0.052, 0.050, 0.048), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.55, sat=1.15), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: la ciudad en la noche, en cuatro capas; cada una ocupa sus filas y detrás lleva el color de la anterior ---
CAPAS = ((0, 88), (88, 128), (128, 184), (184, 256))
HORIZONTE = np.array([(0.13, 0.10, 0.27), (0.27, 0.17, 0.36), (0.16, 0.13, 0.27), (0.10, 0.10, 0.18)])


def _azoteas(w, h, seed, ancho, alto, base, detras, luz, vent):
    """Una fila de edificios de noche, con volumen: cara iluminada por el resplandor, ventanas, tanques y remates rotos."""
    y, x = np.mgrid[0:h, 0:w].astype(float); rng = np.random.default_rng(seed)
    c = np.broadcast_to(np.asarray(detras, float), (h, w, 3)).copy(); q = 0
    while q < w:
        a = int(rng.integers(*ancho)) // 8 * 8; a = min(a, w - q) if w - q - a >= 16 else w - q
        t = int(rng.integers(*alto)); u = x - q
        top = t + np.where(rng.random() < 0.5, (ruido.valor(np.floor(u / 4), 0 * u, seed + q) * 9).round(), 0)
        m = (u >= 0) & (u < a) & (y >= top)
        k = (0.70 + 0.55 * np.exp(-u / 5) - 0.28 * (u / a)) * (0.85 + 0.35 * ruido.fbm(u / 7, y / 9, 3, seed + q))
        k = np.where(y < top + 1.6, k * 1.7, k)
        col = np.asarray(base)[None, None] * k[..., None]
        i, j = np.floor(u / vent), np.floor((y - t) / (vent + 2))
        v = ((u % vent) > 1.2) & ((u % vent) < vent - 1) & (((y - t) % (vent + 2)) > 2.5) & (((y - t) % (vent + 2)) < vent) & (y > top + 3)
        r = ruido.valor(i, j, seed + 3 + q)
        col = np.where(v[..., None], col * 0.42, col); col = np.where((v & (r < luz))[..., None], np.array([0.95, 0.60, 0.25]), col)
        c = np.where(m[..., None], col, c)
        if a >= 24 and rng.random() < 0.6:       # el tanque de agua o la antena
            z = q + int(rng.integers(4, a - 12)); tq = (x >= z) & (x < z + 9) & (y >= t - 9) & (y < t - 2)
            c = np.where((tq & (y < top))[..., None], np.asarray(base) * (1.4 - (x - z) / 9)[..., None], c)
            c = np.where((((x == z + 1) | (x == z + 7)) & (y >= t - 2) & (y < top))[..., None], np.asarray(base) * 0.5, c)
        q += a
    return c


def capas():
    """La imagen de 512x256 del plano B; cada capa se repite cada 128 px (los edificios cercanos, cada 256)."""
    b = np.zeros((256, 512, 3)); h0 = CAPAS[0][1]
    y, x = np.mgrid[0:h0, 0:128].astype(float); k = x / 128
    n = ruido.fbm(x / 24, y / 11, 4, 550) * (1 - k) + ruido.fbm((x - 128) / 24, y / 11, 4, 550) * k
    g = (y / h0)[..., None]
    c = np.array([0.045, 0.05, 0.13]) * (1 - g) + HORIZONTE[1] * g ** 1.6
    c = c + (n - 0.42).clip(0, 1)[..., None] * 1.7 * (np.array([0.24, 0.18, 0.34]) + g * np.array([0.34, 0.10, 0.10]))
    b[:h0] = np.tile(c, (1, 4, 1))
    for (y0, y1), s, an, al, base, tras, luz, v, p in (
            (CAPAS[1], 551, (16, 40), (6, 30), HORIZONTE[2] * 1.0, HORIZONTE[1], 0.02, 4, 128),
            (CAPAS[2], 560, (24, 56), (6, 34), (0.25, 0.23, 0.40), HORIZONTE[2] * 0.85, 0.10, 6, 256),
            (CAPAS[3], 571, (40, 80), (14, 40), (0.20, 0.22, 0.35), (0.16, 0.14, 0.27), 0.06, 8, 256)):
        b[y0:y1] = np.tile(_azoteas(p, y1 - y0, s, an, al, base, tras, luz, v), (1, 512 // p, 1))
    return [np.clip(b, 0, 1)]


BANDAS = [(0, 88, 10, 26), (88, 128, 24, 0), (128, 184, 52, 0), (184, 256, 92, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "211", "222", "333", "444", "443", "554", "765", "121", "132", "243", "410", "620", "641")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_patio_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo = (z[n] for n in z.files)
    s = Sala("PATIO", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, B.PAL_FRIA)]
    s.bandas, s.vfactor = BANDAS, 36            # al bajar un piso, la ciudad sube 31 px
    s.fondo_max = 170
    s.img, s.al = im, al
    s.kit_max = 700                             # sin hitos; deja sitio para tres clases de enemigos
    s.nitido = []
    for i, n in enumerate(LETREROS):            # los letreros
        a = int(LOCALES[i % 4] + 72 - len(n) * 4) // 8 * 8 - 8; y = F[i // 4] - 160
        s.nitido.append((a, a + len(n) * 8 + 16, y, y + 24))
    s.nitido += [(440, 520, F[0] - 144, F[0] - 96), (FUENTE[0], FUENTE[1], F[0] - 64, F[0]), (904, 944, F[0] - 104, F[0])]
    s.fija = np.zeros((H // 8, W // 8), int)    # muros y pisos, siempre la primera paleta
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    libre(CHARCO[0] - 8, CHARCO[1] + 8, F[0] - 24, F[0] + 8)
    libre(VACIO[0], VACIO[1], 0, F[0] - 24, 1); libre(432, 528, F[0] - 152, F[0] - 96); libre(456, 504, F[0] - 80, F[0], 0)
    for a, b, h in CERCHAS: libre(a, b, F[0] - h - 8, F[0] - h + 16, 0)
    s.humo = dict(zonas=((224, 2), (H + 1, 3)), y0=26, y1=78, bocas=[(400, 60), (480, 60), (560, 60), (400, 270), (480, 270), (560, 270)], alta=1)
    s.sombra = np.zeros((H // 8, W // 8), bool)
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, F[0], H); pon(0, 16, 0, H); pon(W - 16, W, 0, H)
    pon(0, VACIO[0], F[1], F[1] + 24); pon(VACIO[1], W, F[1], F[1] + 24)
    for a, b, h in CERCHAS: pon(a, b, F[0] - h, F[0] - h + 8)
    a, b, h = FUENTE; pon(a, b, F[0] - h, F[0])
    def lado(k, der):
        a = W - 16 if der else 0; pon(a, a + 16, F[k] - 80, F[k], 0)
        return dict(lado="der" if der else "izq", r0=F[k] // 8 - 10, r1=F[k] // 8 - 1, c0=a // 8, c1=a // 8 + 1)
    s.puertas = [lado(1, 0), lado(0, 0), lado(1, 1), lado(0, 1)]
    s.como = "patio"
    s.inicio = (60, F[1])
    s.lugares = [("ARRIBA", 60, F[1]), ("ABAJO", 60, F[0]), ("FUENTE", 400, F[0]), ("SEGURIDAD", 880, F[0])]
    # extra 2: el rastreador que llama a los roedores, y los roedores que esperan su llamada
    s.cosas = [("COSA_RASTREADOR", 2, 480, 290), ("COSA_MANIQUI", 0, 160, F[0]), ("COSA_MANIQUI", 0, 800, F[0]),
               ("COSA_ROEDOR", 2, 100, F[0]), ("COSA_ROEDOR", 2, 860, F[0]), ("COSA_CABLE_PELADO", CHARCO[1], CHARCO[0], F[0])]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 patio.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0], (2, 2, 1))[:H, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(v).resize((W * 2, H * 2), 0).save(sys.argv[1])
