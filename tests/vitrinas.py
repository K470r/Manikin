#!/usr/bin/env python3
"""Entra a cada vitrina de las zonas realistas (SALA_Z1..Z9) por el menú de prueba y captura dos cuadros por zona.

Uso: python3 tests/vitrinas.py ROM CORE HARNESS SALIDA
Deja en SALIDA: vitrinas.png (hoja: zona quieta y tras caminar), inicio.png (la sala de inicio) y los .ppm.
"""
import os
import sys

sys.argv = sys.argv[:5]
import escenas as E          # noqa: E402  (usa sus argumentos ROM CORE HARNESS SALIDA)

PRIMERA_Z = 3                # SALA_Z1 en el enum de inc/core/sala.h (RECARGA, PRUEBA, LIQUIDOS, Z1…)


class Vitrina(E.Escena):
    def __init__(self, n):
        self.nombre, self.t, self.ord, self.fotos = f"z{n}", E.G, [], []
        self.menu(sala=PRIMERA_Z + n - 1).nada(40)


def main():
    os.makedirs(E.OUT, exist_ok=True)
    todas = []
    for n in range(1, 10):
        v = Vitrina(n).foto(f"Z{n} QUIETA").junto(["right"], 70).foto(f"Z{n} CAMINA").nada(25).foto(f"Z{n} +25")
        todas += v.correr(0)
    E.hoja(todas, os.path.join(E.OUT, "vitrinas.png"), cols=3)
    # sala de inicio (la tienda realista): la entrada, despierta, salta el mostrador y sale al pasillo
    e = E.Escena.__new__(E.Escena)
    e.nombre, e.t, e.ord, e.fotos = "inicio", E.G, [], []
    e.foto("ENTRADA", 20).nada(170).foto("DESPIERTA").junto(["right"], 40).foto("TIENDA")
    e.junto(["right", "c"], 14).junto(["right"], 30).foto("SOBRE EL MOSTRADOR").junto(["right"], 50).foto("PUERTA")
    e.junto(["right"], 50).foto("PASILLO").junto(["right", "c"], 14).junto(["right"], 60).foto("FINAL")
    E.hoja(e.correr(0), os.path.join(E.OUT, "inicio.png"), cols=3)
    print(f"{len(todas)} capturas en {E.OUT}/vitrinas.png")


if __name__ == "__main__":
    main()
