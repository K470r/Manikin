"""Androide humanoide por piezas para Blender: el mismo armado sirve para SERA (todas sus etapas) y para el jefe del
centro comercial (La Estrella del Escaparate), que es otro maniquí poseído.

Se arma a escala humana (1,8 m, mirando hacia -y, que es donde está la cámara) y al final se escala y se lleva a su
lugar. Cada parte es:
- una musculatura de cables (material que brilla: rojo de la posesión en el jefe, cian en SERA), y
- placas de carcasa encima, que dejan ver la musculatura en los costados y en las uniones.
Con estilo "maniqui" (SERA recién despierta) las placas cierran del todo y las uniones son rótulas negras.

Uso:  a = Androide(col_cuerpo, col_brazos, **opciones); a.armar(); a.colocar(escala, x, y, giro)
"""
import math
import numpy as np
from mathutils import Vector, Matrix, Euler
import bl

UP = Vector((0, 0, 1))


def _frente(d):
    """Ejes de una pieza con dirección d: ey mira hacia la cámara (-y) y ex queda de costado."""
    d = Vector(d).normalized()
    f = Vector((0, -1, 0)); f = (f - d * f.dot(d))
    if f.length < 1e-4: f = Vector((0, 0, 1)) - d * d.z
    ey = f.normalized(); ex = ey.cross(d).normalized()
    return ex, ey


