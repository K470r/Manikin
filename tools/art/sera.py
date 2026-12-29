#!/usr/bin/env python3
"""SERA: maniquí robótico articulado, dibujado desde un esqueleto propio.

Aspecto según los dibujos de Edwin (16 dic): humanoide blanco hueso/crema con piezas gris oscuro (cuello,
cintura, hombros, codos, rodillas, manos), casco redondeado con visor cian, núcleo cian en el pecho y un cañón
dorado en el brazo cuando apunta. Dos paletas: A (normal) y B (dañado). Los cuadros los genera este script; no hay
arte copiado de ningún otro juego.

Cada pose es una lista de ángulos de articulaciones. El script dibuja las piezas con sombreado según el lado y
exporta:

  res/sprite/sera.png     hoja de 64x72 por cuadro: una fila por animación, hasta 12 cuadros por fila
  inc/core/sera_anim.h    números de animación, cuadros por animación, espera de cada cuadro, qué sigue al
                          terminar (repetir, quedarse o pasar a otra animación) y el punto de disparo (boca del
                          cañón) de cada cuadro, respecto de los pies
  docs/img/sera_hoja.png  la hoja ampliada para revisar, con las paletas A y B

Ángulos en grados: 0 = hacia abajo, positivo = hacia adelante (el sprite mira a la derecha).
Uso: python3 tools/art/sera.py  (también lo llama tools/art/gen_provisional.py)
"""
import math, os, numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
def g(r, gg, b): return (L[r], L[gg], L[b])

# PAL2: colores fijos de SERA. 14 y 15 quedan para las mejoras.
OUT, G1, G2, G3, CR_D, CR, CR_L, CY_D, CY, CY_L, GD_D, GD, CORE = range(1, 14)
PAL_A = [g(0,0,0), g(0,0,1), g(1,1,1), g(2,2,2), g(3,3,4), g(5,5,4), g(6,6,5), g(7,7,6),
         g(0,3,5), g(1,6,7), g(5,7,7), g(5,3,1), g(7,6,2), g(1,6,7), g(3,3,3), g(4,1,6)]
# B (dañado): crema sucio, gris más cálido, núcleo rojo
PAL_B = list(PAL_A)
PAL_B[G3] = g(3,2,2); PAL_B[CR_D] = g(4,3,2); PAL_B[CR] = g(5,5,4); PAL_B[CR_L] = g(6,6,5)
PAL_B[CY] = g(1,5,6); PAL_B[CORE] = g(7,1,0); PAL_B[14] = g(3,2,2)

FRONT = (CR_D, CR, CR_L)       # piezas de adelante
BACK = (G3, CR_D, CR)          # las de atrás, más apagadas
GRIS = (G1, G2, G3)
ORO = (GD_D, GD, CR_L)

FW, FH = 64, 72
OX, OY = 32, 71                # pies (centro) dentro del cuadro
S = 4 / 3                      # escala del esqueleto: SERA creció de 42 a 56 px de alto (16 dic, pedido de Edwin)
DOS_MANOS = True               # al apuntar quieta o caminando, la otra mano sujeta el brazo del cañón; corriendo no (pedido de Edwin, 29 dic)
HOMBRO = 3.4                   # cuánto se adelanta el hombro de atrás al agarrar
AGARRE = 2.0                   # dónde agarra la otra mano, desde el codo del brazo del cañón
MAXC = 12                      # cuadros por fila como mucho

# --- pose -> puntos ------------------------------------------------------------------------------------------------
# Las poses se escriben en las medidas de antes (SERA de 42 px); pose() las multiplica por S. Así las 28 poses que
# ya estaban siguen valiendo y el cuerpo nuevo sale en proporción.
def at(p, ang, n):   # desde p, n píxeles en ángulo ang (0 = abajo, + = adelante)
    a = math.radians(ang)
    return (p[0] + math.sin(a) * n, p[1] + math.cos(a) * n)

def agarre(P):
    """El brazo de atrás sujeta el del cañón: la mano llega al antebrazo, justo detrás del cañón, y el codo cae hacia abajo. El brazo
    del cañón no se toca, así que el punto de disparo queda igual."""
    b, f = P["b"], P["f"]
    b["sh"] = at(b["sh"], 90, HOMBRO * S)                      # gira el torso: el hombro de atrás se adelanta
    a1, a2 = 7.5 * S, 6.3 * S
    fin = at(f["elb"], f["ang"], AGARRE * S)
    fin = at(fin, f["ang"] - 90, 1.5)                          # un poco por debajo del eje del antebrazo
    dx, dy = fin[0] - b["sh"][0], fin[1] - b["sh"][1]
    d = min(math.hypot(dx, dy), a1 + a2 - 0.05)
    hacia = math.degrees(math.atan2(dx, dy))
    dobla = math.degrees(math.acos(max(-1.0, min(1.0, (a1 * a1 + d * d - a2 * a2) / (2 * a1 * d)))))
    ar = hacia - dobla
    elb = at(b["sh"], ar, a1)
    ang = math.degrees(math.atan2(fin[0] - elb[0], fin[1] - elb[1]))
    hand = at(elb, ang, a2)
    b.update(elb=elb, hand=hand, palma=at(hand, f["ang"] + 35, 2.1 * S), ang=ang, brazo=ar, mun=0)

