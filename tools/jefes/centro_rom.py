#!/usr/bin/env python3
"""El jefe del centro comercial a la ROM, desde la imagen fija que Edwin aprobó el 17 dic (quinta versión, limpia).

Entrada: el .npz que deja tools/jefes/jefe_planos.py con EXPORTAR (planos, brazos y paletas):

    PAL_A1="000 112 334 222 777 223 611 233 772 333 362 344 444 555 666" \\
    EXPORTAR=/tmp/jc/centro.npz python3 tools/jefes/jefe_planos.py centro art/edwin/centro_atrio.png \\
        art/edwin/centro_androide.png /tmp/jc/out.png
    python3 tools/jefes/centro_rom.py /tmp/jc/centro.npz

La segunda paleta del atrio (PAL3) deja en su lugar los colores del HUD (1, 2, 3, 5, 7, 9, 11), que también usa
PAL3; pierde tres tonos de su rampa gris azul (quedan 12).

Sale:
  res/jefe/atrio.png        plano A con el jefe (los tiles que el androide tapa enteros van vacíos)
  res/jefe/atrio_libre.png  plano A entero, para después de la pelea
  res/jefe/cuerpo.png       plano B: el androide, prioridad alta (bit 7)
  res/sprite/jefe_brazo_izq.png, jefe_brazo_der.png   los antebrazos con sus manos (PAL1), con el ancla del codo
  res/sprite/jefe_rayo.png, jefe_onda.png              el rayo del visor y la onda del golpe en el piso (PAL1)
  inc/jefe_centro_gen.h     paletas y dónde va cada cosa (visor, manos, piso)
"""
import os, sys, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
HUD = {1: 0x000, 2: 0x422, 3: 0x866, 5: 0xEEE, 7: 0x22C, 9: 0x4EE, 11: 0x4C6}


def vdp(c):
    k = np.round(np.asarray(c) * 7).astype(int)
    return int((k[2] << 9) | (k[1] << 5) | (k[0] << 1))


