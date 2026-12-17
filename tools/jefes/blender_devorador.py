#!/usr/bin/env python3
"""El Devorador de Esporas (o Behemoth Fúngico), jefe de la Selva (idea de Edwin, 17 dic), en el estilo realista de
los jefes aprobados. Su imagen de concepto es la dirección de arte; el modelo es propio.

Arena: el claro hundido junto a la grieta. Escalones de piedra con musgo a la izquierda (SERA entra por ahí), suelo de
lodo con charcos y raíces, espinas óseas clavadas, troncos gigantes retorcidos y lianas detrás. El plano B lejano (la
selva aprobada, oscurecida y con niebla verde) lo pone devorador_fija.py.

Bestia: cuatro patas, piel escamosa oscura con musgo bioluminiscente, placas de corteza y espinas óseas en el lomo,
sacos de esporas amarillo-verde que brillan en el lomo y el vientre (son su propia luz), hongos que le crecen encima,
cabeza pesada con la boca abierta, colmillos y dos mandíbulas laterales, y garras que se hunden en el lodo.

Misma escala y cámara que los otros jefes: 1 m = 40 px en y=0, cámara 90 mm a 20 m, suelo en la fila 196.
Uso: python3 tools/jefes/blender_devorador.py SALIDA_DIR [muestras] [escala]
Capas: escena.png, fondo.png (troncos y lianas: van al plano B), cuerpo.png (suelo y cuerpo: plano A),
cabeza.png (cabeza y mandíbulas: sprites), solo_jefe.png (máscara del cuerpo).
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler, Quaternion
import bl

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/dev_r"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESCALA = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(7)
ESPORA = (0.75, 1.0, 0.15)

esc = bl.nueva_escena()
col_fondo = bl.coleccion("fondo")
col_suelo = bl.coleccion("suelo")
col_jefe = bl.coleccion("jefe")
col_cabeza = bl.coleccion("cabeza")


# ---------------------------------------------------------------- materiales
def mat_piel(nombre, base=(0.07, 0.085, 0.045), musgo=0.55, brillo_musgo=1.2):
    """Piel escamosa: escamas con Voronoi (color y relieve), musgo bioluminiscente en lo que mira hacia arriba."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    vo = n.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 9.0
    l.new(tc.outputs["Object"], vo.inputs["Vector"])
    ce = bl.rampa(n, tuple(c * 0.45 for c in base), tuple(min(1, c * 1.8) for c in base), 0.0, 0.55)
    l.new(vo.outputs["Distance"], ce.inputs["Fac"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.03
    l.new(vo.outputs["Distance"], bu.inputs["Height"])
    l.new(bu.outputs["Normal"], b.inputs["Normal"])
    # musgo: ruido grande, solo donde la normal mira hacia arriba
    r = bl.ruido(n, 1.6, 6, tc.outputs["Object"], l, 0.4)
    geo = n.new("ShaderNodeNewGeometry")
    sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sep.inputs["Vector"])
    arriba = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.15, 0.7)
    l.new(sep.outputs["Z"], arriba.inputs["Fac"])
    manchas = bl.rampa(n, (0, 0, 0), (1, 1, 1), 1 - musgo - 0.05, 1 - musgo + 0.08)
    l.new(r.outputs["Fac"], manchas.inputs["Fac"])
    mk = bl.mate(n, l, "MULTIPLY", arriba.outputs["Color"], manchas.outputs["Color"])
    cm = bl.ruido(n, 14, 4, tc.outputs["Object"], l)
    cmus = bl.rampa(n, (0.04, 0.12, 0.02), (0.22, 0.42, 0.06), 0.3, 0.8)
    l.new(cm.outputs["Fac"], cmus.inputs["Fac"])
    mz = bl.mezcla(n, l, ce.outputs["Color"], cmus.outputs["Color"], 1.0)
    l.new(mk.outputs["Value"], mz.inputs["Factor"])
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Emission Color"].default_value = (0.35, 0.9, 0.12, 1)
    em = bl.mate(n, l, "MULTIPLY", mk.outputs["Value"], cm.outputs["Fac"])
    em2 = bl.mate(n, l, "MULTIPLY", em.outputs["Value"], brillo_musgo)
    l.new(em2.outputs["Value"], b.inputs["Emission Strength"])
    return m


