#!/usr/bin/env python3
"""Poses de los cuatro bichos del nivel 1, con los mismos modelos aprobados (blender_bichos.py).

No se modela nada: cada pose mueve piezas enteras del modelo alrededor de sus articulaciones (alas, patas, cola,
mandíbulas, cuchillas, torso). Los pies que apoyan se llevan a su sitio por cinemática inversa, así no patinan.
Salen renders de 160 px por metro con fondo transparente, todos con el mismo encuadre, para animaciones.py.

Uso: python3 tools/enemigos/blender_poses.py SALIDA_DIR [muestras]   (SOLO=nombre o SOLO=nombre:animación para partes sueltas)
"""
import sys, os, math
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import blender_bichos as B
from blender_bichos import V, R, Matrix, bl

PI2 = 2 * math.pi
sen = lambda u: math.sin(PI2 * u)
cos = lambda u: math.cos(PI2 * u)


def gira(p, a, eje="Y"):
    """Giro de a radianes alrededor de p. En el eje Y, positivo baja la nariz (de +x hacia -z)."""
    return Matrix.Translation(V(p)) @ Matrix.Rotation(a, 4, eje) @ Matrix.Translation(-V(p))


def mueve(x=0, y=0, z=0): return Matrix.Translation(V((x, y, z)))


def hacia(p, q, p2, q2):
    """Movimiento rígido en el plano xz que lleva el hueso p->q a p2->q2."""
    a = math.atan2(q[2] - p[2], q[0] - p[0]); b = math.atan2(q2[2] - p2[2], q2[0] - p2[0])
    return Matrix.Translation(V(p2)) @ Matrix.Rotation(a - b, 4, "Y") @ Matrix.Translation(-V(p))


def rodilla(p0, p1, p2, h, t):
    """Dónde queda la rodilla si la cadera va a h y el pie a t, doblada hacia el mismo lado que en el modelo."""
    l1 = math.hypot(p1[0] - p0[0], p1[2] - p0[2]); l2 = math.hypot(p2[0] - p1[0], p2[2] - p1[2])
    dx, dz = t[0] - h[0], t[2] - h[2]; d = min(math.hypot(dx, dz), (l1 + l2) * 0.999); d = max(d, abs(l1 - l2) * 1.001)
    lado = 1 if (p1[0] - p0[0]) * (p2[2] - p0[2]) - (p1[2] - p0[2]) * (p2[0] - p0[0]) > 0 else -1
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    b = math.atan2(dz, dx) - lado * a
    return V((h[0] + l1 * math.cos(b), p1[1], h[2] + l1 * math.sin(b)))


class Bicho:
    def __init__(s, col):
        bl.actualizar()
        s.ob = {o.name: o for o in col.objects}
        s.m0 = {n: o.matrix_world.copy() for n, o in s.ob.items()}

    def pose(s, cuerpo, partes):
        """cuerpo: matriz de todo; partes: {nombre o prefijo*: matriz} (gana la más larga), antes de la del cuerpo."""
        for n, o in s.ob.items():
            m, largo = Matrix(), -1
            for k, v in partes.items():
                p = k.rstrip("*")
                if (n == p or (k.endswith("*") and n.startswith(p))) and len(p) > largo: m, largo = v, len(p)
            o.matrix_world = cuerpo @ m @ s.m0[n]
        bl.actualizar()


