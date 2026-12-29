#!/usr/bin/env python3
"""Hojas de animación de los 6 enemigos del nivel 1 (res/sprite/en_*.png, inc/en_anim.h) y la hoja para revisar.

  rastreador, roedor, vaina, soldado   poses de los modelos aprobados (blender_poses.py), pasadas a sprite igual que
                                       la imagen aprobada (hoja_nivel1.py y sprites_juego.py)
  maniqui                              las poses de SERA (tools/art/sera.py) en oscuro: camina, camina apuntando, dispara
  terrestre                            el dibujo de Edwin; se mueven sus patas, sus púas y sus luces, sin redibujar

Cada fila de la hoja es una animación. Todos los cuadros de un enemigo van en el mismo marco y el ancla queda donde
estaba la imagen fija, así que en el juego no se mueve de lugar.

Uso: python3 tools/enemigos/blender_poses.py /tmp/poses 64 && python3 tools/enemigos/animaciones.py /tmp/poses"""
import os, sys, glob, re, math, numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, "..", "..")
for d in ("realista", "art", "jefes", "enemigos"): sys.path.insert(0, os.path.join(AQUI, "..", d))
import conv, sera, sera3d, sprites_juego as J
from jefe_planos import sin_motas, componentes
from estrella2_fija import nitidez, preparar

PAL1 = ["000", "101", "102", "212", "213", "324", "435", "657", "200", "400", "610", "721", "753", "433", "765"]
pal1 = np.array([[J.L[int(c)] for c in t] for t in PAL1], float) / 255
PAL3 = J.paleta(J.cargar())                                          # la misma que ya usa el juego
ORDEN = {"rastreador": ["vuela", "ataca", "golpe", "muere"], "roedor": ["corre", "muerde", "pica", "golpe", "muere"],
         "vaina": ["respira", "carga", "escupe", "golpe", "muere"], "soldado": ["marcha", "apunta", "dispara", "golpe", "muere"]}
REPOSO = {"rastreador": ("vuela", 1), "roedor": ("muerde", 0), "vaina": ("respira", 0), "soldado": ("apunta", 0)}
PISO = {"roedor", "soldado", "maniqui", "terrestre"}                  # anclados por los pies; los otros, por el centro


def a_pal3(rgb, m):
    return J.convertir(np.dstack([np.rint(rgb * 255), m * 255.0]), PAL3)


