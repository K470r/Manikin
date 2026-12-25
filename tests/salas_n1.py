#!/usr/bin/env python3
"""Las 25 salas del nivel 1 en la ROM real: entra a cada una y compara lo que se ve con su arte (res/gfx/n1_*.png).
Salta si una sala se carga con los tiles rotos, por ejemplo por falta de RAM para descomprimirlos.

Uso: python3 tests/salas_n1.py ROM CORE HARNESS SALIDA"""
import os
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.argv = sys.argv[:5]
import largo as L            # noqa: E402
import escenas as E          # noqa: E402
from PIL import Image        # noqa: E402

PRIMERA = 13                 # SALA_N1_PRIMERA (inc/core/sala.h)
TOPE = 0.12                  # parte distinta permitida: enemigos, SERA, objetos y colores animados


def main():
    os.makedirs(E.OUT, exist_ok=True)
    ids = open(os.path.join(L.RAIZ, "inc", "core", "nivel1_ids.h")).read()
    nombres = [n.lower() for n in re.findall(r"SALA_N1_(\w+)", ids.split("#define N1_IDS")[1].split("\n")[0])]
    cx, cy = L.simbolo("cam_x"), L.simbolo("cam_y")
    # Obj ocupa 26 bytes y empieza por su tipo; los enemigos son los tipos 0 a 5
    objs, cuantos, sprs = L.campo("obj"), L.campo("n_obj"), L.simbolo("spr_obj")
    tam = L.campo("obj[1]") - objs
    lugares, sin_ver = {}, []

    def una(k):
        # se pasa antes por una sala larga: al salir de ella tiene que devolver su RAM
        r = L.Recorrido(f"n1_{k}", L.SALA_L1 - E.SALA_INICIO)
        r.menu(sala=PRIMERA + k - L.SALA_L1).nada(30)
        r.ord.append(f"ram@{r.t - 1}")
        t = r.t
        r.foto(nombres[k]).nada(1)
        im = np.asarray(r.correr(0)[0][0])
        d = bytearray(open(os.path.join(E.OUT, f"{r.nombre}_{t - 1}.ram"), "rb").read()); d[0::2], d[1::2] = d[1::2], d[0::2]
        x, y = (max(struct.unpack(">i", d[a:a + 4])[0], 0) for a in (cx, cy))
        n = d[cuantos]
        en = [i for i in range(n) if d[objs + i * tam] <= 5]
        if any(not any(d[sprs + i * 4:sprs + i * 4 + 4]) for i in en): sin_ver.append(nombres[k])
        if en: lugares[nombres[k]] = f"{len(en)} en {d[L.simbolo('n_lug')]}"
        p = Image.open(os.path.join(L.RAIZ, "res", "gfx", f"n1_{nombres[k]}.png"))
        q = np.s_[y + 16:y + 224, x:x + 320]                    # sin el HUD
        v, a = L.Comparador.niveles(np.asarray(p.convert("RGB")))[q], (np.asarray(p) % 16 > 0)[q]
        mal = ((im[16:] >> 5) != v).any(-1) & a
        return mal.sum() / max(a.sum(), 1), im

    with ThreadPoolExecutor(3) as ex: res = list(ex.map(una, range(len(nombres))))
    E.hoja([(Image.fromarray(im), f"{n} {m:.0%}") for n, (m, im) in zip(nombres, res)], os.path.join(E.OUT, "salas_n1.png"), cols=5)
    malas = [f"{n}: {m:.0%} distinto de su arte" for n, (m, _) in zip(nombres, res) if m > TOPE]
    print("  distinto de su arte: " + ", ".join(f"{n} {m:.0%}" for n, (m, _) in zip(nombres, res)))
    print("  enemigos y lugares de VRAM: " + ", ".join(f"{n} {v}" for n, v in lugares.items()))
    malas += [f"{n}: hay enemigos sin VRAM para su dibujo" for n in sin_ver]
    if malas: sys.exit("FALLA:\n" + "\n".join(malas))
    print(f"PASS: {len(nombres)} salas del nivel 1 iguales a su arte")


if __name__ == "__main__":
    main()