def mat_corteza(nombre, color=(0.2, 0.17, 0.12), musgo=0.4):
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (8, 8, 1.2)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = n.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.inputs["Scale"].default_value = 3
    w.inputs["Distortion"].default_value = 8; w.inputs["Detail"].default_value = 4
    l.new(mp.outputs["Vector"], w.inputs["Vector"])
    c = bl.rampa(n, tuple(x * 0.35 for x in color), color, 0.2, 0.8)
    l.new(w.outputs["Fac"], c.inputs["Fac"])
    bu = n.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.8
    l.new(w.outputs["Fac"], bu.inputs["Height"]); l.new(bu.outputs["Normal"], b.inputs["Normal"])
    r = bl.ruido(n, 1.2, 5, tc.outputs["Object"], l, 0.5)
    mm = bl.rampa(n, (0, 0, 0), (1, 1, 1), 1 - musgo, 1 - musgo + 0.1)
    l.new(r.outputs["Fac"], mm.inputs["Fac"])
    mz = bl.mezcla(n, l, c.outputs["Color"], (0.08, 0.2, 0.04, 1), 1.0)
    l.new(mm.outputs["Color"], mz.inputs["Factor"])
    l.new(mz.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def mat_lodo():
    m, n, l, b = bl.nodos("lodo")
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 0.9, 6, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, (0.03, 0.03, 0.02), (0.11, 0.09, 0.06), 0.3, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    ch = bl.rampa(n, (0.08, 0.08, 0.08), (0.75, 0.75, 0.75), 0.42, 0.5)    # charcos: lisos y brillantes
    l.new(r.outputs["Fac"], ch.inputs["Fac"])
    l.new(ch.outputs["Color"], b.inputs["Roughness"])
    return m


PIEL = mat_piel("piel")
PIEL_CAB = mat_piel("piel_cabeza", base=(0.08, 0.09, 0.05), musgo=0.35)
HUESO = bl.mat_simple("hueso", (0.62, 0.56, 0.42), rough=0.45)
HUESO_OSC = bl.mat_simple("hueso_osc", (0.35, 0.3, 0.2), rough=0.55)
CORTEZA = mat_corteza("corteza", (0.22, 0.19, 0.13), 0.35)
CORTEZA_ARB = mat_corteza("corteza_arbol", (0.17, 0.15, 0.11), 0.5)
SACO = bl.mat_simple("saco", (0.55, 0.75, 0.1), rough=0.25, coat=0.6, emis=ESPORA, fuerza=7.0, trans=0.2)
BOCA = bl.mat_simple("boca", (0.35, 0.06, 0.06), rough=0.3, coat=0.5, emis=(0.5, 0.05, 0.03), fuerza=0.4)
GARGANTA = bl.mat_simple("garganta", (0.2, 0.25, 0.05), emis=ESPORA, fuerza=5.0)
OJO = bl.mat_simple("ojo", (1, 0.9, 0.2), emis=(0.9, 1.0, 0.2), fuerza=30)
HONGO = bl.mat_simple("hongo", (0.62, 0.42, 0.28), rough=0.6)
HONGO_LUZ = bl.mat_simple("hongo_luz", (0.6, 0.7, 0.4), emis=(0.6, 1.0, 0.3), fuerza=3.0)
LODO = mat_lodo()
PIEDRA = mat_corteza("piedra", (0.2, 0.2, 0.18), 0.55)
LIANA = mat_corteza("liana", (0.12, 0.14, 0.07), 0.3)


# ---------------------------------------------------------------- metabolas
def metabolas(nombre, elementos, mat, col, res=0.06):
    """elementos: (tipo, centro, tamaños, giro en grados (x, y, z), radio). Se pasa a malla para poder darle
    material por coordenadas del objeto y modificadores."""
    mb = bpy.data.metaballs.new(nombre)
    mb.resolution = res; mb.render_resolution = res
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
    tx = bpy.data.textures.new(nombre + "_tx", "VORONOI"); tx.noise_scale = 0.18
    md = o.modifiers.new("escamas", "DISPLACE"); md.texture = tx; md.strength = 0.04; md.texture_coords = "OBJECT"
    return o


def cono(nombre, base, punta, r, mat, col, lados=10):
    return bl.tubo(nombre, base, punta, r, mat, col, lados=lados, r2=0.004)


def espina_curva(nombre, base, dir_, largo, r, mat, col, curva=0.3):
    """Espina o colmillo curvo: tramos cónicos que se doblan hacia atrás."""
    d = Vector(dir_).normalized()
    atras = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, -1))
    p = Vector(base)
    n = 4
    for i in range(n):
        q = p + (d * (1 - curva * i / n) + atras * curva * i / n).normalized() * (largo / n)
        bl.tubo(f"{nombre}_{i}", p, q, r * (1 - i / n) + 0.004, mat, col, lados=10, r2=r * (1 - (i + 1) / n) + 0.004)
        p = q