def cuadro(ruta, f):
    im = Image.open(ruta).convert("RGBA")
    a = np.asarray(im.resize((im.width // f, im.height // f), Image.BOX)).astype(float) / 255
    al = a[..., 3]
    rgb = np.where(al[..., None] > 0.02, a[..., :3] / np.maximum(al[..., None], 1e-3), 0)
    rgb = preparar(nitidez(np.clip(rgb, 0, 1), 0.6), exp=1.2, gamma=0.95, sat=1.15)
    m = al > 0.45
    uno = np.zeros_like(m)
    for y, x in max(componentes(m), key=len): uno[y, x] = True        # una sola pieza: nada suelto
    m = uno
    i, _ = conv.plano_multi(rgb, [pal1], 999, 0.0, alfa=m.astype(float))
    i = sin_motas(i, 2)
    borde = (m & ~np.roll(m, 1, 0)) | (m & ~np.roll(m, 1, 1))
    i = np.where(borde & (i >= 2) & (i <= 6), np.minimum(i + 2, 7), i)
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    i = np.where(g & ~m, 1, i)
    lut = np.vstack([np.zeros(3), pal1])
    return a_pal3(lut[i], g)


def ancla(idx, nom):
    """Dónde cae en el cuadro nuevo el ancla de la imagen fija (centro, o pies en el medio): encaje de siluetas."""
    v = np.asarray(Image.open(os.path.join(RAIZ, "docs/img/enemigos", f"enemigo_{J.ARCH.get(nom, nom)}.png")).convert("RGBA"))[..., 3] > 0
    n = idx > 0
    F = np.fft.rfft2(n, (256, 256)) * np.conj(np.fft.rfft2(v, (256, 256)))
    c = np.fft.irfft2(F, (256, 256))
    y, x = np.unravel_index(np.argmax(c), c.shape)
    y, x = (y - 256 if y > 128 else y), (x - 256 if x > 128 else x)
    igual = c.max() / max(n.sum(), v.sum())
    return x + v.shape[1] // 2, y + (v.shape[0] if nom in PISO else v.shape[0] // 2), igual


def bicho(nom, D):
    f = 4 if nom == "soldado" else 3
    filas = [(a, [cuadro(os.path.join(D, f"{nom}_{a}_{k}.png"), f)
                  for k in range(len(glob.glob(os.path.join(D, f"{nom}_{a}_*.png"))))]) for a in ORDEN[nom]]
    a, k = REPOSO[nom]
    ax, ay, igual = ancla(dict(filas)[a][k], nom)
    if nom in PISO: ay = int(np.nonzero((dict(filas)[a][k] > 0).any(1))[0].max()) + 1       # pisa donde pisan sus garras
    return filas, ax, ay, igual


# ---------------------------------------------------------------- el maniquí: SERA en oscuro
def maniqui():
    n = np.zeros((16, 3))
    g = lambda *c: [J.L[k] for k in c]
    P = [list(c) for c in sera.PAL_A]
    P[sera.G1], P[sera.G2], P[sera.G3] = g(0, 0, 0), g(1, 0, 1), g(1, 1, 1)
    P[sera.CR_D], P[sera.CR], P[sera.CR_L] = g(1, 0, 2), g(2, 1, 3), g(3, 2, 4)
    P[sera.CY_D], P[sera.CY], P[sera.CY_L] = g(3, 0, 0), g(7, 0, 0), g(7, 4, 3)
    P[sera.GD_D], P[sera.GD], P[sera.CORE] = g(2, 0, 0), g(5, 1, 0), g(7, 1, 0)
    P[14], P[15] = g(2, 1, 1), g(4, 0, 0)
    n[:] = P
    sera.DOS_MANOS = False                       # el maniquí poseído conserva sus poses aprobadas, con una mano
    pose = sera.pose

    def con(fn, k, **mas):                                            # la misma pose de SERA con algo cambiado
        sera.pose = lambda *a, **q: pose(*a, **{**q, **mas})
        try: p = fn(k)
        finally: sera.pose = pose
        return p

    brazo = dict(farm=90, felb=0, fmun=0, canon=True)
    filas = [("quieto", [sera.quieto(0), con(sera.quieto, 0, giro=0.6, head=8)]),
             ("camina", [sera.camina(k) for k in range(12)]),
             ("camina_apunta", [con(sera.camina, k, **brazo) for k in range(12)]),
             ("dispara", [sera.apunta(90)(0), con(sera.apunta(90), 0, farm=101, lean=-5, head=-4)]),
             ("tropieza", [con(sera.camina, 2, lean=24, farm=62, barm=-58, head=16),
                           con(sera.camina, 3, lean=13, farm=34, barm=-36, head=10)]),
             ("golpe", [sera.golpe(0)]),
             ("muere", [sera.apagado(0), sera.apagado(1)])]
    with Pool(4) as p:                                                # cada dibujo tarda unos segundos
        hechos = iter(p.map(sera3d.dibujar, [q for _, cs in filas for q in cs], chunksize=1))
    filas = [(a, [a_pal3(n[i] / 255, i > 0) for i in (next(hechos) for _ in cs)]) for a, cs in filas]
    return filas, sera.OX, sera.OY + 1, 1.0


# ---------------------------------------------------------------- el terrestre: se mueve el dibujo de Edwin
def terrestre():
    im = np.asarray(Image.open(os.path.join(RAIZ, "docs/img/enemigos/enemigo_rastreador_terrestre.png")).convert("RGBA"))
    base = np.zeros((im.shape[0] + 8, im.shape[1] + 16), np.uint8)
    OX, OY = 8, 8
    base[OY:, OX:OX + im.shape[1]] = J.convertir(im, PAL3)
    ROJOS = {int(J.convertir(np.array([[[*[J.L[int(c)] for c in t], 255]]]), PAL3)[0, 0]) for t in ("400", "610", "721")}
    yy, xx = np.mgrid[:base.shape[0], :base.shape[1]]
    X, Y = xx - OX, yy - OY
    lleno = base > 0
    # patas, de atrás hacia adelante: lo que cuelga de la panza roja, repartido por columnas
    cual = np.full(base.shape, -1)
    pata = lleno & (Y >= 37)
    cual[pata & (X < 24)] = 0
    cual[pata & (X >= 24) & (X < 37)] = 1
    cual[pata & (X >= 37) & ((X < 48) | ((X < 50) & (Y >= 43)))] = 2
    cual[pata & (((X >= 48) & (Y < 43)) | ((X >= 50) & (Y >= 43)))] = 3
    panza = np.isin(base, list(ROJOS)) & (Y < 41)
    cual[panza] = -1
    ALTO = [38, 38, 38, 36]                                           # desde dónde se dobla cada una

    def armar(paso, sube=0, cola=0, luz=0, ojo=0, encoge=0):
        """paso(k) -> (corrimiento del pie, cuánto se levanta)."""
        o = np.zeros_like(base)
        cuerpo = lleno & (cual < 0)
        for k in range(4):                                            # primero las patas: el cuerpo las tapa
            m = cual == k
            dx, alza = paso(k)
            pie = Y[m].max(); h = pie - ALTO[k]
            for y in range(ALTO[k], pie - alza + 1):                  # cada renglón nuevo sale de uno del dibujo
                s = (y - ALTO[k]) / max(1, h - alza)
                ys = ALTO[k] + int(round(s * h))
                corre = int(round(dx * s))
                for x in np.nonzero(m[ys + OY])[0]:
                    if 0 <= x + corre < o.shape[1]: o[y + OY, x + corre] = base[ys + OY, x]
        c = np.zeros_like(base)
        for y, x in zip(*np.nonzero(cuerpo)):
            dy = sube
            px, py = X[y, x], Y[y, x]
            if px < 13 and cola: dy += int(round(cola * (13 - px) / 13))              # la púa de atrás sube y baja
            elif py < 14 and px < 26 and cola: dy += int(round(-cola * (14 - py) / 14))
            if 0 <= y + dy < c.shape[0]: c[y + dy, x] = base[y, x]
        # si una púa se estira queda un renglón vacío en medio: se rellena con el de abajo
        hueco = (c == 0) & (np.roll(c, 1, 0) > 0) & (np.roll(c, -1, 0) > 0) & (X < 26) & (Y < 32)
        c = np.where(hueco, np.roll(c, -1, 0), c)
        o = np.where(c > 0, c, o)
        roja = (X >= 50) & (X < 54) & (Y - sube >= 19) & (Y - sube < 23)
        if luz == 1: o = np.where(roja & (o > 0), 5, o)               # encendida: blanca
        if luz == 2: o = np.where(roja & (o > 0), 8, o)               # apagada
        disco = (X >= 58) & (X < 63) & (Y - sube >= 24) & (Y - sube < 30)
        if ojo == 1: o = np.where(disco & (o == 12), 5, o)            # el ojo se enciende
        if ojo == 2: o = np.where(disco & ((Y - sube < 26) | (Y - sube > 28)), 8, o)      # se entrecierra
        return o

    def camina(k):
        u = k / 8

        def paso(q):
            f = (u + (0, 0.5, 0.75, 0.25)[q]) % 1.0                   # de a una pata en el aire
            if f < 0.7: return 6 - 12 * f / 0.7, 0
            g = (f - 0.7) / 0.3
            return -6 + 12 * g, int(round(4 * math.sin(math.pi * g)))
        return armar(paso, sube=(0, 0, 1, 0, 0, 0, 1, 0)[k], cola=round(2 * math.sin(2 * math.pi * u)))
    quieta = lambda q: (0, 0)
    filas = [("camina", [camina(k) for k in range(8)]),
             ("alerta", [armar(quieta, 0, 2, 1, 1), armar(quieta, 1, -1, 2, 0)]),
             ("golpe", [armar(lambda q: (3, 0), 2, -3, 0, 2)]),
             ("muere", [armar(lambda q: ((-5, -3, 3, 5)[q], 5), 4, 3, 2, 2), armar(lambda q: ((-8, -5, 5, 8)[q], 11), 10, 4, 2, 2)])]
    # al caer, lo que baja del piso no se ve
    for _, cs in filas:
        for c in cs: assert c.shape == base.shape
    return filas, OX + im.shape[1] // 2, OY + im.shape[0], 1.0


# ---------------------------------------------------------------- hojas
def tiles(i): return sum(1 for y in range(0, i.shape[0], 8) for x in range(0, i.shape[1], 8) if i[y:y + 8, x:x + 8].any())


def main():
    D = sys.argv[1]
    plano = [int(x) for c in PAL3 for x in c]
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    cab, res, vistas = [], [], []
    for nom in J.ENEM:
        filas, ax, ay, igual = maniqui() if nom == "maniqui" else terrestre() if nom == "terrestre" else bicho(nom, D)
        todo = np.any([c > 0 for _, cs in filas for c in cs], 0)
        ys, xs = np.nonzero(todo)
        # marco: múltiplos de 8, con el ancla en el centro a lo ancho
        medio = max(ax - xs.min(), xs.max() + 1 - ax); W = (medio * 2 + 15) // 16 * 16
        y0 = ys.min(); H = (ys.max() + 1 - y0 + 7) // 8 * 8
        if nom in PISO: H = (ay - y0 + 7) // 8 * 8; y0 = ay - H       # lo que baja del piso se corta
        else: y0 -= (H - (ys.max() + 1 - y0)) // 2
        x0 = ax - W // 2
        def marco(c):
            g = np.pad(c, 64); return g[y0 + 64:y0 + 64 + H, x0 + 64:x0 + 64 + W]
        filas = [(a, [marco(c) for c in cs]) for a, cs in filas]
        n = max(len(cs) for _, cs in filas)
        hoja = np.zeros((H * len(filas), W * n), np.uint8)
        for r, (_, cs) in enumerate(filas):
            for k, c in enumerate(cs): hoja[r * H:(r + 1) * H, k * W:(k + 1) * W] = c
        assert not np.isin(hoja, (14, 15)).any(), "el humo usa los colores 14 y 15"
        p = Image.fromarray(hoja, "P"); p.putpalette(plano)
        p.save(os.path.join(RAIZ, "res/sprite", f"en_{nom}.png"), transparency=0)
        may = nom.upper()
        cab.append(f"/* {nom}: marco de {W}x{H} */\nenum {{ " + ", ".join(f"{may}_{a.upper()}" for a, _ in filas) + " };\n"
                   f"#define {may}_ANCLA_Y {ay - y0}\n")
        t = [tiles(c) for _, cs in filas for c in cs]
        print(f"{nom}: marco {W}x{H}, {len(t)} cuadros, tiles por cuadro {min(t)}-{max(t)}, encaje con la aprobada {igual:.2f}")
        vistas.append((nom, W, H, filas, max(t)))
        res.append(f'SPRITE  spr_en_{nom} "sprite/en_{nom}.png" {W // 8} {H // 8} NONE 0')
    with open(os.path.join(RAIZ, "inc/en_anim.h"), "w") as f:
        f.write("/* Generado por tools/enemigos/animaciones.py: filas de cada hoja de enemigo y su ancla (los pies, o el centro\n"
                " * en los que no pisan) contada desde arriba del marco. A lo ancho, el ancla es el centro. */\n#pragma once\n\n" + "\n".join(cab))
    r = os.path.join(RAIZ, "res/resources.res"); txt = open(r).read()
    for l in res:
        nombre = l.split()[1]; txt = re.sub(rf"SPRITE\s+{nombre}\s.*", l, txt)
    open(r, "w").write(txt)
    # hoja para revisar, x2
    Z = 2; ancho = 1580
    for guarda in (False, True):
        img = Image.new("RGB", (ancho, 10 if not guarda else alto), (110, 104, 100)); d = ImageDraw.Draw(img); y = 10
        for nom, W, H, filas, mx in vistas:
            d.text((12, y), f"{nom}: hasta {mx} tiles por cuadro", font=F, fill=(255, 255, 255)); y += 22; x = 12
            for a, cs in filas:
                w = W * Z * len(cs)
                if x + w > ancho - 10 and x > 12: x = 12; y += H * Z + 26
                d.text((x, y), a.replace("_", " "), font=F, fill=(255, 220, 160))
                caben = (ancho - 10 - x) // (W * Z)
                for k, c in enumerate(cs):
                    if k == caben: x -= caben * W * Z; y += H * Z + 26           # sigue en el renglón de abajo
                    rgba = np.zeros((H, W, 4), np.uint8); rgba[..., :3] = PAL3[c]; rgba[..., 3] = (c > 0) * 255
                    b = Image.fromarray(rgba).resize((W * Z, H * Z), 0); img.paste(b, (x + k * W * Z, y + 18), b)
                x += w + 14
            y += H * Z + 34
        alto = y
    img.save(os.path.join(RAIZ, "docs/img/enemigos_animaciones.png"))


if __name__ == "__main__": main()
