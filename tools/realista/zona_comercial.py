"""Zona 1, centro comercial (de noche, tras la invasión): estilo realista precalculado.

Plano B: el atrio visto en perspectiva (tres pisos de tiendas, balcones con barandal de vidrio, tragaluz roto con el
cielo rojo de la invasión). Plano A: el pasillo donde camina SERA (piso de mármol pulido, columnas forradas de metal,
jardinera, banca, letrero colgante y escombro del plafón)."""
import numpy as np
import ruido, trazador as T, materiales as M

LUNA = (0.25, -1.0, -0.35)
AMB = (0.05, 0.055, 0.075)


def cielo(d):
    """Cielo de noche con el resplandor rojo de la invasión y nubes de humo."""
    y = d[:, 1].clip(-1, 1)
    base = np.array([0.05, 0.03, 0.06]) + (1 - y)[:, None] * np.array([0.35, 0.08, 0.05])
    u = d[:, 0] / np.maximum(d[:, 1], 0.05) * 3; v = d[:, 2] / np.maximum(d[:, 1], 0.05) * 3
    n = ruido.fbm(u, v, 5, 11)
    humo = (n - 0.45).clip(0, 1) * 2
    c = base * (1 - humo[:, None] * 0.6) + humo[:, None] * np.array([0.25, 0.1, 0.06])
    return c


def _tiendas(objs, nivel_y, alto, x0, x1, z, rng):
    pared = M.yeso((0.5, 0.46, 0.42), 0.45, seed=21)
    col = M.metal((0.42, 0.43, 0.45), panel=40, seed=22)
    paso = 168
    xs = np.arange(x0, x1, paso)
    for i, x in enumerate(xs):
        # columna entre tiendas
        objs.append(T.Caja((x - 12, nivel_y, z - 10), (x + 12, nivel_y + alto, z + 6), col))
        a, b = x + 12, x + paso - 12
        tipo = rng.integers(4)
        luz = [(1.4, 0.95, 0.6), (0.6, 0.9, 1.3), (1.2, 0.5, 0.9), (0.9, 1.0, 0.8)][tipo]
        apagada = rng.random() < 0.35
        estantes = lambda u, v, s=int(rng.integers(100)): (0.55 + 0.45 * ((v % 22) > 3)) * \
            (0.6 + 0.4 * ruido.valor(u / 9, v / 22, s))
        f = 0.08 if apagada else 0.9
        objs.append(T.Caja((a, nivel_y, z - 90), (b, nivel_y + alto - 34, z - 80),
                           M.emisor(luz, f, estantes)))
        # piso y techo del local (para que tenga fondo)
        objs.append(T.Caja((a, nivel_y + alto - 34, z - 90), (b, nivel_y + alto - 30, z), pared))
        if rng.random() < 0.7:
            objs.append(T.Caja((a, nivel_y, z - 2), (b, nivel_y + alto - 34, z),
                               M.vidrio(roto=0.0 if rng.random() < 0.6 else 1.0, seed=int(rng.integers(99)),
                                        reflejo=0.45)))
        # dintel con letrero
        objs.append(T.Caja((a, nivel_y + alto - 34, z - 4), (b, nivel_y + alto, z + 4), pared))
        if not apagada or rng.random() < 0.5:
            sc = np.array(luz) * (1.6 if not apagada else 0.25)
            objs.append(T.Caja(((a + b) / 2 - 40, nivel_y + alto - 26, z + 4), ((a + b) / 2 + 40,
                               nivel_y + alto - 14, z + 6), M.emisor(tuple(sc), 1.0,
                               lambda u, v: 0.5 + 0.5 * ((np.floor(u / 3) % 3) != 0))))


def escena_b():
    rng = np.random.default_rng(7)
    objs, luces = [], []
    piso = M.marmol((0.5, 0.48, 0.45), (0.2, 0.2, 0.22), losa=80, seed=3, reflejo=0.4)
    objs.append(T.Caja((-1400, -10, -700), (1400, 0, 600), piso))
    Z = -470
    alto = 140
    for k in range(3):
        _tiendas(objs, k * alto, alto, -760, 780, Z, rng)
    losa = M.concreto((0.4, 0.38, 0.36), seed=31)
    vid = M.vidrio((0.1, 0.14, 0.16), reflejo=0.25)
    pasam = M.metal((0.6, 0.6, 0.62), panel=999, brillo=1.0)
    for k in (1, 2):
        y = k * alto
        objs.append(T.Caja((-900, y - 8, Z), (900, y, Z + 110), losa))
        objs.append(T.Caja((-900, y, Z + 106), (900, y + 30, Z + 108), vid))
        objs.append(T.Caja((-900, y + 30, Z + 104), (900, y + 33, Z + 110), pasam))
    # techo con tragaluz roto
    techo = M.concreto((0.25, 0.24, 0.24), seed=41, grietas=False)
    YT = 3 * alto
    objs.append(T.Caja((-1400, YT, -700), (-260, YT + 20, 600), techo))
    objs.append(T.Caja((260, YT, -700), (1400, YT + 20, 600), techo))
    objs.append(T.Caja((-260, YT, -700), (260, YT + 20, Z + 120), techo))
    vig = M.metal((0.35, 0.35, 0.37), panel=999, brillo=0.4)
    for x in range(-260, 261, 65):
        objs.append(T.Caja((x - 3, YT, Z + 120), (x + 3, YT + 8, 600), vig))
    for z in range(Z + 120, 600, 90):
        if rng.random() < 0.8:
            objs.append(T.Caja((-260, YT, z - 3), (260, YT + 8, z + 3), vig))
    # paneles de vidrio que quedan del tragaluz
    for x in range(-260, 260, 65):
        for z in range(Z + 120, 560, 90):
            if rng.random() < 0.3:
                objs.append(T.Caja((x + 3, YT + 6, z + 3), (x + 62, YT + 7, z + 87), M.vidrio(roto=1, reflejo=0.3,
                                                                                              seed=x + z)))
    # planta baja: jardineras y una pancarta caída
    jard = M.concreto((0.36, 0.35, 0.33), seed=51)
    for x in (-420, 40, 460):
        objs.append(T.Caja((x, 0, -260), (x + 120, 26, -200), jard))
    objs.append(T.Caja((-160, 300, Z + 60), (-60, 420, Z + 62), M.yeso((0.55, 0.12, 0.1), 0.5, seed=61)))
    luces.append(T.Luz((0.45, 0.55, 0.85), dir=LUNA))
    for k in range(3):
        for x in (-600, -100, 400):
            luces.append(T.Luz((1.6, 0.18, 0.1), pos=(x, k * alto + alto - 40, Z + 60), radio=90, sombra=False))
    for x in (-500, 120, 600):
        luces.append(T.Luz((0.9, 0.7, 0.45), pos=(x, 50, Z + 40), radio=140, sombra=False))
    return T.Escena(objs, luces, ambiente=AMB, cielo=cielo, niebla=((0.05, 0.045, 0.06), 0.0011), ao=(3, 30))


