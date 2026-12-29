#!/usr/bin/env python3
"""El jefe del centro comercial a la ROM: los dos planos aprobados y las poses de la hoja (docs/img/jefe_centro_poses.png).

    PRES_AF=480 PAL_A1="000 112 334 222 777 223 611 233 772 333 362 344 444 555 666" EXPORTAR=/tmp/centro.npz \\
        python3 tools/jefes/jefe_planos.py centro art/edwin/centro_atrio.png art/edwin/centro_androide.png /tmp/x.png
    python3 tools/jefes/centro_rom.py /tmp/centro.npz

Sale:
  res/jefe/*.bin      tiles y mapas de 40x28: atrio (plano A, PAL0 y PAL3) y cuerpo (plano B, PAL1, prioridad alta), y las
                      celdas que cambian al perder la cabeza y al abrirse el pecho
  res/jefe/*.png      sprites en PAL1: antebrazos girados cada PASO grados, televisor, rayo, estallido, polvo...
  inc/jefe_gen.h      paletas, y de cada giro del antebrazo, a cuánto del codo empieza su dibujo
  inc/core/jefe_gen.h lo que necesita la lógica: dónde están los codos, el visor y el núcleo
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import centro_poses as P          # noqa: E402

R = P.R
D = os.path.join(R, "res/jefe")
HUD = {1: 0x000, 2: 0x422, 3: 0x866, 5: 0xEEE, 7: 0x22C, 9: 0x4EE, 11: 0x4C6}      # PAL3 también es la del HUD
PASO = 4                                                    # grados entre un giro y el siguiente
GIROS = {"izq": (-120, 20), "der": (-132, 44)}
CAIDO = {"izq": -40, "der": -88}                            # el último cuadro: el antebrazo tirado en el piso


def vdp(c):
    k = np.round(np.asarray(c) * 7).astype(int)
    return int((k[2] << 9) | (k[1] << 5) | (k[0] << 1))


def bin_(n, d):
    with open(os.path.join(D, n + ".bin"), "wb") as f: f.write(d)


def palabras(a): return np.asarray(a, dtype=">u2").tobytes()


class Tiles:
    def __init__(self): self.t, self.por = [], {}

    def mete(self, q):
        for v in (0, 1):
            for h in (0, 1):
                k = q[::-1] if v else q
                k = k[:, ::-1] if h else k
                if k.tobytes() in self.por: return self.por[k.tobytes()] | h << 11 | v << 12
        self.por[q.tobytes()] = len(self.t); self.t.append(q)
        return len(self.t) - 1

    def datos(self, desde=0):
        t = np.array(self.t[desde:], np.uint8)
        return ((t[:, :, 0::2] << 4) | t[:, :, 1::2]).tobytes()


def celda(im, y, x): return im[y * 8:y * 8 + 8, x * 8:x * 8 + 8]


def main():
    j = P.Jefe(sys.argv[1]); z = np.load(sys.argv[1])
    os.makedirs(D, exist_ok=True)
    pj = [0] + [vdp(c) for c in z["pj"]]; p0 = [0] + [vdp(c) for c in z["p0"]]; p3 = [0] + [vdp(c) for c in z["p3"]]
    usados = set(np.unique(j.atrio[j.atrio >= 48] % 16)); mal = [i for i in usados if i in HUD and HUD[i] != p3[i]]
    assert not mal, f"el atrio usa colores del HUD: {[(i, hex(p3[i])) for i in mal]}"
    for i, v in HUD.items(): p3[i] = v

    # ---- atrio (plano A)
    t = Tiles(); m = []
    for y in range(28):
        for x in range(40):
            c = celda(j.atrio, y, x); pal = set(np.unique(c >> 4)); assert len(pal) == 1
            m.append(t.mete((c & 15).astype(np.uint8)) | int(pal.pop()) << 13)
    na = len(t.t); bin_("atrio_t", t.datos()); bin_("atrio_m", palabras(m))

    # ---- cuerpo (plano B) y sus daños: tiles cambiados en su mismo lugar cuando se puede
    sin_cab, cabeza = P.variantes(j); sin_cab = sin_cab.astype(np.uint8); cuerpo = j.cuerpo.astype(np.uint8)
    pecho = np.zeros(cuerpo.shape, bool); pecho[60:, 190:] = True
    cuello = np.where(pecho & (cabeza == 0), cuerpo, sin_cab)
    t = Tiles(); t.mete(np.zeros((8, 8), np.uint8)); m = []
    for y in range(28):
        for x in range(40): m.append(t.mete(celda(cuerpo, y, x)))
    nb = len(t.t); bin_("cuerpo_t", t.datos())
    bin_("cuerpo_m", palabras([0 if v & 2047 == 0 else v | 1 << 13 | 1 << 15 for v in m]))
    listas = {}; antes = cuerpo
    for n, im in (("cuello", cuello), ("pecho", sin_cab)):
        q = []
        for y in range(28):
            for x in range(40):
                if (celda(im, y, x) != celda(antes, y, x)).any():
                    v = t.mete(celda(im, y, x)); q += [y * 64 + x, 0 if v & 2047 == 0 else v | 1 << 13 | 1 << 15]
        listas[n] = len(q) // 2; bin_(n, palabras(q)); antes = im
    nd = len(t.t) - nb; bin_("danos_t", t.datos(nb))
    print(f"atrio {na}, cuerpo {nb}, daños {nd} tiles más ({listas})")

    # ---- sprites
    plano = []
    for i in range(256): plano += [round(v * 255) for v in (z["pj"][(i & 15) - 1] if i & 15 else (1, 0, 1))]
    def png(n, cs):                                         # cuadros del mismo tamaño, uno al lado del otro
        a = np.concatenate([np.asarray(c) for c in cs], 1).astype(np.uint8)
        im = Image.fromarray(a, "P"); im.putpalette(plano); im.save(os.path.join(D, n + ".png")); return cs[0].shape[1] // 8, cs[0].shape[0] // 8

    def suelto(w, h, f):                                    # con las mismas herramientas de la hoja, en índices
        im = Image.new("L", (w, h)); f(ImageDraw.Draw(im)); return np.asarray(im)

    class Hoja(P.Cuadro):                                   # un Cuadro que guarda índices en vez de colores
        def __init__(self, w, h): self.j = j; self.idx = np.zeros((h, w), np.uint8)
        def pinta(self, f):
            h, w = self.idx.shape; a = suelto(w, h, f); self.idx = np.where(a > 0, a, self.idx); return self

    res, lineas = [], []
    for k in ("izq", "der"):
        angs = list(range(GIROS[k][0], GIROS[k][1] + 1, PASO)) + [CAIDO[k]]; qs, lado = [], 0
        for a in angs:
            o, c = j.brazo(k, a); ys, xs = np.nonzero(o); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            qs.append((o[y0:y1, x0:x1], x0 - c, y0 - c)); lado = max(lado, y1 - y0, x1 - x0)
        lado = (lado + 7) // 8 * 8
        cs = [np.pad(q, ((0, lado - q.shape[0]), (0, lado - q.shape[1]))) for q, _, _ in qs]
        # un cuadro por animación de una sola fila: rescomp los toma como una animación larga
        w, h = png(f"brazo_{k}", cs); res.append(f'SPRITE spr_jf_{k} "jefe/brazo_{k}.png" {w} {h} NONE 0 NONE BALANCED')
        lineas.append(f"static const s8 jf_{k}_dx[{len(qs)}] = {{{', '.join(str(int(q[1])) for q in qs)}}};")
        lineas.append(f"static const s8 jf_{k}_dy[{len(qs)}] = {{{', '.join(str(int(q[2])) for q in qs)}}};")
        lineas += [f"#define JF_{k.upper()}_MIN ({GIROS[k][0]})", f"#define JF_{k.upper()}_MAX {GIROS[k][1]}", f"#define JF_{k.upper()}_CAIDO {len(qs) - 1}",
                   f"#define JF_{k.upper()}_CAIDO_W {qs[-1][0].shape[1]}", f"#define JF_{k.upper()}_CAIDO_H {qs[-1][0].shape[0]}"]
    for q, f in (("mx", lambda t: 78 * math.sin(t)), ("my", lambda t: 78 * math.cos(t))):      # la mano derecha, desde el codo
        v = [round(f(math.radians(a))) for a in range(GIROS["der"][0], GIROS["der"][1] + 1, PASO)]
        lineas.append(f"static const s8 jf_der_{q}[{len(v)}] = {{{', '.join(map(str, v))}}};")
    def s(n, cs):
        w, h = png(n, cs); res.append(f'SPRITE spr_jf_{n} "jefe/{n}.png" {w} {h} NONE 0 NONE NONE')
    s("tele", [Hoja(40, 40).tele(20, 20, a * math.pi / 8).idx for a in range(16)])
    ys, xs = np.nonzero(cabeza); cab = cabeza[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    c0 = np.rot90(cab, 1); s("cabeza", [np.pad(q, ((0, 48 - q.shape[0]), (0, 48 - q.shape[1]))) for q in (cab, c0)])
    lineas.append(f"#define JF_CABEZA_X {xs.min()}\n#define JF_CABEZA_Y {ys.min()}\n#define JF_CABEZA_ALTO {c0.shape[0]}")

    # el rayo: trozos de 16 px de alto que se corren k px por trozo; el primer renglón, fino (aviso)
    def trozo(k, ancho):
        q = np.zeros((16, 32), np.uint8); inc = math.hypot(k, 16) / 16
        capas = ((P.ROJO, 1),) if ancho == 1 else ((P.OSCURO, 12), (P.ROJO, 9), (P.ROSA, 6), (P.BLANCO, 3.4))
        for y in range(16):
            cx = 23 - k * (y + 0.5) / 16
            for col, a in capas:
                a = a * inc if ancho > 1 else 1.2
                x0 = max(0, int(round(cx - a / 2))); q[y, x0:min(32, max(x0 + 1, int(round(cx + a / 2))))] = col
        return q
    filas = [np.concatenate([trozo(k, a) for k in range(15)], 1) for a in (1, 8)]
    png("rayo", [np.concatenate(filas, 0)]); res.append('SPRITE spr_jf_rayo "jefe/rayo.png" 4 2 NONE 0 NONE NONE')

    def boom(r, sem, hueco=0):
        q = Hoja(32, 32).estallido(16, 16, r, sem).idx
        if hueco:
            g = np.random.default_rng(sem); yy, xx = np.mgrid[:32, :32]
            q = np.where((np.hypot(xx - 16, yy - 16) < hueco) | (g.random(q.shape) < 0.2), 0, q)
        return q
    s("boom", [boom(6, 4), boom(11, 5), boom(15, 6), boom(16, 7, 9)])
    s("polvo", [Hoja(32, 32).polvo(16, 31, 30, 26, n).idx for n in (2, 9)])
    def bola(rs): return lambda d: [d.ellipse([8 - r, 8 - r, 7 + r, 7 + r], fill=c) for r, c in rs]
    s("bola", [suelto(16, 16, bola(((7, P.OSCURO), (6, P.VINO), (5, P.ROJO), (3, P.ROSA), (2, P.BLANCO)))),
               suelto(16, 16, bola(((6, P.OSCURO), (5, P.ROJO), (4, P.ROSA), (3, P.BLANCO))))])
    s("orbe", [suelto(8, 8, lambda d: (d.ellipse([0, 0, 7, 7], fill=P.NEGRO), d.ellipse([1, 1, 6, 6], fill=P.CIAN), d.rectangle([3, 2, 4, 3], fill=P.BLANCO)))])
    def visor(k):
        def f(d):
            for a, b, col in ((11, 2, P.ROJO), (8, 1, P.ROSA)) if k == 1 else ((15, 4, P.VINO), (13, 3, P.ROJO), (10, 2, P.ROSA), (7, 1, P.BLANCO)): d.ellipse([16 - a, 8 - b, 15 + a, 7 + b], fill=col)
        return suelto(32, 16, f)
    s("visor", [visor(1), visor(2)])
    # un tramo del pistón y los cables que sujetan el antebrazo disparado
    def piston(d):
        d.line([(12, -4), (3, 20)], fill=P.NEGRO, width=10); d.line([(12, -4), (3, 20)], fill=P.GRIS, width=6); d.line([(10, -4), (1, 20)], fill=P.CLARO, width=2)
        d.line([(15, 0), (14, 6), (8, 16)], fill=P.ROJO, width=1); d.line([(2, 0), (1, 5), (0, 10)], fill=P.VINO, width=1)
    s("piston", [suelto(16, 16, piston)])
    s("cable", [suelto(8, 32, lambda d, f=f: [d.point((3 + round(1.4 * math.sin((y + f * 8) / 16 * math.pi)), y), P.ROJO if (y + f * 8) % 16 < 5 else P.VINO) for y in range(32)]) for f in (0, 1)])
    s("linea", [suelto(32, 8, lambda d: (d.rectangle([0, 2, 31, 5], fill=P.ROJO), d.rectangle([0, 3, 31, 4], fill=P.BLANCO)))])
    im = Image.open(os.path.join(R, "res/sprite/en_maniqui.png")); a = np.asarray(im)[:64, 16:48] % 16
    pal = np.asarray(im.getpalette()[:48]).reshape(-1, 3) / 255
    s("maniqui", [np.where(a > 0, j.indice(np.clip(pal[a] * 1.7, 0, 1)), 0)])
    open(os.path.join(R, "res/jefe_res.res"), "w").write("# Generado por tools/jefes/centro_rom.py\n" + "".join(
        f'BIN jf_{n} "jefe/{n}.bin" 2\n' for n in ("atrio_t", "atrio_m", "cuerpo_t", "cuerpo_m", "danos_t", "cuello", "pecho")) + "\n".join(res) + "\n")

    cab_ = "/* Generado por tools/jefes/centro_rom.py: no editar a mano. */\n#pragma once\n"
    with open(os.path.join(R, "inc/jefe_gen.h"), "w") as f:
        f.write(cab_ + "#include <genesis.h>\n\n")
        for n, p in (("a0", p0), ("cuerpo", pj), ("a3", p3)): f.write(f"static const u16 pal_jf_{n}[16] = {{{', '.join(f'0x{v:03X}' for v in p)}}};\n")
        f.write(f"#define JF_ATRIO_N {na}\n#define JF_CUERPO_N {nb}\n#define JF_DANOS_N {nd}\n#define JF_CUELLO_N {listas['cuello']}\n#define JF_PECHO_N {listas['pecho']}\n#define JF_PASO {PASO}\n")
        f.write("\n".join(lineas) + "\n")
    with open(os.path.join(R, "inc/core/jefe_gen.h"), "w") as f:
        f.write(cab_ + "/* en px del dibujo (320x224, piso en 212); la sala lo pone JEFE_Y px más abajo */\n")
        for n, p in (("CODO_IZQ", P.CODO["izq"]), ("CODO_DER", P.CODO["der"]), ("VISOR", (568, 156)), ("NUCLEO", (724, 284)), ("CUELLO", (612, 200))):
            x, y = j.pan(p); f.write(f"#define JEFE_{n}_X {round(x)}\n#define JEFE_{n}_Y {round(y)}\n")
        f.write(f"#define JEFE_SUELO {P.SUELO}\n")


if __name__ == "__main__":
    main()
