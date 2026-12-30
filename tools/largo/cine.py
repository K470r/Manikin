"""El cine en largo (sala 18): 3x2 pantallas a la escala de SERA, 32 px = 1 m. Al este de la escalera, cuando vuelve la luz.

  0..304      arriba, la cabina con el proyector encendido; abajo, el vestíbulo con la dulcería
  304..528    las gradas de butacas, que bajan de la cabina hacia la pantalla; el vestíbulo sigue por debajo
  528..624    el pie de las gradas: un parlante caído sirve para volver a subir
  624..960    la pantalla rota, con la cuenta de la película; debajo y por detrás, la persiana del ducto (Barrida)

Entre la cabina y la pantalla no hay pared: se ve el resto de la sala (plano B) en franjas, el techo, los cortinajes y las
filas de butacas, cada una a su paso. El haz del proyector va tramado sobre ese fondo."""
import multiprocessing as mp
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio import vista                            # noqa: E402
from atrio_sala import letrero                     # noqa: E402
from bodega import ZF, maniqui, per                # noqa: E402
from electronica import suave, usado               # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H = 960, 448
F = (424, 200)                                  # y (px de la sala) del piso de abajo y del de la cabina
CABINA = 304
GRADAS = tuple((304 + 40 * k, 344 + 40 * k, 224 + 24 * k) for k in range(4)) + ((464, 528, 320),)      # x0, x1, y de cada una
GRUESO = 24
PARLANTE = (560, 616, 48)                       # x0, x1, alto
TELA = (656, 880, 200, 344)                     # la pantalla: x0, x1, y0, y1
CUENTA = (736, 240)                             # el número, 64x64
CARRETES = ((216, 88), (248, 96))               # 32x32: los rollos que giran
LENTE = (296, 134)
ROJO, ORO = (0.40, 0.030, 0.035), (0.62, 0.42, 0.15)


def terciopelo(seed, per_=32):
    def color(p, n, u, v):
        k = 0.5 + 0.5 * np.sin(u / per_ * 8 * np.pi + 0.7 * np.sin(v / 40)); return np.array([0.48, 0.030, 0.045])[None] * (0.14 + 1.0 * k ** 1.5)[:, None]
    return per(T.Material(color, brillo=0.10), per_)


def alfombra(p, n, u, v):
    """Alfombra de cine: roja con rombos dorados, gastada."""
    z = p[:, 2]; i, j = (u % 32) - 16, ((z + 120) % 20) - 10; g = 0.6 + 0.55 * ruido.fbm((u % 160) / 9, z / 7, 4, 1407)
    d = np.abs(i) / 12 + np.abs(j) / 7; c = np.where(((d > 0.75) & (d < 1.05))[:, None], np.array([0.55, 0.36, 0.12]), np.array([0.36, 0.035, 0.045]))
    return c * g[:, None]


def butaca(objs, x, y, z, mats, k=0):
    """De perfil, mirando a la pantalla (a la derecha): 28 px de alto."""
    tela, negro, laton = mats
    caja(objs, x + 9, x + 22, y, y + 3, z, z + 14, negro); caja(objs, x + 13, x + 18, y + 3, y + 10, z + 2, z + 12, negro)
    if k == 0: caja(objs, x + 9, x + 26, y + 10, y + 15, z, z + 16, tela)
    else: caja(objs, x + 10, x + 15, y + 11, y + 26, z, z + 16, tela)          # el asiento levantado
    for q in range(5): caja(objs, x + 7 - q * 0.9, x + 11.5 - q * 0.9, y + 11 + q * 4.4, y + 15.6 + q * 4.4, z, z + 16, tela)
    caja(objs, x + 9, x + 23, y + 18, y + 20.5, z + 15, z + 18, negro); caja(objs, x + 20, x + 23, y + 18.5, y + 21, z + 15.5, z + 18.4, laton)


