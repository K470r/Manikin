#!/usr/bin/env python3
"""Comprueba que el título muestra cuadros completos de la escena precalculada (sin mezcla de dos cuadros).
Corre el arnés con capturas seguidas y compara la zona del emblema con cada cuadro de res/precalc/emblema.bin.
Uso: python3 tests/check_emblema.py PREFIJO   (usa el arnés y el núcleo de tests/run_headless_emulator_test.sh)"""
import os, subprocess, sys, numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
N, TW, TH = 64, 12, 12
X0, Y0 = (40 - TW) // 2 * 8, 3 * 8
b = np.frombuffer(open(os.path.join(ROOT, "res/precalc/emblema.bin"), "rb").read(), np.uint8).reshape(N, TH, TW, 8, 4)
idx = np.zeros((N, TH, TW, 8, 8), np.uint8); idx[..., 0::2] = b >> 4; idx[..., 1::2] = b & 15
fr = idx.transpose(0, 1, 3, 2, 4).reshape(N, TH * 8, TW * 8)
# índices 0 y 1 se confunden con el fondo (mismo color): se comparan solo los píxeles de índice >= 2
pref = sys.argv[1] + "emb_"
core = os.environ.get("CORE", os.path.join(ROOT, "third_party/genesis_plus_gx_libretro.so"))
shots = list(range(80, 100))
subprocess.run([os.path.join(ROOT, "tests/.tmp/harness"), core, os.path.join(ROOT, "out/rom.bin"), "101",
                ",".join(f"shot@{n}" for n in shots), pref], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
prev = None; fallas = 0
for n in shots:
    im = np.array(Image.open(f"{pref}{n}.ppm")).astype(int)[Y0:Y0 + TH * 8, X0:X0 + TW * 8]
    bg = im[0, 0]                      # esquina: siempre fondo
    vis = np.abs(im - bg).sum(2) > 0
    err = [int(((fr[k] >= 2) != vis).sum()) for k in range(N)]
    k = int(np.argmin(err))
    if err[k] != 0: print(f"cuadro {n}: no coincide con ningún cuadro precalculado ({err[k]} píxeles)"); fallas += 1
    if prev is not None and k != (prev + 1) % N: print(f"cuadro {n}: salto de {prev} a {k}"); fallas += 1
    prev = k
if fallas: sys.exit("FAIL: escena precalculada")
print(f"PASS: escena precalculada ({len(shots)} capturas seguidas, cuadros completos y en orden)")
