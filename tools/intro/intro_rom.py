#!/usr/bin/env python3
"""Pasa las tomas aprobadas de la intro a recursos de la ROM (res/intro/ y inc/intro_gen.h).

Tomas fijas: se parte de la vista previa de la Genesis que Edwin aprobó (docs/img/intro/*_genesis.png, 320x224 con
la franja negra de arriba y el lugar del texto abajo). Esa imagen ya tiene colores de 9 bits y cada tile usa una de
4 paletas, así que aquí solo se vuelven a armar las 4 paletas (cada tile a la que menos crece) y se guarda el PNG
indexado de 64 colores que rescomp lee (índice = paleta x 16 + color; el color 0 es el negro del fondo).
La paleta 3 guarda en 1 a 4 los colores de la fuente del menú (blanco, cian, gris y negro del contorno): el texto de
la intro usa esa misma fuente, en el plano A, debajo de la imagen.

Túnel (escena 5): sale de tools/intro/esc5_tunel.py (rom.npz): plano B con los 15 colores que giran en PAL0, plano A
con las fibras sueltas en PAL2, las 7 fases de las dos paletas y el cometa de SERA como sprite en PAL3.

Uso: python3 tools/intro/esc5_tunel.py /tmp/e5 && python3 tools/intro/intro_rom.py /tmp/e5/rom.npz
"""
import os, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
DOC = os.path.join(RAIZ, "docs/img/intro")
RES = os.path.join(RAIZ, "res/intro")
TUNEL = sys.argv[1] if len(sys.argv) > 1 else "/tmp/e5/rom.npz"

# (nombre en la ROM, archivo aprobado)
TOMAS = [
    ("orbita", "esc1_orbita_genesis.png"),
    ("servidores", "esc2_servidores_genesis.png"),
    ("puerto", "esc3_puerto_genesis.png"),
    ("haz", "esc3_haz_genesis.png"),
    ("corte0", "esc4_corte_genesis_0.png"),
    ("corte1", "esc4_corte_genesis_1.png"),
    ("corte2", "esc4_corte_genesis_2.png"),
    ("dormida", "esc6_amplia_dormida_genesis.png"),
    ("despierta", "esc6_amplia_genesis.png"),
    ("cerca", "esc6_cerca_genesis.png"),
]
# fuente del menú (tools/menu/menu_res.py): blanco, cian, gris, negro en PAL3 1..4
TEXTO = [(7, 7, 7), (3, 6, 7), (4, 5, 5), (0, 0, 0)]


def a9(rgb8):
    """RGB de 8 bits (niveles de la Genesis) -> (r, g, b) de 3 bits."""
    return tuple(int(round(v / 255 * 7)) for v in rgb8)


def palabra(c):
    r, g, b = c
    return (b << 9) | (g << 5) | (r << 1)


