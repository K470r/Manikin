"""La rampa del sótano en largo (sala 21): 2x1 pantallas a la escala de SERA, 32 px = 1 m.

Se cae por la compuerta del atrio a un descanso de concreto y se baja por la rampa de los carros, de verdad inclinada (1 en 5):
la línea por donde camina SERA es PEND, la misma que usa la física (Sala.ram_*). Al fondo, la persiana eléctrica del
estacionamiento. Por los vanos se ve el estacionamiento de al lado (plano B), a oscuras, con sus lámparas de sodio."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio import vista                            # noqa: E402
from atrio_sala import _letras, _texto, letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H, PISO = 640, 224, 24
SUELO, ALTO = H - PISO, 136                     # el piso de abajo y el descanso, en filas de la pantalla
PEND = (144, 464)                               # la rampa: de (144, 136) a (464, 200)
COMPUERTA = (72, 136)
VANOS = ((168, 272), (296, 400), (424, 528))    # entre columna y columna
CARRO = 268
SODIO = (1.30, 0.66, 0.20)


def linea(x):
    """Altura (hacia arriba) de lo que se pisa en x. La caja de SERA se apoya en su esquina: el dibujo va 8 px corrido."""
    return H - (ALTO + (np.clip(x, PEND[0] + 8, PEND[1] + 8) - PEND[0] - 8) / 5)


def carro(objs, x0, lado, vid, osc, cromo):
    """Un carro parado en la bajada, a tajadas de 2 px que siguen la rampa. 4,3 m; mira hacia abajo."""
    n = 138
    techo = lambda t: np.interp(t, (0, 2, 5, 22, 44, 82, 106, 132, 136, 138), (18, 25, 28, 30, 46, 46, 31, 27, 23, 16))
    for t in range(0, n, 2):
        x, y = x0 + t, float(linea(x0 + t + 1)); h = float(techo(t + 1))
        rueda = min(abs(t + 1 - 26), abs(t + 1 - 110)); bajo = 7.0 if rueda > 13 else 7 + np.sqrt(169 - rueda ** 2)
        cab = 24 < t < 104 and h > 31
        caja(objs, x, x + 2, y + bajo, y + min(h, 29), -56, -10, lado)
        if cab:
            pilar = t in (62, 64) or h < 35
            caja(objs, x, x + 2, y + 29, y + h - 3, -53, -14, lado if pilar else vid); caja(objs, x, x + 2, y + h - 3, y + h, -53, -13, lado)
        if t in (64, 98, 34): caja(objs, x, x + 1, y + 9, y + 29, -10, -9.6, osc)
        if t in (54, 88): caja(objs, x, x + 6, y + 24, y + 25.6, -10, -9, cromo)
        if bajo < 8: caja(objs, x, x + 2, y + 6, y + 9, -12, -9, osc)
    for q in (26, 110):
        for w in range(-10, 11):
            g = np.sqrt(110 - w * w); x = x0 + q + w; c = float(linea(x0 + q)) + 10.3 - w / 5 * 0
            caja(objs, x - 0.5, x + 0.5, c - g, c + g, -22, -11, osc)
            if abs(w) < 6: g = np.sqrt(36 - w * w); caja(objs, x - 0.5, x + 0.5, c - g, c + g, -11, -10.2, cromo if abs(w) % 3 else osc)


FAROS = (CARRO - 2, CARRO + 134)


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.3); marco = M.metal((0.24, 0.24, 0.25), 999, seed=2101, brillo=0.9)
    muro = M.concreto((0.40, 0.385, 0.36), seed=2102); canto = M.concreto((0.33, 0.325, 0.32), seed=2103, grietas=False)
    tubo = M.metal((0.42, 0.42, 0.43), 96, seed=2104, brillo=1.0, oxido=0.35); rojo = M.metal((0.46, 0.07, 0.05), 999, seed=2105, brillo=0.8)
    cromo = M.metal((0.55, 0.57, 0.60), 999, seed=2106, brillo=1.4)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.72, 0.48, 0.05]), np.array([0.045, 0.045, 0.045])) * (0.6 + 0.55 * ruido.fbm(u / 5, v / 5, 3, 2107))[:, None], brillo=0.15)
    # encofrado: el concreto a la vista, con las juntas de las tablas y los huecos de los pasadores
    def encofrado(p, n, u, v):
        k = 0.62 + 0.62 * ruido.fbm(u / 24, v / 20, 5, 2108); chor = ruido.fbm(u / 3.5, v / 60, 3, 2109)
        k = k * np.where(((u % 64) < 1.2) | ((v % 40) < 1.2), 0.5, 1.0) * (1 - 0.45 * (chor - 0.52).clip(0, 1) * 2)
        k = k * np.where(np.hypot((u % 32) - 16, (v % 40) - 20) < 1.7, 0.35, 1.0); return np.array([0.40, 0.385, 0.36])[None] * k[:, None]
    pared = T.Material(encofrado, relieve=lambda u, v: ruido.fbm(u / 2.5, v / 2.5, 3, 2110) * 1.1, escala_relieve=0.7)
    # la rampa: arriba, concreto ranurado con huellas de llanta y la flecha; la franja de seguridad está pintada en el piso, junto
    # al borde de acá: rayas de 44 px de fondo, acostadas con la perspectiva del suelo. De frente, el corte del concreto
    def suelo(p, n, u, v):
        x, z = p[:, 0], p[:, 2]; y = linea(x); arriba = n[:, 1] > 0.5; g = 0.6 + 0.65 * ruido.fbm(x / 13, z / 9 + p[:, 1] / 13, 4, 2111)
        bajando = (x > PEND[0] + 8) & (x < PEND[1] + 8)
        c = np.array([0.30, 0.295, 0.29])[None] * (g * np.where(bajando & ((x % 8) < 1.6), 0.55, 1.0) * np.where((np.abs(z + 20) < 4) | (np.abs(z + 46) < 4), 0.6, 1.0))[:, None]
        hondo = y - p[:, 1]; f = np.array([0.36, 0.35, 0.335])[None] * (0.6 + 0.6 * ruido.fbm(x / 22, p[:, 1] / 18, 5, 2112))[:, None]
        f = np.where((((x % 80) < 1.2) & (hondo > 9))[:, None], f * 0.45, f)
        am = np.where((((x + z * 0.6) % 40) < 20)[:, None], np.array([0.80, 0.53, 0.05]), np.array([0.05, 0.05, 0.05])) * (0.6 + 0.6 * ruido.fbm((x % 40) / 6, z / 8, 3, 2113))[:, None]
        c = np.where(((z > 20) & (z < 64))[:, None], am, c)
        for m, a, k in LETRAS: f = np.where((_texto(m, x - a, 58 - p[:, 1], k) * (ruido.fbm(x / 4, p[:, 1] / 4, 3, 2121) > 0.27) > 0.5)[:, None], np.array([0.62, 0.43, 0.09])[None] * (0.6 + 0.5 * ruido.fbm(x / 6, p[:, 1] / 6, 3, 2122))[:, None], f)
        f = np.where((hondo < 1.5)[:, None], f * 1.35, np.where((hondo < 4)[:, None], f * 0.6, f)); return np.where(arriba[:, None], c, f)
    LETRAS = ((_letras("S1"), 88, 3), (_letras(">"), 176, 3))
    piso = T.Material(suelo, brillo=0.12)
    caja(objs, -40, PEND[0] + 8, -30, H - ALTO, ZF - 20, 70, piso); caja(objs, PEND[1] + 8, W + 40, -30, PISO, ZF - 20, 70, piso)
    for x in range(PEND[0] + 8, PEND[1] + 8, 2): caja(objs, x, x + 2, -30, float(linea(x + 1)), ZF - 20, 70, piso)
    # techo con la compuerta del atrio: por ahí entra la luz de arriba
    a, b = COMPUERTA; t0, t1 = H - 24, H + 40
    for q, r in ((-40, a), (b, W + 40)): caja(objs, q, r, t0, t1, -40, 6, canto)
    caja(objs, a, b, t0 + 6, t1, -40, -34, canto)
    for q, r in ((a - 5, a), (b, b + 5)): caja(objs, q, r, t0 - 4, t0 + 4, -36, 8, raya)
    caja(objs, a - 5, b + 5, t0 - 4, t0 + 2, -40, -36, raya)
    rota(objs, a, 1, t0 + 4, H, canto, marco, 2114); rota(objs, b, -1, t0 + 4, H, canto, marco, 2115)
    luces.append(T.Luz((0.80, 0.78, 1.25), pos=((a + b) / 2, H + 30, -12), radio=120, corte=260))
    # vigas del techo, tubos y bandeja de cables
    for x in range(160, W, 128): caja(objs, x - 8, x + 24, t0 - 12, t0, ZF - 8, 0, canto)
    for y, r, z, m in ((t0 - 9, 3.6, ZF + 34, tubo), (t0 - 19, 2.4, ZF + 26, rojo)):
        for k in range(-3, 4):                   # caños: tiras que hacen el redondo
            g = np.sqrt(max(0.2, 1 - (k / 3.5) ** 2)) * r; caja(objs, COMPUERTA[1] + 12, W + 40, y + k * r / 3.5, y + (k + 1) * r / 3.5, z - g, z + g, m)
        for x in range(190, W, 64): caja(objs, x, x + 3, y - r - 1, t0, z - r - 1, z + r + 1, marco)
    # pared del descanso: el encofrado, la rejilla de calderas y sus tubos
    caja(objs, -40, 144, 60, t0 + 20, ZF - 8, ZF, pared); caja(objs, 552, W + 40, 0, t0 + 20, ZF - 8, ZF, pared)
    y = H - ALTO
    caja(objs, -40, 36, y, y + 80, ZF, ZF + 4, negro); caja(objs, 36, 42, y, y + 86, ZF, ZF + 14, marco); caja(objs, -40, 42, y + 80, y + 88, ZF, 6, raya); caja(objs, -40, 16, y + 88, t0, ZF, 6, canto)
    for q in range(4, 36, 6): caja(objs, q, q + 2, y, y + 80, ZF + 4, ZF + 6, cromo)
    for q in range(8, 80, 18): caja(objs, 0, 36, y + q, y + q + 2, ZF + 6, ZF + 8, marco)
    luces.append(T.Luz((0.95, 0.20, 0.06), pos=(14, y + 20, ZF + 16), radio=24, sombra=False, corte=70))
    letrero(objs, "CALDERAS", 52, y + 92, ZF + 1, (1.0, 0.62, 0.15))
    for q in (52, 60): caja(objs, q, q + 5, y, y + 84, ZF, ZF + 6, tubo); caja(objs, q - 1, q + 6, y + 30, y + 34, ZF, ZF + 7, marco)
    ex = 116; caja(objs, ex - 8, ex + 8, y + 26, y + 56, ZF, ZF + 3, M.liso((0.05, 0.05, 0.06))); objs.append(T.Cilindro(ex, ZF + 7, 4.4, y + 30, y + 48, rojo)); caja(objs, ex - 2, ex + 4, y + 48, y + 52, ZF + 5, ZF + 9, marco)
    # escombro de la compuerta en el descanso
    rng = np.random.default_rng(2116)
    for _ in range(26): q, w, z = rng.uniform(62, 142), rng.uniform(3, 9), rng.uniform(ZF + 10, -14); caja(objs, q, q + w, y, y + rng.uniform(1, 6), z, z + rng.uniform(4, 9), canto)
    # antepecho y columnas entre los vanos: el antepecho baja con la rampa
    for q in range(144, 552, 2):
        g = float(linea(q + 1)); caja(objs, q, q + 2, g, g + 28, ZF - 4, ZF + 2, muro); caja(objs, q, q + 2, g + 28, g + 31, ZF - 6, ZF + 4, canto)
        caja(objs, q, q + 2, g + 39, g + 41.4, ZF - 2, ZF, cromo)
        if q % 32 == 16: caja(objs, q, q + 2, g + 31, g + 41, ZF - 2, ZF, marco)
    for q in range(144, W + 40, 2): caja(objs, q, q + 2, t0 - 14, t0, ZF - 6, ZF + 2, muro)
    def rotulo(p, n, u, v, c0, base):
        k = (0.62 + 0.62 * ruido.fbm(u / 14, v / 22, 5, 2117)); c = np.array([0.42, 0.405, 0.38])[None] * k[:, None]; h = v - base
        am = np.where((((u + v) % 16) < 8)[:, None], np.array([0.74, 0.49, 0.05]), np.array([0.05, 0.05, 0.05])) * k[:, None]
        return np.where((h < 40)[:, None], am, np.where(((h > 60) & (h < 76))[:, None], np.array([0.10, 0.22, 0.44]) * k[:, None], c))
    for i, c0 in enumerate((144, 272, 400, 528)):
        g = float(linea(c0 + 24)); m = T.Material(lambda p, n, u, v, c0=c0, g=g: rotulo(p, n, u, v, c0, g))
        caja(objs, c0, c0 + 24, g - 6, t0, ZF, ZF + 18, m); caja(objs, c0 - 3, c0 + 27, t0 - 18, t0, ZF, ZF + 20, canto)
    # lámparas de sodio: una por vano; la del medio, colgando de un cable
    for i, (q, r) in enumerate(VANOS):
        m = (q + r) / 2; y1 = t0 - 22 if i != 1 else t0 - 28
        caja(objs, m - 17, m + 17, y1, y1 + 5, -34, -18, marco); caja(objs, m - 15, m + 15, y1 - 2, y1, -32, -20, M.emisor((1.7, 0.98, 0.36), 1.0))
        for w in (-12, 12): caja(objs, m + w, m + w + 1, y1 + 5, t0, -27, -26, negro)
        luces.append(T.Luz(np.array(SODIO) * (1.0 if i != 1 else 0.75), pos=(m, y1 - 6, -24), radio=62, corte=210))
    # el carro y sus faros, que alumbran la persiana
    pint = T.Material(lambda p, n, u, v: np.array([0.30, 0.40, 0.52])[None] * (0.72 + 0.5 * ruido.fbm(p[:, 0] / 16, p[:, 1] / 5, 4, 2118))[:, None], brillo=1.3, dureza=40)
    carro(objs, CARRO, pint, M.liso((0.035, 0.05, 0.075), brillo=1.4, dureza=60), negro, cromo)
    f = CARRO + 134; g = float(linea(f)); caja(objs, f, f + 5, g + 15, g + 22, -20, -9.4, M.emisor((1.9, 1.75, 1.3), 1.0)); caja(objs, CARRO - 1, CARRO + 4, float(linea(CARRO)) + 18, float(linea(CARRO)) + 25, -20, -9.4, M.emisor((1.7, 0.12, 0.06), 0.8))
    luces.append(T.Luz((1.05, 0.95, 0.66), pos=(f + 10, g + 20, -8), radio=90, corte=250))
    # abajo: el cajero del estacionamiento, la barrera levantada y la persiana
    k0 = 484
    caja(objs, k0, k0 + 20, PISO, PISO + 5, -44, -20, canto); caja(objs, k0 + 2, k0 + 18, PISO + 5, PISO + 42, -42, -22, M.metal((0.66, 0.42, 0.06), 999, seed=2119, brillo=0.9)); caja(objs, k0 + 5, k0 + 15, PISO + 27, PISO + 36, -22, -21.5, M.emisor((0.25, 0.85, 1.2), 0.9)); caja(objs, k0 + 6, k0 + 14, PISO + 15, PISO + 18, -22, -21.5, negro)
    caja(objs, k0 + 26, k0 + 36, PISO, PISO + 30, -40, -26, marco)
    franja = T.Material(lambda p, n, u, v: np.where(((v % 20) < 10)[:, None], np.array([0.62, 0.06, 0.05]), np.array([0.62, 0.60, 0.56])))
    caja(objs, k0 + 29, k0 + 33, PISO + 24, PISO + 124, -26, -23, franja)
    lama = T.Material(lambda p, n, u, v: np.array([0.40, 0.41, 0.43])[None] * (np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0)) * (0.7 + 0.5 * ruido.fbm(u / 18, v / 12, 4, 2120)))[:, None], brillo=0.5)
    p0 = 568
    caja(objs, p0 + 8, W + 40, PISO, PISO + 96, ZF, ZF + 6, lama); caja(objs, p0 + 8, W + 40, PISO, PISO + 6, ZF + 6, ZF + 9, raya)
    caja(objs, p0, p0 + 8, PISO, PISO + 112, ZF, ZF + 16, raya); caja(objs, p0, W + 40, PISO + 96, PISO + 112, ZF, ZF + 20, marco)
    caja(objs, W - 16, W + 40, PISO + 80, PISO + 88, ZF, 6, raya); caja(objs, W - 16, W + 40, PISO + 88, t0, ZF, 6, canto)
    caja(objs, p0 - 18, p0 - 4, PISO + 36, PISO + 60, ZF, ZF + 5, marco); caja(objs, p0 - 14, p0 - 8, PISO + 50, PISO + 56, ZF + 5, ZF + 6.4, M.emisor((1.9, 0.10, 0.06), 1.0)); caja(objs, p0 - 14, p0 - 8, PISO + 40, PISO + 46, ZF + 5, ZF + 6.4, M.liso((0.03, 0.10, 0.05)))
    luces.append(T.Luz((0.8, 0.05, 0.03), pos=(p0 - 11, PISO + 53, ZF + 14), radio=10, sombra=False, corte=34))
    letrero(objs, "SOTANO", 592, PISO + 122, ZF + 4, (0.45, 0.85, 1.5))
    ls = [T.Luz((0.20, 0.19, 0.22), dir=(0.12, -0.5, -0.85))]
    return T.Escena(objs, ls + luces, ambiente=(0.045, 0.043, 0.055), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.5, contraste=0.5, sat=1.12), a


def trazar(ss=2):
    n = 16
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: el estacionamiento de al lado, en cinco capas ---


def capas():
    """-> [fondo 512x256, cuadros de las luces del carro con alarma]"""
    b = np.zeros((256, 512, 3)); y, x = np.mgrid[0:256, 0:256].astype(float)
    def ciclo(ex, ey, seed):                     # ruido que se repite cada 256 px
        t = x / 256; return ruido.fbm(x / ex, y / ey, 4, seed) * (1 - t) + ruido.fbm((x - 256) / ex, y / ey, 4, seed) * t
    azul = np.array([0.035, 0.045, 0.085])
    # 0-56: humo bajo la losa, que corre solo
    h = (ciclo(26, 9, 2130) - 0.36).clip(0, 1)[..., None] * np.array([0.42, 0.34, 0.40]) * 1.5 + azul
    b[0:56] = np.tile(h[0:56], (1, 2, 1))
    conc = M.concreto((0.26, 0.27, 0.34), seed=2131, grietas=False); osc = M.liso((0.02, 0.025, 0.04)); met = M.metal((0.22, 0.26, 0.36), 999, seed=2132, brillo=0.7)
    def planta(ancho, alto, k, paso, lamparas, carros, col, exp):
        """Una fila del estacionamiento: losa, columnas cada paso, lámparas y carros de costado, repetida cada ancho px."""
        objs, luces = [], []; w = ancho * k
        caja(objs, -900, w + 900, -40, 0, -160, 30, per(conc, w)); caja(objs, -900, w + 900, 0, 260, -170, -160, per(M.concreto((0.30, 0.29, 0.34), seed=2135, grietas=False), w))
        caja(objs, -900, w + 900, alto * k - 8, alto * k, -160, 0, per(conc, w))
        for r in (-1, 0, 1):
            for q in range(int(w / paso)): c = r * w + q * paso + 10; caja(objs, c, c + col, 0, 260, -40, -12, conc); caja(objs, c, c + col, 0, 30, -12, -11, M.liso((0.36, 0.24, 0.03)))
            for q in lamparas: c = r * w + q; caja(objs, c - 16, c + 16, alto * k - 14, alto * k - 10, -30, -14, M.emisor((1.9, 1.0, 0.34), 1.0)); luces.append(T.Luz((1.5, 0.72, 0.20), pos=(c, alto * k - 24, -70), radio=90, sombra=False, corte=330))
            for q, tono in carros:
                c = r * w + q; m = M.metal(tono, 999, seed=2133, brillo=1.0)
                for t in range(0, 138, 3):
                    hh = float(np.interp(t, (0, 5, 22, 44, 82, 106, 132, 138), (18, 28, 30, 46, 46, 31, 27, 16))); caja(objs, c + t, c + t + 3, 7, min(29, hh), -56, -10, m)
                    if hh > 32: caja(objs, c + t, c + t + 3, 29, hh - 3, -52, -13, osc); caja(objs, c + t, c + t + 3, hh - 3, hh, -52, -12, m)
                for e in (26, 110):
                    for s in range(-10, 11, 2): g = np.sqrt(110 - s * s); caja(objs, c + e + s - 1, c + e + s + 1, 10 - g, 10 + g, -20, -9, osc)
        esc = T.Escena(objs, luces + [T.Luz((0.10, 0.13, 0.24), dir=(0.2, -0.6, -0.8))], ambiente=(0.03, 0.035, 0.06), ao=(3, 24), ao_fija=True)
        im = T.tono(vista(esc, ancho, alto, 0, 0, k, k, inclina=0.0, ss=2), exp, contraste=0.4, sat=1.1)
        fondo = np.abs(im).sum(-1) < 0.02; return np.where(fondo[..., None], azul, im)
    # 56-104 la fila de más atrás; 104-152 la de los carros; 152-256 el piso con los charcos de luz
    b[56:104] = np.tile(planta(128, 48, 3.4, 145, (90, 380), ((230, (0.42, 0.46, 0.60)),), 26, 0.55), (1, 4, 1))
    b[104:152] = np.tile(planta(256, 48, 2.0, 256, (150, 420), ((40, (0.50, 0.30, 0.28)), (300, (0.44, 0.52, 0.66))), 30, 0.85), (1, 2, 1))
    f = np.exp(-(((x % 128) - 64) / 34) ** 2) * (0.35 + 0.65 * ((y % 4) < 2)) * np.exp(-((y - 152) / 26).clip(0) ** 2)
    p = azul * 1.5 * (0.6 + 0.9 * ciclo(18, 5, 2134))[..., None] + f[..., None] * np.array([0.42, 0.21, 0.07]); b[152:256] = np.tile(p[152:256], (1, 2, 1))
    b = np.clip(b, 0, 1); cuadros = []
    for luz in (0, 1):                           # las dos luces del carro: atrás y adelante
        c0 = LUCES[luz]; base = b[128:152, c0:c0 + 16]; yy, xx = np.mgrid[0:24, 0:16].astype(float); r = np.hypot((xx - (4 if luz == 0 else 12)), yy - 12)
        cuadros.append([np.clip(base + q * (np.exp(-(r / 4.2) ** 2) * 1.0 + (r < 2.2) * 0.5)[..., None] * np.array([1.0, 0.48, 0.06]), 0, 1) for q in (1, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0)])
    return [b, np.array(cuadros)]


LUCES = (16, 80)
BANDAS = [(0, 56, 16, 22), (56, 104, 40, 0), (104, 152, 88, 0)] + [(152 + 8 * k, 160 + 8 * k, 104 + 16 * k, 0) for k in range(3)] + [(176, 256, 156, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "666", "210", "321", "432", "543", "430", "640", "400", "721")
PAL_FONDO = ("000", "001", "112", "122", "223", "234", "345", "456", "667", "210", "321", "431", "541", "752", "600")


def limpia(im):
    """El concreto casi gris, gris del todo y con menos grano donde nadie mira: si no, la trama lo llena de motas."""
    g = im.mean(-1); g = np.where(g < 0.18, np.where(g < 0.07, 0, 1 / 7), g); gris = im.max(-1) - im.min(-1) < 0.10
    im = np.where(gris[..., None], g[..., None], im); q = im[:24].copy(); im[:24] = sum(np.roll(np.roll(q, a, 1), b, 0) for a in range(-3, 4) for b in range(-2, 3)) / 35 * 0.7 + q * 0.3
    im[:24, COMPUERTA[0] - 8:COMPUERTA[1] + 8] = q[:, COMPUERTA[0] - 8:COMPUERTA[1] + 8]
    return im


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_rampa_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, alarma = (z[n] for n in z.files)
    s = Sala("RAMPA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_FONDO)]
    s.bandas = BANDAS
    s.anim_cada = atrio.CADA
    s.anim = [(alarma[i], [(16, (LUCES[i] + 256 * r) // 8) for r in (0, 1)]) for i in (0, 1)]
    s.fondo_max = 210
    s.fija_fondo = np.ones((32, 64), int)
    s.img, s.al = limpia(im), al
    s.kit_max = 800
    s.nitido = [(16, 96, 24, 48), (104, 128, 64, 104), (544, 568, 128, 152), (560, 624, 56, 72), (88, 136, 160, 192), (176, 200, 160, 192)]
    for x in range(0, W, 8):                     # la franja pintada en el piso
        y = int(H - linea(x + 4)); s.nitido.append((x, x + 8, y, y + 11))
    s.fija = np.zeros((H // 8, W // 8), int)
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    libre(560, W, 40, 184); libre(560, 624, 56, 72, 1); libre(480, 504, 144, 192); libre(COMPUERTA[0], COMPUERTA[1], 0, 24)
    for a in (144, 272, 400, 528): libre(a, a + 24, 40, 200)
    for c in range(CARRO // 8, (CARRO + 138) // 8 + 1):      # el carro, entero con la paleta fría
        for f in range(12, 24):
            y = H - float(linea(c * 8 + 4)) - (f * 8 + 4)
            if 5 < y < 46 and not 400 <= c * 8 < 424: s.fija[f, c] = 1 if y < 30 else -1
    s.humo = dict(zonas=((200, 1), (430, 2), (W + 1, 3)), y0=26, y1=70, bocas=[(104, 40), (30, 70), (600, 100)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True; s.sombra[:3, COMPUERTA[0] // 8:COMPUERTA[1] // 8] = False
    # colisión: la cuadrícula queda por debajo de la pendiente, que la pone la física (ram_*)
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(*COMPUERTA, 0, 24, 0); pon(0, W, SUELO, H); pon(0, PEND[0], ALTO, H)
    for k in range(8): pon(PEND[0] + 40 * k, PEND[0] + 40 * (k + 1), ALTO + 8 * (k + 1), H)
    pon(0, 16, 0, ALTO - 80); pon(W - 16, W, 0, SUELO - 80)
    s.rampa = (PEND[0], ALTO, PEND[1], SUELO)
    s.puertas = [dict(lado="arr", r0=0, r1=2, c0=COMPUERTA[0] // 8, c1=COMPUERTA[1] // 8 - 1),
                 dict(lado="der", r0=15, r1=24, c0=W // 8 - 2, c1=W // 8 - 1),
                 dict(lado="izq", r0=ALTO // 8 - 10, r1=ALTO // 8 - 1, c0=0, c1=1)]
    s.como = "rampa"
    s.inicio = (104, ALTO)
    s.lugares = [("COMPUERTA", 104, ALTO), ("CARRO", 250, 156), ("BARRERA", 460, SUELO), ("PERSIANA", 590, SUELO)]
    # el rastreador ronda del otro lado del carro: ni sobre la compuerta ni sobre la persiana
    s.cosas = [("COSA_RASTREADOR", 0, 390, 84)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 rampa.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0][:H], (1, 2, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v, (np.clip(b, 0, 1) * 255).astype(np.uint8)], 0)).resize((W * 3, H * 6), 0).save(sys.argv[1])