def pose(hip_h=21, lean=3, bob=0, fthigh=0, fknee=0, bthigh=0, bknee=0, farm=8, felb=10, barm=-8, belb=10,
         head=0, fx=0, frente=0.0, fpie=90, bpie=90, canon=False, extra=(), cabeza=(0, 0),
         fmun=0, bmun=0, fdedo=0, bdedo=0, pelvis=0.0, resp=0.0, giro=0.0,
         dos_manos=False, retro=0.0):
    """Articulaciones: cadera, rodilla, tobillo (talón y planta), dedos; hombro (con hombrera), codo, muñeca y mano.
    pelvis inclina la cadera (grados, + baja la cadera de adelante), resp (0..1) infla el pecho y sube los hombros,
    frente (0..1) gira el torso hacia la cámara, giro (0..1) gira el casco hacia la cámara, *mun dobla la muñeca,
    *dedo dobla los dedos del pie respecto de la planta. retro (0..1) es el culatazo de un disparo: el cañón se mete hacia
    el cuerpo y sube un poco, el codo se dobla y el torso y la cabeza se van con él; las piernas no se mueven."""
    mira = farm + felb                          # hacia dónde apunta el cañón
    if retro:
        lean -= 7 * retro * math.sin(math.radians(mira)); head += 5 * retro
        farm -= 9 * retro; felb += (9 + 7) * retro
    hip = (OX + fx * S, OY - hip_h * S + bob * S)
    # lean > 0 inclina el torso hacia adelante (+x); head > 0 baja la cabeza hacia adelante
    neck = at(hip, 180 - lean, (13.5 + 0.45 * resp) * S)
    mid = at(hip, 180 - lean, 6 * S)
    sh = at(neck, -lean, (1.8 - 0.5 * resp) * S)
    headc = at(neck, 180 - lean - head * 0.5, 5.8 * S)
    P = {}
    bs, fs = -2.0 - 2.5 * frente, 2.0 + 3.0 * frente
    for side, th, kn, ar, el, dsh, dhp, pie, mun, dedo in (
            ("b", bthigh, bknee, barm, belb, (bs, 0.5 * (1 - frente)), -1.5 - frente, bpie, bmun, bdedo),
            ("f", fthigh, fknee, farm, felb, (fs, 0.0), 1.5 + frente, fpie, fmun, fdedo)):
        shs = (sh[0] + dsh[0] * S, sh[1] + dsh[1] * S)
        hps = at(hip, 90 + pelvis, dhp * S)
        knee = at(hps, th, 10.5 * S)
        ank = at(knee, th - kn, 9.0 * S)
        talon = at(ank, pie + 180, 1.1 * S)
        planta = at(ank, pie, 2.4 * S)
        toe = at(planta, pie + dedo, 1.5 * S)
        if retro: shs = at(shs, mira + 180, (2.7 if side == "f" else 0.8) * S * retro); shs = (shs[0], shs[1] - 0.9 * S * retro * math.sin(math.radians(mira)))
        elb = at(shs, ar, 7.5 * S)
        hand = at(elb, ar + el, 6.3 * S)
        palma = at(hand, ar + el + mun, 2.1 * S)
        P[side] = dict(sh=shs, hip=hps, knee=knee, ank=ank, talon=talon, planta=planta, toe=toe, elb=elb,
                       hand=hand, palma=palma, ang=ar + el, brazo=ar, mun=mun)
    dos_manos = dos_manos and DOS_MANOS
    if dos_manos: agarre(P)
    if cabeza is not None: headc = (headc[0] + cabeza[0] * S, headc[1] + cabeza[1] * S)
    d = dict(hip=hip, neck=neck, mid=mid, sh=sh, head=headc, lean=lean, lean_cabeza=lean + head, canon=canon, extra=extra, dos_manos=dos_manos,
             con_cabeza=cabeza is not None, resp=resp, giro=giro, frente=frente, pelvis=pelvis, **P)
    f = P["f"]
    d["boca"] = at(f["hand"], f["ang"], 7.5 * S) if canon else f["palma"]
    return d

# --- dibujo --------------------------------------------------------------------------------------------------------
YY, XX = np.mgrid[0:FH, 0:FW].astype(np.float64) + 0.5

def capsula(img, a, b, r, ramp, luz=(-0.6, -0.8)):
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-6
    t = np.clip(((XX - ax) * dx + (YY - ay) * dy) / L2, 0, 1)
    px, py = ax + t * dx - XX, ay + t * dy - YY
    d = np.hypot(px, py)
    m = d < r
    nx, ny = -px / (d + 1e-6), -py / (d + 1e-6)
    s = (nx * luz[0] + ny * luz[1]) * (d / r)
    c = np.where(s > 0.35, ramp[2], np.where(s < -0.3, ramp[0], ramp[1]))
    img[m] = c[m]

def disco(img, c, r, col):
    img[np.hypot(XX - c[0], YY - c[1]) < r] = col

def pixel(img, x, y, col):
    x, y = int(x), int(y)
    if 0 <= x < FW and 0 <= y < FH: img[y, x] = col

def capo(img, a, b, r, ramp):
    """Cápsula con su propio borde oscuro, para que cada pieza se separe de lo que tiene detrás."""
    capsula(img, a, b, r + 1, (OUT, OUT, OUT))
    capsula(img, a, b, r, ramp)

def disco_o(img, c, r, col):
    disco(img, c, r + 1, OUT); disco(img, c, r, col)

def brazo(img, s, ramp, canon=False):
    # brazo, hombrera que acompaña la mitad del giro del brazo, antebrazo, muñeca gris y mano (o cañón)
    capo(img, s["sh"], s["elb"], 1.7 * S, ramp)
    ah = s["brazo"] * 0.55
    capo(img, at(s["sh"], ah + 180, 0.5 * S), at(s["sh"], ah, 1.7 * S), 2.25 * S, ramp)
    pixel(img, *at(at(s["sh"], ah + 180, 0.2 * S), ah - 90, 1.2 * S), ramp[2])
    capo(img, s["elb"], s["hand"], 1.55 * S, ramp)
    disco_o(img, s["elb"], 1.2 * S, G2)
    pixel(img, s["elb"][0] - 0.5, s["elb"][1] - 0.8, G3)
    if canon:
        a = s["ang"]
        base = at(s["hand"], a, -2.0 * S); punta = at(s["hand"], a, 6.5 * S)
        capo(img, base, punta, 2.2 * S, ORO)
        capsula(img, at(s["hand"], a, 3.0 * S), at(s["hand"], a, 3.9 * S), 2.35 * S, (G1, G2, G2))    # aro
        disco(img, punta, 1.6 * S, G1)
        disco(img, at(punta, a, 0.6), 1.1 * S, CY)
        pixel(img, *at(punta, a, 0.6), CY_L)
        return
    # mano: palma gris con el pulgar marcado; la muñeca dobla respecto del antebrazo
    disco_o(img, s["hand"], 0.9 * S, G2)
    capo(img, s["hand"], s["palma"], 1.25 * S, (G1, G2, G3))
    pixel(img, *at(s["palma"], s["ang"] + s["mun"] + 90, 1.2 * S), G3)

