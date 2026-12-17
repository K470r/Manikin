#!/usr/bin/env python3
"""Intro, escena 3 (El error humano), toma 1: primer plano de macro del panel de red. El puerto rojo parpadea; el
conector del cable está a punto de entrar. Foco corto: el conector y el puerto nítidos, el resto del panel y los
LEDs del fondo se deshacen en manchas de luz. En la consola el LED rojo parpadea por paleta y el conector entra en
unos pocos cuadros; luego destello blanco (las 4 paletas a blanco).

Unidades: 1 unidad = 1 cm (scale_length 0.01, para que el desenfoque tenga el tamaño real de una macro).

Uso: python3 tools/intro/esc3_puerto.py SALIDA_DIR [muestras] [escala]
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import bl, comun, genesis

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc3"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)
rnd = random.Random(11)
ROJO = (1.0, 0.05, 0.02)
VERDE = (0.15, 1.0, 0.35)
AZUL = (0.2, 0.6, 1.0)

bl.nueva_escena()
bl.configurar_render(MUESTRAS, RW, RH, exposicion=1.0, look="AgX - Punchy")
esc = bpy.context.scene
esc.unit_settings.scale_length = 0.01
mundo = bpy.data.worlds.new("w"); esc.world = mundo
comun.cielo(mundo, arriba=(0.03, 0.04, 0.07), abajo=(0.01, 0.01, 0.015), fuerza=1.0)
col = bl.coleccion("escena")


def mat_cepillado(nombre, base=(0.09, 0.095, 0.1), rough=0.32):
    """Aluminio anodizado oscuro, cepillado en horizontal (ruido estirado) con huellas y polvo."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.05, 4.0, 4.0)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    rr = bl.ruido(n, 6.0, 6.0, coords=mp.outputs[0], l=l)
    vet = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.35, 0.75); l.new(rr.outputs["Fac"], vet.inputs[0])
    polvo = bl.ruido(n, 0.9, 4.0, coords=tc.outputs["Object"], l=l)
    pr = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.55, 0.75); l.new(polvo.outputs["Fac"], pr.inputs[0])
    c0 = n.new("ShaderNodeMixRGB"); c0.inputs[1].default_value = (*base, 1)
    c0.inputs[2].default_value = (base[0] * 1.6, base[1] * 1.6, base[2] * 1.6, 1)
    l.new(vet.outputs[0], c0.inputs[0])
    c1 = n.new("ShaderNodeMixRGB"); c1.inputs[2].default_value = (0.2, 0.19, 0.17, 1)
    l.new(c0.outputs[0], c1.inputs[1]); l.new(pr.outputs[0], c1.inputs[0])
    l.new(c1.outputs[0], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.85
    rmix = bl.rampa(n, (rough * 0.7,) * 3, (rough * 1.4,) * 3)
    l.new(vet.outputs[0], rmix.inputs[0]); l.new(rmix.outputs[0], b.inputs["Roughness"])
    try:
        b.inputs["Anisotropic"].default_value = 0.7
    except KeyError:
        pass
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.05
    l.new(rr.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs[0], b.inputs["Normal"])
    return m


panel = mat_cepillado("panel")
marco = mat_cepillado("marco", base=(0.16, 0.165, 0.17), rough=0.25)
negro = bl.mat_simple("hueco", (0.006, 0.006, 0.007), rough=0.7)
contacto = bl.mat_simple("contactos", (0.9, 0.7, 0.3), rough=0.2, metal=1.0)
plast = bl.mat_simple("bota", (0.03, 0.032, 0.035), rough=0.45, coat=0.3)
casquillo = bl.mat_simple("casquillo", (0.75, 0.76, 0.78), rough=0.18, metal=1.0)
bota_gris = bl.mat_simple("bota_gris", (0.22, 0.23, 0.25), rough=0.4, coat=0.3)
goma = bl.mat_simple("forro", (0.035, 0.04, 0.05), rough=0.5, coat=0.15)
etiqueta = bl.mat_simple("etiqueta", (0.2, 0.2, 0.19), rough=0.7)


def led(nombre, loc, color, fuerza, med=(0.5, 0.3, 0.3)):
    m = bl.mat_simple("m_" + nombre, (0, 0, 0), emis=color, fuerza=fuerza)
    return bl.caja(nombre, loc, med, m, col, bisel=0.08)


# placa frontal: 60 x 16 cm, frente en y = 0
bl.caja("placa", (0, 1.0, 0), (64, 2.0, 18), panel, col, bisel=0.15)
for x in (-30, 30):
    for z in (-6.5, 6.5):
        bl.tubo(f"tornillo{x}{z}", (x, -0.1, z), (x, 0.05, z), 0.55, marco, col)
# fila de puertos: el rojo es el 4 (x = 3)
PUERTOS = [-21, -15, -9, -3, 3, 9, 15, 21]
OBJ = 3
for i, x in enumerate(PUERTOS):
    bl.caja(f"marco{i}", (x, -0.25, -0.6), (4.2, 0.5, 3.6), marco, col, bisel=0.12)
    bl.caja(f"hueco{i}", (x, -0.52, -0.9), (3.2, 0.1, 2.5), negro, col)
    for k in range(8):   # contactos dorados al fondo del hueco
        bl.caja(f"pin{i}_{k}", (x - 1.2 + k * 0.34, -0.6, 0.0), (0.14, 0.05, 0.5), contacto, col)
    bl.caja(f"etq{i}", (x, -0.05, 2.6), (3.0, 0.1, 0.9), etiqueta, col)
    if x == OBJ:
        led(f"led{i}", (x - 1.3, -0.55, 0.95), ROJO, 120.0, med=(0.8, 0.3, 0.45))
        led(f"led{i}b", (x + 1.3, -0.55, 0.95), ROJO, 60.0, med=(0.8, 0.3, 0.45))
    else:
        on = rnd.random() < 0.6
        led(f"led{i}", (x - 1.3, -0.55, 0.95), VERDE if on else (0.4, 0.3, 0.0), 6.0 if on else 1.0)
        led(f"led{i}b", (x + 1.3, -0.55, 0.95), VERDE, 3.0 if rnd.random() < 0.5 else 0.0)
# cables ya conectados en otros puertos (izquierda y derecha) que salen hacia la cámara
for x in (-15, -9, 15):
    bl.caja(f"con_ok{x}", (x, -1.6, -0.9), (2.8, 2.4, 2.0), plast, col, bisel=0.3)
    bl.cable(f"cab_ok{x}", [(x, -2.8, -0.9), (x, -6, -1.4), (x + 1.5, -12, -5), (x + 3, -16, -14)], 0.55, goma, col)
# fila de abajo: puertos de fibra pequeños
for i in range(12):
    x = -24 + i * 4.4
    bl.caja(f"fib{i}", (x, -0.2, -5.6), (2.2, 0.4, 1.6), marco, col, bisel=0.08)
    bl.caja(f"fibh{i}", (x, -0.42, -5.6), (1.4, 0.1, 0.9), negro, col)
    if rnd.random() < 0.35:
        led(f"fled{i}", (x, -0.42, -4.4), AZUL, 5.0, med=(0.3, 0.2, 0.2))

# el conector que está por entrar al puerto rojo (a 1,8 cm)
GAP = 2.6
cx, cz = OBJ, -0.9
bl.caja("ferrula", (cx, -0.9 - GAP, cz), (3.0, 1.6, 2.2), casquillo, col, bisel=0.12)
bl.caja("cuerpo", (cx, -2.9 - GAP, cz), (3.3, 2.6, 2.6), bota_gris, col, bisel=0.35)
bl.caja("pestana", (cx, -2.4 - GAP, cz + 1.45), (1.6, 3.0, 0.35), bota_gris, col, rot=(math.radians(-8), 0, 0), bisel=0.1)
bl.tubo("bota", (cx, -4.2 - GAP, cz), (cx, -8.0 - GAP, cz), 1.0, bota_gris, col, lados=24, r2=0.55)
for k in range(5):   # estrías de la bota
    y = -4.8 - GAP - k * 0.65
    bl.tubo(f"estria{k}", (cx, y, cz), (cx, y - 0.2, cz), 1.02 - k * 0.08, bota_gris, col, lados=24)
bl.cable("cable", [(cx, -7.8 - GAP, cz), (cx + 0.3, -12, cz - 0.6), (cx + 2.5, -16, cz - 4),
                   (cx + 6, -19, cz - 11), (cx + 10, -21, cz - 22)], 0.42, goma, col)

# fondo: otro gabinete lejos, desenfocado, con LEDs que se vuelven manchas redondas
bl.caja("fondo", (0, 70, 0), (220, 2, 120), bl.mat_simple("fondo", (0.012, 0.013, 0.016), rough=0.6), col)
for i in range(70):
    x, z = rnd.uniform(-90, 90), rnd.uniform(-45, 45)
    c = rnd.choice([AZUL, AZUL, VERDE, (1.0, 0.55, 0.1)])
    bl.esfera(f"bok{i}", (x, 68.5, z), 0.45, bl.mat_simple(f"bm{i}", (0, 0, 0), emis=c, fuerza=rnd.uniform(4, 14)), col)

# luces: el rojo del puerto baña el conector; contraluz frío por arriba a la izquierda; relleno muy bajo
bl.luz("rojo", "POINT", (OBJ, -1.5, 1.0), (0, 0, 0), 4.0, ROJO, tam=0.4)
bl.luz("contra", "AREA", (-25, 25, 30), (math.radians(-120), 0, math.radians(-30)), 40000.0, (0.55, 0.7, 1.0), tam=12)
bl.luz("linterna", "SPOT", (-30, -45, 22), (0, 0, 0), 90000.0, (0.75, 0.85, 1.0), tam=3)
sp = bpy.data.objects["linterna"]
sp.rotation_euler = comun.mirar(Vector((-30, -45, 22)), Vector((-2, 0, -1)))
sp.data.spot_size = math.radians(28); sp.data.spot_blend = 0.9
bl.luz("clave", "AREA", (-14, -16, 12), (0, 0, 0), 1500.0, (0.7, 0.8, 1.0), tam=4)
bpy.data.objects["clave"].rotation_euler = comun.mirar(Vector((-14, -16, 12)), Vector((3, -5, -1)))
bl.luz("relleno", "AREA", (25, -40, -10), (0, 0, 0), 3000.0, (0.3, 0.4, 0.6), tam=30)
bpy.data.objects["relleno"].rotation_euler = comun.mirar(Vector((25, -40, -10)), Vector((0, 0, 0)))

CAM = Vector((-9.0, -25.0, 9.0))
MIRA = Vector((3.0, -2.5, -1.4))
bl.camara(tuple(CAM), comun.mirar(CAM, MIRA), lente=42)
cam = esc.camera.data
cam.dof.use_dof = True
cam.dof.focus_distance = (Vector((cx, -3.0 - GAP, cz)) - CAM).length
cam.dof.aperture_fstop = 2.0
bl.actualizar()
bl.render(os.path.join(OUT, "render.png"))

rgba = comun.leer_png(os.path.join(OUT, "render.png"))
lin = comun.a_lineal(rgba[..., :3])
lin = comun.halo(lin, umbral=0.45, radios=(1 * ESC, 4 * ESC, 14 * ESC), fuerza=0.8)
img = comun.vineta(comun.a_srgb(lin), 0.45)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
peq = np.clip(np.clip(peq, 0, 1) ** 0.7 * 1.05, 0, 1)   # abrir sombras antes de pasar a 9 bits
g = genesis.a_genesis(peq, fuerza=0.05, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
