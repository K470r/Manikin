"""Escenas en sombreado tipo cómic para la Genesis (técnica aprobada por Edwin el 17 dic para el fondo del jefe del
centro comercial; ver docs/jefes/estrella.md).

Cada material es una "clase". Blender calcula cuatro pasadas exactas a la resolución de la Genesis (un rayo al centro
de cada píxel, sin suavizado): clase, luz (todo blanco mate), profundidad y normal. `comic_fija.py` las convierte en
tonos planos con paletas a mano y contorno.

Uso:
    import comic
    esc, F = comic.escena()
    PIEDRA = comic.clase("piedra", sucio=0.4, alb=0.6)
    ... (piezas con bl.caja(..., PIEDRA, F) ...)
    comic.camara_orto(z_centro=2.1)
    comic.render_pasadas(OUT, muestras=32)
"""
import os, math
import bpy
from mathutils import Vector, Matrix, Euler
import bl

W, H = 320, 224
CLASES = {}


def escena():
    esc = bl.nueva_escena()
    bl.CAJA_APLICA = True
    CLASES.clear()
    return esc, bl.coleccion("fondo")


def clase(nombre, tipo="mate", fuerza=1.0, sucio=0.0, alb=0.8):
    """tipo: "mate" recibe luz; "luz" brilla con su fuerza; "cielo" sale en franjas por altura (z de 3 a 5 m por
    defecto, ver CIELO_Z)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    CLASES[nombre] = dict(k=len(CLASES) + 1, tipo=tipo, fuerza=fuerza, sucio=sucio, alb=alb, mat=m)
    return m


CIELO_Z = (3.0, 5.0)


def construir(nombre, pase):
    c = CLASES[nombre]; m = c["mat"]
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    sal = n.new("ShaderNodeOutputMaterial")
    def emite(entrada=None, color=None, fuerza=1.0):
        e = n.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = fuerza
        if entrada is not None: l.new(entrada, e.inputs["Color"])
        if color is not None: e.inputs["Color"].default_value = color
        l.new(e.outputs[0], sal.inputs["Surface"])
    if pase == "clase":
        v = c["k"] * 4 / 255.0; emite(color=(v, v, v, 1)); return
    if pase == "prof":
        cd = n.new("ShaderNodeCameraData"); dv = n.new("ShaderNodeMath"); dv.operation = "DIVIDE"
        dv.inputs[1].default_value = 128.0
        l.new(cd.outputs["View Z Depth"], dv.inputs[0]); emite(dv.outputs[0]); return
    if pase == "normal":
        g = n.new("ShaderNodeNewGeometry")
        mp = n.new("ShaderNodeVectorMath"); mp.operation = "MULTIPLY_ADD"
        mp.inputs[1].default_value = (0.5, 0.5, 0.5); mp.inputs[2].default_value = (0.5, 0.5, 0.5)
        l.new(g.outputs["Normal"], mp.inputs[0]); emite(mp.outputs[0]); return
    if c["tipo"] == "luz":
        emite(color=(1, 1, 1, 1), fuerza=c["fuerza"]); return
    if c["tipo"] == "cielo":
        g = n.new("ShaderNodeNewGeometry")
        sp = n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Position"], sp.inputs[0])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = CIELO_Z[0]; mr.inputs["From Max"].default_value = CIELO_Z[1]
        mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
        l.new(sp.outputs["Z"], mr.inputs["Value"])
        cmb = n.new("ShaderNodeCombineXYZ")
        for k in range(3): l.new(mr.outputs["Result"], cmb.inputs[k])
        emite(cmb.outputs[0]); return
    b = n.new("ShaderNodeBsdfDiffuse"); b.inputs["Roughness"].default_value = 1.0
    a = c["alb"]
    if c["sucio"] > 0:
        # manchas de mugre de borde duro: al bajar a pocos tonos quedan como manchas de cómic
        g = n.new("ShaderNodeNewGeometry")
        r = bl.ruido(n, 1.6, 6, g.outputs["Position"], l, 0.5)
        ra = bl.rampa(n, (a, a, a), (a * (1 - 0.55 * c["sucio"]),) * 3, 0.56, 0.62)
        l.new(r.outputs["Fac"], ra.inputs["Fac"])
        l.new(ra.outputs["Color"], b.inputs["Color"])
    else:
        b.inputs["Color"].default_value = (a, a, a, 1)
    l.new(b.outputs[0], sal.inputs["Surface"])


def texto(cuerpo, loc, tam, mat, col, alto=0.012, rot=(math.pi / 2, 0, 0)):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = cuerpo; cu.size = tam; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = alto
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    except Exception:
        pass
    ob = bpy.data.objects.new("txt", cu); col.objects.link(ob)
    ob.matrix_world = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((1, 1, 1)))
    cu.materials.append(mat)
    return ob


def camara_orto(z_centro=2.1, x_centro=0.0):
    """Cámara ortográfica de frente: 1 m = 40 px; múltiplos de 0,2 m caen en bordes de tile."""
    esc = bpy.context.scene
    d = bpy.data.cameras.new("cam"); d.type = "ORTHO"; d.ortho_scale = W / 40.0; d.sensor_fit = "HORIZONTAL"
    d.clip_end = 300
    o = bpy.data.objects.new("cam", d); esc.collection.objects.link(o)
    o.matrix_world = Matrix.LocRotScale(Vector((x_centro, -40, z_centro)), Euler((math.pi / 2, 0, 0)), Vector((1, 1, 1)))
    esc.camera = o
    return o


def sol(direccion, fuerza=2.2, mundo=0.12):
    d = Vector(direccion).normalized()
    bl.luz("sol", "SUN", (0, 0, 10), Vector((0, 0, -1)).rotation_difference(d).to_euler(), fuerza, (1, 1, 1), tam=0.02)
    esc = bpy.context.scene
    w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = mundo


def render_pasadas(out, muestras=32):
    os.makedirs(out, exist_ok=True)
    esc = bpy.context.scene
    bl.configurar_render(muestras, W, H, exposicion=0.0, look="None")
    esc.cycles.filter_width = 0.01
    esc.cycles.max_bounces = 3
    esc.render.image_settings.color_depth = "16"
    for nombre, ms, vista in (("clase", 1, "Raw"), ("prof", 1, "Raw"), ("normal", 1, "Raw"), ("luz", muestras, "Standard")):
        for c in CLASES: construir(c, nombre)
        esc.cycles.samples = ms
        esc.cycles.use_denoising = ms > 4
        try:
            esc.view_settings.view_transform = vista
        except TypeError:
            esc.view_settings.view_transform = "Standard"
        esc.view_settings.look = "None"
        bl.render(os.path.join(out, nombre + ".png"))
    with open(os.path.join(out, "clases.txt"), "w") as f:
        for c, v in CLASES.items(): f.write("%d %s %s\n" % (v["k"], c, v["tipo"]))
