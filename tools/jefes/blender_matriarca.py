#!/usr/bin/env python3
"""La Matriarca Basalto (Gorgona Cristalina), jefe de las Cuevas (idea de Edwin, 17 dic), en el estilo realista de
los jefes aprobados. Su imagen de concepto es la dirección de arte; el modelo es propio.

Arena (fase 1): la cámara abisal. SERA en una cornisa de roca a la izquierda, un pilar roto en medio sobre la grieta
con lava al fondo, otra cornisa a la derecha, estalactitas colosales y cristales ámbar que dan luz. La bestia cuelga
de la bóveda: cefalotórax de placas de obsidiana agrietada con seis ojos ámbar, patas segmentadas clavadas en el
techo, dos pinzas excavadoras enormes que bajan hacia SERA, cristales de cuarzo en los hombros y el abdomen colgante,
translúcido, con el magma brillando entre las placas.

Misma escala y cámara que los otros jefes: 1 m = 40 px en y=0, cámara 90 mm a 20 m, suelo en la fila 196.
Uso: python3 tools/jefes/blender_matriarca.py SALIDA_DIR [muestras] [escala]
Capas: escena.png, fondo.png (pared del fondo y estalactitas lejanas: plano B), cuerpo.png (cornisas, techo y
cuerpo entero, también lo que tapan las pinzas: plano A), pinzas.png (las dos pinzas: sprites), solo_jefe.png (máscara del cuerpo).
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mat_r"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(11)
AMBAR = (1.0, 0.55, 0.12)
MAGMA = (1.0, 0.35, 0.05)

esc = bl.nueva_escena()
col_fondo = bl.coleccion("fondo")
col_suelo = bl.coleccion("suelo")
col_jefe = bl.coleccion("jefe")
col_pinzas = bl.coleccion("pinzas")


# ---------------------------------------------------------------- materiales
def mat_obsidiana(nombre, grietas=1.0, escala=2.5, calor=0.0, base=((0.012, 0.012, 0.015), (0.05, 0.048, 0.052)), rugo=0.22):
    """Obsidiana: casi negra, brillante, con un poco de azul en los reflejos y grietas finas que brillan naranja."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 3.0, 6, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, base[0], base[1], 0.3, 0.75)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rugo
    b.inputs["Coat Weight"].default_value = 0.7
    b.inputs["Coat Roughness"].default_value = 0.12
    vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = escala
    l.new(tc.outputs["Object"], vo.inputs["Vector"])
    g = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.015)
    l.new(vo.outputs["Distance"], g.inputs["Fac"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.5; bu.invert = True
    l.new(g.outputs["Color"], bu.inputs["Height"]); l.new(bu.outputs["Normal"], b.inputs["Normal"])
    # solo parte de las grietas brilla (ruido grande), el resto queda negra
    r2 = bl.ruido(n, 0.8, 3, tc.outputs["Object"], l)
    mk = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.54, 0.64)
    l.new(r2.outputs["Fac"], mk.inputs["Fac"])
    em = bl.mate(n, l, "MULTIPLY", g.outputs["Color"], mk.outputs["Color"])
    em2 = bl.mate(n, l, "MULTIPLY", em.outputs["Value"], 2.4 * grietas)
    if calor:      # placa al rojo: brillo propio que varía con el ruido (más caliente abajo y en el centro)
        cal = bl.mate(n, l, "MULTIPLY", r2.outputs["Fac"], calor)
        em2 = bl.mate(n, l, "ADD", em2.outputs["Value"], cal.outputs["Value"])
    b.inputs["Emission Color"].default_value = (*MAGMA, 1)
    l.new(em2.outputs["Value"], b.inputs["Emission Strength"])
    return m


def mat_magma(nombre):
    """Abdomen translúcido: celdas de roca fundida oscura con los bordes al rojo blanco."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    rv = bl.ruido(n, 1.2, 4, tc.outputs["Object"], l)
    vm = n.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs["Scale"].default_value = 0.6
    l.new(rv.outputs["Color"], vm.inputs[0])
    va = n.new("ShaderNodeVectorMath"); va.operation = "ADD"
    l.new(tc.outputs["Object"], va.inputs[0]); l.new(vm.outputs["Vector"], va.inputs[1])
    vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 3.6
    l.new(va.outputs["Vector"], vo.inputs["Vector"])
    vc = n.new("ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value = 3.6      # cada celda arde distinto
    l.new(va.outputs["Vector"], vc.inputs["Vector"])
    cc = bl.rampa(n, (0.25, 0.25, 0.25), (1.4, 1.4, 1.4), 0.2, 0.9)
    l.new(vc.outputs["Color"], cc.inputs["Fac"])
    c = bl.rampa(n, (1.0, 0.45, 0.06), (0.28, 0.05, 0.01), 0.0, 0.06)
    l.new(vo.outputs["Distance"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    l.new(c.outputs["Color"], b.inputs["Emission Color"])
    s0 = bl.rampa(n, (1, 1, 1), (0.12, 0.12, 0.12), 0.0, 0.05)
    l.new(vo.outputs["Distance"], s0.inputs["Fac"])
    s = n.new("ShaderNodeMix"); s.data_type = "RGBA"; s.blend_type = "MULTIPLY"; s.inputs[0].default_value = 1.0
    l.new(s0.outputs["Color"], s.inputs[6]); l.new(cc.outputs["Color"], s.inputs[7])
    # zonas que arden más (ruido grande): el abdomen no brilla parejo
    rz = bl.ruido(n, 0.9, 2, tc.outputs["Object"], l)
    zr = bl.rampa(n, (0.35, 0.35, 0.35), (1.6, 1.6, 1.6), 0.4, 0.65)
    l.new(rz.outputs["Fac"], zr.inputs["Fac"])
    s1 = bl.mate(n, l, "MULTIPLY", s.outputs[2], zr.outputs["Color"])
    s2 = bl.mate(n, l, "MULTIPLY", s1.outputs["Value"], 1.3)
    l.new(s2.outputs["Value"], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Coat Weight"].default_value = 0.6
    return m


def mat_roca(nombre, color=(0.16, 0.13, 0.1), escala=1.5):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, escala, 8, tc.outputs["Object"], l, 0.4)
    c = bl.rampa(n, tuple(x * 0.35 for x in color), color, 0.3, 0.75)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.9
    l.new(r.outputs["Fac"], bu.inputs["Height"]); l.new(bu.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def mat_roca_grieta(nombre, color=(0.12, 0.095, 0.075), escala=1.1, fuerza=2.2):
    """Roca de la cueva con vetas de lava finas: bordes de celdas de Voronoi, solo donde un ruido lo permite."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeNewGeometry")
    r = bl.ruido(n, escala, 8, tc.outputs["Position"], l, 0.4)
    c = bl.rampa(n, tuple(x * 0.35 for x in color), color, 0.3, 0.75)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.9
    l.new(r.outputs["Fac"], bu.inputs["Height"]); l.new(bu.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.85
    v = n.new("ShaderNodeTexVoronoi"); v.feature = "DISTANCE_TO_EDGE"; v.inputs["Scale"].default_value = 0.7
    l.new(tc.outputs["Position"], v.inputs["Vector"])
    g = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.035)
    l.new(v.outputs["Distance"], g.inputs["Fac"])
    mk = bl.ruido(n, 0.25, 2, tc.outputs["Position"], l, 0.0)
    mr = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.62, 0.68)
    l.new(mk.outputs["Fac"], mr.inputs["Fac"])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    l.new(g.outputs["Color"], mx.inputs[6]); l.new(mr.outputs["Color"], mx.inputs[7])
    b.inputs["Emission Color"].default_value = (*MAGMA, 1)
    k = n.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = fuerza
    l.new(mx.outputs[2], k.inputs[0]); l.new(k.outputs[0], b.inputs["Emission Strength"])
    return m