def afiche(objs, luces, x, y, tipo, mats):
    """Un afiche de 40x56 en su marco con luz. Los dibujos son de aquí: un planeta, una máscara y una ciudad."""
    _, negro, laton = mats
    def dib(p, n, u, v):
        i, j = (u - x) / 40 * 2 - 1, (v - y) / 56 * 2 - 1; c = np.zeros((len(u), 3)); d = np.hypot(i, (j - 0.1) * 1.4)
        if tipo == 0:
            c[:] = np.array([0.05, 0.07, 0.16]); c = np.where((d < 0.62)[:, None], np.array([0.70, 0.26, 0.10])[None] * (1.1 - 0.8 * np.clip(i + 0.3, 0, 1))[:, None], c)
            c = np.where((np.abs(j - 0.1 - i * 0.28) < 0.06)[:, None], np.array([0.75, 0.62, 0.35]), c)
        else:
            c[:] = np.array([0.42, 0.06, 0.05]) * 1.0; c = np.where((d < 0.60)[:, None], np.array([0.66, 0.62, 0.52])[None] * (1.05 - 0.5 * np.abs(i))[:, None], c)
            c = np.where((np.hypot((np.abs(i) - 0.27) * 1.2, (j - 0.18) * 2.6) < 0.20)[:, None], 0.02, c); c = np.where(((np.abs(i) < 0.26) & (np.abs(j + 0.22 - 0.5 * i * i) < 0.04))[:, None], 0.05, c)
        t = (j < -0.72) & (j > -0.86) & (np.abs(i) < 0.75) & ((np.floor((i + 1) * 9) % 3) > 0)
        return np.where(t[:, None], np.array([0.72, 0.62, 0.36]), c)
    caja(objs, x - 4, x + 44, y - 4, y + 60, ZF, ZF + 4, laton); caja(objs, x, x + 40, y, y + 56, ZF + 4, ZF + 4.5, T.Material(dib, brillo=0.5))
    caja(objs, x + 10, x + 30, y + 64, y + 66, ZF, ZF + 12, laton); caja(objs, x + 11, x + 29, y + 63, y + 64, ZF + 3, ZF + 11, M.emisor((1.4, 1.0, 0.55), 0.9))
    luces.append(T.Luz((0.75, 0.52, 0.26), pos=(x + 20, y + 58, ZF + 20), radio=24, corte=90))


