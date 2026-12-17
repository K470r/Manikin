"""Ayudas para las imágenes fijas de los jefes en estilo realista (pedido de Edwin, 17 dic: nada de cómic de colores
planos; el nivel de las zonas aprobadas, con el jefe separado del fondo por luz y contraste).

- graduar_fondo: baja el fondo (más oscuro, menos saturado, un poco frío) sin apagar las luces fuertes.
- aura: oscurece el fondo alrededor de la silueta del jefe, como una sombra suave: la silueta se lee al instante.
- contorno: borde oscuro de 1 píxel por fuera de la silueta.
- trama_degradados: cuánto tramado lleva cada píxel. Solo en degradados suaves; nunca sobre formas ni bordes.
- convertir: imagen -> índices de paleta (tramado por píxel) y tiles reducidos a un presupuesto.
"""
import numpy as np
from PIL import Image, ImageFilter
import conv


def lum(img):
    return img @ np.array([0.3, 0.55, 0.15])


def desenfocar(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(float) / 255


def graduar_fondo(img, valor=0.6, sat=0.7, tinte=(0.9, 0.95, 1.1), luces=0.55):
    """valor: cuánto se oscurece; luces: los píxeles muy claros o muy saturados (neones, ventanas) se oscurecen menos."""
    l = lum(img)[..., None]
    gris = img.mean(-1, keepdims=True)
    s = np.clip(img.max(-1) - img.min(-1), 0, 1)[..., None]
    x = gris + (img - gris) * sat
    x = x * np.array(tinte)
    fuerte = np.clip((l - 0.55) / 0.35, 0, 1) * 0.5 + np.clip((s - 0.35) / 0.4, 0, 1) * 0.5
    f = valor + (1 - valor) * fuerte * luces
    return np.clip(x * f, 0, 1)


def aura(fondo, alfa, radio=10, fuerza=0.55):
    """Sombra suave del jefe sobre el fondo."""
    a = desenfocar(alfa, radio)
    return fondo * (1 - fuerza * a)[..., None]


def anillo(alfa, grosor=1):
    """Píxeles fuera de la silueta pegados a ella."""
    m = alfa > 0.5
    g = m.copy()
    for _ in range(grosor):
        p = np.pad(g, 1)
        g = g | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return g & ~m


def trama_degradados(img, base=0.07, umbral=0.10):
    """Tramado por píxel: base en zonas lisas, 0 donde hay un borde o una forma (rango de luz en 3x3 alto)."""
    l = lum(img)
    p = np.pad(l, 1, mode="edge")
    vec = np.stack([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)])
    rango = vec.max(0) - vec.min(0)
    return base * np.clip(1 - rango / umbral, 0, 1)


def convertir(img, pals, presupuesto, alfa=None, base=0.07, umbral=0.10):
    fz = trama_degradados(img, base, umbral)
    return conv.plano_multi(img, pals, presupuesto, fz, alfa=None if alfa is None else alfa.astype(float))


def tiles_distintos(idx, mascara=None):
    T = conv._tiles(idx)
    if mascara is not None:
        M = conv._tiles(mascara.astype(np.uint8)).reshape(len(T), -1).any(1)
        T = T[M]
    return len({conv._canon(t) for t in T if t.any()})


def borde(rgb, alfa, direccion, color, grosor=2, fuerza=0.9):
    """Luz de borde en 2D: ilumina la franja de la silueta que mira hacia `direccion` (dx, dy)."""
    m = alfa > 0.5
    dx, dy = direccion
    salida = np.zeros(m.shape)
    for k in range(1, grosor + 1):
        sh = np.zeros_like(m)
        ys, xs = slice(max(0, -dy * k), m.shape[0] - max(0, dy * k)), slice(max(0, -dx * k), m.shape[1] - max(0, dx * k))
        yd, xd = slice(max(0, dy * k), m.shape[0] - max(0, -dy * k)), slice(max(0, dx * k), m.shape[1] - max(0, -dx * k))
        sh[ys, xs] = m[yd, xd]                         # sh[y,x] = m[y+dy*k, x+dx*k]: el vecino hacia la luz
        salida = np.maximum(salida, (m & ~sh) * (1.0 - (k - 1) / grosor))
    l = lum(rgb)[..., None]
    return np.clip(rgb + salida[..., None] * np.array(color) * fuerza * (0.5 + l), 0, 1)