def pierna(img, s, ramp):
    capo(img, s["hip"], s["knee"], 2.5 * S, ramp)
    capo(img, s["knee"], s["ank"], 2.0 * S, ramp)
    # pie en dos piezas: talón-planta crema y puntera gris que dobla
    capo(img, s["talon"], s["planta"], 1.5 * S, (ramp[0], ramp[1], ramp[2]))
    capo(img, s["planta"], s["toe"], 1.1 * S, (G2, G3, G3))
    disco_o(img, s["ank"], 0.9 * S, G2)
    disco_o(img, s["knee"], 1.6 * S, G2)
    pixel(img, s["knee"][0] - 0.5, s["knee"][1] - 1.0, G3)

def dibujar(p):
    img = np.zeros((FH, FW), np.uint8)
    b, f = p["b"], p["f"]
    up = 180 - p["lean"]
    for fx in p["extra"]:
        fx(img, p, "atras")
    brazo(img, b, BACK)
    pierna(img, b, BACK)
    # pelvis crema (se inclina con la cadera), cintura gris angosta y segmentada, pecho crema ancho que respira
    hip = p["hip"]
    pl = at(hip, 90 + p["pelvis"], -1.6 * S); pr = at(hip, 90 + p["pelvis"], 1.6 * S)
    capo(img, at(pl, up, 1.6 * S), at(pr, up, 1.6 * S), 3.0 * S, FRONT)
    capsula(img, at(hip, up, 4.0 * S), at(hip, up, 6.5 * S), 2.4 * S, (OUT, OUT, OUT))
    capsula(img, at(hip, up, 4.0 * S), at(hip, up, 6.5 * S), 1.8 * S, GRIS)
    for k in (4.4, 5.6):
        c = at(hip, up, k * S)
        capsula(img, at(c, up - 90, 1.2 * S), at(c, up + 90, 1.2 * S), 0.45, (G1, G1, G1))
    rp = 4.0 + 0.35 * p["resp"] + 0.5 * p["frente"]
    capo(img, at(hip, up, 9.0 * S), at(hip, up, (11.6 + 0.3 * p["resp"]) * S), rp * S, FRONT)
    # costura del pecho
    for k in (7.6, 8.2):
        pixel(img, *at(at(hip, up, 9.2 * S), up - 90, k), G3)
    capo(img, at(p["sh"], -90 - p["lean"], (1.5 + 2 * p["frente"]) * S),
         at(p["sh"], 90 - p["lean"], (2.5 + 2 * p["frente"]) * S), 2.2 * S, FRONT)   # hombros
    capsula(img, p["neck"], at(p["neck"], up, 1.8 * S), 1.3 * S, GRIS)
    if p["con_cabeza"]:
        casco(img, p["head"], p["lean_cabeza"], escala=S, giro=p["giro"])
    else:                                                               # cuello abierto: conector gris y luz cian
        n = at(p["neck"], up, 1.6 * S)
        disco_o(img, n, 1.8 * S, G2)
        disco(img, n, 0.9 * S, CY)
        if p.get("chispas"):
            for dx, dy in ((-2, -3), (2, -4), (0, -5)):
                pixel(img, n[0] + dx * S, n[1] + dy * S, CY_L)
    # pierna y brazo de adelante
    pierna(img, f, FRONT)
    brazo(img, f, FRONT, p["canon"])
    # núcleo del pecho: marco gris y luz (se ve siempre, como en los dibujos)
    c = at(at(hip, up, 10.0 * S), 90 - p["lean"], (1.8 - 1.8 * p["frente"]) * S)
    disco_o(img, c, 2.0 * S, G1)
    disco(img, c, 1.25 * S, CORE)
    pixel(img, c[0] - 1, c[1] - 1, CY_L)
    for fx in p["extra"]:
        fx(img, p, "adelante")
    # contorno exterior
    m = img > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    img[o & ~m] = OUT
    return img

def casco(img, c, lean, escala=1.0, yy=None, xx=None, borde=1.55, giro=0.0):
    """Casco de SERA: crema, mentón gris, visor cian hacia adelante (giro 1 = mirando a la cámara).
    Sirve también para la cabeza dron."""
    hx, hy = c
    YYc = YY if yy is None else yy
    XXc = XX if xx is None else xx
    a = math.radians(lean * 0.6)
    ex = ((XXc - hx) * math.cos(a) + (YYc - hy) * math.sin(a)) / (4.0 * escala)
    ey = (-(XXc - hx) * math.sin(a) + (YYc - hy) * math.cos(a)) / (4.7 * escala)
    rr = ex * ex + ey * ey
    img[rr < borde] = OUT
    casco = rr < 1
    img[casco] = CR
    img[casco & ((ex + 0.3) ** 2 + (ey + 0.5) ** 2 < 0.2)] = CR_L
    img[casco & (ex < -0.5 - 0.4 * giro) & (ey > -0.1)] = CR_D
    lo, hi = -0.05 - 0.8 * giro, 2.0 - 1.2 * giro
    img[casco & (ex > 0.15 - 0.6 * giro) & (ex < hi) & (ey > 0.38)] = G3              # mentón
    visor = casco & (ex > lo) & (ex < hi) & (ey > -0.48) & (ey <= 0.38)
    img[visor] = CY
    img[visor & (ey < -0.22)] = CY_L
    img[visor & ((ex > 0.8 - 0.1 * giro) | (ey > 0.2))] = CY_D
    if giro < 0.7:                                                                     # oreja
        ox = hx - math.cos(a) * (1.4 - 1.2 * giro) * escala
        img[(np.hypot(XXc - ox, YYc - (hy + 0.3)) < 0.9 * escala)] = G2

# --- efectos (polvo, estela) ---------------------------------------------------------------------------------------
def polvo(lado):
    def fx(img, p, capa):
        if capa != "adelante": return
        x0 = p[lado]["toe"][0]
        for dx, dy, r, c in ((-3, -1, 1.3, G3), (-6, -2, 1.0, CR_L), (-1, -2.5, 0.8, CR), (-8, 0, 0.7, G3)):
            disco(img, (x0 + dx * S, OY - 0.5 + dy * S), r * S, c)
    return fx

