#!/usr/bin/env python3
"""Enemigos del nivel 1, centro comercial (propuesta aprobada por Edwin el 17 dic 14:33), para la imagen fija.

Cinco enemigos de los invasores, que todavía no saben que SERA existe y limpian el centro comercial buscando
aparatos con inteligencia. Todos llevan el rojo de los invasores (SERA es cian):
  rastreador  dron explorador de caparazón oscuro, un ojo rojo grande y antenas; barre el piso con un haz
  roedor      bicho alienígena chico de seis patas con el abdomen rojo encendido, mordiendo un cable de cobre
  maniqui     maniquí común de tienda (sin visor) con un parásito invasor en la espalda y tentáculos al cuello
  vaina       torreta orgánica pegada a la pared: una vaina de pétalos duros abierta, con la boca roja
  soldado     el primer invasor armado: blindaje oscuro, visor rojo, cresta hacia atrás y un rifle

Escala del juego: 40 píxeles por metro (SERA mide 1,8 m = 72 px). Cada enemigo se renderiza solo, de costado,
con cámara ortográfica a 4 veces (160 px por metro) y fondo transparente; enemigos_hoja.py lo pasa a sprite.
Uso: python3 tools/enemigos/blender_nivel1.py SALIDA_DIR [muestras]
"""
import sys, os, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl, androide

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/enemigos"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
os.makedirs(OUT, exist_ok=True)
ROJO = (1.0, 0.08, 0.05)
R = math.radians

esc = bl.nueva_escena()
bl.CAJA_APLICA = True

# ---------------------------------------------------------------- materiales de los invasores
CARAPAZA = bl.mat_placa("carapaza", (0.2, 0.19, 0.24), desgaste=0.25, sucio=0.3, tinte_sucio=(0.03, 0.02, 0.04),
                        escala=0.25, paneles=0.5)
CARAP_CLARA = bl.mat_placa("carap_clara", (0.3, 0.27, 0.33), desgaste=0.3, sucio=0.4, tinte_sucio=(0.05, 0.04, 0.06),
                           escala=0.2, paneles=0.0)
UNION = bl.mat_simple("union", (0.035, 0.03, 0.04), rough=0.35, metal=0.5)
OJO = bl.mat_simple("ojo", (0.05, 0.0, 0.0), rough=0.05, emis=ROJO, fuerza=3.0)
OJO_SUAVE = bl.mat_simple("ojo_suave", (0.08, 0.0, 0.0), rough=0.2, emis=ROJO, fuerza=1.2)
CARNE = bl.mat_musculo("carne", (1.0, 0.06, 0.08), fuerza=1.6, oscuro=(0.09, 0.02, 0.05), escala=0.6, cantidad=0.6)
CARNE_OSC = bl.mat_musculo("carne_osc", (0.8, 0.05, 0.08), fuerza=0.5, oscuro=(0.06, 0.025, 0.05), escala=0.4, cantidad=0.25)
COBRE = bl.mat_simple("cobre", (0.75, 0.38, 0.16), rough=0.3, metal=1.0)
FUNDA = bl.mat_simple("funda", (0.04, 0.04, 0.045), rough=0.6)
DIENTE = bl.mat_simple("diente", (0.75, 0.7, 0.6), rough=0.4)


def esf(col, c, r, mat, esc=(1, 1, 1), rot=(0, 0, 0)):
    return bl.esfera("e", c, r, mat, col, esc=esc, rot=rot)


