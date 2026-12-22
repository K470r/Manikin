"""Nivel 1: el plano A de calidad de cada sala, trazado con numpy (tools/realista/trazador.py).

La escena sale de la misma cuadrícula que la colisión (tools/nivel1/salas.py), así lo que se ve y lo que se pisa
coinciden: cada bloque sólido es una caja con su material ('#' concreto, '=' losa con su acabado arriba, '-'
pasarela de metal, 'x' cajas, 'v' mostrador, 'e' escalera eléctrica, 'c' auto, 'b' butacas, 'd' lámina de ducto).
Detrás va el muro del fondo de la sala con lo que corresponde a cada local (TEMAS): estantes, televisores, tableros
de herramientas, escritorios, tubos, letreros; y las lámparas de cada techo, que alumbran la escena de verdad.

Las salas 1 (bodega de recarga) y 6 (atrio) reusan sus escenas de tools/realista (sala_inicio y sala_atrio) con
las puertas abiertas, y llevan detrás el atrio lejano de la zona 1 en el plano B.

render(sala) -> (rgb, alfa o None, plano B o None) en 0..1. Todo original: geometría y texturas procedurales."""
import os
import sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import ruido                      # noqa: E402
import trazador as T              # noqa: E402
import materiales as M            # noqa: E402
from zona_recarga import _maniqui, _estante   # noqa: E402

INCL = 0.15
ZF = -70                          # muro del fondo
ZA = 24                           # cara de adelante de los bloques
CIAN = (0.25, 1.1, 1.35)
ROJO = (1.5, 0.12, 0.08)
CALIDA = (1.2, 0.9, 0.62)
FRIA = (0.75, 0.85, 1.0)
SODIO = (1.3, 0.62, 0.18)


# ---------------------------------------------------------------- cuadrícula -> rectángulos
def rects(g, chars):
    """Rectángulos máximos (r0, r1, c0, c1) de las celdas de g que están en chars: tramos por fila que se juntan
    hacia abajo mientras tengan las mismas columnas."""
    H, W = g.shape
    m = np.isin(g, list(chars))
    usado = np.zeros_like(m)
    out = []
    for r in range(H):
        c = 0
        while c < W:
            if not m[r, c] or usado[r, c]:
                c += 1; continue
            c1 = c
            while c1 + 1 < W and m[r, c1 + 1] and not usado[r, c1 + 1]: c1 += 1
            r1 = r
            while r1 + 1 < H and m[r1 + 1, c:c1 + 1].all() and not usado[r1 + 1, c:c1 + 1].any() \
                    and (c == 0 or not m[r1 + 1, c - 1] or usado[r1 + 1, c - 1]) \
                    and (c1 + 1 == W or not m[r1 + 1, c1 + 1]):
                r1 += 1
            usado[r:r1 + 1, c:c1 + 1] = True
            out.append((r, r1, c, c1))
            c = c1 + 1
    return out


class Lienzo:
    """Ayuda para poner cajas en coordenadas de la cuadrícula (filas hacia abajo) o de píxeles (y hacia arriba)."""
    def __init__(self, s):
        self.s, self.H, self.W = s, s.H * 8, s.W * 8
        self.objs, self.luces = [], []
        self.rng = np.random.default_rng(100 + getattr(s, "tema", s.n))

    def caja_t(self, r0, r1, c0, c1, z0, z1, mat, dy0=0, dy1=0, dx0=0, dx1=0):
        self.objs.append(T.Caja((c0 * 8 + dx0, self.H - (r1 + 1) * 8 + dy0, z0),
                                ((c1 + 1) * 8 + dx1, self.H - r0 * 8 + dy1, z1), mat))

    def caja(self, x0, y0, z0, x1, y1, z1, mat):
        self.objs.append(T.Caja((x0, y0, z0), (x1, y1, z1), mat))

    def yfila(self, r):           # y del borde de arriba de la fila r
        return self.H - r * 8

    def semilla(self):
        return int(self.rng.integers(1, 10000))


# ---------------------------------------------------------------- materiales por tema
def tema(n):
    """Materiales, luz y adornos de cada sala."""
    t = dict(muro=M.concreto((0.33, 0.33, 0.34), seed=n * 7, grietas=False),
             pared=M.yeso((0.34, 0.32, 0.31), 0.35, seed=n * 11),
             piso=M.marmol((0.42, 0.4, 0.38), (0.2, 0.19, 0.2), losa=48, seed=n * 13, reflejo=0.25),
             plafon=M.yeso((0.3, 0.29, 0.29), 0.4, seed=n * 17),
             luz=CALIDA, amb=(0.025, 0.027, 0.035), lamparas=True, adorno=None, fuerza=1.0, banda=None)
    servicio = dict(pared=M.concreto((0.3, 0.31, 0.32), seed=n * 5, grietas=True),
                    piso=M.concreto((0.38, 0.37, 0.35), seed=n * 19), luz=FRIA)
    ducto = dict(pared=M.metal((0.22, 0.24, 0.26), panel=24, seed=n, brillo=0.8, oxido=0.25),
                 piso=M.metal((0.3, 0.32, 0.34), panel=16, seed=n + 1, brillo=1.0, oxido=0.2),
                 muro=M.metal((0.2, 0.21, 0.23), panel=32, seed=n + 2, brillo=0.6, oxido=0.3),
                 luz=(0.4, 0.7, 0.8), fuerza=0.55, amb=(0.02, 0.024, 0.03))
    por_sala = {
        2: dict(ducto, adorno=_adorno_ducto),
        3: dict(adorno=_adorno_ropa, banda=(0.3, 0.12, 0.14)),
        4: dict(servicio, pared=M.ladrillo((0.36, 0.3, 0.27), seed=n, hollin=0.4), adorno=_adorno_bodega),
        5: dict(adorno=_adorno_tvs, luz=(0.7, 0.85, 1.1), fuerza=0.8, banda=(0.1, 0.25, 0.4)),
        7: dict(piso=M.marmol((0.5, 0.48, 0.46), (0.25, 0.24, 0.26), losa=32, seed=71, reflejo=0.4),
                adorno=_adorno_joyas, banda=(0.35, 0.3, 0.12)),
        8: dict(adorno=_adorno_juguetes, banda=(0.1, 0.3, 0.45)),
        9: dict(pared=M.marmol((0.2, 0.19, 0.2), (0.08, 0.08, 0.09), losa=40, seed=91, reflejo=0.3),
                luz=(1.1, 0.35, 0.25), fuerza=0.7, adorno=_adorno_antesala, amb=(0.03, 0.015, 0.015)),
        10: dict(adorno=_adorno_vitrina, luz=(0.9, 0.85, 1.0), banda=(0.3, 0.3, 0.32)),
        11: dict(piso=M.marmol((0.45, 0.42, 0.37), (0.25, 0.22, 0.2), losa=24, seed=111, reflejo=0.2),
                 adorno=_adorno_comida, luz=(1.0, 0.95, 1.1), banda=(0.45, 0.2, 0.08)),
        12: dict(adorno=_adorno_ferreteria, banda=(0.5, 0.25, 0.05)),
        13: dict(servicio, pared=M.yeso((0.36, 0.37, 0.36), 0.45, seed=131), adorno=_adorno_oficina),
        14: dict(servicio, adorno=_adorno_camaras, luz=(0.5, 0.75, 1.0), fuerza=0.6),
        15: dict(adorno=_adorno_pasillo, luz=FRIA),
        16: dict(servicio, adorno=_adorno_escalera, luz=(1.0, 0.95, 0.85), fuerza=0.8),
        17: dict(servicio, pared=None, adorno=_adorno_azotea, lamparas=False, amb=(0.05, 0.06, 0.09)),
        18: dict(pared=M.liso((0.12, 0.03, 0.04), brillo=0.1), piso=M.liso((0.25, 0.05, 0.06), brillo=0.05),
                 adorno=_adorno_cine, luz=(0.9, 0.6, 0.4), fuerza=0.35, amb=(0.02, 0.01, 0.012)),
        19: dict(ducto, adorno=_adorno_ducto),
        20: dict(adorno=_adorno_entrada, luz=FRIA),
        21: dict(servicio, adorno=_adorno_rampa, luz=SODIO, fuerza=0.6),
        22: dict(servicio, adorno=_adorno_estacionamiento, luz=SODIO, fuerza=0.45, amb=(0.012, 0.012, 0.016)),
        23: dict(servicio, adorno=_adorno_salida, luz=SODIO, fuerza=0.7),
        24: dict(servicio, pared=M.ladrillo((0.4, 0.22, 0.16), seed=241, hollin=0.6), adorno=_adorno_calderas,
                 luz=(1.3, 0.55, 0.25), fuerza=0.7),
        25: dict(ducto, adorno=_adorno_montacargas, luz=(1.0, 0.8, 0.3)),
    }
    t.update(por_sala.get(n, {}))
    return t


