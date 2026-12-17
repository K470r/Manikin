#!/usr/bin/env python3
"""Vista de prueba de la nave nodriza sola (para revisar el diseño). Uso: python3 prueba_nave.py SALIDA [muestras]"""
import sys, os, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import bl, nave, comun

OUT = sys.argv[1]; M = int(sys.argv[2]) if len(sys.argv) > 2 else 32
os.makedirs(OUT, exist_ok=True)
bl.nueva_escena()
bl.configurar_render(M, 800, 420, exposicion=0.0)
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w
comun.cielo(w)
col = bl.coleccion("c")
obs, bocas = nave.construir(col, L=1.0, bahias_fuerza=30)
comun.sol(bl, (0.5, 0.6, 0.6), energia=5)
for i, (cam, nom) in enumerate([((2.2, -2.6, 1.0), "a"), ((-2.4, -2.2, -0.9), "b")]):
    bl.camara(cam, comun.mirar(cam, (0, 0, 0)), lente=45)
    bl.render(os.path.join(OUT, f"nave_{nom}.png"))
