"""Trazador de rayos en numpy para precalcular escenarios: cajas alineadas a los ejes (y cilindros verticales),
materiales con textura de ruido y relieve, luz direccional y puntual con sombras, oclusión ambiental, un rebote de
reflejo en pisos pulidos, niebla por distancia y cielo procedural.

Ejes: x a la derecha, y hacia arriba, z hacia la cámara. Unidades: 1 = 1 píxel de pantalla en el plano z = 0
para la cámara 'frontal' (así el plano A se dibuja a escala de tiles)."""
import numpy as np
import ruido

EPS = 1e-3


def norm(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True).clip(1e-9)


DIRS_AO = norm(np.array([[0.2, 0.7, 0.7], [-0.8, 0.3, 0.5], [0.8, 0.2, 0.5], [0.0, -0.6, 0.8], [-0.4, 0.9, 0.2],
                         [0.5, -0.4, 0.4]]))


class Caja:
    def __init__(self, a, b, mat):
        self.a = np.asarray(a, float); self.b = np.asarray(b, float); self.mat = mat


class Cilindro:
    """Cilindro vertical (eje y): centro (x, z), radio, y0..y1."""
    def __init__(self, cx, cz, r, y0, y1, mat):
        self.cx, self.cz, self.r, self.y0, self.y1, self.mat = cx, cz, r, y0, y1, mat


def _caja(o, d, c):
    inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
    t1 = (c.a - o) * inv; t2 = (c.b - o) * inv
    tl = np.minimum(t1, t2); th = np.maximum(t1, t2)
    tn = tl.max(1); tf = th.min(1)
    hit = (tf >= np.maximum(tn, EPS)) & (tn > EPS)
    eje = tl.argmax(1)
    n = np.zeros_like(o)
    n[np.arange(len(o)), eje] = -np.sign(d[np.arange(len(o)), eje])
    return np.where(hit, tn, np.inf), n


def _cil(o, d, c):
    ox, oz = o[:, 0] - c.cx, o[:, 2] - c.cz
    dx, dz = d[:, 0], d[:, 2]
    A = dx * dx + dz * dz; B = 2 * (ox * dx + oz * dz); C = ox * ox + oz * oz - c.r * c.r
    disc = B * B - 4 * A * C
    ok = (disc > 0) & (A > 1e-12)
    sq = np.sqrt(np.where(ok, disc, 0))
    t = (-B - sq) / np.where(A > 1e-12, 2 * A, 1)
    y = o[:, 1] + t * d[:, 1]
    hit = ok & (t > EPS) & (y >= c.y0) & (y <= c.y1)
    p = o + t[:, None] * d
    n = np.zeros_like(o); n[:, 0] = (p[:, 0] - c.cx) / c.r; n[:, 2] = (p[:, 2] - c.cz) / c.r
    # tapa de arriba
    tt = (c.y1 - o[:, 1]) / np.where(np.abs(d[:, 1]) < 1e-12, 1e-12, d[:, 1])
    pt = o + tt[:, None] * d
    top = (tt > EPS) & ((pt[:, 0] - c.cx) ** 2 + (pt[:, 2] - c.cz) ** 2 <= c.r * c.r) & (d[:, 1] < 0)
    tc = np.where(hit, t, np.inf)
    usa_top = top & (tt < tc)
    tc = np.where(usa_top, tt, tc)
    n[usa_top] = (0, 1, 0)
    return tc, n


def _limites(c):
    if isinstance(c, Caja): return c.a, c.b
    return np.array([c.cx - c.r, c.y0, c.cz - c.r]), np.array([c.cx + c.r, c.y1, c.cz + c.r])


class _Grupo:
    """Caja que envuelve varios objetos: un rayo que no la toca no prueba ninguno de ellos."""
    def __init__(self, idx, objs):
        self.idx = idx
        lim = [_limites(objs[i]) for i in idx]
        self.a = np.min([l[0] for l in lim], 0) - 0.01
        self.b = np.max([l[1] for l in lim], 0) + 0.01


_grupos = {}


def grupos(objs, n=10):
    k = id(objs)
    if k in _grupos and _grupos[k][0] == len(objs): return _grupos[k][1]
    grandes = [i for i, c in enumerate(objs) if np.prod(np.maximum(_limites(c)[1] - _limites(c)[0], 1)) > 4e6]
    resto = [i for i in range(len(objs)) if i not in grandes]
    centro = lambda i: (_limites(objs[i])[0] + _limites(objs[i])[1]) / 2
    resto.sort(key=lambda i: (centro(i)[0], centro(i)[1]))
    gs = [_Grupo([i], objs) for i in grandes] + [_Grupo(resto[j:j + n], objs) for j in range(0, len(resto), n)]
    _grupos[k] = (len(objs), gs)
    return gs


def _prueba(o, d, c):
    return _caja(o, d, c) if isinstance(c, Caja) else _cil(o, d, c)


