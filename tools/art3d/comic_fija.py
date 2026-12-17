"""Convierte las pasadas de `comic.py` en una pantalla de Genesis en sombreado tipo cómic.

cfg (diccionario):
- paletas: {clave: (paleta_hw, colores_arriba, colores_abajo)}; colores en niveles 0..7, 16 entradas (la 0 no se usa).
  Si arriba y abajo son distintos, la interrupción horizontal cambia esa paleta en la fila `franja`.
- rampas: {clase: [(clave, índice), ...]} de oscuro a claro, o (rampa_arriba, rampa_abajo).
- franja: fila (múltiplo de 8) del cambio de paleta.
- lineal: clases cuyo tono sale de la luz directa (cielo en franjas), no relativo.
- sin_contorno: clases que no llevan contorno.
- halo: {clase: (clave, índice, clases_donde_se_pinta)}: brillo de 1 píxel alrededor (neón, rayo).
- contorno: (clave, índice) del color de contorno.
- peso: {clave: peso} al elegir la paleta de cada tile (más peso = gana aunque tenga menos píxeles).
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import conv

W, H = 320, 224
UMBRALES = {1: [], 2: [0.72], 3: [0.55, 0.86], 4: [0.42, 0.66, 0.9], 5: [0.35, 0.55, 0.75, 0.95],
            6: [0.3, 0.45, 0.6, 0.75, 0.9]}


def leer(d, n):
    a = np.asarray(Image.open(os.path.join(d, n + ".png"))).astype(float)
    return a / (65535.0 if a.max() > 255 else 255.0)


def pasadas(d):
    nombres = {}
    for ln in open(os.path.join(d, "clases.txt")):
        k, n, t = ln.split(); nombres[int(k)] = n
    cl = np.rint(leer(d, "clase")[..., 0] * 255 / 4).astype(int)
    return nombres, cl, leer(d, "prof")[..., 0] * 128.0, leer(d, "normal")[..., :3] * 2 - 1, leer(d, "luz")[..., :3].mean(-1)


def _ks(nombres, conj): return [k for k, n in nombres.items() if n in conj]


def contorno(nombres, cl, prof, nrm, sin_contorno):
    sin = np.isin(cl, _ks(nombres, sin_contorno))
    o = np.zeros(cl.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        q_cl = np.roll(cl, (-dy, -dx), (0, 1)); q_pr = np.roll(prof, (-dy, -dx), (0, 1))
        q_n = np.roll(nrm, (-dy, -dx), (0, 1)); q_sin = np.roll(sin, (-dy, -dx), (0, 1))
        dprof = q_pr - prof
        cerca = np.abs(dprof) <= 0.12
        o |= (dprof > 0.12) | (cerca & (cl != q_cl) & (cl > q_cl) & ~q_sin) | \
             (cerca & (cl == q_cl) & ((nrm * q_n).sum(-1) < 0.75) & (dprof >= 0))
    o &= ~sin
    o[:, [0, -1]] = False; o[[0, -1], :] = False
    return o


def pintar(cfg, nombres, cl, prof, nrm, luz):
    franja = cfg["franja"]
    pal = np.full(cl.shape, "?", dtype="<U8"); idx = np.ones(cl.shape, int)
    arriba = np.arange(H)[:, None] < franja
    luz_c = luz.copy()
    for k in nombres:
        m = cl == k
        if m.any():
            x = np.pad(np.where(m, luz, np.nan), 1, mode="edge")
            with np.errstate(all="ignore"):
                import warnings; warnings.simplefilter("ignore")
                med = np.nanmedian(np.stack([x[dy:dy + H, dx:dx + W] for dy in range(3) for dx in range(3)]), 0)
            luz_c[m] = np.where(np.isnan(med[m]), luz[m], med[m])
    for k, n in nombres.items():
        m = cl == k
        if not m.any(): continue
        rp = cfg["rampas"].get(n)
        if rp is None: raise KeyError("falta la rampa de la clase " + n)
        for zona, rr in ((arriba, rp[0] if isinstance(rp, tuple) else rp), (~arriba, rp[1] if isinstance(rp, tuple) else rp)):
            mm = m & zona
            if not mm.any(): continue
            if n in cfg.get("lineal", ()):
                tono = (np.clip(luz, 0, 0.999) * len(rr)).astype(int)
            else:
                ref = max(np.percentile(luz_c[m], 80), 0.05)
                tono = np.digitize(luz_c / ref, UMBRALES[len(rr)])
            for j, (p, i) in enumerate(rr):
                s = mm & (tono == j)
                pal[s] = p; idx[s] = i
    for n, (p, i, donde) in cfg.get("halo", {}).items():
        m = np.isin(cl, _ks(nombres, {n}))
        if not m.any(): continue
        h = np.zeros_like(m)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                h |= np.roll(m, (dy, dx), (0, 1))
        h &= ~m & np.isin(cl, _ks(nombres, set(donde)))
        pal[h] = p; idx[h] = i
    o = contorno(nombres, cl, prof, nrm, cfg.get("sin_contorno", set()))
    p, i = cfg["contorno"]
    pal[o] = p; idx[o] = i
    return pal, idx


def _colores(cfg, clave, arriba):
    hw, top, bot = cfg["paletas"][clave]
    return np.array(top if arriba else bot, float)


def a_tiles(cfg, pal, idx, fijas=None):
    """Una paleta por tile (la de más píxeles, con peso); los píxeles de otra paleta pasan al color más parecido.
    fijas: máscara de tiles (H/8 x W/8) -> clave obligada (o None)."""
    out = np.zeros(idx.shape, int)
    claves = list(cfg["paletas"])
    peso = cfg.get("peso", {})
    for ty in range(H // 8):
        arriba = ty * 8 < cfg["franja"]
        for tx in range(W // 8):
            sl = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            p, i = pal[sl], idx[sl]
            cuenta = {c: (p == c).sum() * peso.get(c, 1.0) for c in claves}
            elegida = max(cuenta, key=cuenta.get)
            dest = _colores(cfg, elegida, arriba)
            col = np.zeros(p.shape + (3,))
            for c in claves:
                sel = p == c
                if sel.any(): col[sel] = _colores(cfg, c, arriba)[i[sel]]
            d = ((col[..., None, :] - dest[None, None, 1:]) ** 2).sum(-1)
            out[sl] = d.argmin(-1) + 1 + 16 * cfg["paletas"][elegida][0]
    return out


def a_rgb(cfg, g):
    rgb = np.zeros(g.shape + (3,))
    arriba = np.arange(H)[:, None] < cfg["franja"]
    for c, (hw, top, bot) in cfg["paletas"].items():
        for zona, cols in ((arriba, top), (~arriba, bot)):
            sel = zona & (g // 16 == hw)
            rgb[sel] = np.array(cols, float)[g[sel] % 16] / 7.0
    return rgb


def contar_tiles(g, ocultos=None, mascara=None):
    """Tiles distintos (por dibujo, sin importar la paleta, con espejos). mascara: solo tiles donde es True."""
    vistos = set()
    for ty in range(H // 8):
        for tx in range(W // 8):
            if ocultos is not None and ocultos[ty, tx]: continue
            if mascara is not None and not mascara[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].any(): continue
            vistos.add(conv._canon(g[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] % 16))
    return len(vistos)


def colores_usados(cfg, g):
    arriba = np.arange(H)[:, None] < cfg["franja"]
    return len({(v // 16, v % 16, bool(a) if cfg["paletas"][[c for c, x in cfg["paletas"].items() if x[0] == v // 16][0]][1] !=
                 cfg["paletas"][[c for c, x in cfg["paletas"].items() if x[0] == v // 16][0]][2] else True)
                for v, a in zip(g.ravel(), np.broadcast_to(arriba, g.shape).ravel())})
