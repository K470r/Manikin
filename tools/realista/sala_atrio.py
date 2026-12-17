"""Atrio colapsado (zona 1, centro comercial): sala vertical de 384x672 (48x84 tiles), cuatro niveles cortados de
frente: el sótano de servicio, la planta baja, el primer piso y el piso de arriba con el tragaluz roto. El centro
de cada losa se cayó y deja un pozo en zigzag por el que se sube saltando entre restos (vigas, letreros, un
tramo de escalera eléctrica). Recovecos:
  - en el sótano, un montón de concreto con un túnel bajo (solo la esfera) que lleva a un hueco cerrado;
  - en el primer piso, un ducto de ventilación colgado del techo: se entra en esfera por la rejilla rota;
  - en el piso de arriba, el lado derecho solo se alcanza cruzando el pozo por una viga caída.

La sala se describe con una cuadrícula de tiles (MAPA, abajo): la colisión sale de ella tal cual y el plano A se
traza con numpy a partir de los mismos bloques (cada bloque es una caja con su material), así lo que se ve y lo que
se pisa coinciden. Detrás (plano B) queda el atrio lejano de la zona 1 (zona_comercial), que se ve por el pozo y
por las vitrinas rotas de las tiendas.

Cámara: la de sala_inicio.py (1 unidad = 1 px, la cara z = 0 a la altura y sale en la fila H - y, lo del fondo sube
0.15 px por unidad).

Uso: python3 tools/realista/sala_atrio.py [vista.png]   (deja /tmp/atrio_a.npy y /tmp/atrio_al.npy)"""
import numpy as np
import ruido, trazador as T, materiales as M
from zona_recarga import _maniqui, CIAN, ROJO

W, H = 384, 672
TW, TH = W // 8, H // 8
INCL = 0.15
PESO_B = 0.35
# color en la Genesis: el concreto casi gris pasa a gris puro con un toque azul (sus manchas leves de tinte se
# volvían parches morados o verdes con 30 colores), la primera paleta guarda una rampa de grises y el tinte
# pesa más que la luz al elegir color
COMUN = 3
RAMPA = 9
PESO_CROMA = 2.5


def neutro(a):
    g = a.mean(-1, keepdims=True)
    cr = np.abs(a - g).max(-1, keepdims=True)
    f = np.clip((cr - 0.09) / 0.08, 0, 1)
    return np.clip(g + (a - g) * f + (1 - f) * np.array([-0.01, 0, 0.025]), 0, 1)
INICIO = (40, 592)          # pies de SERA al entrar: sobre el andén de carga del sótano

# ---- la cuadrícula: '#' muro de concreto, '=' losa de piso, '-' plataforma delgada (resto de metal), 'x' escombro
# de concreto, 'd' ducto de ventilación (lámina), '.' vacío. Filas y columnas en tiles de 8 px.
SOLIDOS = "#=-xd"


def _mapa():
    g = np.full((TH, TW), ".", "<U1")

    def f(r0, r1, c0, c1, ch):          # llena filas r0..r1 y columnas c0..c1 (incluidas)
        g[r0:r1 + 1, c0:c1 + 1] = ch

    f(0, TH - 1, 0, 1, "#"); f(0, TH - 1, 46, 47, "#")          # muros de los lados
    f(0, 1, 2, 45, "#"); f(0, 1, 18, 29, ".")                    # techo con el tragaluz roto
    # piso de arriba: losa 12-13 con el pozo 18..29 y una viga caída en medio
    f(12, 13, 2, 17, "="); f(12, 13, 30, 45, "=")
    f(12, 12, 22, 25, "-")
    # primer piso: losa 32-33 con el pozo 14..23
    f(32, 33, 2, 13, "="); f(32, 33, 24, 45, "=")
    f(22, 22, 18, 22, "-")                                       # letrero colgado del piso de arriba
    # ducto de ventilación bajo la losa de arriba (derecha): carcasa 14..18, túnel 15..17 abierto a la izquierda
    f(14, 18, 32, 45, "d"); f(15, 17, 32, 44, ".")
    f(18, 18, 28, 31, "-")                                       # repisa de la rejilla
    f(27, 31, 24, 27, "x")                                       # cajas para subir a la repisa
    # planta baja: losa 56-57 con el pozo 18..33
    f(56, 57, 2, 17, "="); f(56, 57, 34, 45, "=")
    f(44, 44, 18, 22, "-")                                       # tramo de escalera eléctrica
    f(50, 50, 26, 30, "-")                                       # viga
    # sótano: piso 80-83, andén de carga a la izquierda, montón de concreto con el túnel y el hueco
    f(80, 83, 2, 45, "=")
    f(74, 79, 2, 9, "x")
    f(72, 72, 20, 25, "-"); f(64, 64, 28, 32, "-")
    f(70, 79, 36, 45, "x"); f(77, 79, 36, 41, "."); f(75, 79, 41, 45, ".")
    return g


