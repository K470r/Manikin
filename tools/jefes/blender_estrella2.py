#!/usr/bin/env python3
"""La Estrella del Escaparate, tercera versión (dirección de arte de la referencia de Edwin, 17 dic): el maniquí
estrella poseído es un androide gigante de placas blancas gastadas, con la musculatura de cables brillando en rojo
entre las placas, pistones a la vista, un visor rojo en la cara (pedido de Edwin, sin la gabardina) y un cable que chispea en el piso. El centro comercial está
abandonado: piso sucio con escombros y maleza, locales cerrados, entrepiso con baranda y pendones rotos, escalera
mecánica, luz dura que baja de las claraboyas y polvo en el aire.

Escala: 1 m = 40 píxeles de la Genesis. Cámara 90 mm a 20 m: ve 8 x 5,6 m; el piso queda en la fila 196.

Uso: python3 tools/jefes/blender_estrella2.py SALIDA_DIR [muestras] [escala]
Deja escena.png (todo) y las capas para la Genesis: fondo.png (plano A), cuerpo.png (plano B) y brazos.png (sprites).
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl, androide

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe4"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(11)
ROJO = (1.0, 0.04, 0.05)          # la posesión
ALTO_JEFE = 4.6                   # metros (184 píxeles)

esc = bl.nueva_escena()
col_jefe = bl.coleccion("jefe")
col_brazos = bl.coleccion("brazos")
col_fondo = bl.coleccion("fondo")
col_aire = bl.coleccion("aire")

# ---------------------------------------------------------------- materiales del lugar
def mat_piso():
    m, n, l, b = bl.nodos("piso")
    tc = n.new("ShaderNodeTexCoord")
    ch = n.new("ShaderNodeTexBrick"); ch.offset = 0.0
    ch.inputs["Scale"].default_value = 1.0
    ch.inputs["Color1"].default_value = (0.2, 0.195, 0.185, 1); ch.inputs["Color2"].default_value = (0.16, 0.155, 0.15, 1)
    ch.inputs["Mortar"].default_value = (0.05, 0.05, 0.05, 1); ch.inputs["Mortar Size"].default_value = 0.01
    ch.inputs["Brick Width"].default_value = 0.8; ch.inputs["Row Height"].default_value = 0.8
    l.new(tc.outputs["Object"], ch.inputs["Vector"])
    su = bl.ruido(n, 0.8, 8, tc.outputs["Object"], l, 0.6)
    mancha = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.45, 0.7)
    l.new(su.outputs["Fac"], mancha.inputs["Fac"])
    col = bl.mezcla(n, l, ch.outputs["Color"], (0.09, 0.08, 0.06), mancha.outputs["Color"])
    l.new(col.outputs["Result"], b.inputs["Base Color"])
    # charcos: lisos y brillantes donde el ruido es bajo
    ch2 = bl.ruido(n, 0.35, 4, tc.outputs["Object"], l)
    charco = bl.rampa(n, (0.08, 0.08, 0.08), (0.75, 0.75, 0.75), 0.36, 0.4)
    l.new(ch2.outputs["Fac"], charco.inputs["Fac"])
    l.new(charco.outputs["Color"], b.inputs["Roughness"])
    return m


def mat_concreto(nombre, color=(0.42, 0.41, 0.39)):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 1.2, 8, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, tuple(x * 0.35 for x in color), color, 0.3, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    # chorreado de humedad: ruido estirado hacia abajo
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6, 6, 0.6)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    ch = bl.ruido(n, 2.0, 4, mp.outputs["Vector"], l)
    cr = bl.rampa(n, (1, 1, 1), (0.45, 0.43, 0.4), 0.45, 0.65)
    l.new(ch.outputs["Fac"], cr.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], cr.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


PISO = mat_piso()
CONCRETO = mat_concreto("concreto")
CONCRETO_CLARO = mat_concreto("concreto_claro", (0.55, 0.54, 0.52))
METAL = bl.mat_simple("metal", (0.25, 0.25, 0.26), rough=0.45, metal=0.9)
METAL_OSC = bl.mat_simple("metal_osc", (0.06, 0.06, 0.065), rough=0.5, metal=0.7)
OXIDO = bl.mat_simple("oxido", (0.22, 0.12, 0.07), rough=0.8, metal=0.3)
VIDRIO = bl.mat_simple("vidrio", (0.7, 0.78, 0.78), rough=0.05, trans=1.0, ior=1.5)
VIDRIO_SUCIO = bl.mat_simple("vidrio_sucio", (0.5, 0.55, 0.55), rough=0.3, trans=0.7, ior=1.5)
OSCURO = bl.mat_simple("oscuro", (0.015, 0.015, 0.017), rough=0.9)
HOJA = bl.mat_simple("hoja", (0.12, 0.2, 0.06), rough=0.7)
PAPEL = bl.mat_simple("papel", (0.5, 0.48, 0.42), rough=0.9)
GOMA = bl.mat_simple("goma_cable", (0.02, 0.02, 0.02), rough=0.5)
CHISPA = bl.mat_simple("chispa", (1, 0.8, 0.5), emis=(1.0, 0.75, 0.4), fuerza=60)
RAYO = bl.mat_simple("rayo", (0.6, 0.7, 1), emis=(0.6, 0.75, 1.0), fuerza=40)
NEON_MUERTO = bl.mat_simple("neon_muerto", (0.55, 0.5, 0.52), rough=0.3)
PENDON = [bl.mat_tela("pendon%d" % i, c, sucio=0.8, rotos=0.6) for i, c in
          enumerate(((0.45, 0.12, 0.1), (0.4, 0.38, 0.3), (0.15, 0.2, 0.3)))]


# ---------------------------------------------------------------- el centro comercial abandonado
def lugar():
    F = col_fondo
    bl.caja("piso", (0, 3, -0.05), (40, 30, 0.1), PISO, F)
    bl.caja("pared_fondo", (0, 9.6, 4), (40, 0.3, 10), CONCRETO, F)
    # locales de la planta baja: frentes oscuros con cortinas metálicas a medio bajar y vidrios rotos
    for i, x in enumerate((-9, -5.4, -1.8, 1.8, 5.4, 9)):
        bl.caja("columna", (x - 1.8, 7.8, 2.1), (0.5, 0.5, 4.2), CONCRETO_CLARO, F, bisel=0.02)
        bl.caja("interior", (x, 9.3, 1.6), (3.1, 0.2, 3.2), OSCURO, F)
        bl.caja("dintel", (x, 7.8, 3.6), (3.2, 0.4, 0.8), CONCRETO, F)
        baja = [1.2, 2.4, 0.4, 3.0, 1.7, 2.0][i]       # cuánto bajó la cortina
        for k in range(int(baja / 0.09)):
            z = 3.2 - k * 0.09
            bl.caja("lama", (x, 7.95, z), (3.0, 0.04, 0.08), [METAL, OXIDO][(k + i) % 7 == 0], F,
                    rot=(0, rnd.uniform(-0.01, 0.01), 0))
        if i % 2:
            for k in range(3):
                bl.caja("vidrio", (x - 1 + k * 0.9, 7.6, 0.7 + rnd.uniform(-0.2, 0.3)),
                        (0.8, 0.02, rnd.uniform(0.6, 1.3)), VIDRIO_SUCIO, F, rot=(0, rnd.uniform(-0.15, 0.15), 0))
    # entrepiso: losa, borde, baranda con vidrios (algunos rotos) y pasamanos
    bl.caja("losa", (0, 6.6, 4.45), (40, 3.0, 0.5), CONCRETO_CLARO, F)
    bl.caja("borde", (0, 5.08, 4.35), (40, 0.12, 0.7), CONCRETO, F)
    for k in range(-10, 11):
        x = k * 0.9
        bl.tubo("poste", (x, 5.2, 4.7), (x, 5.2, 5.75), 0.025, METAL, F)
        if rnd.random() > 0.35:
            bl.caja("panel", (x + 0.45, 5.2, 5.2), (0.84, 0.015, 0.85), VIDRIO_SUCIO, F, rot=(rnd.uniform(-0.05, 0.05), 0, 0))
    bl.tubo("pasamanos", (-18, 5.2, 5.78), (18, 5.2, 5.78), 0.035, METAL, F)
    # pendones rotos colgando de la baranda
    for x, h, mi in ((-3.3, 2.2, 0), (2.6, 1.7, 1), (5.8, 2.6, 2)):
        cuerpo = bl.caja("pendon", (x, 5.02, 5.6 - h / 2), (0.9, 0.01, h), PENDON[mi], F,
                         rot=(rnd.uniform(-0.08, 0.08), rnd.uniform(-0.1, 0.1), rnd.uniform(-0.15, 0.15)))
        md = cuerpo.modifiers.new("sub", "SUBSURF"); md.levels = 4; md.subdivision_type = "SIMPLE"
        tx = bpy.data.textures.new("pliegue", "CLOUDS"); tx.noise_scale = 0.35
        md2 = cuerpo.modifiers.new("pliegue", "DISPLACE"); md2.texture = tx; md2.strength = 0.08; md2.direction = "X"
    # escalera mecánica detenida: sube de izquierda a derecha detrás del jefe
    a, b = Vector((-8.5, 4.3, 0.0)), Vector((-2.6, 4.3, 4.2))
    d = b - a; L = d.length; ang = math.atan2(d.z, d.x)
    cen = (a + b) / 2
    bl.caja("escalera", tuple(cen + Vector((0, 0, -0.35))), (L, 1.3, 0.3), METAL_OSC, F, rot=(0, -ang, 0))
    for k in range(int(L / 0.42)):
        p = a + d * (k / (L / 0.42))
        bl.caja("peldano", tuple(p + Vector((0, 0, 0.04))), (0.42, 1.0, 0.04), METAL, F)
    for s in (-1, 1):
        bl.caja("lado", tuple(cen + Vector((0, s * 0.62, 0.45))), (L, 0.02, 0.8), VIDRIO_SUCIO, F, rot=(0, -ang, 0))
        bl.caja("pasamanos_e", tuple(cen + Vector((0, s * 0.62, 0.88))), (L, 0.09, 0.07), METAL_OSC, F, rot=(0, -ang, 0), bisel=0.02)
    # letrero viejo de la tienda estrella, colgando torcido de una sola cadena
    piv = Vector((3.4, 5.3, 4.05))
    M = Matrix.Translation(piv) @ Euler((0.05, 0.1, -0.32)).to_matrix().to_4x4()
    partes = [bl.caja("marco", (0, 0, -0.32), (2.0, 0.12, 0.5), METAL, F, bisel=0.02),
              bl.caja("cara", (0, -0.065, -0.32), (1.9, 0.01, 0.42), OSCURO, F)]
    bpy.ops.object.text_add(location=(0, -0.08, -0.43), rotation=(math.pi / 2, 0, 0))
    tx = bpy.context.active_object
    tx.data.body = "ESTRELLA"; tx.data.size = 0.3; tx.data.align_x = "CENTER"; tx.data.extrude = 0.01
    tx.data.materials.append(NEON_MUERTO)
    for cc in tx.users_collection: cc.objects.unlink(tx)
    F.objects.link(tx); partes.append(tx)
    bl.actualizar()
    for o in partes: o.matrix_world = M @ o.matrix_world
    for k in range(5):
        bl.esfera("eslabon", (piv.x + 0.85 + 0.02 * k, piv.y, piv.z + 0.05 + k * 0.08), 0.03, METAL, F, esc=(1, 0.5, 1.4))
    # escombros: trozos de concreto, tablas, papeles, vidrios y maleza
    for k in range(70):
        x = rnd.uniform(-5, 5); y = rnd.uniform(-1.5, 7.0)
        if abs(x) < 1.3 and -0.8 < y < 0.8: continue   # deja libres los pies del jefe
        tipo = rnd.random()
        if tipo < 0.35:
            t = rnd.uniform(0.05, 0.22)
            bl.caja("trozo", (x, y, t / 3), (t, t * rnd.uniform(0.6, 1.2), t * 0.6), CONCRETO_CLARO, F,
                    rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)), bisel=0.01)
        elif tipo < 0.55:
            bl.caja("tabla", (x, y, 0.02), (rnd.uniform(0.4, 1.0), 0.1, 0.025), OXIDO, F, rot=(0, rnd.uniform(-0.1, 0.1), rnd.uniform(0, 3)))
        elif tipo < 0.8:
            bl.caja("papel", (x, y, 0.003), (rnd.uniform(0.15, 0.3), rnd.uniform(0.2, 0.3), 0.004), PAPEL, F, rot=(0, 0, rnd.uniform(0, 3)))
        else:
            bl.caja("vidrio", (x, y, 0.004), (rnd.uniform(0.1, 0.25), rnd.uniform(0.05, 0.2), 0.006), VIDRIO, F, rot=(0, 0, rnd.uniform(0, 3)))
    for k in range(26):    # maleza que crece entre las baldosas, más cerca de las paredes
        x = rnd.uniform(-5, 5); y = rnd.uniform(3.0, 7.5) if k % 3 else rnd.uniform(-1.5, 2.0)
        for j in range(5):
            h = rnd.uniform(0.08, 0.3)
            bl.tubo("hoja", (x, y, 0), (x + rnd.uniform(-0.08, 0.08), y + rnd.uniform(-0.05, 0.05), h), 0.012, HOJA, F, lados=5, r2=0.001)


# ---------------------------------------------------------------- lo que hace reconocible al centro comercial
CREMA = bl.mat_placa("maniqui_vitrina", (0.78, 0.74, 0.66), desgaste=0.3, sucio=0.4, escala=0.4, paneles=0.0)
LETRERO = [bl.mat_simple("letrero%d" % i, c, rough=0.4) for i, c in
           enumerate(((0.5, 0.06, 0.05), (0.05, 0.2, 0.45), (0.55, 0.42, 0.06), (0.08, 0.32, 0.14), (0.35, 0.08, 0.3), (0.5, 0.5, 0.5)))]
NEON_CF = (((1.0, 0.25, 0.5), 4), ((0.3, 0.8, 1.0), 3), ((1.0, 0.7, 0.2), 2.5), ((0.4, 1.0, 0.5), 2.5),
           ((1.0, 0.4, 0.9), 0), ((0.9, 0.9, 0.85), 0))     # fuerza 0 = neón muerto
NEON = [bl.mat_simple("neon%d" % i, c, emis=c if f else None, fuerza=f, rough=0.3) for i, (c, f) in enumerate(NEON_CF)]
PANTALLA = bl.mat_simple("pantalla", (0.1, 0.3, 0.35), emis=(0.35, 0.75, 0.9), fuerza=3)
MADERA = bl.mat_simple("madera", (0.2, 0.12, 0.06), rough=0.7)
PALMA = bl.mat_simple("palma_seca", (0.3, 0.22, 0.1), rough=0.8)
TIENDAS = ("MODA", "JUGUETES", "CAFE", "ELECTRO", "ZAPATOS", "LIBROS")


def texto(cuerpo, loc, tam, mat, col, rot=(math.pi / 2, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    tx = bpy.context.active_object
    tx.data.body = cuerpo; tx.data.size = tam; tx.data.align_x = "CENTER"; tx.data.extrude = 0.015
    tx.data.materials.append(mat)
    for cc in tx.users_collection: cc.objects.unlink(tx)
    col.objects.link(tx)
    return tx


def maniqui_vitrina(x, y, giro, caido=False):
    """Maniquí de vitrina sencillo (los de verdad de la tienda, sin poseer)."""
    F = col_fondo
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(giro, 4, "Z")
    if caido: M = Matrix.Translation((x, y, 0.18)) @ Matrix.Rotation(giro, 4, "Z") @ Matrix.Rotation(math.radians(85), 4, "Y") @ Matrix.Translation((0, 0, -0.9))
    ps = [bl.esfera("cabeza_v", (0, 0, 1.62), 0.1, CREMA, F, esc=(0.85, 0.95, 1.15)),
          bl.esfera("torso_v", (0, 0, 1.3), 0.2, CREMA, F, esc=(1.0, 0.6, 1.25)),
          bl.esfera("cadera_v", (0, 0, 0.95), 0.17, CREMA, F, esc=(1.05, 0.7, 0.8)),
          bl.tubo("cuello_v", (0, 0, 1.45), (0, 0, 1.56), 0.04, CREMA, F)]
    for s_ in (-1, 1):
        ps += [bl.tubo("pierna_v", (s_ * 0.08, 0, 0.92), (s_ * 0.09, 0.02, 0.06), 0.065, CREMA, F, r2=0.04),
               bl.tubo("brazo_v", (s_ * 0.21, 0, 1.43), (s_ * 0.27, 0.05, 0.95), 0.045, CREMA, F, r2=0.03)]
    if not caido:
        ps.append(bl.tubo("base_v", (0, 0.1, 0), (0, 0.1, 0.02), 0.2, METAL_OSC, F))
        ps.append(bl.tubo("vara_v", (0, 0.1, 0.02), (0, 0.1, 0.6), 0.012, METAL, F))
    bl.actualizar()
    for o in ps: o.matrix_world = M @ o.matrix_world


def tiendas():
    F = col_fondo
    for i, x in enumerate((-9, -5.4, -1.8, 1.8, 5.4, 9)):
        # interior visible: pared del fondo, repisas y una luz de emergencia que quedó prendida en algunas
        bl.caja("fondo_tienda", (x, 9.15, 1.6), (3.1, 0.1, 3.2), CONCRETO_CLARO, F)
        for z in (0.9, 1.6, 2.3):
            bl.caja("repisa", (x, 8.95, z), (2.6, 0.35, 0.04), METAL, F, rot=(0, rnd.uniform(-0.06, 0.06), 0))
            for k in range(5):
                if rnd.random() < 0.5:
                    t = rnd.uniform(0.12, 0.3)
                    bl.caja("caja_r", (x - 1.1 + k * 0.5, 8.95, z + t / 2 + 0.02), (t, 0.25, t), LETRERO[(i + k) % 6], F,
                            rot=(0, 0, rnd.uniform(-0.3, 0.3)))
        if i % 3 != 2:
            bl.luz("emergencia%d" % i, "AREA", (x, 8.3, 3.0), (0, 0, 0), 40 + 30 * (i % 2), (0.85, 0.95, 1.0), 1.2)
        # vitrina: maniquíes de verdad, algunos caídos
        if i in (1, 3, 4):
            maniqui_vitrina(x - 0.7, 8.4, rnd.uniform(-0.4, 0.4))
            maniqui_vitrina(x + 0.6, 8.3, rnd.uniform(-0.4, 0.4), caido=(i == 3))
        # letrero de la tienda sobre la cortina, con neón (algunos apagados)
        bl.caja("letrero", (x, 7.56, 3.62), (2.6, 0.08, 0.55), LETRERO[i], F, bisel=0.02)
        tx = texto(TIENDAS[i], (x, 7.5, 3.5), 0.3, NEON[i], F)
        if i == 4: tx.rotation_euler = (math.pi / 2, 0.12, 0); bl.actualizar()
        if NEON_CF[i][1] > 0:
            bl.luz("neon_luz%d" % i, "POINT", (x, 7.2, 3.5), (0, 0, 0), 25, NEON_CF[i][0], 0.4)
    # letreros de locales del entrepiso (asoman arriba de la baranda)
    for k, x in enumerate((-6.5, -2.2, 2.2, 6.5)):
        bl.caja("vitrina_alta", (x, 7.9, 5.6), (3.4, 0.1, 2.0), VIDRIO_SUCIO, F)
        bl.caja("letrero_alto", (x, 7.86, 6.5), (2.4, 0.08, 0.4), LETRERO[(k + 2) % 6], F, bisel=0.02)
    # cartel colgante de ofertas, roto, bajo la baranda
    cart = bl.caja("cartel", (-3.6, 5.0, 3.85), (2.6, 0.02, 0.7), PENDON[1], F, rot=(0.05, math.radians(7), 0.03))
    texto("OFERTAS 70%", (-3.6, 4.97, 3.72), 0.32, LETRERO[0], F, rot=(math.pi / 2, math.radians(7), 0.03))
    # palmera seca en su macetero, banca, directorio con la pantalla parpadeando y un carrito volcado
    bl.caja("macetero", (-3.9, 3.0, 0.3), (1.4, 1.4, 0.6), CONCRETO_CLARO, F, bisel=0.04)
    bl.caja("tierra", (-3.9, 3.0, 0.58), (1.3, 1.3, 0.04), OXIDO, F)
    tronco = [(-3.9, 3.0, 0.6), (-3.85, 3.05, 1.6), (-3.7, 3.1, 2.6), (-3.55, 3.1, 3.3)]
    bl.cable("tronco", tronco, 0.11, MADERA, F)
    for k in range(9):
        a = k / 9 * 2 * math.pi
        top = Vector(tronco[-1])
        p1 = top + Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 0.15))
        p2 = top + Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, -0.6 - rnd.uniform(0, 0.8)))
        bl.cable("fronda", [tuple(top), tuple(p1), tuple(p2)], 0.03, PALMA, F)
    bl.caja("banca", (3.9, 3.4, 0.45), (1.8, 0.5, 0.08), MADERA, F)
    bl.caja("respaldo", (3.9, 3.62, 0.75), (1.8, 0.06, 0.45), MADERA, F, rot=(0.15, 0, 0))
    for dx in (-0.75, 0.75):
        bl.caja("pata", (3.9 + dx, 3.4, 0.22), (0.06, 0.45, 0.44), METAL_OSC, F)
    bl.caja("directorio", (4.6, 4.6, 0.8), (0.8, 0.3, 1.6), METAL_OSC, F, bisel=0.04, rot=(0, 0, 0.25))
    bl.caja("mapa", (4.6 - 0.16 * math.sin(0.25), 4.6 - 0.16 * math.cos(0.25), 0.95), (0.62, 0.01, 0.95), PANTALLA, F, rot=(0, 0, 0.25))
    bl.luz("mapa_luz", "POINT", (4.5, 4.1, 1.0), (0, 0, 0), 8, (0.4, 0.8, 1.0), 0.3)
    c0 = Vector((-2.9, 0.9, 0.0))
    for k in range(6):
        bl.tubo("carrito", tuple(c0 + Vector((0, k * 0.14, 0.05))), tuple(c0 + Vector((0.0, k * 0.14, 0.75))), 0.008, METAL, F, lados=5)
    for k in range(5):
        bl.tubo("carrito_h", tuple(c0 + Vector((0, 0, 0.05 + k * 0.17))), tuple(c0 + Vector((0, 0.7, 0.05 + k * 0.17))), 0.008, METAL, F, lados=5)
    bl.tubo("carrito_m", tuple(c0 + Vector((0.4, -0.1, 0.25))), tuple(c0 + Vector((0.4, 0.8, 0.25))), 0.012, METAL, F, lados=6)


def aire():
    """Polvo en el aire detrás del jefe: hace visibles los rayos de luz de las claraboyas."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.LocRotScale(Vector((0, 5.2, 4.5)), Euler((0, 0, 0)), Vector((30, 8.4, 9)))
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col_fondo.objects.link(ob)
    m = bpy.data.materials.new("polvo"); m.use_nodes = True
    n = m.node_tree.nodes; n.remove(n["Principled BSDF"])
    v = n.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = 0.014
    v.inputs["Anisotropy"].default_value = 0.55; v.inputs["Color"].default_value = (0.8, 0.82, 0.85, 1)
    m.node_tree.links.new(v.outputs["Volume"], n["Material Output"].inputs["Volume"])
    ob.data.materials.append(m)


