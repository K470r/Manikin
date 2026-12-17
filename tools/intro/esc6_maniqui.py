#!/usr/bin/env python3
"""Intro, escena 6 (El maniquí despierta): la tienda destruida del centro comercial, de noche. SERA (etapa 1, el
maniquí limpio, el mismo modelo del juego) está de pie en su pedestal de recarga, con la cabeza caída. El cable del
poste de recarga entra por la nuca y hace chispa; los ojos se encienden en cian. Por la vidriera rota entra la luz
naranja de los incendios de afuera; la luz roja de emergencia gira en el techo.

En la consola: la tienda es la sala de recarga (planos A y B); el acercamiento al maniquí son cuadros precalculados
de 128x160; las chispas son las partículas que ya existen; los ojos se encienden por paleta.

Uso: python3 tools/intro/esc6_maniqui.py SALIDA_DIR [muestras] [escala] [ojos 0|1] [amplia|cerca]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import bl, comun, genesis, androide

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc6"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
OJOS = int(sys.argv[4]) if len(sys.argv) > 4 else 1
TOMA = sys.argv[5] if len(sys.argv) > 5 else "amplia"     # amplia | cerca
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(6)
CIAN = (0.15, 0.85, 1.0)
CREMA = (0.86, 0.83, 0.75)
NARANJA = (1.0, 0.42, 0.12)
ROJO = (1.0, 0.06, 0.03)

esc = bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.4, look="AgX - Punchy")
esc.cycles.volume_bounces = 0
mundo = bpy.data.worlds.new("w"); esc.world = mundo
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.002, 0.002, 0.003, 1)
col = bl.coleccion("tienda")

# ---- SERA, etapa 1, cabeza caída y puño derecho que empieza a cerrarse ----
cs = bl.coleccion("sera")
POSE = {"cabeza": (14, 0, -8),
        "hombro_I": (0.14, 0.04, -1), "codo_I": (0.06, -0.12, -1),
        "hombro_D": (-0.14, 0.04, -1), "codo_D": (-0.06, -0.16, -1),
        "cadera_I": (0.09, 0.0, -1), "rodilla_I": (0.04, 0.03, -1),
        "cadera_D": (-0.09, 0.0, -1), "rodilla_D": (-0.04, 0.03, -1),
        "mano_I": 0.35, "mano_D": 0.85}
sera = androide.Androide(cs, cs, nombre="sera", estilo="maniqui", placa=CREMA, desgaste=0.08, sucio=0.15,
                         visor=CIAN if OJOS else (0.02, 0.03, 0.04), nucleo=CIAN if OJOS else (0.02, 0.03, 0.04),
                         musculo=CIAN, visor_fuerza=10.0 if OJOS else 0.0, pose=POSE)
sera.armar().colocar(1.0, 0.0, 0.0, -14)
PED_H = 0.16
for o in sera.objs:
    if o.parent is None:
        o.location.z += PED_H
bl.actualizar()
CUELLO = Vector((0.0, 0.08, 1.47 + PED_H))

# ---- pedestal de recarga y poste con el brazo del cable ----
cromo = bl.mat_simple("cromo", (0.6, 0.6, 0.62), rough=0.22, metal=1.0)
oscuro = bl.mat_simple("oscuro", (0.03, 0.032, 0.036), rough=0.4, metal=0.5)
anillo = bl.mat_simple("anillo", (0, 0, 0), emis=CIAN, fuerza=14.0 if OJOS else 4.0)
bl.tubo("base", (0, 0, 0), (0, 0, PED_H - 0.03), 0.62, oscuro, col, lados=64)
bl.tubo("tapa", (0, 0, PED_H - 0.03), (0, 0, PED_H), 0.58, cromo, col, lados=64)
bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.012, major_segments=96, minor_segments=8)
t = bpy.context.active_object; t.location = (0, 0, PED_H - 0.035); t.data.materials.append(anillo)
POSTE = Vector((0.0, 0.62, 0.0))
bl.tubo("poste", tuple(POSTE), tuple(POSTE + Vector((0, 0, 2.05))), 0.07, oscuro, col)
bl.caja("caja_poste", tuple(POSTE + Vector((0, 0.02, 1.0))), (0.24, 0.16, 0.5), oscuro, col, bisel=0.02)
for k in range(4):
    bl.caja(f"luz_poste{k}", tuple(POSTE + Vector((0, -0.065, 0.86 + k * 0.08))), (0.12, 0.01, 0.02),
            bl.mat_simple(f"lp{k}", (0, 0, 0), emis=CIAN if k < 2 or OJOS else (0.2, 0.2, 0.2), fuerza=6), col)
brazo_a = POSTE + Vector((0, 0, 1.9))
bl.tubo("brazo", tuple(brazo_a), tuple(CUELLO + Vector((0, 0.18, 0.12))), 0.03, oscuro, col)
bl.cable("cable_nuca", [tuple(CUELLO + Vector((0, 0.18, 0.12))), tuple(CUELLO + Vector((0.02, 0.16, 0.02))),
                        tuple(CUELLO + Vector((0.0, 0.08, -0.02)))], 0.014, bl.mat_simple("goma", (0.02, 0.02, 0.02), rough=0.5), col)
bl.cable("cable_suelo", [tuple(POSTE + Vector((0.05, 0.05, 0.6))), tuple(POSTE + Vector((0.25, 0.3, 0.02))),
                         (0.9, 1.3, 0.02), (1.6, 1.8, 0.02)], 0.02, bl.mat_simple("goma2", (0.02, 0.02, 0.02), rough=0.5), col)

# ---- la tienda: piso, paredes, estantes caídos, percheros, vidriera rota, techo con paneles colgando ----
piso = bl.mat_placa("piso", (0.24, 0.23, 0.22), desgaste=0.6, sucio=0.8, tinte_sucio=(0.06, 0.05, 0.04), escala=2.0, paneles=0.8)
pared = bl.mat_placa("pared", (0.17, 0.16, 0.15), desgaste=0.15, sucio=0.85, tinte_sucio=(0.05, 0.04, 0.035), escala=0.6, paneles=0.3)
metal = bl.mat_oxido("metal", pintura=(0.12, 0.12, 0.13), oxido=0.3, sucio=0.6, escala=1.0)
madera = bl.mat_simple("madera", (0.12, 0.08, 0.05), rough=0.7)
tela_cols = [(0.35, 0.08, 0.06), (0.08, 0.1, 0.2), (0.3, 0.28, 0.22), (0.05, 0.05, 0.05)]
bl.caja("piso", (0, 1.5, -0.05), (14, 12, 0.1), piso, col)
bl.caja("fondo", (0, 4.0, 2.0), (14, 0.2, 4.2), pared, col)
bl.caja("pared_D", (4.2, 1.5, 2.0), (0.2, 12, 4.2), pared, col)
bl.caja("techo", (0, 1.5, 4.05), (14, 12, 0.1), pared, col)
# vidriera rota a la izquierda: marco y vidrios en punta; afuera, resplandor naranja
for z in (0.05, 3.2):
    bl.caja(f"marco_h{z}", (-3.6, 1.5, z), (0.12, 8, 0.1), metal, col)
for yv in (-1.5, 0.5, 2.5):
    bl.caja(f"marco_v{yv}", (-3.6, yv, 1.6), (0.12, 0.1, 3.2), metal, col)
vidrio = bl.mat_simple("vidrio", (0.8, 0.85, 0.9), rough=0.05, trans=1.0, ior=1.5)
for k in range(9):    # trozos de vidrio que quedan en el marco
    y0 = rnd.uniform(-2.2, 3.2); z0 = rnd.choice([0.1, 3.15])
    alto = rnd.uniform(0.2, 0.8) * (1 if z0 < 1 else -1)
    bl.malla(f"vid{k}", [(-3.6, y0, z0), (-3.6, y0 + rnd.uniform(0.3, 0.7), z0), (-3.6, y0 + rnd.uniform(0.1, 0.5), z0 + alto)],
             [(0, 1, 2)], vidrio, col, subdiv=0, suave=False)
fuego = bl.mat_simple("fuego_afuera", (0, 0, 0), emis=NARANJA, fuerza=2.5)
bl.caja("afuera", (-7.5, 1.5, 1.8), (0.2, 14, 6), fuego, col)
# estantes y percheros
for k in range(3):
    x = 1.2 + k * 1.1
    bl.caja(f"estante{k}", (x, 3.7, 1.0), (0.9, 0.4, 2.0), madera, col, bisel=0.01)
    for j in range(3):
        bl.caja(f"tabla{k}{j}", (x, 3.55, 0.4 + j * 0.6), (0.88, 0.45, 0.03), madera, col)
bl.caja("estante_caido", (2.4, 2.2, 0.22), (2.0, 0.45, 0.4), madera, col, rot=(0.0, 0.08, math.radians(25)), bisel=0.01)
for k in range(2):
    x0, y0 = -1.6 + k * 0.9, 2.4 + k * 0.5
    bl.tubo(f"perch{k}", (x0, y0, 0), (x0, y0, 1.5), 0.015, metal, col)
    bl.tubo(f"perch_b{k}", (x0 - 0.5, y0, 1.5), (x0 + 0.5, y0, 1.5), 0.012, metal, col)
    for j in range(5):
        c = rnd.choice(tela_cols)
        bl.caja(f"ropa{k}{j}", (x0 - 0.4 + j * 0.2, y0, 1.12), (0.05, 0.42, 0.74), bl.mat_tela(f"t{k}{j}", c, sucio=0.6, rotos=0.4), col,
                rot=(0, rnd.uniform(-0.1, 0.1), 0))
bl.tubo("perch_caido", (-0.4, 1.1, 0.03), (0.9, 1.6, 0.03), 0.015, metal, col)
for j in range(7):   # ropa y escombro en el piso
    bl.caja(f"trapo{j}", (rnd.uniform(-2.5, 3.5), rnd.uniform(-1.5, 3.0), 0.02), (rnd.uniform(0.3, 0.6), rnd.uniform(0.2, 0.5), 0.03),
            bl.mat_tela(f"tp{j}", rnd.choice(tela_cols), sucio=0.8, rotos=0.6), col, rot=(0, 0, rnd.uniform(0, 3)))
for j in range(40):
    s = rnd.uniform(0.03, 0.14)
    bl.caja(f"escombro{j}", (rnd.uniform(-3.2, 3.8), rnd.uniform(-1.8, 3.4), s / 2), (s, s * rnd.uniform(0.6, 1.4), s * 0.7), pared, col,
            rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)))
# paneles de luz del techo, uno colgando torcido de sus cables
for k, (x, y) in enumerate([(-1.0, 0.0), (1.5, 2.0)]):
    bl.caja(f"panel{k}", (x, y, 3.95), (1.2, 0.6, 0.06), bl.mat_simple(f"pan{k}", (0.6, 0.6, 0.6), rough=0.4), col)
bl.caja("panel_colg", (1.9, -0.3, 3.1), (1.2, 0.6, 0.05), bl.mat_simple("pan_c", (0.5, 0.5, 0.5), rough=0.4), col,
        rot=(0.25, math.radians(-40), 0.1))
bl.cable("cab_colg", [(1.4, -0.3, 4.0), (1.45, -0.3, 3.6), (1.5, -0.3, 3.4)], 0.008, oscuro, col)
# baliza roja de emergencia
bl.esfera("baliza", (-2.6, 3.8, 3.7), 0.09, bl.mat_simple("bal", (0, 0, 0), emis=ROJO, fuerza=30), col)

# ---- luces ----
bl.luz("fuego", "AREA", (-5.0, 0.8, 1.6), (0, math.radians(-90), 0), 1400.0, NARANJA, tam=3)
bpy.data.objects["fuego"].rotation_euler = comun.mirar(Vector((-5.0, 0.8, 1.6)), Vector((0, 0.5, 1.0)))
bl.luz("emerg", "SPOT", (-2.6, 3.7, 3.6), (0, 0, 0), 250.0, ROJO, tam=0.1)
bpy.data.objects["emerg"].rotation_euler = comun.mirar(Vector((-2.6, 3.7, 3.6)), Vector((0.5, 0.5, 0.5)))
bpy.data.objects["emerg"].data.spot_size = math.radians(55)
bl.luz("pedestal", "POINT", (0, -0.1, 0.35), (0, 0, 0), 80.0 if OJOS else 20.0, CIAN, tam=0.3)
bl.luz("contra", "AREA", (1.2, 2.2, 3.0), (0, 0, 0), 260.0, (0.55, 0.7, 1.0), tam=1.0)
bpy.data.objects["contra"].rotation_euler = comun.mirar(Vector((1.2, 2.2, 3.0)), CUELLO)
bl.luz("chispa", "POINT", tuple(CUELLO + Vector((0.03, 0.1, 0.02))), (0, 0, 0), 35.0, (0.7, 0.9, 1.0), tam=0.02)
if OJOS:
    bl.luz("visor", "POINT", (0.0, -0.25, 1.68 + PED_H), (0, 0, 0), 4.0, CIAN, tam=0.05)
# polvo en el aire
bpy.ops.mesh.primitive_cube_add(size=1); v = bpy.context.active_object
v.scale = (7.8, 7, 4.0); v.location = (0.2, 1.5, 2.0)
mv = bpy.data.materials.new("polvo"); mv.use_nodes = True
nn = mv.node_tree.nodes; nn.remove(nn["Principled BSDF"])
vol = nn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.012
vol.inputs["Anisotropy"].default_value = 0.4
mv.node_tree.links.new(vol.outputs[0], nn["Material Output"].inputs["Volume"])
v.data.materials.append(mv)

if TOMA == "cerca":   # primer plano: cabeza y hombros, la chispa en la nuca y los ojos
    CAM = Vector((0.55, -1.25, 1.78))
    MIRA = Vector((0.02, 0.0, 1.71))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=38)
    esc.camera.data.dof.use_dof = True
    esc.camera.data.dof.focus_distance = (CAM - Vector((0, -0.12, 1.72))).length
    esc.camera.data.dof.aperture_fstop = 2.8
else:
    CAM = Vector((1.3, -4.4, 1.0))
    MIRA = Vector((0.1, 0.0, 1.08))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=40)
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"))

# ---- chispas en la nuca (en numpy, sobre el render) ----
p = comun.proyectar([tuple(CUELLO + Vector((0.03, 0.1, 0.02)))])[0]
rgba = comun.leer_png(os.path.join(OUT, "render.png"))
lin = comun.a_lineal(rgba[..., :3])
rr = np.random.default_rng(3)
for _ in range(14):
    a = rr.uniform(-math.pi, 0.4); l = rr.uniform(3, 12) * ESC
    x1, y1 = p[0] + l * math.cos(a), p[1] + l * math.sin(a) + rr.uniform(0, 6) * ESC
    comun.trazo(lin, p[0], p[1], x1, y1, np.array([0.8, 0.95, 1.0]) * rr.uniform(1.5, 4), ancho=1)
yy, xx = np.mgrid[0:RH, 0:RW]
d = np.hypot(xx - p[0], yy - p[1])
lin += (np.exp(-(d / (1.5 * ESC)) ** 2) * 3 + np.exp(-(d / (6 * ESC)) ** 2) * 0.3)[..., None] * np.array([0.6, 0.9, 1.0])
lin = comun.halo(lin, umbral=0.6, radios=(1 * ESC, 4 * ESC, 14 * ESC), fuerza=0.6)
img = comun.vineta(comun.a_srgb(lin), 0.45)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)

g = genesis.a_genesis(peq, fuerza=0.05, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
