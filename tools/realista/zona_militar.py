"""Zona 3, base militar destruida (de noche, bajo tormenta): estilo realista precalculado.

Plano B: la base en perspectiva (hangares de lámina, torre de control con luces rojas, radomo, tanques de
combustible, uno ardiendo, cerca, tanque destruido) sobre asfalto mojado que refleja los fuegos, cielo de tormenta
en tres bandas de scroll y humo animado. Plano A: la explanada (concreto mojado con charcos, sacos de arena, cajas
de munición, barril, reflector caído y la losa de un búnker que sirve de plataforma).

La lluvia son sprites (pocos tiles, compartidos) que caen encima de todo, y los relámpagos son un destello de
paleta: los dos cuestan casi nada en la Genesis."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, trazador as T, materiales as M
from zona_ciudad import humo, _periodica

LUNA = (0.5, -0.6, -0.5)
COMUN = 10           # escena casi gris: casi toda la paleta en común, si no los tiles vecinos cambian de tono
AMB = (0.025, 0.035, 0.065)


def cielo(d):
    y = d[:, 1].clip(-1, 1)
    hor = np.exp(-np.maximum(y, 0) * 5)[:, None]
    base = np.array([0.025, 0.035, 0.06]) * (1 - hor) + np.array([0.11, 0.14, 0.21]) * hor
    u = d[:, 0] / np.maximum(d[:, 1] + 0.08, 0.04); v = d[:, 2] / np.maximum(d[:, 1] + 0.08, 0.04)
    n = ruido.fbm(u * 1.3, v * 1.3, 6, 61)
    return base * (0.7 + 0.6 * n[:, None])


def nubes_tormenta(w, h, filas, bandas, seed=71):
    """Nubes de tormenta por banda (cada una con su scroll): masas oscuras con el borde de abajo aclarado por
    los relámpagos lejanos y, en la banda de abajo, el reflejo naranja de los incendios."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    out = np.repeat(filas[:, None], w, 1).copy()
    for k, (y0, y1) in enumerate(bandas):
        v = ((yy - y0) / (y1 - y0)).clip(0, 1)
        env = np.sin(np.pi * v) ** 0.7 * ((yy >= y0) & (yy < y1))
        esc = 1.0 + k * 0.45
        n = _periodica(ruido.fbm(xx / (80 / esc), yy / (12 / esc), 6, seed + k))
        arriba = _periodica(ruido.fbm(xx / (80 / esc), (yy - 3) / (12 / esc), 6, seed + k))
        dens = ((n - 0.36) * 2.8).clip(0, 1) * env
        panza = ((n - arriba) * 5).clip(0, 1) * dens
        sombra = np.array([0.05, 0.06, 0.08]) * (1.4 - 0.2 * k)
        luz = np.array([0.35, 0.4, 0.55]) * (0.5 - 0.1 * k) + np.array([0.6, 0.25, 0.08]) * 0.25 * k
        out = out * (1 - dens[..., None] * 0.92) + dens[..., None] * 0.92 * sombra + panza[..., None] * luz
    return out


def lamina(base=(0.36, 0.37, 0.35), seed=11, oxido=0.4):
    """Lámina acanalada de hangar: estrías verticales y óxido."""
    base = np.array(base)
    def color(p, n, u, v):
        c = base[None] * (0.8 + 0.3 * ruido.fbm(u / 30, v / 30, 3, seed))[:, None]
        o = (ruido.fbm(u / 16, v / 40, 4, seed + 1) - (1 - oxido)).clip(0, 1) * 2.5
        c = c * (1 - o[:, None]) + np.array([0.3, 0.16, 0.08]) * o[:, None]
        return c * (0.75 + 0.25 * (np.sin(u * 1.2) > 0))[:, None]
    return T.Material(color, relieve=lambda u, v: np.sin(u * 1.2) * 0.6, escala_relieve=1.0, brillo=0.3,
                      dureza=20)


def asfalto_mojado(seed=12):
    m = M.concreto((0.11, 0.11, 0.12), seed=seed)
    m.reflejo, m.brillo, m.dureza = 0.55, 0.6, 60
    return m


def hangar(objs, luces, x, z, w, h, rng, roto=False):
    mat = lamina(seed=int(rng.integers(100)))
    d = 120
    objs.append(T.Caja((x, 0, z - d), (x + w, h, z), mat))
    # techo en dos aguas aproximado con escalones
    for i in range(4):
        e = (i + 1) * w * 0.09
        objs.append(T.Caja((x + e, h + i * 6, z - d), (x + w - e, h + (i + 1) * 6, z), mat))
    # portón: oscuro, con una franja de luz interior en el roto
    objs.append(T.Caja((x + w * 0.18, 0, z), (x + w * 0.82, h * 0.78, z + 0.5), M.liso((0.02, 0.02, 0.025))))
    if roto:
        objs.append(T.Caja((x + w * 0.5, 0, z), (x + w * 0.82, h * 0.6, z + 0.6),
                           M.emisor((1.6, 0.6, 0.15), 0.7)))
        luces.append(T.Luz((1.6, 0.6, 0.15), pos=(x + w * 0.66, h * 0.3, z + 20), radio=w * 0.6))


