#!/usr/bin/env python3
"""La Estrella del Escaparate, versión realista: escena 3D armada por código y renderizada con luz real (Cycles,
el motor de Blender, usado como biblioteca de Python: pip install bpy).

Escala: 1 metro = 40 píxeles de la Genesis (SERA mide 1,8 m = 72 píxeles). La cámara ve 8 x 5,6 m; el piso queda en
la línea 196 de 224.

Uso: python3 tools/jefes/blender_estrella.py SALIDA_DIR [muestras] [escala]
Deja SALIDA_DIR/escena.png (todo) y SALIDA_DIR/jefe.png (solo el jefe y su montón, con transparencia: plano B).
"""
import sys, os, math, random
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Euler

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe3d"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
col_jefe = bpy.data.collections.new("jefe"); esc.collection.children.link(col_jefe)
col_fondo = bpy.data.collections.new("fondo"); esc.collection.children.link(col_fondo)
col_brazos = bpy.data.collections.new("brazos"); esc.collection.children.link(col_brazos)


# ------------------------------------------------------------------ materiales
def nodos(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def mat_simple(nombre, color, rough=0.5, metal=0.0, coat=0.0, emis=None, fuerza=0.0, trans=0.0, ior=1.45):
    m, n, l, b = nodos(nombre)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = ior
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = fuerza
    return m


NUCLEO = Vector((0.0, -0.66, 2.55))


def mat_fibra():
    """Fibra de vidrio de maniquí, crema y con laca, con grietas por donde brilla la posesión (más cerca del núcleo,
    más grietas)."""
    m, n, l, b = nodos("fibra")
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Subsurface Weight"].default_value = 0.08
    b.inputs["Subsurface Radius"].default_value = (0.3, 0.2, 0.15)
    tc = n.new("ShaderNodeTexCoord")
    # distancia al núcleo (en coordenadas del mundo)
    resta = n.new("ShaderNodeVectorMath"); resta.operation = "DISTANCE"
    resta.inputs[1].default_value = NUCLEO
    l.new(tc.outputs["Object"], resta.inputs[0])
    caida = n.new("ShaderNodeMapRange")
    caida.inputs["From Min"].default_value = 0.3; caida.inputs["From Max"].default_value = 1.5
    caida.inputs["To Min"].default_value = 1.0; caida.inputs["To Max"].default_value = 0.0
    l.new(resta.outputs["Value"], caida.inputs["Value"])
    # grietas: borde de celdas de Voronoi, deformadas con ruido
    ruido = n.new("ShaderNodeTexNoise"); ruido.inputs["Scale"].default_value = 2.5
    mezcla_v = n.new("ShaderNodeMix"); mezcla_v.data_type = "VECTOR"
    mezcla_v.inputs["Factor"].default_value = 0.25
    l.new(tc.outputs["Object"], mezcla_v.inputs["A"]); l.new(ruido.outputs["Color"], mezcla_v.inputs["B"])
    l.new(tc.outputs["Object"], ruido.inputs["Vector"])
    vor = n.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"; vor.inputs["Scale"].default_value = 2.2
    l.new(mezcla_v.outputs["Result"], vor.inputs["Vector"])
    ancho = n.new("ShaderNodeMath"); ancho.operation = "MULTIPLY"; ancho.inputs[1].default_value = 0.022
    l.new(caida.outputs["Result"], ancho.inputs[0])
    borde = n.new("ShaderNodeMath"); borde.operation = "LESS_THAN"
    l.new(vor.outputs["Distance"], borde.inputs[0]); l.new(ancho.outputs["Value"], borde.inputs[1])
    # color base: crema con manchas leves de uso
    sucio = n.new("ShaderNodeTexNoise"); sucio.inputs["Scale"].default_value = 6
    rampa = n.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].color = (0.62, 0.57, 0.50, 1); rampa.color_ramp.elements[1].color = (0.80, 0.75, 0.67, 1)
    rampa.color_ramp.elements[0].position = 0.35
    l.new(sucio.outputs["Fac"], rampa.inputs["Fac"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (0.08, 0.0, 0.06, 1)
    l.new(borde.outputs["Value"], mix.inputs["Factor"]); l.new(rampa.outputs["Color"], mix.inputs["A"])
    l.new(mix.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = (1.0, 0.08, 0.65, 1)
    em = n.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 9.0
    l.new(borde.outputs["Value"], em.inputs[0])
    l.new(em.outputs["Value"], b.inputs["Emission Strength"])
    return m


def mat_pantalla(semilla):
    """Pantalla de televisor de tubo con estática teñida por la posesión."""
    m, n, l, b = nodos("pantalla%d" % semilla)
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.025, 1)
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Coat Weight"].default_value = 1.0
    tc = n.new("ShaderNodeTexCoord")
    ru = n.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 4.5 + semilla % 5 * 0.8; ru.inputs["Detail"].default_value = 1
    l.new(tc.outputs["Generated"], ru.inputs["Vector"])
    lineas = n.new("ShaderNodeTexWave"); lineas.wave_type = "BANDS"; lineas.bands_direction = "Z"
    lineas.inputs["Scale"].default_value = 7 + semilla % 4
    l.new(tc.outputs["Generated"], lineas.inputs["Vector"])
    # manchas gruesas (a 320 x 224 la pantalla mide unos 12 píxeles: el grano fino se promedia y queda lisa)
    # más una banda ancha que cruza la imagen
    mul = n.new("ShaderNodeMix"); mul.data_type = "FLOAT"; mul.inputs["Factor"].default_value = 0.3
    l.new(ru.outputs["Fac"], mul.inputs["A"]); l.new(lineas.outputs["Fac"], mul.inputs["B"])
    rampa = n.new("ShaderNodeValToRGB")
    # estática gris azulada en casi todas; una de cada tres ya teñida por la posesión
    tinte = [(0.85, 0.88, 1.0), (0.75, 0.8, 0.9), (0.95, 0.35, 0.85)][semilla % 3]
    rampa.color_ramp.elements[0].color = (0.01, 0.01, 0.015, 1); rampa.color_ramp.elements[1].color = (*tinte, 1)
    rampa.color_ramp.elements[0].position = 0.35; rampa.color_ramp.elements[1].position = 0.65
    l.new(mul.outputs["Result"], rampa.inputs["Fac"])
    l.new(rampa.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.6
    return m


def mat_piso():
    m, n, l, b = nodos("piso")
    tc = n.new("ShaderNodeTexCoord")
    ch = n.new("ShaderNodeTexBrick")
    ch.inputs["Scale"].default_value = 1.0
    ch.inputs["Color1"].default_value = (0.42, 0.40, 0.38, 1); ch.inputs["Color2"].default_value = (0.36, 0.35, 0.34, 1)
    ch.inputs["Mortar"].default_value = (0.08, 0.08, 0.08, 1); ch.inputs["Mortar Size"].default_value = 0.008
    ch.inputs["Brick Width"].default_value = 1.2; ch.inputs["Row Height"].default_value = 1.2
    ch.offset = 0.0
    l.new(tc.outputs["Object"], ch.inputs["Vector"])
    mar = n.new("ShaderNodeTexNoise"); mar.inputs["Scale"].default_value = 3; mar.inputs["Distortion"].default_value = 4
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["Factor"].default_value = 0.15
    l.new(ch.outputs["Color"], mx.inputs["A"]); l.new(mar.outputs["Color"], mx.inputs["B"])
    l.new(mx.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.3
    return m


FIBRA = mat_fibra()
NEGRO = mat_simple("negro", (0.012, 0.012, 0.014), rough=0.18, coat=1.0)
ALUMINIO = mat_simple("aluminio", (0.75, 0.76, 0.78), rough=0.25, metal=1.0)
CROMO = mat_simple("cromo", (0.9, 0.9, 0.92), rough=0.06, metal=1.0)
VIDRIO = mat_simple("vidrio", (0.85, 0.95, 0.95), rough=0.02, trans=1.0, ior=1.5)
PLINTO = mat_simple("plinto", (0.75, 0.74, 0.72), rough=0.35, coat=0.3)
PLASTICO_TV = mat_simple("plastico_tv", (0.06, 0.06, 0.065), rough=0.45)
PLASTICO_TV2 = mat_simple("plastico_tv2", (0.42, 0.40, 0.37), rough=0.5)
NUCLEO_M = mat_simple("nucleo", (0.3, 0.02, 0.2), rough=0.1, emis=(1.0, 0.1, 0.7), fuerza=28)
NEON = mat_simple("neon", (0.3, 0.05, 0.2), rough=0.3, emis=(1.0, 0.2, 0.65), fuerza=20)
CAJA_LUZ = mat_simple("caja_luz", (0.9, 0.9, 0.9), rough=0.4, emis=(1.0, 0.92, 0.85), fuerza=2.5)
METAL_OSC = mat_simple("metal_osc", (0.08, 0.08, 0.09), rough=0.35, metal=0.8)
TELA = mat_simple("tela", (0.25, 0.05, 0.06), rough=0.8)
FIBRA_FONDO = mat_simple("fibra_fondo", (0.7, 0.66, 0.6), rough=0.25, coat=0.6)
CUERO = mat_simple("cuero", (0.22, 0.06, 0.03), rough=0.35, coat=0.4)
VIDRIO_AMBAR = mat_simple("vidrio_ambar", (0.9, 0.55, 0.2), rough=0.02, trans=1.0, ior=1.5)


# ------------------------------------------------------------------ geometría
def malla(nombre, verts, caras, mat, col=col_jefe, subdiv=2, suave=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    if suave:
        for p in me.polygons: p.use_smooth = True
    if subdiv:
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = subdiv; md.render_levels = subdiv
    return ob


def lofteo(secciones, n=32, tapas=True):
    """secciones: lista de (centro (3), eje x local (3), eje y local (3), rx, ry, potencia de la superelipse,
    función opcional de desplazamiento radial f(ang)). Devuelve (vértices, caras)."""
    vs, cs = [], []
    for (c, ex, ey, rx, ry, pot, f) in secciones:
        c, ex, ey = np.array(c, float), np.array(ex, float), np.array(ey, float)
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            x = rx * np.sign(ca) * abs(ca) ** (2 / pot)
            y = ry * np.sign(sa) * abs(sa) ** (2 / pot)
            k = 1.0 + (f(a) if f else 0.0)
            vs.append(c + ex * x * k + ey * y * k)
    S = len(secciones)
    for s in range(S - 1):
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            cs.append((a, b, b + n, a + n))
    if tapas:
        c0 = np.mean(vs[:n], 0); c1 = np.mean(vs[-n:], 0)
        vs.append(c0); vs.append(c1)
        i0, i1 = len(vs) - 2, len(vs) - 1
        for i in range(n):
            cs.append((i0, (i + 1) % n, i))
            cs.append((i1, (S - 1) * n + i, (S - 1) * n + (i + 1) % n))
    return vs, cs


def esfera(nombre, c, r, mat, col=col_jefe, esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=40, ring_count=20)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.LocRotScale(Vector(c), Euler((0, 0, 0)), Vector(esc))
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def actualizar():
    bpy.context.view_layer.update()


def caja(nombre, c, med, mat, col=col_fondo, rot=(0, 0, 0), bisel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.LocRotScale(Vector(c), Euler(rot), Vector(med))
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    if bisel:
        md = ob.modifiers.new("bisel", "BEVEL"); md.width = bisel; md.segments = 3
        md.affect = "EDGES"
        ob.data.update()
    return ob


def tubo(nombre, a, b, r, mat, col=col_jefe):
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=16)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


# ---------------------------------------------------------------- el maniquí gigante
def torso():
    X, Y = (1, 0, 0), (0, 1, 0)   # y local: profundidad (-y = hacia la cámara)
    def pecho(a):   # pectorales: el frente del pecho se adelanta a los lados del esternón
        s = math.sin(a)
        if s >= 0: return 0.0
        c = math.cos(a)
        return 0.10 * (-s) * math.exp(-((abs(c) - 0.55) / 0.3) ** 2)
    def abdomen(a):
        s = math.sin(a)
        return 0.03 * max(0, -s) if s < 0 else -0.02 * s
    sec = [
        ((0, 0.05, 0.95), X, Y, 1.02, 0.62, 2.4, None),
        ((0, 0.04, 1.25), X, Y, 1.00, 0.60, 2.4, None),
        ((0, 0.02, 1.55), X, Y, 0.86, 0.55, 2.3, abdomen),
        ((0, 0.00, 1.85), X, Y, 0.78, 0.52, 2.2, abdomen),
        ((0, 0.00, 2.15), X, Y, 0.86, 0.56, 2.2, abdomen),
        ((0, -0.02, 2.45), X, Y, 0.98, 0.62, 2.3, pecho),
        ((0, -0.03, 2.72), X, Y, 1.08, 0.64, 2.4, pecho),
        ((0, -0.01, 2.95), X, Y, 1.18, 0.58, 2.6, pecho),
        ((0, 0.02, 3.13), X, Y, 1.20, 0.50, 2.8, None),
        ((0, 0.03, 3.27), X, Y, 1.02, 0.44, 2.6, None),
        ((0, 0.04, 3.38), X, Y, 0.62, 0.38, 2.2, None),
        ((0, 0.05, 3.45), X, Y, 0.33, 0.30, 2.0, None),
        ((0, 0.05, 3.70), X, Y, 0.27, 0.27, 2.0, None),
        ((0, 0.05, 3.82), X, Y, 0.24, 0.24, 2.0, None),
    ]
    vs, cs = lofteo(sec, n=48)
    ob = malla("torso", vs, cs, FIBRA)
    # hueco del núcleo: el núcleo va encajado con un aro negro
    esfera("nucleo", NUCLEO + Vector((0, 0.08, 0)), 0.26, NUCLEO_M)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.30, minor_radius=0.06, location=NUCLEO + Vector((0, 0.02, 0)),
                                     rotation=(math.pi / 2, 0, 0))
    aro = bpy.context.active_object
    for cc in aro.users_collection: cc.objects.unlink(aro)
    col_jefe.objects.link(aro); aro.data.materials.append(NEGRO); bpy.ops.object.shade_smooth()
    # costura de la cintura (anillo negro fino, como el corte real de un maniquí)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.025, location=(0, 0.02, 1.62))
    co = bpy.context.active_object; co.scale = (0.87, 0.56, 1)
    for cc in co.users_collection: cc.objects.unlink(co)
    col_jefe.objects.link(co); co.data.materials.append(NEGRO)
    # cables que salen del núcleo y se meten bajo la carcasa
    for k in range(5):
        ang = -0.6 + k * 0.3 + rnd.uniform(-0.1, 0.1)
        fin = NUCLEO + Vector((math.cos(ang + math.pi / 2) * 0.0 + (k - 2) * 0.22, 0.25, -0.55 - rnd.uniform(0, 0.3)))
        tubo("cable%d" % k, NUCLEO + Vector(((k - 2) * 0.06, 0.05, -0.18)), fin, 0.035, NEGRO)
    return ob


def cabeza():
    """Cabeza de maniquí de vitrina: ovalada, rasgos suaves (nariz, cejas, pómulos, labios, mentón), sin ojos."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=64, ring_count=40, location=(0, 0, 0))
    ob = bpy.context.active_object
    me = ob.data
    for v in me.vertices:
        x, y, z = v.co
        # forma base: huevo
        sx, sy, sz = 0.36, 0.42, 0.50
        X, Y, Z = x * sx, y * sy, z * sz
        if z < 0:   # mandíbula más angosta y mentón
            X *= 1 - 0.28 * (-z) ** 1.5
            Y *= 1 - 0.12 * (-z) ** 1.5
        fr = max(0.0, -y)   # cuánto mira al frente (la cámara está en -y)
        g = lambda cx, cz, wx, wz: math.exp(-((x - cx) / wx) ** 2 - ((z - cz) / wz) ** 2)
        d = 0.0
        d += 0.10 * g(0, 0.05, 0.13, 0.28) * fr ** 4             # nariz
        d += 0.035 * (g(-0.33, 0.32, 0.25, 0.1) + g(0.33, 0.32, 0.25, 0.1)) * fr ** 2   # cejas
        d -= 0.045 * (g(-0.33, 0.18, 0.2, 0.12) + g(0.33, 0.18, 0.2, 0.12)) * fr ** 2   # cuencas
        d += 0.03 * (g(-0.5, 0.0, 0.2, 0.2) + g(0.5, 0.0, 0.2, 0.2)) * fr                 # pómulos
        d += 0.028 * g(0, -0.38, 0.22, 0.05) * fr ** 3 - 0.02 * g(0, -0.44, 0.25, 0.03) * fr ** 3   # labios
        d += 0.05 * g(0, -0.78, 0.3, 0.14) * fr ** 2             # mentón
        n = Vector((X, Y, Z)).normalized()
        P = Vector((X, Y, Z)) + n * d
        v.co = P
    ob.location = (0.02, 0.0, 4.32)
    ob.rotation_euler = (math.radians(-8), math.radians(6), math.radians(-14))
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col_jefe.objects.link(ob)
    me.materials.append(FIBRA)
    for p in me.polygons: p.use_smooth = True
    md = ob.modifiers.new("sub", "SUBSURF"); md.levels = 1; md.render_levels = 1
    return ob


def brazo(lado, hombro, dirs, mano_abierta=True):
    """Brazo de maniquí gigante: hombro y codo con rótulas negras (como un maniquí articulado), carcasa con grietas.
    dirs: (dirección del brazo, dirección del antebrazo, giro de la mano)."""
    h = Vector(hombro)
    esfera("hombro%s" % lado, h, 0.30, NEGRO)
    d1 = Vector(dirs[0]).normalized(); d2 = Vector(dirs[1]).normalized()
    L1, L2 = 1.35, 1.25
    def ejes(d):
        ref = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
        ex = d.cross(ref).normalized(); ey = d.cross(ex).normalized()
        return ex, ey
    ex, ey = ejes(d1)
    radios = [(0.05, 0.27), (0.25, 0.29), (0.5, 0.26), (0.75, 0.23), (0.95, 0.19), (1.0, 0.17)]
    sec = [(tuple(h + d1 * (L1 * t)), tuple(ex), tuple(ey), r, r * 0.92, 2.0, None) for t, r in radios]
    vs, cs = lofteo(sec, n=24)
    malla("brazo%s" % lado, vs, cs, FIBRA)
    codo = h + d1 * (L1 + 0.12)
    esfera("codo%s" % lado, codo, 0.19, NEGRO)
    ex, ey = ejes(d2)
    radios = [(0.0, 0.16), (0.1, 0.19), (0.35, 0.19), (0.7, 0.15), (0.95, 0.12), (1.0, 0.11)]
    sec = [(tuple(codo + d2 * (0.12 + L2 * t)), tuple(ex), tuple(ey), r, r * 0.8, 2.0, None) for t, r in radios]
    vs, cs = lofteo(sec, n=24)
    malla("antebrazo%s" % lado, vs, cs, FIBRA)
    muneca = codo + d2 * (0.12 + L2 + 0.02)
    mano(lado, muneca, d2, ex, ey, mano_abierta)


def mano(lado, muneca, d, ex, ey, abierta):
    """Mano de maniquí: palma y dedos largos y juntos, un poco curvados."""
    palma_sec = []
    for t, (rw, rt) in zip((0.0, 0.12, 0.3, 0.42), ((0.12, 0.08), (0.17, 0.07), (0.19, 0.065), (0.18, 0.06))):
        palma_sec.append((tuple(muneca + d * t), tuple(ex), tuple(ey), rw, rt, 2.6, None))
    vs, cs = lofteo(palma_sec, n=20)
    malla("palma%s" % lado, vs, cs, FIBRA)
    base = muneca + d * 0.42
    curva = 0.15 if abierta else 0.9
    for k, off in enumerate((-0.13, -0.045, 0.045, 0.13)):
        largo = (0.28, 0.33, 0.31, 0.25)[k]
        p0 = base + ex * off
        p1 = p0 + d * largo * 0.55 + ey * largo * 0.1 * curva
        p2 = p1 + (d * math.cos(curva) + ey * math.sin(curva)) * largo * 0.5
        for a, b, r in ((p0, p1, 0.045), (p1, p2, 0.04)):
            tubo("dedo", a, b, r, FIBRA)
            esfera("nudillo", b, r, FIBRA)
    pul0 = muneca + d * 0.15 - ex * 0.15
    pul1 = pul0 + d * 0.16 - ex * 0.12 + ey * 0.05
    tubo("pulgar", pul0, pul1, 0.05, FIBRA); esfera("punta", pul1, 0.05, FIBRA)


def letrero():
    """El letrero colgante del centro comercial, ensartado sobre la cabeza como una corona: caja de luz con marco de
    aluminio, letras de neón y cadenas rotas."""
    piv = Vector((0.05, 0.30, 5.22))
    rot = Euler((math.radians(4), math.radians(-7), math.radians(-12)))
    M = Matrix.Translation(piv) @ rot.to_matrix().to_4x4()
    def poner(ob):
        actualizar()
        ob.matrix_world = M @ ob.matrix_world
    marco = caja("marco", (0, 0.05, 0), (2.5, 0.16, 0.62), ALUMINIO, col_jefe, bisel=0.03); poner(marco)
    cara = caja("cara", (0, -0.065, 0), (2.36, 0.01, 0.5), CAJA_LUZ, col_jefe); poner(cara)
    oscuro = caja("fondo_letras", (0, -0.075, 0), (2.2, 0.01, 0.38), mat_simple("negro_letrero", (0.05, 0.02, 0.05), 0.6), col_jefe); poner(oscuro)
    bpy.ops.object.text_add(location=(0, -0.09, -0.12), rotation=(math.pi / 2, 0, 0))
    tx = bpy.context.active_object
    tx.data.body = "ESTRELLA"; tx.data.size = 0.36; tx.data.align_x = "CENTER"; tx.data.extrude = 0.012
    tx.data.space_character = 1.15
    tx.data.materials.append(NEON)
    for cc in tx.users_collection: cc.objects.unlink(tx)
    col_jefe.objects.link(tx); poner(tx)
    for x in (-1.0, 1.0):   # cadenas cortadas
        for k in range(4):
            e = esfera("eslabon", (x, 0.05, 0.36 + k * 0.09), 0.035, ALUMINIO, esc=(1, 0.5, 1.4)); poner(e)
    # una esquina rota del marco: vidrio de la caja de luz colgando
    vid = caja("astilla", (1.0, -0.12, -0.38), (0.3, 0.01, 0.18), VIDRIO, col_jefe, rot=(0, 0.6, 0)); poner(vid)


def astillas():
    """Hojas de vidrio de las vitrinas, flotando detrás de los hombros."""
    for lado in (-1, 1):
        for k in range(4):
            c = (lado * (1.75 + k * 0.32 + rnd.uniform(-0.1, 0.1)), 0.7 + k * 0.15, 3.0 + k * 0.28 + rnd.uniform(-0.1, 0.1))
            caja("astilla", c, (rnd.uniform(0.18, 0.32), 0.015, rnd.uniform(0.6, 1.0)), VIDRIO, col_jefe,
                 rot=(rnd.uniform(-0.3, 0.3), rnd.uniform(-0.5, 0.5), lado * rnd.uniform(0.3, 0.9)))


def vitrina(c, medida, rot, rota=False):
    """Vitrina de exhibición: plinto blanco, cubo de vidrio y aristas de aluminio."""
    w, d, h = medida
    M = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()
    obs = [caja("plinto", (0, 0, -h / 2 - 0.12), (w, d, 0.24), PLINTO, col_jefe, bisel=0.01)]
    paneles = [((0, -d / 2, 0), (w, 0.012, h)), ((0, d / 2, 0), (w, 0.012, h)), ((-w / 2, 0, 0), (0.012, d, h)),
               ((w / 2, 0, 0), (0.012, d, h)), ((0, 0, h / 2), (w, d, 0.012))]
    if rota: paneles = paneles[1:3] + paneles[4:]          # sin el vidrio del frente ni el de un costado
    for pc, pm in paneles:
        obs.append(caja("vidrio", pc, pm, VIDRIO, col_jefe))
    prod = rnd.choice(["bolso", "zapato", "perfume"])
    if prod == "bolso":
        obs.append(caja("bolso", (0, 0, -h / 2 + 0.16), (0.36, 0.14, 0.28), CUERO, col_jefe, bisel=0.04))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.1, minor_radius=0.012, location=(0, 0, -h / 2 + 0.3), rotation=(math.pi / 2, 0, 0))
        a = bpy.context.active_object
        for cc in a.users_collection: cc.objects.unlink(a)
        col_jefe.objects.link(a); a.data.materials.append(CUERO); obs.append(a)
    elif prod == "zapato":
        obs.append(caja("base", (0, 0, -h / 2 + 0.05), (0.3, 0.3, 0.1), CROMO, col_jefe))
        obs.append(caja("zapato", (0, 0, -h / 2 + 0.15), (0.32, 0.12, 0.09), CUERO, col_jefe, bisel=0.04))
    else:
        for k in range(3):
            obs.append(caja("frasco", ((k - 1) * 0.18, 0, -h / 2 + 0.1), (0.1, 0.1, 0.2), VIDRIO_AMBAR, col_jefe, bisel=0.02))
    for sx in (-1, 1):
        for sy in (-1, 1):
            obs.append(caja("arista", (sx * w / 2, sy * d / 2, 0), (0.035, 0.035, h + 0.02), ALUMINIO, col_jefe))
            obs.append(caja("arista", (0, sy * d / 2, sx * h / 2), (w, 0.035, 0.035), ALUMINIO, col_jefe))
            obs.append(caja("arista", (sx * w / 2, 0, sy * h / 2), (0.035, d, 0.035), ALUMINIO, col_jefe))
    actualizar()
    for o in obs: o.matrix_world = M @ o.matrix_world


def televisor(c, ancho, rot, semilla, claro=False):
    """Televisor de tubo: caja con bisel, pantalla abombada con estática y botones."""
    M = Matrix.Translation(Vector(c)) @ Euler(rot).to_matrix().to_4x4()
    alto, fondo = ancho * 0.78, ancho * 0.85
    obs = [caja("tv", (0, fondo * 0.1, 0), (ancho, fondo * 0.8, alto), PLASTICO_TV2 if claro else PLASTICO_TV, col_jefe, bisel=0.04),
           caja("tv_cola", (0, fondo * 0.55, 0), (ancho * 0.7, fondo * 0.4, alto * 0.7), PLASTICO_TV2 if claro else PLASTICO_TV, col_jefe, bisel=0.03)]
    obs.append(caja("marco_tv", (-ancho * 0.08, -fondo * 0.31, 0.0), (ancho * 0.8, 0.03, alto * 0.84), NEGRO, col_jefe, bisel=0.03))
    p = caja("pantalla", (-ancho * 0.08, -fondo * 0.33, 0.0), (ancho * 0.7, 0.04, alto * 0.74), mat_pantalla(semilla), col_jefe, bisel=0.06)
    obs.append(p)
    for k in range(3):
        obs.append(caja("boton", (ancho * 0.36, -fondo * 0.31, alto * 0.2 - k * 0.09), (0.05, 0.02, 0.03), CROMO, col_jefe))
    actualizar()
    for o in obs: o.matrix_world = M @ o.matrix_world


def monton():
    rnd2 = random.Random(11)
    vit = [((-2.2, 0.25, 0.55), (1.0, 0.8, 0.9), (0.05, 0.1, -0.25), False),
           ((-1.0, -0.1, 0.42), (0.9, 0.7, 0.8), (-0.1, 0.0, 0.15), True),
           ((1.15, -0.05, 0.45), (1.0, 0.75, 0.85), (0.0, -0.08, -0.12), False),
           ((2.35, 0.3, 0.5), (0.9, 0.8, 0.9), (0.08, 0.15, 0.3), True),
           ((-0.1, 0.6, 1.05), (1.1, 0.8, 0.7), (0.0, 0.0, 0.05), False)]
    for c, m, r, rota in vit:
        vitrina(c, m, r, rota)
    tvs = [((-1.75, -0.55, 0.3), 0.62, (0, 0, 0.25), 0, False),
           ((0.25, -0.7, 0.3), 0.66, (0, 0.1, -0.08), 1, True),
           ((1.95, -0.45, 0.34), 0.7, (0, -0.15, -0.3), 2, False),
           ((-2.9, -0.2, 0.28), 0.56, (0, 0.2, 0.5), 3, True),
           ((-0.75, -0.55, 0.95), 0.52, (0.0, -0.3, 0.2), 4, False),
           ((1.3, -0.5, 0.98), 0.58, (0, 0.25, -0.2), 5, True),
           ((3.0, -0.1, 0.3), 0.6, (0, 0, -0.45), 6, False)]
    tvs += [((-1.25, -0.35, 1.55), 0.6, (0.1, 0.25, 0.3), 7, True),
            ((0.95, -0.55, 1.55), 0.62, (0.0, -0.2, -0.25), 8, False),
            ((-2.2, -0.25, 1.25), 0.56, (0.15, -0.3, 0.4), 9, False),
            ((2.25, -0.2, 1.3), 0.6, (0, 0.35, -0.35), 10, True),
            ((-0.15, -0.95, 1.6), 0.5, (0.2, 0.05, 0.1), 11, True)]
    for c, a, r, s, claro in tvs:
        televisor(c, a, r, s, claro)
    for c, m, r, rota in [((-1.75, 0.25, 1.65), (0.8, 0.7, 0.7), (0.3, 0.2, -0.4), True),
                          ((1.85, 0.3, 1.7), (0.8, 0.7, 0.75), (-0.2, -0.35, 0.5), False)]:
        vitrina(c, m, r, rota)
    # cables de la posesión: salen de la cadera y se meten entre las cosas del montón
    for k in range(7):
        x0 = -0.8 + k * 0.27
        tubo("raiz", (x0, -0.2, 1.05), (x0 * 2.4 + rnd.uniform(-0.3, 0.3), -0.6 + rnd.uniform(-0.3, 0.3), 0.15), 0.05, NEGRO)


# ---------------------------------------------------------------- la tienda (fondo)
def maniqui_chico(pie, alto, giro):
    """Maniquí de tamaño real en una vitrina del fondo: base cromada, piernas, torso, brazos y cabeza."""
    e = alto / 1.8
    M = Matrix.Translation(pie) @ Matrix.Rotation(giro, 4, "Z") @ Matrix.Scale(e, 4)
    obs = [caja("base", (0, 0, 0.01), (0.4, 0.4, 0.02), CROMO, col_fondo)]
    obs.append(tubo("varilla", (0, 0.05, 0.02), (0, 0.05, 0.9), 0.012, CROMO, col_fondo))
    X, Y = (1, 0, 0), (0, 1, 0)
    sec = [((0, 0, 0.9), X, Y, 0.17, 0.11, 2.2, None), ((0, 0, 1.05), X, Y, 0.14, 0.10, 2.2, None),
           ((0, 0, 1.3), X, Y, 0.18, 0.11, 2.2, None), ((0, 0, 1.43), X, Y, 0.21, 0.10, 2.6, None),
           ((0, 0, 1.5), X, Y, 0.09, 0.07, 2.0, None), ((0, 0, 1.56), X, Y, 0.05, 0.05, 2.0, None)]
    vs, cs = lofteo(sec, n=16)
    obs.append(malla("maniqui", vs, cs, FIBRA_FONDO, col_fondo, subdiv=1))
    obs.append(esfera("cabeza_m", (0, 0, 1.67), 0.1, FIBRA_FONDO, col_fondo, esc=(0.85, 1, 1.15)))
    for sx in (-1, 1):
        obs.append(tubo("pierna", (sx * 0.08, 0, 0.92), (sx * 0.09, 0.02, 0.06), 0.06, FIBRA_FONDO, col_fondo))
        obs.append(tubo("brazo", (sx * 0.2, 0, 1.42), (sx * 0.26, 0.03, 0.9), 0.04, FIBRA_FONDO, col_fondo))
    actualizar()
    for o in obs: o.matrix_world = M @ o.matrix_world



def tienda():
    piso = caja("piso", (0, 3, -0.05), (30, 30, 0.1), mat_piso(), col_fondo)
    piso.data.materials.clear(); piso.data.materials.append(bpy.data.materials["piso"])
    # locales con fondo real: tabiques entre columnas, techo propio y pared del fondo a 3 m de la vitrina
    caja("pared", (0, 8.2, 3), (30, 0.2, 6), mat_simple("pared", (0.05, 0.05, 0.055), 0.7), col_fondo)
    caja("techo_locales", (0, 6.5, 3.55), (30, 3.6, 0.1), mat_simple("techo_l", (0.15, 0.15, 0.15), 0.8), col_fondo)
    caja("fachada_alta", (0, 4.8, 3.9), (30, 0.2, 0.9), mat_simple("fachada", (0.1, 0.1, 0.11), 0.6), col_fondo)
    for i, x in enumerate((-6.5, -3.25, 0, 3.25, 6.5)):
        caja("columna", (x - 1.62, 4.8, 2.4), (0.42, 0.42, 4.8), mat_simple("col", (0.30, 0.29, 0.28), 0.4, coat=0.3), col_fondo, bisel=0.02)
        caja("tabique", (x - 1.62, 6.5, 1.8), (0.15, 3.4, 3.6), mat_simple("tabique%d" % i, [(0.35, 0.3, 0.27), (0.22, 0.25, 0.3), (0.3, 0.3, 0.3)][i % 3], 0.6), col_fondo)
        tinte = [(1.0, 0.82, 0.62), (0.75, 0.85, 1.0), (1.0, 0.9, 0.8)][i % 3]
        caja("fondo_local", (x, 8.05, 1.8), (3.0, 0.05, 3.6), mat_simple("fondo_l%d" % i, [(0.4, 0.35, 0.3), (0.25, 0.28, 0.35), (0.35, 0.33, 0.3)][i % 3], 0.6), col_fondo)
        caja("vitrina_local", (x, 4.75, 1.7), (2.8, 0.02, 2.9), VIDRIO, col_fondo)
        caja("dintel", (x, 4.75, 3.32), (2.9, 0.12, 0.34), mat_simple("dintel", (0.08, 0.08, 0.09), 0.5), col_fondo)
        rot = mat_simple("rotulo%d" % i, (0.5, 0.5, 0.5), 0.5, emis=[(0.9, 0.9, 1.0), (1.0, 0.75, 0.5), (0.6, 0.8, 1.0)][i % 3], fuerza=1.5 if i != 2 else 0.0)
        caja("rotulo", (x, 4.68, 3.32), (1.6, 0.02, 0.14), rot, col_fondo)
        # luz del local: el del centro está apagado (es el de atrás del jefe) y otro titila
        if i != 2:
            caja("luz_local", (x, 6.3, 3.48), (2.2, 2.0, 0.02), mat_simple("luz_l%d" % i, (1, 1, 1), 0.5, emis=tinte, fuerza=3.0 if i % 2 else 1.4), col_fondo)
        for k, mx in enumerate((-0.75, 0.8)):
            maniqui_chico(Vector((x + mx, 5.5 + 0.3 * k, 0.0)), 1.75 + 0.08 * k, rnd.uniform(-0.5, 0.5))
        caja("barra", (x - 0.1, 7.0, 1.55), (1.4, 0.03, 0.03), CROMO, col_fondo)
        colores = [(0.35, 0.08, 0.08), (0.1, 0.15, 0.3), (0.5, 0.45, 0.4), (0.08, 0.08, 0.08), (0.25, 0.3, 0.2)]
        for k in range(8):
            caja("prenda", (x - 0.65 + k * 0.17, 7.0, 1.12), (0.12, 0.4, 0.8), mat_simple("prenda%d%d" % (i, k), colores[(k + i) % 5], 0.85), col_fondo)
        for k in range(3):
            caja("repisa", (x - 0.9 + k * 0.9, 7.9, 1.0 + (k % 2) * 0.7), (0.7, 0.25, 0.04), ALUMINIO, col_fondo)
            caja("cajas", (x - 0.9 + k * 0.9, 7.9, 1.13 + (k % 2) * 0.7), (0.5, 0.2, 0.22), mat_simple("caja%d%d" % (i, k), colores[(k + 2 * i) % 5], 0.7), col_fondo)
    # segundo piso: baranda de vidrio y luces de techo
    caja("losa", (0, 4.0, 4.05), (30, 2.0, 0.3), mat_simple("losa", (0.25, 0.25, 0.26), 0.6), col_fondo)
    caja("baranda", (0, 3.0, 4.6), (30, 0.02, 0.8), VIDRIO, col_fondo)
    caja("pasamanos", (0, 3.0, 5.02), (30, 0.06, 0.06), CROMO, col_fondo)
    for x in np.arange(-6, 7, 2.0):
        caja("lampara", (x, 3.5, 3.88), (0.9, 0.25, 0.03), mat_simple("lampara", (1, 1, 1), 0.5, emis=(1.0, 0.95, 0.85), fuerza=1.6), col_fondo)


# ---------------------------------------------------------------- luz y cámara
def luces():
    w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.012, 0.02, 1)
    def luz(nombre, tipo, loc, rot, energia, color, tam=1.0):
        d = bpy.data.lights.new(nombre, tipo); d.energy = energia; d.color = color
        if tipo == "AREA": d.size = tam
        if tipo == "POINT": d.shadow_soft_size = tam
        o = bpy.data.objects.new(nombre, d); o.location = loc; o.rotation_euler = rot
        o.visible_camera = False
        if tipo == "POINT": o.visible_glossy = False; o.visible_transmission = False
        if tipo == "AREA": o.visible_glossy = False; o.visible_transmission = False
        esc.collection.objects.link(o)
    luz("clave", "AREA", (-4.5, -6, 7.5), (math.radians(45), 0, math.radians(-35)), 700, (1.0, 0.93, 0.85), 3.0)
    luz("contra", "AREA", (4.5, 4, 6), (math.radians(-40), math.radians(35), 0), 1100, (0.55, 0.7, 1.0), 2.5)
    luz("relleno", "AREA", (3, -8, 2.0), (math.radians(80), 0, math.radians(20)), 60, (0.7, 0.75, 1.0), 4.0)
    luz("nucleo", "POINT", tuple(NUCLEO + Vector((0, -0.5, 0))), (0, 0, 0), 70, (1.0, 0.15, 0.7), 0.3)
    luz("piso_magenta", "POINT", (0, -1.2, 0.5), (0, 0, 0), 18, (1.0, 0.2, 0.75), 0.5)


def camara():
    d = bpy.data.cameras.new("cam"); d.lens = float(os.environ.get("LENTE", "90")); d.sensor_width = 36; d.sensor_fit = "HORIZONTAL"
    o = bpy.data.objects.new("cam", d); esc.collection.objects.link(o)
    o.location = (0, -20, 2.1); o.rotation_euler = (math.radians(90), 0, 0)
    esc.camera = o


torso(); cabeza(); letrero(); astillas(); monton()
# los brazos van a su colección: se crean en la del jefe y se mueven
antes = set(col_jefe.objects)
brazo("I", (-1.42, 0.05, 3.1), ((-0.88, -0.12, 0.42), (0.18, -0.25, 0.85)), mano_abierta=False)
brazo("D", (1.42, 0.05, 3.1), ((0.75, -0.25, -0.45), (0.55, -0.35, -0.75)), mano_abierta=True)
for o in list(col_jefe.objects):
    if o not in antes:
        col_jefe.objects.unlink(o); col_brazos.objects.link(o)
ESC_JEFE = 0.86
actualizar()
for o in list(col_jefe.objects) + list(col_brazos.objects):
    o.matrix_world = Matrix.Scale(ESC_JEFE, 4) @ o.matrix_world
NUCLEO = NUCLEO * ESC_JEFE
tienda(); luces(); camara()

esc.render.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = MUESTRAS
esc.cycles.use_denoising = True
esc.cycles.max_bounces = 8; esc.cycles.transmission_bounces = 8; esc.cycles.glossy_bounces = 4
esc.render.resolution_x = 320 * ESCALA; esc.render.resolution_y = 224 * ESCALA
esc.render.image_settings.file_format = "PNG"
esc.view_settings.view_transform = "AgX"
esc.view_settings.look = "AgX - Punchy"
esc.view_settings.exposure = -0.3
esc.render.threads_mode = "AUTO"

# 1) la escena entera
esc.render.film_transparent = False
esc.render.filepath = os.path.join(OUT, "escena.png")
bpy.ops.render.render(write_still=True)
# 2) capas para la Genesis: fondo (plano A), cuerpo con su montón (plano B) y brazos (sprites)
vl = esc.view_layers[0]
lc = vl.layer_collection.children
esc.render.film_transparent = True
esc.render.image_settings.color_mode = "RGBA"
def capa(nombre, ver, tapa):
    for c in ("fondo", "jefe", "brazos"):
        lc[c].exclude = c not in ver and c not in tapa
        lc[c].holdout = c in tapa
    esc.render.filepath = os.path.join(OUT, nombre + ".png")
    bpy.ops.render.render(write_still=True)
capa("fondo", ["fondo"], [])
capa("cuerpo", ["jefe"], ["fondo"])
capa("brazos", ["brazos"], ["fondo", "jefe"])
print("listo", OUT)
