#!/usr/bin/env python3
"""Intro, escena 1, toma 1: la panza de la nave nodriza sobre Tierra-276, con las bahías abiertas soltando la horda.

Cuadro clave en 3D (Blender, Cycles) para pasarlo a la Genesis. La cámara está debajo de la nave y mira al
horizonte: la panza llena la mitad de arriba y se pierde a lo lejos, con costillas, placas, tuberías y bahías rojas;
de cada bahía cae un río de exterminadores (naves negras de alas en flecha con motor rojo) hacia el borde del
planeta, que ocupa el fondo con su atmósfera azul y el sol rasante.

En la Genesis: la nave va en el plano A, el planeta y las estrellas en el plano B, los exterminadores son sprites
(ver docs/INTRO.md). Este script hace el cuadro completo y, aparte, las capas para separar los planos.

Uso: python3 tools/intro/blender_nave.py SALIDA_DIR [muestras] [cuadro 0..1]
"""
import sys, os, math
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/intro"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
T = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6          # 0 = bahías cerradas, 1 = horda afuera
os.makedirs(OUT, exist_ok=True)
R = math.radians
rng = np.random.default_rng(7)

bl.nueva_escena()
COL = bl.coleccion("nave"); PLA = bl.coleccion("planeta"); HOR = bl.coleccion("horda")

# ---------------------------------------------------------------- cielo: negro con estrellas
w = bpy.data.worlds.new("cielo"); bpy.context.scene.world = w; w.use_nodes = True
n, l = w.node_tree.nodes, w.node_tree.links
bg = n["Background"]
tc = n.new("ShaderNodeTexCoord")
vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 260.0
l.new(tc.outputs["Generated"], vo.inputs["Vector"])
rp = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.045)
l.new(vo.outputs["Distance"], rp.inputs["Fac"])
nz = bl.ruido(n, 40.0, 1, tc.outputs["Generated"], l)
rp2 = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.55, 0.75)
l.new(nz.outputs["Fac"], rp2.inputs["Fac"])
mm = n.new("ShaderNodeMixRGB"); mm.blend_type = "MULTIPLY"; mm.inputs["Fac"].default_value = 1
l.new(rp.outputs["Color"], mm.inputs[1]); l.new(rp2.outputs["Color"], mm.inputs[2])
l.new(mm.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.6

# ---------------------------------------------------------------- planeta
RP = 900.0
CP = Vector((0, 1400, -RP - 60))       # el borde de arriba queda un poco bajo el horizonte de la cámara
m, nn, ll, b = bl.nodos("tierra")
tcp = nn.new("ShaderNodeTexCoord")
cont = bl.ruido(nn, 2.2, 8, tcp.outputs["Object"], ll, 0.4)
tierra = bl.rampa(nn, (0.012, 0.035, 0.11), (0.09, 0.08, 0.04), 0.50, 0.53)
ll.new(cont.outputs["Fac"], tierra.inputs["Fac"])
nub = bl.ruido(nn, 5.5, 6, tcp.outputs["Object"], ll, 1.2)
nubr = bl.rampa(nn, (0, 0, 0), (1, 1, 1), 0.52, 0.68)
ll.new(nub.outputs["Fac"], nubr.inputs["Fac"])
mz = bl.mezcla(nn, ll, tierra.outputs["Color"], (0.75, 0.78, 0.82, 1), nubr.outputs["Color"])
ll.new(mz.outputs["Result"], b.inputs["Base Color"])
b.inputs["Roughness"].default_value = 0.6
bl.esfera("planeta", tuple(CP), RP, m, PLA, seg=128)
# atmósfera: cáscara un poco más grande que brilla en el borde
ma, na, la, ba = bl.nodos("atmosfera")
lw = na.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
cr = bl.rampa(na, (0, 0, 0), (1, 1, 1), 0.55, 1.0)
la.new(lw.outputs["Facing"], cr.inputs["Fac"])
em = na.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.25, 0.55, 1.0, 1); em.inputs["Strength"].default_value = 6
tr = na.new("ShaderNodeBsdfTransparent")
mx = na.new("ShaderNodeMixShader")
la.new(cr.outputs["Color"], mx.inputs["Fac"]); la.new(tr.outputs[0], mx.inputs[1]); la.new(em.outputs[0], mx.inputs[2])
la.new(mx.outputs[0], na["Material Output"].inputs["Surface"])
ma.blend_method = "BLEND" if hasattr(ma, "blend_method") else None
bl.esfera("atmos", tuple(CP), RP * 1.018, ma, PLA, seg=128)

# ---------------------------------------------------------------- nave: panza enorme sobre la cámara
CASCO = bl.mat_oxido("casco", pintura=(0.05, 0.05, 0.06), oxido=0.15, sucio=0.7, escala=6.0, rough=0.5, metal=0.7)
CASCO2 = bl.mat_simple("casco2", (0.025, 0.022, 0.03), rough=0.35, metal=0.85)
COSTILLA = bl.mat_simple("costilla", (0.06, 0.045, 0.05), rough=0.3, metal=0.6, coat=0.6)
BAHIA = bl.mat_simple("bahia", (0.2, 0.01, 0.0), rough=0.4, emis=(1.0, 0.12, 0.03), fuerza=14.0)
LUZROJA = bl.mat_simple("luzroja", (0.2, 0.0, 0.0), emis=(1.0, 0.1, 0.05), fuerza=30.0)
ZH = 9.0                                   # altura de la panza sobre la cámara
LARGO, ANCHO = 900.0, 520.0
bl.caja("panza", (0, LARGO / 2 - 20, ZH + 2.5), (ANCHO, LARGO, 5.0), CASCO, COL)
# costillas a lo largo (y) y anillos a lo ancho (x): dan la perspectiva que se pierde al fondo
for x in np.arange(-ANCHO / 2, ANCHO / 2, 26.0):
    bl.caja("cost_%d" % int(x), (x, LARGO / 2 - 20, ZH - 0.9), (2.6, LARGO, 1.8), COSTILLA, COL)
