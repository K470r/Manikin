#!/usr/bin/env python3
"""SERA en 3D: un maniquí articulado armado con piezas facetadas, posado con el esqueleto de sera.py y
convertido a píxeles con luz fija y la paleta de la Genesis.

Idea (16 dic, pedido de Edwin): partir de los maniquíes articulados genéricos (cabeza facetada sin rostro, tronco
en placas, miembros en segmentos rectos de color, uniones negras a la vista, manos negras grandes, pies tipo bota)
y construir a SERA desde ahí, con el visor y el núcleo cian de sus hojas. No copia ninguna figura concreta.

Cómo funciona:
  - Cada pieza es un sólido convexo: una caja con las aristas biseladas (planos que la recortan). Un rayo por píxel
    mirando hacia -z encuentra la cara visible de cada pieza; gana la más cercana (z-buffer).
  - La pose sale de sera.pose(): las articulaciones vienen en x, y de pantalla; aquí se les da profundidad
    (el lado de adelante hacia la cámara, el de atrás detrás) y cada segmento orienta su caja.
  - La luz es fija (arriba, a la izquierda y hacia la cámara). El sombreado se reduce a 3 o 4 tonos por material.
  - Se dibuja a 3 veces la resolución y cada píxel final toma el color que más se repite en su bloque.
  - Contorno: OUT por fuera de la silueta y donde una pieza tapa a otra que está bastante más atrás.

Las carcasas usan los índices de paleta CAR0..CAR3 (14, 5, 6, 7), así una mejora puede cambiar su color sin tocar
el dibujo.
"""
import math, numpy as np
import sera
from sera import (FW, FH, OX, OY, S, OUT, G1, G2, G3, CR_D, CR, CR_L, CY_D, CY, CY_L, GD_D, GD, CORE)

CAR0 = 14                                     # tono más oscuro de la carcasa (los otros: CR_D, CR, CR_L)
CARCASA = (CAR0, CR_D, CR, CR_L)
NEGRO = (G1, G1, G1, G2)
VISOR = (CY_D, CY_D, CY, CY_L)
ORO = (GD_D, GD_D, GD, CR_L)
SS = 3                                        # sobremuestreo
YAW = 28                                      # el cuerpo gira un poco hacia la cámara: se ven dos caras de cada pieza
LUZ = np.array([-0.55, -0.65, 0.52]); LUZ /= np.linalg.norm(LUZ)

_ys, _xs = np.mgrid[0:FH * SS, 0:FW * SS].astype(np.float64)
PX = (_xs + 0.5) / SS
PY = (_ys + 0.5) / SS


def _n(v):
    v = np.asarray(v, np.float64)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


class Pieza:
    """Caja biselada: centro c, ejes u (largo), v (ancho), w (fondo), medias medidas (a, b, d), bisel bv.
    color(local, normal) devuelve la rampa a usar en cada punto; grupo separa piezas para el contorno."""

    def __init__(self, c, u, v, w, a, b, d, bv, rampa, grupo, atras=0, dibujo=None):
        self.c = np.asarray(c, np.float64)
        self.ax = (np.asarray(u), np.asarray(v), np.asarray(w))
        self.h = (a, b, d)
        self.rampa, self.grupo, self.atras, self.dibujo = rampa, grupo, atras, dibujo
        planos = []
        for i in range(3):
            for sgn in (1, -1):
                n = sgn * self.ax[i]
                planos.append((n, n @ self.c + self.h[i]))
        bv = min(bv, *[x * 0.95 for x in self.h])
        if bv > 0:
            for i, j in ((0, 1), (0, 2), (1, 2)):
                for si in (1, -1):
                    for sj in (1, -1):
                        n = _n(si * self.ax[i] + sj * self.ax[j])
                        off = (self.h[i] + self.h[j] - bv) / math.sqrt(2)
                        planos.append((n, n @ self.c + off))
        self.planos = planos

    def plano_local(self, n_local, off):
        """Agrega un plano de recorte dado en los ejes de la pieza (u, v, w): n·(p - c) <= off."""
        n = _n(sum(k * a for k, a in zip(n_local, self.ax)))
        self.planos.append((n, n @ self.c + off))

    def golpe(self, PX=PX, PY=PY):
        """Profundidad visible (o -inf) y la normal de la cara que se ve, para cada muestra."""
        hi = np.full(PX.shape, np.inf); lo = np.full(PX.shape, -np.inf)
        ok = np.ones(PX.shape, bool)
        nrm = np.zeros(PX.shape + (3,))
        for n, d in self.planos:
            r = d - n[0] * PX - n[1] * PY
            if abs(n[2]) < 1e-9:
                ok &= r >= 0
                continue
            t = r / n[2]
            if n[2] > 0:
                m = t < hi
                hi = np.where(m, t, hi)
                nrm[m] = n
            else:
                lo = np.maximum(lo, t)
        ok &= np.isfinite(hi) & (hi >= lo)
        z = np.where(ok, hi, -np.inf)
        return z, nrm

    def local(self, x, y, z):
        p = np.stack([x, y, z], -1) - self.c
        return [p @ a for a in self.ax]


