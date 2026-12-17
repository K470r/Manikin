#!/usr/bin/env python3
"""Intro, escena 1 (La llegada de la extinción), toma de órbita: Tierra-276 de noche con sus ciudades encendidas y
la raya del amanecer en el borde; la nave nodriza adelante, chica frente al planeta, y de su panza baja la horda
como ríos de puntos rojos que se encienden en naranja al entrar a la atmósfera. Donde caen, estallan incendios.

Blender (Cycles) para el planeta y la nave; numpy para estrellas, la horda, los impactos y el acabado.
Uso: python3 tools/intro/esc1_orbita.py SALIDA_DIR [muestras] [escala]
Deja: render.png (al doble), cuadro.png (320x168 sin reducir colores), genesis.png (lo que muestra la consola, 320x224
con la franja del texto) y genesis_x3.png.
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector, Matrix, Euler
import bl, nave, planeta3d, comun, genesis

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc1"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)

SOL = Vector((0.92, 0.12, 0.40)).normalized()
R = 10.0
CAM = Vector((-9.0, -28.0, 6.0))
MIRA = Vector((-3.5, 0.0, 6.5))
FW = (MIRA - CAM).normalized(); DER = FW.cross(Vector((0, 0, 1))).normalized(); ARR = DER.cross(FW)
def en_pantalla(u, v, dist):
    return CAM + dist * (FW + DER * u * 0.45 + ARR * v * 0.236)
NAVE_LOC = en_pantalla(-0.45, 0.38, 6.2)

bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.0, look="AgX - Punchy")
mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
mundo.use_nodes = True
comun.cielo(mundo, arriba=(0.01, 0.012, 0.02), abajo=(0.03, 0.05, 0.1))
col = bl.coleccion("escena")
planeta3d.construir(col, R=R, sol=SOL, incendios=0.7)
obs, bocas = nave.construir(col, L=1.0, bahias_fuerza=30.0)
# la nave baja hacia el planeta: la punta mira al lado de noche, un poco hacia la cámara
d = (DER * 0.8 - ARR * 0.25 + FW * 0.55).normalized()
z = (ARR * 0.9 - FW * 0.35); z = (z - d * z.dot(d)).normalized()
rot = Matrix((d, z.cross(d), z)).transposed().to_euler()
raiz = nave.colocar(obs, NAVE_LOC, rot, esc=1.0)
comun.sol(bl, SOL, energia=5.0)
luna = comun.sol(bl, (-0.6, -0.7, 0.4), energia=0.06, color=(0.5, 0.65, 1.0)); luna.name = "luna"
# luz de relleno muy baja, azul, desde el planeta (reflejo de la Tierra en la panza de la nave)
bl.luz("rebote", "AREA", (-2.5, -9.5, 7.0), comun.mirar((-2.5, -9.5, 7.0), NAVE_LOC), 30.0, (0.35, 0.5, 1.0), tam=4.0)
# luz roja de las bahías sobre la panza y las garras
bl.luz("contorno", "AREA", tuple(NAVE_LOC + DER * 3 + ARR * 2.5 + FW * 2.5), comun.mirar(NAVE_LOC + DER * 3 + ARR * 2.5 + FW * 2.5, NAVE_LOC), 300.0, (1.0, 0.92, 0.8), tam=1.5)
bl.luz("bahias", "POINT", tuple(NAVE_LOC + Vector((0, 0, -0.35))), (0, 0, 0), 25.0, (1.0, 0.15, 0.05), tam=0.2)
bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=40)
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"), transparente=True)

# ------------------------------------------------------------------ numpy: estrellas, horda, impactos, acabado
rgba = comun.leer_png(os.path.join(OUT, "render.png"))
alfa = rgba[..., 3:4]
lin = comun.a_lineal(rgba[..., :3])
fondo = comun.estrellas(RH, RW, cantidad=int(1400 * ESC))
lin = lin + fondo * (1 - alfa)

rnd = random.Random(11)
M = raiz.matrix_world
cam_v = CAM


def visible(p):
    """El punto no queda detrás del planeta visto desde la cámara."""
    o = cam_v; dv = (p - o); L = dv.length; dv = dv / L
    b = o.dot(dv); c = o.dot(o) - (R * 1.0) ** 2
    disc = b * b - c
    if disc < 0: return True
    t = -b - math.sqrt(disc)
    return t <= 0 or t >= L


ROJO = np.array([1.6, 0.25, 0.08]); NARANJA = np.array([3.0, 1.3, 0.35]); BLANCO = np.array([3.0, 2.6, 2.0])
# destinos: puntos del lado de noche visibles
destinos = []
while len(destinos) < 14:
    v = Vector((rnd.uniform(-1, 0.6), rnd.uniform(-1, -0.2), rnd.uniform(-0.1, 0.9))).normalized()
    if v.dot(SOL) < -0.05 and v.dot((CAM).normalized()) > 0.45: destinos.append(v * R)
huellas = []
rios = []
for k in range(5):
    dst = destinos[k]
    boca = Vector(bocas[(k * 5) % len(bocas)])
    curva = Vector((rnd.gauss(0, 1.0), rnd.gauss(-0.5, 0.5), rnd.gauss(-1.0, 0.5)))
    rios.append((boca, dst, curva, rnd.uniform(0.25, 0.55)))
for k in range(int(os.environ.get("HORDA", "380"))):
    boca, dst, curva, ancho = rnd.choice(rios)
    p0 = M @ boca
    t = rnd.random() ** 0.7
    off = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * ancho * math.sin(math.pi * t) ** 0.5
    def pos(t):
        return p0.lerp(dst, t) + curva * math.sin(math.pi * t) * 2.2 + off
    p = pos(t); pa = pos(max(0, t - 0.025))
    alt = p.length - R
    if alt < 0.02 or not visible(p): continue
    huellas.append((p, pa, alt))
for p, pa, alt in huellas:
    (x1, y1, z1), (x0, y0, z0) = comun.proyectar([p, pa])
    if alt < 0.45:      # entrando a la atmósfera: se enciende, estela larga
        c = NARANJA * (1.0 + (0.45 - alt) * 3)
        comun.trazo(lin, x0 - (x1 - x0) * 2.5, y0 - (y1 - y0) * 2.5, x1, y1, c * 0.5, ancho=2)
    else:
        comun.trazo(lin, x0 - (x1 - x0), y0 - (y1 - y0), x1, y1, ROJO * rnd.uniform(0.3, 0.7), ancho=1)
        xi, yi = int(x1), int(y1)
        if 0 <= xi < RW and 0 <= yi < RH: lin[yi, xi] += np.array([2.5, 0.8, 0.4])     # la cabeza de la cápsula
# impactos: destellos en el lado de noche donde caen las cápsulas
for dst in destinos:
    if not visible(dst * 1.001): continue
    (x, y, z), = comun.proyectar([dst])
    xi, yi = int(x), int(y)
    if 0 <= xi < RW and 0 <= yi < RH:
        yy, xx = np.mgrid[0:RH, 0:RW]
        dd = ((xx - x) ** 2 + ((yy - y) * 1.6) ** 2) / (1.5 * ESC) ** 2
        lin += np.exp(-dd)[..., None] * NARANJA * 0.9 + np.exp(-dd * 6)[..., None] * BLANCO * 0.8
lin = comun.halo(lin, umbral=0.6, radios=(1 * ESC, 4 * ESC, 12 * ESC), fuerza=0.6)
img = comun.a_srgb(lin)
img = comun.vineta(img, 0.3)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
g = genesis.a_genesis(peq)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
