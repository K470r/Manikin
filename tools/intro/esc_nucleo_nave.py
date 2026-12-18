#!/usr/bin/env python3
"""Intro, cierre (La nave en el corazón del planeta): después de perforar hasta el núcleo, la nave nodriza queda
instalada dentro de él. La cámara está dentro de una caverna esférica de metal fundido: placas de costra oscura
separadas por grietas incandescentes, un lago de magma abajo y, arriba, la boca del túnel que abrió el rayo. La nave
cuelga en el centro, sujeta por anclas de energía roja que se clavan en las paredes, con las bahías encendidas.

La caverna se calcula con numpy (un rayo por píxel contra la esfera, grietas de Voronoi en 3D, brillo por altura);
la nave sale de Blender (tools/intro/nave.py) con fondo transparente, iluminada desde abajo por el magma.

Uso: python3 tools/intro/esc_nucleo_nave.py SALIDA_DIR [muestras] [escala] [--nave]
"""
import sys, os, math
import numpy as np
from scipy.spatial import cKDTree
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import comun, genesis

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/nucleo_nave"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
CAM = np.array([1.9, -8.2, 4.0])
MIRA = np.array([1.2, 0.3, -0.1])
FOV = 52.0


def _norm(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def base_camara():
    f = _norm(MIRA - CAM); der = _norm(np.cross(f, [0, 0, 1])); arr = np.cross(der, f)
    return f, der, arr


def rayos(w, h):
    f, der, arr = base_camara()
    t = math.tan(math.radians(FOV) / 2)
    xs = ((np.arange(w) + 0.5) / w * 2 - 1) * t
    ys = ((np.arange(h) + 0.5) / h * 2 - 1) * t * h / w
    X, Y = np.meshgrid(xs, -ys)
    return _norm(f + X[..., None] * der + Y[..., None] * arr)


def proyectar(p, w, h):
    f, der, arr = base_camara()
    d = np.asarray(p, float) - CAM
    z = d @ f
    t = math.tan(math.radians(FOV) / 2)
    return np.array([(d @ der / z / t + 1) / 2 * w, (1 - d @ arr / z / t / (h / w)) / 2 * h])


def grietas(n, puntos, semilla, ancho):
    """Distancia al borde entre celdas de Voronoi en la esfera: 1 en la grieta, 0 en el centro de la placa."""
    rng = np.random.default_rng(semilla)
    s = _norm(rng.normal(size=(puntos, 3)))
    d, i = cKDTree(s).query(n.reshape(-1, 3), k=2)
    borde = (d[:, 1] - d[:, 0]).reshape(n.shape[:-1])
    return np.exp(-(borde / ancho) ** 2), i[:, 0].reshape(n.shape[:-1])


def caverna(w, h, R=14.0):
    d = rayos(w, h)
    # intersección con la esfera de radio R centrada en el origen (la cámara está adentro)
    b = (d @ CAM)
    c = CAM @ CAM - R * R
    t = -b + np.sqrt(b * b - c)
    p = CAM + d * t[..., None]
    n = p / R
    lat = n[..., 2]
    # roca: se tuerce la esfera antes de partirla, para que las grietas sean quebradas y no una red
    def ondas(v, k, amp, sem):
        r = np.random.default_rng(sem)
        o = np.zeros_like(v)
        for _ in range(6):
            dir_ = _norm(r.normal(size=3)); fase = r.uniform(0, 6.3); kk = k * r.uniform(0.7, 1.4)
            o += np.sin((v @ dir_) * kk + fase)[..., None] * _norm(r.normal(size=3)) * amp
        return o
    n_roca = n
    n = _norm(n + ondas(n, 9, 0.025, 11) + ondas(n, 37, 0.008, 12))
    # placas y grietas en tres escalas (las finas dentro de las gruesas)
    g1, cel = grietas(n, 260, 1, 0.006)
    g2, _ = grietas(n, 1100, 2, 0.0025)
    g3, _ = grietas(n, 4000, 3, 0.0012)
    rng = np.random.default_rng(4)
    tono = rng.random(4000)[cel % 4000]
    calor = np.clip((-lat + 0.3) / 1.3, 0, 1) ** 1.5            # más caliente abajo
    rugo = 0.6 + 0.4 * np.clip(0.5 + ondas(n_roca, 60, 0.5, 13)[..., 0] + ondas(n_roca, 150, 0.3, 14)[..., 1], 0, 1)
    tono = tono * rugo
    costra = (0.012 + 0.03 * tono)[..., None] * np.array([1.0, 0.4, 0.25]) * (0.6 + calor[..., None] * 1.6)
    # no todas las grietas están vivas: cada placa decide cuánto brilla su borde, y las finas solo abajo
    vivo = rng.random(4000)[cel % 4000] ** 2
    brillo = (g1 * (0.25 + 1.8 * vivo) + g2 * 0.5 * calor + g3 * 0.25 * calor ** 2) * (0.15 + 1.6 * calor)
    luz = brillo[..., None] * np.array([1.6, 0.6, 0.15]) + (brillo ** 2)[..., None] * np.array([1.0, 0.9, 0.5]) * 0.6
    col = costra + luz
    # lago de magma abajo: superficie que brilla con celdas de convección
    lago = lat < -0.62
    g4, _ = grietas(n, 700, 5, 0.012)
    magma = np.array([2.2, 0.75, 0.15]) * (0.7 + 0.5 * g4[..., None]) + np.array([1.5, 1.2, 0.6]) * (g4 ** 3)[..., None]
    borde_lago = np.clip((-0.62 - lat) / 0.05, 0, 1)[..., None]
    col = np.where(lago[..., None], col * (1 - borde_lago) + magma * borde_lago, col)
    # boca del túnel arriba: un agujero oscuro con el borde fundido y el rayo que baja
    arriba = np.clip((lat - 0.93) / 0.02, 0, 1)
    borde_tunel = np.exp(-((lat - 0.93) / 0.012) ** 2)
    col = col * (1 - arriba[..., None] * 0.92) + borde_tunel[..., None] * np.array([2.5, 1.0, 0.3])
    # aire caliente: neblina naranja según la distancia
    niebla = 1 - np.exp(-t / 22)
    col = col * (1 - niebla[..., None] * 0.3) + niebla[..., None] * np.array([0.07, 0.018, 0.005])
    return col, n


def render_nave(ruta):
    import bpy
    from mathutils import Vector
    import bl, nave
    bl.nueva_escena()
    bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.2, look="AgX - Punchy")
    mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
    mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.3, 0.09, 0.03, 1)
    mundo.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    col = bl.coleccion("nave")
    obs, bocas = nave.construir(col, L=2.1, bahias_fuerza=40.0)
    nave.colocar(obs, (0, 0, 0.0), (0, 0, math.radians(215)), 1.0)
    comun.sol(bl, (0.1, -0.3, -1.0), energia=20.0, color=(1.0, 0.45, 0.15), angulo=0.6)      # el lago, desde abajo
    comun.sol(bl, (0.5, 0.9, 0.2), energia=10.0, color=(1.0, 0.6, 0.35), angulo=0.4)       # paredes
    comun.sol(bl, (0.0, 0.2, 1.0), energia=2.0, color=(1.0, 0.85, 0.7), angulo=0.1)         # boca del túnel
    bl.camara(tuple(CAM), comun.mirar(Vector(CAM), tuple(MIRA)), lente=36 / (2 * math.tan(math.radians(FOV) / 2)))
    bl.actualizar()
    bl.render(ruta, transparente=True)


