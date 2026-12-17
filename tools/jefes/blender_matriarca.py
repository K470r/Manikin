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
def mat_obsidiana(nombre, grietas=1.0, escala=2.5, calor=0.0):
    """Obsidiana: casi negra, brillante, con un poco de azul en los reflejos y grietas finas que brillan naranja."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 3.0, 6, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, (0.012, 0.012, 0.015), (0.05, 0.048, 0.052), 0.3, 0.75)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.22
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


OBS = mat_obsidiana("obsidiana")
OBS_P = mat_obsidiana("obsidiana_pinza", grietas=0.6, escala=3.5)
OBS_L = mat_obsidiana("obsidiana_pata", grietas=0.25, escala=4.5)
MAG = mat_magma("magma")
ROCA = mat_roca("roca")
ROCA_OSC = mat_roca("roca_osc", (0.11, 0.09, 0.075), 1.0)
ROCA_F = mat_roca("roca_f", (0.09, 0.07, 0.055), 1.2)
CRISTAL = bl.mat_simple("cristal", (0.6, 0.22, 0.02), rough=0.12, emis=(1.0, 0.38, 0.02), fuerza=0.35)
TUNEL = bl.mat_simple("tunel", (0.01, 0.008, 0.006), rough=0.9)
OJO = bl.mat_simple("ojo", (0.9, 0.45, 0.02), rough=0.05, coat=1.0, emis=(1.0, 0.5, 0.02), fuerza=0.4)
ARTIC = bl.mat_simple("articulacion", (0.05, 0.035, 0.03), rough=0.35, coat=0.5)
PLACA_C = mat_obsidiana("placa_caliente", grietas=2.0, escala=4.0, calor=0.35)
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
SACO = Vector((1.25, Y - 0.05, -0.1))        # centro del saco de magma
SACO_R = (1.2, 1.05, 1.5)
# segmentos del tórax: (centro, radios)
TOR = [(Vector((-1.25, Y, 2.5)), (0.62, 0.8, 0.62)), (Vector((-0.45, Y, 2.72)), (0.72, 0.95, 0.75)),
       (Vector((0.45, Y + 0.05, 2.9)), (0.78, 1.0, 0.82)), (Vector((1.35, Y + 0.1, 2.95)), (0.75, 0.95, 0.78)),
       (Vector((2.15, Y + 0.1, 2.85)), (0.58, 0.75, 0.6))]


def escamas(c, ejes, filas, cols, th0, th1, ph0, ph1, tam, nombre, col, levanta=-18, plano=0.32, mat=None):
    """Escamas talladas sobre un elipsoide, orientadas por su normal y solapadas (la mitad queda dentro: nada flota)."""
    c = Vector(c)
    for i in range(filas):
        for j in range(cols):
            th = th0 + (th1 - th0) * (i + 0.5 * (j % 2)) / filas
            ph = ph0 + (ph1 - ph0) * j / max(1, cols - 1)
            u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
            q = c + Vector((u.x * ejes[0], u.y * ejes[1], u.z * ejes[2])) * 0.93
            nrm = Vector((u.x / ejes[0], u.y / ejes[1], u.z / ejes[2])).normalized()
            ob = placa(f"{nombre}{i}{j}", tuple(q), (tam * rnd.uniform(0.85, 1.15), tam * 0.8, tam * plano), (0, 0, 0), mat or OBS, col)
            ob.rotation_euler = nrm.to_track_quat("Z", "X").to_euler()
            ob.rotation_euler.rotate_axis("X", math.radians(levanta))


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
    el += [(E, tuple(CAB), CAB_R, (0, math.radians(12), 0), 1.0),                       # cabeza en cuña
           (E, tuple(CAB + Vector((0.55, 0.05, 0.35))), (0.85, 0.85, 0.6), (0, math.radians(-10), 0), 1.0),  # frente alta
           (E, tuple(CAB + Vector((-0.75, -0.05, -0.3))), (0.55, 0.6, 0.42), (0, math.radians(20), 0), 1.0)]  # hocico
    metabolas("torax", el, OBS, J)
    # tórax: cada anillo lleva una banda de escamas y entre anillo y anillo asoma un aro de magma
    for k, (c, r) in enumerate(TOR):
        escamas(c, r, 3, 7, 0.1, 1.75, -0.3, 3.4, 0.62 * r[2] + 0.12, f"tor{k}", J, levanta=-25)
    # cabeza: escamas grandes y angulosas en capas (tejado de pizarra), con aristas que apuntan atrás y arriba
    escamas(CAB + Vector((0.2, 0, 0.1)), (1.35, 1.13, 0.93), 5, 7, 0.05, 1.55, -0.25, 3.4, 0.8, "cab", J, levanta=-38, plano=0.2)
    # ceja de escamas que se levantan sobre el racimo de ojos, y mandíbula de placas debajo
    escamas(CAB, CAB_R, 1, 6, 1.1, 1.3, 0.75, 2.3, 0.52, "ceja", J, levanta=-50, plano=0.24)
    escamas(CAB, CAB_R, 1, 6, 2.15, 2.35, 0.6, 2.4, 0.46, "quijada", J, levanta=-30, plano=0.24)
    for k in range(5):           # aristas del cráneo
        x = CAB.x - 0.55 + 0.38 * k
        z = CAB.z + 0.55 + 0.18 * math.sin(math.pi * k / 4)
        espina_curva(f"arista{k}", (x, CAB.y - 0.25, z), (0.7, -0.2, 0.7), 0.45, 0.1, OBS_P, J, 0.3, atras=(1, 0, 0), n=3)
    # racimo de ojos ámbar en la cara (dos grandes atrás, cuatro chicos hacia el hocico), con aro oscuro
    for (dx, dz, r) in ((0.3, 0.08, 0.33), (-0.08, -0.15, 0.27), (-0.42, -0.25, 0.16), (-0.15, 0.27, 0.14),
                        (0.2, -0.38, 0.13), (-0.66, -0.06, 0.12)):
        c = sup(CAB, tuple(v * PIEL for v in CAB_R), dx * 1.1, dz * 1.05) + Vector((0, 0.02, 0))     # medio hundido en su cuenca
        bl.esfera("aro_ojo", tuple(c + Vector((0, 0.04, 0))), r * 1.3, ARTIC, J, esc=(1, 0.3, 1))     # cuenca detrás del ojo
        bl.esfera("ojo", tuple(c + Vector((0, -0.02, 0))), r, OJO, J, esc=(1, 0.6, 1))
    # colmillos: cuatro quelíceros curvos con un diente, y dos palpos de tres tramos con garfio
    boca = CAB + Vector((-0.55, -0.45, -0.55))
    for (dx, dy, L) in ((0.0, -0.1, 0.55), (0.3, -0.05, 0.5), (-0.15, 0.45, 0.45), (0.25, 0.5, 0.42)):
        b = boca + Vector((dx, dy, 0.05))
        p = espina_curva(f"colm{dx}{dy}", tuple(b), (-0.25, 0, -1), L, 0.085, OBS_P, J, 0.45, atras=(1, 0, 0), n=4)
        espina_curva(f"diente{dx}{dy}", tuple(b + Vector((-0.05, 0, -L * 0.45))), (1, 0, -0.3), 0.12, 0.03, OBS_P, J, 0.1, n=2)
    for s in (-0.25, 0.35):
        a = boca + Vector((0.35, s, 0.15))
        fin = pata(f"palpo{s}", [a, a + Vector((-0.15, 0, -0.35)), a + Vector((-0.45, 0, -0.55))], [0.07, 0.06, 0.04], J, OBS_P, 1.3)
        espina_curva(f"garfio_p{s}", tuple(fin), (-0.6, 0, -0.5), 0.18, 0.035, OBS_P, J, 0.6, atras=(1, 0, 0), n=3)
    # patas de anclaje: nacen del lomo, suben a una rodilla nudosa y se clavan en la bóveda
    for k, (bx, by, kx, kz, tx) in enumerate(((-0.6, -0.5, -1.1, 4.45, -1.6), (0.45, -0.55, 0.3, 4.65, 0.75),
                                              (1.6, -0.4, 2.05, 4.3, 2.7), (0.0, 0.6, -0.3, 4.6, -0.6),
                                              (1.1, 0.65, 1.3, 4.7, 1.7))):
        base = Vector((bx, Y + by, 3.05 + 0.15 * math.cos(bx)))
        rod = Vector((kx, Y + by * 1.2, kz))
        techo_ = Vector((tx, Y + by * 1.1, 6.5))
        pata(f"ancla{k}", [base, rod, rod.lerp(techo_, 0.5), techo_], [0.27, 0.22, 0.18, 0.13], J, nudo=1.4)
        for t in (0.35, 0.7):
            p = rod.lerp(techo_, t)
            espina_curva(f"pua{k}{t}", tuple(p + Vector((0, -0.08, 0))), (0.5, -0.3, -1), 0.22, 0.04, OBS_P, J, 0.2, n=3)
    # dos patas que se arquean a la derecha y bajan con garfio (como en el dibujo)
    for k, (by, kx, kz, fx, fz) in enumerate(((-0.35, 3.3, 3.95, 4.15, 2.55), (0.5, 3.7, 3.6, 4.4, 1.9))):
        base = Vector((2.35, Y + by, 2.95 - 0.2 * k))
        rod = Vector((kx, Y + by, kz)); fin = Vector((fx, Y + by, fz))
        pata(f"arco{k}", [base, base.lerp(rod, 0.55) + Vector((0, 0, 0.15)), rod, fin], [0.18, 0.16, 0.13, 0.08], J, nudo=1.3)
        espina_curva(f"garra_d{k}", tuple(fin), (-0.3, 0, -1), 0.6, 0.08, OBS_P, J, 0.55, atras=(-1, 0, 0), n=4)
        espina_curva(f"espolon_d{k}", tuple(rod.lerp(fin, 0.6)), (-0.6, 0, -0.4), 0.25, 0.04, OBS_P, J, 0.3, n=3)
    # cristales: corona en los hombros y fila por el lomo, y el collar que cuelga bajo el tórax
    for (k, th, ph, n, tam) in ((1, 0.35, 1.3, 5, 0.5), (2, 0.25, 1.7, 6, 0.6), (3, 0.3, 1.4, 6, 0.55),
                                (4, 0.45, 1.6, 5, 0.5), (0, 0.6, 1.5, 4, 0.4)):
        racimo_en(TOR[k][0], TOR[k][1], th, ph, n, tam, J)
    for (k, ph) in ((0, 1.5), (1, 1.3), (1, 1.75), (2, 1.45), (3, 1.65)):
        racimo_en(TOR[k][0], TOR[k][1], 2.55, ph, 5, 0.55, J, hacia=-0.9)
    racimo_en(CAB + Vector((0.55, 0.05, 0.35)), (0.85, 0.85, 0.6), 0.4, 1.4, 4, 0.4, J)
    # cola: anillos que bajan del tórax al saco, cada uno con su banda de escamas y magma en la junta
    cola = [(Vector((1.05, Y, 2.05)), 0.55), (Vector((1.1, Y, 1.6)), 0.6), (Vector((1.15, Y - 0.02, 1.15)), 0.68)]
    metabolas("cola", [(E, tuple(c), (r, r * 1.1, r * 0.62), (0, 0, 0), 1.0) for c, r in cola], OBS, J)
    for k, (c, r) in enumerate(cola):
        escamas(c, (r, r * 1.1, r * 0.62), 2, 7, 0.4, 1.9, -0.3, 3.4, r * 0.75, f"cola{k}", J, levanta=-30)
    # saco de magma: celdas incandescentes, escamas de obsidiana cubriendo la mitad derecha y espinas en el borde
    metabolas("saco", [(E, tuple(SACO), SACO_R, (0, 0, 0), 1.0),
                       (E, tuple(SACO + Vector((-0.05, 0, 1.15))), (0.8, 0.75, 0.6), (0, 0, 0), 1.0)], MAG, J)
    # placas planas sobre todo el saco: las de delante e izquierda arden (calientes), las de la derecha son obsidiana;
    # entre placa y placa queda la costura de magma
    # escamas sueltas de obsidiana, de tamaños dispares, cubriendo la mitad derecha (la izquierda queda en carne viva)
    for k in range(22):
        th = rnd.uniform(0.25, 2.75); ph = rnd.uniform(2.0, 3.5)
        u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
        q = SACO + Vector((u.x * SACO_R[0], u.y * SACO_R[1], u.z * SACO_R[2])) * 0.92
        nrm = Vector((u.x / SACO_R[0], u.y / SACO_R[1], u.z / SACO_R[2])).normalized()
        t_ = rnd.uniform(0.4, 0.8)
        ob = placa(f"saco_e{k}", tuple(q), (t_, t_ * rnd.uniform(0.6, 0.9), 0.13), (0, 0, 0), OBS, J)
        ob.rotation_euler = nrm.to_track_quat("Z", "X").to_euler()
        ob.rotation_euler.rotate_axis("Z", rnd.uniform(0, 3.1))
        ob.rotation_euler.rotate_axis("X", math.radians(-12))
    for k in range(5):
        th = 0.6 + 0.4 * k
        u = Vector((math.sin(th), 0.15, math.cos(th)))
        q = SACO + Vector((u.x * SACO_R[0], u.y * SACO_R[1], u.z * SACO_R[2])) * 0.95
        espina_curva(f"espina_s{k}", tuple(q), tuple(u + Vector((0, 0, 0.3))), 0.45, 0.09, OBS_P, J, 0.35, n=4)
    for (th, ph) in ((1.0, 0.3), (1.6, 0.1)):
        racimo_en(SACO, SACO_R, th, ph, 3, 0.35, J)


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
def camara_abisal():
    S, F = col_suelo, col_fondo
    # cornisa de SERA (izquierda), pilar roto del medio y cornisa de la derecha, con bloques de roca y grietas de lava
    for (x0, x1, ztop, y0, y1) in ((-9.0, -2.6, 0.0, -0.5, 3.0), (-1.7, -0.3, -0.5, 1.0, 3.0), (3.2, 8.0, -0.25, 0.5, 3.0)):
        cx, w = (x0 + x1) / 2, x1 - x0
        rugosa(bl.caja("cornisa", (cx, (y0 + y1) / 2, ztop - 2.5), (w, y1 - y0, 5.0), ROCA, S, bisel=0.15), 0.3, 1.0)
        for k in range(int(w * 1.4)):          # losas rotas encima y bloques sueltos en el borde
            x = x0 + (k + 0.5) * w / int(w * 1.4)
            bl.caja("losa", (x, y0 + 0.3 + rnd.uniform(0, 1.2), ztop + rnd.uniform(-0.06, 0.02)),
                    (w / int(w * 1.4) * 0.95, rnd.uniform(0.6, 1.2), 0.2), ROCA, S,
                    rot=(0, 0, math.radians(rnd.uniform(-6, 6))), bisel=0.04)
        for k in range(3):
            rugosa(bl.caja("bloque", (rnd.uniform(x0, x1), y0 + 0.05, ztop - rnd.uniform(0.6, 2.5)),
                    (rnd.uniform(0.6, 1.2), 0.5, rnd.uniform(0.5, 1.0)), ROCA_OSC, S,
                    rot=(0, math.radians(rnd.uniform(-20, 20)), 0), bisel=0.08), 0.2, 0.4, 3)
        x = rnd.uniform(x0 + 0.5, x1 - 0.5)
        bl.cable("grieta_lava", [(x, y0 - 0.02, ztop - 0.2), (x + 0.2, y0 - 0.02, ztop - 1.0), (x - 0.1, y0 - 0.02, ztop - 2.2)],
                 0.035, LAVA, S, lados=6)
    # lava al fondo de la grieta
    bl.caja("lava", (1.0, 4.0, -6.0), (10, 3, 0.2), LAVA, S)
    # cristales ámbar en las cornisas (luz)
    for (x, y, z, n, t) in ((-3.4, 1.0, 0.05, 6, 0.5), (-4.6, 1.6, 0.0, 5, 0.7), (-2.9, 0.4, -0.6, 4, 0.35),
                            (5.0, 1.2, -0.2, 7, 0.6), (4.0, 0.7, -0.25, 4, 0.4), (6.2, 1.8, -0.2, 5, 0.75),
                            (-1.25, 1.5, -0.5, 4, 0.4), (-0.6, 1.2, -0.5, 3, 0.3), (3.6, 0.55, -1.2, 4, 0.35)):
        racimo((x, y, z), n, t, S)
        bl.luz("luz_cristal", "POINT", (x + 0.3, y - 1.2, z + 1.0), (0, 0, 0), 22 * t, AMBAR, 0.3)
    # bóveda: losa del techo con estalactitas colosales (las cercanas en el plano A, las lejanas en el B)
    rugosa(bl.caja("boveda", (0, 5.5, 7.0), (24, 10, 1.6), ROCA_OSC, S, bisel=0.2), 0.8, 1.2)
    for k in range(16):
        x = rnd.uniform(-8, 8)
        if -2.5 < x < 2.8 and rnd.random() < 0.7: continue      # deja ver al jefe
        y = rnd.uniform(1.0, 3.0)
        L = rnd.uniform(1.5, 3.2)
        bl.tubo("estalactita", (x, y, 6.4), (x + rnd.uniform(-0.2, 0.2), y, 6.4 - L), rnd.uniform(0.35, 0.6), ROCA, S, lados=9, r2=0.02)
    # pared del fondo y estalactitas lejanas (plano B)
    for k in range(14):
        x = rnd.uniform(-9, 9); y = rnd.uniform(7, 10); L = rnd.uniform(2, 5)
        bl.tubo("estalactita_f", (x, y, 8.0), (x, y, 8.0 - L), rnd.uniform(0.4, 0.9), ROCA_OSC, F, lados=8, r2=0.03)
    for k in range(0):
        x = rnd.uniform(-9, 9); y = rnd.uniform(8, 11)
        bl.tubo("columna_f", (x, y, -5), (x + rnd.uniform(-0.5, 0.5), y, 8), rnd.uniform(0.6, 1.4), ROCA_OSC, F, lados=9)
    for (x, y, z, n, t, d) in ((-6.5, 8.0, 1.5, 6, 0.8, (1, -1, 0.5)), (6.4, 8.5, 3.0, 6, 0.8, (-1, -1, 0.3)),
                               (-4.2, 10.5, 4.5, 5, 0.9, (0, -1, -0.6)), (3.0, 10.8, 5.0, 5, 0.9, (0, -1, -0.7)),
                               (-1.5, 11.5, -1.0, 6, 1.0, (0, -1, 0.8)), (5.0, 11.0, -0.5, 5, 0.9, (-0.3, -1, 0.8)),
                               (-7.0, 9.5, 5.5, 4, 0.7, (1, -1, -0.5))):
        racimo((x, y, z), n, t, F, d)
        bl.luz("luz_cristal_f", "POINT", (x, y - 1.6, z), (0, 0, 0), 80 * t, AMBAR, 0.5)
    # bocas de túnel en las esquinas de abajo (por ahí entra la Esfera en la fase 2)
    for (x, z) in ((-5.6, -0.6), (6.0, -0.9)):
        bl.esfera("tunel", (x, 7.5, z), 1.0, TUNEL, F, esc=(1.3, 0.6, 1.1), seg=16)
        rugosa(bl.caja("arco", (x, 7.3, z + 1.3), (3.0, 0.8, 0.8), ROCA_OSC, F), 0.35, 0.6, 3)
        bl.luz("tunel_luz", "POINT", (x, 7.0, z - 0.6), (0, 0, 0), 120, MAGMA, 0.3)
    global PARED
    PARED = rugosa(bl.caja("pared_f", (0, 12.5, 2), (40, 1, 20), ROCA_F, F), 1.6, 0.9, 6)
    for (x, z, w_, h) in ((-7.0, 2.0, 4.0, 9.0), (7.2, 2.5, 3.6, 9.0), (-5.0, 6.0, 5.0, 2.5)):   # paredes que enmarcan
        rugosa(bl.caja("pared_lado", (x, 6.0, z), (w_, 3.0, h), ROCA_OSC, F), 1.0, 0.9, 4)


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
bl.luz("lava_fondo", "AREA", (1.0, 3.0, -2.0), (0, 0, 0), 500, MAGMA, 6)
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
PARED.hide_render = True     # en el juego, detrás va el plano B de las cuevas (tono cálido en el conversor)
cols = ["fondo", "suelo", "jefe", "pinzas"]
bl.capas(OUT, cols,
         [("fondo.png", ["fondo"], ["suelo", "jefe", "pinzas"]),
          ("cuerpo.png", ["suelo", "jefe"], []),        # cuerpo entero detrás de las pinzas: si se mueven no abren huecos
          ("pinzas.png", ["pinzas"], ["suelo", "jefe"]),
          ("solo_jefe.png", ["jefe"], ["suelo", "pinzas"])])
print("listo", OUT)