def estela(img, p, capa):
    if capa != "atras": return
    y0 = p["mid"][1]
    for dy, n, c in ((-4, 16, CY_L), (-1, 21, CY), (2, 18, CY), (5, 12, CY_D)):
        x1 = int(p["hip"][0]) - 5
        for x in range(max(0, x1 - n), x1):
            pixel(img, x, y0 + dy, c)

# --- animaciones ---------------------------------------------------------------------------------------------------
# Ciclos de paso por fase u (0..1) de cada pierna: la pierna de adelante va en u, la de atrás en u + 0.5.
# u = 0.25: pie más adelante (apoya el talón); 0.25-0.75: apoyo (la pierna va hacia atrás, rodilla casi recta);
# 0.75-1.25: vuelo de la pierna (rodilla doblada, la puntera mira abajo y después sube para apoyar).
def tramo(u, puntos):
    xs = [x for x, _ in puntos]; ys = [y for _, y in puntos]
    return float(np.interp(u % 1.0, xs + [1.0 + xs[0]], ys + [ys[0]]))

def paso_pierna(u, amp, rod_vuelo, apoyo=(0.25, 0.75)):
    a0, a1 = apoyo
    th = amp * math.sin(2 * math.pi * u)
    rod = tramo(u, [(0.0, rod_vuelo), (a0, 5), (a0 + 0.1, 13), ((a0 + a1) / 2, 7), (a1, 14),
                    (a1 + 0.12, rod_vuelo * 0.8)])
    pie = tramo(u, [(0.0, 80), (a0, 104), (a0 + 0.08, 90), (a1 - 0.12, 90), (a1, 58), (a1 + 0.1, 52)])
    dedo = tramo(u, [(0.0, 0), (a1 - 0.12, 0), (a1, 30), (a1 + 0.06, 30), (a1 + 0.14, 0)])
    return th, rod, pie, dedo

def quieto(k):
    # respira: el pecho sube y baja, los hombros acompañan, la cabeza sigue con un poco de retraso
    t = 2 * math.pi * k / 8
    r = 0.5 - 0.5 * math.cos(t)
    return pose(bob=0.25 * r, fthigh=8, fknee=6 + 2 * r, bthigh=-8, bknee=4 + 2 * r, farm=6 + 2 * r,
                barm=-5 - 2 * r, felb=14 - 3 * r, belb=14 - 3 * r, resp=r, head=-2 * math.sin(t - 0.9),
                fmun=10, bmun=10, pelvis=1.0)

def camina(k, brazo=None, retro=0.0):
    u = k / 12
    th, kn, pf, df = paso_pierna(u, 22, 48)
    tb, kb, pb, db = paso_pierna(u + 0.5, 22, 48)
    s = math.sin(2 * math.pi * u)
    # la cadera baja cuando las piernas están abiertas y sube al cruzarse; el brazo opuesto acompaña con retraso
    bob = 0.7 * abs(s) - 0.3
    return pose(lean=4 + abs(s), bob=bob, fthigh=th, fknee=kn, bthigh=tb, bknee=kb, fpie=pf, bpie=pb,
                fdedo=df, bdedo=db, farm=-20 * s if brazo is None else brazo,
                felb=14 + 10 * max(0, -math.sin(2 * math.pi * u - 0.7)) if brazo is None else 0,
                canon=brazo is not None, dos_manos=brazo is not None, retro=retro,
                barm=20 * s, belb=14 + 10 * max(0, math.sin(2 * math.pi * u - 0.7)),
                fmun=8, bmun=8, pelvis=4 * s, frente=0.12 * abs(s), head=1.5 * math.cos(4 * math.pi * u - 1.0))

def corre(k, brazo=None, retro=0.0):
    u = k / 10
    ap = (0.28, 0.6)
    th, kn, pf, df = paso_pierna(u, 44, 105, ap)
    tb, kb, pb, db = paso_pierna(u + 0.5, 44, 105, ap)
    th += 6; tb += 6
    s = math.sin(2 * math.pi * u)
    # baja al apoyar cada pie (u = 0.44 y 0.94) y vuela entre pasos
    bob = 1.4 * math.cos(4 * math.pi * (u - 0.44))
    fa, fe = (-38 * s, 80 + 14 * math.sin(2 * math.pi * u - 0.8)) if brazo is None else (brazo, 0)
    return pose(hip_h=20.5, lean=15, bob=bob, fthigh=th, bthigh=tb, fknee=kn, bknee=kb, fpie=pf, bpie=pb,
                fdedo=df, bdedo=db, farm=fa, felb=fe, barm=38 * s, belb=80 - 14 * math.sin(2 * math.pi * u - 0.8),
                fmun=-10, bmun=-10, canon=brazo is not None, retro=retro, pelvis=6 * s, frente=0.18 * abs(s),
                head=-3 + 3 * math.cos(4 * math.pi * u - 1.2))

def derrape(k):
    # frena con el pie de adelante plantado, cuerpo echado hacia atrás, polvo levantado
    return pose(hip_h=18, lean=-12 + 6 * k, fthigh=40, fknee=14, bthigh=-20, bknee=60, farm=50, felb=30,
                barm=-30, belb=40, fpie=106, bpie=60, bdedo=30, extra=(polvo("f"),), fmun=-20, head=6 - 4 * k)

# --- animaciones de paso entre estados ------------------------------------------------------------------------------
def arranca(k):
    # de quieta a andar: el peso se va adelante y el pie de atrás despega el talón
    return pose(lean=7 + 4 * k, bob=0.3 * k, fthigh=8 + 12 * k, fknee=10 + 20 * k, bthigh=-10 - 10 * k,
                bknee=8 + 6 * k, bpie=72 - 14 * k, bdedo=18 + 12 * k, farm=-6 - 10 * k, felb=16,
                barm=6 + 10 * k, belb=16, fmun=8, bmun=8, head=2 + k, pelvis=2)

