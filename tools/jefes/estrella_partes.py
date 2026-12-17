"""Piezas 3D (campos de distancia) de La Estrella del Escaparate, el jefe gigante del centro comercial.
Coordenadas del cuerpo: x 0..224, y 0..192 (y hacia arriba), z hacia la cámara."""
import os, sys, math, numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import ruido
import sdf as S

BW, BH = 224, 192
NUC = np.array([112.0, 104.0, 30.0])         # núcleo alienígena (pecho)
CAB = np.array([114.0, 160.0, 0.0])          # centro de la cabeza
HOMBROS = [(56.0, 118.0), (168.0, 118.0)]


def m_crema(p, n):
    a = np.broadcast_to(np.array([0.84, 0.79, 0.70]), p.shape).copy()
    r = np.linalg.norm(p - NUC, axis=1)
    v = np.abs(ruido.fbm(p[:, 0] / 13 + 3, p[:, 1] / 13 + p[:, 2] / 30, 4, 5) - 0.5) < 0.022
    v &= r < 78 * (0.6 + 0.4 * ruido.fbm(p[:, 0] / 30, p[:, 1] / 30, 2, 8))
    grieta = (np.abs(ruido.fbm(p[:, 0] / 9, p[:, 1] / 9, 3, 11) - 0.5) < 0.012) & (r < 60)
    a[v] = [0.30, 0.04, 0.26]
    a[grieta] = [0.18, 0.12, 0.12]
    e = np.zeros(p.shape)
    e[v] = (np.array([0.55, 0.05, 0.45]) * np.clip(1 - r[v] / 80, 0, 1)[:, None])
    return a, 0.55, 45, e


def m_negro(p, n):
    return np.broadcast_to(np.array([0.045, 0.045, 0.055]), p.shape).copy(), 0.55, 40, None


def m_vidrio(p, n):
    fres = (1 - np.abs(n[:, 2])) ** 2
    cielo = np.clip(0.5 + 0.5 * n[:, 1], 0, 1)
    e = (np.array([0.10, 0.16, 0.20])[None] * (0.3 + cielo)[:, None]) * (0.4 + 1.2 * fres)[:, None]
    raya = (np.abs(np.mod(p[:, 0] + p[:, 1] * 0.8, 23) - 4) < 1.0)          # reflejos en diagonal
    e[raya] += 0.18
    return np.broadcast_to(np.array([0.04, 0.07, 0.08]), p.shape).copy(), 1.1, 90, e


def m_marco(p, n):
    a = np.broadcast_to(np.array([0.26, 0.26, 0.29]), p.shape).copy()
    a = a * (0.85 + 0.3 * ruido.valor(p[:, 0] / 3, p[:, 1] * 2, 4))[:, None]
    return a, 0.7, 30, None


def m_nucleo(p, n):
    return (np.broadcast_to(np.array([0.3, 0.05, 0.25]), p.shape).copy(), 1.0, 60,
            np.broadcast_to(np.array([1.1, 0.16, 0.85]), p.shape).copy())


def m_neon(p, n):
    return (np.broadcast_to(np.array([0.3, 0.1, 0.2]), p.shape).copy(), 0.5, 20,
            np.broadcast_to(np.array([1.3, 0.35, 0.8]), p.shape).copy())


def m_letrero(p, n):
    a = np.broadcast_to(np.array([0.32, 0.31, 0.34]), p.shape).copy()
    a = a * (0.8 + 0.4 * ruido.fbm(p[:, 0] / 6, p[:, 1] / 6, 3, 2))[:, None]
    return a, 0.6, 25, None


