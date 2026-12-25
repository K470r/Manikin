"""Ayudas comunes para armar escenas 3D con Blender como biblioteca de Python (pip install bpy) y renderizarlas con
Cycles para pasarlas a la Genesis.

Escala de todo el juego: 1 metro = 40 píxeles (SERA mide 1,8 m = 72 píxeles).

Ojo con bpy: después de cambiar location/scale, matrix_world no se actualiza solo. Aquí las piezas ponen la matriz
directo y `actualizar()` refresca antes de componer matrices.
"""
import math, os
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler


def nueva_escena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def coleccion(nombre):
    c = bpy.data.collections.new(nombre)
    bpy.context.scene.collection.children.link(c)
    return c


def actualizar():
    bpy.context.view_layer.update()


def _a_col(ob, col):
    for cc in ob.users_collection: cc.objects.unlink(ob)
    col.objects.link(ob)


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


def ruido(n, escala, detalle=2.0, coords=None, l=None, distorsion=0.0):
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value = escala; t.inputs["Detail"].default_value = detalle
    t.inputs["Distortion"].default_value = distorsion
    if coords is not None: l.new(coords, t.inputs["Vector"])
    return t


def rampa(n, c0, c1, p0=0.0, p1=1.0):
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].color = (*c0, 1); r.color_ramp.elements[1].color = (*c1, 1)
    r.color_ramp.elements[0].position = p0; r.color_ramp.elements[1].position = p1
    return r


def mezcla(n, l, a, b, fac, tipo="RGBA", modo="MIX"):
    m = n.new("ShaderNodeMix"); m.data_type = tipo
    if tipo == "RGBA": m.blend_type = modo
    for entrada, v in (("A", a), ("B", b), ("Factor", fac)):
        if isinstance(v, (int, float)): m.inputs[entrada].default_value = v
        elif isinstance(v, tuple): m.inputs[entrada].default_value = (*v, 1) if len(v) == 3 else v
        else: l.new(v, m.inputs[entrada])
    return m


