#!/usr/bin/env python3
"""Jefe del centro comercial, forma gigante: "La Estrella del Escaparate" [propuesta para Edwin, 17 dic].

El maniquí estrella de la vitrina principal, poseído por un invasor, se fusiona con lo que tiene alrededor: el torso
sale de un montón de vitrinas rotas, el letrero colgante del centro comercial le rodea la cabeza como una corona de
neón, los brazos son dos escaleras eléctricas articuladas que terminan en manos de maniquí, y en el pecho late el
núcleo alienígena (magenta) con venas que se extienden por la carcasa.

Cómo se mueve enorme y fluido en la Genesis (60 cuadros por segundo):
- Cuerpo (torso, cabeza y corona) en el plano B con prioridad alta: una imagen fija de 28 x 23 tiles. Se mueve
  entero con el scroll (sube y baja al respirar) y se inclina con el scroll por línea (cada línea se corre un poco
  más que la de abajo). Cuesta cero tiles por cuadro.
- Fondo de la tienda en el plano A con prioridad baja (queda detrás del cuerpo) y piso en el plano A con prioridad
  alta (queda delante): así el cuerpo se inclina sin arrastrar el fondo.
- Núcleo y corona de neón: colores de paleta que laten.
- Brazos: sprites. Cada tramo de escalera (48x16) y cada mano están precalculados en 64 ángulos y se ensamblan con
  cinemática inversa (hombro, codo, mano). La posición se mueve los 60 cuadros; el dibujo de cada brazo se renueva
  por turnos (izquierdo en cuadros pares, derecho en impares), menos de 3 KB de DMA por cuadro.
- Golpe al piso: temblor con el scroll vertical y polvo con sprites.

Uso: python3 tools/jefes/estrella.py [salida.gif]   (deja también el .mp4 a 60 cuadros por segundo y una hoja .png)
"""
import os, sys, math, subprocess, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
sys.path.insert(0, os.path.join(AQUI, "..", "art"))
import ruido, conv, relieve
import sera, sera3d

W, H = 320, 224
PISO = 196                                  # línea del piso
N = 200                                     # cuadros de la muestra (60 por segundo)
LUZ = (-0.45, 0.65, 0.62)

# ---------------------------------------------------------------- cuerpo (plano B)
BW, BH = 224, 184                           # 28 x 23 tiles
BX, BY = 48, 14                             # esquina del cuerpo en pantalla (sin respiración)


def poligono(xs, ys, pts):
    """Máscara de un polígono convexo o no (regla par-impar)."""
    m = np.zeros(xs.shape, bool)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        c = ((y1 > ys) != (y2 > ys)) & (xs < (x2 - x1) * (ys - y1) / (y2 - y1 + 1e-9) + x1)
        m ^= c
    return m


