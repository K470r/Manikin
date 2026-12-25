"""La primera sala del juego, en largo: 5 pantallas trazadas con las MISMAS escenas ya aprobadas, no con piezas nuevas.

  0..230      el rincón donde termina el prólogo (tools/intro/esc6_maniqui.py): listones, pedestal, poste de luz,
              escombros y el maniquí en su cajón, con el panel y el perchero de tools/realista/sala_inicio.py
  232..824    la trastienda de tools/realista/zona_recarga.py: ladrillo, estantes naranjas, cajas y maniquíes
  832..1084   la vitrina, el mostrador y el frente de neón con la puerta rota (sala_inicio.py)
  1084..1600  el pasillo con columnas y jardinera, y la persiana medio levantada del piso de ventas (sala_inicio.py)

Para que quepa en la VRAM, los materiales de pisos, muros y techos se repiten cada PER px (la costura cae en una junta)
y la luz general es pareja; las lámparas, la estación y el neón alumbran solo cerca. Así lo que se repite sale con los
mismos tiles, y lo que no se repite se nota."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, "..", "realista"), os.path.join(AQUI, "..", "nivel1")]
import atrio                    # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import sala_inicio as SI        # noqa: E402
import trazador as T            # noqa: E402
from zona_recarga import CIAN, ROJO, _maniqui     # noqa: E402

W, H, PISO, ZF = 1600, 224, SI.PISO, -60
TR0, TR1 = 232, 824             # trastienda
DX = 640                        # cuánto se corre la vitrina, el mostrador, el frente y el pasillo
FIN = 800                       # cuánto se corre el local de la persiana


def per(mat, pu, pv=0):
    """El mismo material, repetido cada pu px (y cada pv de alto)."""
    f = lambda u, v: (u % pu, v % pv if pv else v)
    color, rel, em = mat.color, mat.relieve, mat.emision
    return T.Material(lambda p, n, u, v: color(p, n, *f(u, v)), relieve=(lambda u, v: rel(*f(u, v))) if rel else None,
                      escala_relieve=mat.er, brillo=mat.brillo, dureza=mat.dureza, reflejo=mat.reflejo,
                      emision=(lambda p, n, u, v: em(p, n, *f(u, v))) if em else None)


def corre(o, dx):
    """Un objeto de sala_inicio corrido dx px, con su textura."""
    m = o.mat
    c, e, r = m.color, m.emision, m.relieve
    # la cara de lado usa z como u: solo se corre donde u es x
    mu = lambda n, u: np.where(np.abs(n).argmax(1) == 0, u, u - dx)
    mat = T.Material(lambda p, n, u, v: c(p, n, mu(n, u), v), relieve=(lambda u, v: r(u - dx, v)) if r else None,
                     escala_relieve=m.er, brillo=m.brillo, dureza=m.dureza, reflejo=m.reflejo,
                     emision=(lambda p, n, u, v: e(p, n, mu(n, u), v)) if e else None)
    if isinstance(o, T.Caja): return T.Caja(o.a + (dx, 0, 0), o.b + (dx, 0, 0), mat)
    return T.Cilindro(o.cx + dx, o.cz, o.r, o.y0, o.y1, mat)


def lim(o): return T._limites(o)


# Proporciones: SERA mide 56 px, 1,75 m. Todo lo que se pone aquí se piensa en metros.
M1 = 32.0


def encoge(objs, k, x0, z0=-30.0, y0=PISO):
    """Objetos de otra escena, más chicos: se escalan alrededor de un punto del piso."""
    out = []
    e = lambda v: np.array([x0, y0, z0]) + (np.asarray(v, float) - (x0, y0, z0)) * k
    for o in objs:
        if isinstance(o, T.Caja): out.append(T.Caja(tuple(e(o.a)), tuple(e(o.b)), o.mat))
        else:
            a, b = e((o.cx, o.y0, o.cz)), e((o.cx, o.y1, o.cz))
            out.append(T.Cilindro(a[0], a[2], max(o.r * k, 0.8), a[1], b[1], o.mat))
    return out


def maniqui(objs, x, z, y0, mat):
    """El maniquí de zona_recarga, del alto de SERA."""
    tmp = []
    _maniqui(tmp, x, z, PISO, mat)
    objs += [type(o)(o.a + (0, y0 - PISO, 0), o.b + (0, y0 - PISO, 0), o.mat) if isinstance(o, T.Caja) else
             T.Cilindro(o.cx, o.cz, o.r, o.y0 + y0 - PISO, o.y1 + y0 - PISO, o.mat) for o in encoge(tmp, 0.64, x, z)]


def estante(objs, a, b, z, seed):
    """La estantería de bodega de zona_recarga: 2,8 m de alto, cuatro repisas, cajas de 30 a 60 cm."""
    rng = np.random.default_rng(seed)
    poste = M.metal((0.75, 0.38, 0.1), panel=999, seed=81, brillo=0.6)
    viga = M.metal((0.3, 0.32, 0.36), panel=999, seed=82, brillo=0.5)
    carton = [(0.45, 0.32, 0.2), (0.5, 0.37, 0.24), (0.38, 0.27, 0.17)]
    for x in (a, (a + b) / 2 - 1, b - 3):
        for zz in (z - 24, z - 3): objs.append(T.Caja((x, PISO, zz), (x + 3, PISO + 92, zz + 3), poste))
    for y in (PISO + 4, PISO + 28, PISO + 52, PISO + 76):
        objs.append(T.Caja((a, y - 2, z - 24), (b, y, z), viga))
        x = a + 5
        while x < b - 14:
            w, hh, d = int(rng.integers(10, 19)), int(rng.integers(8, 18)), int(rng.integers(12, 20))
            if x + w > b - 4: break
            if rng.random() < 0.2 and x + 24 < b:
                for k in range(3):
                    objs.append(T.Cilindro(x + 4 + k * 8, z - 12, 3.2, y, y + 9, M.liso((0.82, 0.78, 0.7), brillo=0.5)))
                x += 26; continue
            objs.append(T.Caja((x, y, z - 3 - d), (x + w, y + hh, z - 3), M.liso(carton[int(rng.integers(3))], brillo=0.05)))
            if rng.random() < 0.5:
                objs.append(T.Caja((x + w / 2 - 1, y, z - 3), (x + w / 2 + 1, y + hh, z - 2.6), M.liso((0.6, 0.55, 0.4))))
            x += w + int(rng.integers(1, 5))


def listones(u, v):
    """La pared de listones de madera de la intro y el prólogo (tools/intro/esc6_maniqui.py): 4 px cada uno."""
    k = v % 4
    veta = ruido.fbm((u % 64) / 16, np.floor(v / 4) % 8 * 7.3, 2, 131)
    c = np.array([0.40, 0.235, 0.115]) * (0.75 + 0.5 * veta)[:, None]
    return np.where((k < 1.0)[:, None], c * 0.42, c)


def despertar(objs, hitos, base):
    """El rincón donde termina el prólogo: listones, luz ámbar entre las tablas, pedestal oscuro con aro cian, el poste con
    barras de luz, el cable, escombros y el maniquí sobre un cajón. Con las proporciones de la intro: el poste llega a la
    cabeza de SERA y el aro es apenas más ancho que ella."""
    objs.append(T.Caja((-20, PISO, ZF - 6), (TR0, 136, ZF), T.Material(lambda p, n, u, v: listones(u, v), brillo=0.1)))
    objs.append(T.Caja((-20, 136, ZF - 6), (TR0, 224, ZF), per(M.yeso((0.26, 0.21, 0.18), 0.25, seed=103), 64)))
    objs.append(T.Caja((16, 134, ZF), (TR0, 138, ZF + 4), M.liso((0.30, 0.18, 0.09), brillo=0.2)))
    objs.append(T.Caja((16, PISO, ZF), (34, 134, ZF + 1), M.emisor((1.5, 0.62, 0.34), 0.6)))
    for a in (16, 21, 26, 31): objs.append(T.Caja((a, PISO, ZF + 1), (a + 4, 134, ZF + 3), M.liso((0.40, 0.24, 0.13), brillo=0.1)))
    cx = 84
    oscuro = M.metal((0.10, 0.10, 0.115), panel=20, seed=108, brillo=1.0)
    hitos.append(T.Cilindro(cx, -14, 20, PISO, PISO + 2.4, M.liso((0.05, 0.05, 0.055), brillo=0.6)))
    hitos.append(T.Cilindro(cx, -14, 19.4, PISO + 2.4, PISO + 3.2, M.emisor(CIAN, 1.4)))
    hitos.append(T.Cilindro(cx, -14, 16.6, PISO + 3.2, PISO + 3.6, M.liso((0.07, 0.07, 0.08), brillo=0.8)))
    hitos.append(T.Caja((cx - 8, PISO + 3, -42), (cx + 8, PISO + 60, -34), oscuro))
    hitos.append(T.Caja((cx - 10, PISO + 58, -42), (cx + 10, PISO + 63, -32), oscuro))
    for y in range(PISO + 18, PISO + 54, 7):
        hitos.append(T.Caja((cx - 5, y, -34), (cx + 5, y + 3, -33.4), M.emisor((0.6, 1.3, 1.45), 0.9)))
    negro = M.liso((0.04, 0.04, 0.045), brillo=0.4)
    objs.append(T.Caja((100, PISO, -34), (196, PISO + 1.5, -32), negro))                 # el cable, por el piso
    rng = np.random.default_rng(132)
    for x0, x1, k in ((18, 50, 8), (112, 150, 6), (176, 196, 3)):                        # escombros
        for _ in range(k):
            x, w, h, z = rng.uniform(x0, x1), rng.integers(3, 9), rng.integers(2, 5), rng.uniform(-44, -8)
            objs.append(T.Caja((x, PISO, z - 4), (x + w, PISO + h, z), M.liso((0.52, 0.44, 0.34), brillo=0.05)))
    panel = [o for o in base if lim(o)[0][0] >= 128 and lim(o)[1][0] <= 156 and 80 < lim(o)[0][1] and lim(o)[1][1] < 150]
    objs += encoge(panel, 0.6, 122, ZF, PISO + 10)
    perchero = [o for o in base if 158 <= lim(o)[0][0] and lim(o)[1][0] <= 214 and lim(o)[1][1] < 132
                and isinstance(o, T.Caja) and lim(o)[0][2] > ZF]
    objs += encoge(perchero, 0.56, 150)
    objs.append(T.Caja((200, PISO, -46), (222, PISO + 11, -24), M.liso((0.42, 0.25, 0.11), brillo=0.1)))
    maniqui(objs, 211, -35, PISO + 11, M.liso((0.62, 0.52, 0.40), brillo=0.4))


VENTANAS = [(x, x + 48) for x in range(264, 772, 112)]                    # altas: por ahí entra el humo
CAJAS = ((448, 504, 0, 32), (456, 496, 32, 48), (512, 544, 0, 16))         # x0, x1, y0, y1 sobre el piso; se pisan
MOSTRADOR = (232 + DX, 312 + DX, 32)                                       # 2,5 m de largo, 1 m de alto


def escena(con_hitos=True):
    base = SI.escena().objs
    objs, hitos = [], []
    d = DX
    for o in base:                                                         # del pasillo: columnas, jardinera y escombro
        a, b = lim(o)
        if 446 <= a[0] and b[0] < 736 and b[0] - a[0] < 130: objs.append(corre(o, d))
    despertar(objs, hitos, base)
    # pisos: vinilo de la tienda y mármol del pasillo
    objs.append(T.Caja((-40, 0, -120), (440 + d, PISO, 40), per(M.marmol((0.36, 0.3, 0.25), (0.2, 0.16, 0.13), losa=16,
                                                                       seed=101, reflejo=0.2), 64)))
    objs.append(T.Caja((440 + d, 0, -120), (W + 40, PISO, 40), per(M.marmol((0.34, 0.33, 0.33), (0.12, 0.11, 0.13), losa=32,
                                                                           seed=102, reflejo=0.3), 64)))
    marco = M.metal((0.22, 0.22, 0.24), panel=999, seed=104, brillo=1.0)
    yeso = per(M.yeso((0.42, 0.36, 0.31), 0.12, seed=103), 64)
    # trastienda: muro de bloque con ventanas altas por las que se ve pasar el humo
    lad = per(M.ladrillo((0.34, 0.34, 0.33), (0.22, 0.22, 0.22), seed=84, hollin=0.2), 112, 48)
    va, vb = 158, 182
    vent = VENTANAS
    objs.append(T.Caja((TR0, PISO, ZF - 6), (TR1, va, ZF), lad)); objs.append(T.Caja((TR0, vb, ZF - 6), (TR1, 224, ZF), lad))
    borde = [TR0] + [v for q in vent for v in q] + [TR1]
    for a, b in zip(borde[0::2], borde[1::2]): objs.append(T.Caja((a, va, ZF - 6), (b, vb, ZF), lad))
    for a, b in vent:
        for q in ((a - 2, va - 2, b + 2, va), (a - 2, vb, b + 2, vb + 2), (a - 2, va, a, vb), (b, va, b + 2, vb), (a + 23, va, a + 25, vb)):
            objs.append(T.Caja((q[0], q[1], ZF), (q[2], q[3], ZF + 2), marco))
    tubo = M.metal((0.30, 0.31, 0.33), panel=56, seed=133, brillo=0.8)                   # ducto y tubería bajo las ventanas
    objs.append(T.Caja((TR0, 138, ZF), (TR1, 148, ZF + 12), tubo))
    for x in range(TR0 + 24, TR1, 112): objs.append(T.Caja((x, 136, ZF), (x + 3, 150, ZF + 13), marco))
    for x in (TR0 - 4, TR1 - 4): objs.append(T.Caja((x, PISO, ZF), (x + 12, 200, ZF + 22), marco))
    for a, b, s in ((252, 340, 80), (348, 428, 81), (640, 728, 80), (736, 812, 82)): estante(objs, a, b, -24, s)
    car = M.liso((0.78, 0.74, 0.66), brillo=0.5)
    for x in (572, 594, 616): maniqui(objs, x, -34, PISO, car)
    carton, cinta = [(0.46, 0.33, 0.2), (0.40, 0.285, 0.175), (0.5, 0.37, 0.24)], M.liso((0.62, 0.56, 0.4))
    n = 0
    for (x0, x1, y0, y1) in CAJAS:                                          # cajas de 60 a 90 cm, apiladas
        for y in range(y0, y1, 16):
            k = max(1, round((x1 - x0) / 24)); w = (x1 - x0) / k
            for q in range(k):
                a, b = x0 + q * w, x0 + (q + 1) * w - 0.7
                objs.append(T.Caja((a, PISO + y, -26 + (n % 3)), (b, PISO + y + 15.6, 4 - (n % 2)), M.liso(carton[n % 3], brillo=0.05)))
                objs.append(T.Caja(((a + b) / 2 - 1.5, PISO + y, 3), ((a + b) / 2 + 1.5, PISO + y + 15.7, 4.4), cinta)); n += 1
    # la rejilla del ducto con su luz cian (cabeza dron: para volver después)
    objs.append(T.Caja((468, 106, ZF), (508, 130, ZF + 1), M.emisor(CIAN, 0.34)))
    for (a, b, y0, y1) in ((464, 512, 130, 134), (464, 512, 102, 106), (464, 468, 102, 134), (508, 512, 102, 134)):
        objs.append(T.Caja((a, y0, ZF), (b, y1, ZF + 5), marco))
    for y in range(109, 130, 4): objs.append(T.Caja((468, y, ZF + 1), (508, y + 2, ZF + 4), marco))
    # la tienda: escaparate de 2,1 m de alto con montante, en paños de 1,5 m
    g0, g1, ya, yb, yc, yd = TR1 + 12, 388 + d, PISO + 12, PISO + 80, PISO + 90, PISO + 114
    for (a, b, y0, y1) in ((TR1, g0, PISO, 224), (g1, 400 + d, PISO, 224), (g0, g1, PISO, ya), (g0, g1, yb, yc), (g0, g1, yd, 224),
                           (400 + d, 436 + d, PISO + 70, 224), (436 + d, 440 + d, PISO, 224)):
        objs.append(T.Caja((a, y0, ZF - 6), (b, y1, ZF), yeso))
    np_ = 4
    for k in range(np_ + 1):
        x = g0 + (g1 - g0) * k / np_
        objs.append(T.Caja((x - 1.5, ya, ZF), (x + 1.5, yd, ZF + 3), marco))
    for y in (ya - 2, yb, yc - 2, yd): objs.append(T.Caja((g0 - 2, y, ZF), (g1 + 2, y + 2, ZF + 3), marco))
    objs.append(T.Caja((16, PISO, ZF), (400 + d, PISO + 4, ZF + 2), M.liso((0.12, 0.1, 0.09), brillo=0.4)))
    maniqui(objs, 330 + d, -40, PISO + 6, car); maniqui(objs, 360 + d, -40, PISO + 6, car)
    objs.append(T.Caja((316 + d, PISO, -54), (376 + d, PISO + 6, -26), M.liso((0.30, 0.2, 0.13), brillo=0.3)))
    m0, m1, mh = MOSTRADOR
    objs.append(T.Caja((m0, PISO, -30), (m1, PISO + mh - 3, 2), M.metal((0.34, 0.2, 0.11), panel=20, seed=105, brillo=0.25)))
    objs.append(T.Caja((m0 - 2, PISO + mh - 3, -32), (m1 + 2, PISO + mh, 4), M.liso((0.55, 0.5, 0.46), brillo=0.6)))
    objs.append(T.Caja((m0 + 48, PISO + mh, -22), (m0 + 62, PISO + mh + 8, -10), M.liso((0.12, 0.12, 0.13), brillo=0.4)))
    objs.append(T.Caja((m0 + 50, PISO + mh + 2, -10), (m0 + 60, PISO + mh + 6, -9.5), M.emisor((0.3, 1.3, 0.6), 0.8)))
    # la puerta del frente, de 2,2 m, y su letrero de neón
    for q in ((400, 0, 403, 70), (433, 0, 436, 70), (400, 67, 436, 70)):
        objs.append(T.Caja((q[0] + d, PISO + q[1], ZF), (q[2] + d, PISO + q[3], ZF + 5), marco))
    hitos.append(T.Caja((398 + d, PISO + 78, ZF), (438 + d, PISO + 92, ZF + 2), M.liso((0.07, 0.03, 0.06))))
    hitos.append(T.Caja((400 + d, PISO + 80, ZF + 2), (436 + d, PISO + 90, ZF + 3), M.emisor((1.5, 0.28, 0.85), 0.8,
                 lambda u, v: 0.12 + 0.88 * ((np.floor((u - d) / 2) % 4) != 3) * (np.abs((v - PISO) % 10 - 5) < 4))))
    # techos y plafones
    objs.append(T.Caja((-40, 200, -120), (440 + d, 240, 4), per(M.yeso((0.3, 0.28, 0.27), 0.3, seed=106), 64)))
    objs.append(T.Caja((440 + d, 204, -10), (W + 40, 240, 4), per(M.yeso((0.36, 0.34, 0.34), 0.5, seed=116), 64)))
    tubos = [(160, 200), (336, 200), (672, 200), (896, 200), (992, 200), (1120, 204), (1280, 204), (1440, 204)]
    for x, y in tubos:
        objs.append(T.Caja((x, y - 1, -40 if y == 200 else -10), (x + 40, y, 20 if y == 200 else 4), M.emisor((1.0, 0.92, 0.8), 0.9)))
    # otra columna del pasillo, igual a las dos que ya había
    met = M.metal((0.6, 0.61, 0.66), panel=36, seed=117, brillo=1.4)
    x = 692 + d + 160
    objs.append(T.Cilindro(x, -20, 12, PISO, 204, met))
    objs.append(T.Cilindro(x, -20, 16, PISO, PISO + 14, M.metal((0.25, 0.25, 0.27), 999, seed=118, brillo=1.0)))
    # el local de la derecha, con la persiana medio levantada, como en tools/nivel1/adornos.py
    f = FIN
    objs.append(T.Caja((740 + f, 108, -40), (840 + f, 240, 10), per(M.yeso((0.32, 0.31, 0.32), 0.5, seed=122), 64)))
    objs.append(T.Caja((752 + f, 122, 10), (800 + f, 136, 12), M.liso((0.06, 0.06, 0.07), brillo=0.5)))
    objs.append(T.Caja((744 + f, 92, -40), (840 + f, 108, 6), M.metal((0.38, 0.39, 0.4), panel=999, seed=123, brillo=0.7)))
    for y in range(94, 106, 4):
        objs.append(T.Caja((744 + f, y, 6), (840 + f, y + 1.5, 7), M.metal((0.24, 0.25, 0.26), panel=999, seed=124)))
    objs.append(T.Caja((744 + f, 90, -40), (840 + f, 93, 9), M.metal((0.2, 0.2, 0.22), 999, brillo=1.0)))
    objs.append(T.Caja((736 + f, 104, -40), (840 + f, 110, 8), M.metal((0.26, 0.26, 0.28), panel=40, seed=113, brillo=0.8)))
    objs.append(T.Caja((744 + f, PISO - 4, -120), (840 + f, 110, -116), M.yeso((0.2, 0.19, 0.19), 0.5, seed=125)))
    # luces: pareja la general; las demás, solo cerca
    luces = [T.Luz((0.44, 0.38, 0.33), dir=(0.22, -0.52, -0.82))]
    for x, y in tubos:
        luces.append(T.Luz((0.8, 0.88, 1.05) if y == 204 else (1.45, 1.08, 0.78), pos=(x + 20, 186, 26), radio=90, corte=150))
    luces.append(T.Luz(np.array(CIAN) * 0.5, pos=(488, 116, -36), radio=30, sombra=False, corte=60))
    luces.append(T.Luz((1.0, 0.52, 0.27), pos=(40, 110, 24), radio=90, corte=220))
    if con_hitos:
        objs += hitos
        luces.append(T.Luz(np.array(CIAN) * 0.5, pos=(84, 40, 14), radio=30, corte=60))
        luces.append(T.Luz((1.0, 0.35, 0.7), pos=(418 + d, 108, -10), radio=36, sombra=False, corte=70))
    return T.Escena(objs, luces, ambiente=(0.05, 0.05, 0.062), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, con = q
    esc = escena(con)
    o, d = T.frontal(w, H, x, 0, 2, inclina=SI.INCL)
    im, a = T.render(esc, o, d, w, H, 2, alfa=True)
    return T.tono(im, 1.35, contraste=0.6, sat=1.2), a


def trazar():
    """-> (imagen sin hitos, alfa, imagen con hitos, alfa)."""
    n = 100
    q = [(x, n, c) for c in (False, True) for x in range(0, W, n)]
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, q, chunksize=1)
    k = len(r) // 2
    une = lambda v: (np.concatenate([a for a, _ in v], 1), np.concatenate([b for _, b in v], 1))
    return une(r[:k]) + une(r[k:])


def en_cache(nombre, f, *archivos):
    """Los trazados tardan: se guardan mientras no cambie el código que los hace (de este archivo, hasta aquí)."""
    import hashlib
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"def en_cache")[0])
    for a in archivos + (T.__file__, M.__file__, SI.__file__): k.update(open(a, "rb").read())
    os.makedirs(arte.CACHE, exist_ok=True)
    ruta = os.path.join(arte.CACHE, f"largo_{nombre}_{k.hexdigest()[:12]}.npz")
    if not os.path.exists(ruta): np.savez(ruta, *f())
    z = np.load(ruta)
    return [z[n] for n in z.files]


# Las dos paletas, en niveles de la Genesis (0-7): los tonos de la bodega aprobada, elegidos a mano porque en una sala
# tan larga la elección automática gasta casi todo en grises. Cada tile usa la que mejor le queda.
PAL_CALIDA = ("000", "111", "211", "222", "322", "333", "433", "544", "766", "321", "432", "531", "642", "511", "654")
PAL_FRIA = ("000", "111", "112", "213", "223", "334", "445", "556", "777", "122", "255", "267", "244", "645", "242")


def sala():
    """La sala para tools/largo/exportar.py."""
    from types import SimpleNamespace
    from salas import Sala
    i0, a0, i1, a1 = en_cache("bodega", trazar)
    fondo, letreros = en_cache("atrio", atrio.capas, atrio.__file__, atrio.ZC.__file__)
    t = SimpleNamespace(paleta=dict(comun=5, croma=True, rampa=3))
    s = Sala("BODEGA", t, W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL_CALIDA, PAL_FRIA)]
    s.bandas = atrio.BANDAS
    s.anim, s.anim_cada = atrio.animados(letreros), atrio.CADA
    s.fondo_max = 285                           # aquí no hay enemigos: su lugar en la VRAM es del atrio
    s.img, s.al = i0, a0
    for bx, by, bw, bh in ((3, 7, 9, 6), (64, 4, 6, 6)):                 # la estación con el perchero; el frente de neón
        q = np.s_[by * 16:(by + bh) * 16, bx * 16:(bx + bw) * 16]
        dif = np.abs(i1[q] - i0[q]).max(-1) + np.abs(a1[q] - a0[q])
        toca = dif.reshape(bh * 2, 8, bw * 2, 8).max((1, 3)) > 0.10
        if bx == 3: toca[4:, 13:18] = True                               # la ropa, para que no pierda sus colores
        s.hitos.append((i1[q], np.kron(toca, np.ones((8, 8))) * a1[q], bx, by, bw, bh))
    # humo: entra por las ventanas, llena la trastienda y se aclara hacia el pasillo; el techo queda en sombra
    s.humo = dict(zonas=((232, 1), (820, 3), (1090, 1), (W + 1, 2)), y0=26, y1=78,
                  bocas=[(a + 24, H - 182 + 14) for a, b in VENTANAS])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    s.sombra[3:5, TR0 // 8 + 1:TR1 // 8] = True                            # la trastienda: el humo se junta arriba
    for x in (336, 672): s.sombra[3, x // 8:x // 8 + 5] = False            # menos los plafones
    # colisión, en bloques: la misma de la sala de hoy, corrida, más las cajas de la trastienda
    y = lambda alto: (200 - alto) / 16
    s.solido(0, 0, 100, 1.5); s.solido(0, y(0), 100, 14); s.solido(0, 0, 1, 14)
    for x0, x1, y0, y1 in CAJAS: s.solido(x0 / 16, y(y1), x1 / 16, y(y0))
    s.solido(MOSTRADOR[0] / 16, y(MOSTRADOR[2]), MOSTRADOR[1] / 16, y(0))
    s.solido((576 + DX) / 16, y(32), (648 + DX) / 16, y(0))                # jardinera
    s.solido((744 + FIN) / 16, 0, 100, y(80))                              # el local de la persiana
    s.puertas.append(dict(lado="der", r0=15, r1=24, c0=198, c1=199, destino="SALA_N1_VENTAS"))
    s.puertas.append(dict(lado="arr", r0=0, r1=2, c0=58, c1=63, destino="SALA_N1_DUCTO", cerrojo="desacople"))   # sobre la rejilla
    s.inicio = (84, 200)
    s.lugares = [("INICIO", 84, 200), ("TRASTIENDA", 430, 200), ("VITRINA", 1010, 200), ("SALIDA", 1500, 200)]
    s.cosas = [("COSA_PEDESTAL", 0, 84, 200)]
    return s


if __name__ == "__main__":
    from PIL import Image
    i0, a0, i1, a1 = trazar()
    np.savez(sys.argv[1], i0=i0, a0=a0, i1=i1, a1=a1)
    v = np.where(a1[..., None] > 0.5, i1, (0.05, 0.05, 0.2))
    v = (np.clip(v, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :800], v[:, 800:]], 0)).resize((1600, 896), 0).save(sys.argv[1].replace(".npz", ".png"))
