#!/usr/bin/env python3
"""En qué se va la CPU, en líneas por cuadro (262 = un cuadro). Pide una ROM con el medidor:
    make clean && make EXTRA_FLAGS=-DPERFIL && python3 tests/perfil.py ROM CORE HARNESS SALIDA
Dice el promedio de cada etapa y cómo fue el peor cuadro de cada recorrido. Es para mirar: no aprueba ni falla."""
import os
import struct
import sys
from concurrent.futures import ThreadPoolExecutor

import largo as L
E = L.E

ETAPAS = ["VBLANK", "MUNDO", "SCROLL", "FONDO", "CICLOS", "HUMO", "DIBUJAR", "HUD", "SPRITES", "HITOS"]


def recorridos():
    p = E.SALA_INICIO
    for nombre, sala in (("bodega", 2), ("ventas", 3)):
        r = L.Recorrido(nombre, L.SALA_L1 + sala - p); r.nada(120)
        for d in ("right", "left"):
            for _ in range(8): L.corre_saltando(r, d, 60, 60)
            if d == "right": r.nada(60)
        yield r
    r = L.Recorrido("atrio", L.SALA_L1 + 4 - p); r.nada(100)
    L.ruta(r, "DA20 DAS26 S34 -30 S14 DS46 -30 I20 -30 DA36 DAS60 -30 IA20 IAS26 S34 -30 IS60 -30 I8 IS60 -30")
    yield r


def main():
    os.makedirs(E.OUT, exist_ok=True)
    dir_, rs = L.simbolo("perfil"), list(recorridos())
    for r in rs: r.nada(1); r.ord.append(f"ram@{r.t}"); r.nada(2)
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda r: r.correr(0), rs))
    print(f"{'recorrido':16s}" + "".join(f"{e:>8s}" for e in ETAPAS) + "   TOTAL")
    for r in rs:
        ram = next(o[4:] for o in r.ord if o.startswith("ram@"))
        d = bytearray(open(os.path.join(E.OUT, f"{r.nombre}_{ram}.ram"), "rb").read()); d[0::2], d[1::2] = d[1::2], d[0::2]
        v = struct.unpack(">2H10H10H10I", d[dir_:dir_ + 84])
        for rot, f in (("promedio", [s / max(v[0], 1) for s in v[22:]]), ("peor", v[12:22])):
            pasos = [f[0]] + [b - a for a, b in zip(f, f[1:])]
            print(f"{r.nombre + ' ' + rot:16s}" + "".join(f"{p:8.0f}" for p in pasos) + f"{f[-1]:8.0f}")


if __name__ == "__main__":
    main()