# ---------------------------------------------------------------- 1. rastreador (mira a la derecha: +x)
def rastreador():
    c = bl.coleccion("rastreador")
    z = 0.0
    esf(c, (0, 0, z), 0.22, CARAPAZA, esc=(1.55, 1.0, 0.72))                 # casco
    esf(c, (-0.05, 0, z - 0.06), 0.2, UNION, esc=(1.35, 0.9, 0.6))          # vientre
    esf(c, (0.02, 0, z + 0.1), 0.13, CARAP_CLARA, esc=(1.7, 0.7, 0.45))      # lomo
    bl.tubo("aro", (0.27, 0, z - 0.01), (0.33, 0, z - 0.01), 0.105, UNION, c, lados=24)   # aro del ojo
    esf(c, (0.33, 0, z - 0.01), 0.085, OJO)                                  # ojo
    for s in (-1, 1):   # aletas traseras y antenas
        bl.tubo("aleta", (-0.25, 0.05 * s, z + 0.05), (-0.42, 0.1 * s, z + 0.16), 0.03, CARAPAZA, c, r2=0.004)
        bl.tubo("antena", (0.12, 0.06 * s, z + 0.12), (0.02, 0.09 * s, z + 0.3), 0.008, UNION, c, r2=0.002)
        esf(c, (0.02, 0.09 * s, z + 0.3), 0.014, OJO_SUAVE)
    # emisor del haz bajo la nariz
    bl.tubo("emisor", (0.17, 0, z - 0.13), (0.2, 0, z - 0.2), 0.045, UNION, c, r2=0.03)
    esf(c, (0.205, 0, z - 0.205), 0.028, OJO)
    # tres patas colgantes de tentáculo
    for k, (x, y) in enumerate(((-0.12, 0.05), (-0.02, -0.06), (0.08, 0.04))):
        pts = [(x, y, z - 0.12), (x - 0.04, y, z - 0.22), (x - 0.1, y, z - 0.3), (x - 0.08, y, z - 0.38)]
        bl.cable("pata", pts, 0.012, CARNE_OSC, c)
        esf(c, pts[-1], 0.016, CARAPAZA)
    return c, (0.0, -0.06), 1.0                                             # centro x, z y ancho de cámara


# ---------------------------------------------------------------- 2. roedor de cables (mira a la derecha)
def roedor():
    c = bl.coleccion("roedor")
    z = 0.1
    esf(c, (-0.13, 0, z + 0.02), 0.12, CARNE, esc=(1.35, 0.95, 0.85))       # abdomen encendido
    for k in range(3):   # placas del lomo sobre el abdomen
        esf(c, (-0.2 + k * 0.07, 0, z + 0.08), 0.07, CARAPAZA, esc=(0.8, 1.2, 0.5), rot=(0, R(-15), 0))
    esf(c, (0.02, 0, z + 0.03), 0.075, CARAPAZA, esc=(1.2, 1.0, 0.85))      # tórax
    esf(c, (0.13, 0, z + 0.02), 0.06, CARAPAZA, esc=(1.25, 0.95, 0.8))      # cabeza
    for s in (-1, 1):
        esf(c, (0.17, 0.035 * s, z + 0.045), 0.016, OJO)                     # ojitos
        # mandíbulas que muerden el cable
        bl.cable("mand", [(0.16, 0.03 * s, z - 0.01), (0.22, 0.04 * s, z - 0.03), (0.25, 0.012 * s, z - 0.06)], 0.011,
                 UNION, c)
        for k, x in enumerate((0.06, 0.0, -0.06)):   # seis patas
            pts = [(x, 0.05 * s, z), (x + 0.02 * (1 - k), 0.12 * s, z + 0.06), (x + 0.05 * (1 - k) - 0.02, 0.15 * s, z - 0.1)]
            bl.cable("pata", pts, 0.011, CARAPAZA, c)
        bl.tubo("espina", (-0.1, 0.03 * s, z + 0.11), (-0.16, 0.05 * s, z + 0.17), 0.012, CARAPAZA, c, r2=0.002)
    # cola corta y el cable de cobre que va comiendo
    bl.cable("cola", [(-0.27, 0, z), (-0.34, 0, z - 0.02), (-0.38, 0, z - 0.07)], 0.015, CARAPAZA, c)
    bl.cable("cable", [(0.08, -0.06, z - 0.12), (0.24, -0.01, z - 0.07), (0.38, 0.02, z - 0.1)], 0.016, FUNDA, c)
    for k in range(3):
        bl.tubo("cobre", (0.25 + 0.01 * k, 0.0, z - 0.065 + 0.008 * k), (0.33 + 0.02 * k, 0.04 * (k - 1), z - 0.03 + 0.02 * k),
                0.005, COBRE, c)
    return c, (0.0, 0.08), 0.8


