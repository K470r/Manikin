"""Primitivas de dibujo sobre imágenes de índices (numpy + PIL), con repetición horizontal.

Cada capa se dibuja en un lienzo de índices donde 0 = nada. `Capa.plegar()` envuelve lo que se salió por la derecha
al principio, así cada franja del plano B se repite sin costura cada `w` píxeles.
"""
import numpy as np
from PIL import Image, ImageDraw

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


class Capa:
    def __init__(self, w, h, margen=160):
        self.w, self.h, self.m = w, h, margen
        self.im = Image.new("L", (w + margen, h), 0)
        self.d = ImageDraw.Draw(self.im)

    def _x(self, pts, dx):
        return [(x + dx, y) for x, y in pts]

    def poly(self, pts, c):
        for dx in (0, self.w, -self.w):
            self.d.polygon(self._x(pts, dx), fill=c)

    def rect(self, x0, y0, x1, y1, c):
        for dx in (0, self.w, -self.w):
            self.d.rectangle([x0 + dx, y0, x1 + dx, y1], fill=c)

    def elipse(self, x0, y0, x1, y1, c):
        for dx in (0, self.w, -self.w):
            self.d.ellipse([x0 + dx, y0, x1 + dx, y1], fill=c)

    def linea(self, pts, c, ancho=1):
        for dx in (0, self.w, -self.w):
            self.d.line(self._x(pts, dx), fill=c, width=ancho)

    def plegar(self):
        a = np.array(self.im, np.uint8)
        out = a[:, :self.w].copy()
        extra = a[:, self.w:self.w + self.m]
        n = min(self.m, self.w)
        sel = extra[:, :n] != 0
        out[:, :n][sel] = extra[:, :n][sel]
        return out


def sobre(base, capa):
    """Pone la capa (0 = nada) sobre la base."""
    m = capa != 0
    base[m] = capa[m]
    return base


def degradado(h, w, y0, y1, colores):
    """Franja de degradado vertical con tramado ordenado (4x4) entre colores consecutivos. Devuelve h x w."""
    out = np.zeros((h, w), np.uint8)
    n = len(colores) - 1
    for y in range(y0, y1):
        f = (y - y0) / max(1, (y1 - y0 - 1)) * n
        k = min(int(f), n - 1)
        frac = f - k
        fila = np.where(BAYER[y % 4, np.arange(w) % 4] < frac, colores[k + 1], colores[k])
        out[y] = fila
    return out


def tramar(mask_f, c0, c1):
    """Campo 0..1 -> dos colores por tramado ordenado."""
    h, w = mask_f.shape
    b = BAYER[np.arange(h)[:, None] % 4, np.arange(w)[None, :] % 4]
    return np.where(b < mask_f, c1, c0).astype(np.uint8)


def nube(capa, rnd, cx, cy, ancho, alto, c_luz, c_medio, c_sombra):
    """Nube hecha de óvalos con base plana: arriba iluminada, abajo en sombra."""
    n = max(3, int(ancho / 18))
    bolas = []
    for i in range(n):
        x = cx - ancho / 2 + (i + 0.5) * ancho / n + rnd.uniform(-4, 4)
        r = alto * rnd.uniform(0.45, 0.85) * (1 - abs(i - (n - 1) / 2) / n)
        bolas.append((x, cy - r * 0.4, r))
    for x, y, r in bolas: capa.elipse(x - r * 1.3, y - r, x + r * 1.3, cy + alto * 0.25, c_sombra)
    for x, y, r in bolas: capa.elipse(x - r * 1.2, y - r, x + r * 1.1, cy + alto * 0.05, c_medio)
    for x, y, r in bolas: capa.elipse(x - r * 1.0, y - r, x + r * 0.7, y + r * 0.3, c_luz)


def edificio(capa, x, ancho, techo, piso, c_muro, c_borde, ventanas=None, rnd=None, roto=False):
    """Edificio rectangular con ventanas en rejilla de 8 px (así se repiten los tiles)."""
    pts = [(x, piso), (x, techo), (x + ancho, techo), (x + ancho, piso)]
    if roto and rnd is not None:
        a = rnd.randint(4, 16)
        pts = [(x, piso), (x, techo + a), (x + ancho * 0.3, techo), (x + ancho * 0.55, techo + a * 1.5),
               (x + ancho * 0.75, techo + 2), (x + ancho, techo + a // 2), (x + ancho, piso)]
    capa.poly(pts, c_muro)
    capa.linea([(x, piso), (x, techo + (8 if roto else 0))], c_borde)
    if ventanas and rnd is not None:
        x0 = (int(x) + 7) // 8 * 8 + 2
        for wy in range((int(techo) + 15) // 8 * 8 + 2, int(piso) - 6, 8):
            for wx in range(x0, int(x + ancho) - 5, 8):
                r = rnd.random()
                if r < ventanas[0]:
                    capa.rect(wx, wy, wx + 2, wy + 3, ventanas[1] if r < ventanas[0] * 0.7 else ventanas[2])
