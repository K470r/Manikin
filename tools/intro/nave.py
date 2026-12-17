"""La nave nodriza de los exterminadores, armada por piezas en Blender (la usan las escenas 1 y 4 de la intro).

Forma: punta de lanza de obsidiana partida en dos mandíbulas al frente, lomo con costillas, alas cortas hacia abajo
como garras, anillo de motores atrás con brillo violeta y, en la panza, filas de bahías rojas por donde sale la horda.
Nada redondo ni blando: placas con canto biselado (el canto agarra la luz del sol) y mucho detalle chico de casco.

Eje largo = +X (la punta), arriba = +Z. Largo total ~ 2*L.
"""
import math, random
import numpy as np
import bpy
from mathutils import Vector, Matrix, Euler
import bl


def _sec(x, w, h, z=0.0, pot=2.6, f=None):
    return ((x, 0, z), (0, 1, 0), (0, 0, 1), w, h, pot, f)


def mat_casco(nombre="casco", base=(0.16, 0.165, 0.18), escala=1.0):
    """Metal oscuro casi negro, barnizado, con paneles en relieve y variación de tono por placa."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / escala,) * 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    co = mp.outputs["Vector"]
    # paneles: celdas de voronoi tipo manhattan (rectángulos), tono distinto por celda y junta oscura
    pv = n.new("ShaderNodeTexVoronoi"); pv.distance = "CHEBYCHEV"; pv.inputs["Scale"].default_value = 7.0
    l.new(co, pv.inputs["Vector"])
    pe = n.new("ShaderNodeTexVoronoi"); pe.distance = "CHEBYCHEV"; pe.feature = "DISTANCE_TO_EDGE"
    pe.inputs["Scale"].default_value = 7.0
    l.new(co, pe.inputs["Vector"])
    junta = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.0, 0.03)
    l.new(pe.outputs["Distance"], junta.inputs["Fac"])
    tono = bl.rampa(n, tuple(c * 0.55 for c in base), tuple(min(1, c * 2.2) for c in base), 0.0, 1.0)
    l.new(pv.outputs["Color"], tono.inputs["Fac"])
    col = bl.mezcla(n, l, (0.004, 0.004, 0.006), tono.outputs["Color"], junta.outputs["Color"])
    l.new(col.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.6
    # rugosidad que cambia por placa: unas brillan más que otras
    rr = bl.rampa(n, (0.22, 0.22, 0.22), (0.5, 0.5, 0.5))
    l.new(pv.outputs["Distance"], rr.inputs["Fac"])
    l.new(rr.outputs["Color"], b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = 0.4; b.inputs["Coat Roughness"].default_value = 0.15
    # relieve de las juntas
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.02
    l.new(junta.outputs["Color"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_luz(nombre, color, fuerza):
    m, n, l, b = bl.nodos(nombre)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = fuerza
    return m


def construir(col, L=1.0, semilla=3, bahias_fuerza=12.0):
    """Arma la nave centrada en el origen. Devuelve la lista de objetos y la lista de bocas de bahía (posiciones
    locales en la panza, para soltar la horda desde ahí)."""
    rnd = random.Random(semilla)
    casco = mat_casco("casco", escala=L)
    casco2 = mat_casco("casco2", base=(0.11, 0.095, 0.10), escala=L)
    rojo = mat_luz("bahia", (1.0, 0.12, 0.04), bahias_fuerza)
    rojo_suave = mat_luz("veta", (1.0, 0.18, 0.05), bahias_fuerza * 0.35)
    violeta = mat_luz("motor", (0.5, 0.15, 1.0), 8.0)
    obs = []
    S = L
    # --- cuerpo principal: lanza achatada, más ancha atrás
    secs = []
    for x, w, h, z in [(-1.00, 0.30, 0.16, 0.02), (-0.85, 0.42, 0.20, 0.0), (-0.55, 0.46, 0.21, 0.0),
                       (-0.20, 0.40, 0.19, 0.0), (0.15, 0.30, 0.15, -0.01), (0.45, 0.20, 0.11, -0.02),
                       (0.70, 0.12, 0.07, -0.03), (0.86, 0.06, 0.04, -0.03)]:
        secs.append(_sec(x * S, w * S, h * S, z * S, pot=3.2))
    vs, cs = bl.lofteo(secs, n=24)
    obs.append(bl.malla("cuerpo", vs, cs, casco, col, subdiv=1, bisel=0.004 * S))
    # --- mandíbulas: dos puntas que se abren al frente
    for lado in (-1, 1):
        sp = []
        for x, y, w, h in [(0.35, 0.16, 0.07, 0.06), (0.65, 0.20, 0.06, 0.05), (0.95, 0.19, 0.045, 0.04),
                           (1.18, 0.13, 0.025, 0.025), (1.32, 0.07, 0.008, 0.008)]:
            sp.append(((x * S, lado * y * S, -0.02 * S), (0, 1, 0), (0, 0, 1), w * S, h * S, 2.4, None))
        vs, cs = bl.lofteo(sp, n=16)
        obs.append(bl.malla(f"mandibula{lado}", vs, cs, casco, col, subdiv=1, bisel=0.003 * S))
        # veta roja a lo largo de la cara interna de la mandíbula
        obs.append(bl.tubo(f"veta_m{lado}", (0.4 * S, lado * 0.105 * S, -0.03 * S), (1.15 * S, lado * 0.105 * S, -0.03 * S),
                           0.006 * S, rojo_suave, col, lados=8))
    # --- alas-cuchilla: hojas barridas hacia atrás, salen de los flancos y terminan en punta detrás de la nave
    for lado in (-1, 1):
        sp = []
        for x, y, z, w, h in [(0.10, 0.28, -0.02, 0.20, 0.035), (-0.25, 0.52, -0.05, 0.17, 0.03),
                              (-0.60, 0.70, -0.08, 0.12, 0.025), (-0.95, 0.78, -0.10, 0.06, 0.018),
                              (-1.20, 0.80, -0.11, 0.012, 0.006)]:
            sp.append(((x * S, lado * y * S, z * S), (1, 0, 0), (0, 0, 1), w * S, h * S, 3.0, None))
        vs, cs = bl.lofteo(sp, n=16)
        obs.append(bl.malla(f"ala{lado}", vs, cs, casco2, col, subdiv=1, bisel=0.003 * S))
        # placas de blindaje encimadas sobre el ala
        for i in range(5):
            x = (-0.15 - 0.17 * i) * S; y = lado * (0.42 + 0.075 * i) * S
            obs.append(bl.caja(f"placa_ala{lado}{i}", (x, y, (-0.02 - 0.012 * i) * S), (0.15 * S, 0.06 * S, 0.02 * S), casco, col,
                               rot=(0, 0, lado * 0.35), bisel=0.004 * S))
        # veta roja en el canto del ala
        obs.append(bl.tubo(f"veta_ala{lado}", (0.0, lado * 0.33 * S, -0.045 * S), (-1.0 * S, lado * 0.79 * S, -0.12 * S),
                           0.005 * S, rojo_suave, col, lados=6))
    # --- ojo: núcleo rojo entre las mandíbulas
    obs.append(bl.esfera("ojo", (0.78 * S, 0, -0.02 * S), 0.05 * S, rojo, col, esc=(1.6, 1, 0.7)))
    # --- costillas del lomo
    for i in range(14):
        x = (-0.85 + i * 0.105) * S
        ancho = max(0.05, 0.42 - 0.03 * max(0, i - 6)) * S
        obs.append(bl.caja(f"costilla{i}", (x, 0, 0.17 * S - 0.006 * i * S), (0.03 * S, ancho * 1.6, 0.06 * S), casco2, col,
                           rot=(0, 0.25, 0), bisel=0.004 * S))
    # --- espina central y antenas
    obs.append(bl.caja("espina", (-0.15 * S, 0, 0.23 * S), (1.3 * S, 0.05 * S, 0.05 * S), casco, col, bisel=0.005 * S))
    for i in range(5):
        x = (-0.9 + 0.12 * i) * S
        obs.append(bl.tubo(f"antena{i}", (x, 0, 0.24 * S), (x - 0.15 * S, 0, (0.40 + 0.05 * (i % 2)) * S), 0.006 * S, casco, col, lados=6))
    # --- detalle chico (greebles) arriba y abajo
    for i in range(260):
        x = rnd.uniform(-0.95, 0.75)
        # ancho del cuerpo en x (interpolado de las secciones)
        xs = [-1.0, -0.85, -0.55, -0.2, 0.15, 0.45, 0.7, 0.86]; ws = [0.30, 0.42, 0.46, 0.40, 0.30, 0.20, 0.12, 0.06]
        hs = [0.16, 0.20, 0.21, 0.19, 0.15, 0.11, 0.07, 0.04]
        w = np.interp(x, xs, ws); h = np.interp(x, xs, hs)
        y = rnd.uniform(-0.85, 0.85) * w
        arriba = rnd.random() < 0.55
        zz = h * math.sqrt(max(0.0, 1 - abs(y / w) ** 3.2)) ** (2 / 3.2) * (1 if arriba else -1)
        tam = (rnd.uniform(0.02, 0.09) * S, rnd.uniform(0.01, 0.05) * S, rnd.uniform(0.006, 0.025) * S)
        obs.append(bl.caja(f"g{i}", (x * S, y * S, zz * S), tam, casco2 if i % 3 else casco, col, bisel=0.002 * S))
    # --- bahías de la panza: filas de bocas rojas
    bocas = []
    for fila in (-1, 0, 1):
        for i in range(7):
            x = (-0.78 + i * 0.16 + 0.04 * abs(fila)) * S
            if x > 0.35 * S: continue
            xs = [-1.0, -0.85, -0.55, -0.2, 0.15, 0.45]; hs = [0.16, 0.20, 0.21, 0.19, 0.15, 0.11]
            zz = -np.interp(x / S, xs, hs) * S * 0.97
            y = fila * 0.16 * S
            obs.append(bl.caja(f"bahia{fila}_{i}", (x, y, zz), (0.07 * S, 0.06 * S, 0.012 * S), rojo, col))
            obs.append(bl.caja(f"marco{fila}_{i}", (x, y, zz + 0.004 * S), (0.09 * S, 0.08 * S, 0.012 * S), casco2, col, bisel=0.002 * S))
            bocas.append((x, y, zz - 0.01 * S))
    # vetas rojas en los flancos
    for lado in (-1, 1):
        obs.append(bl.tubo(f"veta{lado}", (-0.9 * S, lado * 0.40 * S, -0.05 * S), (0.3 * S, lado * 0.27 * S, -0.06 * S),
                           0.007 * S, rojo_suave, col, lados=8))
    # --- anillo de motores atrás
    for i in range(7):
        a = 2 * math.pi * i / 7
        y, z = 0.22 * S * math.cos(a), 0.12 * S * math.sin(a)
        obs.append(bl.tubo(f"tobera{i}", (-0.98 * S, y, z), (-1.10 * S, y * 1.1, z * 1.1), 0.045 * S, casco2, col, lados=12, r2=0.055 * S))
        obs.append(bl.tubo(f"llama{i}", (-1.06 * S, y * 1.06, z * 1.06), (-1.065 * S, y * 1.06, z * 1.06), 0.03 * S, violeta, col, lados=12))
    return obs, bocas


def colocar(obs, loc, rot, esc=1.0):
    """Mueve todas las piezas como si fueran un solo objeto (padre vacío)."""
    raiz = bpy.data.objects.new("nave", None)
    bpy.context.scene.collection.objects.link(raiz)
    for o in obs:
        if o is None: continue
        o.parent = raiz
    raiz.matrix_world = Matrix.LocRotScale(Vector(loc), Euler(rot), Vector((esc,) * 3))
    bl.actualizar()
    return raiz
