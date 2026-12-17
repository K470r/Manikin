#!/usr/bin/env python3
"""Hoja de etapas de SERA: cómo cambia el cuerpo a medida que avanza el juego (idea de Edwin, 17 dic: "cada vez más
fuerte pero más sucia"). Cada etapa es el mismo androide por piezas (tools/art3d/androide.py) con otras opciones.

Uso: python3 tools/sera/blender_etapas.py SALIDA_DIR [muestras]
Deja hoja.png (las cinco etapas juntas, vista de tres cuartos) y sprite_N.png (cada etapa con cámara ortográfica a
256x288, para reducir a 64x72 y pasar a la paleta de SERA).
"""
import sys, os, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl, androide

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/etapas"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
os.makedirs(OUT, exist_ok=True)
CIAN = (0.15, 0.85, 1.0)
CREMA = (0.86, 0.83, 0.75)

ETAPAS = [
    # 1. Despierta en el pedestal: carcasa de maniquí limpia, rótulas negras, visor y núcleo cian.
    dict(estilo="maniqui", placa=CREMA, desgaste=0.05, sucio=0.08, visor=CIAN, nucleo=CIAN, musculo=CIAN),
    # 2. Ciudad destruida: el mismo maniquí con rayones y polvo, y el antebrazo derecho ya es el cañón.
    dict(estilo="maniqui", placa=CREMA, desgaste=0.4, sucio=0.45, visor=CIAN, nucleo=CIAN, musculo=CIAN,
         extras=("canon_D",)),
    # 3. Base militar: se blinda con placas militares sobre una musculatura de cables cian; hollín.
    dict(placa=(0.42, 0.44, 0.4), desgaste=0.5, sucio=0.55, tinte_sucio=(0.06, 0.06, 0.06), visor=CIAN, nucleo=CIAN,
         musculo=CIAN, fuerza_musculo=2.5, cantidad_venas=0.15, extras=("canon_D",)),
    # 4. Selva y cuevas: barro, hombrera derecha arrancada (se ve el músculo), tela rota atada.
    dict(placa=(0.66, 0.6, 0.5), desgaste=0.65, sucio=0.85, tinte_sucio=(0.2, 0.13, 0.06), visor=CIAN, nucleo=CIAN,
         musculo=CIAN, fuerza_musculo=3.0, cantidad_venas=0.25, extras=("canon_D",), sin_placas=("hombrera_D",)),
    # 5. Magma y núcleo abisal: quemaduras, placas que faltan, venas cian por todo el cuerpo, gabardina rota.
    dict(placa=(0.72, 0.7, 0.66), desgaste=0.9, sucio=0.9, tinte_sucio=(0.07, 0.05, 0.04), visor=CIAN, nucleo=CIAN,
         musculo=CIAN, fuerza_musculo=4.0, cantidad_venas=0.45, extras=("canon_D",), gabardina=True,
         tela=(0.22, 0.2, 0.16), sin_placas=("hombrera_D", "canilla_I", "abdomen1", "antebrazo_I")),
]
POSE = {"cabeza": (4, 0, 0), "hombro_I": (0.25, 0.1, -1), "codo_I": (0.15, -0.35, -1),
        "hombro_D": (-0.2, -0.25, -1), "codo_D": (-0.05, -1.0, -0.25),       # el cañón apunta al frente
        "cadera_I": (0.12, -0.1, -1), "rodilla_I": (0.05, 0.12, -1),
        "cadera_D": (-0.12, 0.12, -1), "rodilla_D": (-0.05, 0.2, -1), "mano_I": 0.55, "mano_D": 0.6}
GIRO = 58          # tres cuartos mirando a la derecha de la pantalla
SEP = 1.25

esc = bl.nueva_escena()
cols = []
for i, op in enumerate(ETAPAS):
    c = bl.coleccion("etapa%d" % (i + 1)); cols.append(c)
    op = dict(op); op.setdefault("pose", POSE)
    a = androide.Androide(c, c, nombre="sera%d" % (i + 1), **op)
    a.armar().colocar(1.0, (i - 2) * SEP, 0.0, GIRO)

suelo = bl.coleccion("suelo")
bl.caja("piso", (0, 2, -0.05), (30, 14, 0.1), bl.mat_simple("piso", (0.08, 0.08, 0.085), rough=0.6), suelo)
bl.caja("pared", (0, 6, 3), (30, 0.2, 8), bl.mat_simple("pared", (0.035, 0.037, 0.042), rough=0.9), suelo)

w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.011, 0.013, 1)
bl.luz("clave", "AREA", (-3, -5, 6), (math.radians(50), 0, math.radians(-30)), 900, (1.0, 0.96, 0.9), 3)
bl.luz("arriba", "SUN", (0, 0, 10), (math.radians(-15), math.radians(-10), 0), 1.6, (1.0, 0.97, 0.92), 0.05)
bl.luz("contra", "AREA", (3, 2.2, 3.2), (math.radians(-55), 0, math.radians(125)), 260, (0.6, 0.8, 1.0), 1.5)

cam = bl.camara((0, -11.5, 0.98), (math.radians(90), 0, 0), 66)
bl.configurar_render(MUESTRAS, 1600, 640, exposicion=-0.3, look="AgX - Medium High Contrast")
bl.render(os.path.join(OUT, "hoja.png"))

# sprites: cámara ortográfica de costado, 64x72 píxeles = 1,6 x 1,8 m (40 px por metro), renderizado a 4x
lc = esc.view_layers[0].layer_collection.children
lc["suelo"].exclude = True
cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.7
esc.render.resolution_x, esc.render.resolution_y = 256, 288
esc.cycles.samples = max(32, MUESTRAS // 2)
for i in range(len(ETAPAS)):
    for j in range(len(ETAPAS)):
        lc["etapa%d" % (j + 1)].exclude = (i != j)
    x = (i - 2) * SEP
    cam.matrix_world = Matrix.LocRotScale(Vector((x, -10, 0.93)), Euler((math.radians(90), 0, 0)), Vector((1, 1, 1)))
    bl.render(os.path.join(OUT, "sprite_%d.png" % (i + 1)), transparente=True)
print("listo", OUT)