# ---------------------------------------------------------------- 3. maniquí poseído (de perfil, mira a la derecha)
def maniqui():
    c = bl.coleccion("maniqui")
    pose = {"cabeza": (38, 14, 0),       # cabeza caída hacia adelante y de lado
            "hombro_I": (0.15, -0.75, -0.65), "codo_I": (0.05, -1.0, -0.15),
            "hombro_D": (-0.12, -0.5, -0.85), "codo_D": (-0.05, -1.0, -0.4),
            "cadera_I": (0.12, -0.25, -1), "rodilla_I": (0.05, 0.05, -1),
            "cadera_D": (-0.12, 0.15, -1), "rodilla_D": (-0.05, 0.25, -1), "mano_I": 0.3, "mano_D": 0.5}
    a = androide.Androide(c, c, nombre="maniq", estilo="maniqui", placa=(0.8, 0.79, 0.76), desgaste=0.3, sucio=0.45,
                          musculo=(0.6, 0.06, 0.1), fuerza_musculo=0.6, pose=pose)
    a.armar()
    # el parásito: una masa en la espalda, con un ojo y tentáculos al cuello, al pecho y al brazo
    p = Vector((0, 0.16, 1.36))
    partes = [esf(c, p, 0.16, CARNE, esc=(1.1, 0.8, 1.15)),
              esf(c, p + Vector((0.07, 0.05, 0.12)), 0.1, CARNE_OSC),
              esf(c, p + Vector((-0.08, 0.04, -0.1)), 0.11, CARNE_OSC),
              esf(c, p + Vector((0, 0.06, 0.2)), 0.06, CARAPAZA, esc=(1.4, 1, 0.8)),
              esf(c, p + Vector((0.0, 0.13, 0.04)), 0.045, OJO)]
    tent = [[p + Vector((0.08, -0.05, 0.12)), (0.12, -0.02, 1.56), (0.08, -0.1, 1.55), (-0.02, -0.11, 1.52)],
            [p + Vector((-0.08, -0.05, 0.12)), (-0.13, -0.03, 1.56), (-0.1, -0.12, 1.5), (0.0, -0.13, 1.45)],
            [p + Vector((0.1, -0.1, -0.02)), (0.22, -0.05, 1.42), (0.26, -0.12, 1.28), (0.27, -0.25, 1.15)],
            [p + Vector((-0.05, -0.08, -0.15)), (-0.12, -0.12, 1.2), (-0.05, -0.15, 1.1)],
            [p + Vector((0.0, 0.0, 0.18)), (0.0, -0.02, 1.68), (0.01, 0.06, 1.74)]]
    for t in tent:
        partes.append(bl.cable("tent", [tuple(q) for q in t], 0.018, CARNE_OSC, c))
    a.objs += partes
    a.colocar(0.93, 0, 0, 100)
    return c, (0.05, 0.86), 1.9


