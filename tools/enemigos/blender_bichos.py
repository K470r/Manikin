#!/usr/bin/env python3
"""Bichos alienígenas del nivel 1, centro comercial, para la imagen fija (segunda versión, 17 dic).

Edwin rechazó la primera ("no estamos haciendo bolitas de plastilina"): más detalle y más amenazantes.
Aquí van los cuatro invasores; el maniquí poseído no se modela, es el sprite de SERA en oscuro (hoja_nivel1.py).

  rastreador  dron biológico que vuela: fuselaje de músculo rojo bajo placas de quitina con púas, racimo de ojos
              rojos, mandíbulas en gancho, aletas como cuchillas y patas colgantes con garras; emisor del haz
  roedor      bicho de seis patas largas que suben por encima del lomo, placas segmentadas con púas, cuatro ojos,
              pinzas que muerden un cable y una cola de escorpión con aguijón encendido
  vaina       torreta pegada a la pared: bulbo de quitina con costillas, seis cuchillas en corona alrededor de una
              garganta roja con anillo de dientes, y raíces con garras agarradas a la pared
  soldado     invasor de 2,1 m: piernas de rodilla invertida con garras, cintura de anillos, pecho blindado con púas
              en la espalda, casco alargado hacia atrás con ranura roja, hombreras con púas y un rifle de dos puntas

Escala del juego: 40 píxeles por metro. Se modela de costado: x adelante (derecha), z arriba, y hacia el fondo
(lo del lado de la cámara va en y negativo). Cámara ortográfica a 160 px por metro, un poco desde arriba.
Uso: python3 tools/enemigos/blender_bichos.py SALIDA_DIR [muestras]   (SOLO=nombre para uno solo)
"""
import sys, os, math
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/enemigos"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
os.makedirs(OUT, exist_ok=True)
ROJO = (1.0, 0.07, 0.04)
R = math.radians
V = Vector

esc = bl.nueva_escena()
bl.CAJA_APLICA = True


