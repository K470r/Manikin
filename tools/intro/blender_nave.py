#!/usr/bin/env python3
"""Intro, escena 1, toma 1: la panza de la nave nodriza sobre Tierra-276, con las bahías abiertas soltando la horda.

Cuadro clave en 3D (Blender, Cycles) para pasarlo a la Genesis. Listón de Edwin (17 dic 15:42): escenas
profesionales, nada que parezca plastilina ni dibujo de niño. Por eso:
- la panza es un casco en punta de flecha que se pierde al fondo, armado por capas (quillas, módulos, placas,
  tuberías, piezas chicas) en una sola malla por capa, con juntas de placas en relieve y metal que refleja;
- el sol viene rasante desde la derecha, apenas por debajo del casco: raya de luz cálida en cada canto y el
  planeta medio iluminado, con su atmósfera;
- las bahías brillan rojo y de cada una baja un río de exterminadores con estela de motor, que se curva hacia el
  planeta; tres de ellos pasan cerca de la cámara con su forma completa;
- al final, en numpy: halo de las luces fuertes, viñeta y grano fino.

En la Genesis: la nave va en el plano A, el planeta y las estrellas en el plano B, los exterminadores son sprites
(ver docs/INTRO.md).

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
ANCHO_PX, ALTO_PX = (int(v) for v in (os.environ.get("TAM", "640x448").split("x")))
os.makedirs(OUT, exist_ok=True)
R = math.radians
rng = np.random.default_rng(11)

bl.nueva_escena()
COL = bl.coleccion("nave"); PLA = bl.coleccion("planeta"); HOR = bl.coleccion("horda")


def cajas(nombre, cs, ms, mat, col, mats=None):
    """Muchas cajas en una sola malla. cs, ms: arrays (n,3) de centro y medida."""
    cs = np.asarray(cs, float); ms = np.asarray(ms, float)
    esq = np.array([[sx, sy, sz] for sx in (-.5, .5) for sy in (-.5, .5) for sz in (-.5, .5)])
    V = (cs[:, None, :] + esq[None] * ms[:, None, :]).reshape(-1, 3)
    F0 = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    F = [tuple(int(i * 8 + v) for v in f) for i in range(len(cs)) for f in F0]
    me = bpy.data.meshes.new(nombre); me.from_pydata(V.tolist(), [], F); me.update()
    ob = bpy.data.objects.new(nombre, me); col.objects.link(ob)
    for m in (mats or [mat]): me.materials.append(m)
    if mats:
        idx = np.repeat(rng.integers(0, len(mats), len(cs)), 6)
        me.polygons.foreach_set("material_index", idx.astype(np.int32))
    return ob


# ---------------------------------------------------------------- cielo: negro con estrellas finas y polvo
w = bpy.data.worlds.new("cielo"); bpy.context.scene.world = w; w.use_nodes = True
n, l = w.node_tree.nodes, w.node_tree.links
bg = n["Background"]
tc = n.new("ShaderNodeTexCoord")
vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 420.0
l.new(tc.outputs["Generated"], vo.inputs["Vector"])
rp = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.03)
l.new(vo.outputs["Distance"], rp.inputs["Fac"])
nz = bl.ruido(n, 60.0, 1, tc.outputs["Generated"], l)
rp2 = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.5, 0.8)
l.new(nz.outputs["Fac"], rp2.inputs["Fac"])
mm = n.new("ShaderNodeMixRGB"); mm.blend_type = "MULTIPLY"; mm.inputs["Fac"].default_value = 1
l.new(rp.outputs["Color"], mm.inputs[1]); l.new(rp2.outputs["Color"], mm.inputs[2])
neb = bl.ruido(n, 2.0, 6, tc.outputs["Generated"], l, 0.6)
nebr = bl.rampa(n, (0, 0, 0), (0.012, 0.006, 0.02), 0.5, 0.8)
l.new(neb.outputs["Fac"], nebr.inputs["Fac"])
ad = n.new("ShaderNodeMixRGB"); ad.blend_type = "ADD"; ad.inputs["Fac"].default_value = 1
l.new(mm.outputs["Color"], ad.inputs[1]); l.new(nebr.outputs["Color"], ad.inputs[2])
l.new(ad.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.2

# ---------------------------------------------------------------- sol: rasante desde la derecha, bajo el casco
SOL_DIR = Vector((-0.90, 0.38, 0.07)).normalized()          # hacia donde viaja la luz
sol = bl.luz("sol", "SUN", (0, 0, 0), (0, 0, 0), 4.2, (1.0, 0.86, 0.68), 0.012, reflejos=True)
sol.rotation_euler = SOL_DIR.to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- planeta
RP = 60000.0
CP = Vector((0, 0, -RP - 1300))
m, nn, ll, b = bl.nodos("tierra")
tcp = nn.new("ShaderNodeTexCoord")
cont = bl.ruido(nn, 26.0, 14, tcp.outputs["Generated"], ll, 0.35)
cr0 = nn.new("ShaderNodeValToRGB"); el = cr0.color_ramp.elements
el[0].position = 0.49; el[0].color = (0.006, 0.02, 0.06, 1)
el[1].position = 0.515; el[1].color = (0.05, 0.06, 0.035, 1)
e2 = el.new(0.56); e2.color = (0.12, 0.09, 0.05, 1)
e3 = el.new(0.66); e3.color = (0.2, 0.17, 0.13, 1)
ll.new(cont.outputs["Fac"], cr0.inputs["Fac"])
nub = bl.ruido(nn, 70.0, 12, tcp.outputs["Generated"], ll, 1.6)
nubr = bl.rampa(nn, (0, 0, 0), (1, 1, 1), 0.52, 0.7)
ll.new(nub.outputs["Fac"], nubr.inputs["Fac"])
mz = bl.mezcla(nn, ll, cr0.outputs["Color"], (0.8, 0.82, 0.86, 1), nubr.outputs["Color"])
ll.new(mz.outputs[2], b.inputs["Base Color"])
mar = bl.rampa(nn, (0.25, 0.25, 0.25), (0.75, 0.75, 0.75), 0.49, 0.52)
ll.new(cont.outputs["Fac"], mar.inputs["Fac"])
ll.new(mar.outputs["Color"], b.inputs["Roughness"])
bl.esfera("planeta", tuple(CP), RP, m, PLA, seg=512)
ma, na, la, ba = bl.nodos("atmosfera")
lw = na.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.12
cr = bl.rampa(na, (0, 0, 0), (1, 1, 1), 0.35, 1.0)
la.new(lw.outputs["Facing"], cr.inputs["Fac"])
# la atmósfera solo brilla del lado del sol
gm = na.new("ShaderNodeNewGeometry")
dp = na.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"
dp.inputs[1].default_value = tuple(-SOL_DIR)
la.new(gm.outputs["Normal"], dp.inputs[0])
lado = bl.rampa(na, (0.02, 0.02, 0.02), (1, 1, 1), -0.35, 0.5)
la.new(dp.outputs["Value"], lado.inputs["Fac"])
fac = bl.mate(na, la, "MULTIPLY", cr.outputs["Color"], lado.outputs["Color"])
em = na.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.22, 0.5, 1.0, 1); em.inputs["Strength"].default_value = 7
tr = na.new("ShaderNodeBsdfTransparent")
mx = na.new("ShaderNodeMixShader")
la.new(fac.outputs[0], mx.inputs["Fac"])
la.new(tr.outputs[0], mx.inputs[1]); la.new(em.outputs[0], mx.inputs[2])
la.new(mx.outputs[0], na["Material Output"].inputs["Surface"])
bl.esfera("atmos", tuple(CP), RP * 1.005, ma, PLA, seg=512)

# ---------------------------------------------------------------- casco: metal oscuro con juntas de placas
def mat_casco(nombre, color, escala, rough=0.32, metal=0.85, relieve=0.5):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = escala
    br.inputs["Mortar Size"].default_value = 0.012; br.offset = 0.5; br.squash = 2.0
    br.inputs["Color1"].default_value = (*color, 1); br.inputs["Color2"].default_value = tuple(c * 0.6 for c in color) + (1,)
    br.inputs["Mortar"].default_value = (0.004, 0.004, 0.005, 1)
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    su = bl.ruido(n, escala * 0.7, 6, tc.outputs["Object"], l)
    sur = bl.rampa(n, (0.55, 0.55, 0.55), (1, 1, 1), 0.35, 0.7)
    l.new(su.outputs["Fac"], sur.inputs["Fac"])
    col = bl.mezcla(n, l, br.outputs["Color"], sur.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(col.outputs[2], b.inputs["Base Color"])
    rr = bl.rampa(n, (rough * 0.6,) * 3, (rough * 1.6,) * 3, 0.3, 0.75)
    l.new(su.outputs["Fac"], rr.inputs["Fac"]); l.new(rr.outputs["Color"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = metal
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = relieve; bp.inputs["Distance"].default_value = 0.08
    l.new(br.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m

CASCO = mat_casco("casco", (0.05, 0.05, 0.058), 0.09)
CASCO_B = mat_casco("casco_b", (0.075, 0.068, 0.062), 0.22)
CASCO_C = mat_casco("casco_c", (0.032, 0.034, 0.04), 0.4, rough=0.25)
PINT = mat_casco("pintura", (0.16, 0.05, 0.035), 0.3, rough=0.4, metal=0.4)
TUBO = bl.mat_simple("tubo", (0.06, 0.055, 0.05), rough=0.28, metal=0.9)
BAHIA = bl.mat_simple("bahia", (0.3, 0.02, 0.0), rough=0.5, emis=(1.0, 0.14, 0.03), fuerza=22.0)
LUZROJA = bl.mat_simple("luzroja", (0.2, 0.0, 0.0), emis=(1.0, 0.08, 0.04), fuerza=60.0)
LUZBLANCA = bl.mat_simple("luzblanca", (0.2, 0.2, 0.2), emis=(0.7, 0.85, 1.0), fuerza=40.0)

H = 9.0                                    # altura de la panza sobre la cámara
PUNTA, COLA, MEDIO = 520.0, -60.0, 330.0   # punta de flecha: x = ±MEDIO a la altura y = 300, cierra en y = PUNTA


def dentro(x, y, m=0.0):
    yb = 260.0
    if y < COLA or y > PUNTA - m: return False
    if y < yb: return abs(x) < MEDIO - m
    return abs(x) < (MEDIO - m) * (PUNTA - y) / (PUNTA - yb)


# losa principal con la punta en flecha
vs = [(-MEDIO, COLA), (MEDIO, COLA), (MEDIO, 260.0), (0, PUNTA), (-MEDIO, 260.0)]
V = [(x, y, H) for x, y in vs] + [(x, y, H + 40) for x, y in vs]
F = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
bl.malla("losa", V, F, CASCO, COL, subdiv=0, suave=False)


def muestra(k, ymin, ymax, pot=1.0, m=0.0):
    out = []
    while len(out) < k:
        y = ymin + (ymax - ymin) * rng.random() ** pot
        x = rng.uniform(-MEDIO, MEDIO)
        if dentro(x, y, m): out.append((x, y))
    return np.array(out)


# 1. quillas: bloques largos a lo largo, la estructura grande que se lee de lejos
p = muestra(46, COLA, PUNTA, 1.0, 20)
an = rng.uniform(12, 40, len(p)); la_ = rng.uniform(60, 200, len(p)); al = rng.uniform(2.5, 7.0, len(p))
cajas("quillas", np.c_[p, H - al / 2], np.c_[an, la_, al], None, COL, [CASCO, CASCO_B, CASCO])
# 2. módulos medianos
p = muestra(900, COLA, PUNTA, 1.3, 6)
an = rng.uniform(3, 14, len(p)); la_ = an * rng.uniform(0.6, 3.0, len(p)); al = rng.uniform(0.6, 3.2, len(p))
cajas("modulos", np.c_[p, H - al / 2], np.c_[an, la_, al], None, COL, [CASCO, CASCO_B, CASCO_C, CASCO_B])
# 3. piezas chicas, densas cerca de la cámara (sobre lo que ya cuelga)
p = muestra(5000, COLA, 260, 2.2, 2)
an = rng.uniform(0.4, 2.8, len(p)); la_ = an * rng.uniform(0.5, 3.0, len(p)); al = rng.uniform(0.3, 1.6, len(p))
base = H - rng.choice([0.0, 0.0, 1.0, 2.2, 3.2], len(p))
cajas("piezas", np.c_[p, base - al / 2], np.c_[an, la_, al], None, COL, [CASCO_C, CASCO_B, CASCO, PINT, CASCO_C])
# 4. vigas transversales: dan la perspectiva que corre hacia la punta
ys = np.arange(COLA + 10, 470, 22.0)
cs, ms_ = [], []
for y in ys:
    hw = MEDIO if y < 260 else MEDIO * (PUNTA - y) / (PUNTA - 260)
    cs.append((0, y, H - 1.1)); ms_.append((2 * hw - 6, 1.6, 2.2))
cajas("vigas", cs, ms_, CASCO_C, COL)
# 5. tuberías largas
for x in rng.uniform(-MEDIO + 30, MEDIO - 30, 26):
    y1 = 250 if abs(x) < 60 else 250 - abs(x) * 0.2
    z = H - float(rng.uniform(1.2, 4.0))
    bl.tubo("tubo", (float(x), COLA, z), (float(x), float(y1), z), float(rng.uniform(0.25, 0.9)), TUBO, COL, lados=12)
# 6. bahías: aberturas con marco y fondo rojo, en filas que siguen la flecha
BAHIAS = []
cs_b, ms_b, cs_m, ms_m = [], [], [], []
for fila, y in enumerate([24, 52, 88, 132, 190, 260, 340]):
    hw = MEDIO if y < 260 else MEDIO * (PUNTA - y) / (PUNTA - 260)
    k = 7 if fila < 2 else 9
    for x in np.linspace(-hw + 50, hw - 50, k):
        x = float(x + rng.uniform(-5, 5))
        a, lo = 9.0 + fila * 1.2, 7.0 + fila
        cs_b.append((x, y, H - 0.05)); ms_b.append((a, lo, 0.2))
        for s in (-1, 1):                                     # marco grueso
            cs_m.append((x + s * (a / 2 + 0.8), y, H - 1.0)); ms_m.append((1.6, lo + 3.2, 2.0))
            cs_m.append((x, y + s * (lo / 2 + 0.8), H - 1.0)); ms_m.append((a, 1.6, 2.0))
            # compuertas abiertas que cuelgan a los lados
            cs_m.append((x + s * (a / 2 + 2.2), y, H - 2.0 - 3.0 * T)); ms_m.append((0.5, lo, 6.0 * T + 0.2))
        BAHIAS.append(Vector((x, y, H - 1.0)))
cajas("bahias", cs_b, ms_b, BAHIA, COL)
cajas("marcos", cs_m, ms_m, CASCO_C, COL)
# 7. luces de posición
for i in range(220):
    x, y = muestra(1, COLA, PUNTA, 1.0, 1)[0]
    bl.esfera("luz", (x, y, H - float(rng.uniform(0.3, 3.0))), 0.12 + y / 1500, LUZROJA if rng.random() < 0.8 else LUZBLANCA, COL, seg=8)

# ---------------------------------------------------------------- horda: exterminadores con estela
NEGRO = bl.mat_simple("exterm", (0.018, 0.017, 0.02), rough=0.22, metal=0.9, coat=0.7)
FILO = bl.mat_simple("filo", (0.12, 0.03, 0.02), rough=0.3, metal=0.7)
MOTOR = bl.mat_simple("motor", (0.3, 0.02, 0.0), emis=(1.0, 0.3, 0.06), fuerza=25.0)
# estela: cono emisivo que se apaga hacia atrás
me_, ne_, le_, be_ = bl.nodos("estela")
tce = ne_.new("ShaderNodeTexCoord")
sep = ne_.new("ShaderNodeSeparateXYZ"); le_.new(tce.outputs["Generated"], sep.inputs[0])
gr = bl.rampa(ne_, (0, 0, 0), (1, 1, 1), 0.0, 1.0)
le_.new(sep.outputs["Z"], gr.inputs["Fac"])
eme = ne_.new("ShaderNodeEmission"); eme.inputs["Color"].default_value = (1.0, 0.22, 0.04, 1); eme.inputs["Strength"].default_value = 2.5
tre = ne_.new("ShaderNodeBsdfTransparent")
mxe = ne_.new("ShaderNodeMixShader")
le_.new(gr.outputs["Color"], mxe.inputs["Fac"]); le_.new(tre.outputs[0], mxe.inputs[1]); le_.new(eme.outputs[0], mxe.inputs[2])
le_.new(mxe.outputs[0], ne_["Material Output"].inputs["Surface"])

# nave: fuselaje en cuña, alas en flecha hacia atrás con garras, aletas; ~9 m
v = [(0, 4.6, 0), (-0.7, 1.0, 0.45), (0.7, 1.0, 0.45), (-0.6, 1.0, -0.3), (0.6, 1.0, -0.3),
     (-0.5, -3.2, 0.35), (0.5, -3.2, 0.35), (-0.45, -3.2, -0.25), (0.45, -3.2, -0.25)]
f = [(0, 2, 1), (0, 1, 3), (0, 4, 2), (0, 3, 4), (1, 2, 6, 5), (2, 4, 8, 6), (4, 3, 7, 8), (3, 1, 5, 7), (5, 6, 8, 7)]
cuerpo = bl.malla("ext_cuerpo", v, f, NEGRO, HOR, subdiv=0, suave=False)
ala = []
for s in (-1, 1):
    va = [(s * 0.6, 1.2, 0.05), (s * 4.8, -3.6, -0.25), (s * 4.2, -4.6, -0.35), (s * 0.5, -2.4, 0.0),
          (s * 0.6, 1.2, 0.18), (s * 4.8, -3.6, -0.15), (s * 4.2, -4.6, -0.25), (s * 0.5, -2.4, 0.12)]
    fa = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    ala.append(bl.malla("ext_ala", va, fa, NEGRO, HOR, subdiv=0, suave=False))
    vg = [(s * 4.8, -3.6, -0.2), (s * 5.4, -1.2, -0.6), (s * 4.6, -3.0, -0.2), (s * 5.0, -3.4, -0.35)]
    ala.append(bl.malla("ext_garra", vg, [(0, 1, 2), (0, 3, 1), (2, 1, 3)], FILO, HOR, subdiv=0, suave=False))
va = [(0, -0.8, 0.4), (0, -3.4, 0.4), (0, -3.8, 1.8), (0, -2.2, 1.4)]
aleta = bl.malla("ext_aleta", va, [(0, 1, 2, 3)], FILO, HOR, subdiv=0, suave=False)
mot = []
for s in (-0.3, 0.3):
    mot.append(bl.esfera("ext_motor", (s, -3.3, 0.05), 0.28, MOTOR, HOR, seg=10))
bpy.ops.mesh.primitive_cone_add(radius1=0.36, radius2=0.0, depth=1.0, vertices=10)
est = bpy.context.active_object; est.data.materials.append(me_)
for c in est.users_collection: c.objects.unlink(est)
HOR.objects.link(est)
PIEZAS = [cuerpo, *ala, aleta, *mot]
for o in PIEZAS + [est]: o.hide_render = True


def poner(p, d, esc, largo_estela):
    """Una nave en p mirando hacia d, con su estela detrás."""
    rot = d.to_track_quat("Y", "Z").to_matrix().to_4x4()
    M = Matrix.Translation(p) @ rot @ Matrix.Scale(esc, 4)
    for src in PIEZAS:
        o = src.copy(); o.data = src.data; o.hide_render = False
        o.matrix_world = M @ src.matrix_world
        HOR.objects.link(o)
    o = est.copy(); o.data = est.data; o.hide_render = False
    # el cono va a lo largo de su z: lo giramos para que apunte atrás (-y de la nave) y lo estiramos
    o.matrix_world = M @ Matrix.Translation((0, -3.4 - largo_estela / 2, 0.05)) @ Matrix.Rotation(R(90), 4, "X") \
        @ Matrix.Diagonal((1.6, 1.6, largo_estela, 1))
    HOR.objects.link(o)


def bez(a, b, c, t):
    return a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t


nh = 0
for bpos in BAHIAS:
    if T < 0.05: break
    destino = Vector((bpos.x * 3.0 + rng.uniform(-150, 150), bpos.y * 2.0 + 2600 + rng.uniform(-400, 400), -900))
    ctrl = Vector((bpos.x * 1.2, bpos.y + 60, bpos.z - 260))
    k = int(16 + 26 * T)
    for i in range(k):
        t = (i + rng.random()) / k * T
        if t < 0.015: continue
        pnt = bez(bpos, ctrl, destino, t) + Vector(rng.normal(0, 1.0 + 14 * t, 3))
        d = (bez(bpos, ctrl, destino, min(t + 0.02, 1)) - bez(bpos, ctrl, destino, t)).normalized()
        poner(pnt, d, float(rng.uniform(0.85, 1.25)), float(rng.uniform(4, 9)))
        nh += 1
# tres que pasan cerca de la cámara, bajo la panza
for p, d, e in [((-7.5, 22, -3.2), (0.25, 1, -0.35), 1.0), ((10.0, 46, -1.2), (-0.15, 1, -0.4), 1.0),
                ((2.5, 70, -6.0), (0.1, 1, -0.55), 1.0)]:
    poner(Vector(p), Vector(d).normalized(), e, 7.0); nh += 1
print("exterminadores", nh)

# ---------------------------------------------------------------- luz del planeta en la panza y cámara
bl.luz("rebote", "AREA", (-200, 900, -300), (R(-60), 0, 0), 2.5e7, (0.3, 0.5, 1.0), 900)
cam = bl.camara((0, -14, 0.0), (R(90.5), R(4.5), R(1.5)), lente=17.0)
cam.data.clip_start = 0.5; cam.data.clip_end = 20000.0
bl.configurar_render(MUESTRAS, ANCHO_PX, ALTO_PX, exposicion=0.0, look="AgX - Medium High Contrast")
bpy.context.scene.cycles.light_sampling_threshold = 0.0
bruto = os.path.join(OUT, "nave_bruto.png")
bl.render(bruto)

# ---------------------------------------------------------------- acabado en numpy: halo, viñeta, grano
from PIL import Image
im = np.asarray(Image.open(bruto).convert("RGB")).astype(np.float32) / 255
lum = im.max(axis=2)
brillo = np.clip((lum - 0.72) / 0.28, 0, 1)[..., None] * im


def desenfocar(a, r):
    k = np.exp(-0.5 * (np.arange(-3 * r, 3 * r + 1) / r) ** 2); k /= k.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), ax, a)
    return a


halo = sum(desenfocar(brillo, r) * wgt for r, wgt in ((2, 0.6), (6, 0.5), (16, 0.35)))
out = 1 - (1 - im) * (1 - np.clip(halo, 0, 1))
yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
rr = ((xx / im.shape[1] - 0.5) ** 2 / 0.25 + (yy / im.shape[0] - 0.5) ** 2 / 0.25)
out *= (1 - 0.35 * np.clip(rr - 0.3, 0, 1))[..., None]
out += rng.normal(0, 0.008, out.shape)
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "nave.png"))
print("listo", OUT)