# ---------------------------------------------------------------- 4. vaina centinela (pegada a la pared izquierda)
def vaina():
    c = bl.coleccion("vaina")
    # raíces aplastadas contra la pared (plano x = -0.3)
    for k, (dy, dz) in enumerate(((0.0, 0.35), (0.0, -0.35), (0.0, 0.18), (0.0, -0.2), (0.0, 0.02))):
        bl.cable("raiz", [(-0.3, 0.02, 0.0), (-0.3, 0.02, dz * 0.6), (-0.31, 0.03, dz)], 0.03 - 0.003 * k, CARNE_OSC, c)
    esf(c, (-0.24, 0, 0), 0.16, CARNE_OSC, esc=(0.6, 1.0, 1.2))               # base pegada
    esf(c, (-0.1, 0, 0), 0.17, CARAPAZA, esc=(1.1, 1.0, 1.0))                 # cuerpo de la vaina
    esf(c, (0.06, 0, 0), 0.11, OJO_SUAVE, esc=(0.7, 1.0, 1.0))                 # boca roja encendida
    esf(c, (0.075, 0, 0), 0.055, OJO)
    for k in range(7):   # pétalos duros abiertos hacia la derecha
        a = R(-90 + 30 * k)
        dz, dy = math.cos(a), math.sin(a)
        base = Vector((0.0, 0.1 * dy, 0.12 * dz))
        punta = Vector((0.2, 0.2 * dy, 0.26 * dz))
        bl.tubo("petalo", base, punta, 0.06, CARAPAZA, c, r2=0.012)
        bl.tubo("diente", base * 0.6 + Vector((0.07, 0, 0)), base * 0.4 + Vector((0.14, 0, 0)), 0.014, DIENTE, c, r2=0.002)
    for k in range(3):   # esporas recién escupidas
        a = R(-25 + 25 * k)
        esf(c, (0.36 + 0.1 * k, 0, 0.32 * math.sin(a) * (1 + 0.4 * k)), 0.05, OJO_SUAVE)
    return c, (0.08, 0.0), 1.0


# ---------------------------------------------------------------- 5. soldado de asalto (apunta a la derecha)
def soldado():
    c = bl.coleccion("soldado")
    pose = {"cabeza": (-6, 0, 0),
            "hombro_I": (0.08, -0.75, -0.65), "codo_I": (-0.3, -0.95, 0.05),
            "hombro_D": (-0.2, -0.3, -1), "codo_D": (0.05, -0.95, 0.15),
            "cadera_I": (0.12, -0.2, -1), "rodilla_I": (0.05, 0.15, -1),
            "cadera_D": (-0.12, 0.2, -1), "rodilla_D": (-0.05, 0.3, -1), "mano_I": 0.75, "mano_D": 0.75}
    a = androide.Androide(c, c, nombre="sold", estilo="maniqui", placa=(0.2, 0.19, 0.24), union=(0.03, 0.025, 0.035),
                          desgaste=0.35, sucio=0.4, visor=ROJO, visor_fuerza=3.0, tinte_sucio=(0.03, 0.02, 0.04),
                          pose=pose)
    a.armar()
    # blindaje: pecho, mochila, hombreras, muslos y espinilleras, todo apoyado sobre el cuerpo
    def punto(base, d, largo):
        return base + Vector(d).normalized() * largo
    blind = [esf(c, (0, -0.05, 1.27), 0.19, CARAPAZA, esc=(1.12, 0.78, 1.05)),
             esf(c, (0, 0.1, 1.27), 0.16, CARAPAZA, esc=(1.0, 0.7, 1.0)),
             esf(c, (0, 0.17, 1.3), 0.09, UNION, esc=(0.8, 0.6, 1.3)),
             esf(c, (0, -0.02, 1.0), 0.15, CARAPAZA, esc=(1.1, 0.85, 0.6))]
    for sg, l in ((1, "I"), (-1, "D")):
        h = Vector((0.205 * sg, 0, 1.415))
        blind.append(esf(c, h + Vector((0.03 * sg, 0, 0.03)), 0.1, CARAPAZA, esc=(1.2, 1.15, 0.85)))
        cad = Vector((0.095 * sg, 0, 0.9))
        rod = punto(cad, pose["cadera_" + l], 0.43); tob = punto(rod, pose["rodilla_" + l], 0.41)
        blind.append(esf(c, (cad + rod) / 2 + Vector((0, -0.02, 0)), 0.1, CARAPAZA, esc=(1.0, 1.0, 2.0)))
        blind.append(esf(c, (rod + tob) / 2 + Vector((0, -0.03, 0.03)), 0.075, CARAPAZA, esc=(1.0, 1.0, 2.4)))
        blind.append(esf(c, tob + Vector((0, -0.04, -0.03)), 0.07, UNION, esc=(1.0, 1.7, 0.7)))
    a.objs += blind
    # casco: cáscara sobre la nuca y una cresta que sale hacia atrás, pegadas a la cabeza (cabeza en z 1.66)
    partes = [esf(c, (0, 0.015, 1.69), 0.118, CARAPAZA, esc=(0.86, 1.08, 0.92)),
              esf(c, (0, 0.1, 1.72), 0.08, CARAPAZA, esc=(0.6, 1.9, 0.75), rot=(R(-22), 0, 0))]
    # rifle: pasa por las dos manos (muñeca = hombro + brazo 0.29 + antebrazo 0.26)
    def mun(s, l):
        h = Vector((0.205 * s, 0, 1.415))
        return h + Vector(pose["hombro_" + l]).normalized() * 0.29 + Vector(pose["codo_" + l]).normalized() * 0.26
    mi, md = mun(1, "I"), mun(-1, "D")
    ya, yb = min(mi.y, md.y), max(mi.y, md.y)
    zr = (mi.z + md.z) / 2 + 0.03
    partes += [bl.caja("rifle", (0.0, (ya + yb) / 2, zr), (0.06, (yb - ya) + 0.5, 0.1), CARAPAZA, c),
               bl.caja("culata", (0.0, yb + 0.22, zr - 0.02), (0.05, 0.2, 0.12), UNION, c),
               bl.caja("cargador", (0.0, (ya + yb) / 2 + 0.06, zr - 0.08), (0.045, 0.07, 0.1), UNION, c),
               bl.caja("celda", (0.04, (ya + yb) / 2 - 0.04, zr), (0.03, 0.14, 0.05), OJO_SUAVE, c),
               bl.tubo("canon", (0.0, ya - 0.15, zr + 0.01), (0.0, ya - 0.42, zr + 0.01), 0.024, UNION, c),
               esf(c, (0.0, ya - 0.425, zr + 0.01), 0.018, OJO)]
    a.objs += partes
    a.colocar(1.1, 0, 0, 90)
    return c, (0.25, 1.02), 2.2