def fondo_b(w=512, h=256, ss=2):
    esc = escena_b()
    o, d = T.camara(w, h, (0, 120, 520), (0, 205, -470), fov=78, ss=ss)
    return T.tono(T.render(esc, o, d, w, h, ss), 1.3)


def escena_a():
    objs, luces = [], []
    piso = M.marmol((0.55, 0.53, 0.5), (0.22, 0.21, 0.23), losa=64, seed=71, reflejo=0.3)
    objs.append(T.Caja((-50, 0, -60), (600, 32, 40), piso))
    plafon = M.yeso((0.42, 0.4, 0.38), 0.5, seed=72)
    objs.append(T.Caja((-50, 200, -80), (600, 240, 40), plafon))
    for x in range(10, 560, 96):
        objs.append(T.Caja((x, 199, -50), (x + 50, 200, 10), M.emisor((0.9, 0.95, 1.0), 0.7 if x % 3 else 0.0)))
    met = M.metal((0.55, 0.56, 0.6), panel=36, seed=73, brillo=0.9)
    for x in (88, 424):
        objs.append(T.Cilindro(x, -20, 20, 32, 200, met))
        objs.append(T.Cilindro(x, -20, 24, 32, 44, M.metal((0.3, 0.3, 0.32), 999, seed=74)))
    jard = M.concreto((0.45, 0.43, 0.4), seed=75)
    objs.append(T.Caja((196, 32, -50), (290, 64, -6), jard))
    objs.append(T.Caja((200, 64, -46), (286, 65, -10), M.liso((0.12, 0.08, 0.05))))
    tronco = M.liso((0.25, 0.17, 0.1))
    objs.append(T.Caja((240, 64, -30), (246, 150, -24), tronco))
    objs.append(T.Caja((210, 120, -30), (244, 124, -26), tronco))
    objs.append(T.Caja((244, 132, -30), (276, 135, -26), tronco))
    banca = M.metal((0.25, 0.26, 0.28), panel=6, seed=76)
    objs.append(T.Caja((310, 44, -30), (370, 48, 0), banca))
    objs.append(T.Caja((314, 32, -28), (318, 44, -2), banca))
    objs.append(T.Caja((362, 32, -28), (366, 44, -2), banca))
    objs.append(T.Caja((310, 48, -30), (370, 70, -26), banca))
    # letrero colgante
    objs.append(T.Caja((150, 160, -20), (232, 184, -14), M.metal((0.2, 0.2, 0.22), 999)))
    objs.append(T.Caja((154, 164, -14), (228, 180, -13), M.emisor((0.3, 1.1, 1.2), 0.8,
                lambda u, v: 0.4 + 0.6 * ((np.floor(u / 4) % 4) != 0) * ((v % 16) > 4))))
    for x in (160, 222):
        objs.append(T.Caja((x, 184, -18), (x + 1, 200, -17), M.liso((0.1, 0.1, 0.1))))
    # escombro del plafón en el piso
    rng = np.random.default_rng(9)
    for i in range(9):
        x = 470 + rng.integers(-20, 60); w = rng.integers(6, 20); hh = rng.integers(2, 7)
        objs.append(T.Caja((x, 32, -40 + rng.integers(0, 30)), (x + w, 32 + hh, -10 + rng.integers(0, 30)),
                           plafon))
    luces.append(T.Luz((0.45, 0.55, 0.85), dir=LUNA))
    luces.append(T.Luz((1.8, 0.2, 0.12), pos=(140, 150, 30), radio=110))
    luces.append(T.Luz((0.8, 0.85, 0.95), pos=(330, 190, 20), radio=120, sombra=False))
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def sala_a(w=512, h=224, ss=2):
    esc = escena_a()
    o, d = T.frontal(w, h, 0, 0, ss)
    img, a = T.render(esc, o, d, w, h, ss, alfa=True)
    return T.tono(img, 1.3), a