# ---------------------------------------------------------------- la bestia
Y = 1.2           # plano medio del cuerpo
LADO = Y - 0.95   # costado que mira a la cámara


def cuerpo():
    J = col_jefe
    E = "ELLIPSOID"
    el = [
        (E, (1.9, Y, 2.25), (1.9, 1.05, 1.0), (0, -4, 0), 1.0),     # tronco
        (E, (0.35, Y, 2.45), (1.05, 1.0, 1.05), (0, 10, 0), 1.0),   # hombros, altos
        (E, (3.5, Y, 2.15), (0.95, 0.95, 0.95), (0, 0, 0), 1.0),    # cadera
        (E, (1.7, Y, 1.5), (1.45, 0.85, 0.55), (0, 0, 0), 1.0),     # vientre colgado
        (E, (-0.55, Y, 2.55), (0.75, 0.62, 0.62), (0, 20, 0), 1.0), # cuello hacia la cabeza
        ("CAPSULE", (5.0, Y + 0.3, 1.75), (1.1, 0, 0), (0, 18, 8), 0.55),   # cola (sale de cuadro)
    ]
    # patas: delanteras bajo el hombro, traseras bajo la cadera; cerca (y bajo) y lejos (y alto)
    for dy, dx in ((-0.75, 0.0), (0.75, 0.35)):
        el += [(E, (0.25 + dx, Y + dy, 1.65), (0.5, 0.42, 0.72), (0, -12, 0), 1.0),
               (E, (-0.05 + dx, Y + dy, 0.65), (0.36, 0.34, 0.62), (0, 8, 0), 1.0),
               (E, (-0.25 + dx, Y + dy - 0.05, 0.13), (0.62, 0.45, 0.17), (0, 0, 0), 1.0)]
        el += [(E, (3.3 + dx, Y + dy, 1.75), (0.66, 0.48, 0.85), (0, 18, 0), 1.0),
               (E, (3.65 + dx, Y + dy, 0.7), (0.34, 0.32, 0.62), (0, -14, 0), 1.0),
               (E, (3.4 + dx, Y + dy - 0.05, 0.13), (0.6, 0.45, 0.17), (0, 0, 0), 1.0)]
    metabolas("cuerpo", el, PIEL, J)
    # garras: tres por pie, hacia delante y abajo, hundidas en el lodo
    for dy, dx in ((-0.75, 0.0), (0.75, 0.35)):
        for px in (-0.25 + dx, 3.4 + dx):
            for k, oy in enumerate((-0.3, 0.0, 0.3)):
                espina_curva(f"garra{px}{dy}{k}", (px - 0.45, Y + dy - 0.05 + oy, 0.18), (-1, oy * 0.6, -0.35),
                             0.55, 0.09, HUESO, J, 0.5)
    # espinas óseas y placas de corteza a lo largo del lomo (las de la cruz son las más grandes)
    for i in range(16):
        t = i / 15
        x = -0.3 + 4.3 * t
        z = 3.2 + 0.35 * math.sin(math.pi * min(1, t * 1.3)) - 0.5 * max(0, t - 0.75)
        for oy in (-0.45, 0.05, 0.5):
            if rnd.random() < 0.25: continue
            largo = (0.55 + 0.5 * math.sin(math.pi * t)) * rnd.uniform(0.8, 1.15) * (0.75 if oy else 1.0)
            base = (x + rnd.uniform(-0.1, 0.1), Y + oy, z - 0.12 - 0.25 * abs(oy))
            espina_curva(f"esp{i}{oy}", base, (0.35, oy * 0.5, 1.0), largo, 0.13, HUESO, J, 0.35)
            bl.caja(f"placa{i}{oy}", (base[0] - 0.05, base[1], base[2] + 0.05), (0.55, 0.45, 0.14), CORTEZA, J,
                    rot=(math.radians(oy * 40), math.radians(-15 + rnd.uniform(-10, 10)), rnd.uniform(-0.3, 0.3)),
                    bisel=0.04)
    # placas de corteza en los hombros y la cadera (costado cercano)
    for c in ((0.2, LADO + 0.1, 2.9), (0.75, LADO + 0.15, 2.5), (3.3, LADO + 0.15, 2.65), (3.75, LADO + 0.2, 2.3)):
        bl.caja("hombro", c, (0.6, 0.18, 0.45), CORTEZA, J, rot=(math.radians(80), math.radians(rnd.uniform(-20, 20)), 0), bisel=0.05)
        espina_curva("esp_h", (c[0], c[1] - 0.05, c[2] + 0.1), (0.2, -0.6, 0.8), 0.45, 0.08, HUESO, J, 0.3)
    # espolones en codos y rodillas
    for c in ((0.45, LADO + 0.25, 1.2), (3.75, LADO + 0.2, 1.3)):
        espina_curva("espolon", c, (0.9, -0.3, 0.2), 0.5, 0.09, HUESO, J, 0.3)
    # sacos de esporas: un racimo en el lomo y otro en el vientre (son la luz propia del jefe)
    for (cx, cz, n, rr) in ((2.7, 3.05, 9, 0.3), (1.6, 2.95, 5, 0.22)):
        for k in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            bl.esfera(f"saco_l{k}", (cx + 0.45 * math.cos(a), LADO + 0.35 + rnd.uniform(0, 0.35), cz + 0.3 * math.sin(a)),
                      rr * rnd.uniform(0.6, 1.0), SACO, J, esc=(1, 0.8, 0.9))
    for k in range(12):
        x = 0.7 + 2.0 * k / 11 + rnd.uniform(-0.1, 0.1)
        bl.esfera(f"saco_v{k}", (x, LADO + 0.45, 1.15 + rnd.uniform(-0.12, 0.15)), rnd.uniform(0.13, 0.24), SACO, J,
                  esc=(1, 0.7, 0.85))
    # hongos que le crecen en el lomo y el hombro
    for (x, z) in ((1.2, 3.25), (1.5, 3.35), (2.1, 3.3), (0.6, 3.05), (3.2, 2.95), (2.4, 2.7)):
        y = LADO + 0.25 + rnd.uniform(0, 0.3)
        bl.tubo("pie", (x, y, z - 0.15), (x + 0.05, y, z + 0.1), 0.04, HONGO, J)
        bl.esfera("som", (x + 0.05, y, z + 0.12), 0.17, HONGO, J, esc=(1, 1, 0.35))
    for k in range(4):
        bl.esfera("hongo_luz", (0.9 + k * 0.6, LADO + 0.2, 2.55 + rnd.uniform(-0.2, 0.2)), 0.06, HONGO_LUZ, J)


