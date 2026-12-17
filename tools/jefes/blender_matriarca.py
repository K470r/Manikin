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
def mat_obsidiana(nombre, grietas=1.0, escala=2.5):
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
    vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 2.6
    l.new(va.outputs["Vector"], vo.inputs["Vector"])
    c = bl.rampa(n, (1.0, 0.32, 0.03), (0.07, 0.02, 0.012), 0.0, 0.06)
    l.new(vo.outputs["Distance"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    l.new(c.outputs["Color"], b.inputs["Emission Color"])
    s = bl.rampa(n, (1, 1, 1), (0.04, 0.04, 0.04), 0.0, 0.05)
    l.new(vo.outputs["Distance"], s.inputs["Fac"])
    # zonas que arden más (ruido grande): el abdomen no brilla parejo
    rz = bl.ruido(n, 0.9, 2, tc.outputs["Object"], l)
    zr = bl.rampa(n, (0.35, 0.35, 0.35), (1.6, 1.6, 1.6), 0.4, 0.65)
    l.new(rz.outputs["Fac"], zr.inputs["Fac"])
    s1 = bl.mate(n, l, "MULTIPLY", s.outputs["Color"], zr.outputs["Color"])
    s2 = bl.mate(n, l, "MULTIPLY", s1.outputs["Value"], 1.8)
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
MAG = mat_magma("magma")
ROCA = mat_roca("roca")
ROCA_OSC = mat_roca("roca_osc", (0.11, 0.09, 0.075), 1.0)
ROCA_F = mat_roca("roca_f", (0.09, 0.07, 0.055), 1.2)
CRISTAL = bl.mat_simple("cristal", (0.6, 0.22, 0.02), rough=0.12, emis=(1.0, 0.38, 0.02), fuerza=0.55)
TUNEL = bl.mat_simple("tunel", (0.01, 0.008, 0.006), rough=0.9)
OJO = bl.mat_simple("ojo", (1.0, 0.65, 0.1), rough=0.05, coat=1.0, emis=(1.0, 0.4, 0.0), fuerza=1.0)
ARTIC = bl.mat_simple("articulacion", (0.05, 0.035, 0.03), rough=0.35, coat=0.5)
LAVA = bl.mat_simple("lava", (1, 0.3, 0.02), emis=MAGMA, fuerza=2.5)


# ---------------------------------------------------------------- ayudas
def metabolas(nombre, elementos, mat, col, res=0.06, umbral=0.3):
    mb = bpy.data.metaballs.new(nombre)
    mb.resolution = res; mb.render_resolution = res; mb.threshold = umbral
    ob = bpy.data.objects.new(nombre, mb)
    bpy.context.scene.collection.objects.link(ob)
    for tipo, c, s, g, r in elementos:
        e = mb.elements.new(); e.type = tipo; e.co = c; e.radius = r; e.stiffness = 2.0
        if tipo == "ELLIPSOID":
            e.size_x, e.size_y, e.size_z = s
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
Y = 3.4            # plano medio del cuerpo (detrás de las cornisas)
HX, HZ = 0.1, 2.95   # centro del cefalotórax


def cuerpo():
    J = col_jefe
    E = "ELLIPSOID"
    metabolas("torax", [
        (E, (HX, Y, HZ), (1.35, 1.15, 1.0), (0, -15, 0), 1.0),            # cefalotórax
        (E, (HX + 1.4, Y + 0.1, HZ + 0.6), (1.4, 1.25, 0.95), (0, -10, 0), 1.0),   # tórax pegado al techo
        (E, (HX - 0.65, Y - 0.15, HZ - 0.35), (0.6, 0.6, 0.5), (0, -25, 0), 1.0),  # cara
    ], OBS, J)
    # caparazón: escamas talladas sobre la superficie de cada elipsoide, orientadas por su normal y montadas
    # unas sobre otras (la mitad de cada escama queda dentro del cuerpo: nada flota)
    def escamas(c, ejes, filas, cols, th0, th1, ph0, ph1, tam, nombre):
        c = Vector(c)
        for i in range(filas):
            for j in range(cols):
                th = th0 + (th1 - th0) * (i + 0.5 * (j % 2)) / filas       # polar desde arriba
                ph = ph0 + (ph1 - ph0) * j / max(1, cols - 1)              # alrededor (0 = hacia -x, la cara)
                u = Vector((-math.sin(th) * math.cos(ph), -math.sin(th) * math.sin(ph), math.cos(th)))
                q = c + Vector((u.x * ejes[0], u.y * ejes[1], u.z * ejes[2])) * 0.93
                nrm = Vector((u.x / ejes[0], u.y / ejes[1], u.z / ejes[2])).normalized()
                rot = nrm.to_track_quat("Z", "X").to_euler()
                ob = placa(f"{nombre}{i}{j}", tuple(q), (tam * rnd.uniform(0.85, 1.15), tam * 0.8, tam * 0.32), (0, 0, 0), OBS, J)
                ob.rotation_euler = rot
                ob.rotation_euler.rotate_axis("X", math.radians(-18))   # el borde de atrás se levanta: escamas solapadas
    escamas((HX, Y, HZ), (1.35, 1.15, 1.0), 4, 6, 0.15, 1.45, -0.2, 3.3, 0.8, "cap")
    escamas((HX + 1.4, Y + 0.1, HZ + 0.6), (1.4, 1.25, 0.95), 4, 6, 0.15, 1.4, -0.2, 3.3, 0.85, "tor")
    # cresta de cuernos a lo largo del lomo, curvados hacia atrás
    for k in range(7):
        x = HX - 0.8 + 0.5 * k
        z = HZ + 0.85 + 0.45 * math.sin(math.pi * k / 6)
        espina_curva(f"cresta{k}", (x, Y - 0.1, z), (0.4, -0.1, 1), 0.55 - 0.03 * k, 0.12, OBS_P, J, 0.45, atras=(1, 0, 0))
    # cuernos de la frente, hacia delante y arriba
    for sy in (-0.45, 0.35):
        espina_curva(f"cuerno{sy}", (HX - 1.0, Y + sy - 0.2, HZ + 0.55), (-1, 0, 0.5), 0.9, 0.13, OBS_P, J, 0.35, atras=(0, 0, 1))
    # seis ojos ámbar en la cara (dos grandes, cuatro chicos), con aro oscuro
    for (dx, dz, r) in ((-0.55, 0.25, 0.17), (-0.25, 0.42, 0.19), (-0.85, 0.0, 0.11), (-0.5, -0.05, 0.1),
                        (-0.15, 0.12, 0.09), (-0.95, 0.3, 0.08)):
        c = (HX + dx, Y - 0.82, HZ + dz)
        bl.tubo("aro_ojo", (c[0], c[1] + 0.06, c[2]), (c[0], c[1] - 0.02, c[2]), r * 1.3, ARTIC, J, lados=16)
        bl.esfera("ojo", c, r * 0.75, OJO, J, esc=(1, 0.7, 1))
    # quelíceros: colmillos cortos bajo la cara
    for s in (-0.25, 0.2):
        espina_curva(f"quel{s}", (HX - 1.15, Y - 0.5 + s, HZ - 0.45), (-0.4, 0, -1), 0.55, 0.09, OBS_P, J, 0.35, atras=(1, 0, 0))
    # patas: tres por lado que suben y se clavan en el techo (fémur, tibia), con articulaciones rojizas
    for k, (bx, by) in enumerate(((HX + 0.5, Y - 0.7), (HX + 1.3, Y - 0.75), (HX + 2.1, Y - 0.6),
                                  (HX + 0.7, Y + 0.7), (HX + 1.5, Y + 0.75), (HX + 2.3, Y + 0.7))):
        lejos = by > Y
        rod = Vector((bx + (-0.6 if k % 3 == 0 else 0.4), by - (0.0 if lejos else 0.5), HZ + 1.45 + 0.2 * (k % 3)))
        techo_ = Vector((bx + (-1.0 if k % 3 == 0 else 0.9), by - (0.0 if lejos else 0.3), 6.3))
        base = Vector((bx, by, HZ + 0.4))
        bl.tubo("femur", tuple(base), tuple(rod), 0.17, OBS, J, lados=12, r2=0.13)
        bl.esfera("rodilla", tuple(rod), 0.17, ARTIC, J)
        bl.tubo("tibia", tuple(rod), tuple(techo_), 0.13, OBS, J, lados=12, r2=0.05)
        for t in (0.3, 0.6):     # púas en las patas
            p = rod.lerp(techo_, t)
            espina_curva(f"pua{k}{t}", tuple(p), (0.3, -0.3, -1), 0.25, 0.04, OBS_P, J, 0.2)
        placa("placa_femur", tuple(base.lerp(rod, 0.5)), (0.45, 0.25, 0.2), (0, math.radians(-50), 0), OBS, J)
    # cristales de cuarzo en los hombros y en la cintura (los que rompe la Lanza en la fase 1)
    # (como en el dibujo de Edwin: una corona en los hombros, una fila por el lomo y un collar colgando bajo el tórax)
    CAB, TOR = ((HX, Y, HZ), (1.35, 1.15, 1.0)), ((HX + 1.4, Y + 0.1, HZ + 0.6), (1.4, 1.25, 0.95))
    for (cc, th, ph, n, tam) in ((CAB, 0.5, 1.2, 6, 0.6), (CAB, 0.9, 1.6, 5, 0.5), (CAB, 0.35, 2.4, 5, 0.55),
                                 (TOR, 0.3, 0.6, 6, 0.65), (TOR, 0.5, 1.4, 6, 0.6), (TOR, 0.75, 2.0, 5, 0.55),
                                 (TOR, 0.4, 2.8, 5, 0.6), (TOR, 1.0, 0.9, 4, 0.45), (CAB, 1.2, 1.3, 4, 0.45)):
        racimo_en(cc[0], cc[1], th, ph, n, tam, J)
    for (cc, ph) in ((TOR, 1.2), (TOR, 1.7), (CAB, 1.9), (TOR, 2.3)):      # collar que cuelga
        racimo_en(cc[0], cc[1], 2.5, ph, 4, 0.5, J, hacia=-0.6)
    # abdomen colgante: anillos de magma que bajan en curva hacia la derecha, con placas de obsidiana encima
    pts = [Vector((HX + 2.0, Y + 0.1, HZ + 0.3)), Vector((HX + 2.9, Y, HZ - 0.3)), Vector((HX + 3.0, Y - 0.1, HZ - 1.8)),
           Vector((HX + 2.4, Y - 0.15, HZ - 2.6))]
    def ABD(t):        # radio del abdomen: crece hasta un saco de ~1.9 m de alto y se cierra en el aguijón
        return 0.75 + 1.0 * math.sin(math.pi * min(1, t * 1.1)) - 0.55 * max(0, t - 0.8) * 5
    def curva(t):
        u = 1 - t
        return pts[0] * u ** 3 + pts[1] * 3 * u * u * t + pts[2] * 3 * u * t * t + pts[3] * t ** 3
    el = []
    for k in range(11):
        t = k / 10
        c = curva(t)
        r = ABD(t)
        el.append(("ELLIPSOID", tuple(c), (r * 0.9, r * 0.85, r * 0.75), (0, 0, 0), 1.0))
    metabolas("abdomen", el, MAG, J)
    for k in range(10):          # placas de la espalda del abdomen (la cara de atrás y la de arriba)
        t = k / 9
        c = curva(t)
        d = (curva(min(1, t + 0.05)) - curva(max(0, t - 0.05))).normalized()
        r = ABD(t)
        fuera = Vector((-d.z, 0, d.x)).normalized()       # hacia la derecha-atrás de la curva
        for s in (-1, 1):
            q = c + fuera * r * 0.65 + Vector((0, s * r * 0.35, 0))
            ang = math.atan2(d.z, d.x)
            placa(f"seg{k}{s}", tuple(q), (max(0.2, r * 0.7), r * 0.6, 0.12), (0, -ang + math.pi / 2, math.radians(s * 20)), OBS, J)
        espina_curva(f"espalda{k}", tuple(c + fuera * r * 0.75), tuple(fuera + Vector((0, 0, 0.2))), 0.28 * r + 0.1, 0.1, OBS_P, J, 0.3)
    # costra: placas de obsidiana sueltas sobre la cara del abdomen que mira a la cámara; el magma asoma entre ellas
    for k in range(9):
        t = (k + 0.5) / 9
        c = curva(t)
        r = ABD(t)
        for m_ in range(2):
            ph = rnd.uniform(-0.9, 0.9) + (0.6 if m_ else -0.4)
            u = Vector((math.sin(ph) * 0.9, -math.cos(ph), rnd.uniform(-0.4, 0.4))).normalized()
            q = c + Vector((u.x * r * 0.9, u.y * r * 0.85, u.z * r * 0.75)) * 0.92
            ob = placa(f"costra{k}{m_}", tuple(q), (r * rnd.uniform(0.5, 0.75), r * 0.45, 0.13), (0, 0, 0), OBS, J)
            ob.rotation_euler = u.to_track_quat("Z", "X").to_euler()
    # aguijón al final del abdomen
    fin = curva(1.0)
    espina_curva("aguijon", tuple(fin), (-0.3, 0, -1), 0.7, 0.16, OBS_P, J, 0.5, atras=(-1, 0, 0))


def pinza(raiz, codo, muneca, dir_pinza, s):
    """Brazo excavador: húmero y antebrazo de placas con púas, y la pinza (dedo fijo y dedo móvil abiertos)."""
    P = col_pinzas
    raiz, codo, muneca = Vector(raiz), Vector(codo), Vector(muneca)
    bl.tubo("humero", tuple(raiz), tuple(codo), 0.3, OBS_P, P, lados=10, r2=0.24)
    bl.esfera("codo", tuple(codo), 0.26, ARTIC, P)
    bl.tubo("antebrazo", tuple(codo), tuple(muneca), 0.24, OBS_P, P, lados=10, r2=0.32)
    for t in (0.25, 0.6):
        for a, b_ in ((raiz, codo), (codo, muneca)):
            p = a.lerp(b_, t)
            placa("placa_brazo", tuple(p + Vector((0, -0.12, 0.08))), (0.42, 0.18, 0.3),
                  (math.radians(70), math.radians(rnd.uniform(-30, 30)), 0), OBS_P, P)
            if t > 0.5: espina_curva("pua_brazo", tuple(p + Vector((0, -0.05, 0.2))), (0.4, -0.2, 1), 0.3, 0.09, OBS_P, P, 0.4)
    # palma: bloque macizo de placas
    d = Vector(dir_pinza).normalized()
    palma = muneca + d * 0.35
    bl.esfera("palma", tuple(palma), 0.36, OBS_P, P, esc=(1.3, 0.9, 1.0))
    placa("palma_p", tuple(palma + Vector((0, -0.25, 0.1))), (0.6, 0.15, 0.45), (math.radians(80), 0, 0), OBS_P, P)
    arriba = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    lado = d.cross(arriba).normalized(); n_ = lado.cross(d).normalized()
    # dedo fijo (arriba) y dedo móvil (abajo), curvos hacia dentro, con dientes de sierra
    for sg, largo in ((1, 1.25), (-1, 1.0)):
        base = palma + n_ * 0.18 * sg + d * 0.2
        dd = (d + n_ * 0.45 * sg).normalized()
        p = base
        for i in range(5):
            q = p + (dd * (1 - 0.35 * i / 5) - n_ * sg * 0.35 * i / 5).normalized() * (largo / 5)
            r0 = 0.27 * (1 - i / 5) + 0.03
            bl.tubo("dedo", tuple(p), tuple(q), r0, OBS_P, P, lados=8, r2=0.27 * (1 - (i + 1) / 5) + 0.03)
            bl.esfera("nudo", tuple(p), r0 * 1.02, OBS_P, P, seg=10)
            if i in (1, 2, 3):
                espina_curva("sierra", tuple(p.lerp(q, 0.5) - n_ * sg * r0 * 0.6), tuple(-n_ * sg + d * 0.5), 0.2, 0.06, OBS_P, P, 0.1)
            p = q


def brazos():
    # el brazo cercano baja hacia SERA; el lejano se abre arriba a la izquierda
    pinza((HX - 0.3, Y - 0.85, HZ - 0.3), (HX - 0.7, Y - 1.3, HZ - 1.25), (HX - 1.4, Y - 1.4, HZ - 1.55), (-1, -0.1, -0.35), 1)
    pinza((HX - 0.5, Y + 0.6, HZ + 0.2), (HX - 1.1, Y + 0.4, HZ + 0.95), (HX - 1.8, Y + 0.2, HZ + 0.45), (-0.6, -0.1, -1), -1)


# ---------------------------------------------------------------- la cámara abisal
def camara_abisal():
    S, F = col_suelo, col_fondo
    # cornisa de SERA (izquierda), pilar roto del medio y cornisa de la derecha, con bloques de roca y grietas de lava
    for (x0, x1, ztop, y0, y1) in ((-9.0, -2.6, 0.0, -0.5, 3.0), (-0.8, 1.4, -0.35, 1.0, 3.0), (3.2, 8.0, -0.25, 0.5, 3.0)):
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
                            (0.5, 1.5, -0.3, 4, 0.4), (-0.4, 1.2, -0.35, 3, 0.3), (3.6, 0.55, -1.2, 4, 0.35)):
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
bl.luz("magma", "POINT", (HX + 2.7, Y - 2.6, HZ - 1.5), (0, 0, 0), 450, MAGMA, 0.6)
bl.luz("lava_fondo", "AREA", (1.0, 3.0, -2.0), (0, 0, 0), 500, MAGMA, 6)
bl.luz("cristal_izq", "POINT", (-3.0, -0.8, 1.6), (0, 0, 0), 120, AMBAR, 0.3)
bl.luz("cristal_der", "POINT", (4.6, -0.6, 1.6), (0, 0, 0), 120, AMBAR, 0.3)
bl.luz("ojos", "POINT", (HX - 1.6, Y - 2.6, HZ + 0.2), (0, 0, 0), 40, (1.0, 0.6, 0.1), 0.2)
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
