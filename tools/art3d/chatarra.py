"""Piezas de chatarra para Blender: tanques, camiones, autos, plumas de grúa en celosía, vigas doble T, orugas y
faros. Sirven para el jefe de la ciudad (Leviatán Vial: el convoy, las grúas y los autos fusionados) y para armar
escombros de cualquier zona.

Cada función arma la pieza en su propio sistema (frente hacia -y, piso en z=0) y devuelve la lista de objetos; con
`mover(objs, loc, rot, esc)` se lleva a su lugar.
"""
import math, random
from mathutils import Vector, Matrix, Euler
import bl


def mover(objs, loc=(0, 0, 0), rot=(0, 0, 0), esc=1.0):
    """Lleva un grupo de objetos (armado alrededor del origen) a su lugar. rot en grados."""
    bl.actualizar()
    M = Matrix.LocRotScale(Vector(loc), Euler([math.radians(a) for a in rot]), Vector((esc, esc, esc)) if
                           isinstance(esc, (int, float)) else Vector(esc))
    for o in objs:
        if o is not None and o.parent is None:
            o.matrix_world = M @ o.matrix_world
    bl.actualizar()
    return objs


class Kit:
    def __init__(self, col, pintura, oxido, goma, vidrio, faro, cromo, rojo):
        self.col = col
        self.P, self.OX, self.GOMA, self.VID, self.FARO, self.CROMO, self.ROJO = pintura, oxido, goma, vidrio, faro, cromo, rojo

    # ---------------------------------------------------------------- piezas sueltas
    def faro(self, c, d, r=0.12, luz=0.0):
        """Faro de auto encendido: aro cromado, vidrio y luz. d: hacia dónde mira."""
        c, d = Vector(c), Vector(d).normalized()
        o = [bl.tubo("faro_aro", c - d * 0.05, c + d * 0.02, r * 1.2, self.CROMO, self.col, lados=16),
             bl.tubo("faro_luz", c + d * 0.015, c + d * 0.03, r, self.FARO, self.col, lados=16)]
        if luz:
            l = bl.luz("faro", "SPOT", tuple(c + d * 0.1), (0, 0, 0), luz, (1.0, 0.92, 0.75), 0.1)
            l.matrix_world = Matrix.Translation(c + d * 0.1) @ Vector((0, 0, -1)).rotation_difference(d).to_matrix().to_4x4()
            l.data.spot_size = math.radians(40); l.data.spot_blend = 0.6
        return o

    def viga(self, a, b, h=0.4, w=0.25, mat=None, alas=0.03):
        """Viga doble T de a a b (alma vertical respecto de la dirección)."""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        ex, ey = bl.ejes(d)
        q = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        mat = mat or self.OX
        o = []
        for s in (-1, 1):
            o.append(bl.caja("ala", (0, 0, 0), (w, alas, L), mat, self.col))
            o[-1].matrix_world = Matrix.Translation((a + b) / 2 + ey * s * h / 2) @ q @ o[-1].matrix_world
        o.append(bl.caja("alma", (0, 0, 0), (alas, h, L), mat, self.col))
        o[-1].matrix_world = Matrix.Translation((a + b) / 2) @ q @ o[-1].matrix_world
        return o

    def celosia(self, a, b, ancho=0.6, paso=0.7, r=0.035, mat=None, rnd=None):
        """Pluma de grúa: cuatro cordones y diagonales en zigzag."""
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        ex, ey = bl.ejes(d)
        mat = mat or self.P
        esq = [(ex + ey), (ex - ey), (-ex - ey), (-ex + ey)]
        o = []
        taper = 0.55
        def p(t, k):
            w = ancho / 2 * (1 - (1 - taper) * t)
            return a + d * t + esq[k] * w
        for k in range(4):
            o.append(bl.tubo("cordon", p(0, k), p(1, k), r, mat, self.col, lados=6))
        n = max(2, int(L / paso))
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            for k in range(4):
                k2 = (k + 1) % 4
                if rnd is not None and rnd.random() < 0.06: continue      # diagonal rota
                o.append(bl.tubo("diag", p(t0, k), p(t1, k2), r * 0.55, mat, self.col, lados=5))
        return o

    def oruga(self, largo=3.0, alto=0.7, ancho=0.5):
        """Oruga de tanque: cinta de goma con tejas, ruedas y rueda motriz."""
        o = [bl.caja("cinta", (0, 0, alto / 2), (ancho, largo, alto), self.GOMA, self.col, bisel=0.12)]
        for k in range(int(largo / 0.16)):
            y = -largo / 2 + 0.08 + k * 0.16
            o.append(bl.caja("teja", (0, y, alto + 0.012), (ancho * 1.02, 0.1, 0.03), self.CROMO, self.col))
        for k in range(5):
            y = -largo / 2 + 0.4 + k * (largo - 0.8) / 4
            o.append(bl.tubo("rueda", (-ancho / 2 - 0.03, y, alto * 0.38), (-ancho / 2 + 0.05, y, alto * 0.38), alto * 0.3,
                             self.OX, self.col, lados=16))
        return o

    def tanque(self, rnd, canon=True, grosor=1.0):
        """Tanque de batalla: casco con frente inclinado, orugas, torreta y cañón (frente -y)."""
        o = []
        o += mover(self.oruga(6.0, 0.9, 0.6), (-1.45, 0, 0))
        o += mover(self.oruga(6.0, 0.9, 0.6), (1.45, 0, 0), (0, 0, 180))
        o.append(bl.caja("casco", (0, 0.1, 1.05), (2.9, 5.6, 0.75), self.P, self.col, bisel=0.06))
        o.append(bl.caja("glacis", (0, -2.9, 0.95), (2.9, 0.9, 0.55), self.P, self.col, rot=(math.radians(-55), 0, 0), bisel=0.05))
        for s in (-1, 1):
            o.append(bl.caja("faldon", (s * 1.62, 0.0, 0.95), (0.08, 5.8, 0.55), self.P, self.col, bisel=0.02))
        o.append(bl.caja("torreta", (0, 0.5, 1.72), (2.1, 2.8, 0.6), self.P, self.col, rot=(0, 0, 0), bisel=0.18))
        o.append(bl.caja("torreta_frente", (0, -0.95, 1.65), (1.7, 0.6, 0.45), self.P, self.col, rot=(math.radians(-25), 0, 0), bisel=0.08))
        if canon:
            o.append(bl.tubo("canon", (0, -1.1, 1.72), (0, -5.2, 1.78), 0.11 * grosor, self.P, self.col, lados=12))
            o.append(bl.tubo("manguito", (0, -2.6, 1.75), (0, -3.4, 1.76), 0.16 * grosor, self.P, self.col, lados=12))
            if grosor > 1:      # freno de boca: hace que el caño se lea como cañón a distancia
                o.append(bl.tubo("freno", (0, -5.0, 1.78), (0, -5.45, 1.78), 0.16 * grosor, self.P, self.col, lados=12))
        o.append(bl.tubo("escotilla", (0.5, 1.0, 2.0), (0.5, 1.0, 2.1), 0.32, self.P, self.col, lados=16))
        o.append(bl.tubo("ametralladora", (0.5, 0.7, 2.25), (0.5, -0.6, 2.28), 0.03, self.GOMA, self.col, lados=6))
        for k in range(4):
            o.append(bl.caja("caja", (rnd.uniform(-1, 1), rnd.uniform(1.5, 2.6), 1.53), (0.5, 0.35, 0.25), self.OX, self.col,
                             rot=(0, 0, rnd.uniform(-0.2, 0.2)), bisel=0.02))
        return o

    def camion(self, rnd):
        """Camión militar de carga con lona rota (frente -y)."""
        o = []
        o.append(bl.caja("chasis", (0, 0, 0.75), (2.3, 7.5, 0.3), self.OX, self.col))
        o.append(bl.caja("cabina", (0, -2.9, 1.65), (2.3, 1.7, 1.6), self.P, self.col, bisel=0.08))
        o.append(bl.caja("parabrisas", (0, -3.76, 1.95), (2.0, 0.04, 0.7), self.VID, self.col))
        o.append(bl.caja("capot", (0, -3.7, 1.1), (2.1, 0.5, 0.7), self.P, self.col, bisel=0.06))
        o.append(bl.caja("parrilla", (0, -3.96, 1.1), (1.4, 0.03, 0.5), self.GOMA, self.col))
        o.append(bl.caja("caja", (0, 1.1, 1.4), (2.4, 5.0, 1.0), self.P, self.col, bisel=0.03))
        for k in range(5):
            y = -1.1 + k * 1.1
            o.append(bl.tubo("arco", (-1.2, y, 1.9), (1.2, y, 1.9), 0.03, self.OX, self.col, lados=6))
        for x, y in ((-1.05, -2.8), (1.05, -2.8), (-1.05, 0.8), (1.05, 0.8), (-1.05, 2.2), (1.05, 2.2)):
            o.append(bl.tubo("rueda", (x - 0.2 * math.copysign(1, x), y, 0.55), (x + 0.2 * math.copysign(1, x), y, 0.55),
                             0.55, self.GOMA, self.col, lados=20))
        return o

    def auto(self, color_mat, rnd, faros=True):
        """Auto civil chocado (frente -y)."""
        o = []
        o.append(bl.caja("carroceria", (0, 0, 0.6), (1.8, 4.4, 0.6), color_mat, self.col, bisel=0.12))
        o.append(bl.caja("techo", (0, 0.3, 1.15), (1.6, 2.2, 0.55), color_mat, self.col, bisel=0.15))
        o.append(bl.caja("vidrios", (0, 0.3, 1.15), (1.62, 2.0, 0.42), self.VID, self.col, bisel=0.1))
        for x in (-0.9, 0.9):
            for y in (-1.4, 1.4):
                o.append(bl.tubo("rueda", (x - 0.12, y, 0.33), (x + 0.12, y, 0.33), 0.33, self.GOMA, self.col, lados=16))
        if faros:
            for x in (-0.6, 0.6):
                o += self.faro((x, -2.2, 0.68), (0, -1, 0), 0.11)
        return o

    def cabina_grua(self):
        """Cabina del operador de una grúa: caja con ventanales y rejilla (frente -y)."""
        o = [bl.caja("cabina", (0, 0, 1.2), (2.2, 2.4, 2.4), self.P, self.col, bisel=0.06),
             bl.caja("ventanal", (0, -1.21, 1.45), (1.8, 0.03, 1.4), self.VID, self.col)]
        for k in range(5):
            x = -0.8 + k * 0.4
            o.append(bl.tubo("barra", (x, -1.3, 0.8), (x, -1.3, 2.1), 0.025, self.OX, self.col, lados=6))
        return o