def torre(objs, luces, x, z):
    con = M.concreto((0.32, 0.31, 0.3), seed=21)
    objs.append(T.Caja((x - 10, 0, z - 10), (x + 10, 190, z + 10), con))
    objs.append(T.Caja((x - 30, 190, z - 26), (x + 30, 196, z + 26), con))
    objs.append(T.Caja((x - 26, 196, z - 22), (x + 26, 222, z + 22),
                       M.vidrio((0.04, 0.1, 0.08), reflejo=0.5, roto=0.4, seed=22)))
    objs.append(T.Caja((x - 30, 222, z - 26), (x + 30, 228, z + 26), con))
    objs.append(T.Caja((x - 1, 228, z - 1), (x + 1, 262, z + 1), M.metal((0.3, 0.3, 0.3), panel=999)))
    for yy in (120, 262):
        objs.append(T.Caja((x - 3, yy, z + 10), (x + 3, yy + 4, z + 12), M.emisor((2.5, 0.15, 0.1), 1.0)))
    luces.append(T.Luz((0.2, 0.8, 0.5), pos=(x, 210, z + 40), radio=60, sombra=False))


def radomo(objs, x, z, r):
    mat = M.liso((0.42, 0.42, 0.4), brillo=0.3)
    objs.append(T.Cilindro(x, z, r * 0.9, 0, 30, M.concreto((0.3, 0.3, 0.29), seed=31)))
    for i in range(7):                      # cúpula con anillos
        t = i / 7
        objs.append(T.Cilindro(x, z, r * np.cos(t * np.pi / 2 * 0.95), 30 + r * np.sin(t * np.pi / 2) * 0.9,
                               30 + r * np.sin((t + 1 / 7) * np.pi / 2) * 0.9, mat))


def tanque_comb(objs, luces, x, z, r, h, ardiendo=False):
    mat = M.metal((0.4, 0.42, 0.38), panel=24, oxido=0.35, seed=int(x) % 97)
    if ardiendo:
        objs.append(T.Cilindro(x, z, r, 0, h * 0.55, mat))
        luces.append(T.Luz((3.0, 1.1, 0.25), pos=(x, h * 0.55 + 30, z + r + 10), radio=r * 3.5))
    else:
        objs.append(T.Cilindro(x, z, r, 0, h, mat))
        objs.append(T.Cilindro(x, z, r * 0.95, h, h + 4, mat))


def tanque_roto(objs, x, z):
    mat = M.metal((0.22, 0.24, 0.18), panel=999, oxido=0.5, brillo=0.3, seed=41)
    objs.append(T.Caja((x, 6, z - 30), (x + 70, 26, z), mat))
    for i in range(5):
        objs.append(T.Cilindro(x + 8 + i * 13, z + 1, 6, 0, 12, M.liso((0.06, 0.06, 0.06))))
    objs.append(T.Caja((x + 18, 26, z - 24), (x + 50, 40, z - 6), mat))
    objs.append(T.Caja((x + 46, 31, z - 16), (x + 90, 35, z - 13), mat))      # cañón caído hacia un lado


def escena_b():
    rng = np.random.default_rng(13)
    objs, luces = [], []
    objs.append(T.Caja((-4000, -10, -4000), (4000, 0, 400), asfalto_mojado()))
    # fondo: hangares largos y colinas bajas
    x = -1900
    while x < 1900:
        w = rng.uniform(180, 320)
        hangar(objs, luces, x, -1300, w, rng.uniform(110, 160), rng, roto=rng.random() < 0.25)
        x += w + rng.uniform(60, 200)
    torre(objs, luces, -150, -900)
    torre(objs, luces, 900, -1100)
    radomo(objs, 420, -950, 60)
    radomo(objs, -700, -1050, 45)
    for i, (tx, tz) in enumerate([(-420, -700), (-330, -720), (650, -650), (730, -680)]):
        tanque_comb(objs, luces, tx, tz, 34, 52, ardiendo=i in (1, 2))
    x = -1300
    while x < 1300:                         # hangares cercanos, más chicos
        w = rng.uniform(120, 200)
        if abs(x - 200) > 160:
            hangar(objs, luces, x, -560, w, rng.uniform(70, 100), rng, roto=rng.random() < 0.3)
        x += w + rng.uniform(140, 260)
    # cerca y tanques destruidos en primer plano
    poste = M.metal((0.3, 0.3, 0.3), panel=999)
    for px in range(-900, 900, 34):
        objs.append(T.Caja((px, 0, -300), (px + 2, 28, -298), poste))
    for yy in (10, 18, 26):
        objs.append(T.Caja((-900, yy, -300), (900, yy + 0.6, -299.6), poste))
    tanque_roto(objs, -260, -380)
    tanque_roto(objs, 300, -420)
    luces.append(T.Luz((0.16, 0.2, 0.3), dir=LUNA))
    return T.Escena(objs, luces, ambiente=AMB, cielo=cielo, niebla=((0.05, 0.07, 0.11), 0.00025), ao=(0, 0))


