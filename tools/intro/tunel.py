#!/usr/bin/env python3
"""Intro, escena 5 ("La huida por el cable"): túnel de datos a pantalla completa y 60 cuadros por segundo.

Cómo cabe en la Genesis: numpy calcula UNA sola imagen por plano en la que el número de color de cada píxel dice
a qué anillo de profundidad pertenece (profundidad = K / distancia al centro). La consola no mueve ni un tile:
avanza girando los 15 colores de la paleta (32 bytes por cuadro). Al rotar la paleta, los anillos corren hacia
fuera y parece que la cámara vuela por el túnel.

- Plano B: las paredes del túnel, en paneles (anillos por sectores). PAL0 cerca, PAL1 lejos (más oscura).
- Plano A: fibras ópticas que van del fondo hacia la pantalla; sus colores también giran, así los pulsos de luz
  viajan por cada fibra. El índice 0 es transparente: entre fibras se ve el plano B.
- Las dos imágenes tienen simetría de espejo en x y en y: se guarda un cuarto (20x14 tiles) y el mapa usa los
  bits de volteo de la Genesis para las otras tres partes.

Uso: python3 tools/intro/tunel.py [salida.gif]    (vista previa con las restricciones de la Genesis)
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 320, 224
CX, CY = W / 2, H / 2
K = 900.0                 # profundidad = K / r
BANDAS = 15               # colores que giran
SECT = 8                  # paneles alrededor del túnel
L = np.array([0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]) / 255.0


def gen(c):
    return L[np.asarray(c)]


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def rampa(base, medio, pico):
    """15 colores: un anillo brillante con su estela, un segundo anillo más tenue y el resto en la base."""
    b, m, p = np.array(base), np.array(medio), np.array(pico)
    pasos = [p, (p + m) / 2, m, (m + b) / 2, b, b, b, (m + b) / 2, m, (m + b) / 2, b, b, b, b, b]
    return gen(np.round(pasos).astype(int).clip(0, 7))


# paredes: tres paletas según la profundidad (cerca oscuro, al fondo la niebla de luz hacia donde va el pulso)
PALS_PARED = [rampa((0, 0, 1), (0, 2, 3), (1, 5, 7)),      # PAL0 cerca
              rampa((0, 1, 2), (1, 3, 4), (2, 6, 7)),      # PAL1 medio
              rampa((0, 2, 3), (2, 4, 6), (4, 7, 7))]      # PAL2 fondo
# fibras (PAL3): 12 colores que giran (pulso blanco y estela sobre cable oscuro) y 3 fijos (juntas, rieles, texto)
FIBRA = gen([(7, 7, 7), (4, 7, 7), (2, 5, 7), (1, 3, 5)] + [(0, 1, 2)] * 8)
FIJOS = gen([(0, 0, 0), (1, 2, 3), (6, 6, 7)])
NEGRO = gen((0, 0, 0))


def mapas():
    """Índices (1..15) del plano B y su paleta por tile, e índices del plano A (0 transparente, 1..12 fibras que
    giran, 13..15 fijos)."""
    y, x = np.mgrid[0:H, 0:W] + 0.5
    dx, dy = x - CX, (y - CY) * 1.15          # el túnel un poco más ancho que alto
    r = np.hypot(dx, dy).clip(1)
    a = np.arctan2(dy, dx)
    z = K / r
    sec = (a + np.pi / SECT) / (2 * np.pi / SECT)
    s = np.floor(sec).astype(int) % SECT
    # cada panel corre desfasado (desfase simétrico: el sector k y sus espejos tienen el mismo)
    k = np.minimum(s, SECT - s) % (SECT // 2 + 1)
    k = np.minimum(k, SECT // 2 - k) if False else k
    desf = np.array([0, 5, 9, 3, 11, 7, 2, 13, 6])[k]
    # el borde entre anillos se trama (orden de Bayer) para que se vean suaves al avanzar
    tr = BAYER[(y.astype(int)) % 4, (x.astype(int)) % 4]
    banda = np.floor(z * 1.5 + tr * 0.9).astype(int)
    b = (banda + desf) % BANDAS + 1
    # paleta por tile según la distancia al centro
    rt = r.reshape(H // 8, 8, W // 8, 8).mean((1, 3))
    pal = np.where(rt > 95, 0, np.where(rt > 48, 1, 2))
    b[r < 10] = 1
    # plano A: juntas radiales entre paneles (fijas: avanzar no las mueve) y fibras con pulsos
    fa = np.zeros((H, W), np.uint8)
    junta = (np.abs(sec % 1 - 0.5) > 0.46 + 6 / r.clip(6)) & (r > 24)
    fa[junta] = 13
    riel = (np.abs(sec % 1 - 0.25) < 0.012 + 1.2 / r.clip(6)) & (r > 40)
    fa[riel] = 14
    rng = np.random.default_rng(7)
    angs = np.sort(rng.uniform(0.1, np.pi / 2 - 0.1, 6))
    for i, t in enumerate(angs):
        fase = int(rng.integers(12))
        for sx in (1, -1):
            for sy in (1, -1):
                ang = np.arctan2(sy * np.sin(t), sx * np.cos(t))
                d = np.abs(np.sin(a - ang)) * r
                sobre = (d < 0.6 + r / 200) & (np.cos(a - ang) > 0) & (r > 34)
                fb = (np.floor(z * 3.0).astype(int) + fase) % 12 + 1
                fa[sobre] = fb[sobre]
    return b, pal, fa


def cuadro(b, pal, fa, fase):
    """RGB de un cuadro: las paletas giradas `fase` pasos (en la Genesis, 3 paletas de 32 bytes por cuadro)."""
    ps = [np.roll(p, fase, 0) for p in PALS_PARED]
    palp = np.repeat(np.repeat(pal, 8, 0), 8, 1)
    img = np.zeros((H, W, 3))
    for i in range(3):
        img = np.where((palp == i)[..., None], ps[i][b - 1], img)
    pf = np.vstack([np.roll(FIBRA, fase // 2 * 0 + fase, 0), FIJOS])
    img = np.where((fa > 0)[..., None], pf[np.maximum(fa, 1) - 1], img)
    return img


def tiles_unicos(idx):
    """Tiles distintos de un cuarto de pantalla, contando los volteos."""
    q = idx[:H // 2, :W // 2]
    t = q.reshape(H // 16, 8, W // 16, 8).swapaxes(1, 2).reshape(-1, 8, 8)
    vistos = set()
    for x in t:
        vistos.add(min(x.tobytes(), x[:, ::-1].tobytes(), x[::-1].tobytes(), x[::-1, ::-1].tobytes()))
    return len(vistos)


def nucleo(img, t):
    """El pulso de la IA (en la Genesis, un sprite de 32x32 que cambia de tamaño): punto azul que late."""
    y, x = np.mgrid[0:H, 0:W] + 0.5
    r = np.hypot(x - CX, y - CY)
    rad = 6 + 2 * np.sin(t * 0.35)
    g = np.clip(1 - r / (rad * 2.2), 0, 1)
    img = img + g[..., None] ** 2 * gen((2, 5, 7)) * 1.2
    img[r < rad * 0.6] = gen((7, 7, 7))
    return np.clip(img, 0, 1)


def genesis(img):
    return L[np.abs(img[..., None] - L).argmin(-1)]


def texto(im, s, n):
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 9)
    except OSError:
        f = ImageFont.load_default()
    lineas = s.split("\n"); k = n
    for i, ln in enumerate(lineas):
        parte = ln[:max(0, k)]; k -= len(ln)
        d.text((W // 2 - len(ln) * 2.7, 196 + i * 12), parte, fill=(219, 219, 255), font=f)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/intro_tunel.gif"
    b, pal, fa = mapas()
    palp = np.repeat(np.repeat(pal, 8, 0), 8, 1)
    print("tiles (cuarto, con volteos): plano B", tiles_unicos(b + palp * 16), " plano A", tiles_unicos(fa))
    txt = "ANTES DE SER DESTRUIDA, LA IA VIO EL SUFRIMIENTO DEL MUNDO.\nY DECIDIO ESCAPAR POR EL UNICO HILO QUE QUEDABA."
    cuadros = []
    for t in range(150):
        img = genesis(nucleo(cuadro(b, pal, fa, t // 2), t))
        if t < 8 and t % 2 == 0:                 # destello de la explosión del búnker al entrar
            img = np.clip(img + 0.7 * (1 - t / 8), 0, 1)
        im = Image.fromarray((img * 255).astype(np.uint8))
        texto(im, txt, max(0, (t - 20)))         # letra por letra
        cuadros.append(im.resize((W * 2, H * 2), Image.NEAREST))
    cuadros[0].save(out, save_all=True, append_images=cuadros[1:], duration=33, loop=0, optimize=True)
    cuadros[60].save(out.replace(".gif", ".png"))
    print("listo", out)


if __name__ == "__main__":
    main()
