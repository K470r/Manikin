"""Zona 2, ciudad destruida (al anochecer, en llamas): estilo realista precalculado.

Plano B: horizonte de edificios en perspectiva (fachadas con ventanas, esqueletos de pisos derrumbados, incendios),
cielo de nubes iluminadas por el fuego y columnas de humo. Plano A: la calle (asfalto agrietado, losa de concreto
rota con varillas, barrera, poste caído, barril con fuego y escombro)."""
import numpy as np
import ruido, trazador as T, materiales as M

SOL = (-0.6, -0.35, -0.5)          # luz baja del atardecer entre el humo
AMB = (0.035, 0.025, 0.028)


def cielo(d):
    y = d[:, 1].clip(-1, 1)
    hor = np.exp(-np.maximum(y, 0) * 6)[:, None]
    base = np.array([0.06, 0.05, 0.08]) * (1 - hor) + np.array([0.9, 0.35, 0.12]) * hor
    u = d[:, 0] / np.maximum(d[:, 1] + 0.08, 0.04) * 1.2; v = d[:, 2] / np.maximum(d[:, 1] + 0.08, 0.04) * 1.2
    n = ruido.fbm(u, v, 6, 21)
    nube = (n - 0.4).clip(0, 1) * 2.5
    lado = ruido.fbm(u + 0.15, v + 0.1, 4, 21)           # iluminado por abajo: donde la nube se adelgaza
    borde = (n - lado).clip(0, 0.3) * 3
    c = base * (1 - nube[:, None].clip(0, 1) * 0.75) + nube[:, None].clip(0, 1) * np.array([0.12, 0.08, 0.08])
    c += borde[:, None] * np.array([1.0, 0.45, 0.15]) * hor * 1.5
    return c


