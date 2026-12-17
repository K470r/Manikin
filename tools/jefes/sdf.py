"""Raymarcher de campos de distancia (SDF) en numpy para jefes y piezas orgánicas: elipsoides, cápsulas, cajas
redondeadas giradas y toros, unidos con mínimo suave. Cámara ortográfica de frente (1 unidad = 1 px), luz principal,
luz de contorno, luces puntuales, brillo especular, oclusión ambiental y sombra suave.

Ejes: x a la derecha, y hacia arriba, z hacia la cámara."""
import numpy as np


def rot(ax, ay=0.0, az=0.0):
    """Matriz de giro (en radianes) alrededor de x, y, z."""
    cx, sx, cy, sy, cz, sz = np.cos(ax), np.sin(ax), np.cos(ay), np.sin(ay), np.cos(az), np.sin(az)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def esfera(c, r):
    c = np.asarray(c, float)
    return lambda p: np.linalg.norm(p - c, axis=1) - r


def elipsoide(c, r, R=None):
    c = np.asarray(c, float); r = np.asarray(r, float)
    Rt = None if R is None else np.asarray(R).T
    def f(p):
        q = p - c
        if Rt is not None: q = q @ Rt.T
        k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return f


def capsula(a, b, r):
    a = np.asarray(a, float); b = np.asarray(b, float); ba = b - a; bb = ba @ ba
    def f(p):
        pa = p - a
        h = np.clip((pa @ ba) / bb, 0, 1)
        return np.linalg.norm(pa - h[:, None] * ba, axis=1) - (r(h) if callable(r) else r)
    return f


def caja(c, medias, redondeo=0.0, R=None):
    c = np.asarray(c, float); b = np.asarray(medias, float) - redondeo
    M = None if R is None else np.asarray(R)
    def f(p):
        q = p - c
        if M is not None: q = q @ M          # al marco local (M ortonormal: q @ M = M^T q)
        q = np.abs(q) - b
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - redondeo
    return f


def toro(c, R_, r, M=None):
    """Toro en el plano xz local (gira con M para ponerlo de frente)."""
    c = np.asarray(c, float)
    def f(p):
        q = p - c
        if M is not None: q = q @ np.asarray(M)
        qx = np.hypot(q[:, 0], q[:, 2]) - R_
        return np.hypot(qx, q[:, 1]) - r
    return f


def union_suave(fs, k):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            e = g(p)
            h = np.clip(0.5 + 0.5 * (e - d) / k, 0, 1)
            d = e * (1 - h) + d * h - k * h * (1 - h)
        return d
    return f


def resta(a, b):
    return lambda p: np.maximum(a(p), -b(p))


def interseccion(a, b):
    return lambda p: np.maximum(a(p), b(p))


class Parte:
    """Una pieza: su campo de distancia y su material. material(p, n) -> (albedo, brillo, dureza, emision)."""
    def __init__(self, nombre, sdf, material):
        self.nombre, self.sdf, self.material = nombre, sdf, material


def mat_liso(rgb, brillo=0.3, dureza=30, emision=None):
    rgb = np.asarray(rgb, float)
    def m(p, n):
        a = np.broadcast_to(rgb, p.shape).copy()
        e = None if emision is None else np.broadcast_to(np.asarray(emision, float), p.shape).copy()
        return a, brillo, dureza, e
    return m


def _escena(partes):
    def f(p):
        ds = np.stack([pt.sdf(p) for pt in partes], 1)
        return ds.min(1), ds.argmin(1)
    return f


