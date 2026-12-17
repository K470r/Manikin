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
ATRIO = 12                   # SALA_ATRIO


class Vitrina(E.Escena):
    def __init__(self, n):
        self.nombre, self.t, self.ord, self.fotos = f"z{n}", E.G, [], []
        self.menu(sala=PRIMERA_Z + n - 1 - E.SALA_N1_BODEGA).nada(40)   # el juego arranca en la bodega del nivel 1


def main():
    os.makedirs(E.OUT, exist_ok=True)
    todas = []
    for n in range(1, 10):
        v = Vitrina(n).foto(f"Z{n} QUIETA").junto(["right"], 70).foto(f"Z{n} CAMINA").nada(25).foto(f"Z{n} +25")
        todas += v.correr(0)
    E.hoja(todas, os.path.join(E.OUT, "vitrinas.png"), cols=3)
    # sala de inicio (la bodega del nivel 1): la entrada, despierta y camina a la derecha
    e = E.Escena.__new__(E.Escena)
    e.nombre, e.t, e.ord, e.fotos = "inicio", E.G, [], []
    e.foto("ENTRADA", 20).nada(170).foto("DESPIERTA").junto(["right"], 40).foto("TIENDA")
    e.junto(["right", "c"], 14).junto(["right"], 30).foto("SOBRE EL MOSTRADOR").junto(["right"], 50).foto("PUERTA")
    e.junto(["right"], 50).foto("PASILLO").junto(["right", "c"], 14).junto(["right"], 60).foto("FINAL")
    e.junto(["right"], 40).nada(40).foto("PISO DE VENTAS").junto(["right"], 60).foto("VENTAS CAMINA")
    E.hoja(e.correr(0), os.path.join(E.OUT, "inicio.png"), cols=3)
    # atrio colapsado: entra por el sótano y visita cada piso con IR A
    e = E.Escena.__new__(E.Escena)
    e.nombre, e.t, e.ord, e.fotos = "atrio", E.G, [], []
    e.menu(sala=ATRIO - E.SALA_N1_BODEGA).nada(40).foto("SOTANO").junto(["right"], 60).foto("SOTANO DERECHA").nada(2)
    for k, nom in ((1, "PLANTA BAJA"), (1, "PRIMER PISO"), (1, "ARRIBA")):
        e.menu(ir=k).nada(40).foto(nom).nada(2)
    E.hoja(e.correr(0), os.path.join(E.OUT, "atrio.png"), cols=3)
    print(f"{len(todas)} capturas en {E.OUT}/vitrinas.png")


if __name__ == "__main__":
    main()
