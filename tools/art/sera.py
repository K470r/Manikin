#!/usr/bin/env python3
"""SERA: maniquí robótico articulado, dibujado desde un esqueleto propio (todo original).

Cada pose es una lista de ángulos de articulaciones. El script dibuja las piezas (cabeza ovalada lisa, pecho
plateado, abdomen y pelvis oscuros, brazos y piernas plateados con rodillas y codos negros a la vista) con
sombreado según el lado de cada pieza, y exporta:

  res/sprite/sera.png     hoja de 48x48 por cuadro: una fila por animación, hasta 8 cuadros por fila
  inc/core/sera_anim.h    números de animación, cuadros por animación y el punto de la mano delantera
                          (desde donde sale el disparo) para cada cuadro
  docs/img/sera_hoja.png  la hoja ampliada para revisar

Ángulos en grados: 0 = hacia abajo, positivo = hacia adelante (el sprite mira a la derecha).
Uso: python3 tools/art/sera.py  (también lo llama tools/art/gen_provisional.py)
"""
import math, os, numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
def g(r, gg, b): return (L[r], L[gg], L[b])

# PAL2: colores fijos de SERA. 12..15 quedan para las mejoras (amarillo obra, naranja, violeta y verde alienígenas).
PAL2 = [g(0,0,0), g(0,0,1), g(1,1,2), g(2,2,3), g(3,3,4), g(5,5,5), g(6,6,6), g(7,7,7),
        g(1,1,1), g(3,3,3), g(2,7,7), g(0,4,6), g(6,5,0), g(7,4,0), g(4,1,6), g(3,7,2)]
OUTLINE, JOINT, DARK, SIL_D, SIL, SIL_L, WHITE, HEAD, HEAD_L, CYAN, CYAN_D = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11
FRONT = (SIL_D, SIL, SIL_L)        # rampa de las piezas de adelante
BACK = (DARK, SIL_D, SIL)          # las de atrás, más oscuras

FW = FH = 48
OX, OY = 24, 47                    # pies (centro) dentro del cuadro

# --- pose -> puntos ------------------------------------------------------------------------------------------------
def pose(hip_h=20, lean=4, bob=0, fthigh=0, fknee=0, bthigh=0, bknee=0, farm=8, felb=10, barm=-8, belb=10,
         head=0, fx=0, frente=0.0):
    """Devuelve las piezas con sus puntos en coordenadas del cuadro (x a la derecha, y hacia abajo)."""
    def at(p, ang, n):   # desde p, n píxeles en ángulo ang (0 = abajo, + = adelante)
        a = math.radians(ang)
        return (p[0] + math.sin(a) * n, p[1] + math.cos(a) * n)
    hip = (OX + fx, OY - hip_h + bob)
    neck = at(hip, 180 + lean, 13)          # el torso sube desde la cadera
    mid = at(hip, 180 + lean, 6)
    sh = at(neck, lean + 0, 1.5)            # hombro un poco bajo el cuello
    headc = at(neck, 180 + lean + head, 6.3)
    P = {}
    # vista de tres cuartos: el hombro y la cadera de atrás quedan corridos hacia atrás
    # (frente = 1: de cara a la cámara, para el giro: hombros y caderas abiertos a los lados)
    bs, fs = -2.5 - 2.5 * frente, 2.0 + 3.0 * frente
    for side, th, kn, ar, el, dsh, dhp in (("b", bthigh, bknee, barm, belb, (bs, 0.5 * (1 - frente)), -1.5 - frente),
                                           ("f", fthigh, fknee, farm, felb, (fs, 0.0), 1.5 + frente)):
        shs = (sh[0] + dsh[0], sh[1] + dsh[1])
        hps = (hip[0] + dhp, hip[1])
        knee = at(hps, th, 10)
        ank = at(knee, th - kn, 10)
        toe = at(ank, 90, 3.5)
        elb = at(shs, ar, 8)
        hand = at(elb, ar + el, 7)
        P[side] = dict(sh=shs, hip=hps, knee=knee, ank=ank, toe=toe, elb=elb, hand=hand)
    return dict(hip=hip, neck=neck, mid=mid, sh=sh, head=headc, lean=lean + head, **P)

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
    # sombreado: lado hacia la luz (arriba a la izquierda) claro, el opuesto oscuro
    nx, ny = -px / (d + 1e-6), -py / (d + 1e-6)
    s = (nx * luz[0] + ny * luz[1]) * (d / r)
    c = np.where(s > 0.35, ramp[2], np.where(s < -0.3, ramp[0], ramp[1]))
    img[m] = c[m]