OBS = mat_obsidiana("obsidiana")
OBS_P = mat_obsidiana("obsidiana_pinza", grietas=0.6, escala=3.5)
OBS_C = mat_obsidiana("basalto_cabeza", grietas=0.8, escala=3.0, base=((0.022, 0.021, 0.024), (0.085, 0.08, 0.085)), rugo=0.3)
OBS_L = mat_obsidiana("obsidiana_pata", grietas=0.25, escala=4.5)
MAG = mat_magma("magma")
ROCA = mat_roca("roca", (0.3, 0.25, 0.2))
ROCA_M = mat_roca("roca_m", (0.2, 0.165, 0.13))
ROCA_OSC = mat_roca("roca_osc", (0.11, 0.09, 0.075), 1.0)
ROCA_F = mat_roca("roca_f", (0.09, 0.07, 0.055), 1.2)
CRISTAL = bl.mat_simple("cristal", (0.6, 0.22, 0.02), rough=0.12, emis=(1.0, 0.38, 0.02), fuerza=0.35)
ROCA_G = mat_roca_grieta("roca_grieta")
ROCA_GF = mat_roca_grieta("roca_grieta_f", (0.085, 0.067, 0.052), 0.8, 1.6)
TUNEL = bl.mat_simple("tunel", (0.01, 0.008, 0.006), rough=0.9)
def mat_ojo(nombre):
    """Ojo de ámbar: brilla al centro y se oscurece hacia el borde (capa de Fresnel), con barniz para el reflejo."""
    m, n, l, b = bl.nodos(nombre)
    lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    c = bl.rampa(n, (1.0, 0.52, 0.03), (0.22, 0.06, 0.0), 0.15, 0.75)
    l.new(lw.outputs["Facing"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"]); l.new(c.outputs["Color"], b.inputs["Emission Color"])
    e = bl.rampa(n, (0.45, 0.45, 0.45), (0.0, 0.0, 0.0), 0.1, 0.7)
    l.new(lw.outputs["Facing"], e.inputs["Fac"])
    l.new(e.outputs["Color"], b.inputs["Emission Strength"])
    b.inputs["Roughness"].default_value = 0.05
    b.inputs["Coat Weight"].default_value = 1.0
    return m


OJO = mat_ojo("ojo")
ARTIC = bl.mat_simple("articulacion", (0.05, 0.035, 0.03), rough=0.35, coat=0.5)
PLACA_C = mat_obsidiana("placa_caliente", grietas=2.0, escala=4.0, calor=0.35)
BRILLO = bl.mat_simple("brillo", (1.0, 0.95, 0.8), rough=0.1, emis=(1.0, 0.95, 0.8), fuerza=6.0)
LAVA = bl.mat_simple("lava", (1, 0.3, 0.02), emis=MAGMA, fuerza=2.5)


# ---------------------------------------------------------------- ayudas
PIEL = 0.88       # piel real del cuerpo respecto al radio dado: escamas (93 %) y cristales (85 %) quedan encajados


def metabolas(nombre, elementos, mat, col, res=0.06, umbral=0.3):
    mb = bpy.data.metaballs.new(nombre)
    mb.resolution = res; mb.render_resolution = res; mb.threshold = umbral
    ob = bpy.data.objects.new(nombre, mb)
    bpy.context.scene.collection.objects.link(ob)
    for tipo, c, s, g, r in elementos:
        e = mb.elements.new(); e.type = tipo; e.co = c; e.radius = r; e.stiffness = 2.0
        if tipo == "ELLIPSOID":       # con radio 1, rigidez 2 y umbral 0.3 la superficie queda al 68.4 % del tamaño:
            e.size_x, e.size_y, e.size_z = (v * PIEL / 0.684 for v in s)   # la piel real queda al 88 % del radio pasado
        elif tipo == "CAPSULE":
            e.size_x = s[0]
        e.rotation = Euler(tuple(math.radians(a) for a in g)).to_quaternion()
    bl.actualizar()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    o = bpy.data.objects.new(nombre + "_m", me)
    col.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o


def espina_curva(nombre, base, dir_, largo, r, mat, col, curva=0.3, atras=None, n=5):
    d = Vector(dir_).normalized()
    atras = Vector(atras).normalized() if atras else (Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, -1)))
    p = Vector(base)
    for i in range(n):
        q = p + (d * (1 - curva * i / n) + atras * curva * i / n).normalized() * (largo / n)
        bl.tubo(f"{nombre}_{i}", tuple(p), tuple(q), r * (1 - i / n) + 0.006, mat, col, lados=10, r2=r * (1 - (i + 1) / n) + 0.006)
        p = q
    return p


