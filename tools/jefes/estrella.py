#!/usr/bin/env python3
"""Jefe del centro comercial, forma gigante: "La Estrella del Escaparate" [propuesta para Edwin, 17 dic].

El maniquí estrella de la vitrina principal es poseído por el invasor y se arma con lo que tiene alrededor: las
vitrinas rotas se apilan como base, el torso y la cabeza crecen a partir del maniquí, el letrero colgante del
centro comercial le cae sobre la cabeza como una corona de neón, los brazos son dos escaleras eléctricas que
terminan en manos de maniquí y en el pecho late el núcleo alienígena (magenta). Cada parte que SERA rompe a
disparos se suelta y cae (en la muestra: la corona y el brazo izquierdo).

Las piezas 3D están en estrella_partes.py y se iluminan con el trazador sdf.py (numpy). Cómo se mueve enorme y
fluido en la Genesis a 60 cuadros por segundo está en docs/jefes/estrella.md.

Uso: python3 tools/jefes/estrella.py [salida.gif]   (deja también el .mp4 a 60 cuadros por segundo y una hoja .png)
"""
import os, sys, math, subprocess, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
sys.path.insert(0, os.path.join(AQUI, "..", "art"))
import ruido, conv, trazador
import sera, sera3d
import estrella_partes as P

W, H = 320, 224
PISO = 196
BW, BH = P.BW, P.BH                         # 28 x 24 tiles en el plano B
BX, BY = 48, PISO + 6 - BH                  # esquina del cuerpo en pantalla
SEG_L = 46                                  # largo de cada tramo de escalera (hueso)
NANG = 64
SS = int(os.environ.get("SS", "2"))         # supermuestreo de los renders

# línea de tiempo (cuadros a 60 por segundo)
T_POSESION, T_ROMPE, T_REVELA, T_CORONA, T_BRAZOS, T_RUGIDO = 30, 72, 122, 188, 214, 252
T_SERA, T_ALZA, T_GOLPE = 262, 330, 370
T_CORONA_CAE, T_BRAZO_CAE, N = 440, 528, 620


def tono(rgb):
    return trazador.tono(rgb, 1.35, contraste=0.45)


def a_pantalla(x, y):
    """Coordenadas del cuerpo (y hacia arriba) a pantalla, sin respiración ni inclinación."""
    return BX + x, BY + (BH - 1 - y)


def suave(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def mezcla(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def ik(s, t, l1, l2, codo=1):
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = max(4.0, min(math.hypot(dx, dy), l1 + l2 - 0.01))
    a = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1, min(1, c)))
    e = (s[0] + l1 * math.cos(a + codo * b), s[1] + l1 * math.sin(a + codo * b))
    m = (s[0] + d * math.cos(a), s[1] + d * math.sin(a))
    return e, m


HOMBRO_I = a_pantalla(*P.HOMBROS[0])
HOMBRO_D = a_pantalla(*P.HOMBROS[1])
CORE = a_pantalla(P.NUC[0], P.NUC[1])
CABEZA = a_pantalla(P.CAB[0], P.CAB[1])


def objetivo_izq(t):
    reposo = (HOMBRO_I[0] - 52 + 8 * math.sin(t * 0.05), HOMBRO_I[1] + 62 + 7 * math.sin(t * 0.07))
    plegado = (HOMBRO_I[0] - 10, HOMBRO_I[1] + 24)
    arriba = (HOMBRO_I[0] - 6, HOMBRO_I[1] - 78)
    piso = (128, PISO - 6)
    if t < T_RUGIDO: return mezcla(plegado, reposo, suave((t - T_BRAZOS) / 34))
    if t < T_ALZA: return reposo
    if t < T_GOLPE - 10: return mezcla(reposo, arriba, suave((t - T_ALZA) / 30))
    if t < T_GOLPE: return mezcla(arriba, piso, ((t - (T_GOLPE - 10)) / 10) ** 2)
    if t < T_GOLPE + 30: return piso
    return mezcla(piso, reposo, suave((t - T_GOLPE - 30) / 45))


def objetivo_der(t):
    reposo = (HOMBRO_D[0] + 54 + 18 * math.sin(t * 0.045), HOMBRO_D[1] + 44 + 26 * math.sin(t * 0.08 + 1))
    plegado = (HOMBRO_D[0] + 10, HOMBRO_D[1] + 24)
    if t < T_RUGIDO: return mezcla(plegado, reposo, suave((t - T_BRAZOS) / 34))
    return reposo


