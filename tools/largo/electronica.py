"""Electrónica en largo (sala 5): 3 pantallas a la escala de SERA, 32 px = 1 m. Está encima del piso de ventas.

  0..272      televisión y sonido: el muro de televisores con estática, parlantes, el sofá de la demostración
  288..352    el piso roto, que cae al piso de ventas; detrás, la vitrina de la Chispa, que se ve desde abajo
  352..704    más televisores, el cable pelado, lavadoras y el altillo de cajas con las neveras debajo
  704..928    celulares en su mostrador y el escaparate hacia el atrio
  928..960    la salida al atrio

Se entra por la derecha. La Chispa salta entre la vitrina y los cables del techo: se toma cruzando el hueco de un salto.
Caer por el hueco es el atajo de vuelta. Mismos recursos que tools/largo/ventas.py."""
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
from bodega import CIAN, H, PISO, ZF, per          # noqa: E402
from atrio_sala import rota as rota_punta          # noqa: E402
from ventas import _letras, _texto, caja          # noqa: E402

W = 960
HUECO = (288, 352)                              # justo encima del techo roto del piso de ventas (928 a 992 allá)
PARLANTES = (24, 56, 40)                        # x0, x1, alto
CABLE = (424, 472)                              # donde quema
LAVADORAS = (512, 576, 32)
ALTILLO = (592, 704, 80, 88)
MOSTRADOR = (744, 792, 32)
VIDRIO = (808, 912)
SALE = 928
VENT = (424, 608)                               # ventanas altas, de 80 px
# el muro de televisores: x (múltiplo de 8) de cada pantalla de 24x16 y su fila; los dibujos, por fila
TV_X = tuple(range(72, 264, 32)) + (368,)
TV_FILAS = (16, 40, 64, 88)                     # alto de la pantalla sobre el piso, en la imagen (múltiplo de 8)
TV = ("e   c. ", "caab.a.", "a.ebcab", "b   ae.")     # a: nieve, b: barras de ajuste, c: azul sin señal, .: apagado, e: roto, espacio: falta
GRANDE = (108, 188, 90, 134)                    # la pantalla de la demostración


def pantalla(x, y, z=20): return x + 0.0, y - 0.15 * (-ZF - z)    # la cámara mira desde arriba: dónde va para que caiga en el tile


def suave(luces, color, pos, radio, corte, r=9):
    """Una luz de tubo: cuatro puntos juntos, para que la sombra tenga borde blando."""
    for dx, dz in ((-r, -r * 0.6), (r * 0.4, -r), (-r * 0.4, r), (r, r * 0.6)):
        luces.append(T.Luz(np.array(color) / 4, pos=(pos[0] + dx, pos[1], pos[2] + dz), radio=radio, corte=corte))


def usado(base, x0, x1, y0, y1, seed, brillo=0.5, reflejo=0.0, veta=0.0, mugre=0.5):
    """Plástico o chapa de una pieza: se redondea hacia los bordes, tiene un reflejo vertical, rayones y mugre abajo."""
    base = np.array(base, float); w, h = x1 - x0, y1 - y0
    def color(p, n, u, v):
        a, b = ((u - x0) / w).clip(0, 1), ((v - PISO - y0) / h).clip(0, 1)
        k = 0.80 + 0.30 * np.exp(-((a - 0.30) / 0.16) ** 2) + 0.10 * b
        k = k * (1 - 0.40 * np.exp(-np.minimum(a, 1 - a) * w / 1.3)) * (1 - 0.30 * np.exp(-np.minimum(b, 1 - b) * h / 1.3))
        m = (ruido.fbm(u / 7, v / 11, 4, seed) * 1.5 - 0.45 + (1 - b) * 0.45).clip(0, 1) * mugre
        c = base[None] * (k * (1 + veta * (ruido.valor(u * 1.4, v / 26, seed + 1) - 0.5)))[:, None]
        return c * (1 - m)[:, None] + np.array([0.075, 0.062, 0.05])[None] * m[:, None]
    return T.Material(color, relieve=lambda u, v: ruido.fbm(u / 3, v / 3, 2, seed + 2) * 0.4, escala_relieve=0.35, brillo=brillo, dureza=34, reflejo=reflejo)