def disco(img, c, r, col):
    img[np.hypot(XX - c[0], YY - c[1]) < r] = col

def dibujar(p):
    img = np.zeros((FH, FW), np.uint8)
    b, f = p["b"], p["f"]
    # brazo de atrás
    capsula(img, b["sh"], b["elb"], 2.2, BACK); capsula(img, b["elb"], b["hand"], 2.0, BACK)
    disco(img, b["elb"], 1.4, JOINT); disco(img, b["hand"], 1.6, OUTLINE)
    # pierna de atrás
    capsula(img, b["hip"], b["knee"], 3.0, BACK); capsula(img, b["knee"], b["ank"], 2.5, BACK)
    capsula(img, b["ank"], b["toe"], 1.6, (OUTLINE, JOINT, DARK)); disco(img, b["knee"], 1.5, OUTLINE)
    # torso: pelvis y abdomen oscuros, pecho plateado con la luz de SERA
    capsula(img, p["hip"], p["mid"], 4.4, (JOINT, DARK, SIL_D))
    capsula(img, (p["mid"][0], p["mid"][1] - 1), p["neck"], 5.4, FRONT)
    capsula(img, p["neck"], (p["neck"][0], p["neck"][1] - 1.5), 1.2, (OUTLINE, JOINT, JOINT))
    lx = p["mid"][0] + (p["neck"][0] - p["mid"][0]) * 0.55 + 1.5
    ly = p["mid"][1] + (p["neck"][1] - p["mid"][1]) * 0.55
    img[int(ly), int(lx)] = CYAN; img[int(ly), int(lx) - 1] = CYAN_D
    # cabeza ovalada lisa, negra brillante
    hx, hy = p["head"]
    a = math.radians(p["lean"] * 0.6)
    ex = ((XX - hx) * math.cos(a) + (YY - hy) * math.sin(a)) / 3.6
    ey = (-(XX - hx) * math.sin(a) + (YY - hy) * math.cos(a)) / 4.8
    img[ex * ex + ey * ey < 1] = HEAD
    img[((ex - 0.35) ** 2 + (ey + 0.35) ** 2) < 0.12] = HEAD_L
    # pierna de adelante
    capsula(img, f["hip"], f["knee"], 3.1, FRONT); capsula(img, f["knee"], f["ank"], 2.6, FRONT)
    capsula(img, f["ank"], f["toe"], 1.7, (OUTLINE, JOINT, DARK)); disco(img, f["knee"], 1.5, OUTLINE)
    disco(img, f["hip"], 2.0, JOINT)
    # brazo de adelante
    capsula(img, f["sh"], f["elb"], 2.3, FRONT); capsula(img, f["elb"], f["hand"], 2.1, FRONT)
    disco(img, f["sh"], 2.6, SIL); disco(img, f["elb"], 1.4, OUTLINE); disco(img, f["hand"], 1.7, OUTLINE)
    # contorno exterior
    m = img > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    img[o & ~m] = OUTLINE
    return img

# --- animaciones ---------------------------------------------------------------------------------------------------
def quieto(k):
    s = math.sin(k * math.pi / 2)
    return pose(bob=0.4 * (k % 2), fthigh=9, fknee=6, bthigh=-9, bknee=3, farm=6 + s, barm=-6 - s, felb=12, belb=12)

def corre(k, brazo=None):
    t = 2 * math.pi * k / 8
    s, c = math.sin(t), math.cos(t)
    fth, bth = 38 * s, -38 * s
    fkn = 20 + 55 * max(0, -c) if True else 0
    bkn = 20 + 55 * max(0, c)
    bob = -1.2 * abs(math.cos(t))
    if brazo is None:
        fa, fe = -30 * s, 30 + 10 * s
    else:
        fa, fe = brazo, 0
    return pose(hip_h=19.5, lean=10, bob=bob, fthigh=fth, fknee=fkn, bthigh=bth, bknee=bkn,
                farm=fa, felb=fe, barm=30 * s, belb=40)