# ---------------------------------------------------------------- escenario (plano A)
def escenario(rota):
    """Fondo de la tienda (prioridad baja) y piso brillante (prioridad alta). Vitrina central entera o rota."""
    y, x = np.mgrid[0:H, 0:W].astype(float) + 0.5
    f = (0.035 + 0.035 * ruido.fbm(x / 50, y / 50, 4, 2))[..., None] * np.array([0.75, 0.75, 1.0])
    luz = np.zeros((H, W), bool)
    # columnas y vitrinas apagadas del fondo
    for vx in (-30, 236):
        m = (x > vx + 8) & (x < vx + 106) & (y > 46) & (y < PISO)
        f[m] = f[m] * 0.5 + np.array([0.05, 0.065, 0.08]) * (0.7 + 0.3 * (y[m] - 46) / 150)[:, None]
        borde = m & ((np.abs(x - vx - 8) < 2.5) | (np.abs(x - vx - 106) < 2.5) | (np.abs(y - 46) < 2.5))
        f[borde] = [0.16, 0.16, 0.19]
        refl = m & (np.abs((x - vx) - (y - 46) * 0.7 - 20) < 5)
        f[refl] += 0.05
        foco = (np.abs(x - vx - 57) < 20) & (np.abs(y - 49) < 2)
        f[foco] = [0.55, 0.52, 0.45]; luz |= foco
    # vitrina central (la del maniquí estrella)
    cx0, cx1, cy0 = 116, 204, 54
    caja = (x > cx0) & (x < cx1) & (y > cy0) & (y < PISO - 10)
    ped = (x > 132) & (x < 188) & (y >= PISO - 22) & (y < PISO - 10)
    if not rota:
        cono = caja & (np.abs(x - 160) < 8 + (y - cy0) * 0.28)
        f[caja] = f[caja] * 0.6 + np.array([0.08, 0.09, 0.10])
        f[cono] += np.array([0.20, 0.19, 0.16]) * (1 - (y[cono] - cy0) / 160)[:, None]
        brillo = caja & (np.abs((x - cx0) - (y - cy0) * 0.45 - 12) < 3)
        f[brillo] += 0.12; luz |= cono
    else:
        f[caja] = f[caja] * 0.5
    marco = ((x > cx0 - 3) & (x < cx1 + 3) & (y > cy0 - 3) & (y < PISO - 7)) & ~caja
    f[marco] = [0.22, 0.22, 0.25] if not rota else [0.12, 0.12, 0.14]
    if rota:   # marco doblado y vidrio que queda en las esquinas
        f[(x > cx0) & (x < cx0 + 14) & (y > cy0) & (y < cy0 + 30) & (x - cx0 < 30 - (y - cy0))] = [0.10, 0.13, 0.15]
        f[(x < cx1) & (x > cx1 - 18) & (y > PISO - 50) & (y < PISO - 10) & (cx1 - x < (y - PISO + 50) * 0.4)] = [0.1, 0.13, 0.15]
    f[ped] = np.array([0.28, 0.27, 0.27]) * (0.8 + 0.3 * ((x[ped] - 132) / 56))[:, None]
    lam = (np.abs(x - 160) < 22) & (np.abs(y - cy0 + 6) < 2)
    f[lam] = [0.7, 0.66, 0.55] if not rota else [0.15, 0.14, 0.13]
    # piso de baldosas brillantes con reflejo
    piso = y >= PISO
    yy = (y - PISO) / (H - PISO)
    pc = (0.17 + 0.10 * (1 - yy))[..., None] * np.array([0.72, 0.70, 0.78])
    f = np.where(piso[..., None], pc, f)
    junta = piso & ((np.mod((x - 160) / (1 + yy * 1.6) + 400, 34) < 1.2) | (np.mod(y - PISO, 9) < 1))
    f[junta] *= 0.55
    f[piso & (np.abs(x - 160) < 60)] += 0.03
    return np.clip(f, 0, 1), piso, luz


# ---------------------------------------------------------------- utilidades de dibujo
def pegar(scr, img, m, x0, y0):
    h, w = m.shape
    ys0, xs0 = max(0, y0), max(0, x0); ys1, xs1 = min(H, y0 + h), min(W, x0 + w)
    if ys1 <= ys0 or xs1 <= xs0: return
    sub = m[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0]
    scr[ys0:ys1, xs0:xs1] = np.where(sub[..., None], img[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0], scr[ys0:ys1, xs0:xs1])


