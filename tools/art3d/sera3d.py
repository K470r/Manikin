"""SERA en 3D para escenas grandes: el mismo maniquí del sprite del juego (carcasa crema, uniones negras a la vista,
visor y núcleo cian), hecho como las figuras articuladas de referencia que mandó Edwin: piezas duras de cantos
achaflanados, separadas por rótulas y bisagras negras. Nada de formas redondas de muñeco.

Ejes: Z arriba, la figura mira hacia -Y. Alto total ~1.78 m con los pies en z=0.

Uso:
    import sera3d
    objs, pts = sera3d.crear(col, pose=sera3d.POSE_PIE, ojos=True)   # pts: nuca, visor, nucleo, cabeza
    sera3d.mover(objs, (x, y, z))
"""
import math
import numpy as np
import bpy
from mathutils import Vector, Matrix
import bl

CREMA = (0.74, 0.70, 0.44)   # crema amarillento del sprite (219,219,182)
CIAN = (0.15, 0.85, 1.0)


def _rot(eje, ang):
    eje = np.asarray(eje, float); eje = eje / np.linalg.norm(eje)
    a, (x, y, z) = ang, eje
    c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def _base(a, b, frente):
    u = np.asarray(b, float) - np.asarray(a, float); u /= np.linalg.norm(u)
    f = np.asarray(frente, float); f = f - u * f.dot(u)
    if np.linalg.norm(f) < 1e-6: f = np.array([0, -1.0, 0]) - u * (-u[1])
    f /= np.linalg.norm(f)
    s = np.cross(u, f)
    return u, f, s


