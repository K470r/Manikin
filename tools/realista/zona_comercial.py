"""Zona 1, centro comercial (de noche, tras la invasión): estilo realista precalculado.

Plano B: el atrio en perspectiva (tres pisos de tiendas con estantes y maniquíes, balcones con barandal de vidrio,
tragaluz roto por donde entra la luz de la luna en haces). Plano A: el pasillo donde camina SERA (mármol pulido,
columnas forradas de metal, jardinera, banca, letrero colgante, escombro)."""
import numpy as np
import ruido, trazador as T, materiales as M

LUNA = (0.3, -1.0, -0.25)
AMB = (0.03, 0.033, 0.055)
CALIDAS = [(1.0, 0.72, 0.42), (0.55, 0.8, 1.0), (1.0, 0.55, 0.75), (0.85, 1.0, 0.7)]


def cielo(d):
    """Cielo de noche: azul profundo, nubes de humo y el resplandor de la nave al fondo."""
    y = d[:, 1].clip(-1, 1)
    base = np.array([0.02, 0.03, 0.08]) + (1 - y)[:, None] * np.array([0.08, 0.06, 0.12])
    u = d[:, 0] / np.maximum(d[:, 1], 0.05) * 2.5; v = d[:, 2] / np.maximum(d[:, 1], 0.05) * 2.5
    n = ruido.fbm(u, v, 5, 11)
    humo = (n - 0.42).clip(0, 1) * 2.2
    c = base * (1 - humo[:, None] * 0.5) + humo[:, None] * np.array([0.16, 0.13, 0.2])
    luna = (d @ -np.array(LUNA) / np.linalg.norm(LUNA)).clip(0) ** 400 * 6
    return c + luna[:, None] * np.array([0.9, 0.95, 1.0])


def _contenido(objs, a, b, y, z, tipo, rng, apagada):
    """Estantes con mercancía o maniquíes dentro del local."""
    if tipo in (0, 3):
        est = M.metal((0.3, 0.3, 0.32), panel=999, brillo=0.3)
        for yy in (y + 14, y + 40, y + 66):
            objs.append(T.Caja((a + 6, yy - 2, z - 78), (b - 6, yy, z - 58), est))
            x = a + 8
            while x < b - 12:
                w = rng.integers(5, 11); hh = rng.integers(8, 18)
                col = [(0.7, 0.2, 0.15), (0.2, 0.4, 0.75), (0.85, 0.75, 0.3), (0.3, 0.6, 0.35), (0.8, 0.8, 0.8)][
                    rng.integers(5)]
                objs.append(T.Caja((x, yy, z - 74), (x + w, yy + hh, z - 62), M.liso(col, brillo=0.3)))
                x += w + rng.integers(1, 4)
    else:
        car = M.liso((0.75, 0.7, 0.62), brillo=0.4)
        for x in np.linspace(a + 24, b - 24, 3):
            objs.append(T.Cilindro(x, z - 60, 7, y + 20, y + 66, car))
            objs.append(T.Cilindro(x, z - 60, 5, y + 66, y + 78, car))
            objs.append(T.Cilindro(x, z - 60, 2, y, y + 20, M.liso((0.1, 0.1, 0.1))))


def _tiendas(objs, luces, nivel_y, alto, x0, x1, z, rng):
    pared = M.yeso((0.46, 0.43, 0.4), 0.45, seed=21)
    col = M.metal((0.38, 0.39, 0.42), panel=40, seed=22, brillo=0.8)
    paso = 168
    for x in np.arange(x0, x1, paso):
        objs.append(T.Caja((x - 12, nivel_y, z - 10), (x + 12, nivel_y + alto, z + 6), col))
        a, b = x + 12, x + paso - 12
        tipo = int(rng.integers(4))
        luz = CALIDAS[tipo]
        apagada = rng.random() < 0.3
        f = 0.05 if apagada else 1.1
        objs.append(T.Caja((a, nivel_y, z - 90), (b, nivel_y + alto - 34, z - 80),
                           M.emisor(luz, f, lambda u, v, s=int(rng.integers(99)): 0.6 + 0.4 * ruido.fbm(u / 30, v / 30, 3, s))))
        objs.append(T.Caja((a, nivel_y - 1, z - 90), (b, nivel_y, z), M.marmol(seed=int(rng.integers(99)), reflejo=0.2)))
        _contenido(objs, a, b, nivel_y, z, tipo, rng, apagada)
        if not apagada:
            luces.append(T.Luz(np.array(luz) * 1.8, pos=((a + b) / 2, nivel_y + alto - 50, z + 10), radio=150,
                               sombra=False))
        if rng.random() < 0.65:
            objs.append(T.Caja((a, nivel_y, z - 2), (b, nivel_y + alto - 34, z),
                               M.vidrio(roto=0.0 if rng.random() < 0.6 else 1.0, seed=int(rng.integers(99)),
                                        reflejo=0.35)))
        objs.append(T.Caja((a, nivel_y + alto - 34, z - 4), (b, nivel_y + alto, z + 4), pared))
        if not apagada:
            sc = np.array(luz) * 2.2
            objs.append(T.Caja(((a + b) / 2 - 40, nivel_y + alto - 26, z + 4), ((a + b) / 2 + 40,
                               nivel_y + alto - 14, z + 6), M.emisor(tuple(sc), 1.0,
                               lambda u, v: 0.35 + 0.65 * ((np.floor(u / 3) % 3) != 0) * ((v % 12) > 2))))


