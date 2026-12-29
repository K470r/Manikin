"""El pasillo de vitrinas en largo (sala 15): 8x1 pantallas a la escala de SERA, 32 px = 1 m. Del atrio a la escalera.

Un corredor de piso pulido con locales de un lado. Donde no hay local hay ventanal, y encima de todos corre una ventana
alta: por ahí se ve la calle (plano B) en cuatro capas: nubes, ciudad, la acera de enfrente y los carros quemados.

Los tramos miden 240 px y se repiten para compartir tiles:

  0 moda      1 ventanal  2 cerrado (vaina)   3 zapatos   4 ventanal, cable pelado (vaina)
  5 moda, el vidrio roto desde adentro        6 cerrado (vaina)     7 libros   8 ventanal   9 cerrado

Por el piso se cruza entero; por arriba van los letreros caídos, que dejan pasar por encima de las esporas."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import patio                    # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
import ventas as V              # noqa: E402
from atrio import vista                            # noqa: E402
from atrio_sala import letrero                     # noqa: E402
from bodega import ZF, maniqui, per                # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H, PISO = 2560, 224, 24
SUELO = H - PISO
X0, TRAMO, PILAR = 80, 240, 24
ORDEN = ("moda", "calle", "cerrado", "zapatos", "calle", "rota", "cerrado", "libros", "calle", "cerrado")
NOMBRE = {"moda": ("MODA", (1.5, 0.45, 0.95)), "rota": ("MODA", (1.5, 0.45, 0.95)), "zapatos": ("ZAPATOS", (1.5, 0.95, 0.30)), "libros": ("LIBROS", (1.4, 1.10, 0.75))}
BANCAS = ((440, 504, 16), (2120, 2184, 16))     # x0, x1, alto
CARRITOS = ((704, 768, 40), (1664, 1728, 40))
CAIDOS = ((352, 432, 72), (1088, 1168, 72), (1184, 1264, 104), (2032, 2112, 72))      # letreros colgados de sus cables
CABLE = (1104, 1152)
AMBAR = np.array((1.25, 0.86, 0.46))


def x_tramo(k): return X0 + TRAMO * k


def grieta(objs, x0, x1, y0, y1, xc, yc, seed, vidrio, hueco=0):
    """Vidrio quebrado: rayos desde el golpe y, si hay hueco, solo puntas pegadas al marco."""
    rng = np.random.default_rng(seed)
    if hueco:
        for lado in range(4):
            n = int(((x1 - x0) if lado < 2 else (y1 - y0)) / 7)
            for i in range(n):
                p = (x0 if lado < 2 else y0) + i * 7; h = int(rng.integers(2, 17 if lado < 2 else 12))
                for q in range(0, h, 2):
                    a = 3.2 * (1 - q / h)
                    if lado < 2: yy = y0 + q if lado == 0 else y1 - q - 2; caja(objs, p + 3.5 - a, p + 3.5 + a, yy, yy + 2, ZF + 27, ZF + 27.6, vidrio)
                    else: xx = x0 + q if lado == 2 else x1 - q - 2; caja(objs, xx, xx + 2, p + 3.5 - a, p + 3.5 + a, ZF + 27, ZF + 27.6, vidrio)
        return
    for k in range(9):
        an = k * 0.698 + rng.uniform(-0.2, 0.2); x, y = xc, yc
        for _ in range(int(rng.integers(14, 40))):
            nx, ny = x + 1.1 * np.cos(an), y + 1.1 * np.sin(an); an += rng.uniform(-0.16, 0.16)
            if not (x0 < nx < x1 and y0 < ny < y1): break
            caja(objs, min(x, nx) - 0.1, max(x, nx) + 0.1, min(y, ny) - 0.1, max(y, ny) + 0.1, ZF + 27, ZF + 27.3, vidrio); x, y = nx, ny
    for g in (5, 11):                            # los anillos, a trozos
        for an in np.arange(0, 6.28, 1 / g):
            if ruido.valor(np.array([an * 2.0]), np.array([g * 1.0]), seed)[0] > 0.45: x, y = xc + g * np.cos(an), yc + g * np.sin(an); caja(objs, x - 0.5, x + 0.5, y - 0.4, y + 0.4, ZF + 27, ZF + 27.3, vidrio)


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.024), brillo=0.3)
    marmol = per(M.marmol((0.40, 0.40, 0.41), (0.17, 0.17, 0.18), losa=32, seed=801, reflejo=0.0), 48, 48)
    muro = per(M.yeso((0.30, 0.30, 0.31), 0.35, seed=802), 48, 48)
    laton = M.metal((0.62, 0.44, 0.18), panel=999, seed=803, brillo=1.2)
    marco = M.metal((0.24, 0.24, 0.26), panel=999, seed=804, brillo=1.0)
    cromo = M.metal((0.52, 0.53, 0.56), panel=999, seed=805, brillo=1.4)
    vidrio = M.liso((0.36, 0.42, 0.50), brillo=0.6)
    madera = T.Material(lambda p, n, u, v: np.array([0.42, 0.25, 0.12])[None] * (0.6 + 0.8 * ruido.fbm((u % 48) / 14, (v + p[:, 2]) / 2.4, 4, 806))[:, None], brillo=0.35)
    crema = M.liso((0.74, 0.66, 0.54), brillo=0.45)
    corta = per(M.metal((0.34, 0.345, 0.36), panel=999, seed=807, brillo=0.7), 48)
    persiana = T.Material(lambda p, n, u, v: corta.color(p, n, u, v) * (np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0)) * (0.68 + 0.6 * ruido.fbm((u % 48) / 17, v / 40, 3, 808)))[:, None], brillo=0.3)
    # piso pulido: baldosa de 48 px con cenefa; refleja las vitrinas
    def suelo(p, n, u, v):
        z = p[:, 2]; g = 0.72 + 0.5 * ruido.fbm((u % 48) / 21, z / 14, 4, 809)
        osc = ((np.floor(u / 24) + np.floor((z + 120) / 24)) % 2) > 0
        c = np.where(osc[:, None], np.array([0.17, 0.17, 0.19]), np.array([0.36, 0.355, 0.35])) * g[:, None]
        return np.where((((u % 24) < 0.8) | (((z + 120) % 24) < 0.8))[:, None], c * 0.45, c)
    caja(objs, -40, W + 40, -30, PISO, -120, 40, T.Material(suelo, brillo=0.5, dureza=60, reflejo=0.0))
    # techo: viga corrida con luz indirecta
    caja(objs, -40, W + 40, PISO + 178, 262, -40, 6, muro); caja(objs, -40, W + 40, PISO + 174, PISO + 178.5, -46, 8, marco)
    def dintel(a, b):                            # entre el local y la ventana alta
        caja(objs, a, b, PISO + 92, PISO + 116, ZF - 8, ZF + 28, marmol); caja(objs, a, b, PISO + 90, PISO + 92.5, ZF - 8, ZF + 31, laton); caja(objs, a, b, PISO + 116, PISO + 118, ZF - 8, ZF + 30, laton)
    def ventana(a, b, y0, y1, dx=48):            # perfiles: por el vidrio se ve la calle
        for x in np.arange(a, b + 0.1, dx): caja(objs, x - 1.4, x + 1.4, y0, y1, ZF - 4, ZF, marco)
        caja(objs, a, b, y1 - 3, y1, ZF - 4, ZF + 1, marco); caja(objs, a, b, y0, y0 + 3, ZF - 4, ZF + 3, marco)
    for k, tipo in enumerate(ORDEN):
        x = x_tramo(k); a, b = x + PILAR, x + TRAMO; m = (a + b) / 2
        # el pilar, de mármol con zócalo y anillo de latón, y su aplique
        caja(objs, x, a, PISO, PISO + 176, ZF - 8, ZF + 34, marmol); caja(objs, x - 2, a + 2, PISO, PISO + 8, ZF - 8, ZF + 37, marco); caja(objs, x - 1.5, a + 1.5, PISO + 118, PISO + 121, ZF - 8, ZF + 36, laton)
        dintel(a, b); ventana(a, b, PISO + 118, PISO + 176)
        luces.append(T.Luz((0.40, 0.385, 0.40), pos=(m, PISO + 150, 34), radio=90, corte=190))      # la misma en todos los tramos
        if tipo == "calle":                      # ventanal de piso a dintel, con antepecho
            caja(objs, a, b, PISO, PISO + 4, ZF - 4, ZF + 3, marmol); caja(objs, a, b, PISO + 4, PISO + 6, ZF - 4, ZF + 5, laton); ventana(a, b, PISO + 6, PISO + 90)
            grieta(objs, a, b, PISO + 18, PISO + 88, a + 70, PISO + 60, 820, vidrio)
            luces.append(T.Luz((0.30, 0.22, 0.52), pos=(m, PISO + 60, ZF + 20), radio=60, sombra=False, corte=140))
            continue
        # el local: fondo, zócalo, marco
        caja(objs, a, b, PISO, PISO + 12, ZF - 8, ZF + 28, marmol); caja(objs, a, b, PISO + 12, PISO + 14, ZF - 8, ZF + 30, laton)
        if tipo == "cerrado":
            caja(objs, a, b, PISO + 14, PISO + 90, ZF, ZF + 20, persiana)
            for q in (a, m - 2, b - 4): caja(objs, q, q + 4, PISO + 14, PISO + 90, ZF, ZF + 26, marco)
            caja(objs, m - 9, m + 9, PISO + 15, PISO + 18, ZF, ZF + 24, marco)
            caja(objs, m + 30, m + 62, PISO + 44, PISO + 66, ZF, ZF + 20.6, M.liso((0.58, 0.55, 0.48))); caja(objs, m + 34, m + 58, PISO + 58, PISO + 61, ZF, ZF + 21, M.liso((0.45, 0.04, 0.03)))
            for q in range(3): caja(objs, m + 35, m + 57 - q * 4, PISO + 47 + q * 3, PISO + 48.2 + q * 3, ZF, ZF + 21, negro)
            continue
        tapiz = {"moda": (0.27, 0.06, 0.08), "rota": (0.27, 0.06, 0.08), "zapatos": (0.40, 0.27, 0.15), "libros": (0.30, 0.19, 0.11)}[tipo]
        caja(objs, a, b, PISO + 14, PISO + 92, ZF - 8, ZF, per(M.yeso(tapiz, 0.25, seed=811), 48)); caja(objs, a, b, PISO + 12, PISO + 16, ZF, ZF + 26, madera)
        for q in (a, b - 4): caja(objs, q, q + 4, PISO + 14, PISO + 90, ZF + 24, ZF + 29, laton)
        for q in (a + 72, a + 144): caja(objs, q - 1, q + 1, PISO + 14, PISO + 90, ZF + 25, ZF + 28, marco)
        nom, neon = NOMBRE[tipo]; letrero(objs, nom, m, PISO + 99, ZF + 28, neon if tipo != "rota" else tuple(0.12 * q for q in neon))
        # focos del techo de la vitrina
        fuerza = 1.0
        for q in (a + 36, m, b - 36):
            caja(objs, q - 5, q + 5, PISO + 87, PISO + 90, ZF + 12, ZF + 20, M.emisor(tuple(AMBAR), fuerza)); luces.append(T.Luz(AMBAR * 0.85 * fuerza, pos=(q, PISO + 84, ZF + 24), radio=34, corte=104))
        luces.append(T.Luz(np.array(neon) * (0.42 if tipo != "rota" else 0.05), pos=(m, PISO + 104, ZF + 50), radio=34, sombra=False, corte=100))
        if tipo in ("moda", "rota"):
            for i, (q, tela) in enumerate(((a + 36, 0), (a + 84, 2), (a + 132, None), (a + 180, 4))):
                if tipo == "rota" and i in (1, 2): continue
                caja(objs, q - 11, q + 11, PISO + 16, PISO + 19, ZF + 3, ZF + 22, crema); maniqui(objs, q, ZF + 13, PISO + 19, crema)
                if tela is not None: objs.append(T.Cilindro(q, ZF + 13, 6.0, PISO + 39 - 4 * (i % 2), PISO + 65, M.liso(V.TELAS[tela], brillo=0.08)))
            if tipo == "rota":
                caja(objs, a + 73, a + 95, PISO + 16, PISO + 19, ZF + 3, ZF + 22, crema); caja(objs, a + 119, a + 141, PISO + 16, PISO + 19, ZF + 3, ZF + 22, crema)
                grieta(objs, a + 73, a + 143, PISO + 16, PISO + 89, 0, 0, 822, vidrio, hueco=1)
                rng = np.random.default_rng(823)
                for _ in range(34):              # los vidrios, caídos hacia afuera
                    q, w, z = rng.uniform(a + 50, a + 172), rng.uniform(2, 7), rng.uniform(ZF + 32, 0); caja(objs, q, q + w, PISO, PISO + rng.uniform(0.6, 2.2), z, z + rng.uniform(2, 5), vidrio)
        else:
            for j, h in enumerate((40, 64)):
                for w in (0, 72, 144): caja(objs, a + w + 6, a + w + 66, PISO + h - 2.5, PISO + h, ZF, ZF + 16, madera)
            for j, h in enumerate((16, 40, 64)):
                for w in (0, 72, 144):           # los tres estantes, iguales
                    rng = np.random.default_rng((825 if tipo == "zapatos" else 826) + j); q = a + w + 9
                    while q < a + w + 58:
                        c = M.liso(((0.55, 0.10, 0.10), (0.70, 0.60, 0.50), (0.13, 0.12, 0.12), (0.66, 0.36, 0.10), (0.42, 0.42, 0.43))[int(rng.integers(5))], brillo=0.4)
                        if tipo == "zapatos":    # un par: suela, puntera y caña, 30 cm
                            for d in (0, 1): z = ZF + 6 + d * 6; caja(objs, q + d, q + d + 9, PISO + h, PISO + h + 1.2, z, z + 4, negro); caja(objs, q + d, q + d + 9, PISO + h + 1.2, PISO + h + 3.6, z, z + 4, c); caja(objs, q + d, q + d + 4, PISO + h + 3.6, PISO + h + 6 + 5 * (j == 0), z, z + 4, c)
                            q += 14
                        else:
                            w1, h1 = rng.uniform(1.8, 4), rng.uniform(9, 15)
                            if rng.random() < 0.12: q += 5; continue
                            caja(objs, q, q + w1, PISO + h, PISO + h + h1, ZF + 3, ZF + 13, c); q += w1 + 0.3
    # los dos extremos: vano de 2,5 m
    for der in (0, 1):
        X = (lambda q: q) if not der else (lambda q: W - q); fin = X0 if not der else W - x_tramo(len(ORDEN))
        def c(a, b, *r): caja(objs, *sorted((X(a), X(b))), *r)
        c(-40, fin, PISO, PISO + 176, ZF - 8, ZF, muro); c(-40, 38, PISO, PISO + 80, ZF, ZF + 0.8, negro); c(38, 44, PISO, PISO + 84, ZF, ZF + 14, laton); c(-40, 44, PISO + 80, PISO + 86, ZF, ZF + 14, laton)
        c(-40, 16, PISO + 80, 250, ZF, 6, muro)
        if der: c(fin - 6, fin, PISO, PISO + 176, ZF - 8, ZF + 34, marmol)
        letrero(objs, "SALIDA" if der else "ATRIO", X(48), PISO + 100, ZF + 2, (1.4, 1.10, 0.75))
        luces.append(T.Luz((0.50, 0.46, 0.44), pos=(X(48), PISO + 150, 24), radio=66, corte=160))
    # bancas de listones y carritos de venta
    for a, b, h in BANCAS:
        for z in range(-40, 0, 8): caja(objs, a, b, PISO + h - 3, PISO + h, z, z + 6.5, madera)
        for q in (a + 6, b - 11): caja(objs, q, q + 5, PISO, PISO + h - 3, -38, -3, marco)
    for a, b, h in CARRITOS:
        caja(objs, a, b, PISO + h - 3, PISO + h, -44, 6, laton); caja(objs, a + 2, b - 2, PISO + 8, PISO + h - 3, -42, 2, M.liso((0.40, 0.05, 0.04), brillo=0.5)); caja(objs, a + 6, b - 6, PISO + 22, PISO + h - 7, 2, 2.6, negro)
        for i in range(7): caja(objs, a + 9 + i * 7, a + 13.5 + i * 7, PISO + 24, PISO + 28 + i % 3, 2.6, 3.6, M.liso(V.TELAS[(4, 2, 5)[i % 3]], brillo=0.7))
        for q in (a + 12, b - 12):
            for r in range(-5, 6): g = np.sqrt(30 - r * r); caja(objs, q + r - 0.5, q + r + 0.5, PISO + 5.5 - g, PISO + 5.5 + g, 0, 4, negro if abs(r) > 1 else cromo)
    # letreros que se cayeron: caja de chapa con su tubo, de dos cables; se pisa la cara de arriba
    for i, (a, b, h) in enumerate(CAIDOS):
        y = PISO + h
        caja(objs, a, b, y - 3, y, -46, 6, cromo); caja(objs, a, b, y - 14, y - 3, -42, 2, M.liso((0.06, 0.055, 0.07), brillo=0.5)); caja(objs, a, b, y - 14, y - 12.5, -42, 3, marco)
        for q in range(a + 6, b - 7, 12): caja(objs, q, q + 9, y - 9.5, y - 7, 2, 3, M.emisor((1.5, 0.45, 0.95), 0.75 if (q // 12) % 5 else 0.05))
        for q in (a + 6, b - 8): caja(objs, q, q + 1.6, y, PISO + 176, -30, -28.4, negro)
        luces.append(T.Luz((0.36, 0.10, 0.22), pos=((a + b) / 2, y - 14, 12), radio=24, sombra=False, corte=70))
    # cable pelado en el piso y macetas secas junto a los ventanales
    a, b = CABLE
    caja(objs, a - 4, b + 14, PISO, PISO + 0.6, -34, -30, negro); caja(objs, a, b, PISO, PISO + 1.6, -10, -6, negro)
    for q in range(a, b - 4, 12): caja(objs, q + 3, q + 8, PISO + 1, PISO + 3, -10.5, -5.5, M.emisor((1.5, 0.75, 0.2), 0.8))
    luces.append(T.Luz((0.55, 0.28, 0.08), pos=((a + b) / 2, PISO + 12, 0), radio=18, sombra=False, corte=60))
    rng = np.random.default_rng(830)
    for k, tipo in enumerate(ORDEN):
        if tipo != "calle": continue
        q = x_tramo(k) + 198
        caja(objs, q - 11, q + 11, PISO, PISO + 18, -52, -32, marmol); caja(objs, q - 12, q + 12, PISO + 16, PISO + 19, -53, -31, laton)
        for _ in range(16): d, h = rng.uniform(-10, 10), rng.uniform(10, 34); caja(objs, q + d * 0.5, q + d * 0.5 + 1.2, PISO + 19, PISO + 19 + h, -43, -41.8, M.liso((0.20, 0.17, 0.09))); caja(objs, q + d - 2, q + d + 3, PISO + 16 + h, PISO + 19 + h, -44, -40, M.liso((0.17, 0.21, 0.09)))
    ls = [T.Luz((0.40, 0.39, 0.41), dir=(0.0, -0.52, -0.85))]
    return T.Escena(objs, ls + luces, ambiente=(0.055, 0.054, 0.062), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    e = escena()                                 # solo lo que alcanza a verse, dar sombra o alumbrar en esta franja
    e.objs = [q for q in e.objs if B.lim(q)[1][0] > x - 110 and B.lim(q)[0][0] < x + w + 110]
    e.luces = [q for q in e.luces if q.pos is None or abs(q.pos[0] - x - w / 2) < q.corte + w]
    im, a = T.render(e, o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.55, sat=1.12), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: la calle, en cuatro capas que se repiten cada 128 o 256 px ---
CAPAS = ((0, 56), (56, 88), (88, 152), (152, 256))


def capas():
    b = np.zeros((256, 512, 3)); cielo = patio.capas()[0]
    b[0:56] = cielo[24:80]; b[56:88] = cielo[92:124] * 0.95
    # la acera de enfrente: fachadas de tres pisos con locales apagados
    objs = []; rng = np.random.default_rng(840); k = 2.0
    mur = [M.concreto(c, seed=841 + i, grietas=False) for i, c in enumerate(((0.30, 0.25, 0.40), (0.24, 0.24, 0.38), (0.34, 0.26, 0.36)))]
    osc, mar = M.liso((0.035, 0.035, 0.07)), M.liso((0.20, 0.18, 0.28))
    for r in (-1, 0, 1):
        x = r * 512
        for i, (w, h) in enumerate(((150, 112), (118, 96), (138, 120), (106, 104))):
            caja(objs, x, x + w, -40, h, -60, -20, mur[i % 3]); caja(objs, x - 1, x + w + 1, h - 5, h, -60, -14, mar); caja(objs, x, x + w, 38, 42, -60, -12, mar)
            for q in range(int(w // 26)):
                for y in (50, 80):
                    if y + 18 > h - 6: continue
                    caja(objs, x + 7 + q * 26, x + 21 + q * 26, y, y + 18, -20, -19, osc if (q * 7 + i * 3 + y) % 11 else M.emisor((1.0, 0.55, 0.2), 0.7)); caja(objs, x + 5 + q * 26, x + 23 + q * 26, y - 3, y - 1, -20, -16, mar)
            caja(objs, x + 6, x + w - 6, 2, 34, -20, -19, osc)
            for q in range(int(w // 34)): caja(objs, x + 8 + q * 34, x + 10 + q * 34, 0, 34, -20, -17, mar)
            x += w
    im = vista(T.Escena(objs, [T.Luz((0.62, 0.50, 0.78), dir=(0.35, -0.5, -0.75))], ambiente=(0.10, 0.09, 0.15), ao=(4, 20), ao_fija=True), 256, 64, 0, 0, k, k, inclina=0.0, ss=2)
    im = T.tono(im, 0.70, contraste=0.35)
    arr = b[84:88].mean((0, 1)); f = np.zeros((64, 256), bool)
    for x in range(256):                         # encima de cada techo sigue el color de la ciudad
        xx = (x * k) % 512; h = 112 if xx < 150 else 96 if xx < 268 else 120 if xx < 406 else 104; f[:max(0, 64 - int(h / k)), x] = True
    im[f] = arr; b[88:152] = np.tile(im, (1, 2, 1))
    # la calle: asfalto, dos carros quemados, un poste
    objs = []; k = 1.5
    asf = M.concreto((0.17, 0.16, 0.23), seed=845, grietas=False); caja(objs, -400, 800, -60, 0, -160, 60, per(asf, 384))
    caja(objs, -400, 800, 0, 4, -160, -90, per(M.concreto((0.28, 0.26, 0.36), seed=846, grietas=False), 384))
    llanta = M.liso((0.03, 0.03, 0.04), brillo=0.4)
    for r in (-1, 0, 1):
        for x, col in ((24, (0.30, 0.14, 0.13)), (196, (0.20, 0.22, 0.33))):
            x += r * 384; ch = M.metal(col, panel=999, seed=847, brillo=0.8, oxido=0.35)
            caja(objs, x, x + 138, 9, 27, -40, 12, ch)
            for q in range(8): caja(objs, x + 28 + q * 1.8, x + 108 - q * 1.8, 27 + q * 2, 29 + q * 2, -36, 8, ch)
            caja(objs, x + 42, x + 66, 28, 40, 8, 8.8, osc); caja(objs, x + 70, x + 94, 28, 40, 8, 8.8, osc); caja(objs, x + 67, x + 69, 11, 27, 12, 12.5, osc)
            for q in (x + 28, x + 110):
                for w in range(-10, 11): g = np.sqrt(110 - w * w); caja(objs, q + w - 0.5, q + w + 0.5, max(0, 10 - g), 10 + g, 6, 14, llanta if abs(w) > 4 else mar)
        caja(objs, r * 384 + 176, r * 384 + 180, 0, 90, -60, -56, mar)
    im = vista(T.Escena(objs, [T.Luz((0.60, 0.50, 0.80), dir=(0.3, -0.62, -0.7)), T.Luz((1.1, 0.42, 0.10), pos=(256, 40, 30), radio=60, sombra=False, corte=170)], ambiente=(0.08, 0.075, 0.13), ao=(4, 20), ao_fija=True), 256, 40, 0, -8, k, k, inclina=0.18, ss=2)
    b[152:192] = np.tile(T.tono(im, 0.75, contraste=0.4), (1, 2, 1)); b[192:] = b[188:192].mean((0, 1))
    return [np.clip(b, 0, 1)]


BANDAS = [(0, 56, 10, 26), (56, 88, 28, 0), (88, 152, 60, 0), (152, 256, 104, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "211", "321", "432", "543", "754", "411", "511", "740", "535")
PAL_CALLE = ("000", "111", "112", "212", "213", "223", "323", "324", "334", "445", "667", "255", "254", "521", "740")


def iguala(im, al):
    """Lo que se repite, idéntico píxel a píxel: así comparte tiles y lo que se ahorra va al detalle."""
    def copia(x, a, w, y0, y1):                  # de x a a
        for q in (im, al): q[y0:y1, a:a + w] = q[y0:y1, x:x + w].copy()
    def espejo(a, w, y0, y1):                    # la mitad derecha, reflejo de la izquierda
        for q in (im, al): q[y0:y1, a + w // 2:a + w] = q[y0:y1, a:a + w - w // 2][:, ::-1].copy()[:, -(w - w // 2):]
    def baja(a, w, de, y0, y1, n):               # la franja de n filas que empieza en de, repetida de y0 a y1
        for y in range(y0, y1, n): h = min(n, y1 - y); im[y:y + h, a:a + w] = im[de:de + h, a:a + w].copy(); al[y:y + h, a:a + w] = al[de:de + h, a:a + w].copy()
    m = x_tramo(9)                               # el tramo modelo: cerrado y sin nada delante
    baja(m + PILAR + 48, 48, 136, 120, 168, 16); baja(x_tramo(3), PILAR, 96, 144, 184, 48)
    for k in range(10):
        x = x_tramo(k); copia(x_tramo(3), x, PILAR, 24, 184)
        cables = [q // 8 * 8 for a, b, _ in CAIDOS for q in (a + 6, b - 8)]
        for q in range(x + PILAR, x + TRAMO, 8):
            letra = ORDEN[k] in NOMBRE and abs(q + 4 - x - 132) < 52
            d = q - x - PILAR
            if q not in cables: copia(m + PILAR + 48 + d % 48, q, 8, 24, 72 if letra else 104)
            if ORDEN[k] == "cerrado" and not (88 <= d < 184 or d < 8 or d >= 208): copia(m + PILAR + 48 + d % 48, q, 8, 104, 184)
    for x in range(X0 - 240, W, 240):            # techo y piso
        for q in range(max(0, x), min(W, x + 240), 8): copia(m + PILAR + 48 + (q - x) % 48, q, 8, 0, 24)
    for q in range(0, W, 48): copia(m, q, min(48, W - q), 200, 224)
    for k in (3, 7):
        a = x_tramo(k) + PILAR; baja(a, 72, 136, 112, 184, 24)
        for i in (1, 2): copia(a, a + 72 * i, 72, 104, 184)
    a, b = x_tramo(0) + PILAR, x_tramo(5) + PILAR; copia(a, a + 144, 72, 104, 184); espejo(b + 72, 72, 104, 184)
    copia(a, b, 72, 104, 184); copia(a + 144, b + 144, 72, 104, 184)
    a, b = CARRITOS; espejo(a[0], 64, 152, 200); copia(a[0], b[0], 64, 152, 200)


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_pasillo_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo = (z[n] for n in z.files)
    s = Sala("PASILLO", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_CALLE)]
    s.bandas = BANDAS
    s.fondo_max = 190
    s.fija_fondo = np.ones((32, 64), int)
    iguala(im, al); s.img, s.al = im, al
    s.kit_max = 760                             # solo dos clases de enemigos: hay lugar
    s.repetidos = 4
    s.fija = np.zeros((H // 8, W // 8), int)
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    s.nitido = []
    for k, t in enumerate(ORDEN):
        a = x_tramo(k) + PILAR; m = (a + a + TRAMO - PILAR) // 2
        if t == "calle": libre(a, a + TRAMO - PILAR, 104, 192)
        elif t != "cerrado": s.nitido.append((m - 40, m + 40, 88, 104))
    s.nitido += [(16, 72, 80, 96), (W - 80, W - 16, 80, 96)] + [(x_tramo(k) + PILAR + 24 + 48 * i, x_tramo(k) + PILAR + 48 + 48 * i, 112, 184) for k in (0,) for i in range(3)] + [(x_tramo(5) + PILAR + 72, x_tramo(5) + PILAR + 144, 112, 184), (CARRITOS[0][0], CARRITOS[0][1], 152, 200)]
    s.nitido += [(x_tramo(k) + PILAR, x_tramo(k) + PILAR + 72, 120, 184) for k in (3, 7)] + [(CABLE[0], CABLE[1], 184, 200)]
    s.humo = dict(zonas=((560, 1), (1280, 2), (1760, 3), (W + 1, 1)), y0=26, y1=70, bocas=[(x_tramo(q) + 130, 46) for q in (1, 4, 5, 8)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    # colisión
    y = lambda alto: (SUELO - alto) / 16
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y(y1), x1 / 16, y(y0), v)
    s.solido(0, 0, W / 16, 1.5); s.solido(0, y(0), W / 16, H / 16)
    pon(0, 16, 80, 200); pon(W - 16, W, 80, 200)
    for a, b, h in BANCAS + CARRITOS: pon(a, b, 0, h)
    for a, b, h in CAIDOS: pon(a, b, h - 8, h)
    s.puertas = [dict(lado="izq", r0=15, r1=24, c0=0, c1=1), dict(lado="der", r0=15, r1=24, c0=W // 8 - 2, c1=W // 8 - 1)]
    s.como = "pasillo"
    s.inicio = (W - 60, SUELO)                   # se llega por la escalera
    s.lugares = [("ESCALERA", W - 60, SUELO), ("VIDRIO ROTO", 1500, SUELO), ("CABLE", 1290, SUELO), ("ATRIO", 60, SUELO)]
    # las vainas salen de un pilar y miran hacia el centro; los dos maniquíes salieron de la vitrina rota
    s.cosas = [("COSA_VAINA", 0, x_tramo(2) + PILAR + 8, 120), ("COSA_VAINA", 0, x_tramo(4) + PILAR + 8, 96), ("COSA_VAINA", 0, x_tramo(7) - 8, 120),
               ("COSA_MANIQUI", 0, 1400, SUELO), ("COSA_MANIQUI", 0, 640, SUELO), ("COSA_CABLE_PELADO", CABLE[1], CABLE[0], SUELO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 pasillo.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0][:H], (1, 5, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, q:q + 640] for q in range(0, W, 640)], 0)).resize((1280, 1792), 0).save(sys.argv[1])