def cuerpo():
    """Devuelve (rgb, máscara, máscara del núcleo, máscara del neón, hombros en coordenadas del cuerpo)."""
    y, x = np.mgrid[0:BH, 0:BW].astype(float) + 0.5
    capas = []                                       # (máscara, altura, albedo, base z)
    crema = np.array([0.86, 0.80, 0.70]); negro = np.array([0.07, 0.07, 0.08])
    vidrio = np.array([0.30, 0.45, 0.55]); marco = np.array([0.22, 0.22, 0.25])
    # montón de vitrinas rotas al pie (marcos oscuros y vidrios en ángulo)
    rng = np.random.default_rng(3)
    for i in range(14):
        cx = 20 + i * 14 + rng.uniform(-6, 6); cy = 160 + rng.uniform(-8, 14)
        a = rng.uniform(-0.9, 0.9); l = rng.uniform(26, 44); g = rng.uniform(5, 9)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + ca * l / 2 - sa * g, cy + sa * l / 2 + ca * g), (cx - ca * l / 2 - sa * g, cy - sa * l / 2 + ca * g),
               (cx - ca * l / 2 + sa * g, cy - sa * l / 2 - ca * g), (cx + ca * l / 2 + sa * g, cy + sa * l / 2 - ca * g)]
        m = poligono(x, y, pts)
        capas.append((m, relieve.domo(m, 2, 2, 3), marco, 4 + i % 3))
        m2 = poligono(x, y, [(px * 0.8 + cx * 0.2, py * 0.8 + cy * 0.2) for px, py in pts])
        capas.append((m2, relieve.domo(m2, 2, 2, 1), vidrio, 7 + i % 3))
    # astillas de vidrio detrás de los hombros (como alas)
    for sx, d in ((60, -1), (164, 1)):
        for k in range(3):
            pts = [(sx, 70 + k * 10), (sx + d * (40 + k * 12), 10 + k * 18), (sx + d * (30 + k * 8), 60 + k * 14)]
            m = poligono(x, y, pts)
            capas.append((m, relieve.domo(m, 2, 2, 1.5), vidrio * 1.1, 1))
    # cintura (anillo negro) y torso de maniquí
    m = poligono(x, y, [(84, 128), (140, 128), (150, 160), (74, 160)])
    capas.append((m, relieve.domo(m, 8, 3, 10), negro, 10))
    torso = poligono(x, y, [(62, 62), (162, 62), (150, 104), (138, 132), (86, 132), (74, 104)])
    capas.append((torso, relieve.domo(torso, 16, 3, 26), crema, 12))
    # pecho (placas) y cuello
    m = np.hypot((x - 112) / 18, (y - 46) / 14) < 1
    capas.append((m, relieve.domo(m, 5, 2, 8), negro, 12))
    # hombros: rótulas negras
    hombros = [(60, 70), (164, 70)]
    for (hx, hy) in hombros:
        m = np.hypot(x - hx, y - hy) < 15
        capas.append((m, relieve.domo(m, 7, 3, 14), negro, 30))
    # cabeza sin rostro, algo inclinada
    m = np.hypot((x - 114) / 21, (y - 28) / 26) < 1
    capas.append((m, relieve.domo(m, 10, 3, 18), crema, 22))
    # combinar capas
    alto = np.zeros((BH, BW)); alb = np.zeros((BH, BW, 3)); masc = np.zeros((BH, BW), bool)
    for (m, h, a, zb) in capas:
        alto = np.where(m, h + zb, alto); alb[m] = a; masc |= m
    # costuras de placas del torso
    cost = torso & ((np.abs(x - 112) < 0.8) | (np.abs(y - 96) < 0.8) | (np.abs(np.hypot(x - 112, y - 150) - 62) < 0.8))
    alto[cost] -= 2
    # venas alienígenas desde el núcleo
    ang = np.arctan2(y - 96, x - 112); r = np.hypot(x - 112, y - 96)
    vena = (np.abs(np.sin(ang * 5 + r * 0.06 + ruido.fbm(x / 9, y / 9, 3, 5) * 3)) < 0.10) & (r < 58) & torso
    alb[vena] = [0.35, 0.05, 0.30]; alto[vena] += 1.2
    nucleo = np.hypot(x - 112, y - 96) < 11
    anillo = (np.hypot(x - 112, y - 96) < 15) & ~nucleo
    alb[anillo] = [0.15, 0.05, 0.15]; alto[anillo] += 3
    # corona: el letrero colgante doblado alrededor de la cabeza (barra de metal con tubos de neón)
    arco = np.abs(np.hypot((x - 114) / 40, (y - 26) / 22) - 1) < 0.10
    arco &= y < 34
    alb[arco] = [0.25, 0.25, 0.28]; alto[arco] = 52; masc |= arco
    neon = (np.abs(np.hypot((x - 114) / 40, (y - 26) / 22) - 1) < 0.035) & (y < 32) & (np.sin(np.arctan2(y - 26, x - 114) * 9) > -0.3)
    # sombreado con la luz de la tienda y la del núcleo
    rgb = relieve.sombrear(alto, alb, luz=LUZ, luz_col=(0.95, 0.9, 0.85), amb=(0.10, 0.09, 0.12),
                           puntuales=[((112, 96, 40), (1.2, 0.2, 0.9), 40), ((114, 4, 60), (0.9, 0.3, 0.7), 50)],
                           brillo=0.35, dureza=18)
    rgb = np.clip(rgb, 0, 1)
    return rgb, masc, nucleo, neon, hombros