# ---------------------------------------------------------------- materiales
def mat_quitina(nombre, color, brillo=0.6, grieta=1.5, escala=1.0):
    """Quitina dura y brillante: casi negra con vetas, barniz (el brillo marca la forma en el sprite chico)
    y grietas finas que dejan ver el rojo de adentro."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / escala,) * 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    co = mp.outputs["Vector"]
    r1 = bl.ruido(n, 7.0, 5, co, l, 0.6)
    vet = bl.rampa(n, tuple(c * 0.85 for c in color), tuple(min(1, c * 1.15) for c in color), 0.35, 0.7)
    l.new(r1.outputs["Fac"], vet.inputs["Fac"])
    ao = n.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.05; ao.samples = 8
    osc = bl.mezcla(n, l, vet.outputs["Color"], ao.outputs["AO"], 0.6, modo="MULTIPLY")
    l.new(osc.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.22
    # relieve: anillos y poros que rompen el brillo liso (lo que se lee como "no es plastilina")
    ond = n.new("ShaderNodeTexWave"); ond.inputs["Scale"].default_value = 9.0 * escala; ond.inputs["Distortion"].default_value = 4.0
    l.new(co, ond.inputs["Vector"])
    vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 40.0
    l.new(co, vor.inputs["Vector"])
    alt = bl.mate(n, l, "ADD", ond.outputs["Fac"], vor.outputs["Distance"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.55; bp.inputs["Distance"].default_value = 0.02
    l.new(alt.outputs["Value"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = brillo * 1.3
    b.inputs["Coat Roughness"].default_value = 0.06
    b.inputs["Specular IOR Level"].default_value = 0.7
    if grieta:
        vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 18.0
        l.new(co, vo.inputs["Vector"])
        lin = bl.rampa(n, (1, 1, 1), (0, 0, 0), 0.0, 0.03)
        l.new(vo.outputs["Distance"], lin.inputs["Fac"])
        r2 = bl.ruido(n, 3.0, 2, co, l)
        mask = bl.rampa(n, (0, 0, 0), (1, 1, 1), 0.58, 0.66)
        l.new(r2.outputs["Fac"], mask.inputs["Fac"])
        e = bl.mate(n, l, "MULTIPLY", lin.outputs["Color"], mask.outputs["Color"])
        b.inputs["Emission Color"].default_value = (*ROJO, 1)
        l.new(bl.mate(n, l, "MULTIPLY", e.outputs["Value"], grieta).outputs["Value"], b.inputs["Emission Strength"])
    return m


# Superficies lisas a propósito: a 40 px por metro las vetas y grietas se vuelven granito; lo que se lee en el sprite
# es la forma (brillo del barniz y luz de contorno) y el rojo de ojos, carne y celdas.
QUITINA = mat_quitina("quitina", (0.035, 0.03, 0.05), brillo=0.9, grieta=0.0)
QUITINA_C = mat_quitina("quitina_c", (0.07, 0.06, 0.09), brillo=0.8, grieta=0.0)      # bordes y patas, un poco más claros
HUESO = mat_quitina("hueso", (0.33, 0.28, 0.25), brillo=0.4, grieta=0.0)               # puntas de garras y dientes
CARNE = bl.mat_simple("carne", (0.22, 0.02, 0.02), rough=0.35, coat=0.5, emis=(1.0, 0.08, 0.05), fuerza=0.35)
OJO = bl.mat_simple("ojo", (0.05, 0.0, 0.0), rough=0.05, coat=1.0, emis=ROJO, fuerza=4.0)
BRASA = bl.mat_simple("brasa", (0.1, 0.0, 0.0), rough=0.3, emis=ROJO, fuerza=1.6)
METAL = bl.mat_simple("metal", (0.1, 0.1, 0.12), rough=0.3, metal=0.9)
COBRE = bl.mat_simple("cobre", (0.75, 0.38, 0.16), rough=0.3, metal=1.0)
FUNDA = bl.mat_simple("funda", (0.05, 0.05, 0.055), rough=0.6)


# ---------------------------------------------------------------- piezas
def marco(t):
    """Dos ejes perpendiculares a la dirección t (para las secciones de un tubo)."""
    t = V(t).normalized()
    a = V((0, 1, 0)) if abs(t.y) < 0.9 else V((1, 0, 0))
    u = t.cross(a).normalized(); w = t.cross(u).normalized()
    return u, w


def curva(pts, n=24):
    """Catmull-Rom por los puntos: n puntos suaves."""
    P = [V(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    seg = len(P) - 3
    for i in range(n):
        u = i / (n - 1) * seg
        k = min(int(u), seg - 1); t = u - k
        p0, p1, p2, p3 = P[k:k + 4]
        out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out


def cuerno(nombre, pts, r0, r1, mat, col, n=12, aplanar=1.0, pot=2.0, punta=True, pasos=20, perfil=None, sub=1):
    """Tubo que se afina a lo largo de una curva: patas, garras, púas, colas; aplanar < 1 lo hace cuchilla
    (delgada hacia la cámara, ancha en el plano del dibujo)."""
    c = curva(pts, pasos)
    secs = []
    for i, p in enumerate(c):
        t = (c[min(i + 1, len(c) - 1)] - c[max(i - 1, 0)])
        u, w = marco(t)
        s = i / (len(c) - 1)
        r = r0 + (r1 - r0) * s if perfil is None else perfil(s)
        if punta and i == len(c) - 1: r = max(r1 * 0.15, 0.0008)
        secs.append((tuple(p), tuple(u), tuple(w), r, r * aplanar, pot, None))
    vs, cs = bl.lofteo(secs, n=n)
    return bl.malla(nombre, vs, cs, mat, col, subdiv=sub)


def cuerpo(nombre, sec, mat, col, n=32, sub=2, f=None):
    """Cuerpo lofteado a lo largo de x: sec = [(x, z, radio_y, radio_z, potencia)]."""
    ss = [((x, 0, z), (0, 1, 0), (0, 0, 1), ry, rz, pot, f) for x, z, ry, rz, pot in sec]
    vs, cs = bl.lofteo(ss, n=n)
    return bl.malla(nombre, vs, cs, mat, col, subdiv=sub)


def placa_arco(nombre, x0, x1, z0, z1, ry, rz, mat, col, gros=0.012):
    """Placa del lomo: arco de un costado al otro pasando por arriba, más alta en el medio."""
    ss = []
    for k, x in enumerate(np.linspace(x0, x1, 5)):
        s = k / 4
        e = 0.82 + 0.18 * math.sin(math.pi * s)
        ss.append(((x, 0, z0 + (z1 - z0) * s), (0, 1, 0), (0, 0, 1), ry * e, rz * e, 2.4, None))
    vs, cs = bl.cascara(ss, R(-15), R(195), n=20)
    return bl.malla(nombre, vs, cs, mat, col, subdiv=1, grosor=gros)


def esf(nombre, c, r, mat, col, esc=(1, 1, 1), rot=(0, 0, 0)):
    return bl.esfera(nombre, c, r, mat, col, esc=esc, rot=rot)


def pata(nombre, pts, r0, r1, col, mat=None, garra=None):
    """Pata articulada: un tramo por cada par de puntos, rótula en cada unión y garra clara en la punta."""
    mat = mat or QUITINA_C
    k = len(pts) - 1
    for i in range(k):
        a, b = V(pts[i]), V(pts[i + 1])
        ra = r0 + (r1 - r0) * i / k; rb = r0 + (r1 - r0) * (i + 1) / k
        m = (a + b) / 2 + (b - a).cross(V((0, 1, 0))).normalized() * (b - a).length * 0.06
        cuerno(nombre + "%d" % i, [a, m, b], ra, rb, mat, col, punta=False, n=10, pasos=8,
               perfil=lambda s, ra=ra, rb=rb: (ra + (rb - ra) * s) * (1 + 0.25 * math.sin(math.pi * s)))
        if i:
            esf(nombre + "r%d" % i, a, ra * 1.05, QUITINA, col)
    if garra:
        cuerno(nombre + "g", [pts[-1]] + garra, r1 * 1.1, 0.002, HUESO, col, n=8, pasos=10)


# ---------------------------------------------------------------- 1. rastreador (vuela; ancho ~1.2 m)
def rastreador():
    c = bl.coleccion("rastreador")
    z = 0.55
    cuerpo("fus", [(-0.5, z + 0.04, 0.02, 0.02, 2), (-0.42, z + 0.03, 0.06, 0.07, 2), (-0.28, z + 0.01, 0.11, 0.12, 2),
                   (-0.12, z, 0.14, 0.14, 2), (0.04, z, 0.14, 0.14, 2), (0.17, z - 0.01, 0.12, 0.12, 2),
                   (0.26, z - 0.02, 0.09, 0.1, 2), (0.31, z - 0.02, 0.06, 0.07, 2)], CARNE, c)
    for k, (x0, x1) in enumerate(((-0.46, -0.3), (-0.34, -0.16), (-0.2, -0.02), (-0.06, 0.12), (0.08, 0.24))):
        r = 0.13 + 0.03 * math.sin(math.pi * (k + 1) / 6)
        placa_arco("pl%d" % k, x0, x1, z + 0.02 - 0.005 * k, z + 0.035, r * 0.92 + 0.03, r + 0.03, QUITINA, c, gros=0.014)
        cuerno("pu%d" % k, [(x0 + 0.06, 0, z + r + 0.02), (x0 + 0.0, 0, z + r + 0.1), (x0 - 0.07, 0, z + r + 0.15)],
               0.024, 0.002, QUITINA_C, c, n=8)
    # cabeza: casco con racimo de ojos
    cuerpo("cab", [(0.26, z - 0.02, 0.07, 0.08, 2), (0.33, z - 0.02, 0.1, 0.1, 2.3), (0.42, z - 0.03, 0.09, 0.09, 2.3),
                   (0.48, z - 0.04, 0.05, 0.06, 2)], QUITINA, c)
    esf("ojo", (0.46, -0.03, z - 0.03), 0.05, OJO, c, esc=(0.9, 1.1, 1.0))
    for k, (dx, dz, r) in enumerate(((-0.04, 0.06, 0.022), (0.0, 0.05, 0.018), (-0.08, 0.05, 0.016), (0.02, -0.06, 0.015))):
        esf("ojito%d" % k, (0.44 + dx, -0.07, z + dz - 0.03), r, OJO, c)
    # mandíbulas en gancho bajo la cabeza
    for s, y in ((1, -0.05), (-1, 0.05)):
        cuerno("mand%d" % s, [(0.4, y, z - 0.08), (0.5, y * 0.8, z - 0.15), (0.58, y * 0.5, z - 0.17), (0.61, y * 0.3, z - 0.1)],
               0.028, 0.003, QUITINA_C, c, n=10, aplanar=0.6)
    # aletas como cuchillas, hacia atrás y arriba
    for s, y in ((1, -0.1), (-1, 0.1)):
        cuerno("ala%d" % s, [(0.0, y, z + 0.08), (-0.25, y * 2.2, z + 0.28), (-0.6, y * 2.8, z + 0.36)], 0.05, 0.004,
               QUITINA_C, c, n=12, aplanar=0.22)
    # cola y emisor del haz por debajo de la cabeza
    cuerno("cola", [(-0.48, 0, z + 0.04), (-0.62, 0, z + 0.1), (-0.72, 0, z + 0.04)], 0.03, 0.003, QUITINA, c)
    cuerno("emi", [(0.3, 0, z - 0.08), (0.31, 0, z - 0.17)], 0.06, 0.035, QUITINA, c, punta=False)
    esf("emi_luz", (0.31, 0, z - 0.18), 0.035, OJO, c)
    # patas colgantes con garras
    for k, (x, y) in enumerate(((-0.25, -0.07), (-0.08, -0.08), (0.1, -0.07), (-0.15, 0.08), (0.02, 0.08))):
        pata("pata%d" % k, [(x, y, z - 0.08), (x + 0.07, y * 1.3, z - 0.24), (x - 0.03, y * 1.3, z - 0.42)], 0.024, 0.012,
             c, garra=[(x + 0.03, y * 1.3, z - 0.5), (x + 0.08, y * 1.3, z - 0.47)])
    return c, (-0.05, 0.42), 1.45


# ---------------------------------------------------------------- 2. roedor (largo ~1 m con la cola)
def roedor():
    c = bl.coleccion("roedor")
    z = 0.2
    cuerpo("abd", [(-0.42, z + 0.02, 0.03, 0.03, 2), (-0.36, z + 0.02, 0.08, 0.08, 2), (-0.22, z + 0.02, 0.12, 0.1, 2),
                   (-0.06, z + 0.02, 0.11, 0.095, 2), (0.06, z + 0.02, 0.08, 0.075, 2), (0.14, z + 0.03, 0.07, 0.065, 2)],
           CARNE, c)
    for k, (x0, x1) in enumerate(((-0.4, -0.29), (-0.32, -0.19), (-0.22, -0.09), (-0.12, 0.0), (-0.02, 0.1), (0.06, 0.16))):
        r = 0.08 + 0.04 * math.sin(math.pi * (k + 0.8) / 6.5)
        placa_arco("pl%d" % k, x0, x1, z + 0.0, z + 0.03, r + 0.035, r + 0.02, QUITINA, c, gros=0.012)
        if k % 2 == 0 or k == 5:
            cuerno("pu%d" % k, [(x0 + 0.05, 0, z + r + 0.02), (x0 + 0.02, 0, z + r + 0.1)], 0.016, 0.002, QUITINA_C, c, n=8)
    # cabeza en cuña con cuatro ojos
    cuerpo("cab", [(0.13, z + 0.03, 0.06, 0.06, 2), (0.2, z + 0.03, 0.075, 0.065, 2.4), (0.27, z + 0.01, 0.065, 0.05, 2.4),
                   (0.31, z, 0.035, 0.03, 2)], QUITINA, c)
    for k, (dx, dz) in enumerate(((0.0, 0.045), (0.035, 0.035), (-0.03, 0.05), (0.05, 0.015))):
        esf("ojo%d" % k, (0.24 + dx, -0.05, z + dz), 0.016 - 0.002 * (k > 1), OJO, c)
    # pinzas que muerden el cable
    for s, y in ((1, -0.045), (-1, 0.045)):
        cuerno("pinza%d" % s, [(0.27, y, z - 0.01), (0.36, y * 1.2, z - 0.02), (0.43, y * 0.6, z - 0.05), (0.44, 0, z - 0.08)],
               0.026, 0.003, QUITINA_C, c, n=10, aplanar=0.7)
    bl.cable("cable", [(0.3, -0.12, 0.02), (0.43, -0.01, z - 0.07), (0.56, 0.05, 0.03)], 0.014, FUNDA, c)
    for k in range(3):
        bl.tubo("cobre%d" % k, (0.44, 0.0, z - 0.07), (0.48 + 0.02 * k, -0.03 + 0.03 * k, z - 0.04 + 0.025 * k), 0.004, COBRE, c)
    # seis patas largas: suben por encima del lomo y bajan a punta
    for k, x in enumerate((0.08, -0.08, -0.24)):
        for s, y in ((1, -0.08), (-1, 0.08)):
            dx = 0.12 * (1 - k)
            pata("p%d%d" % (k, s), [(x, y, z), (x + dx * 0.5, y * 2.0, z + 0.22), (x + dx + 0.05 * (1 - k), y * 2.4, 0.0)],
                 0.02, 0.009, c, garra=[(x + dx + 0.05 * (1 - k) + 0.02, y * 2.4, -0.01)])
    # cola de escorpión sobre el lomo, con aguijón encendido
    pts = [(-0.4, 0, z + 0.03), (-0.55, 0, z + 0.12), (-0.58, 0, z + 0.32), (-0.47, 0, z + 0.45), (-0.33, 0, z + 0.44)]
    cc = curva(pts, 9)
    for k in range(8):
        a, b = cc[k], cc[k + 1]
        r = 0.05 - 0.004 * k
        cuerno("cola%d" % k, [a, b], r, r * 0.8, QUITINA if k % 2 == 0 else QUITINA_C, c, punta=False, n=12, pasos=5,
               perfil=lambda s, r=r: r * (0.85 + 0.3 * math.sin(math.pi * s)))
    esf("bulbo", (-0.3, 0, z + 0.43), 0.045, BRASA, c, esc=(1.3, 1, 1))
    cuerno("aguijon", [(-0.26, 0, z + 0.43), (-0.2, 0, z + 0.4), (-0.17, 0, z + 0.33)], 0.022, 0.002, HUESO, c, n=8)
    return c, (0.0, 0.33), 1.25


# ---------------------------------------------------------------- 3. vaina centinela (pared en x = -0.36)
def vaina():
    c = bl.coleccion("vaina")
    z = 0.0
    cos = math.cos
    cuerpo("bulbo", [(-0.36, z, 0.14, 0.16, 2), (-0.3, z, 0.2, 0.23, 2), (-0.18, z, 0.23, 0.26, 2),
                     (-0.06, z, 0.21, 0.24, 2), (0.02, z, 0.16, 0.19, 2), (0.05, z, 0.12, 0.14, 2)], QUITINA, c,
           f=lambda a: 0.07 * cos(10 * a))
    # garganta y anillo de dientes
    esf("garganta", (0.04, 0, z), 0.12, BRASA, c, esc=(0.4, 1, 1.1))
    esf("fondo", (0.06, 0, z), 0.055, OJO, c, esc=(0.5, 1, 1))
    for k in range(14):
        a = 2 * math.pi * k / 14
        base = V((0.05, 0.13 * math.sin(a), 0.15 * math.cos(a)))
        cuerno("diente%d" % k, [base, base * 0.7 + V((0.05, 0, 0))], 0.018, 0.002, HUESO, c, n=6, pasos=4)
    # seis cuchillas en corona, abiertas y con la punta hacia adentro
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        d = V((0, math.sin(a), math.cos(a)))
        b0 = V((0.0, 0, z)) + d * 0.17
        pts = [b0, b0 + d * 0.12 + V((0.12, 0, 0)), b0 + d * 0.16 + V((0.27, 0, 0)), b0 + d * 0.08 + V((0.36, 0, 0))]
        cuerno("cuchilla%d" % k, pts, 0.06, 0.004, QUITINA_C, c, n=12, aplanar=0.35, pasos=16)
        for j in range(3):   # sierra en el filo de adentro
            q = curva(pts, 7)[2 + j]
            cuerno("sierra%d%d" % (k, j), [q, q - d * 0.05 + V((0.02, 0, 0))], 0.01, 0.001, HUESO, c, n=6, pasos=3)
    # raíces con garras agarradas a la pared
    for k, (dy, dz) in enumerate(((0.05, 0.42), (-0.06, 0.3), (0.0, -0.42), (0.06, -0.3), (-0.1, 0.12), (0.1, -0.14))):
        p0 = V((-0.34, 0.0, 0.1 * (1 if dz > 0 else -1)))
        pts = [p0, (-0.37, dy * 0.5, dz * 0.5), (-0.38, dy, dz), (-0.36, dy * 1.2, dz * 1.12)]
        cuerno("raiz%d" % k, pts, 0.035, 0.004, QUITINA, c, n=10)
    # girada hacia la cámara para que se vea la garganta con los dientes
    bl.actualizar()
    M = Matrix.Translation((-0.36, 0, 0)) @ Matrix.Rotation(R(-38), 4, "Z") @ Matrix.Translation((0.36, 0, 0))
    for o in c.objects:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
    return c, (0.0, 0.0), 1.15


# ---------------------------------------------------------------- 4. soldado de asalto (2,1 m, mira a la derecha)
def soldado():
    c = bl.coleccion("soldado")
    # piernas de rodilla invertida; la de adelante un paso más adelante
    for s, y, dx in ((1, -0.12, 0.1), (-1, 0.12, -0.1)):
        cad = V((0.0, y, 1.0)); rod = V((0.16 + dx, y, 0.62)); tob = V((-0.08 + dx, y, 0.2)); pie = V((0.0 + dx, y, 0.03))
        mat_p = QUITINA if s == 1 else QUITINA_C
        cuerno("muslo%d" % s, [cad, (cad + rod) / 2 + V((0.03, 0, 0)), rod], 0.11, 0.07, QUITINA, c, punta=False, n=14)
        cuerno("tibia%d" % s, [rod, (rod + tob) / 2 + V((-0.02, 0, 0)), tob], 0.065, 0.045, QUITINA, c, punta=False, n=12)
        cuerno("meta%d" % s, [tob, pie], 0.045, 0.04, QUITINA, c, punta=False, n=10)
        esf("rod%d" % s, rod, 0.075, QUITINA, c)
        esf("tob%d" % s, tob, 0.05, QUITINA, c)
        # blindaje: muslera, rodillera en punta, pantorrillera y espolón
        cuerno("muslera%d" % s, [cad + V((0.06, 0, 0.04)), (cad + rod) / 2 + V((0.09, 0, 0)), rod + V((0.07, 0, 0.06))],
               0.11, 0.05, mat_p, c, punta=False, aplanar=0.55, n=14)
        cuerno("rodillera%d" % s, [rod + V((0.0, 0, 0.06)), rod + V((0.1, 0, -0.02)), rod + V((0.13, 0, -0.12))],
               0.06, 0.004, mat_p, c, n=10, aplanar=0.6)
        cuerno("pantorr%d" % s, [rod + V((-0.05, 0, -0.04)), (rod + tob) / 2 + V((-0.07, 0, 0)), tob + V((-0.04, 0, 0.05))],
               0.065, 0.035, mat_p, c, punta=False, aplanar=0.6, n=12)
        cuerno("espolon%d" % s, [tob + V((-0.02, 0, 0)), tob + V((-0.12, 0, 0.03)), tob + V((-0.18, 0, 0.09))], 0.03, 0.003,
               HUESO, c, n=8)
        for k, dy in enumerate((-0.035, 0.0, 0.035)):
            cuerno("garra%d%d" % (s, k), [pie, pie + V((0.08, dy, 0.0)), pie + V((0.17, dy * 1.4, -0.02)),
                                          pie + V((0.2, dy * 1.4, -0.03))], 0.025, 0.003, HUESO, c, n=8)
    # pelvis, cintura de anillos y pecho blindado (inclinado hacia adelante)
    cuerpo("pelvis", [(-0.14, 1.0, 0.14, 0.08, 2.5), (-0.02, 1.02, 0.18, 0.1, 2.5), (0.1, 1.0, 0.14, 0.08, 2.5)], QUITINA, c)
    cuerno("cintura", [(0.0, 0, 1.04), (0.02, 0, 1.18), (0.05, 0, 1.3)], 0.085, 0.09, CARNE, c, punta=False, n=14)
    for k, zz in enumerate((1.1, 1.17, 1.24)):
        cuerno("anillo%d" % k, [(0.0 + 0.02 * k, 0, zz - 0.025), (0.0 + 0.02 * k, 0, zz + 0.025)], 0.11 - 0.005 * k,
               0.1, QUITINA if k % 2 == 0 else QUITINA_C, c, punta=False, n=16, pot=2.5)
    secs = [(0.02, 1.3, 0.16, 0.13), (0.06, 1.42, 0.22, 0.17), (0.08, 1.56, 0.25, 0.19), (0.07, 1.68, 0.23, 0.16),
            (0.06, 1.76, 0.12, 0.09)]
    ss = [((x, 0, zz), (0, 1, 0), (1, 0, 0), ry, rx, 2.6, None) for x, zz, ry, rx in secs]
    vs, cs = bl.lofteo(ss, n=32)
    bl.malla("pecho", vs, cs, QUITINA, c, subdiv=2)
    # coraza del pecho y púas en la espalda
    cuerno("peto", [(0.2, 0, 1.34), (0.26, 0, 1.5), (0.22, 0, 1.68)], 0.06, 0.03, QUITINA_C, c, punta=False,
           aplanar=2.2, n=14)
    for k in range(5):
        zz = 1.36 + 0.08 * k
        cuerno("pua_esp%d" % k, [(-0.1 - 0.01 * k, 0, zz), (-0.24 - 0.01 * k, 0, zz + 0.04), (-0.32 - 0.01 * k, 0, zz + 0.1)],
               0.035, 0.003, QUITINA_C, c, n=8)
    # cuello y casco alargado hacia atrás con ranura roja
    cuerno("cuello", [(0.06, 0, 1.74), (0.1, 0, 1.82), (0.14, 0, 1.86)], 0.055, 0.05, CARNE, c, punta=False, n=12)
    cuerno("casco", [(0.27, 0, 1.86), (0.18, 0, 1.92), (0.02, 0, 1.99), (-0.2, 0, 2.08), (-0.34, 0, 2.12)],
           0.075, 0.01, QUITINA, c, n=20, pasos=24, aplanar=0.85,
           perfil=lambda s: 0.06 + 0.035 * math.sin(math.pi * min(1, s * 1.6)) - 0.05 * s)
    cuerno("ranura", [(0.24, -0.055, 1.89), (0.17, -0.06, 1.925), (0.1, -0.058, 1.95)], 0.013, 0.009, OJO, c,
           punta=False, n=8)
    for s, y in ((1, -0.05), (-1, 0.05)):
        cuerno("quij%d" % s, [(0.2, y, 1.84), (0.27, y * 0.8, 1.79), (0.3, y * 0.4, 1.74)], 0.03, 0.003, QUITINA_C, c,
               n=8, aplanar=0.7)
    # hombreras con púas, brazos con brazaletes y garras alrededor del rifle
    rifle_z = 1.42
    for s, y, codo, mano in ((1, -0.26, V((0.16, -0.27, 1.36)), V((0.44, -0.16, rifle_z - 0.02))),
                              (-1, 0.26, V((0.22, 0.27, 1.38)), V((0.7, 0.12, rifle_z - 0.01)))):
        h = V((0.06, y, 1.68))
        mat_p = QUITINA if s == 1 else QUITINA_C
        cuerno("brazo%d" % s, [h, (h + codo) / 2, codo], 0.07, 0.055, CARNE, c, punta=False, n=12)
        cuerno("antebr%d" % s, [codo, (codo + mano) / 2, mano], 0.055, 0.04, CARNE, c, punta=False, n=12)
        esf("codo%d" % s, codo, 0.055, QUITINA, c)
        cuerno("brazal%d" % s, [codo + (mano - codo) * 0.1, codo + (mano - codo) * 0.55, codo + (mano - codo) * 0.85],
               0.07, 0.05, mat_p, c, punta=False, n=12, aplanar=0.9)
        cuerno("hombrera%d" % s, [h + V((-0.1, 0, 0.0)), h + V((0.0, 0, 0.08)), h + V((0.13, 0, 0.02))], 0.1, 0.05, mat_p, c,
               punta=False, n=16, aplanar=1.2)
        for k in range(2):
            cuerno("pua_h%d%d" % (s, k), [h + V((-0.03 - 0.06 * k, 0, 0.1)), h + V((-0.08 - 0.07 * k, 0, 0.2)),
                                          h + V((-0.16 - 0.06 * k, 0, 0.25))], 0.03, 0.003, QUITINA_C, c, n=8)
        for k, dz in enumerate((0.03, -0.0, -0.03)):
            cuerno("dedo%d%d" % (s, k), [mano, mano + V((0.04, -0.01 * s, dz + 0.04)), mano + V((0.06, 0.03 * s, dz + 0.02)),
                                         mano + V((0.05, 0.05 * s, dz - 0.02))], 0.016, 0.003, HUESO, c, n=8)
    # rifle de dos puntas con celdas rojas
    ry = -0.02
    sec = [(0.05, rifle_z + 0.02, 0.04, 0.06, 4), (0.25, rifle_z + 0.01, 0.045, 0.07, 4), (0.5, rifle_z + 0.02, 0.05, 0.08, 4),
           (0.72, rifle_z + 0.03, 0.045, 0.065, 4), (0.86, rifle_z + 0.035, 0.035, 0.045, 4)]
    ob = cuerpo("rifle", sec, QUITINA, c, sub=1)
    ob.location.y = ry
    cuerno("culata", [(0.06, ry, rifle_z + 0.02), (-0.05, ry, rifle_z + 0.08), (-0.1, ry, rifle_z + 0.17)], 0.05, 0.035,
           QUITINA, c, punta=False, aplanar=0.6, n=10)
    for k in range(3):
        esf("celda%d" % k, (0.36 + 0.1 * k, ry - 0.045, rifle_z + 0.02), 0.022, OJO, c, esc=(1.6, 0.6, 0.8))
    for dz in (0.035, -0.015):
        cuerno("punta%d" % int(dz * 1000), [(0.85, ry, rifle_z + 0.035 + dz), (1.02, ry, rifle_z + 0.035 + dz * 1.4),
                                           (1.12, ry, rifle_z + 0.035 + dz * 0.8)], 0.018, 0.004, METAL, c, n=8)
    esf("chispa", (1.08, ry, rifle_z + 0.045), 0.02, OJO, c)
    cuerno("cargador", [(0.42, ry, rifle_z - 0.05), (0.4, ry, rifle_z - 0.14)], 0.04, 0.03, QUITINA, c, punta=False,
           aplanar=0.6, n=8)
    return c, (0.32, 1.07), 2.35


ENEMIGOS = [("rastreador", rastreador), ("roedor", roedor), ("vaina", vaina), ("soldado", soldado)]
TILT = R(8)   # la cámara mira un poco desde arriba: se ve el lomo


def luces():
    w = bpy.data.worlds.new("mundo"); esc.world = w
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.008, 0.008, 0.011, 1)
    bl.luz("clave", "AREA", (-2, -6, 5), (R(48), 0, R(-18)), 900, (1.0, 0.95, 0.9), 0.6)
    bl.luz("arriba", "SUN", (0, 0, 10), (R(-20), R(-25), 0), 1.2, (0.95, 0.95, 1.0), 0.05)
    bl.luz("contra", "AREA", (4, 3.5, 4.5), (R(-50), 0, R(130)), 3200, (0.6, 0.75, 1.0), 0.5)
    bl.luz("contra2", "AREA", (-4, 3.0, 3.0), (R(-55), 0, R(-130)), 1200, (0.75, 0.8, 1.0), 1.0)
    bl.luz("abajo", "AREA", (0.5, -3, -1.0), (R(110), 0, 0), 60, (1.0, 0.2, 0.12), 2.0)
    cam = bl.camara((0, -10, 1), (R(90), 0, 0), 50)
    cam.data.type = "ORTHO"
    bl.configurar_render(MUESTRAS, 64, 64, exposicion=0.0, look="AgX - Medium High Contrast")
    return cam


def encuadrar(cam, cx, cz, px):
    """Cámara de costado centrada en (cx, cz), de px x px a 160 px por metro."""
    cam.data.ortho_scale = px / 160
    esc.render.resolution_x = esc.render.resolution_y = px
    d = V((0, math.cos(TILT), -math.sin(TILT)))
    cam.matrix_world = Matrix.LocRotScale(V((cx, 0, cz)) - d * 10, Euler((R(90) - TILT, 0, 0)), V((1, 1, 1)))


def main():
    solo = os.environ.get("SOLO")
    lista = [e for e in ENEMIGOS if not solo or e[0] == solo]
    datos = {}
    for nom, f in lista:
        col, cen, ancho = f()
        datos[nom] = (cen, ancho)
    cam = luces()
    lc = esc.view_layers[0].layer_collection.children
    for nom, _ in lista:
        for otro, _ in lista:
            lc[otro].exclude = otro != nom
        (cx, cz), ancho = datos[nom]
        encuadrar(cam, cx, cz, int(round(ancho * 160)))
        bl.render(os.path.join(OUT, nom + ".png"), transparente=True)
    print("listo", OUT)


if __name__ == "__main__": main()