def televisor(objs, x, y, w, h, tipo, seed):
    """Un televisor de tubo: caja honda, marco grueso con su rejilla y vidrio curvo. x, y: esquina de la pantalla en la imagen."""
    x, y = pantalla(x, y)
    base = (0.27, 0.28, 0.285)
    a, b, c, d = x - 3, x + w + 3, y - 4, y + h + 2.4
    caja(objs, a, b, c, d, ZF, ZF + 18, usado(base, a, b, c, d, 340, brillo=0.4, mugre=0.3))
    for q in ((a, x, c, d), (x + w, b, c, d), (a, b, y + h, d), (a, b, c, y)): caja(objs, *q, ZF + 18, ZF + 21, usado(base, a, b, c, d, 347, brillo=0.5, mugre=0.3))
    for k in range(3): caja(objs, x + 2 + k * 3, x + 3.6 + k * 3, c + 1.2, c + 2.6, ZF + 21, ZF + 21.4, M.liso((0.03, 0.03, 0.035)))
    if tipo != ".": caja(objs, b - 6, b - 4.6, c + 1.2, c + 2.6, ZF + 21, ZF + 21.4, M.emisor((1.2, 0.25, 0.12) if tipo == "e" else (0.3, 1.1, 0.5), 0.8))
    def curvo(u, v):
        p, q = (u - x) / w * 2 - 1, (v - PISO - y) / h * 2 - 1
        return ((1.08 - p ** 6) * (1.08 - q ** 6)).clip(0, 1) * (1 - 0.25 * (p * p + q * q))
    if tipo in "ab": mat = M.emisor((0.34, 0.40, 0.46), 0.7, curvo)
    elif tipo == "c": mat = M.emisor((0.06, 0.24, 0.42), 0.9, lambda u, v: curvo(u, v) * (0.72 + 0.28 * (v % 2 < 1)))
    else:
        def vid(p, n, u, v):                     # apagado: el cuarto se refleja en el vidrio
            k = curvo(u, v); s = (u - x) / w + (v - PISO - y) / h * 0.7
            c = np.array([0.045, 0.058, 0.066])[None] * k[:, None] + np.exp(-((s - 0.45) / 0.13) ** 2)[:, None] * k[:, None] * np.array([0.10, 0.13, 0.145])
            if tipo == "e":
                f1, f2 = ruido.celdas((u - x) / 7 + seed, (v - y) / 7, seed)
                c = np.where(((f2 - f1) < 0.10)[:, None], np.array([0.30, 0.34, 0.36]), c); c = np.where((f1 < 0.22)[:, None], 0.008, c)
            return c
        mat = T.Material(vid, brillo=0.9, dureza=60)
    caja(objs, x, x + w, y, y + h, ZF + 18, ZF + 19.6, mat)


def pared():
    """Los paneles ranurados de las tiendas, viejos; arriba, el muro con humedad. La misma pared oscura que se ve desde ventas."""
    muro = M.yeso((0.21, 0.24, 0.265), 0.9, seed=303)
    def color(p, n, u, v):
        a = v - PISO
        r = a % 8; tono = 0.86 + 0.24 * ruido.valor(np.floor(u / 64 * 2) % 2, np.floor(a / 8) % 16, 305)
        s = ruido.fbm((u % 64) / 9, a / 30, 4, 306)
        c = np.array([0.27, 0.31, 0.335])[None] * (tono * (0.72 + 0.5 * s))[:, None]
        c = np.where((r < 1.5)[:, None], c * 0.28, np.where((r < 2.6)[:, None], c * 1.35, c))
        c = np.where(((u % 64) < 1.2)[:, None], c * 0.4, c)
        c = np.where((a > 122)[:, None], muro.color(p, n, u, v), c)
        c = np.where(((a > 119) & (a <= 122))[:, None], np.array([0.33, 0.35, 0.36]) * (0.8 + 0.4 * s)[:, None], c)
        z = np.exp(-np.abs(a - 6) / 9) * ruido.fbm((u % 64) / 5, a / 7, 3, 307)
        return np.where((a < 6)[:, None], np.array([0.055, 0.055, 0.06]), c * (1 - 0.7 * z.clip(0, 1))[:, None])
    return per(T.Material(color, relieve=lambda u, v: ruido.fbm(u / 3, v / 3, 2, 308) * 0.5, escala_relieve=0.4, brillo=0.10), 64)


def nevera(objs, x, w, h, col, abierta, seed):
    if abierta:
        caja(objs, x, x + w, 0, h, ZF, -40, usado(col, x, x + w, 0, h, seed))
        def dentro(u, v):
            r = (v - PISO - 4) % 13
            return np.where(r < 1.3, 0.55, 0.30 + 0.35 * np.exp(-((v - PISO - h + 6) / 15) ** 2) + 0.12 * ruido.fbm(u / 5, v / 5, 3, seed))
        caja(objs, x + 2, x + w - 2, 4, h - 3, -40, -39.6, M.emisor((0.52, 0.66, 0.70), 0.55, dentro))
        for q in ((x, x + 2, 0, h), (x + w - 2, x + w, 0, h), (x, x + w, h - 3, h), (x, x + w, 0, 4)): caja(objs, *q, -40, -30, usado(col, x, x + w, 0, h, seed + 1))
        for a, b, c in ((x + 5, 4, 7), (x + 12, 5, 5), (x + 7, 17, 6)): objs.append(T.Cilindro(a, -36, 1.8, PISO + b, PISO + b + c, M.liso((0.42, 0.30, 0.16), brillo=0.6)))
        caja(objs, x + w, x + w + 2.6, 2, h - 1, -36, -12, usado(col, x, x + w, 0, h, seed + 2))
        return
    for y0, y1 in ((2, h * 0.62), (h * 0.62 + 1.4, h)):
        caja(objs, x, x + w, y0, y1, ZF, -34, usado(col, x, x + w, y0, y1, seed, brillo=0.9, veta=0.25))
        caja(objs, x + 2.4, x + 4, y0 + (y1 - y0) * 0.35, y1 - 4, -34, -31, M.metal((0.45, 0.47, 0.48), 999, seed=seed, brillo=1.3))
    caja(objs, x + 1, x + w - 1, 0, h - 1, ZF, -35, M.liso((0.03, 0.03, 0.03)))