def mate(n, l, op, a, b=None):
    m = n.new("ShaderNodeMath"); m.operation = op
    for i, v in enumerate((a, b)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: l.new(v, m.inputs[i])
    return m


def mat_placa(nombre, color=(0.78, 0.77, 0.74), desgaste=0.5, sucio=0.5, tinte_sucio=(0.16, 0.13, 0.1),
              rough=0.35, emis_grieta=None, escala=1.0, paneles=0.6):
    """Placa de carcasa: plástico/cerámica clara con suciedad en los huecos (oclusión), manchas, rayones y bordes
    pelados que dejan ver metal oscuro. desgaste y sucio entre 0 y 1. escala: tamaño del objeto (las texturas se
    ajustan para que el gigante no tenga manchas enormes)."""
    m, n, l, b = nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / escala,) * 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    co = mp.outputs["Vector"]
    # suciedad en huecos: oclusión ambiental
    ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.15 * escala; ao.samples = 8
    ao_inv = rampa(n, (1, 1, 1), (0, 0, 0), 0.35, 0.95)
    l.new(ao.outputs["AO"], ao_inv.inputs["Fac"])
    # manchas grandes y chorreado
    r1 = ruido(n, 3.0, 6, co, l, 0.4)
    man = rampa(n, (0, 0, 0), (1, 1, 1), 0.55 - 0.25 * sucio, 0.75)
    l.new(r1.outputs["Fac"], man.inputs["Fac"])
    sumas = mate(n, l, "MAXIMUM", ao_inv.outputs["Color"], man.outputs["Color"])
    k = mate(n, l, "MULTIPLY", sumas.outputs["Value"], 0.35 + 0.65 * sucio)
    # rayones: ruido estirado
    mr = n.new("ShaderNodeMapping"); mr.inputs["Scale"].default_value = (60 / escala, 3 / escala, 3 / escala)
    mr.inputs["Rotation"].default_value = (0.3, 0.7, 0.2)
    l.new(tc.outputs["Object"], mr.inputs["Vector"])
    ry = ruido(n, 4.0, 2, mr.outputs["Vector"], l)
    ray = rampa(n, (0, 0, 0), (1, 1, 1), 0.62, 0.66)
    l.new(ry.outputs["Fac"], ray.inputs["Fac"])
    # bordes pelados: puntas de la malla + ruido
    geo = n.new("ShaderNodeNewGeometry")
    r2 = ruido(n, 14.0, 4, co, l)
    bord = mate(n, l, "ADD", geo.outputs["Pointiness"], r2.outputs["Fac"])
    pel = rampa(n, (0, 0, 0), (1, 1, 1), 1.18 - 0.12 * desgaste, 1.22 - 0.1 * desgaste)
    l.new(bord.outputs["Value"], pel.inputs["Fac"])
    # líneas de panel: bordes de celdas grandes, finas y oscuras
    pv = n.new("ShaderNodeTexVoronoi"); pv.feature = "DISTANCE_TO_EDGE"; pv.inputs["Scale"].default_value = 0.9
    l.new(co, pv.inputs["Vector"])
    pan = rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.012)
    l.new(pv.outputs["Distance"], pan.inputs["Fac"])
    base_c = mezcla(n, l, color, tinte_sucio, k.outputs["Value"])
    # mugre fina por toda la placa y chorreado vertical (agua sucia que bajó por la carcasa)
    rg = ruido(n, 9.0, 8, co, l, 0.3)
    mug = rampa(n, tuple(1 - 0.55 * sucio for _ in range(3)), (1, 1, 1), 0.3, 0.7)
    l.new(rg.outputs["Fac"], mug.inputs["Fac"])
    mch = n.new("ShaderNodeMapping"); mch.inputs["Scale"].default_value = (22 / escala, 22 / escala, 1.2 / escala)
    l.new(tc.outputs["Object"], mch.inputs["Vector"])
    rc = ruido(n, 2.0, 3, mch.outputs["Vector"], l)
    cho = rampa(n, (1, 1, 1), tuple(1 - 0.35 * sucio for _ in range(3)), 0.55, 0.75)
    l.new(rc.outputs["Fac"], cho.inputs["Fac"])
    m1 = mezcla(n, l, base_c.outputs["Result"], mug.outputs["Color"], 1.0, modo="MULTIPLY")
    base0 = mezcla(n, l, m1.outputs["Result"], cho.outputs["Color"], 1.0, modo="MULTIPLY")
    base = mezcla(n, l, base0.outputs["Result"], (0.05, 0.05, 0.05), mate(n, l, "MULTIPLY", pan.outputs["Color"], 0.85 * paneles).outputs["Value"])
    con_ray = mezcla(n, l, base.outputs["Result"], (0.35, 0.34, 0.33), mate(n, l, "MULTIPLY", ray.outputs["Color"], 0.5 * desgaste).outputs["Value"])
    con_pel = mezcla(n, l, con_ray.outputs["Result"], (0.10, 0.10, 0.11), pel.outputs["Color"])
    l.new(con_pel.outputs["Result"], b.inputs["Base Color"])
    rr = mate(n, l, "ADD", k.outputs["Value"], rough)
    l.new(rr.outputs["Value"], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = 0.25 * (1 - desgaste)
    l.new(pel.outputs["Color"], b.inputs["Metallic"])
    return m


def mat_musculo(nombre, color=(1.0, 0.08, 0.28), fuerza=6.0, oscuro=(0.06, 0.01, 0.02), escala=1.0, cantidad=0.5):
    """Musculatura de cables entre las placas: fibras oscuras a lo largo (eje z del objeto) con venas finas que
    brillan (rojo de la posesión en el jefe, cian en SERA). cantidad: cuántas venas."""
    m, n, l, b = nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    # fibras: ruido muy estirado en z
    mf = n.new("ShaderNodeMapping"); mf.inputs["Scale"].default_value = (40 / escala, 40 / escala, 3 / escala)
    l.new(tc.outputs["Object"], mf.inputs["Vector"])
    fib = ruido(n, 1.0, 3, mf.outputs["Vector"], l)
    cfib = rampa(n, oscuro, tuple(min(1, c * 0.35 + 0.05) for c in color), 0.35, 0.75)
    l.new(fib.outputs["Fac"], cfib.inputs["Fac"])
    l.new(cfib.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.3
    # venas: donde el ruido cruza 0.5 (líneas finas y ramificadas), algo estiradas a lo largo
    mv = n.new("ShaderNodeMapping"); mv.inputs["Scale"].default_value = (5 / escala, 5 / escala, 2.5 / escala)
    l.new(tc.outputs["Object"], mv.inputs["Vector"])
    vn = ruido(n, 1.0, 4, mv.outputs["Vector"], l, 1.2)
    c = mate(n, l, "SUBTRACT", vn.outputs["Fac"], 0.5)
    ab = mate(n, l, "ABSOLUTE", c.outputs["Value"])
    lin = rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.012 + 0.03 * cantidad)
    l.new(ab.outputs["Value"], lin.inputs["Fac"])
    b.inputs["Emission Color"].default_value = (*color, 1)
    em = mate(n, l, "MULTIPLY", lin.outputs["Color"], fuerza)
    # un resplandor bajo en toda la fibra, para que lo profundo no quede negro
    em2 = mate(n, l, "ADD", em.outputs["Value"], mate(n, l, "MULTIPLY", fib.outputs["Fac"], fuerza * 0.06).outputs["Value"])
    l.new(em2.outputs["Value"], b.inputs["Emission Strength"])
    return m


def mat_oxido(nombre, pintura=(0.22, 0.22, 0.16), oxido=0.6, sucio=0.6, escala=1.0, rough=0.55, metal=0.6):
    """Metal pintado viejo (vehículos militares, grúas, vigas): pintura con manchas de óxido que crecen desde los
    bordes, chorreado de óxido hacia abajo, mugre en los huecos y bordes pelados con metal brillante."""
    m, n, l, b = nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / escala,) * 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    co = mp.outputs["Vector"]
    geo = n.new("ShaderNodeNewGeometry")
    r1 = ruido(n, 4.0, 8, co, l, 0.6)
    borde = mate(n, l, "ADD", mate(n, l, "MULTIPLY", geo.outputs["Pointiness"], 0.8).outputs["Value"], r1.outputs["Fac"])
    ox = rampa(n, (0, 0, 0), (1, 1, 1), 1.02 - 0.3 * oxido, 1.12 - 0.3 * oxido)
    l.new(borde.outputs["Value"], ox.inputs["Fac"])
    # chorreado de óxido
    mch = n.new("ShaderNodeMapping"); mch.inputs["Scale"].default_value = (18 / escala, 18 / escala, 1.0 / escala)
    l.new(tc.outputs["Object"], mch.inputs["Vector"])
    rc = ruido(n, 2.0, 3, mch.outputs["Vector"], l)
    cho = rampa(n, (0, 0, 0), (1, 1, 1), 0.6 - 0.15 * oxido, 0.75)
    l.new(rc.outputs["Fac"], cho.inputs["Fac"])
    oxt = mate(n, l, "MAXIMUM", ox.outputs["Color"], mate(n, l, "MULTIPLY", cho.outputs["Color"], 0.7).outputs["Value"])
    r2 = ruido(n, 12.0, 6, co, l)
    c_ox = rampa(n, (0.12, 0.05, 0.02), (0.38, 0.17, 0.07), 0.3, 0.7)
    l.new(r2.outputs["Fac"], c_ox.inputs["Fac"])
    rp = ruido(n, 2.0, 6, co, l)
    c_p = rampa(n, tuple(x * 0.6 for x in pintura), pintura, 0.3, 0.7)
    l.new(rp.outputs["Fac"], c_p.inputs["Fac"])
    base = mezcla(n, l, c_p.outputs["Color"], c_ox.outputs["Color"], oxt.outputs["Value"])
    ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.3 * escala; ao.samples = 8
    aoi = rampa(n, (1 - 0.8 * sucio,) * 3, (1, 1, 1), 0.3, 0.95)
    l.new(ao.outputs["AO"], aoi.inputs["Fac"])
    con_ao = mezcla(n, l, base.outputs["Result"], aoi.outputs["Color"], 1.0, modo="MULTIPLY")
    # bordes pelados
    pel = rampa(n, (0, 0, 0), (1, 1, 1), 1.28, 1.32)
    l.new(mate(n, l, "ADD", geo.outputs["Pointiness"], mate(n, l, "MULTIPLY", r2.outputs["Fac"], 0.8).outputs["Value"]).outputs["Value"], pel.inputs["Fac"])
    fin = mezcla(n, l, con_ao.outputs["Result"], (0.45, 0.43, 0.4), pel.outputs["Color"])
    l.new(fin.outputs["Result"], b.inputs["Base Color"])
    rr = mate(n, l, "ADD", mate(n, l, "MULTIPLY", oxt.outputs["Value"], 0.35).outputs["Value"], rough)
    l.new(rr.outputs["Value"], b.inputs["Roughness"])
    mm = mate(n, l, "MULTIPLY", pel.outputs["Color"], metal)
    l.new(mm.outputs["Value"], b.inputs["Metallic"])
    return m