def sube(k):
    return pose(hip_h=20, lean=6, fthigh=70, fknee=95, bthigh=-15, bknee=40, farm=120 + 10 * k, felb=20,
                barm=-40, belb=30)

def cae(k):
    return pose(hip_h=21, lean=2, fthigh=25, fknee=30, bthigh=-10, bknee=15, farm=60 + 8 * k, felb=10,
                barm=-50, belb=20)

def agachado(k, brazo=None):
    fa, fe = (brazo, 0) if brazo is not None else (30, 30)
    return pose(hip_h=11, lean=14, bob=0, fthigh=80, fknee=140, bthigh=40, bknee=120, farm=fa, felb=fe,
                barm=0, belb=40, fx=-1)

def apunta(ang):
    return lambda k: pose(fthigh=12, fknee=8, bthigh=-12, bknee=4, farm=ang, felb=0, barm=-10, belb=20,
                          head=-8 if ang >= 135 else (6 if ang < 90 else 0))

def gira(k):
    # de frente a medio giro: brazos y piernas juntos, el torso casi de frente
    return pose(lean=0, fthigh=4, fknee=2, bthigh=-4, bknee=2, farm=14, felb=6, barm=-14, belb=-6,
                frente=0.8 - 0.35 * k)

ANIMS = [   # nombre, función, cuadros
    ("QUIETO", quieto, 4),
    ("CORRE", corre, 8),
    ("SUBE", sube, 2),
    ("CAE", cae, 2),
    ("AGACHADO", agachado, 1),
    ("APUNTA", apunta(90), 1),
    ("APUNTA_DIAG_ARR", apunta(135), 1),
    ("APUNTA_ARRIBA", apunta(168), 1),
    ("APUNTA_DIAG_ABA", apunta(45), 1),
    ("CORRE_APUNTA", lambda k: corre(k, 90), 8),
    ("CORRE_DIAG_ARR", lambda k: corre(k, 135), 8),
    ("CORRE_DIAG_ABA", lambda k: corre(k, 45), 8),
    ("AGACHADO_APUNTA", lambda k: agachado(k, 90), 1),
    ("GIRA", gira, 2),
]

def build():
    rows = len(ANIMS)
    sheet = np.zeros((rows * FH, 8 * FW), np.uint8)
    manos = []
    for r, (nombre, fn, n) in enumerate(ANIMS):
        fila = []
        for k in range(n):
            p = fn(k)
            sheet[r*FH:(r+1)*FH, k*FW:(k+1)*FW] = dibujar(p)
            hx, hy = p["f"]["hand"]
            fila.append((int(round(hx - OX)), int(round(hy - OY))))
        manos.append(fila)
    im = Image.fromarray(sheet, "P"); flat = [c for col in PAL2 for c in col]; im.putpalette(flat)
    im.save(os.path.join(ROOT, "res/sprite/sera.png"), bits=4, optimize=False)
    os.makedirs(os.path.join(ROOT, "docs/img"), exist_ok=True)
    big = im.convert("RGB").resize((sheet.shape[1] * 3, sheet.shape[0] * 3), Image.NEAREST)
    big.save(os.path.join(ROOT, "docs/img/sera_hoja.png"))
    with open(os.path.join(ROOT, "inc/core/sera_anim.h"), "w") as f:
        f.write("/* Generado por tools/art/sera.py: no editar a mano. */\n#pragma once\n\n")
        f.write(f"#define SERA_FW {FW}\n#define SERA_FH {FH}\n#define SERA_OX {OX}\n#define SERA_OY {OY + 1}\n\n")
        f.write("enum {\n" + "".join(f"    ANIM_{n} = {i},\n" for i, (n, _, _) in enumerate(ANIMS)) +
                f"    ANIM_TOTAL = {len(ANIMS)}\n}};\n\n")
        f.write("static const unsigned char sera_cuadros[ANIM_TOTAL] = {" +
                ", ".join(str(n) for _, _, n in ANIMS) + "};\n\n")
        f.write("/* punto de la mano delantera respecto de los pies, mirando a la derecha: {dx, dy} */\n")
        f.write("static const signed char sera_mano[ANIM_TOTAL][8][2] = {\n")
        for fila in manos:
            f.write("    {" + ", ".join(f"{{{x},{y}}}" for x, y in fila) + "},\n")
        f.write("};\n")
    return PAL2

if __name__ == "__main__":
    build(); print("listo")
