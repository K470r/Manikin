#!/usr/bin/env python3
"""Hoja de poses y ataques del jefe del centro comercial, para que Edwin la apruebe antes de programar la pelea.

Cada cuadro sigue las reglas de la consola: el cuerpo es un plano (solo se desplaza, y se inclina línea por línea), los
antebrazos son sprites que giran desde el codo, y todo sale en las paletas de la imagen aprobada el 17 dic.

    PRES_AF=480 PAL_A1="000 112 334 222 777 223 611 233 772 333 362 344 444 555 666" EXPORTAR=/tmp/centro.npz \\
        python3 tools/jefes/jefe_planos.py centro art/edwin/centro_atrio.png art/edwin/centro_androide.png /tmp/x.png
    python3 tools/jefes/centro_poses.py /tmp/centro.npz docs/img/jefe_centro_poses.png"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(R, "tools", "art")]
import jefe_planos as JP                       # noqa: E402
from estrella2_fija import sera, sera3d        # noqa: E402

W, H, SUELO = 320, 224, 212
ESC = 0.25
NEGRO, ROJO, BLANCO, ROSA, VINO, OSCURO, GRIS, CLARO, CIAN, SANGRE = 1, 7, 11, 12, 14, 10, 13, 6, 9, 14
CODO = {"izq": (555, 413), "der": (988, 300)}      # en el dibujo de Edwin


class Jefe:
    def __init__(self, ruta):
        z = np.load(ruta)
        self.P = np.zeros((64, 3)); self.P[1:16], self.P[17:32], self.P[49:64] = z["p0"], z["pj"], z["p3"]
        self.pj = z["pj"]; self.atrio, self.cuerpo = z["i_af"], (z["i_b"] % 16).astype(int)
        self.dib = np.asarray(Image.open(os.path.join(R, "art/edwin/centro_androide.png")).convert("RGB")).astype(float) / 255
        a = self.dib.max(-1) > 0.045; self.a = JP.erosionar(JP.dilatar(a, 2), 2)
        ys, xs = np.nonzero(self.a); self.x0, self.y0 = xs.min(), ys.min()
        self.brazos = {}
        for k in CODO:
            m = JP.poligono(self.a.shape, JP.JEFES["centro"]["sprites"][f"brazo_{k}"]) & self.a
            m = max(JP.componentes(m), key=len); q = np.zeros(self.a.shape, bool); q[tuple(np.array(m).T)] = True
            self.brazos[k] = Image.fromarray((np.dstack([self.dib, q]) * 255).astype(np.uint8), "RGBA")

    def pan(self, p): return (p[0] - self.x0) * ESC + 112, (p[1] - self.y0) * ESC + 18

    def indice(self, rgb):                      # el color más cercano de la paleta del jefe
        return ((rgb[..., None, :] - self.pj) ** 2).sum(-1).argmin(-1) + 1

    def brazo(self, k, ang):
        """El antebrazo girado `ang` grados desde el codo: (índices, codo dentro del recorte)."""
        cx, cy = CODO[k]; L = 420
        im = Image.new("RGBA", (2 * L, 2 * L)); im.paste(self.brazos[k], (L - cx, L - cy))
        q = np.asarray(im.rotate(ang, Image.BICUBIC)).astype(float) / 255
        n = int(2 * L * ESC); a = q[..., 3:]
        f = lambda c: np.asarray(Image.fromarray((c * 255).astype(np.uint8)).resize((n, n), Image.BOX)).astype(float) / 255
        al = f(a[..., 0]); rgb = f(q[..., :3] * a) / np.maximum(al, 1e-3)[..., None]
        m = al > 0.5; rgb = JP.nitidez(np.clip(rgb, 0, 1), 0.7)
        o = np.where(m, self.indice(rgb), 0); borde = JP.dilatar(m, 1) & ~m
        o[borde] = NEGRO
        return o, n // 2


class Cuadro:
    def __init__(self, j, dx=0, dy=0, inclina=0, luz=1.0, tinte=None):
        self.j = j; self.dx, self.dy, self.inc = dx, dy, inclina
        self.im = j.P[j.atrio] * luz
        if tinte is not None: self.im = self.im * np.array(tinte)
        self.im = np.round(self.im * 7) / 7

    def corre(self, y): return int(round(self.dx + self.inc * max(0, SUELO - y) / SUELO))

    def cuerpo(self, idx=None, blanco=False, desde=0):
        c = self.j.cuerpo if idx is None else idx
        for y in range(H):
            f = y - self.dy
            if not 0 <= f < H or y < desde: continue
            l = np.roll(c[f], self.corre(y)); m = l > 0
            if self.corre(y) > 0: m[:self.corre(y)] = False
            elif self.corre(y) < 0: m[self.corre(y):] = False
            self.im[y][m] = 1.0 if blanco else self.j.pj[l[m] - 1]
        return self

    def pega(self, idx, x, y, blanco=False):
        for f in range(idx.shape[0]):
            for c in np.nonzero(idx[f])[0]:
                if 0 <= y + f < H and 0 <= x + c < W: self.im[y + f, x + c] = 1.0 if blanco else self.j.pj[idx[f, c] - 1]

    def codo(self, k):
        x, y = self.j.pan(CODO[k]); y = int(round(y)) + self.dy
        return int(round(x)) + self.corre(y), y

    def brazo(self, k, ang=0, blanco=False):
        o, c = self.j.brazo(k, ang); x, y = self.codo(k); self.pega(o, x - c, y - c, blanco); return self

    def estirado(self, k, ang, dx, dy):
        """El antebrazo sale disparado y queda unido al codo por sus cables y un pistón (sprites chicos)."""
        x, y = self.codo(k)
        def f(d):
            d.line([(x, y), (x + dx, y + dy)], fill=NEGRO, width=9); d.line([(x, y), (x + dx, y + dy)], fill=GRIS, width=6); d.line([(x - 1, y), (x + dx - 1, y + dy)], fill=CLARO, width=2)
            for s, col in ((-7, VINO), (6, ROJO), (9, 3)):
                p = [(x + dx * u + s * np.sin(u * 3.14) + s * 0.3, y + dy * u) for u in np.linspace(0, 1, 9)]; d.line(p, fill=NEGRO, width=3); d.line(p, fill=col, width=1)
        self.pinta(f); o, c = self.j.brazo(k, ang); self.pega(o, x + dx - c, y + dy - c); return self

    def punta(self, k, ang, d):                 # un punto del antebrazo girado, para apoyar lo que lleva en la mano
        import math
        x, y = self.codo(k); vx, vy = d; t = math.radians(ang)
        return int(x + vx * math.cos(t) + vy * math.sin(t)), int(y - vx * math.sin(t) + vy * math.cos(t))

    def sera(self, x, suelo=SUELO, ang=None, pose=None):
        p = pose if pose is not None else sera.apunta(ang)(0) if ang is not None else sera.quieto(0)
        s = sera3d.dibujar(p); pal = np.array(sera.PAL_A, float) / 255; y = suelo - s.shape[0] + 2
        for f, c in zip(*np.nonzero(s)):
            if 0 <= y + f < H and 0 <= x + c < W: self.im[y + f, x + c] = pal[s[f, c]]
        return self

    def pinta(self, f):                         # dibujo suelto en índices del jefe, a un píxel, sin suavizar
        im = Image.new("L", (W, H)); f(ImageDraw.Draw(im)); a = np.asarray(im); m = a > 0
        self.im[m] = self.j.pj[a[m] - 1]; return self

    def chispas(self, x, y, n, r, semilla, col=(BLANCO, CIAN, ROSA)):
        g = np.random.default_rng(semilla)
        def f(d):
            for _ in range(n):
                t = g.uniform(0, 6.28); b = g.uniform(0.25, 1) * r; q = b + g.uniform(2, 5)
                d.line([(x + b * np.cos(t), y + b * np.sin(t)), (x + q * np.cos(t), y + q * np.sin(t))], fill=int(g.choice(col)))
        return self.pinta(f)

    def estallido(self, x, y, r, semilla=0):
        g = np.random.default_rng(semilla)
        def f(d):
            for col, k, n in ((OSCURO, 1.0, 9), (VINO, 0.85, 8), (ROJO, 0.65, 7), (ROSA, 0.42, 5), (BLANCO, 0.24, 3)):
                for _ in range(n):
                    t = g.uniform(0, 6.28); q = g.uniform(0, 0.45) * r * k; s = r * k * g.uniform(0.35, 0.6)
                    d.ellipse([x + q * np.cos(t) - s, y + q * np.sin(t) - s, x + q * np.cos(t) + s, y + q * np.sin(t) + s], fill=col)
        return self.pinta(f)

    def polvo(self, x, y, w, h, semilla=1):
        g = np.random.default_rng(semilla)
        def f(d):
            for col, n, a, b in ((GRIS, 5, 1.5, 3), (OSCURO, 5, 1, 2), (4, 7, 0.6, 1.6), (CLARO, 5, 0.5, 1)):
                for _ in range(int(n * (0.5 + w / 50))):       # escombros con canto, no bolas
                    q = g.uniform(-1, 1); yy = y - g.uniform(0, 1) ** 1.6 * h * (1 - q * q); s = [g.uniform(a, b) for _ in range(4)]; xx = x + q * w / 2
                    d.polygon([(xx - s[0], yy), (xx, yy - s[1]), (xx + s[2], yy), (xx, yy + s[3])], fill=col)
            for _ in range(int(w * h / 9)):
                q = g.uniform(-1, 1); d.point([(x + q * w / 2, y - g.uniform(0, 1.25) * h * (1 - q * q))], fill=int(g.choice((GRIS, 4, CLARO))))
        return self.pinta(f)

    def rayo(self, x, y, x2, y2, ancho):
        def f(d):
            for col, a in ((OSCURO, ancho + 4), (ROJO, ancho + 1), (ROSA, max(1, ancho - 2)), (BLANCO, max(1, ancho - 4))):
                if ancho > 2 or col == ROJO: d.line([(x, y), (x2, y2)], fill=col, width=int(a) if ancho > 2 else 1)
        return self.pinta(f)

    def tele(self, x, y, giro=0):
        import math
        def f(d):
            r = lambda pts: [(x + a * math.cos(giro) - b * math.sin(giro), y + a * math.sin(giro) + b * math.cos(giro)) for a, b in pts]
            d.polygon(r([(-15, -12), (15, -12), (15, 12), (-15, 12)]), fill=NEGRO); d.polygon(r([(-14, -11), (14, -11), (14, 11), (-14, 11)]), fill=CLARO)
            d.polygon(r([(-14, 8), (14, 8), (14, 11), (-14, 11)]), fill=GRIS); d.polygon(r([(10, -11), (14, -11), (14, 11), (10, 11)]), fill=GRIS)
            d.polygon(r([(-11, -8), (8, -8), (8, 6), (-11, 6)]), fill=NEGRO); d.polygon(r([(-9, -6), (6, -6), (6, 4), (-9, 4)]), fill=VINO)
            for k in range(3): d.line(r([(-8, -4 + 3 * k), (5, -4 + 3 * k)]), fill=ROJO if k != 1 else ROSA)
        return self.pinta(f)

    def visor(self, k):                         # el brillo del visor: 0 apagado, 2 a punto de disparar
        x, y = self.pan_visor()
        def f(d):
            if k == 0: return
            for a, b, col in ((11, 2, ROJO), (8, 1, ROSA)) if k == 1 else ((15, 4, VINO), (13, 3, ROJO), (10, 2, ROSA), (7, 1, BLANCO)):
                d.ellipse([x - a, y - b, x + a, y + b], fill=col)
        return self.pinta(f)

    def pan_visor(self):
        x, y = self.j.pan((568, 156)); y = int(y) + self.dy; return int(x) + self.corre(y), y


def variantes(j):
    """El cuerpo dañado: son los mismos tiles del plano, con unos cuantos cambiados."""
    def tam(pts): return [j.pan(p) for p in pts]
    cab = Image.new("L", (W, H)); ImageDraw.Draw(cab).polygon(tam([(505, 40), (600, 40), (662, 85), (668, 160), (650, 196), (615, 222), (560, 240), (505, 215)]), fill=1)
    cab = np.asarray(cab) > 0; cabeza = np.where(cab, j.cuerpo, 0)
    sin = np.where(cab, 0, j.cuerpo).copy(); im = Image.fromarray(sin.astype(np.uint8)); d = ImageDraw.Draw(im); g = np.random.default_rng(5)
    base = j.pan((612, 232))                                   # el cuello: anillo roto y cables que chispean
    d.ellipse([base[0] - 12, base[1] - 4, base[0] + 12, base[1] + 7], fill=NEGRO); d.ellipse([base[0] - 10, base[1] - 3, base[0] + 10, base[1] + 5], fill=GRIS)
    d.ellipse([base[0] - 7, base[1] - 2, base[0] + 7, base[1] + 3], fill=OSCURO)
    for k in range(9):
        x, y = base[0] - 7 + k * 1.8, base[1] + 1; pts = [(x, y)]; v = (k - 4) * 0.5
        for _ in range(int(g.integers(3, 6))): x += v + g.uniform(-1, 1); y -= g.uniform(2, 4); pts.append((x, y))
        d.line(pts, fill=(VINO, NEGRO, ROJO, 4)[k % 4], width=2 if k % 2 else 1); d.point([pts[-1]], fill=BLANCO)
    c = j.pan((724, 284))                                      # el televisor del pecho reventado: detrás está el núcleo
    d.polygon(tam([(680, 268), (760, 240), (778, 300), (704, 326)]), fill=NEGRO)
    for r, col in ((11, OSCURO), (9, VINO), (7, ROJO), (4.5, ROSA), (2.6, BLANCO)): d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col)
    for t in np.arange(0, 6.28, 0.7): d.line([(c[0] + 8 * np.cos(t), c[1] + 8 * np.sin(t)), (c[0] + 16 * np.cos(t + 0.3), c[1] + 15 * np.sin(t + 0.3))], fill=VINO)
    return np.asarray(im).astype(int), cabeza


def cuadros(j):
    C = lambda **k: Cuadro(j, **k)
    sin_cab, cabeza = variantes(j); q = []
    def pon(t, s, c): q.append((t, s, c.im))
    ys, xs = np.nonzero(cabeza); cab = cabeza[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    muñon = lambda c, k, n: c.chispas(*c.codo(k), 12, 13, n)
    # ---- se arma
    c = C(luz=0.55, tinte=(1, 0.8, 0.9)); m = np.asarray(Image.open(os.path.join(R, "res/sprite/en_maniqui.png")))[:64, :64] % 16
    pal = np.asarray(Image.open(os.path.join(R, "res/sprite/en_maniqui.png")).getpalette()).reshape(-1, 3) / 255
    for f, x in zip(*np.nonzero(m)): c.im[SUELO - 62 + f, 190 + x] = pal[m[f, x]]
    c.pinta(lambda d: [d.line([(222 + a, SUELO - 60), (222 + a * 3, 0)], fill=VINO) for a in (-6, -2, 3, 7)]); c.tele(262, SUELO - 12, 0.1); c.tele(150, SUELO - 11, -0.2)
    pon("1. La posesión", "Se va la luz. Cables rojos bajan sobre el maniquí estrella de la vitrina.", c.sera(20))
    c = C(luz=0.7, tinte=(1, 0.86, 0.92)).cuerpo(desde=108)
    c.pinta(lambda d: [d.rectangle([116, 107, 306, 109], fill=ROJO), d.line([(116, 108), (306, 108)], fill=BLANCO)]); c.tele(150, 62, 0.5); c.tele(262, 46, -0.7)
    o, n = j.brazo("der", 70); c.pega(o, 214 - n, 84 - n); c.chispas(210, 108, 30, 80, 3)
    pon("2. Se arma", "Una línea roja sube y va dejando el cuerpo. Las piezas llegan volando.", c.sera(20))
    c = C(dy=-3).cuerpo().brazo("izq", -38).brazo("der", 42).visor(2)
    pon("3. Despierta", "Se enciende el visor, ruge y tiembla la pantalla. Empieza la pelea.", c.sera(20))
    # ---- ataques
    c = C().cuerpo().brazo("izq").brazo("der"); pon("4. En guardia", "Respira y se balancea. Los brazos se mueven desde el codo, sin separarse.", c.sera(22, ang=135))
    c = C(dy=1, inclina=6).cuerpo().brazo("izq", -8).brazo("der", 6).visor(2); x, y = c.pan_visor(); c.rayo(x - 12, y, 16, SUELO, 1); c.chispas(x - 6, y, 16, 20, 8, (ROJO, ROSA))
    pon("5. Rayo del visor: aviso", "El visor carga y una línea fina marca dónde va a caer. Hay tiempo de moverse.", c.sera(62))
    c = C(dy=-1, inclina=-6).cuerpo().brazo("izq", -12).brazo("der", 10).visor(2); x, y = c.pan_visor(); c.rayo(x - 12, y, 92, SUELO, 8); c.estallido(92, SUELO - 2, 12, 4)
    pon("6. Rayo del visor", "Barre el piso desde la pared hacia él. Se salta por encima del rayo.", c.sera(20, suelo=SUELO - 40, pose=sera.sube(0)))
    c = C(dy=-3, inclina=10).cuerpo().brazo("izq", -118).brazo("der", 8).visor(1)
    pon("7. Puñetazo: aviso", "Levanta el brazo izquierdo y se echa hacia atrás.", c.sera(48, ang=135))
    c = C(dy=4, dx=-10, inclina=-16).cuerpo().estirado("izq", 14, -22, 34).brazo("der", -10).visor(1); x, y = c.codo("izq"); c.polvo(x - 44, SUELO, 64, 30, 2); c.polvo(38, SUELO, 40, 30, 7); c.polvo(38, SUELO, 24, 34, 8)
    pon("8. Puñetazo", "El antebrazo sale disparado, sujeto por sus cables, y levanta una onda de escombros.", c.sera(24, suelo=SUELO - 44, pose=sera.sube(0)))
    c = C(dy=-2, inclina=8).cuerpo().brazo("izq", 6).visor(1); x, y = c.punta("der", -128, (0, 78)); c.tele(x - 2, y + 2, 0.3); c.brazo("der", -128)
    pon("9. Lanza un televisor: aviso", "Con el brazo derecho arranca un televisor de su espalda.", c.sera(48, ang=135))
    c = C(dy=2, inclina=-14).cuerpo().brazo("izq", -6).brazo("der", -52).visor(1); c.tele(96, 92, -0.6); c.pinta(lambda d: [d.line([(114 + 6 * k, 78 - 5 * k + a), (128 + 6 * k, 68 - 5 * k + a)], fill=CLARO) for k, a in ((0, 0), (1, 9), (2, -7))])
    pon("10. Lanza un televisor", "Vuela en arco hacia SERA. Se puede romper a disparos: a veces deja energía.", c.sera(26, ang=135))
    # ---- daño
    c = C(dx=4).cuerpo(blanco=True).brazo("izq", 0, True).brazo("der", 0, True); x, y = c.pan_visor(); c.estallido(x - 14, y, 9, 1)
    pon("11. Le duele", "Los puntos débiles son el visor, los codos y, al final, el núcleo. Parpadea en blanco.", c.sera(22, ang=135))
    c = C(inclina=-8).cuerpo().brazo("der", 6).visor(1); muñon(c, "izq", 4); o, n = j.brazo("izq", -52); c.pega(o, 142 - n, SUELO - 9 - n); c.polvo(100, SUELO, 84, 12, 4)
    pon("12. Pierde el brazo izquierdo", "Se suelta desde el codo y cae. Ya no da puñetazos.", c.sera(12, ang=135))
    c = C(inclina=6).cuerpo().visor(2); muñon(c, "izq", 5); muñon(c, "der", 6); o, n = j.brazo("der", -88); c.pega(o, 262 - n, SUELO - 12 - n); c.polvo(226, SUELO, 90, 12, 9)
    pon("13. Pierde el derecho", "Ya no lanza nada: el rayo del visor sale más seguido y más rápido.", c.sera(22, ang=135))
    c = C(dy=2, inclina=-10).cuerpo(sin_cab); muñon(c, "izq", 7); muñon(c, "der", 8); c.pega(np.rot90(cab, 1), 104, SUELO - cab.shape[1] + 2); bx, by = j.pan((612, 200)); c.chispas(bx + c.corre(int(by)), by, 18, 18, 11)
    nx, ny = j.pan((724, 284)); nx += c.corre(int(ny)); ny += 2
    for k in range(7):
        t = 2.3 + k * 0.36; r = 62 + 4 * (k % 2); c.pinta(lambda d: [d.ellipse([nx + r * np.cos(t) - s, ny + r * np.sin(t) - s, nx + r * np.cos(t) + s, ny + r * np.sin(t) + s], fill=col) for s, col in ((5, OSCURO), (4, ROJO), (2, BLANCO))])
    pon("14. Sin cabeza: el núcleo", "Revienta el televisor del pecho y queda el núcleo. Dispara a ciegas en abanico.", c.sera(22, ang=135))
    # ---- cae
    c = C(dy=26, inclina=-46).cuerpo(sin_cab); c.im[SUELO + 1:] = np.round(j.P[j.atrio][SUELO + 1:] * 7) / 7
    for k, (x, y) in enumerate(((150, 96), (196, 70), (222, 128), (176, 160), (252, 176))): c.estallido(x, y, (18, 13, 16, 11, 14)[k], k + 20)
    c.polvo(200, SUELO, 190, 26, 12); pon("15. Cae", "Se dobla de rodillas entre explosiones y se hunde.", c.sera(14))
    c = C(luz=1.2)
    o, n = j.brazo("der", -88); c.pega(o, 246 - n, SUELO - 12 - n); o, n = j.brazo("izq", 130); c.pega(o, 232 - n, SUELO - 10 - n); c.tele(262, SUELO - 12, 0.15); c.tele(148, SUELO - 11, -0.3); c.pega(np.rot90(cab, 1), 196, SUELO - cab.shape[1] + 1); c.polvo(210, SUELO, 120, 8, 3)
    pon("16. Vuelve la luz", "Quedan los restos. Se abre el camino al estacionamiento.", c.sera(60))
    return q


def main():
    q = cuadros(Jefe(sys.argv[1])); n, e, pie, mar = 2, 3, 74, 16
    f1, f2 = (ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf", t) for b, t in (("-Bold", 28), ("", 21)))
    filas = -(-len(q) // n); hoja = Image.new("RGB", (n * (W * e + mar) + mar, filas * (H * e + pie + mar) + mar), (24, 24, 28)); d = ImageDraw.Draw(hoja)
    for i, (t, s, im) in enumerate(q):
        x, y = mar + i % n * (W * e + mar), mar + i // n * (H * e + pie + mar)
        hoja.paste(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((W * e, H * e), 0), (x, y))
        d.text((x + 4, y + H * e + 4), t, (255, 208, 130), f1); d.text((x + 4, y + H * e + 40), s, (225, 225, 230), f2)
    hoja.save(sys.argv[2]); print(hoja.size)


if __name__ == "__main__":
    main()