# ---------------------------------------------------------------- brazos (sprites)
SEG_L, SEG_A = 48, 16
NANG = 64


def tramo(ang):
    """Tramo de escalera eléctrica girado: caja de metal con peldaños (bordes amarillos) y pasamanos negro.
    Devuelve rgb (64x64) y máscara; el centro del tramo queda en (32, 32)."""
    s = 64
    y, x = np.mgrid[0:s, 0:s].astype(float) + 0.5 - s / 2
    ca, sa = math.cos(ang), math.sin(ang)
    u = x * ca + y * sa; v = -x * sa + y * ca          # u a lo largo, v a lo ancho
    m = (np.abs(u) < SEG_L / 2) & (np.abs(v) < SEG_A / 2)
    # normal: cilindro achatado a lo ancho, en coordenadas locales y luego a pantalla
    nv = np.clip(v / (SEG_A / 2), -1, 1) * 0.8
    nz = np.sqrt(1 - nv ** 2)
    nx, ny = -sa * nv, ca * nv
    L = np.array(LUZ, float); L /= np.linalg.norm(L)
    ndl = np.clip(nx * L[0] - ny * L[1] + nz * L[2], 0, 1)
    alb = np.ones((s, s, 3)) * np.array([0.55, 0.57, 0.60])
    pelda = (np.mod(u + 100, 6) < 1.2) & (v > -SEG_A / 2 + 4)
    alb[pelda] = [0.85, 0.70, 0.15]
    rel = (np.mod(u + 100, 6) > 3.5) & (v > -SEG_A / 2 + 4)
    alb[rel] *= 0.6
    pas = v < -SEG_A / 2 + 4
    alb[pas] = [0.06, 0.06, 0.07]
    ext = (np.abs(u) > SEG_L / 2 - 3)
    alb[ext & ~pas] = [0.30, 0.30, 0.33]
    rgb = alb * (0.18 + 0.9 * ndl)[..., None]
    spec = (ndl ** 16) * 0.35
    rgb = np.clip(rgb + spec[..., None], 0, 1)
    return rgb, m


def mano(ang):
    """Mano de maniquí gigante (crema, dedos juntos y pulgar) girada; 32x32 con la muñeca en el centro."""
    s = 40
    y, x = np.mgrid[0:s, 0:s].astype(float) + 0.5 - s / 2
    ca, sa = math.cos(ang), math.sin(ang)
    u = x * ca + y * sa; v = -x * sa + y * ca
    palma = np.hypot((u - 8) / 10, v / 8) < 1
    dedos = (u > 10) & (u < 22) & (np.abs(v) < 7) & (np.abs(np.mod(v + 7, 3.5) - 1.75) < 1.45)
    pulgar = np.hypot((u - 6) / 7, (v + 9) / 3.5) < 1
    m = palma | dedos | pulgar
    mm = m.astype(float)
    h = ruido.suave(mm, 2, 2) * 6
    rgb = relieve.sombrear(h, np.ones((s, s, 3)) * np.array([0.86, 0.80, 0.70]), luz=LUZ, amb=(0.12, 0.1, 0.12))
    return np.clip(rgb, 0, 1), m


def ik(s, t, l1, l2, codo=1):
    """Dos huesos: hombro s, objetivo t. Devuelve codo y mano (la mano queda a lo sumo a l1 + l2)."""
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = min(math.hypot(dx, dy), l1 + l2 - 0.01)
    a = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1, min(1, c)))
    e = (s[0] + l1 * math.cos(a + codo * b), s[1] + l1 * math.sin(a + codo * b))
    m = (s[0] + d * math.cos(a), s[1] + d * math.sin(a))
    return e, m


def suavizar(k):
    return k * k * (3 - 2 * k)


