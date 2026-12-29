#!/usr/bin/env python3
"""Arte provisional de Manikin, dibujado por código (todo original).

Genera:
  res/gfx/sala_prueba.png   sala de prueba (plano A), 1280x512, 16 colores (PAL0)
  res/gfx/ciudad.png        fondo de ciudad (plano B), 512x256, 16 colores (PAL1)
  res/sprite/sera.png       SERA (lo dibuja tools/art/sera.py; ver ahí las animaciones)
  res/sprite/chispa.png     disparo Chispa, 8x8, 3 direcciones x 4 cuadros (PAL2)
  src/core/sala_prueba_col.c  mapa de colisión (1 byte por tile 8x8)
  inc/paletas_gen.h         las 3 paletas en formato de la Genesis (0BGR, 3 bits por canal)

Uso: python3 tools/art/gen_provisional.py   (desde la raíz del repo)
"""
import os, numpy as np
from PIL import Image, ImageDraw
import sys; sys.path.insert(0, os.path.dirname(__file__)); import sera

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]   # niveles reales de la Genesis

def g(r, gg, b):   # color de la Genesis a partir de niveles 0..7
    return (L[r], L[gg], L[b])

# --- paletas ------------------------------------------------------------------------------------------------------
PAL0 = [g(0,0,1), g(0,0,1), g(1,1,2), g(2,2,3), g(4,4,5), g(4,3,3), g(5,5,4), g(6,6,5),
        g(1,2,2), g(3,3,4), g(5,5,6), g(1,4,4), g(7,2,5), g(2,6,7), g(2,1,2), g(7,7,7)]   # sala
PAL1 = [g(0,0,1), g(0,0,1), g(1,0,2), g(3,1,3), g(5,2,2), g(0,0,0), g(1,1,1), g(1,1,2),
        g(6,5,2), g(7,6,3), g(2,6,3), g(3,7,4), g(2,2,3), g(4,4,4), g(6,3,6), g(7,7,7)]   # ciudad + texto
# PAL2 (SERA) la define tools/art/sera.py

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
# Sala de prueba de mecánicas (no es un nivel): todo sobre un piso plano en la fila 58 (y = 464).
rect(48, 12, 49, 46, "|"); rect(56, 12, 57, 46, "|")                # columnas para la pared (abajo se pasa)
rect(58, 12, 68, 12, "_")                                           # repisa arriba de las columnas
rect(70, 47, 83, 53, "#")                                           # hueco de barrida: 4 tiles (32 px)
rect(90, 47, 101, 54, "#")                                          # hueco de esfera: 3 tiles (24 px)
rect(110, 30, 146, 31, "#")                                         # entrepiso con la toma de datos y el riel
sala[57][8] = "t"                                                   # toma de red (decorativa)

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

# --- SERA: tools/art/sera.py (maniquí robótico articulado, según los dibujos de Edwin) -----------------------------------------------------
PAL2, PAL2B = sera.build()

# disparo Chispa: una fila por dirección (horizontal, diagonal hacia arriba a la derecha, vertical); las demás salen con el espejo
ch = np.zeros((24, 32), np.uint8)
for k in range(4):
    t = np.zeros((8, 8), np.uint8)
    t[2:6, 1:7] = 8; t[3:5, 0:8] = 9; t[3:5, 2 + (k % 2) * 2:5 + (k % 2) * 2] = 10
    if k >= 2: t[[1, 6], 3 + k - 2] = 9
    ch[0:8, k*8:(k+1)*8] = t
    ch[16:24, k*8:(k+1)*8] = t.T[::-1]
    y, x = np.mgrid[0:8, 0:8] + 0.5
    largo, ancho = ((x - 4) - (y - 4)) / 2 ** .5, ((x - 4) + (y - 4)) / 2 ** .5       # ejes de la bala: a lo largo y a lo ancho
    d = np.zeros((8, 8), np.uint8)
    d[(np.abs(ancho) < 2.2) & (np.abs(largo) < 3.4)] = 8
    d[(np.abs(ancho) < 0.8) & (np.abs(largo) < 5.2)] = 9
    c = -1.0 + (k % 2) * 2
    d[(np.abs(ancho) < 0.8) & (np.abs(largo - c) < 1.5)] = 10
    if k >= 2: d[(np.abs(np.abs(ancho) - 2.8) < 0.3) & (np.abs(largo - (k - 2) * 1.4) < 0.4)] = 9
    ch[8:16, k*8:(k+1)*8] = d
save_png(ch, PAL2, "res/sprite/chispa.png")

# --- objetos de la sala de prueba (PAL3) ---------------------------------------------------------------------------
PAL3 = [g(0,0,0), g(0,0,0), g(1,1,2), g(3,3,4), g(5,5,6), g(7,7,7), g(3,0,0), g(6,1,1), g(7,4,0), g(7,7,2),
        g(1,3,1), g(3,6,2), g(5,2,6), g(0,3,5), g(1,6,7), g(5,7,7)]
YY, XX = np.mgrid[0:16, 0:16].astype(np.float64) + 0.5