def frena(k):
    # de correr a quieta: planta el pie, el cuerpo se va atrás y vuelve
    if k == 0:
        return pose(hip_h=19, lean=-4, fthigh=34, fknee=16, bthigh=-22, bknee=40, fpie=104, bpie=60, bdedo=28,
                    farm=40, felb=34, barm=-24, belb=40, fmun=-10, head=6, extra=(polvo("f"),))
    if k == 1:
        return pose(hip_h=19.5, lean=2, fthigh=20, fknee=22, bthigh=-12, bknee=30, bpie=76, bdedo=12,
                    farm=22, felb=26, barm=-14, belb=30, head=3)
    return pose(hip_h=20.5, lean=4, fthigh=10, fknee=12, bthigh=-9, bknee=10, farm=10, felb=18, barm=-7,
                belb=16, fmun=10, bmun=10, head=-1)

def gira(k):
    # se da vuelta: primero de frente a la cámara, después tres cuartos; el sprite ya mira al lado nuevo
    f = (1.0, 0.5)[k]
    return pose(frente=f, giro=f, fthigh=6 - 4 * f, bthigh=-6 + 4 * f, fknee=6, bknee=6, farm=8 + 8 * f,
                barm=-8 - 8 * f, felb=10, belb=10, fmun=6, bmun=6, lean=3 - 2 * f, head=0)

def despega(k):
    # del suelo al aire: empuja con las piernas y sube los brazos
    if k == 0:
        return pose(hip_h=18.5, lean=10, fthigh=26, fknee=46, bthigh=-4, bknee=34, bpie=70, bdedo=20,
                    farm=50, felb=30, barm=-30, belb=30, head=2)
    # ya en el aire: recoge las rodillas hacia la pose de sentada y acerca los brazos al cuerpo
    return pose(hip_h=22, lean=8, fthigh=52, fknee=62, bthigh=34, bknee=58, fpie=66, bpie=60, farm=24,
                felb=50, barm=-6, belb=56, head=2, fmun=10, bmun=10)

def aterriza_suave(k):
    # cae sin golpe: dobla las rodillas para amortiguar y se endereza
    if k == 0:
        return pose(hip_h=17, lean=10, fthigh=44, fknee=72, bthigh=8, bknee=60, farm=36, felb=36, barm=-24,
                    belb=36, head=5, fmun=-10)
    return pose(hip_h=19.5, lean=6, fthigh=24, fknee=36, bthigh=-4, bknee=26, farm=18, felb=24, barm=-12,
                belb=24, head=2)

def sube(k):
    # subiendo (16 dic, pedido de Edwin): pose recogida, como si fuera a sentarse; rodillas al frente y arriba,
    # brazos pegados al cuerpo con los antebrazos hacia adelante
    return pose(hip_h=22, lean=10 - k, fthigh=84 + 3 * k, fknee=96 + 4 * k, bthigh=70 + 3 * k, bknee=92 + 4 * k,
                farm=18 + 2 * k, felb=58, barm=4, belb=62, fpie=74, bpie=70, head=4, fmun=10, bmun=10,
                pelvis=2, frente=0.05)

def cae(k):
    # bajando: sigue sentada en el aire y va soltando las piernas hacia el piso
    return pose(hip_h=22, lean=8 - k, fthigh=76 - 8 * k, fknee=92 - 12 * k, bthigh=62 - 7 * k, bknee=88 - 10 * k,
                farm=22 + 3 * k, felb=52 - 4 * k, barm=6, belb=56, fpie=80 + 4 * k, bpie=76, head=5, fmun=10,
                bmun=10, pelvis=2, frente=0.05)

# --- salto giratorio (16 dic, pedido de Edwin) ----------------------------------------------------------------------
def rotar(p, rot, alto=28.0):
    """Gira toda la pose rot grados en el plano de la pantalla (+ = vuelta hacia adelante) alrededor del centro
    de sus articulaciones, y deja ese centro a 'alto' píxeles sobre los pies (el medio de la caja de 56)."""
    puntos = [("", k) for k in ("hip", "neck", "mid", "sh", "head", "boca")]
    puntos += [(lado, k) for lado in ("f", "b") for k in ("sh", "hip", "knee", "ank", "talon", "planta", "toe",
                                                          "elb", "hand", "palma")]
    def get(l, k): return p[l][k] if l else p[k]
    def put(l, k, v):
        if l: p[l][k] = v
        else: p[k] = v
    xs = [get(l, k) for l, k in puntos]
    cx = sum(x for x, _ in xs) / len(xs); cy = sum(y for _, y in xs) / len(xs)
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    for (l, k), (x, y) in zip(puntos, xs):
        dx, dy = x - cx, y - cy
        put(l, k, (OX + ca * dx - sa * dy, OY - alto + sa * dx + ca * dy))
    # los ángulos que usa el dibujo (cabeza, hombreras, cañón) giran igual
    p["rot"] = p.get("rot", 0) + rot
    for l in ("f", "b"):
        p[l]["ang"] -= rot; p[l]["brazo"] -= rot
    return p

def salto_giro(k):
    # hecha un ovillo: rodillas al pecho y brazos abrazando las piernas; da una vuelta entera en 8 cuadros
    p = pose(hip_h=22, lean=38, fthigh=128, fknee=158, bthigh=122, bknee=156, farm=34, felb=56, barm=22,
             belb=60, fpie=40, bpie=40, head=12, fmun=30, bmun=30, pelvis=3)
    return rotar(p, 45 * k)

def aterriza(k):
    return pose(hip_h=13, lean=18, fthigh=78, fknee=128, bthigh=30, bknee=115, farm=40, felb=40, barm=-20,
                belb=40, fx=-1, extra=(polvo("f"), polvo("b")), head=8, fmun=20, bpie=70, bdedo=20)

GOLPE = (0.0, 1.0, 0.45)       # apuntando sin moverse: en reposo, el culatazo y la vuelta

def agachado(k, brazo=None):
    fa, fe = (brazo, 0) if brazo is not None else (30, 35)
    return pose(hip_h=12, lean=12, fthigh=82, fknee=140, bthigh=38, bknee=125, farm=fa, felb=fe,
                barm=0, belb=40, fx=-1, canon=brazo is not None, dos_manos=brazo is not None, retro=GOLPE[k], bpie=70, bdedo=20, fmun=10)

