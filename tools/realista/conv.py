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


def oklab(rgb):
    """sRGB [0,1] -> OKLab (distancias parecidas a lo que ve el ojo)."""
    c = np.asarray(rgb, float).clip(0, 1)
    l = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(l @ M1.T)
    o = lms @ M2.T
    return o * np.array([1.25, 1.0, 1.0])         # la luminosidad pesa un poco más: conserva el sombreado


def ajustar(c):
    """Color -> el nivel de la Genesis más cercano por canal."""
    return LV[np.abs(np.asarray(c)[..., None] - LV).argmin(-1)]


# cuánto pesa el tinte frente a la luz al elegir color: con más de 1, una pared gris oscila entre dos grises en
# vez de caer en un gris teñido que queda más cerca en luz (las manchas moradas o verdes del concreto)
PESO_CROMA = 1.0
_PC = np.array([1.0, 1.0, 1.0])


def croma(p):
    global PESO_CROMA, _PC
    PESO_CROMA = p; _PC = np.array([1.0, p, p])


def _d2(a, b, lab=True):
    """Distancia al cuadrado (en OKLab) entre filas de a (n,3) y b (k,3) -> (n,k)."""
    if lab:
        a, b = oklab(a), oklab(b)
        if PESO_CROMA != 1: a, b = a * _PC, b * _PC
    return (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2 * a @ b.T


def paleta(pix, k=15, fijos=(), iters=16, seed=1):
    """k colores de la Genesis para los píxeles pix (n,3). fijos: colores que deben estar (se cuentan en k)."""
    rng = np.random.default_rng(seed)
    pix = pix.reshape(-1, 3)
    if len(pix) > 60000: pix = pix[rng.choice(len(pix), 60000, replace=False)]
    fijos = [np.asarray(f, float) for f in fijos]
    if fijos:   # dos fijos que caen en el mismo nivel de la Genesis cuentan una sola vez
        u = []
        for f in ajustar(np.array(fijos)):
            if not any((f == x).all() for x in u): u.append(f)
        fijos = u
    libres = k - len(fijos)
    # k-medias++
    c = [pix[rng.integers(len(pix))]]
    for _ in range(libres - 1):
        d = _d2(pix, np.array(c)).min(1).clip(0)
        tot = d.sum()
        # pocos colores distintos: d puede quedar en cero (o NaN); entonces se toma uno al azar
        c.append(pix[rng.choice(len(pix), p=d / tot)] if np.isfinite(tot) and tot > 0 else pix[rng.integers(len(pix))])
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
    # si dos centros cayeron en el mismo nivel, los huecos se llenan con el píxel peor representado
    for _ in range(4 * k):
        if len(res) >= k: break
        d = _d2(pix, np.array(res)).min(1)
        for i in np.argsort(-d)[:64]:
            x = tuple(ajustar(pix[i][None])[0])
            if x not in vistos: vistos.add(x); res.append(x); break
        else: break
    return np.array(res)


def tramar(img, pal, fuerza=0.09, desp=(0, 0)):
    """Índices 1..len(pal) con tramado ordenado. desp: posición del primer píxel en la pantalla (para que la
    trama siga la cuadrícula de 8 aunque la imagen sea un recorte)."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    t = BAYER[(yy + desp[1]) % 4, (xx + desp[0]) % 4][..., None]
    if isinstance(fuerza, np.ndarray) and fuerza.ndim == 2: fuerza = fuerza[..., None]   # trama por píxel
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
    hueco = (rep == 0)
    if hueco.any():     # los huecos (transparentes) cuentan como rasgo propio: un tile con hueco no se junta con uno lleno
        X = np.hstack([X, hueco.reshape(n, -1).astype(float) * 2.0])
    uso = np.bincount(inv, minlength=n).astype(float)
    fijo = hueco.all((1, 2))     # el tile vacío no se toca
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
    if quietos is not None: nuevo[quietos.reshape(-1)] = T[quietos.reshape(-1)]     # rep pudo guardar su espejo
    if hueco.any():     # donde el original era transparente, sigue siéndolo (el fondo se ve, no un tile ajeno)
        nuevo = np.where(T == 0, 0, nuevo)
        return _de_tiles(nuevo, h, w), len({_canon(t) for t in nuevo})
    return _de_tiles(nuevo, h, w), len(set(destino[inv]))


def reducir_rgb(idx, rgb, pals, presupuesto, quietos=None, fuerza=0.08, iters=10, fija=None):
    """Como reducir(), pero agrupa los tiles por su imagen original y dibuja cada grupo de nuevo: promedio
    del grupo en RGB, tramado con la paleta que mejor le queda. Evita los escalones de copiar un tile vecino."""
    h, w = idx.shape
    T = _tiles(idx)
    R = rgb.reshape(h // 8, 8, w // 8, 8, 3).swapaxes(1, 2).reshape(-1, 8, 8, 3)
    n = len(T)
    FZ = fuerza.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 8, 8) if isinstance(fuerza, np.ndarray) \
        else None     # trama por píxel (solo en degradados): cada grupo usa el promedio de sus tiles
    fijo = (T == 0).all((1, 2))
    if quietos is not None: fijo |= quietos.reshape(-1)
    nfijo = len({_canon(t) for t in T[fijo]})
    k = presupuesto - nfijo
    libres = np.where(~fijo)[0]
    if len({_canon(t) for t in T[libres]}) <= k: return idx, nfijo + len({_canon(t) for t in T[libres]})
    X = _reducido(R[libres])
    if fija is not None:                    # los de paleta obligada no se juntan con los de otra
        X = np.concatenate([X, (np.eye(len(pals) + 1)[fija.reshape(-1)[libres] + 1] * 30).astype(X.dtype)], 1)
    c = X[np.linspace(0, len(libres) - 1, k).astype(int)].copy()
    for _ in range(iters):
        d = (X * X).sum(1)[:, None] + (c * c).sum(1)[None] - 2 * X @ c.T
        a = d.argmin(1)
        for j in range(k):
            m = a == j
            if m.any(): c[j] = X[m].mean(0)
    nuevo = T.copy()
    for j in range(k):
        m = libres[a == j]
        if not len(m): continue
        media = R[m].mean(0)
        fz = FZ[m].mean(0) if FZ is not None else fuerza
        mejor, me = None, 1e9
        for pi, pal in enumerate(pals):
            q = tramar(media, pal, fz)
            lut = np.zeros((16, 3)); lut[1:1 + len(pal)] = pal
            e = ((oklab(lut[q]) - oklab(media)) ** 2).sum()
            if fija is not None and fija.reshape(-1)[m[0]] not in (-1, pi): e += 1e6
            if e < me: mejor, me = q + 16 * pi, e
        # conserva los huecos (índice 0) del tile más usado del grupo
        nuevo[m] = mejor
        nuevo[m] = np.where(T[m] == 0, 0, nuevo[m])
    out = _de_tiles(nuevo, h, w)
    return out, len({_canon(t) for t in _tiles(out)})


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


def paletas_conjuntas(planos, n=2, k=15, iters=4, fuerza=0.08, seed=2, comun=6, oscuro_gris=True, croma=False, rampa=0):
    """Paletas compartidas por varios planos: cada tile de 8x8 usa la que mejor le queda (así la escena tiene
    n x 15 colores). planos: lista de (img, alfa o None). Devuelve la lista de paletas.
    croma: el grupo inicial separa los tiles casi grises de los de color (escenas grandes de concreto con pocos
    acentos: una paleta se queda con la rampa de grises y la otra con los colores).
    rampa: la primera paleta guarda esa cantidad de grises de la escena (de oscuro a claro, con su tinte azulado
    o cálido), así el concreto no se llena de manchas de los colores de acento."""
    tiles, pes = [], []
    for img, al in planos:
        h, w = img.shape[:2]
        t = img.reshape(h // 8, 8, w // 8, 8, 3).swapaxes(1, 2).reshape(-1, 64, 3)
        if al is not None:
            a = al.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2).reshape(-1, 64)
            keep = a.mean(1) > 0.02
            t, a = t[keep], a[keep]
        else:
            a = np.ones(t.shape[:2])
        tiles.append(t); pes.append(a)
    T = np.vstack(tiles); A = np.vstack(pes)
    L = oklab(T)
    # grupo inicial: k-medias del color medio del tile
    med = (L * A[..., None]).sum(1) / A.sum(1, keepdims=True).clip(1e-6)
    rng = np.random.default_rng(seed)
    c = med[rng.choice(len(med), n, replace=False)]
    for _ in range(8):
        g = ((med[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(n):
            if (g == j).any(): c[j] = med[g == j].mean(0)
    if croma and n == 2:
        cr = (np.sqrt((L[..., 1:] ** 2).sum(-1)) * A).sum(1) / A.sum(1).clip(1e-6)
        g = (cr > np.percentile(cr, 60)).astype(int)
    # núcleo común: los tonos que más ocupan la escena están en todas las paletas, así dos tiles vecinos con
    # paletas distintas no dejan costura en las zonas lisas
    todos = T[A > 0.5]
    nucleo = [tuple(x) for x in paleta(todos, comun - 1, seed=seed + 9)] if comun else []
    # los oscuros del núcleo casi grises: un negro teñido (rojo de humo, por ejemplo) mancha todas las sombras
    if oscuro_gris:
        nucleo = [tuple(np.full(3, max(np.mean(c), 0.08))) if np.mean(c) < 0.18 else c for c in nucleo]
    if comun:   # y el tono más oscuro de la escena, para que ningún hueco negro quede teñido por una paleta
        lum = todos.mean(1)
        osc = todos[lum <= np.percentile(lum, 0.5)].mean(0)
        nucleo.append(tuple(np.full(3, osc.mean()) if oscuro_gris else osc))   # gris, no teñido
    grises = []
    if rampa:
        Lt = oklab(todos)
        crt = np.sqrt((Lt[:, 1:] ** 2).sum(-1))
        neu = todos[crt < np.percentile(crt, 50)]
        ln = oklab(neu)[:, 0]
        for q in np.linspace(3, 97, rampa):
            v = np.percentile(ln, q)
            grises.append(tuple(neu[np.abs(ln - v) <= np.abs(ln - v).min() + 0.02].mean(0)))
    pals = None
    for it in range(iters):
        pals = []
        for j in range(n):
            pix = T[g == j][A[g == j] > 0.5]
            if len(pix) < k: pix = T.reshape(-1, 3)
            fj = (nucleo + grises)[:k - 2] if j == 0 else nucleo
            pals.append(paleta(pix, k, fijos=fj, seed=seed + j))
        err = []
        for p in pals:
            q = _d2(T.reshape(-1, 3), p).min(1).reshape(T.shape[:2])
            err.append((q * A).sum(1))
        g = np.argmin(err, 0)
    return pals


def plano_multi(img, pals, presupuesto, fuerza=0.08, alfa=None, quietos=None, fija=None):
    """Como plano(), pero cada tile elige entre todas las paletas. fija: la paleta obligada de cada tile (-1: que elija)."""
    h, w = img.shape[:2]
    cand, err = [], []
    for i, p in enumerate(pals):
        q = tramar(img, p, fuerza)
        lut = np.zeros((16, 3)); lut[1:1 + len(p)] = p
        e = ((oklab(lut[q]) - oklab(img)) ** 2).sum(-1)
        if alfa is not None: e = e * alfa
        cand.append(q + 16 * i); err.append(e.reshape(h // 8, 8, w // 8, 8).sum((1, 3)))
    # cada tile elige paleta mirando también a sus vecinos: así no salen parches de un color junto a otro
    errs = np.array(err)
    if fija is not None:
        for i in range(len(pals)): errs[i] += np.where((fija >= 0) & (fija != i), 1e3, 0)
    pad = np.pad(errs, ((0, 0), (1, 1), (1, 1)), mode="edge")
    veci = sum(pad[:, 1 + dy:pad.shape[1] - 1 + dy, 1 + dx:pad.shape[2] - 1 + dx]
               for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    elige = np.argmin(errs + 0.6 * veci / 9, 0)
    if fija is not None: elige = np.where(fija >= 0, fija, elige)
    sel = np.kron(elige, np.ones((8, 8), int))
    idx = np.choose(sel, cand)
    if alfa is not None: idx = np.where(alfa > 0.5, idx, 0)
    idx, nt = reducir_rgb(idx, img, pals, presupuesto, quietos=quietos, fuerza=fuerza, fija=fija)
    if nt > presupuesto: idx, nt = reducir(idx, pals, presupuesto, quietos=quietos)
    return idx.astype(np.uint8), nt
