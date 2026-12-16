"""Materiales con textura procedural para el trazador (todo con ruido, sin fotos ni arte de otros juegos)."""
import numpy as np
import ruido
from trazador import Material

def _c(*rgb): return np.array(rgb, float)


def mezcla(a, b, t):
    return a[None, :] * (1 - t[:, None]) + b[None, :] * t[:, None]


def marmol(base=(0.62, 0.6, 0.56), veta=(0.3, 0.29, 0.3), losa=64, seed=1, reflejo=0.35):
    base, veta = _c(*base), _c(*veta)
    def color(p, n, u, v):
        cr = ruido.crestas(u / 40, v / 40, 4, seed) ** 6
        f = ruido.fbm(u / 25, v / 25, 3, seed + 3) * 0.18
        c = mezcla(base, veta, (cr * 0.8).clip(0, 1)) * (0.9 + f)[:, None]
        # juntas entre losas
        ju = (np.abs((u % losa) - losa / 2) > losa / 2 - 0.8) | (np.abs((v % losa) - losa / 2) > losa / 2 - 0.8)
        return np.where(ju[:, None], c * 0.55, c)
    return Material(color, brillo=0.5, dureza=60, reflejo=reflejo)


def yeso(base=(0.55, 0.5, 0.44), suciedad=0.35, seed=2):
    base = _c(*base)
    def color(p, n, u, v):
        f = ruido.fbm(u / 30, v / 30, 4, seed)
        chorreo = ruido.fbm(u / 6, v / 90, 3, seed + 9)          # manchas verticales
        k = 1 - suciedad * (f * 0.6 + chorreo * 0.6 - 0.3).clip(0, 1)
        return base[None] * k[:, None]
    return Material(color, relieve=lambda u, v: ruido.fbm(u / 3, v / 3, 2, seed) * 0.6, escala_relieve=0.8)


def concreto(base=(0.42, 0.41, 0.4), seed=4, grietas=True):
    base = _c(*base)
    def color(p, n, u, v):
        f = ruido.fbm(u / 20, v / 20, 5, seed)
        g = ruido.crestas(u / 50, v / 50, 3, seed + 2) ** 14 if grietas else 0
        k = (0.7 + 0.5 * f) * (1 - 0.6 * g)
        return base[None] * k[:, None]
    rel = lambda u, v: ruido.fbm(u / 2.5, v / 2.5, 3, seed + 1) * 1.2
    return Material(color, relieve=rel, escala_relieve=0.7)


def metal(base=(0.5, 0.52, 0.55), panel=48, seed=5, brillo=0.6, oxido=0.0):
    base = _c(*base)
    ox = _c(0.35, 0.2, 0.12)
    def color(p, n, u, v):
        cep = ruido.valor(u / 40, v * 2, seed) * 0.12          # cepillado horizontal
        ju = (np.abs(u % panel) < 1.0) | (np.abs(v % panel) < 1.0)
        c = base[None] * (0.9 + cep)[:, None]
        if oxido:
            o = (ruido.fbm(u / 18, v / 18, 4, seed + 4) - (1 - oxido)).clip(0, 1) * 3
            c = mezcla(base, ox, o.clip(0, 1)) * (0.9 + cep)[:, None]
        return np.where(ju[:, None], c * 0.45, c)
    return Material(color, brillo=brillo, dureza=30)


def vidrio(tinte=(0.08, 0.12, 0.14), reflejo=0.7, roto=0.0, seed=6):
    tinte = _c(*tinte)
    def color(p, n, u, v):
        c = np.broadcast_to(tinte, (len(p), 3)).copy()
        if roto:
            f1, f2 = ruido.celdas(u / 14, v / 14, seed)
            rajas = (f2 - f1) < 0.06
            c[rajas] = (0.55, 0.6, 0.62)
        return c
    return Material(color, brillo=1.2, dureza=90, reflejo=reflejo)


def emisor(color, fuerza=1.0, patron=None, seed=7):
    """Superficie que da luz: patron(u, v) en [0, 1] la modula (vitrinas con estantes, letreros)."""
    color = _c(*color)
    def em(p, n, u, v):
        k = np.ones(len(p)) if patron is None else patron(u, v)
        return color[None] * (fuerza * k)[:, None]
    return Material(lambda p, n, u, v: np.zeros((len(p), 3)), emision=em)


def liso(rgb, brillo=0.0, reflejo=0.0, dureza=20):
    rgb = _c(*rgb)
    return Material(lambda p, n, u, v: np.broadcast_to(rgb, (len(p), 3)).copy(), brillo=brillo, reflejo=reflejo,
                    dureza=dureza)


def ladrillo(base=(0.45, 0.25, 0.18), junta=(0.3, 0.29, 0.27), seed=8, hollin=0.0):
    base, junta = _c(*base), _c(*junta)
    def color(p, n, u, v):
        fila = np.floor(v / 6)
        uu = u + (fila % 2) * 7
        ju = ((uu % 14) < 1.2) | ((v % 6) < 1.0)
        var = ruido.valor(np.floor(uu / 14), fila, seed) * 0.35 + 0.8
        c = base[None] * var[:, None]
        c = np.where(ju[:, None], junta[None], c)
        if hollin:
            h = (ruido.fbm(u / 40, v / 25, 4, seed + 3) * 1.6 - 0.4 + hollin - 0.5).clip(0, 1)
            c = c * (1 - 0.85 * h)[:, None]
        return c
    return Material(color, relieve=lambda u, v: -((((u + (np.floor(v / 6) % 2) * 7) % 14) < 1.2) * 0.8)
                    - ((v % 6) < 1.0) * 0.8, escala_relieve=1.0)