# ---------------------------------------------------------------- bloques de la cuadrícula
def bloques(L, t):
    g = L.s.g
    H = L.s.H
    conc_o = M.concreto((0.26, 0.25, 0.25), seed=L.semilla())
    acero = M.metal((0.3, 0.31, 0.33), panel=999, seed=L.semilla(), brillo=1.0, oxido=0.3)

    def libre(r, c):
        return 0 <= r < H and 0 <= c < L.s.W and g[r, c] == "."

    for (r0, r1, c0, c1) in rects(g, "#="):
        L.caja_t(r0, r1, c0, c1, ZF - 10, ZA, t["muro"])
        # la cara de arriba que queda al aire lleva el acabado del piso; la de abajo, plafón
        if any(libre(r0 - 1, c) for c in range(c0, c1 + 1)):
            L.caja_t(r0, r0, c0, c1, ZF - 10, ZA + 2, t["piso"], dy0=5)
            L.caja_t(r0, r0, c0, c1, ZA - 1, ZA + 2.5, conc_o, dy0=3, dy1=-3)        # canto
        if any(libre(r1 + 1, c) for c in range(c0, c1 + 1)):
            L.caja_t(r1, r1, c0, c1, ZF - 10, ZA - 4, t["plafon"], dy0=-4, dy1=-6)
    rej = M.metal((0.28, 0.3, 0.32), panel=4, seed=L.semilla(), brillo=1.1, oxido=0.15)
    for (r0, r1, c0, c1) in rects(g, "-"):         # pasarelas de rejilla con su viga y ménsulas al muro
        L.caja_t(r0, r1, c0, c1, ZF + 4, ZA, rej, dy1=-2)
        L.caja_t(r1, r1, c0, c1, ZF + 4, ZA, acero, dy0=-2, dy1=-5)
        for c in range(c0 + 1, c1, 5):
            L.caja(c * 8, L.yfila(r1 + 1) - 14, ZF, c * 8 + 3, L.yfila(r1 + 1), ZF + 30, acero)
    carton = [(0.45, 0.32, 0.2), (0.5, 0.37, 0.24), (0.38, 0.27, 0.17), (0.3, 0.3, 0.32)]
    for (r0, r1, c0, c1) in rects(g, "x"):         # cajas y escombro: pilas que llenan el bloque
        L.caja_t(r0, r1, c0, c1, ZF + 10, ZA - 6, conc_o, dy1=-3)
        x = c0 * 8
        while x < (c1 + 1) * 8:
            w = min(int(L.rng.integers(12, 26)), (c1 + 1) * 8 - x)
            y = L.yfila(r1 + 1)
            while y < L.yfila(r0):
                h = min(int(L.rng.integers(10, 20)), L.yfila(r0) - y)
                L.caja(x + 0.5, y, ZF + 20 + int(L.rng.integers(0, 14)), x + w - 0.5, y + h - 0.5,
                       ZA + int(L.rng.integers(0, 4)), M.liso(carton[int(L.rng.integers(4))], brillo=0.05))
                if L.rng.random() < 0.4:
                    L.caja(x + w / 2 - 2, y + h - 0.5, ZF + 30, x + w / 2 + 2, y + h, ZA + 1,
                           M.liso((0.62, 0.56, 0.4)))
                y += h
            x += w
    madera = M.metal((0.3, 0.2, 0.13), panel=12, seed=L.semilla(), brillo=0.4)
    vid = M.vidrio((0.06, 0.09, 0.1), reflejo=0.35, seed=L.semilla())
    for (r0, r1, c0, c1) in rects(g, "v"):         # mostrador o vitrina: cuerpo oscuro, cubierta y vidrio
        L.caja_t(r0, r1, c0, c1, ZF + 20, ZA, madera, dy1=-8)
        L.caja_t(r0, r0, c0, c1, ZF + 18, ZA + 2, M.marmol((0.55, 0.53, 0.5), (0.3, 0.3, 0.3), losa=96,
                                                           seed=L.semilla(), reflejo=0.3), dy0=4)
        L.caja_t(r0, r0, c0, c1, ZA - 6, ZA - 4, vid, dy0=-6, dy1=4)
        L.caja_t(r1, r1, c0, c1, ZA - 1, ZA + 1, M.emisor((0.9, 0.8, 0.6), 0.25), dy0=6, dy1=-6)
    esc = M.metal((0.25, 0.26, 0.28), 4, seed=L.semilla(), brillo=0.8)
    for (r0, r1, c0, c1) in rects(g, "e"):         # tramo de escalera eléctrica caída
        L.caja_t(r0, r1, c0, c1, ZF + 10, ZA - 2, esc)
        for c in range(c0, c1 + 1):
            L.caja_t(r0, r0, c, c, ZF + 10, ZA, acero, dy0=4, dx1=-4)
        L.caja_t(r0, r0, c0, c1, -30, -26, M.liso((0.03, 0.03, 0.03), brillo=0.6), dy0=10, dy1=14)   # pasamanos
    for (r0, r1, c0, c1) in rects(g, "c"):         # autos
        _auto(L, r0, r1, c0, c1)
    terc = M.liso((0.35, 0.04, 0.05), brillo=0.15)
    for (r0, r1, c0, c1) in rects(g, "b"):         # butacas en grada
        L.caja_t(r0, r1, c0, c1, ZF, ZA, M.liso((0.08, 0.02, 0.03)), dy1=-6)
        for c in range(c0, c1 + 1, 2):
            L.caja_t(r0, r0, c, min(c + 1, c1), ZF + 10, ZA - 2, terc, dy0=-2, dx0=1, dx1=-1)
            L.caja_t(r0, r0, c, min(c + 1, c1), ZF + 10, ZF + 22, terc, dy0=10, dx0=1, dx1=-1)
    lam = M.metal((0.26, 0.28, 0.3), panel=24, seed=L.semilla(), brillo=1.2, oxido=0.2)
    for (r0, r1, c0, c1) in rects(g, "d"):         # lámina de ducto con bridas
        L.caja_t(r0, r1, c0, c1, ZF, ZA, lam)
        for c in range(c0, c1 + 1, 4):
            L.caja_t(r0, r1, c, c, ZF, ZA + 1.5, M.metal((0.16, 0.17, 0.18), 999, brillo=0.8), dx1=-5)