MAPA = _mapa()


def colision():
    return np.isin(MAPA, list(SOLIDOS)).astype(np.uint8)


def ascii():
    return "\n".join(f"{r:2d} " + "".join(fila) for r, fila in enumerate(MAPA))


def alcanzable(col, inicio, salto=13, paso=7, alto=7, bola=3):
    """Lugares (fila del piso, columna izquierda, en esfera) a los que SERA llega, con un salto simple: sube recto
    hasta 'salto' tiles, avanza de lado hasta 'paso' columnas a esa altura y cae. En esfera rueda por túneles de
    'bola' tiles (no salta). Aproximado: sirve para revisar el diseño, no reemplaza probarlo."""
    th, tw = col.shape

    def libre(r, c, a):                  # cuerpo de 2 columnas (c, c+1), de la fila r-a a la r-1
        return 0 <= c and c + 1 < tw and r - a >= 0 and r <= th and not col[r - a:r, c:c + 2].any()

    def caer(r, c, a):
        while r < th and not col[r, c:c + 2].any():
            if not libre(r + 1, c, a): return None
            r += 1
        return r if r < th else None

    ini = (inicio[1] // 8, inicio[0] // 8 - 1, False)
    vistos, pila = set(), [ini]
    while pila:
        e = pila.pop()
        if e in vistos: continue
        vistos.add(e)
        r, c, b = e
        a = bola if b else alto
        sig = []
        if libre(r, c, alto) and libre(r, c, bola): sig.append((r, c, not b))
        for dc in (-1, 1):                               # caminar o rodar (y caer)
            if libre(r, c + dc, a):
                r2 = caer(r, c + dc, a)
                if r2 is not None: sig.append((r2, c + dc, b))
        if not b:                                        # saltos
            for k in range(1, salto + 1):
                if not libre(r - k, c, a): break
                for dc in (-1, 1):
                    for j in range(1, paso + 1):
                        if not libre(r - k, c + dc * j, a): break
                        r2 = caer(r - k, c + dc * j, a)
                        if r2 is not None: sig.append((r2, c + dc * j, b))
        pila += [s for s in sig if s not in vistos]
    return vistos


def revisar():
    col = colision()
    v = alcanzable(col, INICIO)
    g = MAPA.copy()
    for (r, c, b) in v:
        for cc in (c, c + 1):
            if g[r - 1, cc] == ".": g[r - 1, cc] = "o" if b else "*"
    return "\n".join(f"{r:2d} " + "".join(fila) for r, fila in enumerate(g))


# ------------------------------------------------------------------------------------------------- el render
AMB = (0.025, 0.027, 0.04)
LUNA = (0.62, 0.72, 1.0)
CALIDA = (1.2, 0.9, 0.62)
SODIO = (1.3, 0.62, 0.18)
TUBO = (0.75, 0.88, 1.0)        # fluorescente frío del sótano
ZF = -70                    # muro del fondo de cada piso
# pisos: (y del piso, y del techo) en el mundo (y hacia arriba) y el hueco del atrio en el muro del fondo
PISOS = [(576, 656), (416, 560), (224, 400), (32, 208)]
HUECO = (128, 256)


def caja_t(r0, r1, c0, c1, z0, z1, mat, dy0=0, dy1=0):
    """Caja que cubre las filas r0..r1 y columnas c0..c1 de la cuadrícula, de z0 a z1."""
    return T.Caja((c0 * 8, H - (r1 + 1) * 8 + dy0, z0), ((c1 + 1) * 8, H - r0 * 8 + dy1, z1), mat)


def rayas(a=(0.75, 0.6, 0.08), b=(0.06, 0.06, 0.06), ancho=6, seed=40):
    """Franjas de peligro (amarillo y negro, en diagonal)."""
    a, b = np.array(a), np.array(b)
    def color(p, n, u, v):
        k = (np.floor((u + v) / ancho) % 2)[:, None]
        sucio = 0.75 + 0.25 * ruido.fbm(u / 9, v / 9, 3, seed)
        return (a * (1 - k) + b * k) * sucio[:, None]
    return T.Material(color, brillo=0.2)


def tienda(objs, x0, x1, y0, y1, rng, letrero, interior, roto=0.75):
    """Frente de tienda en el muro del fondo: paneles, letrero arriba y la vitrina con su interior."""
    pared = M.yeso((0.34, 0.32, 0.31), 0.35, seed=int(rng.integers(1000)))
    marco = M.metal((0.2, 0.2, 0.22), panel=999, seed=int(rng.integers(1000)), brillo=0.9)
    yl = y1 - 18
    objs.append(T.Caja((x0, yl, ZF - 6), (x1, y1, ZF), pared))
    objs.append(T.Caja((x0 + 4, yl + 4, ZF), (x1 - 4, yl + 13, ZF + 1), M.emisor(letrero[0], letrero[1],
                lambda u, v: 0.15 + 0.85 * ((np.floor(u / 3) % 4) != 0) * (ruido.valor(np.floor(u / 9), 0, 7)
                                                                           > 0.3))))
    objs.append(T.Caja((x0, y0, ZF - 6), (x0 + 6, yl, ZF), marco))
    objs.append(T.Caja((x1 - 6, y0, ZF - 6), (x1, yl, ZF), marco))
    objs.append(T.Caja((x0, yl - 3, ZF - 4), (x1, yl, ZF + 2), marco))
    # interior: piso, fondo oscuro y lo que haya
    objs.append(T.Caja((x0 + 6, y0, ZF - 84), (x1 - 6, yl - 3, ZF - 80), M.yeso((0.13, 0.12, 0.12), 0.4,
                                                                               seed=int(rng.integers(1000)))))
    objs.append(T.Caja((x0 + 6, y0 - 4, ZF - 84), (x1 - 6, y0, ZF), M.marmol((0.3, 0.29, 0.28), (0.15, 0.14,
                                                                                0.15), losa=24, reflejo=0.15)))
    interior(objs, x0 + 8, x1 - 8, y0, yl - 4)
    # vidrio: paños que quedan (el resto se cayó)
    vid = M.vidrio((0.04, 0.05, 0.06), reflejo=0.15, seed=int(rng.integers(1000)))
    x = x0 + 6
    while x < x1 - 6:
        w = min(int(rng.integers(14, 30)), x1 - 6 - x)
        if rng.random() > roto:
            objs.append(T.Caja((x, y0, ZF - 2), (x + w, yl - 3, ZF - 1), vid))
        elif rng.random() < 0.6:            # astilla que cuelga del marco
            objs.append(T.Caja((x, yl - 3 - int(rng.integers(8, 26)), ZF - 2), (x + w - 2, yl - 3, ZF - 1), vid))
        x += w


def _tvs(objs, a, b, y0, y1):
    rng = np.random.default_rng(31)
    for k, x in enumerate(range(a, b - 22, 26)):
        for j, y in enumerate(range(y0 + 16, y1 - 18, 22)):
            viva = rng.random() < 0.55
            objs.append(T.Caja((x, y, -138), (x + 22, y + 16, -134), M.liso((0.03, 0.03, 0.035), brillo=0.8)))
            if viva:
                c = [(0.35, 0.7, 1.2), CIAN, (0.9, 0.95, 1.1)][(k + j) % 3]
                objs.append(T.Caja((x + 2, y + 2, -134), (x + 20, y + 14, -133.5), M.emisor(c, 0.5,
                            lambda u, v, s=k * 7 + j: 0.3 + 0.7 * ruido.valor(np.floor(u), np.floor(v * 1.5), s))))


def _herramientas(objs, a, b, y0, y1):
    rng = np.random.default_rng(32)
    objs.append(T.Caja((a, y0 + 10, -136), (b, y1 - 8, -133), M.metal((0.55, 0.28, 0.08), panel=6, seed=33,
                                                                       brillo=0.3)))       # tablero perforado
    for i in range(22):
        x = a + 4 + int(rng.integers(0, b - a - 12)); y = y0 + 16 + int(rng.integers(0, y1 - y0 - 40))
        w, h = int(rng.integers(3, 8)), int(rng.integers(8, 20))
        objs.append(T.Caja((x, y, -133), (x + w, y + h, -130), M.metal((0.3, 0.3, 0.33) if i % 3 else
                                                                       (0.8, 0.15, 0.1), 999, seed=i, brillo=1.0)))


def _juguetes(objs, a, b, y0, y1):
    rng = np.random.default_rng(34)
    est = M.metal((0.75, 0.75, 0.78), panel=999, seed=35, brillo=0.5)
    cols = [(0.8, 0.15, 0.12), (0.15, 0.35, 0.8), (0.9, 0.7, 0.1), (0.2, 0.6, 0.25), (0.7, 0.3, 0.7)]
    for y in range(y0 + 24, y1 - 16, 34):
        objs.append(T.Caja((a, y - 2, -136), (b, y, -110), est))
        x = a + 2
        while x < b - 10:
            w = int(rng.integers(6, 14)); h = int(rng.integers(8, 24))
            if rng.random() < 0.3:
                objs.append(T.Cilindro(x + 5, -122, 5, y, y + 10, M.liso(cols[int(rng.integers(5))], brillo=0.6)))
            elif rng.random() < 0.8:
                objs.append(T.Caja((x, y, -130), (x + w, y + h, -114), M.liso(cols[int(rng.integers(5))],
                                                                              brillo=0.2)))
            x += w + int(rng.integers(1, 5))


def _ropa(objs, a, b, y0, y1):
    car = M.liso((0.78, 0.74, 0.66), brillo=0.5)
    for x in range(a + 16, b - 10, 36):
        _maniqui(objs, x, -100, y0, car)


def _deportes(objs, a, b, y0, y1):
    rng = np.random.default_rng(36)
    for x in range(a + 10, b - 10, 22):           # balones en una repisa y bicicletas colgadas (aros)
        objs.append(T.Cilindro(x, -120, 7, y0 + 22, y0 + 34, M.liso([(0.85, 0.85, 0.82), (0.8, 0.35, 0.08),
                    (0.1, 0.1, 0.12)][int(rng.integers(3))], brillo=0.5)))
    objs.append(T.Caja((a, y0 + 20, -132), (b, y0 + 22, -108), M.metal((0.4, 0.4, 0.42), 999, brillo=0.4)))


def escena():
    rng = np.random.default_rng(7)
    objs, luces = [], []
    conc = M.concreto((0.33, 0.33, 0.34), seed=41, grietas=False)
    conc.er = 0.25
    conc_o = M.concreto((0.26, 0.25, 0.25), seed=42)
    piso = M.marmol((0.42, 0.4, 0.38), (0.2, 0.19, 0.2), losa=48, seed=43, reflejo=0.25)
    plafon = M.yeso((0.3, 0.29, 0.29), 0.4, seed=44)
    acero = M.metal((0.3, 0.31, 0.33), panel=999, seed=45, brillo=1.0, oxido=0.3)
    lamina = M.metal((0.26, 0.28, 0.3), panel=999, seed=46, brillo=1.2, oxido=0.2)
    cable = M.liso((0.05, 0.05, 0.06), brillo=0.4)
    oscuro = M.liso((0.015, 0.015, 0.02))
    # ---- muros de los lados (columnas de concreto con forro de metal) ----
    objs.append(caja_t(0, TH - 1, 0, 1, -90, 20, conc))
    objs.append(caja_t(0, TH - 1, 46, 47, -90, 20, conc))
    # ---- techo y tragaluz roto ----
    objs.append(caja_t(0, 1, 2, 17, -90, 16, conc_o)); objs.append(caja_t(0, 1, 30, 45, -90, 16, conc_o))
    for x in (150, 186, 222):                     # vigas del tragaluz (lejos, se ve el cielo del atrio por detrás)
        objs.append(T.Caja((x, 656, -60), (x + 4, 672, -50), acero))
    objs.append(T.Caja((144, 662, -62), (240, 666, -48), acero))
    # ---- losas: concreto con piso de mármol arriba y plafón abajo; bordes rotos con varilla ----
    for (r0, r1, c0, c1) in ((12, 13, 2, 17), (12, 13, 30, 45), (32, 33, 2, 13), (32, 33, 24, 45),
                              (56, 57, 2, 17), (56, 57, 34, 45)):
        objs.append(caja_t(r0, r1, c0, c1, ZF - 10, 24, conc, dy1=-3))
        objs.append(caja_t(r0, r0, c0, c1, ZF - 10, 26, piso, dy0=5))
        objs.append(caja_t(r1, r1, c0, c1, ZF - 10, 18, plafon, dy0=-4, dy1=-6))
        borde = c1 if c0 <= 2 else c0              # el borde que da al pozo
        xb = (c1 + 1) * 8 if c0 <= 2 else c0 * 8
        s = 1 if c0 <= 2 else -1
        yb = H - (r1 + 1) * 8
        for k in range(5):                         # varillas que salen del borde roto
            z = 20 - k * 17
            largo = int(rng.integers(6, 16))
            xa, xc = sorted((xb, xb + s * largo))
            objs.append(T.Caja((xa, yb + 4 + (k % 3) * 3, z - 1), (xc, yb + 5.2 + (k % 3) * 3, z), acero))
        for k in range(3):                         # trozos de concreto colgando bajo el borde (atrás)
            xa = xb - s * int(rng.integers(4, 20)); w = int(rng.integers(5, 12))
            xa, xc = sorted((xa, xa + s * w))
            objs.append(T.Caja((xa, yb - int(rng.integers(3, 9)), ZF + 4 + k * 10), (xc, yb, ZF + 12 + k * 10),
                               conc_o))
    # ---- muro del fondo de cada piso: tiendas a los lados, el atrio abierto en medio ----
    letreros = [((0.3, 0.7, 1.3), 0.7), ((1.3, 0.45, 0.15), 0.6), ((1.2, 0.3, 0.6), 0.5), ((0.4, 1.1, 0.5), 0.35)]
    (yp2, yt2), (yp1, yt1), (yp0, yt0), (yps, yts) = PISOS
    tienda(objs, 16, HUECO[0], yp2, yt2, rng, letreros[0], lambda o, a, b, y0, y1: _tvs(o, a, b, y0, y1))
    tienda(objs, HUECO[1], 368, yp2, yt2, rng, letreros[3], lambda o, a, b, y0, y1: _deportes(o, a, b, y0, y1))
    tienda(objs, 16, 112, yp1, yt1, rng, letreros[1], lambda o, a, b, y0, y1: _herramientas(o, a, b, y0, y1))
    tienda(objs, HUECO[1], 368, yp1, yt1, rng, letreros[2], lambda o, a, b, y0, y1: _juguetes(o, a, b, y0, y1))
    tienda(objs, 16, HUECO[0] + 16, yp0, yt0, rng, ((1.25, 0.95, 0.7), 0.5),
           lambda o, a, b, y0, y1: _ropa(o, a, b, y0, y1), roto=0.85)
    # planta baja derecha: local cerrado con persiana
    objs.append(T.Caja((HUECO[1] + 16, yp0, ZF - 6), (368, yt0, ZF), M.yeso((0.3, 0.29, 0.3), 0.4, seed=47)))
    for y in range(yp0 + 2, yt0 - 40, 5):
        objs.append(T.Caja((HUECO[1] + 24, y, ZF), (360, y + 3, ZF + 1), M.metal((0.34, 0.35, 0.36), 999, seed=48)))
    objs.append(T.Caja((HUECO[1] + 20, yt0 - 40, ZF), (364, yt0 - 34, ZF + 4), acero))
    # barandales de vidrio en la orilla de atrás del pozo (pisos de arriba), casi todos rotos
    for (yp, yt) in PISOS[:3]:
        for x in range(HUECO[0], HUECO[1], 16):
            if rng.random() < 0.35:
                objs.append(T.Caja((x, yp - 2, ZF - 2), (x + 14, yp + 26, ZF), M.vidrio((0.06, 0.08, 0.09),
                                                                                        reflejo=0.3)))
        objs.append(T.Caja((HUECO[0], yp + 26, ZF - 3), (HUECO[1], yp + 28, ZF + 1), acero))
        objs.append(T.Caja((HUECO[0], yp - 10, ZF - 10), (HUECO[1], yp, ZF), conc_o))   # canto de la losa lejana
    # ---- sótano: muro de concreto, portón, tubos, lámparas de sodio ----
    mb = M.concreto((0.3, 0.31, 0.32), seed=49, grietas=False); mb.er = 0.2
    objs.append(T.Caja((16, yps, ZF - 6), (368, yts, ZF), mb))
    objs.append(T.Caja((16, yps + 50, ZF), (368, yps + 56, ZF + 1), M.liso((0.55, 0.45, 0.08))))      # franja
    for y in range(yps + 2, yps + 120, 6):
        objs.append(T.Caja((176, y, ZF), (256, y + 4, ZF + 2), M.metal((0.32, 0.33, 0.35), 999, seed=50,
                                                                       oxido=0.4)))
    objs.append(T.Caja((172, yps, ZF), (176, yps + 124, ZF + 6), rayas())); objs.append(
        T.Caja((256, yps, ZF), (260, yps + 124, ZF + 6), rayas()))
    for (y, r, c) in ((yts - 10, 5, (0.35, 0.36, 0.38)), (yts - 22, 3, (0.3, 0.22, 0.18)), (yts - 32, 3,
                                                                                         (0.25, 0.35, 0.25))):
        objs.append(T.Caja((16, y - r, ZF + 6), (368, y + r, ZF + 6 + 2 * r), M.metal(c, panel=96, seed=51,
                                                                                    brillo=0.7, oxido=0.05)))
    for x in (100, 300):
        objs.append(T.Caja((x, yts - 4, -30), (x + 40, yts, -24), M.emisor(TUBO, 0.9)))
    objs.append(caja_t(80, 83, 2, 45, ZF - 10, 24, M.concreto((0.33, 0.32, 0.3), seed=60)))     # piso del sótano
    objs.append(caja_t(80, 80, 2, 45, ZF - 10, 26, M.concreto((0.4, 0.39, 0.37), seed=61, grietas=False), dy0=5))
    # andén de carga (x) con su borde de franjas
    objs.append(caja_t(74, 79, 2, 9, ZF - 6, 22, M.concreto((0.4, 0.38, 0.35), seed=52), dy1=-2))
    objs.append(caja_t(74, 74, 2, 9, ZF - 6, 22, rayas(ancho=5), dy0=4))
    objs.append(T.Caja((78, 46, 22), (82, 66, 26), M.liso((0.05, 0.05, 0.05))))                         # tope
    # pilares rotos que sostienen las dos plataformas del sótano
    for (r, c0, c1) in ((72, 20, 25), (64, 28, 32)):
        xa, xb = c0 * 8 + 10, (c1 + 1) * 8 - 10
        yb = H - (r + 1) * 8
        objs.append(T.Caja((xa, yps, -50), (xb, yb, -20), conc))
        objs.append(caja_t(r, r, c0, c1, -56, 12, conc_o))
        for k in range(3):
            objs.append(T.Caja((c0 * 8 + 4 + k * 12, yb + 7, -30), (c0 * 8 + 5.2 + k * 12, yb + 16, -28), acero))
    # montón de concreto con el túnel (solo la esfera) y el hueco del fondo
    mont = M.concreto((0.38, 0.36, 0.34), seed=53)
    objs.append(caja_t(70, 76, 36, 40, -50, 18, mont, dy1=-2))
    objs.append(caja_t(70, 74, 41, 45, -50, 18, mont, dy1=-2))
    for k in range(6):                            # bloques sueltos arriba del montón (atrás) y al frente
        x = 292 + k * 13; w = int(rng.integers(8, 18))
        objs.append(T.Caja((x, H - 70 * 8 - 3, -50 + k * 5), (x + w, H - 70 * 8 + int(rng.integers(2, 7)),
                                                              -30 + k * 4), conc_o))
    for k in range(9):                            # trozos al frente del montón, dentro de su parte sólida
        c0 = 36 + (k * 3) % 9; r0 = 70 + (k * 5) % 5
        c1 = min(c0 + 2, 45 if r0 + 2 <= 74 else 40)
        objs.append(caja_t(r0, min(r0 + 1, 76 if c1 <= 40 else 74), c0, c1, 12, 22 + (k % 3) * 2,
                           M.concreto((0.33 + 0.03 * (k % 3), 0.31, 0.3), seed=70 + k), dy0=1 + k % 3,
                           dy1=-(k % 4)))
    objs.append(caja_t(77, 79, 36, 45, -70, -18, oscuro))                     # hueco oscuro del túnel
    objs.append(caja_t(75, 76, 41, 45, -70, -18, oscuro))
    # carrito de servicio
    objs.append(T.Caja((110, yps + 6, -46), (150, yps + 30, -26), M.metal((0.25, 0.3, 0.4), 30, seed=54)))
    for x in (114, 146):
        objs.append(T.Cilindro(x, -36, 4, yps, yps + 7, oscuro))
    # ---- primer piso: cajas de madera, repisa de la rejilla y el ducto ----
    madera = M.metal((0.4, 0.28, 0.16), panel=10, seed=55, brillo=0.2)
    objs.append(caja_t(29, 31, 24, 27, -30, 14, madera))
    objs.append(caja_t(27, 28, 24, 27, -26, 10, M.metal((0.46, 0.33, 0.2), panel=10, seed=56, brillo=0.2), dy0=-1))
    objs.append(caja_t(18, 18, 28, 31, -40, 10, acero))
    for x in (226, 250):
        objs.append(T.Caja((x, 520, -40), (x + 3, 548, -36), acero))           # ménsulas
    objs.append(caja_t(14, 14, 32, 45, -40, 16, lamina))                      # ducto: tapa, fondo y panel de enfrente
    objs.append(caja_t(18, 18, 32, 45, -40, 16, lamina))
    objs.append(caja_t(15, 17, 45, 45, -40, 16, lamina))
    objs.append(caja_t(15, 17, 33, 44, -40, 14, lamina))
    objs.append(caja_t(15, 17, 32, 32, -40, -10, oscuro))                     # la boca (la rejilla se cayó)
    for k in range(4):
        objs.append(T.Caja((256 + k * 2, 528, 0), (257 + k * 2, 552, 1), acero))   # restos de la rejilla
    objs.append(T.Caja((232, 528, -4), (252, 530, 6), acero))                 # rejilla tirada en la repisa
    for y in range(529, 552, 4):
        objs.append(T.Caja((236, 528, -6 + (y - 529)), (248, 529, -5 + (y - 529)), acero))
    for x in range(272, 360, 24):                                             # bridas del ducto
        objs.append(T.Caja((x, 519, -40), (x + 3, 561, 18), M.metal((0.16, 0.17, 0.18), 999, seed=57, brillo=0.8)))
    objs.append(T.Caja((256, 512, -42), (368, 519, -36), M.liso((0.02, 0.02, 0.02))))     # sombra bajo el ducto
    for x in (276, 340):                                                     # tirantes al techo
        objs.append(T.Cilindro(x, -20, 1.2, 560, 576, acero))
    # ---- restos que sirven de plataforma en el pozo ----
    letrero = M.metal((0.12, 0.12, 0.14), panel=999, seed=58, brillo=0.7)
    for (r, c0, c1, col) in ((12, 22, 25, (0.3, 1.0, 1.25)), (22, 18, 22, (1.25, 0.4, 0.75)),
                              (44, 18, 22, (1.2, 0.85, 0.3))):
        objs.append(caja_t(r, r, c0, c1, -26, 10, letrero))
        x0, x1 = c0 * 8, (c1 + 1) * 8
        yb = H - (r + 1) * 8
        objs.append(T.Caja((x0 + 2, yb - 14, -12), (x1 - 2, yb, -8), letrero))            # cartel bajo la viga
        objs.append(T.Caja((x0 + 4, yb - 11, -8), (x1 - 4, yb - 3, -7), M.emisor(col, 0.55,
                    lambda u, v: 0.2 + 0.8 * ((np.floor(u / 3) % 3) != 1))))
        for x in (x0 + 4, x1 - 4):                                            # cables al tragaluz
            objs.append(T.Cilindro(x, -14, 0.8, H - r * 8, 662, cable))
    # tramo de escalera eléctrica que cuelga del primer piso y se apoya en la viga de la planta baja
    objs.append(caja_t(50, 50, 26, 30, -40, 10, acero))
    for k in range(12):
        x = 200 + k * 4; y = 400 - k * 11
        objs.append(T.Caja((x, y - 12, -52), (x + 6, y, -30), M.metal((0.25, 0.26, 0.28), 4, seed=59, brillo=0.8)))
    objs.append(T.Caja((198, 270, -54), (250, 274, -50), acero))
    # ---- luces ----
    luces.append(T.Luz(LUNA, pos=(200, 1100, 40), radio=900))                  # luna por el tragaluz
    luces.append(T.Luz((0.55, 0.62, 0.8), pos=(70, 640, 20), radio=90))
    luces.append(T.Luz(np.array(CIAN) * 0.5, pos=(70, 610, -90), radio=60, sombra=False))   # televisores
    luces.append(T.Luz((0.5, 0.75, 0.5), pos=(310, 640, 10), radio=80))
    luces.append(T.Luz(CALIDA, pos=(60, 540, 20), radio=110))                  # ferretería
    luces.append(T.Luz(np.array(ROJO) * 0.6, pos=(180, 540, 10), radio=70, sombra=False))  # emergencia
    luces.append(T.Luz((0.75, 0.7, 0.85), pos=(300, 500, 30), radio=120))
    luces.append(T.Luz(CALIDA, pos=(70, 380, 30), radio=130))                  # tienda de ropa
    luces.append(T.Luz((0.55, 0.65, 0.85), pos=(320, 380, 30), radio=110))
    luces.append(T.Luz(np.array(TUBO) * 0.6, pos=(120, 196, -10), radio=110))   # sótano: tubos fríos
    luces.append(T.Luz(np.array(TUBO) * 0.45, pos=(320, 196, -10), radio=100))
    luces.append(T.Luz(np.array(SODIO) * 0.35, pos=(215, 80, 10), radio=60))   # luz del portón
    luces.append(T.Luz(np.array(ROJO) * 0.5, pos=(330, 60, 30), radio=50, sombra=False))   # hueco escondido
    luces.append(T.Luz((0.12, 0.12, 0.14), pos=(190, 330, 400), radio=900, sombra=False))  # relleno
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def sala_a(ss=2, franja=96):
    esc = escena()
    img = np.zeros((H, W, 3)); al = np.zeros((H, W))
    for y in range(0, H, franja):                 # de arriba abajo, en franjas (memoria)
        h = min(franja, H - y)
        o, d = T.frontal(W, h, 0, H - y - h, ss, inclina=INCL)
        im, a = T.render(esc, o, d, W, h, ss, alfa=True)
        img[y:y + h], al[y:y + h] = im, a
    return T.tono(img, 1.35, contraste=0.6, sat=1.2), al


if __name__ == "__main__":
    import sys, time
    from PIL import Image
    if "--revisar" in sys.argv:
        print(revisar()); sys.exit()
    t = time.time()
    img, a = sala_a()
    np.save("/tmp/atrio_a.npy", img); np.save("/tmp/atrio_al.npy", a)
    rgb = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    fondo = np.zeros_like(rgb); fondo[..., 2] = 120
    out = np.where(a[..., None] > 0.5, rgb, fondo)
    Image.fromarray(out).save(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else
                              "/tmp/atrio.png")
    print(f"{time.time() - t:.0f} s")