def cable_chispas(jefe_escala):
    """Cable grueso que sale de la espalda del jefe y cae al piso, cortado y chispeando."""
    s = jefe_escala
    pts = [(0.05 * s, 0.06 * s, 0.95 * s), (0.12 * s, -0.05 * s, 0.7 * s), (0.25 * s, -0.12 * s, 0.25 * s),
           (0.35 * s, -0.2, 0.04), (0.9, -0.5, 0.04), (1.4, -0.9, 0.05)]
    bl.cable("cable_suelto", pts, 0.045, GOMA, col_jefe)
    fin = Vector((1.45, -0.95, 0.06))
    bl.esfera("punta", fin, 0.05, bl.mat_simple("cobre", (0.7, 0.35, 0.15), rough=0.3, metal=1.0), col_jefe)
    for k in range(26):    # chispas: puntos y estelas cortas
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 0.2), rnd.uniform(0.0, 1.2))).normalized()
        a = fin + d * rnd.uniform(0.05, 0.5)
        bl.tubo("chispa", a, a + d * rnd.uniform(0.03, 0.12), 0.006, CHISPA, col_jefe, lados=5)
    p = fin.copy()
    for k in range(6):     # un rayo azulado hacia arriba
        q = p + Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.05, 0.05), 0.12))
        bl.tubo("rayo", p, q, 0.006, RAYO, col_jefe, lados=5); p = q
    bl.luz("luz_chispa", "POINT", tuple(fin + Vector((0, -0.1, 0.15))), (0, 0, 0), 120, (1.0, 0.75, 0.5), 0.05)