def mat_tela(nombre, color=(0.33, 0.3, 0.22), sucio=0.6, rotos=0.5, escala=1.0):
    """Tela vieja (gabardina, pendones): sucia, con manchas de humedad y agujeros por ruido (transparencia)."""
    m, n, l, b = nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / escala,) * 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    r = ruido(n, 2.5, 8, mp.outputs["Vector"], l, 0.5)
    c = rampa(n, tuple(x * 0.45 for x in color), color, 0.35, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    b.inputs["Sheen Weight"].default_value = 0.3
    h = ruido(n, 5.0, 6, mp.outputs["Vector"], l, 1.0)
    agu = rampa(n, (1, 1, 1), (0, 0, 0), 0.72 - 0.12 * rotos, 0.74 - 0.12 * rotos)
    l.new(h.outputs["Fac"], agu.inputs["Fac"])
    l.new(agu.outputs["Color"], b.inputs["Alpha"])
    return m


# ------------------------------------------------------------------ geometría
def malla(nombre, verts, caras, mat, col, subdiv=2, suave=True, grosor=0.0, bisel=0.0):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(v) for v in verts], [], caras)
    me.update()
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    if mat: ob.data.materials.append(mat)
    if suave:
        for p in me.polygons: p.use_smooth = True
    if grosor:
        # cáscara dura: primero se suaviza la forma y después se le da grosor, así el canto queda recto y nítido
        # (al revés el canto se redondea y la placa parece un almohadón)
        if subdiv:
            md = ob.modifiers.new("sub", "SUBSURF"); md.levels = subdiv + 1; md.render_levels = subdiv + 1
        md = ob.modifiers.new("grosor", "SOLIDIFY"); md.thickness = grosor; md.offset = 1.0; md.use_even_offset = True
        md = ob.modifiers.new("bisel", "BEVEL"); md.width = bisel or grosor * 0.3; md.segments = 2
        md.limit_method = "ANGLE"
        return ob
    if bisel:
        md = ob.modifiers.new("bisel", "BEVEL"); md.width = bisel; md.segments = 2
    if subdiv:
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = subdiv; md.render_levels = subdiv
    return ob