def escena_b():
    rng = np.random.default_rng(7)
    objs, luces = [], []
    piso = M.marmol((0.42, 0.4, 0.38), (0.15, 0.15, 0.17), losa=80, seed=3, reflejo=0.25)
    objs.append(T.Caja((-1400, -10, -700), (1400, 0, 600), piso))
    Z = -470
    alto = 140
    for k in range(3):
        _tiendas(objs, luces, k * alto, alto, -760, 780, Z, rng)
    losa = M.concreto((0.36, 0.34, 0.33), seed=31)
    vid = M.vidrio((0.06, 0.1, 0.12), reflejo=0.2)
    pasam = M.metal((0.7, 0.7, 0.72), panel=999, brillo=1.2)
    for k in (1, 2):
        y = k * alto
        objs.append(T.Caja((-900, y - 8, Z), (900, y, Z + 110), losa))
        objs.append(T.Caja((-900, y, Z + 106), (900, y + 30, Z + 108), vid))
        objs.append(T.Caja((-900, y + 30, Z + 104), (900, y + 33, Z + 110), pasam))
        # tramo de barandal caído
        objs.append(T.Caja((120, y - 40, Z + 108), (220, y - 8, Z + 110), vid))
    techo = M.concreto((0.2, 0.2, 0.21), seed=41, grietas=False)
    YT = 3 * alto
    objs.append(T.Caja((-1400, YT, -700), (-260, YT + 20, 600), techo))
    objs.append(T.Caja((260, YT, -700), (1400, YT + 20, 600), techo))
    objs.append(T.Caja((-260, YT, -700), (260, YT + 20, Z + 120), techo))
    vig = M.metal((0.3, 0.3, 0.33), panel=999, brillo=0.4)
    for x in range(-260, 261, 65):
        objs.append(T.Caja((x - 3, YT, Z + 120), (x + 3, YT + 8, 600), vig))
    for z in range(Z + 120, 600, 90):
        objs.append(T.Caja((-260, YT, z - 3), (260, YT + 8, z + 3), vig))
    for x in range(-260, 260, 65):
        for z in range(Z + 120, 560, 90):
            if rng.random() < 0.25:
                objs.append(T.Caja((x + 3, YT + 6, z + 3), (x + 62, YT + 7, z + 87), M.vidrio(roto=1, reflejo=0.3,
                                                                                              seed=x + z)))
    jard = M.concreto((0.32, 0.31, 0.3), seed=51)
    for x in (-420, 40, 460):
        objs.append(T.Caja((x, 0, -260), (x + 120, 26, -200), jard))
    # escalera eléctrica: escalones
    esc = M.metal((0.45, 0.45, 0.48), panel=999, brillo=0.8)
    for i in range(20):
        objs.append(T.Caja((-330 + i * 7, 0, -330), (-310 + i * 7, i * 7 + 4, -290), esc))
    objs.append(T.Caja((-336, 0, -334), (-170, 6, -332), vid))
    luces.append(T.Luz((0.22, 0.27, 0.42), dir=LUNA))
    for x, k in ((-500, 1), (380, 2)):
        luces.append(T.Luz((1.4, 0.12, 0.08), pos=(x, k * alto + alto - 30, Z + 60), radio=60, sombra=False))
    return T.Escena(objs, luces, ambiente=AMB, cielo=cielo, niebla=((0.025, 0.03, 0.06), 0.0009), ao=(3, 30))