ruta_nave = os.path.join(OUT, "nave.png")
if not os.path.exists(ruta_nave) or "--nave" in sys.argv:
    render_nave(ruta_nave)

lin, n = caverna(RW, RH)
nv = comun.leer_png(ruta_nave)
alfa = nv[..., 3:4]
# anclas: haces rojos desde el casco hasta las paredes (por detrás de la nave)
ys, xs = np.nonzero(alfa[..., 0] > 0.5)
cx, cy = xs.mean(), ys.mean()
FASE = os.environ.get("FASE")            # para animar: cuántas anclas ya se clavaron (sin FASE, las seis)
n_anclas = 6 if FASE is None else int(FASE)
rng = np.random.default_rng(9)
for k in range(6):
    a = 2 * math.pi * (k + 0.5) / 6 + rng.uniform(-0.2, 0.2)
    dst = np.array([math.cos(a) * 1.2, 0.8 + rng.uniform(0, 0.5), math.sin(a) * 0.7 - 0.05])
    fin = proyectar(_norm(dst) * 14.0, RW, RH)
    ini = (cx + (fin[0] - cx) * 0.12, cy + (fin[1] - cy) * 0.12)
    if k >= n_anclas: continue
    for ancho, f in [(3.0, 0.35), (1.4, 1.6)]:
        comun.trazo(lin, fin[0], fin[1], ini[0], ini[1], (1.0 * f, 0.12 * f, 0.3 * f), ancho=ancho * ESC / 2)
    if 0 <= fin[0] < RW and 0 <= fin[1] < RH:
        yy, xx = np.ogrid[0:RH, 0:RW]
        lin += (np.exp(-((xx - fin[0]) ** 2 + (yy - fin[1]) ** 2) / (4 * ESC) ** 2) * 0.8)[..., None] * np.array([1.0, 0.3, 0.4])
# el rayo que baja del túnel hasta el lomo de la nave
top = proyectar((0, 0, 13.9), RW, RH)
avance = 1.0
fx, fy = top[0] + (cx - top[0]) * avance, top[1] + (cy - 20 * ESC - top[1]) * avance
comun.trazo(lin, fx, fy, top[0], top[1], (2.0, 0.6, 0.9), ancho=2 * ESC)
if avance < 1.0:
    yy2, xx2 = np.mgrid[0:RH, 0:RW]
    lin += (np.exp(-(np.hypot(xx2 - fx, yy2 - fy) / (3 * ESC)) ** 2) * 2.5)[..., None] * np.array([1.0, 0.45, 0.7])
lin = lin * (1 - alfa) + comun.a_lineal(nv[..., :3]) * alfa
lin = comun.halo(lin, umbral=1.0, radios=(1 * ESC, 5 * ESC, 16 * ESC), fuerza=0.35)
img = comun.vineta(comun.a_srgb(lin), 0.4)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
if FASE is not None:
    genesis.guardar(os.path.join(OUT, f"cuadro_f{FASE}.png"), peq)
    sys.exit()
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
g = genesis.a_genesis(peq, fuerza=0.05, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