def apunta(ang):
    return lambda k: pose(fthigh=14, fknee=8, bthigh=-14, bknee=4, farm=ang, felb=0, barm=-12, belb=25,
                          lean=-2 if ang >= 135 else (6 if ang < 90 else 2), bmun=10, pelvis=1,
                          head=-10 if ang >= 135 else (8 if ang < 90 else 0), canon=True, dos_manos=True, retro=GOLPE[k])

def pared_pose(k):
    # se desliza contra una pared a la derecha: mano y pie apoyados, la otra pierna suelta
    return pose(hip_h=22, lean=6, fthigh=60, fknee=70, bthigh=10 + 4 * k, bknee=35, farm=150, felb=-20, barm=-40,
                belb=30, fpie=120, fmun=40, bpie=60, head=-4)

def dash(k):
    return pose(hip_h=17, lean=38, bob=0.5 * k, fthigh=55, fknee=70, bthigh=-50, bknee=40, farm=-50, felb=40,
                barm=-70, belb=30, head=-12, extra=(estela,), bpie=40, fpie=70, fmun=-20, bmun=-20)

def apunta_abajo(k):
    # en el aire, piernas recogidas, el cañón hacia el suelo
    return pose(hip_h=26, lean=4, fthigh=-12, fknee=75, bthigh=-34, bknee=70, farm=12, felb=0, barm=-60, belb=30,
                head=24, canon=True, dos_manos=True, retro=GOLPE[k] * 0.55, fx=-2, fpie=60, bpie=55)

def pared(k):
    p = pared_pose(k)
    if k: p["extra"] = (chispa_pared,)
    return p

def chispa_pared(img, p, capa):
    # roce contra la pared: puntitos crema bajo el pie de adelante
    if capa != "adelante": return
    x, y = p["f"]["toe"]
    for dx, dy, c in ((1, 4, CR_L), (0, 8, CR), (2, 11, G3), (1, 14, G3)):
        pixel(img, x + dx, y + dy, c)

def barrida(k):
    # de panza y de cabeza hacia adelante, piernas estiradas atrás, rayas de velocidad
    return pose(hip_h=7 + 0.5 * k, lean=64, fthigh=-78, fknee=-30, bthigh=-72, bknee=-50, farm=100, felb=-10,
                barm=100, belb=0, head=-60, fx=-3, fpie=170, bpie=170, extra=(rayas,))

def rayas(img, p, capa):
    if capa != "atras": return
    for y, x0, n, c in ((OY - 5, 2, 13, CR_L), (OY - 11, 7, 9, G3), (OY - 2, 0, 8, G3)):
        for x in range(x0, x0 + n):
            pixel(img, x, y, c)

def bola(k):
    import sera3d                               # desde el 16 dic la esfera también es 3D (sera3d.esfera)
    return sera3d.esfera(k)

def bola2d(k):
    # esfera cerrada (dibujo 2D anterior): placas crema alrededor, engranajes grises a la vista y el núcleo cian; gira con k
    img = np.zeros((FH, FW), np.uint8)
    r = 7.0 * S
    cx, cy = OX + 0.0, OY + 1 - r
    d = np.hypot(XX - cx, YY - cy)
    ang = np.degrees(np.arctan2(YY - cy, XX - cx)) + 45 * k
    img[d < r + 1] = OUT
    placa = (d < r) & (d >= r - 2.2 * S)
    junta = (np.abs(((ang % 90) - 45)) < 6) & placa
    img[placa] = CR
    img[placa & (YY - cy < -(XX - cx) * 0.6 - 3)] = CR_L
    img[placa & (YY - cy > -(XX - cx) * 0.6 + 4)] = CR_D
    img[junta] = G2
    dentro = d < r - 2.2 * S
    img[dentro] = G1
    # engranaje: dientes alrededor del centro
    diente = dentro & (d > 2.5 * S) & (np.abs(((ang * 2) % 60) - 30) < 12)
    img[diente] = G3
    img[dentro & (d < 2.6 * S)] = G2
    img[d < 1.4 * S] = CORE
    pixel(img, cx - 0.5, cy - 0.5, CY_L)
    return img, (0, int(round(cy - OY - 1)))

def desacople(k):
    # 0: se agacha un poco, 1: la cabeza salta con chispas, 2: cuerpo sin cabeza que se endereza
    base = dict(hip_h=18 + 1.5 * k, lean=10 - 3 * k, fthigh=40, fknee=60, bthigh=-10, bknee=40, farm=30,
                felb=40, barm=-20, belb=40, fmun=20)
    if k == 0: return pose(**base)
    if k == 1:
        p = pose(cabeza=(1, -7), **base)
        p["extra"] = (chispas_cuello,)
        return p
    p = pose(cabeza=None, **base); p["chispas"] = True
    return p

def chispas_cuello(img, p, capa):
    if capa != "adelante": return
    x, y = at(p["neck"], 180 - p["lean"], 2 * S)
    for dx, dy, c in ((-4, -3, CY_L), (4, -4, CY_L), (-1, -5, CY), (3, 0, CY)):
        pixel(img, x + dx, y + dy, c)

def inerte(k):
    # de pie sin cabeza, brazos caídos, un poco encorvado; la luz del cuello parpadea
    p = pose(hip_h=20.5, lean=9, fthigh=8, fknee=8, bthigh=-6, bknee=6, farm=8, felb=8, barm=-2, belb=10,
             cabeza=None, fmun=25, bmun=25, pelvis=2)
    p["chispas"] = k == 1
    return p

def defensa(k):
    # el cuerpo solo apunta y dispara (Guardia II)
    p = pose(fthigh=14, fknee=8, bthigh=-14, bknee=4, farm=90, felb=0, barm=-12, belb=25, lean=4, canon=True,
             dos_manos=True, cabeza=None)
    p["chispas"] = True
    return p

def propulsor(img, p, capa):
    if capa != "atras": return
    for lado in ("f", "b"):
        x, y = p[lado]["ank"]
        for dy, r, c in ((3, 1.6, CY_L), (5, 1.4, CY), (8, 1.0, CY_D)):
            disco(img, (x, y + dy), r * S, c)

