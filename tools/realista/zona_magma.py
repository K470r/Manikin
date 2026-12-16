"""Zona 7, cavernas de magma: basalto en columnas hexagonales, grietas encendidas, cascadas y ríos de lava.

Plano B, cada franja con su scroll:
  0-64     techo de basalto con grietas que brillan (0,5)
  64-168   la caverna lejana: columnas de basalto, dos cascadas de lava animadas y el resplandor del lago (0,22)
  168-256  el río de lava cercano con costra, y el aire caliente que ondula (0,5 a 0,8, con ondas por línea)
Plano A: piso de columnas de basalto a distintas alturas (escalones), un pozo de lava con costra y rocas
encendidas desde abajo. Las chispas son sprites de 8x8 que suben (4 tiles en VRAM)."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, relieve as R
from zona_cuevas import roca, alto_roca, formaciones, facetas, borde_p, borde, periodica, tono, _yx

LUZ = (-0.3, -0.5, 0.8)          # la luz viene de abajo: la lava
COMUN = 6
OSCURO_GRIS = False     # aquí las sombras son rojo muy oscuro, no grises


def lava(v):
    """v en [0, 1] -> color de lava que emite (rojo oscuro, naranja, amarillo)."""
    v = np.clip(v, 0, 1)[..., None]
    return (np.array([0.25, 0.015, 0.0]) * (1 - v) + np.array([1.3, 0.35, 0.03]) * v
            + np.array([0.5, 0.45, 0.12]) * np.clip(v - 0.8, 0, 1) * 5)


def columnas(h, w, xs, techos, anchos, seed, vuelta=True):
    """Columnas de basalto: prismas con cara frontal plana y biseles laterales, con juntas horizontales."""
    yy, xx = _yx(h, w)
    alto = np.zeros((h, w)); m = np.zeros((h, w), bool); junta = np.zeros((h, w))
    rng = np.random.default_rng(seed)
    for cx, top, an in zip(xs, techos, anchos):
        dx = ((xx - cx + w / 2) % w - w / 2) if vuelta else (xx - cx)
        dentro = (np.abs(dx) < an / 2) & (yy > top)
        perfil = np.minimum(an * 0.3, (an / 2 - np.abs(dx)) * 1.6)
        alto = np.where(dentro, perfil + 4, alto)
        m |= dentro
        for _ in range(int((h - top) / 26) + 1):
            jy = rng.uniform(top + 6, h)
            junta += dentro * np.exp(-((yy - jy - dx * 0.15) / 1.2) ** 2)
    return m, alto - junta * 2.5, junta


def grietas_vivas(h, w, m, seed, escala=(30, 14), umbral=0.35):
    yy, xx = _yx(h, w)
    _, g = facetas(xx / escala[0], yy / escala[1], seed)
    n = ruido.fbm(xx / 40, yy / 40, 3, seed + 1)
    return (g * (n > umbral) * m).clip(0, 1)


def cascada_lava(h, w, x0, y0, y1, ancho, t, T=8, seed=11):
    yy, xx = _yx(h, w)
    dentro = (np.abs(xx - x0) < ancho / 2 * (1 + (yy - y0) / (y1 - y0) * 0.5)) & (yy >= y0) & (yy < y1)
    fase = t / T
    def capa(tt):
        return ruido.fbm((xx - x0) / 3, (yy - tt * 3) / 10, 4, seed)
    n = capa(t) * (1 - fase) + capa(t - T) * fase
    return dentro, (0.35 + n * 0.9).clip(0, 1)


def fondo_b_capas(w=512, h=256, R1=64, R2=168, cuadros=8):
    yy, xx = _yx(h, w)
    aire = (np.array([0.012, 0.004, 0.004])[None, None] * (1 - yy / h)[..., None]
            + np.array([0.22, 0.04, 0.01])[None, None] * (yy / h)[..., None] ** 2.5)
    out = aire.copy()
    # caverna lejana (64-168): muro con columnas, lago de lava al pie
    muro = (yy >= R1) & (yy < R2)
    rng = np.random.default_rng(800)
    xs = np.arange(0, w, 22) + rng.uniform(-4, 4, len(np.arange(0, w, 22)))
    tops = 96 + rng.uniform(-24, 18, len(xs))
    m, al, ju = columnas(h, w, xs, tops, rng.uniform(16, 28, len(xs)), 802)
    m &= muro
    alb = np.ones((h, w, 3)) * np.array([0.12, 0.11, 0.11]) * (0.7 + 0.6 * periodica(ruido.fbm(xx / 9, yy / 9, 4, 804)))[..., None]
    resplandor = np.exp(-(R2 - yy).clip(0) / 30)
    c = R.sombrear(al, alb, luz=LUZ, luz_col=(0.9, 0.3, 0.08), amb=(0.03, 0.01, 0.01), brillo=0.2, dureza=20)
    c = c * (0.12 + 1.1 * resplandor[..., None]) + aire * 0.15
    out = np.where(m[..., None], c, out)
    lago = (yy > R2 - 14) & (yy < R2)
    out = np.where(lago[..., None], lava(0.55 + 0.4 * periodica(ruido.fbm(xx / 14, yy / 3, 4, 803))), out)
    # techo (0-64)
    techo = borde_p(w, 26, 9, 60, 810)
    mt = ((yy < techo[None]) | formaciones(h, w, 18, 811, (14, R1 - 30), (8, 20), True, techo)) & (yy < R1)
    alb = periodica(roca(h, w, 812, (0.14, 0.13, 0.13)))
    at = periodica(alto_roca(mt, 813, 8, 16, 4))
    c = R.sombrear(at, alb, luz=LUZ, luz_col=(1.0, 0.35, 0.1), amb=(0.03, 0.012, 0.01), brillo=0.3, dureza=20)
    g = periodica(grietas_vivas(h, w, mt, 814))
    c = np.where((g > 0.3)[..., None], lava(g), c)
    out = np.where(mt[..., None], c, out)
    # río cercano (168-256): costra flotando sobre la lava
    rio = yy >= R2
    n = periodica(ruido.fbm(xx / 30, (yy - R2) / 8, 5, 820))
    out = np.where(rio[..., None], lava(0.4 + n * 0.7), out)
    f1, f2 = ruido.celdas(xx / 26, (yy - R2) / 9, 821)
    costra = rio & ((f2 - f1) > 0.06) & (periodica(ruido.fbm(xx / 50, yy / 20, 3, 822)) > 0.3)
    costra = costra.astype(float)
    costra = periodica(costra) > 0.5
    ac = R.domo(costra, 3, 2, 5)
    cc = R.sombrear(ac, np.ones((h, w, 3)) * np.array([0.1, 0.09, 0.09]), luz=LUZ, luz_col=(1.2, 0.4, 0.1),
                    amb=(0.08, 0.02, 0.01), brillo=0.2)
    out = np.where(costra[..., None], cc + lava(0.2) * 0.1, out)
    orilla = borde_p(w, 236, 10, 50, 823)
    mo = yy > orilla[None]
    ao = periodica(alto_roca(mo, 824, 6, 12, 4))
    co = R.sombrear(ao, periodica(roca(h, w, 825, (0.15, 0.14, 0.13))), luz=LUZ, luz_col=(1.4, 0.5, 0.12),
                    amb=(0.03, 0.01, 0.01), brillo=0.3)
    out = np.where(mo[..., None], co, out)
    base = tono(out, 1.2, 0.45)
    marcos = []
    caidas = [(150, R1 + 10, R2 - 10, 14), (392, R1 + 24, R2 - 10, 10)]
    for k in range(cuadros):
        img = base.copy()
        for (x0, y0, y1, an) in caidas:
            d, v = cascada_lava(h, w, x0, y0, y1, an, k, cuadros, seed=830 + x0)
            img = np.where(d[..., None], tono(lava(v), 1.2, 0.45), img)
        marcos.append(img)
    regiones = [(R1 + 8, R2, x0 - an - 8 & ~7, (x0 + an + 16) & ~7) for (x0, y0, y1, an) in caidas]
    bandas = [(0, R1, 0.5, 0.5, 0.0), (R1, R2, 0.22, 0.22, 0.0), (R2, h, 0.5, 0.8, 0.0, (1.5, 18))]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones, lluvia=True)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    # columnas a distintas alturas: escalones
    xs, tops, an = [], [], []
    x = 0
    rng = np.random.default_rng(850)
    while x < w:
        a = rng.uniform(26, 38)
        c = x + a / 2
        if 316 < c < 430:
            x += a; continue                       # aquí va el pozo de lava
        top = 184 + rng.uniform(-4, 4)
        if c > 430: top = 150 + rng.uniform(-5, 5) - (12 if c > 470 else 0)
        if c < 40: top = 60 + rng.uniform(-6, 6)
        xs.append(c); tops.append(top); an.append(a)
        x += a
    m, al, ju = columnas(h, w, xs, tops, an, 851, vuelta=False)
    al = al + ruido.fbm(xx / 4, yy / 4, 3, 852) * 1.5 * m
    alb = np.ones((h, w, 3)) * np.array([0.16, 0.15, 0.15]) * (0.8 + 0.4 * ruido.fbm(xx / 20, yy / 20, 3, 853))[..., None]
    # pozo de lava con costra
    pozo = (xx > 316) & (xx < 430) & (yy > 198)
    luces = [((372, 200, 30), (1.6, 0.45, 0.08), 80), ((372, 200, 30), (0.7, 0.2, 0.05), 200),
             ((120, 240, 40), (1.0, 0.35, 0.1), 150)]
    c = R.sombrear(al, alb, luz=LUZ, luz_col=(0.4, 0.13, 0.04), amb=(0.02, 0.01, 0.01), puntuales=luces,
                   brillo=0.35, dureza=24)
    g = grietas_vivas(h, w, m, 854, (16, 10), 0.68) * (yy > 150)
    c = np.where((g > 0.45)[..., None], lava(g * 0.8), c)
    n = ruido.fbm(xx / 12, yy / 4, 4, 855)
    c = np.where(pozo[..., None], lava(0.45 + n * 0.6), c)
    f1, f2 = ruido.celdas(xx / 14, yy / 6, 856)
    costra = pozo & ((f2 - f1) > 0.07) & (ruido.fbm(xx / 30, yy / 10, 3, 857) > 0.35)
    c = np.where(costra[..., None], np.array([0.12, 0.07, 0.06]) + lava(0.1) * 0.15, c)
    m = m | pozo
    return tono(c * m[..., None], 1.2, 0.45), m.astype(float)


# ---------------------------------------------------------------- chispas (sprites)

def gota_sprites():
    out = []
    for k in range(2):
        im = Image.new("L", (8, 8), 0); dr = ImageDraw.Draw(im)
        dr.line([(4, 2), (4 - k, 6)], fill=120); dr.point((4, 2), fill=255)
        a = np.array(im) / 255.0
        rgb = np.ones((8, 8, 3)) * np.array([1.0, 0.55, 0.15])[None, None] * (0.5 + 0.5 * a[..., None])
        rgb[a > 0.9] = (1.0, 0.9, 0.5)
        out.append((rgb, a > 0.2))
    return out


def lluvia(t, n=16, w=320, h=224, seed=19):
    """Chispas que suben desde la lava, mecidas por el aire caliente."""
    rng = np.random.default_rng(seed)
    pos = []
    for i in range(n):
        x0 = rng.uniform(0, w); y0 = rng.uniform(0, h + 16); v = rng.uniform(1.0, 2.2); f = rng.uniform(0, 6)
        y = (y0 - v * t) % (h + 16) - 8
        x = x0 + np.sin(t * 0.08 + f) * 6
        pos.append((int(x), int(y), i % 2))
    return pos