# ---------------------------------------------------------------- rastreador: vuela batiendo las alas
def rastreador(b):
    z = 0.55
    base = [(-0.25, -0.07), (-0.08, -0.08), (0.1, -0.07), (-0.15, 0.08), (0.02, 0.08)]

    def arma(ala, cabeceo, sube, pata, cola, boca):
        P = {}
        for s, y in ((1, -0.1), (-1, 0.1)):
            P["ala%d" % s] = gira((0.0, y, z + 0.08), R(ala * (1 if s == 1 else 0.8)))
            P["mand%d" % s] = gira((0.4, y / 2, z - 0.08), R(boca * (1 if s == 1 else 0.6)))
        P["cola"] = gira((-0.48, 0, z + 0.04), R(cola))
        for k, (x, y) in enumerate(base):
            a, c = pata(k)
            A = gira((x, y, z - 0.08), R(a)); C = A @ gira((x + 0.07, y * 1.3, z - 0.24), R(c))
            P["pata%d0" % k] = A
            for q in ("r1", "1", "g"): P["pata%d%s" % (k, q)] = C
        b.pose(mueve(z=sube) @ gira((0, 0, z), R(cabeceo)), P)

    def vuela(k):
        u = k / 6
        arma(-14 + 30 * cos(u), 0, -0.018 * cos(u), lambda q: (9 * sen(u - q * 0.13), 13 * sen(u - q * 0.13 - 0.2)),
             14 * sen(u), 7 * (1 - cos(u)))

    def ataca(k):               # va por SERA: nariz abajo, patas estiradas al frente y mandíbulas abiertas
        u = k / 4
        arma(-10 + 34 * cos(u), 13, -0.012 * cos(u), lambda q: (-34 + 8 * sen(u - q * 0.2), 30 + 14 * sen(u - q * 0.2)),
             22 * sen(u), -20 + 22 * (0.5 - 0.5 * cos(u)))

    def golpe(k): arma(38, -20, 0.02, lambda q: (26 - 9 * q, -34), -30, -26)

    def muere(k):
        arma(48 if k == 0 else 62, 24 + 26 * k, -0.05 - 0.08 * k, lambda q: (-30 - 10 * k, 70 + 25 * k), 35, -30)
    return [("vuela", vuela, 6), ("ataca", ataca, 4), ("golpe", golpe, 1), ("muere", muere, 2)]


# ---------------------------------------------------------------- roedor: corre en dos trípodes, muerde
def roedor(b):
    z = 0.2
    for n in list(b.ob):        # el cable que muerde es del escenario
        if n == "cable" or n.startswith("cobre"): b.ob[n].hide_render = True

    def arma(pies, cabeceo, sube, cola, boca, cabeza=0, adelante=0):
        cuerpo = mueve(x=adelante, z=sube) @ gira((-0.1, 0, z), R(cabeceo))
        inv = cuerpo.inverted()
        P = {}
        for k, x in enumerate((0.08, -0.08, -0.24)):
            for s, y in ((1, -0.08), (-1, 0.08)):
                dx = 0.12 * (1 - k)
                p0, p1 = V((x, y, z)), V((x + dx * 0.5, y * 2.0, z + 0.22)); p2 = V((x + dx + 0.05 * (1 - k), y * 2.4, 0.0))
                fx, fz = pies(k, s)
                t = inv @ (p2 + V((fx, 0, fz)))
                q = rodilla(p0, p1, p2, p0, t)
                n = "p%d%d" % (k, s)
                P[n + "0"] = hacia(p0, p1, p0, q)
                for e in ("r1", "1", "g"): P[n + e] = hacia(p1, p2, q, t)
        cab = gira((0.13, 0, z + 0.03), R(cabeza))
        P["cab"] = cab; P["ojo*"] = cab
        for s in (1, -1): P["pinza%d" % s] = cab @ gira((0.27, 0, z), R(boca if s == 1 else -boca * 0.8))
        M = Matrix()                                    # la cola se arquea eslabón por eslabón
        cc = B.curva([(-0.4, 0, z + 0.03), (-0.55, 0, z + 0.12), (-0.58, 0, z + 0.32), (-0.47, 0, z + 0.45), (-0.33, 0, z + 0.44)], 9)
        for k in range(8):
            M = M @ gira(cc[k], R(cola(k)))
            P["cola%d" % k] = M
        P["bulbo"] = P["aguijon"] = M
        b.pose(cuerpo, P)

    def corre(k):
        u = k / 6

        def pies(q, s):
            f = (u + (0.5 if (q + (s == 1)) % 2 else 0)) % 1.0
            if f < 0.5: return 0.11 - 0.44 * f, 0.0             # apoyado: va hacia atrás
            g = (f - 0.5) * 2
            return -0.11 + 0.22 * g, 0.075 * math.sin(math.pi * g)
        arma(pies, 2 * sen(2 * u), 0.012 * cos(2 * u), lambda q: 3.0 * sen(u - q * 0.08), 6 * (1 + sen(2 * u)), 2 * cos(2 * u))

    def muerde(k):              # baja la cabeza y cierra las pinzas
        a = (0, 1, 0.45)[k]
        arma(lambda q, s: (0, 0), 6 + 3 * a, -0.015, lambda q: -2.0 * a, -26 + 34 * a, 10 + 8 * a)

    def pica(k):                # la cola baja por encima de la cabeza
        a = (-1, 1)[k]
        arma(lambda q, s: (0, 0), 3 * a, -0.01, lambda q: 5.5 * a if a > 0 else -5, -22, -4, 0.03 * a)

    def golpe(k): arma(lambda q, s: (0, 0), -9, 0.02, lambda q: -7, -30, -16, -0.03)

    def muere(k):               # queda patas arriba
        a = (0.4, 1)[k]
        arma(lambda q, s: ((0.05 if q == 0 else -0.05 if q == 2 else 0) * a, 0.1 * a), 0, 0, lambda q: 7 * a, -30, 14)
        for o in b.ob.values():
            o.matrix_world = mueve(z=0.16 * a) @ gira((0, 0, z), R(170 * a), "X") @ o.matrix_world
        bl.actualizar()
    return [("corre", corre, 6), ("muerde", muerde, 3), ("pica", pica, 2), ("golpe", golpe, 1), ("muere", muere, 2)]


