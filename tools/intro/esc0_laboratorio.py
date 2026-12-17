#!/usr/bin/env python3
"""Intro, escena 0 (La creación): el mismo búnker de la escena de los servidores, pero con las luces encendidas y
lleno de gente. En el centro, la máquina de SERA: la esfera de vidrio con su punto azul, sobre la tarima redonda.
Alrededor, los científicos celebran: uno levanta los brazos, dos brindan con champán detrás de la esfera, una
aplaude, otro sonríe mirando su tableta. Al fondo, en la puerta abierta del pasillo, el mensajero espera con la
pizza en una mano y el celular en la otra (él conectará el cable en la escena siguiente).

Uso: python3 tools/intro/esc0_laboratorio.py SALIDA_DIR [muestras] [escala]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import bl, comun, genesis, nave
import humano3d as hu
from bunker import mat_piso, mat_frente

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc0"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(10)
AZUL = (0.15, 0.55, 1.0)
NUCLEO = Vector((0, 7.0, 1.5))

bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.0, look="AgX - Punchy")
mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
col = bl.coleccion("escena")

piso = mat_piso()
metal = nave.mat_casco("metal", base=(0.13, 0.135, 0.145), escala=2.0)
frente = mat_frente()
techo = bl.mat_simple("techo", (0.06, 0.065, 0.07), rough=0.7)
goma = bl.mat_simple("goma", (0.012, 0.012, 0.014), rough=0.35, coat=0.3)
vidrio = bl.mat_simple("vidrio", (0.8, 0.9, 1.0), rough=0.02, trans=1.0, ior=1.5)
luz_nucleo = nave.mat_luz("nucleo", AZUL, 40.0)
panel = nave.mat_luz("panel", (0.85, 0.92, 1.0), 6.0)
pasillo = nave.mat_luz("pasillo", (1.0, 0.75, 0.45), 2.5)


def mat_monitor(nombre, color, semilla):
    """Pantalla con líneas de datos y una curva (ondas de la mente de SERA)."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    w = n.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Y"
    w.inputs["Scale"].default_value = 14.0; w.inputs["Distortion"].default_value = 6.0 + semilla
    w.inputs["Detail"].default_value = 2.0
    l.new(tc.outputs["Generated"], w.inputs["Vector"])
    r = bl.rampa(n, (0.02, 0.05, 0.08), color, 0.55, 0.75)
    l.new(w.outputs["Fac"], r.inputs["Fac"])
    l.new(r.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 3.0
    b.inputs["Base Color"].default_value = (0.01, 0.01, 0.012, 1)
    return m


# piso, techo y pared del fondo con la puerta al pasillo
bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.active_object
p.scale = (16, 26, 1); p.location = (0, 6, 0); p.data.materials.append(piso)
bpy.ops.mesh.primitive_plane_add(size=1); t = bpy.context.active_object
t.scale = (16, 26, 1); t.location = (0, 6, 3.6); t.data.materials.append(techo)
PUERTA_X, PUERTA_Y = 2.6, 12.2
bl.caja("pared_izq", (PUERTA_X - 0.75 - 4.0, PUERTA_Y, 1.8), (8.0, 0.3, 3.6), metal, col)
bl.caja("pared_der", (PUERTA_X + 0.75 + 3.0, PUERTA_Y, 1.8), (6.0, 0.3, 3.6), metal, col)
bl.caja("dintel", (PUERTA_X, PUERTA_Y, 3.05), (1.5, 0.3, 1.1), metal, col)
for s in (-1, 1):
    bl.caja(f"marco{s}", (PUERTA_X + s * 0.78, PUERTA_Y - 0.05, 1.25), (0.08, 0.4, 2.5), metal, col, bisel=0.01)
# pasillo iluminado detrás de la puerta (cálido)
bl.caja("pasillo_piso", (PUERTA_X, PUERTA_Y + 3, -0.01), (3, 6, 0.02), piso, col)
bl.caja("pasillo_fondo", (PUERTA_X, PUERTA_Y + 5.5, 1.8), (3, 0.2, 3.6), metal, col)
for s in (-1, 1):
    bl.caja(f"pasillo_lado{s}", (PUERTA_X + s * 1.2, PUERTA_Y + 3, 1.8), (0.2, 6, 3.6), metal, col)
bl.caja("pasillo_luz", (PUERTA_X, PUERTA_Y + 2.5, 3.3), (0.4, 3.0, 0.05), pasillo, col)
bl.luz("pasillo_l", "AREA", (PUERTA_X, PUERTA_Y + 2.0, 3.2), (math.pi, 0, 0), 260.0, (1.0, 0.75, 0.48), tam=1.5)
# gabinetes contra las paredes laterales (los mismos de la sala de servidores)
for lado in (-1, 1):
    for i in range(11):
        y = 1.0 + i * 0.66
        bl.caja(f"rack{lado}{i}", (lado * 4.6, y, 1.12), (1.0, 0.62, 2.25), metal, col, bisel=0.01)
        bl.CAJA_APLICA = True
        bl.caja(f"frente{lado}{i}", (lado * 4.095, y, 1.14), (0.02, 0.56, 2.13), frente, col)
        bl.CAJA_APLICA = False
# consolas con monitores a los lados de la tarima
mons = [mat_monitor(f"mon{i}", c, i) for i, c in enumerate([(0.3, 0.8, 1.0), (0.3, 1.0, 0.6), (1.0, 0.7, 0.3)])]
for k, (x, y, g) in enumerate([(-3.2, 5.0, 0.5), (-3.3, 8.3, 0.9), (3.3, 8.6, -0.9), (3.4, 5.4, -0.5)]):
    bl.caja(f"mesa{k}", (x, y, 0.42), (1.4, 0.7, 0.84), metal, col, rot=(0, 0, g), bisel=0.01)
    for j in (-1, 1):
        dx, dy = math.cos(g) * 0.36 * j, math.sin(g) * 0.36 * j
        bl.caja(f"mon{k}{j}", (x + dx, y + dy + 0.12, 1.12), (0.6, 0.05, 0.38), metal, col, rot=(0.1, 0, g), bisel=0.008)
        bl.CAJA_APLICA = True
        bl.caja(f"monp{k}{j}", (x + dx - math.sin(g) * 0.03, y + dy + 0.09, 1.12), (0.54, 0.01, 0.32),
                mons[(k + j) % 3], col, rot=(0.1, 0, g))
        bl.CAJA_APLICA = False
# paneles de luz del techo
for i in range(4):
    for s in (-1, 1):
        bl.caja(f"panel{i}{s}", (s * 2.0, 1.5 + i * 2.8, 3.55), (1.2, 0.6, 0.04), panel, col)
        bl.luz(f"panel_l{i}{s}", "AREA", (s * 2.0, 1.5 + i * 2.8, 3.5), (0, 0, 0), 180.0, (0.9, 0.95, 1.0), tam=1.0)
for i in range(8):
    bl.caja(f"viga{i}", (0, 0.2 + i * 1.6, 3.4), (12, 0.18, 0.35), metal, col)
# la máquina: tarima, base, columna, esfera de vidrio y anillos (como en la sala de servidores)
bl.tubo("tarima", (NUCLEO.x, NUCLEO.y, 0), (NUCLEO.x, NUCLEO.y, 0.25), 2.0, metal, col, lados=64)
bl.tubo("tarima2", (NUCLEO.x, NUCLEO.y, 0.25), (NUCLEO.x, NUCLEO.y, 0.35), 1.45, metal, col, lados=64)
bl.tubo("base", (NUCLEO.x, NUCLEO.y, 0.35), (NUCLEO.x, NUCLEO.y, 0.85), 0.55, metal, col, lados=48, r2=0.35)
bl.tubo("tapa", (NUCLEO.x, NUCLEO.y, 2.15), (NUCLEO.x, NUCLEO.y, 3.6), 0.35, metal, col, lados=48, r2=0.6)
bl.esfera("vidrio", tuple(NUCLEO), 0.55, vidrio, col, seg=64)
bl.esfera("punto", tuple(NUCLEO), 0.09, luz_nucleo, col)
for i, (r, inc) in enumerate([(0.85, 0.3), (1.05, -0.5), (1.25, 1.2)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.022, major_segments=96, minor_segments=12)
    o = bpy.context.active_object; o.location = NUCLEO; o.rotation_euler = (inc, 0.3 * i, 0)
    o.data.materials.append(metal)
for k in range(6):
    x0 = rnd.uniform(-1.0, 1.0)
    pts = [(x0 * 3, NUCLEO.y + 5, 0.05), (x0 * 1.6, NUCLEO.y + 2.6, 0.08), (NUCLEO.x + x0 * 0.5, NUCLEO.y + 1.3, 0.3),
           (NUCLEO.x + x0 * 0.2, NUCLEO.y + 0.5, 0.6)]
    bl.cable(f"cable{k}", pts, 0.04 + 0.015 * (k % 3), goma, col)
bl.luz("nucleo_luz", "POINT", tuple(NUCLEO), (0, 0, 0), 1500.0, AZUL, tam=0.1, reflejos=True)

# la gente
gente = []
def persona(nombre, pos, giro, **kw):
    pose = kw.pop("pose", {}); cosas = kw.pop("cosas", [])
    p = hu.Persona(col, nombre=nombre, **kw)
    p.pose(**pose); p.extras += cosas
    p.armar(); p.colocar(pos, giro)
    gente.append(p)
    return p

persona("s1", (-1.25, 4.4, 0), math.radians(-25), piel=hu.PIELES[0], pelo=hu.PELOS[0], alto=1.8, lentes=True,
        pose=dict(brazo_d=hu.ARRIBA, brazo_i=hu.ARRIBA, cabeza=(0.3, 0.2)))
persona("s2", (-0.95, 8.4, 0.35), math.radians(15), piel=hu.PIELES[2], pelo=hu.PELOS[4], alto=1.68, peinado="largo",
        mujer=True, camisa=(0.45, 0.18, 0.28), pose=dict(brazo_d=hu.BRINDIS, cabeza=(0.05, -0.3)),
        cosas=[hu.en_mano(-1, hu.copa)])
persona("s3", (0.95, 8.45, 0.35), math.radians(-15), piel=hu.PIELES[1], pelo=hu.PELOS[2], alto=1.78, peinado="canoso",
        lentes=True, camisa=(0.5, 0.58, 0.7), pose=dict(brazo_i=hu.BRINDIS, cabeza=(0.05, 0.3)),
        cosas=[hu.en_mano(1, hu.copa)])
persona("s4", (1.35, 4.7, 0), math.radians(30), piel=hu.PIELES[4], pelo=hu.PELOS[3], alto=1.74, peinado="corto",
        camisa=(0.3, 0.42, 0.3), pose=dict(brazo_d=hu.ADELANTE, brazo_i=hu.ADELANTE, cabeza=(-0.2, -0.3)),
        cosas=[hu.en_mano(-1, hu.tableta)])
persona("s5", (-2.15, 6.7, 0), math.radians(-40), piel=hu.PIELES[3], pelo=hu.PELOS[0], alto=1.66, peinado="moño",
        mujer=True, camisa=(0.7, 0.62, 0.42), pose=dict(brazo_d=hu.APLAUSO, brazo_i=hu.APLAUSO, cabeza=(0.1, 0.4)))
persona("men", (PUERTA_X, PUERTA_Y + 0.4, 0), math.radians(-8), piel=hu.PIELES[0], pelo=hu.PELOS[1], alto=1.74,
        ropa="chaqueta", peinado="gorra", pantalon=(0.08, 0.09, 0.14),
        pose=dict(brazo_i=hu.ADELANTE, brazo_d=hu.OREJA, cabeza=(0.0, 0.15), risa=0.4),
        cosas=[hu.en_mano(1, hu.pizza), hu.en_mano(-1, hu.celular)])

# neblina tenue para que la luz azul se note en el aire
bpy.ops.mesh.primitive_cube_add(size=1); v = bpy.context.active_object
v.scale = (9, 13, 3.55); v.location = (0, 6, 1.79)
mv = bpy.data.materials.new("neblina"); mv.use_nodes = True
nn = mv.node_tree.nodes; nn.remove(nn["Principled BSDF"])
vol = nn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.006
mv.node_tree.links.new(vol.outputs[0], nn["Material Output"].inputs["Volume"])
v.data.materials.append(mv)

CAM = Vector((0.1, 1.3, 1.62))
bl.camara(tuple(CAM), comun.mirar(CAM, (0.2, NUCLEO.y, 1.25)), lente=30)
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"))

rgba = comun.leer_png(os.path.join(OUT, "render.png"))
lin = comun.a_lineal(rgba[..., :3])
lin = comun.halo(lin, umbral=0.6, radios=(1 * ESC, 4 * ESC, 12 * ESC), fuerza=0.5)
img = comun.vineta(comun.a_srgb(lin), 0.35)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
g = genesis.a_genesis(peq, fuerza=0.08, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
