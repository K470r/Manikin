#!/usr/bin/env python3
"""Pasa las tres tomas nuevas de la intro (aprobadas por Edwin el 17 y 18 dic) a recursos de la ROM:
res/intro_nueva/*.png, res/intro_nueva.res e inc/intro_nueva_gen.h.

Igual que el prólogo (tools/intro/prologo_rom.toma): la imagen aprobada es la base y cada cuadro solo cambia los
tiles donde el render se movió.
- lab: el festejo; s1 baja los brazos a la altura de la cabeza y las dos copas suben (POSE=1 de esc0_laboratorio.py).
- agujero: el hilo azul avanza desde la izquierda hasta la antena y luego crecen los anillos (FASE de esc_agujero.py).
- nucleo: las seis anclas se clavan una por una en la roca (FASE de esc_nucleo_nave.py).

Entradas guardadas en tools/intro/datos/intro/ (renders reducidos a 320x168, antes de la Genesis).
Uso: python3 tools/intro/intro_nueva_rom.py
"""
import os, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
import prologo_rom as pr

DATOS = os.path.join(AQUI, "datos", "intro")
DOC = os.path.join(RAIZ, "docs/img/intro")
RES = os.path.join(RAIZ, "res/intro_nueva")

TOMAS = {
    "lab": ("esc0_laboratorio_genesis.png", "lab_base.png", ["lab_p1.png"]),
    "agujero": ("esc_agujero_genesis.png", "agujero_base.png",
                [f"agujero_f{f}.png" for f in ("0.12", "0.3", "0.48", "0.66", "0.84", "1.0", "1.35", "1.7")]),
    "nucleo": ("esc_nucleo_nave_genesis.png", "nucleo_base.png",
               [f"nucleo_f{f}.png" for f in range(6)]),
}


def main():
    os.makedirs(RES, exist_ok=True)
    res = ["# Intro, tomas nuevas: lo genera tools/intro/intro_nueva_rom.py. No editar a mano."]
    h = ["/* Generado por tools/intro/intro_nueva_rom.py: no editar a mano. Solo lo incluye src/intro.c. */",
         "#pragma once",
         "/* cuadros: [n, (fila << 6 | columna, atributo) x n]; fila y columna dentro de la imagen de 40x21 tiles */"]
    for nombre, (aprob, ref, cuadros) in TOMAS.items():
        base8 = np.asarray(Image.open(os.path.join(DOC, aprob)).convert("RGB"))[8:176]
        pr.toma(nombre, base8, pr.cargar(os.path.join(DATOS, ref)),
                [pr.cargar(os.path.join(DATOS, c)) for c in cuadros], 0.02, h, res,
                prefijo="inn", carpeta="intro_nueva", res_dir=RES,
                compresion="NONE")     # sin comprimir: la primera toma carga al instante y START la salta enseguida
    open(os.path.join(RAIZ, "res/intro_nueva.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(RAIZ, "inc/intro_nueva_gen.h"), "w").write("\n".join(h) + "\n")


if __name__ == "__main__":
    main()
