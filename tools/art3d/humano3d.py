"""Personas para las escenas de la intro (científicos y el mensajero), vistas de cuerpo entero a media distancia.

El cuerpo sale de un esqueleto de puntos con el modificador Skin de Blender (una sola malla continua, sin uniones
despegadas) y Subdivision. Encima van capas de ropa, cada una un esqueleto un poco más grueso con su material:
pantalón, camisa, bata de laboratorio con faldón abierto, chaqueta y gorra del mensajero. La cara lleva ojos, cejas,
nariz y una boca que sonríe, para que a 8 píxeles de alto la cara se lea feliz.

Ejes: Z arriba, la persona mira hacia -Y. Alto ~1,75 m con los pies en z=0.

Uso:
    import humano3d as hu
    p = hu.Persona(col, piel=hu.PIELES[1], pelo=hu.PELOS[0], ropa="bata", alto=1.78)
    p.pose(brazo_d=hu.ARRIBA, brazo_i=hu.ARRIBA)
    p.armar(); p.colocar((x, y, 0), giro)
"""
import math
import numpy as np
import bpy
from mathutils import Vector, Matrix
import bl

PIELES = [(0.62, 0.42, 0.30), (0.45, 0.28, 0.18), (0.72, 0.52, 0.40), (0.30, 0.18, 0.11), (0.66, 0.47, 0.33)]
PELOS = [(0.05, 0.035, 0.025), (0.20, 0.12, 0.06), (0.42, 0.40, 0.38), (0.10, 0.07, 0.05), (0.55, 0.38, 0.18)]

# brazos: (dirección del brazo, dirección del antebrazo) en el marco de la persona (x a su izquierda en pantalla
# cuando mira a cámara es su derecha; aquí x>0 es su lado izquierdo). Vectores sin normalizar.
COLGADO = ((0.12, 0.02, -1), (0.05, -0.15, -1))
ARRIBA = ((0.45, -0.1, 1), (0.15, -0.05, 1))          # puño en alto
ADELANTE = ((0.15, -0.35, -1), (0.0, -1, 0.15))       # antebrazo al frente (tableta, caja de pizza)
BRINDIS = ((0.25, -0.2, -0.6), (-0.1, -0.35, 1))      # copa a la altura de la cara
APLAUSO = ((0.1, -0.35, -1), (-0.75, -0.65, 0.35))     # manos juntas frente al pecho
OREJA = ((0.25, -0.1, -0.7), (-0.35, -0.15, 1))       # celular en la oreja
SENALA = ((0.25, -1, 0.35), (0.15, -1, 0.3))          # señala adelante


