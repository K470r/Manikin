"""Juguetes y deportes en largo (sala 8): 5x2 pantallas a la escala de SERA, 32 px = 1 m. Al oeste del atrio.

Dos pisos de 7 m y, en medio, el vacío con el castillo de juegos y su ventanal: por ahí se ve un parque de diversiones
apagado (plano B), con la rueda parada.

  0..448       abajo, la persiana a media altura de la antesala (pide la Barrida); arriba, deportes
  448..1152    el vacío: castillo, puentes colgantes, y el piso roto que cae a electrónica (928 a 992)
  1152..1600   juguetes; abajo a la derecha se entra desde el atrio

Un muro corta el piso de abajo a cada lado del vacío: se sube por las góndolas, se cruza por los puentes y se baja del otro
lado. Lo de atrás (muro y estantes) se arma con franjas de 96x24 idénticas píxel a píxel; lo de adelante se traza entero."""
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
from atrio import vista                            # noqa: E402
from atrio_sala import letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H = 1600, 448
F = (424, 200)                                  # y (px de la sala) del piso de abajo y del de arriba
VACIO = (448, 1152)
MUROS = ((416, 448), (1152, 1184))              # cortan el piso de abajo
BOCAS = ((224, 352), (1248, 1376))              # huecos del piso de arriba
HUECO = (928, 992)                              # justo encima del techo partido de electrónica (288 a 352 allá)
GONDOLAS = ((176, 240, 72), (272, 336, 144), (1360, 1424, 72), (1264, 1328, 144))      # x0, x1, alto sobre el piso de abajo
TORRE = (736, 864, 144)
PASO = (640, 704, 72)
PUENTES = ((544, 640, 200), (960, 1056, 184))
OSO, TUBO = 1088, 892
ROJO, AMAR, AZUL, VERDE = (0.52, 0.06, 0.05), (0.68, 0.44, 0.06), (0.08, 0.17, 0.42), (0.10, 0.30, 0.13)
CREMA = (0.60, 0.52, 0.40)
COLORES = (ROJO, AMAR, AZUL, VERDE, CREMA)
FRANJAS = ("cajas", "osos", "balones", "carros", "cubos", "cascos", "saqueado")
# lo que lleva cada estante de 96 px, de arriba a abajo
ARRIBA_IZQ = (("cascos", "saqueado", "cajas", "balones", "cascos"), ("saqueado", "cascos", "balones", "saqueado", "balones"))
JUGUETES = (("osos", "cajas", "saqueado", "cubos", "cajas"), ("saqueado", "osos", "cubos", "carros", "saqueado"), ("cubos", "carros", "cajas", "saqueado", "osos"))
ESTANTES = [(32 + 96 * k, 1, ARRIBA_IZQ[k % 2]) for k in range(4)] + [(112 + 96 * k, 0, ARRIBA_IZQ[(k + 1) % 2]) for k in range(3)] + \
           [(1184 + 96 * k, 1, JUGUETES[k % 3]) for k in range(4)] + [(1200 + 96 * k, 0, JUGUETES[(k + 1) % 3]) for k in range(3)]


def bola(objs, x, y, z, r, mat, ey=1.0):
    """Una esfera de discos de 1 px (ey: qué tan alta)."""
    n = max(3, int(round(2 * r * ey)))
    for k in range(n):
        h = (k + 0.5) / n * 2 - 1
        objs.append(T.Cilindro(x, z, r * np.sqrt(max(0.02, 1 - h * h)), y + (k - n / 2) * 2 * r * ey / n, y + (k + 1 - n / 2) * 2 * r * ey / n, mat))


def oso(objs, x, y, z, k, pelo, claro, negro):
    """Oso de felpa sentado; k = 1 mide 14 px."""
    bola(objs, x, y + 4.4 * k, z, 4.2 * k, pelo); bola(objs, x, y + 4.4 * k, z + 2.2 * k, 2.8 * k, claro)
    bola(objs, x, y + 10.4 * k, z + 0.6 * k, 3.4 * k, pelo); bola(objs, x, y + 9.6 * k, z + 3.4 * k, 1.5 * k, claro)
    for s in (-1, 1):
        bola(objs, x + s * 2.8 * k, y + 13.2 * k, z, 1.35 * k, pelo); bola(objs, x + s * 3.6 * k, y + 1.7 * k, z + 3.6 * k, 1.8 * k, pelo)
        bola(objs, x + s * 4.6 * k, y + 5.6 * k, z + 1.4 * k, 1.5 * k, pelo, 1.6)
        if k > 1.5: bola(objs, x + s * 1.3 * k, y + 11.2 * k, z + 3.6 * k, 0.42 * k, negro); bola(objs, x + s * 3.6 * k, y + 1.7 * k, z + 5.2 * k, 1.0 * k, claro)
    if k > 1.5: bola(objs, x, y + 10.2 * k, z + 4.9 * k, 0.5 * k, negro)


