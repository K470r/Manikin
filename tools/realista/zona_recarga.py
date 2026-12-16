"""Sala de recarga: la bodega de una tienda del centro comercial, donde SERA despierta. Es la primera sala del
juego.

Plano B: la pared del fondo de la bodega (bloques de concreto, estantería industrial con cajas y piezas de maniquí,
maniquíes envueltos en plástico, letrero verde de salida, tubo fluorescente y una baliza roja de emergencia que
gira; el giro son 8 cuadros animados de una región chica).
Plano A: el piso de vinilo, la estación de recarga (pedestal redondo con anillo cian, tótem con pantalla, cables
y brazos de sujeción), cajas apiladas que sirven de escalón, un maniquí apagado y un plafón con lámparas."""
import numpy as np
import ruido, trazador as T, materiales as M
from zona_cuevas import _yx

AMB = (0.025, 0.028, 0.035)
CIAN = (0.25, 1.1, 1.35)
ROJO = (1.5, 0.12, 0.08)
COMUN = 6


def _maniqui(objs, x, z, y0, mat, envuelto=False):
    """Maniquí de tienda: piernas, torso, cuello y cabeza (cilindros) sobre una base."""
    objs.append(T.Cilindro(x, z, 9, y0, y0 + 2, M.liso((0.08, 0.08, 0.08), brillo=0.5)))
    objs.append(T.Cilindro(x, z, 1.5, y0 + 2, y0 + 10, M.metal((0.6, 0.6, 0.62), 999, brillo=1.0)))
    objs.append(T.Cilindro(x - 3, z, 2.6, y0 + 10, y0 + 44, mat))
    objs.append(T.Cilindro(x + 3, z, 2.6, y0 + 10, y0 + 44, mat))
    objs.append(T.Cilindro(x, z, 7.5, y0 + 44, y0 + 72, mat))
    objs.append(T.Cilindro(x, z, 2.4, y0 + 72, y0 + 76, mat))
    objs.append(T.Cilindro(x, z, 5, y0 + 76, y0 + 88, mat))
    if envuelto:
        objs.append(T.Cilindro(x, z, 11, y0 + 6, y0 + 92, M.vidrio((0.12, 0.13, 0.14), reflejo=0.45, seed=x)))