def mat_ropa(nombre, color, escala=4.0, rough=0.85):
    """Tela limpia: el color varía un poco con ruido fino (arrugas) y tiene relieve suave."""
    m, n, l, b = bl.nodos(nombre)
    tc = n.new("ShaderNodeTexCoord")
    r = bl.ruido(n, 18.0 / escala * 4, 4, tc.outputs["Object"], l, 0.3)
    c = bl.rampa(n, tuple(x * 0.8 for x in color), color, 0.3, 0.7)
    l.new(r.outputs["Fac"], c.inputs["Fac"])
    l.new(c.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = 0.4
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.01
    l.new(r.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def _n(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


class Persona:
    def __init__(self, col, piel=PIELES[0], pelo=PELOS[0], ropa="bata", alto=1.76, ancho=1.0, peinado="corto",
                 lentes=False, nombre="p", camisa=(0.55, 0.62, 0.72), pantalon=(0.12, 0.13, 0.16), mujer=False):
        self.col, self.nombre, self.ropa, self.peinado, self.lentes, self.mujer = col, nombre, ropa, peinado, lentes, mujer
        self.k = alto / 1.76
        self.ancho = ancho
        self.m_piel = bl.mat_simple(nombre + "piel", piel, rough=0.55)
        self.m_piel.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = 0.15
        self.m_pelo = bl.mat_simple(nombre + "pelo", pelo, rough=0.6)
        self.m_camisa = mat_ropa(nombre + "camisa", camisa, 4.0)
        self.m_pant = mat_ropa(nombre + "pant", pantalon, 4.0)
        self.m_bata = mat_ropa(nombre + "bata", (0.86, 0.87, 0.85), 3.0)
        self.m_zapato = bl.mat_simple(nombre + "zap", (0.03, 0.025, 0.02), rough=0.35, coat=0.4)
        self.m_ojo = bl.mat_simple(nombre + "ojo", (0.01, 0.008, 0.006), rough=0.2)
        self.m_boca = bl.mat_simple(nombre + "boca", (0.22, 0.06, 0.05), rough=0.5)
        self.m_diente = bl.mat_simple(nombre + "diente", (0.85, 0.82, 0.76), rough=0.4)
        self.m_rojo = mat_ropa(nombre + "rojo", (0.55, 0.05, 0.03), 4.0)
        self.m_metal = bl.mat_simple(nombre + "metal", (0.6, 0.6, 0.62), rough=0.25, metal=1.0)
        self.objs = []
        self.extras = []        # (función que arma un objeto en la mano: recibe muñeca, dirección)
        self.brazo = {1: COLGADO, -1: COLGADO}
        self.cabeza_giro = (0.0, 0.0)      # (inclinación hacia atrás, giro a la izquierda) en radianes
        self.zancada = 0.0
        self.risa = 1.0
        self.cab_esc = 1.06      # cabeza un poco grande: a 8 píxeles la cara se lee mejor

    def pose(self, brazo_d=None, brazo_i=None, cabeza=None, zancada=None, risa=None):
        if brazo_d: self.brazo[-1] = brazo_d
        if brazo_i: self.brazo[1] = brazo_i
        if cabeza: self.cabeza_giro = cabeza
        if zancada is not None: self.zancada = zancada
        if risa is not None: self.risa = risa
        return self

    # ------------------------------------------------------------ esqueleto
    def _esqueleto(self):
        k, a = self.k, self.ancho
        J = {}
        J["pelvis"] = np.array([0, 0, 0.95]) * k
        J["cintura"] = np.array([0, 0.005, 1.08]) * k
        J["pecho"] = np.array([0, 0.0, 1.30]) * k
        J["cuello"] = np.array([0, 0.01, 1.47]) * k
        J["menton"] = np.array([0, -0.01, 1.53]) * k
        for s in (1, -1):
            z = self.zancada * s
            J[f"cadera{s}"] = np.array([0.095 * s * a, 0, 0.92]) * k
            J[f"rodilla{s}"] = np.array([0.1 * s * a, -0.04 - 0.12 * z, 0.50]) * k
            J[f"tobillo{s}"] = np.array([0.11 * s * a, 0.02 - 0.22 * z, 0.08]) * k
            J[f"punta{s}"] = np.array([0.12 * s * a, -0.15 - 0.22 * z, 0.035]) * k
            J[f"hombro{s}"] = np.array([0.185 * s * a, 0.01, 1.41]) * k
            b, f = self.brazo[s]
            b = _n((b[0] * s, b[1], b[2])); f = _n((f[0] * s, f[1], f[2]))
            J[f"codo{s}"] = J[f"hombro{s}"] + b * 0.30 * k
            J[f"muneca{s}"] = J[f"codo{s}"] + f * 0.26 * k
            J[f"mano{s}"] = J[f"muneca{s}"] + f * 0.085 * k
            J[f"dirmano{s}"] = f
        return J

    def _skin(self, nombre, puntos, aristas, radios, mat, subdiv=2):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in puntos], aristas, [])
        me.update()
        ob = bpy.data.objects.new(nombre, me); self.col.objects.link(ob)
        md = ob.modifiers.new("skin", "SKIN"); md.use_smooth_shade = True; md.branch_smoothing = 0.6
        for i, r in enumerate(radios):
            ob.data.skin_vertices[0].data[i].radius = r if isinstance(r, tuple) else (r, r)
        ob.data.skin_vertices[0].data[0].use_root = True
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = subdiv; md.render_levels = subdiv
        ob.data.materials.append(mat)
        self.objs.append(ob)
        return ob

    def _grafo(self, J, nodos, k_r, extra=0.0):
        """nodos: lista (nombre del punto, radio x, radio y) y las aristas salen de la lista de pares."""
        pts, rad, idx = [], [], {}
        for n, rx, ry in nodos:
            idx[n] = len(pts); pts.append(J[n]); rad.append(((rx + extra) * k_r, (ry + extra) * k_r))
        return pts, rad, idx

    def _capsula(self, nombre, a, b, r0, r1, mat):
        self.objs.append(bl.tubo(nombre, tuple(a), tuple(b), r0, mat, self.col, lados=20, r2=r1))
        self.objs.append(bl.esfera(nombre + "j", tuple(b), r1, mat, self.col, seg=20))

    def _tronco(self, nombre, J, extra, mat, z0=None, z1=None):
        """Tronco con secciones de superelipse: cadera, cintura, pecho, hombros, base del cuello."""
        k, a = self.k, self.ancho
        m = 0.88 if self.mujer else 1.0
        perfil = [(0.86, 0.15 * a, 0.105), (0.95, 0.152 * a, 0.108), (1.06, 0.13 * a * m, 0.095), (1.2, 0.15 * a, 0.105),
                  (1.33, 0.168 * a, 0.11), (1.41, 0.19 * a, 0.095), (1.46, 0.12 * a, 0.075), (1.49, 0.06, 0.055)]
        secs = []
        for z, rx, ry in perfil:
            if z0 is not None and z < z0: continue
            if z1 is not None and z > z1: continue
            c = np.array([0, 0.005, z * k])
            secs.append((tuple(c), (1, 0, 0), (0, 1, 0), (rx + extra) * k, (ry + extra) * k, 2.4, None))
        vs, cs = bl.lofteo(secs, n=32)
        ob = bl.malla(nombre, vs, cs, mat, self.col, subdiv=2)
        self.objs.append(ob)

    def _brazos(self, J, extra, mat, hasta="muneca", nombre="brazo"):
        k = self.k
        for s in (1, -1):
            h, c, w = J[f"hombro{s}"], J[f"codo{s}"], J[f"muneca{s}"]
            self.objs.append(bl.esfera(self.nombre + nombre + f"h{s}", tuple(h), (0.058 + extra) * k, mat, self.col, seg=20))
            self._capsula(self.nombre + nombre + f"b{s}", h, c, (0.054 + extra) * k, (0.043 + extra) * k, mat)
            fin = w if hasta == "muneca" else c + (w - c) * 0.6
            self._capsula(self.nombre + nombre + f"a{s}", c, fin, (0.043 + extra) * k, (0.035 + extra) * k, mat)

    def _piernas(self, J, extra, mat):
        k = self.k
        for s in (1, -1):
            ca, ro, to = J[f"cadera{s}"], J[f"rodilla{s}"], J[f"tobillo{s}"]
            self.objs.append(bl.esfera(self.nombre + f"cad{s}", tuple(ca), (0.095 + extra) * k, mat, self.col, seg=20))
            self._capsula(self.nombre + f"mus{s}", ca, ro, (0.092 + extra) * k, (0.06 + extra) * k, mat)
            self._capsula(self.nombre + f"pan{s}", ro, to, (0.058 + extra) * k, (0.045 + extra) * k, mat)

    def armar(self):
        J = self._esqueleto()
        k = self.k
        # piel a la vista: cuello y manos
        self.objs.append(bl.tubo(self.nombre + "cuello", tuple(J["pecho"] + np.array([0, 0, 0.12]) * k), tuple(J["menton"]),
                                 0.05 * k, self.m_piel, self.col, lados=16, r2=0.046 * k))
        for s in (1, -1):
            w, m, d = J[f"muneca{s}"], J[f"mano{s}"], J[f"dirmano{s}"]
            self._capsula(self.nombre + f"munec{s}", J[f"codo{s}"] + (w - J[f"codo{s}"]) * 0.5, w, 0.03 * k, 0.027 * k, self.m_piel)
            # mano: palma achatada y pulgar
            lado = _n(np.cross(d, (0, 0, 1)) if abs(d[2]) < 0.9 else np.cross(d, (1, 0, 0)))
            mn = bl.esfera(self.nombre + f"palma{s}", tuple(m), 1.0, self.m_piel, self.col, esc=(0.045 * k, 0.045 * k, 0.045 * k), seg=16)
            R = Matrix(((*lado,), (*np.cross(d, lado),), (*d,))).transposed()
            mn.matrix_world = Matrix.Translation(Vector(m)) @ R.to_4x4() @ Matrix.Diagonal((0.042 * k, 0.02 * k, 0.05 * k, 1))
            self.objs.append(mn)
        # zapatos
        for s in (1, -1):
            t, p = J[f"tobillo{s}"], J[f"punta{s}"]
            self._capsula(self.nombre + f"zap{s}", t + np.array([0, 0.0, -0.035]) * k, p + np.array([0, -0.03, 0.0]) * k,
                          0.05 * k, 0.04 * k, self.m_zapato)
        # pantalón (o falda corta de tubo si fuera necesario)
        self._tronco(self.nombre + "cadera", J, 0.006, self.m_pant, z1=1.07)
        self._piernas(J, 0.0, self.m_pant)
        if self.ropa == "bata":
            self._tronco(self.nombre + "camisa", J, 0.008, self.m_camisa, z0=1.0)
            self._tronco(self.nombre + "batat", J, 0.022, self.m_bata, z0=1.0)
            self._pechera(J)
            self._brazos(J, 0.012, self.m_bata)
            self._faldon(J)
            self._solapas(J)
        elif self.ropa == "chaqueta":
            self._tronco(self.nombre + "chaq", J, 0.024, self.m_rojo, z0=0.92)
            self._brazos(J, 0.014, self.m_rojo)
            self._franja(J)
        else:
            self._tronco(self.nombre + "camisa", J, 0.01, self.m_camisa, z0=1.0)
            self._brazos(J, 0.006, self.m_camisa)
        self._cabeza(J)
        for f in self.extras:
            f(self, J)
        return self

    def _faldon(self, J):
        """La bata cae desde la cintura hasta la rodilla, abierta adelante (se ve el pantalón)."""
        k, a = self.k, self.ancho
        z0, z1 = J["cintura"][2] + 0.02 * k, 0.48 * k
        secs = []
        for i in range(6):
            t = i / 5
            z = z0 + (z1 - z0) * t
            rx = (0.17 + 0.07 * t) * a * k
            ry = (0.125 + 0.03 * t) * k
            secs.append(((0, 0.0, z), (1, 0, 0), (0, 1, 0), rx, ry, 2.3, None))
        # arco abierto adelante (la persona mira a -Y: el frente es el ángulo -pi/2)
        vs, cs = bl.cascara(secs, -math.pi / 2 + 0.32, 3 * math.pi / 2 - 0.32, n=28)
        ob = bl.malla(self.nombre + "faldon", vs, cs, self.m_bata, self.col, subdiv=1, grosor=0.012, bisel=0.003)
        self.objs.append(ob)

    def _pechera(self, J):
        """Abertura de la bata en V: se ve la camisa y la corbata."""
        k, a = self.k, self.ancho
        corb = mat_ropa(self.nombre + "corb", (0.08, 0.1, 0.22) if not self.mujer else (0.3, 0.05, 0.08), 3.0, 0.5)
        n = 8
        vs, cs = [], []
        for i in range(n + 1):
            t = i / n
            z = (1.47 - 0.42 * t) * k
            w = (0.06 * (1 - t) + 0.012) * k
            y = -(0.11 - 0.02 * t + 0.023) * k - 0.002
            vs += [(-w, y, z), (w, y, z)]
        for i in range(n):
            cs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        self.objs.append(bl.malla(self.nombre + "pechera", vs, cs, self.m_camisa, self.col, subdiv=0, suave=False))
        if not self.mujer:
            self._capsula(self.nombre + "corbata", np.array([0, -0.136, 1.44]) * k, np.array([0, -0.128, 1.12]) * k,
                          0.014 * k, 0.02 * k, corb)

    def _solapas(self, J):
        k = self.k
        for s in (1, -1):
            a = J["cuello"] + np.array([0.045 * s, -0.07, -0.03]) * k
            b = J["cintura"] + np.array([0.06 * s, -0.12, 0.05]) * k
            self.objs.append(bl.tubo(self.nombre + f"sol{s}", tuple(a), tuple(b), 0.018 * k, self.m_bata, self.col, lados=8))

    def _franja(self, J):
        """Franja reflectiva en la chaqueta del mensajero."""
        k = self.k
        m = bl.mat_simple(self.nombre + "refl", (0.8, 0.8, 0.7), rough=0.2, emis=(0.9, 0.9, 0.7), fuerza=0.3)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.19 * k * self.ancho, minor_radius=0.012 * k, major_segments=48)
        o = bpy.context.active_object
        o.location = tuple(J["cintura"] + np.array([0, 0, 0.1]) * k); o.scale = (1, 0.72, 1)
        o.data.materials.append(m)
        for cc in o.users_collection: cc.objects.unlink(o)
        self.col.objects.link(o); self.objs.append(o)

    def _cabeza(self, J):
        k = self.k * self.cab_esc
        inc, gir = self.cabeza_giro
        C = J["menton"] + np.array([0, 0.0, 0.11]) * k      # centro de la cabeza
        # marco de la cara: adelante -Y girado
        fr = np.array([math.sin(gir), -math.cos(gir) * math.cos(inc), math.sin(inc)])
        der = np.array([math.cos(gir), math.sin(gir), 0.0])
        arr = np.cross(der, fr) * -1
        arr = _n(arr) if arr[2] > 0 else -_n(arr)

        def P(x, y, z):   # x a la derecha de pantalla de la cara, y adelante, z arriba
            return C + (der * x + fr * y + arr * z) * k
        R = Matrix(((der[0], fr[0] * -1, arr[0]), (der[1], fr[1] * -1, arr[1]), (der[2], fr[2] * -1, arr[2])))
        rot = R.to_euler()
        rx, ry, rz = (0.082, 0.098, 0.115) if not self.mujer else (0.078, 0.094, 0.112)
        cab = bl.esfera(self.nombre + "cab", tuple(C), 1.0, self.m_piel, self.col, esc=(rx * k, ry * k, rz * k), rot=rot)
        self.objs.append(cab)
        # mandíbula un poco angosta abajo: una esfera más chica adelante
        self.objs.append(bl.esfera(self.nombre + "mand", tuple(P(0, 0.025, -0.06)), 1.0, self.m_piel, self.col,
                                   esc=(0.062 * k, 0.07 * k, 0.06 * k), rot=rot, seg=24))
        # nariz y orejas
        self.objs.append(bl.esfera(self.nombre + "nariz", tuple(P(0, 0.095, -0.005)), 1.0, self.m_piel, self.col,
                                   esc=(0.014 * k, 0.02 * k, 0.026 * k), rot=rot, seg=16))
        for s in (1, -1):
            self.objs.append(bl.esfera(self.nombre + f"oreja{s}", tuple(P(0.08 * s, 0.0, 0.0)), 1.0, self.m_piel,
                                       self.col, esc=(0.012 * k, 0.022 * k, 0.03 * k), rot=rot, seg=12))
            # ojos (cerrados de alegría si la risa es fuerte: un arco)
            self.objs.append(bl.esfera(self.nombre + f"ojo{s}", tuple(P(0.03 * s, 0.085, 0.022)), 1.0, self.m_ojo,
                                       self.col, esc=(0.011 * k, 0.006 * k, 0.008 * k * (0.6 if self.risa > 0.8 else 1)),
                                       rot=rot, seg=12))
            # cejas levantadas
            self.objs.append(bl.tubo(self.nombre + f"ceja{s}", tuple(P(0.012 * s, 0.09, 0.05)), tuple(P(0.05 * s, 0.078, 0.046)),
                                     0.0055 * k, self.m_pelo, self.col, lados=6))
        # boca: sonrisa abierta (arco oscuro con dientes arriba)
        n = 9
        ancho, cae = 0.03 * (0.8 + 0.4 * self.risa), 0.014 * self.risa
        pts = [P(ancho * (2 * i / (n - 1) - 1), 0.083 - 0.01 * abs(2 * i / (n - 1) - 1),
                 -0.045 - cae * (1 - (2 * i / (n - 1) - 1) ** 2)) for i in range(n)]
        self.objs.append(bl.cable(self.nombre + "boca", [tuple(p) for p in pts], 0.0085 * k * (0.7 + 0.5 * self.risa),
                                  self.m_boca, self.col, lados=8))
        if self.risa > 0.5:
            pts2 = [P(ancho * 0.8 * (2 * i / (n - 1) - 1), 0.09, -0.043) for i in range(n)]
            self.objs.append(bl.cable(self.nombre + "dientes", [tuple(p) for p in pts2], 0.004 * k, self.m_diente, self.col, lados=6))
        # pelo
        if self.peinado != "calvo":
            alto_pelo = {"corto": 0.02, "largo": 0.03, "moño": 0.025, "gorra": 0.0, "canoso": 0.012}[self.peinado]
            pel = bl.esfera(self.nombre + "pelo", tuple(P(0, -0.012, 0.022 + alto_pelo * 0.5)), 1.0, self.m_pelo, self.col,
                            esc=((rx + 0.01) * k, (ry + 0.006) * k, (rz + alto_pelo) * k), rot=rot)
            # corte: que no tape la cara (plano de corte con un booleano barato: escalar hacia atrás)
            bpy.context.view_layer.objects.active = pel
            mdf = pel.modifiers.new("corte", "BOOLEAN")
            cut = bl.caja(self.nombre + "corte", tuple(P(0, 0.11, -0.03)), (0.3 * k, 0.12 * k, 0.17 * k), self.m_pelo, self.col, rot=rot)
            cut.hide_render = True; cut.hide_viewport = True
            mdf.object = cut; mdf.operation = "DIFFERENCE"
            if self.peinado in ("corto", "canoso", "moño"):
                m2 = pel.modifiers.new("corte2", "BOOLEAN")
                c2 = bl.caja(self.nombre + "corte2", tuple(P(0, 0.06, -0.12)), (0.3 * k, 0.2 * k, 0.2 * k), self.m_pelo, self.col, rot=rot)
                c2.hide_render = True; c2.hide_viewport = True
                m2.object = c2; m2.operation = "DIFFERENCE"
            self.objs.append(pel)
            if self.peinado == "largo":
                self.objs.append(bl.esfera(self.nombre + "melena", tuple(P(0, -0.05, -0.08)), 1.0, self.m_pelo, self.col,
                                           esc=(0.1 * k, 0.07 * k, 0.13 * k), rot=rot))
            if self.peinado == "moño":
                self.objs.append(bl.esfera(self.nombre + "mono", tuple(P(0, -0.08, 0.08)), 0.045 * k, self.m_pelo, self.col))
        if self.peinado == "gorra":
            self.objs.append(bl.esfera(self.nombre + "gorra", tuple(P(0, -0.005, 0.035)), 1.0, self.m_rojo, self.col,
                                       esc=((rx + 0.012) * k, (ry + 0.012) * k, (rz * 0.85) * k), rot=rot))
            self.objs.append(bl.caja(self.nombre + "visera", tuple(P(0, 0.12, 0.035)), (0.13 * k, 0.09 * k, 0.012 * k),
                                     self.m_rojo, self.col, rot=rot, bisel=0.005))
        if self.lentes:
            for s in (1, -1):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.019 * k, minor_radius=0.0035 * k, major_segments=24, minor_segments=6)
                o = bpy.context.active_object
                o.matrix_world = Matrix.LocRotScale(Vector(tuple(P(0.032 * s, 0.098, 0.02))), rot, Vector((1, 1, 1))) @ Matrix.Rotation(math.pi / 2, 4, "X")
                o.data.materials.append(self.m_ojo)
                for cc in o.users_collection: cc.objects.unlink(o)
                self.col.objects.link(o); self.objs.append(o)

    # ------------------------------------------------------------ colocar
    def colocar(self, loc, giro=0.0):
        """giro: radianes alrededor de Z (0 = mira a -Y)."""
        bl.actualizar()
        M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(giro, 4, "Z")
        for o in self.objs:
            o.matrix_world = M @ o.matrix_world
        bl.actualizar()
        return self