def haces(img, origen_x, ancho, fuerza=0.12, seed=3):
    """Haces de luz de luna que bajan del tragaluz (polvo en el aire), en la imagen ya tonificada."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    off = xx - origen_x - (yy * 0.35)
    rayas = ruido.valor(off / 9, np.zeros_like(off), seed) ** 3
    m = (np.abs(off) < ancho) * (1 - yy / h) ** 0.5
    polvo = ruido.fbm(xx / 20, yy / 20, 3, seed + 1)
    return img + (m * rayas * polvo * fuerza)[..., None] * np.array([0.6, 0.7, 1.0])


def fondo_b(w=512, h=256, ss=2):
    esc = escena_b()
    o, d = T.camara(w, h, (0, 120, 520), (0, 205, -470), fov=78, ss=ss)
    img = T.tono(T.render(esc, o, d, w, h, ss), 1.8, contraste=0.6, sat=1.15)
    return np.clip(haces(img, 250, 110), 0, 1)


def escena_a():
    objs, luces = [], []
    piso = M.marmol((0.36, 0.34, 0.33), (0.12, 0.11, 0.13), losa=64, seed=71, reflejo=0.3)
    objs.append(T.Caja((-50, 0, -60), (600, 32, 40), piso))
    plafon = M.yeso((0.38, 0.36, 0.35), 0.5, seed=72)
    objs.append(T.Caja((-50, 204, 30), (600, 240, 40), plafon))
    for x in range(10, 560, 128):
        objs.append(T.Caja((x, 203, 30), (x + 60, 204, 40), M.emisor((0.9, 0.95, 1.0), 1.0)))
    met = M.metal((0.6, 0.61, 0.66), panel=36, seed=73, brillo=1.4)
    for x in (88, 424):
        objs.append(T.Cilindro(x, -20, 20, 32, 204, met))
        objs.append(T.Cilindro(x, -20, 24, 32, 42, M.metal((0.25, 0.25, 0.27), 999, seed=74, brillo=1.0)))
    jard = M.concreto((0.42, 0.4, 0.37), seed=75)
    objs.append(T.Caja((196, 32, -50), (290, 64, -6), jard))
    objs.append(T.Caja((200, 64, -46), (286, 65, -10), M.liso((0.1, 0.07, 0.05))))
    tronco = M.concreto((0.28, 0.2, 0.13), seed=77, grietas=False)
    for (a, b) in [((240, 64, -30), (247, 150, -23)), ((212, 120, -30), (244, 124, -26)),
                   ((244, 132, -30), (278, 135, -26)), ((215, 120, -30), (218, 146, -27)),
                   ((272, 135, -30), (275, 158, -27))]:
        objs.append(T.Caja(a, b, tronco))
    banca = M.metal((0.22, 0.23, 0.25), panel=6, seed=76, brillo=0.8)
    objs.append(T.Caja((310, 44, -30), (370, 48, 0), banca))
    objs.append(T.Caja((314, 32, -28), (318, 44, -2), banca))
    objs.append(T.Caja((362, 32, -28), (366, 44, -2), banca))
    objs.append(T.Caja((310, 48, -30), (370, 70, -26), banca))
    objs.append(T.Caja((150, 160, -20), (232, 184, -14), M.metal((0.18, 0.18, 0.2), 999, brillo=0.6)))
    objs.append(T.Caja((154, 164, -14), (228, 180, -13), M.emisor((0.25, 1.3, 1.5), 1.0,
                lambda u, v: 0.3 + 0.7 * ((np.floor(u / 4) % 4) != 0) * ((v % 16) > 4))))
    for x in (160, 222):
        objs.append(T.Caja((x, 184, -18), (x + 1, 204, -17), M.liso((0.08, 0.08, 0.08))))
    rng = np.random.default_rng(9)
    for i in range(9):
        x = 470 + rng.integers(-20, 60); w = rng.integers(6, 20); hh = rng.integers(2, 7)
        objs.append(T.Caja((x, 32, -40 + rng.integers(0, 30)), (x + w, 32 + hh, -10 + rng.integers(0, 30)),
                           plafon))
    luces.append(T.Luz((1.5, 1.05, 0.65), pos=(-40, 120, 60), radio=200))           # tienda encendida a la izquierda
    luces.append(T.Luz((0.25, 1.1, 1.3), pos=(190, 150, 20), radio=70, sombra=False))  # letrero
    luces.append(T.Luz((1.6, 0.15, 0.1), pos=(520, 180, 20), radio=90))              # luz de emergencia
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def sala_a(w=512, h=224, ss=2):
    esc = escena_a()
    o, d = T.frontal(w, h, 0, 0, ss, inclina=0.15)
    img, a = T.render(esc, o, d, w, h, ss, alfa=True)
    return T.tono(img, 1.7, contraste=0.6, sat=1.15), a
