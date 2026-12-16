"""Ruido para texturas y formas (todo en numpy): ruido de valor suave, fbm, ruido de celdas (Worley) y
desenfoque rápido. Todo es determinista con una semilla."""
import numpy as np

M32 = np.uint64(0xFFFFFFFF)


def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = h.astype(np.uint64)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & M32
    h = h ^ (h >> np.uint64(16))
    return (h & np.uint64(0xFFFF)).astype(np.float64) / 65535.0


def valor(x, y, seed=0):
    """Ruido de valor en [0, 1], interpolación quíntica."""
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = _hash(ix, iy, seed); b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed); d = _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x, y, oct=5, seed=0, lac=2.0, gan=0.5):
    """Suma de octavas en [0, 1] aprox."""
    s, a, n = 0.0, 1.0, 0.0
    for o in range(oct):
        s = s + a * valor(x, y, seed + o * 31)
        n += a
        x = x * lac + 17.3; y = y * lac - 9.1
        a *= gan
    return s / n


def crestas(x, y, oct=5, seed=0):
    """Ruido de crestas (vetas de mármol, grietas): 1 en las crestas."""
    s, a, n = 0.0, 1.0, 0.0
    for o in range(oct):
        v = 1 - np.abs(valor(x, y, seed + o * 13) * 2 - 1)
        s = s + a * v * v
        n += a
        x = x * 2.03 + 5.1; y = y * 2.03 + 1.7
        a *= 0.5
    return s / n


def celdas(x, y, seed=0):
    """Ruido de celdas: distancia al punto más cercano (F1) y al segundo (F2)."""
    ix, iy = np.floor(x), np.floor(y)
    f1 = np.full(x.shape, 9.0); f2 = np.full(x.shape, 9.0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = ix + dx, iy + dy
            px = cx + _hash(cx, cy, seed); py = cy + _hash(cx, cy, seed + 7)
            d = np.hypot(x - px, y - py)
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            f1 = np.minimum(f1, d)
    return f1, f2


def caja(img, r):
    """Desenfoque de caja de radio r (separable, con bordes repetidos)."""
    if r <= 0: return img
    def uno(a, eje):
        p = [(0, 0)] * a.ndim; p[eje] = (r + 1, r)
        a = np.pad(a, p, mode="edge")
        c = np.cumsum(a, axis=eje)
        n = a.shape[eje]
        hi = np.take(c, np.arange(2 * r + 1, n), axis=eje)
        lo = np.take(c, np.arange(0, n - 2 * r - 1), axis=eje)
        return (hi - lo) / (2 * r + 1)
    return uno(uno(img, 0), 1)


def suave(img, r, pasos=3):
    """Desenfoque casi gaussiano (varias cajas)."""
    for _ in range(pasos): img = caja(img, r)
    return img
