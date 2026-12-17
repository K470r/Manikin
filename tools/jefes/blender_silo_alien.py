#!/usr/bin/env python3
"""Silo-Hidra, versión 3 (máquina alienígena, siguiendo la referencia de Edwin del 17 dic, 03:23). Silo-Hidra (o Centinela Búnker), jefe de la Base militar destruida (idea de Edwin, 17 dic), en el estilo realista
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
from mathutils import Vector, Matrix, Euler
import bl
from chatarra import Kit

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/silo_a"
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
RADAR = bl.mat_oxido("radar", (0.72, 0.72, 0.68), oxido=0.15, sucio=0.6, escala=0.6)          # cúpula blanca vieja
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
        x = math.sin(a) * 14; y = 11.5 - math.cos(a) * 1.8 + 1.8
        alto = 4.2 + abs(k) * 0.35 + rnd.uniform(-0.6, 0.4)         # roto y más bajo en el centro (detrás de la cabeza)
        if abs(k) <= 3: alto = 2.6 + abs(k) * 0.3 + rnd.uniform(-0.3, 0.3)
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
    for x in (-3.9, 4.4):
        for k, (dx, w) in enumerate(((0, 0.12), (0.1, 0.05), (-0.09, 0.04))):
            bl.caja("cascada", (x + dx, 11.4 - 0.05 * k, 2.4), (w, 0.04, 6.4), CASCADA, S)
        bl.caja("espuma", (x, 11.1, -0.7), (0.7, 0.5, 0.12), CASCADA, S)
    # tuberías horizontales, carteles de peligro y lámparas de emergencia
    for z in (-0.3, -0.15):
        bl.tubo("tuberia", (-9, 10.8, z), (9, 10.8, z), 0.08, OXIDO, S, lados=12)
    for x, z in ((-4.6, 0.5), (5.0, 0.7)):
        bl.caja("cartel", (x, 10.85, z), (0.4, 0.02, 0.32), AMARILLO, S)
        bl.caja("cartel_n", (x, 10.83, z), (0.05, 0.02, 0.18), NEGRO, S)
    for x in (-4.4, 4.8):
        bl.caja("lampara", (x, 10.7, 1.1), (0.2, 0.12, 0.12), LAMPARA, S)
        bl.luz("lampara_luz", "POINT", (x, 10.3, 1.1), (0, 0, 0), 60, (1.0, 0.45, 0.1), 0.1)


# ---------------------------------------------------------------- el jefe: máquina militar alienígena (plano A)
# Sigue la referencia de Edwin: torso humanoide de placas en capas que sale del agua, columna de anillos, cara
# cilíndrica con un ojo rojo grande bajo una cúpula de radar rota (rejilla), cables que cuelgan como barba, hombreras
# anguladas, mangueras hacia el muro, y tres cuellos de serpiente blindados con juntas rojas encendidas que terminan en
# cabezas alargadas con mandíbula, ojo rojo y tubos lanzamisiles encima.
JX, JY = 1.2, 7.0
PLACA = bl.mat_placa("placa_al", (0.26, 0.29, 0.26), desgaste=0.4, sucio=0.55, tinte_sucio=(0.12, 0.1, 0.07),
                     rough=0.45, escala=1.5, paneles=0.8)
PLACA_OX = bl.mat_oxido("placa_ox", (0.22, 0.24, 0.21), oxido=0.12, sucio=0.7, escala=0.7)
OSCURO = bl.mat_simple("mecanica", (0.06, 0.065, 0.07), rough=0.35, metal=0.8)
FRANJA = bl.mat_simple("franja_roja", (1, 0.1, 0.05), emis=(1.0, 0.05, 0.02), fuerza=5)
JUNTA_C = bl.mat_simple("junta_cuello", (0.6, 0.05, 0.03), emis=(1.0, 0.06, 0.02), fuerza=4.5)
REJ = bl.mat_simple("rejilla_radar", (0.55, 0.55, 0.52), rough=0.5, metal=0.6)
kit_j = Kit(col_jefe, PLACA, OXIDO, GOMA, VIDRIO, FARO, CROMO, JUNTA)


def marco(c, ex, ey, ez):
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = Vector(c)
    return M


def placa(nombre, c, med, mat, col, eje_x=(1, 0, 0), arriba=(0, 0, 1), bisel=0.05, inclina=0.0, detalle=True):
    """Placa de blindaje orientada; inclina: giro alrededor de su eje x (para las placas en capas). detalle: piezas
    chicas en la cara de adelante (tapas, pernos, ranuras), para que no quede una caja lisa."""
    ob = orientada(nombre, c, med, mat, col, Vector(eje_x), Vector(arriba), bisel=bisel)
    if inclina:
        ob.matrix_world = ob.matrix_world @ Matrix.Rotation(inclina, 4, "X")
    if detalle and med[0] > 0.5 and med[2] > 0.3:
        M = ob.matrix_world.copy()
        for k in range(int(4 + 6 * med[0] * med[2])):
            u = rnd.uniform(-0.42, 0.42) * med[0]; v = rnd.uniform(-0.4, 0.4) * med[2]
            w = rnd.uniform(0.06, 0.22); h = rnd.uniform(0.04, 0.16)
            g = bl.caja("pieza", (0, 0, 0), (w, 0.05, h), OSCURO if k % 3 == 0 else mat, col, bisel=0.01)
            g.matrix_world = M @ Matrix.Translation(Vector((u, -med[1] / 2 - 0.02, v)))
        for k in range(int(2 + 3 * med[0])):     # ranura entre paneles
            u = rnd.uniform(-0.45, 0.45) * med[0]
            g = bl.caja("ranura", (0, 0, 0), (0.015, 0.03, med[2] * 0.8), GOMA, col)
            g.matrix_world = M @ Matrix.Translation(Vector((u, -med[1] / 2 - 0.005, 0)))
    return ob


def mangueras(nombre, a, b, n, r, col, curva=(0, -0.3, -0.6), abre=0.25):
    a, b = Vector(a), Vector(b)
    for k in range(n):
        off = Vector((rnd.uniform(-abre, abre), rnd.uniform(-abre, abre) * 0.5, rnd.uniform(-abre, abre)))
        m = (a + b) / 2 + Vector(curva) + off
        bl.cable(nombre, [tuple(a + off * 0.3), tuple(m), tuple(b + off * 0.5)], r * rnd.uniform(0.7, 1.2),
                 GOMA if k % 3 else OSCURO, col, lados=8)


def torso():
    J = col_jefe
    x0, y0 = JX, JY
    F = -1     # el frente mira a la cámara (y negativo)
    # columna y cintura: anillos apilados que se hunden en el agua, con mangueras alrededor
    for k in range(7):
        z = -0.9 + 0.32 * k
        r = 0.55 + 0.04 * k
        bl.tubo("vertebra", (x0, y0, z), (x0, y0, z + 0.22), r, PLACA_OX if k % 2 else PLACA, J, lados=20)
        bl.tubo("vertebra_j", (x0, y0, z + 0.22), (x0, y0, z + 0.32), r * 0.82, OSCURO, J, lados=20)
    for s in (-1, 1):
        mangueras("cintura", (x0 + s * 0.4, y0 - 0.3, 1.4), (x0 + s * 1.6, y0 + 0.4, -1.0), 4, 0.1, J, (s * 0.3, -0.4, -0.2))
    # abdomen: placas segmentadas que se estrechan hacia abajo (en capas, cada una algo inclinada)
    for k in range(4):
        z = 0.55 + 0.36 * k
        w = 1.0 + 0.22 * k
        placa("abdomen", (x0, y0 - 0.62, z), (w, 0.32, 0.34), PLACA if k % 2 else PLACA_OX, J, inclina=-0.25, bisel=0.06)
    # pecho: dos pectorales angulados, esternón y placas del costado
    for s in (-1, 1):
        placa("pectoral", (x0 + s * 0.72, y0 - 0.72, 2.55), (1.35, 0.4, 1.15), PLACA, J,
              eje_x=(1, s * 0.35, 0), inclina=-0.15, bisel=0.07)
        placa("pectoral_b", (x0 + s * 0.68, y0 - 0.88, 2.3), (0.8, 0.18, 0.45), PLACA_OX, J,
              eje_x=(1, s * 0.35, 0), inclina=-0.4, bisel=0.04)
        placa("costado", (x0 + s * 1.35, y0 - 0.35, 2.35), (0.45, 0.9, 1.0), PLACA, J, eje_x=(1, 0, s * 0.35), bisel=0.06)
        placa("costilla", (x0 + s * 0.85, y0 - 0.6, 1.05), (0.45, 0.5, 0.25), PLACA_OX, J, bisel=0.04, inclina=0.2)
        for k in range(3):                # ventilas con brillo rojo bajo los pectorales
            bl.caja("ventila", (x0 + s * (0.35 + 0.22 * k), y0 - 0.99, 1.98), (0.12, 0.04, 0.24), OSCURO, J)
        # hombreras grandes anguladas, en dos capas, con pistones
        hx = x0 + s * 1.85
        placa("hombrera", (hx, y0 - 0.25, 3.35), (1.25, 1.2, 0.5), PLACA, J, eje_x=(1, 0, s * -0.45), bisel=0.08)
        placa("hombrera2", (hx + s * 0.2, y0 - 0.45, 2.95), (0.85, 0.9, 0.35), PLACA_OX, J, eje_x=(1, 0, s * -0.9), bisel=0.06)
        bl.tubo("piston", (hx - s * 0.6, y0 - 0.65, 2.9), (x0 + s * 0.6, y0 - 0.8, 3.15), 0.07, CROMO, J)
        bl.tubo("piston_c", (hx - s * 0.6, y0 - 0.65, 2.9), (hx - s * 0.2, y0 - 0.62, 2.85), 0.1, OSCURO, J)
        # mangueras del hombro al muro del silo
        mangueras("al_muro", (hx + s * 0.4, y0 + 0.2, 3.2), (x0 + s * 4.5, y0 + 3.5, 3.6), 5, 0.11, J, (0, 0.3, 0.6))
        mangueras("al_muro_b", (hx + s * 0.3, y0 + 0.1, 2.4), (x0 + s * 4.2, y0 + 3.5, 1.2), 3, 0.13, J, (0, 0.2, -0.3))
    bl.tubo("pecho_mec", (x0, y0 - 0.1, 1.2), (x0, y0 - 0.1, 3.2), 0.85, OSCURO, J, lados=16)   # mecánica entre las placas
    for s in (-1, 1):            # dorsales en diagonal: el pecho se cierra en V hacia la cintura
        placa("dorsal", (x0 + s * 0.95, y0 - 0.55, 1.55), (1.25, 0.3, 0.32), PLACA_OX, J, eje_x=(1, 0, s * 1.3), bisel=0.04)
    placa("esternon", (x0, y0 - 0.95, 2.45), (0.42, 0.25, 1.1), PLACA_OX, J, bisel=0.05)
    placa("clavicula", (x0, y0 - 0.55, 3.2), (2.4, 0.6, 0.3), PLACA, J, inclina=-0.3, bisel=0.06)
    # mangueras del cuello al pecho y del pecho a la cintura (la máquina está llena de conductos)
    for k in range(8):
        a = Vector((x0 + rnd.uniform(-0.3, 0.3), y0 - 0.4, 3.4))
        b = Vector((x0 + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.5), y0 - 0.9, rnd.uniform(1.4, 2.6)))
        bl.cable("manguera_pecho", [tuple(a), tuple((a + b) / 2 + Vector((0, -0.35, 0.1))), tuple(b)],
                 rnd.uniform(0.04, 0.08), GOMA if k % 3 else OSCURO, J, lados=8)
    for s in (-1, 1):
        for k in range(3):
            bl.tubo("piston_abd", (x0 + s * (0.75 + 0.12 * k), y0 - 0.7, 0.4), (x0 + s * (0.95 + 0.1 * k), y0 - 0.8, 1.6),
                    0.05, CROMO if k == 1 else OSCURO, J, lados=8)
    # cuello: anillos y cables, hasta la cara
    for k in range(4):
        z = 3.35 + 0.2 * k
        bl.tubo("cuello", (x0, y0 - 0.1, z), (x0, y0 - 0.1, z + 0.14), 0.32 - 0.02 * k, OSCURO if k % 2 else PLACA_OX, J, lados=16)
    # cara: cilindro vertical con el ojo grande al frente, orejeras de cilindros a los lados
    cz = 4.4
    bl.tubo("cara", (x0, y0 - 0.15, cz - 0.55), (x0, y0 - 0.15, cz + 0.5), 0.46, OSCURO, J, lados=24)
    for k in range(5):            # bandas de placa alrededor de la cara
        z = cz - 0.5 + 0.21 * k
        bl.tubo("cara_banda", (x0, y0 - 0.15, z), (x0, y0 - 0.15, z + 0.1), 0.49, PLACA_OX if k % 2 else PLACA, J, lados=24)
    bl.tubo("cara_anillo", (x0, y0 - 0.15, cz + 0.35), (x0, y0 - 0.15, cz + 0.5), 0.53, OSCURO, J, lados=24)
    bl.tubo("mentón", (x0, y0 - 0.15, cz - 0.75), (x0, y0 - 0.15, cz - 0.55), 0.38, PLACA_OX, J, lados=20)
    oy = y0 - 0.15 - 0.5
    bl.tubo("cuenca", (x0, oy + 0.1, cz), (x0, oy - 0.12, cz), 0.3, OSCURO, J, lados=24)
    bl.tubo("aro_ojo", (x0, oy - 0.1, cz), (x0, oy - 0.16, cz), 0.28, CROMO, J, lados=24)
    bl.tubo("aro_ojo_i", (x0, oy - 0.13, cz), (x0, oy - 0.17, cz), 0.21, GOMA, J, lados=24)
    bl.esfera("ojo", (x0, oy - 0.12, cz), 0.17, OJO, J, esc=(1, 0.6, 1))
    for s in (-1, 1):
        bl.tubo("oreja", (x0 + s * 0.45, y0 - 0.15, cz + 0.05), (x0 + s * 0.72, y0 - 0.15, cz + 0.05), 0.22, PLACA_OX, J, lados=16)
        for k in range(3):
            bl.tubo("oreja_aro", (x0 + s * (0.5 + 0.07 * k), y0 - 0.15, cz + 0.05), (x0 + s * (0.53 + 0.07 * k), y0 - 0.15, cz + 0.05),
                    0.24, OSCURO, J, lados=16)
        bl.tubo("antena", (x0 + s * 0.72, y0 - 0.15, cz + 0.05), (x0 + s * 0.95, y0 - 0.2, cz + 0.75), 0.025, ACERO, J, lados=6)
    # barba de cables: cuelgan de la mandíbula sobre el pecho
    for k in range(9):
        a = x0 + (k - 4) * 0.09
        bl.cable("barba", [(a, oy + 0.15, cz - 0.65), (a + rnd.uniform(-0.15, 0.15), oy - 0.2, cz - 1.15),
                           (a + rnd.uniform(-0.3, 0.3), y0 - 0.95, 3.25 + rnd.uniform(-0.3, 0.1))],
                 rnd.uniform(0.03, 0.06), GOMA if k % 2 else OSCURO, J, lados=6)
    # cúpula de radar rota encima: casquete de rejilla con paneles sueltos y un plato de radar inclinado al lado
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=24, ring_count=12)
    dom = bpy.context.active_object
    me = dom.data
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.05], context="VERTS")
    bm.to_mesh(me); bm.free()
    RD = 1.3
    T_dom = Matrix.LocRotScale(Vector((x0, y0 - 0.1, cz + 0.45)), Euler((0.08, -0.1, 0)), Vector((RD, RD, 0.85 * RD)))
    dom.matrix_world = T_dom
    for cc in dom.users_collection: cc.objects.unlink(dom)
    J.objects.link(dom)
    rej = dom.copy(); rej.data = dom.data.copy(); J.objects.link(rej)
    rej.matrix_world = T_dom @ Matrix.Scale(0.96, 4)
    md = rej.modifiers.new("rejilla", "WIREFRAME"); md.thickness = 0.03
    rej.data.materials.append(REJ)
    # casco de placas blancas viejas con agujeros: se borran caras al azar
    bm = bmesh.new(); bm.from_mesh(dom.data)
    bm.faces.ensure_lookup_table()
    fuera = [f for f in bm.faces if rnd.random() < 0.22 or (f.calc_center_median().y < -0.5 and rnd.random() < 0.15)]
    bmesh.ops.delete(bm, geom=fuera, context="FACES")
    bm.to_mesh(dom.data); bm.free()
    md = dom.modifiers.new("grosor", "SOLIDIFY"); md.thickness = 0.05
    dom.data.materials.append(RADAR)
    for k in range(10):       # costillas de la cúpula
        a = 2 * math.pi * k / 10
        bl.cable("costilla_cup", [tuple(T_dom @ Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))) for e in (0.05, 0.5, 1.0, 1.4)],
                 0.03, OSCURO, J, lados=6)
    for k in range(7):        # paneles que quedan de la cúpula
        a = rnd.uniform(0, 2 * math.pi); e = rnd.uniform(0.25, 1.1)
        p = Vector((x0 + 1.32 * math.cos(a) * math.cos(e), y0 - 0.1 + 1.32 * math.sin(a) * math.cos(e), cz + 0.45 + 1.1 * math.sin(e)))
        n_ = (p - Vector((x0, y0 - 0.1, cz + 0.45))).normalized()
        if n_.y > 0.3: continue
        ob = bl.caja("panel_cup", (0, 0, 0), (0.42, 0.42, 0.03), REJ, J)
        ob.matrix_world = Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(n_).to_matrix().to_4x4()
    bl.tubo("cupula_base", (x0, y0 - 0.1, cz + 0.4), (x0, y0 - 0.1, cz + 0.48), 1.33, OSCURO, J, lados=24)
    # plato de radar al costado derecho
    pc = Vector((x0 + 1.35, y0 + 0.1, cz + 1.2))
    nd = Vector((0.5, -0.7, 0.45)).normalized()
    ob = bl.tubo("plato", tuple(pc), tuple(pc + nd * 0.06), 0.45, REJ, J, lados=20)
    bl.tubo("plato_eje", (x0 + 0.6, y0 - 0.1, cz + 0.6), tuple(pc), 0.04, ACERO, J, lados=8)
    bl.tubo("plato_antena", tuple(pc), tuple(pc + nd * 0.4), 0.02, ACERO, J, lados=6)


def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return p0 * u ** 3 + p1 * 3 * u * u * t + p2 * 3 * u * t * t + p3 * t ** 3


def cuello_cabeza(raiz, c1, c2, cabeza, mira, r0=0.34, r1=0.26, n=15, esc_cab=1.3):
    """Cuello de serpiente blindado: manguitos de placa con una junta roja encendida entre cada uno y cables a lo
    largo; termina en una cabeza alargada con mandíbula, ojo rojo y tubos lanzamisiles encima."""
    T = col_torretas
    P = [Vector(v) for v in (raiz, c1, c2, cabeza)]
    pts = [bezier(*P, k / n) for k in range(n + 1)]
    d0 = (pts[1] - pts[0]).normalized()
    ey = Vector((0, 0, 1)).cross(d0).normalized()
    for k in range(n):
        a, b = pts[k], pts[k + 1]
        d = (b - a); L = d.length; d.normalize()
        r = r0 + (r1 - r0) * k / n
        ey = (ey - d * ey.dot(d)).normalized()          # marco transportado: el manguito no se tuerce
        ex = d; ez = ex.cross(ey)
        if ez.z < 0: ey, ez = -ey, -ez
        ob = bl.caja("manguito", (0, 0, 0), (L * 0.8, r * 2.0, r * 1.85), PLACA if k % 3 else PLACA_OX, T, bisel=0.04)
        ob.matrix_world = marco((a + b) / 2, ex, ey, ez)
        ob = bl.caja("lomo", (0, 0, 0), (L * 0.8, r * 1.4, r * 0.35), PLACA_OX, T, bisel=0.03)
        ob.matrix_world = marco((a + b) / 2 + ez * r * 0.95, ex, ey, ez)
        bl.tubo("junta", tuple(b - d * L * 0.12), tuple(b + d * L * 0.12), r * 0.72, JUNTA_C, T, lados=14)
        for e_ in (-1, 1):   # brida oscura a cada lado del hueco rojo
            bl.tubo("brida", tuple(b + d * L * (0.08 * e_)), tuple(b + d * L * (0.11 * e_)), r * 1.05, OSCURO, T, lados=14)
        if True:
            for sgn in (-1, 1):
                ob = bl.caja("franja", (0, 0, 0), (L * 0.5, 0.06, 0.1), FRANJA, T)
                ob.matrix_world = marco((a + b) / 2 + ey * sgn * r * 0.97 - ez * r * 0.2, ex, ey, ez)
    for j in range(3):
        bl.cable("cable_cuello", [tuple(pts[i] + Vector((0, 0, -0.25 - 0.06 * j)) + Vector((0, -0.1 * j, 0)))
                                  for i in range(0, n + 1, 2)], 0.035, GOMA, T, lados=6)
    # cabeza (se arma a escala 1 y después se agranda alrededor de su centro)
    antes = set(T.objects)
    m = Vector(mira).normalized()
    lado = m.cross(Vector((0, 0, 1))).normalized()
    arriba = lado.cross(m).normalized()
    c = Vector(cabeza) + m * 0.35
    def pieza(nombre, centro, med, mat, eje=m, bis=0.06):
        ob = bl.caja(nombre, (0, 0, 0), med, mat, T, bisel=bis)
        e = Vector(eje).normalized(); ey_ = arriba.cross(e).normalized(); ez_ = e.cross(ey_)
        ob.matrix_world = marco(centro, e, ey_, ez_)
        return ob
    pieza("craneo", c, (1.25, 0.62, 0.45), PLACA)
    pieza("hocico", c + m * 0.8 - arriba * 0.06, (0.62, 0.4, 0.26), PLACA_OX)
    pieza("nariz", c + m * 1.08 - arriba * 0.04, (0.12, 0.3, 0.2), OSCURO, bis=0.03)
    pieza("ceja", c + m * 0.2 + arriba * 0.24, (0.9, 0.66, 0.1), PLACA_OX, bis=0.03)
    # mandíbula abierta hacia abajo, con dientes de metal y la garganta roja
    mj = (m - arriba * 0.55).normalized()
    pieza("mandibula", c + m * 0.3 - arriba * 0.45, (0.85, 0.48, 0.16), PLACA, eje=mj, bis=0.04)
    pieza("garganta", c + m * 0.15 - arriba * 0.2, (0.8, 0.4, 0.2), JUNTA, bis=0.02)
    for k in range(4):
        for s in (-1, 1):
            q = c + m * (0.35 + 0.2 * k) + lado * s * 0.2
            bl.tubo("diente", tuple(q - arriba * 0.15), tuple(q - arriba * 0.32), 0.035, CROMO, T, lados=6, r2=0.005)
            q2 = c + mj * (0.4 + 0.18 * k) - arriba * 0.38 + lado * s * 0.18
            bl.tubo("diente_i", tuple(q2), tuple(q2 + arriba * 0.15), 0.03, CROMO, T, lados=6, r2=0.005)
    # ojo rojo al costado del cráneo (el que mira a la cámara)
    ojo = c + m * 0.45 + arriba * 0.08 + lado * 0.32
    bl.esfera("ojo_t", tuple(ojo), 0.12, OJO, T, seg=12)
    bl.tubo("ojo_aro", tuple(ojo - lado * 0.02), tuple(ojo + lado * 0.03), 0.12, OSCURO, T, lados=12)
    bl.luz("ojo_t_luz", "POINT", tuple(ojo + m * 0.3), (0, 0, 0), 25, ROJO, 0.05)
    # tubos lanzamisiles encima: tres cilindros largos con aros y la boca oscura con la punta roja
    for i in range(3):
        q = c + arriba * (0.36, 0.36, 0.56)[i] + lado * (-0.17, 0.17, 0.0)[i] - m * 0.1
        bl.tubo("tubo", tuple(q - m * 0.5), tuple(q + m * 0.75), 0.09, ACERO, T, lados=14)
        for k in range(3):
            bl.tubo("tubo_aro", tuple(q + m * (-0.3 + 0.35 * k)), tuple(q + m * (-0.25 + 0.35 * k)), 0.105, OSCURO, T, lados=14)
        bl.tubo("boca", tuple(q + m * 0.749), tuple(q + m * 0.76), 0.065, GOMA, T, lados=12)
        bl.tubo("misil", tuple(q + m * 0.6), tuple(q + m * 0.74), 0.055, PUNTA, T, lados=10, r2=0.01)
    pieza("soporte_tubos", c + arriba * 0.3 - m * 0.05, (0.8, 0.7, 0.1), OSCURO, bis=0.02)
    pieza("aleta", c - m * 0.45 + arriba * 0.3, (0.5, 0.08, 0.35), PLACA_OX, bis=0.02)
    E = Matrix.Translation(c) @ Matrix.Scale(esc_cab, 4) @ Matrix.Translation(-c)
    for ob in set(T.objects) - antes:
        ob.matrix_world = E @ ob.matrix_world


def plataformas():
    """Barandal detrás de SERA y losas del techo roto arriba en las esquinas, como en la referencia."""
    S = col_silo
    for x in [-6 + 0.9 * k for k in range(5)]:
        bl.tubo("poste", (x, 1.4, 0), (x, 1.4, 1.0), 0.03, OXIDO, S, lados=8)
    for z in (0.5, 1.0):
        bl.tubo("baranda", (-6.2, 1.4, z), (-2.4, 1.4, z), 0.025, OXIDO, S, lados=8)
    for s in (-1, 1):
        bl.caja("losa", (s * 6.2, 6.0, 7.4), (6.0, 6.0, 0.7), CONCRETO, S, rot=(0, s * 0.12, 0), bisel=0.05)
        for k in range(5):
            p = Vector((s * (3.4 + 0.5 * k), 4.0 + rnd.uniform(-1, 1), 7.05))
            bl.cable("varilla_t", [tuple(p), tuple(p + Vector((rnd.uniform(-0.2, 0.2), 0, -0.4))),
                                   tuple(p + Vector((rnd.uniform(-0.4, 0.4), 0, -0.9)))], 0.025, OXIDO, S, lados=5)


silo()
plataformas()
torso()
cuello_cabeza((JX - 1.9, JY - 0.3, 3.2), (-1.5, 6.2, 4.7), (-3.1, 5.8, 4.1), (-2.6, 5.5, 3.0), (-0.8, -0.55, -0.12))
cuello_cabeza((JX - 1.1, JY - 0.6, 1.6), (-0.6, 6.2, 0.1), (-1.9, 5.8, 0.5), (-1.3, 5.4, 1.2), (-0.8, -0.55, -0.05))
cuello_cabeza((JX + 1.9, JY - 0.3, 2.7), (4.7, 6.4, 3.7), (4.7, 5.8, 0.5), (3.4, 5.5, 0.6), (-0.55, -0.8, 0.0))

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.03, 0.045, 1)
bl.luz("tormenta", "SUN", (0, 0, 30), (math.radians(-35), math.radians(-35), 0), 2.2, (0.72, 0.8, 0.98), 0.3)
bl.luz("relleno", "AREA", (-3, -14, 7), (math.radians(65), 0, math.radians(-12)), 1500, (0.55, 0.65, 0.85), 10)
bl.luz("ojo_luz", "POINT", (JX, JY - 1.2, 4.4), (0, 0, 0), 60, ROJO, 0.3)
# relámpago detrás: borde frío fuerte desde arriba a los dos lados, y lámparas de emergencia cálidas abajo
bl.luz("rayo_izq", "AREA", (-4, 13, 9), (math.radians(-50), math.radians(-25), 0), 5000, (0.65, 0.78, 1.0), 4)
bl.luz("rayo_der", "AREA", (5, 13, 9), (math.radians(-50), math.radians(25), 0), 4000, (0.65, 0.78, 1.0), 4)
bl.luz("borde_calida", "AREA", (6, 11, 1), (math.radians(-85), math.radians(30), 0), 1500, (1.0, 0.5, 0.15), 4)
bl.luz("clave", "AREA", (-7, 2, 10), (math.radians(50), math.radians(-30), 0), 1500, (0.7, 0.8, 0.95), 6)
bl.camara((0, -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", 90)))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=float(os.environ.get("EXPO", "-0.2")),
                     look="AgX - Medium High Contrast")

bl.render(os.path.join(OUT, "escena.png"), transparente=True)
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
bl.capas(OUT, ["silo", "jefe", "torretas"],
         [("cuerpo.png", ["silo", "jefe"], ["torretas"]),
          ("torretas.png", ["torretas"], ["silo", "jefe"]),
          ("solo_jefe.png", ["jefe"], ["silo", "torretas"])])
print("listo", OUT)