def lavadora(objs, x, seed):
    cuerpo = usado((0.50, 0.52, 0.52), x, x + 31, 0, 30, seed, brillo=0.7)
    caja(objs, x, x + 31, 1.5, 30, -34, 0, cuerpo); caja(objs, x + 2, x + 29, 0, 2, -32, -2, M.liso((0.03, 0.03, 0.03)))
    caja(objs, x - 0.5, x + 31.5, 30, 32, -35, 1, usado((0.60, 0.62, 0.62), x, x + 32, 26, 32, seed + 1, brillo=0.8, mugre=0.25))
    caja(objs, x + 1.5, x + 29.5, 24.5, 29, 0, 0.8, usado((0.20, 0.21, 0.23), x, x + 31, 24, 29, seed + 2))
    caja(objs, x + 3, x + 9, 25.6, 28, 0.8, 1.2, M.liso((0.40, 0.42, 0.42), brillo=0.5))
    for k in (20, 25): caja(objs, x + k, x + k + 2.6, 25.4, 28, 0.8, 2.4, M.metal((0.5, 0.5, 0.52), 999, brillo=1.2))
    chapa = cuerpo.color
    def puerta(p, n, u, v):                      # el aro cromado, el vidrio hondo y la ropa que quedó dentro
        dx, dy = u - x - 15.5, v - PISO - 13
        r = np.hypot(dx, dy); luz = (dy - dx) / np.maximum(r, 0.1)
        c = chapa(p, n, u, v)
        c = np.where((r < 10.4)[:, None], c * 0.35, c)
        c = np.where((r < 9.6)[:, None], np.array([0.40, 0.42, 0.44]) * (0.75 + 0.55 * luz)[:, None], c)
        ropa = ruido.fbm(u / 3.2, v / 3.2, 3, seed)
        c = np.where((r < 7.4)[:, None], np.array([0.05, 0.065, 0.075]) + (ropa * (dy < 0.5))[:, None] * np.array([0.20, 0.11, 0.08]), c)
        return c + ((r < 6.4) & (r > 4.4) & (luz > 0.75))[:, None] * np.array([0.32, 0.36, 0.38])
    caja(objs, x + 4, x + 27, 2.2, 23.8, 0, 0.8, T.Material(puerta, brillo=0.6))