def ascenso(k):
    # sube por el cable: brazos arriba, piernas juntas, chorros cian en los pies
    p = pose(hip_h=26 - k * 0.5, lean=0, fthigh=4, fknee=6, bthigh=-4, bknee=6, farm=172, felb=4, barm=-172,
             belb=-4, cabeza=None, fpie=60, bpie=60, extra=(propulsor,), fmun=-10, bmun=10)
    p["chispas"] = True
    return p

def colgado(k):
    # colgada del riel con las dos manos; las piernas se balancean al avanzar
    s = 6 if k else -6
    return pose(hip_h=21, lean=0, fthigh=10 + s, fknee=14, bthigh=-6 + s, bknee=18, farm=175, felb=0,
                barm=-175, belb=0, head=-6, fpie=50, bpie=50)

def golpe(k):
    # sacudida: echada hacia atrás, brazos abiertos
    return pose(hip_h=20, lean=-18, fthigh=24, fknee=30, bthigh=-24, bknee=40, farm=120, felb=40, barm=-110,
                belb=40, head=-14, fpie=110, fmun=-30, bmun=-30)

def apagado(k):
    if k == 0:   # cae de rodillas
        return pose(hip_h=11, lean=20, fthigh=90, fknee=170, bthigh=70, bknee=165, farm=20, felb=10, barm=-10,
                    belb=10, head=30, fx=-1, fmun=30, bmun=30)
    return pose(hip_h=6, lean=60, fthigh=100, fknee=175, bthigh=85, bknee=172, farm=60, felb=20, barm=40,
                belb=20, head=40, fx=-4, fmun=30, bmun=30)

# Cada animación: nombre, función, cuadros, espera de cada cuadro (en cuadros de pantalla) y qué hace al terminar:
# "repite", "queda" (se queda en el último) o el nombre de la animación que sigue. Las esperas de caminar, correr,
# la esfera y el riel no se usan: esos cuadros los marca la distancia recorrida para que los pies no patinen.
ANIMS = [
    ("QUIETO", quieto, 8, [10, 8, 8, 10, 12, 8, 8, 12], "repite"),
    ("CAMINA", camina, 12, [3] * 12, "repite"),
    ("CORRE", corre, 10, [3] * 10, "repite"),
    ("DERRAPE", derrape, 2, [3, 3], "queda"),
    ("SUBE", sube, 3, [5, 6, 8], "queda"),
    ("CAE", cae, 3, [6, 7, 8], "repite"),
    ("ATERRIZA", aterriza, 1, [6], "queda"),
    ("AGACHADO", agachado, 1, [1], "queda"),
    ("APUNTA", apunta(90), 3, [1, 1, 1], "queda"),
    ("APUNTA_DIAG_ARR", apunta(135), 3, [1, 1, 1], "queda"),
    ("APUNTA_ARRIBA", apunta(170), 3, [1, 1, 1], "queda"),
    ("APUNTA_DIAG_ABA", apunta(45), 3, [1, 1, 1], "queda"),
    ("CORRE_APUNTA", lambda k: corre(k, 90), 10, [3] * 10, "repite"),
    ("CORRE_DIAG_ARR", lambda k: corre(k, 135), 10, [3] * 10, "repite"),
    ("CORRE_DIAG_ABA", lambda k: corre(k, 45), 10, [3] * 10, "repite"),
    ("AGACHADO_APUNTA", lambda k: agachado(k, 90), 3, [1, 1, 1], "queda"),
    ("PARED", pared, 2, [8, 8], "repite"),
    ("DASH", dash, 2, [4, 4], "repite"),
    ("APUNTA_ABAJO", apunta_abajo, 3, [1, 1, 1], "queda"),
    ("BARRIDA", barrida, 2, [4, 4], "repite"),
    ("BOLA", bola, 4, [4] * 4, "repite"),
    ("DESACOPLE", desacople, 3, [6, 6, 6], "queda"),
    ("INERTE", inerte, 2, [32, 32], "repite"),
    ("DEFENSA", defensa, 1, [1], "queda"),
    ("ASCENSO", ascenso, 2, [4, 4], "repite"),
    ("COLGADO", colgado, 2, [8, 8], "repite"),
    ("GOLPE", golpe, 1, [1], "queda"),
    ("APAGADO", apagado, 2, [12, 1], "queda"),
    ("ARRANCA", arranca, 2, [4, 4], "CAMINA"),
    ("FRENA", frena, 3, [4, 5, 6], "QUIETO"),
    ("GIRA", gira, 2, [3, 3], "QUIETO"),
    ("DESPEGA", despega, 2, [2, 3], "SUBE"),
    ("ATERRIZA_SUAVE", aterriza_suave, 2, [3, 4], "QUIETO"),
    ("SALTO_GIRO", salto_giro, 8, [3] * 8, "repite"),
    ("CAMINA_APUNTA", lambda k: camina(k, 90), 12, [3] * 12, "repite"),
    ("CAMINA_DIAG_ARR", lambda k: camina(k, 135), 12, [3] * 12, "repite"),
    ("CAMINA_DIAG_ABA", lambda k: camina(k, 45), 12, [3] * 12, "repite"),
    # el mismo paso con el culatazo: el dibujo del pie es igual, así el disparo no corta la caminata
    ("CAMINA_TIRA", lambda k: camina(k, 90, 1.0), 12, [3] * 12, "repite"),
    ("CAMINA_TIRA_ARR", lambda k: camina(k, 135, 1.0), 12, [3] * 12, "repite"),
    ("CAMINA_TIRA_ABA", lambda k: camina(k, 45, 1.0), 12, [3] * 12, "repite"),
    ("CORRE_TIRA", lambda k: corre(k, 90, 1.0), 10, [3] * 10, "repite"),
    ("CORRE_TIRA_ARR", lambda k: corre(k, 135, 1.0), 10, [3] * 10, "repite"),
    ("CORRE_TIRA_ABA", lambda k: corre(k, 45, 1.0), 10, [3] * 10, "repite"),
]

# --- cabeza dron (16x16, hoja aparte) ------------------------------------------------------------------------------
DW = 16
DYY, DXX = np.mgrid[0:DW, 0:DW].astype(np.float64) + 0.5

