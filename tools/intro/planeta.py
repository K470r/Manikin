#!/usr/bin/env python3
"""Intro, escena 1 ("La llegada de la extinción", Edwin 17 dic: lo primero que se ve es la nave soltando las hordas).

Toma 1 (3 s): la panza de la nave nodriza de cerca, sobre el borde de Tierra-276. Se abren las bahías y salen las
hordas de exterminadores hacia el planeta.
Toma 2 (6 s): vista desde la órbita. La nave es pequeña frente al planeta (Edwin: a escala creíble) y la horda baja
como un río de puntos de fuego; estallan los impactos, las ciudades se apagan y todo tiembla.

Cómo cabe en la Genesis:
- Toma 1: la nave es el plano A (una imagen fija, una paleta) que baja un poco con el scroll; las luces de las bahías
  son colores de paleta que se encienden. El borde del planeta es el plano B. Los exterminadores son sprites
  (dos tamaños y un punto, hasta 64 a la vez).
- Toma 2: el planeta (192x184, 552 tiles) se calcula con numpy cuadro por cuadro (esfera con su textura de continentes,
  nubes, luz del sol, luces de ciudades en el lado de noche, borde de atmósfera y los incendios). La consola solo copia cada cuadro por DMA a la VRAM: 17,6 KB por cuadro en 3 borrados verticales,
  así el planeta gira a 20 cuadros por segundo con doble banco (como el emblema del título).
- Las estrellas son el resto del plano B, quietas.
- La nave pequeña y la horda son sprites; los destellos de impacto también.
- El temblor es el scroll vertical de los dos planos.

Uso: python3 tools/intro/planeta.py [salida.gif]   (vista previa con 2 paletas de 15 colores para el planeta)
"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "realista"))
import ruido, conv

W, H = 320, 224
PX, PY, PW, PH = 80, 40, 192, 184          # región del planeta en pantalla (en tiles: 24 x 23)
CX, CY, R = 176.0, 140.0, 92.0             # centro y radio de la esfera
N1, N2 = 60, 120                           # toma 1 y toma 2 (a 20 cuadros por segundo)
N = N2
SOL = np.array([-0.55, -0.45, 0.70]); SOL /= np.linalg.norm(SOL)
INCL = np.radians(22)


def esfera():
    y, x = np.mgrid[PY:PY + PH, PX:PX + PW] + 0.5
    dx, dy = (x - CX) / R, (y - CY) / R
    d2 = dx * dx + dy * dy
    dentro = d2 < 1
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    return x, y, dx, dy, nz, dentro, d2


def textura(p, seed):
    """fbm en la esfera sin costuras: mezcla de tres proyecciones según la normal."""
    w = np.abs(p) ** 4; w /= w.sum(0)
    f = (w[0] * ruido.fbm(p[1] * 2.2 + 5, p[2] * 2.2, 6, seed) + w[1] * ruido.fbm(p[0] * 2.2, p[2] * 2.2 + 3, 6, seed)
         + w[2] * ruido.fbm(p[0] * 2.2 - 7, p[1] * 2.2, 6, seed))
    return f


def rot(dx, dy, nz, ang):
    """Normal de pantalla -> punto del planeta (gira sobre un eje inclinado)."""
    x, y, z = dx, dy, nz
    ci, si = np.cos(INCL), np.sin(INCL)
    x, y = x * ci - y * si, x * si + y * ci          # inclinación del eje
    ca, sa = np.cos(ang), np.sin(ang)
    x, z = x * ca + z * sa, -x * sa + z * ca         # giro del día
    return np.array([x, y, z])


def nave_pos(t):
    """Esquina de la nave pequeña (toma 2): quieta en su órbita, se desliza apenas."""
    return 58 + t * 0.10, 30 + t * 0.03


NAVE_P = (30, 17)                          # tamaño de la nave pequeña (toma 2): 1/6 del ancho del planeta


def planeta(t, impactos):
    x, y, dx, dy, nz, dentro, d2 = esfera()
    ang = t * 0.012
    p = rot(dx, dy, nz, ang)
    f = textura(p, 3)
    tierra = f > 0.52
    lat = np.abs(p[1])
    # colores de superficie
    mar = np.stack([0.02 + 0 * f, 0.10 + 0.15 * f, 0.30 + 0.35 * f], -1)
    verde = np.stack([0.20 + 0.3 * (f - 0.52), 0.32 + 0.25 * (f - 0.52), 0.12 + 0 * f], -1)
    seco = np.array([0.55, 0.45, 0.30])
    sec = np.clip((textura(p * 1.7, 11) - 0.45) * 4, 0, 1)[..., None]
    suelo = verde * (1 - sec) + seco * sec
    col = np.where(tierra[..., None], suelo, mar)
    hielo = np.clip((lat - 0.80) * 8 + (f - 0.5), 0, 1)[..., None]
    col = col * (1 - hielo) + 0.85 * hielo
    # nubes (giran un poco más rápido)
    pn = rot(dx, dy, nz, ang * 1.4 + 0.7)
    nub = np.clip((textura(pn * 1.4, 21) - 0.50) * 3.5, 0, 1)
    # luz del sol
    n = np.stack([dx, dy, nz])
    luz = np.clip((n * SOL[:, None, None]).sum(0), 0, 1)
    dia = col * (0.08 + 0.92 * luz[..., None])
    dia = dia * (1 - nub[..., None] * 0.6) + nub[..., None] * (0.06 + 0.9 * luz[..., None])
    # luces de ciudades donde es de noche
    noche = np.clip(1 - luz * 3, 0, 1)
    ciud = (ruido.valor(p[0] * 60 + 3, p[1] * 60 + p[2] * 40, 5) > 0.83) & tierra & (lat < 0.7)
    ciud = ciud * (textura(p * 3, 31) > 0.5)
    vivas = 1 - min(1, max(0, (t - 40) / 70)) * (ruido.valor(p[0] * 9, p[1] * 9 + p[2] * 7, 9) > 0.45)
    dia = dia + (ciud * vivas * noche)[..., None] * np.array([1.0, 0.8, 0.4]) * 0.9
    # incendios e impactos (naranja)
    for (ix, iy, t0) in impactos:
        if t < t0: continue
        e = t - t0
        rr = np.hypot(x - ix, y - iy)
        fl = np.clip(1 - rr / (1.0 + min(e, 30) * 0.03 + (2 if e < 2 else 0)), 0, 1) * (1.0 if e < 2 else 0.4)
        dia = dia + fl[..., None] * np.array([1.0, 0.4, 0.08]) * (1.3 if e < 2 else 0.8)
    # atmósfera: borde azul (fresnel) dentro y halo fuera
    fres = (1 - nz) ** 3
    dia = dia + fres[..., None] * np.array([0.25, 0.5, 1.0]) * (0.3 + 0.7 * np.clip(luz + 0.2, 0, 1))[..., None]
    halo = np.clip(1 - (np.sqrt(d2) - 1) / 0.08, 0, 1) * (~dentro)
    lh = np.clip((np.stack([dx, dy]) * SOL[:2, None, None]).sum(0) / np.sqrt(d2).clip(1e-3) + 0.4, 0, 1)
    img = np.where(dentro[..., None], dia, 0)
    img = img + (halo ** 2 * lh)[..., None] * np.array([0.3, 0.55, 1.0])
    return np.clip(img, 0, 1), dentro | (halo > 0)


def estrellas():
    rng = np.random.default_rng(4)
    img = np.zeros((H, W, 3))
    y, x = np.mgrid[0:H, 0:W]
    neb = ruido.fbm(x / 70.0, y / 70.0, 5, 2)
    img += (np.clip(neb - 0.55, 0, 1) * 0.6)[..., None] * np.array([0.35, 0.15, 0.45])
    for _ in range(260):
        sx, sy = rng.integers(W), rng.integers(H)
        b = rng.uniform(0.3, 1.0)
        img[sy, sx] = b
    return np.clip(img, 0, 1)




def nave(w=208, h=120, bahias=0.0):
    """La nave nodriza: disco aplanado con relieve (luz del mismo sol), placas, una torre de mando, aguijones abajo,
    luces rojas en el borde y en la panza una fila de bahías que se abren (bahias: 0 cerradas, 1 abiertas).
    Devuelve (color, máscara, centros de las bahías en píxeles de la imagen)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    dx, dy = (x - w / 2) / (w / 2), (y - h * 0.45) / (h * 0.5)
    e = dx ** 2 + (dy * 2.3) ** 2
    cuerpo = e < 1
    torre = (np.abs(dx) < 0.16 + (dy + 0.7) * 0.12) & (dy < 0.0) & (dy > -0.78)
    agu = np.zeros_like(cuerpo)
    for k in (-0.6, -0.28, 0.28, 0.6):
        largo = 0.95 - abs(k) * 0.35
        agu |= (np.abs(dx - k) < 0.045 * (1 - (dy - 0.25) / largo)) & (dy > 0.2) & (dy < 0.25 + largo)
    m = cuerpo | torre | agu
    nz = np.sqrt(np.clip(1 - e, 0, 1))
    n = np.stack([dx, dy * 2.3, nz * 0.8])
    n = n / np.linalg.norm(n, axis=0).clip(1e-6)
    luz = np.clip((n * SOL[:, None, None]).sum(0), 0, 1)
    luz = np.where(torre & ~cuerpo, np.clip(0.5 - dx * 1.5, 0.1, 1), luz)
    luz = np.where(dy > 0.05, luz * 0.35, luz)                       # la panza en sombra
    esc = 208.0 / w
    pl = ruido.fbm(x * esc / 5, y * esc / 5, 3, 8)
    placas = (np.abs(np.sin(dx * 30)) > 0.95) | (np.abs(np.sin(e * 14)) > 0.96)
    base = 0.05 + 0.30 * luz ** 1.5 + 0.03 * pl - 0.04 * placas
    col = base[..., None] * np.array([0.72, 0.78, 0.92])
    col[cuerpo & (np.abs(e - 0.70) < 0.03) & (np.abs(np.sin(dx * 60)) > 0.6) & (dy < 0.1)] = [0.35, 0.6, 0.8]
    borde = cuerpo & (e > 0.84)
    col[borde & (np.abs(np.sin(dx * 24)) > 0.9)] = [1.0, 0.2, 0.15]
    col[torre & (np.abs(dy + 0.45) < 0.035)] = [0.45, 1.0, 0.55]
    anillo = np.hypot(dx * 1.0, (dy - 0.26) * 3.2)
    col[(anillo < 0.20) & cuerpo] = [0.15, 0.55, 0.3]
    col[(anillo < 0.12) & cuerpo] = [0.7, 1.0, 0.75]
    # bahías de la panza: marco oscuro y, al abrirse, luz roja que sale del interior
    centros = []
    for k in (-0.78, -0.62, -0.45, 0.45, 0.62, 0.78):
        by = 0.10 + 0.25 * np.sqrt(max(0, 1 - k * k))               # sobre la curva de la panza
        caja = (np.abs(dx - k) < 0.055) & (np.abs(dy - by) < 0.07) & cuerpo
        col[caja] = [0.03, 0.03, 0.05]
        ab = (np.abs(dx - k) < 0.045) & (np.abs(dy - by) < 0.05 * max(bahias, 0.01)) & cuerpo
        brillo = 0.25 + 0.75 * bahias
        col[ab] = np.array([1.0, 0.35, 0.12]) * brillo
        centros.append((w / 2 + k * w / 2, h * 0.45 + (by + 0.05) * h * 0.5))
    col[agu & ~cuerpo] = (0.06 + 0.1 * pl[agu & ~cuerpo])[:, None] * np.array([0.8, 0.85, 1.0])
    return col, m, centros


