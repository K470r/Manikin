#!/usr/bin/env python3
"""Intro, escena 3 (El error humano), toma 2: el haz. Desde el suelo, de noche, se ve el búnker del laboratorio con
su cúpula abierta; de ella sale un haz de luz cian que sube al cielo y atraviesa tres capas de nubes, abriendo un
hueco con borde iluminado en cada una. En la consola las tres capas son tres franjas con scroll por línea y el haz
es una columna de sprites que brilla.

El suelo y el búnker se hacen en Blender (fondo transparente). El cielo, las tres capas de nubes y el haz se hacen
en numpy, con los mismos rayos de la cámara de Blender, para que las nubes tengan perspectiva real.

Uso: python3 tools/intro/esc3b_haz.py SALIDA_DIR [muestras] [escala]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import bl, comun, genesis, nave
from scipy.ndimage import map_coordinates

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc3b"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(21)
CIAN = (0.45, 0.85, 1.0)
ROJO = (1.0, 0.08, 0.03)

bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.3, look="AgX - Punchy")
mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
comun.cielo(mundo, arriba=(0.006, 0.009, 0.02), abajo=(0.01, 0.015, 0.03), fuerza=1.0)
col = bl.coleccion("escena")

concreto = bl.mat_oxido("concreto", pintura=(0.2, 0.21, 0.22), oxido=0.15, sucio=0.7, escala=0.2, rough=0.85, metal=0.0)
metal = nave.mat_casco("metal", base=(0.12, 0.125, 0.13), escala=0.3)
tierra = bl.mat_simple("tierra", (0.02, 0.022, 0.025), rough=0.95)

# suelo y lomas al fondo (siluetas)
bpy.ops.mesh.primitive_plane_add(size=900); p = bpy.context.active_object; p.data.materials.append(tierra)
for i in range(9):
    x = -260 + i * 65 + rnd.uniform(-20, 20)
    bl.esfera(f"loma{i}", (x, 300 + rnd.uniform(-40, 60), -10), 60, tierra, col,
              esc=(1.6 + rnd.random(), 1.0, 0.35 + 0.25 * rnd.random()))
# el búnker: cúpula baja de concreto con la boca abierta arriba, anillo de muro, antenas y luces rojas
B = Vector((0, 60, 0))
bl.esfera("cupula", tuple(B), 18, concreto, col, esc=(1, 1, 0.42), seg=64)
bl.tubo("anillo", (B.x, B.y, 0), (B.x, B.y, 2.4), 21.5, concreto, col, lados=64)
bl.tubo("boca", (B.x, B.y, 6.8), (B.x, B.y, 7.9), 3.6, metal, col, lados=48)
bl.tubo("boca_in", (B.x, B.y, 7.0), (B.x, B.y, 8.0), 2.9, bl.mat_simple("boca_luz", (0, 0, 0), emis=CIAN, fuerza=30), col, lados=48)
for k in range(10):   # costillas de la cúpula
    a = 2 * math.pi * k / 10
    pts = [(B.x + 18.2 * math.cos(a) * c, B.y + 18.2 * math.sin(a) * c, 0.2 + 7.6 * math.sqrt(max(0, 1 - c * c)))
           for c in np.linspace(1.0, 0.22, 9)]
    bl.cable(f"costilla{k}", pts, 0.45, metal, col)
for k in range(6):    # antenas con luz roja en la punta
    a = math.radians(200 + k * 28)
    r = 30 + (k % 2) * 6
    x, y = B.x + r * math.cos(a), B.y + r * math.sin(a) + 10
    h = 8 + (k % 3) * 3
    bl.tubo(f"mastil{k}", (x, y, 0), (x, y, h), 0.35, metal, col)
    for j in range(1, 4):
        z = h * j / 4
        bl.tubo(f"trav{k}{j}", (x - 1.2, y, z), (x + 1.2, y, z), 0.12, metal, col)
    bl.esfera(f"roja{k}", (x, y, h + 0.5), 0.45, bl.mat_simple(f"mr{k}", (0, 0, 0), emis=ROJO, fuerza=40), col)
for k in range(5):    # módulos y contenedores alrededor
    x = rnd.choice([-1, 1]) * rnd.uniform(26, 50)
    bl.caja(f"modulo{k}", (x, B.y - rnd.uniform(5, 30), 2.2), (rnd.uniform(7, 12), 4.5, 4.4), concreto, col,
            rot=(0, 0, rnd.uniform(-0.4, 0.4)), bisel=0.2)
for i in range(40):   # cerca
    x = -60 + i * 3
    bl.tubo(f"poste{i}", (x, 20, 0), (x, 20, 2.6), 0.08, metal, col)
bl.tubo("alambre1", (-60, 20, 2.3), (60, 20, 2.3), 0.03, metal, col)
bl.tubo("alambre2", (-60, 20, 1.4), (60, 20, 1.4), 0.03, metal, col)

# luz del haz que baña la cúpula y el suelo, y un leve relleno de luna
bl.luz("haz_base", "POINT", (B.x, B.y, 12), (0, 0, 0), 5e4, CIAN, tam=2)
bl.luz("haz_alto", "POINT", (B.x, B.y, 60), (0, 0, 0), 4e5, CIAN, tam=4)
comun.sol(bl, (0.3, 0.6, 0.6), energia=0.03, color=(0.5, 0.6, 0.9))

CAM = Vector((-8.0, -30.0, 2.2))
MIRA = Vector((0.0, 60.0, 34.0))
bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=22)
bl.actualizar()
bl.render(os.path.join(OUT, "suelo.png"), transparente=True)

# ---- cielo, nubes y haz en numpy, con los rayos de la cámara ----
esc = bpy.context.scene; camo = esc.camera
R = np.array(camo.matrix_world.to_3x3())
f = camo.data.lens / camo.data.sensor_width * RW
yy, xx = np.mgrid[0:RH, 0:RW].astype(float)
dcam = np.stack([(xx + 0.5 - RW / 2) / f, -(yy + 0.5 - RH / 2) / f, -np.ones_like(xx)], -1)
d = dcam @ R.T
d /= np.linalg.norm(d, axis=-1, keepdims=True)
C = np.array(CAM)


def ruido_tile(n, semilla, octavas=6):
    """fbm periódico de n x n: octavas de ruido blanco suavizado con gauss en modo 'wrap', normalizado a 0..1."""
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(semilla)
    out = np.zeros((n, n)); amp = 1.0
    for o in range(octavas):
        g = gaussian_filter(rng.random((n, n)), sigma=n / (4 * 2 ** o) / 2.2, mode="wrap")
        g = (g - g.mean()) / (g.std() + 1e-9)
        out += amp * g; amp *= 0.55
    lo, hi = np.percentile(out, 1), np.percentile(out, 99)
    return np.clip((out - lo) / (hi - lo), 0, 1)


def muestrear(t, u, v):
    n = t.shape[0]
    return map_coordinates(t, [np.mod(v, n), np.mod(u, n)], order=1, mode="wrap")


lin = comun.estrellas(RH, RW, semilla=3, cantidad=int(900 * ESC * ESC), polvo=0.0) * 0.6
cielo = (np.clip(d[..., 2], 0, 1) ** 0.5)[..., None] * np.array([0.004, 0.007, 0.018])
lin += cielo + np.array([0.006, 0.008, 0.014])

# el haz: columna vertical en (B.x, B.y), desde la boca hasta muy alto. Distancia de cada rayo a esa recta.
def dist_al_haz(d):
    # recta del haz: P = B + s * z ; distancia entre rayo C + t d y esa recta
    z = np.array([0, 0, 1.0]); w0 = C - np.array(B)
    n = np.cross(d, z); nn = np.linalg.norm(n, axis=-1)
    dist = np.abs((w0 * n).sum(-1)) / np.maximum(nn, 1e-6)
    # altura del punto más cercano sobre el haz
    a = (d * d).sum(-1); b = (d * z).sum(-1); c = 1.0; dd = (d * w0).sum(-1); e = (z * w0).sum(-1)
    den = a * c - b * b
    s = (a * e - b * dd) / np.maximum(den, 1e-9)
    return dist, s

dh, sh = dist_al_haz(d)
arriba = sh > 7.5
nucleo = np.exp(-(dh / 0.9) ** 2) * arriba
brillo = (np.exp(-(dh / 3.5) ** 2) * 0.35 + np.exp(-(dh / 14) ** 2) * 0.08) * arriba
haz = nucleo[..., None] * np.array([2.6, 3.2, 3.6]) + brillo[..., None] * np.array([0.3, 0.75, 1.3])

# tres capas de nubes a 90, 170 y 300 m; cada una con su hueco alrededor del haz
CAPAS = [(300.0, 1.0, 11, 0.020), (170.0, 1.25, 12, 0.028), (95.0, 1.6, 13, 0.04)]
tiles = [ruido_tile(512, s) for _, _, s, _ in CAPAS]
capas_rgba = []
for (h, dens, sem, esc_r), t in zip(CAPAS, tiles):
    tt = (h - C[2]) / np.maximum(d[..., 2], 1e-4)
    valido = d[..., 2] > 0.01
    P = C + tt[..., None] * d
    u, v = (P[..., 0] * esc_r) * 512 / 8, (P[..., 1] * esc_r) * 512 / 8
    n = muestrear(t, u, v)
    rb = np.hypot(P[..., 0] - B.x, P[..., 1] - B.y)            # distancia horizontal al haz en esa capa
    hueco = np.clip((rb - (22 + h * 0.12)) / (14 + h * 0.08), 0, 1)
    cob = np.clip((n - 0.42) / 0.22 * dens, 0, 1) ** 1.3 * hueco * valido
    lejos = np.exp(-np.maximum(tt, 0) / 1600)                    # las nubes lejanas se funden con el cielo
    a = cob * lejos
    # luz: el haz las ilumina desde el centro (más fuerte en el borde del hueco); base de luna muy tenue
    luzh = 1.0 / (1 + (rb / (40 + h * 0.15)) ** 2)
    borde = np.exp(-((rb - (26 + h * 0.13)) / (10 + h * 0.05)) ** 2)
    sombra = 0.45 + 0.55 * np.clip((n - 0.42) / 0.35, 0, 1)        # el interior denso es más oscuro
    color = (np.array([0.012, 0.013, 0.04])[None, None] * sombra[..., None]
             + (luzh * 1.6 + borde * 2.2)[..., None] * np.array([0.3, 0.55, 1.0]) * (1.2 - sombra * 0.5)[..., None])
    delante = (P[..., 1] < B.y)[..., None]
    capas_rgba.append((color, a[..., None], delante))
# orden: cielo, partes de capa detrás del haz (lejos a cerca), el haz, partes delante del haz
for color, a, dl in capas_rgba:
    aa = a * (~dl); lin = lin * (1 - aa) + color * aa
lin = lin + haz
for color, a, dl in capas_rgba:
    aa = a * dl; lin = lin * (1 - aa) + color * aa
# capas: el haz completo va delante de las capas lejanas y tapado por la parte cercana de la capa baja
suelo = comun.leer_png(os.path.join(OUT, "suelo.png"))
al = suelo[..., 3:4]
lin = lin * (1 - al) + comun.a_lineal(suelo[..., :3]) * al
lin = comun.halo(lin, umbral=0.6, radios=(1 * ESC, 4 * ESC, 16 * ESC), fuerza=0.6)
img = comun.vineta(comun.a_srgb(lin), 0.4)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
g = genesis.a_genesis(peq, fuerza=0.06, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