def placa(nombre, c, med, rot, mat, col):
    """Escama de obsidiana: elipsoide aplastado de pocas caras, así se ve tallada (facetas) y no como una caja."""
    ob = bl.esfera(nombre, c, 0.5, mat, col, esc=med, rot=rot, seg=8)
    for p in ob.data.polygons: p.use_smooth = False
    return ob


def racimo(c, n, tam, col, dir_=(0, 0, 1)):
    """Racimo de cristales de cuarzo: prismas de seis lados con punta, abiertos en abanico."""
    d0 = Vector(dir_).normalized()
    for k in range(n):
        d = (d0 + Vector((rnd.uniform(-0.6, 0.6), rnd.uniform(-0.4, 0.2), rnd.uniform(-0.6, 0.6)))).normalized()
        L = tam * rnd.uniform(0.6, 1.2)
        a = Vector(c) + Vector((rnd.uniform(-0.1, 0.1), rnd.uniform(-0.05, 0.05), rnd.uniform(-0.1, 0.1))) * tam * 2
        b = a + d * L * 0.75
        r = L * 0.18
        bl.tubo("cristal", tuple(a), tuple(b), r, CRISTAL, col, lados=6)
        bl.tubo("punta_c", tuple(b), tuple(b + d * L * 0.3), r, CRISTAL, col, lados=6, r2=0.005)


def racimo_en(c, ejes, th, ph, n, tam, col, hacia=0.0):
    """Racimo que nace dentro del cuerpo: la base queda al 85 % del radio del elipsoide y crece por la normal
    (así ningún cristal flota suelto, regla de armado)."""
    c = Vector(c)
    u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
    q = c + Vector((u.x * ejes[0], u.y * ejes[1], u.z * ejes[2])) * 0.85
    nrm = Vector((u.x / ejes[0], u.y / ejes[1], u.z / ejes[2])).normalized()
    racimo(tuple(q), n, tam, col, tuple(nrm + Vector((0, 0, hacia)))) 


def rugosa(ob, fuerza=0.25, escala=0.6, niveles=4, semilla=0):
    """Vuelve roca un objeto liso: subdivide y desplaza con ruido (bordes rotos, estratos)."""
    m = ob.modifiers.new("sub", "SUBSURF"); m.subdivision_type = "SIMPLE"; m.levels = niveles; m.render_levels = niveles
    t = bpy.data.textures.new(f"ruido_roca{semilla}", "CLOUDS"); t.noise_scale = escala; t.noise_depth = 3
    d = ob.modifiers.new("desp", "DISPLACE"); d.texture = t; d.strength = fuerza; d.mid_level = 0.5
    d.texture_coords = "GLOBAL"
    m2 = ob.modifiers.new("suave", "SUBSURF"); m2.levels = 1; m2.render_levels = 1
    return ob


# ---------------------------------------------------------------- la bestia
# v3 (17 dic): Edwin dijo que la v2 "parece una langosta, muy terrícola". Ahora sigue su dibujo: insecto colgado
# de la bóveda, cabeza ancha en cuña con racimo de ojos ámbar y colmillos, tórax de anillos con magma en las
# juntas, patas delgadas de nudos gruesos clavadas en el techo, dos patas raptoras con hoces dentadas (nada de
# pinzas) y una cola de anillos que baja a un saco de magma con escamas de obsidiana a un lado.
Y = 3.4            # plano medio del cuerpo (detrás de las cornisas)
HX, HZ = 0.1, 2.95   # referencia vieja (luces)
CAB = Vector((-2.3, Y - 0.15, 2.2))          # centro de la cabeza
CAB_R = (1.25, 1.1, 0.85)
SACO = Vector((3.0, Y + 0.5, 0.2))        # centro del saco de magma: se curva a la derecha y se apoya en la pared
SACO_R = (1.15, 1.0, 1.05)
# el saco es una cadena de tres elipsoides que dobla hacia la pared (arriba a la izquierda, abajo a la derecha)
SACO_EL = [(Vector((2.5, Y + 0.35, 1.15)), (0.9, 0.85, 0.82)), (SACO, SACO_R),
           (Vector((2.65, Y + 0.55, -0.75)), (0.85, 0.8, 0.75))]
MURO_Y = Y + 1.45     # cara de la pared de roca de la derecha
# segmentos del tórax: (centro, radios)
TOR = [(Vector((-1.2, Y, 2.45)), (0.65, 0.85, 0.65)), (Vector((-0.35, Y, 2.78)), (0.76, 0.95, 0.8)),
       (Vector((0.55, Y + 0.05, 3.02)), (0.8, 1.0, 0.84)), (Vector((1.4, Y + 0.1, 2.95)), (0.68, 0.88, 0.72))]