def _auto(L, r0, r1, c0, c1):
    """Auto abandonado: carrocería, cabina con vidrios oscuros, ruedas, faros y polvo."""
    cols = [(0.35, 0.06, 0.05), (0.12, 0.16, 0.24), (0.42, 0.42, 0.4), (0.06, 0.06, 0.07), (0.3, 0.28, 0.18)]
    pint = M.metal(cols[int(L.rng.integers(len(cols)))], panel=999, seed=L.semilla(), brillo=1.4, oxido=0.15)
    x0, x1 = c0 * 8, (c1 + 1) * 8
    y0, y1 = L.yfila(r1 + 1), L.yfila(r0)
    h = y1 - y0
    L.caja(x0, y0 + 4, -40, x1, y0 + h * 0.55, ZA, pint)
    L.caja(x0 + (x1 - x0) * 0.22, y0 + h * 0.55, -34, x1 - (x1 - x0) * 0.2, y1, ZA - 6, pint)
    L.caja(x0 + (x1 - x0) * 0.25, y0 + h * 0.6, ZA - 6, x1 - (x1 - x0) * 0.23, y1 - 3, ZA - 5,
           M.vidrio((0.04, 0.05, 0.06), reflejo=0.5, seed=L.semilla()))
    rueda = M.liso((0.03, 0.03, 0.03), brillo=0.3)
    for x in (x0 + 6, x1 - 22):
        L.caja(x, y0, -10, x + 16, y0 + 12, ZA + 1, rueda)
        L.caja(x + 5, y0 + 4, ZA + 1, x + 11, y0 + 8, ZA + 1.5, M.metal((0.5, 0.5, 0.52), 999, brillo=1.2))
    L.caja(x1 - 3, y0 + h * 0.35, ZA - 10, x1, y0 + h * 0.48, ZA, M.emisor((1.0, 0.95, 0.8), 0.15))
    L.caja(x0, y0 + h * 0.35, ZA - 10, x0 + 3, y0 + h * 0.48, ZA, M.emisor((1.0, 0.1, 0.08), 0.2))


# ---------------------------------------------------------------- muro del fondo, lámparas y adornos
def tramos_de_piso(s):
    """Tramos donde se puede estar de pie: (fila del piso, c0, c1, alto libre en filas). Solo pisos de verdad
    ('#', '=', 'x', 'v'); las pasarelas no llevan adornos en el muro."""
    g = s.g
    out = []
    for r in range(1, s.H):
        c = 0
        while c < s.W:
            if g[r, c] in "#=xv" and g[r - 1, c] == ".":
                c1 = c
                while c1 + 1 < s.W and g[r, c1 + 1] in "#=xv" and g[r - 1, c1 + 1] == ".": c1 += 1
                altos = []
                for cc in range(c, c1 + 1):
                    k = 0
                    while r - 1 - k >= 0 and g[r - 1 - k, cc] in ".-": k += 1
                    altos.append(k)
                out.append((r, c, c1, int(np.median(altos))))
                c = c1 + 1
            else:
                c += 1
    return out


def fondo(L, t):
    s = L.s
    if t["pared"] is not None:
        if t["banda"] is not None:
            t["pared"].er = 0.15          # en las tiendas el muro va pintado: casi sin relieve
        L.caja(0, 0, ZF - 6, L.W, L.H, ZF, t["pared"])
    tramos = [tr for tr in tramos_de_piso(s) if tr[2] - tr[1] >= 5 and tr[3] >= 8]
    # zócalo y franja de color de la tienda a lo largo de cada tramo
    for (r, c0, c1, alto) in tramos:
        y = L.yfila(r)
        L.caja(c0 * 8, y, ZF, (c1 + 1) * 8, y + 6, ZF + 2, M.liso((0.1, 0.1, 0.11), brillo=0.4))
        if t["banda"] is not None and alto >= 8:
            yb = y + 46
            L.caja(c0 * 8, y + 6, ZF, (c1 + 1) * 8, yb, ZF + 1, M.liso(t["banda"], brillo=0.35))
            L.caja(c0 * 8, yb, ZF, (c1 + 1) * 8, yb + 3, ZF + 2.5, M.metal((0.55, 0.5, 0.42), 999, brillo=1.1))
        if t["adorno"] is not None:
            t["adorno"](L, c0 * 8, (c1 + 1) * 8, y, y + min(alto * 8, 160))
    # lámparas: una cada ~110 px bajo el techo de cada tramo (las luces alumbran de verdad)
    if t["lamparas"]:
        paso = 112
        lista = []
        for (r, c0, c1, alto) in tramos:
            x0, x1 = c0 * 8, (c1 + 1) * 8
            yt = L.yfila(r) + alto * 8
            n = max(1, int((x1 - x0) / paso))
            for k in range(n):
                x = x0 + (k + 0.5) * (x1 - x0) / n
                lista.append((x, yt, alto))
        maximo = 18
        if len(lista) > maximo:
            lista = [lista[int(i)] for i in np.linspace(0, len(lista) - 1, maximo)]
        for (x, yt, alto) in lista:
            muerta = L.rng.random() < 0.25
            L.caja(x - 20, yt - 4, -30, x + 20, yt - 1, -18,
                   M.emisor(t["luz"], 0.05 if muerta else 0.9))
            L.caja(x - 22, yt - 1, -32, x + 22, yt, -16, M.metal((0.2, 0.2, 0.22), 999, brillo=0.6))
            if not muerta:
                L.luces.append(T.Luz(np.array(t["luz"]) * t["fuerza"], pos=(x, yt - 10, 20),
                                     radio=min(170, 60 + alto * 6)))
    L.luces.append(T.Luz(np.array((0.12, 0.12, 0.14)) * t["fuerza"], pos=(L.W / 2, L.H / 2, 500),
                         radio=max(L.W, L.H) * 1.5, sombra=False))


def puertas(L, t):
    """Marco de cada puerta de lado (dintel y jambas) y la boca de las del techo y del piso."""
    s = L.s
    marco = M.metal((0.22, 0.22, 0.24), panel=999, seed=L.semilla(), brillo=1.0)
    raya = M.liso((0.6, 0.48, 0.08), brillo=0.3)
    for i, p in enumerate(s.puertas()):
        lado = p["lado"]
        r0, r1, c0, c1 = s.hueco(i, p)
        if lado in ("izq", "der"):
            L.caja_t(r0 - 1, r0 - 1, c0, c1, ZF, ZA + 3, marco, dy0=4)
            xj = (c1 + 1) * 8 if lado == "izq" else c0 * 8
            L.caja(xj - 2, L.yfila(r1 + 1), ZA - 2, xj + 2, L.yfila(r0) + 4, ZA + 3, marco)
            L.caja(min(c0, c1) * 8, L.yfila(r1 + 1), ZF, (c1 + 1) * 8, L.yfila(r1 + 1) + 2, ZA + 1, raya)
        else:
            L.caja_t(r0, r1, c0, c0, ZF, ZA + 3, marco, dx1=-5)
            L.caja_t(r0, r1, c1, c1, ZF, ZA + 3, marco, dx0=5)