def limbo(t):
    """Toma 1, plano B: el borde de Tierra-276 abajo (esfera enorme), de día, con nubes, y estrellas arriba."""
    img = estrellas()
    Rg, cx, cy = 1400.0, 150.0, 224 + 1400 - 46
    y, x = np.mgrid[0:H, 0:W] + 0.5
    dx, dy = (x - cx) / Rg, (y - cy) / Rg
    d2 = dx * dx + dy * dy
    dentro = d2 < 1
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    p = rot(dx, dy, nz, 0.4 + t * 0.001)
    f = textura(p * 9, 3)
    tierra = f > 0.52
    mar = np.stack([0.02 + 0 * f, 0.10 + 0.15 * f, 0.30 + 0.35 * f], -1)
    verde = np.stack([0.20 + 0.3 * (f - 0.52), 0.32 + 0.25 * (f - 0.52), 0.12 + 0 * f], -1)
    col = np.where(tierra[..., None], verde, mar)
    nub = np.clip((textura(rot(dx, dy, nz, 0.9 + t * 0.0015) * 10, 21) - 0.50) * 3.5, 0, 1)
    n = np.stack([dx, dy, nz])
    luz = np.clip((n * SOL[:, None, None]).sum(0) * 1.3, 0.05, 1)
    dia = col * luz[..., None]
    dia = dia * (1 - nub[..., None] * 0.6) + nub[..., None] * 0.9 * luz[..., None]
    fres = (1 - nz) ** 4
    dia = dia + fres[..., None] * np.array([0.25, 0.5, 1.0]) * 0.8
    halo = np.clip(1 - (np.sqrt(d2) - 1) * Rg / 6, 0, 1) * (~dentro)
    img = np.where(dentro[..., None], dia, img)
    img = img + (halo ** 2)[..., None] * np.array([0.3, 0.55, 1.0])
    return np.clip(img, 0, 1)