# ---------------------------------------------------------------- vaina: respira, se cierra y escupe
def vaina(b):
    G = Matrix.Translation((-0.36, 0, 0)) @ Matrix.Rotation(R(-38), 4, "Z") @ Matrix.Translation((0.36, 0, 0))
    Gi = G.inverted()

    def arma(abre, infla, empuja, raiz=0):
        P = {}
        E = Matrix.Translation((-0.36 + empuja, 0, 0)) @ Matrix.Diagonal((1 + infla * 0.6, 1 + infla, 1 + infla, 1)) @ Matrix.Translation((0.36, 0, 0))
        for n in ("bulbo", "garganta", "fondo", "diente*"): P[n] = G @ E @ Gi
        for k in range(6):
            a = PI2 * (k + 0.5) / 6
            d = V((0, math.sin(a), math.cos(a)))
            eje = V((1, 0, 0)).cross(d)
            c = d * 0.17
            M = G @ E @ Matrix.Translation(c) @ Matrix.Rotation(R(abre), 4, eje) @ Matrix.Translation(-c) @ Gi
            P["cuchilla%d" % k] = M; P["sierra%d*" % k] = M
        for k in range(6):
            P["raiz%d" % k] = G @ gira((-0.36, 0, 0), R(raiz * (1 if k % 2 else -1)), "X") @ Gi
        b.pose(Matrix(), P)

    def respira(k):
        u = k / 4
        arma(6 * sen(u), 0.05 * sen(u), 0, 2 * sen(u))

    def carga(k): arma(-14 - 9 * k, 0.06 + 0.06 * k, -0.02 * (k + 1), 3)
    def escupe(k): arma((30, 17)[k], (-0.1, -0.05)[k], (0.035, 0.015)[k], -3)
    def golpe(k): arma(-24, -0.06, -0.04, 6)
    def muere(k): arma((36, 58)[k], (-0.16, -0.3)[k], -0.03, 9)
    return [("respira", respira, 4), ("carga", carga, 2), ("escupe", escupe, 2), ("golpe", golpe, 1), ("muere", muere, 2)]