def escamas(c, ejes, filas, cols, th0, th1, ph0, ph1, tam, nombre, col, levanta=-18, plano=0.32, mat=None, afilada=False):
    """Escamas talladas sobre un elipsoide, orientadas por su normal y solapadas (la mitad queda dentro: nada flota)."""
    c = Vector(c)
    for i in range(filas):
        for j in range(cols):
            th = th0 + (th1 - th0) * (i + 0.5 * (j % 2)) / filas
            ph = ph0 + (ph1 - ph0) * j / max(1, cols - 1)
            u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
            q = c + Vector((u.x * ejes[0], u.y * ejes[1], u.z * ejes[2])) * 0.93
            nrm = Vector((u.x / ejes[0], u.y / ejes[1], u.z / ejes[2])).normalized()
            if afilada:
                ob = placa_afilada(f"{nombre}{i}{j}", tuple(q), tam * rnd.uniform(1.0, 1.4), tam * 0.75, tam * plano, mat or OBS, col)
            else:
                ob = placa(f"{nombre}{i}{j}", tuple(q), (tam * rnd.uniform(0.85, 1.15), tam * 0.8, tam * plano), (0, 0, 0), mat or OBS, col)
            ob.rotation_euler = nrm.to_track_quat("Z", "X").to_euler()
            ob.rotation_euler.rotate_axis("X", math.radians(levanta))


def placa_afilada(nombre, c, L, W, H, mat, col):
    """Escama de quitina afilada: rombo con cresta y la punta larga hacia atrás (eje x local), normal = z local."""
    v = [(0.65 * L, 0, 0.25 * H), (-0.35 * L, 0, 0), (0.05 * L, W / 2, 0), (0.05 * L, -W / 2, 0),
         (0.1 * L, 0, H), (0.1 * L, 0, -0.45 * H)]
    f = [(1, 3, 4), (3, 0, 4), (0, 2, 4), (2, 1, 4), (1, 5, 3), (3, 5, 0), (0, 5, 2), (2, 5, 1)]
    me = bpy.data.meshes.new(nombre); me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(nombre, me); col.objects.link(ob)
    ob.location = Vector(c); me.materials.append(mat)
    return ob


def sup(c, r, dx, dz, lado=-1):
    """Punto de la superficie de un elipsoide (c, r) que mira a la cámara (lado -1) en el desplazamiento dx, dz."""
    k = max(0.05, 1 - (dx / r[0]) ** 2 - (dz / r[2]) ** 2)
    return Vector((c.x + dx, c.y + lado * r[1] * math.sqrt(k), c.z + dz))