def segmento(a, b, ancho, fondo, lat, rampa, grupo, atras=0, bv=None, extra=0.0, dibujo=None):
    """Caja de a a b (puntos 3D). lat orienta el ancho; extra alarga (+) o acorta (-) cada punta."""
    a = np.asarray(a, np.float64); b = np.asarray(b, np.float64)
    u = _n(b - a)
    if np.linalg.norm(b - a) < 1e-6: u = np.array([0.0, 1.0, 0.0])
    w = _n(lat - (lat @ u) * u)
    if np.linalg.norm(w) < 1e-6: w = _n(np.cross(u, [1.0, 0.0, 0.0]))
    v = np.cross(w, u)
    largo = np.linalg.norm(b - a) / 2 + extra
    return Pieza((a + b) / 2, u, v, w, max(largo, 0.4), ancho, fondo,
                 bv if bv is not None else 0.45 * min(ancho, fondo), rampa, grupo, atras, dibujo)


def bloque(c, up, fwd, alto, ancho, fondo, rampa, grupo, atras=0, bv=0.6, dibujo=None):
    """Pieza orientada por el cuerpo: up (vertical del tronco) y fwd (hacia adonde mira)."""
    up = _n(up); fwd = _n(fwd - (fwd @ up) * up)
    lat = np.cross(up, fwd)
    return Pieza(c, up, fwd, lat, alto, fondo, ancho, bv, rampa, grupo, atras, dibujo)


def articulacion(c, r, grupo, atras=0):
    """Unión negra: un bloque casi esférico (caja con biseles grandes)."""
    return Pieza(c, np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), r, r, r, r * 0.55,
                 NEGRO, grupo, atras)


# --- dibujos sobre las caras ----------------------------------------------------------------------------------------
def visor(pz, loc, nrm):
    """Ranura cian en la cara de adelante del casco (eje v de la pieza = adelante)."""
    up, fw, la = loc
    a, b, d = pz.h
    m = (fw > b * 0.3) & (up > -a * 0.12) & (up < a * 0.38) & (np.abs(la) < d * 0.8)
    return m, VISOR


def nucleo(pz, loc, nrm):
    up, fw, la = loc
    a, b, d = pz.h
    r = np.hypot(up - a * 0.2, la - d * 0.3)
    m = (fw > b * 0.2) & (r < 1.9)
    return m, (CY_D, CORE, CORE, CY_L)


def anillo_nucleo(pz, loc, nrm):
    up, fw, la = loc
    a, b, d = pz.h
    r = np.hypot(up - a * 0.2, la - d * 0.3)
    m = (fw > b * 0.2) & (r < 2.8)
    return m, NEGRO


def suela(pz, loc, nrm):
    """Bota: la suela y el talón van en negro."""
    u, v, w = loc
    a, b, d = pz.h
    abajo = 1.0 if pz.ax[1][1] >= 0 else -1.0          # el lado del eje v que mira al piso
    m = v * abajo > b * 0.35
    return m, NEGRO


def boca_canon(pz, loc, nrm):
    u, v, w = loc
    a, b, d = pz.h
    m = (u > a * 0.82)
    return m, VISOR