def seccion_pts(c, ex, ey, rx, ry, pot, f, n, a0=0.0, a1=2 * math.pi, cerrado=True):
    c, ex, ey = np.array(c, float), np.array(ex, float), np.array(ey, float)
    pts = []
    cuenta = n if cerrado else n + 1
    for i in range(cuenta):
        a = a0 + (a1 - a0) * i / n
        ca, sa = math.cos(a), math.sin(a)
        x = rx * np.sign(ca) * abs(ca) ** (2 / pot)
        y = ry * np.sign(sa) * abs(sa) ** (2 / pot)
        k = 1.0 + (f(a) if f else 0.0)
        pts.append(c + ex * x * k + ey * y * k)
    return pts


def lofteo(secciones, n=32, tapas=True):
    """secciones: (centro, eje x, eje y, rx, ry, potencia de superelipse, f(ang) o None). Tubo cerrado."""
    vs, cs = [], []
    for s in secciones: vs += seccion_pts(*s, n)
    S = len(secciones)
    for s in range(S - 1):
        for i in range(n):
            a, b = s * n + i, s * n + (i + 1) % n
            cs.append((a, b, b + n, a + n))
    if tapas:
        vs.append(np.mean(vs[:n], 0)); vs.append(np.mean(vs[(S - 1) * n:S * n], 0))
        i0, i1 = len(vs) - 2, len(vs) - 1
        for i in range(n):
            cs.append((i0, (i + 1) % n, i))
            cs.append((i1, (S - 1) * n + i, (S - 1) * n + (i + 1) % n))
    return vs, cs


def cascara(secciones, a0, a1, n=24):
    """Como lofteo pero solo el arco a0..a1 (una placa abierta). Se le da grosor con SOLIDIFY."""
    vs, cs = [], []
    for s in secciones: vs += seccion_pts(*s, n, a0=a0, a1=a1, cerrado=False)
    m = n + 1
    for s in range(len(secciones) - 1):
        for i in range(n):
            a = s * m + i
            cs.append((a, a + 1, a + 1 + m, a + m))
    return vs, cs


