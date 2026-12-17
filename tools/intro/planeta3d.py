"""Tierra-276 en Blender: océano, continentes, nubes, luces de ciudad en el lado de noche, incendios y atmósfera.

El lado de noche se calcula en el material con el producto punto entre la normal y la dirección del sol, así las
ciudades solo brillan donde es de noche y la atmósfera solo se enciende donde le da el sol (con el anaranjado del
atardecer en la línea que separa el día de la noche).
"""
import math
import bpy
from mathutils import Vector
import bl


def _punto_sol(n, l, sol, a, b):
    """Valor 0..1: 0 de noche, 1 de día, con transición entre a y b del producto punto normal·sol."""
    geo = n.new("ShaderNodeNewGeometry")
    dot = n.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    l.new(geo.outputs["Normal"], dot.inputs[0]); dot.inputs[1].default_value = tuple(sol)
    mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = a; mr.inputs["From Max"].default_value = b
    l.new(dot.outputs["Value"], mr.inputs["Value"])
    return mr.outputs["Result"]


def mat_tierra(sol, R, incendios=0.6):
    m, n, l, b = bl.nodos("tierra")
    tc = n.new("ShaderNodeTexCoord")
    co = tc.outputs["Object"]
    # continentes
    r1 = bl.ruido(n, 0.16 * 10 / R, 12, co, l, 0.0)
    r1.inputs["Roughness"].default_value = 0.62
    tierra = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.535, 0.545)
    l.new(r1.outputs["Fac"], tierra.inputs["Fac"])
    r1.inputs["Distortion"].default_value = 0.35
    # colores de tierra: verde oscuro, ocre, desierto
    r2 = bl.ruido(n, 0.5 * 10 / R, 6, co, l, 0.2)
    rc = n.new("ShaderNodeValToRGB"); e = rc.color_ramp.elements
    e[0].position = 0.35; e[0].color = (0.035, 0.06, 0.025, 1)
    e[1].position = 0.7; e[1].color = (0.22, 0.16, 0.08, 1)
    x = e.new(0.52); x.color = (0.08, 0.09, 0.04, 1)
    l.new(r2.outputs["Fac"], rc.inputs["Fac"])
    oceano = (0.004, 0.012, 0.035)
    base = bl.mezcla(n, l, oceano, rc.outputs["Color"], tierra.outputs["Color"])
    l.new(base.outputs["Result"], b.inputs["Base Color"])
    rough = bl.mezcla(n, l, (0.25, 0.25, 0.25), (0.9, 0.9, 0.9), tierra.outputs["Color"])
    l.new(rough.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.6
    # ciudades: puntos finos sobre tierra, más cerca de las costas
    r3 = bl.ruido(n, 1.1 * 10 / R, 6, co, l, 0.0)          # regiones pobladas
    reg = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.42, 0.58)
    l.new(r3.outputs["Fac"], reg.inputs["Fac"])
    r5 = bl.ruido(n, 9.0 * 10 / R, 2, co, l, 0.0)          # pueblos y ciudades sueltas
    pun = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.55, 0.66)
    l.new(r5.outputs["Fac"], pun.inputs["Fac"])
    ciu = n.new("ShaderNodeMath"); ciu.operation = "MULTIPLY"
    l.new(reg.outputs["Color"], ciu.inputs[0]); l.new(pun.outputs["Color"], ciu.inputs[1])
    costa = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.535, 0.60)
    l.new(r1.outputs["Fac"], costa.inputs["Fac"])
    costa_inv = bl.mate(n, l, "SUBTRACT", 1.3, costa.outputs["Color"])
    c1 = bl.mate(n, l, "MULTIPLY", ciu.outputs[0], tierra.outputs["Color"])
    c2 = bl.mate(n, l, "MULTIPLY", c1.outputs["Value"], costa_inv.outputs["Value"])
    dia = _punto_sol(n, l, sol, -0.05, 0.12)
    noche = bl.mate(n, l, "SUBTRACT", 1.0, dia)
    c3 = bl.mate(n, l, "MULTIPLY", c2.outputs["Value"], noche.outputs["Value"])
    # incendios: manchas grandes que tapan parte de las ciudades con naranja rojo
    r4 = bl.ruido(n, 0.9 * 10 / R, 4, co, l, 0.5)
    fue = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.70 - 0.08 * incendios, 0.74 - 0.08 * incendios)
    l.new(r4.outputs["Fac"], fue.inputs["Fac"])
    f1 = bl.mate(n, l, "MULTIPLY", fue.outputs["Color"], tierra.outputs["Color"])
    f2 = bl.mate(n, l, "MULTIPLY", f1.outputs["Value"], noche.outputs["Value"])
    f3 = bl.mate(n, l, "MULTIPLY", f2.outputs["Value"], r3.outputs["Fac"])
    col_e = bl.mezcla(n, l, (1.0, 0.72, 0.38), (1.0, 0.22, 0.03), fue.outputs["Color"])
    fuerza = bl.mate(n, l, "ADD", bl.mate(n, l, "MULTIPLY", c3.outputs["Value"], 12.0).outputs["Value"],
                     bl.mate(n, l, "MULTIPLY", f3.outputs["Value"], 9.0).outputs["Value"])
    l.new(col_e.outputs["Result"], b.inputs["Emission Color"])
    l.new(fuerza.outputs["Value"], b.inputs["Emission Strength"])
    return m


