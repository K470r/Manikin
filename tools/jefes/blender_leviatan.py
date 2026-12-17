#!/usr/bin/env python3
"""Leviatán Vial (idea de Edwin, 17 dic): jefe de la ciudad destruida. El pulso alienígena fusionó el convoy militar,
grúas de construcción y autos civiles. Sube desde el abismo frente a un tramo roto de autopista elevada y se aferra
al borde del asfalto con garras de vigas de acero.

Imagen fija para aprobar (regla de Edwin: nada se anima antes). Misma escala que todo el juego: 1 m = 40 píxeles en
el plano de la calle; cámara 90 mm a 20 m, el asfalto cae en la fila 196. Como en la Genesis la pantalla tiene 224
de alto, el jefe tiene medio cuerpo en el abismo: de la calle para arriba se ven el pecho, la cabeza y los brazos.

Uso: python3 tools/jefes/blender_leviatan.py SALIDA_DIR [muestras] [escala]
Capas: fondo.png (cielo, ciudad, humo: plano B), cuerpo.png (jefe y autopista: plano A) y garras.png (antebrazos y
garras: sprites). escena.png es todo junto.
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl
from chatarra import Kit, mover

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/leviatan"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(7)
ROJO = (1.0, 0.07, 0.04)

esc = bl.nueva_escena()
bl.CAJA_APLICA = True
col_fondo = bl.coleccion("fondo")
col_jefe = bl.coleccion("jefe")
col_garras = bl.coleccion("garras")
col_calle = bl.coleccion("calle")
col_aire = bl.coleccion("aire")      # humo y bruma (volúmenes): en Cycles no se tapan con holdout, van aparte

# ---------------------------------------------------------------- materiales
OLIVA = bl.mat_oxido("oliva", (0.2, 0.21, 0.12), oxido=0.08, sucio=0.65, escala=0.8)   # v2: más claro, se separa del cielo
AMARILLO = bl.mat_oxido("grua", (0.85, 0.58, 0.03), oxido=0.1, sucio=0.45, escala=0.8)   # amarillo de obra: se lee como grúa
OXIDO = bl.mat_oxido("oxido", (0.22, 0.12, 0.06), oxido=0.8, sucio=0.7, escala=0.8)
ACERO = bl.mat_oxido("acero", (0.26, 0.26, 0.27), oxido=0.0, sucio=0.7, escala=0.8, metal=0.9)
GOMA = bl.mat_simple("goma", (0.03, 0.03, 0.03), rough=0.8)
VIDRIO = bl.mat_simple("vidrio", (0.08, 0.09, 0.1), rough=0.1, metal=0.3)
FARO = bl.mat_simple("faro", (1, 0.95, 0.8), emis=(1.0, 0.92, 0.7), fuerza=14)
CABINA_ROJA = bl.mat_simple("cabina_roja", (1, 0.2, 0.1), emis=(1.0, 0.1, 0.04), fuerza=6)
AMBAR = bl.mat_simple("ambar", (1, 0.6, 0.1), emis=(1.0, 0.5, 0.05), fuerza=10)
CROMO = bl.mat_simple("cromo", (0.5, 0.5, 0.5), rough=0.3, metal=1.0)
CABLE_ROJO = bl.mat_musculo("cable_rojo", ROJO, fuerza=3.0, escala=1.5, cantidad=0.6)
NUCLEO = bl.mat_simple("nucleo", (1, 0.3, 0.2), emis=(1.0, 0.18, 0.08), fuerza=40)
CHISPA = bl.mat_simple("chispa", (1, 0.8, 0.5), emis=(1.0, 0.7, 0.35), fuerza=50)
AUTOS = [bl.mat_oxido("auto%d" % i, c, oxido=0.4, sucio=0.6) for i, c in
         enumerate(((0.45, 0.05, 0.04), (0.08, 0.15, 0.3), (0.5, 0.5, 0.48), (0.12, 0.12, 0.12)))]


def mat_concreto(nombre, color, escala=1.0):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 1.5 / escala, 8, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, tuple(x * 0.4 for x in color), color, 0.3, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (5, 5, 0.5)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    ch = bl.ruido(n, 1.0, 4, mp.outputs["Vector"], l)
    cr = bl.rampa(n, (1, 1, 1), (0.5, 0.48, 0.45), 0.45, 0.7)
    l.new(ch.outputs["Fac"], cr.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], cr.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    return m


def mat_asfalto():
    m, n, l, b = bl.nodos("asfalto")
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 6.0, 10, tc.outputs["Object"], l, 0.2)
    c = bl.rampa(n, (0.03, 0.03, 0.03), (0.14, 0.135, 0.13), 0.3, 0.75)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    # grietas: bordes de voronoi
    v = n.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = 0.6
    l.new(tc.outputs["Object"], v.inputs["Vector"])
    g = bl.rampa(n, (0.01, 0.01, 0.01), (1, 1, 1), 0.0, 0.02)
    l.new(v.outputs["Distance"], g.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], g.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    ch = bl.ruido(n, 0.5, 3, tc.outputs["Object"], l)
    rr = bl.rampa(n, (0.15, 0.15, 0.15), (0.85, 0.85, 0.85), 0.4, 0.5)   # charcos de lluvia
    l.new(ch.outputs["Fac"], rr.inputs["Fac"])
    l.new(rr.outputs["Color"], b.inputs["Roughness"])
    return m


CONCRETO = mat_concreto("concreto", (0.42, 0.41, 0.4))
CONC_LEJOS = mat_concreto("concreto_lejos", (0.3, 0.3, 0.31), 6)
ASFALTO = mat_asfalto()
PINTURA_VIAL = bl.mat_simple("pintura_vial", (0.55, 0.5, 0.35), rough=0.8)

kit_j = Kit(col_jefe, OLIVA, OXIDO, GOMA, VIDRIO, FARO, CROMO, CABLE_ROJO)
kit_g = Kit(col_garras, ACERO, OXIDO, GOMA, VIDRIO, FARO, CROMO, CABLE_ROJO)
kit_c = Kit(col_calle, OLIVA, OXIDO, GOMA, VIDRIO, FARO, CROMO, CABLE_ROJO)
kit_f = Kit(col_fondo, OLIVA, OXIDO, GOMA, VIDRIO, FARO, CROMO, CABLE_ROJO)

# ---------------------------------------------------------------- autopista (plano A, con el jefe)
def autopista():
    C = col_calle
    # tablero: desde x=-6 hasta x=1.6 entero; después el borde roto y un trozo caído a la derecha
    bl.caja("tablero", (-3.2, 0, -0.4), (8.4, 4.0, 0.8), CONCRETO, C)
    bl.caja("asfalto", (-3.2, 0, 0.005), (8.4, 3.9, 0.02), ASFALTO, C)
    bl.caja("losa_caida", (4.6, 0.3, -0.9), (5.2, 3.8, 0.75), CONCRETO, C, rot=(0.05, math.radians(-11), 0.04))
    bl.caja("asfalto_caido", (4.6, 0.3, -0.5), (5.1, 3.7, 0.02), ASFALTO, C, rot=(0.05, math.radians(-11), 0.04))
    for x in range(-7, 2):                    # líneas pintadas, gastadas
        bl.caja("linea", (x + 0.3, -0.2, 0.017), (0.8, 0.12, 0.005), PINTURA_VIAL, C)
    # borde roto: trozos de concreto y varillas torcidas
    for k in range(14):
        y = -1.9 + k * 0.29
        bl.caja("trozo", (1.25 + rnd.uniform(0, 0.45), y, -0.4 + rnd.uniform(-0.2, 0.2)),
                (rnd.uniform(0.3, 0.6), 0.32, rnd.uniform(0.5, 0.8)), CONCRETO, C,
                rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.3, 0.3)), bisel=0.03)
        a = Vector((1.3, y, -0.3 + rnd.uniform(-0.2, 0.2)))
        b_ = a + Vector((rnd.uniform(0.3, 0.8), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.6, 0.2)))
        bl.cable("varilla", [tuple(a), tuple((a + b_) / 2 + Vector((0, 0, 0.15))), tuple(b_)], 0.012, OXIDO, C)
    # barreras: de concreto atrás (donde se agarra el jefe) y baranda de metal adelante
    for x0, x1 in ((-8, -2.6), (-1.6, 1.3)):
        bl.caja("barrera", ((x0 + x1) / 2, 1.85, 0.45), (x1 - x0, 0.3, 0.9), CONCRETO, C, bisel=0.04)
    bl.caja("barrera_rota", (-2.1, 1.95, 0.25), (0.9, 0.3, 0.5), CONCRETO, C, rot=(0.4, 0.1, 0.3), bisel=0.04)
    for x in range(-8, 2):
        bl.tubo("poste", (x, -1.9, 0), (x, -1.9, 0.75), 0.04, ACERO, C, lados=8)
    bl.caja("guarda", (-3.2, -1.92, 0.62), (8.4, 0.05, 0.25), ACERO, C, bisel=0.01)
    # escombros sobre el asfalto
    for k in range(40):
        x = rnd.uniform(-6, 1.5); y = rnd.uniform(-1.6, 1.5)
        t = rnd.uniform(0.05, 0.25)
        bl.caja("piedra", (x, y, t / 3), (t, t * 0.8, t * 0.5), CONCRETO, C,
                rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)), bisel=0.01)
    # un auto chocado sobre la calle, atrás a la izquierda
    mover(kit_c.auto(AUTOS[2], rnd, faros=False), (-4.6, 1.0, 0), (4, -6, 73), 1.0)


# ---------------------------------------------------------------- el jefe (plano A)
def cable_rojo(pts, r=0.07, col=col_jefe):
    return bl.cable("cable", pts, r, CABLE_ROJO, col, lados=8)


def jefe():
    J = col_jefe
    # Origen del jefe: centro del pecho. Se arma mirando a -y y al final se lleva a su lugar.
    o = []
    # núcleo: cabina de grúa abierta con el corazón rojo adentro y un nido de cables
    cab_g = kit_j.cabina_grua()
    for ob in [ob for ob in cab_g if ob.active_material == VIDRIO]:   # ventanal reventado
        cab_g.remove(ob); bpy.data.objects.remove(ob)
    o += mover(cab_g, (0, -1.1, -0.9), (0, 0, 0), 1.1)
    for k in range(6):          # trozos de vidrio que quedaron en el marco
        o.append(bl.caja("vidrio_roto", (rnd.uniform(-0.9, 0.9), -2.42, rnd.uniform(0.0, 1.0)),
                         (rnd.uniform(0.15, 0.4), 0.02, rnd.uniform(0.15, 0.5)), VIDRIO, J, rot=(0, rnd.uniform(-1, 1), 0)))
    o.append(bl.esfera("nucleo", (0, -2.2, 0.45), 0.55, NUCLEO, J))
    o.append(bl.esfera("nucleo_aro", (0, -2.05, 0.45), 0.72, ACERO, J, esc=(1, 0.35, 1)))
    for k in range(14):
        a = k / 14 * 2 * math.pi
        p0 = Vector((0, -2.0, 0.45))
        p1 = p0 + Vector((math.cos(a) * 0.9, 0.3, math.sin(a) * 0.8))
        p2 = p1 + Vector((math.cos(a) * 1.3, 0.8, math.sin(a) * 1.3 - 0.3))
        o.append(cable_rojo([tuple(p0), tuple(p1), tuple(p2)], 0.06))
    # pecho: casco blindado enorme (frente de tanque con glacis) con la abertura de la cabina en el centro
    for s_ in (-1, 1):
        o.append(bl.caja("pecho", (s_ * 1.55, -0.2, 0.6), (1.9, 2.6, 3.4), OLIVA, J, rot=(0, 0, s_ * 0.18), bisel=0.12))
        o.append(bl.caja("glacis", (s_ * 1.6, -1.3, 1.9), (1.8, 1.4, 0.9), OLIVA, J,
                         rot=(math.radians(-38), 0, s_ * 0.18), bisel=0.08))
        o.append(bl.caja("costilla", (s_ * 1.55, -1.25, -0.9), (1.7, 0.7, 0.5), OXIDO, J, rot=(0.2, 0, s_ * 0.18), bisel=0.05))
        for k in range(6):          # remaches en el borde de las planchas
            o.append(bl.esfera("remache", (s_ * (0.75 + k * 0.28), -1.52, 1.35), 0.05, ACERO, J, seg=10))
    o += mover(kit_j.auto(AUTOS[0], rnd, faros=True), (-1.9, -1.4, 0.2), (70, 10, 20), 0.85)
    o += mover(kit_j.auto(AUTOS[1], rnd, faros=False), (2.0, -1.3, -0.5), (-60, -15, -30), 0.8)
    o.append(bl.caja("marco_cabina", (0, -1.2, 2.35), (1.7, 0.6, 0.35), ACERO, J, bisel=0.05))
    o.append(bl.caja("vientre_pecho", (0, -0.9, -1.4), (2.0, 1.2, 0.6), OXIDO, J, bisel=0.05))
    for k in range(5):
        px = rnd.choice((-1, 1)) * rnd.uniform(1.1, 2.4)
        o.append(bl.caja("placa", (px, -1.6 + rnd.uniform(-0.1, 0.1), rnd.uniform(-1.6, 1.0)),
                         (rnd.uniform(0.6, 1.1), 0.1, rnd.uniform(0.4, 0.8)), [OXIDO, ACERO, AMARILLO][k % 3], J,
                         rot=(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.4, 0.4), rnd.uniform(-0.2, 0.2)), bisel=0.03))
    # torretas incrustadas en el pecho (fase 1): doble caño cada una
    for s in (-1, 1):
        c = Vector((s * 1.35, -1.55, -0.6))
        o.append(bl.esfera("torreta", tuple(c), 0.45, OLIVA, J, esc=(1, 0.8, 0.7)))
        for dx in (-0.12, 0.12):
            o.append(bl.tubo("cano", tuple(c + Vector((dx, -0.2, 0))), tuple(c + Vector((dx + s * 0.2, -1.3, -0.25))), 0.06, ACERO, J, lados=10))
    # vientre que se pierde en el abismo: chatarra amontonada
    for k in range(10):
        p = (rnd.uniform(-2.2, 2.2), rnd.uniform(-0.6, 1.0), rnd.uniform(-4.5, -1.6))
        if k % 3 == 0:
            o += mover(kit_j.auto(AUTOS[k % 4], rnd, faros=(k % 2 == 0)), p,
                       (rnd.uniform(-60, 60), rnd.uniform(-40, 40), rnd.uniform(0, 360)), 0.9)
        else:
            o.append(bl.caja("chatarra", p, (rnd.uniform(1, 2), rnd.uniform(0.6, 1.4), rnd.uniform(0.6, 1.2)),
                             [OLIVA, OXIDO, AMARILLO][k % 3], J, rot=(rnd.uniform(-1, 1),) * 3, bisel=0.05))
    o.append(bl.caja("columna", (0, 0.4, -2.6), (2.6, 2.2, 3.5), OXIDO, J, bisel=0.1))
    # cuello y cabeza: frente de camión blindado con seis faros como ojos
    o.append(bl.tubo("cuello", (0, -0.2, 1.9), (0, -0.5, 2.7), 0.6, ACERO, J, lados=12))
    for k in range(5):
        a = k / 5 * 2 * math.pi
        o.append(cable_rojo([(math.cos(a) * 0.5, -0.2 + math.sin(a) * 0.4, 1.8), (math.cos(a) * 0.7, -0.5, 2.3),
                             (math.cos(a) * 0.5, -0.6, 2.8)], 0.05))
    # v2: la cabeza es el frente de un camión militar, que se reconozca de un vistazo
    cab = [bl.caja("cabeza", (0, -0.5, 3.3), (2.3, 1.6, 1.5), OLIVA, J, bisel=0.1),
           bl.caja("techo", (0, -0.6, 4.1), (2.4, 1.7, 0.18), OLIVA, J, bisel=0.05),
           bl.caja("parabrisas_marco", (0, -1.33, 3.65), (2.2, 0.1, 0.75), ACERO, J, bisel=0.03),
           bl.caja("capot", (0, -1.75, 2.75), (2.0, 0.9, 0.6), OLIVA, J, rot=(math.radians(-6), 0, 0), bisel=0.08),
           bl.caja("parrilla", (0, -2.22, 2.7), (1.3, 0.04, 0.5), GOMA, J),
           bl.caja("defensa", (0, -2.3, 2.3), (2.3, 0.25, 0.25), ACERO, J, bisel=0.03),
           bl.caja("mandibula", (0, -1.9, 2.05), (1.6, 0.6, 0.3), OXIDO, J, rot=(math.radians(20), 0, 0), bisel=0.04)]
    for sx in (-0.5, 0.5):                       # parabrisas partido en dos, con la luz roja de adentro
        cab.append(bl.caja("parabrisas", (sx, -1.36, 3.65), (0.9, 0.04, 0.6), CABINA_ROJA, J))
    for k in range(7):                           # barras de la parrilla
        cab.append(bl.caja("barra", (-0.54 + k * 0.18, -2.25, 2.7), (0.06, 0.04, 0.48), CROMO, J))
    for k in range(4):                           # luces ámbar del techo
        cab.append(bl.caja("ambar", (-0.6 + k * 0.4, -1.4, 4.2), (0.18, 0.1, 0.1), AMBAR, J))
    o += cab
    for x in (-0.82, 0.82):                      # dos faros redondos grandes: los ojos
        o += kit_j.faro((x, -2.22, 2.75), (0, -1, -0.1), 0.2)
        o.append(bl.tubo("aro_faro", (x, -2.18, 2.75), (x, -2.25, 2.75), 0.27, CROMO, J, lados=20))
    for s_ in (-1, 1):          # cuernos de caño y cables rojos
        o.append(bl.tubo("cuerno", (s_ * 0.9, -0.6, 4.0), (s_ * 1.6, -0.9, 4.9), 0.1, OXIDO, J, lados=10, r2=0.04))
        o.append(cable_rojo([(s_ * 0.7, -1.4, 2.4), (s_ * 0.95, -1.7, 2.0), (s_ * 1.2, -1.6, 1.7)], 0.05))
    # hombros: tanques enteros con el cañón apuntando hacia adelante, un poco abiertos
    for s_ in (-1, 1):
        t = kit_j.tanque(rnd, grosor=2.2)      # v2: de perfil, con el cañón hacia afuera (silueta de tanque)
        o += mover(t, (s_ * 3.3, 0.6, 2.5), (-18, 0, s_ * 90 - s_ * 12), 0.62)
    # ducto de ventilación en el hombro izquierdo (fase 3: entra la cabeza dron)
    o.append(bl.caja("ducto", (-3.2, -1.3, 1.6), (0.9, 0.5, 0.7), ACERO, J, bisel=0.04))
    o.append(bl.caja("ducto_boca", (-3.2, -1.57, 1.6), (0.7, 0.05, 0.5), GOMA, J))
    for k in range(5):
        o.append(bl.caja("rejilla_d", (-3.2, -1.61, 1.4 + k * 0.1), (0.72, 0.03, 0.03), ACERO, J))
    o.append(bl.luz("ducto_luz", "POINT", (-3.2, -1.45, 1.6), (0, 0, 0), 15, ROJO, 0.1))
    # plumas de grúa que salen de la espalda, con cable y gancho
    for s, ang in ((-1, 1), (1, 1)):
        base = Vector((s * 1.6, 1.2, 1.8))
        punta = Vector((s * 7.5, 2.4, 8.5))
        o += kit_j.celosia(base, punta, 0.9, 0.75, 0.05, AMARILLO, rnd)
        gancho = punta + Vector((0, -0.2, -3.6 - rnd.uniform(0, 1)))
        o.append(bl.tubo("cable_g", tuple(punta), tuple(gancho), 0.02, GOMA, J, lados=5))
        o.append(bl.caja("polea", tuple(gancho + Vector((0, 0, -0.2))), (0.35, 0.25, 0.4), AMARILLO, J, bisel=0.05))
        o.append(bl.tubo("gancho", tuple(gancho + Vector((0, 0, -0.4))), tuple(gancho + Vector((0, 0, -0.75))), 0.07, ACERO, J, lados=8))
    # escapes de la espalda
    for s in (-1, 1):
        o.append(bl.tubo("escape", (s * 0.9, 1.1, 2.0), (s * 1.1, 1.3, 4.3), 0.22, OXIDO, J, lados=14))
    # brazos superiores: haces de vigas y cables desde el hombro hasta el codo
    codos = {}
    for s in (-1, 1):
        h = Vector((s * 3.6, 0.0, 1.6)); c = Vector((s * 5.2, -6.5, -1.0))
        codos[s] = c
        o += kit_j.viga(h, c, 0.55, 0.4, OLIVA)
        o += kit_j.viga(h + Vector((0, 0.5, 0.2)), c + Vector((0, 0.4, 0)), 0.4, 0.3, OXIDO)
        for k in range(4):
            off = Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(-0.2, 0.2)))
            o.append(cable_rojo([tuple(h + off), tuple((h + c) / 2 + off * 2.5 + Vector((0, -0.3, -0.3))), tuple(c + off)], 0.05))
        o.append(bl.esfera("codo", tuple(c), 0.65, ACERO, J))
        o.append(bl.tubo("codo_eje", tuple(c - Vector((0.8, 0, 0))), tuple(c + Vector((0.8, 0, 0))), 0.35, OXIDO, J))
    return o, codos


def garra(s, codo, agarre):
    """Antebrazo (oruga de tanque sobre vigas) y garra de tres dedos de viga que se clava en el borde del asfalto.
    Va en la capa de sprites."""
    G = col_garras
    o = []
    c, m = codo, agarre + Vector((0, 1.1, 0.8))      # muñeca
    o += kit_g.viga(c, m, 0.6, 0.45, ACERO)
    d = (m - c); L = d.length
    oru = kit_g.oruga(L * 0.85, 0.5, 0.7)
    q = Vector((0, 1, 0)).rotation_difference(d.normalized())
    mover(oru, (0, 0, -0.25))
    M = Matrix.Translation((c + m) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(-90 * s), 4, "Y")
    for ob in oru: ob.matrix_world = M @ ob.matrix_world
    o += oru
    for k in range(3):
        off = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2), 0))
        o.append(cable_rojo([tuple(c + off), tuple((c + m) / 2 + off * 2 + Vector((0, -0.45, 0))), tuple(m + off)], 0.05, G))
    o.append(bl.esfera("muneca", tuple(m), 0.7, ACERO, G))
    # dedos: tres falanges de viga cada uno, curvados sobre la barrera hacia el asfalto
    for k, dx in enumerate((-0.9, 0.0, 0.9)):
        p = m + Vector((dx, -0.2, 0))
        dirs = [Vector((dx * 0.35, -0.5, 0.5)), Vector((dx * 0.25, -0.95, -0.25)), Vector((dx * 0.15, -0.3, -0.95))]
        for j, dd in enumerate(dirs):
            q2 = p + dd.normalized() * (1.15 - 0.2 * j)
            o += kit_g.viga(p, q2, 0.5 - 0.08 * j, 0.4 - 0.07 * j, [ACERO, OXIDO][(k + j) % 2], 0.05)
            o.append(bl.esfera("nudillo", tuple(q2), 0.2 - 0.04 * j, OXIDO, G))
            p = q2
        # punta clavada: chispas
        for n in range(7):
            dd = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 0.3), rnd.uniform(0.2, 1))).normalized()
            a = p + dd * rnd.uniform(0.05, 0.3)
            o.append(bl.tubo("chispa", tuple(a), tuple(a + dd * rnd.uniform(0.05, 0.15)), 0.01, CHISPA, G, lados=4))
        o.append(bl.luz("luz_chispa", "POINT", tuple(p + Vector((0, -0.2, 0.2))), (0, 0, 0), 6, (1.0, 0.7, 0.4), 0.05))
    return o


# ---------------------------------------------------------------- fondo: cielo, ciudad en ruinas, humo (plano B)
def fondo():
    F = col_fondo
    # cielo de tormenta: plano lejano con nubes por ruido y resplandor de incendios abajo
    m, n, l, b = bl.nodos("cielo")
    n.remove(b)
    tc = n.new("ShaderNodeNewGeometry")      # posición en el mundo: la caja del cielo está escalada
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.03, 0.03, 0.06)
    l.new(tc.outputs["Position"], mp.inputs["Vector"])
    r = bl.ruido(n, 1.0, 12, mp.outputs["Vector"], l, 0.9)
    c = bl.rampa(n, (0.015, 0.016, 0.019), (0.2, 0.2, 0.21), 0.38, 0.72)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Position"], sep.inputs["Vector"])
    h = bl.mate(n, l, "MULTIPLY", sep.outputs["Z"], 1 / 40.0)
    hr = bl.rampa(n, (0.22, 0.07, 0.015), (0, 0, 0), 0.0, 0.8)
    l.new(h.outputs["Value"], hr.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], hr.outputs["Color"], 1.0, modo="ADD")
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    l.new(mz.outputs["Result"], em.inputs["Color"])
    l.new(em.outputs["Emission"], n["Material Output"].inputs["Surface"])
    bl.caja("cielo", (0, 400, 60), (900, 1, 400), m, F)
    # edificios en ruinas: torres con ventanas (ladrillo como grilla), techos rotos
    VENT = bpy.data.materials.new("ventanas"); VENT.use_nodes = True
    n2 = VENT.node_tree.nodes; l2 = VENT.node_tree.links; b2 = n2["Principled BSDF"]
    tc2 = n2.new("ShaderNodeNewGeometry")
    br = n2.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0
    br.inputs["Scale"].default_value = 0.3; br.inputs["Mortar Size"].default_value = 0.4
    br.inputs["Color1"].default_value = (0.015, 0.015, 0.017, 1); br.inputs["Color2"].default_value = (0.03, 0.02, 0.015, 1)
    br.inputs["Mortar"].default_value = (0.13, 0.13, 0.135, 1)
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.3
    l2.new(tc2.outputs["Position"], br.inputs["Vector"])
    l2.new(br.outputs["Color"], b2.inputs["Base Color"])
    b2.inputs["Roughness"].default_value = 0.9
    for k in range(26):
        x = rnd.uniform(-90, 90); y = rnd.uniform(70, 190)
        h_ = rnd.uniform(15, 55) * (1.3 if abs(x) > 25 else 0.8); w = rnd.uniform(8, 18)
        bl.caja("torre", (x, y, h_ / 2 - 12), (w, rnd.uniform(8, 16), h_), VENT, F)
        for j in range(3):          # bordes rotos arriba
            bl.caja("roto", (x + rnd.uniform(-w / 2, w / 2), y, h_ - 12 + rnd.uniform(-2, 1)),
                    (rnd.uniform(2, 5), 10, rnd.uniform(2, 6)), VENT, F, rot=(0, rnd.uniform(-0.4, 0.4), 0))
        if rnd.random() < 0.35:      # incendio en un piso
            fz = rnd.uniform(0, h_ - 14)
            fm = bl.mat_simple("fuego%d" % k, (1, 0.4, 0.1), emis=(1.0, 0.35, 0.06), fuerza=rnd.uniform(6, 14))
            bl.caja("fuego", (x + rnd.uniform(-w / 3, w / 3), y - 8.5, fz), (rnd.uniform(2, 5), 0.3, rnd.uniform(1, 3)), fm, F)
    # tramos lejanos de autopista con pilares y un camión colgando
    for x0, x1, z, y in ((-40, -6, 3.0, 34), (14, 45, 2.5, 30), (-60, -30, 5, 60)):
        bl.caja("tramo", ((x0 + x1) / 2, y, z), (x1 - x0, 5, 1.0), CONC_LEJOS, F)
        for x in range(int(x0) + 4, int(x1), 9):
            bl.caja("pilar", (x, y, z / 2 - 10), (1.5, 1.5, z + 20), CONC_LEJOS, F)
    mover(kit_f.camion(rnd), (-6.5, 33, 2.5), (-35, 0, 80), 1.0)
    # columnas de humo negro (volumen) detrás de la ciudad
    hum = bpy.data.materials.new("humo"); hum.use_nodes = True
    hn = hum.node_tree.nodes; hn.remove(hn["Principled BSDF"])
    hv = hn.new("ShaderNodeVolumePrincipled"); hv.inputs["Density"].default_value = 0.5
    hv.inputs["Color"].default_value = (0.04, 0.04, 0.045, 1)
    ht = hn.new("ShaderNodeTexNoise"); ht.inputs["Scale"].default_value = 0.15; ht.inputs["Detail"].default_value = 6
    hrp = hn.new("ShaderNodeValToRGB"); hrp.color_ramp.elements[0].position = 0.45; hrp.color_ramp.elements[1].position = 0.65
    hum.node_tree.links.new(ht.outputs["Fac"], hrp.inputs["Fac"])
    dm = hn.new("ShaderNodeMath"); dm.operation = "MULTIPLY"; dm.inputs[1].default_value = 0.4
    hum.node_tree.links.new(hrp.outputs["Color"], dm.inputs[0])
    hum.node_tree.links.new(dm.outputs["Value"], hv.inputs["Density"])
    hum.node_tree.links.new(hv.outputs["Volume"], hn["Material Output"].inputs["Volume"])
    for x, y in ((-30, 110), (25, 95), (60, 140)):
        bpy.ops.mesh.primitive_cylinder_add(radius=9, depth=90)
        ob = bpy.context.active_object
        ob.matrix_world = Matrix.LocRotScale(Vector((x, y, 40)), Euler((0, math.radians(rnd.uniform(-15, 15)), 0)), Vector((1, 1, 1)))
        for cc in ob.users_collection: cc.objects.unlink(ob)
        col_aire.objects.link(ob); ob.data.materials.append(hum)
    # bruma del abismo, detrás del jefe
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.LocRotScale(Vector((0, 62, 10)), Euler((0, 0, 0)), Vector((240, 60, 80)))
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col_aire.objects.link(ob)
    bm = bpy.data.materials.new("bruma"); bm.use_nodes = True
    bn = bm.node_tree.nodes; bn.remove(bn["Principled BSDF"])
    bv = bn.new("ShaderNodeVolumePrincipled"); bv.inputs["Density"].default_value = float(os.environ.get("BRUMA", "0.012"))
    bv.inputs["Color"].default_value = (0.35, 0.4, 0.5, 1)
    bm.node_tree.links.new(bv.outputs["Volume"], bn["Material Output"].inputs["Volume"])
    ob.data.materials.append(bm)


# ---------------------------------------------------------------- armado
autopista()
fondo()
cuerpo, codos = jefe()
POS, GIRO_J, ESC_J = Vector((0.4, 19.0, 0.0)), 0.0, 1.25
M = Matrix.Translation(POS) @ Matrix.Rotation(math.radians(GIRO_J), 4, "Z") @ Matrix.Scale(ESC_J, 4)
mover(cuerpo, tuple(POS), (0, 0, GIRO_J), ESC_J)
for s in (-1, 1):
    codo = M @ codos[s]
    agarre = Vector(((-4.3, 1.3)[s > 0], 1.2, 0.0))       # sobre la barrera de atrás de la autopista
    garra(s, codo, agarre)

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.021, 0.024, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
bl.luz("cielo_nublado", "SUN", (0, 0, 30), (math.radians(-40), math.radians(-30), 0), 3.0, (0.8, 0.84, 0.9), 0.2)
bl.luz("incendio_atras", "AREA", (8, 25, 4), (math.radians(-80), 0, math.radians(160)), 2500, (1.0, 0.45, 0.15), 12)
bl.luz("relleno", "AREA", (-4, -14, 8), (math.radians(65), 0, math.radians(-15)), 2500, (0.6, 0.65, 0.75), 10)
bl.luz("nucleo_luz", "POINT", tuple(M @ Vector((0, -3.0, 0.45))), (0, 0, 0), 600, ROJO, 0.3)
bl.luz("faros_luz", "SPOT", tuple(M @ Vector((0, -2.0, 3.3))), (math.radians(60), 0, 0), 2500, (1.0, 0.92, 0.75), 0.3)
# v2: luces de borde detrás del jefe que apuntan a la cámara: fría arriba a la izquierda, fuego a la derecha
bl.luz("borde_fria", "AREA", (-6, 27, 9), (math.radians(-60), math.radians(-25), 0), 5000, (0.6, 0.75, 1.0), 4)
bl.luz("borde_fuego", "AREA", (7, 26, 2), (math.radians(-80), math.radians(30), 0), 4000, (1.0, 0.45, 0.12), 4)
bl.luz("clave", "AREA", (-8, 6, 10), (math.radians(50), math.radians(-30), 0), 3500, (0.9, 0.9, 0.95), 6)
bl.camara((0, -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", 90)))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=-0.2, look="AgX - Medium High Contrast")

for c_ in os.environ.get("OCULTAR", "").split(","):
    if c_: bpy.context.scene.view_layers[0].layer_collection.children[c_].exclude = True
bl.render(os.path.join(OUT, "escena.png"))
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
bl.capas(OUT, ["fondo", "jefe", "garras", "calle", "aire"],
         [("fondo.png", ["fondo", "aire"], []),
          ("cuerpo.png", ["jefe", "calle"], ["fondo", "garras"]),
          ("garras.png", ["garras"], ["fondo", "jefe", "calle"]),
          ("solo_jefe.png", ["jefe"], ["fondo", "garras", "calle"])])     # máscara del jefe dentro del plano A
print("listo", OUT)
