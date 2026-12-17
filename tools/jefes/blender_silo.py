#!/usr/bin/env python3
"""Silo-Hidra (o Centinela Búnker), jefe de la Base militar destruida (idea de Edwin, 17 dic), en sombreado tipo
cómic (técnica de tools/art3d/comic.py).

Arena: silo de misiles subterráneo, abierto a la tormenta. El torso del jefe está incrustado en el muro del fondo,
con la cúpula de radar como cabeza y un ojo rojo; tres cabezas-torreta con cuellos de manguera blindada (segmentos
con juntas rojas encendidas). Muros laterales del silo para el rebote, pasarela de rejilla con compuertas en el piso,
agua de la inundación abajo, cascadas por las grietas, lluvia y un relámpago.

Escala: 1 m = 40 px; cámara ortográfica de frente; pasarela (piso) en la fila 196.
Uso: python3 tools/jefes/blender_silo.py SALIDA_DIR [muestras]
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl, comic

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/silo"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 32
rnd = random.Random(3)
esc, F = comic.escena()
comic.CIELO_Z = (3.4, 4.9)
C = comic.clase

CIELO = C("cielo", "cielo"); NUBE = C("nube", alb=0.9); RAYO = C("rayo", "luz", 4.0); LLUVIA = C("lluvia", "luz", 1.0)
MURO = C("muro", sucio=0.55, alb=0.55); JUNTA = C("junta", "luz", 0.0); TUBERIA = C("tuberia", sucio=0.3, alb=0.6)
OXIDO = C("oxido", alb=0.6); CASCADA = C("cascada", alb=0.95); ESPUMA = C("espuma", "luz", 1.0)
AGUA = C("agua", sucio=0.6, alb=0.5); PASARELA = C("pasarela", alb=0.6); BARANDA = C("baranda", alb=0.6)
PELIGRO_AM = C("peligro_am", alb=0.9); PELIGRO_NEG = C("peligro_neg", "luz", 0.0); LAMPARA = C("lampara", "luz", 1.0)
BLINDAJE = C("blindaje", sucio=0.45, alb=0.7); BLINDAJE_OX = C("blindaje_oxido", sucio=0.3, alb=0.6)
MANGUERA = C("manguera", alb=0.45); BRILLO_ROJO = C("brillo_rojo", "luz", 1.0); OJO = C("ojo", "luz", 1.0)
HUECO = C("hueco", "luz", 0.0); RADAR = C("radar", sucio=0.5, alb=0.75); TORRETA = C("torreta", sucio=0.35, alb=0.7)
TUBO_MISIL = C("tubo_misil", alb=0.45); PUNTA = C("punta_misil", alb=0.8)


def caja(c, med, mat, rot=(0, 0, 0)): return bl.caja("p", c, med, mat, F, rot=rot)
def tubo(a, b, r, mat, lados=20, r2=None): return bl.tubo("t", a, b, r, mat, F, lados=lados, r2=r2)


def orientada(c, med, mat, eje_x, arriba=Vector((0, 0, 1))):
    """Caja cuyo eje x local apunta a eje_x."""
    ex = Vector(eje_x).normalized(); ey = arriba.cross(ex)
    if ey.length < 1e-4: ey = Vector((0, 1, 0)).cross(ex)
    ey.normalize(); ez = ex.cross(ey)
    ob = caja((0, 0, 0), med, mat)
    M = Matrix((ex, ey, ez)).transposed().to_4x4(); M.translation = Vector(c)
    ob.matrix_world = M
    return ob


# ---------------------------------------------------------------- tormenta
def cielo():
    caja((0, 90, 3), (200, 1, 40), CIELO)
    for cx, cz, w in ((-2.6, 4.55, 2.2), (2.2, 4.7, 2.6), (0.2, 4.95, 1.8), (-0.9, 4.15, 1.4)):
        for k in range(3):
            bl.esfera("nube", (cx + (k - 1) * w * 0.3, 80, cz + 0.08 * (k % 2)), w * 0.16, NUBE, F,
                      esc=(1.8, 0.6, 0.55 + 0.25 * (k % 2)))
    # relámpago en zigzag
    for x0, z0, pasos in ((2.9, 4.95, 7), (-3.0, 4.95, 5)):
        p = Vector((x0, 70, z0))
        for k in range(pasos):
            q = p + Vector((rnd.uniform(-0.25, 0.25), 0, -rnd.uniform(0.14, 0.24)))
            d = q - p
            orientada((p + q) / 2, (d.length + 0.02, 0.02, 0.035), RAYO, d)
            if k == 2:                                  # rama
                r = q + Vector((0.3, 0, -0.18)); dr = r - q
                orientada((q + r) / 2, (dr.length, 0.02, 0.03), RAYO, dr)
            p = q
    # lluvia: rayas diagonales de 1 píxel delante de todo
    for k in range(70):
        x = rnd.uniform(-4.2, 4.2); z = rnd.uniform(-0.3, 5.0)
        caja((x, 0.5, z), (0.025, 0.01, 0.3), LLUVIA, rot=(0, -0.35, 0))


# ---------------------------------------------------------------- el silo
def silo():
    # muro del fondo con el borde de arriba roto (filas 40 a 56)
    caja((0, 9, 1.2), (20, 1.0, 4.4), MURO)
    x = -5.0
    while x < 5.0:
        w = rnd.choice((0.4, 0.6, 0.8)); h = rnd.uniform(0.05, 0.55)
        caja((x + w / 2, 9, 3.4 + h / 2), (w, 1.0, h), MURO, rot=(0, rnd.uniform(-0.15, 0.15), 0))
        x += w
    for z in (0.6, 1.6, 2.6):
        caja((0, 8.48, z), (20, 0.02, 0.03), JUNTA)                    # juntas de los paneles de hormigón
    for x in [-4.0 + 1.6 * k for k in range(6)]:
        caja((x + 0.0125, 8.48, 1.4), (0.03, 0.02, 4.0), JUNTA)
    for z in (0.9, 1.05):                                               # tuberías horizontales
        tubo((-6, 8.3, z), (6, 8.3, z), 0.06, TUBERIA)
    for x in (-3.2, 2.4):
        caja((x, 8.35, 0.97), (0.1, 0.25, 0.25), OXIDO)                 # abrazaderas
    # muros laterales del silo (rebote): pilares de hormigón en los dos bordes, de arriba a abajo
    for s in (-1, 1):
        caja((s * 3.75, 2.5, 2.0), (0.6, 1.0, 6.0), MURO)
        caja((s * 3.42, 2.0, 2.0), (0.06, 0.06, 6.0), OXIDO)            # canto con óxido
        for z in (0.5, 1.1, 1.7, 2.3, 2.9, 3.5):                          # peldaños de servicio
            caja((s * 3.5, 1.95, z), (0.12, 0.05, 0.04), OXIDO)
    # balcón de servicio a la izquierda (plataforma)
    caja((-2.9, 2.2, 2.35), (1.2, 1.0, 0.12), PASARELA)
    for x in (-3.4, -2.9, -2.4):
        caja((x, 1.75, 2.62), (0.04, 0.04, 0.45), BARANDA)
    caja((-2.9, 1.75, 2.85), (1.2, 0.04, 0.05), BARANDA)
    # carteles de peligro y lámparas de emergencia en el muro
    for x, z in ((-1.9, 1.5), (3.0, 1.6)):
        caja((x, 8.45, z), (0.32, 0.02, 0.28), PELIGRO_AM)
        caja((x, 8.43, z - 0.02), (0.04, 0.02, 0.14), PELIGRO_NEG)
    for x in (-3.0, 2.9):
        caja((x, 8.4, 2.3), (0.2, 0.1, 0.1), LAMPARA)
    # cascadas que caen por las grietas
    for x, z0 in ((-2.2, 3.4), (2.0, 3.5), (3.25, 3.6)):
        for k, (dx, w) in enumerate(((0, 0.1), (0.08, 0.04), (-0.07, 0.03))):
            caja((x + dx, 8.0 - 0.02 * k, z0 / 2 - 0.2), (w, 0.04, z0 + 0.4), CASCADA)
        caja((x, 7.9, -0.05), (0.5, 0.1, 0.15), ESPUMA)
    # agua de la inundación (abajo, filas 206 a 224) y espuma
    caja((0, 3.0, -0.55), (20, 8.0, 0.5), AGUA)
    # pasarela de rejilla: viga del frente (filas 196 a 204) y baranda detrás
    caja((0, 0.4, -0.12), (20, 1.4, 0.24), PASARELA)
    for x in [-4.0 + 0.4 * k for k in range(21)]:
        caja((x + 0.2, -0.31, -0.12), (0.06, 0.02, 0.2), JUNTA)          # agujeros de la rejilla
    caja((0, 1.2, 0.95), (20, 0.05, 0.06), BARANDA)
    caja((0, 1.2, 0.5), (20, 0.04, 0.04), BARANDA)
    for x in [-4.0 + 0.8 * k for k in range(11)]:
        caja((x, 1.2, 0.48), (0.05, 0.05, 0.95), BARANDA)
    # compuertas del piso (cerradas): placas gruesas con rayas de peligro en el canto
    for s in (-1, 1):
        caja((0.4 + s * 0.62, 0.2, -0.05), (1.2, 1.0, 0.2), PASARELA)
        for k in range(6):
            caja((0.4 + s * 0.62 - 0.5 + 0.2 * k, -0.31, -0.05), (0.1, 0.02, 0.16),
                 PELIGRO_AM if k % 2 == 0 else PELIGRO_NEG, rot=(0, 0.6, 0))


# ---------------------------------------------------------------- el jefe
JX = 0.6                       # centro del torso


def torso():
    # pecho de placas de búnker
    for k, (z, w, h) in enumerate(((0.55, 2.4, 0.7), (1.3, 2.7, 0.75), (2.1, 2.9, 0.8), (2.85, 2.4, 0.6))):
        caja((JX, 6.6 - 0.15 * k, z), (w, 1.2, h - 0.06), BLINDAJE, rot=(0.08, 0, 0))
        caja((JX, 6.0 - 0.15 * k, z - h / 2 + 0.02), (w * 0.95, 0.02, 0.05), BRILLO_ROJO)       # brillo entre placas
    for s in (-1, 1):                                                     # hombreras inclinadas
        caja((JX + s * 1.55, 6.3, 2.6), (0.9, 1.1, 0.75), BLINDAJE_OX, rot=(0, s * 0.35, 0))
        caja((JX + s * 1.5, 6.1, 1.5), (0.6, 1.0, 1.1), BLINDAJE, rot=(0, s * -0.1, 0))
    # compuerta central del blindaje (cerrada en la fase 1) y remaches
    caja((JX, 5.85, 1.7), (0.8, 0.1, 1.1), BLINDAJE_OX)
    caja((JX, 5.8, 1.7), (0.03, 0.05, 1.05), HUECO)
    for dx in (-0.32, 0.32):
        for dz in (-0.42, 0.0, 0.42):
            bl.esfera("remache", (JX + dx, 5.8, 1.7 + dz), 0.035, BLINDAJE, F)
    # mangueras que salen del muro y del pecho
    for k in range(9):
        a = Vector((JX + rnd.uniform(-1.6, 1.6), 8.2, rnd.uniform(0.2, 3.2)))
        b = Vector((JX + rnd.uniform(-1.3, 1.3), 6.0, rnd.uniform(0.0, 3.0)))
        m = (a + b) / 2 + Vector((0, -0.6, -0.5))
        bl.cable("manguera", [tuple(a), tuple(m), tuple(b)], rnd.uniform(0.05, 0.09), MANGUERA, F)
    # cuello y cúpula de radar (cabeza) con el ojo rojo
    for k in range(3):
        tubo((JX, 6.2, 3.1 + 0.18 * k), (JX, 6.2, 3.25 + 0.18 * k), 0.38 - 0.05 * k, BLINDAJE if k % 2 else MANGUERA)
    cab = bl.esfera("cupula", (JX, 6.2, 3.95), 0.75, RADAR, F, esc=(1.25, 1.0, 0.62))
    for a in range(-3, 4):                                                # costillas de la cúpula
        orientada((JX + a * 0.26, 5.6, 4.05 + 0.25 - abs(a) * 0.06), (0.05, 0.05, 0.5), BLINDAJE,
                  Vector((math.sin(a * 0.3), 0, math.cos(a * 0.3))), arriba=Vector((0, -1, 0)))
    caja((JX - 0.45, 5.55, 4.3), (0.32, 0.05, 0.16), HUECO, rot=(0, 0.2, 0))        # paneles rotos de la cúpula
    caja((JX + 0.5, 5.6, 4.15), (0.22, 0.05, 0.14), HUECO, rot=(0, -0.3, 0))
    tubo((JX, 5.7, 3.68), (JX, 5.25, 3.68), 0.26, BLINDAJE)                         # cuenca del ojo
    tubo((JX, 5.25, 3.68), (JX, 5.2, 3.68), 0.2, HUECO)
    bl.esfera("ojo", (JX, 5.2, 3.68), 0.15, OJO, F)
    for s in (-1, 1):                                                     # antenas de radar a los lados
        tubo((JX + s * 0.85, 6.2, 3.9), (JX + s * 1.25, 6.2, 4.15), 0.03, BLINDAJE)
        orientada((JX + s * 1.35, 6.2, 4.2), (0.06, 0.45, 0.4), RADAR, Vector((s, 0, 0.3)))


def torreta(raiz, cabeza, control, mira):
    """Cuello de segmentos blindados con juntas rojas encendidas, y cabeza lanzamisiles que mira hacia `mira`."""
    p0, p1, p2 = Vector(raiz), Vector(control), Vector(cabeza)
    n = 11
    prev = p0
    for k in range(1, n + 1):
        t = k / n
        p = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
        d = p - prev
        c = (p + prev) / 2
        orientada(c, (d.length * 0.78, 0.36, 0.36), TORRETA if k % 3 else BLINDAJE_OX, d)
        orientada(prev, (0.07, 0.3, 0.3), BRILLO_ROJO, d)                            # junta encendida
        bl.cable("m", [tuple(prev + Vector((0, -0.05, 0.22))), tuple(c + Vector((0, -0.1, 0.3))),
                       tuple(p + Vector((0, -0.05, 0.22)))], 0.035, MANGUERA, F)
        prev = p
    m = Vector(mira).normalized()
    orientada(p2 + m * 0.2, (0.85, 0.5, 0.42), TORRETA, m)                             # cráneo
    orientada(p2 + m * 0.35 + Vector((0, 0, -0.3)), (0.7, 0.42, 0.16), BLINDAJE_OX, m + Vector((0, 0, -0.25)))   # mandíbula
    for k in range(3):                                                                  # tubos lanzamisiles
        q = p2 + Vector((0, -0.1 + 0.12 * (k - 1), 0.3 + 0.02 * k))
        tubo(q - m * 0.25, q + m * 0.55, 0.07, TUBO_MISIL)
        tubo(q + m * 0.55, q + m * 0.6, 0.05, PUNTA)
    bl.esfera("ojo_t", tuple(p2 + m * 0.6 + Vector((0, -0.15, -0.05))), 0.06, OJO, F)


cielo(); silo(); torso()
torreta((JX - 1.2, 6.0, 2.7), (-2.0, 2.6, 3.35), (-0.6, 3.6, 4.6), (-1, -0.15, -0.1))
torreta((JX - 1.0, 6.0, 1.3), (-1.4, 2.4, 1.15), (-1.2, 4.0, 2.4), (-1, -0.2, -0.35))
torreta((JX + 1.4, 6.0, 1.9), (2.75, 2.4, 1.45), (3.0, 4.6, 3.2), (-0.9, -0.3, -0.2))

# luces del pase de luz: relámpago de arriba a la izquierda, rojo del ojo y de las juntas
comic.sol((0.9, 0.7, -1.3), 2.0, 0.1)
bl.luz("ojo_luz", "POINT", (JX, 4.6, 3.5), (0, 0, 0), 60, (1, 1, 1), tam=0.2)
bl.luz("relleno", "AREA", (0, -6, 1.0), (math.radians(80), 0, 0), 150, (1, 1, 1), tam=8)
comic.camara_orto(2.1)
comic.render_pasadas(OUT, MUESTRAS)
print("listo", OUT)