# ---------------------------------------------------------------- soldado: marcha con la rodilla invertida y dispara
def soldado(b):
    piernas = [(1, -0.12, 0.1), (-1, 0.12, -0.1)]

    def arma(pies, sube=0, inclina=0, atras=0, retro=0, cabeza=0, fogon=1.0, caida=None):
        torso = mueve(x=atras, z=sube) @ gira((0, 0, 1.0), R(inclina))
        P = {"*": torso}
        for s, y, dx in piernas:
            cad = V((0.0, y, 1.0)); rod = V((0.16 + dx, y, 0.62)); tob = V((-0.08 + dx, y, 0.2)); pie = V((dx, y, 0.03))
            x, h, talon = pies(s)
            pie2 = V((x, y, 0.03 + h))
            M3 = Matrix.Translation(pie2) @ Matrix.Rotation(R(talon), 4, "Y") @ Matrix.Translation(-pie)
            tob2 = M3 @ tob
            cad2 = torso @ cad
            rod2 = rodilla(cad, rod, tob, cad2, tob2)
            M1 = hacia(cad, rod, cad2, rod2); M2 = hacia(rod, tob, rod2, tob2)
            for n in ("muslo", "muslera", "rod"): P["%s%d" % (n, s)] = M1
            for n in ("tibia", "pantorr", "rodillera", "tob"): P["%s%d" % (n, s)] = M2
            for n in ("meta", "espolon", "garra"): P["%s%d*" % (n, s)] = M3
        for n in ("pelvis",): P[n] = mueve(x=atras * 0.6, z=sube)
        arm = torso @ mueve(x=retro) @ gira((0.06, 0, 1.68), R(retro * 60))
        for n in ("rifle", "culata", "celda*", "punta*", "cargador", "antebr*", "brazal*", "dedo*", "codo*"): P[n] = arm
        P["chispa"] = arm @ Matrix.Translation((1.08, -0.02, 1.465)) @ Matrix.Scale(fogon, 4) @ Matrix.Translation((-1.08, 0.02, -1.465))
        cb = torso @ gira((0.08, 0, 1.78), R(cabeza))
        for n in ("casco", "ranura", "quij*"): P[n] = cb
        b.pose(caida or Matrix(), P)

    quieto = lambda s: (0.1 * s, 0, 0)

    def marcha(k):
        u = k / 8

        def pies(s):
            f = (u + (0 if s == 1 else 0.5)) % 1.0
            if f < 0.6: return 0.2 - 0.4 * f / 0.6, 0.0, 0.0
            g = (f - 0.6) / 0.4
            return -0.2 + 0.4 * g, 0.11 * math.sin(math.pi * g), 22 * math.sin(math.pi * g)
        arma(pies, -0.03 + 0.02 * cos(2 * u + 0.1), 3, 0, 0.008 * sen(2 * u), 2 * sen(2 * u))

    def apunta(k): arma(quieto)
    def dispara(k): arma(quieto, 0, (-5, -2)[k], (-0.03, -0.01)[k], (-0.05, -0.02)[k], (-4, 0)[k], (3.2, 1.6)[k])
    def golpe(k): arma(quieto, -0.03, -15, -0.06, -0.05, -14)

    def muere(k):
        if k == 0: arma(quieto, -0.16, -20, -0.08, -0.04, -20)
        else: arma(lambda s: (0.14 * s + 0.12, 0, -8), -0.4, -42, -0.2, -0.04, -24)
    return [("marcha", marcha, 8), ("apunta", apunta, 1), ("dispara", dispara, 2), ("golpe", golpe, 1), ("muere", muere, 2)]


PX = {"rastreador": 288, "roedor": 264, "vaina": 240, "soldado": 480}       # lado del render: sobra lugar para las poses


def main():
    solo, _, una = os.environ.get("SOLO", "").partition(":")
    lista = [(n, f) for n, f in B.ENEMIGOS if not solo or n == solo]
    cam = B.luces()
    lc = B.esc.view_layers[0].layer_collection.children
    for nom, f in lista:
        for c in lc: c.exclude = True
        col, (cx, cz), _ = f()
        b = Bicho(col)
        for anim, pose, n in globals()[nom](b):
            if una and anim != una: continue
            for k in range(n):
                pose(k)
                B.encuadrar(cam, cx, cz, PX[nom])
                bl.render(os.path.join(B.OUT, "%s_%s_%d.png" % (nom, anim, k)), transparente=True)
        lc[nom].exclude = True


if __name__ == "__main__": main()
