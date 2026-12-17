#!/usr/bin/env python3
"""Intro, escena 6 (El maniquí despierta): la tienda destruida del centro comercial, de noche. SERA, el mismo maniquí
del juego (tools/art3d/sera3d.py: carcasa crema, uniones negras, visor y núcleo cian, piezas duras como las figuras
articuladas de referencia), está de pie en su pedestal de recarga con la cabeza caída. El cable del poste entra por la
nuca y hace chispa; el visor y el núcleo se encienden en cian. Atrás, en la penumbra, otros maniquíes de prueba sin
vida, uno caído. Por la vidriera rota entra la luz naranja de los incendios; la luz roja de emergencia en el techo.

Las paredes llevan paneles ranurados de exhibición y estantes para que no queden degradados lisos (en la Genesis un
degradado grande se ve manchado).

Uso: python3 tools/intro/esc6_maniqui.py SALIDA_DIR [muestras] [escala] [ojos 0|1] [amplia|cerca]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector, Matrix
import bl, comun, genesis, sera3d

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc6"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 128
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
OJOS = int(sys.argv[4]) if len(sys.argv) > 4 else 1
TOMA = sys.argv[5] if len(sys.argv) > 5 else "amplia"     # amplia | cerca
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(6)
CIAN = sera3d.CIAN
NARANJA = (1.0, 0.42, 0.12)
ROJO = (1.0, 0.06, 0.03)

esc = bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.2, look="AgX - Punchy")
esc.cycles.volume_bounces = 0
mundo = bpy.data.worlds.new("w"); esc.world = mundo
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.002, 0.002, 0.003, 1)
col = bl.coleccion("tienda")

# ---- SERA en su pedestal ----
PED_H = 0.14
cs = bl.coleccion("sera")
pose = dict(sera3d.POSE_DORMIDA)
if TOMA == "cerca" and OJOS:
    pose["cabeza"] = (9, -4, 2)          # el visor se enciende y la cabeza empieza a subir
if TOMA == "dedos":   # prólogo 1: la mano derecha cuelga junto al muslo y los dedos se mueven uno por uno
    pose["cabeza"] = (14, -4, 2)
    pose["brazo_D"] = (9, -4, 16)
    pose["giro_D"] = 0
    pose["dedos_D"] = {"indice": (8, 10, 6), "medio": (28, 34, 20), "anular": (55, 62, 38), "menique": (75, 80, 50),
                       "pulgar": (30, 18, 14)}
if TOMA == "manos":   # prólogo 3: SERA levanta las manos frente al pecho, palmas arriba, y se las mira
    pose["cabeza"] = (45, 0, 0)
    pose["torso"] = 2
    pose["brazo_I"] = (-14, -22, -106); pose["brazo_D"] = (-14, -20, -112)
    pose["giro_I"] = -55; pose["giro_D"] = -50
    pose["dedos_I"] = {"indice": (12, 14, 8), "medio": (16, 18, 10), "anular": (22, 24, 14), "menique": (28, 30, 18),
                       "pulgar": (45, 10, 8)}
    pose["dedos_D"] = {"indice": (20, 30, 18), "medio": (26, 34, 20), "anular": (34, 40, 24), "menique": (40, 46, 30),
                       "pulgar": (35, 20, 12)}
# cuadros de la animación del prólogo: DEDOS='{"D": {"indice": [50, 60, 40]}, "I": {...}}' cambia solo esos dedos
if os.environ.get("DEDOS"):
    import json
    for lado, cambios in json.loads(os.environ["DEDOS"]).items():
        pose["dedos_" + lado] = dict(pose["dedos_" + lado], **{k: tuple(v) for k, v in cambios.items()})
DETALLE = TOMA in ("dedos", "manos")
sera, P = sera3d.crear(cs, pose=pose, ojos=bool(OJOS), visor_fuerza=14.0, detalle=DETALLE)
sera3d.mover(sera, (0, 0, PED_H))
for k in P: P[k] = P[k] + Vector((0, 0, PED_H))
NUCA = P["nuca"]

cromo = bl.mat_simple("cromo", (0.55, 0.56, 0.58), rough=0.25, metal=1.0)
oscuro = bl.mat_simple("oscuro", (0.03, 0.032, 0.036), rough=0.45, metal=0.5)
anillo = bl.mat_simple("anillo", (0, 0, 0), emis=CIAN, fuerza=12.0 if OJOS else 3.0)
bl.tubo("base", (0, 0, 0), (0, 0, PED_H - 0.025), 0.56, oscuro, col, lados=64)
bl.tubo("tapa", (0, 0, PED_H - 0.025), (0, 0, PED_H), 0.52, cromo, col, lados=64)
bpy.ops.mesh.primitive_torus_add(major_radius=0.54, minor_radius=0.01, major_segments=96, minor_segments=8)
t = bpy.context.active_object; t.location = (0, 0, PED_H - 0.03); t.data.materials.append(anillo)
for a in range(8):    # pernos del pedestal
    ang = a * math.pi / 4 + 0.2
    bl.tubo(f"perno{a}", (0.46 * math.cos(ang), 0.46 * math.sin(ang), PED_H), (0.46 * math.cos(ang), 0.46 * math.sin(ang), PED_H + 0.008),
            0.018, oscuro, col)

# poste de recarga detrás, con el brazo que baja el cable a la nuca
POSTE = Vector((0.08, 0.52, 0.0))
bl.caja("poste", tuple(POSTE + Vector((0, 0, 1.05))), (0.16, 0.12, 2.1), oscuro, col, bisel=0.015)
bl.caja("poste_frente", tuple(POSTE + Vector((0, -0.065, 1.0))), (0.12, 0.012, 0.42), bl.mat_simple("pf", (0.05, 0.05, 0.055), rough=0.3), col)
for k in range(5):
    enc = OJOS or k < 2
    bl.caja(f"luz_poste{k}", tuple(POSTE + Vector((0, -0.073, 0.86 + k * 0.07))), (0.08, 0.006, 0.025),
            bl.mat_simple(f"lp{k}", (0, 0, 0), emis=CIAN if enc else (0.15, 0.15, 0.15), fuerza=8 if enc else 1), col)
BR = POSTE + Vector((0, 0, 2.0))
CODO = NUCA + Vector((0.0, 0.3, 0.32))
bl.tubo("brazo1", tuple(BR), tuple(CODO), 0.028, oscuro, col)
bl.esfera("brazo_codo", tuple(CODO), 0.04, oscuro, col)
goma = bl.mat_simple("goma", (0.015, 0.015, 0.017), rough=0.5)
bl.cable("cable_nuca", [tuple(CODO), tuple(CODO + Vector((0.01, -0.06, -0.14))), tuple(NUCA + Vector((0.0, 0.08, 0.04))),
                        tuple(NUCA + Vector((0, 0.012, 0)))], 0.011, goma, col)
bl.cable("cable_suelo", [tuple(POSTE + Vector((0.06, 0.04, 0.4))), tuple(POSTE + Vector((0.3, 0.25, 0.015))),
                         (1.1, 1.4, 0.015), (2.4, 1.9, 0.015)], 0.02, goma, col)

# ---- la tienda ----
piso = bl.mat_placa("piso", (0.22, 0.21, 0.2), desgaste=0.5, sucio=0.8, tinte_sucio=(0.06, 0.05, 0.04), escala=1.2, paneles=1.0,
                    rough=0.7)
pared = bl.mat_placa("pared", (0.2, 0.19, 0.18), desgaste=0.1, sucio=0.7, tinte_sucio=(0.06, 0.05, 0.045), escala=1.5, paneles=0.0)
ranura = bl.mat_simple("ranura", (0.02, 0.02, 0.022), rough=0.6)
metal = bl.mat_oxido("metal", pintura=(0.12, 0.12, 0.13), oxido=0.3, sucio=0.6, escala=1.0)
madera = bl.mat_placa("madera", (0.16, 0.1, 0.06), desgaste=0.3, sucio=0.6, escala=1.0, paneles=0.0)
tela_cols = [(0.35, 0.07, 0.05), (0.07, 0.09, 0.2), (0.3, 0.27, 0.2), (0.05, 0.05, 0.05), (0.12, 0.2, 0.12)]
bl.caja("piso", (0, 1.0, -0.05), (14, 12, 0.1), piso, col)
FONDO_Y = 3.3
bl.caja("fondo", (0, FONDO_Y + 0.1, 2.0), (14, 0.2, 4.2), pared, col)
for k in range(22):     # pared de exhibición ranurada (rompe el degradado)
    bl.caja(f"ranura{k}", (0.5, FONDO_Y - 0.002, 0.3 + k * 0.13), (8.0, 0.02, 0.018), ranura, col)
for x in (-3.5, -1.0, 1.5, 4.0):     # columnas
    bl.caja(f"col{x}", (x, FONDO_Y - 0.1, 2.0), (0.35, 0.3, 4.2), pared, col, bisel=0.01)
bl.caja("pared_D", (4.6, 1.0, 2.0), (0.2, 12, 4.2), pared, col)
bl.caja("techo", (0, 1.0, 3.6), (14, 12, 0.1), oscuro, col)
for k in range(6):     # vigas del techo
    bl.caja(f"viga{k}", (-3 + k * 1.4, 1.0, 3.5), (0.12, 12, 0.18), oscuro, col)
# vidriera rota a la izquierda: los parantes dejan rayas de luz naranja en el piso
for z in (0.05, 3.2):
    bl.caja(f"marco_h{z}", (-3.4, 1.0, z), (0.12, 8, 0.1), metal, col)
for yv in (-1.8, -0.9, 0.0, 0.9, 1.8, 2.7):
    bl.caja(f"marco_v{yv}", (-3.4, yv, 1.6), (0.12, 0.08, 3.2), metal, col)
vidrio = bl.mat_simple("vidrio", (0.8, 0.85, 0.9), rough=0.05, trans=1.0, ior=1.5)
for k in range(14):
    y0 = rnd.uniform(-2.2, 3.0); z0 = rnd.choice([0.1, 3.15])
    alto = rnd.uniform(0.2, 0.9) * (1 if z0 < 1 else -1)
    bl.malla(f"vid{k}", [(-3.4, y0, z0), (-3.4, y0 + rnd.uniform(0.2, 0.6), z0), (-3.4, y0 + rnd.uniform(0.05, 0.5), z0 + alto)],
             [(0, 1, 2)], vidrio, col, subdiv=0, suave=False)
for k in range(30):    # vidrio roto en el piso
    s = rnd.uniform(0.02, 0.08)
    bl.caja(f"vidp{k}", (rnd.uniform(-3.3, -1.5), rnd.uniform(-2.0, 2.5), 0.003), (s, s * 0.6, 0.004), vidrio, col,
            rot=(0, 0, rnd.uniform(0, 3)))
# afuera: cielo de humo iluminado por los incendios (ruido) y siluetas de edificios contra él
fuego, n, l, b = bl.nodos("fuego_afuera")
for x in list(n):
    if x.type != "OUTPUT_MATERIAL": n.remove(x)
em = n.new("ShaderNodeEmission")
r1 = bl.ruido(n, 3.0, 6, None, l, 0.6)
rp = bl.rampa(n, (0.08, 0.012, 0.004), (1.0, 0.5, 0.16), 0.3, 0.75)
l.new(r1.outputs["Fac"], rp.inputs["Fac"]); l.new(rp.outputs["Color"], em.inputs["Color"])
em.inputs["Strength"].default_value = 4.0
l.new(em.outputs[0], n["Material Output"].inputs["Surface"])
bl.caja("afuera", (-8.0, 1.0, 1.8), (0.2, 16, 8), fuego, col)
negro_ed = bl.mat_simple("edificio", (0.01, 0.01, 0.012), rough=0.9)
for k in range(9):
    yb = -3.0 + k * 0.9 + rnd.uniform(-0.2, 0.2)
    hb = rnd.uniform(1.2, 4.5)
    bl.caja(f"edif{k}", (-6.5 - rnd.uniform(0, 0.8), yb, hb / 2 - 0.5), (0.6, rnd.uniform(0.5, 0.9), hb), negro_ed, col)
    if rnd.random() < 0.5:   # antena o viga torcida
        bl.caja(f"edif_v{k}", (-6.4, yb, hb - 0.5), (0.05, 0.05, 0.6), negro_ed, col, rot=(rnd.uniform(-0.5, 0.5), 0, 0))
# estantes al fondo con cajas y ropa doblada
for k in range(3):
    x = 1.9 + k * 0.95
    bl.caja(f"estante{k}", (x, FONDO_Y - 0.25, 1.0), (0.85, 0.36, 2.0), madera, col, bisel=0.01)
    for j in range(4):
        z = 0.25 + j * 0.5
        bl.caja(f"tabla{k}{j}", (x, FONDO_Y - 0.4, z), (0.85, 0.4, 0.025), madera, col)
        for i in range(rnd.randint(1, 4)):
            w = rnd.uniform(0.12, 0.22)
            bl.caja(f"doblada{k}{j}{i}", (x - 0.32 + i * 0.21, FONDO_Y - 0.42, z + 0.05), (w, 0.28, rnd.uniform(0.05, 0.12)),
                    bl.mat_tela(f"td{k}{j}{i}", rnd.choice(tela_cols), sucio=0.6, rotos=0.2), col, rot=(0, 0, rnd.uniform(-0.15, 0.15)))
bl.caja("estante_caido", (2.6, 1.9, 0.2), (1.8, 0.4, 0.38), madera, col, rot=(0.0, 0.1, math.radians(22)), bisel=0.01)
# percheros
for k, (x0, y0) in enumerate([(-1.9, 2.3), (-0.8, 2.75)]):
    bl.tubo(f"perch{k}", (x0, y0, 0), (x0, y0, 1.5), 0.015, metal, col)
    bl.tubo(f"perch_b{k}", (x0 - 0.5, y0, 1.5), (x0 + 0.5, y0, 1.5), 0.012, metal, col)
    for j in range(6):
        bl.caja(f"ropa{k}{j}", (x0 - 0.42 + j * 0.17, y0, 1.12), (0.04, 0.42, 0.74),
                bl.mat_tela(f"t{k}{j}", rnd.choice(tela_cols), sucio=0.6, rotos=0.4), col, rot=(0, rnd.uniform(-0.12, 0.12), 0))
for j in range(8):
    bl.caja(f"trapo{j}", (rnd.uniform(-2.6, 3.5), rnd.uniform(-1.5, 2.8), 0.015), (rnd.uniform(0.3, 0.6), rnd.uniform(0.2, 0.5), 0.025),
            bl.mat_tela(f"tp{j}", rnd.choice(tela_cols), sucio=0.8, rotos=0.6), col, rot=(0, 0, rnd.uniform(0, 3)))
for j in range(50):
    s = rnd.uniform(0.03, 0.13)
    bl.caja(f"escombro{j}", (rnd.uniform(-3.2, 4.2), rnd.uniform(-1.8, 3.0), s / 2), (s, s * rnd.uniform(0.6, 1.4), s * 0.7), pared, col,
            rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)))
# panel del techo caído, colgando de un cable
bl.caja("panel_colg", (1.6, 0.4, 2.85), (1.1, 0.55, 0.05), bl.mat_simple("pan_c", (0.4, 0.4, 0.4), rough=0.4), col,
        rot=(0.3, math.radians(-38), 0.1))
bl.cable("cab_colg", [(1.15, 0.4, 3.5), (1.18, 0.4, 3.25), (1.2, 0.4, 3.1)], 0.008, oscuro, col)
bl.esfera("baliza", (-2.4, FONDO_Y - 0.15, 3.3), 0.08, bl.mat_simple("bal", (0, 0, 0), emis=ROJO, fuerza=40), col)

# otros maniquíes de prueba, sin vida y polvorientos: uno de pie al fondo, uno caído
gris = (0.34, 0.33, 0.3)
cm = bl.coleccion("otros")
m1, _ = sera3d.crear(cm, pose={"cabeza": (8, 20, 0), "brazo_I": (5, 0, 5), "brazo_D": (10, 30, 70)}, ojos=False,
                     crema=gris, desgaste=0.4, sucio=0.7, nombre="m1")
sera3d.mover(m1, (2.0, 2.3, 0), giro=-25)
m2, _ = sera3d.crear(cm, pose={"cabeza": (-20, 40, 0), "brazo_I": (60, 10, 30), "brazo_D": (20, 70, 40),
                               "pierna_I": (25, 6, 30), "pierna_D": (-5, 4, 5)}, ojos=False,
                     crema=gris, desgaste=0.5, sucio=0.8, nombre="m2")
sera3d.transformar(m2, Matrix.Translation((-1.1, 1.0, 0.14)) @ Matrix.Rotation(math.radians(70), 4, "Z") @
                   Matrix.Rotation(math.radians(-88), 4, "X"))

# ---- luces ----
L = bl.luz("fuego", "AREA", (-4.6, 0.4, 2.2), (0, 0, 0), 1700.0, NARANJA, tam=2.2)
L.rotation_euler = comun.mirar(Vector((-4.6, 0.4, 2.2)), Vector((0, 0.6, 0.4)))
L = bl.luz("emerg", "SPOT", (-2.4, FONDO_Y - 0.3, 3.25), (0, 0, 0), 300.0, ROJO, tam=0.05)
L.rotation_euler = comun.mirar(Vector((-2.4, FONDO_Y - 0.3, 3.25)), Vector((0.2, 1.2, 0.0)))
L.data.spot_size = math.radians(70); L.data.spot_blend = 0.4
bl.luz("pedestal", "POINT", (0, -0.15, PED_H + 0.12), (0, 0, 0), 22.0 if OJOS else 10.0, CIAN, tam=0.25)
L = bl.luz("contra", "SPOT", (0.9, 1.9, 3.0), (0, 0, 0), 420.0, (0.75, 0.82, 1.0), tam=0.3)
L.rotation_euler = comun.mirar(Vector((0.9, 1.9, 3.0)), P["cabeza"] + Vector((0, 0, -0.5)))
L.data.spot_size = math.radians(28); L.data.spot_blend = 0.5
L = bl.luz("clave", "SPOT", (1.8, -2.2, 2.6), (0, 0, 0), 260.0, (0.95, 0.9, 0.85), tam=0.4)
L.rotation_euler = comun.mirar(Vector((1.8, -2.2, 2.6)), P["cabeza"] + Vector((0, 0, -0.6)))
L.data.spot_size = math.radians(30); L.data.spot_blend = 0.6
bl.luz("chispa", "POINT", tuple(NUCA + Vector((0.02, 0.05, 0.02))), (0, 0, 0), 30.0, (0.7, 0.9, 1.0), tam=0.02)
if OJOS:
    bl.luz("visor", "POINT", tuple(P["visor"] + Vector((0, -0.08, -0.02))), (0, 0, 0), 3.0, CIAN, tam=0.05)
    bl.luz("nucleo", "POINT", tuple(P["nucleo"] + Vector((0, -0.06, 0))), (0, 0, 0), 1.5, CIAN, tam=0.03)
# polvo en el aire (hace visibles los conos de luz)
bpy.ops.mesh.primitive_cube_add(size=1); v = bpy.context.active_object
v.scale = (7.6, 6.8, 3.5); v.location = (0.5, 0.6, 1.75)
mv = bpy.data.materials.new("polvo"); mv.use_nodes = True
nn = mv.node_tree.nodes; nn.remove(nn["Principled BSDF"])
vol = nn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.01
vol.inputs["Anisotropy"].default_value = 0.45
mv.node_tree.links.new(vol.outputs[0], nn["Material Output"].inputs["Volume"])
v.data.materials.append(mv)

if TOMA == "dedos":    # primer plano bajo de la mano derecha; atrás, desenfocado, el aro del pedestal y la tienda
    MIRA = P["muneca1"] + Vector((0.0, 0.0, -0.1))
    CAM = MIRA + Vector((0.3, -0.34, -0.05))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA + Vector((-0.02, 0, 0.0))), lente=48)
    esc.camera.data.dof.use_dof = True
    esc.camera.data.dof.focus_distance = (CAM - MIRA).length
    esc.camera.data.dof.aperture_fstop = 2.8
    L = bl.luz("clave_mano", "SPOT", tuple(MIRA + Vector((0.35, -0.5, 0.35))), (0, 0, 0), 70.0, (0.95, 0.88, 0.8), tam=0.12)
    L.rotation_euler = comun.mirar(MIRA + Vector((0.35, -0.5, 0.35)), MIRA)
    L.data.spot_size = math.radians(25); L.data.spot_blend = 0.6
    bl.luz("aro_mano", "POINT", tuple(MIRA + Vector((-0.1, 0.12, -0.2))), (0, 0, 0), 6.0, CIAN, tam=0.05)
elif TOMA == "manos":  # SERA se mira las manos: tres cuartos desde abajo, las manos adelante y el visor encima
    MI = (P["muneca1"] + P["muneca-1"]) / 2
    MIRA = MI + (P["visor"] - MI) * 0.47
    CAM = MIRA + Vector((0.62, -0.78, -0.12))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=40)
    esc.camera.data.dof.use_dof = True
    esc.camera.data.dof.focus_distance = (CAM - MI).length
    esc.camera.data.dof.aperture_fstop = 5.6
    bl.luz("visor_luz", "SPOT", tuple(P["visor"] + Vector((0, -0.05, -0.02))), comun.mirar(P["visor"], MI), 5.0, CIAN, tam=0.06)
    L = bl.luz("clave_manos", "SPOT", tuple(MI + Vector((0.7, -0.7, 0.6))), (0, 0, 0), 22.0, (0.95, 0.9, 0.85), tam=0.25)
    L.rotation_euler = comun.mirar(MI + Vector((0.7, -0.7, 0.6)), MI + Vector((0, 0, 0.15)))
    L.data.spot_size = math.radians(30); L.data.spot_blend = 0.6
elif TOMA == "cerca":   # primer plano de perfil, un poco desde abajo: el visor a la izquierda, la nuca con el cable a la derecha
    MIRA = P["cabeza"] + Vector((0.0, 0.05, -0.08))
    CAM = MIRA + Vector((1.0, -0.5, -0.06))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=42)
    esc.camera.data.dof.use_dof = True
    esc.camera.data.dof.focus_distance = (CAM - P["visor"]).length
    esc.camera.data.dof.aperture_fstop = 8.0
else:
    CAM = Vector((1.1, -3.7, 0.9))
    MIRA = Vector((0.3, 0.5, 1.0))
    bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=32)
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"))

# ---- chispas en la nuca (numpy, sobre el render) ----
CHISPA = {"dedos": P["muneca1"] + Vector((0.0, 0.0, 0.0)), "manos": P["muneca1"]}.get(TOMA, NUCA + Vector((0.0, 0.03, 0.01)))
p = comun.proyectar([tuple(CHISPA)])[0]
rgba = comun.leer_png(os.path.join(OUT, "render.png"))
lin = comun.a_lineal(rgba[..., :3])
rr = np.random.default_rng(3)
largo = {"amplia": 1.0, "dedos": 0.7, "manos": 0.0}.get(TOMA, 2.2)
if largo > 0:
    for _ in range(16):
        a = rr.uniform(-math.pi * 0.95, -math.pi * 0.05) if rr.random() < 0.7 else rr.uniform(0, math.pi)
        l = rr.uniform(2, 9) * ESC * largo
        x1, y1 = p[0] + l * math.cos(a), p[1] + l * math.sin(a) + rr.uniform(0, 4) * ESC * largo
        comun.trazo(lin, p[0], p[1], x1, y1, np.array([0.8, 0.95, 1.0]) * rr.uniform(1.5, 4), ancho=1)
    yy, xx = np.mgrid[0:RH, 0:RW]
    d = np.hypot(xx - p[0], yy - p[1])
    lin += (np.exp(-(d / (1.2 * ESC * largo)) ** 2) * 3 + np.exp(-(d / (5 * ESC * largo)) ** 2) * 0.25)[..., None] * np.array([0.6, 0.9, 1.0])
lin = comun.halo(lin, umbral=0.7, radios=(1 * ESC, 4 * ESC, 12 * ESC), fuerza=0.5)
img = comun.vineta(comun.a_srgb(lin), 0.4)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H) ** 0.82   # levanta las sombras: el primer nivel de la Genesis es 14 %
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)

g = genesis.a_genesis(peq, fuerza=0.05, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