def haz(img, x0, y0, ang, largo, ancho, color=(0.5, 0.55, 0.6), fuerza=0.35, seed=5):
    """Haz de un reflector entre la lluvia: cono aditivo con ruido."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    dx, dy = np.cos(ang), -np.sin(ang)
    t = (xx - x0) * dx + (yy - y0) * dy
    s = np.abs(-(xx - x0) * dy + (yy - y0) * dx)
    k = ((t > 0) & (t < largo)) * np.exp(-(s / (2 + t * ancho)) ** 2) * (1 - t / largo).clip(0, 1)
    k *= 0.6 + 0.6 * ruido.fbm(xx / 30, yy / 6, 3, seed)
    return img + k[..., None] * np.array(color) * fuerza


def fondo_b_capas(w=512, h=256, ss=2, cuadros=8):
    esc = escena_b()
    o, d = T.camara(w, h, (0, 30, 320), (0, 148, -900), fov=68, ss=ss)
    raw, cub = T.render(esc, o, d, w, h, ss, alfa=True)
    c0 = T.render(T.Escena([], [], cielo=cielo), o, d, w, h, ss)
    cortes = [0, 22, 42, 60]
    nubes = [(cortes[i], cortes[i + 1]) for i in range(3)]
    cima = cortes[-1]
    filas = c0.mean(1)
    alto = nubes_tormenta(w, h, filas, nubes)
    bajo = _periodica(c0)
    bruma = np.clip((np.arange(h) - cima) / 30.0, 0, 1)[:, None, None]
    bajo = bajo * bruma + np.repeat(filas[:, None], w, 1) * (1 - bruma)
    sky = np.where((np.arange(h) < cima)[:, None, None], alto, bajo)
    raw = raw + (1 - cub)[..., None] * (sky - c0)
    raw = haz(raw, 96, 200, np.radians(62), 150, 0.05, fuerza=0.22)
    img = T.tono(raw, 1.8, contraste=0.6, sat=1.25)
    img = _periodica(img)
    fuentes = [(186, 172, 8), (364, 176, 9)]
    marcos = [np.clip(humo(img, fuentes, seed=37, t=k * 16 / cuadros, T=16, tope=cima), 0, 1)
              for k in range(cuadros)]
    dif = np.zeros((h, w), bool)
    for m in marcos: dif |= np.abs(m - img).max(-1) > 0.01
    regiones = []
    for (x0, y0, an) in fuentes:
        xs = slice(max(0, x0 - 70), min(w, x0 + 70))
        ys, xs_ = np.where(dif[:, xs])
        if not len(ys): continue
        regiones.append((ys.min() // 8 * 8, (ys.max() + 8) // 8 * 8, (xs.start + xs_.min()) // 8 * 8,
                         (xs.start + xs_.max() + 8) // 8 * 8))
    bandas = [(nubes[0][0], nubes[0][1], 0.40, 0.40, 0.45),     # la tormenta corre con el viento
              (nubes[1][0], nubes[1][1], 0.28, 0.28, 0.25),
              (nubes[2][0], nubes[2][1], 0.18, 0.18, 0.10),
              (cima, 200, 0.5, 0.5, 0.0),
              (200, h, 0.55, 0.9, 0.0)]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones, destellos=[(40, 2), (46, 1), (118, 2)],
                lluvia=True)


# ---------------------------------------------------------------- plano A

def sacos(objs, x0, y0, z0, filas, n, rng):
    arena = M.Material(lambda p, nn, u, v: np.broadcast_to(np.array([0.38, 0.34, 0.25]), (len(p), 3)) *
                       (0.75 + 0.35 * ruido.fbm(u / 4, v / 4, 3, 3))[:, None],
                       relieve=lambda u, v: ruido.fbm(u / 2, v / 2, 2, 4) * 1.0, escala_relieve=0.8)
    for f in range(filas):
        for i in range(n - f):
            x = x0 + i * 22 + f * 11 + rng.uniform(-1, 1)
            y = y0 + f * 9
            objs.append(T.Caja((x, y, z0), (x + 21, y + 9, z0 + 16), arena))
            objs.append(T.Caja((x + 1, y + 9, z0 + 2), (x + 20, y + 10, z0 + 14), arena))


def escena_a():
    rng = np.random.default_rng(8)
    objs, luces = [], []
    piso = M.concreto((0.24, 0.24, 0.25), seed=91)
    piso.reflejo, piso.brillo, piso.dureza = 0.45, 0.7, 70
    objs.append(T.Caja((-50, 0, -80), (600, 24, 40), piso))
    # charcos: placas casi a ras, más lisas
    for (x, w) in ((40, 60), (180, 40), (430, 70)):
        objs.append(T.Caja((x, 24, -30), (x + w, 24.2, 0), M.liso((0.03, 0.035, 0.04), brillo=1.0, reflejo=0.8,
                                                                  dureza=120)))
    # búnker: losa con escalón (plataforma) y la tronera oscura
    con = M.concreto((0.36, 0.35, 0.33), seed=92)
    objs.append(T.Caja((300, 24, -70), (470, 78, -10), con))
    objs.append(T.Caja((290, 78, -74), (480, 88, -6), con))
    objs.append(T.Caja((330, 46, -10), (420, 58, -9), M.liso((0.01, 0.01, 0.012))))
    objs.append(T.Caja((470, 24, -60), (500, 50, -14), con))
    sacos(objs, 60, 24, -40, 3, 5, rng)
    # cajas de munición
    caja = M.metal((0.22, 0.26, 0.16), panel=16, brillo=0.3, oxido=0.2, seed=93)
    for (x, y, s) in ((200, 24, 24), (226, 24, 20), (210, 48, 18)):
        objs.append(T.Caja((x, y, -30), (x + s, y + s * 0.8, -6), caja))
    objs.append(T.Cilindro(270, -20, 9, 24, 50, M.metal((0.18, 0.2, 0.22), panel=8, oxido=0.5, seed=94)))
    # reflector caído en un poste
    met = M.metal((0.28, 0.29, 0.3), panel=999, brillo=0.8)
    objs.append(T.Caja((14, 24, -70), (18, 170, -66), met))
    objs.append(T.Caja((6, 160, -66), (34, 176, -56), met))
    objs.append(T.Caja((10, 162, -56), (30, 174, -55.5), M.emisor((1.6, 1.7, 1.8), 1.0)))
    luces.append(T.Luz((1.4, 1.5, 1.6), pos=(20, 168, -30), radio=170))
    for i in range(20):
        x = rng.uniform(-20, 560); w = rng.uniform(3, 12); hh = rng.uniform(2, 6)
        objs.append(T.Caja((x, 24, -50 + rng.uniform(0, 40)), (x + w, 24 + hh, -40 + rng.uniform(0, 40)), con))
    luces.append(T.Luz((0.25, 0.3, 0.42), dir=LUNA))
    luces.append(T.Luz((2.0, 0.8, 0.25), pos=(560, 90, -120), radio=170))
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 20))


def sala_a(w=512, h=224, ss=2):
    o, d = T.frontal(w, h, 0, 0, ss, inclina=0.15)
    img, a = T.render(escena_a(), o, d, w, h, ss, alfa=True)
    img = T.tono(img, 1.7, contraste=0.55, sat=1.2)
    return np.clip(img, 0, 1), a


# ---------------------------------------------------------------- lluvia (sprites)

def gota_sprites(n=3, seed=3):
    """Sprites de lluvia de 32x32: unas cuantas rayas diagonales. 3 variantes = 48 tiles en VRAM para toda la
    pantalla. Devuelve [(rgb, máscara)]."""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        im = Image.new("L", (32, 32), 0); dr = ImageDraw.Draw(im)
        for _ in range(4):
            x, y = rng.uniform(0, 32), rng.uniform(0, 20)
            L = rng.uniform(8, 13)
            dr.line([(x, y), (x - L * 0.25, y + L)], fill=int(rng.uniform(150, 255)), width=1)
        a = np.array(im) / 255.0
        rgb = np.ones((32, 32, 3)) * np.array([0.62, 0.68, 0.78])[None, None] * (0.6 + 0.4 * a[..., None])
        out.append((rgb, a > 0.2))
    return out


def lluvia(t, n=18, w=320, h=224, seed=9):
    """Posiciones de los sprites de lluvia en el cuadro t: caen 11 px y se corren 3 a la izquierda por cuadro.
    Se reparten en filas para no pasar de ~4 sprites por línea."""
    rng = np.random.default_rng(seed)
    pos = []
    for i in range(n):
        x0 = rng.uniform(0, w + 64); y0 = (i * (h + 32) / n + rng.uniform(0, 10))
        x = (x0 - 3 * t) % (w + 64) - 32
        y = (y0 + 11 * t) % (h + 32) - 32
        pos.append((int(x), int(y), i % 3))
    return pos
