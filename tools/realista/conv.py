"""Convierte imágenes precalculadas (RGB en [0, 1]) a lo que la Genesis puede mostrar:

  1. Paleta: k-medias de los píxeles y cada color se ajusta a los niveles de la Genesis (3 bits por canal).
     15 colores por paleta (el índice 0 queda transparente).
  2. Tramado ordenado (Bayer 4x4): da textura sin romper la repetición de los tiles de 8x8.
  3. Tiles: se quitan repetidos (también volteados) y, si pasan del presupuesto de VRAM, se agrupan por
     parecido (k-medias sobre el tile reducido a 4x4) y cada grupo usa su tile más representativo.
  4. Plano A: cada tile elige la paleta de la sala o la del fondo (la que se parece más): 30 colores.

Lo que devuelve sale de tiles, mapa y paletas reales, así la vista previa es lo que la consola mostrará."""
import numpy as np

LV = np.array([0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]) / 255.0
PESO = np.array([0.55, 1.0, 0.4])           # el ojo distingue más el verde

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 15 / 32


def ajustar(c):
    """Color -> el nivel de la Genesis más cercano por canal."""
    return LV[np.abs(np.asarray(c)[..., None] - LV).argmin(-1)]


def _d2(a, b):
    """Distancia ponderada al cuadrado entre filas de a (n,3) y b (k,3) -> (n,k)."""
    a = a * np.sqrt(PESO); b = b * np.sqrt(PESO)
    return (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T


def paleta(pix, k=15, fijos=(), iters=16, seed=1):
    """k colores de la Genesis para los píxeles pix (n,3). fijos: colores que deben estar (se cuentan en k)."""
    rng = np.random.default_rng(seed)
    pix = pix.reshape(-1, 3)
    if len(pix) > 60000: pix = pix[rng.choice(len(pix), 60000, replace=False)]
    fijos = [np.asarray(f, float) for f in fijos]
    libres = k - len(fijos)
    # k-medias++
    c = [pix[rng.integers(len(pix))]]
    for _ in range(libres - 1):
        d = _d2(pix, np.array(c)).min(1).clip(0)
        c.append(pix[rng.choice(len(pix), p=d / d.sum())])
    c = np.array(c)
    for _ in range(iters):
        todos = np.vstack([np.array(fijos).reshape(-1, 3), c]) if fijos else c
        a = _d2(pix, todos).argmin(1) - len(fijos)
        for j in range(libres):
            m = a == j
            if m.any(): c[j] = pix[m].mean(0)
            else:   # grupo vacío: se va al píxel peor representado
                d = _d2(pix, todos).min(1); c[j] = pix[d.argmax()]
        c = ajustar(c)
    out = [tuple(f) for f in (ajustar(np.array(fijos)) if fijos else [])] + [tuple(x) for x in c]
    # sin repetidos
    vistos, res = set(), []
    for x in out:
        if x not in vistos: vistos.add(x); res.append(x)
    return np.array(res)


def tramar(img, pal, fuerza=0.09, desp=(0, 0)):
    """Índices 1..len(pal) con tramado ordenado. desp: posición del primer píxel en la pantalla (para que la
    trama siga la cuadrícula de 8 aunque la imagen sea un recorte)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    t = BAYER[(yy + desp[1]) % 4, (xx + desp[0]) % 4][..., None]
    v = (img + t * fuerza).reshape(-1, 3)
    return (_d2(v, pal).argmin(1) + 1).reshape(h, w).astype(np.uint8)


def _tiles(idx):
    h, w = idx.shape
    return idx.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 8, 8)


def _de_tiles(t, h, w):
    return t.reshape(h // 8, w // 8, 8, 8).swapaxes(1, 2).reshape(h, w)


def _canon(t):
    """Clave del tile sin importar el volteo."""
    return min(v.tobytes() for v in (t, t[:, ::-1], t[::-1], t[::-1, ::-1]))


def _reducido(t_rgb):
    """Tiles en RGB (n,8,8,3) -> vector de rasgos: promedio 4x4 (lo que se ve de lejos) y algo del detalle."""
    n = len(t_rgb)
    p = t_rgb.reshape(n, 4, 2, 4, 2, 3).mean((2, 4)).reshape(n, -1)
    return np.hstack([p * 1.0, t_rgb.reshape(n, -1) * 0.35])


def reducir(idx, pals, presupuesto, quietos=None, iters=8, seed=3):
    """idx: (h,w) con valor = paleta*16 + color. pals: lista de paletas (cada una (15,3)). Junta tiles parecidos
    hasta que quepan en el presupuesto. quietos: máscara de tiles (filas*cols) que no se tocan.
    Devuelve (idx nuevo, tiles únicos)."""
    h, w = idx.shape
    T = _tiles(idx)
    claves = [_canon(t) for t in T]
    uniq, inv = {}, np.zeros(len(T), int)
    rep = []
    for i, k in enumerate(claves):
        if k not in uniq: uniq[k] = len(rep); rep.append(T[i])
        inv[i] = uniq[k]
    n = len(rep)
    if n <= presupuesto: return idx, n
    rep = np.array(rep)
    lut = np.zeros((16 * len(pals), 3))
    for p, pal in enumerate(pals): lut[p * 16 + 1:p * 16 + 1 + len(pal)] = pal
    X = _reducido(lut[rep])
    uso = np.bincount(inv, minlength=n).astype(float)
    fijo = np.zeros(n, bool)
    if quietos is not None: fijo[inv[quietos.reshape(-1)]] = True
    k = presupuesto - fijo.sum()
    libres = np.where(~fijo)[0]
    Xl, ul = X[libres], uso[libres]
    rng = np.random.default_rng(seed)
    # inicio: los más usados y luego los más lejanos
    c = Xl[np.argsort(-ul)[:k]].copy()
    for _ in range(iters):
        d = (Xl * Xl).sum(1)[:, None] + (c * c).sum(1)[None] - 2 * Xl @ c.T
        a = d.argmin(1)
        for j in range(k):
            m = a == j
            if m.any(): c[j] = (Xl[m] * ul[m, None]).sum(0) / ul[m].sum()
    d = (Xl * Xl).sum(1)[:, None] + (c * c).sum(1)[None] - 2 * Xl @ c.T
    a = d.argmin(1)
    destino = np.arange(n)
    for j in range(k):
        m = np.where(a == j)[0]
        if not len(m): continue
        mejor = m[d[m, j].argmin()]        # el tile real más cercano al centro del grupo
        destino[libres[m]] = libres[mejor]
    nuevo = rep[destino[inv]]
    return _de_tiles(nuevo, h, w), len(set(destino[inv]))


def plano(img, pal, presupuesto, fuerza=0.09, alfa=None, pal_extra=None, quietos=None):
    """img (h,w,3) -> (idx con paleta*16+color, tiles únicos). alfa: máscara de píxeles visibles (el resto queda
    en 0, transparente). pal_extra: segunda paleta que pueden usar los tiles (la del fondo, en el plano A)."""
    pals = [pal] + ([pal_extra] if pal_extra is not None else [])
    cand = [tramar(img, p, fuerza) + 16 * i for i, p in enumerate(pals)]
    if len(pals) > 1:
        h, w = img.shape[:2]
        err = []
        for i, (q, p) in enumerate(zip(cand, pals)):
            lut = np.zeros((16, 3)); lut[1:1 + len(p)] = p
            e = (((lut[q - 16 * i] - img) ** 2) * PESO).sum(-1)
            if alfa is not None: e = e * alfa
            err.append(e.reshape(h // 8, 8, w // 8, 8).sum((1, 3)))
        elige = np.argmin(err, 0)
        sel = np.kron(elige, np.ones((8, 8), int))
        idx = np.where(sel == 0, cand[0], cand[1])
    else:
        idx = cand[0]
    if alfa is not None: idx = np.where(alfa > 0.5, idx, 0)
    idx, n = reducir(idx, pals, presupuesto, quietos=quietos)
    return idx.astype(np.uint8), n


def a_rgb(idx, pals, fondo=None):
    """Imagen de índices -> RGB. Índice 0 de cada paleta: transparente (fondo o negro)."""
    lut = np.zeros((16 * len(pals), 3))
    for p, pal in enumerate(pals): lut[p * 16 + 1:p * 16 + 1 + len(pal)] = pal
    out = lut[idx]
    if fondo is not None: out = np.where((idx % 16 == 0)[..., None], fondo, out)
    return out


def png(rgb):
    return (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)
