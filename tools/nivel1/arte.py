"""Nivel 1: el plano A de cada sala.

plano_a(sala, rapido) -> (rgb, alfa o None, plano B o None), en 0..1.
  rapido: boceto plano a partir de la cuadrícula (para probar el motor sin esperar el trazado).
  si no: la escena trazada con numpy (tools/realista/trazador.py) desde la misma cuadrícula, con los adornos de
  cada sala (tools/nivel1/adornos.py). Cada render se guarda en /tmp/nivel1/<n>.npz."""
import os
import numpy as np

# La caché va a la carpeta del proyecto si existe (dura entre sesiones); la clave es la forma de la sala, así una
# sala que el editor de mundos cambió se vuelve a trazar y las demás no.
CACHE = os.environ.get("MANIKIN_CACHE_ARTE") or (
    "/mnt/project-files/manikin/cache_arte" if os.path.isdir("/mnt/project-files") else "/tmp/nivel1")


def clave(s):
    """Huella de lo que cambia el arte de una sala: tema, cuadrícula, puertas y las cosas que se dibujan."""
    import hashlib
    h = hashlib.sha1()
    h.update(repr((getattr(s, "tema", s.n), s.W, s.H, getattr(s, "oscura", False))).encode())
    h.update("".join("".join(r) for r in s.g).encode())
    for i, p in enumerate(s.puertas()):
        h.update(repr((p["lado"], p["cerrojo"], tuple(int(v) for v in s.hueco(i, p)))).encode())
    h.update(repr(sorted(c for c in s.cosas if c[0] in ("pedestal", "mapa", "terminal", "salida"))).encode())
    return h.hexdigest()[:12]

COLOR = {"#": (0.32, 0.32, 0.34), "=": (0.45, 0.43, 0.40), "-": (0.40, 0.42, 0.46), "x": (0.40, 0.33, 0.25),
         "v": (0.30, 0.45, 0.50), "e": (0.35, 0.36, 0.38), "c": (0.45, 0.15, 0.12), "b": (0.45, 0.10, 0.12),
         "d": (0.42, 0.44, 0.46)}
FONDO = (0.10, 0.10, 0.13)


def boceto(s):
    H, W = s.H * 8, s.W * 8
    img = np.zeros((H, W, 3)); img[:] = FONDO
    y = np.arange(H)[:, None]
    img *= (0.75 + 0.25 * (y / H))[..., None]
    for r in range(s.H):
        for c in range(s.W):
            ch = s.g[r, c]
            if ch == ".": continue
            col = np.array(COLOR.get(ch, (0.5, 0.5, 0.5)))
            t = np.ones((8, 8, 3)) * col
            if r == 0 or s.g[r - 1, c] == ".": t[:2] *= 1.45
            if r + 1 == s.H or s.g[r + 1, c] == ".": t[6:] *= 0.6
            img[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = t
    rng = np.random.default_rng(getattr(s, "tema", s.n))
    img = img * (1 + 0.08 * rng.standard_normal((H, W, 1)))      # algo de grano: da colores para las paletas
    return np.clip(img, 0, 1), None, None


def plano_a(s, rapido=False):
    os.makedirs(CACHE, exist_ok=True)
    if rapido:
        return boceto(s)
    f = os.path.join(CACHE, f"{s.n}_{clave(s)}.npz")
    if os.path.exists(f):
        z = np.load(f, allow_pickle=True)
        return z["a"], (z["al"] if z["al"].ndim else None), (z["b"] if z["b"].ndim else None)
    import adornos
    a, al, b = adornos.render(s)
    np.savez(f, a=a, al=al if al is not None else np.array(0), b=b if b is not None else np.array(0))
    return a, al, b