def punto(scr, x, y, col, r=1):
    x, y = int(x), int(y)
    if 0 <= x < W - r and 0 <= y < H - r:
        scr[y:y + r + 1, x:x + r + 1] = col


def cuantizar(rgb, m, pal):
    return conv.a_rgb(conv.tramar(rgb, pal, 0.04), [pal])


def girar(img, m, ang):
    """Rota una pieza ya cuantizada (para la corona que cae); vecino más cercano, como un sprite precalculado."""
    h, w = m.shape
    rgba = np.concatenate([(img * 255).astype(np.uint8), (m * 255).astype(np.uint8)[..., None]], -1)
    im = Image.fromarray(rgba, "RGBA").rotate(-math.degrees(ang), Image.NEAREST, expand=True)
    a = np.asarray(im).astype(float) / 255
    return a[..., :3], a[..., 3] > 0.5


# ---------------------------------------------------------------- muestra
def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jefe/estrella.gif"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print("render de los estados del cuerpo...", flush=True)
    estados = {}
    for clave, grupos in (("monton", ["montón"]), ("sin_corona", ["montón", "torso", "alas", "cabeza"]),
                          ("entero", P.GRUPOS), ("corona", ["corona"])):
        rgb, al, pid, nombres = P.render_grupos(grupos, ss=SS)
        estados[clave] = (tono(rgb), al > 0.5, pid, nombres)
        print(" ", clave, flush=True)
    rgb_e, m_e, pid_e, nom_e = estados["entero"]
    nucleo = m_e & (pid_e == nom_e.index("núcleo"))
    neon = m_e & (pid_e == nom_e.index("neón"))
    venas_luz = nucleo | neon
    # paleta del cuerpo (PAL1): 11 fijos + 2 del núcleo + 2 del neón que laten
    muestras = np.concatenate([rgb_e[m_e & ~venas_luz], estados["sin_corona"][0][estados["sin_corona"][1]]])
    pal_c = conv.paleta(muestras, 11)
    q = {k: cuantizar(v[0], v[1], pal_c) for k, v in estados.items()}
    m = {k: v[1] for k, v in estados.items()}
    m["corona"] = m["corona"]
    # corona sola como sprite (recorte) para cuando se suelta
    ys, xs = np.where(m["corona"])
    cy0, cy1, cx0, cx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    cor_img, cor_m = q["corona"][cy0:cy1, cx0:cx1], m["corona"][cy0:cy1, cx0:cx1]
    cor_neon = neon[cy0:cy1, cx0:cx1]
    cor_giros = []
    for i in range(32):
        cor_giros.append(girar(np.where(cor_neon[..., None], [1.0, 0.3, 0.75], cor_img), cor_m, 2 * math.pi * i / 32))
    # fondo (PAL0)
    f0, piso, luz0 = escenario(False)
    f1, _, _ = escenario(True)
    pal_f = conv.paleta(np.concatenate([f0.reshape(-1, 3), f1.reshape(-1, 3)])[::3], 15)
    fondo = [cuantizar(f0, None, pal_f), cuantizar(f1, None, pal_f)]
    # brazos y maniquí chico (PAL3)
    print("brazos en 64 ángulos...", flush=True)
    tramos = [P.tramo(2 * math.pi * i / NANG, ss=SS) for i in range(NANG)]
    manos = [P.mano(2 * math.pi * i / NANG, ss=SS) for i in range(NANG)]
    chico_rgb, chico_al = P.maniqui_chico(ss=SS)
    tramos = [(tono(c), a > 0.5) for c, a in tramos]
    manos = [(tono(c), a > 0.5) for c, a in manos]
    chico = (tono(chico_rgb), chico_al > 0.5)
    mues = np.concatenate([c[mm] for c, mm in tramos[::4] + manos[::4] + [chico]])
    pal_b = conv.paleta(mues, 15)
    tramos = [(cuantizar(c, mm, pal_b), mm) for c, mm in tramos]
    manos = [(cuantizar(c, mm, pal_b), mm) for c, mm in manos]
    chico = (cuantizar(chico[0], chico[1], pal_b), chico[1])
    # SERA (PAL2)
    lut = np.array(sera.PAL_A, float) / 255.0
    corre = [sera3d.dibujar(sera.corre(k)) for k in range(10)]
    salto = [sera3d.dibujar(sera.salto_giro(k)) for k in range(8)]
    apunta = sera3d.dibujar(sera.apunta(135)(0))

    rng = np.random.default_rng(9)
    particulas = []       # [x, y, vx, vy, vida, color, tamaño]
    disparos = []         # [x, y, vx, vy, blanco]
    sueltas = []          # piezas del brazo que cayeron: [x, y, vx, vy, ang, va, tipo]
    corona_libre = None   # [x, y, vx, vy, ang, va]
    golpes_corona = golpes_hombro = 0
    destello = 0
    tiene_corona, tiene_izq = True, True
    angs = {}
    cuadros = []
    MAG = np.array([1.0, 0.2, 0.8])

    for t in range(N):
        scr = fondo[0 if t < T_ROMPE else 1].copy()
        # la posesión: las luces de la tienda parpadean en magenta (cambio de paleta del plano A)
        if T_POSESION <= t < T_ROMPE and (t // 3) % 3 != 0:
            scr[luz0] = conv.ajustar(scr[luz0] * 0.5 + MAG * 0.45 * (0.5 + 0.5 * math.sin(t * 0.9)))
        # --- cuerpo en el plano B
        bob = round(2.5 * math.sin(t * 0.07)) if t >= T_RUGIDO else 0
        incl = 0.0
        if t >= T_RUGIDO:
            incl = 8 * math.sin(t * 0.035)
            if T_GOLPE - 12 < t < T_GOLPE + 30: incl -= 10
            if not tiene_izq: incl += 6
        sube = 0
        if t < T_REVELA:
            sube = 70 - 70 * suave((t - T_ROMPE) / 40) + (6 * math.sin((t - T_ROMPE) * 0.5) * max(0, 1 - (t - T_ROMPE - 40) / 10) if t > T_ROMPE + 40 else 0)
        if t < T_ROMPE: estado = None
        elif t < T_REVELA: estado = "monton"
        elif t < T_CORONA + 22 or not tiene_corona: estado = "sin_corona"
        else: estado = "entero"
        linea = None
        if T_REVELA <= t < T_CORONA:
            linea = BH - 1 - int((BH - 28) * (t - T_REVELA) / (T_CORONA - T_REVELA - 8))   # fila del barrido
        if estado:
            cq = q[estado].copy(); mq = m[estado].copy()
            if linea is not None:          # arriba de la línea sigue el montón solo
                cq[:max(0, linea)] = q["monton"][:max(0, linea)]; mq[:max(0, linea)] = m["monton"][:max(0, linea)]
            if estado != "monton":
                p = 0.5 + 0.5 * math.sin(t * 0.16)
                cq[nucleo & mq] = conv.ajustar(np.array([0.55 + 0.45 * p, 0.06 + 0.3 * p, 0.45 + 0.45 * p]))
                if estado == "entero":
                    on = t > T_CORONA + 30 and (t // 5) % 11 != 0
                    cq[neon] = conv.ajustar(np.array([1.0, 0.32, 0.78]) if on else np.array([0.35, 0.10, 0.28]))
            if destello:
                cq = conv.ajustar(cq * 0.45 + 0.6)
            for yy in range(BH):
                ty = BY + bob + yy + int(round(sube))
                if not 0 <= ty < H: continue
                off = round(incl * (BH - yy) / BH)
                fila = mq[yy]
                if not fila.any(): continue
                xs = np.arange(BW) + BX + off
                ok = fila & (xs >= 0) & (xs < W)
                scr[ty, xs[ok]] = cq[yy][ok]
                if linea is not None and abs(yy - linea) <= 1:
                    scr[ty, xs[ok]] = conv.ajustar(np.array([1.0, 0.45, 0.9]) if yy == linea else MAG * 0.8)
            # chispas del barrido
            if linea is not None and t % 2 == 0:
                fila = np.where(m["sin_corona"][max(0, linea)])[0]
                if len(fila):
                    for _ in range(3):
                        px = BX + rng.choice(fila)
                        particulas.append([px, BY + linea, rng.uniform(-1, 1), rng.uniform(-2.2, -0.4), 0, MAG, 1])
        # piso delante del cuerpo (plano A, prioridad alta)
        scr[piso] = fondo[0 if t < T_ROMPE else 1][piso]

        def desplazado(px, py):        # dónde queda un punto del cuerpo con respiración e inclinación
            yy = py - BY
            return px + round(incl * (BH - yy) / BH), py + bob

        # --- maniquí chico: en su vitrina, flota hasta el núcleo y se funde
        if t < T_REVELA + 34:
            ci, cm = chico
            cx, cy = 160, PISO - 12 - 48
            if t >= T_ROMPE:
                k = suave((t - T_ROMPE) / 45)
                cx, cy = 160 + 2 * math.sin(t * 0.3), cy + (CORE[1] - cy) * k
            img = ci
            if (T_POSESION <= t and (t // 4) % 2) or t >= T_ROMPE:
                img = conv.ajustar(ci * 0.55 + MAG * 0.5)
            visible = cm.copy()
            if linea is not None and BY + linea < cy + 48:       # el barrido lo va tragando desde abajo
                corte = int(BY + linea - (cy - 48))
                visible[max(0, corte):] = False
            pegar(scr, img, visible, int(cx - 24), int(cy - 48))
        if t == T_ROMPE:             # revienta el vidrio de la vitrina
            for _ in range(60):
                particulas.append([rng.uniform(118, 202), rng.uniform(56, PISO - 12), rng.uniform(-4, 4),
                                   rng.uniform(-4, 1), 0, np.array([0.55, 0.7, 0.75]), int(rng.integers(1, 3))])
        # --- corona: cae desde arriba y se encaja
        if T_CORONA - 6 <= t < T_CORONA + 22:
            k = (t - T_CORONA + 6) / 22
            dy = -110 * (1 - min(1, k)) ** 2 + (5 * math.sin((t - T_CORONA - 16) * 0.9) * max(0, 1 - (t - T_CORONA - 16) / 6) if t > T_CORONA + 16 else 0)
            img = np.where(cor_neon[..., None], conv.ajustar(np.array([0.35, 0.1, 0.28])), cor_img)
            pegar(scr, img, cor_m, BX + cx0, BY + cy0 + int(dy))
            if t == T_CORONA + 16:
                for _ in range(20):
                    particulas.append([CABEZA[0] + rng.uniform(-30, 30), CABEZA[1] - 30 + rng.uniform(-4, 4),
                                       rng.uniform(-2, 2), rng.uniform(-2, 0), 0, np.array([1.0, 0.8, 0.9]), 1])
        # --- brazos (sprites, cinemática inversa)
        if t >= T_BRAZOS:
            for lado, hombro, fobj, codo in ((0, HOMBRO_I, objetivo_izq, 1), (1, HOMBRO_D, objetivo_der, -1)):
                if lado == 0 and not tiene_izq: continue
                s = desplazado(*hombro)
                e, mp = ik(s, fobj(t), SEG_L, SEG_L, codo)
                ang2 = math.atan2(mp[1] - e[1], mp[0] - e[0])
                piezas = [((s[0] + e[0]) / 2, (s[1] + e[1]) / 2, math.atan2(e[1] - s[1], e[0] - s[0]), "t"),
                          ((e[0] + mp[0]) / 2, (e[1] + mp[1]) / 2, ang2, "t"),
                          (mp[0], mp[1], ang2, "m")]
                if lado == 0 and t == T_BRAZO_CAE:     # el brazo se suelta: cada pieza cae por su cuenta
                    tiene_izq = False
                    for (cx, cy, a, tipo) in piezas:
                        sueltas.append([cx, cy, rng.uniform(-2.5, -0.5), rng.uniform(-3, -1), a, rng.uniform(-0.25, 0.25), tipo])
                    for _ in range(40):
                        particulas.append([s[0], s[1], rng.uniform(-3, 3), rng.uniform(-3, 1), 0, MAG, int(rng.integers(1, 3))])
                    continue
                for j, (cx, cy, a, tipo) in enumerate(piezas):
                    ia = round(-a / (2 * math.pi) * NANG) % NANG     # y de pantalla hacia abajo: ángulo al revés
                    clave = (lado, j)
                    if clave not in angs or t % 2 == lado:   # cada brazo renueva su dibujo en cuadros alternos
                        angs[clave] = ia
                    img, mm = (tramos if tipo == "t" else manos)[angs[clave]]
                    hh, ww = mm.shape
                    pegar(scr, img, mm, round(cx - ww / 2), round(cy - hh / 2))
                yy0, xx0 = np.mgrid[-5:6, -5:6]
                for dy, dx in zip(*np.where(np.hypot(yy0, xx0) < 5)):
                    punto(scr, e[0] + dx - 5, e[1] + dy - 5, conv.ajustar(np.array([0.08, 0.08, 0.1]) + (0.16 if dy + dx < 7 else 0)), 0)
        # --- piezas sueltas del brazo
        for pz in sueltas:
            pz[3] += 0.28; pz[0] += pz[2]; pz[1] += pz[3]; pz[4] += pz[5]
            if pz[1] > PISO - 8:
                pz[1] = PISO - 8
                if abs(pz[3]) > 1.5:
                    for _ in range(6):
                        particulas.append([pz[0], PISO - 2, rng.uniform(-2, 2), rng.uniform(-2.5, -0.5), 0, np.array([0.5, 0.48, 0.45]), 1])
                pz[3] *= -0.32; pz[2] *= 0.6; pz[5] *= 0.5
            ia = round(-pz[4] / (2 * math.pi) * NANG) % NANG
            img, mm = (tramos if pz[6] == "t" else manos)[ia]
            pegar(scr, img, mm, round(pz[0] - mm.shape[1] / 2), round(pz[1] - mm.shape[0] / 2))
        # --- corona suelta
        if t == T_CORONA_CAE:
            tiene_corona = False
            x0, y0 = desplazado(BX + cx0, BY + cy0)
            corona_libre = [x0 + cor_m.shape[1] / 2, y0 + cor_m.shape[0] / 2, -1.2, -2.5, 0.0, -0.09]
            for _ in range(30):
                particulas.append([corona_libre[0] + rng.uniform(-30, 30), corona_libre[1] + rng.uniform(-10, 10),
                                   rng.uniform(-2, 2), rng.uniform(-3, 0), 0, np.array([1.0, 0.4, 0.8]), 1])
        if corona_libre is not None:
            c = corona_libre
            c[3] += 0.3; c[0] += c[2]; c[1] += c[3]; c[4] += c[5]
            if c[1] > PISO - 14:           # se hace pedazos contra el piso
                for _ in range(70):
                    col = [np.array([0.32, 0.31, 0.34]), np.array([1.0, 0.35, 0.8]), np.array([0.55, 0.55, 0.6])][int(rng.integers(0, 3))]
                    particulas.append([c[0] + rng.uniform(-36, 36), PISO - 6, rng.uniform(-3.5, 3.5), rng.uniform(-6, -1), 0, col, int(rng.integers(1, 4))])
                corona_libre = None
            else:
                gi, gm = cor_giros[round(c[4] / (2 * math.pi) * 32) % 32]
                gi = conv.ajustar(gi)
                pegar(scr, gi, gm, round(c[0] - gm.shape[1] / 2), round(c[1] - gm.shape[0] / 2))
        # --- golpe al piso: polvo y onda
        if t == T_GOLPE:
            gx = objetivo_izq(t)[0]
            for _ in range(30):
                particulas.append([gx + rng.uniform(-12, 12), PISO - 2, rng.uniform(-3, 3), rng.uniform(-3.5, -0.5), 0, np.array([0.55, 0.52, 0.5]), 1])
        if T_GOLPE <= t < T_GOLPE + 32:
            r = (t - T_GOLPE) * 7; gx = objetivo_izq(T_GOLPE)[0]
            for sgn in (-1, 1):
                px = int(gx + sgn * r)
                if 0 <= px < W - 8:
                    scr[PISO - 3:PISO, px:px + 8] = conv.ajustar(np.array([0.85, 0.8, 0.72]))
        # --- SERA
        if t >= T_SERA:
            if t < T_SERA + 40:
                sx, spr, sy = W + 30 - (t - T_SERA) * 1.6, corre[(t // 3) % 10], PISO - sera.FH + 4
            elif T_GOLPE + 4 <= t < T_GOLPE + 42:
                k = (t - T_GOLPE - 4) / 38
                sx, spr, sy = 286, salto[(t // 3) % 8], PISO - sera.FH + 4 - 64 * 4 * k * (1 - k)
            else:
                sx, spr, sy = 286, apunta, PISO - sera.FH + 4
            img = lut[spr][:, ::-1]
            pegar(scr, img, (spr > 0)[:, ::-1], int(sx - sera.FW / 2), int(sy))
            dispara = spr is apunta and t % 11 == 0 and (t < T_BRAZO_CAE + 40)
            if dispara:
                blanco = "corona" if tiene_corona else "hombro"
                tx, ty = (CABEZA[0], CABEZA[1] - 26) if blanco == "corona" else HOMBRO_I
                ox, oy = sx - 26, sy + 18
                d = math.hypot(tx - ox, ty - oy)
                disparos.append([ox, oy, (tx - ox) / d * 7, (ty - oy) / d * 7, blanco, tx, ty])
        # --- disparos de SERA (chispas azules)
        vivos = []
        for d in disparos:
            d[0] += d[2]; d[1] += d[3]
            if math.hypot(d[0] - d[5], d[1] - d[6]) < 8:
                destello = 3
                if d[4] == "corona": golpes_corona += 1
                else: golpes_hombro += 1
                for _ in range(8):
                    particulas.append([d[0], d[1], rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 1), 0, np.array([0.6, 0.85, 1.0]), 1])
                continue
            for k in range(4):
                punto(scr, d[0] - d[2] * k * 0.35, d[1] - d[3] * k * 0.35, conv.ajustar(np.array([0.4, 0.75, 1.0]) * (1 - k * 0.2) + (0.3 if k == 0 else 0)), 1 if k < 2 else 0)
            vivos.append(d)
        disparos = vivos
        destello = max(0, destello - 1)
        # --- partículas
        vivas = []
        for p_ in particulas:
            p_[0] += p_[2]; p_[1] += p_[3]; p_[3] += 0.16; p_[4] += 1
            if p_[1] > PISO - 1 and p_[3] > 0: p_[3] *= -0.3; p_[2] *= 0.7; p_[1] = PISO - 1
            if p_[4] < 55:
                punto(scr, p_[0], p_[1], conv.ajustar(p_[5] * (1 - p_[4] / 70)), p_[6] - 1 if p_[6] > 1 else 0)
                vivas.append(p_)
        particulas = vivas
        # temblores: al rugir, al golpear, al perder piezas (scroll vertical de los dos planos)
        for t0, dur, amp in ((T_RUGIDO, 26, 3), (T_GOLPE, 16, 4), (T_CORONA_CAE, 10, 2), (T_BRAZO_CAE, 14, 3)):
            if t0 <= t < t0 + dur:
                scr = np.roll(scr, int(amp * math.sin((t - t0) * 2.3)), 0)
        if T_RUGIDO <= t < T_RUGIDO + 8 and t % 2 == 0:
            scr = conv.ajustar(scr * 0.6 + MAG * 0.35)
        cuadros.append(conv.ajustar(scr))
        if t % 100 == 0: print("cuadro", t, flush=True)

    ims = [Image.fromarray(conv.png(c)).resize((W * 2, H * 2), Image.NEAREST) for c in cuadros]
    ims[0].save(out, save_all=True, append_images=ims[1::2], duration=33, loop=0, optimize=True)
    # hoja: 6 momentos
    marcas = [20, 100, 150, 205, T_GOLPE - 4, T_CORONA_CAE + 14, T_BRAZO_CAE + 10, N - 1]
    hoja = Image.new("RGB", (W * 4, H * 2))
    for i, f in enumerate(marcas):
        hoja.paste(Image.fromarray(conv.png(cuadros[f])), ((i % 4) * W, (i // 4) * H))
    hoja.resize((W * 8, H * 4), Image.NEAREST).save(out.replace(".gif", "_hoja.png"))
    ims[T_GOLPE - 4].save(out.replace(".gif", ".png"))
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
    # presupuesto de VRAM (tiles de 8x8 distintos)
    def tiles(img, mk):
        hh, ww = mk.shape
        hh8, ww8 = (hh + 7) // 8 * 8, (ww + 7) // 8 * 8
        a = np.zeros((hh8, ww8, 3)); a[:hh, :ww] = np.where(mk[..., None], img, -1)
        t_ = a.reshape(hh8 // 8, 8, ww8 // 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 192)
        llenos = t_[(t_ >= 0).any(1)]
        return len(llenos), len(np.unique(np.round(llenos * 255).astype(np.int16), axis=0))
    for k in ("monton", "sin_corona", "entero"):
        print("plano B", k, "tiles con dibujo / distintos:", tiles(q[k], m[k]))
    print("fondo tiles distintos:", tiles(fondo[1], np.ones((H, W), bool)))
    print("corona sprite", cor_m.shape, "tramo", tramos[8][1].shape, "mano", manos[8][1].shape)
    print("listo", out, len(cuadros), "cuadros")


if __name__ == "__main__":
    main()