class Androide:
    def __init__(self, col_cuerpo, col_brazos=None, nombre="and", estilo="placas", placa=(0.78, 0.77, 0.74),
                 union=(0.05, 0.05, 0.055), musculo=(1.0, 0.08, 0.28), fuerza_musculo=6.0, desgaste=0.5, sucio=0.5,
                 escala_tex=1.0, visor=None, nucleo=None, gabardina=False, tela=(0.33, 0.3, 0.22),
                 sin_placas=(), extras=(), pose=None, visor_fuerza=8.0, cantidad_venas=0.5, tinte_sucio=(0.16, 0.13, 0.1)):
        self.cc, self.cb = col_cuerpo, (col_brazos or col_cuerpo)
        self.n, self.estilo = nombre, estilo
        self.sin = set(sin_placas); self.extras = set(extras)
        self.gab = gabardina
        self.visor, self.nucleo = visor, nucleo
        self.visor_fuerza = visor_fuerza
        e = escala_tex
        self.M_PLACA = bl.mat_placa(nombre + "_placa", placa, desgaste, sucio, tinte_sucio=tinte_sucio, escala=e * 0.4,
                                    paneles=0.0 if estilo == "maniqui" else 0.6)
        self.M_MUSC = bl.mat_musculo(nombre + "_musc", musculo, fuerza_musculo, escala=e * 0.25, cantidad=cantidad_venas)
        self.M_UNION = bl.mat_simple(nombre + "_union", union, rough=0.35, metal=0.6)
        self.M_GOMA = bl.mat_simple(nombre + "_goma", (0.03, 0.03, 0.03), rough=0.6)
        self.M_CROMO = bl.mat_simple(nombre + "_cromo", (0.55, 0.55, 0.57), rough=0.25, metal=1.0)
        self.M_TELA = bl.mat_tela(nombre + "_tela", tela, sucio=0.7, rotos=0.5, escala=e * 0.6) if gabardina else None
        self.musc_col = musculo
        self.trozos = 1 if estilo == "maniqui" else 2
        self.rasgos = 0.25 if estilo == "maniqui" else 0.4   # cuánto se marcan cejas, nariz y mentón
        self.objs = []
        p = {"cabeza": (-10, 0, 0),
             "hombro_I": (0.28, 0.02, -1), "codo_I": (0.18, -0.3, -1),
             "hombro_D": (-0.28, 0.02, -1), "codo_D": (-0.18, -0.3, -1),
             "cadera_I": (0.2, 0.0, -1), "rodilla_I": (0.08, 0.06, -1),
             "cadera_D": (-0.2, 0.0, -1), "rodilla_D": (-0.08, 0.06, -1),
             "mano_I": 0.5, "mano_D": 0.5}
        if pose: p.update(pose)
        self.pose = p

    # ------------------------------------------------------------ utilidades
    def _r(self, ob):
        if ob is not None: self.objs.append(ob)
        return ob

    def _col(self, lado):
        return self.cb if lado in ("brazo_I", "brazo_D") else self.cc

    def musculo(self, nombre, a, b, r0, r1, col, bulto=0.18):
        a, b = Vector(a), Vector(b); d = b - a
        ex, ey = _frente(d)
        sec = []
        for t in (0.0, 0.15, 0.4, 0.6, 0.85, 1.0):
            r = (r0 + (r1 - r0) * t) * (1 + bulto * math.sin(math.pi * t))
            sec.append((tuple(a + d * t), tuple(ex), tuple(ey), r, r * 0.9, 2.0, None))
        vs, cs = bl.lofteo(sec, n=16)
        return self._r(bl.malla(nombre, vs, cs, self.M_MUSC, col, subdiv=1))

    def haz(self, nombre, a, b, r0, r1, col, n=7, bulto=0.22, giro=0.6):
        """Músculo de cables: un alma oscura y n cables que la rodean con una torsión leve y se hinchan al medio."""
        a, b = Vector(a), Vector(b); d = b - a
        ex, ey = _frente(d)
        self._r(bl.tubo(nombre + "_alma", a, b, (r0 + r1) * 0.32, self.M_UNION, col, lados=10))
        rr = (r0 + r1) / 2
        for k in range(n):
            a0 = 2 * math.pi * k / n
            pts = []
            for t in (0.0, 0.2, 0.5, 0.8, 1.0):
                r = (r0 + (r1 - r0) * t) * (0.62 + bulto * math.sin(math.pi * t))
                ang = a0 + giro * t
                pts.append(tuple(a + d * t + (ex * math.cos(ang) + ey * math.sin(ang)) * r))
            self._r(bl.cable(nombre + "_c%d" % k, pts, rr * (0.26 + 0.06 * (k % 3)), self.M_MUSC, col, lados=8))

    def placa(self, nombre, a, b, r0, r1, col, t0=0.08, t1=0.9, abre=1.35, centro=math.pi / 2, gros=0.012,
              forma=None, cerrada=False, trozos=None):
        """Placa sobre el segmento a-b: arco de +-abre radianes alrededor del frente (centro pi/2 = cámara)."""
        if nombre in self.sin: return None
        a, b = Vector(a), Vector(b); d = b - a
        ex, ey = _frente(d)
        sec = []
        ts = np.linspace(t0, t1, 6)
        for i, t in enumerate(ts):
            r = r0 + (r1 - r0) * t
            if forma: r *= forma(t)
            sec.append((tuple(a + d * t), tuple(ex), tuple(ey), r, r * 0.92, 2.4, None))
        if cerrada or self.estilo == "maniqui":
            vs, cs = bl.lofteo(sec, n=24)
            return self._r(bl.malla(nombre, vs, cs, self.M_PLACA, col, subdiv=2))
        trozos = trozos or self.trozos
        hueco = 0.022
        largo = (t1 - t0 - hueco * (trozos - 1)) / trozos
        ult = None
        for k in range(trozos):
            u0 = t0 + k * (largo + hueco); u1 = u0 + largo
            sec = []
            for t in np.linspace(u0, u1, 5):
                r = (r0 + (r1 - r0) * t) * (1.0 + 0.05 * k)
                if forma: r *= forma(t)
                sec.append((tuple(a + d * t), tuple(ex), tuple(ey), r, r * 0.92, 3.0, None))
            vs, cs = bl.cascara(sec, centro - abre, centro + abre, n=18)
            ult = self._r(bl.malla(nombre + "_%d" % k, vs, cs, self.M_PLACA, col, subdiv=1, grosor=gros, bisel=gros * 0.4))
        return ult

    def articulacion(self, nombre, c, d, r, col):
        """Unión mecánica: rótula oscura con un tambor de eje lateral (rodilla o codo)."""
        c = Vector(c)
        if self.estilo == "maniqui":
            return self._r(bl.esfera(nombre, c, r * 1.05, self.M_UNION, col))
        self._r(bl.esfera(nombre + "_bola", c, r * 0.9, self.M_UNION, col))
        ex, ey = _frente(d)
        self._r(bl.tubo(nombre + "_eje", c - ex * r * 1.15, c + ex * r * 1.15, r * 0.55, self.M_UNION, col))
        for s in (-1, 1):
            self._r(bl.tubo(nombre + "_tapa", c + ex * s * r * 1.0, c + ex * s * r * 1.25, r * 0.7, self.M_CROMO, col))

    # ------------------------------------------------------------ partes
    def tronco(self):
        c = self.cc
        X, Y = (1, 0, 0), (0, -1, 0)
        if self.estilo == "maniqui":
            perfil = [(0.84, 0.145, 0.095), (0.93, 0.15, 0.1), (1.02, 0.125, 0.085), (1.1, 0.125, 0.085),
                      (1.2, 0.155, 0.1), (1.3, 0.172, 0.105), (1.38, 0.18, 0.095), (1.43, 0.16, 0.08),
                      (1.47, 0.07, 0.06), (1.5, 0.045, 0.045)]
        else:
            perfil = [(0.86, 0.16, 0.105), (0.95, 0.16, 0.11), (1.03, 0.14, 0.1), (1.12, 0.155, 0.105),
                      (1.24, 0.19, 0.12), (1.34, 0.215, 0.125), (1.42, 0.22, 0.11), (1.47, 0.1, 0.075)]
        if self.estilo == "maniqui":
            sec = [((0, 0, z), X, Y, rx, ry, 2.2, None) for z, rx, ry in perfil]
            vs, cs = bl.lofteo(sec, n=32)
            self._r(bl.malla(self.n + "_torso", vs, cs, self.M_PLACA, c))
            self._nucleo(c, -0.1)
            return
        # musculatura (un poco más chica)
        sec = [((0, 0, z), X, Y, rx * 0.93, ry * 0.9, 2.2, (lambda a: 0.04 * math.sin(7 * a))) for z, rx, ry in perfil]
        vs, cs = bl.lofteo(sec, n=32)
        self._r(bl.malla(self.n + "_torso_musc", vs, cs, self.M_MUSC, c))
        fr = math.pi / 2
        def banda(nombre, z0, z1, abre, inflar=1.04, pecho=False):
            if nombre in self.sin: return
            zs = np.linspace(z0, z1, 5); sec = []
            for z in zs:
                rx = np.interp(z, [p[0] for p in perfil], [p[1] for p in perfil]) * inflar
                ry = np.interp(z, [p[0] for p in perfil], [p[2] for p in perfil]) * inflar
                f = (lambda a: 0.09 * (math.exp(-((a - fr + 0.55) / 0.35) ** 2) + math.exp(-((a - fr - 0.55) / 0.35) ** 2))) if pecho else None
                sec.append(((0, 0, z), X, Y, rx, ry, 2.4, f))
            vs, cs = bl.cascara(sec, fr - abre, fr + abre, n=24)
            self._r(bl.malla(self.n + "_" + nombre, vs, cs, self.M_PLACA, c, subdiv=2, grosor=0.014))
        banda("pecho", 1.25, 1.44, 1.25, pecho=True)
        # espalda: arco de atrás
        if "espalda" not in self.sin:
            zs = np.linspace(1.1, 1.44, 5)
            sec = [((0, 0, z), X, Y, np.interp(z, [p[0] for p in perfil], [p[1] for p in perfil]) * 1.04,
                    np.interp(z, [p[0] for p in perfil], [p[2] for p in perfil]) * 1.04, 2.4, None) for z in zs]
            vs, cs = bl.cascara(sec, fr + math.pi - 1.2, fr + math.pi + 1.2, n=20)
            self._r(bl.malla(self.n + "_espalda", vs, cs, self.M_PLACA, c, subdiv=2, grosor=0.014))
        for k, (z0, z1) in enumerate(((1.175, 1.225), (1.12, 1.165), (1.065, 1.11), (1.01, 1.055))):
            banda("abdomen%d" % k, z0, z1, 0.78 - 0.05 * k, inflar=1.07)
        banda("pelvis", 0.86, 0.99, 1.15, inflar=1.08)
        # pieza de la entrepierna
        if "pelvis" not in self.sin:
            self._r(bl.caja(self.n + "_bastidor", (0, 0.0, 0.88), (0.2, 0.15, 0.07), self.M_UNION, c, bisel=0.01))
            self._r(bl.caja(self.n + "_entrepierna", (0, -0.075, 0.86), (0.09, 0.03, 0.1), self.M_PLACA, c, bisel=0.008))
        # cuello: cables y anillos
        for k in range(6):
            a = 2 * math.pi * k / 6
            x, y = 0.035 * math.cos(a), 0.03 * math.sin(a)
            self._r(bl.cable(self.n + "_cuello", [(x * 1.6, y * 1.6, 1.43), (x, y, 1.5), (x * 1.1, y * 1.1, 1.58)], 0.011,
                             self.M_MUSC, c))
        self._r(bl.tubo(self.n + "_anillo", (0, 0, 1.46), (0, 0, 1.475), 0.062, self.M_UNION, c))
        self._nucleo(c, -0.12)

    def _nucleo(self, c, y):
        """Núcleo del pecho: luz en un aro oscuro (cian en SERA)."""
        if not self.nucleo: return
        m = bl.mat_simple(self.n + "_nucleo", (0.1, 0.1, 0.1), rough=0.1, emis=self.nucleo, fuerza=12)
        self._r(bl.esfera(self.n + "_nucleo", (0, y, 1.3), 0.03, m, c))
        self._r(bl.tubo(self.n + "_aro", (0, y + 0.015, 1.3), (0, y - 0.015, 1.3), 0.042, self.M_UNION, c))

    def cabeza(self):
        c = self.cc
        import bpy
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=48, ring_count=30)
        ob = bpy.context.active_object
        for v in ob.data.vertices:
            x, y, z = v.co
            X, Y, Z = x * 0.088, y * 0.103, z * 0.122
            if z < 0:
                X *= 1 - 0.3 * (-z) ** 1.5; Y *= 1 - 0.12 * (-z) ** 1.5
            fr = max(0.0, -y)
            g = lambda cx, cz, wx, wz: math.exp(-((x - cx) / wx) ** 2 - ((z - cz) / wz) ** 2)
            d = 0.0
            d += 0.06 * g(0, 0.02, 0.13, 0.25) * fr ** 4
            d += 0.025 * (g(-0.33, 0.3, 0.25, 0.1) + g(0.33, 0.3, 0.25, 0.1)) * fr ** 2
            d -= 0.035 * (g(-0.33, 0.16, 0.2, 0.12) + g(0.33, 0.16, 0.2, 0.12)) * fr ** 2
            d += 0.04 * g(0, -0.78, 0.3, 0.14) * fr ** 2
            n = Vector((X, Y, Z)).normalized()
            v.co = Vector((X, Y, Z)) + n * d * self.rasgos
        rx, ry, rz = self.pose["cabeza"]
        ob.matrix_world = Matrix.LocRotScale(Vector((0, -0.005, 1.66)), Euler((math.radians(rx), math.radians(ry), math.radians(rz))), Vector((1, 1, 1)))
        for cc in ob.users_collection: cc.objects.unlink(ob)
        c.objects.link(ob)
        ob.data.materials.append(self.M_PLACA)
        for p in ob.data.polygons: p.use_smooth = True
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = 1; md.render_levels = 1
        self._r(ob)
        if self.visor:
            m = bl.mat_simple(self.n + "_visor", (0.02, 0.05, 0.06), rough=0.05, emis=self.visor,
                              fuerza=self.visor_fuerza)
            if self.estilo == "maniqui":
                capas = ((0.012, 0.094, 0.107, m, 1.15),)
            else:   # visor de casco: marco negro grueso y una ranura de luz más angosta delante
                capas = ((0.028, 0.096, 0.109, self.M_UNION, 1.3), (0.009, 0.1, 0.113, m, 1.15))
            for k, (alto, rx, ry, mat, abre) in enumerate(capas):
                sec = []
                for t in np.linspace(-1, 1, 3):
                    sec.append(((0, 0, 0.022 + t * alto), (1, 0, 0), (0, 1, 0), rx, ry, 2.0, None))
                vs, cs = bl.cascara(sec, -math.pi / 2 - abre, -math.pi / 2 + abre, n=20)
                vo = bl.malla(self.n + "_visor%d" % k, vs, cs, mat, c, subdiv=1, grosor=0.006)
                vo.parent = ob
                self._r(vo)

    def brazo(self, lado):
        col = self._col("brazo_" + lado)
        s = 1 if lado == "I" else -1
        h = Vector((0.205 * s, 0, 1.415))
        d1 = Vector(self.pose["hombro_" + lado]).normalized(); d2 = Vector(self.pose["codo_" + lado]).normalized()
        L1, L2 = 0.29, 0.26
        codo = h + d1 * L1; mun = codo + d2 * L2
        # hombrera: cáscara redonda
        if self.estilo == "maniqui":
            self._r(bl.esfera(self.n + "_hombro" + lado, h, 0.058, self.M_UNION, col))
        else:
            self._r(bl.esfera(self.n + "_hombroB" + lado, h, 0.055, self.M_UNION, col))
            if "hombrera_" + lado not in self.sin:
                cen = h + Vector((0.03 * s, 0, 0.035))
                for k, (dz, rr, esc) in enumerate(((0.0, 0.095, (1.15, 1.05, 0.82)), (-0.065, 0.088, (1.12, 1.02, 0.5)))):
                    self._r(bl.esfera(self.n + "_hombrera%s%d" % (lado, k), cen + Vector((0.012 * s * k, 0, dz)), rr,
                                      self.M_PLACA, col, esc=esc, rot=(0, math.radians(-14 * s), 0)))
                self._r(bl.esfera(self.n + "_hombroM" + lado, cen + Vector((0.02 * s, 0, -0.03)), 0.07, self.M_UNION, col,
                                  esc=(1.0, 0.95, 1.0)))
        if self.estilo != "maniqui":
            self.haz(self.n + "_bm" + lado, h, codo, 0.052, 0.042, col)
            self.haz(self.n + "_am" + lado, codo, mun, 0.044, 0.03, col, bulto=0.3)
        self.placa("brazo_" + lado, h, codo, 0.056, 0.047, col, t0=0.12, t1=0.86, abre=0.95)
        self.articulacion(self.n + "_codo" + lado, codo, d1, 0.038, col)
        if "pistones" in self.extras:
            ex, ey = _frente(d1)
            self.piston(h + d1 * 0.08, codo + d2 * 0.06, ey * 0.06 + ex * 0.02 * s, col)
            self.piston(h + d1 * 0.15, codo - d1 * 0.02, -ey * 0.055 + ex * 0.035 * s, col)
        if "canon_" + lado in self.extras:
            self.canon(lado, codo, mun, col)
        else:
            self.placa("antebrazo_" + lado, codo, mun, 0.048, 0.037, col, t0=0.12, t1=0.92, abre=0.95,
                       forma=lambda t: 1 + 0.15 * math.sin(math.pi * t))
            self.mano(lado, mun, d2, col)

    def piston(self, a, b, lado_off, col):
        """Pistón hidráulico entre dos puntos, por fuera del miembro: camisa oscura, vástago cromado y anclas."""
        a, b = Vector(a) + lado_off, Vector(b) + lado_off
        m = a + (b - a) * 0.55
        self._r(bl.tubo(self.n + "_camisa", a, m, 0.022, self.M_UNION, col, lados=12))
        self._r(bl.tubo(self.n + "_vastago", m - (b - a) * 0.05, b, 0.012, self.M_CROMO, col, lados=10))
        for p in (a, b):
            self._r(bl.esfera(self.n + "_ancla", p, 0.024, self.M_UNION, col, seg=12))

    def canon(self, lado, codo, mun, col):
        """Antebrazo cañón (mejora de SERA): caño con aletas de enfriamiento y cables."""
        d = (mun - codo).normalized()
        a, b = codo + d * 0.03, mun + d * 0.09
        self._r(bl.tubo(self.n + "_canon", a, b, 0.05, self.M_PLACA, col, lados=20, r2=0.042))
        for t in np.linspace(0.2, 0.7, 4):
            p = a + (b - a) * t
            self._r(bl.tubo(self.n + "_aleta", p, p + d * 0.012, 0.058, self.M_UNION, col, lados=20))
        self._r(bl.tubo(self.n + "_boca", b, b + d * 0.03, 0.03, self.M_UNION, col, lados=16))
        m = bl.mat_simple(self.n + "_boca_luz", (0.1, 0.1, 0.1), emis=self.musc_col, fuerza=10)
        self._r(bl.tubo(self.n + "_bocaluz", b + d * 0.029, b + d * 0.031, 0.022, m, col, lados=16))

    def mano(self, lado, mun, d, col):
        s = 1 if lado == "I" else -1
        ex, ey = _frente(d)
        cierre = self.pose["mano_" + lado]
        self._r(bl.esfera(self.n + "_muneca", mun, 0.028, self.M_UNION, col))
        palma_c = mun + d * 0.05
        sec = []
        for t, (rw, rt) in zip((0.0, 0.03, 0.07, 0.1), ((0.03, 0.02), (0.042, 0.02), (0.045, 0.018), (0.042, 0.016))):
            sec.append((tuple(mun + d * (0.012 + t)), tuple(ex), tuple(ey), rw, rt, 3.0, None))
        vs, cs = bl.lofteo(sec, n=16)
        self._r(bl.malla(self.n + "_palma", vs, cs, self.M_PLACA if self.estilo == "maniqui" else self.M_UNION, col, subdiv=1))
        if self.estilo != "maniqui":
            self.placa("dorso_" + lado, mun + d * 0.012, mun + d * 0.11, 0.046, 0.044, col, t0=0.1, t1=0.9, abre=1.0,
                       centro=-math.pi / 2 if s > 0 else -math.pi / 2)
        base = mun + d * 0.115
        mdedo = self.M_PLACA if self.estilo == "maniqui" else self.M_UNION
        for k, off in enumerate((-0.03, -0.01, 0.01, 0.03)):
            largo = (0.065, 0.078, 0.074, 0.06)[k]
            p = base + ex * off * s
            dd = Vector(d)
            for j in range(3):
                ang = cierre * (0.5 + 0.35 * j)
                dd = (dd * math.cos(ang) + ey * math.sin(ang)).normalized()
                q = p + dd * largo / 3
                self._r(bl.tubo(self.n + "_dedo", p, q, 0.0085 - 0.001 * j, mdedo, col, lados=10))
                self._r(bl.esfera(self.n + "_nud", q, 0.0088 - 0.001 * j, self.M_PLACA if j < 2 else mdedo, col, seg=12))
                p = q
        p0 = mun + d * 0.035 - ex * 0.04 * s
        p1 = p0 + d * 0.04 - ex * 0.025 * s + ey * 0.02
        self._r(bl.tubo(self.n + "_pulgar", p0, p1, 0.01, mdedo, col, lados=10))

    def pierna(self, lado):
        c = self.cc
        s = 1 if lado == "I" else -1
        cad = Vector((0.095 * s, 0, 0.9))
        d1 = Vector(self.pose["cadera_" + lado]).normalized(); d2 = Vector(self.pose["rodilla_" + lado]).normalized()
        rod = cad + d1 * 0.43
        tob = rod + d2 * 0.41
        if self.estilo != "maniqui":
            self.haz(self.n + "_mm" + lado, cad, rod, 0.08, 0.058, c, n=9, bulto=0.2)
            self.haz(self.n + "_pm" + lado, rod, tob, 0.06, 0.036, c, n=8, bulto=0.32)
        else:
            self._r(bl.esfera(self.n + "_cad" + lado, cad, 0.07, self.M_UNION, c))
        self.placa("muslo_" + lado, cad, rod, 0.09, 0.066, c, t0=0.06, t1=0.86, abre=1.0)
        self.articulacion(self.n + "_rod" + lado, rod, d1, 0.05, c)
        if "pistones" in self.extras:
            ex, ey = _frente(d1)
            self.piston(cad + d1 * 0.1, rod + d2 * 0.1, ex * 0.085 * s - ey * 0.02, c)
            self.piston(rod + d2 * 0.04, tob - d2 * 0.08, -ey * 0.06 + ex * 0.04 * s, c)
        if self.estilo != "maniqui" and "rodillera_" + lado not in self.sin:
            ex, ey = _frente(d1)
            self._r(bl.esfera(self.n + "_rodillera", rod + ey * 0.04 + d2 * 0.01, 0.045, self.M_PLACA, c, esc=(1.0, 0.6, 1.15)))
        self.placa("canilla_" + lado, rod, tob, 0.064, 0.045, c, t0=0.1, t1=0.95, abre=0.95,
                   forma=lambda t: 1 + 0.1 * math.sin(math.pi * t * 0.8))
        self.articulacion(self.n + "_tob" + lado, tob, d2, 0.034, c)
        # pie: bota con puntera
        pie0 = Vector((tob.x, tob.y, 0.0))
        sec = []
        for t, (w, h) in zip((-0.06, 0.0, 0.08, 0.16, 0.21), ((0.046, 0.06), (0.054, 0.075), (0.056, 0.055), (0.05, 0.035), (0.038, 0.022))):
            sec.append((tuple(pie0 + Vector((0, -t, h * 0.55))), (1, 0, 0), (0, 0, 1), w, h * 0.6, 3.0, None))
        vs, cs = bl.lofteo(sec, n=20)
        self._r(bl.malla(self.n + "_pie" + lado, vs, cs, self.M_PLACA, c, subdiv=2))
        if self.estilo != "maniqui":
            self._r(bl.caja(self.n + "_suela", tuple(pie0 + Vector((0, -0.075, 0.008))), (0.1, 0.27, 0.016), self.M_GOMA, c, bisel=0.004))

    def gabardina(self):
        """Gabardina abierta y rota: cuerpo desde los hombros hasta las rodillas, cuello alzado y mangas."""
        c = self.cc
        zs = np.linspace(1.5, 0.42, 11)
        vs, cs = [], []
        n = 40
        for k, z in enumerate(zs):
            t = k / (len(zs) - 1)
            rx = 0.23 + 0.03 * t + 0.07 * t * t
            ry = 0.14 + 0.05 * t + 0.06 * t * t
            if z > 1.38: rx, ry = 0.2 + (1.5 - z) * 0.25, 0.12 + (1.5 - z) * 0.2
            abre = 0.35 + 0.55 * t           # la abertura del frente crece hacia abajo
            fr = -math.pi / 2                 # el frente (-y)
            a0, a1 = fr + abre, fr + 2 * math.pi - abre
            for i in range(n + 1):
                a = a0 + (a1 - a0) * i / n
                plie = 0.05 * t * math.sin(11 * a + 2.1) + 0.03 * t * math.sin(5 * a)
                vs.append((rx * (1 + plie) * math.cos(a), ry * (1 + plie) * math.sin(a) - 0.01, z))
        m = n + 1
        for k in range(len(zs) - 1):
            for i in range(n):
                a = k * m + i
                cs.append((a, a + m, a + 1 + m, a + 1))
        self._r(bl.malla(self.n + "_gabardina", vs, cs, self.M_TELA, c, subdiv=1, grosor=0.008))
        # solapas: dos tiras que caen del cuello hacia el frente
        for s in (-1, 1):
            pts = [(s * 0.06, -0.12, 1.47), (s * 0.13, -0.17, 1.3), (s * 0.15, -0.17, 1.12)]
            self._r(bl.cable(self.n + "_solapa", pts, 0.018, self.M_TELA, c))
        # mangas sueltas hasta el codo (siguen la pose del brazo)
        for lado, s in (("I", 1), ("D", -1)):
            h = Vector((0.205 * s, 0, 1.42))
            d1 = Vector(self.pose["hombro_" + lado]).normalized()
            ex, ey = _frente(d1)
            sec = []
            for t, r in ((-0.05, 0.075), (0.3, 0.078), (0.7, 0.085), (1.05, 0.09)):
                sec.append((tuple(h + d1 * 0.3 * t), tuple(ex), tuple(ey), r, r, 2.0,
                            (lambda a, t=t: 0.08 * t * math.sin(6 * a))))
            vs, cs = bl.lofteo(sec, n=24, tapas=False)
            self._r(bl.malla(self.n + "_manga" + lado, vs, cs, self.M_TELA, self._col("brazo_" + lado), subdiv=1, grosor=0.006))

    def armar(self):
        self.tronco(); self.cabeza()
        self.brazo("I"); self.brazo("D")
        self.pierna("I"); self.pierna("D")
        if self.gab: self.gabardina()
        return self

    def colocar(self, escala, x=0.0, y=0.0, giro=0.0):
        bl.actualizar()
        M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Scale(escala, 4)
        for o in self.objs:
            if o.parent is None:
                o.matrix_world = M @ o.matrix_world
        bl.actualizar()
        return self