def _estante(objs, a, b, z, rng):
    poste = M.metal((0.75, 0.38, 0.1), panel=999, seed=81, brillo=0.6)          # parales naranja de bodega
    viga = M.metal((0.3, 0.32, 0.36), panel=999, seed=82, brillo=0.5)
    carton = [(0.45, 0.32, 0.2), (0.5, 0.37, 0.24), (0.38, 0.27, 0.17)]
    for x in (a, b - 4):
        objs.append(T.Caja((x, 32, z - 40), (x + 4, 236, z - 36), poste))
        objs.append(T.Caja((x, 32, z - 4), (x + 4, 236, z), poste))
    for y in (70, 124, 178):
        objs.append(T.Caja((a, y - 3, z - 40), (b, y, z), viga))
        x = a + 6
        while x < b - 18:
            w = int(rng.integers(14, 30)); hh = int(rng.integers(12, 40)); d = int(rng.integers(18, 34))
            if rng.random() < 0.22:          # cabezas de maniquí sobre la repisa
                for k in range(min(3, (b - x - 6) // 12)):
                    objs.append(T.Cilindro(x + 6 + k * 12, z - 20, 5, y, y + 13,
                                           M.liso((0.82, 0.78, 0.7), brillo=0.5)))
                x += 40; continue
            objs.append(T.Caja((x, y, z - 4 - d), (x + w, y + min(hh, 48), z - 4),
                               M.liso(carton[int(rng.integers(3))], brillo=0.05)))
            if rng.random() < 0.5:           # cinta en la tapa
                objs.append(T.Caja((x + w / 2 - 2, y + min(hh, 48), z - 4 - d), (x + w / 2 + 2,
                                   y + min(hh, 48) + 0.5, z - 4), M.liso((0.6, 0.55, 0.4))))
            x += w + int(rng.integers(1, 5))


def escena_b():
    rng = np.random.default_rng(80)
    objs, luces = [], []
    objs.append(T.Caja((-200, 0, -200), (712, 32, 60), M.concreto((0.3, 0.29, 0.28), seed=83)))
    objs.append(T.Caja((-200, 32, -130), (712, 300, -110), M.ladrillo((0.34, 0.34, 0.33), (0.22, 0.22, 0.22),
                                                                       seed=84, hollin=0.2)))
    objs.append(T.Caja((-200, 236, -110), (712, 244, -60), M.metal((0.22, 0.22, 0.24), 999, brillo=0.3)))
    for (a, b) in ((-10, 170), (336, 522)):                  # dos estanterías; la segunda da la vuelta en 512
        _estante(objs, a, b, -70, rng)
    car = M.liso((0.8, 0.75, 0.66), brillo=0.5)
    for x in (206, 246, 290):
        _maniqui(objs, x, -80, 32, car)
    objs.append(T.Caja((214, 208, -110), (274, 222, -106), M.liso((0.05, 0.05, 0.05))))
    objs.append(T.Caja((218, 210, -106), (270, 220, -105), M.emisor((0.25, 1.4, 0.45), 1.0,
                lambda u, v: 0.25 + 0.75 * ((np.floor(u / 3) % 4) != 0) * ((v % 10) > 2))))
    objs.append(T.Caja((150, 230, -100), (360, 233, -94), M.emisor((0.85, 0.95, 1.0), 1.2)))
    objs.append(T.Cilindro(430, -106, 6, 196, 208, M.emisor(ROJO, 0.7)))          # baliza
    objs.append(T.Cilindro(430, -106, 8, 192, 196, M.metal((0.2, 0.2, 0.2), 999)))
    luces.append(T.Luz((0.55, 0.62, 0.7), pos=(255, 220, 0), radio=220))
    luces.append(T.Luz((0.2, 0.9, 0.35), pos=(244, 200, -90), radio=50, sombra=False))
    luces.append(T.Luz(np.array(ROJO) * 0.6, pos=(430, 200, -90), radio=110, sombra=False))
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def fondo_b_capas(w=512, h=256, ss=2, cuadros=8):
    esc = escena_b()
    o, d = T.frontal(w, h, 0, 0, ss, inclina=0.12)
    base = T.render(esc, o, d, w, h, ss)
    yy, xx = _yx(h, w)
    bx, by = 430, 50                            # la baliza en la imagen
    x0, x1, y0, y1 = 368, 496, 16, 88
    ventana = (np.sin(np.pi * ((xx - x0) / (x1 - x0)).clip(0, 1)) * np.sin(np.pi * ((yy - y0) / (y1 - y0))
               .clip(0, 1))) ** 1.2
    marcos = []
    for k in range(cuadros):
        phi = 2 * np.pi * k / cuadros
        frente = max(0.0, np.cos(phi))                       # el espejo mira a la cámara
        lado = np.sin(phi)
        sx = bx + lado * 44
        mancha = np.exp(-(((xx - sx) / 18) ** 2 + ((yy - by) / 26) ** 2)) * (0.3 + 0.7 * (1 - frente))
        haz = np.exp(-((yy - by) / 4) ** 2) * np.exp(-np.abs(xx - bx) / 40) * ((xx - bx) * lado > 0) * abs(lado)
        foco = np.exp(-(((xx - bx) / 7) ** 2 + ((yy - by) / 6) ** 2)) * (0.6 + 1.6 * frente)
        luz = (mancha * 0.5 + haz * 0.6) * ventana + foco
        img = base + np.array(ROJO)[None, None] * luz[..., None] * 0.6
        marcos.append(T.tono(img, 1.6, contraste=0.55, sat=1.1))
    regiones = [(y0, y1, x0, x1)]
    bandas = [(0, h, 0.5, 0.5, 0.0)]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones)


def escena_a():
    objs, luces = [], []
    vinil = M.marmol((0.4, 0.39, 0.36), (0.25, 0.24, 0.23), losa=32, seed=90, reflejo=0.25)
    objs.append(T.Caja((-50, 0, -60), (600, 32, 40), vinil))
    plafon = M.yeso((0.34, 0.33, 0.32), 0.4, seed=91)
    objs.append(T.Caja((-50, 206, 30), (600, 240, 40), plafon))
    for x in (40, 300):
        objs.append(T.Caja((x, 205, 30), (x + 64, 206, 40), M.emisor((0.8, 0.9, 1.0), 0.8)))
    # estación de recarga
    cx = 120
    oscuro = M.metal((0.16, 0.17, 0.19), panel=20, seed=92, brillo=1.0)
    objs.append(T.Cilindro(cx, -12, 36, 32, 42, M.metal((0.55, 0.56, 0.6), 999, seed=93, brillo=1.4)))
    objs.append(T.Cilindro(cx, -12, 37, 42, 44, M.emisor(CIAN, 1.2)))
    objs.append(T.Cilindro(cx, -12, 30, 44, 45, M.metal((0.3, 0.3, 0.33), 999, brillo=1.0)))
    objs.append(T.Caja((cx - 22, 44, -50), (cx + 22, 176, -38), oscuro))
    objs.append(T.Caja((cx - 16, 112, -38), (cx + 16, 150, -37), M.emisor(CIAN, 0.55,
                lambda u, v: 0.2 + 0.8 * ((v % 6) > 3) * (ruido.valor(np.floor(u / 2), np.floor(v / 6), 5) > 0.35))))
    for y in (70, 88):
        objs.append(T.Caja((cx - 18, y, -38), (cx + 18, y + 3, -36), M.emisor(CIAN, 0.45)))
    for s in (-1, 1):                         # brazos de sujeción
        xa, xb = sorted((cx + s * 22, cx + s * 36))
        objs.append(T.Caja((xa, 120, -46), (xb, 128, -36), oscuro))
        xa, xb = sorted((cx + s * 30, cx + s * 36))
        objs.append(T.Caja((xa, 116, -46), (xb, 132, -30), oscuro))
    cable = M.liso((0.05, 0.05, 0.06), brillo=0.6)
    for x, r in ((cx - 10, 2.2), (cx + 6, 1.6), (cx + 14, 2.6)):
        objs.append(T.Cilindro(x, -52, r, 176, 206, cable))
    objs.append(T.Caja((cx + 22, 32, -54), (cx + 150, 34, -50), cable))
    # cajas apiladas (escalón) y un maniquí apagado
    carton = M.liso((0.46, 0.33, 0.2), brillo=0.05)
    for (a, b, y0, y1) in ((262, 318, 32, 64), (270, 312, 64, 92), (330, 370, 32, 56)):
        objs.append(T.Caja((a, y0, -30), (b, y1, 4), carton))
        objs.append(T.Caja(((a + b) / 2 - 3, y1, -30), ((a + b) / 2 + 3, y1 + 0.5, 4), M.liso((0.62, 0.56, 0.4))))
    _maniqui(objs, 215, -20, 32, M.liso((0.78, 0.74, 0.66), brillo=0.5))
    # carrito y estante bajo a la derecha
    est = M.metal((0.75, 0.38, 0.1), panel=999, seed=94, brillo=0.6)
    for x in (420, 500):
        objs.append(T.Caja((x, 32, -50), (x + 4, 150, -46), est))
    for y in (76, 120):
        objs.append(T.Caja((420, y - 3, -50), (504, y, -20), M.metal((0.3, 0.32, 0.36), 999, brillo=0.5)))
        objs.append(T.Caja((428, y, -46), (456, y + 22, -24), carton))
        objs.append(T.Caja((462, y, -44), (496, y + 14, -26), M.liso((0.38, 0.27, 0.17))))
    luces.append(T.Luz(np.array(CIAN) * 0.7, pos=(cx, 50, 40), radio=55))
    luces.append(T.Luz((0.7, 0.78, 0.85), pos=(330, 200, 30), radio=200))
    luces.append(T.Luz(np.array(ROJO) * 0.8, pos=(510, 190, 10), radio=90, sombra=False))
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def sala_a(w=512, h=224, ss=2):
    esc = escena_a()
    o, d = T.frontal(w, h, 0, 0, ss, inclina=0.15)
    img, a = T.render(esc, o, d, w, h, ss, alfa=True)
    return T.tono(img, 1.6, contraste=0.6, sat=1.1), a
