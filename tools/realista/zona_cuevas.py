"""Zona 5, cuevas: roca con relieve sombreado (2,5D), estalactitas y estalagmitas en capas con niebla, cristales
que brillan y una lámpara de trabajo abandonada. Plano B: la caverna en profundidad (cuatro capas). Plano A: el
piso, el techo y una cornisa de roca húmeda donde camina SERA."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, relieve as R

LUZ = (-0.45, 0.55, 0.7)


def _yx(h, w):
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return yy, xx


def borde(w, base, amp, escala, seed):
    x = np.arange(w, dtype=float)
    return base + (ruido.fbm(x / escala, np.zeros(w), 4, seed) - 0.5) * 2 * amp


def formaciones(h, w, n, seed, largo=(30, 90), ancho=(8, 22), arriba=True, techo=None):
    """Máscara de estalactitas (arriba=True, cuelgan desde techo[x]) o estalagmitas (desde el piso)."""
    rng = np.random.default_rng(seed)
    yy, xx = _yx(h, w)
    m = np.zeros((h, w), bool)
    for _ in range(n):
        cx = rng.uniform(0, w); L = rng.uniform(*largo); W = rng.uniform(*ancho)
        y0 = techo[int(cx) % w] if techo is not None else (0 if arriba else h)
        t = ((yy - y0) / L) if arriba else ((y0 - yy) / L)
        perfil = W * (1 - t.clip(0, 1)) ** 0.85 * 0.5
        ruido_b = (ruido.fbm(yy / 7, xx / 7 + cx, 2, seed) - 0.5) * 3
        dx = (xx - cx + w / 2) % w - w / 2            # distancia que da la vuelta: el plano de 512 px empata
        m |= (t >= -0.3) & (t <= 1) & (np.abs(dx) < perfil + ruido_b)
    return m


def roca(h, w, seed, base=(0.26, 0.24, 0.23), estratos=True):
    yy, xx = _yx(h, w)
    f = ruido.fbm(xx / 50, yy / 50, 5, seed)
    c = np.array(base)[None, None] * (0.75 + 0.5 * f)[..., None]
    if estratos:
        e = ruido.valor(yy / 5 + ruido.fbm(xx / 60, yy / 60, 3, seed + 3) * 6, np.zeros_like(yy), seed + 5)
        c = c * (0.85 + 0.3 * e)[..., None]
    calcita = (ruido.fbm(xx / 14, yy / 40, 3, seed + 9) - 0.58).clip(0, 1) * 1.6
    c = c * (1 - calcita[..., None]) + np.array([0.5, 0.48, 0.44]) * calcita[..., None]
    return c


def alto_roca(m, seed, r=7, amp=14, detalle=4):
    yy, xx = _yx(*m.shape)
    h = R.domo(m, int(r * 1.8), 3, amp * 1.4)
    # roca fracturada: caras planas inclinadas al azar (Voronoi estirado como estratos) y grietas entre ellas
    fac, grieta = facetas(xx / 34, yy / 13, seed + 2)
    fac2, gr2 = facetas(xx / 11, yy / 7, seed + 7)
    h += (ruido.fbm(xx / 22, yy / 22, 4, seed) * detalle * 1.0 + fac * detalle * 1.1 + fac2 * detalle * 0.35
          - (grieta * 1.0 + gr2 * 0.4) * detalle + ruido.fbm(xx / 4, yy / 4, 2, seed + 1) * detalle * 0.2) * m
    return ruido.suave(h, 1, 1)


def facetas(x, y, seed):
    """Voronoi con una pendiente propia por celda: devuelve (alto de la cara, grieta en los bordes)."""
    ix, iy = np.floor(x), np.floor(y)
    f1 = np.full(x.shape, 9.0); f2 = np.full(x.shape, 9.0); hh = np.zeros(x.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = ix + dx, iy + dy
            px = cx + ruido._hash(cx, cy, seed); py = cy + ruido._hash(cx, cy, seed + 1)
            d = np.hypot(x - px, y - py)
            sx = ruido._hash(cx, cy, seed + 2) * 2 - 1; sy = ruido._hash(cx, cy, seed + 3) * 2 - 1
            base = ruido._hash(cx, cy, seed + 4)
            hc = base * 0.6 + sx * (x - px) * 0.8 + sy * (y - py) * 0.8
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d))
            hh = np.where(m, hc, hh)
            f1 = np.where(m, d, f1)
    return hh, np.exp(-(f2 - f1) * 14)


def cristales(h, w, sitios, seed):
    """Racimos de cristales: máscara, alto facetado y color."""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (w, h), 0); dr = ImageDraw.Draw(im)
    for (x, y, n, tam) in sitios:
        for _ in range(n):
            a = rng.uniform(-1.2, 1.2) - np.pi / 2
            L = rng.uniform(0.5, 1) * tam; W = rng.uniform(0.15, 0.25) * tam
            ex, ey = x + np.cos(a) * L, y + np.sin(a) * L
            px, py = -np.sin(a) * W / 2, np.cos(a) * W / 2
            dr.polygon([(x + px, y + py), (ex, ey), (x - px, y - py)], fill=255)
    m = np.array(im) > 0
    hgt = R.domo(m, 2, 1, 6)
    return m, hgt


def capa(h, w, m, alto, alb, luces, niebla, color_niebla, brillo=0.0, amb=(0.03, 0.035, 0.05)):
    c = R.sombrear(alto, alb, luz=LUZ, luz_col=(0.1, 0.13, 0.2), amb=amb, puntuales=luces, brillo=brillo,
                   dureza=30)
    c = c * (1 - niebla) + np.asarray(color_niebla) * niebla
    return c, m


def componer(capas, fondo):
    out = fondo.copy()
    for c, m in capas:
        out = np.where(m[..., None], c, out)
    return out


def tono(x, exp=1.0, contraste=0.5):
    x = x * exp
    x = x / (1 + x * 0.25)
    x = np.clip(x, 0, 1) ** (1 / 2.2)
    x = x + contraste * (x - 0.5) * (1 - np.abs(2 * x - 1))
    return np.clip(x, 0, 1)


def fondo_b(w=512, h=256):
    yy, xx = _yx(h, w)
    niebla = (0.018, 0.04, 0.055)
    fondo = np.array(niebla)[None, None] * np.ones((h, w, 1)) * (1.4 - 0.6 * np.abs(yy / h - 0.55))[..., None]
    fondo = R.halo(fondo, (np.abs(xx - 290) < 18) & (np.abs(yy - 125) < 12), (0.06, 0.12, 0.13), 22, 0.8)
    capas = []
    cian = (0.3, 1.3, 1.5); morado = (0.9, 0.4, 1.4); calido = (1.6, 1.1, 0.5)
    for k, (prof, n, esc) in enumerate([(0.8, 26, 0.35), (0.62, 22, 0.5), (0.38, 14, 0.75), (0.08, 8, 1.0)]):
        seed = 100 + k * 10
        k -= 1                       # k = -1: lo más hondo, visto por la boca del muro
        techo = borde(w, 14 + k * 4, 10 * esc, 60, seed) + (60 if k < 0 else 0)
        piso = borde(w, h - 30 - (2 - k) * 26, 16 * esc, 70, seed + 1) - (12 if k < 0 else 0)
        m = (yy < techo[None, :]) | (yy > piso[None, :])
        if k == 0:   # muro del fondo: roca entera salvo una boca hacia lo más hondo
            dx, dy = (xx - 290) / 150, (yy - 120) / 75
            boca = dx * dx + dy * dy + (ruido.fbm(xx / 25, yy / 25, 4, seed + 8) - 0.5) * 0.9
            m |= boca > 1
        m |= formaciones(h, w, n, seed + 2, (30 * esc, 110 * esc), (8 * esc, 26 * esc), True, techo)
        m |= formaciones(h, w, n // 2, seed + 3, (20 * esc, 70 * esc), (10 * esc, 30 * esc), False)
        if k == 2:   # columnas que unen techo y piso
            for cx in (60, 470):
                ww = 30 + (ruido.fbm(yy / 18, np.full_like(yy, cx / 7), 4, cx) - 0.5) * 34
                cxx = cx + (ruido.fbm(yy / 40, np.full_like(yy, cx), 3, cx + 1) - 0.5) * 30
                m |= np.abs(xx - cxx) < ww / 2 * (0.45 + 1.6 * (yy / h - 0.5) ** 2)
        alb = roca(h, w, seed + 4, (0.34, 0.33, 0.33))
        al = alto_roca(m, seed + 5, 6 + max(k, 0) * 2, 10 + 6 * max(k, 0), 3 + max(k, 0))
        luces = [((140, 190, 40), cian, 120), ((380, 140, 40), morado, 90), ((470, 196, 30), calido, 80)]
        fz = (0.15, 0.3, 0.55, 1.0)[k + 1]       # lo lejano recibe poca luz de los cristales cercanos
        luces = [(p, tuple(np.array(c) * fz), r) for p, c, r in luces]
        c, mm = capa(h, w, m, al, alb, luces, prof, niebla, brillo=0.25 * (max(k, 0) + 1))
        capas.append((c, mm))
    out = componer(capas, fondo)
    # cristales y lámpara (en la capa cercana)
    cm, ch = cristales(h, w, [(140, 196, 9, 26), (380, 150, 6, 18), (250, 214, 5, 14)], 7)
    cc = R.sombrear(ch, np.ones((h, w, 3)) * np.array([0.3, 0.8, 0.9]), luz=LUZ, amb=(0.4, 0.9, 1.0),
                    brillo=1.0, dureza=10)
    out = np.where(cm[..., None], cc, out)
    out = R.halo(out, cm, (0.1, 0.45, 0.55), 9, 0.8)
    lamp = (np.abs(xx - 470) < 3) & (np.abs(yy - 196) < 2)
    out = R.halo(out, lamp, (1.0, 0.7, 0.3), 14, 3.0)
    out[lamp] = (1.5, 1.3, 0.9)
    # gotas de humedad: brillos sueltos
    return tono(out, 2.4, 0.15)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    techo = borde(w, 20, 8, 50, 301)
    piso = borde(w, 186, 6, 80, 302)
    x = xx[0]
    rampa = 1 / (1 + np.exp(-(x - 300) / 6)) * (1 - 1 / (1 + np.exp(-(x - 450) / 9)))
    piso = piso - 44 * rampa + (ruido.fbm(x / 20, np.zeros(w), 3, 9) - .5) * 8 * rampa
    m = (yy < techo[None]) | (yy > piso[None])
    m |= formaciones(h, w, 10, 303, (20, 60), (10, 26), True, techo)
    m |= xx < 30 + (ruido.fbm(yy / 18, np.zeros_like(yy), 4, 304) - 0.5) * 40   # muro izquierdo
    alb = roca(h, w, 305, (0.3, 0.28, 0.26))
    hum = (ruido.fbm(xx / 10, yy / 50, 3, 306) > 0.55)
    alb = alb * np.where(hum, 0.7, 1.0)[..., None]
    al = alto_roca(m, 307, 9, 26, 6)
    luces = [((380, 120, 50), (0.3, 1.3, 1.5), 110), ((150, 60, 80), (1.0, 0.8, 0.5), 160)]
    c = R.sombrear(al, alb, luz=LUZ, luz_col=(0.12, 0.15, 0.22), amb=(0.02, 0.025, 0.04), puntuales=luces,
                   brillo=0.6, dureza=30)
    cm, ch = cristales(h, w, [(380, int(piso[380]) + 2, 8, 30), (420, int(piso[420]) + 2, 5, 18)], 11)
    cc = R.sombrear(ch, np.ones((h, w, 3)) * np.array([0.35, 0.85, 0.95]), luz=LUZ, amb=(0.45, 0.95, 1.05),
                    brillo=1.2, dureza=10)
    c = np.where(cm[..., None], cc, c)
    m = m | cm
    c = R.halo(c * m[..., None], cm, (0.1, 0.45, 0.55), 8, 0.6)
    return tono(c, 1.5), m.astype(float)


def periodica(img):
    """Empata el borde derecho con el izquierdo (el plano B da la vuelta cada 512 px)."""
    eje = 1 if img.ndim > 1 else 0
    w = img.shape[eje]
    x = np.arange(w)
    a = np.minimum(x, w - 1 - x) / (w / 2)
    a = a * a * (3 - 2 * a)
    if eje:
        a = a.reshape((1, w) + (1,) * (img.ndim - 2))
    return img * a + np.roll(img, w // 2, eje) * (1 - a)


def borde_p(w, base, amp, escala, seed):
    return base + periodica(borde(w, 0, amp, escala, seed))


def fondo_b_capas(w=512, h=256, R1=72, R2=176):
    """Plano B de las cuevas para scroll por bandas: arriba el techo (velocidad 0,5), en medio la galería del
    fondo, sola en sus filas para que se mueva más lento (0,22), y abajo el piso con perspectiva (0,5 a 0,8).
    Nada de las capas cercanas entra en la banda del medio: si no, se cortaría al moverse distinto."""
    yy, xx = _yx(h, w)
    niebla = (0.018, 0.04, 0.055)
    fondo = np.array(niebla)[None, None] * np.ones((h, w, 1)) * (1.5 - 0.8 * np.abs(yy / h - 0.5))[..., None]
    cian = (0.3, 1.3, 1.5); morado = (0.9, 0.4, 1.4); calido = (1.6, 1.1, 0.5)
    # galería del fondo
    seed = 90
    techo = borde_p(w, R1 + 8, 5, 40, seed); piso = borde_p(w, R2 - 22, 7, 50, seed + 1)
    m = (yy < techo[None]) | (yy > piso[None])
    m |= formaciones(h, w, 30, seed + 2, (10, 42), (5, 13), True, techo)
    m |= formaciones(h, w, 20, seed + 3, (8, 34), (6, 16), False, piso)
    alb = periodica(roca(h, w, seed + 4, (0.34, 0.33, 0.33)))
    al = periodica(alto_roca(m, seed + 5, 5, 8, 2.5))
    luces = [((150, 130, 60), tuple(np.array(cian) * 0.25), 90), ((360, 120, 60), tuple(np.array(morado) * 0.25), 80)]
    c, _ = capa(h, w, m, al, alb, luces, 0.72, niebla, brillo=0.2)
    hondo = componer([(c, m)], fondo)
    cm, ch = cristales(h, w, [(150, int(piso[150]) + 1, 5, 9), (360, int(piso[360]) + 1, 4, 7),
                              (250, int(techo[250]) + 2, 3, 6)], 13)
    hondo = np.where(cm[..., None], np.array([0.25, 0.55, 0.65]), hondo)
    hondo = R.halo(hondo, cm, (0.05, 0.25, 0.3), 7, 0.6)
    # capas cercanas: solo arriba de R1 y abajo de R2
    capas = []
    for k, (prof, n, esc) in enumerate([(0.55, 18, 0.6), (0.3, 12, 0.8), (0.06, 8, 1.0)]):
        seed = 200 + k * 10
        techo = borde_p(w, 10 + k * 5, 8 * esc, 60, seed)
        piso = borde_p(w, R2 + 10 + k * 16, 8 * esc, 70, seed + 1)
        m = (yy < techo[None]) | (yy > piso[None])
        m |= formaciones(h, w, n, seed + 2, (20 * esc, R1 - 6 - techo.max()), (8 * esc, 24 * esc), True, techo)
        m |= formaciones(h, w, n // 2, seed + 3, (8, max(10, piso.min() - R2 - 2)), (10 * esc, 26 * esc), False, piso)
        m &= (yy < R1) | (yy >= R2)
        alb = periodica(roca(h, w, seed + 4, (0.34, 0.33, 0.33)))
        al = periodica(alto_roca(m, seed + 5, 6 + k * 2, 10 + 6 * k, 3 + k))
        fz = (0.3, 0.55, 1.0)[k]
        luces = [((120, 215, 40), tuple(np.array(cian) * fz), 110), ((330, 40, 40), tuple(np.array(morado) * fz), 90),
                 ((420, 220, 30), tuple(np.array(calido) * fz), 70)]
        c, mm = capa(h, w, m, al, alb, luces, prof, niebla, brillo=0.25 * (k + 1))
        capas.append((c, mm))
    out = componer(capas, hondo)
    cm, ch = cristales(h, w, [(120, 214, 8, 22), (300, 222, 5, 14)], 7)
    cc = R.sombrear(ch, np.ones((h, w, 3)) * np.array([0.3, 0.8, 0.9]), luz=LUZ, amb=(0.4, 0.9, 1.0),
                    brillo=1.0, dureza=10)
    out = np.where(cm[..., None], cc, out)
    out = R.halo(out, cm, (0.1, 0.45, 0.55), 9, 0.8)
    lamp = (np.abs(xx - 420) < 3) & (np.abs(yy - 220) < 2)
    out = R.halo(out, lamp, (1.0, 0.7, 0.3), 14, 3.0)
    out[lamp] = (1.5, 1.3, 0.9)
    img = tono(out, 2.4, 0.15)
    bandas = [(0, R1, 0.5, 0.5, 0.0), (R1, R2, 0.22, 0.22, 0.0), (R2, h, 0.5, 0.8, 0.0)]
    return dict(marcos=[img], bandas=bandas, regiones=[])