# ---------------------------------------------------------------- adornos por local (x0..x1, y0 piso, y1 techo)
def _letrero(L, x0, x1, y, color, fuerza=0.6):
    roto = L.semilla()
    L.caja(x0, y - 3, ZF, x1, y + 12, ZF + 3, M.metal((0.1, 0.1, 0.12), 999, brillo=0.7))
    L.caja(x0 + 4, y, ZF + 3, x1 - 4, y + 9, ZF + 4, M.emisor(color, fuerza,
           lambda u, v: 0.15 + 0.85 * ((np.floor(u / 3) % 4) != 0) * (ruido.valor(np.floor(u / 9), 0, roto) > 0.3)))
    L.luces.append(T.Luz(np.array(color) * 0.25, pos=((x0 + x1) / 2, y + 4, ZF + 20), radio=60, sombra=False))


def _mascara_texto(cadena):
    """Letras de la fuente del juego (res/gfx/fuente.png) como máscara booleana, para carteles y pósters."""
    f = np.array(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../res/gfx/fuente.png")))
    m = np.zeros((8, 8 * len(cadena)), bool)
    for i, ch in enumerate(cadena):
        g = ord(ch) - 32
        m[:, i * 8:i * 8 + 8] = f[(g // 16) * 8:(g // 16) * 8 + 8, (g % 16) * 8:(g % 16) * 8 + 8] == 5
    return m


def _repisas(L, x0, x1, y0, y1, cosas, z=ZF + 2, prof=26):
    est = M.metal((0.6, 0.6, 0.62), panel=999, seed=L.semilla(), brillo=0.6)
    for x in (x0, x1 - 3):
        L.caja(x, y0, z, x + 3, y1, z + prof, est)
    y = y0 + 18
    while y < y1 - 20:
        L.caja(x0, y - 2, z, x1, y, z + prof, est)
        cosas(L, x0 + 4, x1 - 4, y, min(y + 30, y1 - 4), z + 2, z + prof - 2)
        y += 34


def _cajitas(cols):
    def f(L, x0, x1, y0, y1, z0, z1):
        x = x0
        while x < x1 - 6:
            w = int(L.rng.integers(5, 13)); h = int(L.rng.integers(6, max(7, y1 - y0)))
            if L.rng.random() < 0.8:
                L.caja(x, y0, z0, min(x + w, x1), y0 + h, z1 - int(L.rng.integers(0, 6)),
                       M.liso(cols[int(L.rng.integers(len(cols)))], brillo=0.25))
            x += w + int(L.rng.integers(1, 4))
    return f


def _divide(L, x0, x1, y0, y1, adornos, ancho=(90, 150)):
    """Reparte el tramo en módulos y pone en cada uno uno de los adornos (en orden, con columnas entre ellos)."""
    col = M.concreto((0.36, 0.35, 0.34), seed=L.semilla(), grietas=False)
    x = x0 + 6
    k = int(L.rng.integers(len(adornos)))
    while x < x1 - 40:
        w = min(int(L.rng.integers(*ancho)), x1 - 6 - x)
        adornos[k % len(adornos)](L, x, x + w, y0, y1)
        k += 1
        x += w
        if x < x1 - 40:
            L.caja(x, y0, ZF, x + 8, y1, ZF + 10, col)
            x += 8


def _adorno_ropa(L, x0, x1, y0, y1):
    car = M.liso((0.78, 0.74, 0.66), brillo=0.5)
    telas = [(0.5, 0.12, 0.15), (0.15, 0.2, 0.35), (0.6, 0.55, 0.45), (0.1, 0.1, 0.1), (0.35, 0.4, 0.3)]

    def perchero(L, a, b, y0, y1):
        barra = M.metal((0.7, 0.7, 0.72), 999, seed=L.semilla(), brillo=1.4)
        yb = y0 + 58
        L.caja(a + 4, yb, ZF + 18, b - 4, yb + 2, ZF + 20, barra)
        for x in (a + 4, b - 6):
            L.caja(x, y0, ZF + 18, x + 2, yb, ZF + 20, barra)
        x = a + 8
        while x < b - 10:
            w = int(L.rng.integers(3, 6))
            L.caja(x, yb - int(L.rng.integers(26, 44)), ZF + 10, x + w, yb, ZF + 28,
                   M.liso(telas[int(L.rng.integers(len(telas)))], brillo=0.05))
            x += w + 1

    def maniquis(L, a, b, y0, y1):
        for x in range(a + 18, b - 12, 34):
            _maniqui(L.objs, x, ZF + 24, y0, car)

    def cartel(L, a, b, y0, y1):
        xa, xb, ya, yb = a + 14, b - 14, y0 + 40, min(y1 - 14, y0 + 120)
        xm, h = (xa + xb) / 2, yb - ya
        fondo_c = [(1.0, 0.55, 0.6), (0.55, 0.75, 1.0), (1.0, 0.85, 0.55)][int(L.rng.integers(3))]

        txt = _mascara_texto(["-50%", "REBAJAS"][int(L.rng.integers(2))])

        def poster(u, v):
            t = (v - ya) / h                                          # 0 abajo, 1 arriba
            k = 0.5 + 0.5 * t                                         # degradado del fondo
            # el texto grande ocupa el ancho del póster, a media altura
            th, tw = txt.shape
            esc = (xb - xa - 8) / tw
            col = ((u - xa - 4) / esc).astype(int)
            fil = ((ya + h * 0.5 + th * esc / 2 - v) / esc).astype(int)
            dentro = (col >= 0) & (col < tw) & (fil >= 0) & (fil < th)
            letra = np.zeros(len(u), bool)
            letra[dentro] = txt[fil[dentro], col[dentro]]
            raya = np.abs(v - (ya + h * 0.18)) < 1.5                  # filete bajo el texto
            return np.where(letra, 0.1, np.where(raya, 0.25, k))
        L.caja(xa - 4, ya - 4, ZF, xb + 4, yb + 4, ZF + 2, M.metal((0.12, 0.12, 0.13), 999, brillo=1.0))
        L.caja(xa, ya, ZF + 2, xb, yb, ZF + 3, M.emisor(fondo_c, 0.55, poster))
        L.luces.append(T.Luz(np.array(fondo_c) * 0.18, pos=(xm, (ya + yb) / 2, ZF + 30), radio=70, sombra=False))
    _divide(L, x0, x1, y0, y1, [perchero, maniquis, perchero, cartel])
    _letrero(L, x0 + 20, min(x1 - 20, x0 + 140), y1 - 18, (1.25, 0.45, 0.75))


def _adorno_tvs(L, x0, x1, y0, y1):
    def pared_tv(L, a, b, y0, y1):
        for k, x in enumerate(range(a + 4, b - 24, 26)):
            for j, y in enumerate(range(y0 + 26, y1 - 30, 22)):
                L.caja(x, y, ZF + 2, x + 22, y + 16, ZF + 6, M.liso((0.03, 0.03, 0.035), brillo=0.8))
                if L.rng.random() < 0.55:
                    c = [(0.35, 0.7, 1.2), CIAN, (0.9, 0.95, 1.1)][(k + j) % 3]
                    L.caja(x + 2, y + 2, ZF + 6, x + 20, y + 14, ZF + 6.5, M.emisor(c, 0.5,
                           lambda u, v, s=k * 7 + j: 0.3 + 0.7 * ruido.valor(np.floor(u), np.floor(v * 1.5), s)))
        L.luces.append(T.Luz(np.array(CIAN) * 0.35, pos=((a + b) / 2, y0 + 60, ZF + 40), radio=90, sombra=False))

    def cajas(L, a, b, y0, y1):
        _repisas(L, a, b, y0, min(y1, y0 + 110), _cajitas([(0.1, 0.1, 0.12), (0.8, 0.8, 0.82), (0.2, 0.3, 0.5)]))
    _divide(L, x0, x1, y0, y1, [pared_tv, cajas])
    _letrero(L, x0 + 16, min(x1 - 16, x0 + 160), y1 - 18, (0.3, 0.7, 1.3))


def _adorno_joyas(L, x0, x1, y0, y1):
    oro = M.metal((0.8, 0.6, 0.2), 999, seed=L.semilla(), brillo=1.6)

    def vitrinas(L, a, b, y0, y1):
        for x in range(a + 6, b - 30, 40):
            L.caja(x, y0, ZF + 8, x + 32, y0 + 34, ZF + 28, M.liso((0.08, 0.06, 0.05), brillo=0.6))
            L.caja(x + 2, y0 + 34, ZF + 10, x + 30, y0 + 52, ZF + 26, M.vidrio((0.08, 0.1, 0.1), reflejo=0.4))
            for k in range(3):
                L.caja(x + 6 + k * 8, y0 + 35, ZF + 16, x + 9 + k * 8, y0 + 38, ZF + 19, oro)
            L.luces.append(T.Luz((0.6, 0.55, 0.4), pos=(x + 16, y0 + 50, ZF + 18), radio=30, sombra=False))

    def espejo(L, a, b, y0, y1):
        L.caja(a + 10, y0 + 20, ZF, b - 10, min(y1 - 16, y0 + 120), ZF + 1, M.vidrio((0.1, 0.1, 0.11), reflejo=0.8))
    _divide(L, x0, x1, y0, y1, [vitrinas, espejo])
    _letrero(L, x0 + 16, min(x1 - 16, x0 + 120), y1 - 18, (1.2, 0.95, 0.4))


def _adorno_juguetes(L, x0, x1, y0, y1):
    cols = [(0.8, 0.15, 0.12), (0.15, 0.35, 0.8), (0.9, 0.7, 0.1), (0.2, 0.6, 0.25), (0.7, 0.3, 0.7)]

    def estante(L, a, b, y0, y1):
        _repisas(L, a, b, y0, min(y1, y0 + 140), _cajitas(cols))

    def peluches(L, a, b, y0, y1):
        for x in range(a + 10, b - 10, 18):
            r = int(L.rng.integers(6, 10))
            L.objs.append(T.Cilindro(x, ZF + 20, r, y0, y0 + r * 2, M.liso(cols[int(L.rng.integers(5))], brillo=0.1)))
            L.objs.append(T.Cilindro(x, ZF + 20, r * 0.7, y0 + r * 2, y0 + r * 3.2,
                                     M.liso(cols[int(L.rng.integers(5))], brillo=0.1)))
    _divide(L, x0, x1, y0, y1, [estante, peluches, estante])
    _letrero(L, x0 + 16, min(x1 - 16, x0 + 140), y1 - 18, (0.4, 1.1, 0.5))


def _adorno_ferreteria(L, x0, x1, y0, y1):
    def tablero(L, a, b, y0, y1):
        top = min(y1 - 16, y0 + 120)
        L.caja(a, y0 + 30, ZF, b, top, ZF + 3, M.metal((0.55, 0.28, 0.08), panel=6, seed=L.semilla(), brillo=0.3))
        for i in range(int((b - a) / 7)):
            x = a + 4 + int(L.rng.integers(0, max(1, b - a - 12)))
            y = y0 + 36 + int(L.rng.integers(0, max(1, top - y0 - 60)))
            w, h = int(L.rng.integers(3, 8)), int(L.rng.integers(8, 20))
            L.caja(x, y, ZF + 3, x + w, y + h, ZF + 6, M.metal((0.3, 0.3, 0.33) if i % 3 else (0.8, 0.15, 0.1),
                                                                999, seed=i, brillo=1.0))

    def estante(L, a, b, y0, y1):
        _estante_bajo(L, a, b, y0, y1)
    _divide(L, x0, x1, y0, y1, [tablero, estante])
    _letrero(L, x0 + 16, min(x1 - 16, x0 + 150), y1 - 18, (1.3, 0.45, 0.15))


def _estante_bajo(L, a, b, y0, y1):
    """Estantería industrial (parales naranja, cajas de cartón) a la altura que quepa."""
    poste = M.metal((0.75, 0.38, 0.1), panel=999, seed=L.semilla(), brillo=0.6)
    viga = M.metal((0.3, 0.32, 0.36), panel=999, seed=L.semilla(), brillo=0.5)
    carton = [(0.45, 0.32, 0.2), (0.5, 0.37, 0.24), (0.38, 0.27, 0.17)]
    top = min(y1 - 8, y0 + 150)
    for x in (a, b - 4):
        L.caja(x, y0, ZF + 2, x + 4, top, ZF + 6, poste)
        L.caja(x, y0, ZF + 36, x + 4, top, ZF + 40, poste)
    y = y0 + 10
    while y < top - 20:
        L.caja(a, y - 3, ZF + 2, b, y, ZF + 40, viga)
        x = a + 6
        while x < b - 18:
            w = int(L.rng.integers(14, 30)); hh = int(L.rng.integers(12, 34)); d = int(L.rng.integers(18, 34))
            L.caja(x, y, ZF + 40 - d, min(x + w, b - 6), y + min(hh, top - y - 4), ZF + 38,
                   M.liso(carton[int(L.rng.integers(3))], brillo=0.05))
            x += w + int(L.rng.integers(1, 5))
        y += 46


def _adorno_bodega(L, x0, x1, y0, y1):
    def estante(L, a, b, y0, y1):
        _estante_bajo(L, a, b, y0, y1)

    def tarimas(L, a, b, y0, y1):
        mad = M.metal((0.45, 0.34, 0.2), panel=8, seed=L.semilla(), brillo=0.1)
        for x in range(a + 4, b - 40, 46):
            for k in range(int(L.rng.integers(2, 6))):
                L.caja(x, y0 + k * 5, ZF + 10, x + 40, y0 + k * 5 + 4, ZF + 44, mad)
        L.caja(a + 10, y0 + 70, ZF, a + 34, y0 + 84, ZF + 1, M.emisor((0.2, 1.1, 0.35), 0.6))      # salida
    _divide(L, x0, x1, y0, y1, [estante, tarimas, estante])


def _adorno_antesala(L, x0, x1, y0, y1):
    """Pasillo al jefe: mármol oscuro, arañazos, luz roja de emergencia y un maniquí destrozado."""
    for k in range(6):
        x = x0 + int(L.rng.integers(0, max(1, x1 - x0 - 40)))
        y = y0 + 30 + int(L.rng.integers(0, 60))
        for j in range(3):
            L.caja(x + j * 6, y - j * 2, ZF, x + j * 6 + 1.5, y - j * 2 + 34, ZF + 0.5, M.liso((0.02, 0.02, 0.02)))
    for x in range(x0 + 40, x1 - 20, 120):
        L.caja(x, y1 - 30, ZF, x + 10, y1 - 22, ZF + 6, M.emisor(ROJO, 0.8))
        L.luces.append(T.Luz(np.array(ROJO) * 0.4, pos=(x + 5, y1 - 32, ZF + 30), radio=90, sombra=False))
    car = M.liso((0.7, 0.66, 0.6), brillo=0.5)
    L.objs.append(T.Cilindro(x1 - 60, ZF + 30, 7.5, y0, y0 + 12, car))              # torso en el piso
    L.objs.append(T.Cilindro(x1 - 44, ZF + 34, 5, y0, y0 + 10, car))                # cabeza


def _adorno_vitrina(L, x0, x1, y0, y1):
    """Sala del jefe: la vitrina de la tienda grande, con maniquíes en exhibición y focos."""
    car = M.liso((0.8, 0.77, 0.7), brillo=0.6)
    for x in range(x0 + 30, x1 - 20, 56):
        L.caja(x - 16, y0, ZF + 8, x + 16, y0 + 8, ZF + 40, M.liso((0.06, 0.06, 0.07), brillo=0.8))
        _maniqui(L.objs, x, ZF + 24, y0 + 8, car)
        L.luces.append(T.Luz((0.8, 0.8, 0.9), pos=(x, y0 + 130, ZF + 50), radio=90))
    L.caja(x0, y0 + 150, ZF, x1, y0 + 154, ZF + 4, M.metal((0.2, 0.2, 0.22), 999, brillo=1.0))


def _adorno_comida(L, x0, x1, y0, y1):
    """Patio de comidas bajo el tragaluz: mostradores de los locales con sus letreros, mesas y sillas."""
    cols = [(1.3, 0.45, 0.15), (1.2, 0.3, 0.6), (0.3, 0.7, 1.3), (1.2, 0.95, 0.4), (0.4, 1.1, 0.5)]

    def local(L, a, b, y0, y1):
        L.caja(a + 4, y0, ZF + 2, b - 4, y0 + 36, ZF + 20, M.metal((0.6, 0.6, 0.62), 999, seed=L.semilla(), brillo=1.2))
        L.caja(a + 4, y0 + 36, ZF, b - 4, y0 + 90, ZF + 1, M.liso((0.08, 0.07, 0.07)))
        _letrero(L, a + 10, b - 10, y0 + 96, cols[int(L.rng.integers(len(cols)))])

    def mesas(L, a, b, y0, y1):
        for x in range(a + 16, b - 16, 40):
            L.objs.append(T.Cilindro(x, ZF + 34, 11, y0 + 22, y0 + 24, M.liso((0.75, 0.72, 0.68), brillo=0.5)))
            L.objs.append(T.Cilindro(x, ZF + 34, 1.5, y0, y0 + 22, M.metal((0.5, 0.5, 0.52), 999, brillo=1.2)))
            if L.rng.random() < 0.5:     # silla volcada
                L.caja(x + 12, y0, ZF + 30, x + 22, y0 + 4, ZF + 40, M.liso((0.6, 0.2, 0.1), brillo=0.3))
    _divide(L, x0, x1, y0, y1, [local, mesas])


def _adorno_oficina(L, x0, x1, y0, y1):
    def escritorios(L, a, b, y0, y1):
        for x in range(a + 6, b - 50, 60):
            L.caja(x, y0 + 26, ZF + 14, x + 50, y0 + 30, ZF + 40, M.liso((0.3, 0.3, 0.32), brillo=0.4))
            L.caja(x + 2, y0, ZF + 16, x + 6, y0 + 26, ZF + 38, M.metal((0.25, 0.25, 0.27), 999))
            L.caja(x + 44, y0, ZF + 16, x + 48, y0 + 26, ZF + 38, M.metal((0.25, 0.25, 0.27), 999))
            L.caja(x + 14, y0 + 30, ZF + 18, x + 36, y0 + 46, ZF + 20, M.liso((0.03, 0.03, 0.03), brillo=0.8))
            L.caja(x + 16, y0 + 32, ZF + 20, x + 34, y0 + 44, ZF + 20.5, M.emisor((0.4, 0.9, 0.6), 0.45,
                   lambda u, v: 0.3 + 0.7 * ((np.floor(v) % 3) != 0)))

    def lockers(L, a, b, y0, y1):
        for x in range(a + 4, b - 20, 20):
            L.caja(x, y0, ZF + 2, x + 18, min(y1 - 10, y0 + 90), ZF + 18,
                   M.metal((0.3, 0.38, 0.42), panel=999, seed=L.semilla(), brillo=0.8, oxido=0.1))
            L.caja(x + 13, y0 + 40, ZF + 18, x + 15, y0 + 50, ZF + 19, M.metal((0.7, 0.7, 0.7), 999, brillo=1.4))
    _divide(L, x0, x1, y0, y1, [escritorios, lockers])


def _adorno_camaras(L, x0, x1, y0, y1):
    def monitores(L, a, b, y0, y1):
        top = min(y1 - 10, y0 + 130)
        L.caja(a, y0, ZF + 4, b, y0 + 30, ZF + 30, M.liso((0.12, 0.12, 0.13), brillo=0.5))
        for k, x in enumerate(range(a + 4, b - 30, 32)):
            for j, y in enumerate(range(y0 + 40, top - 24, 26)):
                L.caja(x, y, ZF + 2, x + 30, y + 22, ZF + 6, M.liso((0.03, 0.03, 0.035), brillo=0.8))
                L.caja(x + 2, y + 2, ZF + 6, x + 28, y + 20, ZF + 6.5, M.emisor((0.6, 0.8, 0.75), 0.4,
                       lambda u, v, s=k * 5 + j: (0.25 + 0.6 * ruido.fbm(u / 4, v / 4, 3, s)) *
                       (0.75 + 0.25 * (np.floor(v * 2) % 2))))
        L.luces.append(T.Luz((0.25, 0.35, 0.35), pos=((a + b) / 2, y0 + 70, ZF + 50), radio=100, sombra=False))

    def racks(L, a, b, y0, y1):
        for x in range(a + 4, b - 28, 30):
            L.caja(x, y0, ZF + 2, x + 26, min(y1 - 6, y0 + 110), ZF + 30, M.liso((0.05, 0.05, 0.06), brillo=0.6))
            for y in range(y0 + 8, min(y1 - 10, y0 + 104), 6):
                if L.rng.random() < 0.7:
                    c = [(0.3, 1.2, 0.4), (1.2, 0.7, 0.1), CIAN][int(L.rng.integers(3))]
                    L.caja(x + 4, y, ZF + 30, x + 6, y + 1.5, ZF + 30.5, M.emisor(c, 0.9))
    _divide(L, x0, x1, y0, y1, [monitores, racks])


def _adorno_pasillo(L, x0, x1, y0, y1):
    """Pasillo del centro comercial: locales cerrados con persiana, jardineras y bancas."""
    cols = [(1.3, 0.45, 0.15), (1.2, 0.3, 0.6), (0.3, 0.7, 1.3), (1.2, 0.95, 0.4)]

    def local(L, a, b, y0, y1):
        top = min(y1 - 24, y0 + 100)
        for y in range(y0 + 2, top, 5):
            L.caja(a + 6, y, ZF, b - 6, y + 3, ZF + 1, M.metal((0.34, 0.35, 0.36), 999, seed=L.semilla()))
        L.caja(a + 2, top, ZF, b - 2, top + 6, ZF + 4, M.metal((0.3, 0.31, 0.33), 999, brillo=1.0))
        _letrero(L, a + 10, b - 10, top + 10, cols[int(L.rng.integers(len(cols)))], 0.4)
        if L.rng.random() < 0.5:   # grafiti/arañazos de los invasores
            L.caja(a + 20, y0 + 20, ZF + 1, a + 24, y0 + 70, ZF + 1.5, M.liso((0.4, 0.05, 0.05)))

    def jardinera(L, a, b, y0, y1):
        L.caja(a + 10, y0, ZF + 20, b - 10, y0 + 20, ZF + 50, M.concreto((0.4, 0.39, 0.37), seed=L.semilla()))
        for k in range(int((b - a) / 12)):
            x = a + 14 + k * 12
            L.objs.append(T.Cilindro(x, ZF + 34, 7, y0 + 20, y0 + 20 + int(L.rng.integers(16, 40)),
                                     M.liso((0.1, 0.18, 0.08), brillo=0.05)))
    _divide(L, x0, x1, y0, y1, [local, jardinera, local, local], ancho=(110, 170))


def _adorno_escalera(L, x0, x1, y0, y1):
    """Caja de escalera: número del piso pintado, tubo contra incendios y luz de emergencia."""
    L.caja(x0 + 30, y0 + 40, ZF, x0 + 60, y0 + 70, ZF + 0.5, M.liso((0.55, 0.45, 0.08)))
    L.caja(x1 - 40, y0, ZF + 2, x1 - 34, y1, ZF + 8, M.metal((0.6, 0.08, 0.06), 999, brillo=1.0))
    L.caja(x0 + 90, y0 + 4, ZF, x0 + 150, y0 + 70, ZF + 3, M.metal((0.3, 0.32, 0.3), panel=999, seed=L.semilla()))
    L.caja(x0 + 95, y0 + 74, ZF, x0 + 125, y0 + 82, ZF + 2, M.emisor((0.2, 1.1, 0.35), 0.5))


def _adorno_azotea(L, x0, x1, y0, y1):
    pass


def _adorno_cine(L, x0, x1, y0, y1):
    if y1 - y0 > 120:      # la pantalla, con lo último que proyectaba (estática)
        L.caja(x0 + 30, y0 + 40, ZF, x1 - 30, y1 - 20, ZF + 1, M.emisor((0.55, 0.6, 0.7), 0.35,
               lambda u, v: 0.4 + 0.6 * ruido.valor(np.floor(u / 2), np.floor(v / 2), 9)))
        L.luces.append(T.Luz((0.3, 0.33, 0.4), pos=((x0 + x1) / 2, (y0 + y1) / 2, ZF + 120), radio=300))


def _adorno_ducto(L, x0, x1, y0, y1):
    for x in range(x0 + 20, x1 - 10, 64):
        L.caja(x, y0, ZF, x + 3, y1, ZF + 8, M.metal((0.15, 0.16, 0.17), 999, brillo=0.8))
    L.caja(x0, y0 + 30, ZF + 2, x1, y0 + 33, ZF + 5, M.liso((0.05, 0.05, 0.06), brillo=0.4))    # cables
    L.caja(x0, y0 + 36, ZF + 2, x1, y0 + 38, ZF + 5, M.liso((0.3, 0.05, 0.04), brillo=0.4))


def _adorno_entrada(L, x0, x1, y0, y1):
    """Entrada principal: puertas de vidrio rotas y la calle con luz de sodio afuera."""
    for x in range(x0 + 20, x1 - 40, 48):
        L.caja(x, y0, ZF - 2, x + 44, min(y1 - 10, y0 + 110), ZF - 1, M.vidrio((0.05, 0.07, 0.08), reflejo=0.3))
        L.caja(x, y0, ZF - 1, x + 3, min(y1 - 10, y0 + 110), ZF + 4, M.metal((0.3, 0.3, 0.32), 999, brillo=1.0))
    L.luces.append(T.Luz(np.array(SODIO) * 0.4, pos=((x0 + x1) / 2, y0 + 80, ZF - 60), radio=200, sombra=False))


def _adorno_rampa(L, x0, x1, y0, y1):
    L.caja(x0, y0 + 50, ZF, x1, y0 + 58, ZF + 1, M.liso((0.55, 0.45, 0.08)))
    for x in range(x0 + 20, x1 - 20, 90):
        L.caja(x, y0, ZF + 2, x + 24, y1, ZF + 26, M.concreto((0.36, 0.35, 0.34), seed=L.semilla()))


def _adorno_estacionamiento(L, x0, x1, y0, y1):
    for x in range(x0 + 40, x1 - 30, 160):
        L.caja(x, y0, ZF + 2, x + 28, y1, ZF + 30, M.concreto((0.34, 0.33, 0.32), seed=L.semilla()))
        L.caja(x, y0 + 60, ZF + 30, x + 28, y0 + 66, ZF + 31, M.liso((0.55, 0.45, 0.08)))
        L.caja(x + 4, y0 + 70, ZF + 30, x + 24, y0 + 84, ZF + 31, M.liso((0.1, 0.25, 0.5)))
    L.caja(x0, y0, ZF + 40, x1, y0 + 1, ZF + 42, M.liso((0.7, 0.7, 0.65)))


def _adorno_salida(L, x0, x1, y0, y1):
    """La salida a la ciudad: el portón abierto y el resplandor del incendio afuera."""
    L.caja(x0 + 40, y0, ZF - 1, x1 - 40, min(y1 - 10, y0 + 130), ZF - 0.5, M.emisor((1.0, 0.45, 0.15), 0.35,
           lambda u, v: 0.3 + 0.7 * ruido.fbm(u / 30, v / 20, 4, 5)))
    L.luces.append(T.Luz((1.0, 0.45, 0.2), pos=((x0 + x1) / 2, y0 + 60, ZF + 80), radio=260, sombra=False))


def _adorno_calderas(L, x0, x1, y0, y1):
    tanque = M.metal((0.35, 0.3, 0.26), panel=999, seed=L.semilla(), brillo=0.9, oxido=0.5)
    for x in range(x0 + 30, x1 - 30, 110):
        L.objs.append(T.Cilindro(x, ZF + 30, 26, y0, min(y1 - 20, y0 + 120), tanque))
        L.caja(x - 6, y0 + 30, ZF + 56, x + 6, y0 + 42, ZF + 57, M.emisor((1.4, 0.5, 0.1), 0.8))
    for y in (y1 - 22, y1 - 34):
        L.caja(x0, y - 4, ZF + 4, x1, y + 4, ZF + 12, M.metal((0.3, 0.28, 0.26), panel=60, seed=L.semilla(),
                                                               brillo=0.8, oxido=0.4))


def _adorno_montacargas(L, x0, x1, y0, y1):
    for x in range(x0, x1, 12):
        L.caja(x, y0, ZF + 2, x + 2, y1, ZF + 4, M.metal((0.4, 0.38, 0.3), 999, brillo=0.8, oxido=0.4))


# ---------------------------------------------------------------- cosas fijas que se dibujan en el plano A
def cosas(L):
    for c in L.s.cosas:
        tipo, x, y = c[0], c[1], c[2]
        yw = L.H - y
        if tipo == "pedestal" and L.s.n != 1:
            L.objs.append(T.Cilindro(x, -14, 30, yw, yw + 3, M.metal((0.5, 0.52, 0.56), 999, brillo=1.4)))
            L.objs.append(T.Cilindro(x, -14, 26, yw + 3, yw + 4, M.emisor(CIAN, 0.9)))
            L.caja(x - 8, yw, -60, x + 8, yw + 90, -48, M.metal((0.2, 0.21, 0.23), 999, brillo=1.0))
            L.caja(x - 6, yw + 60, -48, x + 6, yw + 80, -47.5, M.emisor(CIAN, 0.6))
            L.luces.append(T.Luz(np.array(CIAN) * 0.6, pos=(x, yw + 30, 30), radio=70))
        elif tipo == "mapa":       # directorio "Usted está aquí"
            L.caja(x - 30, yw, ZF + 10, x + 30, yw + 70, ZF + 16, M.metal((0.15, 0.15, 0.17), 999, brillo=0.9))
            L.caja(x - 26, yw + 20, ZF + 16, x + 26, yw + 66, ZF + 16.5, M.emisor((0.6, 0.75, 1.0), 0.6,
                   lambda u, v: 0.35 + 0.65 * (((np.floor(u / 6) + np.floor(v / 5)) % 3) == 0)))
            L.luces.append(T.Luz((0.3, 0.4, 0.6), pos=(x, yw + 40, ZF + 40), radio=60, sombra=False))
        elif tipo == "terminal":
            L.caja(x - 14, yw, ZF + 20, x + 14, yw + 30, ZF + 40, M.metal((0.22, 0.23, 0.25), 999, brillo=1.0))
            L.caja(x - 12, yw + 30, ZF + 24, x + 12, yw + 48, ZF + 26, M.liso((0.03, 0.03, 0.03), brillo=0.8))
            L.caja(x - 10, yw + 32, ZF + 26, x + 10, yw + 46, ZF + 26.5, M.emisor((1.2, 0.35, 0.15), 0.7))
        elif tipo == "salida":
            L.caja(x - 20, yw + 70, ZF + 10, x + 20, yw + 84, ZF + 12, M.emisor((0.2, 1.1, 0.35), 0.7))


# ---------------------------------------------------------------- render
def trazar(esc, W, H, ss=2, franja=96):
    img = np.zeros((H, W, 3)); al = np.zeros((H, W))
    for y in range(0, H, franja):
        h = min(franja, H - y)
        o, d = T.frontal(W, h, 0, H - y - h, ss, inclina=INCL)
        im, a = T.render(esc, o, d, W, h, ss, alfa=True)
        img[y:y + h], al[y:y + h] = im, a
    return T.tono(img, 1.35, contraste=0.6, sat=1.2), al


def escena(s):
    t = tema(getattr(s, "tema", s.n))
    L = Lienzo(s)
    fondo(L, t)
    bloques(L, t)
    puertas(L, t)
    cosas(L)
    if getattr(s, "tema", s.n) == 17:              # azotea: cielo de noche al fondo con la nave y el resplandor de la ciudad
        L.caja(0, 0, -400, L.W, L.H, -398, M.emisor((0.05, 0.07, 0.14), 1.0,
               lambda u, v: 0.5 + 0.5 * (v / L.H) + 3.0 * (ruido.valor(np.floor(u), np.floor(v), 3) > 0.995)))
        L.luces.append(T.Luz((0.35, 0.4, 0.6), dir=(0.3, -1.0, -0.4)))
    if s.oscura:               # estacionamiento sin luz: solo lo que alcanzan las de sodio
        L.luces = [l for l in L.luces if l.pos is None or l.radio < 300]
    return T.Escena(L.objs, L.luces, ambiente=t["amb"], ao=(3, 24))


def _bodega(s):
    """Sala 1: la escena de tools/realista/sala_inicio.py con la persiana del local de la derecha medio levantada
    (se pasa por debajo al piso de ventas) y el atrio de la zona 1 en el plano B."""
    import sala_inicio as SI
    import muestra
    esc = SI.escena()
    quitar = []
    for o in esc.objs:
        if isinstance(o, T.Caja) and o.a[0] == 740 and o.b[0] == 840 and o.b[1] <= 108:
            quitar.append(o)
    for o in quitar: esc.objs.remove(o)
    lam = M.metal((0.24, 0.25, 0.26), panel=999, seed=124)
    esc.objs.append(T.Caja((744, 82, -40), (840, 108, 6), M.metal((0.38, 0.39, 0.4), panel=999, seed=123, brillo=0.7)))
    for y in range(86, 104, 6):
        esc.objs.append(T.Caja((744, y, 6), (840, y + 2, 7), lam))
    esc.objs.append(T.Caja((744, 80, -40), (840, 84, 9), M.metal((0.2, 0.2, 0.22), 999, brillo=1.0)))   # barra
    esc.objs.append(T.Caja((744, SI.PISO - 4, -120), (840, 110, -116), M.yeso((0.2, 0.19, 0.19), 0.5, seed=125)))
    esc.objs.append(T.Caja((744, SI.PISO - 4, -116), (840, SI.PISO, 6), M.marmol((0.3, 0.29, 0.28),
                                                                                   (0.15, 0.14, 0.15), losa=24)))
    esc.luces.append(T.Luz((0.5, 0.55, 0.7), pos=(800, 60, -80), radio=90))
    a, al = trazar(esc, 800, 224)
    b = muestra.render("comercial", 1, True)[0]
    return a, al, b


def _atrio(s):
    """Sala 6: la escena de tools/realista/sala_atrio.py con las puertas abiertas en los muros de los lados y en el
    piso del sótano (las cajas de esos muros se rehacen desde la cuadrícula con las puertas)."""
    import sala_atrio as SA
    import muestra
    esc = SA.escena()
    H = SA.H
    quitar = []
    for o in esc.objs:
        if not isinstance(o, T.Caja): continue
        lado = (o.a[0] == 0 and o.b[0] == 16) or (o.a[0] == 368 and o.b[0] == 384)
        piso = o.a[0] == 16 and o.b[0] == 368 and o.b[1] <= H - 80 * 8 + 6 and o.a[1] <= 1
        if (lado and o.b[1] - o.a[1] > 600) or piso:
            quitar.append(o)
    for o in quitar: esc.objs.remove(o)
    L = Lienzo(s)
    t = tema(6)
    conc = M.concreto((0.33, 0.33, 0.34), seed=41, grietas=False)
    g = s.g
    sub = np.full_like(g, ".")
    sub[:, 0:2] = g[:, 0:2]; sub[:, 46:48] = g[:, 46:48]; sub[80:84, 2:46] = g[80:84, 2:46]
    for (r0, r1, c0, c1) in rects(sub, "#=x"):
        L.caja_t(r0, r1, c0, c1, -90, 20, conc)
    for (r0, r1, c0, c1) in rects(sub[80:81], "#=x"):
        L.caja_t(80 + r0, 80 + r1, c0, c1, ZF - 10, 26, M.concreto((0.4, 0.39, 0.37), seed=61, grietas=False), dy0=5)
    # boca del sótano hacia la rampa: pozo oscuro con franjas
    L.caja_t(80, 83, 12, 19, ZF - 10, -10, M.liso((0.015, 0.015, 0.02)))
    t["banda"] = None
    puertas(L, t)
    esc.objs.extend(L.objs)
    a, al = trazar(esc, SA.W, SA.H)
    b = muestra.render("comercial", 1, True)[0]
    return SA.neutro(a), al, b


def render(s):
    if getattr(s, "tema", s.n) == 1: return _bodega(s)
    if getattr(s, "tema", s.n) == 6: return _atrio(s)
    a, _ = trazar(escena(s), s.W * 8, s.H * 8)
    return a, None, None


if __name__ == "__main__":
    import time
    from PIL import Image
    import salas
    todas = salas.todas()
    for n in [int(x) for x in sys.argv[1:]] or [3]:
        t0 = time.time()
        a, al, b = render(todas[n])
        Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"/tmp/n1_{n}.png")
        print(n, f"{time.time() - t0:.0f} s")