def objetivo_izq(t):
    """Brazo del lado izquierdo de la pantalla: reposo, sube, golpe al piso, vuelve."""
    reposo = (46 + 10 * math.sin(t * 0.05), 150 + 8 * math.sin(t * 0.07))
    arriba = (96, 30)
    piso = (110, PISO - 4)
    if t < 50: return reposo
    if t < 95:
        k = suavizar((t - 50) / 45); r = reposo
        return (r[0] + (arriba[0] - r[0]) * k, r[1] + (arriba[1] - r[1]) * k)
    if t < 104:
        k = ((t - 95) / 9) ** 2
        return (arriba[0] + (piso[0] - arriba[0]) * k, arriba[1] + (piso[1] - arriba[1]) * k)
    if t < 135: return piso
    k = suavizar(min(1, (t - 135) / 50)); r = reposo
    return (piso[0] + (r[0] - piso[0]) * k, piso[1] + (r[1] - piso[1]) * k)


def objetivo_der(t):
    """Brazo del lado derecho: barre el aire y amenaza a SERA."""
    return (262 + 26 * math.sin(t * 0.045), 128 + 34 * math.sin(t * 0.09 + 1))


GOLPE = 104


# ---------------------------------------------------------------- escenario (plano A)
def escenario():
    """Fondo de la tienda (prioridad baja) y piso brillante (prioridad alta)."""
    y, x = np.mgrid[0:H, 0:W].astype(float) + 0.5
    f = np.zeros((H, W, 3))
    # pared del fondo oscura con vitrinas apagadas y luces caídas
    f += (0.05 + 0.03 * ruido.fbm(x / 40, y / 40, 4, 2))[..., None] * np.array([0.8, 0.8, 1.0])
    for vx in range(-20, W, 92):
        m = (x > vx + 6) & (x < vx + 80) & (y > 40) & (y < 170)
        f[m] = f[m] * 0.6 + np.array([0.06, 0.08, 0.10])
        borde = m & ((np.abs(x - vx - 6) < 2) | (np.abs(x - vx - 80) < 2) | (np.abs(y - 40) < 2))
        f[borde] = [0.18, 0.18, 0.22]
    # rayos de luz desde arriba
    rayo = np.clip(1 - np.abs((x - 160) - (y - 0) * 0.25) / 60, 0, 1) * np.clip(1 - y / 200, 0, 1)
    f += (rayo * 0.10)[..., None] * np.array([0.9, 0.7, 1.0])
    piso = y >= PISO
    yy = (y - PISO) / (H - PISO)
    baldosa = ((np.mod(x + (y - PISO) * 1.5, 32) < 1) | (np.mod(y - PISO, 10) < 1)) & piso
    pc = (0.20 + 0.08 * (1 - yy))[..., None] * np.array([0.75, 0.72, 0.78])
    f = np.where(piso[..., None], pc, f)
    f[baldosa] *= 0.6
    return np.clip(f, 0, 1), piso