def escena():
    objs, luces = [], []
    acero = M.metal((0.34, 0.355, 0.37), 999, seed=304, brillo=1.1)
    negro = M.liso((0.022, 0.022, 0.026), brillo=0.4)
    canto = per(M.concreto((0.36, 0.355, 0.35), seed=210), 64)
    hierro = M.metal((0.34, 0.20, 0.13), 999, seed=211, brillo=0.5)
    piso = per(M.marmol((0.33, 0.345, 0.36), (0.13, 0.135, 0.145), losa=16, seed=212, reflejo=0.22), 64)
    h0, h1 = HUECO
    rng = np.random.default_rng(315)
    # el piso, roto en el hueco; por él sube la luz cálida del piso de ventas
    for a, b in ((-40, h0), (h1, W + 40)):
        objs.append(T.Caja((a, -10, -120), (b, PISO - 3, 38), canto)); objs.append(T.Caja((a, PISO - 3, -120), (b, PISO, 40), piso))
    objs.append(T.Caja((h0, -10, -120), (h1, PISO, -36), piso)); objs.append(T.Caja((h0, -10, -38), (h1, PISO - 2, -34), canto))
    objs.append(T.Caja((h0, -14, -34), (h1, 0, 40), M.emisor((0.30, 0.14, 0.06), 0.4, lambda u, v: 0.4 + 0.6 * ruido.fbm(u / 9, v / 9, 3, 316))))
    for x, s in ((h0, 1), (h1, -1)): rota_punta(objs, x, s, 2, PISO, canto, hierro, 314)
    for _ in range(26):
        x = rng.choice((rng.uniform(236, 284), rng.uniform(352, 404))); w = rng.uniform(1.5, 8); z = rng.uniform(-44, -12)
        caja(objs, x, x + w, 0, rng.uniform(1, 5), z, z + rng.uniform(3, 9), canto)
    # paredes
    par = pared(); va, vb = 132, 164
    g0, g1, ya, yb = VIDRIO + (10, 120)
    borde = [-20] + [v for x in VENT for v in (x, x + 80)] + [g0 - 8]
    caja(objs, -20, g0 - 8, 0, va, ZF - 6, ZF, par); caja(objs, -20, g0 - 8, vb, 210, ZF - 6, ZF, par)
    for a, b in zip(borde[0::2], borde[1::2]): caja(objs, a, b, va, vb, ZF - 6, ZF, par)
    for x in VENT:
        for q in ((x - 3, x + 83, va - 3, va), (x - 3, x + 83, vb, vb + 3), (x - 3, x, va, vb), (x + 80, x + 83, va, vb), (x + 26, x + 28, va, vb), (x + 53, x + 55, va, vb)):
            caja(objs, *q, ZF, ZF + 4, acero)
    caja(objs, -40, 16, 0, 210, ZF, 12, canto)
    caja(objs, g0 - 8, W + 40, yb, 210, ZF - 6, ZF, par); caja(objs, g0 - 8, W + 40, 0, ya, ZF - 6, ZF, par)
    caja(objs, g0 - 8, g0, ya, yb, ZF - 6, ZF, par); caja(objs, g1, W + 40, ya, yb, ZF - 6, ZF, par)
    for x in (g0, g0 + 34, g0 + 69, g1 - 3): caja(objs, x, x + 3, ya, yb, ZF, ZF + 4, acero)
    for y in (ya - 3, yb): caja(objs, g0 - 2, g1 + 2, y, y + 3, ZF, ZF + 5, acero)
    pilar = per(M.yeso((0.34, 0.345, 0.34), 1.0, seed=309), 14)
    for x in (264, 400, 712):
        caja(objs, x, x + 14, 0, 210, ZF, ZF + 18, M.yeso((0.34, 0.345, 0.34), 1.0, seed=309)); caja(objs, x - 1, x + 15, 0, 9, ZF, ZF + 20, M.metal((0.16, 0.165, 0.17), 999, brillo=0.8))
        objs.append(T.Cilindro(x + 4, ZF + 20, 1.2, PISO + 9, 204, acero))
    # el muro de televisores: repisas de metal con los aparatos apilados, cables sueltos y dos huecos
    caja(objs, 64, 260, 5, 118, ZF, ZF + 1, M.metal((0.08, 0.085, 0.09), panel=32, seed=310, brillo=0.3))
    for y in TV_FILAS:
        for a, b in ((64, 260), (362, 398)): caja(objs, a, b, y - 11.6, y - 10, ZF, ZF + 22, acero)
    for f, y in enumerate(TV_FILAS):
        for c, x in enumerate(TV_X):
            tipo = TV[f][c]
            if tipo != " ": televisor(objs, x, y, 24, 16, tipo, 340 + f * 11 + c * 5)
            elif f < 3:
                for k in range(4): caja(objs, x + 3 + k * 5, x + 4.2 + k * 5, y - 8 + k % 2 * 3, y + 14, ZF + 5, ZF + 6, M.liso(((0.04, 0.04, 0.04), (0.35, 0.10, 0.07))[k % 2]))
    # la pantalla grande, partida: solo le queda un lado encendido
    x0, x1, y0, y1 = GRANDE
    caja(objs, x0 - 3, x1 + 3, y0 - 3, y1 + 3, ZF, ZF + 8, usado((0.11, 0.115, 0.12), x0 - 3, x1 + 3, y0 - 3, y1 + 3, 360, mugre=0.2))
    def rota(u, v):
        f1, f2 = ruido.celdas((u - x0) / 25, (v - PISO - y0) / 25, 361)
        lado = ((u - x0) / (x1 - x0) * 1.3 - 0.1 + 0.25 * ruido.fbm(u / 8, v / 8, 3, 362)).clip(0, 1)
        k = 0.08 + 0.42 * lado ** 1.5 * (0.75 + 0.25 * (np.floor(v) % 2))
        return np.where((f2 - f1) < 0.045, 0.55 * lado + 0.18, k * (0.7 + 0.5 * f2.clip(0, 1)))
    caja(objs, x0, x1, y0, y1, ZF + 8, ZF + 8.5, M.emisor((0.10, 0.36, 0.52), 0.85, rota))
    letras = _letras("SONIDO")                                                                          # letrero de tubo
    caja(objs, 192, 248, 123.9, 139.9, ZF, ZF + 6, usado((0.10, 0.10, 0.11), 192, 248, 123, 140, 363))
    caja(objs, 196, 244, 127.9, 135.9, ZF + 6, ZF + 6.4, M.emisor((0.4, 1.0, 1.3), 0.95, lambda u, v: _texto(letras, u - 196, PISO + 135.9 - v, 1)))
    # parlantes apilados: se sube uno a ellos
    a, b, h = PARLANTES
    for k, (y0, y1) in enumerate(((0, 25), (25.6, h))):
        madera = usado((0.46, 0.30, 0.19), a, b, y0, y1, 364 + k, brillo=0.35, veta=0.7, mugre=0.3)
        caja(objs, a, b, y0, y1, -36, 0, madera)
        def conos(p, n, u, v, y0=y0, y1=y1, chicos=k, a=a, b=b):
            c = np.array([0.17, 0.175, 0.18])[None] * (0.8 + 0.5 * ((np.floor(u) + np.floor(v)) % 2))[:, None]
            for q, w, r in ((((a + b) / 2, 12.5, 9.5),) if not chicos else ((a + 9, 32.8, 4.6), (b - 9, 32.8, 4.6))):
                dx, dy = u - q, v - PISO - w; d = np.hypot(dx, dy); luz = (dy - dx) / np.maximum(d, 0.1)
                c = np.where((d < r)[:, None], np.array([0.50, 0.52, 0.53]) * (0.65 + 0.5 * luz)[:, None], c)
                c = np.where((d < r - 1.3)[:, None], np.array([0.20, 0.205, 0.21]) * (0.9 - 0.7 * luz * d / r)[:, None], c)
                c = np.where((d < r * 0.33)[:, None], np.array([0.40, 0.41, 0.42]) * (0.8 + 0.7 * luz)[:, None], c)
            return c
        caja(objs, a + 2, b - 2, y0 + 1.6, y1 - 1.6, 0, 0.6, T.Material(conos, brillo=0.2))
    # el sofá de la demostración: cojines hundidos, tela gastada
    def tela(p, n, u, v):
        s = (u - 119) % 19.4 / 19.4; b = ((v - PISO - 3) / 22).clip(0, 1)
        k = (0.45 + 0.75 * np.sin(s * np.pi) ** 0.5) * (0.62 + 0.5 * b) * (0.75 + 0.5 * ruido.fbm(u / 4, v / 4, 3, 366))
        k = np.where(np.abs(v - PISO - 13) < 0.9, k * 0.4, k)
        return np.array([0.56, 0.30, 0.20])[None] * k[:, None]
    tela = T.Material(tela, relieve=lambda u, v: ruido.fbm(u / 2, v / 2, 2, 367), escala_relieve=0.5, brillo=0.12)
    caja(objs, 119, 177, 3, 13, -34, -8, tela); caja(objs, 119, 177, 11, 24, -36, -24, tela); caja(objs, 122, 174, 0, 3, -34, -10, negro)
    for x in (115, 181): objs.append(T.Cilindro(x, -12, 4.4, PISO + 1, PISO + 17, tela)); caja(objs, x - 4.4, x + 4.4, 1, 17, -36, -12, tela)
    # un televisor caído y reventado, bajo las repisas
    caja(objs, 478, 506, 0, 21, -24, -4, usado((0.30, 0.31, 0.315), 478, 506, 0, 21, 368)); caja(objs, 481, 503, 4, 19, -4, -3.6, M.vidrio((0.03, 0.035, 0.04), roto=1.0, seed=369))
    # la vitrina de la Chispa, reventada, y los cables del techo que la alimentan
    caja(objs, 302, 332, 0, 12, ZF + 2, ZF + 22, usado((0.23, 0.24, 0.25), 302, 332, 0, 12, 370, brillo=0.9))
    caja(objs, 304, 330, 12, 40, ZF + 2, ZF + 3, M.emisor((0.16, 0.50, 0.62), 0.8, lambda u, v: 0.10 + 0.9 * np.exp(-(((u - 317) / 11) ** 2 + ((v - PISO - 27) / 11) ** 2))))
    for q in ((302, 304, 12, 42), (330, 332, 12, 36), (302, 318, 40, 43)): caja(objs, *q, ZF + 2, ZF + 22, acero)
    objs.append(T.Cilindro(317, ZF + 10, 5, PISO + 12, PISO + 15, acero)); objs.append(T.Cilindro(317, ZF + 10, 2, PISO + 15, PISO + 24, hierro)); objs.append(T.Cilindro(317, ZF + 10, 4, PISO + 24, PISO + 26, acero))
    for k in range(6): caja(objs, 305 + k * 4.2, 307 + k * 4.2, 12, 14 + (k * 7) % 5, ZF + 20, ZF + 21, M.vidrio((0.20, 0.28, 0.30)))
    for x, y, d in ((316, 118, 0), (300, 134, 5), (329, 128, 9), (340, 144, 3), (308, 150, 7)):
        objs.append(T.Cilindro(x, -26 - d, 0.9, PISO + y, 200, negro)); objs.append(T.Cilindro(x, -26 - d, 1.0, PISO + y - 3, PISO + y, M.liso((0.75, 0.40, 0.16), brillo=1.0)))
    objs.append(T.Cilindro(316, -26, 1.0, PISO + 114, PISO + 117, M.emisor((0.9, 1.5, 1.6), 1.2)))
    # el techo partido de juguetes, encima: la losa quebrada, sus varillas y lo que cayó
    caja(objs, 286, 354, 174, 200, -50, -40, negro)
    for x, s in ((286, 1), (354, -1)): rota_punta(objs, x, s, 198, 216, canto, hierro, 317)
    for a, b, y, z in ((286, 318, 184, -34), (312, 354, 178, -28), (296, 330, 171, -20), (326, 350, 188, -12), (284, 306, 176, -8)):
        caja(objs, a, b, y, y + rng.uniform(7, 11), z - 14, z + 8, canto); caja(objs, a - 5, b + 4, y + 3, y + 4, z, z + 1, hierro)
    caja(objs, 298, 306, 182, 190, -10, -2, usado((0.55, 0.12, 0.08), 298, 306, 182, 190, 371))         # un cubo de juguete
    # el cable pelado, que baja por la columna
    objs.append(T.Cilindro(412, ZF + 21, 1.1, PISO, PISO + 96, negro)); caja(objs, 411, CABLE[1], 0, 2.2, -8, -5.6, negro); caja(objs, 411, 413.2, 0, 2.2, ZF + 20, -5.6, negro)
    for x in (430, 446, 461): caja(objs, x, x + 5, 0, 2.8, -8.4, -4.6, M.liso((0.75, 0.40, 0.16), brillo=1.0))
    # repisas de equipos: radios, amplificadores y cajas, unos caídos
    tonos = ((0.26, 0.27, 0.275), (0.50, 0.51, 0.52), (0.46, 0.30, 0.18), (0.46, 0.13, 0.09), (0.56, 0.42, 0.27))
    for y in (30, 58, 86):
        caja(objs, 424, 496, y, y + 2, ZF, ZF + 24, usado((0.30, 0.31, 0.32), 424, 496, y, y + 2, 372, brillo=0.8))
        for x in (430, 488): caja(objs, x, x + 2, y - 8, y, ZF, ZF + 14, acero)
        x = 427
        while x < 486:
            w = int(rng.integers(9, 18)); hh = int(rng.integers(8, 19)); c = tonos[int(rng.integers(5))]; s = int(rng.integers(900))
            if x + w > 495: break
            caja(objs, x, x + w, y + 2, y + 2 + hh, ZF + 4, ZF + 20, usado(c, x, x + w, y + 2, y + 2 + hh, s))
            if c[0] < 0.4 and w > 10:
                def cara(p, n, u, v, x=x, w=w, y=y, hh=hh, c=c):
                    d = np.hypot((u - x - w * 0.32), (v - PISO - y - 2 - hh / 2)); g = np.where(d < min(hh, w * 0.6) * 0.36, 0.25, 0.8)
                    r = ((u - x) > w * 0.62) & ((v - PISO - y) % 3 < 1.2)
                    return np.array(c)[None] * np.where(r, 2.0, g)[:, None]
                caja(objs, x + 1, x + w - 1, y + 3, y + 1 + hh, ZF + 20, ZF + 20.4, T.Material(cara, brillo=0.5))
                if s % 3 == 0: caja(objs, x + w - 4, x + w - 2, y + hh - 1.4, y + hh, ZF + 20.4, ZF + 20.8, M.emisor((1.3, 0.5, 0.12), 0.8))
            x += w + int(rng.integers(1, 5))
    for k, x in enumerate((LAVADORAS[0], LAVADORAS[0] + 32)): lavadora(objs, x, 373 + k * 9)
    # neveras y, encima, el altillo con cajas de televisores
    a, b, y0, y1 = ALTILLO
    nevera(objs, 600, 26, 60, (0.42, 0.43, 0.43), False, 390); nevera(objs, 631, 25, 60, (0.33, 0.34, 0.345), True, 393); nevera(objs, 672, 26, 56, (0.40, 0.35, 0.27), False, 397)
    caja(objs, a, b, y0, y1 - 2, ZF, 4, per(M.metal((0.22, 0.225, 0.235), panel=32, seed=222, brillo=0.8, oxido=0.45), 64)); caja(objs, a, b, y1 - 2, y1, ZF, 5, acero)
    for x in (a, b - 5): caja(objs, x, x + 5, 0, y0, -14, -9, M.metal((0.30, 0.31, 0.32), 999, seed=398, brillo=0.9, oxido=0.4))
    for k, (x, w, y, hh) in enumerate(((598, 38, 0, 24), (641, 30, 0, 20), (603, 30, 24, 18), (675, 26, 0, 28))):
        carton = usado((0.45, 0.33, 0.21), x, x + w, y1 + y, y1 + y + hh, 400 + k * 3, brillo=0.04, mugre=0.35)
        caja(objs, x, x + w, y1 + y, y1 + y + hh, -52, -28, carton)
        caja(objs, x + w / 2 - 1.4, x + w / 2 + 1.4, y1 + y, y1 + y + hh, -28, -27.8, M.liso((0.55, 0.48, 0.36), brillo=0.3))
        caja(objs, x + 4, x + w / 2 - 3, y1 + y + 4, y1 + y + hh - 6, -28, -27.8, usado((0.12, 0.17, 0.20), x + 4, x + w / 2 - 3, y1 + y + 4, y1 + y + hh - 6, 420 + k))
    # celulares: mostrador con vitrina y el cartel torcido
    a, b, h = MOSTRADOR
    caja(objs, a, b, 0, h - 3, -34, 0, usado((0.25, 0.26, 0.27), a, b, 0, h - 3, 430)); caja(objs, a - 2, b + 2, h - 3, h, -36, 2, usado((0.42, 0.43, 0.44), a - 2, b + 2, h - 6, h, 431, brillo=0.9, mugre=0.2))
    def vitrina(u, v):
        x, y = (u - a - 3), (v - PISO - 6)
        fila = y % 9.5; tel = ((x % 9 > 3) & (x % 9 < 7) & (fila > 1.5) & (fila < 7.5)); falta = ruido.valor(np.floor(x / 9), np.floor(y / 9.5), 433) < 0.3
        return np.where(fila < 1.2, 0.9, np.where(tel & ~falta, 0.10, 0.28 + 0.30 * (y / 19) + 0.12 * ruido.fbm(u / 5, v / 5, 3, 432)))
    caja(objs, a + 3, b - 3, 6, 25, 0, 0.5, M.emisor((0.30, 0.48, 0.54), 0.75, vitrina))
    for x, hh in ((a + 5, 8), (a + 17, 8), (a + 36, 3)): caja(objs, x, x + 5, h, h + hh, -20, -18.6, negro); caja(objs, x + 0.7, x + 4.3, h + 1, h + hh - 1, -18.6, -18.3, M.emisor((0.30, 0.75, 0.95), 0.6))
    m2 = _letras("OFERTA")
    for x in (736, 788): objs.append(T.Cilindro(x, -29, 0.7, PISO + 116, 202, negro))
    caja(objs, 728, 800, 98, 118, -31, -28, usado((0.62, 0.13, 0.08), 728, 800, 98, 118, 434, brillo=0.3))
    caja(objs, 740, 788, 104.6, 112.6, -28, -27.9, T.Material(lambda p, n, u, v: np.where(_texto(m2, u - 740, PISO + 112.6 - v, 1)[:, None] > 0.5, np.array([0.95, 0.86, 0.68]), np.array([0.50, 0.10, 0.065]))))
    # la vitrina hacia el atrio, con dos televisores vistos por detrás
    caja(objs, g0, g1, 9, 13, -58, -34, usado((0.26, 0.20, 0.14), g0, g1, 9, 13, 435, veta=0.6))
    for x, s in ((819, 436), (862, 437)):
        caja(objs, x, x + 32, 15, 35, -56, -44, usado((0.27, 0.28, 0.285), x, x + 32, 15, 35, s)); caja(objs, x + 6, x + 26, 18, 31, -44, -38, usado((0.21, 0.215, 0.22), x + 6, x + 26, 18, 31, s + 2)); caja(objs, x + 10, x + 22, 13, 15, -54, -42, negro)
        for k in range(5): caja(objs, x + 9, x + 23, 20 + k * 2.2, 21 + k * 2.2, -38, -37.7, M.liso((0.03, 0.03, 0.03)))
    # la salida al atrio
    s = SALE; fach = M.metal((0.23, 0.235, 0.245), panel=32, seed=113, brillo=0.9, oxido=0.35)
    caja(objs, s, W + 40, 80, 210, ZF, 10, fach); caja(objs, s, s + 5, 0, 80, ZF, -26, acero)
    caja(objs, s, W + 40, 77, 80, ZF, 11, M.metal((0.40, 0.42, 0.44), 999, brillo=1.4)); caja(objs, s + 5, W + 40, 0, 77, ZF - 5, ZF + 0.6, M.emisor((0.10, 0.06, 0.10), 0.5, lambda u, v: 1 - ((v - PISO) / 80).clip(0, 1)))
    # el cielo raso: placas manchadas en su rejilla, algunas caídas, y plafones: uno sí y otro no
    placa = M.yeso((0.27, 0.275, 0.27), 1.0, seed=106)
    def techo(p, n, u, v):
        c = placa.color(p, n, u, v)
        falta = (np.floor(u / 32) % 4 == 2) & (np.abs(n[:, 1]) > 0.5) & (np.floor(v / 22) % 3 == 1)
        c = np.where(falta[:, None], 0.02, c)
        return np.where((((u % 32) < 1.4) | ((v % 22) < 1.2))[:, None], np.array([0.38, 0.39, 0.39]), c)
    techo = per(T.Material(techo, brillo=0.05), 128)
    objs.append(T.Caja((-40, 200, -120), (286, 240, 4), techo)); objs.append(T.Caja((354, 200, -120), (W + 40, 240, 4), techo))
    tubos = [(80, 1), (208, 0), (464, 1), (560, 0), (656, 1), (848, 1)]
    for x, k in tubos:
        objs.append(T.Caja((x - 2, 197.6, -42), (x + 42, 200, 22), acero)); objs.append(T.Caja((x, 196, -40), (x + 40, 197.6, 24), M.emisor((0.88, 0.94, 0.95), 0.9 if k else 0.05)))
    ls = [T.Luz((0.34, 0.36, 0.375), dir=(0.22, -0.52, -0.82))]
    for x, k in tubos:
        if k: suave(ls, (1.45, 1.55, 1.58), (x + 20, 176, 30), 90, 210)
    # la luz de las pantallas cae sobre el piso, el sofá y los parlantes
    for x, y, c in ((96, 46, (0.40, 0.62, 0.72)), (170, 60, (0.45, 0.72, 0.85)), (238, 40, (0.40, 0.60, 0.72)), (380, 60, (0.30, 0.44, 0.52))):
        ls.append(T.Luz(c, pos=(x, PISO + y, -16), radio=30, sombra=False, corte=95))
    ls.append(T.Luz(np.array(CIAN) * 0.9, pos=(317, PISO + 40, -22), radio=26, corte=90)); ls.append(T.Luz(np.array(CIAN) * 0.6, pos=(317, PISO + 112, -14), radio=26, corte=80))
    ls.append(T.Luz((0.55, 0.70, 0.74), pos=(643, PISO + 40, -24), radio=22, sombra=False, corte=60))      # la nevera abierta
    ls.append(T.Luz((0.40, 0.58, 0.66), pos=(768, PISO + 16, 14), radio=22, sombra=False, corte=56))
    ls.append(T.Luz((0.85, 0.42, 0.18), pos=(320, 4, 6), radio=26, sombra=False, corte=60))
    return T.Escena(objs, ls + luces, ambiente=(0.042, 0.044, 0.05), ao=(8, 26), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.40, contraste=0.5, sat=1.1), a


