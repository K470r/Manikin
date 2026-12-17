"""Pasa un cuadro de la intro (RGB en [0,1]) a lo que la Genesis muestra de verdad, a pantalla completa.

- Cada tile de 8x8 usa una de las 4 paletas (15 colores + transparente). Las paletas salen de agrupar los tiles por
  color (k-medias sobre el promedio OKLab del tile) y luego se reasignan los tiles a la paleta que menos error deja,
  tres vueltas.
- PAL3 guarda 2 colores fijos para las letras del texto (blanco frío y cian), que van en el plano de ventana.
- Tramado ordenado suave, solo donde hay degradado (en los bordes duros no se trama).
- Devuelve la vista previa (lo que mostraría la consola), los índices, las paletas y la cuenta de tiles únicos.

Uso como biblioteca: a_genesis(img) -> dict(prev, idx, pals, tiles)
"""
import os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import conv

conv.croma(2.5)   # el tinte pesa más: lo casi negro no se vuelve rojo oscuro
_TODOS = np.array(np.meshgrid(conv.LV, conv.LV, conv.LV, indexing="ij")).reshape(3, -1).T


def _ajustar_lab(c):
    """Color -> el color de la Genesis más parecido a la vista (OKLab con el tinte pesado), no canal por canal:
    redondear cada canal por separado vuelve teal un azul grisáceo oscuro."""
    c = np.asarray(c, float)
    forma = c.shape
    d = conv._d2(c.reshape(-1, 3), _TODOS)
    return _TODOS[d.argmin(1)].reshape(forma)


conv.ajustar = _ajustar_lab
TEXTO = [(1.0, 1.0, 1.0), (0.43, 0.86, 1.0)]


def _tiles(a):
    h, w = a.shape[:2]
    return a.reshape(h // 8, 8, w // 8, 8, -1).transpose(0, 2, 1, 3, 4).reshape(-1, 64, a.shape[-1])


def _de_tiles(t, h, w):
    return t.reshape(h // 8, w // 8, 8, 8, -1).transpose(0, 2, 1, 3, 4).reshape(h, w, -1)


def _kmedias(x, k, iters=20, seed=0):
    rng = np.random.default_rng(seed)
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(iters):
        a = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (a == j).any(): c[j] = x[a == j].mean(0)
    return a


def _err_tile(t_rgb, pal):
    """Error de cada tile (n,64,3) con la paleta pal (15,3): suma del mínimo por píxel."""
    n = len(t_rgb)
    d = conv._d2(t_rgb.reshape(-1, 3), pal).min(1)
    return d.reshape(n, 64).sum(1)


def a_genesis(img, n_pal=4, texto=True, fuerza=0.06, vueltas=8, fijos=None, negro=0.035, intentos=4):
    h, w = img.shape[:2]
    assert h % 8 == 0 and w % 8 == 0
    img = np.clip(img, 0, 1)
    # lo casi negro (brillos muy tenues) se vuelve negro: en la Genesis el primer nivel ya es 14 %, y un velo de
    # 3 % se ve como un rectángulo de color plano
    lum = img.max(-1, keepdims=True)
    sat = lum - img.min(-1, keepdims=True)
    umbral = np.where(sat < 0.03, negro * 1.8, negro)     # lo gris muy oscuro (polvo, halo de estrellas) va a negro
    img = img * np.clip((lum - umbral) / 0.05, 0, 1)
    t = _tiles(img)
    lab = conv.oklab(t.reshape(-1, 3)).reshape(t.shape)
    # agrupar por tinte (a, b) más que por luz: cada paleta cubre de oscuro a claro una familia de color
    w_lab = np.array([0.35, 1.6, 1.6])
    rasgo = np.concatenate([lab.mean(1) * w_lab, lab.std(1) * 0.4], 1)
    fijos = fijos or {}

    def armar(asig, semilla):
        pals = []
        for p in range(n_pal):
            f = [(0.0, 0.0, 0.0)] + list(fijos.get(p, ()))
            if texto and p == n_pal - 1: f += TEXTO
            pix = t[asig == p].reshape(-1, 3)
            if len(pix) < 64: pix = t.reshape(-1, 3)
            pals.append(conv.paleta(pix, 15, fijos=f, seed=semilla + p))
        return pals

    mejor = None
    for intento in range(intentos):
        asig = _kmedias(rasgo, n_pal, seed=intento)
        for v in range(vueltas):
            pals = armar(asig, 7 * v + 101 * intento)
            err = np.stack([_err_tile(t, pal) for pal in pals], 1)
            nueva = err.argmin(1)
            total = err.min(1).sum()
            if mejor is None or total < mejor[0]: mejor = (total, pals, nueva.copy())
            if (nueva == asig).all(): break
            asig = nueva
    _, pals, asig = mejor
    # trama solo en degradados: donde el tile no tiene bordes fuertes
    g = conv.oklab(img)[..., 0]
    gy = np.abs(np.diff(g, axis=0, prepend=g[:1])); gx = np.abs(np.diff(g, axis=1, prepend=g[:, :1]))
    borde = np.maximum(gx, gy)
    tr = np.where(borde > 0.08, 0.0, fuerza) * np.clip(g / 0.45, 0.15, 1)   # poca trama en lo oscuro
    idx = np.zeros((h, w), np.uint8)
    prev = np.zeros_like(img)
    mapa = asig.reshape(h // 8, w // 8)
    for ty in range(h // 8):
        for tx in range(w // 8):
            p = mapa[ty, tx]
            ys, xs = slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8)
            i = conv.tramar(img[ys, xs], pals[p], fuerza=tr[ys, xs], desp=(tx * 8, ty * 8))
            idx[ys, xs] = p * 16 + i
            prev[ys, xs] = pals[p][i - 1]
    # tiles únicos (con volteos)
    tt = _tiles(idx[..., None])[..., 0].reshape(-1, 8, 8) & 15
    claves = set()
    for x in tt:
        claves.add(min(x.tobytes(), x[:, ::-1].tobytes(), x[::-1].tobytes(), x[::-1, ::-1].tobytes()))
    return dict(prev=prev, idx=idx, pals=pals, tiles=len(claves), mapa=mapa)


def guardar(ruta, rgb, escala=1):
    from PIL import Image
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8))
    if escala != 1: im = im.resize((im.width * escala, im.height * escala), Image.NEAREST)
    im.save(ruta)


def cargar(ruta):
    from PIL import Image
    return np.asarray(Image.open(ruta).convert("RGB"), float) / 255.0


def reducir(img, w, h):
    """Reduce con área (promedio) a w x h, en luz lineal para que los brillos no se apaguen."""
    from PIL import Image
    lin = np.where(img <= 0.04045, img / 12.92, ((img + 0.055) / 1.055) ** 2.4)
    canales = [np.asarray(Image.fromarray(lin[..., c].astype(np.float32), "F").resize((w, h), Image.BOX))
               for c in range(3)]
    lin = np.stack(canales, -1).clip(0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
