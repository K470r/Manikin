#!/usr/bin/env python3
"""Arte provisional de Manikin, dibujado por código (todo original).

Genera:
  res/gfx/sala_prueba.png   sala de prueba (plano A), 1280x512, 16 colores (PAL0)
  res/gfx/ciudad.png        fondo de ciudad (plano B), 512x256, 16 colores (PAL1)
  res/sprite/sera.png       SERA en el maniquí, 32x48 por cuadro: fila 0 quieto, 1 camina, 2 salta (PAL2)
  res/sprite/chispa.png     disparo Chispa, 8x8, 4 cuadros (PAL2)
  src/core/sala_prueba_col.c  mapa de colisión (1 byte por tile 8x8)
  inc/paletas_gen.h         las 3 paletas en formato de la Genesis (0BGR, 3 bits por canal)

Uso: python3 tools/art/gen_provisional.py   (desde la raíz del repo)
"""
import os, numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]   # niveles reales de la Genesis

def g(r, gg, b):   # color de la Genesis a partir de niveles 0..7
    return (L[r], L[gg], L[b])

# --- paletas ------------------------------------------------------------------------------------------------------
PAL0 = [g(0,0,1), g(0,0,1), g(1,1,2), g(2,2,3), g(4,4,5), g(4,3,3), g(5,5,4), g(6,6,5),
        g(1,2,2), g(3,3,4), g(5,5,6), g(1,4,4), g(7,2,5), g(2,6,7), g(2,1,2), g(7,7,7)]   # sala
PAL1 = [g(0,0,1), g(0,0,1), g(1,0,2), g(3,1,3), g(5,2,2), g(0,0,0), g(1,1,1), g(1,1,2),
        g(6,5,2), g(7,6,3), g(2,6,3), g(3,7,4), g(2,2,3), g(4,4,4), g(6,3,6), g(7,7,7)]   # ciudad + texto
PAL2 = [g(0,0,0), g(1,1,1), g(4,4,4), g(6,6,5), g(7,7,7), g(2,2,3), g(4,4,5), g(0,3,6),
        g(3,7,7), g(6,5,0), g(7,4,0), g(4,1,6), g(3,6,2), g(5,1,1), g(2,1,0), g(7,7,7)]   # SERA (fijos)
# PAL2: 9 amarillo obra, 10 naranja seguridad, 11 violeta alienígena, 12 verde alienígena: reservados a las mejoras

def save_png(arr, pal, path):
    im = Image.fromarray(arr.astype(np.uint8), "P")
    flat = []
    for c in pal: flat += list(c)
    im.putpalette(flat)
    im.save(os.path.join(ROOT, path), bits=4, optimize=False)

# --- tiles de la sala (8x8, índices de PAL0) ----------------------------------------------------------------------
def tile(fn):
    t = np.zeros((8, 8), np.uint8)
    for y in range(8):
        for x in range(8):
            t[y, x] = fn(x, y)
    return t

T_AIRE   = tile(lambda x, y: 0)
T_PISO   = tile(lambda x, y: 4 if y == 0 else (1 if y == 7 or x == 7 else (3 if (x + y) % 5 else 2)))
T_PISO2  = tile(lambda x, y: 1 if y == 7 or x == 7 else (3 if (x * 3 + y) % 7 else 2))
T_MURO   = tile(lambda x, y: 7 if x == 0 else (5 if x == 7 or y == 7 else 6))
T_REPISA = tile(lambda x, y: 10 if y == 0 else (9 if y < 3 else (1 if y == 3 else 0)))
T_PARED  = tile(lambda x, y: 6 if (x * 5 + y * 3) % 13 else 7)
T_PARED2 = tile(lambda x, y: 5 if y == 0 else (7 if y == 1 else 6))
T_ZOCALO = tile(lambda x, y: 8 if y >= 5 else (9 if y == 4 else 6))
T_VIDRIO = tile(lambda x, y: 13 if (x + y) == 6 else (11 if (x + 2 * y) % 9 == 0 else 0))
T_MARCO  = tile(lambda x, y: 9 if x in (0, 7) else 8)
T_NEON   = tile(lambda x, y: 12 if y in (3, 4) else 0)
T_NEON2  = tile(lambda x, y: 13 if y in (3, 4) else 0)
T_TOMA   = tile(lambda x, y: (1 if x in (1, 6) or y in (1, 6) else 9) if 1 <= x <= 6 and 1 <= y <= 6 else 6)