# exterminadores (sprites): forma de dardo con la punta hacia abajo, ojo rojo y tobera naranja atrás
_EX = ["..o.o..",
       ".#####.",
       "##hhh##",
       "#.#r#.#",
       "..###..",
       "...#..."]
_EXP = ["o.o", "###", ".r."]
_COLS = {"#": (0.22, 0.24, 0.30), "h": (0.50, 0.55, 0.62), "r": (1.0, 0.12, 0.08), "o": (1.0, 0.55, 0.15)}


def dibujar_ex(scr, cx, cy, tam):
    """tam 2: sprite grande; 1: chico; 0: un punto rojo."""
    if tam == 0:
        if 0 <= int(cy) < H and 0 <= int(cx) < W:
            scr[int(cy), int(cx)] = (1.0, 0.2, 0.1)
        return
    f = _EX if tam == 2 else _EXP
    x0, y0 = int(cx) - len(f[0]) // 2, int(cy) - len(f) // 2
    for j, fila in enumerate(f):
        for i, ch in enumerate(fila):
            if ch in _COLS and 0 <= y0 + j < H and 0 <= x0 + i < W:
                scr[y0 + j, x0 + i] = _COLS[ch]


def horda1(t, centros, org):
    """Toma 1: los exterminadores salen de las bahías y caen hacia el planeta abriéndose en abanico; se achican
    con la distancia. Devuelve [(x, y, tam)]."""
    rng = np.random.default_rng(7)
    out = []
    for i in range(150):
        b = centros[i % len(centros)]
        t0 = 14 + i * 0.3 + rng.uniform(0, 1.5)
        e = t - t0
        if e < 0: continue
        vx = rng.uniform(-1.2, 1.2) + (b[0] + org[0] - 160) * 0.008
        x = b[0] + org[0] + vx * e
        y = b[1] + org[1] + 0.9 * e + 0.035 * e * e
        if y > H - 40: continue
        k = (y - (b[1] + org[1])) / 90
        tam = 2 if k < 0.35 else 1 if k < 0.9 else 0
        out.append((x, y, tam))
    return out


