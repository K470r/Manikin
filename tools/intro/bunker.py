"""Materiales del búnker de SERA (piso técnico y frentes de gabinete), compartidos por las escenas del laboratorio
y de la sala de servidores."""
import bpy
import bl


def mat_piso():
    m, n, l, b = bl.nodos("piso")
    tc = n.new("ShaderNodeTexCoord")
    # baldosas de piso técnico 60 cm con juntas
    br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0 / 0.6
    br.offset = 0.0; br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Color1"].default_value = (0.05, 0.055, 0.06, 1); br.inputs["Color2"].default_value = (0.04, 0.045, 0.05, 1)
    br.inputs["Mortar"].default_value = (0.005, 0.005, 0.006, 1)
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    l.new(br.outputs["Color"], b.inputs["Base Color"])
    r = bl.ruido(n, 3.0, 6, tc.outputs["Object"], l)
    rr = bl.rampa(n, (0.08, 0.08, 0.08), (0.35, 0.35, 0.35), 0.4, 0.7)
    l.new(r.outputs["Fac"], rr.inputs["Fac"])
    l.new(rr.outputs["Color"], b.inputs["Roughness"])
    b.inputs["Metallic"].default_value = 0.2
    return m


def mat_frente():
    """Frente de gabinete: unidades de servidor de 1U y 2U apiladas (franjas con canto claro arriba y sombra abajo),
    manijas a los lados, rejilla fina, y una columna de LEDs apagados (algunos con un resto de luz azul)."""
    m, n, l, b = bl.nodos("frente")
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    comb = n.new("ShaderNodeCombineXYZ")
    l.new(sep.outputs["Y"], comb.inputs["X"]); l.new(sep.outputs["Z"], comb.inputs["Y"])
    v = comb.outputs["Vector"]
    br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
    br.offset = 0.0; br.squash = 1.0
    br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.089
    br.inputs["Mortar Size"].default_value = 0.007; br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (0.05, 0.053, 0.06, 1); br.inputs["Color2"].default_value = (0.16, 0.17, 0.19, 1)
    br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1)
    l.new(v, br.inputs["Vector"])
    # rejilla fina sobre las unidades
    pv = n.new("ShaderNodeTexVoronoi"); pv.inputs["Scale"].default_value = 160.0; pv.inputs["Randomness"].default_value = 0.0
    l.new(v, pv.inputs["Vector"])
    hueco = bl.rampa(n, (0.35, 0.35, 0.35), (1, 1, 1), 0.2, 0.35)
    l.new(pv.outputs["Distance"], hueco.inputs["Fac"])
    c = bl.mezcla(n, l, br.outputs["Color"], hueco.outputs["Color"], 1.0, modo="MULTIPLY")
    l.new(c.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.3
    # relieve: la junta entre unidades se hunde (el canto de arriba agarra la luz azul)
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0; bump.inputs["Distance"].default_value = 0.004
    l.new(br.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs["Normal"], b.inputs["Normal"])
    # LEDs: columna en el borde izquierdo de cada unidad; unos pocos con brillo azul tenue
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / 0.03, 1 / 0.0445, 1)
    l.new(v, mp.inputs["Vector"])
    lv = n.new("ShaderNodeTexVoronoi"); lv.inputs["Scale"].default_value = 1.0; lv.inputs["Randomness"].default_value = 0.0
    l.new(mp.outputs["Vector"], lv.inputs["Vector"])
    punto = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.12, 0.2)
    l.new(lv.outputs["Distance"], punto.inputs["Fac"])
    sel = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.965, 0.97)
    l.new(lv.outputs["Color"], sel.inputs["Fac"])
    k = bl.mate(n, l, "MULTIPLY", punto.outputs["Color"], sel.outputs["Color"])
    b.inputs["Emission Color"].default_value = (0.2, 0.6, 1.0, 1)
    ke = bl.mate(n, l, "MULTIPLY", k.outputs["Value"], 2.0)
    l.new(ke.outputs["Value"], b.inputs["Emission Strength"])
    return m