# --- maniquí -------------------------------------------------------------------------------------------------------
def cabeza(hc, ang, giro, escala=1.0, grupo="cabeza"):
    """Casco facetado: caja alta con biseles grandes y mentón más angosto; visor cian adelante.
    ang inclina el casco en el plano de la pantalla (grados, + hacia adelante), giro lo vuelve hacia la cámara."""
    a = math.radians(ang)
    hup = _n(np.array([math.sin(a), -math.cos(a), 0.0]))
    hf0 = np.array([-hup[1], hup[0], 0.0])
    g = math.radians(giro)
    hf = math.cos(g) * hf0 + math.sin(g) * np.array([0.0, 0.0, 1.0])
    e = escala
    cab = bloque(np.asarray(hc, np.float64), hup, hf, 5.0 * e, 3.5 * e, 3.9 * e, CARCASA, grupo, bv=1.6 * e,
                 dibujo=(visor,))
    for lado in (1, -1):
        cab.plano_local((-0.35, 0.0, 0.94 * lado), (3.5 * 0.94 - 0.1) * e)
    cab.plano_local((-0.4, 0.92, 0.0), (3.9 * 0.92 - 0.3) * e)
    return cab


def armar(p):
    """Lista de piezas para una pose de sera.pose()."""
    fr = p["frente"]
    phi = math.radians(YAW + (90 - YAW) * fr)
    hip2 = np.array(p["hip"]); neck2 = np.array(p["neck"])
    up = _n(np.append(neck2 - hip2, 0.0))
    fwd0 = np.array([-up[1], up[0], 0.0])          # adelante en perfil (+x cuando está derecha)
    lat0 = np.array([0.0, 0.0, 1.0])                # hacia la cámara en perfil
    fwd = math.cos(phi) * fwd0 + math.sin(phi) * lat0
    lat = math.cos(phi) * lat0 - math.sin(phi) * fwd0
    zlado = {"f": 1.0, "b": -1.0}
    P = []

    def p3(pt, z):
        return np.array([pt[0], pt[1], z])

    hip = p3(p["hip"], 0); neck = p3(p["neck"], 0)
    L = np.linalg.norm(neck - hip)
    at = lambda k: hip + up * L * k

    # tronco en placas: pelvis, cintura negra, abdomen, pecho con el núcleo; cuello negro
    P.append(bloque(at(0.05), up, fwd, 2.6, 4.6, 3.3, CARCASA, "pelvis", bv=1.1))
    P.append(bloque(at(0.24), up, fwd, 1.6, 3.4, 2.5, NEGRO, "cintura", bv=1.0))
    P.append(bloque(at(0.41), up, fwd, 1.5, 3.8, 2.8, CARCASA, "abdomen", bv=0.9))
    resp = p["resp"]
    pecho = bloque(at(0.72), up, fwd, 3.9 + 0.2 * resp, 5.6 + 0.2 * resp, 3.6 + 0.25 * resp, CARCASA, "pecho",
                   bv=1.3, dibujo=(anillo_nucleo, nucleo))
    P.append(pecho)
    P.append(segmento(neck - up * 0.6, neck + up * 2.6, 1.3, 1.3, lat, NEGRO, "cuello", bv=0.6))

    # cabeza facetada: caja alta con biseles grandes, girada hacia la cámara según giro; visor cian adelante
    if p["con_cabeza"]:
        hc = p3(p["head"], 0)
        a = p["lean_cabeza"] * 0.6 + p.get("rot", 0)
        g = YAW + (90 - YAW) * max(p["giro"], fr)
        cab = cabeza(hc, a, g)
        P.append(cab)
    else:
        P.append(articulacion(neck + up * 2.2, 1.9, "cuello"))

    # miembros: z según el lado; el de atrás sale un tono más oscuro
    for side in ("b", "f"):
        s = p[side]; zs = zlado[side]
        oscuro = 1 if side == "b" else 0
        zh = 5.0 * zs * math.cos(phi) * 0.85
        zp = 2.4 * zs * math.cos(phi)
        sh = p3(s["sh"], zh); elb = p3(s["elb"], zh + 0.3 * zs); hand = p3(s["hand"], zh + 0.5 * zs)
        palma = p3(s["palma"], zh + 0.5 * zs)
        if side == "b" and p.get("dos_manos"):                  # la mano sale por delante del antebrazo que agarra
            delante = 5.0 * math.cos(phi) * 0.85 + 3.4
            hand[2] = palma[2] = delante; elb[2] = zh * 0.2
        hp = p3(s["hip"], zp); kn = p3(s["knee"], zp + 0.2 * zs); an = p3(s["ank"], zp + 0.2 * zs)
        ta = p3(s["talon"], zp + 0.2 * zs); to = p3(s["toe"], zp + 0.2 * zs)
        g = "b" + side
        # pierna
        P.append(articulacion(hp, 2.3, "cadera" + side, oscuro))
        P.append(segmento(hp, kn, 2.5, 2.6, lat, CARCASA, "muslo" + side, oscuro, extra=-2.0, bv=1.0))
        P.append(articulacion(kn, 2.0, "rodilla" + side, oscuro))
        P.append(segmento(kn, an, 2.15, 2.3, lat, CARCASA, "pierna" + side, oscuro, extra=-2.0, bv=0.9))
        P.append(articulacion(an, 1.6, "tobillo" + side, oscuro))
        bota_a = ta + (ta - to) * 0.08
        P.append(segmento(bota_a, to, 1.75, 1.9, lat, CARCASA, "bota" + side, oscuro, extra=0.35, bv=0.7,
                          dibujo=(suela,)))
        # brazo
        ang = math.radians(s["brazo"])
        P.append(articulacion(sh, 2.3, "hombro" + side, oscuro))
        P.append(segmento(sh, elb, 1.9, 2.0, lat, CARCASA, "brazo" + side, oscuro, extra=-1.7, bv=0.8))
        # hombrera: placa sobre el hombro, sigue parte del giro del brazo
        aa = math.radians((s["brazo"] + p.get("rot", 0)) * 0.55 - p.get("rot", 0))
        dir_h = np.array([math.sin(aa), math.cos(aa), 0.0])
        P.append(segmento(sh - dir_h * 1.0, sh + dir_h * 2.6, 2.5, 2.6, lat, CARCASA, "hombrera" + side, oscuro,
                          bv=1.0))
        P.append(articulacion(elb, 1.7, "codo" + side, oscuro))
        P.append(segmento(elb, hand, 1.7, 1.8, lat, CARCASA, "antebrazo" + side, oscuro, extra=-1.5, bv=0.7))
        if p["canon"] and side == "f":
            d = _n(hand - elb)
            P.append(segmento(hand - d * 2.4, hand + d * 8.0, 2.4, 2.4, lat, ORO, "canon", 0, bv=1.0,
                              dibujo=(boca_canon,)))
            P.append(segmento(hand + d * 3.6, hand + d * 4.8, 2.75, 2.75, lat, NEGRO, "aro", 0, bv=0.9))
        else:
            P.append(articulacion(hand, 1.05, "muneca" + side, oscuro))
            P.append(segmento(hand + _n(palma - hand) * 0.3, palma + _n(palma - hand) * 1.4, 2.0, 2.3, lat, NEGRO,
                              "mano" + side, oscuro, extra=0.3, bv=0.9))
    return P