def hoja(nombre, a, b, ancho, grueso, mat, col):
    """Segmento plano de quitina de a a b, con la cara ancha hacia la cámara (facetado como las escamas)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    return placa(nombre, tuple((a + b) / 2), (d.length * 1.08, grueso, ancho), (0, -math.atan2(d.z, d.x), 0), mat, col)


def pata(nombre, puntos, radios, col, mat=None, nudo=1.25, placas=1):
    """Pata segmentada: tramos de quitina con un nudo oscuro y grueso en cada articulación (todo encajado)."""
    mat = mat or OBS_L
    pts = [Vector(p) for p in puntos]
    for i in range(len(pts) - 1):
        bl.tubo(f"{nombre}_t{i}", tuple(pts[i]), tuple(pts[i + 1]), radios[i], mat, col, lados=10, r2=radios[i + 1])
        # anillo de placa a media pieza
        if i < placas: hoja(f"{nombre}_p{i}", tuple(pts[i].lerp(pts[i + 1], 0.2)), tuple(pts[i].lerp(pts[i + 1], 0.75)),
             radios[i] * 2.3, radios[i] * 2.1, mat, col)
        if i > 0:
            bl.esfera(f"{nombre}_n{i}", tuple(pts[i]), radios[i] * nudo, ARTIC, col, seg=14)
    return pts[-1]


def cuerpo():
    J = col_jefe
    E = "ELLIPSOID"
    el = [(E, tuple(c), r, (0, 0, 0), 1.0) for c, r in TOR]
    D = Vector((-1, 0, -0.6)).normalized()          # eje de la cabeza: baja hacia SERA
    CABEZA = [(CAB + Vector((0.45, 0.05, 0.25)), (0.95, 0.95, 0.75)), (CAB, (0.85, 0.85, 0.62)),
              (CAB + D * 0.75, (0.6, 0.62, 0.42)), (CAB + D * 1.2, (0.34, 0.4, 0.27))]
    el += [(E, tuple(c), r, (0, math.radians(-28), 0), 1.0) for c, r in CABEZA]
    metabolas("torax", el, OBS, J)
    # tórax: cada anillo lleva una banda de escamas y entre anillo y anillo asoma un aro de magma
    for k, (c, r) in enumerate(TOR):
        escamas(c, r, 3, 7, 0.1, 1.75, -0.3, 3.4, 0.62 * r[2] + 0.12, f"tor{k}", J, levanta=-25)
    # cabeza: escamas afiladas en capas, con la punta hacia atrás y arriba, que rompen el contorno (nada redondo)
    for k, (c, r) in enumerate(CABEZA):
        escamas(c, r, 3 if k < 2 else 2, 7, 0.05, 1.45, -0.3, 3.4, 0.72 * r[2] + 0.12, f"cab{k}", J,
                levanta=-42, plano=0.55, mat=OBS_C, afilada=True)
        escamas(c, r, 1, 6, 2.2, 2.4, 0.5, 2.6, 0.55 * r[2] + 0.08, f"quij{k}", J, levanta=-35, plano=0.5, mat=OBS_C, afilada=True)
    # cuernos del cráneo hacia atrás, como púas de la cresta
    for k in range(4):
        c = CAB + Vector((0.9 - 0.45 * k, -0.15, 0.55 - 0.12 * k))
        espina_curva(f"cuerno{k}", tuple(c), (1, -0.1, 0.55), 0.75 - 0.1 * k, 0.12, OBS_P, J, 0.25, atras=(0, 0, 1), n=4)

    def frente(x, z):
        """y de la cara que mira a la cámara en (x, z): la más adelantada de los elipsoides de la cabeza."""
        mejor = None
        R = Matrix.Rotation(math.radians(-28), 3, "Y")
        for c, r in CABEZA:
            l_ = R.transposed() @ Vector((x - c.x, 0, z - c.z))
            k_ = 1 - (l_.x / (r[0] * PIEL)) ** 2 - (l_.z / (r[2] * PIEL)) ** 2
            if k_ > 0.02:
                y = c.y - r[1] * PIEL * math.sqrt(k_)
                mejor = y if mejor is None else min(mejor, y)
        return mejor
    # racimo de ojos: dos grandes arriba y atrás, y una fila de chicos que baja hacia el hocico; cada uno con su
    # cuenca oscura, ceja de placas afiladas encima y un brillo, para que se lean bien definidos
    for k, (dx, dz, r) in enumerate(((0.55, 0.22, 0.27), (0.0, -0.02, 0.23), (-0.4, -0.24, 0.14), (-0.72, -0.42, 0.11),
                                     (0.38, -0.3, 0.11), (-0.32, 0.2, 0.1))):
        x, z = CAB.x + dx, CAB.z + dz
        y = frente(x, z)
        c = Vector((x, y + 0.04, z))
        bl.esfera("aro_ojo", tuple(c + Vector((0, 0.06, 0))), r * 1.45, ARTIC, J, esc=(1, 0.4, 1))
        bl.esfera("ojo", tuple(c), r, OJO, J, esc=(1, 0.7, 1))
        bl.esfera("brillo", tuple(c + Vector((-r * 0.3, -r * 0.6, r * 0.35))), r * 0.28, BRILLO, J)
        if r > 0.2:
            ob = placa_afilada(f"ceja{k}", tuple(c + Vector((0.05, -0.05, r * 1.05))), r * 2.6, r * 1.3, r * 0.7, OBS_C, J)
            ob.rotation_euler = (math.radians(-80), math.radians(-15), 0)
    # colmillos: cuatro quelíceros curvos con un diente, y dos palpos de tres tramos con garfio
    boca = CAB + D * 0.9 + Vector((0.2, -0.2, -0.3))
    for (dx, dy, L) in ((0.0, -0.1, 0.75), (0.35, -0.05, 0.68), (-0.2, 0.45, 0.6), (0.3, 0.5, 0.55)):
        b = boca + Vector((dx, dy, 0.1))
        p = espina_curva(f"colm{dx}{dy}", tuple(b), (-0.2, 0, -1), L, 0.12, OBS_C, J, 0.5, atras=(1, 0, 0), n=5)
        espina_curva(f"diente{dx}{dy}", tuple(b + Vector((-0.05, 0, -L * 0.45))), (1, 0, -0.3), 0.16, 0.04, OBS_C, J, 0.1, n=2)
    for s in (-0.25, 0.35):
        a = boca + Vector((0.35, s, 0.15))
        fin = pata(f"palpo{s}", [a, a + Vector((-0.1, 0, -0.5)), a + Vector((-0.6, 0, -0.8))], [0.1, 0.085, 0.06], J, OBS_C, 1.3)
        espina_curva(f"garfio_p{s}", tuple(fin), (-0.6, 0, -0.5), 0.38, 0.06, OBS_C, J, 0.7, atras=(1, 0, 0), n=4)
    # patas de anclaje: nacen del lomo, suben a una rodilla nudosa y se clavan en la bóveda
    for k, (bx, by, kx, kz, tx) in enumerate(((-0.9, -0.5, -1.65, 4.4, -2.3), (0.55, -0.55, 0.45, 4.85, 0.7),
                                              (-0.2, 0.6, -0.75, 4.75, -1.05), (1.15, 0.65, 1.55, 4.9, 2.05))):
        base = Vector((bx, Y + by, 3.05 + 0.15 * math.cos(bx)))
        rod = Vector((kx, Y + by * 1.2, kz))
        techo_ = Vector((tx, Y + by * 1.1, 6.5))
        pata(f"ancla{k}", [base, rod, rod.lerp(techo_, 0.5), techo_], [0.21, 0.17, 0.14, 0.1], J, nudo=1.45)
        for t in (0.35, 0.7):
            p = rod.lerp(techo_, t)
            espina_curva(f"pua{k}{t}", tuple(p + Vector((0, -0.08, 0))), (0.5, -0.3, -1), 0.22, 0.04, OBS_P, J, 0.2, n=3)
    # dos patas que se arquean a la derecha y bajan con garfio (como en el dibujo)
    for k, (by, kx, kz, fx, fz) in enumerate(((-0.35, 3.1, 4.05, 4.0, 3.25), (0.5, 3.55, 3.65, 4.25, 2.55))):
        base = Vector((1.75, Y + by, 3.05 - 0.2 * k))
        rod = Vector((kx, Y + by, kz)); fin = Vector((fx, Y + by, fz))
        pata(f"arco{k}", [base, base.lerp(rod, 0.55) + Vector((0, 0, 0.15)), rod, fin], [0.18, 0.16, 0.13, 0.08], J, nudo=1.3)
        espina_curva(f"garra_d{k}", tuple(fin), (0.5, 0.4, -1), 0.6, 0.08, OBS_P, J, 0.55, atras=(-1, 0, 0), n=4)
        espina_curva(f"espolon_d{k}", tuple(rod.lerp(fin, 0.6)), (-0.6, 0, -0.4), 0.25, 0.04, OBS_P, J, 0.3, n=3)
    # cristales: corona en los hombros y fila por el lomo, y el collar que cuelga bajo el tórax
    for (k, th, ph, n, tam) in ((1, 0.35, 1.3, 4, 0.42), (2, 0.25, 1.7, 5, 0.5), (3, 0.3, 1.4, 5, 0.45),
                                (0, 0.6, 1.5, 4, 0.36), (2, 0.55, 1.1, 3, 0.32)):
        racimo_en(TOR[k][0], TOR[k][1], th, ph, n, tam, J)
    # collar: una barba de cristales chicos que cuelga bajo todo el tórax (como en su hoja)
    for k in range(4):
        for ph in (1.25, 1.55, 1.85):
            racimo_en(TOR[k][0], TOR[k][1], 2.6 + 0.08 * (ph - 1.55), ph, 4, 0.4, J, hacia=-1.2)
    racimo_en(CAB + Vector((0.55, 0.05, 0.35)), (0.85, 0.85, 0.6), 0.4, 1.4, 4, 0.4, J)
    # cola: anillos que salen de atrás del tórax y doblan a la derecha, hacia la pared
    cola = [(Vector((1.75, Y + 0.05, 2.35)), 0.55), (Vector((2.2, Y + 0.15, 2.05)), 0.55),
            (Vector((2.45, Y + 0.25, 1.65)), 0.58)]
    metabolas("cola", [(E, tuple(c), (r, r * 1.1, r * 0.7), (0, math.radians(25), 0), 1.0) for c, r in cola], OBS, J)
    for k, (c, r) in enumerate(cola):
        escamas(c, (r, r * 1.1, r * 0.7), 2, 7, 0.4, 1.9, -0.3, 3.4, r * 0.75, f"cola{k}", J, levanta=-30, plano=0.45, afilada=True)
    # saco de magma: cadena de tres elipsoides que se curva y se apoya en la pared; celdas incandescentes,
    # escamas de obsidiana sobre el lomo (arriba y a la derecha) y espinas hacia la pared
    metabolas("saco", [(E, tuple(c), r, (0, 0, 0), 1.0) for c, r in SACO_EL], MAG, J)
    for k in range(26):
        c, r = SACO_EL[k % 3]
        th = rnd.uniform(0.2, 2.2); ph = rnd.uniform(1.7, 3.6)
        u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
        q = c + Vector((u.x * r[0], u.y * r[1], u.z * r[2])) * 0.9
        nrm = Vector((u.x / r[0], u.y / r[1], u.z / r[2])).normalized()
        t_ = rnd.uniform(0.4, 0.75)
        ob = placa_afilada(f"saco_e{k}", tuple(q), t_ * 1.2, t_ * rnd.uniform(0.6, 0.9), 0.14, OBS, J)
        ob.rotation_euler = nrm.to_track_quat("Z", "X").to_euler()
        ob.rotation_euler.rotate_axis("Z", rnd.uniform(0, 3.1))
        ob.rotation_euler.rotate_axis("X", math.radians(-12))
    for k in range(5):
        c, r = SACO_EL[min(2, k // 2)]
        th = 0.7 + 0.35 * k
        u = Vector((math.sin(th), 0.2, math.cos(th)))
        q = c + Vector((u.x * r[0], u.y * r[1], u.z * r[2])) * 0.9
        espina_curva(f"espina_s{k}", tuple(q), tuple(u + Vector((0, 0.3, 0.3))), 0.4, 0.09, OBS_P, J, 0.35, n=4)
    racimo_en(SACO_EL[1][0], SACO_EL[1][1], 1.2, 0.4, 3, 0.35, J)
    c, r = SACO_EL[2]
    punta = c + Vector((-0.35, -0.1, -r[2] * 0.7))
    espina_curva("aguijon", tuple(punta), (-0.6, -0.1, -1), 0.9, 0.22, OBS_P, J, 0.55, atras=(-1, 0, 0.3), n=6)
    # pared de roca de la derecha donde se apoya el saco (plano B), con grietas de lava
    muro = rugosa(bl.caja("muro_der", (6.4, MURO_Y + 1.0, 0.8), (6.0, 2.0, 11.0), ROCA_G, col_fondo, bisel=0.2), 0.7, 0.8, 5)
    bl.luz("muro_luz", "POINT", (SACO.x + 0.9, MURO_Y - 0.9, SACO.z + 0.3), (0, 0, 0), 650, MAGMA, 0.6)   # el saco alumbra la pared


def raptora(nombre, raiz, rodilla, punta, garfios, col):
    """Pata raptora de mantis: fémur grueso, nudo, tibia plana con fila de dientes y la hoz curva al final."""
    raiz, rodilla, punta = Vector(raiz), Vector(rodilla), Vector(punta)
    bl.esfera(f"{nombre}_coxa", tuple(raiz), 0.24, ARTIC, col, seg=14)
    bl.tubo(f"{nombre}_fem", tuple(raiz), tuple(rodilla), 0.19, OBS_P, col, lados=10, r2=0.16)
    hoja(f"{nombre}_femp", tuple(raiz.lerp(rodilla, 0.1)), tuple(raiz.lerp(rodilla, 0.85)), 0.42, 0.36, OBS_P, col)
    bl.esfera(f"{nombre}_rod", tuple(rodilla), 0.22, ARTIC, col, seg=14)
    bl.tubo(f"{nombre}_tib", tuple(rodilla), tuple(punta), 0.14, OBS_P, col, lados=10, r2=0.09)
    hoja(f"{nombre}_hoja", tuple(rodilla.lerp(punta, 0.05)), tuple(rodilla.lerp(punta, 0.95)), 0.5, 0.26, OBS_P, col)
    d = (punta - rodilla).normalized()
    filo = Vector((-d.z, 0, d.x))       # perpendicular en el plano de la pantalla
    for (lado, dir_hoz, L) in garfios:
        f = filo * lado
        for t in (0.25, 0.4, 0.55, 0.7, 0.85):       # dientes de sierra en el filo
            p = rodilla.lerp(punta, t) + f * 0.12
            espina_curva(f"{nombre}_d{t}{lado}", tuple(p), tuple(f + d * 0.6), 0.28, 0.06, OBS_P, col, 0.15, n=2)
        # la hoz: garfio largo que nace de la punta y se curva hacia el filo
        espina_curva(f"{nombre}_hoz{lado}", tuple(punta), tuple(Vector(dir_hoz)), L, 0.2, OBS_P, col, 0.6, atras=tuple(f), n=6)
    bl.esfera(f"{nombre}_punta", tuple(punta), 0.12, ARTIC, col, seg=12)


def brazos():
    P = col_pinzas
    # la de abajo baja hacia SERA: hoz larga con la punta curvada hacia arriba
    raptora("rap_cerca", (-1.45, Y - 0.85, 1.75), (-0.85, Y - 1.25, 1.05), (-2.35, Y - 1.45, 1.0),
            [(1, (-1, 0, 0.35), 1.05)], P)
    # la de arriba se abre a la izquierda y baja con dos garfios (como en el dibujo)
    raptora("rap_lejos", (-1.95, Y + 0.25, 2.85), (-2.95, Y + 0.15, 3.65), (-3.75, Y + 0.05, 2.35),
            [(-1, (0.25, 0, -1), 0.75), (1, (-0.2, 0, -1), 0.55)], P)


# ---------------------------------------------------------------- la cámara abisal
# v4 (17 dic): sigue la hoja de referencia de Edwin: cornisas de basalto en columnas con la cara rajada, estalactitas
# con aristas, un túnel oscuro de arcos al fondo, paredes con vetas de lava finas, cristales en las cornisas y lava abajo.
def estalactita(nombre, x, y, z, L, r, mat, col):
    """Estalactita con aristas: un cono principal de siete caras y dos menores pegados a sus lados (nada flota)."""
    jx = rnd.uniform(-0.15, 0.15)
    bl.tubo(nombre, (x, y, z), (x + jx, y, z - L), r, mat, col, lados=7, r2=0.02)
    for lado in (-1, 1):
        if rnd.random() < 0.3: continue
        a = Vector((x + lado * r * 0.55, y + rnd.uniform(-0.1, 0.1), z - L * rnd.uniform(0.05, 0.2)))
        bl.tubo(nombre + "_l", tuple(a), tuple(a + Vector((lado * 0.08, 0, -L * rnd.uniform(0.35, 0.55)))),
                r * 0.5, mat, col, lados=6, r2=0.015)


def basalto(nombre, x0, x1, ztop, y0, y1, col, var=0.06, mat=None):
    """Escalón de roca como en su caverna: losa de arriba casi plana y la cara del frente hecha de bloques
    verticales rajados, con el labio de arriba un poco salido (se lee como cornisa, no como caja)."""
    mat = mat or ROCA
    rugosa(bl.caja(nombre, ((x0 + x1) / 2, (y0 + y1) / 2 + 0.1, ztop - 1.6), (x1 - x0, y1 - y0, 3.2), mat, col, bisel=0.15),
           0.1 + var, 0.9, 4, semilla=int(abs(x0) * 7))
    x = x0
    while x < x1 - 0.2:
        w = rnd.uniform(0.45, 0.8)
        h = rnd.uniform(0.9, 1.6)
        rugosa(bl.caja(nombre + "_bloque", (x + w / 2, y0 + 0.05, ztop - 0.12 - h / 2), (w * 0.94, 0.55, h),
                       ROCA_M if mat is ROCA else ROCA_OSC, col, rot=(0, math.radians(rnd.uniform(-4, 4)), 0), bisel=0.1),
               0.1, 0.45, 3, semilla=int(x * 13) % 97)
        x += w


def piso_roto(x0, x1, ztop, y0, y1, col):
    """Piso de losas rotas: cuatro placas con rendijas por donde se ve la lava de abajo."""
    cortes = [x0] + sorted(rnd.uniform(x0 + 0.8, x1 - 0.8) for _ in range(3)) + [x1]
    for a, b in zip(cortes, cortes[1:]):
        rugosa(bl.caja("losa_piso", ((a + b) / 2, (y0 + y1) / 2, ztop - 0.4), (b - a - 0.09, y1 - y0, 0.8), ROCA, col,
                       rot=(0, 0, math.radians(rnd.uniform(-3, 3))), bisel=0.05), 0.12, 0.5, 3)
    bl.caja("lava_piso", ((x0 + x1) / 2, (y0 + y1) / 2, ztop - 0.75), (x1 - x0, y1 - y0, 0.1), LAVA, col)
    bl.luz("lava_piso_luz", "POINT", ((x0 + x1) / 2, y0 + 0.5, ztop + 0.3), (0, 0, 0), 120, MAGMA, 1.0)


def camara_abisal():
    S, F = col_suelo, col_fondo
    # cornisas escalonadas a los dos lados (como su caverna): la de abajo en el plano A, las de atrás en el B
    basalto("cornisa_izq", -9.0, -2.6, 0.0, -0.5, 2.0, S, 0.03)       # SERA camina aquí: cara de arriba casi plana
    basalto("escalon_izq2", -9.0, -3.7, 1.15, 2.0, 4.0, F, mat=ROCA_M)
    basalto("escalon_izq3", -9.0, -4.6, 2.35, 4.0, 6.0, F, mat=ROCA_M)
    basalto("cornisa_der", 3.4, 9.0, 0.1, -0.5, 2.0, S)
    basalto("escalon_der2", 4.3, 9.0, 1.3, 2.0, 4.0, F, mat=ROCA_M)
    # piso del medio, más bajo, roto con lava en las rendijas
    piso_roto(-2.6, 3.4, -0.35, -0.5, 3.0, S)
    # cristales ámbar en las cornisas y en las paredes del túnel (luz)
    for (x, y, z, n, t, c_) in ((-3.3, 1.0, 0.05, 6, 0.5, S), (-5.0, 3.2, 1.15, 5, 0.6, F), (-6.3, 5.0, 2.35, 5, 0.65, F),
                                (5.2, 1.2, 0.1, 6, 0.55, S), (5.6, 3.0, 1.3, 5, 0.6, F), (-3.3, 9.0, 0.3, 6, 0.7, F),
                                (3.4, 9.3, 1.2, 5, 0.65, F), (-2.4, 10.5, 3.2, 4, 0.6, F), (1.8, 10.8, -0.2, 4, 0.55, F)):
        racimo((x, y, z), n, t, c_)
        bl.luz("luz_cristal", "POINT", (x + 0.3, y - 1.2, z + 1.0), (0, 0, 0), (22 if c_ is S else 60) * t, AMBAR, 0.3)
    # bóveda: losa del techo con estalactitas con aristas (las cercanas en el plano A, las lejanas en el B)
    rugosa(bl.caja("boveda", (0, 5.5, 7.0), (24, 10, 1.6), ROCA_OSC, S, bisel=0.2), 0.8, 1.2)
    for k in range(22):
        x = rnd.uniform(-8, 8)
        if -2.8 < x < 3.2 and rnd.random() < 0.75: continue      # deja ver al jefe
        y = rnd.uniform(1.0, 3.0)
        estalactita("estalactita", x, y, 6.4, rnd.uniform(1.4, 3.0), rnd.uniform(0.3, 0.55), ROCA_M, S)
    for k in range(20):
        x = rnd.uniform(-9, 9); y = rnd.uniform(6.5, 9.5)
        estalactita("estalactita_f", x, y, 8.0, rnd.uniform(1.8, 4.2), rnd.uniform(0.4, 0.85), ROCA_OSC, F)
    # el túnel del fondo: arcos de roca cada vez más chicos y oscuros que se meten en la montaña
    for (yk, R_, mat) in ((8.6, 4.6, ROCA_G), (10.2, 3.7, ROCA_GF), (11.6, 2.9, ROCA_F)):
        for k in range(18):
            a = math.radians(-20 + 220 * k / 17)
            x = math.cos(a) * R_ * 1.05; z = 1.2 + math.sin(a) * R_ * 1.1
            ob = bl.esfera("arco", (x, yk + rnd.uniform(-0.3, 0.3), z), R_ * 0.3, mat, F,
                           esc=(rnd.uniform(0.9, 1.3), 0.7, rnd.uniform(0.9, 1.4)), seg=8)
            for p in ob.data.polygons: p.use_smooth = False
    bl.esfera("tunel", (0, 12.2, 1.4), 1.0, TUNEL, F, esc=(3.4, 0.3, 3.6), seg=20)
    bl.luz("tunel_luz", "POINT", (0, 11.0, -1.5), (0, 0, 0), 120, MAGMA, 0.5)
    for (x, z, w_, h) in ((-7.6, 2.0, 4.0, 11.0), (-5.0, 6.5, 6.0, 2.5), (5.0, 6.8, 6.0, 2.5)):
        rugosa(bl.caja("pared_lado", (x, 7.5, z), (w_, 3.0, h), ROCA_G, F), 1.0, 0.9, 4)
    global PARED
    PARED = rugosa(bl.caja("pared_f", (0, 12.5, 2), (40, 1, 20), ROCA_F, F), 1.6, 0.9, 6)


cuerpo()
brazos()
camara_abisal()

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.022, 1)
# un haz de luz polvorienta que baja por una grieta del techo arriba a la izquierda
bl.luz("haz", "SPOT", (-5, -2, 12), (math.radians(25), math.radians(-25), 0), 5000, (1.0, 0.85, 0.62), 0.5)
bl.luz("relleno", "AREA", (-3, -14, 5), (math.radians(70), 0, math.radians(-10)), 500, (0.9, 0.8, 0.7), 10)
bl.luz("clave", "AREA", (-6, -6, 11), (math.radians(40), math.radians(-25), 0), 2800, (0.88, 0.9, 0.95), 3)
# el magma del abdomen y los cristales alumbran el cuerpo desde abajo y de lado
bl.luz("magma", "POINT", (SACO.x - 1.4, Y - 1.9, SACO.z + 1.7), (0, 0, 0), 250, MAGMA, 0.6)
bl.luz("lava_fondo", "AREA", (1.0, 3.0, -2.0), (0, 0, 0), 150, MAGMA, 6)
bl.luz("cristal_izq", "POINT", (-3.0, -0.8, 1.6), (0, 0, 0), 120, AMBAR, 0.3)
bl.luz("cristal_der", "POINT", (4.6, -0.6, 1.6), (0, 0, 0), 120, AMBAR, 0.3)
bl.luz("ojos", "POINT", (CAB.x - 0.4, Y - 2.4, CAB.z), (0, 0, 0), 40, (1.0, 0.6, 0.1), 0.2)
bl.luz("pared", "AREA", (0, 4, 4), (math.radians(-90), 0, 0), 0, (1.0, 0.7, 0.4), 14)
bl.luz("borde_frio", "AREA", (-2, 9, 6), (math.radians(-60), math.radians(-15), 0), 2500, (0.6, 0.7, 0.9), 4)
bl.luz("borde_calido", "AREA", (5, 8, 2), (math.radians(-80), math.radians(30), 0), 900, (1.0, 0.55, 0.2), 4)
bl.camara((float(os.environ.get("CAMX", "0.0")), -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", 90)))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=float(os.environ.get("EXPO", "-0.2")),
                     look="AgX - Medium High Contrast")

bl.render(os.path.join(OUT, "escena.png"), transparente=True)
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
cols = ["fondo", "suelo", "jefe", "pinzas"]
bl.capas(OUT, cols,
         [("fondo.png", ["fondo"], ["suelo", "jefe", "pinzas"]),
          ("cuerpo.png", ["suelo", "jefe"], []),        # cuerpo entero detrás de las pinzas: si se mueven no abren huecos
          ("pinzas.png", ["pinzas"], ["suelo", "jefe"]),
          ("solo_jefe.png", ["jefe"], ["suelo", "pinzas"])])
print("listo", OUT)
