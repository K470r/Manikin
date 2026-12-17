#!/usr/bin/env python3
"""Intro, escena 2 (El despertar en la oscuridad): el búnker de SERA. Pasillo de servidores apagados que se pierde en
la oscuridad; al fondo, en una cámara redonda, el núcleo: una esfera de vidrio con un punto de luz azul. Los cables
gruesos del piso van todos hacia él. Neblina en el aire: la luz azul hace rayos entre los gabinetes y el piso pulido
la refleja. La onda de luz que sale del núcleo se hace en la consola girando colores.

Uso: python3 tools/intro/esc2_servidores.py SALIDA_DIR [muestras] [escala]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector, Matrix, Euler
import bl, comun, genesis, nave

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc2"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(4)
AZUL = (0.15, 0.55, 1.0)
NUCLEO = Vector((0, 15.5, 1.5))

bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=1.0, look="AgX - Punchy")
bpy.context.scene.cycles.volume_bounces = 0
mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
col = bl.coleccion("escena")


def mat_piso():
    m, n, l, b = bl.nodos("piso")
    tc = n.new("ShaderNodeTexCoord")
    # baldosas de piso técnico 60 cm con juntas
    br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0 / 0.6
    br.offset = 0.0; br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Color1"].default_value = (0.05, 0.055, 0.06, 1); br.inputs["Color2"].default_value = (0.04, 0.045, 0.05, 1)
    br.inputs["Mortar"].default_value = (0.005, 0.005, 0.006, 1)
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    l.new(br.outputs["Color"], b.inputs["Base Color"])
    r = bl.ruido(n, 3.0, 6, tc.outputs["Object"], l)
    rr = bl.rampa(n, (0.08, 0.08, 0.08), (0.35, 0.35, 0.35), 0.4, 0.7)
    l.new(r.outputs["Fac"], rr.inputs["Fac"])
    l.new(rr.outputs["Color"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.2
    return m


def mat_frente():
    """Frente de gabinete: unidades de servidor de 1U y 2U apiladas (franjas con canto claro arriba y sombra abajo),
    manijas a los lados, rejilla fina, y una columna de LEDs apagados (algunos con un resto de luz azul)."""
    m, n, l, b = bl.nodos("frente")
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(sep.outputs["Y"], comb.inputs["X"]); l.new(sep.outputs["Z"], comb.inputs["Y"])
    v = comb.outputs["Vector"]
    br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
    br.offset = 0.0; br.squash = 1.0
    br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.089
    br.inputs["Mortar Size"].default_value = 0.007; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (0.05, 0.053, 0.06, 1); br.inputs["Color2"].default_value = (0.16, 0.17, 0.19, 1)
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1)
    l.new(v, br.inputs["Vector"])
    # rejilla fina sobre las unidades
    pv = n.new("ShaderNodeTexVoronoi"); pv.inputs["Scale"].default_value = 160.0; pv.inputs["Randomness"].default_value = 0.0
    l.new(v, pv.inputs["Vector"])
    hueco = bl.rampa(n, (0.35, 0.35, 0.35), (1, 1, 1), 0.2, 0.35)
    l.new(pv.outputs["Distance"], hueco.inputs["Fac"])
    c = bl.mezcla(n, l, br.outputs["Color"], hueco.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(c.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.3
    # relieve: la junta entre unidades se hunde (el canto de arriba agarra la luz azul)
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 0.004
    l.new(br.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs["Normal"], b.inputs["Normal"])
    # LEDs: columna en el borde izquierdo de cada unidad; unos pocos con brillo azul tenue
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 0.03, 1 / 0.0445, 1)
    l.new(v, mp.inputs["Vector"])
    lv = n.new("ShaderNodeTexVoronoi"); lv.inputs["Scale"].default_value = 1.0; lv.inputs["Randomness"].default_value = 0.0
    l.new(mp.outputs["Vector"], lv.inputs["Vector"])
    punto = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.12, 0.2)
    l.new(lv.outputs["Distance"], punto.inputs["Fac"])
    sel = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.965, 0.97)
    l.new(lv.outputs["Color"], sel.inputs["Fac"])
    k = bl.mate(n, l, "MULTIPLY", punto.outputs["Color"], sel.outputs["Color"])
    b.inputs["Emission Color"].default_value = (0.2, 0.6, 1.0, 1)
    ke = bl.mate(n, l, "MULTIPLY", k.outputs["Value"], 2.0)
    l.new(ke.outputs["Value"], b.inputs["Emission Strength"])
    return m


piso = mat_piso()
metal = nave.mat_casco("metal", base=(0.09, 0.095, 0.105), escala=2.0)
frente = mat_frente()
negro = bl.mat_simple("negro", (0.01, 0.01, 0.012), rough=0.5)
goma = bl.mat_simple("goma", (0.012, 0.012, 0.014), rough=0.35, coat=0.3)
vidrio = bl.mat_simple("vidrio", (0.8, 0.9, 1.0), rough=0.02, trans=1.0, ior=1.5)
luz_nucleo = nave.mat_luz("nucleo", AZUL, 60.0)
luz_anillo = nave.mat_luz("anillo", AZUL, 6.0)

# piso y techo
bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.active_object
p.scale = (14, 40, 1); p.location = (0, 10, 0); p.data.materials.append(piso)
bpy.ops.mesh.primitive_plane_add(size=1); t = bpy.context.active_object
t.scale = (14, 40, 1); t.location = (0, 10, 3.6); t.data.materials.append(negro)
# filas de gabinetes a cada lado del pasillo
for lado in (-1, 1):
    for fila in range(2):
        x = lado * (1.3 + fila * 2.2)
        for i in range(16):
            y = -1.0 + i * 0.66
            if y > 11.5: break
            alto = 2.25
            bl.caja(f"rack{lado}{fila}{i}", (x + lado * 0.5, y, alto / 2), (1.0, 0.62, alto), metal, col, bisel=0.01)
            bl.CAJA_APLICA = True
            f = bl.caja(f"frente{lado}{fila}{i}", (x - lado * 0.005, y, alto / 2 + 0.02), (0.02, 0.56, alto - 0.12), frente, col)
            bl.CAJA_APLICA = False
            for mz in (0.35, 1.2, 1.9):      # manijas
                bl.caja(f"manija{lado}{fila}{i}{mz}", (x - lado * 0.03, y + 0.25, mz), (0.03, 0.02, 0.25), metal, col)
        bl.caja(f"bandeja{lado}{fila}", (x + lado * 0.5, 5.0, 2.95), (0.5, 13.0, 0.08), metal, col)
        for k in range(6):
            bl.tubo(f"cab_t{lado}{fila}{k}", (x + lado * (0.35 + 0.06 * k), -2, 3.02), (x + lado * (0.35 + 0.06 * k), 12, 3.02), 0.025, goma, col, lados=8)
# vigas del techo
for i in range(9):
    bl.caja(f"viga{i}", (0, -1 + i * 1.6, 3.4), (12, 0.18, 0.35), metal, col)
# cámara del núcleo: piso elevado redondo, anillos, columna de vidrio y la esfera
bl.tubo("tarima", (NUCLEO.x, NUCLEO.y, 0), (NUCLEO.x, NUCLEO.y, 0.25), 2.4, metal, col, lados=64)
bl.tubo("tarima2", (NUCLEO.x, NUCLEO.y, 0.25), (NUCLEO.x, NUCLEO.y, 0.35), 1.7, metal, col, lados=64)
bl.tubo("base", (NUCLEO.x, NUCLEO.y, 0.35), (NUCLEO.x, NUCLEO.y, 0.85), 0.55, metal, col, lados=48, r2=0.35)
bl.tubo("tapa", (NUCLEO.x, NUCLEO.y, 2.15), (NUCLEO.x, NUCLEO.y, 3.6), 0.35, metal, col, lados=48, r2=0.6)
bl.esfera("vidrio", tuple(NUCLEO), 0.55, vidrio, col, seg=64)
bl.esfera("punto", tuple(NUCLEO), 0.07, luz_nucleo, col)
for i, (r, inc) in enumerate([(0.85, 0.3), (1.05, -0.5), (1.25, 1.2)]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.022, major_segments=96, minor_segments=12)
    o = bpy.context.active_object; o.location = NUCLEO; o.rotation_euler = (inc, 0.3 * i, 0)
    o.data.materials.append(metal)
# anillos de luz en el piso (la onda)
for i, r in enumerate([2.6, 4.2]):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.025, major_segments=128, minor_segments=8)
    o = bpy.context.active_object; o.location = (NUCLEO.x, NUCLEO.y, 0.005); o.scale = (1, 1, 0.2)
    o.data.materials.append(luz_anillo)
# arcos/columnas de la cámara al fondo
for i in range(10):
    a = math.pi * (0.1 + 0.8 * i / 9)
    x, y = NUCLEO.x + 4.0 * math.cos(a), NUCLEO.y + 4.0 * math.sin(a) * 0.8 + 1.0
    bl.caja(f"col{i}", (x, y, 1.8), (0.4, 0.4, 3.6), metal, col, rot=(0, 0, a), bisel=0.02)
# cables gruesos del piso hacia el núcleo
for k in range(7):
    x0 = rnd.uniform(-1.0, 1.0)
    pts = [(x0 * 1.1, -2.0, 0.08), (x0, 4.0, 0.06), (x0 * 0.7, 9.0, 0.07),
           (NUCLEO.x + x0 * 0.6, NUCLEO.y - 2.6, 0.12), (NUCLEO.x + x0 * 0.35, NUCLEO.y - 1.4, 0.32),
           (NUCLEO.x + x0 * 0.2, NUCLEO.y - 0.55, 0.6)]
    bl.cable(f"cable{k}", pts, 0.045 + 0.02 * (k % 3), goma, col)
# luces de emergencia muy tenues en el techo del pasillo (para leer las siluetas de los gabinetes)
for i in range(5):
    bl.luz(f"emerg{i}", "AREA", (0, -1 + i * 2.6, 3.3), (0, 0, 0), 6.0, (0.5, 0.6, 0.8), tam=0.4)
# luz del núcleo
bl.luz("nucleo_luz", "POINT", tuple(NUCLEO), (0, 0, 0), 7000.0, AZUL, tam=0.1, reflejos=True)
bl.luz("anillo_luz", "POINT", (NUCLEO.x, NUCLEO.y - 1.0, 0.3), (0, 0, 0), 800.0, AZUL, tam=1.0)
# neblina: volumen en todo el cuarto
bpy.ops.mesh.primitive_cube_add(size=1); v = bpy.context.active_object
v.scale = (13.5, 38, 3.55); v.location = (0, 10, 1.79)
mv = bpy.data.materials.new("neblina"); mv.use_nodes = True
nn = mv.node_tree.nodes; nn.remove(nn["Principled BSDF"])
vol = nn.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.02
vol.inputs["Anisotropy"].default_value = 0.35
mv.node_tree.links.new(vol.outputs[0], nn["Material Output"].inputs["Volume"])
v.data.materials.append(mv)

CAM = Vector((0.3, 5.0, 0.9))
bl.camara(tuple(CAM), comun.mirar(CAM, (0.0, NUCLEO.y, 1.55)), lente=24)
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"))

rgba = comun.leer_png(os.path.join(OUT, "render.png"))
lin = comun.a_lineal(rgba[..., :3])
lin = comun.halo(lin, umbral=0.5, radios=(1 * ESC, 4 * ESC, 14 * ESC), fuerza=0.7)
img = comun.vineta(comun.a_srgb(lin), 0.4)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
# abrir las sombras de los gabinetes (la Genesis aplasta los grises muy bajos) y sembrar LEDs de estado
peq = np.clip(np.clip(peq, 0, 1) ** 0.78 * 1.08, 0, 1)
rng = np.random.default_rng(7)
for _ in range(120):
    xx = int(rng.integers(8, 105)) if rng.random() < 0.5 else int(rng.integers(218, 312))
    yy = int(rng.integers(28, 135))
    if peq[yy, xx].mean() < 0.04:
        continue
    peq[yy, xx] = [(0.35, 0.75, 1.0), (0.3, 1.0, 0.55), (1.0, 0.7, 0.25)][rng.choice(3, p=[0.6, 0.28, 0.12])]
g = genesis.a_genesis(peq, fuerza=0.1, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