def franjas():
    """Las franjas de estante, de 96x24, una encima de otra. Se traza media (48 px) y va dos veces: cuesta 18 tiles."""
    objs, luces = [], []; n = len(FRANJAS)
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.4); metal = M.metal((0.36, 0.37, 0.39), 999, seed=901, brillo=1.0)
    panel = M.liso((0.17, 0.17, 0.18), brillo=0.2); naranja, blanco = M.liso((0.62, 0.24, 0.05), brillo=0.5), M.liso((0.62, 0.60, 0.56), brillo=0.5)
    pelo, claro = M.liso((0.36, 0.20, 0.09), brillo=0.05), M.liso((0.58, 0.40, 0.22))
    col = [M.liso(c, brillo=0.45) for c in COLORES]
    def pon(tipo, x, b):
        if tipo == "cajas":
            for a, w, h, c in ((1, 14, 16, 2), (16.5, 12, 13, 0), (30, 16, 18, 1)):
                a += x; caja(objs, a, a + w, b, b + h, -16, -4, col[c]); caja(objs, a + 1.5, a + w - 1.5, b + 2, b + h - 5, -4, -3.7, M.liso((0.05, 0.05, 0.07), brillo=0.9)); bola(objs, a + w / 2, b + h / 2 - 1, -3.6, 2.8, col[(4, 1, 0)[c % 3]]); caja(objs, a + 1.5, a + w - 1.5, b + h - 4, b + h - 2, -4, -3.6, col[4])
        elif tipo == "osos":
            for a in (8, 24, 40): oso(objs, x + a, b, -11, 1.2, pelo, claro, negro)
        elif tipo == "balones":
            for a, c in ((8, naranja), (24, blanco), (40, col[0])):
                bola(objs, x + a, b + 6.4, -10, 6.2, c); caja(objs, x + a - 0.4, x + a + 0.4, b + 1, b + 12, -3.9, -3.5, negro); caja(objs, x + a - 5, x + a + 5, b + 6, b + 6.8, -4.1, -3.6, negro)
        elif tipo == "carros":
            for a, c, d in ((2, 0, 1), (26, 3, None)):
                a += x; caja(objs, a, a + 19, b + 2, b + 6.6, -16, -6, col[c]); caja(objs, a + 4, a + 14, b + 6.6, b + 10.8, -15, -7, col[c]); caja(objs, a + 5, a + 13, b + 7.4, b + 10, -7, -6.8, negro)
                for q in (a + 4, a + 15): bola(objs, q, b + 2.4, -6, 2.4, negro); bola(objs, q, b + 2.4, -4, 1.0, metal)
                if d: caja(objs, a + 3, a + 15, b + 11, b + 16, -17, -8, col[d])
        elif tipo == "cubos":
            for a, k, c in ((2, 0, 2), (2, 1, 1), (11, 0, 0), (20, 0, 3), (20, 1, 0), (32, 0, 1), (39, 0, 2)):
                a += x; q = b + k * 8; caja(objs, a, a + 7.7, q, q + 7.7, -14, -6, col[c]); caja(objs, a + 1.4, a + 6.4, q + 1.4, q + 6.3, -6, -5.7, col[4]); caja(objs, a + 3, a + 4.8, q + 2.4, q + 5.4, -5.7, -5.5, negro)
        elif tipo == "cascos":
            for a, c in ((8, 0), (24, 4), (40, 2)):
                a += x; bola(objs, a, b + 5, -11, 6.8, col[c], 0.85); caja(objs, a - 5.5, a + 5.5, b, b + 3.4, -14, -4, negro); caja(objs, a - 1, a + 1, b + 4, b + 11, -7, -4.4, col[4 if c != 4 else 0])
        else:                                    # lo que quedó del saqueo: una caja volcada y un balón
            caja(objs, x + 4, x + 20, b, b + 9, -18, -5, col[2]); caja(objs, x + 6, x + 18, b + 2, b + 7, -5, -4.7, negro); caja(objs, x + 20, x + 25, b, b + 0.8, -16, -6, col[4]); bola(objs, x + 38, b + 5, -12, 4.8, naranja)
    for i, tipo in enumerate(FRANJAS):
        y = (n - 1 - i) * 24
        caja(objs, -48, 96, y, y + 24, -30, -26, panel); caja(objs, -48, 96, y, y + 2.4, -26, 0, metal); caja(objs, -48, 96, y + 0.4, y + 1.6, 0, 0.4, col[1])
        for x in (-48, 0, 48): pon(tipo, x, y + 2.4); luces.append(T.Luz((0.60, 0.51, 0.39), pos=(x + 24, y + 34, 26), radio=60, sombra=False, corte=90))
    e = T.Escena(objs, luces + [T.Luz((0.42, 0.41, 0.40), dir=(0.0, -0.55, -0.8))], ambiente=(0.055, 0.054, 0.058), ao=(5, 14), ao_fija=True)
    o, d = T.frontal(48, 24 * n, 0, 0, 2, inclina=0.12)
    im = np.tile(T.tono(T.render(e, o, d, 48, 24 * n, 2, alfa=True)[0], 0.92, contraste=0.5, sat=1.15), (1, 2, 1))
    for a, k in ((0, 0.42), (1, 0.55), (2, 0.24), (93, 0.24), (94, 0.55), (95, 0.42)): im[:, a] = k
    return im