def cielo_periodico(c, p):
    """Hace la imagen del cielo repetible cada p columnas: toma un tramo y lo funde con su mitad corrida para
    que el borde derecho empate con el izquierdo."""
    w = c.shape[1]
    per = c[:, :p]
    x = np.arange(p)
    a = (np.minimum(x, p - 1 - x) / (p / 2))[None, :, None]
    a = a * a * (3 - 2 * a)
    per = per * a + np.roll(per, p // 2, 1) * (1 - a)
    return np.tile(per, (1, w // p + 1, 1))[:, :w]


def fachada(seed, base=(0.45, 0.42, 0.4), vent=(10, 14), luz=0.12, fuego=0.0):
    """Concreto con ventanas: algunas encendidas, otras rotas y oscuras, otras con fuego."""
    base = np.array(base)
    vw, vh = vent
    def info(u, v):
        cu, cv = np.floor(u / vw), np.floor(v / vh)
        r = ruido._hash(cu, cv, seed)
        hueco = ((u % vw) > 2) & ((u % vw) < vw - 1) & ((v % vh) > 3) & ((v % vh) < vh - 2)
        return hueco, r
    def color(p, n, u, v):
        hueco, r = info(u, v)
        sucio = ruido.fbm(u / 30, v / 50, 4, seed + 1)
        c = base[None] * (0.6 + 0.6 * sucio)[:, None]
        hollin = (ruido.fbm(u / 25, v / 25, 4, seed + 2) * 1.8 - 0.75).clip(0, 1)
        c *= (1 - 0.8 * hollin)[:, None]
        c[hueco] = np.array([0.05, 0.05, 0.06])
        return c
    def em(p, n, u, v):
        hueco, r = info(u, v)
        e = np.zeros((len(p), 3))
        enc = hueco & (r < luz)
        e[enc] = np.array([1.0, 0.75, 0.4]) * 0.9
        if fuego:
            zona = ruido.fbm(u / 60, v / 45, 3, seed + 7) > 0.6
            f = hueco & zona & (r > 0.35)
            parp = ruido.fbm(u / 6, v / 4, 3, seed + 3)
            e[f] = (np.array([2.2, 0.8, 0.2]) * (0.6 + parp[f, None]))
        return e
    return T.Material(color, emision=em, relieve=lambda u, v: -(((u % vw) < 1.5) | ((v % vh) < 2)).astype(float))


def edificio(objs, luces, x, z, w, d, h, rng, destruido=False):
    seed = int(rng.integers(1000))
    fuego = 1.0 if rng.random() < 0.35 else 0.0
    mat = fachada(seed, base=tuple(rng.uniform(0.16, 0.3) * np.array([(1, .95, .9), (.8, .85, .95), (1, .9, .75), (.9, .9, .9)][int(rng.integers(4))]) * rng.uniform(0.85, 1.15, 3)), luz=0.035, fuego=fuego,
                  vent=(int(rng.integers(8, 14)), int(rng.integers(12, 18))))
    if not destruido:
        objs.append(T.Caja((x, 0, z - d), (x + w, h, z), mat))
        # remate roto: bloques sueltos arriba
        for i in range(int(rng.integers(0, 4))):
            bx = x + rng.uniform(0, w * 0.7); bw = rng.uniform(8, w * 0.4)
            objs.append(T.Caja((bx, h, z - d + 4), (bx + bw, h + rng.uniform(6, 30), z - 4), mat))
    else:
        # esqueleto: losas y columnas, la mitad de arriba sin muros
        muro = int(h * rng.uniform(0.3, 0.6))
        objs.append(T.Caja((x, 0, z - d), (x + w, muro, z), mat))
        con = M.concreto((0.4, 0.38, 0.36), seed=seed)
        for y in range(muro, int(h), 24):
            if rng.random() < 0.8:
                x0 = x + rng.uniform(0, w * 0.2); x1 = x + w - rng.uniform(0, w * 0.4)
                objs.append(T.Caja((x0, y, z - d), (x1, y + 4, z), con))
        for cx in np.linspace(x + 3, x + w - 8, 4):
            top = muro + rng.uniform(0.4, 1.0) * (h - muro)
            objs.append(T.Caja((cx, muro, z - 6), (cx + 5, top, z - 1), con))
    if fuego:
        luces.append(T.Luz((1.1, 0.4, 0.12), pos=(x + w / 2, h * 0.5, z + 40), radio=w * 0.7, sombra=False))


def escena_b():
    rng = np.random.default_rng(5)
    objs, luces = [], []
    suelo = M.concreto((0.2, 0.19, 0.19), seed=2)
    objs.append(T.Caja((-4000, -10, -4000), (4000, 0, 400), suelo))
    for fila, (z, hmin, hmax, paso) in enumerate([(-1800, 300, 700, 220), (-1000, 200, 480, 150),
                                                  (-520, 120, 300, 110), (-260, 25, 90, 90)]):
        x = -1800 + rng.uniform(0, paso)
        while x < 1800:
            w = rng.uniform(0.6, 1.0) * paso; h = rng.uniform(hmin, hmax)
            edificio(objs, luces, x, z, w, rng.uniform(60, 140), h, rng, destruido=fila == 3 or rng.random() < 0.35)
            x += w + rng.uniform(4, 30)
    luces.append(T.Luz((0.7, 0.32, 0.18), dir=SOL))
    return T.Escena(objs, luces, ambiente=AMB, cielo=cielo, niebla=((0.22, 0.11, 0.08), 0.0003), ao=(0, 0))


def humo(img, fuentes, seed=31, t=0.0, T=16, tope=None):
    """Columnas de humo: ruido estirado hacia arriba, oscuro, con la base encendida por el fuego.
    t: cuadro de la animación (0..T); el ruido sube y vuelve a empezar sin salto (mezcla de dos fases).
    tope: fila arriba de la cual el humo se desvanece (ahí empiezan las bandas de nubes con otro scroll)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    out = img.copy()
    fase = t / T
    for (x0, y0, ancho) in fuentes:
        sube = (y0 - yy).clip(0)
        mece = np.sin(2 * np.pi * fase) * 2.5 * (sube / 60)
        deriva = sube * 0.45 + ruido.fbm(yy / 40, np.full_like(yy, x0), 3, seed) * 30 + mece
        dx = (xx - x0 - deriva) / (ancho + sube * 0.35)
        forma = np.exp(-dx * dx * 2) * (yy < y0 + 6)
        def capa(tt):
            return ruido.fbm((xx - deriva) / 18, (yy + sube * 0.2 + tt * 1.6) / 14, 5, seed + int(x0))
        n = capa(t) * (1 - fase) + capa(t - T) * fase       # bucle sin costura
        dens = (forma * (0.45 + n) - 0.35).clip(0, 1) * 1.6
        if tope is not None:
            s_ = ((yy - tope) / 14).clip(0, 1)
            dens = dens * s_ * s_ * (3 - 2 * s_)
        col = np.array([0.08, 0.07, 0.07]) + np.array([0.9, 0.35, 0.1])[None, None] * \
            np.exp(-sube / 25)[..., None] * 1.2
        out = out * (1 - dens[..., None]) + col * dens[..., None]
    return out


def nubes_bandas(w, h, cielo_filas, bandas, seed=41):
    """Cielo para scroll por bandas: degradado por fila (no cambia al mover la fila) y una franja de nubes por
    banda, que se apaga en los bordes para que el corte entre bandas caiga en cielo limpio. Repite cada w px."""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    out = np.repeat(cielo_filas[:, None], w, 1).copy()
    for k, (y0, y1) in enumerate(bandas):
        alto = y1 - y0
        v = ((yy - y0) / alto).clip(0, 1)
        env = (np.sin(np.pi * v) ** 0.8) * ((yy >= y0) & (yy < y1))
        esc = 1.0 + k * 0.5                                       # las de abajo (más lejos) más chicas
        n = ruido.fbm(xx / (70 / esc), yy / (14 / esc), 6, seed + k)
        n = _periodica(n)
        dens = ((n - 0.40) * 2.6).clip(0, 1) * env
        # la nube se ve más clara abajo (encendida por los incendios) y oscura arriba
        arriba = _periodica(ruido.fbm(xx / (70 / esc), (yy - 3) / (14 / esc), 6, seed + k))
        panza = ((n - arriba) * 6).clip(0, 1) * dens
        sombra = np.array([0.08, 0.055, 0.065]) * (1.3 - 0.25 * k)
        luz = np.array([0.95, 0.38, 0.13]) * (0.35 + 0.25 * k)
        out = out * (1 - dens[..., None] * 0.9) + dens[..., None] * 0.9 * sombra + panza[..., None] * luz
    return out


def _periodica(img):
    """Hace que una imagen empate su borde derecho con el izquierdo (para que el plano de 512 px dé la vuelta)."""
    w = img.shape[1]
    x = np.arange(w)
    a = np.minimum(x, w - 1 - x) / (w / 2)
    a = a * a * (3 - 2 * a)
    sh = (img.shape[0], w) + (1,) * (img.ndim - 2)
    a = np.broadcast_to(a[None, :].reshape((1, w) + (1,) * (img.ndim - 2)), sh)
    return img * a + np.roll(img, w // 2, 1) * (1 - a)


def fondo_b_capas(w=512, h=256, ss=2, cuadros=8):
    """Plano B de la ciudad para el motor: imagen por cuadro de animación del humo y la tabla de bandas
    (filas, velocidad respecto de la cámara al principio y al final de la banda, deriva propia en px/cuadro)."""
    esc = escena_b()
    o, d = T.camara(w, h, (0, 20, 300), (0, 330, -900), fov=70, ss=ss)
    raw, cub = T.render(esc, o, d, w, h, ss, alfa=True)
    vacio = T.Escena([], [], cielo=cielo)
    c0 = T.render(vacio, o, d, w, h, ss)
    filas_tapadas = np.where(cub.max(1) > 0.02)[0]
    tope = int(filas_tapadas.min()) // 8 * 8                      # primera fila con edificios
    cortes = [0, 24, 42, 58]                                       # tres franjas de nubes; debajo, bruma lisa
    nubes = [(cortes[i], cortes[i + 1]) for i in range(3)]
    cima = cortes[-1]
    cielo_bajo = cielo_periodico(c0, 128)
    cielo_alto = nubes_bandas(w, h, c0.mean(1), nubes)
    bruma = np.clip((np.arange(h) - cima) / 30.0, 0, 1)[:, None, None]   # sin rasgos: su velocidad no se nota
    cielo_bajo = cielo_bajo * bruma + np.repeat(c0.mean(1)[:, None], w, 1) * (1 - bruma)
    mezcla = ((np.arange(h) < cima).astype(float))[:, None, None]
    sky = cielo_alto * mezcla + cielo_bajo * (1 - mezcla)
    raw = raw + (1 - cub)[..., None] * (sky - c0)
    img = T.tono(raw, 1.5, contraste=0.6, sat=1.1)
    fuentes = [(130, 150, 9), (343, 124, 12), (494, 162, 7)]
    marcos = [np.clip(humo(img, fuentes, t=k * 16 / cuadros, T=16, tope=cima), 0, 1) for k in range(cuadros)]
    # regiones del humo (alineadas a tiles) para animarlas por DMA
    dif = np.zeros((h, w), bool)
    for m in marcos: dif |= np.abs(m - img).max(-1) > 0.01
    regiones = []
    for (x0, y0, an) in fuentes:
        xs = slice(max(0, x0 - 70), min(w, x0 + 70))
        ys, xs_ = np.where(dif[:, xs])
        if not len(ys): continue
        r = (ys.min() // 8 * 8, (ys.max() + 8) // 8 * 8, (xs.start + xs_.min()) // 8 * 8,
             (xs.start + xs_.max() + 8) // 8 * 8)
        regiones.append(r)
    bandas = [(nubes[0][0], nubes[0][1], 0.42, 0.42, 0.30),     # nubes de arriba: las más cercanas
              (nubes[1][0], nubes[1][1], 0.30, 0.30, 0.16),
              (nubes[2][0], nubes[2][1], 0.20, 0.20, 0.07),     # cerca del horizonte, lejos y lentas
              (cima, 208, 0.5, 0.5, 0.0),                       # bruma, humo y ciudad
              (208, h, 0.55, 0.9, 0.0)]                         # suelo: cada línea un poco más rápida
    return dict(marcos=marcos, bandas=bandas, regiones=regiones)


def fondo_b(w=512, h=256, ss=2):
    esc = escena_b()
    o, d = T.camara(w, h, (0, 20, 300), (0, 330, -900), fov=70, ss=ss)
    raw, cub = T.render(esc, o, d, w, h, ss, alfa=True)
    # cielo que se repite cada 128 px: en la Genesis cada fila de cielo usa pocos tiles distintos
    vacio = T.Escena([], [], cielo=cielo)
    c0 = T.render(vacio, o, d, w, h, ss)
    raw = raw + (1 - cub)[..., None] * (cielo_periodico(c0, 128) - c0)
    img = T.tono(raw, 1.5, contraste=0.6, sat=1.1)
    img = humo(img, [(130, 150, 9), (343, 124, 12), (494, 162, 7)])
    return np.clip(img, 0, 1)


def escena_a():
    objs, luces = [], []
    asf = M.concreto((0.16, 0.16, 0.17), seed=81)
    objs.append(T.Caja((-50, 0, -80), (600, 24, 40), asf))
    for x in (40, 200, 360):
        objs.append(T.Caja((x, 24, -20), (x + 50, 24.3, -12), M.liso((0.55, 0.5, 0.3))))
    con = M.concreto((0.42, 0.4, 0.37), seed=82)
    # losa rota inclinada en escalones (plataforma)
    for i in range(6):
        objs.append(T.Caja((300 + i * 10, 24, -60), (330 + i * 10 + 60, 40 + i * 9, -10), con))
    objs.append(T.Caja((300, 80, -60), (420, 88, -10), con))
    var = M.metal((0.35, 0.2, 0.12), panel=999, brillo=0.4)
    rng = np.random.default_rng(4)
    for i in range(7):
        x = 300 + rng.uniform(0, 120)
        objs.append(T.Caja((x, 88, -40), (x + 1.5, 88 + rng.uniform(6, 22), -38), var))
    # barrera de concreto
    objs.append(T.Caja((80, 24, -40), (150, 36, -10), con))
    objs.append(T.Caja((86, 36, -34), (144, 56, -16), con))
    # poste caído y señal
    met = M.metal((0.3, 0.32, 0.33), panel=999, brillo=0.8)
    objs.append(T.Caja((150, 24, -70), (300, 30, -64), met))
    objs.append(T.Caja((20, 24, -70), (24, 150, -66), met))
    objs.append(T.Caja((8, 130, -66), (40, 150, -64), M.liso((0.1, 0.25, 0.5), brillo=0.4)))
    # barril con fuego
    objs.append(T.Cilindro(250, -30, 9, 24, 48, M.metal((0.25, 0.15, 0.1), panel=8, oxido=0.7, seed=83)))
    luces.append(T.Luz((2.4, 1.0, 0.35), pos=(250, 62, -10), radio=90))
    # escombro
    for i in range(26):
        x = rng.uniform(-20, 560); w = rng.uniform(3, 14); hh = rng.uniform(2, 8)
        objs.append(T.Caja((x, 24, -50 + rng.uniform(0, 40)), (x + w, 24 + hh, -40 + rng.uniform(0, 40)),
                           con if rng.random() < 0.7 else met))
    luces.append(T.Luz((0.9, 0.45, 0.25), dir=SOL))
    luces.append(T.Luz((1.6, 0.6, 0.2), pos=(520, 140, -100), radio=160))
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 20))


def fuego(img, x, y, w=10, h=26, seed=5):
    """Llamas pintadas con ruido (encima del render) y su resplandor."""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    t = ((y - yy) / h).clip(0, 1.2)
    n = ruido.fbm(xx / 4, (yy + 0) / 5, 3, seed)
    forma = (1 - np.abs(xx - x) / (w * (1 - t * 0.8) + 1e-6)).clip(0, 1) * (yy <= y) * (t < 1)
    v = (forma * (0.6 + n) - 0.35 - t * 0.4).clip(0, 1) * 2
    col = np.stack([np.ones_like(v) * 1.0, 0.25 + 0.7 * v, 0.05 + 0.4 * v ** 2], -1)
    g = ruido.suave((v > 0.05).astype(float), 8, 2)
    out = img + g[..., None] * np.array([0.35, 0.12, 0.02])
    return np.where((v > 0.05)[..., None], col * v[..., None].clip(0.6, 1), out), v > 0.05


def sala_a(w=512, h=224, ss=2):
    o, d = T.frontal(w, h, 0, 0, ss, inclina=0.15)
    img, a = T.render(escena_a(), o, d, w, h, ss, alfa=True)
    img = T.tono(img, 1.6, contraste=0.55, sat=1.1)
    img, fm = fuego(img, 250, h - 48 - 2)
    return np.clip(img, 0, 1), np.maximum(a, fm)