def montón():
    rng = np.random.default_rng(3)
    marcos, vidrios = [], []
    for i in range(9):
        cx = 18 + i * 24 + rng.uniform(-5, 5)
        cy = 14 + rng.uniform(0, 22) * (1 - abs(i - 4) / 6)
        az = rng.uniform(-0.7, 0.7); ax = rng.uniform(-0.3, 0.3)
        R = S.rot(ax, 0, az)
        hx, hy = rng.uniform(16, 24), rng.uniform(9, 13)
        c = (cx, cy, rng.uniform(-14, 10))
        afuera = S.caja(c, (hx, hy, 8), 1.0, R)
        adentro = S.caja(c, (hx - 2.5, hy - 2.5, 9), 0.5, R)
        marcos.append(S.resta(afuera, adentro))
        vidrios.append(S.caja(c, (hx - 2.5, hy - 2.5, 0.8), 0.2, R))
    return [S.Parte("montón", S.union_suave(marcos, 1.0), m_marco),
            S.Parte("vidrios", S.union_suave(vidrios, 0.5), m_vidrio)]


def torso():
    cuerpo = S.union_suave([
        S.elipsoide((112, 104, 0), (54, 38, 30)),
        S.elipsoide((112, 74, 0), (34, 26, 23)),
        S.elipsoide((112, 54, 0), (40, 16, 24)),
    ], 12)
    # costuras de placas: surcos verticales y uno a la altura del pecho
    surcos = S.union_suave([S.caja((112, 100, 30), (0.7, 60, 40)), S.caja((112, 86, 30), (70, 0.7, 40)),
                            S.caja((84, 110, 30), (0.6, 30, 40)), S.caja((140, 110, 30), (0.6, 30, 40))], 0.1)
    cuerpo = S.resta(cuerpo, S.interseccion(surcos, S.esfera((112, 100, 0), 200)))
    cuerpo = S.resta(cuerpo, S.esfera(tuple(NUC), 15))
    negro = S.union_suave([
        S.elipsoide((112, 62, 0), (36, 8, 24)),                       # cintura
        S.esfera((HOMBROS[0][0], HOMBROS[0][1], 0), 16), S.esfera((HOMBROS[1][0], HOMBROS[1][1], 0), 16),
        S.capsula((112, 134, 0), (114, 146, 0), 9),                   # cuello
        S.toro(tuple(NUC), 14, 3.2, S.rot(math.pi / 2, 0, 0)),        # anillo del núcleo
    ], 2)
    return [S.Parte("torso", cuerpo, m_crema), S.Parte("uniones", negro, m_negro),
            S.Parte("núcleo", S.esfera(tuple(NUC), 11), m_nucleo)]


def cabeza():
    R = S.rot(0, 0.25, 0.12)
    return [S.Parte("cabeza", S.elipsoide(tuple(CAB), (19, 24, 20), R), m_crema)]


def alas():
    fs = []
    for (sx, sy, d) in ((40, 140, -1), (184, 140, 1)):
        for k in range(3):
            az = d * (0.45 + k * 0.28)
            c = (sx + d * (8 + k * 9), sy - 6 + k * 10, -26 - k * 4)
            fs.append(S.caja(c, (3, 26 - k * 4, 1.2), 0.3, S.rot(0.2 * k, 0.1 * d, az)))
    return [S.Parte("alas", S.union_suave(fs, 0.5), m_vidrio)]


def corona():
    M = S.rot(math.pi / 2, 0, 0)              # toro de frente (plano xy)
    arco = S.toro((CAB[0], CAB[1] - 2, -4), 31, 5, M)
    medio = S.caja((CAB[0], CAB[1] + 13, 0), (60, 20, 30))        # solo la mitad de arriba
    letrero = S.interseccion(arco, medio)
    tubo = S.interseccion(S.toro((CAB[0], CAB[1] - 2, 1.5), 31, 1.6, M), S.caja((CAB[0], CAB[1] + 15, 0), (60, 18, 30)))
    return [S.Parte("letrero", letrero, m_letrero), S.Parte("neón", tubo, m_neon)]


GRUPOS = ["montón", "torso", "cabeza", "alas", "corona"]


def grupo(nombre):
    return {"montón": montón, "torso": torso, "cabeza": cabeza, "alas": alas, "corona": corona}[nombre]()


