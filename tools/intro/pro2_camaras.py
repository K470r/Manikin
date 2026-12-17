#!/usr/bin/env python3
"""Prólogo, momento 2 (Las cámaras de la tienda): SERA se conecta a la red del centro comercial y ve por cuatro
cámaras de seguridad a los invasores limpiando el lugar. Cada cámara es un render 3D del centro comercial con los
modelos aprobados de los enemigos del nivel 1 (tools/enemigos/blender_bichos.py) y el maniquí poseído (SERA en
oscuro con el visor rojo, tools/art3d/sera3d.py):

  CAM 03  pasillo principal: el rastreador vuela bajo y barre el piso con su haz rojo
  CAM 07  cuarto técnico: el roedor de cables muerde la instalación junto a una bandeja de cables
  CAM 11  vitrina de ropa: el maniquí poseído camina torpe entre los maniquíes quietos
  CAM 14  atrio de la escalera: la vaina centinela pegada a la pared, con la boca roja abierta

Las cuatro imágenes van en una cuadrícula de 2x2 dentro del cuadro de cine (320x168): blanco y negro de cámara de
seguridad (el rojo de los invasores se conserva), líneas de barrido, grano, el número de la cámara y la hora. El marco
cian de las esquinas es la vista de SERA. Sin letras de idioma en la imagen: el texto va en el plano de ventana.

Uso: python3 tools/intro/pro2_camaras.py SALIDA_DIR [muestras]   (SOLO=1..4 para una sola cámara)
"""
import sys, os, math, random
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, os.path.join(AQUI, "..", "enemigos"))
sys.path.insert(0, AQUI)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/pro2"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 48
os.makedirs(OUT, exist_ok=True)

# los modelos aprobados: se ejecuta blender_bichos.py hasta antes de su bucle de render
_src = open(os.path.join(AQUI, "..", "enemigos", "blender_bichos.py"), encoding="utf-8").read()
_src = _src[:_src.index("ENEMIGOS = [")]
_g = {"__name__": "bichos", "__file__": os.path.join(AQUI, "..", "enemigos", "blender_bichos.py")}
_argv = sys.argv; sys.argv = [sys.argv[0], os.path.join(OUT, "_bichos")]
exec(compile(_src, "blender_bichos.py", "exec"), _g)
sys.argv = _argv
import bpy
from mathutils import Vector, Matrix
import bl, comun, sera3d

R = math.radians
V = Vector
rnd = random.Random(27)
ROJO = (1.0, 0.07, 0.04)
FW, FH = 152, 76            # una cámara en la Genesis
ESC = 2                     # se renderiza al doble
esc = bpy.context.scene

# ---------------------------------------------------------------- materiales del centro comercial
piso = bl.mat_placa("p_piso", (0.42, 0.41, 0.39), desgaste=0.3, sucio=0.7, tinte_sucio=(0.08, 0.07, 0.06), escala=0.8,
                    paneles=1.0, rough=0.22)
pared = bl.mat_placa("p_pared", (0.5, 0.49, 0.46), desgaste=0.2, sucio=0.6, tinte_sucio=(0.1, 0.09, 0.08), escala=1.5,
                     paneles=0.0)
metal = bl.mat_oxido("p_metal", pintura=(0.3, 0.31, 0.33), oxido=0.2, sucio=0.5)
oscuro = bl.mat_simple("p_oscuro", (0.03, 0.03, 0.035), rough=0.5, metal=0.4)
vidrio = bl.mat_simple("p_vidrio", (0.8, 0.85, 0.9), rough=0.05, trans=1.0, ior=1.5)
goma = bl.mat_simple("p_goma", (0.02, 0.02, 0.022), rough=0.5)
cobre = bl.mat_simple("p_cobre", (0.8, 0.4, 0.2), rough=0.3, metal=1.0)
lampara = bl.mat_simple("p_lampara", (0, 0, 0), emis=(0.9, 0.95, 1.0), fuerza=6.0)
apagada = bl.mat_simple("p_apagada", (0.3, 0.3, 0.32), rough=0.3)
haz = bl.mat_simple("p_haz", (0, 0, 0), emis=ROJO, fuerza=8.0)
telas = [bl.mat_tela("p_tela%d" % k, c, sucio=0.5, rotos=0.3) for k, c in
         enumerate([(0.35, 0.07, 0.05), (0.07, 0.09, 0.2), (0.3, 0.27, 0.2), (0.12, 0.2, 0.12)])]