ENEMIGOS = [("rastreador", rastreador), ("roedor", roedor), ("maniqui", maniqui), ("vaina", vaina),
            ("soldado", soldado)]
datos = {}
for nom, f in ENEMIGOS:
    col, cen, ancho = f()
    datos[nom] = (cen, ancho)

w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.011, 0.013, 1)
bl.luz("clave", "AREA", (-3, -5, 6), (R(50), 0, R(-30)), 900, (1.0, 0.96, 0.9), 3)
bl.luz("arriba", "SUN", (0, 0, 10), (R(-15), R(-10), 0), 1.4, (1.0, 0.97, 0.92), 0.05)
bl.luz("contra", "AREA", (3, 2.2, 3.2), (R(-55), 0, R(125)), 700, (0.75, 0.85, 1.0), 1.5)

cam = bl.camara((0, -10, 1), (R(90), 0, 0), 50)
cam.data.type = "ORTHO"
bl.configurar_render(MUESTRAS, 64, 64, exposicion=-0.1, look="AgX - Medium High Contrast")
lc = esc.view_layers[0].layer_collection.children
for nom, _ in ENEMIGOS:
    for otro, _ in ENEMIGOS:
        lc[otro].exclude = otro != nom
    (cx, cz), ancho = datos[nom]
    cam.data.ortho_scale = ancho
    esc.render.resolution_x = esc.render.resolution_y = int(round(ancho * 160))
    cam.matrix_world = Matrix.LocRotScale(Vector((cx, -10, cz)), Euler((R(90), 0, 0)), Vector((1, 1, 1)))
    bl.render(os.path.join(OUT, nom + ".png"), transparente=True)
print("listo", OUT)
