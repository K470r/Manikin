#!/usr/bin/env python3
"""Silo-Hidra (o Centinela Búnker), jefe de la Base militar destruida (idea de Edwin, 17 dic), en el estilo realista
de los jefes aprobados (centro comercial y Leviatán Vial). La versión de cómic (blender_silo.py) quedó descartada.

Arena: el silo de misiles reventado por arriba. Por la brecha se ve la base militar aprobada con su tormenta, lluvia y
humo (ese plano B lo pone silo_fija.py, no este render). Aquí: el muro trasero del silo, roto arriba, con el torso del
jefe incrustado; la cúpula de radar como cabeza, con el ojo rojo; tres cabezas-torreta con cuellos de manguera blindada
(segmentos con juntas rojas encendidas); los pilares laterales del silo (rebote); la pasarela de rejilla con las
compuertas del piso; el agua de la inundación abajo y cascadas por las grietas.

Misma escala y cámara que el Leviatán: 1 m = 40 px en el plano y=0, cámara 90 mm a 20 m, pasarela en la fila 196.
Uso: python3 tools/jefes/blender_silo_real.py SALIDA_DIR [muestras] [escala]
Capas: cuerpo.png (silo y jefe: plano A), torretas.png (sprites), solo_jefe.png (máscara del jefe), silo.png.
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix
import bl
from chatarra import Kit

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/silo_r"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(11)
ROJO = (1.0, 0.07, 0.04)

esc = bl.nueva_escena()
bl.CAJA_APLICA = True
col_silo = bl.coleccion("silo")
col_jefe = bl.coleccion("jefe")
col_torretas = bl.coleccion("torretas")

# ---------------------------------------------------------------- materiales
BLINDAJE = bl.mat_oxido("blindaje", (0.2, 0.24, 0.2), oxido=0.05, sucio=0.6, escala=0.8)    # verde búnker gastado
BLIND_OX = bl.mat_oxido("blindaje_ox", (0.22, 0.2, 0.15), oxido=0.45, sucio=0.6, escala=0.8)
RADAR = bl.mat_oxido("radar", (0.6, 0.6, 0.57), oxido=0.15, sucio=0.6, escala=0.6)          # cúpula blanca vieja
ACERO = bl.mat_oxido("acero", (0.28, 0.28, 0.29), oxido=0.1, sucio=0.7, escala=0.8, metal=0.9)
OXIDO = bl.mat_oxido("oxido", (0.25, 0.12, 0.05), oxido=0.9, sucio=0.6, escala=0.8)
GOMA = bl.mat_simple("goma", (0.03, 0.03, 0.03), rough=0.6)
VIDRIO = bl.mat_simple("vidrio", (0.06, 0.07, 0.08), rough=0.1, metal=0.3)
CROMO = bl.mat_simple("cromo", (0.5, 0.5, 0.5), rough=0.3, metal=1.0)
FARO = bl.mat_simple("faro", (1, 0.95, 0.8), emis=(1.0, 0.92, 0.7), fuerza=10)
JUNTA = bl.mat_musculo("junta_roja", ROJO, fuerza=4.0, escala=1.5, cantidad=0.7)               # juntas encendidas
OJO = bl.mat_simple("ojo", (1, 0.2, 0.1), emis=(1.0, 0.06, 0.02), fuerza=45)
PUNTA = bl.mat_simple("punta", (0.6, 0.06, 0.04), rough=0.4)
AMARILLO = bl.mat_simple("peligro_am", (0.8, 0.55, 0.03), rough=0.6)
NEGRO = bl.mat_simple("peligro_neg", (0.02, 0.02, 0.02), rough=0.7)
LAMPARA = bl.mat_simple("lampara", (1, 0.5, 0.1), emis=(1.0, 0.45, 0.08), fuerza=18)
CASCADA = bl.mat_simple("cascada", (0.6, 0.66, 0.72), rough=0.2, emis=(0.5, 0.56, 0.65), fuerza=0.6)
AGUA = bl.mat_simple("agua", (0.02, 0.03, 0.04), rough=0.08, metal=0.2)


def mat_concreto(nombre, color, escala=1.0):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 1.5 / escala, 8, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, tuple(x * 0.45 for x in color), color, 0.3, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    # manchas de agua que chorrea (más oscuras hacia abajo, en vetas verticales)
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6, 6, 0.4)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    ch = bl.ruido(n, 1.0, 4, mp.outputs["Vector"], l)
    cr = bl.rampa(n, (1, 1, 1), (0.42, 0.42, 0.42), 0.45, 0.72)
    l.new(ch.outputs["Fac"], cr.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], cr.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def mat_rejilla():
    """Rejilla de la pasarela: chapa de acero con agujeros (ladrillos chicos oscuros)."""
    m, n, l, b = bl.nodos("rejilla")
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.0
    br.inputs["Scale"].default_value = 6.0; br.inputs["Mortar Size"].default_value = 0.25
    br.inputs["Color1"].default_value = (0.01, 0.01, 0.012, 1); br.inputs["Color2"].default_value = (0.01, 0.01, 0.012, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.3, 0.31, 1)
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 0.5
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    l.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.7; b.inputs["Roughness"].default_value = 0.5
    return m


CONCRETO = mat_concreto("concreto", (0.2, 0.205, 0.21))
CONC_OSC = mat_concreto("concreto_osc", (0.3, 0.31, 0.31), 2)
REJILLA = mat_rejilla()

kit_j = Kit(col_jefe, BLINDAJE, OXIDO, GOMA, VIDRIO, FARO, CROMO, JUNTA)
kit_t = Kit(col_torretas, BLINDAJE, OXIDO, GOMA, VIDRIO, FARO, CROMO, JUNTA)


def orientada(nombre, c, med, mat, col, eje_x, arriba=Vector((0, 0, 1)), bisel=0.0):
    """Caja cuyo eje x local apunta a eje_x."""
    ex = Vector(eje_x).normalized(); ey = arriba.cross(ex)
    if ey.length < 1e-4: ey = Vector((0, 1, 0)).cross(ex)
    ey.normalize(); ez = ex.cross(ey)
    ob = bl.caja(nombre, (0, 0, 0), med, mat, col, bisel=bisel)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = Vector(c)
    ob.matrix_world = M
    return ob


# ---------------------------------------------------------------- el silo (plano A, grises)
def silo():
    S = col_silo
    # pasarela de rejilla (arriba en z=0, fila 196) y viga del frente con rayas de peligro
    bl.caja("pasarela", (0, 0.2, -0.08), (12, 3.2, 0.16), REJILLA, S)
    bl.caja("viga_frente", (0, -1.42, -0.24), (12, 0.12, 0.3), ACERO, S, bisel=0.01)
    for k in range(40):
        bl.caja("raya", (-6 + 0.3 * k, -1.49, -0.24), (0.13, 0.02, 0.32), AMARILLO if k % 2 else NEGRO, S,
                rot=(0, 0.6, 0))
    for x in [-5 + 1.25 * k for k in range(9)]:          # vigas que sostienen la pasarela (se hunden en el agua)
        bl.caja("soporte", (x, -1.2, -0.6), (0.12, 0.12, 0.8), OXIDO, S)
    # compuertas del piso (cerradas): placas gruesas con borde de peligro
    for s in (-1, 1):
        cx = 0.55 + s * 0.65
        bl.caja("compuerta", (cx, 0.15, 0.01), (1.25, 1.6, 0.06), ACERO, S, bisel=0.01)
        for k in range(5):
            bl.caja("compuerta_raya", (cx - 0.5 + 0.25 * k, -0.68, 0.045), (0.11, 0.04, 0.02),
                    AMARILLO if k % 2 == 0 else NEGRO, S)
    bl.caja("compuerta_junta", (0.55, 0.15, 0.03), (0.04, 1.6, 0.05), GOMA, S)
    # agua de la inundación
    bl.caja("agua", (0, 6, -0.75), (30, 16, 0.1), AGUA, S)
    # pilares laterales del silo (rebote) de arriba a abajo, con escalones de servicio y un ducto
    for s in (-1, 1):
        bl.caja("pilar", (s * 4.05, 0.9, 2.5), (0.95, 1.3, 7.5), CONCRETO, S, bisel=0.03)
        bl.caja("canto", (s * 3.56, 0.25, 2.5), (0.06, 0.06, 7.5), OXIDO, S)
        for z in [0.3 + 0.38 * k for k in range(14)]:
            bl.tubo("peldano", (s * 3.5, 0.2, z), (s * 3.5, 0.2, z + 0.001), 0.03, ACERO, S, lados=6)
            bl.tubo("peldano_h", (s * 3.5 - 0.2, 0.2, z), (s * 3.5 + 0.2, 0.2, z), 0.02, ACERO, S, lados=6)
        bl.tubo("ducto", (s * 3.62, 0.5, -0.8), (s * 3.62, 0.5, 6), 0.08, OXIDO, S, lados=10)
    # muro trasero del silo: paneles de hormigón curvados y rotos arriba
    for k in range(-9, 10):
        a = k * 0.09
        x = math.sin(a) * 14; y = 9.0 - math.cos(a) * 1.8 + 1.8
        alto = 2.2 + abs(k) * 0.12 + rnd.uniform(-0.6, 0.4)         # más bajo en el centro (detrás de la cabeza)
        if abs(k) <= 2: alto = 1.2 + rnd.uniform(-0.2, 0.2)
        bl.caja("panel", (x, y, alto / 2 - 1.0), (1.3, 0.8, alto + 2.0), CONCRETO, S, rot=(0, 0, -a), bisel=0.02)
        # borde roto: trozos y varillas
        for j in range(2):
            bx = x + rnd.uniform(-0.5, 0.5)
            bl.caja("trozo", (bx, y, alto + rnd.uniform(-0.1, 0.15)), (rnd.uniform(0.2, 0.5), 0.8, rnd.uniform(0.15, 0.45)),
                    CONCRETO, S, rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.5, 0.5), -a), bisel=0.02)
            p = Vector((bx, y - 0.2, alto))
            q = p + Vector((rnd.uniform(-0.3, 0.3), rnd.uniform(-0.2, 0.1), rnd.uniform(0.3, 0.7)))
            bl.cable("varilla", [tuple(p), tuple((p + q) / 2 + Vector((rnd.uniform(-0.1, 0.1), 0, 0))), tuple(q)],
                     0.02, OXIDO, S, lados=5)
        bl.caja("junta_panel", (x + 0.66, y - 0.41, alto / 2 - 1.0), (0.04, 0.02, alto + 2), GOMA, S, rot=(0, 0, -a))
    # cascadas que caen por las grietas del muro
    for x in (-3.0, 2.6):
        for k, (dx, w) in enumerate(((0, 0.12), (0.1, 0.05), (-0.09, 0.04))):
            bl.caja("cascada", (x + dx, 8.9 - 0.05 * k, 0.4), (w, 0.04, 2.4), CASCADA, S)
        bl.caja("espuma", (x, 8.6, -0.7), (0.7, 0.5, 0.12), CASCADA, S)
    # tuberías horizontales, carteles de peligro y lámparas de emergencia
    for z in (-0.3, -0.15):
        bl.tubo("tuberia", (-7, 8.3, z), (7, 8.3, z), 0.08, OXIDO, S, lados=12)
    for x, z in ((-2.4, 0.5), (3.1, 0.7)):
        bl.caja("cartel", (x, 8.35, z), (0.4, 0.02, 0.32), AMARILLO, S)
        bl.caja("cartel_n", (x, 8.33, z), (0.05, 0.02, 0.18), NEGRO, S)
    for x in (-3.3, 3.4):
        bl.caja("lampara", (x, 8.2, 1.1), (0.2, 0.12, 0.12), LAMPARA, S)
        bl.luz("lampara_luz", "POINT", (x, 7.8, 1.1), (0, 0, 0), 60, (1.0, 0.45, 0.1), 0.1)


# ---------------------------------------------------------------- el jefe (plano A)
JX, JY = 0.3, 6.6


def torso():
    J = col_jefe
    # pecho de placas de búnker apiladas, con brillo rojo entre placas
    for k, (z, w, h) in enumerate(((-0.4, 3.4, 0.9), (0.5, 3.9, 0.95), (1.45, 4.3, 1.0), (2.4, 3.8, 0.85))):
        bl.caja("placa", (JX, JY - 0.2 * k, z), (w, 1.4, h - 0.08), BLINDAJE, J, rot=(0.08, 0, 0), bisel=0.06)
        bl.caja("brillo", (JX, JY - 0.72 - 0.2 * k, z - h / 2 + 0.03), (w * 0.93, 0.04, 0.06), JUNTA, J)
        for s in (-1, 1):
            for j in range(3):
                bl.esfera("remache", (JX + s * (w / 2 - 0.2 - j * 0.35), JY - 0.72 - 0.2 * k, z + h / 2 - 0.15), 0.045, ACERO, J, seg=10)
    for s in (-1, 1):                             # hombreras de búnker inclinadas, oxidadas
        bl.caja("hombrera", (JX + s * 2.3, JY - 0.4, 2.65), (1.4, 1.6, 0.95), BLIND_OX, J, rot=(0, s * 0.35, 0), bisel=0.08)
        bl.caja("hombrera_borde", (JX + s * 2.3, JY - 1.22, 2.65), (1.3, 0.06, 0.12), JUNTA, J, rot=(0, s * 0.35, 0))
        bl.caja("costado", (JX + s * 2.05, JY - 0.2, 1.2), (0.9, 1.4, 1.8), BLINDAJE, J, rot=(0, s * -0.1, 0), bisel=0.06)
        # aberturas en los hombros por donde salen los cuellos de las torretas
        bl.tubo("collar", (JX + s * 1.9, JY - 0.9, 2.2), (JX + s * 1.9, JY - 1.3, 2.2), 0.45, OXIDO, J, lados=16)
    # compuerta central del blindaje (fase 2: se abre y deja ver el núcleo) con rayas de peligro
    bl.caja("compuerta", (JX, JY - 1.15, 1.0), (1.3, 0.12, 1.6), BLIND_OX, J, bisel=0.03)
    bl.caja("compuerta_ranura", (JX, JY - 1.22, 1.0), (0.04, 0.03, 1.55), JUNTA, J)
    for k in range(6):
        bl.caja("raya", (JX - 0.55 + 0.22 * k, JY - 1.22, 1.75), (0.1, 0.03, 0.12), AMARILLO if k % 2 else NEGRO, J, rot=(0, 0.6, 0))
    for dx in (-0.5, 0.5):
        for dz in (-0.6, 0.0, 0.6):
            bl.esfera("remache_c", (JX + dx, JY - 1.23, 1.0 + dz), 0.05, ACERO, J, seg=10)
    # mangueras que salen del muro y entran al pecho
    for k in range(10):
        a = Vector((JX + rnd.uniform(-2.6, 2.6), 8.3, rnd.uniform(-0.6, 2.4)))
        b = Vector((JX + rnd.uniform(-1.9, 1.9), JY - 0.3, rnd.uniform(-0.6, 2.4)))
        m = (a + b) / 2 + Vector((0, -0.5, -0.5))
        bl.cable("manguera", [tuple(a), tuple(m), tuple(b)], rnd.uniform(0.07, 0.11), GOMA, J, lados=10)
        for t in (0.3, 0.6):        # anillos rojos encendidos en la manguera
            p = (1 - t) ** 2 * a + 2 * (1 - t) * t * m + t * t * b
            bl.esfera("anillo", tuple(p), 0.12, JUNTA, J, esc=(1, 1, 0.5))
    # incrustado en el muro: el torso sale por un boquete de un muro de búnker que tiene justo detrás
    S = col_silo
    x = JX - 3.6
    while x < JX + 3.6:
        w = rnd.uniform(0.5, 0.9)
        dist = abs(x + w / 2 - JX)
        tope = 2.3 + rnd.uniform(-0.35, 0.35) - max(0, dist - 2.6) * 0.8
        bl.caja("muro_bunker", (x + w / 2, JY + 0.75, (tope - 1.0) / 2), (w, 0.7, tope + 1.0), CONCRETO, S,
                rot=(0, rnd.uniform(-0.04, 0.04), 0), bisel=0.02)
        bl.caja("trozo_b", (x + w / 2 + rnd.uniform(-0.2, 0.2), JY + 0.5, tope + 0.05), (w * 0.6, 0.5, 0.25), CONCRETO, S,
                rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.6, 0.6), 0), bisel=0.02)
        x += w
    for s_ in (-1, 1):                              # grietas: varillas dobladas en el borde del boquete
        for k in range(5):
            p = Vector((JX + s_ * 2.15, JY + 0.3, -0.4 + k * 0.55))
            q = p + Vector((s_ * rnd.uniform(0.2, 0.5), -rnd.uniform(0.1, 0.4), rnd.uniform(-0.2, 0.2)))
            bl.cable("varilla_b", [tuple(p), tuple((p + q) / 2 + Vector((0, -0.1, 0.1))), tuple(q)], 0.025, OXIDO, S, lados=5)
    # troneras del búnker en el pecho, con brillo rojo adentro, y rejillas de ventilación
    for s_ in (-1, 1):
        bl.caja("tronera", (JX + s_ * 1.0, JY - 1.13, 2.05), (0.9, 0.06, 0.16), GOMA, J)
        bl.caja("tronera_luz", (JX + s_ * 1.0, JY - 1.11, 2.05), (0.75, 0.04, 0.07), JUNTA, J)
        for k in range(4):
            bl.caja("rejilla", (JX + s_ * 1.3, JY - 0.98, 0.15 + k * 0.12), (0.7, 0.04, 0.05), ACERO, J)
    # mangueras gruesas que cuelgan por delante del pecho y se meten al muro
    for k in range(6):
        s_ = -1 if k % 2 else 1
        a_ = Vector((JX + s_ * rnd.uniform(0.6, 1.8), JY - 1.1, rnd.uniform(1.4, 2.3)))
        b_ = Vector((JX + s_ * rnd.uniform(2.3, 3.2), JY + 0.3, rnd.uniform(-0.6, 0.6)))
        m_ = (a_ + b_) / 2 + Vector((0, -0.5, -0.7))
        bl.cable("manguera_f", [tuple(a_), tuple(m_), tuple(b_)], rnd.uniform(0.08, 0.12), GOMA, J, lados=10)
        for t in (0.35, 0.7):
            q = (1 - t) ** 2 * a_ + 2 * (1 - t) * t * m_ + t * t * b_
            bl.esfera("anillo_f", tuple(q), 0.14, JUNTA, J, esc=(1, 1, 0.5))
    # cuello y cúpula de radar (la cabeza) con el ojo rojo
    for k in range(3):
        bl.tubo("cuello", (JX, JY - 0.4, 2.85 + 0.2 * k), (JX, JY - 0.4, 3.02 + 0.2 * k), 0.55 - 0.06 * k,
                BLINDAJE if k % 2 else OXIDO, J, lados=20)
    bl.esfera("cupula", (JX, JY - 0.4, 3.9), 1.05, RADAR, J, esc=(1.25, 1.0, 0.68))
    for a in range(-4, 5):                           # costillas de la cúpula
        ang = a * 0.28
        orientada("costilla", (JX + math.sin(ang) * 1.1, JY - 1.25 + abs(a) * 0.04, 4.05), (0.06, 0.06, 0.62), ACERO, J,
                  Vector((math.sin(ang), 0, math.cos(ang))), arriba=Vector((0, -1, 0)))
    bl.caja("panel_roto", (JX - 0.6, JY - 1.3, 4.25), (0.42, 0.06, 0.22), GOMA, J, rot=(0, 0.2, 0))
    bl.caja("panel_roto2", (JX + 0.7, JY - 1.25, 4.1), (0.3, 0.06, 0.18), GOMA, J, rot=(0, -0.3, 0))
    # banda oscura del visor alrededor de la cúpula, con el ojo en el centro
    bl.esfera("visor", (JX, JY - 0.4, 3.78), 1.08, GOMA, J, esc=(1.26, 1.01, 0.2))
    bl.tubo("cuenca", (JX, JY - 1.1, 3.75), (JX, JY - 1.55, 3.75), 0.36, ACERO, J, lados=24)
    bl.tubo("cuenca_hueco", (JX, JY - 1.55, 3.75), (JX, JY - 1.58, 3.75), 0.28, GOMA, J, lados=24)
    bl.esfera("ojo", (JX, JY - 1.55, 3.75), 0.2, OJO, J)
    for s in (-1, 1):                                # antenas de radar a los lados de la cúpula
        bl.tubo("antena", (JX + s * 1.1, JY - 0.4, 3.9), (JX + s * 1.75, JY - 0.4, 4.35), 0.04, ACERO, J, lados=8)
        orientada("plato", (JX + s * 1.85, JY - 0.4, 4.42), (0.08, 0.7, 0.55), RADAR, J, Vector((s, 0, 0.35)))
        bl.tubo("mastil", (JX + s * 1.6, JY - 0.2, 4.3), (JX + s * 1.75, JY - 0.2, 5.0), 0.025, ACERO, J, lados=6)
        bl.esfera("baliza", (JX + s * 1.75, JY - 0.2, 5.02), 0.05, OJO, J, seg=10)


def torreta(raiz, cabeza, control, mira):
    """Cuello de segmentos blindados con juntas rojas encendidas y cabeza lanzamisiles que mira hacia `mira`."""
    T = col_torretas
    p0, p1, p2 = Vector(raiz), Vector(control), Vector(cabeza)
    n = 10
    prev = p0
    for k in range(1, n + 1):
        t = k / n
        p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
        d = p - prev
        c = (p + prev) / 2
        r = 0.27 - 0.06 * t
        bl.tubo("segmento", tuple(prev + d * 0.08), tuple(p - d * 0.08), r, BLINDAJE if k % 3 else BLIND_OX, T, lados=14)
        bl.tubo("junta", tuple(p - d * 0.08), tuple(p + d * 0.08), r * 0.8, JUNTA, T, lados=14)
        bl.cable("cable", [tuple(prev + Vector((0, -0.05, r))), tuple(c + Vector((0, -0.08, r + 0.08))),
                           tuple(p + Vector((0, -0.05, r)))], 0.03, GOMA, T, lados=6)
        prev = p
    m = Vector(mira).normalized()
    lado = m.cross(Vector((0, 0, 1))).normalized()
    arriba = lado.cross(m).normalized()
    orientada("craneo", p2 + m * 0.1, (1.0, 0.75, 0.6), BLINDAJE, T, m, bisel=0.08)          # caja del lanzador
    orientada("blindaje_sup", p2 + m * 0.05 + arriba * 0.36, (0.95, 0.8, 0.12), BLIND_OX, T, m, bisel=0.03)
    orientada("mandibula", p2 + m * 0.2 - arriba * 0.38, (0.8, 0.6, 0.16), OXIDO, T, m - arriba * 0.3, bisel=0.03)
    for i in range(3):                               # 3 x 2 tubos lanzamisiles con la boca oscura y la punta roja
        for j in range(2):
            q = p2 + lado * (0.2 * (i - 1)) + arriba * (0.12 - 0.22 * j)
            bl.tubo("tubo", tuple(q + m * 0.3), tuple(q + m * 0.75), 0.085, ACERO, T, lados=12)
            bl.tubo("boca", tuple(q + m * 0.749), tuple(q + m * 0.76), 0.06, GOMA, T, lados=12)
            bl.tubo("misil", tuple(q + m * 0.6), tuple(q + m * 0.74), 0.05, PUNTA, T, lados=10, r2=0.01)
    ojo = p2 + m * 0.5 + arriba * 0.3 + lado * 0.36
    bl.esfera("ojo_t", tuple(ojo), 0.07, OJO, T, seg=12)
    bl.luz("ojo_t_luz", "POINT", tuple(ojo + m * 0.2), (0, 0, 0), 6, ROJO, 0.05)


silo()
torso()
torreta((JX - 1.9, JY - 1.1, 2.2), (-2.4, 3.2, 3.55), (-3.4, 4.8, 4.6), (-0.6, -0.75, -0.15))
torreta((JX - 1.9, JY - 1.1, 2.0), (-1.6, 2.6, 1.25), (-3.2, 4.2, 1.2), (-0.7, -0.65, -0.3))
torreta((JX + 1.9, JY - 1.1, 2.2), (2.45, 3.0, 2.55), (3.6, 4.6, 3.8), (-0.55, -0.8, -0.2))

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.03, 0.045, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
bl.luz("tormenta", "SUN", (0, 0, 30), (math.radians(-35), math.radians(-35), 0), 2.6, (0.72, 0.8, 0.98), 0.3)
bl.luz("relleno", "AREA", (-3, -14, 7), (math.radians(65), 0, math.radians(-12)), 2200, (0.65, 0.7, 0.85), 10)
bl.luz("ojo_luz", "POINT", (JX, JY - 2.4, 3.75), (0, 0, 0), 120, ROJO, 0.3)
bl.luz("pecho_rojo", "POINT", (JX, JY - 2.2, 1.0), (0, 0, 0), 40, ROJO, 0.5)
# luces de borde detrás del jefe (relámpago frío a la izquierda, lámparas de emergencia a la derecha)
bl.luz("borde_fria", "AREA", (-5, 12, 7), (math.radians(-60), math.radians(-25), 0), 3500, (0.6, 0.75, 1.0), 4)
bl.luz("borde_calida", "AREA", (6, 11, 3), (math.radians(-80), math.radians(30), 0), 2500, (1.0, 0.5, 0.15), 4)
bl.luz("clave", "AREA", (-7, 2, 9), (math.radians(50), math.radians(-30), 0), 1600, (0.85, 0.88, 0.95), 6)
bl.camara((0, -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", 90)))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=-0.2, look="AgX - Medium High Contrast")

bl.render(os.path.join(OUT, "escena.png"), transparente=True)
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
bl.capas(OUT, ["silo", "jefe", "torretas"],
         [("cuerpo.png", ["silo", "jefe"], ["torretas"]),
          ("torretas.png", ["torretas"], ["silo", "jefe"]),
          ("solo_jefe.png", ["jefe"], ["silo", "torretas"])])
print("listo", OUT)
