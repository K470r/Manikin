#!/usr/bin/env python3
"""Escena precalculada de prueba: el emblema de SERA girando y cambiando de tamaño (rotación + escala tipo "modo 7").

Todo el cálculo pasa aquí, en el PC, con numpy. La Genesis solo copia por DMA los tiles de cada cuadro (4,5 KB)
durante el borrado vertical, alternando dos bancos de VRAM para que no se rompa la imagen.

Salidas:
  res/precalc/emblema.bin   N cuadros seguidos; cada cuadro = TW*TH tiles de 8x8 a 4 bits (32 bytes por tile), en
                            orden de filas de tiles (el orden en que VDP_fillTileMapRectInc los pone en pantalla)
  inc/emblema_gen.h         tamaño, número de cuadros y la paleta (PAL3)
  docs/img/emblema_*.png    algunos cuadros para revisar a ojo

Uso: python3 tools/precalc/emblema.py   (desde la raíz del repo)
"""
import os, numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
def g(r, gg, b): return (L[r], L[gg], L[b])
PAL3 = [g(0,0,0), g(0,0,1), g(1,1,3), g(2,2,4), g(3,4,5), g(5,5,6), g(0,3,5), g(1,5,7), g(4,7,7), g(7,7,7),
        g(1,4,1), g(3,7,2), g(4,1,5), g(7,4,1), g(2,1,3), g(7,7,7)]

N = 64              # cuadros del ciclo (se repite)
TW = TH = 12        # 96x96 píxeles = 144 tiles = 4608 bytes por cuadro (< 7,2 KB de DMA por borrado vertical)
S = 192             # resolución de la imagen fuente

# --- el emblema fuente (original): ojo de SERA en un marco hexagonal, un cable de red que baja y una mancha
#     alienígena que muerde el marco. Asimétrico para que se note el giro. ----------------------------------------
y, x = np.mgrid[0:S, 0:S].astype(np.float64)
cx = cy = S / 2 - 0.5
dx, dy = x - cx, y - cy
r = np.hypot(dx, dy)
ang = np.arctan2(dy, dx)
src = np.zeros((S, S), np.uint8)
# hexágono (distancia "hexagonal")
hexd = np.maximum(np.abs(dx) * 0.8660 + np.abs(dy) * 0.5, np.abs(dy))
src[(hexd < 92) & (hexd >= 80)] = 4
src[(hexd < 82) & (hexd >= 78)] = 3
src[(hexd < 92) & (hexd >= 89)] = 5
# placas en el marco
for k in range(6):
    a = k * np.pi / 3
    px, py = np.cos(a) * 85, np.sin(a) * 85
    src[np.hypot(dx - px, dy - py) < 5] = 2
src[(hexd < 78)] = 2
# ojo
eye = (dx / 62) ** 2 + (dy / 34) ** 2
src[eye < 1] = 9
src[(eye < 1) & (eye >= 0.86)] = 3
iris = r < 26
src[iris] = 6
src[r < 20] = 7
src[r < 11] = 1
src[np.hypot(dx - 6, dy + 7) < 5] = 8      # brillo
src[np.hypot(dx + 7, dy - 6) < 2.5] = 8
# cable de red: baja desde el ojo hasta el borde, con nodos
cable = (np.abs(dx - 0) < 3) & (dy > 34) & (dy < 92)
src[cable] = 7
for ny in (50, 66, 82):
    src[np.hypot(dx, dy - ny) < 5] = 8
    src[np.hypot(dx, dy - ny) < 2.5] = 9
src[(np.abs(dy - 66) < 2) & (dx > 0) & (dx < 30)] = 7
src[np.hypot(dx - 30, dy - 66) < 4] = 13
# mancha alienígena arriba a la derecha
blob = np.hypot(dx - 55, dy + 60) < 24 + 4 * np.sin(ang * 5)
src[blob & (hexd > 60)] = 11
src[(np.hypot(dx - 55, dy + 60) < 14) & (hexd > 60)] = 10
src[np.hypot(dx - 50, dy + 66) < 4] = 12
# contorno oscuro
m = src > 0
o = np.zeros_like(m)
o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
src[o & ~m] = 1

# --- rotación + escala, cuadro por cuadro (muestreo inverso, vecino más cercano: conserva los índices) -------------
W, H = TW * 8, TH * 8
v, u = np.mgrid[0:H, 0:W].astype(np.float64)
u -= W / 2 - 0.5; v -= H / 2 - 0.5
frames = []
for k in range(N):
    t = 2 * np.pi * k / N
    esc = 0.72 + 0.20 * np.sin(2 * t)                 # "respira" dos veces por vuelta
    ca, sa = np.cos(-t), np.sin(-t)
    f = (S / W) / esc
    sx = (ca * u - sa * v) * f + cx
    sy = (sa * u + ca * v) * f + cy
    ix, iy = np.rint(sx).astype(int), np.rint(sy).astype(int)
    ok = (ix >= 0) & (ix < S) & (iy >= 0) & (iy < S)
    fr = np.zeros((H, W), np.uint8)
    fr[ok] = src[iy[ok], ix[ok]]
    frames.append(fr)

def tiles(fr):   # filas de tiles, cada tile 8 filas de 4 bytes (píxel izquierdo en el nibble alto)
    out = bytearray()
    for ty in range(TH):
        for tx in range(TW):
            t = fr[ty*8:ty*8+8, tx*8:tx*8+8]
            for row in t:
                for p in range(0, 8, 2):
                    out.append((int(row[p]) << 4) | int(row[p + 1]))
    return out

blob_bytes = b"".join(tiles(f) for f in frames)
assert len(blob_bytes) == N * TW * TH * 32
open(os.path.join(ROOT, "res/precalc/emblema.bin"), "wb").write(blob_bytes)

def vdp(c):
    r_, g_, b_ = (L.index(v_) for v_ in c)
    return (b_ << 9) | (g_ << 5) | (r_ << 1)
with open(os.path.join(ROOT, "inc/emblema_gen.h"), "w") as fh:
    fh.write("/* Generado por tools/precalc/emblema.py: no editar a mano. */\n#pragma once\n#include <genesis.h>\n\n")
    fh.write(f"#define EMBLEMA_CUADROS {N}\n#define EMBLEMA_TW {TW}\n#define EMBLEMA_TH {TH}\n")
    fh.write(f"#define EMBLEMA_TILES ({TW} * {TH})\n#define EMBLEMA_BYTES_CUADRO ({TW} * {TH} * 32)\n\n")
    fh.write("static const u16 pal_emblema[16] = {" + ", ".join(f"0x{vdp(c):03X}" for c in PAL3) + "};\n")

os.makedirs(os.path.join(ROOT, "docs/img"), exist_ok=True)
flat = [c for col in PAL3 for c in col]
tira = np.concatenate([frames[k] for k in (0, 8, 16, 24, 32)], axis=1)
im = Image.fromarray(tira, "P"); im.putpalette(flat)
im.resize((tira.shape[1] * 2, tira.shape[0] * 2), Image.NEAREST).save(os.path.join(ROOT, "docs/img/emblema_cuadros.png"))
print(f"{N} cuadros, {len(blob_bytes)} bytes")