def _toca(o, d, g, hasta):
    inv = 1.0 / np.where(np.abs(d) < 1e-12, 1e-12, d)
    t1 = (g.a - o) * inv; t2 = (g.b - o) * inv
    tn = np.minimum(t1, t2).max(1); tf = np.maximum(t1, t2).min(1)
    return (tf >= np.maximum(tn, 0)) & (tn < hasta)


def intersecar(o, d, objs):
    t = np.full(len(o), np.inf); n = np.zeros_like(o); k = np.full(len(o), -1)
    for g in grupos(objs):
        sel = np.nonzero(_toca(o, d, g, t))[0]
        if not len(sel): continue
        os_, ds = o[sel], d[sel]
        for i in g.idx:
            ti, ni = _prueba(os_, ds, objs[i])
            m = ti < t[sel]
            if m.any():
                s2 = sel[m]; t[s2] = ti[m]; n[s2] = ni[m]; k[s2] = i
    return t, n, k


def ocluido(o, d, dist, objs):
    """True donde algo corta el rayo antes de dist."""
    oc = np.zeros(len(o), bool)
    for g in grupos(objs):
        sel = np.nonzero(~oc & _toca(o, d, g, dist))[0]
        if not len(sel): continue
        for i in g.idx:
            ti, _ = _prueba(o[sel], d[sel], objs[i])
            oc[sel[ti < dist[sel]]] = True
    return oc


def uv(p, n):
    """Coordenadas de textura en la cara (2 ejes del plano de la cara)."""
    ax = np.abs(n).argmax(1)
    u = np.where(ax == 0, p[:, 2], p[:, 0])
    v = np.where(ax == 1, p[:, 2], p[:, 1])
    return u, v


class Material:
    """color(p, n, u, v) -> albedo (m,3); relieve(u, v) -> alto (para la normal); brillo, reflejo, emisión."""
    def __init__(self, color, relieve=None, escala_relieve=1.0, brillo=0.0, dureza=20, reflejo=0.0,
                 emision=None):
        self.color, self.relieve, self.er = color, relieve, escala_relieve
        self.brillo, self.dureza, self.reflejo, self.emision = brillo, dureza, reflejo, emision


def liso(rgb):
    rgb = np.asarray(rgb, float)
    return lambda p, n, u, v: np.broadcast_to(rgb, (len(p), 3)).copy()


class Luz:
    """corte: distancia a la que la luz llega a cero (sin él, una luz de punto nunca se apaga del todo)."""
    def __init__(self, color, dir=None, pos=None, radio=200.0, sombra=True, corte=None):
        self.corte = corte
        self.color = np.asarray(color, float)
        self.dir = norm(np.asarray(dir, float)) if dir is not None else None
        self.pos = np.asarray(pos, float) if pos is not None else None
        self.radio, self.sombra = radio, sombra


class Escena:
    def __init__(self, objs, luces, ambiente=(0.2, 0.2, 0.25), cielo=None, niebla=None, ao=(0, 30.0),
                 suelo_ao=True, ao_fija=False):
        self.objs, self.luces = objs, luces
        self.amb = np.asarray(ambiente, float)
        self.cielo = cielo or (lambda d: np.zeros((len(d), 3)))
        self.niebla = niebla          # (color, densidad) o None
        self.ao_n, self.ao_l = ao
        self.ao_fija = ao_fija        # las mismas direcciones en todos los puntos: lo que se repite sale idéntico

    def _normal_relieve(self, mat, n, u, v):
        if mat.relieve is None: return n
        e = 0.5
        h0 = mat.relieve(u, v); hu = mat.relieve(u + e, v); hv = mat.relieve(u, v + e)
        du = (hu - h0) / e * mat.er; dv = (hv - h0) / e * mat.er
        ax = np.abs(n).argmax(1)
        # ejes tangentes según la cara (los mismos que uv())
        tu = np.zeros_like(n); tv = np.zeros_like(n)
        tu[ax == 0, 2] = 1; tu[ax != 0, 0] = 1
        tv[ax == 1, 2] = 1; tv[ax != 1, 1] = 1
        return norm(n - du[:, None] * tu - dv[:, None] * tv)

    def sombrear(self, o, d, prof=0):
        t, n0, k = intersecar(o, d, self.objs)
        col = self.cielo(d)
        hit = np.isfinite(t)
        if not hit.any(): return col, t
        p = o[hit] + t[hit, None] * d[hit]
        dh = d[hit]
        res = np.zeros((hit.sum(), 3))
        kk = k[hit]; nn = n0[hit]
        for mi in np.unique(kk):
            sel = kk == mi
            mat = self.objs[mi].mat
            ps, ns = p[sel], nn[sel]
            u, v = uv(ps, ns)
            alb = mat.color(ps, ns, u, v)
            nb = self._normal_relieve(mat, ns, u, v)
            ilu = np.broadcast_to(self.amb, (len(ps), 3)).copy()
            # oclusión ambiental: rayos cortos hacia la semiesfera de la normal
            if self.ao_n:
                rng = np.random.default_rng(int(mi) + 5)
                oc = np.zeros(len(ps))
                for s in range(self.ao_n):
                    r = np.broadcast_to(DIRS_AO[s % len(DIRS_AO)], ps.shape) if self.ao_fija else \
                        norm(rng.normal(size=(len(ps), 3)))
                    r = np.where(((r * ns).sum(1) < 0)[:, None], -r, r)
                    r = norm(r + ns * 0.6)
                    oc += ocluido(ps + ns * 0.05, r, np.full(len(ps), self.ao_l), self.objs)
                ilu *= (1 - 0.75 * oc / self.ao_n)[:, None]
            esp = np.zeros((len(ps), 3))
            for L in self.luces:
                if L.dir is not None:
                    l = np.broadcast_to(-L.dir, ps.shape); dist = np.full(len(ps), 1e9); at = 1.0
                else:
                    dl = L.pos - ps; dist = np.linalg.norm(dl, axis=1); l = dl / dist[:, None]
                    at = (1.0 / (1 + (dist / L.radio) ** 2))[:, None]
                    if L.corte: at = at * ((1 - (dist / L.corte) ** 2).clip(0, 1) ** 2)[:, None]
                ndl = (nb * l).sum(1).clip(0)
                vis = np.ones(len(ps))
                if L.sombra and prof == 0:
                    vis = 1.0 - ocluido(ps + ns * 0.05, l, dist - 0.1, self.objs)
                ilu += L.color * (ndl * vis)[:, None] * at
                if mat.brillo:
                    hv = norm(l - dh[sel])
                    s = (nb * hv).sum(1).clip(0) ** mat.dureza
                    esp += L.color * (s * vis * mat.brillo)[:, None] * at
            c = alb * ilu + esp
            if mat.emision is not None: c = c + mat.emision(ps, ns, u, v)
            if mat.reflejo and prof == 0:
                rd = dh[sel] - 2 * (dh[sel] * nb).sum(1)[:, None] * nb
                rc, _ = self.sombrear(ps + ns * 0.05, norm(rd), prof + 1)
                fr = mat.reflejo * (0.4 + 0.6 * (1 - np.abs((dh[sel] * ns).sum(1))) ** 3)
                c = c * (1 - fr[:, None] * 0.5) + rc * fr[:, None]
            res[sel] = c
        if self.niebla is not None:
            fc, den = self.niebla
            f = np.exp(-t[hit] * den)[:, None]
            res = res * f + np.asarray(fc) * (1 - f)
        col[hit] = res
        return col, t