# ------------------------------------------------------------ cosas en la mano
def en_mano(lado, hacer):
    def f(p, J):
        hacer(p, J[f"mano{lado}"], J[f"dirmano{lado}"])
    return f


def copa(p, c, d):
    vidrio = bl.mat_simple(p.nombre + "copa", (0.9, 0.9, 0.85), rough=0.05, trans=0.9)
    vino = bl.mat_simple(p.nombre + "champan", (0.9, 0.7, 0.25), rough=0.1, trans=0.6)
    k = p.k
    base = np.asarray(c) + np.array([0, 0, 0.02]) * k
    p.objs.append(bl.tubo(p.nombre + "pie", tuple(base), tuple(base + np.array([0, 0, 0.08]) * k), 0.004 * k, vidrio, p.col, lados=8))
    p.objs.append(bl.tubo(p.nombre + "caliz", tuple(base + np.array([0, 0, 0.08]) * k), tuple(base + np.array([0, 0, 0.15]) * k),
                          0.012 * k, vino, p.col, lados=12, r2=0.028 * k))


def tableta(p, c, d):
    pant = bl.mat_simple(p.nombre + "pant_t", (0.05, 0.2, 0.3), emis=(0.3, 0.8, 1.0), fuerza=3.0)
    k = p.k
    q = np.asarray(c) + np.array([0, 0.0, 0.04]) * k
    rot = (math.radians(-55), 0, 0)
    p.objs.append(bl.caja(p.nombre + "tab", tuple(q), (0.2 * k, 0.012 * k, 0.15 * k), p.m_ojo, p.col, rot=rot, bisel=0.004))
    p.objs.append(bl.caja(p.nombre + "tabp", tuple(q + np.array([0, 0.007, 0.004]) * k), (0.18 * k, 0.004 * k, 0.13 * k),
                          pant, p.col, rot=rot))