def armar(img8):
    """img8: (168, 320, 3) uint8 con colores de la Genesis -> (índices 168x320 con paleta*16, 4 paletas de 16)."""
    h, w = img8.shape[:2]
    q = np.zeros((h, w), np.int32)
    col = (np.rint(img8 / 255 * 7)).astype(np.int32)
    clave = col[..., 0] * 64 + col[..., 1] * 8 + col[..., 2]
    tiles = []
    for ty in range(h // 8):
        for tx in range(w // 8):
            s = set(np.unique(clave[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]).tolist()) - {0}
            tiles.append((ty, tx, s))
    pals = [set(), set(), set(), set()]
    fijos3 = [c[0] * 64 + c[1] * 8 + c[2] for c in TEXTO[:3]]
    cupo = [15, 15, 15, 11]                     # la paleta 3 guarda 4 colores para el texto
    asig = {}
    sobra = 0
    for ty, tx, s in sorted(tiles, key=lambda t: -len(t[2])):
        mejor = None
        for p in range(4):
            u = pals[p] | s
            n = len(u - (set(fijos3) if p == 3 else set()))
            crece = len(u) - len(pals[p])
            if n <= cupo[p] and (mejor is None or crece < mejor[0]): mejor = (crece, p)
        if mejor is None:
            # no cabe entero en ninguna: va a la que más colores ya comparte, y los que faltan se aproximan
            p = max(range(4), key=lambda k: len(pals[k] & s))
            sobra += 1
        else:
            p = mejor[1]
            pals[p] |= s
        asig[(ty, tx)] = p
    tablas = []
    for p in range(4):
        lista = sorted(pals[p] - (set(fijos3) if p == 3 else set()), key=lambda k: (k // 64 + (k // 8) % 8 + k % 8))
        if p == 3:
            lista = [TEXTO[0], TEXTO[1], TEXTO[2], TEXTO[3]] + [(k // 64, (k // 8) % 8, k % 8) for k in lista]
        else:
            lista = [(k // 64, (k // 8) % 8, k % 8) for k in lista]
        lista = lista[:15]
        tablas.append([(0, 0, 0)] + lista + [(0, 0, 0)] * (15 - len(lista)))
    for (ty, tx), p in asig.items():
        t = np.array(tablas[p][1:], float)
        bloque = col[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(-1, 3)
        d = ((bloque[:, None, :] - t[None]) ** 2).sum(-1)
        i = d.argmin(1) + 1
        i[(bloque == 0).all(1)] = 0               # negro puro: el color 0 (fondo)
        if p == 3:
            i[i == 4] = 0                          # el negro del contorno también vale como fondo
        q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = (p * 16 + i).reshape(8, 8)
    return q, tablas, sobra


def guardar_png(q, tablas, ruta):
    im = Image.fromarray(q.astype(np.uint8), "P")
    flat = []
    for t in tablas:
        for c in t: flat += [v * 36 + v // 2 for v in c]
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(ruta)


def contar_tiles(q):
    v = set()
    for ty in range(q.shape[0] // 8):
        for tx in range(q.shape[1] // 8):
            b = (q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] & 15).astype(np.uint8)
            v.add(min(b.tobytes(), b[:, ::-1].tobytes(), b[::-1].tobytes(), b[::-1, ::-1].tobytes()))
    return len(v)


def cometa():
    """Cometa de SERA, 32x32, colores 5..15 de la PAL3 del túnel: punto blanco, brillo cian y estela hacia abajo a la
    izquierda (de donde viene)."""
    rampa = [(1, 2, 3), (1, 3, 4), (1, 4, 5), (2, 5, 6), (2, 5, 7), (3, 6, 7), (4, 7, 7), (5, 7, 7), (6, 7, 7), (7, 7, 7)]
    y, x = np.mgrid[0:32, 0:32] + 0.5
    cx, cy = 21.0, 11.0
    vx, vy = -0.8, 0.6
    dlon = (x - cx) * vx + (y - cy) * vy
    dlat = np.abs((x - cx) * (-vy) + (y - cy) * vx)
    estela = np.exp(-(dlat / (1.0 + np.clip(dlon, 0, None) * 0.12)) ** 2) * np.exp(-np.clip(dlon, 0, None) / 9) * (dlon > 0)
    d = np.hypot(x - cx, y - cy)
    v = np.exp(-(d / 2.2) ** 2) * 1.6 + np.exp(-(d / 5.5) ** 2) * 0.5 + estela * 0.9
    i = np.clip((v * len(rampa)).astype(int), 0, len(rampa))
    q = np.where(i > 0, 4 + i, 0)
    return q, rampa


def main():
    os.makedirs(RES, exist_ok=True)
    res = ["# Intro: lo genera tools/intro/intro_rom.py desde las tomas aprobadas por Edwin (17 dic). No editar a mano."]
    h = ["/* Generado por tools/intro/intro_rom.py: no editar a mano. Solo lo incluye src/intro.c. */", "#pragma once"]
    for nombre, archivo in TOMAS:
        img = np.asarray(Image.open(os.path.join(DOC, archivo)).convert("RGB"))[8:176]
        q, tablas, sobra = armar(img)
        guardar_png(q, tablas, os.path.join(RES, nombre + ".png"))
        res.append(f'IMAGE img_in_{nombre} "intro/{nombre}.png" BEST ALL')
        print(f"{nombre:11s} tiles {contar_tiles(q):4d}  tiles que no cupieron enteros: {sobra}")
    # túnel
    d = np.load(TUNEL)
    pal_b = np.rint(d["pal_b"] * 7).astype(int)
    pal_a = np.rint(d["pal_a"] * 7).astype(int)
    qb = d["idx"].astype(np.int32)
    qa = np.where(d["idx_a"] > 0, 32 + d["idx_a"], 0).astype(np.int32)
    q_com, rampa = cometa()
    t3 = [(0, 0, 0)] + TEXTO + rampa
    t3 += [(0, 0, 0)] * (16 - len(t3))
    tablas = [[tuple(c) for c in pal_b[0]], [(0, 0, 0)] * 16, [tuple(c) for c in pal_a[0]], t3]
    guardar_png(qb, tablas, os.path.join(RES, "tunel_b.png"))
    guardar_png(qa, tablas, os.path.join(RES, "tunel_a.png"))
    guardar_png(np.where(q_com > 0, 48 + q_com, 0), tablas, os.path.join(RES, "cometa.png"))
    res.append('IMAGE img_in_tunel_b "intro/tunel_b.png" BEST ALL')
    res.append('IMAGE img_in_tunel_a "intro/tunel_a.png" BEST ALL')
    res.append('SPRITE spr_in_cometa "intro/cometa.png" 4 4 NONE 0')
    print(f"túnel       tiles B {contar_tiles(qb)}  A {contar_tiles(qa)}")
    h.append(f"#define TUNEL_FASES {len(pal_b)}")
    h.append("static const u16 tunel_pal_b[TUNEL_FASES][16] = {")
    for f in pal_b: h.append("    { " + ", ".join("0x%03X" % palabra(tuple(c)) for c in f) + " },")
    h.append("};")
    h.append("static const u16 tunel_pal_a[TUNEL_FASES][16] = {")
    for f in pal_a: h.append("    { " + ", ".join("0x%03X" % palabra(tuple(c)) for c in f) + " },")
    h.append("};")
    h.append("static const u16 tunel_pal_3[16] = { " + ", ".join("0x%03X" % palabra(c) for c in t3) + " };")
    open(os.path.join(RAIZ, "res/cine.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(RAIZ, "inc/intro_gen.h"), "w").write("\n".join(h) + "\n")


if __name__ == "__main__":
    main()
