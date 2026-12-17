#!/usr/bin/env python3
"""Prólogo, momento 2: arma la vista de SERA con las cuatro cámaras de seguridad (renders de pro2_camaras.py).

Cada cámara pasa a blanco y negro de cámara de seguridad con un tinte frío; el rojo de los invasores se conserva
(es lo que SERA busca). Encima: grano, líneas de barrido, el número de la cámara, la hora y el punto rojo de
grabación, en una letra de 3x5 dibujada aquí (sin palabras de idioma). Alrededor de cada cámara, las esquinas cian
de la vista de SERA. Sale el cuadro de cine y su paso a la Genesis.

Las cámaras van en tiles enteros (144x72, en x 8 y 168, y 8 y 88 de la imagen) para que la ROM pueda tapar cada una
con estática tile por tile; las esquinas cian y la rejilla quedan en los tiles de entre medio.
componer(seg, rec) arma el cuadro con el reloj adelantado seg segundos y el punto de grabación prendido o apagado:
tools/intro/prologo_rom.py lo usa para sacar los tiles que cambian. estatica(n) da n tiles de nieve.

Uso: python3 tools/intro/pro2_hud.py DIR_RENDERS [SALIDA_DIR]
"""
import sys, os
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun, genesis

FW, FH = 144, 72
POS = [(8, 8), (168, 8), (8, 88), (168, 88)]
CAMS = [("03", 23 * 3600 + 47 * 60 + 8), ("07", 23 * 3600 + 47 * 60 + 8), ("11", 23 * 3600 + 47 * 60 + 9),
        ("14", 23 * 3600 + 47 * 60 + 9)]
TINTE = np.array([0.82, 0.95, 0.9])
CIAN = np.array([0.3, 0.85, 1.0])

LETRA = {   # 3x5, filas de arriba abajo
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "011", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
    ":": ["000", "010", "000", "010", "000"], " ": ["000"] * 5,
    "C": ["111", "100", "100", "100", "111"], "A": ["010", "101", "111", "101", "101"],
    "M": ["101", "111", "111", "101", "101"],
}


def escribir(img, x, y, txt, color):
    for ch in txt:
        g = LETRA[ch]
        for j, fila in enumerate(g):
            for i, b in enumerate(fila):
                if b == "1":
                    img[y + j + 1, x + i + 1] = 0.0          # sombra
        for j, fila in enumerate(g):
            for i, b in enumerate(fila):
                if b == "1":
                    img[y + j, x + i] = color
        x += 4


def camara(ruta, semilla):
    a = np.asarray(Image.open(ruta).convert("RGB"), float) / 255.0
    lin = comun.a_lineal(a)
    luma = lin @ np.array([0.3, 0.55, 0.15])
    rojo = np.clip(lin[..., 0] - np.maximum(lin[..., 1], lin[..., 2]) * 3.0, 0, None) * 2.2
    mono = luma[..., None] * TINTE
    out = mono + rojo[..., None] * np.array([1.6, 0.05, 0.02])
    out = comun.a_srgb(out * 1.5)
    out = np.clip((out - 0.04) * 1.15, 0, 1)
    peq = genesis.reducir(out, FW, FH)
    rr = np.random.default_rng(semilla)
    peq = peq + rr.normal(0, 0.035, peq.shape[:2])[..., None]
    peq[1::2] *= 0.82                                         # líneas de barrido
    yy, xx = np.mgrid[0:FH, 0:FW]
    v = 1 - 0.45 * (((xx - FW / 2) / (FW / 2)) ** 2 + ((yy - FH / 2) / (FH / 2)) ** 2) * 0.5
    return np.clip(peq * v[..., None], 0, 1)


_feeds = {}


def hora(t):
    return "%02d:%02d:%02d" % (t // 3600 % 24, t // 60 % 60, t % 60)


def componer(ent, seg=0, rec=True):
    img = np.zeros((comun.H, comun.W, 3))
    for k, ((num, t0), (x, y)) in enumerate(zip(CAMS, POS)):
        if (ent, k) not in _feeds: _feeds[(ent, k)] = camara(os.path.join(ent, "cam%s.png" % num), k)
        f = _feeds[(ent, k)].copy()
        escribir(f, 4, 3, "CAM " + num, np.array([0.92, 0.95, 0.92]))
        escribir(f, 4, FH - 9, hora(t0 + seg), np.array([0.85, 0.88, 0.85]))
        f[3:8, FW - 9:FW - 4] = np.array([1.0, 0.1, 0.05]) if rec else f[3:8, FW - 9:FW - 4] * 0.5
        img[y:y + FH, x:x + FW] = f
        # esquinas cian de la vista de SERA, 1 px afuera de la imagen
        for (cx, cy, dx, dy) in ((x - 2, y - 2, 1, 1), (x + FW + 1, y - 2, -1, 1), (x - 2, y + FH + 1, 1, -1),
                                 (x + FW + 1, y + FH + 1, -1, -1)):
            for t in range(9):
                img[cy, cx + dx * t] = CIAN
                img[cy + dy * t, cx] = CIAN
    # rejilla tenue de datos entre cámaras
    img[84, 20:300:4] = CIAN * 0.5
    img[20:150:4, 160] = CIAN * 0.5
    return img


def estatica(n, semilla=5):
    """n tiles de nieve de cámara sin señal (8x8 RGB), con las líneas de barrido y el mismo tinte."""
    rr = np.random.default_rng(semilla)
    v = rr.random((n, 8, 8)) ** 1.6 * 0.95
    v[:, 1::2] *= 0.75
    return np.clip(v[..., None] * TINTE, 0, 1)


if __name__ == "__main__":
    ENT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/pro2"
    OUT = sys.argv[2] if len(sys.argv) > 2 else ENT
    os.makedirs(OUT, exist_ok=True)
    img = componer(ENT)
    genesis.guardar(os.path.join(OUT, "camaras_cuadro.png"), img)
    g = genesis.a_genesis(img, fuerza=0.04, negro=0.02)
    pant = comun.formato_cine(g["prev"])
    genesis.guardar(os.path.join(OUT, "camaras_genesis.png"), pant)
    genesis.guardar(os.path.join(OUT, "camaras_genesis_x3.png"), pant, 3)
    print("tiles", g["tiles"])