def camara(w, h, ojo, mira, fov=50.0, ss=2, arriba=(0, 1, 0), desp=(0, 0)):
    """Rayos de una cámara en perspectiva. desp: corrimiento de la imagen (px) para planos más anchos."""
    ojo = np.asarray(ojo, float)
    f = norm(np.asarray(mira, float) - ojo)
    r = norm(np.cross(f, arriba)); u = np.cross(r, f)
    W, H = w * ss, h * ss
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    esc = np.tan(np.radians(fov) / 2) / (W / 2)
    px = (xs + 0.5 - W / 2 + desp[0] * ss) * esc
    py = -(ys + 0.5 - H / 2 + desp[1] * ss) * esc
    d = f + px[..., None] * r + py[..., None] * u
    d = norm(d.reshape(-1, 3))
    o = np.broadcast_to(ojo, d.shape).copy()
    return o, d


def frontal(w, h, x0, y0, ss=2, inclina=0.18, z=2000.0):
    """Cámara casi ortográfica de frente para el plano A: 1 unidad = 1 px; un poco desde arriba (inclina) para
    que se vea la cara de arriba de pisos y repisas. y crece hacia arriba: y0 es el borde de abajo."""
    W, H = w * ss, h * ss
    ys, xs = np.mgrid[0:H, 0:W].astype(float)
    x = x0 + (xs + 0.5) / ss
    y = y0 + h - (ys + 0.5) / ss
    o = np.stack([x, y + inclina * z, np.full_like(x, z)], -1).reshape(-1, 3)
    d = norm(np.broadcast_to(np.array([0, -inclina, -1.0]), o.shape).copy())
    return o, d


def render(esc, o, d, w, h, ss=2, alfa=False):
    col, t = esc.sombrear(o, d)
    img = col.reshape(h * ss, w * ss, 3)
    img = img.reshape(h, ss, w, ss, 3).mean((1, 3))
    if alfa:
        a = np.isfinite(t).reshape(h * ss, w * ss).reshape(h, ss, w, ss).mean((1, 3))
        return img, a
    return img


def tono(img, exp=1.0, gamma=1 / 2.2, contraste=0.0, sat=1.0):
    """Exposición y curva suave (como película) para que las luces fuertes no se quemen de golpe; contraste en S
    y saturación."""
    x = img * exp
    x = x / (1 + x * 0.25)
    x = np.clip(x, 0, 1) ** gamma
    if contraste:
        x = x + contraste * (x - 0.5) * (1 - np.abs(2 * x - 1))     # S suave alrededor de los medios
    if sat != 1.0:
        g = x.mean(-1, keepdims=True)
        x = g + (x - g) * sat
    return np.clip(x, 0, 1)