def dron_cuadro(ang, llama, enganche=False):
    img = np.zeros((DW, DW), np.uint8)
    c = (8.0, 8.0)
    if llama:   # propulsor detrás (a la izquierda cuando mira a la derecha), si no está girando
        for x, r, col in ((3.2, 1.6, CY_L), (1.8, 1.2, CY), (0.8, 0.8, CY_D)):
            img[np.hypot(DXX - x, DYY - (10.5 + (llama - 1) * 0.5)) < r] = col
    casco(img, c, ang / 0.6, escala=1.38, yy=DYY, xx=DXX, borde=1.0)
    # conector del cuello (gris) bajo el mentón, girado con la cabeza
    a = math.radians(ang)
    nx, ny = 8 - math.sin(a) * 6.6, 8 + math.cos(a) * 6.6
    img[np.hypot(DXX - nx, DYY - ny) < 1.6] = G2
    if enganche:  # luz del cable hacia abajo
        img[13:16, 7:9] = CY_L
    m = img > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    img[o & ~m] = OUT
    return img

def dron_hoja():
    cuadros = [dron_cuadro(0, 1), dron_cuadro(0, 2), dron_cuadro(90, 0), dron_cuadro(180, 0),
               dron_cuadro(270, 0), dron_cuadro(0, 0), dron_cuadro(0, 0, True)]
    return np.concatenate(cuadros, axis=1)

def _png(sheet, pal, path):
    im = Image.fromarray(sheet, "P"); im.putpalette([c for col in pal for c in col])
    im.save(path, bits=4, optimize=False)
    return im

def build():
    import sera3d                               # el cuerpo se arma en 3D (tools/art/sera3d.py) desde el 16 dic
    dibujo = sera3d.dibujar
    rows = len(ANIMS)
    sheet = np.zeros((rows * FH, MAXC * FW), np.uint8)
    bocas = []
    nombres = [a[0] for a in ANIMS]
    for r, (nombre, fn, n, esperas, sig) in enumerate(ANIMS):
        assert n <= MAXC and len(esperas) == n, nombre
        assert sig in ("repite", "queda") or sig in nombres, nombre
        fila = []
        for k in range(n):
            p = fn(k)
            if isinstance(p, tuple):
                img, boca = p
                sheet[r*FH:(r+1)*FH, k*FW:(k+1)*FW] = img
                fila.append(boca)
                continue
            sheet[r*FH:(r+1)*FH, k*FW:(k+1)*FW] = dibujo(p)
            bx, by = p["boca"]
            fila.append((int(round(bx - OX)), int(round(by - OY))))
        bocas.append(fila)
    _png(sheet, PAL_A, os.path.join(ROOT, "res/sprite/sera.png"))
    dron = sera3d.dron_hoja()                   # la cabeza dron con el mismo casco 3D
    _png(dron, PAL_A, os.path.join(ROOT, "res/sprite/dron.png"))
    # vista previa: paleta A y paleta B una debajo de la otra, con el nombre de cada fila
    os.makedirs(os.path.join(ROOT, "docs/img"), exist_ok=True)
    fondo = (22, 30, 44)
    def rgb(pal):
        lut = np.array([fondo] + pal[1:], np.uint8)
        return Image.fromarray(lut[sheet])
    z = 2
    a, bimg = rgb(PAL_A), rgb(PAL_B)
    W, H = sheet.shape[1] * z, sheet.shape[0] * z
    prev = Image.new("RGB", (140 + W * 2 + 24, H + 28), (10, 14, 22))
    prev.paste(a.resize((W, H), Image.NEAREST), (140, 28))
    prev.paste(bimg.resize((W, H), Image.NEAREST), (140 + W + 24, 28))
    d = ImageDraw.Draw(prev)
    d.text((140, 8), "PALETA A (normal)", fill=(200, 240, 255))
    d.text((140 + W + 24, 8), "PALETA B (danado)", fill=(255, 200, 190))
    for r, an in enumerate(ANIMS):
        d.text((6, 28 + r * FH * z + FH * z // 2 - 6), an[0], fill=(200, 210, 220))
    prev.save(os.path.join(ROOT, "docs/img/sera_hoja.png"))
    with open(os.path.join(ROOT, "inc/core/sera_anim.h"), "w") as f:
        f.write("/* Generado por tools/art/sera.py: no editar a mano. */\n#pragma once\n\n")
        f.write(f"#define SERA_FW {FW}\n#define SERA_FH {FH}\n#define SERA_OX {OX}\n#define SERA_OY {OY + 1}\n")
        f.write(f"#define SERA_MAXC {MAXC}\n#define SIG_REPITE 255\n#define SIG_QUEDA 254\n\n")
        f.write("enum {\n" + "".join(f"    ANIM_{a[0]} = {i},\n" for i, a in enumerate(ANIMS)) +
                f"    ANIM_TOTAL = {len(ANIMS)}\n}};\n\n")
        f.write("static const unsigned char sera_cuadros[ANIM_TOTAL] = {" +
                ", ".join(str(a[2]) for a in ANIMS) + "};\n\n")
        f.write("/* cuadros de pantalla que dura cada dibujo */\n")
        f.write("static const unsigned char sera_espera[ANIM_TOTAL][SERA_MAXC] = {\n")
        for a in ANIMS:
            f.write("    {" + ", ".join(str(x) for x in a[3]) + f"}},   /* {a[0]} */\n")
        f.write("};\n\n/* al terminar: SIG_REPITE, SIG_QUEDA o la animación que sigue */\n")
        f.write("static const unsigned char sera_sig[ANIM_TOTAL] = {\n")
        for a in ANIMS:
            s = {"repite": "SIG_REPITE", "queda": "SIG_QUEDA"}.get(a[4], f"ANIM_{a[4]}")
            f.write(f"    {s},   /* {a[0]} */\n")
        f.write("};\n\n")
        f.write("/* punto de disparo (boca del cañón, o la mano si no hay cañón) respecto de los pies,\n"
                "   mirando a la derecha: {dx, dy} */\n")
        f.write("static const signed char sera_mano[ANIM_TOTAL][SERA_MAXC][2] = {\n")
        for fila in bocas:
            f.write("    {" + ", ".join(f"{{{x},{y}}}" for x, y in fila) + "},\n")
        f.write("};\n")
    return PAL_A, PAL_B

if __name__ == "__main__":
    build(); print("listo")