PUNTUALES = [(tuple(NUC + np.array([0, 0, 25])), (1.0, 0.15, 0.7), 46), ((114, 190, 30), (0.5, 0.12, 0.35), 40)]


def render_grupos(nombres, ss=2):
    partes = []
    for g in nombres: partes += grupo(g)
    rgb, al, pid = S.render(partes, BW, BH, ss=ss, puntuales=PUNTUALES)
    return rgb, al


# ---------------------------------------------------------------- brazos
SEG_L = 48


def tramo(ang, ss=2):
    """Tramo de escalera eléctrica (de costado) girado: armazón de metal, faldón de vidrio y pasamanos negro."""
    M = S.rot(0, 0, ang)
    def loc(f):
        return lambda p: f(p @ M)          # p del mundo al marco del tramo
    arm = loc(S.caja((0, -2, 0), (24, 6, 6), 1.5))
    vid = loc(S.caja((0, 5, 1), (21, 3.5, 0.8), 0.3))
    pas = loc(S.capsula((-23, 8.5, 1), (23, 8.5, 1), 2.4))
    def m_arm(p, n):
        q = p @ M
        a = np.broadcast_to(np.array([0.50, 0.52, 0.56]), p.shape).copy()
        pel = (np.mod(q[:, 0] + 100, 6) < 1.3) & (q[:, 1] > -2)
        a[pel] = [0.85, 0.68, 0.12]
        a[np.mod(q[:, 0] + 100, 6) > 4.2] *= 0.55
        return a, 0.6, 30, None
    partes = [S.Parte("armazón", arm, m_arm), S.Parte("vidrio", vid, m_vidrio), S.Parte("pasamanos", pas, m_negro)]
    rgb, al, _ = S.render(partes, 64, 64, x0=-32, y0=-32, ss=ss, pasos=60, zmax=60, sombras=False)
    return rgb, al


def mano(ang, ss=2):
    """Mano de maniquí gigante: palma, cuatro dedos juntos y pulgar; muñeca en el origen, apunta a +x."""
    M = S.rot(0, 0, ang)
    fs = [S.elipsoide((8, 0, 0), (9, 9, 4.5))]
    for k, yy in enumerate((-5.2, -1.75, 1.75, 5.2)):
        l = 12 - abs(k - 1.5) * 1.5
        fs.append(S.capsula((14, yy, 0), (14 + l, yy * 1.05, -1.5), 2.2))
    fs.append(S.capsula((6, -7, 1), (12, -13, 2), 2.5))
    f = S.union_suave(fs, 1.5)
    partes = [S.Parte("mano", lambda p: f(p @ M), m_crema_mano)]
    rgb, al, _ = S.render(partes, 48, 48, x0=-24, y0=-24, ss=ss, pasos=60, zmax=60, sombras=False)
    return rgb, al


def m_crema_mano(p, n):
    return np.broadcast_to(np.array([0.84, 0.79, 0.70]), p.shape).copy(), 0.55, 45, None


def maniqui_chico(ss=2):
    """El maniquí estrella a tamaño normal, de pie en su pedestal (antes de la posesión). 48 x 96."""
    c = 24
    fs = [S.elipsoide((c, 84, 0), (6, 8, 6)), S.capsula((c, 72, 0), (c, 76, 0), 2.5),
          S.union_suave([S.elipsoide((c, 62, 0), (11, 9, 7)), S.elipsoide((c, 50, 0), (8, 8, 6))], 4),
          S.capsula((c - 12, 66, 0), (c - 15, 44, 1), 2.6), S.capsula((c + 12, 66, 0), (c + 15, 44, 1), 2.6),
          S.capsula((c - 5, 42, 0), (c - 6, 6, 0), 3.4), S.capsula((c + 5, 42, 0), (c + 6, 6, 0), 3.4)]
    f = S.union_suave(fs, 1.5)
    partes = [S.Parte("maniquí", f, m_crema_mano)]
    rgb, al, _ = S.render(partes, 48, 96, ss=ss, pasos=80, zmax=60)
    return rgb, al