def escena():
    objs, luces = [], []
    negro = M.liso((0.022, 0.02, 0.022), brillo=0.4); laton = M.metal(ORO, 999, seed=1401, brillo=1.3); acero = M.metal((0.36, 0.37, 0.39), 999, seed=1402, brillo=1.2)
    canto = per(M.concreto((0.30, 0.295, 0.30), seed=1403, grietas=False), 160); tela = M.liso((0.46, 0.035, 0.045), brillo=0.12); osc = M.metal((0.14, 0.14, 0.155), 999, seed=1404, brillo=0.8)
    mats = (tela, negro, laton); cort = terciopelo(1405); pisoc = T.Material(alfombra, brillo=0.08)
    ab, ar = H - F[0], H - F[1]                 # 24 y 248
    caja(objs, -40, W + 40, -30, ab - 3, ZF - 60, 38, canto); caja(objs, -40, W + 40, ab - 3, ab, ZF, 40, pisoc)
    caja(objs, -40, W + 40, H - 24, H + 30, -40, 6, canto); caja(objs, CABINA, 624, H - 27, H - 24, -44, 8, osc)
    # --- la losa de la cabina y las gradas
    caja(objs, -40, CABINA, ar - 24, ar - 2, ZF - 8, 4, canto); caja(objs, -40, CABINA, ar - 2, ar, ZF, 6, per(usado((0.26, 0.25, 0.25), 0, 160, 0, 60, 1406, mugre=0.4), 160))
    for k, (a, b, y) in enumerate(GRADAS):
        t = H - y; n = (b - a) // 32 if k == 4 else 1
        caja(objs, a, b, t - GRUESO, t - 2, ZF, 4, canto); caja(objs, a, b + 2, t - 2, t, ZF, 6, pisoc)
        caja(objs, b - 1, b + 2, t - 5, t - 2, 2, 6.5, laton); caja(objs, b - 8, b - 4, t - 9, t - 7, 4, 4.6, M.emisor((1.5, 0.95, 0.35), 1.0))     # la luz del escalón
        for i in range(n): butaca(objs, a + 6 + i * 32, t, -46, mats, int(k == 2)); butaca(objs, a + 6 + i * 32, t, -26, mats, 0)
    # --- la cabina: pared, latas de película, tablero, el proyector y la salida rota a las gradas
    pared = per(usado((0.27, 0.255, 0.25), 0, 160, 0, 200, 1408, mugre=0.45), 160)
    caja(objs, -40, CABINA - 8, ar, H - 24, ZF - 8, ZF, pared); caja(objs, -40, CABINA - 8, ar, ar + 34, ZF, ZF + 1, per(usado((0.15, 0.045, 0.045), 0, 160, 0, 60, 1409, mugre=0.4), 160)); caja(objs, -40, CABINA - 8, ar + 34, ar + 36, ZF, ZF + 3, laton)
    for q in range(3):                                                      # los estantes de latas
        y = ar + 44 + q * 24; caja(objs, 60, 140, y - 3, y, ZF, ZF + 18, osc)
        for i in range(6):
            if (q, i) in ((0, 4), (2, 1)): continue
            n = 2 + (q * 2 + i) % 3; [objs.append(T.Cilindro(67 + i * 13, ZF + 9, 6, y + j * 3.6, y + 3 + j * 3.6, (acero, laton, acero)[(i + j) % 3])) for j in range(n)]
    caja(objs, 152, 190, ar + 48, ar + 92, ZF, ZF + 5, osc)
    for q in range(3): caja(objs, 157 + q * 11, 163 + q * 11, ar + 54, ar + 68, ZF + 5, ZF + 6, negro); caja(objs, 159 + q * 11, 161 + q * 11, ar + 60 + q % 2 * 4, ar + 66 + q % 2 * 4, ZF + 6, ZF + 9, acero); caja(objs, 158 + q * 11, 162 + q * 11, ar + 76, ar + 80, ZF + 5, ZF + 6, M.emisor(((0.3, 1.2, 0.4), (1.5, 0.8, 0.15), (1.6, 0.12, 0.08))[q], 0.9))
    letrero(objs, "CABINA", 104, ar + 124, ZF + 4, (1.3, 0.95, 0.50))
    # el proyector: base, cuerpo, lente; los rollos se dibujan aparte porque giran
    caja(objs, 226, 270, ar, ar + 5, -52, -30, negro); caja(objs, 241, 255, ar + 5, ar + 38, -46, -36, osc)
    caja(objs, 212, 276, ar + 38, ar + 66, -52, -30, usado((0.30, 0.32, 0.33), 212, 276, ar, ar + 80, 1410, brillo=0.8, mugre=0.25)); caja(objs, 218, 238, ar + 43, ar + 60, -30, -29, osc); [caja(objs, 220, 236, ar + 45 + q * 4, ar + 46.6 + q * 4, -29, -28.6, negro) for q in range(4)]
    caja(objs, 244, 250, ar + 52, ar + 58, -30, -29, M.emisor((1.6, 0.9, 0.2), 1.0)); caja(objs, 254, 270, ar + 44, ar + 60, -30, -28.5, laton); caja(objs, 256, 268, ar + 46, ar + 58, -28.5, -28, negro)
    caja(objs, 276, 286, ar + 51, ar + 63, -47, -35, acero); caja(objs, 286, 290, ar + 50, ar + 64, -48, -34, negro); caja(objs, 290, 291, ar + 52, ar + 62, -46, -36, M.emisor((1.9, 1.8, 1.5), 1.0))
    caja(objs, 230, 234, ar + 66, ar + 98, -44, -40, osc); caja(objs, 262, 266, ar + 66, ar + 90, -44, -40, osc)
    luces.append(T.Luz((1.2, 1.1, 0.85), pos=(296, ar + 60, -20), radio=20, sombra=False, corte=84)); luces.append(T.Luz((0.80, 0.56, 0.32), pos=(110, H - 44, 0), radio=44, corte=190))
    caja(objs, 80, 140, H - 32, H - 27, ZF + 12, ZF + 26, M.emisor((1.3, 1.05, 0.65), 1.0)); caja(objs, 76, 144, H - 27, H - 24, ZF + 10, ZF + 28, osc)
    caja(objs, CABINA - 8, CABINA, ar + 88, H - 24, ZF, 4, canto); caja(objs, CABINA - 8, CABINA, ar, ar + 88, ZF, ZF + 8, canto); caja(objs, CABINA - 9, CABINA + 1, ar + 84, ar + 88, ZF, 5, laton)
    # --- el vestíbulo: paredes rojas con zócalo de madera, afiches, la dulcería y el letrero de la sala
    papel = per(T.Material(lambda p, n, u, v: np.array([0.33, 0.045, 0.05])[None] * (0.55 + 0.35 * ((u % 16) < 8) + 0.5 * (ruido.fbm(u / 12, v / 20, 4, 1411) - 0.3))[:, None], brillo=0.1), 160)
    madera = per(T.Material(lambda p, n, u, v: np.array([0.36, 0.20, 0.09])[None] * (0.5 + 0.8 * ruido.fbm(u / 4, v / 34, 4, 1412))[:, None] * np.where((u % 32) < 1.4, 0.35, 1.0)[:, None], brillo=0.4), 160)
    for a, b, top in ((-40, 304, ar - 24),) + tuple((a, b, H - y - GRUESO) for a, b, y in GRADAS):
        caja(objs, a, b, ab, ab + 34, ZF - 8, ZF + 1, madera); caja(objs, a, b, ab + 34, ab + 37, ZF - 8, ZF + 4, laton); caja(objs, a, b, ab + 37, top, ZF - 8, ZF, papel)
    caja(objs, 520, 528, ab, H - 320 - GRUESO, ZF, ZF + 24, madera); caja(objs, 518, 530, ab, ab + 4, ZF, ZF + 26, laton); caja(objs, 518, 530, ab + 74, ab + 80, ZF, ZF + 26, laton)
    for x, t in ((64, 0), (304, 1)): afiche(objs, luces, x, ab + 46, t, mats)
    # dulcería: mostrador con vitrina, la máquina de crispetas y el tablero
    a, b = 128, 280
    caja(objs, a, b, ab, ab + 30, ZF, ZF + 30, per(T.Material(lambda p, n, u, v: np.where(((u % 16) < 8)[:, None], np.array([0.50, 0.045, 0.04]), np.array([0.62, 0.56, 0.44])), brillo=0.3), 16)); caja(objs, a - 2, b + 2, ab + 30, ab + 34, ZF, ZF + 34, acero); caja(objs, a, b, ab, ab + 3, ZF + 30, ZF + 31, laton)
    x = 144                                                                 # la máquina: vidrio, crispetas y techo rojo
    maiz = T.Material(lambda p, n, u, v: np.array([0.80, 0.68, 0.36])[None] * (0.35 + 0.9 * ruido.valor(u / 2.2, v / 2.2, 1413))[:, None])
    caja(objs, x, x + 36, ab + 34, ab + 38, ZF + 4, ZF + 26, tela); caja(objs, x + 2, x + 34, ab + 38, ab + 66, ZF + 5, ZF + 6, M.emisor((0.9, 0.62, 0.26), 0.55)); [caja(objs, x + 2 + q * 4, x + 6.2 + q * 4, ab + 38, ab + 44 + (3, 6, 8, 9, 7, 8, 5, 2)[q], ZF + 6, ZF + 20, maiz) for q in range(8)]
    for q in (x, x + 34): caja(objs, q, q + 2, ab + 38, ab + 68, ZF + 22, ZF + 25, laton)
    caja(objs, x - 1, x + 37, ab + 66, ab + 74, ZF + 4, ZF + 26, tela); caja(objs, x + 4, x + 32, ab + 74, ab + 78, ZF + 6, ZF + 24, laton)
    luces.append(T.Luz((0.95, 0.62, 0.26), pos=(x + 18, ab + 56, ZF + 34), radio=22, sombra=False, corte=80))
    for q in range(4): objs.append(T.Cilindro(196 + q * 9, ZF + 20, 3.4, ab + 34, ab + 43, (tela, M.liso((0.62, 0.58, 0.48)))[q % 2]))      # vasos
    caja(objs, 240, 268, ab + 34, ab + 58, ZF + 6, ZF + 22, osc); [caja(objs, 243 + q * 8, 249 + q * 8, ab + 46, ab + 54, ZF + 22, ZF + 23, M.emisor(((1.4, 0.15, 0.1), (1.4, 0.9, 0.2), (0.3, 1.0, 0.5))[q], 0.55)) for q in range(3)]
    caja(objs, 188, 276, ab + 82, ab + 106, ZF, ZF + 4, negro)
    for q in range(3):
        for i in range(3): caja(objs, 192 + i * 28, 206 + i * 28 + q * 2, ab + 87 + q * 6, ab + 89 + q * 6, ZF + 4, ZF + 4.5, M.emisor((1.1, 0.85, 0.5), 0.6)); caja(objs, 210 + i * 28, 215 + i * 28, ab + 87 + q * 6, ab + 89 + q * 6, ZF + 4, ZF + 4.5, M.emisor((1.4, 0.4, 0.2), 0.7))
    letrero(objs, "DULCES", 204, ab + 118, ZF + 5, (1.6, 0.45, 0.18)); luces.append(T.Luz((0.55, 0.20, 0.08), pos=(204, ab + 116, -30), radio=30, sombra=False, corte=90))
    letrero(objs, "SALA >", 456, ab + 56, ZF + 4, (1.3, 0.95, 0.50))
    for x in (440, 484):                                                    # la fila: postes y cuerda
        objs.append(T.Cilindro(x, -44, 5, ab, ab + 2, laton)); objs.append(T.Cilindro(x, -44, 1.6, ab + 2, ab + 30, laton)); objs.append(T.Cilindro(x, -44, 2.6, ab + 30, ab + 33, laton))
    for q in range(11): t = q / 10; y = ab + 27 - 12 * (1 - (2 * t - 1) ** 2); caja(objs, 441 + t * 40, 445.5 + t * 40, y - 1.6, y + 1.6, -46, -42.5, tela)
    # las puertas de la escalera: una arriba y una abajo
    for y in (ab, ar): caja(objs, -40, 34, y, y + 80, ZF, ZF + 5, negro); caja(objs, 34, 41, y, y + 88, ZF, ZF + 18, laton); caja(objs, -40, 41, y + 80, y + 88, ZF, ZF + 18, laton); caja(objs, -40, 16, y + 80, y + 176 if y == ar else ar - 24, ZF, 6, canto)
    # --- el pie de las gradas: el parlante caído
    a, b, h = PARLANTE
    caja(objs, a, b, ab, ab + h, -44, 4, usado((0.13, 0.12, 0.125), a, b, ab, ab + h, 1415, brillo=0.4, mugre=0.3)); caja(objs, a, b, ab + h - 2, ab + h, -44, 5, osc)
    def cono(p, n, u, v, a=a):
        c = np.full((len(u), 3), 0.035)
        for cx, r in ((a + 17, 14), (a + 42, 9)):
            d = np.hypot(u - cx, v - ab - 23); k = np.where(d < r * 0.35, 0.16, 0.05 + 0.09 * (d / r)); c = np.where((d < r)[:, None], k[:, None], c); c = np.where((np.abs(d - r) < 1.1)[:, None], 0.30, c)
        return c
    caja(objs, a + 2, b - 2, ab + 4, ab + h - 5, 4, 4.6, T.Material(cono, brillo=0.3)); [caja(objs, q, q + 5, y, y + 5, 3, 5.4, acero) for q in (a, b - 5) for y in (ab, ab + h - 7)]
    # --- la pantalla: muro negro, cortinas, cenefa y faldón; lo proyectado se pinta aparte
    x0, x1, ya, yb = TELA; y0, y1 = H - yb - 8, H - ya - 8
    caja(objs, 624, W + 40, ab, H - 24, ZF - 8, ZF, M.liso((0.03, 0.022, 0.024)))
    caja(objs, x0 - 5, x1 + 5, y0 - 5, y1 + 5, ZF, ZF + 3, osc); caja(objs, x0, x1, y0, y1, ZF + 3, ZF + 4, M.liso((0.5, 0.5, 0.5)))
    for a, b in ((624, 656), (880, 912)): caja(objs, a, b, ab + 4, H - 56, ZF + 6, ZF + 14, cort); caja(objs, a, b, y0 + 20, y0 + 25, ZF + 14, ZF + 16, laton)
    caja(objs, 624, 912, H - 92, H - 24, ZF + 14, ZF + 20, cort); caja(objs, 624, 912, H - 96, H - 92, ZF + 14, ZF + 21, laton); caja(objs, 624, 912, y1 + 12, y1 + 15, ZF, ZF + 5, laton)
    caja(objs, 656, 880, ab + 4, y0 - 14, ZF + 2, ZF + 8, cort); caja(objs, 624, 912, y0 - 14, y0 - 8, ZF, ZF + 16, laton); caja(objs, 624, 912, ab, ab + 5, ZF, ZF + 18, madera)
    for q in range(640, 912, 32): caja(objs, q - 2, q + 3, ab + 1.5, ab + 3.5, ZF + 18, ZF + 18.6, M.emisor((1.5, 0.95, 0.35), 0.9))
    maniqui(objs, 700, -48, ab, M.liso((0.50, 0.45, 0.38), brillo=0.5))
    luces.append(T.Luz((0.62, 0.64, 0.66), pos=((x0 + x1) / 2, (y0 + y1) / 2, 60), radio=80, sombra=False, corte=230))
    # --- detrás de la pantalla: la persiana del ducto, a 1 m del piso
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.80, 0.36, 0.04]), np.array([0.04, 0.04, 0.04])), brillo=0.2)
    lama = T.Material(lambda p, n, u, v: np.array([0.36, 0.365, 0.38])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.35)
    caja(objs, 912, W + 40, ab, H - 24, ZF, ZF + 0.6, per(usado((0.24, 0.24, 0.25), 0, 160, 0, 60, 1416, mugre=0.5), 160))
    caja(objs, 924, W + 40, ab, ab + 80, ZF, ZF + 5, negro); caja(objs, 918, 924, ab, ab + 90, ZF, ZF + 14, osc); caja(objs, 918, W + 40, ab + 80, ab + 90, ZF, 6, raya)
    caja(objs, 924, W + 40, ab + 32, ab + 80, ZF + 5, ZF + 10, lama); caja(objs, W - 16, W + 40, ab + 32, ab + 80, -40, 4, lama); caja(objs, 924, W + 40, ab + 30, ab + 35, ZF + 1, ZF + 12, raya); caja(objs, W - 17, W + 40, ab + 30, ab + 35, -40, 5, raya)
    caja(objs, W - 16, W + 40, ab + 90, H - 24, ZF, 6, canto); letrero(objs, "DUCTO", 926, ab + 104, ZF + 22, (1.4, 0.80, 0.14)); luces.append(T.Luz((0.60, 0.38, 0.12), pos=(930, ab + 100, -20), radio=26, sombra=False, corte=100))
    ls = [T.Luz((0.24, 0.215, 0.22), dir=(0.1, -0.55, -0.82))]
    return T.Escena(objs, ls + luces, ambiente=(0.050, 0.042, 0.048), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.5, contraste=0.5, sat=1.12), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: el resto de la sala. Techo, muro con cortinajes y apliques, y cuatro filas de butacas, cada vez más cerca