def cabeza():
    C = col_cabeza
    E = "ELLIPSOID"
    hx, hz = -1.45, 2.75
    metabolas("craneo", [
        (E, (hx, Y - 0.1, hz), (0.8, 0.62, 0.55), (0, 8, 0), 1.0),
        (E, (hx - 0.75, Y - 0.1, hz - 0.08), (0.6, 0.47, 0.32), (0, 10, 0), 1.0),    # hocico (mandíbula de arriba)
    ], PIEL_CAB, C)
    metabolas("mandibula", [
        (E, (hx - 0.55, Y - 0.1, hz - 0.85), (0.78, 0.42, 0.2), (0, -26, 0), 1.0),   # mandíbula de abajo, muy abierta
    ], PIEL_CAB, C)
    # boca abierta: interior rojo y la garganta que brilla con esporas
    bl.esfera("boca", (hx - 0.45, Y + 0.05, hz - 0.5), 0.5, BOCA, C, esc=(1.15, 0.7, 0.75))
    bl.esfera("garganta", (hx - 0.1, Y + 0.05, hz - 0.45), 0.2, GARGANTA, C, esc=(1, 0.8, 1.3))
    # colmillos de arriba (hacia abajo) y de abajo (hacia arriba), en los dos bordes de la boca
    for lado in (-0.42, 0.25):
        for k in range(7):
            t = k / 6
            x = hx - 1.25 + 0.95 * t
            espina_curva(f"diente_s{lado}{k}", (x, Y - 0.1 + lado, hz - 0.3 - 0.05 * t), (0.15, 0, -1),
                         rnd.uniform(0.22, 0.38) * (1.3 if k in (1, 4) else 1.0), 0.05, HUESO, C, 0.2)
            espina_curva(f"diente_i{lado}{k}", (x + 0.1 + 0.3 * t, Y - 0.1 + lado, hz - 1.05 + 0.45 * t), (0.1, 0, 1),
                         rnd.uniform(0.18, 0.3) * (1.3 if k == 2 else 1.0), 0.045, HUESO, C, 0.2)
    # mandíbulas laterales (la tercera y cuarta boca de la bestia): pinzas de hueso abiertas hacia los costados
    for lado in (-1, 1):
        y = Y - 0.1 + lado * 0.6
        espina_curva(f"mand_lat{lado}", (hx - 0.3, y, hz - 0.35), (-0.8, lado * 0.6, -0.3), 1.0, 0.11, HUESO_OSC, C, 0.45)
    # ojos amarillo-verde bajo la ceja de hueso
    for y, x in ((Y - 0.62, hx - 0.2), (Y + 0.35, hx - 0.15)):
        bl.esfera("ojo", (x, y, hz + 0.22), 0.085, OJO, C)
        bl.caja("ceja", (x + 0.05, y, hz + 0.35), (0.42, 0.22, 0.12), CORTEZA, C, rot=(0, math.radians(15), 0), bisel=0.03)
    # cuernos y espinas del cráneo
    for k, (dx, dy) in enumerate(((0.2, -0.45), (0.5, -0.3), (0.35, 0.3), (0.7, 0.1), (0.0, -0.1))):
        espina_curva(f"cuerno{k}", (hx + dx, Y - 0.1 + dy, hz + 0.4), (0.7, dy * 0.4, 0.9), 0.6 - 0.05 * k, 0.1, HUESO, C, 0.4)
    # baba de esporas que cuelga de la mandíbula
    bl.cable("baba", [(hx - 0.8, LADO + 0.2, hz - 0.35), (hx - 0.75, LADO + 0.15, hz - 0.7), (hx - 0.7, LADO + 0.2, hz - 0.95)],
             0.02, GARGANTA, C)


