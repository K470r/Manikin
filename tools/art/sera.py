#!/usr/bin/env python3
"""SERA: maniquí robótico articulado, dibujado desde un esqueleto propio.

Aspecto según los dibujos de Edwin (16 dic): humanoide blanco hueso/crema con piezas gris oscuro (cuello,
cintura, hombros, codos, rodillas, manos), casco redondeado con visor cian, núcleo cian en el pecho y un cañón
dorado en el brazo cuando apunta. Dos paletas: A (normal) y B (dañado). Los cuadros los genera este script; no hay
arte copiado de ningún otro juego.

Cada pose es una lista de ángulos de articulaciones. El script dibuja las piezas con sombreado según el lado y
exporta:

  res/sprite/sera.png     hoja de 48x56 por cuadro: una fila por animación, hasta 8 cuadros por fila
  inc/core/sera_anim.h    números de animación, cuadros por animación y el punto de disparo (boca del cañón)
                          de cada cuadro, respecto de los pies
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
PAL_A = [g(0,0,0), g(0,0,1), g(1,1,1), g(2,2,2), g(3,3,4), g(5,4,3), g(6,6,5), g(7,7,6),
         g(0,3,5), g(1,6,7), g(5,7,7), g(5,3,1), g(7,6,2), g(1,6,7), g(7,4,0), g(4,1,6)]
# B (dañado): crema sucio, gris más cálido, núcleo rojo
PAL_B = list(PAL_A)
PAL_B[G3] = g(3,2,2); PAL_B[CR_D] = g(4,3,2); PAL_B[CR] = g(5,5,4); PAL_B[CR_L] = g(6,6,5)
PAL_B[CY] = g(1,5,6); PAL_B[CORE] = g(7,1,0)

FRONT = (CR_D, CR, CR_L)       # piezas de adelante
BACK = (G3, CR_D, CR)          # las de atrás, más apagadas
GRIS = (G1, G2, G3)
ORO = (GD_D, GD, CR_L)

FW, FH = 48, 56
OX, OY = 24, 55                # pies (centro) dentro del cuadro

# --- pose -> puntos ------------------------------------------------------------------------------------------------
def at(p, ang, n):   # desde p, n píxeles en ángulo ang (0 = abajo, + = adelante)
    a = math.radians(ang)
    return (p[0] + math.sin(a) * n, p[1] + math.cos(a) * n)

def pose(hip_h=21, lean=3, bob=0, fthigh=0, fknee=0, bthigh=0, bknee=0, farm=8, felb=10, barm=-8, belb=10,
         head=0, fx=0, frente=0.0, fpie=90, bpie=90, canon=False, extra=(), cabeza=(0, 0)):
    hip = (OX + fx, OY - hip_h + bob)
    # lean > 0 inclina el torso hacia adelante (+x); head > 0 baja la cabeza hacia adelante
    neck = at(hip, 180 - lean, 13.5)
    mid = at(hip, 180 - lean, 6)
    sh = at(neck, -lean, 1.8)
    headc = at(neck, 180 - lean - head * 0.5, 5.8)
    P = {}
    bs, fs = -2.0 - 2.5 * frente, 2.0 + 3.0 * frente
    for side, th, kn, ar, el, dsh, dhp, pie in (
            ("b", bthigh, bknee, barm, belb, (bs, 0.5 * (1 - frente)), -1.5 - frente, bpie),
            ("f", fthigh, fknee, farm, felb, (fs, 0.0), 1.5 + frente, fpie)):
        shs = (sh[0] + dsh[0], sh[1] + dsh[1])
        hps = (hip[0] + dhp, hip[1])
        knee = at(hps, th, 10.5)
        ank = at(knee, th - kn, 9.5)
        toe = at(ank, pie, 3.6)
        elb = at(shs, ar, 7.5)
        hand = at(elb, ar + el, 6.5)
        P[side] = dict(sh=shs, hip=hps, knee=knee, ank=ank, toe=toe, elb=elb, hand=hand, ang=ar + el)
    if cabeza is not None: headc = (headc[0] + cabeza[0], headc[1] + cabeza[1])
    d = dict(hip=hip, neck=neck, mid=mid, sh=sh, head=headc, lean=lean, lean_cabeza=lean + head, canon=canon, extra=extra,
             con_cabeza=cabeza is not None, **P)
    f = P["f"]
    d["boca"] = at(f["hand"], f["ang"], 7.5) if canon else f["hand"]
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
    capo(img, s["sh"], s["elb"], 1.7, ramp)
    capo(img, s["elb"], s["hand"], 1.6, ramp)
    disco(img, s["elb"], 1.3, G2)
    if canon:
        a = s["ang"]
        base = at(s["hand"], a, -2.0); punta = at(s["hand"], a, 6.5)
        capo(img, base, punta, 2.2, ORO)
        capsula(img, at(s["hand"], a, 3.0), at(s["hand"], a, 3.8), 2.3, (G1, G2, G2))    # aro
        disco(img, punta, 1.6, G1)
        disco(img, at(punta, a, 0.5), 1.1, CY)
        pixel(img, *at(punta, a, 0.5), CY_L)
    disco_o(img, s["hand"], 1.5, G2)

def pierna(img, s, ramp):
    capo(img, s["hip"], s["knee"], 2.5, ramp)
    capo(img, s["knee"], s["ank"], 2.0, ramp)
    capo(img, s["ank"], s["toe"], 1.6, (G2, ramp[1], ramp[2]))
    disco_o(img, s["knee"], 1.6, G2)
    pixel(img, s["knee"][0] - 0.5, s["knee"][1] - 0.8, G3)

def dibujar(p):
    img = np.zeros((FH, FW), np.uint8)
    b, f = p["b"], p["f"]
    up = 180 - p["lean"]
    for fx in p["extra"]:
        fx(img, p, "atras")
    brazo(img, b, BACK)
    pierna(img, b, BACK)
    # pelvis crema, cintura gris angosta y segmentada, pecho crema ancho
    hip = p["hip"]
    capo(img, at(hip, up, 1.0), at(hip, up, 2.5), 3.4, FRONT)
    capsula(img, at(hip, up, 4.0), at(hip, up, 6.5), 2.4, (OUT, OUT, OUT))
    capsula(img, at(hip, up, 4.0), at(hip, up, 6.5), 1.8, GRIS)
    disco(img, at(hip, up, 5.0), 0.7, G1)
    capo(img, at(hip, up, 9.0), at(hip, up, 11.5), 4.0, FRONT)
    capo(img, at(p["sh"], -90 - p["lean"], 1.5), at(p["sh"], 90 - p["lean"], 2.5), 2.2, FRONT)   # hombros
    capsula(img, p["neck"], at(p["neck"], up, 1.8), 1.3, GRIS)
    if p["con_cabeza"]:
        casco(img, p["head"], p["lean_cabeza"])
    else:                                                               # cuello abierto: conector gris y luz cian
        n = at(p["neck"], up, 1.6)
        disco_o(img, n, 1.8, G2)
        disco(img, n, 0.9, CY)
        if p.get("chispas"):
            for dx, dy in ((-2, -3), (2, -4), (0, -5)):
                pixel(img, n[0] + dx, n[1] + dy, CY_L)
    # pierna y brazo de adelante
    pierna(img, f, FRONT)
    # pierna y brazo de adelante
    pierna(img, f, FRONT)
    disco_o(img, f["sh"], 2.2, CR)
    pixel(img, f["sh"][0] - 0.8, f["sh"][1] - 1.2, CR_L)
    disco(img, at(f["sh"], 0, 1.2), 1.0, G2)
    brazo(img, f, FRONT, p["canon"])
    # núcleo del pecho: marco gris y luz (se ve siempre, como en los dibujos)
    c = at(at(hip, up, 10.0), 90 - p["lean"], 1.8)
    cx, cy = int(c[0]), int(c[1])
    img[cy - 1:cy + 3, cx - 1:cx + 3] = G1
    img[cy:cy + 2, cx:cx + 2] = CORE
    pixel(img, cx, cy, CY_L)
    for fx in p["extra"]:
        fx(img, p, "adelante")
    # contorno exterior
    m = img > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    img[o & ~m] = OUT
    return img

def casco(img, c, lean, escala=1.0, yy=None, xx=None, borde=1.55):
    """Casco de SERA: crema, mentón gris, visor cian hacia adelante. Sirve también para la cabeza dron."""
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
    img[casco & (ex < -0.5) & (ey > -0.1)] = CR_D
    img[casco & (ex > 0.15) & (ey > 0.38)] = G3                        # mentón
    visor = casco & (ex > -0.05) & (ey > -0.48) & (ey <= 0.38)
    img[visor] = CY
    img[visor & (ey < -0.22)] = CY_L
    img[visor & ((ex > 0.8) | (ey > 0.2))] = CY_D
    img[(np.hypot(XXc - (hx - math.cos(a) * 1.4 * escala), YYc - (hy + 0.3)) < 0.9 * escala)] = G2   # oreja

# --- efectos (polvo, estela) ---------------------------------------------------------------------------------------
def polvo(lado):
    def fx(img, p, capa):
        if capa != "adelante": return
        x0 = p[lado]["toe"][0]
        for dx, dy, r, c in ((-3, -1, 1.3, G3), (-6, -2, 1.0, CR_L), (-1, -2.5, 0.8, CR), (-8, 0, 0.7, G3)):
            disco(img, (x0 + dx, OY - 0.5 + dy), r, c)
    return fx

def estela(img, p, capa):
    if capa != "atras": return
    y0 = p["mid"][1]
    for dy, n, c in ((-3, 12, CY_L), (-1, 16, CY), (1, 14, CY), (3, 9, CY_D)):
        x1 = int(p["hip"][0]) - 4
        for x in range(max(0, x1 - n), x1):
            pixel(img, x, y0 + dy, c)

# --- animaciones ---------------------------------------------------------------------------------------------------
def quieto(k):
    s = math.sin(k * math.pi / 2)
    return pose(bob=0.4 * (k % 2), fthigh=8, fknee=5, bthigh=-8, bknee=3, farm=6 + s, barm=-4 - s, felb=14,
                belb=14)

def camina(k):
    t = 2 * math.pi * k / 8
    s, c = math.sin(t), math.cos(t)
    return pose(lean=4, bob=-0.6 * abs(c), fthigh=22 * s, bthigh=-22 * s, fknee=8 + 28 * max(0, -c),
                bknee=8 + 28 * max(0, c), farm=-18 * s, felb=16, barm=18 * s, belb=16)

def corre(k, brazo=None):
    t = 2 * math.pi * k / 8
    s, c = math.sin(t), math.cos(t)
    fa, fe = (-34 * s, 70 + 10 * s) if brazo is None else (brazo, 0)
    return pose(hip_h=20, lean=14, bob=-1.3 * abs(c), fthigh=42 * s, bthigh=-42 * s,
                fknee=18 + 62 * max(0, -c), bknee=18 + 62 * max(0, c),
                farm=fa, felb=fe, barm=34 * s, belb=70, canon=brazo is not None)

def derrape(k):
    # frena con el pie de adelante plantado, cuerpo echado hacia atrás, polvo levantado
    return pose(hip_h=18, lean=-12 + 6 * k, fthigh=40, fknee=14, bthigh=-20, bknee=60, farm=50, felb=30,
                barm=-30, belb=40, fpie=100, extra=(polvo("f"),))

def sube(k):
    return pose(hip_h=21, lean=8, fthigh=75, fknee=100, bthigh=-12, bknee=45 + 10 * k, farm=110 + 10 * k,
                felb=25, barm=-45, belb=35)

def cae(k):
    return pose(hip_h=22, lean=2, fthigh=30 + 8 * k, fknee=45, bthigh=-14, bknee=30, farm=70 + 10 * k, felb=15,
                barm=-55 - 8 * k, belb=25, fpie=70)

def aterriza(k):
    return pose(hip_h=13, lean=18, fthigh=78, fknee=128, bthigh=30, bknee=115, farm=40, felb=40, barm=-20,
                belb=40, fx=-1, extra=(polvo("f"), polvo("b")))

def agachado(k, brazo=None):
    fa, fe = (brazo, 0) if brazo is not None else (30, 35)
    return pose(hip_h=12, lean=12, fthigh=82, fknee=140, bthigh=38, bknee=125, farm=fa, felb=fe,
                barm=0, belb=40, fx=-1, canon=brazo is not None)

def apunta(ang):
    return lambda k: pose(fthigh=14, fknee=8, bthigh=-14, bknee=4, farm=ang, felb=0, barm=-12, belb=25,
                          lean=-2 if ang >= 135 else (6 if ang < 90 else 2),
                          head=-10 if ang >= 135 else (8 if ang < 90 else 0), canon=True)

def pared_pose(k):
    # se desliza contra una pared a la derecha: mano y pie apoyados, la otra pierna suelta
    return pose(hip_h=22, lean=6, fthigh=60, fknee=70, bthigh=10, bknee=35, farm=150, felb=-20, barm=-40,
                belb=30, fpie=120)

def dash(k):
    return pose(hip_h=17, lean=38, bob=0.5 * k, fthigh=55, fknee=70, bthigh=-50, bknee=40, farm=-50, felb=40,
                barm=-70, belb=30, head=-12, extra=(estela,))

def apunta_abajo(k):
    # en el aire, piernas recogidas, el cañón hacia el suelo
    return pose(hip_h=26, lean=4, fthigh=-12, fknee=75, bthigh=-34, bknee=70, farm=12, felb=0, barm=-60, belb=30,
                head=24, canon=True, fx=-2)

def pared(k):
    p = pared_pose(k)
    if k: p["extra"] = (chispa_pared,)
    return p

def chispa_pared(img, p, capa):
    # roce contra la pared: puntitos crema bajo el pie de adelante
    if capa != "adelante": return
    x, y = p["f"]["toe"]
    for dx, dy, c in ((1, 3, CR_L), (0, 6, CR), (2, 8, G3)):
        pixel(img, x + dx, y + dy, c)

def barrida(k):
    # de panza y de cabeza hacia adelante, piernas estiradas atrás, rayas de velocidad
    return pose(hip_h=7 + 0.5 * k, lean=64, fthigh=-78, fknee=-30, bthigh=-72, bknee=-50, farm=100, felb=-10,
                barm=130, belb=10, head=-60, fx=-3, fpie=170, bpie=170, extra=(rayas,))

def rayas(img, p, capa):
    if capa != "atras": return
    for y, x0, n, c in ((OY - 4, 2, 10, CR_L), (OY - 8, 6, 7, G3), (OY - 2, 0, 6, G3)):
        for x in range(x0, x0 + n):
            pixel(img, x, y, c)

def bola(k):
    # esfera cerrada: placas crema alrededor, engranajes grises a la vista y el núcleo cian; gira con k
    img = np.zeros((FH, FW), np.uint8)
    cx, cy, r = OX + 0.0, OY - 7.0, 7.0
    d = np.hypot(XX - cx, YY - cy)
    ang = np.degrees(np.arctan2(YY - cy, XX - cx)) + 45 * k
    img[d < r + 1] = OUT
    placa = (d < r) & (d >= r - 2.2)
    junta = (np.abs(((ang % 90) - 45)) < 7) & placa
    img[placa] = CR
    img[placa & (YY - cy < -(XX - cx) * 0.6 - 2)] = CR_L
    img[placa & (YY - cy > -(XX - cx) * 0.6 + 3)] = CR_D
    img[junta] = G2
    dentro = d < r - 2.2
    img[dentro] = G1
    # engranaje: dientes alrededor del centro
    diente = dentro & (d > 2.5) & (np.abs(((ang * 2) % 60) - 30) < 12)
    img[diente] = G3
    img[dentro & (d < 2.6)] = G2
    img[d < 1.4] = CORE
    pixel(img, cx - 0.5, cy - 0.5, CY_L)
    return img, (0, -7)

def desacople(k):
    # 0: se agacha un poco, 1: la cabeza salta con chispas, 2: cuerpo sin cabeza que se endereza
    base = dict(hip_h=18 + 1.5 * k, lean=10 - 3 * k, fthigh=40, fknee=60, bthigh=-10, bknee=40, farm=30,
                felb=40, barm=-20, belb=40)
    if k == 0: return pose(**base)
    if k == 1:
        p = pose(cabeza=(1, -7), **base)
        p["extra"] = (chispas_cuello,)
        return p
    p = pose(cabeza=None, **base); p["chispas"] = True
    return p

def chispas_cuello(img, p, capa):
    if capa != "adelante": return
    x, y = at(p["neck"], 180 - p["lean"], 2)
    for dx, dy, c in ((-3, -2, CY_L), (3, -3, CY_L), (-1, -4, CY), (2, 0, CY)):
        pixel(img, x + dx, y + dy, c)

def inerte(k):
    # de pie sin cabeza, brazos caídos, un poco encorvado; la luz del cuello parpadea
    p = pose(hip_h=20.5, lean=9, fthigh=8, fknee=8, bthigh=-6, bknee=6, farm=8, felb=8, barm=-2, belb=10,
             cabeza=None)
    p["chispas"] = k == 1
    return p

def defensa(k):
    # el cuerpo solo apunta y dispara (Guardia II)
    p = pose(fthigh=14, fknee=8, bthigh=-14, bknee=4, farm=90, felb=0, barm=-12, belb=25, lean=4, canon=True,
             cabeza=None)
    p["chispas"] = True
    return p

def propulsor(img, p, capa):
    if capa != "atras": return
    for lado in ("f", "b"):
        x, y = p[lado]["ank"]
        for dy, r, c in ((2, 1.6, CY_L), (4, 1.4, CY), (6, 1.0, CY_D)):
            disco(img, (x, y + dy), r, c)

def ascenso(k):
    # sube por el cable: brazos arriba, piernas juntas, chorros cian en los pies
    p = pose(hip_h=26 - k * 0.5, lean=0, fthigh=4, fknee=6, bthigh=-4, bknee=6, farm=172, felb=4, barm=-172,
             belb=-4, cabeza=None, fpie=60, bpie=60, extra=(propulsor,))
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
                belb=40, head=-14, fpie=110)

def apagado(k):
    if k == 0:   # cae de rodillas
        return pose(hip_h=11, lean=20, fthigh=90, fknee=170, bthigh=70, bknee=165, farm=20, felb=10, barm=-10,
                    belb=10, head=30, fx=-1)
    return pose(hip_h=6, lean=60, fthigh=100, fknee=175, bthigh=85, bknee=172, farm=60, felb=20, barm=40,
                belb=20, head=40, fx=-4)

ANIMS = [   # nombre, función, cuadros
    ("QUIETO", quieto, 4),
    ("CAMINA", camina, 8),
    ("CORRE", corre, 8),
    ("DERRAPE", derrape, 2),
    ("SUBE", sube, 2),
    ("CAE", cae, 2),
    ("ATERRIZA", aterriza, 1),
    ("AGACHADO", agachado, 1),
    ("APUNTA", apunta(90), 1),
    ("APUNTA_DIAG_ARR", apunta(135), 1),
    ("APUNTA_ARRIBA", apunta(170), 1),
    ("APUNTA_DIAG_ABA", apunta(45), 1),
    ("CORRE_APUNTA", lambda k: corre(k, 90), 8),
    ("CORRE_DIAG_ARR", lambda k: corre(k, 135), 8),
    ("CORRE_DIAG_ABA", lambda k: corre(k, 45), 8),
    ("AGACHADO_APUNTA", lambda k: agachado(k, 90), 1),
    ("PARED", pared, 2),
    ("DASH", dash, 2),
    ("APUNTA_ABAJO", apunta_abajo, 1),
    ("BARRIDA", barrida, 2),
    ("BOLA", bola, 4),
    ("DESACOPLE", desacople, 3),
    ("INERTE", inerte, 2),
    ("DEFENSA", defensa, 1),
    ("ASCENSO", ascenso, 2),
    ("COLGADO", colgado, 2),
    ("GOLPE", golpe, 1),
    ("APAGADO", apagado, 2),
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
    rows = len(ANIMS)
    sheet = np.zeros((rows * FH, 8 * FW), np.uint8)
    bocas = []
    for r, (nombre, fn, n) in enumerate(ANIMS):
        fila = []
        for k in range(n):
            p = fn(k)
            if isinstance(p, tuple):
                img, boca = p
                sheet[r*FH:(r+1)*FH, k*FW:(k+1)*FW] = img
                fila.append(boca)
                continue
            sheet[r*FH:(r+1)*FH, k*FW:(k+1)*FW] = dibujar(p)
            bx, by = p["boca"]
            fila.append((int(round(bx - OX)), int(round(by - OY))))
        bocas.append(fila)
    _png(sheet, PAL_A, os.path.join(ROOT, "res/sprite/sera.png"))
    dron = dron_hoja()
    _png(dron, PAL_A, os.path.join(ROOT, "res/sprite/dron.png"))
    # vista previa: paleta A y paleta B lado a lado, con el nombre de cada fila
    os.makedirs(os.path.join(ROOT, "docs/img"), exist_ok=True)
    fondo = (22, 30, 44)
    def rgb(pal):
        lut = np.array([fondo] + pal[1:], np.uint8)
        return Image.fromarray(lut[sheet])
    z = 3
    a, bimg = rgb(PAL_A), rgb(PAL_B)
    W, H = sheet.shape[1] * z, sheet.shape[0] * z
    prev = Image.new("RGB", (120 + W * 2 + 24, H + 28), (10, 14, 22))
    prev.paste(a.resize((W, H), Image.NEAREST), (120, 28))
    prev.paste(bimg.resize((W, H), Image.NEAREST), (120 + W + 24, 28))
    d = ImageDraw.Draw(prev)
    d.text((120, 8), "PALETA A (normal)", fill=(200, 240, 255))
    d.text((120 + W + 24, 8), "PALETA B (danado)", fill=(255, 200, 190))
    for r, (nombre, _, n) in enumerate(ANIMS):
        d.text((6, 28 + r * FH * z + FH * z // 2 - 6), nombre, fill=(200, 210, 220))
    prev.save(os.path.join(ROOT, "docs/img/sera_hoja.png"))
    with open(os.path.join(ROOT, "inc/core/sera_anim.h"), "w") as f:
        f.write("/* Generado por tools/art/sera.py: no editar a mano. */\n#pragma once\n\n")
        f.write(f"#define SERA_FW {FW}\n#define SERA_FH {FH}\n#define SERA_OX {OX}\n#define SERA_OY {OY + 1}\n\n")
        f.write("enum {\n" + "".join(f"    ANIM_{n} = {i},\n" for i, (n, _, _) in enumerate(ANIMS)) +
                f"    ANIM_TOTAL = {len(ANIMS)}\n}};\n\n")
        f.write("static const unsigned char sera_cuadros[ANIM_TOTAL] = {" +
                ", ".join(str(n) for _, _, n in ANIMS) + "};\n\n")
        f.write("/* punto de disparo (boca del cañón, o la mano si no hay cañón) respecto de los pies,\n"
                "   mirando a la derecha: {dx, dy} */\n")
        f.write("static const signed char sera_mano[ANIM_TOTAL][8][2] = {\n")
        for fila in bocas:
            f.write("    {" + ", ".join(f"{{{x},{y}}}" for x, y in fila) + "},\n")
        f.write("};\n")
    return PAL_A, PAL_B

if __name__ == "__main__":
    build(); print("listo")