# ---------------------------------------------------------------- muestra
def pal_y_tramar(img, m, k):
    pal = conv.paleta(img[m], k)
    return pal, conv.a_rgb(conv.tramar(img, pal, 0.05), [pal])


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe_estrella.gif"
    rgb, masc, nucleo, neon, hombros = cuerpo()
    # paleta del cuerpo: 10 colores + 3 del núcleo y 2 del neón que laten (PAL1)
    _, cuerpo_q = pal_y_tramar(rgb, masc & ~nucleo & ~neon, 10)
    fondo, piso = escenario()
    _, fondo_q = pal_y_tramar(fondo, np.ones(piso.shape, bool), 15)
    # brazos: 64 ángulos del tramo y de la mano, una paleta para todo (PAL3)
    tramos = [tramo(2 * math.pi * i / NANG) for i in range(NANG)]
    manos = [mano(2 * math.pi * i / NANG) for i in range(NANG)]
    hoja = np.concatenate([np.concatenate([tramos[i][0] for i in range(0, NANG, 4)], 1)[:, :64 * 16]], 0)
    hm = np.concatenate([tramos[i][1] for i in range(0, NANG, 4)], 1)
    mh = np.concatenate([np.pad(manos[i][0], ((12, 12), (12, 12), (0, 0))) for i in range(0, NANG, 4)], 1)
    mm = np.concatenate([np.pad(manos[i][1], ((12, 12), (12, 12))) for i in range(0, NANG, 4)], 1)
    muestra = np.concatenate([hoja, mh], 0); mmask = np.concatenate([hm, mm], 0)
    pal_b = conv.paleta(muestra[mmask], 15)
    tramos = [(conv.a_rgb(conv.tramar(c, pal_b, 0.04), [pal_b]), m) for c, m in tramos]
    manos = [(conv.a_rgb(conv.tramar(c, pal_b, 0.04), [pal_b]), m) for c, m in manos]
    # SERA (PAL2), corriendo y saltando
    lut = np.array(sera.PAL_A, float) / 255.0
    corre = [sera3d.dibujar(sera.corre(k)) for k in range(10)]
    salto = [sera3d.dibujar(sera.salto_giro(k)) for k in range(8)] if hasattr(sera, "salto_giro") else corre

    def pegar(scr, img, m, x0, y0):
        h, w = m.shape
        ys0, xs0 = max(0, y0), max(0, x0); ys1, xs1 = min(H, y0 + h), min(W, x0 + w)
        if ys1 <= ys0 or xs1 <= xs0: return
        sub = m[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
        scr[ys0:ys1, xs0:xs1] = np.where(sub[..., None], img[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0], scr[ys0:ys1, xs0:xs1])

    angs = {}   # ángulo mostrado de cada pieza (se renueva por turnos)
    polvo = []
    cuadros = []
    rng = np.random.default_rng(9)
    for t in range(N):
        scr = fondo_q.copy()
        # cuerpo: respiración (scroll vertical) e inclinación (scroll por línea)
        bob = round(3 * math.sin(t * 0.07))
        incl = 10 * math.sin(t * 0.035) + (8 if GOLPE - 12 < t < GOLPE + 30 else 0) * -1
        cq = cuerpo_q.copy()
        p = 0.5 + 0.5 * math.sin(t * 0.18)
        cq[nucleo] = conv.ajustar(np.array([0.5 + 0.5 * p, 0.05 + 0.25 * p, 0.45 + 0.45 * p]))
        cq[neon] = conv.ajustar(np.array([1.0, 0.25, 0.75]) if (t // 4) % 9 else np.array([0.4, 0.1, 0.3]))
        mq = masc | neon
        sh = []
        for yy in range(BH):
            off = round(incl * (BH - yy) / BH)                  # scroll por línea: más arriba, más inclinado
            sh.append(off)
            ty = BY + bob + yy
            if not 0 <= ty < H: continue
            row = np.where(mq[yy][:, None], cq[yy], np.nan)
            xs = np.arange(BW) + BX + off
            ok = (xs >= 0) & (xs < W) & mq[yy]
            scr[ty, xs[ok]] = cq[yy][ok]
        # piso delante del cuerpo (plano A, prioridad alta)
        scr[piso] = fondo_q[piso]
        # brazos con cinemática inversa desde los hombros (que siguen al cuerpo)
        sacudida = 0
        for lado, (hx, hy), fobj, codo in ((0, hombros[0], objetivo_izq, 1), (1, hombros[1], objetivo_der, -1)):
            s = (BX + hx + sh[int(hy)], BY + bob + hy)
            e, mpos = ik(s, fobj(t), SEG_L, SEG_L, codo)
            piezas = [((s[0] + e[0]) / 2, (s[1] + e[1]) / 2, math.atan2(e[1] - s[1], e[0] - s[0]), "t"),
                      ((e[0] + mpos[0]) / 2, (e[1] + mpos[1]) / 2, math.atan2(mpos[1] - e[1], mpos[0] - e[0]), "t"),
                      (mpos[0], mpos[1], math.atan2(mpos[1] - e[1], mpos[0] - e[0]), "m")]
            for j, (cx, cy, a, tipo) in enumerate(piezas):
                ia = round(a / (2 * math.pi) * NANG) % NANG
                clave = (lado, j)
                if clave not in angs or t % 2 == lado:            # el dibujo se renueva por turnos
                    angs[clave] = ia
                img, m = (tramos if tipo == "t" else manos)[angs[clave]]
                hh, ww = m.shape
                if tipo == "m":                                  # la muñeca en el centro: la mano sale hacia afuera
                    cx += math.cos(a) * 6; cy += math.sin(a) * 6
                pegar(scr, img, m, round(cx - ww / 2), round(cy - hh / 2))
            # rótula del codo
            yy0, xx0 = np.mgrid[-5:6, -5:6]
            for dy, dx in zip(*np.where(np.hypot(yy0, xx0) < 5)):
                px, py = int(e[0]) + dx - 5, int(e[1]) + dy - 5
                if 0 <= px < W and 0 <= py < H:
                    scr[py, px] = conv.ajustar(np.array([0.10, 0.10, 0.12]) + (0.15 if dy + dx < 8 else 0))
        # golpe: polvo y onda por el piso
        if t == GOLPE:
            gx = objetivo_izq(t)[0]
            for i in range(26):
                polvo.append([gx + rng.uniform(-10, 10), PISO - 2, rng.uniform(-3, 3), rng.uniform(-3.5, -0.5), 0])
        for d in polvo:
            d[0] += d[2]; d[1] += d[3]; d[3] += 0.15; d[4] += 1
        polvo = [d for d in polvo if d[4] < 40 and d[1] < PISO + 2]
        for d in polvo:
            px, py = int(d[0]), int(d[1])
            if 0 <= px < W - 1 and 0 <= py < H - 1:
                scr[py:py + 2, px:px + 2] = conv.ajustar(np.array([0.55, 0.52, 0.5]) * (1 - d[4] / 50))
        if GOLPE <= t < GOLPE + 30:
            r = (t - GOLPE) * 7; gx = objetivo_izq(GOLPE)[0]
            for sgn in (-1, 1):
                px = int(gx + sgn * r)
                if 0 <= px < W - 6:
                    scr[PISO - 3:PISO, px:px + 6] = conv.ajustar(np.array([0.8, 0.75, 0.7]))
        # SERA: corre hacia el jefe, salta la onda del golpe
        sx = 170 + t * 0.9 if t < 90 else 251 - (t - 90) * 0.5
        if t < 90:
            spr = corre[(t // 3) % 10]; sy = PISO - sera.FH + 4
        elif t < 128:
            k = (t - 90) / 38; spr = salto[(t // 3) % len(salto)]; sy = PISO - sera.FH + 4 - 70 * 4 * k * (1 - k)
        else:
            spr = corre[(t // 3) % 10]; sy = PISO - sera.FH + 4
        img = lut[spr][:, ::-1] if t >= 90 else lut[spr]
        m = (spr > 0)[:, ::-1] if t >= 90 else spr > 0
        pegar(scr, img, m, int(sx - sera.FW / 2), int(sy))
        # temblor
        if GOLPE <= t < GOLPE + 14:
            scr = np.roll(scr, int(3 * math.sin((t - GOLPE) * 2.3)), 0)
        cuadros.append(conv.ajustar(scr))
        if t % 50 == 0: print("cuadro", t, flush=True)
    ims = [Image.fromarray(conv.png(c)).resize((W * 2, H * 2), Image.NEAREST) for c in cuadros]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=20, loop=0, optimize=True)
    ims[GOLPE - 12].save(out.replace(".gif", ".png"))
    # vídeo a 60 cuadros por segundo
    tmp = out.replace(".gif", "_cuadros")
    os.makedirs(tmp, exist_ok=True)
    for i, im in enumerate(ims):
        im.save(os.path.join(tmp, "%04d.png" % i))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "60", "-i", os.path.join(tmp, "%04d.png"),
                    "-vf", "scale=960:672:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
                    out.replace(".gif", ".mp4")], check=True)
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))
    os.rmdir(tmp)
    # presupuesto
    bt = (BW // 8) * (BH // 8)
    print("listo", out)
    print("tiles del cuerpo (plano B):", bt, " tramo 64x64 = 64 tiles, mano 40x40 -> 25 tiles")


if __name__ == "__main__":
    main()
