#!/usr/bin/env python3
"""El cartucho grande: páginas del mapeador SSF2 y SRAM (docs/DISENO.md, "Cartucho y mapeador").

Estira la ROM a 16 MB, pasa las páginas de las salas largas a las últimas (la 31 y las de antes) y comprueba que se ven
exactamente igual que en la ROM normal. Luego cambia el idioma en Opciones, pulsa RESET y mira que siga guardado, en
las dos ROM. Uso: python3 tests/cartucho.py ROM CORE HARNESS SALIDA"""
import os
import subprocess
import sys

import numpy as np

import largo as L
E = L.E

PAG = 0x80000
FICHA = 46                  # bytes de una SalaLarga (inc/largo.h); la página es su primera palabra
ULTIMA = 31


def direccion(nombre):
    for l in open(os.path.join(os.path.dirname(E.ROM), "release", "symbol.txt")):
        p = l.split()
        if len(p) > 2 and (p[2] == nombre or p[2].startswith(nombre + ".")): return int(p[0], 16)
    sys.exit(f"no está el símbolo {nombre}")


def de_16_megas(ruta):
    rom = bytearray(open(E.ROM, "rb").read())
    t, n = direccion("salas_largas"), len(L.KITS)
    fichas = [int.from_bytes(rom[t + i * FICHA:t + i * FICHA + 2], "big") for i in range(n)]
    for p in fichas:
        if int.from_bytes(rom[p * PAG:p * PAG + 2], "big") != p: sys.exit(f"FALLA: la página {p} no empieza con su número")
    usadas = sorted(set(fichas)); p = usadas[0]
    if len(usadas) < 2: sys.exit("FALLA: se esperaban salas en más de una página")
    datos = [rom[q * PAG:(q + 1) * PAG] for q in usadas]
    rom = rom[:p * PAG] + b"\xEE" * ((ULTIMA + 1 - p) * PAG)        # lo que se lea de otra página sale mal
    nueva = {q: ULTIMA - k for k, q in enumerate(usadas)}
    for q, d in zip(usadas, datos): rom[nueva[q] * PAG:nueva[q] * PAG + len(d)] = d
    for i, q in enumerate(fichas): rom[t + i * FICHA:t + i * FICHA + 2] = nueva[q].to_bytes(2, "big")
    assert len(rom) == 16 << 20
    open(ruta, "wb").write(rom)


def recorrido(nombre):
    r = L.Recorrido(nombre, L.SALA_L1 - E.SALA_INICIO)
    r.foto("ANDEN").nada(1); L.corre_saltando(r, "right", 140); r.foto("CORRE").nada(1)
    r.menu(ir=3).nada(30).junto(["right"], 70).nada(30).foto("BOMBAS").nada(1)
    r.menu(defecto=1, sala=L.SALA_L1 + 15 - E.SALA_INICIO).nada(60).foto("OFICINA").nada(1)      # de otra página, y de vuelta
    r.menu(defecto=1, sala=L.SALA_L1 + 2 - E.SALA_INICIO).nada(60).foto("BODEGA").nada(1)
    return [np.asarray(im) for im, _ in r.correr(0)]


def guardado(rom, rotulo):
    """Título > Opciones > cambia el idioma > START (guarda) > RESET. El idioma se lee de la RAM antes y después."""
    pre = os.path.join(E.OUT, rotulo + "_")
    guion = ("60-62:start,150-152:down,170-172:a,200-202:right,ram@230,240-242:start,reset@300,ram@420")
    s = subprocess.run([E.HARNESS, E.CORE, rom, "430", guion, pre], check=True, capture_output=True, text=True).stdout
    a = direccion("idioma") & 0xFFFF
    v = [open(f"{pre}{t}.ram", "rb").read()[a ^ 1] for t in (230, 420)]
    firma = bytes.fromhex(s.split("SRAM:")[1].replace("\n", ""))
    print(f"  {rotulo}: idioma {v[0]} al elegirlo, {v[1]} después del RESET; SRAM {firma[:10]}")
    if v != [1, 1]: sys.exit(f"FALLA: {rotulo}: el idioma no quedó guardado")


def main():
    os.makedirs(E.OUT, exist_ok=True)
    normal, grande = E.ROM, os.path.join(os.path.dirname(E.ROM), "rom_16mb.bin")
    de_16_megas(grande)
    fn = recorrido("normal"); E.ROM = grande; fg = recorrido("grande"); E.ROM = normal
    for i, (a, b) in enumerate(zip(fn, fg)):
        if a.max() < 64: sys.exit(f"FALLA: la foto {i} salió negra")
        if (a != b).any(): sys.exit(f"FALLA: la foto {i} cambia con los datos en las últimas páginas: {(a != b).any(-1).sum()} px")
    print(f"  {os.path.getsize(grande) >> 20} MB: {len(fn)} fotos iguales con los datos en las últimas páginas")
    guardado(normal, "sram_normal"); guardado(grande, "sram_16mb")
    os.remove(grande)
    print("PASS: cartucho de 16 MB y SRAM")


if __name__ == "__main__":
    main()