def muro():
    """El muro de atrás: 48 px de ancho por 200 de alto, desde el piso; franja roja y azul gastada. El grano, cada 16 px."""
    y, x = np.mgrid[0:200, 0:48].astype(float); v = 199 - y
    f = ruido.fbm((np.minimum(x % 16, 15 - x % 16) / 5).reshape(-1), (v / 7).reshape(-1), 3, 920).reshape(v.shape)
    c = np.full((200, 48, 3), 0.44) * (0.90 + 0.16 * f)[..., None]
    c[(v % 48) < 1] *= 0.55; c[:, 0] *= 0.7
    c *= (0.42 + 0.58 * np.exp(-((v - 128) / 60) ** 2))[..., None]
    for a, b, col in ((144, 152, (5, 1, 1)), (152, 160, (1, 2, 5)), (0, 8, (0, 0, 0))): q = (v >= a) & (v < b); c[q] = np.array(col) / 7
    c[(v == 144) | (v == 159)] *= 0.6
    return c


def escena():
    """Lo de adelante: pisos, muros que cortan, góndolas, castillo, puentes, oso y puertas."""
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.3)
    canto = per(M.concreto((0.33, 0.33, 0.33), seed=930, grietas=False), 48); hierro = M.metal((0.34, 0.20, 0.13), 999, seed=931, brillo=0.5)
    acero = M.metal((0.42, 0.43, 0.45), 999, seed=932, brillo=1.2); marco = M.metal((0.22, 0.22, 0.24), 999, seed=933, brillo=0.9)
    tubo = [M.metal(tuple(q * 1.15 for q in c), 999, seed=934, brillo=1.1) for c in COLORES]
    plast = [M.liso(c, brillo=0.7) for c in COLORES]
    cuerda = M.liso((0.45, 0.37, 0.24), brillo=0.05)
    madera = T.Material(lambda p, n, u, v: np.array([0.44, 0.27, 0.13])[None] * (0.6 + 0.8 * ruido.fbm((u % 48) / 14, (v + p[:, 2]) / 2.4, 4, 935))[:, None], brillo=0.3)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.80, 0.36, 0.04]), np.array([0.04, 0.04, 0.04])), brillo=0.2)
    def vinilo(p, n, u, v):                      # piso de vinilo a cuadros, gastado
        z = p[:, 2]; g = 0.60 + 0.62 * ruido.fbm((u % 48) / 11, z / 9, 4, 936)
        q = ((np.floor(u / 24) + np.floor((z + 120) / 12)) % 2) > 0
        c = np.where(q[:, None], np.array([0.34, 0.09, 0.07]), np.array([0.44, 0.41, 0.36])) * g[:, None]
        return np.where((((u % 24) < 0.8) | (((z + 120) % 12) < 0.7))[:, None], c * 0.45, c)
    piso = T.Material(vinilo, brillo=0.45, dureza=40)
    v0, v1 = VACIO; y0, y1 = H - F[0], H - F[1]
    # piso de abajo, roto en el hueco
    for a, b, s in ((-40, HUECO[0], 1), (HUECO[1], W + 40, -1)):
        caja(objs, a, b, -30, y0 - 3, ZF, 38, canto); caja(objs, a, b, y0 - 3, y0, ZF, 40, piso)
        rota(objs, HUECO[0] if s > 0 else HUECO[1], s, -2, y0 - 1, canto, hierro, 940 + s)
    caja(objs, HUECO[0] - 4, HUECO[1] + 4, -40, y0 - 1, ZF - 2, ZF, negro)
    luces.append(T.Luz((0.16, 0.42, 0.62), pos=((HUECO[0] + HUECO[1]) / 2, 2, 10), radio=30, sombra=False, corte=70))      # los televisores de abajo
    for q in (HUECO[0] - 22, HUECO[1] + 14):     # conos junto al hueco
        caja(objs, q - 6, q + 6, y0, y0 + 1.6, -46, -34, tubo[0])
        for k in range(16): objs.append(T.Cilindro(q, -40, 4.6 - k * 0.25, y0 + 1.6 + k, y0 + 2.6 + k, plast[4] if 6 <= k < 10 else plast[0]))
    # piso de arriba, con sus dos bocas; por debajo, viga
    for a, b in ((-40, BOCAS[0][0]), (BOCAS[0][1], v0), (v1, BOCAS[1][0]), (BOCAS[1][1], W + 40)):
        caja(objs, a, b, y1 - 24, y1 - 3, ZF, 6, canto); caja(objs, a, b, y1 - 3, y1, ZF, 8, piso); caja(objs, a, b, y1 - 21, y1 - 19, 6, 7.4, tubo[1])
    # techo y sus tubos de luz
    caja(objs, -40, W + 40, H - 24, H + 30, -40, 6, canto); caja(objs, -40, W + 40, H - 26, H - 24, -44, 8, marco)
    for k, (a, b) in enumerate(((-40, v0), (v1, W + 40))):
        for x in range(48 if not k else v1 + 48, (v0 if not k else W) - 40, 192):
            for t in (H - 26, y1 - 24):
                if t < y1 and any(x + 48 > a2 and x < b2 for a2, b2 in BOCAS): continue
                caja(objs, x, x + 48, t - 3, t, -30, -18, M.emisor((1.0, 0.95, 0.82), 0.9 if (x // 192 + (t > y1)) % 2 else 0.08))
    # los dos muros que cortan el piso de abajo: la regla para medirse, pintada
    for a, b in MUROS:
        caja(objs, a, b, y0, y1 - 24, ZF, 6, per(M.concreto((0.36, 0.35, 0.33), seed=942, grietas=False), 48, 48))
        for k in range(1, 11): caja(objs, a + 2, a + (14 if k % 2 else 20), y0 + k * 16, y0 + k * 16 + 2, 6, 6.3, plast[0 if k % 2 else 2])
        caja(objs, a, b, y0, y0 + 6, 6, 8, marco)
    # góndolas: tableros que salen del estante; se pasa por debajo
    for a, b, h in GONDOLAS:
        y = y0 + h
        caja(objs, a, b, y - 3, y + 0.8, -50, 6, acero); caja(objs, a, b, y - 6.6, y - 3, 3, 6, tubo[1 if h > 100 else 0])
    # el ventanal del vacío: muro bajo, perfiles
    caja(objs, v0, v1, y0, y0 + 14, ZF - 6, ZF, canto); caja(objs, v0, v1, y0 + 14, y0 + 17, ZF - 6, ZF + 5, tubo[0])
    for x in range(v0 + 32, v1, 64): caja(objs, x - 1.6, x + 1.6, y0 + 14, H - 24, ZF - 4, ZF, marco)
    for q in range(y0 + 96, H - 30, 96): caja(objs, v0, v1, q, q + 3, ZF - 4, ZF - 1, marco)
    # barandas de tubo en los bordes del vacío, por detrás
    for a, b in ((416, v0), (v1, 1184)):
        for h in (14, 28): caja(objs, a, b, y1 + h, y1 + h + 2, -46, -44, tubo[1])
        for x in (a, b - 3): caja(objs, x, x + 3, y1, y1 + 30, -47, -44, tubo[0])
    # --- el castillo de juegos
    a, b, h = TORRE; y = y0 + h
    for x in (a, b - 6):
        for z in (-46, 0): caja(objs, x, x + 6, y0, y + 84, z, z + 6, tubo[2])
    caja(objs, a, b, y - 4, y, -46, 6, tubo[1]); caja(objs, a, b, y - 8, y - 4, 2, 6, tubo[0])
    for k in range(12): caja(objs, a - 8 + k * 5.6, b + 8 - k * 5.6, y + 84 + k * 2, y + 86 + k * 2, -50 + k * 1.6, 10 - k * 1.6, tubo[0] if k % 4 < 2 else tubo[4])      # el techo a rayas
    letrero(objs, "JUEGOS", (a + b) // 2, y + 74, 4, (1.4, 1.0, 0.25))
    for q in range(0, h - 14, 10): caja(objs, a + 6, b - 6, y0 + 6 + q, y0 + 6.9 + q, -45, -44, cuerda)      # la red
    for x in range(a + 10, b - 8, 10): caja(objs, x, x + 0.9, y0 + 2, y - 6, -45, -44, cuerda)
    a2, b2, h2 = PASO; caja(objs, a2, b2, y0 + h2 - 4, y0 + h2, -44, 6, tubo[1]); caja(objs, a2, b2, y0 + h2 - 8, y0 + h2 - 4, 2, 6, tubo[0])
    for x in (a2, b2 - 5):
        for z in (-44, 0): caja(objs, x, x + 5, y0, y0 + h2 - 8, z, z + 5, tubo[2])
    for q in range(12, h2 - 12, 12): caja(objs, a2 + 5, b2 - 5, y0 + q, y0 + q + 2, -44, -42, tubo[4])
    for k in range(72):                          # el tobogán de tubo: media vuelta cada 48 px, hasta el borde del hueco
        an = k * 2 * np.pi / 48; x = TUBO + 11 * np.cos(an); z = -36 + 8 * np.sin(an); aro = k % 12 == 0
        objs.append(T.Cilindro(x, z, 9.0 if aro else 8.4, y0 + (71 - k) * 2, y0 + 2.2 + (71 - k) * 2, plast[0] if aro else plast[1]))
    # la piscina de pelotas
    caja(objs, 472, 608, y0, y0 + 13, -30, -26, plast[2]); caja(objs, 472, 608, y0 + 13, y0 + 16, -31, -25, tubo[1]); rng = np.random.default_rng(944)
    for k, x in enumerate(np.arange(476, 606, 6.0)): bola(objs, x, y0 + 17.5 + (k * 5 % 4) * 0.8, -36, 3.6, plast[k % 4])
    for _ in range(12): bola(objs, rng.uniform(612, 730), y0 + 3, rng.uniform(-40, -10), 3, plast[int(rng.integers(5))])
    # puentes de tabla, colgados del techo
    for a, b, h in PUENTES:
        y = y0 + h
        for x in range(a, b, 8): caja(objs, x + 0.4, x + 7.6, y - 4, y, -40, 6, madera)
        for z in (-38, 3): caja(objs, a, b, y - 6, y - 4, z, z + 2, cuerda)
        for x in (a + 4, b - 6): caja(objs, x, x + 1.6, y, H - 24, -38, -36.4, cuerda)
        caja(objs, a + 4, b - 4, y + 26, y + 27.6, -38, -36.4, cuerda)
        for x in range(a + 12, b - 8, 12): caja(objs, x, x + 1, y, y + 26, -38, -37, cuerda)
    # el oso de la vitrina, de 2 m, sentado y con el relleno afuera
    oso(objs, OSO, y0, -26, 4.4, M.liso((0.34, 0.19, 0.09), brillo=0.05), M.liso((0.58, 0.45, 0.30)), negro)
    for a, h, q in ((-4, 27, 1.8), (4, 27, 1.8), (0, 25, 2.6), (-2, 21, 2.0), (2, 21, 2.0), (0, 31, 1.6)): bola(objs, OSO + a, y0 + h, -10, q, M.liso((0.70, 0.68, 0.62)))
    # canasta en cada borde del piso de arriba
    x = v0 - 34; caja(objs, x, x + 4, y1, y1 + 118, -50, -46, marco); caja(objs, x - 20, x + 30, y1 + 84, y1 + 118, -46, -44, plast[4])
    for q in ((x - 20, x + 30, 84, 86), (x - 20, x + 30, 116, 118), (x - 20, x - 18, 84, 118), (x + 28, x + 30, 84, 118), (x - 5, x + 15, 90, 91.5), (x - 5, x + 15, 104, 105.5), (x - 5, x - 3.5, 90, 105), (x + 13.5, x + 15, 90, 105)): caja(objs, q[0], q[1], y1 + q[2], y1 + q[3], -44, -43.6, plast[0])
    objs.append(T.Cilindro(x + 5, -32, 8, y1 + 88, y1 + 89.6, plast[0]))
    for k in range(-3, 4): caja(objs, x + 5 + k * 2.1, x + 5.7 + k * 2.1, y1 + 77, y1 + 88, -25, -24.6, plast[4])
    # --- letreros
    letrero(objs, "JUGUETES", 1440, y1 + 144, ZF + 4, (1.5, 0.35, 0.15)); letrero(objs, "DEPORTES", 128, y1 + 144, ZF + 4, (0.4, 0.9, 1.4))
    letrero(objs, "ATRIO", W - 48, y0 + 100, ZF + 2, (1.4, 1.10, 0.75))
    # la entrada desde el atrio, y la persiana de la antesala: baja hasta 1 m
    caja(objs, W - 38, W + 40, y0, y0 + 80, ZF, ZF + 1, negro); caja(objs, W - 44, W - 38, y0, y0 + 84, ZF, ZF + 14, marco); caja(objs, W - 44, W + 40, y0 + 80, y0 + 86, ZF, ZF + 14, marco)
    caja(objs, W - 16, W + 40, y0 + 80, y1 - 24, ZF, 6, canto)
    caja(objs, -40, 40, y0, y0 + 80, ZF, ZF + 1, negro); caja(objs, 40, 46, y0, y0 + 90, ZF, ZF + 14, marco); caja(objs, -40, 46, y0 + 80, y0 + 90, ZF, 6, raya)
    lama = T.Material(lambda p, n, u, v: np.array([0.36, 0.365, 0.38])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.35)
    caja(objs, -40, 40, y0 + 32, y0 + 80, ZF + 1, ZF + 10, lama); caja(objs, 0, 16, y0 + 32, y0 + 80, -40, 4, lama); caja(objs, -40, 40, y0 + 30, y0 + 35, ZF + 1, ZF + 12, raya); caja(objs, 0, 17, y0 + 30, y0 + 35, -40, 5, raya)
    caja(objs, -40, 16, y0 + 90, y1 - 24, ZF, 6, canto)
    luces.append(T.Luz((0.60, 0.05, 0.03), pos=(26, y0 + 22, -10), radio=20, sombra=False, corte=60)); luces.append(T.Luz((0.75, 0.38, 0.08), pos=(24, y0 + 96, 24), radio=26, sombra=False, corte=70))
    for x0, x1 in ((-40, 16), (W - 16, W + 40)): caja(objs, x0, x1, y1, H, ZF, 6, canto)
    for x in (96, 288, 1216, 1408, 1530):
        for y in (y1 + 140, y0 + 170): luces.append(T.Luz((0.80, 0.70, 0.54), pos=(x, y, 30), radio=70, sombra=False, corte=170))
    luces.append(T.Luz((1.0, 0.72, 0.36), pos=(800, y0 + h + 66, 44), radio=60, sombra=False, corte=190)); luces.append(T.Luz((0.46, 0.30, 0.62), pos=(560, y0 + 150, 50), radio=90, sombra=False, corte=240)); luces.append(T.Luz((0.46, 0.30, 0.62), pos=(1050, y0 + 150, 50), radio=90, sombra=False, corte=240))
    ls = [T.Luz((0.44, 0.43, 0.46), dir=(0.12, -0.55, -0.82))]
    return T.Escena(objs, ls + luces, ambiente=(0.060, 0.058, 0.066), ao=(5, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    e = escena()                                 # solo lo que alcanza a verse, dar sombra o alumbrar en esta franja
    e.objs = [q for q in e.objs if B.lim(q)[1][0] > x - 110 and B.lim(q)[0][0] < x + w + 110]
    e.luces = [q for q in e.luces if q.pos is None or abs(q.pos[0] - x - w / 2) < q.corte + w]
    im, a = T.render(e, o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.5, sat=1.15), a


def detras():
    """El muro y los estantes, armados con piezas idénticas: (imagen, alfa)."""
    im, al = np.zeros((H, W, 3)), np.zeros((H, W)); fr, mu = franjas(), muro()
    for k in (0, 1):
        alto = 200 if k == 0 else 176; base = F[k] - 8
        if k == 0:                               # por las bocas del piso de arriba se ve el mismo muro
            for a, b in BOCAS:
                for x in range(a, b, 16): im[F[1] - 16:F[1] + 24, x:x + 16] = mu[:40, x % 48:x % 48 + 16]; al[F[1] - 16:F[1] + 24, x:x + 16] = 1
        for a, b in ((0, VACIO[0]), (VACIO[1], W)):
            for x in range(a, b, 16): im[base - alto + 8:base, x:x + 16] = mu[200 - alto + 8:, x % 48:x % 48 + 16]; al[base - alto + 8:base, x:x + 16] = 1
    for x, k, filas in ESTANTES:
        for i, t in enumerate(filas):
            y = F[k] - 136 + i * 24; j = FRANJAS.index(t) * 24; im[y:y + 24, x:x + 96] = fr[j:j + 24]
    return im, al


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    im, al = [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]; di, da = detras()
    m = al > 0.5
    return [np.where(m[..., None], im, di), np.maximum(m, da)]


# --- el fondo: cielo con humo, la ciudad, el parque de diversiones apagado y los árboles de la calle ---
CAPAS = ((0, 80), (80, 112), (112, 200), (200, 256))


def capas():
    b = np.zeros((256, 512, 3)); cielo = patio.capas()[0]
    b[0:80] = cielo[8:88]; b[80:112] = cielo[92:124] * 0.95
    y, x = np.mgrid[0:88, 0:256].astype(float)
    base = b[108:112].mean((0, 1)); c = np.zeros((88, 256, 3)); g = (y / 88)[..., None]; c[:] = base * (1 - g) + np.array([0.20, 0.13, 0.30]) * g
    fierro, claro, osc = np.array([0.40, 0.34, 0.55]), np.array([0.55, 0.48, 0.68]), np.array([0.09, 0.08, 0.17])
    def pinta(m, col): c[m] = col
    def linea(x0, y0, x1, y1, w, col):
        L = np.hypot(x1 - x0, y1 - y0); t = (((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L ** 2).clip(0, 1); pinta(np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)) < w, col)
    # la montaña rusa, detrás
    for q in range(120, 256, 10):
        h = 46 + 18 * np.sin((q - 120) / 136 * 2 * np.pi * 1.5); linea(q, h, q, 88, 0.6, fierro * 0.62)
        h2 = 46 + 18 * np.sin((q - 110) / 136 * 2 * np.pi * 1.5); linea(q, h, min(255, q + 10), h2, 1.3, fierro * 0.8); linea(q, 88, min(255, q + 10), h2 + 14, 0.5, fierro * 0.5)
    # la rueda, parada: aros, rayos y cabinas; una cuelga de un lado
    cx, cy = 58, 42
    r = np.hypot(x - cx, y - cy); pinta((np.abs(r - 36) < 0.9) | (np.abs(r - 31) < 0.6), fierro)
    for k in range(12): an = k * np.pi / 6 + 0.13; linea(cx, cy, cx + 36 * np.cos(an), cy + 36 * np.sin(an), 0.55, fierro * 0.85)
    linea(cx, cy, cx - 20, 88, 1.5, claro); linea(cx, cy, cx + 20, 88, 1.5, claro); pinta(r < 4, claro)
    for k in range(12):
        an = k * np.pi / 6 + 0.13; u, v = cx + 36 * np.cos(an), cy + 36 * np.sin(an) + 3
        if k == 2: continue
        pinta((np.abs(x - u) < 3.6) & (np.abs(y - v) < 2.8), np.array(((0.46, 0.16, 0.24), (0.52, 0.42, 0.24), (0.22, 0.30, 0.55))[k % 3])); pinta((np.abs(x - u) < 2.4) & (np.abs(y - v + 0.6) < 1.1), osc)
    # carpas y casetas
    for a, w, h in ((104, 40, 22), (150, 30, 16), (196, 46, 26), (0, 26, 14)):
        m = (y > 88 - h + np.abs(x - a - w / 2) * h * 0.9 / w) & (np.abs(x - a - w / 2) < w / 2); s = (np.floor((x - a) / 5) % 2) > 0
        pinta(m & s, np.array([0.36, 0.13, 0.22])); pinta(m & ~s, np.array([0.40, 0.35, 0.48]))
    c[84:][(ruido.fbm(x / 7, y / 7, 2, 951)[84:] > 0.3)] = osc
    b[112:200] = np.tile(c, (1, 2, 1))
    # las copas de los árboles, sin hojas, y la reja
    y, x = np.mgrid[0:56, 0:256].astype(float); k = x / 256
    n = ruido.fbm(x / 13, y / 9, 4, 952) * (1 - k) + ruido.fbm((x - 256) / 13, y / 9, 4, 952) * k
    copa = 9 + 8 * np.sin(x / 256 * 2 * np.pi * 3) + 5 * np.sin(x / 256 * 2 * np.pi * 7 + 1)
    c = np.where((y > copa + (n - 0.5) * 26)[..., None], np.array([0.055, 0.075, 0.13]) + (n - 0.45).clip(0, 1)[..., None] * np.array([0.28, 0.42, 0.52]), osc)
    b[200:256] = np.tile(c, (1, 2, 1))
    return [np.clip(b, 0, 1)]


BANDAS = [(0, 80, 10, 26), (80, 112, 24, 0), (112, 200, 52, 0), (200, 256, 96, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "766", "321", "532", "754", "300", "511", "650", "125", "142")
PAL_NOCHE = ("000", "111", "112", "213", "223", "324", "334", "445", "001", "123", "235", "132", "422", "521", "542")


def iguala(im, al):
    """Lo que se repite, idéntico píxel a píxel: así comparte tiles y lo que se ahorra va al detalle."""
    def copia(x, a, w, y0, y1, dy=0):
        for q in (im, al): q[y0 + dy:y1 + dy, a:a + w] = q[y0:y1, x:x + w].copy()
    for x in range(0, W, 48): copia(1008, x, min(48, W - x), 0, 24)                              # techo
    for x in range(0, W, 48):
        if x + 48 <= HUECO[0] - 16 or x >= HUECO[1] + 16: copia(1488, x, min(48, W - x), F[0], H)      # canto del piso de abajo
    for a, b in ((0, BOCAS[0][0]), (BOCAS[0][1], VACIO[0]), (VACIO[1], BOCAS[1][0]), (BOCAS[1][1], W)):
        for x in range(a // 48 * 48, b, 48):
            for d in range(0, 48, 8):
                if a <= x + d < b: copia(1440 + d, x + d, 8, F[1] - 16, F[1] + 24)
    a, b = MUROS
    for y in range(F[1] + 40, F[0] - 24, 32): copia(a[0], a[0], 32, F[1] + 40, F[1] + 72, y - F[1] - 40)
    copia(a[0], b[0], 32, F[1] + 24, F[0])
    for q in (im, al):                           # el oso, simétrico; el tubo, por medias vueltas
        q[344:424, OSO:OSO + 40] = q[344:424, OSO - 40:OSO][:, ::-1].copy(); q[280:328, TUBO - 20:TUBO + 20] = q[328:376, TUBO - 20:TUBO + 20][:, ::-1].copy()
    for x in range(504, 600, 24): copia(480, x, 24, 392, 424)       # la piscina
    for a, b, h in GONDOLAS:                     # los tableros, parejos
        for x in range(a + 8, b - 8, 8): copia(a + 24, x, 8, F[0] - h - 8, F[0] - h + 8)
    m = TORRE[0] + TORRE[1]
    for q in (im, al):                           # el castillo, simétrico menos el letrero
        for y0, y1 in ((F[0] - 256, F[0] - 232), (F[0] - 208, F[0])): q[y0:y1, m // 2:TORRE[1] + 8] = q[y0:y1, TORRE[0] - 8:m // 2][:, ::-1].copy()


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_juguetes_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo = (z[n] for n in z.files)
    s = Sala("JUGUETES", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_NOCHE)]
    s.bandas, s.vfactor = BANDAS, 36
    s.fondo_max = 190
    s.fija_fondo = np.ones((32, 64), int)
    iguala(im, al); s.img, s.al = im, al.astype(float)
    s.kit_max = 780
    s.repetidos = 6
    y0, y1 = F
    s.nitido = [(1392, 1488, 32, 56), (80, 176, 32, 56), (1528, 1576, 312, 336), (768, 832, 192, 216),                       # letreros
                (OSO - 40, OSO + 40, 344, 424), (TUBO - 20, TUBO + 20, 280, 424), (392, 448, 72, 120),                             # oso, tobogán, canasta
                (0, 48, 328, 352), (0, 48, 376, 400), (920, 1000, 416, 432), (PASO[0], PASO[1], y0 - 72, y0 - 56), (480, 504, 392, 424), (1280, 1376, 136, 160), (TORRE[0] - 8, TORRE[1] + 8, 168, 192)] + [(a, b, y0 - h - 8, y0 - h + 8) for a, b, h in GONDOLAS]                 # persiana, hueco
    s.fija = np.zeros((H // 8, W // 8), int)
    for x, k, _ in ESTANTES: s.fija[(F[k] - 136) // 8:(F[k] - 16) // 8, x // 8:x // 8 + 12] = -1
    s.fija[3:F[0] // 8 - 2, VACIO[0] // 8:VACIO[1] // 8] = -1
    s.humo = dict(zonas=((448, 1), (800, 2), (1152, 3), (W + 1, 1)), y0=26, y1=78, bocas=[(520, 70), (700, 60), (900, 70), (1060, 60), (620, 280), (1040, 280)], alta=1)
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, F[0], H); pon(0, 16, 0, H); pon(W - 16, W, 0, H); pon(HUECO[0], HUECO[1], F[0], H, 0)
    for a, b in ((0, BOCAS[0][0]), (BOCAS[0][1], VACIO[0]), (VACIO[1], BOCAS[1][0]), (BOCAS[1][1], W)): pon(a, b, F[1], F[1] + 24)
    for a, b in MUROS: pon(a, b, F[1], F[0])
    for a, b, h in GONDOLAS + (TORRE, PASO) + PUENTES: pon(a, b, F[0] - h, F[0] - h + 8)
    pon(0, 16, F[0] - 80, F[0], 0); pon(W - 16, W, F[0] - 80, F[0], 0)
    r = dict(r0=F[0] // 8 - 10, r1=F[0] // 8 - 1)
    s.puertas = [dict(lado="der", c0=W // 8 - 2, c1=W // 8 - 1, **r), dict(lado="izq", c0=0, c1=1, **r)]
    s.extra = [("ABA", "UNA_VIA", "SALA_ELECTRONICA_L", 2, 1, F[0] // 8, H // 8 - 1, HUECO[0] // 8, HUECO[1] // 8 - 1)]      # el atajo del plano aprobado
    s.como = "juguetes"
    s.inicio = (W - 60, F[0])
    s.lugares = [("ENTRADA", W - 60, F[0]), ("CASTILLO", 800, F[0] - TORRE[2]), ("DEPORTES", 120, F[1]), ("PERSIANA", 100, F[0])]
    # los dos maniquíes de extra 1 están entre la mercancía cuando SERA vuelve con la Chispa
    s.cosas = [("COSA_RASTREADOR", 0, 800, 150), ("COSA_MANIQUI", 0, 660, F[0]), ("COSA_MANIQUI", 1, 1500, F[1]), ("COSA_MANIQUI", 1, 120, F[1])]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 juguetes.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0], (2, 4, 1))[:H, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :800], v[:, 800:]], 0)).resize((1600, 1792), 0).save(sys.argv[1])