SOLIDOS = {"#": T_PISO, "=": T_PISO2, "|": T_MURO, "_": T_REPISA}
DECO = {".": T_AIRE, "w": T_PARED, "W": T_PARED2, "z": T_ZOCALO, "v": T_VIDRIO, "m": T_MARCO, "n": T_NEON, "c": T_NEON2, "t": T_TOMA}

W, H = 160, 64
sala = [["." for _ in range(W)] for _ in range(H)]
def rect(x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            sala[y][x] = ch

# paredes de tienda en la mitad de abajo, ventanales arriba (dejan ver la ciudad del plano B)
rect(0, 30, W - 1, 63, "w")
for yy in range(34, 58, 6): rect(0, yy, W - 1, yy, "W")             # juntas de los paneles
rect(0, 57, W - 1, 57, "z")                                         # zócalo
for x0 in range(4, W - 8, 20):               # vitrinas
    rect(x0, 44, x0 + 11, 55, "v"); rect(x0, 43, x0 + 11, 43, "m"); rect(x0, 56, x0 + 11, 56, "m")
    rect(x0 + 2, 41, x0 + 9, 41, "n" if (x0 // 20) % 2 else "c")
rect(0, 58, W - 1, 59, "#"); rect(0, 60, W - 1, 63, "=")           # piso de abajo
rect(0, 0, 1, 63, "|"); rect(W - 2, 0, W - 1, 63, "|")              # muros de los lados
rect(0, 0, W - 1, 1, "=")                                           # techo
rect(30, 28, 70, 29, "#"); rect(90, 28, 130, 29, "#")               # segundo piso (con huecos)
rect(70, 22, 89, 22, "_"); rect(10, 50, 18, 50, "_"); rect(130, 50, 138, 50, "_")
rect(140, 40, 150, 40, "_"); rect(148, 33, 155, 33, "_"); rect(20, 20, 28, 20, "_")
rect(40, 14, 52, 14, "_"); rect(60, 9, 70, 9, "_"); rect(100, 16, 112, 16, "_"); rect(120, 10, 132, 10, "_")
rect(56, 48, 57, 57, "|"); rect(104, 52, 105, 57, "|")             # columnas que hay que saltar
sala[57][8] = "t"; sala[27][80] = "t"                               # tomas de red (todavía decorativas)

img = np.zeros((H * 8, W * 8), np.uint8)
col = np.zeros((H, W), np.uint8)
for y in range(H):
    for x in range(W):
        ch = sala[y][x]
        t = SOLIDOS.get(ch, DECO.get(ch))
        img[y*8:y*8+8, x*8:x*8+8] = t
        col[y, x] = 1 if ch in SOLIDOS else 0
save_png(img, PAL0, "res/gfx/sala_prueba.png")

with open(os.path.join(ROOT, "src/core/sala_prueba_col.c"), "w") as f:
    f.write("/* Generado por tools/art/gen_provisional.py: no editar a mano. 1 = sólido. */\n")
    f.write('#include "core/sala.h"\n\n')
    f.write(f"const unsigned char sala_prueba_col[{H}][{W}] = {{\n")
    for y in range(H):
        f.write("  {" + ",".join(str(v) for v in col[y]) + "},\n")
    f.write("};\n")

# --- ciudad (plano B), 512x256 que se repite --------------------------------------------------------------------
rng = np.random.default_rng(7)
cw, chh = 512, 256
c = np.zeros((chh, cw), np.uint8)
for y in range(chh):                              # cielo con el resplandor de la invasión
    c[y, :] = 2 if y < 90 else (3 if y < 150 else 4)
    if 85 <= y < 95: c[y, ::2] = 3
    if 145 <= y < 155: c[y, 1::2] = 4
for i in range(40):                               # estrellas
    c[rng.integers(0, 80), rng.integers(0, cw)] = 13
# nave alienígena en el cielo: elipse verde
yy, xx = np.mgrid[0:chh, 0:cw]
nave = ((xx - 380) / 70.0) ** 2 + ((yy - 50) / 12.0) ** 2 < 1
c[nave] = 10
c[(((xx - 380) / 74.0) ** 2 + ((yy - 50) / 15.0) ** 2 < 1) & ~nave] = 11
c[(np.abs(xx - 380) < 3) & (yy > 60) & (yy < 140) & ((yy % 4) < 2)] = 11   # rayo
x = 0
while x < cw:                                     # edificios
    bw = int(rng.integers(24, 64)); top = int(rng.integers(90, 190)); shade = 5 if rng.random() < .5 else 6
    c[top:, x:x + bw] = shade
    for wy in range(top + 6, chh - 6, 10):
        for wx in range(x + 4, x + bw - 6, 8):
            if rng.random() < 0.35: c[wy:wy + 4, wx:wx + 3] = 8 if rng.random() < .7 else 9
    x += bw + int(rng.integers(0, 8))
save_png(c, PAL1, "res/gfx/ciudad.png")

# --- SERA (sprite 32x48) ------------------------------------------------------------------------------------------
def maniqui(fase, salto=0):
    """fase: ángulo del paso (-1..1); salto: 0 suelo, 1 subiendo, 2 cayendo."""
    im = Image.new("P", (32, 48), 0)
    d = ImageDraw.Draw(im)
    bob = 0 if salto else int(abs(fase) < 0.3)
    hx, hy = 16, 7 + bob
    sa = fase * 7; sb = -fase * 7                  # vaivén de brazos y piernas
    if salto == 1: sa, sb = -6, 5
    if salto == 2: sa, sb = 5, -3
    hipy = 30 + bob
    # pierna de atrás y brazo de atrás (más oscuros)
    d.line([(15, hipy), (15 + sb * 0.6, hipy + 8), (15 + sb, 46 - (3 if salto == 1 else 0))], fill=2, width=4)
    d.line([(13, 16 + bob), (13 - sa * 0.6, 23 + bob), (13 - sa, 29 + bob)], fill=2, width=3)
    # torso
    d.polygon([(10, 15 + bob), (22, 15 + bob), (20, 28 + bob), (12, 28 + bob)], fill=3)
    d.polygon([(12, 28 + bob), (20, 28 + bob), (20, hipy + 2), (12, hipy + 2)], fill=2)
    d.line([(19, 16 + bob), (18, 27 + bob)], fill=4)
    d.rectangle([15, 13 + bob, 17, 15 + bob], fill=6)                           # cuello
    # cabeza lisa de maniquí con el visor de SERA
    d.ellipse([hx - 5, hy - 6, hx + 5, hy + 6], fill=3)
    d.arc([hx - 5, hy - 6, hx + 5, hy + 6], 280, 60, fill=4)
    d.line([(hx + 1, hy), (hx + 5, hy)], fill=8); d.point((hx, hy), fill=7)
    # pierna y brazo de adelante
    d.line([(17, hipy), (17 - sb * 0.6, hipy + 8), (17 - sb, 46 - (2 if salto else 0))], fill=3, width=4)
    d.line([(19, 16 + bob), (19 + sa * 0.6, 23 + bob), (19 + sa, 29 + bob)], fill=3, width=3)
    for (jx, jy) in [(19, 16 + bob), (17 - sb * 0.6, hipy + 8)]:               # articulaciones
        d.ellipse([jx - 1, jy - 1, jx + 1, jy + 1], fill=6)
    a = np.array(im)
    # contorno oscuro alrededor de todo lo dibujado
    m = a > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    a[o & ~m] = 1
    return a

frames = [[maniqui(0)] * 1 + [maniqui(0.05)] * 3,
          [maniqui(f) for f in (1, 0, -1, 0)],
          [maniqui(0, 1), maniqui(0, 1), maniqui(0, 2), maniqui(0, 2)]]
sheet = np.zeros((48 * 3, 32 * 4), np.uint8)
for r, row in enumerate(frames):
    for k, fr in enumerate(row):
        sheet[r*48:(r+1)*48, k*32:(k+1)*32] = fr
save_png(sheet, PAL2, "res/sprite/sera.png")

ch = np.zeros((8, 32), np.uint8)
for k in range(4):
    t = np.zeros((8, 8), np.uint8)
    t[2:6, 1:7] = 7; t[3:5, 0:8] = 8; t[3:5, 2 + (k % 2) * 2:5 + (k % 2) * 2] = 4
    if k >= 2: t[[1, 6], 3 + k - 2] = 8
    ch[:, k*8:(k+1)*8] = t
save_png(ch, PAL2, "res/sprite/chispa.png")

# --- paletas para C ----------------------------------------------------------------------------------------------
def vdp(c):   # 0000 BBB0 GGG0 RRR0
    r, gg, b = (L.index(v) for v in c)
    return (b << 9) | (gg << 5) | (r << 1)
with open(os.path.join(ROOT, "inc/paletas_gen.h"), "w") as f:
    f.write("/* Generado por tools/art/gen_provisional.py: no editar a mano. */\n#pragma once\n#include <genesis.h>\n\n")
    for n, p in (("pal_sala", PAL0), ("pal_ciudad", PAL1), ("pal_sera", PAL2)):
        f.write(f"static const u16 {n}[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in p) + "};\n")
print("listo")