# ---------------------------------------------------------------- el jefe
lugar(); tiendas(); aire()
S = ALTO_JEFE / 1.8
j = androide.Androide(col_jefe, col_brazos, nombre="estrella", musculo=ROJO, fuerza_musculo=2.2, desgaste=0.85,
                      sucio=0.9, placa=(0.72, 0.7, 0.66), tinte_sucio=(0.12, 0.1, 0.075), escala_tex=S, gabardina=False, cantidad_venas=0.6, visor=(1.0, 0.08, 0.04), visor_fuerza=3.5,
                      extras=("pistones",),
                      pose={"cabeza": (22, 0, 14), "hombro_I": (0.3, 0.05, -1), "codo_I": (0.2, -0.25, -1),
                            "hombro_D": (-0.32, 0.0, -1), "codo_D": (-0.3, -0.35, -1),
                            "cadera_I": (0.24, -0.03, -1), "rodilla_I": (0.06, 0.08, -1),
                            "cadera_D": (-0.22, 0.04, -1), "rodilla_D": (-0.08, 0.05, -1),
                            "mano_I": 0.45, "mano_D": 0.65})
j.armar().colocar(S, 0.0, 0.0, float(os.environ.get("GIRO", "-28")))
ANCHO = float(os.environ.get("ANCHO", "1.22"))    # más corpulento que una persona: ensancha sin cambiar la altura
Mx = Matrix.Diagonal((ANCHO, ANCHO, 1.0, 1.0))
for o in j.objs:
    if o.parent is None: o.matrix_world = Mx @ o.matrix_world