def rgb8(v): return [((v >> 1) & 7) * 255 // 7, ((v >> 5) & 7) * 255 // 7, ((v >> 9) & 7) * 255 // 7]


def guardar(idx, pal_words, ruta):
    """PNG de 8 bits: el índice lleva la paleta (bits 4-5) y la prioridad (bit 7), como pide rescomp"""
    plano = []
    for i in range(256):
        plano += rgb8(pal_words[(i >> 4) & 3][i & 15])
    im = Image.fromarray(idx.astype(np.uint8), "P"); im.putpalette(plano)
    im.save(ruta)


def componentes(m):
    from collections import deque
    vis = np.zeros_like(m, bool); out = []
    for y, x in zip(*np.nonzero(m)):
        if vis[y, x]: continue
        q = deque([(y, x)]); vis[y, x] = True; c = []
        while q:
            a, b = q.popleft(); c.append((a, b))
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    u, v = a + da, b + db
                    if 0 <= u < m.shape[0] and 0 <= v < m.shape[1] and m[u, v] and not vis[u, v]:
                        vis[u, v] = True; q.append((u, v))
        out.append(np.array(c))
    return out


def main():
    z = np.load(sys.argv[1])
    i_a, i_af, i_b, i_p = z["i_a"], z["i_af"], z["i_b"], z["i_p"]
    p0 = [0] + [vdp(c) for c in z["p0"]]
    pj = [0] + [vdp(c) for c in z["pj"]]
    p3 = [0] + [vdp(c) for c in z["p3"]]
    for k, v in HUD.items(): p3[k] = v
    pals = [p0, pj, [0] * 16, p3]
    os.makedirs(os.path.join(R, "res/jefe"), exist_ok=True)
    guardar(i_a, pals, os.path.join(R, "res/jefe/atrio.png"))
    guardar(i_af, pals, os.path.join(R, "res/jefe/atrio_libre.png"))
    ib = np.where(i_b % 16 != 0, (i_b % 16) + 16 + 128, 0)       # PAL1, prioridad alta
    guardar(ib, pals, os.path.join(R, "res/jefe/cuerpo.png"))

    # brazos: las dos piezas de i_p (izquierda y derecha), recortadas a múltiplos de 8
    plano1 = []
    for i in range(256): plano1 += rgb8(pj[i & 15])
    comps = sorted(componentes(i_p % 16 != 0), key=len)[::-1][:2]
    comps.sort(key=lambda c: c[:, 1].mean())
    brazos = []
    for nom, c in zip(("izq", "der"), comps):
        y0, x0 = c.min(0); y1, x1 = c.max(0) + 1
        x0 -= x0 % 8; y0 -= y0 % 8
        w, h = (x1 - x0 + 7) // 8 * 8, (y1 - y0 + 7) // 8 * 8
        m = np.zeros(i_p.shape, bool); m[tuple(c.T)] = True
        recorte = np.zeros((h, w), np.uint8)
        sub = np.where(m, i_p % 16, 0)[y0:y0 + h, x0:x0 + w]
        recorte[:sub.shape[0], :sub.shape[1]] = sub
        im = Image.fromarray(recorte, "P"); im.putpalette(plano1)
        im.save(os.path.join(R, "res/sprite", f"jefe_brazo_{nom}.png"), transparency=0)
        # la mano: la parte de abajo de la pieza
        ys, xs = np.nonzero(recorte)
        mano = (int(x0 + xs[ys > ys.max() - 40].min()), int(y0 + ys.max() - 40), int(x0 + xs[ys > ys.max() - 40].max()), int(y0 + ys.max()))
        brazos.append((nom, int(x0), int(y0), w, h, mano))
        print(f"brazo {nom}: {w}x{h} en ({x0}, {y0}), mano {mano}")

    # el visor: los rojos encendidos de la parte de arriba del plano B
    rojos = [i for i in range(1, 16) if z["pj"][i - 1][0] > 0.7 and z["pj"][i - 1][1] < 0.4]
    mv = np.isin(i_b % 16, rojos) & (i_b % 16 != 0)
    mv[100:] = False
    ys, xs = np.nonzero(mv)
    izq = xs < np.median(xs) + 30
    vx0, vx1, vy0, vy1 = int(xs[izq].min()), int(xs[izq].max()) + 1, int(ys[izq].min()), int(ys[izq].max()) + 1
    print(f"visor: x {vx0}..{vx1}, y {vy0}..{vy1}, rojos {rojos}")

    # rayo y onda (PAL1): los colores del jefe más cercanos a rojo, blanco y gris
    def cerca(c):
        d = ((np.array(z["pj"]) - np.array(c)) ** 2).sum(1)
        return int(d.argmin()) + 1
    ROJO, BLANCO, GRIS, NEGRO = cerca((1, 0.15, 0.1)), cerca((1, 1, 1)), cerca((0.5, 0.5, 0.52)), cerca((0, 0, 0))
    r = np.zeros((8, 16), np.uint8)
    r[2:6, 1:15] = ROJO; r[3:5, 3:13] = BLANCO; r[1, 4:12] = NEGRO; r[6, 4:12] = NEGRO; r[2:6, 0] = NEGRO; r[2:6, 15] = NEGRO
    Image.fromarray(r, "P").save(os.path.join(R, "res/sprite/jefe_rayo.png"), transparency=0)
    im = Image.open(os.path.join(R, "res/sprite/jefe_rayo.png")); im.putpalette(plano1); im.save(os.path.join(R, "res/sprite/jefe_rayo.png"), transparency=0)
    o = np.zeros((16, 64), np.uint8)              # dos cuadros de 32x16: polvo y escombro que corren por el piso
    rng = np.random.default_rng(3)
    for f in range(2):
        for x in range(32):
            alto = int(14 * np.sin(np.pi * (x + 0.5) / 32) ** 0.7)
            for y in range(16 - alto, 16):
                if rng.random() < 0.75: o[y, f * 32 + x] = GRIS if (y + x + f) % 3 else BLANCO
            if alto > 3 and rng.random() < 0.3: o[16 - alto, f * 32 + x] = ROJO
    im = Image.fromarray(o, "P"); im.putpalette(plano1); im.save(os.path.join(R, "res/sprite/jefe_onda.png"), transparency=0)

    with open(os.path.join(R, "inc/jefe_centro_gen.h"), "w") as f:
        f.write("/* Generado por tools/jefes/centro_rom.py: no editar a mano. Jefe del centro comercial (imagen aprobada\n"
                " * por Edwin el 17 dic). Coordenadas en píxeles de la pantalla de la arena (320x224). */\n")
        f.write("#pragma once\n#include <genesis.h>\n\n")
        for nom, p in (("pal_jefe_a0", p0), ("pal_jefe_cuerpo", pj), ("pal_jefe_a3", p3)):
            f.write(f"static const u16 {nom}[16] = {{" + ", ".join(f"0x{v:03X}" for v in p) + "};\n")
        for nom, x0, y0, w, h, mano in brazos:
            N = nom.upper()
            f.write(f"#define JEFE_BRAZO_{N}_X {x0}\n#define JEFE_BRAZO_{N}_Y {y0}\n#define JEFE_BRAZO_{N}_W {w}\n#define JEFE_BRAZO_{N}_H {h}\n")
            f.write(f"#define JEFE_MANO_{N}_X0 {mano[0]}\n#define JEFE_MANO_{N}_Y0 {mano[1]}\n#define JEFE_MANO_{N}_X1 {mano[2]}\n#define JEFE_MANO_{N}_Y1 {mano[3]}\n")
        f.write(f"#define JEFE_VISOR_X0 {vx0}\n#define JEFE_VISOR_X1 {vx1}\n#define JEFE_VISOR_Y0 {vy0}\n#define JEFE_VISOR_Y1 {vy1}\n")
    print("listo")


if __name__ == "__main__":
    main()