def bloque(nombre, a, b, secciones, mat, col, frente=(0, -1, 0), bisel=0.012, seg=3, desp=(0, 0)):
    """Pieza dura entre a y b. secciones: [(t, ancho, fondo, corrido_frente)] con t en 0..1 a lo largo de a→b.
    Son rectángulos que se loftean (tapas incluidas) y se achaflanan con un bisel duro."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    u, f, s = _base(a, b, frente)
    L = np.linalg.norm(b - a)
    vs, cs = [], []
    for sec in secciones:
        t, w, d = sec[:3]
        df = sec[3] if len(sec) > 3 else 0.0
        c = a + u * L * t + f * (df + desp[1]) + s * desp[0]
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(c + s * sx * w / 2 + f * sy * d / 2)
    n = len(secciones)
    for k in range(n - 1):
        for i in range(4):
            p, q = k * 4 + i, k * 4 + (i + 1) % 4
            cs.append((p, q, q + 4, p + 4))
    cs.append((3, 2, 1, 0)); cs.append(tuple((n - 1) * 4 + i for i in range(4)))
    ob = bl.malla(nombre, vs, cs, mat, col, subdiv=0, suave=True)
    md = ob.modifiers.new("bisel", "BEVEL"); md.width = bisel; md.segments = seg; md.limit_method = "ANGLE"
    md.angle_limit = math.radians(25); md.harden_normals = True
    return ob


def rotula(nombre, c, r, mat, col):
    return bl.esfera(nombre, tuple(c), r, mat, col, seg=24)


def bisagra(nombre, c, eje, r, largo, mat, col):
    c = np.asarray(c, float); e = np.asarray(eje, float); e = e / np.linalg.norm(e)
    return bl.tubo(nombre, tuple(c - e * largo / 2), tuple(c + e * largo / 2), r, mat, col, lados=20)


# Pose: ángulos en grados. cabeza (cabeceo hacia adelante, giro, ladeo); brazos (abre hacia afuera, adelante,
# codo); piernas (adelante, abre, rodilla); torso (inclinación adelante).
POSE_PIE = {"cabeza": (0, 0, 0), "torso": 0,
            "brazo_I": (8, 4, 10), "brazo_D": (8, 4, 10),
            "pierna_I": (0, 3, 2), "pierna_D": (0, 3, 2), "manos": "puno"}
POSE_DORMIDA = {"cabeza": (26, -6, 5), "torso": 4,
                "brazo_I": (6, 2, 8), "brazo_D": (7, 0, 12),
                "pierna_I": (0, 3, 2), "pierna_D": (0, 3, 2), "manos": "abierta"}


def crear(col, pose=None, ojos=True, crema=CREMA, desgaste=0.06, sucio=0.12, visor_fuerza=12.0, nombre="sera",
          detalle=False, color_ojos=None):
    """detalle=True: manos con dedos articulados (mano3d.py) para primeros planos; la pose puede llevar
    "dedos_I"/"dedos_D" (curva de cada dedo, ver mano3d) y "giro_I"/"giro_D" (giro de la mano sobre el antebrazo)."""
    pose = dict(POSE_PIE, **(pose or {}))
    m_c = bl.mat_placa(nombre + "_crema", crema, desgaste=desgaste, sucio=sucio, tinte_sucio=(0.2, 0.17, 0.12),
                       rough=0.42, escala=0.5, paneles=0.0)
    m_n = bl.mat_simple(nombre + "_negro", (0.018, 0.018, 0.02), rough=0.38, metal=0.2, coat=0.3)
    m_g = bl.mat_simple(nombre + "_gris", (0.08, 0.085, 0.09), rough=0.5, metal=0.4)
    cian = (color_ojos or CIAN) if ojos else (0.01, 0.03, 0.04)
    m_v = bl.mat_simple(nombre + "_visor", cian if ojos else (0.01, 0.02, 0.025), rough=0.08, coat=1.0,
                        emis=cian if ojos else None, fuerza=visor_fuerza if ojos else 0.0)
    m_gr = bl.mat_simple(nombre + "_grafito", (0.045, 0.047, 0.052), rough=0.32, metal=0.55, coat=0.4)
    objs = []
    o = objs.append
    manos = {}

    # ---------- esqueleto (posiciones) ----------
    tor = math.radians(pose["torso"])
    R_t = _rot((1, 0, 0), -tor)            # inclina el torso hacia -Y (adelante)
    PEL = np.array([0, 0, 0.96])
    def T(p): return PEL + R_t @ (np.asarray(p, float) - PEL)
    CINT = T((0, 0, 1.10))
    PECHO0 = T((0, 0, 1.15)); PECHO1 = T((0, 0, 1.47))
    CUELLO0 = T((0, 0.005, 1.475)); CUELLO1 = T((0, 0.01, 1.535))
    fr_t = R_t @ np.array([0, -1.0, 0])

    # ---------- pelvis, cintura y pecho ----------
    o(bloque("pelvis", PEL + np.array([0, 0, -0.07]), PEL + np.array([0, 0, 0.09]),
             [(0, 0.15, 0.15), (0.45, 0.31, 0.19), (1, 0.27, 0.18)], m_c, col, frente=fr_t, bisel=0.014))
    o(rotula("cintura", CINT, 0.075, m_n, col))
    for k in range(3):    # abdomen negro en anillos, como la cintura del sprite
        o(bloque(f"abdomen{k}", T((0, 0.0, 1.075 + k * 0.032)), T((0, 0, 1.1 + k * 0.032)),
                 [(0, 0.19 + k * 0.02, 0.14 + k * 0.01), (1, 0.2 + k * 0.02, 0.145 + k * 0.01)], m_n, col,
                 frente=fr_t, bisel=0.006))
    o(bloque("pecho", PECHO0, PECHO1,
             [(0, 0.27, 0.19, -0.005), (0.35, 0.34, 0.23, -0.012), (0.75, 0.40, 0.24, -0.01), (1, 0.36, 0.2, 0.0)],
             m_c, col, frente=fr_t, bisel=0.016))
    # costura central y placas pectorales en relieve
    for lado in (-1, 1):
        o(bloque(f"pectoral{lado}", T((lado * 0.09, -0.115, 1.29)), T((lado * 0.09, -0.115, 1.43)),
                 [(0, 0.11, 0.03), (1, 0.14, 0.03)], m_c, col, frente=fr_t, bisel=0.01))
    # núcleo: disco cian con aro negro en el esternón, entre las dos placas
    nuc = T((0, -0.122, 1.335))
    o(bl.tubo("nucleo_aro", tuple(nuc + fr_t * -0.004), tuple(nuc + fr_t * 0.012), 0.03, m_n, col, lados=32))
    o(bl.tubo("nucleo", tuple(nuc + fr_t * 0.006), tuple(nuc + fr_t * 0.016), 0.021, m_v, col, lados=32))
    # espalda: placa con la ranura del conector de la nuca
    o(bloque("espalda", T((0, 0.12, 1.25)), T((0, 0.12, 1.44)), [(0, 0.22, 0.02), (1, 0.26, 0.02)], m_c, col,
             frente=fr_t, bisel=0.008))

    # ---------- cuello y cabeza ----------
    o(bl.tubo("cuello", tuple(CUELLO0), tuple(CUELLO1), 0.036, m_g, col, lados=20))
    for k in range(3):    # anillos del cuello
        z = CUELLO0 + (CUELLO1 - CUELLO0) * (0.15 + k * 0.33)
        o(bl.tubo(f"cuello_anillo{k}", tuple(z - (CUELLO1 - CUELLO0) * 0.08), tuple(z + (CUELLO1 - CUELLO0) * 0.08),
                  0.046, m_n, col, lados=20))
    o(rotula("cuello_bola", CUELLO1, 0.05, m_n, col))
    cab, gir, lad = (math.radians(v) for v in pose["cabeza"])
    R_c = R_t @ _rot((0, 0, 1), gir) @ _rot((1, 0, 0), -cab) @ _rot((0, 1, 0), lad)
    PIV = CUELLO1
    def H(p): return PIV + R_c @ (np.asarray(p, float) - np.array([0, 0, 1.535]))
    fr_c = R_c @ np.array([0, -1.0, 0])
    # cabeza: caja facetada, más angosta en la quijada y la coronilla (como la de la figura de referencia)
    o(bloque("cabeza", H((0, -0.005, 1.555)), H((0, -0.005, 1.80)),
             [(0, 0.12, 0.15, -0.01), (0.18, 0.165, 0.2, -0.008), (0.55, 0.19, 0.225, 0.0), (0.86, 0.185, 0.215, 0.0),
              (1, 0.15, 0.17, 0.004)], m_c, col, frente=fr_c, bisel=0.02, seg=4))
    # visor: banda cian a la altura de los ojos, hundida en un marco negro
    o(bloque("visor_marco", H((0, -0.112, 1.665)), H((0, -0.112, 1.72)), [(0, 0.175, 0.016), (1, 0.18, 0.016)],
             m_n, col, frente=fr_c, bisel=0.006))
    o(bloque("visor", H((0, -0.121, 1.672)), H((0, -0.121, 1.713)), [(0, 0.15, 0.008), (1, 0.155, 0.008)],
             m_v, col, frente=fr_c, bisel=0.003, seg=2))
    for lado in (-1, 1):   # el visor dobla por las esquinas de la cara y se ve también de perfil
        o(bloque(f"visor_lado_marco{lado}", H((lado * 0.094, -0.085, 1.665)), H((lado * 0.094, -0.085, 1.72)),
                 [(0, 0.014, 0.06), (1, 0.014, 0.06)], m_n, col, frente=fr_c, bisel=0.004))
        o(bloque(f"visor_lado{lado}", H((lado * 0.1, -0.088, 1.672)), H((lado * 0.1, -0.088, 1.713)),
                 [(0, 0.006, 0.046), (1, 0.006, 0.046)], m_v, col, frente=fr_c, bisel=0.002, seg=1))
    # orejas: tapa redonda en cada lado de la cabeza (aro negro y tapa crema)
    ej = R_c @ np.array([1.0, 0, 0])
    for lado in (-1, 1):
        c = H((lado * 0.096, 0.01, 1.675))
        o(bl.tubo(f"oreja_aro{lado}", tuple(c - ej * lado * 0.006), tuple(c + ej * lado * 0.006), 0.036, m_n, col, lados=28))
        o(bl.tubo(f"oreja{lado}", tuple(c + ej * lado * 0.002), tuple(c + ej * lado * 0.012), 0.026, m_c, col, lados=28))
    # conector de la nuca (donde entra el cable de recarga)
    o(bloque("nuca", H((0, 0.115, 1.6)), H((0, 0.115, 1.65)), [(0, 0.06, 0.02), (1, 0.06, 0.02)], m_n, col,
             frente=fr_c, bisel=0.004))

    # ---------- brazos ----------
    for lado, clave in ((-1, "brazo_I"), (1, "brazo_D")):
        abre, adel, codo = (math.radians(v) for v in pose[clave])
        HOM = T((lado * 0.215, 0.0, 1.41))
        # dirección del brazo: abajo, abierto hacia afuera y adelante
        R_b = R_t @ _rot((1, 0, 0), adel) @ _rot((0, 1, 0), -lado * abre)
        d1 = R_b @ np.array([0, 0, -1.0])
        CODO = HOM + d1 * 0.31
        R_a = R_b @ _rot((1, 0, 0), codo)
        d2 = R_a @ np.array([0, 0, -1.0])
        MUN = CODO + d2 * 0.28
        fr_b = R_b @ np.array([0, -1.0, 0]); fr_a = R_a @ np.array([0, -1.0, 0])
        o(rotula(f"hombro{lado}", HOM, 0.058, m_n, col))
        # hombrera: bloque que cubre la rótula por arriba y por fuera
        o(bloque(f"hombrera{lado}", HOM + np.array([0, 0, 0.055]) + lado * R_t @ np.array([0.012, 0, 0]),
                 HOM + d1 * 0.1 + lado * R_t @ np.array([0.035, 0, 0]),
                 [(0, 0.09, 0.11), (0.5, 0.12, 0.12), (1, 0.105, 0.11)], m_c, col, frente=fr_b, bisel=0.014))
        o(bloque(f"brazo{lado}", HOM + d1 * 0.1, CODO - d1 * 0.03, [(0, 0.085, 0.09), (1, 0.07, 0.075)], m_c, col,
                 frente=fr_b, bisel=0.012))
        ejec = R_b @ np.array([1.0, 0, 0])
        o(bisagra(f"codo{lado}", CODO, ejec, 0.036, 0.075, m_n, col))
        o(bloque(f"antebrazo{lado}", CODO + d2 * 0.03, MUN - d2 * 0.015,
                 [(0, 0.07, 0.075), (0.35, 0.085, 0.09), (1, 0.065, 0.07)], m_c, col, frente=fr_a, bisel=0.012))
        if not detalle:
            o(rotula(f"muneca{lado}", MUN, 0.026, m_n, col))
        if detalle:
            import mano3d
            ejx = R_a @ np.array([1.0, 0, 0])
            u_m, w_m, n_m = d2, fr_a, -lado * ejx
            g = math.radians(pose.get("giro_I" if lado < 0 else "giro_D", 0))
            w_m = mano3d._girar(w_m, d2 * lado, g); n_m = mano3d._girar(n_m, d2 * lado, g)
            mats = {"negro": m_n, "grafito": m_gr, "goma": m_n, "cian": m_v if ojos else None}
            mo, puntas = mano3d.crear(col, MUN, u_m, w_m, n_m, mats, pose.get("dedos_I" if lado < 0 else "dedos_D"),
                                      nombre=f"mano{lado}")
            objs.extend(mo)
            manos[lado] = (MUN.copy(), puntas)
            continue
        # mano negra en bloques: palma, dedos juntos y pulgar
        PAL = MUN + d2 * 0.05
        o(bloque(f"palma{lado}", MUN + d2 * 0.01, MUN + d2 * 0.085, [(0, 0.035, 0.07), (1, 0.04, 0.08)], m_n, col,
                 frente=fr_a, bisel=0.008))
        if pose["manos"] == "puno":
            o(bloque(f"dedos{lado}", MUN + d2 * 0.075 - fr_a * 0.005, MUN + d2 * 0.12 - fr_a * 0.015,
                     [(0, 0.05, 0.075), (1, 0.045, 0.06)], m_n, col, frente=fr_a, bisel=0.01))
        else:
            o(bloque(f"dedos{lado}", MUN + d2 * 0.08, MUN + d2 * 0.155 - fr_a * 0.02,
                     [(0, 0.03, 0.075), (1, 0.022, 0.065)], m_n, col, frente=fr_a, bisel=0.007))
        o(bloque(f"pulgar{lado}", PAL - fr_a * 0.035, PAL - fr_a * 0.035 + d2 * 0.05 - lado * 0 * fr_a,
                 [(0, 0.022, 0.024), (1, 0.018, 0.02)], m_n, col, frente=fr_a, bisel=0.005))

    # ---------- piernas ----------
    for lado, clave in ((-1, "pierna_I"), (1, "pierna_D")):
        adel, abre, rod = (math.radians(v) for v in pose[clave])
        CAD = PEL + np.array([lado * 0.1, 0, -0.06])
        R_p = _rot((1, 0, 0), adel) @ _rot((0, 1, 0), -lado * abre)
        d1 = R_p @ np.array([0, 0, -1.0])
        ROD = CAD + d1 * 0.43
        R_s = R_p @ _rot((1, 0, 0), -rod)
        d2 = R_s @ np.array([0, 0, -1.0])
        TOB = ROD + d2 * 0.40
        fr_p = R_p @ np.array([0, -1.0, 0]); fr_s = R_s @ np.array([0, -1.0, 0])
        o(rotula(f"cadera{lado}", CAD, 0.062, m_n, col))
        o(bloque(f"muslo{lado}", CAD + d1 * 0.045, ROD - d1 * 0.045,
                 [(0, 0.13, 0.14), (0.3, 0.135, 0.15, -0.005), (1, 0.1, 0.11)], m_c, col, frente=fr_p, bisel=0.016))
        # rodilla: bisagra negra con rodillera crema al frente
        o(bisagra(f"rodilla{lado}", ROD, R_p @ np.array([1.0, 0, 0]), 0.045, 0.095, m_n, col))
        o(bloque(f"rodillera{lado}", ROD - fr_s * 0.05 + d1 * 0.03, ROD - fr_s * 0.05 - d2 * 0.05,
                 [(0, 0.08, 0.035), (1, 0.075, 0.03)], m_c, col, frente=fr_s, bisel=0.01))
        o(bloque(f"canilla{lado}", ROD + d2 * 0.05, TOB - d2 * 0.04,
                 [(0, 0.1, 0.11), (0.3, 0.11, 0.125, 0.008), (1, 0.08, 0.085)], m_c, col, frente=fr_s, bisel=0.014))
        o(rotula(f"tobillo{lado}", TOB, 0.035, m_n, col))
        # bota crema: bloque largo hacia adelante con suela negra (como el sprite)
        suelo = TOB[2] - 0.09
        # bota crema: bloque alto atrás y bajo en la punta, con suela negra (como el sprite)
        o(bloque(f"pie{lado}", np.array([TOB[0], TOB[1] + 0.06, suelo + 0.012]),
                 np.array([TOB[0], TOB[1] - 0.17, suelo + 0.012]),
                 [(0, 0.1, 0.12, 0.06), (0.4, 0.105, 0.115, 0.0575), (0.75, 0.1, 0.075, 0.0375), (1, 0.092, 0.05, 0.025)],
                 m_c, col, frente=(0, 0, 1), bisel=0.014))
        o(bloque(f"suela{lado}", np.array([TOB[0], TOB[1] + 0.065, suelo + 0.006]),
                 np.array([TOB[0], TOB[1] - 0.175, suelo + 0.006]), [(0, 0.104, 0.012), (1, 0.096, 0.012)], m_n,
                 col, frente=(0, 0, 1), bisel=0.003))
    pts = {"nuca": H((0, 0.13, 1.625)), "visor": H((0, -0.13, 1.692)), "nucleo": nuc + fr_t * 0.02,
           "cabeza": H((0, 0, 1.68))}
    # los pies en el suelo
    zmin = min((ob.matrix_world @ Vector(v.co)).z for ob in objs if ob.type == "MESH" for v in ob.data.vertices)
    for ob in objs:
        ob.location.z -= zmin
    for ob in objs:
        ob.name = nombre + "_" + ob.name
    for lado, (mun, puntas) in manos.items():
        pts["muneca%d" % lado] = mun
        for k, v in puntas.items():
            pts[f"{k}{lado}"] = v
    pts = {k: Vector((v[0], v[1], v[2] - zmin)) for k, v in pts.items()}
    return objs, pts


def mover(objs, d, giro=0.0):
    """Gira la figura en Z (grados) alrededor del origen y la mueve."""
    M = Matrix.Translation(Vector(d)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    for ob in objs:
        ob.matrix_world = M @ ob.matrix_world


def transformar(objs, M):
    for ob in objs:
        ob.matrix_world = M @ ob.matrix_world


def punto(p, d, giro=0.0, zmin=0.0):
    """Lleva un punto del espacio de la figura al de la escena (para chispas y cámaras)."""
    M = Matrix.Translation(Vector(d)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    return M @ Vector(p)