def render(partes, w, h, x0=0.0, y0=0.0, ss=2, luz=(-0.5, 0.6, 0.62), luz_col=(1.0, 0.95, 0.9),
           contorno=((0.75, 0.35, -0.55), (0.35, 0.45, 0.7)), puntuales=(), amb=(0.10, 0.09, 0.12),
           pasos=110, zmax=400.0, sombras=True):
    """Devuelve (rgb, alfa, id de la parte) a resolución w x h. y0 es el borde de abajo (y crece hacia arriba)."""
    W, H = w * ss, h * ss
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    px = x0 + (xs + 0.5) / ss; py = y0 + h - (ys + 0.5) / ss
    o = np.stack([px.ravel(), py.ravel(), np.full(W * H, zmax)], 1)
    d = np.array([0, 0, -1.0])
    esc = _escena(partes)
    t = np.zeros(W * H); vivo = np.ones(W * H, bool); hit = np.zeros(W * H, bool)
    idx = np.arange(W * H)
    for _ in range(pasos):
        a = idx[vivo]
        if len(a) == 0: break
        dist, _ = esc(o[a] + t[a, None] * d)
        t[a] += dist * 0.9
        h_ = dist < 0.05
        hit[a[h_]] = True
        vivo[a[h_]] = False
        vivo[a[t[a] > 2 * zmax]] = False
    col = np.zeros((W * H, 3)); pid = np.full(W * H, -1)
    hs = idx[hit]
    if len(hs):
        p = o[hs] + t[hs, None] * d
        _, k = esc(p)
        pid[hs] = k
        e = 0.25
        dx = np.array([e, 0, 0]); dy = np.array([0, e, 0]); dz = np.array([0, 0, e])
        f = lambda q: esc(q)[0]
        n = np.stack([f(p + dx) - f(p - dx), f(p + dy) - f(p - dy), f(p + dz) - f(p - dz)], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True).clip(1e-9)
        # oclusión ambiental (5 muestras por la normal)
        ao = np.zeros(len(p))
        for i in range(1, 6):
            hh = i * 3.0
            ao += (hh - f(p + n * hh)) / (2 ** i)
        ao = np.clip(1 - ao * 0.18, 0.15, 1)
        L = np.asarray(luz, float); L /= np.linalg.norm(L)
        ndl = (n * L).sum(1).clip(0)
        if sombras:
            sh = np.ones(len(p)); tt = np.full(len(p), 1.0)
            for _ in range(28):
                dd = f(p + n * 0.3 + tt[:, None] * L)
                sh = np.minimum(sh, 8 * dd / tt)
                tt += np.clip(dd, 0.6, 10)
            ndl = ndl * np.clip(sh, 0, 1)
        alb = np.zeros((len(p), 3)); br = np.zeros(len(p)); du = np.ones(len(p)); em = np.zeros((len(p), 3))
        for j, pt in enumerate(partes):
            s = k == j
            if not s.any(): continue
            a_, b_, d_, e_ = pt.material(p[s], n[s])
            alb[s] = a_; br[s] = b_; du[s] = d_
            if e_ is not None: em[s] = e_
        ilu = np.asarray(amb)[None] * ao[:, None] + np.asarray(luz_col)[None] * ndl[:, None]
        hv = L + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv)
        esp = np.asarray(luz_col)[None] * (((n * hv).sum(1).clip(0) ** du) * br)[:, None]
        Lc, cc = contorno
        Lc = np.asarray(Lc, float); Lc /= np.linalg.norm(Lc)
        rim = ((n * Lc).sum(1).clip(0) ** 2) * (1 - n[:, 2].clip(0)) ** 1.5
        ilu += np.asarray(cc)[None] * rim[:, None] * 1.4
        for (pp, pc, pr) in puntuales:
            dl = np.asarray(pp, float) - p; dist = np.linalg.norm(dl, axis=1); l = dl / dist[:, None]
            at = 1 / (1 + (dist / pr) ** 2)
            ilu += np.asarray(pc)[None] * ((n * l).sum(1).clip(0) * at)[:, None]
            hv2 = l + np.array([0, 0, 1.0]); hv2 /= np.linalg.norm(hv2, axis=1, keepdims=True)
            esp += np.asarray(pc)[None] * ((((n * hv2).sum(1).clip(0)) ** du) * br * at)[:, None]
        col[hs] = alb * ilu + esp + em
    rgb = col.reshape(H, W, 3).reshape(h, ss, w, ss, 3).mean((1, 3))
    al = hit.reshape(H, W).reshape(h, ss, w, ss).mean((1, 3))
    pid2 = pid.reshape(H, W)[::ss, ::ss]
    return rgb, al, pid2