def contorno(t):
    m = t > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    t[o & ~m] = 1
    return t

def blanco(k):        # diana sobre un poste: 0 entera, 1 golpeada (destello), 2 rota
    t = np.zeros((16, 16), np.uint8)
    d = np.hypot(XX - 8, YY - 7)
    if k < 2:
        t[13:16, 7:9] = 3
        t[d < 6.5] = 5 if k else 7
        t[d < 4.8] = 5
        t[d < 3.0] = 5 if k else 7
        t[d < 1.3] = 9
    else:
        t[13:16, 7:9] = 3
        for x, y, c in ((3, 9, 7), (12, 10, 5), (5, 13, 7), (10, 13, 3), (8, 11, 9)):
            t[y:y + 2, x:x + 2] = c
    return contorno(t)

def rastreador(k):    # dron alienígena pequeño: cuerpo orgánico verde, ojo violeta, alas que vibran
    t = np.zeros((16, 16), np.uint8)
    e = ((XX - 8) / 6.0) ** 2 + ((YY - 9) / 4.5) ** 2
    t[e < 1] = 11
    t[(e < 1) & (YY > 10)] = 10
    t[np.hypot(XX - 10, YY - 8.5) < 2.2] = 12
    t[np.hypot(XX - 10.5, YY - 8) < 0.8] = 5
    ala = (np.abs(YY - (3 + k)) < 1.2) & (np.abs(XX - 6) < 4 - k)
    t[ala & (t == 0)] = 15 if k else 4
    return contorno(t)

def toma(k):          # 16x8: placa del techo con un conector de datos
    t = np.zeros((8, 16), np.uint8)
    t[0:3, 0:16] = 3; t[0, :] = 4; t[3:5, 3:13] = 2; t[5:7, 6:10] = 14 if k else 13
    if k: t[7, 7:9] = 15
    return contorno(t)

def cable(k):         # 8x8: tramo vertical del cable de datos, con un pulso que baja
    t = np.zeros((8, 8), np.uint8)
    t[:, 3:5] = 14
    t[(k * 4) % 8:(k * 4) % 8 + 2, 3:5] = 15
    t[:, 2] = np.where(np.arange(8) % 4 == k * 2, 13, 0)
    return t

def electrico(k):     # 16x8: piso eléctrico con arcos que saltan
    t = np.zeros((8, 16), np.uint8)
    t[6:8, :] = 2; t[6, ::3] = 9
    xs = range(1, 15, 4) if k else range(3, 15, 4)
    for x in xs:
        t[5, x] = 15; t[4, x + 1] = 14; t[3, x] = 9; t[2, x + 1] = 15 if k else 14
    return t

def hoja(fn, n): return np.concatenate([fn(k) for k in range(n)], axis=1)
save_png(hoja(blanco, 3), PAL3, "res/sprite/blanco.png")
save_png(hoja(rastreador, 2), PAL3, "res/sprite/rastreador.png")
save_png(hoja(toma, 2), PAL3, "res/sprite/toma.png")
save_png(hoja(cable, 2), PAL3, "res/sprite/cable.png")
save_png(hoja(electrico, 2), PAL3, "res/sprite/electrico.png")

# --- HUD (PAL3, la de los objetos, así PAL1 queda entera para el fondo de cada zona): tile 0 fondo opaco del menú;
# luego barras de 0 a 8 px para energía, verde, amarillo y rojo. Índices de PAL3: 1 negro, 2 borde, 3 gris,
# 5 blanco, 11 verde, 9 amarillo, 7 rojo.
hud = []
fondo = np.full((8, 8), 1, np.uint8); fondo[7, :] = 2
hud.append(fondo)
for col in (5, 11, 9, 7):
    for n in range(9):
        t = np.full((8, 8), 1, np.uint8)
        t[1, :] = 3; t[6, :] = 3
        t[2:6, :n] = col
        hud.append(t)
save_png(np.concatenate(hud, axis=1), PAL3, "res/gfx/hud.png")

# --- paletas para C ----------------------------------------------------------------------------------------------
def vdp(c):   # 0000 BBB0 GGG0 RRR0
    r, gg, b = (L.index(v) for v in c)
    return (b << 9) | (gg << 5) | (r << 1)
with open(os.path.join(ROOT, "inc/paletas_gen.h"), "w") as f:
    f.write("/* Generado por tools/art/gen_provisional.py: no editar a mano. */\n#pragma once\n#include <genesis.h>\n\n")
    for n, p in (("pal_sala", PAL0), ("pal_ciudad", PAL1), ("pal_sera", PAL2), ("pal_sera_danada", PAL2B),
                 ("pal_objetos", PAL3)):
        f.write(f"static const u16 {n}[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in p) + "};\n")
print("listo")

# --- fuente del HUD (PAL3): la de SGDK con fondo opaco (negro, 1), para que el fondo no se vea detrás de las letras
_f = np.array(Image.open(os.path.join(ROOT, "third_party/SGDK/res/image/font_default.png")))
_f = np.where(_f == 0, 1, 5).astype(np.uint8)
save_png(_f, PAL3, "res/gfx/fuente.png")