# ---------------------------------------------------------------- el claro
def claro():
    S, F = col_suelo, col_fondo
    bl.caja("suelo", (0, 2.5, -0.15), (14, 11, 0.3), LODO, S)
    # escalones de piedra con musgo a la izquierda, detrás de donde para SERA
    for k in range(5):
        x1 = -2.6 - 0.45 * k
        bl.caja(f"escalon{k}", ((x1 - 4.8) / 2, 1.8 + 0.3 * k, 0.15 + 0.3 * k), (x1 + 4.8, 2.2, 0.32), PIEDRA, S,
                rot=(0, 0, math.radians(rnd.uniform(-3, 3))), bisel=0.06)
    # raíces que cruzan el piso y espinas óseas clavadas (las que dejó la fase 1)
    for k in range(5):
        x0 = rnd.uniform(-4, 3)
        bl.cable(f"raiz{k}", [(x0, rnd.uniform(0.5, 3), 0.05), (x0 + 1.0, rnd.uniform(0, 2), 0.18),
                              (x0 + 2.2, rnd.uniform(0.5, 3), 0.02)], rnd.uniform(0.08, 0.16), CORTEZA_ARB, S)
    for (x, y, a) in ((-2.4, 0.9, 25), (-1.0, 0.2, -20), (-2.0, 2.6, 15), (-4.3, 1.2, 30)):
        espina_curva(f"clavada{x}", (x, y, -0.05), (math.sin(math.radians(a)), 0, 1), rnd.uniform(0.6, 0.9), 0.1, HUESO, S, 0.25)
    # troncos gigantes retorcidos y lianas (al plano B)
    for (pts, r) in (([(-3.8, 6, -0.5), (-3.0, 6.5, 2.5), (-3.9, 7, 5.5), (-3.2, 7.5, 9)], 1.0),
                     ([(4.8, 7, -0.5), (3.9, 7.5, 3), (4.7, 8, 7)], 0.9),
                     ([(0.6, 12, -0.5), (1.2, 12.5, 4), (0.3, 13, 9)], 0.55),
                     ([(-1.6, 14, -0.5), (-2.2, 14, 5), (-1.4, 14, 9)], 0.5)):
        bl.cable("tronco", pts, r, CORTEZA_ARB, F, lados=16)
    for k in range(4):            # hongos de repisa en el tronco izquierdo
        bl.esfera("repisa", (-2.7 - 0.15 * k, 5.6, 1.2 + 0.6 * k), 0.4, HONGO, F, esc=(1, 0.8, 0.22))
    for k in range(10):
        x = rnd.uniform(-4.5, 4.5); y = rnd.uniform(3.5, 9)
        bl.cable(f"liana{k}", [(x, y, 7.5), (x + rnd.uniform(-0.6, 0.6), y, rnd.uniform(3, 5)),
                               (x + rnd.uniform(-0.4, 0.4), y, rnd.uniform(1.5, 4.5))], rnd.uniform(0.03, 0.07), LIANA, F)