FILAS_B = ((0, 48), (48, 144), (144, 168), (168, 196), (196, 256))
APLIQUE = (80, 56)                              # fila y columna del aplique, 16x24, cada 128 px: la corriente falla


def capas():
    b = np.zeros((256, 512, 3)); tela = M.liso((0.40, 0.03, 0.045), brillo=0.15); laton = M.metal(ORO, 999, seed=1420, brillo=1.1)
    # techo: vigas y paneles acústicos en perspectiva, a trazos
    y, x = np.mgrid[0:48, 0:128].astype(float); p = ((x % 64) < 60) & ((y % 16) < 13); b[:48] = np.tile(np.where(p[..., None], np.array([0.12, 0.075, 0.085]), np.array([0.035, 0.02, 0.025])) * (0.55 + 0.9 * (y / 47))[..., None], (1, 4, 1))
    # muro: cortinas entre pilastras doradas con su aplique
    y, x = np.mgrid[0:96, 0:128].astype(float); k = 0.5 + 0.5 * np.cos((x - 63.5) / 128 * 32 * np.pi); m = np.array([0.34, 0.03, 0.05])[None, None] * (0.16 + 0.75 * k ** 1.4)[..., None]
    pil = np.abs(x - 63.5) < 12; m = np.where(pil[..., None], np.array([0.22, 0.12, 0.075]) * (1.2 - 0.05 * np.abs(x - 63.5))[..., None], m); m = np.where((np.abs(np.abs(x - 63.5) - 11) < 1)[..., None], np.array([0.42, 0.27, 0.11]), m)
    d = np.hypot((x - 63.5) / 26, (y - 44) / 40); m = m + np.exp(-d * d * 1.6)[..., None] * np.array([0.62, 0.32, 0.10]) * (0.35 + 0.65 * k)[..., None]; m = np.where(((np.abs(x - 63.5) < 4) & (np.abs(y - 44) < 7))[..., None], np.array([1.0, 0.80, 0.45]), m)
    m = np.where(((np.abs(x - 63.5) < 5) & (y >= 51) & (y < 55))[..., None], np.array([0.45, 0.29, 0.10]), m); m = np.where((y < 4)[..., None], np.array([0.36, 0.23, 0.09]) * (1.2 - y / 5)[..., None], m); b[48:144] = np.tile(np.clip(m, 0, 1), (1, 4, 1))
    # butacas de espaldas, en filas: cada fila tapa el pie de la de atrás
    for (y0, y1), an, alto, luz in zip(FILAS_B[2:], (16, 32, 64), (22, 27, 44), (0.45, 0.65, 0.9)):
        h = y1 - y0; yy, xx = np.mgrid[0:h, 0:an].astype(float); u = (xx + 0.5) / an * 2 - 1; v = (yy + 1) / alto
        borde = np.abs(u) ** 5 + np.clip(1 - v * 2.4, 0, 1) ** 2.2
        s = (borde < 0.72) & (yy > 0); t = np.array([0.42, 0.035, 0.05])[None, None] * (0.45 + 0.75 * np.clip(1 - np.abs(u + 0.25), 0, 1) + 0.55 * np.exp(-((v - 0.16) / 0.10) ** 2))[..., None] * luz * (1.1 - 0.55 * np.clip(v, 0, 1))[..., None]
        fuera = np.array([0.05, 0.018, 0.028]) if y0 > 144 else np.array([0.10, 0.02, 0.03]); b[y0:y1] = np.tile(np.where(s[..., None], t, fuera), (1, 512 // an, 1))
    b = np.clip(b, 0, 1); f, c = APLIQUE; base = b[f:f + 24, c:c + 16]; osc = base * np.array([0.42, 0.30, 0.28])
    return [b, np.array([base * k + osc * (1 - k) for k in (1, 1, 0.2, 1, 0.1, 0.1, 0.8, 1)])]


BANDAS = [(0, 48, 56, 0), (48, 144, 84, 0), (144, 168, 112, 0), (168, 196, 140, 0), (196, 256, 176, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "665", "200", "300", "411", "321", "432", "543", "752", "500")
PAL_SALA = ("000", "100", "200", "201", "301", "311", "411", "211", "321", "432", "543", "642", "753", "111", "222")


def pelicula():
    """La tela proyectada, 224x144: la cuenta de la película, con un roto que deja ver la estructura. -> tela, cuadros del número"""
    x0, x1, y0, y1 = TELA; w, h = x1 - x0, y1 - y0; y, x = np.mgrid[0:h, 0:w].astype(float); cx, cy = CUENTA[0] + 32 - x0, CUENTA[1] + 32 - y0
    tono = lambda t: np.array([int(c) / 7 for c in t]); claro, medio, linea = tono("555"), tono("444"), tono("222")
    d = np.hypot(x - cx + 0.5, y - cy + 0.5)
    def base(ang):
        a = (np.degrees(np.arctan2(x - cx + 0.5, cy - y - 0.5)) % 360 < ang) & (d < 31); c = np.where(a[..., None], medio, claro)
        c = np.where(((np.abs(x - cx + 0.5) < 1) | (np.abs(y - cy + 0.5) < 1))[..., None], linea, c)
        return np.where(((np.abs(d - 58) < 1.2) | (np.abs(d - 50) < 1.2))[..., None], tono("665"), c)
    t = base(0); q = []
    for n in "321":
        im = Image.new("L", (64, 64)); ImageDraw.Draw(im).text((32, 33), n, font=ImageFont.load_default(54), fill=255, anchor="mm", stroke_width=1); m = np.asarray(im) > 110
        for k in range(4):
            r = base(90 * k)[cy - 32:cy + 32, cx - 32:cx + 32].copy(); som = np.roll(np.roll(m, 2, 0), 2, 1); r[som] = tono("333"); r[m] = tono("111"); q.append(r)
    # el roto, arriba a la derecha: bordes que cuelgan y, detrás, tubos
    bx, by = 178, 34; an = np.arctan2(y - by, x - bx); radio = 17 + 44 * (ruido.fbm(np.cos(an) * 1.6 + 9, np.sin(an) * 1.6 + 5, 3, 1430) - 0.3) + 3 * np.sin(an * 13) + 8 * np.sin(an - 0.6); dd = np.hypot((x - bx), (y - by) * 0.85); roto = dd < radio
    raja = (np.abs(x - (150 - (y - 50) * 0.5 + 3 * np.sin(y / 4))) < np.clip((y - 40) / 20, 0, 1) * np.clip((100 - y) / 30, 0, 2.2)) & (y > 46) & (y < 100); roto |= raja
    dentro = np.where((((x + y) % 22) < 3)[..., None], tono("222"), np.where(((x % 34) < 4)[..., None], tono("333"), tono("000")))
    orilla = (dd < radio + 3) & ~roto; t = np.where(orilla[..., None], tono("665"), t); t = np.where((roto & (dd > radio - 3) & (y > by))[..., None], tono("333"), t); t = np.where((roto & ~((dd > radio - 3) & (y > by)))[..., None], dentro, t)
    return t, np.array(q)


def carrete(k, r=15):
    """Un rollo de película de 32x32 que gira: aro, tres huecos y el eje. -> color, máscara"""
    y, x = np.mgrid[0:32, 0:32] - 15.5; d = np.hypot(x, y); a = np.arctan2(y, x) + k * np.pi / 6
    c = np.where((d > 12.6)[..., None], 5 / 7, 3 / 7) * np.ones(3); hueco = (d > 4) & (d < 11) & (np.abs(((a * 3 / 2 / np.pi) % 1) - 0.5) < 0.27)
    c = np.where(hueco[..., None], 1 / 7, c); c = np.where((d < 2.4)[..., None], np.array([5, 4, 3]) / 7, c)
    return c, d < r


def haz(im, al):
    """El haz del proyector: un punto claro de cada cuatro sobre lo transparente, entre la lente y la tela."""
    y, x = np.mgrid[0:H, 0:W]; t = (x - LENTE[0]) / (TELA[0] - LENTE[0]); a, b = LENTE[1] - 3 + t * (TELA[2] - LENTE[1]), LENTE[1] + 3 + t * (TELA[3] - LENTE[1])
    m = (x >= CABINA) & (x < TELA[0] - 32) & (y > a) & (y < b) & (al < 0.5) & (((x + 2 * (y % 2)) % 4) == 0) & (y % 2 == 0)
    return np.where(m[..., None], np.array([6, 6, 5]) / 7, im), np.where(m, 1.0, al)


def gris(im):
    """Lo casi gris, gris del todo: sin motas de color en el concreto y los metales."""
    g = im.mean(-1, keepdims=True); return np.where((im.max(-1) - im.min(-1) < 0.07)[..., None], np.where(g < 0.07, 0, g), im)


def compone(im, al):
    im, al = haz(im.copy(), al.copy()); x0, x1, y0, y1 = TELA; t, q = pelicula(); im[y0:y1, x0:x1] = t; im[CUENTA[1]:CUENTA[1] + 64, CUENTA[0]:CUENTA[0] + 64] = q[2]
    rollos = []
    for x, y in CARRETES: z = np.s_[y:y + 32, x:x + 32]; rollos.append(np.array([np.where(m[..., None], c, im[z]) for c, m in (carrete(k) for k in range(4))])); im[z] = rollos[-1][0]
    return im, al, q, rollos


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_cine_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, aplique = (z[n] for n in z.files)
    im, al, numeros, rollos = compone(gris(im), al)
    s = Sala("CINE", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_SALA)]
    s.bandas, s.vfactor = BANDAS, 36
    s.anim, s.anim_cada = [(aplique, [(APLIQUE[0] // 8, (APLIQUE[1] + 128 * q) // 8) for q in range(4)])], 10
    s.anim_kit = [(numeros, [(CUENTA[1] // 8, CUENTA[0] // 8)])] + [(q, [(y // 8, x // 8)]) for (x, y), q in zip(CARRETES, rollos)]
    s.kit_cada = [14, 4, 4]                     # el número, un segundo cada uno
    s.fondo_max = 190
    s.fija_fondo = np.ones((32, 64), int)
    s.img, s.al = im, al
    for x, y, n in ((*CUENTA, 64),) + tuple((*q, 32) for q in CARRETES): s.al[y:y + n, x:x + n] = 0      # los que cambian llevan sus propios tiles
    s.kit_max = 800
    s.nitido = [(72, 136, 56, 72), (208, 296, 120, 160), (168, 232, 288, 304), (136, 184, 344, 384), (72, 104, 312, 368), (304, 344, 312, 368), (424, 480, 344, 368),
                (304, 344, 184, 248), (TELA[0], TELA[1], TELA[2], TELA[3]), (PARLANTE[0], PARLANTE[1], F[0] - 56, F[0]), (904, 944, 304, 320), (912, 960, 320, 408), (152, 192, 104, 152), (240, 272, 352, 384), (432, 496, 384, 424), (688, 712, 352, 416), (184, 280, 304, 336)]
    s.fija = np.zeros((H // 8, W // 8), int)
    s.sombra = np.zeros((H // 8, W // 8), bool)
    s.humo = dict(zonas=((304, 1), (W + 1, 2)), y0=26, y1=78, bocas=[(400, 60), (520, 70), (760, 90), (240, 262)], alta=1)
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, F[0], H); pon(0, 16, 0, H); pon(W - 16, W, 0, H); pon(0, CABINA, F[1], F[1] + 24)
    for a, b, y in GRADAS: pon(a, b, y, y + GRUESO)
    pon(PARLANTE[0], PARLANTE[1], F[0] - PARLANTE[2], F[0])
    def lado(k, der):
        a = W - 16 if der else 0; pon(a, a + 16, F[k] - 80, F[k], 0)
        return dict(lado="der" if der else "izq", r0=F[k] // 8 - 10, r1=F[k] // 8 - 1, c0=a // 8, c1=a // 8 + 1)
    s.puertas = [lado(1, 0), lado(0, 0), lado(0, 1)]
    s.como = "cine"
    s.inicio = (60, F[1])
    s.lugares = [("CABINA", 60, F[1]), ("VESTIBULO", 60, F[0]), ("GRADAS", 480, 320), ("PANTALLA", 640, F[0]), ("DUCTO", 900, F[0])]
    s.cosas = [("COSA_MANIQUI", 0, 500, 320), ("COSA_MANIQUI", 0, 800, F[0]), ("COSA_RASTREADOR", 0, 580, 250)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 cine.py salida.png
    i, a = trazar(1); i, a, *_ = compone(i, a); b = np.tile(capas()[0], (2, 2, 1))[:H, :W]; b[224:] = capas()[0][24:248, :][:, np.arange(W) % 512]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(v).resize((W * 2, H * 2), 0).save(sys.argv[1])