def _tono(rampa, s, atras):
    # s = luz difusa 0..1 -> índice de la rampa, bajado 'atras' tonos
    k = np.where(s > 0.8, 3, np.where(s > 0.5, 2, np.where(s > 0.24, 1, 0)))
    k = np.clip(k - atras, 0, 3)
    return np.asarray(rampa, np.uint8)[k]


def render(p):
    """Imagen de FHxFW con índices de paleta (0 = transparente)."""
    return render_piezas(armar(p), FW, FH)


def render_piezas(piezas, W, H):
    """Rasteriza piezas en un cuadro de W x H (índices de paleta, 0 = transparente)."""
    ys, xs = np.mgrid[0:H * SS, 0:W * SS].astype(np.float64)
    PX = (xs + 0.5) / SS
    PY = (ys + 0.5) / SS
    zbuf = np.full(PX.shape, -np.inf)
    col = np.zeros(PX.shape, np.uint8)
    gid = np.full(PX.shape, -1, np.int32)
    grupos = {}
    for pz in piezas:
        z, nrm = pz.golpe(PX, PY)
        m = z > zbuf
        if not m.any(): continue
        s = np.clip(nrm @ LUZ, 0, 1) * 0.85 + 0.15
        c = _tono(pz.rampa, s, pz.atras)
        if pz.dibujo:
            zz = np.where(m, z, 0)
            loc = pz.local(PX, PY, zz)
            for fn in pz.dibujo:
                mm, rampa = fn(pz, loc, nrm)
                c = np.where(mm, _tono(rampa, s, 0), c)
        zbuf = np.where(m, z, zbuf)
        col = np.where(m, c, col)
        g = grupos.setdefault(pz.grupo, len(grupos))
        gid = np.where(m, g, gid)
    # bajar a 1x: color que más se repite en cada bloque (si al menos la mitad del bloque tiene cuerpo)
    bc = col.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, SS * SS)
    bz = zbuf.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, SS * SS)
    bg = gid.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, SS * SS)
    lleno = (bc > 0).sum(-1) * 2 >= SS * SS
    cnt = np.zeros((H, W, 16), np.int32)
    for k in range(SS * SS):
        np.add.at(cnt, (np.arange(H)[:, None], np.arange(W)[None, :], bc[..., k]), 1)
    cnt[..., 0] = 0
    img = np.where(lleno, cnt.argmax(-1), 0).astype(np.uint8)
    mid = (SS * SS) // 2
    zc = np.where(lleno, bz.max(-1), -np.inf)
    gc = np.where(lleno, bg[..., mid], -1)
    gc = np.where(lleno & (gc < 0), bg.max(-1), gc)
    # contorno interior: donde una pieza tapa a otra bastante más atrás, el píxel de atrás se marca
    borde = np.zeros((H, W), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        zn = np.full((H, W), -np.inf); gn = np.full((H, W), -1)
        ys = slice(max(dy, 0), H + min(dy, 0)); yd = slice(max(-dy, 0), H + min(-dy, 0))
        xs = slice(max(dx, 0), W + min(dx, 0)); xd = slice(max(-dx, 0), W + min(-dx, 0))
        zn[yd, xd] = zc[ys, xs]; gn[yd, xd] = gc[ys, xs]
        borde |= lleno & (gn >= 0) & (gn != gc) & (zn > zc + 2.2)
    oscuros = np.isin(img, (G1, G2, OUT))
    img[borde & ~oscuros] = OUT
    # costuras entre placas de carcasa vecinas (una línea de un píxel, del lado de abajo o de la derecha)
    carc = np.isin(img, CARCASA)
    costura = np.zeros((H, W), bool)
    costura[1:, :] |= carc[1:, :] & carc[:-1, :] & (gc[1:, :] != gc[:-1, :])
    costura[:, 1:] |= carc[:, 1:] & carc[:, :-1] & (gc[:, 1:] != gc[:, :-1])
    img[costura & ~borde] = CAR0
    return img


CONTORNO = sera.G2   # color del contorno exterior de 1 px (None: sin contorno). Lo usa la ROM.


def dibujar(p, contorno="defecto"):
    if contorno == "defecto":
        contorno = CONTORNO
    img = np.zeros((FH, FW), np.uint8)
    for fx in p["extra"]:
        fx(img, p, "atras")
    cuerpo = render(p)
    img[cuerpo > 0] = cuerpo[cuerpo > 0]
    if not p["con_cabeza"]:
        n = sera.at(p["neck"], 180 - p["lean"], 2.2)
        sera.disco(img, n, 1.1, CY)
        if p.get("chispas"):
            for dx, dy in ((-2, -3), (2, -4), (0, -5)):
                sera.pixel(img, n[0] + dx * S, n[1] + dy * S, CY_L)
    for fx in p["extra"]:
        fx(img, p, "adelante")
    if contorno:
        m = img > 0
        o = np.zeros_like(m)
        o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        img[o & ~m] = contorno
    return img


# --- cabeza dron (16x16) --------------------------------------------------------------------------------------------
DW = 16


def dron(ang, llama=0, enganche=False, escala=1.1, contorno="defecto"):
    """La cabeza sola como dron: el mismo casco facetado, un poco más grande, con el conector del cuello abajo.
    ang gira todo en el plano de la pantalla (para la vuelta en el aire); llama 1 o 2 dibuja el propulsor."""
    if contorno == "defecto":
        contorno = CONTORNO
    c = np.array([8.0, 7.6, 0.0])
    cab = cabeza(c, ang, YAW, escala)
    a = math.radians(ang)
    abajo = np.array([-math.sin(a), math.cos(a), 0.0])
    cuello = articulacion(c + abajo * 5.6 * escala, 1.35, "cuello")
    img = np.zeros((DW, DW), np.uint8)
    yy, xx = np.mgrid[0:DW, 0:DW] + 0.5
    if llama:   # propulsor detrás (a la izquierda cuando mira a la derecha)
        for x, r, col in ((3.0, 1.6, CY_L), (1.7, 1.2, CY), (0.7, 0.8, CY_D)):
            img[np.hypot(xx - x, yy - (10.0 + (llama - 1) * 0.6)) < r] = col
    cuerpo = render_piezas([cab, cuello], DW, DW)
    img[cuerpo > 0] = cuerpo[cuerpo > 0]
    if enganche:  # luz del cable hacia abajo
        img[14:16, 7:9] = CY_L
    if contorno:
        m = img > 0
        o = np.zeros_like(m)
        o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        img[o & ~m] = contorno
    return img


def dron_hoja():
    """Los 7 cuadros de res/sprite/dron.png: propulsor (2), vuelta (90, 180, 270), quieta y enganchada."""
    cuadros = [dron(0, 1), dron(0, 2), dron(90), dron(180), dron(270), dron(0), dron(0, 0, True)]
    return np.concatenate(cuadros, axis=1)


# --- esfera ---------------------------------------------------------------------------------------------------------
def _rot(v, rx, ry):
    """Gira un vector rx grados alrededor del eje x y luego ry alrededor del eje y."""
    a, b = math.radians(rx), math.radians(ry)
    x, y, z = v
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
    return np.array([x, y, z])


def esfera(k, contorno="defecto"):
    """SERA cerrada en esfera: ocho placas de carcasa en anillo (anchas y angostas alternadas) alrededor de un centro
    negro con el núcleo cian; el anillo está un poco girado hacia la cámara. Rueda 22.5° por cuadro (4 cuadros = un
    cuarto de vuelta, que es lo que tarda el dibujo en repetirse)."""
    if contorno == "defecto":
        contorno = CONTORNO
    R = 7.0 * S
    c = np.array([OX + 0.0, OY + 1 - R, 0.0])
    TX, TY = -18.0, 30.0                       # inclinación del anillo: se ve un poco desde arriba y de costado
    eje = _rot([0, 0, 1.0], TX, TY)
    P = []
    for i in range(8):
        th = math.radians(45 * i + 22.5 * k)
        rad = _rot([math.cos(th), math.sin(th), 0.0], TX, TY)
        tan = _rot([-math.sin(th), math.cos(th), 0.0], TX, TY)
        ancha = i % 2 == 0
        a = (R * math.sin(math.radians(22.5)) + (0.9 if ancha else -0.6)) - 0.35
        P.append(Pieza(c + rad * (R - 1.7), tan, rad, eje, a, 1.7, R * 0.62 if ancha else R * 0.5,
                       0.9, CARCASA, "placa%d" % i))
    P.append(Pieza(c, _rot([1.0, 0, 0], TX, TY), _rot([0, 1.0, 0], TX, TY), eje, R - 2.6, R - 2.6, R * 0.55,
                   (R - 2.6) * 0.6, NEGRO, "centro"))
    P.append(Pieza(c + eje * R * 0.5, _rot([1.0, 0, 0], TX, TY), _rot([0, 1.0, 0], TX, TY), eje, 2.0, 2.0, 0.6, 0.9,
                   (CORE, CORE, CY_L, CY_L), "nucleo"))
    img = render_piezas(P, FW, FH)
    if contorno:
        m = img > 0
        o = np.zeros_like(m)
        o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
        img[o & ~m] = contorno
    return img, (0, int(round(c[1] - OY - 1)))
