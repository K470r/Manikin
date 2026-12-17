#!/usr/bin/env python3
"""Intro, escena 3 ("La llegada de la extinción"): Tierra-276 vista desde la órbita, girando, mientras la nave
nodriza entra por arriba, su sombra cruza el continente y miles de cápsulas caen como lluvia de fuego.

Cómo cabe en la Genesis:
- El planeta (192x184, 552 tiles) se calcula con numpy cuadro por cuadro (esfera con su textura de continentes,
  nubes, luz del sol, luces de ciudades en el lado de noche, borde de atmósfera, la sombra de la nave y los
  incendios). La consola solo copia cada cuadro por DMA a la VRAM: 17,6 KB por cuadro en 3 borrados verticales,
  así el planeta gira a 20 cuadros por segundo con doble banco (como el emblema del título).
- Las estrellas son el resto del plano B, quietas.
- La nave es el plano A: una sola imagen grande que baja moviendo el scroll (no gasta DMA).
- Las cápsulas son sprites con su estela; los destellos de impacto también.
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
N = 120                                    # cuadros (6 s a 20 cuadros por segundo)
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
    """Centro de la nave (plano A) en pantalla: entra desde arriba a la izquierda y baja hacia el planeta."""
    k = min(1, t / (N * 0.85))
    k = 1 - (1 - k) ** 2
    return -150 + k * 160, -110 + k * 100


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
    # sombra de la nave: elipse en la dirección del sol desde la nave
    sx, sy = nave_pos(t)
    sxp, syp = sx + 150, sy + 110
    som = np.clip(1 - np.hypot((x - sxp) / 95, (y - syp) / 55), 0, 1)
    som = np.clip(som * 3, 0, 1) * min(1, t / 40)
    luz = luz * (1 - 0.9 * som)
    dia = col * (0.08 + 0.92 * luz[..., None])
    dia = dia * (1 - nub[..., None] * 0.6) + nub[..., None] * (0.06 + 0.9 * luz[..., None])
    # luces de ciudades donde es de noche (o bajo la sombra)
    noche = np.clip(1 - luz * 3, 0, 1)
    ciud = (ruido.valor(p[0] * 60 + 3, p[1] * 60 + p[2] * 40, 5) > 0.83) & tierra & (lat < 0.7)
    ciud = ciud * (textura(p * 3, 31) > 0.5)
    vivas = 1 - min(1, max(0, (t - 30) / 80)) * (ruido.valor(p[0] * 9, p[1] * 9 + p[2] * 7, 9) > 0.45)
    dia = dia + (ciud * vivas * noche)[..., None] * np.array([1.0, 0.8, 0.4]) * 0.9
    # incendios e impactos (naranja)
    for (ix, iy, t0) in impactos:
        if t < t0: continue
        e = t - t0
        rr = np.hypot(x - ix, y - iy)
        fl = np.clip(1 - rr / (1.2 + min(e, 30) * 0.06 + (3 if e < 3 else 0)), 0, 1) * (1.0 if e < 3 else 0.5)
        dia = dia + fl[..., None] * np.array([1.0, 0.45, 0.1]) * (1.8 if e < 3 else 1.0)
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


def nave():
    """Plano A: la nave nodriza. Disco aplanado con relieve (luz del mismo sol), placas, una torre de mando,
    aguijones abajo, luces rojas en el borde y la boca verde del rayo perforador. Imagen de 208x120."""
    w, h = 208, 120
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
    # relieve: normal del elipsoide (arriba) y del cilindro de la torre
    nz = np.sqrt(np.clip(1 - e, 0, 1))
    n = np.stack([dx, dy * 2.3, nz * 0.8])
    n = n / np.linalg.norm(n, axis=0).clip(1e-6)
    luz = np.clip((n * SOL[:, None, None]).sum(0), 0, 1)
    luz = np.where(torre & ~cuerpo, np.clip(0.5 - dx * 1.5, 0.1, 1), luz)
    luz = np.where(dy > 0.05, luz * 0.35, luz)                       # la panza en sombra
    pl = ruido.fbm(x / 5, y / 5, 3, 8)
    placas = (np.abs(np.sin(dx * 30)) > 0.95) | (np.abs(np.sin(e * 14)) > 0.96)
    base = 0.05 + 0.30 * luz ** 1.5 + 0.03 * pl - 0.04 * placas
    col = base[..., None] * np.array([0.72, 0.78, 0.92])
    # franja de ventanas frías en el canto y vetas de luz verde en la panza
    col[cuerpo & (np.abs(e - 0.70) < 0.03) & (np.abs(np.sin(dx * 60)) > 0.6) & (dy < 0.1)] = [0.35, 0.6, 0.8]
    col[cuerpo & (np.abs(dy - 0.22) < 0.03) & (np.abs(np.sin(dx * 40)) > 0.8)] = [0.2, 0.7, 0.35]
    borde = cuerpo & (e > 0.84)
    col[borde & (np.abs(np.sin(dx * 24)) > 0.9)] = [1.0, 0.2, 0.15]
    col[torre & (np.abs(dy + 0.45) < 0.035)] = [0.45, 1.0, 0.55]
    anillo = np.hypot(dx * 1.0, (dy - 0.26) * 3.2)
    col[(anillo < 0.20) & cuerpo] = [0.15, 0.55, 0.3]
    col[(anillo < 0.12) & cuerpo] = [0.7, 1.0, 0.75]
    col[agu & ~cuerpo] = (0.06 + 0.1 * pl[agu & ~cuerpo])[:, None] * np.array([0.8, 0.85, 1.0])
    return col, m


def capsulas(t, rng_semilla=5):
    """Cápsulas (sprites): salen de la nave hacia el planeta con estela. Devuelve [(x, y, dx, dy)]."""
    rng = np.random.default_rng(rng_semilla)
    out = []
    sx, sy = nave_pos(t)
    for i in range(40):
        t0 = 10 + i * 2.2 + rng.uniform(0, 2)
        dur = 18 + rng.uniform(0, 8)
        e = (t - t0) / dur
        if not 0 <= e <= 1: continue
        ox, oy = nave_pos(t0)
        ox += 104 + rng.uniform(-60, 60); oy += 70
        ang = rng.uniform(0, 2 * np.pi); rr = np.sqrt(rng.uniform(0.05, 0.8)) * R
        tx, ty = CX + np.cos(ang) * rr, CY + np.sin(ang) * rr
        out.append((ox + (tx - ox) * e, oy + (ty - oy) * e, tx - ox, ty - oy, e, tx, ty, t0 + dur))
    return out


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/intro_planeta.gif"
    imp = [(c[5], c[6], c[7]) for t in range(N) for c in capsulas(t)]
    imp = sorted(set((round(a), round(b), round(c)) for a, b, c in imp))
    fondo = estrellas()
    ncol, nm = nave()
    # el planeta de todos los cuadros, para elegir sus 2 paletas juntas
    pls = []
    for t in range(N):
        img, m = planeta(t, imp)
        pls.append((img, m))
        if t % 20 == 0: print("cuadro", t, flush=True)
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
        # nave (plano A)
        sx, sy = nave_pos(t)
        x0, y0 = int(sx), int(sy)
        hh, ww = nm.shape
        ys, xs = slice(max(0, y0), min(H, y0 + hh)), slice(max(0, x0), min(W, x0 + ww))
        sub = nm[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]
        if sub.size:
            scr[ys, xs] = np.where(sub[..., None], conv.ajustar(ncol[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0]), scr[ys, xs])
        # cápsulas (sprites): punto de fuego y estela
        for (cx, cy, vx, vy, e, *_r) in capsulas(t):
            n = np.hypot(vx, vy)
            for k in range(10):
                px, py = int(cx - vx / n * k * 1.5), int(cy - vy / n * k * 1.5)
                if 0 <= px < W and 0 <= py < H:
                    c = [1.0, 0.85, 0.5] if k < 2 else [1.0, 0.45, 0.1] if k < 5 else [0.6, 0.15, 0.05]
                    scr[py, px] = c
        # temblor al final
        if t > 70:
            dy = int(np.sin(t * 2.1) * 2)
            scr = np.roll(scr, dy, 0)
        scr = conv.ajustar(scr)
        im = Image.fromarray(conv.png(scr)).resize((W * 2, H * 2), Image.NEAREST)
        cuadros.append(im)
    cuadros[0].save(out, save_all=True, append_images=cuadros[1:], duration=50, loop=0, optimize=True)
    cuadros[90].save(out.replace(".gif", ".png"))
    print("listo", out)


if __name__ == "__main__":
    main()