def trazar(ss=2):
    n = 40
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "666", "123", "234", "345", "311", "321", "432", "543", "510")


def estatica():
    """Los dibujos de los televisores, 24x16: nieve con una franja que baja, y barras de ajuste que saltan. 4 cuadros.
    El vidrio es curvo: la luz cae hacia los bordes."""
    rng = np.random.default_rng(5); y, x = np.mgrid[0:16, 0:24]
    p, q = (x + 0.5) / 12 - 1, (y + 0.5) / 8 - 1
    vid = ((1.05 - p ** 6) * (1.05 - q ** 6)).clip(0, 1) * (1 - 0.35 * (p * p + q * q)) + 0.05 * np.exp(-((p + 0.45) ** 2 + (q + 0.5) ** 2) / 0.05)
    nieve, barras = [], []
    col = np.array([[5, 5, 5.5], [5, 5, 1.5], [1.5, 5, 5.5], [1.5, 4.5, 1.5], [5, 1.5, 4.5], [4.5, 1, 1], [1, 1, 3.5], [1, 1, 1.4]]) / 7
    for k in range(4):
        g = 0.30 + 0.40 * rng.random((16, 24)) + 0.22 * (rng.random((16, 8)).repeat(3, 1) - 0.5)
        g = g * np.where((y - 4 * k) % 16 < 3, 1.35, 1.0) * np.where(y % 2 == 0, 1.0, 0.82)
        nieve.append((g * vid)[..., None] * np.array([0.90, 1.0, 1.08]))
        corre = np.where((y - 5 * k) % 16 < 4, (2, -2, 3, -1)[k], 0)
        c = col[((x + corre) // 3) % 8] * (np.where(y % 2 == 0, 1.0, 0.75) * vid)[..., None]
        barras.append(c + 0.05 * rng.random((16, 24))[..., None])
    return np.clip(nieve, 0, 1), np.clip(barras, 0, 1)


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    import atrio
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_electronica_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar())
    z = np.load(ruta); im, al = (z[n] for n in z.files)
    fondo, letreros = B.en_cache("atrio", atrio.capas, atrio.__file__, atrio.ZC.__file__)
    s = Sala("ELECTRONICA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, B.PAL_FRIA)]
    s.bandas = atrio.BANDAS
    s.anim, s.anim_cada = atrio.animados(letreros), atrio.CADA
    s.fondo_max = 215
    s.img, s.al = im, al
    s.kit_max = 780                             # sin hitos: su lugar es para la sala
    # los televisores encendidos: tiles del kit que cambian (fila y columna en tiles)
    fila = lambda y, h: (H - PISO - y - h) // 8
    donde = {"a": [], "b": []}
    for f, y in enumerate(TV_FILAS):
        for c, x in enumerate(TV_X):
            if TV[f][c] in donde: donde[TV[f][c]].append((fila(y, 16), x // 8))
    nieve, barras = estatica()
    # los televisores del mismo tipo son iguales: comparten sus tiles, y así cada uno se ve entero
    molde, tvs = {}, []
    for f, y in enumerate(TV_FILAS):
        for c, x in enumerate(TV_X):
            k = TV[f][c]
            if k == " ": continue
            q = np.s_[H - PISO - y - 16:H - PISO - y + 8, x - 8:x + 32]; tvs.append((x - 8, x + 32, q[0].start, q[0].stop))
            q = np.s_[q[0], x - 4:x + 28]
            if k in molde: s.img[q] = molde[k]
            else: molde[k] = s.img[q].copy()
    s.anim_kit = [(nieve, donde["a"]), (barras, donde["b"])]
    s.nitido = tvs + [(296, 344, 144, 208), (728, 800, 80, 104), (192, 256, 48, 72), (424, 472, 192, 208), (512, 576, 160, 200), (600, 696, 136, 200), (24, 56, 152, 200), (112, 192, 168, 200),
                      (744, 792, 152, 200), (112, 184, 64, 104), (600, 704, 64, 112)]
    # muros, piso y techo usan siempre la primera paleta: si cada tile eligiera, saldrían parches de otro tono
    s.fija = np.zeros((H // 8, W // 8), int)
    for a, b, c, d in ((64, 264, 104, 192), (192, 248, 48, 72), (312, 320, 72, 88), (296, 344, 144, 200), (360, 400, 88, 192), (424, 504, 24, 72), (608, 688, 24, 72),
                       (624, 664, 136, 200), (744, 792, 152, 200), (808, 912, 72, 200)): s.fija[c // 8:d // 8, a // 8:b // 8] = -1
    s.fija[64 // 8:104 // 8, 112 // 8:184 // 8] = 1                       # la pantalla grande
    s.humo = dict(zonas=((200, 1), (520, 2), (800, 1), (W + 1, 2)), y0=26, y1=78, bocas=[(x + 40, H - PISO - 150) for x in VENT] + [(320, H - PISO - 150)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    # colisión
    y = lambda alto: (200 - alto) / 16
    def pon(a, b, y0, y1, v=1): s.solido(a / 16, y(y1), b / 16, y(y0), v)
    s.solido(0, 0, 60, 1.5); s.solido(0, y(0), 60, 14); s.solido(0, 0, 1, 14); s.solido((W - 16) / 16, 0, 60, y(80))
    for a, b, h in (PARLANTES, LAVADORAS, MOSTRADOR): pon(a, b, 0, h)
    pon(*ALTILLO); s.solido(HUECO[0] / 16, y(0), HUECO[1] / 16, 14, 0)
    s.puertas = [dict(lado="aba", r0=25, r1=27, c0=HUECO[0] // 8, c1=HUECO[1] // 8 - 1), dict(lado="der", r0=15, r1=24, c0=118, c1=119)]
    s.extra = [("ARR", "UNA_VIA", "SALA_JUGUETES_L", 2, 0, 0, 2, HUECO[0] // 8, HUECO[1] // 8 - 1)]      # se cae desde juguetes; no se vuelve
    s.como = "electronica"
    s.inicio = (900, 200)
    s.lugares = [("ENTRADA", 900, 200), ("ALTILLO", 648, 112), ("HUECO", 384, 200), ("TELEVISORES", 200, 200)]
    # extra 1: el rastreador entra al tomar la Chispa, desde fuera de la pantalla
    s.cosas = [("COSA_CHISPA", 0, 320, 98), ("COSA_CABLE_PELADO", CABLE[1], CABLE[0], 200), ("COSA_RASTREADOR", 1, 568, 104)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 electronica.py salida.png
    from PIL import Image
    i, a = trazar(1)
    import atrio
    b = np.tile(atrio.capas()[0][:H], (1, 2, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :480], v[:, 480:]], 0)).resize((1440, 1344), 0).save(sys.argv[1])