def pizza(p, c, d):
    carton = mat_ropa(p.nombre + "carton", (0.55, 0.42, 0.26), 6.0, 0.7)
    k = p.k
    q = np.asarray(c) + np.array([0, -0.12, 0.06]) * k
    q[0] *= 0.25
    inc = math.radians(-28)          # la tapa se inclina hacia adelante: se ve la caja y su logo
    p.objs.append(bl.caja(p.nombre + "pizza", tuple(q), (0.42 * k, 0.42 * k, 0.05 * k), carton, p.col, rot=(inc, 0, 0), bisel=0.004))
    roja = bl.mat_simple(p.nombre + "logo", (0.65, 0.06, 0.03), rough=0.5)
    arriba = np.array([0, -math.sin(inc), math.cos(inc)])
    p.objs.append(bl.esfera(p.nombre + "logo", tuple(q + arriba * 0.026 * k), 1.0, roja, p.col,
                            esc=(0.1 * k, 0.1 * k, 0.002 * k), rot=(inc, 0, 0)))


def celular(p, c, d):
    pant = bl.mat_simple(p.nombre + "cel", (0.1, 0.25, 0.3), emis=(0.5, 0.9, 1.0), fuerza=4.0)
    k = p.k
    q = np.asarray(c) + np.array([0, 0, 0.02]) * k
    p.objs.append(bl.caja(p.nombre + "celu", tuple(q), (0.04 * k, 0.012 * k, 0.08 * k), pant, p.col, bisel=0.003))