for y in np.arange(-10, LARGO, 34.0):
    bl.caja("anillo_%d" % int(y), (0, y, ZH - 0.5), (ANCHO, 1.8, 1.0), CASCO2, COL)
# placas y cajas (greebles) entre costillas, más densas cerca de la cámara
nb = 0
for _ in range(1400):
    y = float(rng.uniform(-10, 1) ** 1 if False else rng.power(0.35) * LARGO - 10)
    x = float(rng.uniform(-ANCHO / 2, ANCHO / 2))
    s = float(rng.uniform(1.5, 7.0)) * (1 + y / 260)
    h = float(rng.uniform(0.3, 1.6)) * (1 + y / 400)
    bl.caja("gr%d" % nb, (x, y, ZH - h / 2), (s, s * rng.uniform(0.6, 2.2), h), CASCO2 if rng.random() < 0.6 else CASCO, COL)
    nb += 1
# tuberías colgantes a lo largo
for x in rng.uniform(-ANCHO / 2, ANCHO / 2, 22):
    bl.tubo("tubo_%d" % int(x * 10), (float(x), -10, ZH - 1.6), (float(x), LARGO, ZH - 1.6), 0.55, COSTILLA, COL, lados=12)
# bahías: aberturas rojas en filas; de ellas sale la horda
BAHIAS = []
for fila, y in enumerate([28, 70, 130, 210, 320, 470]):
    for x in np.linspace(-ANCHO / 2 + 40, ANCHO / 2 - 40, 9 if fila < 3 else 13):
        x = float(x + rng.uniform(-6, 6))
        ab = T
        bl.caja("bahia_%d_%d" % (fila, int(x)), (x, y, ZH - 0.15), (7.0 + fila * 1.5, 5.0 + fila, 0.4), BAHIA if ab > 0.05 else CASCO2, COL)
        # compuertas abiertas como alas que cuelgan
        for lado in (-1, 1):
            o = bl.caja("comp_%d_%d_%d" % (fila, int(x), lado), (x + lado * (4.0 + fila * 0.8), y, ZH - 2.0 * ab),
                        (0.4, 5.0 + fila, 4.0 * ab + 0.1), CASCO2, COL)
        BAHIAS.append(Vector((x, y, ZH - 0.6)))
# luces rojas de posición
for _ in range(160):
    x = float(rng.uniform(-ANCHO / 2, ANCHO / 2)); y = float(rng.power(0.5) * LARGO)
    bl.esfera("luz%d" % _, (x, y, ZH - 1.9), 0.18 * (1 + y / 200), LUZROJA, COL, seg=8)

# ---------------------------------------------------------------- horda: exterminadores en flecha
NEGRO = bl.mat_simple("exterm", (0.02, 0.02, 0.025), rough=0.25, metal=0.8, coat=0.5)
MOTOR = bl.mat_simple("motor", (0.3, 0.02, 0.0), emis=(1.0, 0.25, 0.05), fuerza=40.0)
verts = [(0, 1.6, 0), (-1.4, -1.0, 0.0), (0, -0.4, 0.35), (1.4, -1.0, 0.0), (0, -0.4, -0.3)]
caras = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 4, 2), (3, 2, 4)]
base = bl.malla("exterm_base", verts, caras, NEGRO, HOR, subdiv=0, suave=False)
mot = bl.esfera("motor_base", (0, -0.6, 0), 0.32, MOTOR, HOR, seg=8)
base.hide_render = True; mot.hide_render = True
nh = 0
for bpos in BAHIAS:
    if T < 0.05: break
    destino = Vector((bpos.x * 1.6 + rng.uniform(-30, 30), bpos.y * 2.2 + 300, -60))
    k = int(10 + 30 * T * (1 - bpos.y / 600))
    for i in range(k):
        f = (i / k) * T * 1.05 + rng.uniform(-0.03, 0.03)
        if f <= 0: continue
        p = bpos.lerp(destino, f ** 1.4) + Vector(rng.normal(0, 1.2 + 6 * f, 3))
        d = (destino - bpos).normalized()
        esc = 0.9 + 0.5 * rng.random()
        rot = d.to_track_quat("Y", "Z").to_euler()
        for src, nm in ((base, "e"), (mot, "m")):
            o = src.copy(); o.data = src.data; o.hide_render = False
            o.matrix_world = Matrix.LocRotScale(p, rot, Vector((esc, esc, esc))) @ (Matrix.Translation((0, -0.6, 0)) if nm == "m" else Matrix())
            HOR.objects.link(o)
        nh += 1
print("exterminadores", nh)

# ---------------------------------------------------------------- luces y cámara
bl.luz("sol", "SUN", (0, 0, 0), (R(96), R(0), R(-150)), 5.0, (1.0, 0.92, 0.8), 0.02, reflejos=True)
bl.luz("rebote", "AREA", (0, 40, -40), (R(180), 0, 0), 4.0e5, (0.25, 0.45, 1.0), 200)     # luz azul del planeta en la panza
bl.camara((0, 0, 0), (R(92), 0, 0), lente=16.0)
bl.configurar_render(MUESTRAS, 640, 448, exposicion=0.0, look="AgX - Medium High Contrast")
bpy.context.scene.cycles.light_sampling_threshold = 0.0
bl.render(os.path.join(OUT, "nave.png"))
print("listo", OUT)