def mat_nubes(sol, R):
    m = bpy.data.materials.new("nubes"); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 0.32 * 10 / R, 10, tc.outputs["Object"], l, 0.8)
    r.inputs["Roughness"].default_value = 0.6
    a = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.52, 0.66)
    l.new(r.outputs["Fac"], a.inputs["Fac"])
    dif = n.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (0.8, 0.82, 0.86, 1)
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    l.new(a.outputs["Color"], mx.inputs["Fac"]); l.new(tr.outputs[0], mx.inputs[1]); l.new(dif.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    return m


def mat_atmosfera(sol, fuerza=3.0):
    m = bpy.data.materials.new("atmosfera"); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    for x in list(n): n.remove(x)
    out = n.new("ShaderNodeOutputMaterial")
    lw = n.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    borde = bl.mate(n, l, "POWER", lw.outputs["Facing"], 3.0)
    dia = _punto_sol(n, l, sol, -0.35, 0.35)
    k0 = bl.mate(n, l, "MULTIPLY", borde.outputs["Value"], dia)
    geo = n.new("ShaderNodeNewGeometry")
    frente = bl.mate(n, l, "SUBTRACT", 1.0, geo.outputs["Backfacing"])
    k = bl.mate(n, l, "MULTIPLY", k0.outputs["Value"], frente.outputs["Value"])
    # color: azul de día, anaranjado en el atardecer (dia ~ 0.3..0.6)
    cr = n.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.9, 0.25, 0.05, 1)
    e[1].position = 0.75; e[1].color = (0.25, 0.55, 1.0, 1)
    x = e.new(0.35); x.color = (1.0, 0.55, 0.25, 1)
    l.new(dia, cr.inputs["Fac"])
    em = n.new("ShaderNodeEmission"); l.new(cr.outputs["Color"], em.inputs["Color"])
    kf = bl.mate(n, l, "MULTIPLY", k.outputs["Value"], fuerza)
    l.new(kf.outputs["Value"], em.inputs["Strength"])
    tr = n.new("ShaderNodeBsdfTransparent")
    ad = n.new("ShaderNodeAddShader")
    l.new(tr.outputs[0], ad.inputs[0]); l.new(em.outputs[0], ad.inputs[1])
    l.new(ad.outputs[0], out.inputs["Surface"])
    return m


def construir(col, R=10.0, sol=(0.8, 0.55, 0.25), incendios=0.6, nubes=True):
    s = Vector(sol).normalized()
    obs = [bl.esfera("tierra", (0, 0, 0), R, mat_tierra(s, R, incendios), col, seg=128)]
    if nubes:
        obs.append(bl.esfera("nubes", (0, 0, 0), R * 1.006, mat_nubes(s, R), col, seg=128))
    obs.append(bl.esfera("atmosfera", (0, 0, 0), R * 1.03, mat_atmosfera(s), col, seg=128))
    for o in obs:
        md = o.modifiers.new("sub", "SUBSURF"); md.levels = 1; md.render_levels = 2
    return obs
