"""Sombreado 2,5D para rocas y formas orgánicas: cada capa es una máscara con un mapa de alturas; la normal sale
del gradiente de la altura, con luz direccional y luces puntuales (en 3D, sobre la superficie), oclusión por
cavidad y brillo húmedo. Sirve para cuevas, roca, raíces y escombro donde las cajas del trazador no alcanzan."""
import numpy as np
import ruido


def normal(alto):
    gy, gx = np.gradient(alto)
    n = np.stack([-gx, gy, np.ones_like(alto)], -1)       # y de la imagen crece hacia abajo; y del mundo arriba
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def domo(mascara, r=6, pasos=3, alto=1.0):
    """Altura redondeada dentro de la máscara (como una piedra): desenfoque de la máscara."""
    m = mascara.astype(float)
    h = ruido.suave(m, r, pasos)
    return np.sqrt(h.clip(0, 1)) * alto * m


def sombrear(alto, albedo, luz=(-0.5, 0.6, 0.65), luz_col=(1, 1, 1), amb=(0.1, 0.1, 0.12), puntuales=(),
             brillo=0.0, dureza=24, cavidad=(5, 1.2)):
    """alto (h,w) en px, albedo (h,w,3). puntuales: lista de ((x, y, z), color, radio) en px de la imagen
    (y hacia abajo, z hacia la cámara sobre la superficie)."""
    h, w = alto.shape
    n = normal(alto)
    L = np.asarray(luz, float); L = L / np.linalg.norm(L)
    ilu = np.asarray(amb, float)[None, None] * np.ones((h, w, 1))
    # cavidad: lo hundido respecto al entorno recibe menos luz ambiente y directa
    r, k = cavidad
    cav = (alto - ruido.suave(alto, r, 2))
    oc = np.clip(1 + cav * k * 0.25, 0.25, 1.15)[..., None]
    ndl = (n * L).sum(-1).clip(0)[..., None]
    ilu = ilu * oc + np.asarray(luz_col)[None, None] * ndl * oc
    esp = np.zeros((h, w, 3))
    if brillo:
        hv = L + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv)
        esp += np.asarray(luz_col) * (((n * hv).sum(-1).clip(0) ** dureza) * brillo)[..., None]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    for (px, py, pz), col, rad in puntuales:
        d = np.stack([px - xx, -(py - yy), pz - alto], -1)
        dist = np.linalg.norm(d, axis=-1)
        l = d / dist[..., None]
        at = 1 / (1 + (dist / rad) ** 2)
        nd = (n * l).sum(-1).clip(0)
        ilu += np.asarray(col)[None, None] * (nd * at)[..., None] * oc
        if brillo:
            hv = l + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv, axis=-1, keepdims=True)
            esp += np.asarray(col)[None, None] * (((n * hv).sum(-1).clip(0) ** dureza) * brillo * at)[..., None]
    return albedo * ilu + esp


def halo(img, mascara, color, r=10, fuerza=1.0):
    """Resplandor aditivo alrededor de lo que brilla."""
    g = ruido.suave(mascara.astype(float), r, 3)
    return img + np.asarray(color)[None, None] * g[..., None] * fuerza