letrero = [bl.mat_simple("p_letr%d" % k, (0, 0, 0), emis=c, fuerza=1.5) for k, c in
           enumerate([(0.9, 0.8, 0.5), (0.5, 0.8, 0.9), (0.9, 0.5, 0.6)])]


def mover_col(col, M):
    for ob in col.objects:
        if ob.parent is None:
            ob.matrix_world = M @ ob.matrix_world


def techo_y_luces(c, x0, x1, y0, y1, alto, apagar=0.4):
    bl.caja("techo", ((x0 + x1) / 2, (y0 + y1) / 2, alto + 0.05), (x1 - x0, y1 - y0, 0.1), oscuro, c)
    x = x0 + 1.0
    while x < x1:
        y = (y0 + y1) / 2
        enc = rnd.random() > apagar
        bl.caja("lamp", (x, y, alto - 0.02), (1.2, 0.3, 0.04), lampara if enc else apagada, c)
        if enc:
            bl.luz("l_techo", "AREA", (x, y, alto - 0.08), (0, 0, 0), 120.0, (0.9, 0.95, 1.0), 1.0)
        x += 3.2


def escombros(c, x0, x1, y0, y1, n=25):
    for j in range(n):
        s = rnd.uniform(0.04, 0.16)
        bl.caja("esc", (rnd.uniform(x0, x1), rnd.uniform(y0, y1), s / 3), (s, s * rnd.uniform(0.6, 1.4), s * 0.6),
                rnd.choice([pared, metal]), c, rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)))
    for j in range(n // 3):
        bl.caja("papel", (rnd.uniform(x0, x1), rnd.uniform(y0, y1), 0.003), (0.21, 0.29, 0.002),
                bl.mat_simple("papel%d" % j, (0.7, 0.7, 0.68), rough=0.8), c, rot=(0, 0, rnd.uniform(0, 3)))


def vitrina(c, x, y, ancho, cortina=0.5, lado=1):
    """Frente de tienda sobre la pared y = y (lado: hacia dónde mira el pasillo). Marco, vidrio roto, cortina
    metálica a medio bajar y letrero apagado o tenue (sin letras)."""
    bl.caja("marco", (x, y, 3.05), (ancho, 0.2, 0.3), metal, c)
    bl.caja("letrero", (x, y - lado * 0.11, 3.05), (ancho * 0.6, 0.02, 0.16), rnd.choice(letrero), c)
    for xx in (x - ancho / 2, x + ancho / 2):
        bl.caja("parante", (xx, y, 1.5), (0.12, 0.2, 3.0), metal, c)
    alto_c = 2.9 * cortina
    for k in range(int(alto_c / 0.08)):
        bl.caja("lama", (x, y - lado * 0.05, 2.9 - k * 0.08 - 0.04), (ancho - 0.1, 0.03, 0.07), metal, c)
    bl.caja("vidrio", (x, y + lado * 0.02, 1.4), (ancho - 0.15, 0.01, 2.8 - alto_c), vidrio, c)
    bl.caja("adentro", (x, y + lado * 1.5, 1.5), (ancho, 0.1, 3.0), pared, c)
    for k in range(3):   # estantes adentro
        bl.caja("est", (x + rnd.uniform(-ancho / 3, ancho / 3), y + lado * 1.1, 0.8), (0.7, 0.4, 1.6), oscuro, c)


def camara_cctv(c_pos, mira, lente=14):
    cam = bl.camara(tuple(c_pos), comun.mirar(V(c_pos), V(mira)), lente=lente)
    return cam


# ================================================================ CAM 03: pasillo principal con el rastreador
def set_pasillo():
    c = bl.coleccion("pasillo")
    bl.caja("piso", (0, 0, -0.05), (24, 8, 0.1), piso, c)
    for y, lado in ((-3.2, -1), (3.2, 1)):
        bl.caja("pared", (0, y + lado * 1.6, 1.6), (24, 0.2, 3.4), pared, c)
        for k, x in enumerate(np.arange(-9, 10, 4.5)):
            vitrina(c, x, y, 4.0, cortina=rnd.uniform(0.2, 0.8), lado=lado)
    for x in (-6.75, -2.25, 2.25, 6.75):
        bl.caja("banca", (x, 0, 0.22), (1.6, 0.45, 0.06), metal, c)
        bl.caja("maceta", (x + 1.4, 0.4, 0.35), (0.6, 0.6, 0.7), pared, c, bisel=0.02)
    bl.caja("banca_caida", (0.8, -0.9, 0.15), (1.6, 0.45, 0.06), metal, c, rot=(R(80), 0, R(20)))
    techo_y_luces(c, -12, 12, -4, 4, 3.6)
    escombros(c, -8, 8, -3, 3)
    col_r, _, _ = _g["rastreador"]()
    mover_col(col_r, Matrix.Translation((0.6, 0.2, 0.55)) @ Matrix.Rotation(R(-150), 4, "Z") @ Matrix.Scale(1.2, 4))
    # haz: cono rojo desde el emisor al piso y la mancha que barre
    emi = V((0.6, 0.2, 0.55)) + Matrix.Rotation(R(-150), 4, "Z") @ (V((0.31, 0, -0.18 + 0.55)) * 1.2)
    bl.tubo("haz", tuple(emi), (emi.x - 0.25, emi.y - 0.35, 0.01), 0.02, haz, c, r2=0.32)
    bl.esfera("mancha", (emi.x - 0.25, emi.y - 0.35, 0.0), 0.5, haz, c, esc=(1.2, 0.8, 0.02))
    bl.luz("haz_luz", "POINT", (emi.x - 0.2, emi.y - 0.3, 0.3), (0, 0, 0), 60.0, ROJO, 0.2)
    return c, (4.6, -2.2, 2.9), (0.2, 0.4, 0.55), 16


# ================================================================ CAM 07: cuarto técnico con el roedor
def set_tecnico():
    c = bl.coleccion("tecnico")
    o = V((40, 0, 0))
    bl.caja("piso", tuple(o + V((0, 0, -0.05))), (7, 5, 0.1), bl.mat_placa("p_piso2", (0.3, 0.3, 0.3), desgaste=0.4,
            sucio=0.9, escala=0.6, paneles=0.3, rough=0.5), c)
    bl.caja("pared_f", tuple(o + V((0, 2.5, 1.5))), (7, 0.2, 3.0), pared, c)
    bl.caja("pared_i", tuple(o + V((-3.5, 0, 1.5))), (0.2, 5, 3.0), pared, c)
    for k in range(4):   # tableros eléctricos
        x = -2.8 + k * 1.0
        bl.caja("tablero", tuple(o + V((x, 2.3, 1.2))), (0.8, 0.3, 1.8), metal, c, bisel=0.01)
        for j in range(3):
            enc = rnd.random() < 0.4
            bl.caja("led", tuple(o + V((x - 0.25 + j * 0.12, 2.14, 1.8))), (0.04, 0.01, 0.04),
                    bl.mat_simple("led%d%d" % (k, j), (0, 0, 0), emis=(0.2, 1.0, 0.3) if enc else (0.2, 0.2, 0.2),
                                  fuerza=4 if enc else 0.5), c)
    # bandeja de cables por la pared y cables que bajan al piso, uno cortado y pelado
    bl.caja("bandeja", tuple(o + V((0, 2.2, 2.55))), (7, 0.35, 0.06), metal, c)
    for k in range(7):
        y = 2.1 + k * 0.04
        bl.tubo("cab%d" % k, tuple(o + V((-3.4, y, 2.6))), tuple(o + V((3.4, y, 2.6))), 0.016, goma, c)
    pts = [o + V((1.4, 2.1, 2.55)), o + V((1.3, 1.6, 1.0)), o + V((0.9, 0.9, 0.03)), o + V((0.1, 0.3, 0.03)),
           o + V((-0.4, 0.2, 0.03))]
    bl.cable("bajada", [tuple(p) for p in pts], 0.03, goma, c)
    bl.tubo("cobre", tuple(o + V((-0.4, 0.2, 0.03))), tuple(o + V((-0.5, 0.18, 0.04))), 0.012, cobre, c)
    bl.cable("bajada2", [tuple(o + V((-0.9, 2.1, 2.55))), tuple(o + V((-1.0, 1.7, 0.6))), tuple(o + V((-1.6, 0.6, 0.03))),
                         tuple(o + V((-2.4, 0.2, 0.03)))], 0.025, goma, c)
    bl.caja("caja_herr", tuple(o + V((2.4, 0.6, 0.15))), (0.6, 0.35, 0.3), bl.mat_simple("rojo_h", (0.4, 0.05, 0.03), rough=0.4), c,
            rot=(0, 0, 0.4))
    escombros(c, o.x - 3, o.x + 3, -1.5, 2, 18)
    col_r, _, _ = _g["roedor"]()
    mover_col(col_r, Matrix.Translation(o + V((-0.95, 0.12, 0.0))) @ Matrix.Rotation(R(-15), 4, "Z") @ Matrix.Scale(1.2, 4))
    bl.luz("techo_t", "AREA", tuple(o + V((0.5, 0.5, 2.9))), (0, 0, 0), 90.0, (0.9, 0.95, 1.0), 0.8)
    bl.luz("chispa_t", "POINT", tuple(o + V((-0.45, 0.2, 0.15))), (0, 0, 0), 15.0, (1.0, 0.6, 0.3), 0.05)
    return c, tuple(o + V((0.5, -0.9, 1.6))), tuple(o + V((-0.9, 0.35, 0.15))), 20


# ================================================================ CAM 11: vitrina de ropa con el maniquí poseído
def set_vitrina():
    c = bl.coleccion("tienda")
    o = V((80, 0, 0))
    bl.caja("piso", tuple(o + V((0, 0, -0.05))), (9, 7, 0.1), bl.mat_placa("p_piso3", (0.3, 0.22, 0.15), desgaste=0.3,
            sucio=0.6, escala=1.0, paneles=0.8, rough=0.35), c)
    bl.caja("pared_f", tuple(o + V((0, 3.3, 1.6))), (9, 0.2, 3.2), pared, c)
    for k in range(18):
        bl.caja("ranura", tuple(o + V((0, 3.19, 0.3 + k * 0.15))), (8.5, 0.02, 0.02), oscuro, c)
    for k, x in enumerate((-2.6, 2.4)):   # percheros
        bl.tubo("perch", tuple(o + V((x - 0.8, 2.2, 1.5))), tuple(o + V((x + 0.8, 2.2, 1.5))), 0.015, metal, c)
        for j in range(8):
            bl.caja("ropa", tuple(o + V((x - 0.7 + j * 0.2, 2.2, 1.12))), (0.04, 0.45, 0.74), rnd.choice(telas), c,
                    rot=(0, rnd.uniform(-0.12, 0.12), 0))
    gris = (0.34, 0.33, 0.3)
    cm = bl.coleccion("maniquies")
    for k, (x, y, g) in enumerate(((-1.6, 1.6, 10), (1.3, 1.9, -15), (2.6, 0.6, -40))):
        m, _ = sera3d.crear(cm, pose={"cabeza": (5, 0, 0), "brazo_I": (6, 2, 8), "brazo_D": (6, 2, 8)}, ojos=False,
                            crema=gris, desgaste=0.4, sucio=0.6, nombre="mq%d" % k)
        bl.tubo("base%d" % k, tuple(o + V((x, y, 0))), tuple(o + V((x, y, 0.05))), 0.3, oscuro, c)
        sera3d.mover(m, tuple(o + V((x, y, 0.05))), giro=g)
    # el poseído: el mismo cuerpo en oscuro, visor rojo, caminando torpe hacia la cámara
    m, _ = sera3d.crear(cm, pose={"cabeza": (-6, 25, 14), "torso": 10, "brazo_I": (18, -30, 20), "brazo_D": (4, 35, 10),
                                  "pierna_I": (-22, 4, 8), "pierna_D": (18, 3, 30)},
                        ojos=True, crema=(0.11, 0.08, 0.15), desgaste=0.5, sucio=0.6, nombre="poseido",
                        color_ojos=ROJO, visor_fuerza=10.0)
    sera3d.mover(m, tuple(o + V((-0.1, 0.4, 0.0))), giro=-20)
    bl.caja("estante_caido", tuple(o + V((-2.9, -0.4, 0.2))), (1.8, 0.4, 0.38), oscuro, c, rot=(0, 0.1, R(30)))
    escombros(c, o.x - 3.5, o.x + 3.5, -2.5, 2.5, 20)
    for k in range(6):
        bl.caja("trapo", tuple(o + V((rnd.uniform(-3, 3), rnd.uniform(-2, 2), 0.015))), (0.5, 0.35, 0.025),
                rnd.choice(telas), c, rot=(0, 0, rnd.uniform(0, 3)))
    bl.luz("techo_v", "AREA", tuple(o + V((0, 0.5, 3.1))), (0, 0, 0), 150.0, (0.9, 0.95, 1.0), 1.5)
    bl.luz("rojo_v", "POINT", tuple(o + V((-0.1, 0.2, 1.7))), (0, 0, 0), 4.0, ROJO, 0.05)
    return c, tuple(o + V((2.6, -2.6, 2.8))), tuple(o + V((-0.2, 0.6, 1.0))), 18


# ================================================================ CAM 14: atrio con la escalera y la vaina
def set_atrio():
    c = bl.coleccion("atrio")
    o = V((120, 0, 0))
    bl.caja("piso", tuple(o + V((0, 0, -0.05))), (12, 10, 0.1), piso, c)
    bl.caja("pared_f", tuple(o + V((0, 4.0, 3.0))), (12, 0.2, 6.0), pared, c)
    bl.caja("pared_d", tuple(o + V((4.5, 0, 3.0))), (0.2, 10, 6.0), pared, c)
    # escalera eléctrica hacia el segundo piso
    for k in range(22):
        bl.caja("escalon", tuple(o + V((-1.0 + k * 0.25, 1.6, 0.1 + k * 0.17))), (0.26, 1.1, 0.2), metal, c)
    for y in (1.0, 2.2):
        bl.caja("baranda", tuple(o + V((1.6, y, 2.4))), (6.0, 0.1, 0.9), vidrio, c, rot=(0, R(-34), 0))
        bl.caja("pasamanos", tuple(o + V((1.6, y, 2.9))), (6.0, 0.08, 0.06), goma, c, rot=(0, R(-34), 0))
    bl.caja("losa2", tuple(o + V((3.2, 1.6, 3.7))), (3.0, 4.5, 0.3), pared, c)
    bl.caja("baranda2", tuple(o + V((1.75, 0.0, 4.3))), (0.1, 3.0, 0.9), vidrio, c)
    for x in (-4.0,):
        bl.caja("columna", tuple(o + V((x, 2.5, 3.0))), (0.5, 0.5, 6.0), pared, c, bisel=0.02)
    escombros(c, o.x - 4, o.x + 1, -3, 1.5, 22)
    # la vaina pegada a la pared del fondo, la boca hacia la cámara; raíces sobre la pared
    col_v, _, _ = _g["vaina"]()
    mover_col(col_v, Matrix.Translation(o + V((-1.4, 3.65, 2.4))) @ Matrix.Rotation(R(-90), 4, "Z") @ Matrix.Scale(1.4, 4))
    for k in range(7):
        a = k / 7 * 2 * math.pi
        p0 = o + V((-1.4, 3.88, 2.4)); p1 = p0 + V((math.cos(a) * 0.8, 0, math.sin(a) * 0.8))
        p2 = p1 + V((math.cos(a + 0.4) * 0.5, 0, math.sin(a + 0.4) * 0.5))
        bl.cable("raiz%d" % k, [tuple(p0), tuple(p1 + V((0, -0.03, 0))), tuple(p2)], 0.03 - 0.002 * k, goma, c)
    bl.luz("boca", "POINT", tuple(o + V((-1.4, 3.0, 2.4))), (0, 0, 0), 25.0, ROJO, 0.1)
    bl.luz("claraboya", "AREA", tuple(o + V((-1.0, 1.5, 5.8))), (0, 0, 0), 450.0, (0.7, 0.8, 1.0), 3.0)
    return c, tuple(o + V((0.6, -0.4, 3.1))), tuple(o + V((-1.3, 3.4, 2.2))), 18


SETS = [("03", set_pasillo), ("07", set_tecnico), ("11", set_vitrina), ("14", set_atrio)]
solo = os.environ.get("SOLO")
w = bpy.data.worlds.new("mundo_c"); esc.world = w
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.01, 0.012, 1)
datos = []
for num, f in SETS:
    antes = set(bpy.data.collections.keys())
    r = f()
    datos.append((num, r, set(bpy.data.collections.keys()) - antes))
if os.environ.get("DEPURAR"):
    for ob in bpy.data.objects:
        if ob.type != "MESH": continue
        cs = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        cen = sum(cs, Vector()) / 8
        if min(abs(cen.x - x0) for x0 in (0, 40, 80, 120)) > 15 or cen.z > 7 or cen.z < -1:
            print("FUERA", ob.name, tuple(round(v, 2) for v in cen), [c.name for c in ob.users_collection])
    sys.exit(0)
bl.configurar_render(MUESTRAS, FW * ESC, FH * ESC, exposicion=0.4, look="AgX - Medium High Contrast")
lc = esc.view_layers[0].layer_collection.children
for i, (num, (c, cp, mira, lente), cols) in enumerate(datos):
    if solo and str(i + 1) != solo: continue
    for _, _, otras in datos:      # solo se ve el set de esta cámara (los otros quedarían flotando al fondo)
        for nom in otras:
            if nom in lc: lc[nom].exclude = otras is not cols
    camara_cctv(cp, mira, lente)
    bl.render(os.path.join(OUT, "cam%s.png" % num))
print("listo", OUT)