cuerpo()
cabeza()
claro()

# ---------------------------------------------------------------- luz y cámara
w = bpy.data.worlds.new("mundo"); esc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.025, 0.018, 1)
bl.luz("luna", "SUN", (0, 0, 30), (math.radians(-30), math.radians(-30), 0), 1.4, (0.65, 0.85, 0.8), 0.2)
bl.luz("relleno", "AREA", (-4, -14, 6), (math.radians(65), 0, math.radians(-15)), 900, (0.55, 0.75, 0.65), 10)
# los sacos de esporas alumbran el vientre, el lodo y el pecho
for (x, y, z, e) in ((1.6, LADO - 0.4, 1.0, 120), (2.7, LADO - 0.3, 3.1, 90), (-1.5, LADO - 0.4, 2.2, 70)):
    bl.luz("espora", "POINT", (x, y, z), (0, 0, 0), e, ESPORA, 0.4)
# luces de borde detrás de la bestia: la niebla verde iluminada y un rayo de luna frío
bl.luz("borde_verde", "AREA", (5, 8, 4), (math.radians(-80), math.radians(35), 0), 3000, (0.6, 1.0, 0.35), 5)
bl.luz("borde_fria", "AREA", (-4, 8, 8), (math.radians(-55), math.radians(-25), 0), 2500, (0.6, 0.8, 1.0), 4)
bl.luz("clave", "AREA", (-7, 1, 8), (math.radians(50), math.radians(-35), 0), 900, (0.8, 0.95, 0.85), 6)
bl.camara((0, -20, 2.1), (math.radians(90), 0, 0), float(os.environ.get("LENTE", 90)))
bl.configurar_render(MUESTRAS, 320 * ESCALA, 224 * ESCALA, exposicion=float(os.environ.get("EXPO", "0.0")),
                     look="AgX - Medium High Contrast")

bl.render(os.path.join(OUT, "escena.png"), transparente=True)
if os.environ.get("SOLO_ESCENA"): sys.exit(0)
cols = ["fondo", "suelo", "jefe", "cabeza"]
bl.capas(OUT, cols,
         [("fondo.png", ["fondo"], ["suelo", "jefe", "cabeza"]),
          ("cuerpo.png", ["suelo", "jefe"], ["cabeza"]),
          ("cabeza.png", ["cabeza"], ["suelo", "jefe"]),
          ("solo_jefe.png", ["jefe"], ["suelo", "cabeza"])])
print("listo", OUT)