bl.actualizar()
cable_chispas(S)

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.014, 0.018, 1)
# sol que entra por las claraboyas: duro, desde arriba y un poco desde atrás a la izquierda
bl.luz("sol", "SUN", (0, 0, 20), (math.radians(-22), math.radians(-18), 0), 2.6, (1.0, 0.96, 0.9), 0.02)
bl.luz("cielo", "AREA", (0, 2, 14), (0, 0, 0), 350, (0.75, 0.82, 1.0), 10)
bl.luz("relleno", "AREA", (2, -9, 3), (math.radians(80), 0, math.radians(15)), 140, (0.7, 0.75, 0.85), 5)
bl.luz("visor_luz", "POINT", (0.0, -1.6, 4.25), (0, 0, 0), 30, ROJO, 0.2)
bl.luz("rojo_pecho", "POINT", (0, -1.0, 2.9), (0, 0, 0), 6, ROJO, 0.4)
if os.environ.get("RIM"):
    # luz de borde (pedido 17 dic: el jefe se tiene que separar del fondo): dos luces detrás del jefe que apuntan
    # hacia la cámara y le dibujan el contorno, fría a la izquierda (claraboyas) y rosada a la derecha (neón)
    bl.luz("borde_fria", "AREA", (-3.2, 3.5, 5.5), (math.radians(-62), math.radians(-30), 0), 900,
           (0.6, 0.85, 1.0), 2.0)
    bl.luz("borde_calida", "AREA", (3.4, 3.0, 3.2), (math.radians(-75), math.radians(35), 0), 500,
           (1.0, 0.55, 0.7), 2.0)
bl.camara((0, -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", "90")))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=-0.2, look="AgX - Medium High Contrast")

if not os.environ.get("SOLO_JEFE"): bl.render(os.path.join(OUT, "escena.png"))
if os.environ.get("SOLO_JEFE"):
    bl.capas(OUT, ["jefe", "brazos", "fondo", "aire"],
             [("cuerpo.png", ["jefe"], ["fondo", "brazos"]), ("brazos.png", ["brazos"], ["fondo", "jefe"])])
    sys.exit(0)
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
bl.capas(OUT, ["jefe", "brazos", "fondo", "aire"],
         [("fondo.png", ["fondo"], []),
          ("cuerpo.png", ["jefe"], ["fondo", "brazos"]),
          ("brazos.png", ["brazos"], ["fondo", "jefe"])])
print("listo", OUT)