def horda2(t, rng_semilla=5):
    """Toma 2: la horda baja de la nave pequeña al planeta como un río de puntos; al entrar a la atmósfera cada uno
    deja estela de fuego. Devuelve [(x, y, vx, vy, e, tx, ty, t_llegada)]."""
    rng = np.random.default_rng(rng_semilla)
    out = []
    for i in range(80):
        t0 = -10 + i * 1.1 + rng.uniform(0, 2)
        dur = 26 + rng.uniform(0, 10)
        e = (t - t0) / dur
        if not 0 <= e <= 1: continue
        ox, oy = nave_pos(t0)
        ox += NAVE_P[0] * rng.uniform(0.25, 0.75); oy += NAVE_P[1] * 0.6
        ang = rng.uniform(-2.4, 0.2); rr = np.sqrt(rng.uniform(0.05, 0.85)) * R
        tx, ty = CX + np.cos(ang) * rr, CY + np.sin(ang) * rr
        cur = np.sin(e * np.pi) * 14                                # curva de la trayectoria
        out.append((ox + (tx - ox) * e - cur * 0.4, oy + (ty - oy) * e + cur * 0.2, tx - ox, ty - oy, e, tx, ty, t0 + dur))
    return out


def pegar(scr, col, m, x0, y0):
    hh, ww = m.shape
    ys, xs = slice(max(0, y0), min(H, y0 + hh)), slice(max(0, x0), min(W, x0 + ww))
    sub = m[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
    if sub.size:
        scr[ys, xs] = np.where(sub[..., None], col[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0], scr[ys, xs])


def a_15(img, m):
    """Una paleta de 15 colores para la imagen (un plano o una hoja de sprites), con tramado."""
    pal = conv.paleta(img[m], 15)
    return conv.a_rgb(conv.tramar(img, pal, 0.06), [pal])


def toma1():
    cuadros = []
    fondo = None
    NW, NH = 440, 250
    for t in range(N1):
        if t % 6 == 0:
            fondo = limbo(t)
        bah = min(1, max(0, (t - 6) / 10))
        col, m, centros = nave(NW, NH, bah)
        col = a_15(col, m)
        org = (-60, -118 + t * 0.25)
        scr = fondo.copy()
        pegar(scr, col, m, int(org[0]), int(org[1]))
        for (x, y, tam) in horda1(t, centros, (int(org[0]), int(org[1]))):
            dibujar_ex(scr, x, y, tam)
        cuadros.append(conv.ajustar(scr))
        if t % 20 == 0: print("toma 1, cuadro", t, flush=True)
    return cuadros


def toma2():
    imp = [(c[5], c[6], c[7]) for t in range(N2) for c in horda2(t)]
    imp = sorted(set((round(a), round(b), round(c)) for a, b, c in imp))[::2]   # la mitad deja incendio
    fondo = estrellas()
    ncol, nm, _ = nave(*NAVE_P)
    ncol = a_15(ncol, nm)
    pls = []
    for t in range(N2):
        img, m = planeta(t, imp)
        pls.append((img, m))
        if t % 20 == 0: print("toma 2, cuadro", t, flush=True)
    muestra = np.concatenate([p[0][::2, ::2] for p in pls[::6]], 0)
    malfa = np.concatenate([p[1][::2, ::2] for p in pls[::6]], 0).astype(float)
    pals = conv.paletas_conjuntas([(muestra, malfa)], 2, comun=4)
    cuadros = []
    for t, (img, m) in enumerate(pls):
        # cada tile elige la paleta con menos error (en la Genesis: el mapa de cada cuadro va con sus tiles)
        cand = [conv.tramar(img, p, 0.06, (PX, PY)) for p in pals]
        err = [((conv.a_rgb(c, [p]) - img) ** 2).sum(-1) for c, p in zip(cand, pals)]
        e = [x.reshape(PH // 8, 8, PW // 8, 8).sum((1, 3)) for x in err]
        sel = np.repeat(np.repeat(np.argmin(e, 0), 8, 0), 8, 1)
        idx = np.where(sel == 0, cand[0], cand[1] + 16)
        pl = conv.a_rgb(idx, pals)
        scr = fondo.copy()
        reg = scr[PY:PY + PH, PX:PX + PW]
        scr[PY:PY + PH, PX:PX + PW] = np.where(m[..., None], pl, reg)
        sx, sy = nave_pos(t)
        pegar(scr, ncol, nm, int(sx), int(sy))
        for (cx, cy, vx, vy, e, *_r) in horda2(t):
            n = np.hypot(vx, vy)
            fuego = np.hypot(cx - CX, cy - CY) < R + 8                 # dentro de la atmósfera: estela de fuego
            largo = 8 if fuego else 2
            for k in range(largo):
                px, py = int(cx - vx / n * k * 1.5), int(cy - vy / n * k * 1.5)
                if 0 <= px < W and 0 <= py < H:
                    if fuego:
                        c = [1.0, 0.85, 0.5] if k < 2 else [1.0, 0.45, 0.1] if k < 5 else [0.6, 0.15, 0.05]
                    else:
                        c = [1.0, 0.2, 0.1] if k == 0 else [0.45, 0.1, 0.08]
                    scr[py, px] = c
        if t > 80:
            dy = int(np.sin(t * 2.1) * 2)
            scr = np.roll(scr, dy, 0)
        cuadros.append(conv.ajustar(scr))
    return cuadros


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/intro_planeta.gif"
    cuadros = toma1() + toma2()
    ims = [Image.fromarray(conv.png(c)).resize((W * 2, H * 2), Image.NEAREST) for c in cuadros]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=50, loop=0, optimize=True)
    ims[40].save(out.replace(".gif", "_toma1.png"))
    ims[N1 + 95].save(out.replace(".gif", "_toma2.png"))
    print("listo", out)


if __name__ == "__main__":
    main()