def esfera(nombre, c, r, mat, col, esc=(1, 1, 1), rot=(0, 0, 0), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.LocRotScale(Vector(c), Euler(rot), Vector(esc))
    ob.name = nombre
    _a_col(ob, col)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


CAJA_APLICA = False    # True: la medida va a la malla (las texturas por coordenadas del objeto quedan en metros)


def caja(nombre, c, med, mat, col, rot=(0, 0, 0), bisel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    if CAJA_APLICA:
        for v in ob.data.vertices:
            v.co = Vector((v.co.x * med[0], v.co.y * med[1], v.co.z * med[2]))
        ob.matrix_world = Matrix.LocRotScale(Vector(c), Euler(rot), Vector((1, 1, 1)))
    else:
        ob.matrix_world = Matrix.LocRotScale(Vector(c), Euler(rot), Vector(med))
    ob.name = nombre
    _a_col(ob, col)
    ob.data.materials.append(mat)
    if bisel:
        md = ob.modifiers.new("bisel", "BEVEL"); md.width = bisel; md.segments = 2; md.affect = "EDGES"
    return ob


def tubo(nombre, a, b, r, mat, col, lados=16, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    if d.length < 1e-6: return None
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=lados)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=d.length, vertices=lados)
    ob = bpy.context.active_object
    ob.matrix_world = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
    ob.name = nombre
    _a_col(ob, col)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def cable(nombre, puntos, r, mat, col, lados=10):
    """Cable curvo que pasa por los puntos (curva bezier con grosor)."""
    cu = bpy.data.curves.new(nombre, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.resolution_u = 12
    sp = cu.splines.new("NURBS"); sp.points.add(len(puntos) - 1)
    for p, q in zip(sp.points, puntos): p.co = (*q, 1)
    sp.order_u = min(4, len(puntos)); sp.use_endpoint_u = True
    ob = bpy.data.objects.new(nombre, cu); col.objects.link(ob)
    cu.materials.append(mat)
    return ob


def ejes(d):
    d = Vector(d).normalized()
    ref = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    ex = d.cross(ref).normalized(); ey = d.cross(ex).normalized()
    return ex, ey


# ------------------------------------------------------------------ render
def configurar_render(muestras, ancho, alto, exposicion=-0.3, look="AgX - Punchy"):
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.device = "CPU"
    esc.cycles.samples = muestras
    esc.cycles.use_denoising = True
    esc.cycles.max_bounces = 8; esc.cycles.transmission_bounces = 8; esc.cycles.glossy_bounces = 4
    esc.cycles.volume_bounces = 1
    esc.render.resolution_x = ancho; esc.render.resolution_y = alto
    esc.render.image_settings.file_format = "PNG"
    esc.view_settings.view_transform = "AgX"
    esc.view_settings.look = look
    esc.view_settings.exposure = exposicion
    esc.render.threads_mode = "AUTO"


def luz(nombre, tipo, loc, rot, energia, color, tam=1.0, reflejos=False):
    esc = bpy.context.scene
    d = bpy.data.lights.new(nombre, tipo); d.energy = energia; d.color = color
    if tipo == "AREA": d.size = tam
    if tipo in ("POINT", "SPOT"): d.shadow_soft_size = tam
    if tipo == "SUN": d.angle = tam
    o = bpy.data.objects.new(nombre, d); o.matrix_world = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((1, 1, 1)))
    o.visible_camera = False
    if not reflejos and tipo != "SUN":
        o.visible_glossy = False; o.visible_transmission = False
    esc.collection.objects.link(o)
    return o


def camara(loc, rot, lente=90.0, sensor=36.0):
    esc = bpy.context.scene
    d = bpy.data.cameras.new("cam"); d.lens = lente; d.sensor_width = sensor; d.sensor_fit = "HORIZONTAL"
    o = bpy.data.objects.new("cam", d); esc.collection.objects.link(o)
    o.matrix_world = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((1, 1, 1)))
    esc.camera = o
    return o


def render(ruta, transparente=False):
    esc = bpy.context.scene
    esc.render.film_transparent = transparente
    esc.render.image_settings.color_mode = "RGBA" if transparente else "RGB"
    esc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def capas(salida, nombres_cols, pasadas):
    """pasadas: lista de (archivo, colecciones que se ven, colecciones que tapan). Render con transparencia."""
    lc = bpy.context.scene.view_layers[0].layer_collection.children
    for archivo, ver, tapa in pasadas:
        for c in nombres_cols:
            lc[c].exclude = c not in ver and c not in tapa
            lc[c].holdout = c in tapa
        render(os.path.join(salida, archivo), transparente=True)
    for c in nombres_cols:
        lc[c].exclude = False; lc[c].holdout = False
