"""Zona 6, cuevas inundadas: la misma roca fracturada de las cuevas, pero media pantalla está bajo el agua.

El agua no es una capa dibujada: el motor cambia las paletas por H-int en la línea del agua (todo lo de abajo se
ve verde azulado y más oscuro) y bajo esa línea cada fila de los dos planos se corre un poco con un seno, así el
fondo ondula. Los sprites cambian de color pero no ondulan. Cuesta solo una interrupción por cuadro.

Plano B: techo con estalactitas (0-72, scroll 0,5), galería del fondo con la superficie del agua y su reflejo
(72-150, 0,22), fondo sumergido con algas y cristales (150-256, 0,5 a 0,8). Plano A: roca húmeda, una cornisa
que sale del agua y el piso sumergido donde camina SERA."""
import numpy as np
import ruido, relieve as R
from zona_cuevas import (roca, alto_roca, formaciones, capa, componer, cristales, borde_p, periodica, tono, borde,
                         LUZ, _yx)

AGUA_B = 150             # fila del agua en el plano B
AGUA = AGUA_B - 16       # y en la pantalla (el plano B se ve desde la fila 16)
COMUN = 7


def algas(h, w, n, y_base, alto, seed):
    rng = np.random.default_rng(seed)
    yy, xx = _yx(h, w)
    m = np.zeros((h, w), bool)
    for _ in range(n):
        x0 = rng.uniform(0, w); L = rng.uniform(*alto); fase = rng.uniform(0, 6)
        y0 = y_base[int(x0) % w]
        t = ((y0 - yy) / L)
        cx = x0 + np.sin(yy / 9 + fase) * 4 * t.clip(0, 1)
        dx = (xx - cx + w / 2) % w - w / 2
        m |= (t >= 0) & (t <= 1) & (np.abs(dx) < 2.2 * (1 - t * 0.6))
    return m


def fondo_b_capas(w=512, h=256, R1=72):
    yy, xx = _yx(h, w)
    niebla = (0.015, 0.045, 0.05)
    out = np.array(niebla)[None, None] * np.ones((h, w, 1)) * (1.5 - 0.7 * np.abs(yy / h - 0.45))[..., None]
    verde = (0.3, 1.4, 0.9); cian = (0.3, 1.2, 1.5)
    # galería del fondo: roca lejana sobre el agua (72-150) y su reflejo justo debajo de la superficie
    techo = borde_p(w, R1 + 6, 5, 40, 600); orilla = borde_p(w, AGUA_B - 16, 6, 50, 601)
    m = (yy < techo[None]) | ((yy > orilla[None]) & (yy < AGUA_B))
    m |= formaciones(h, w, 28, 602, (10, 40), (5, 12), True, techo) & (yy < AGUA_B - 4)
    m |= formaciones(h, w, 18, 607, (8, 34), (6, 16), False, orilla) & (yy < AGUA_B)
    for cx in (60, 300, 455):                       # columnas lejanas que bajan hasta el agua
        ww = 14 + (ruido.fbm(yy / 12, np.full_like(yy, cx / 9), 4, cx) - 0.5) * 12
        dx = (xx - cx + w / 2) % w - w / 2
        m |= (np.abs(dx) < ww / 2 * (0.5 + 2.5 * ((yy - 110) / 80) ** 2)) & (yy < AGUA_B) & (yy >= R1)
    alb = periodica(roca(h, w, 603, (0.3, 0.33, 0.32)))
    al = periodica(alto_roca(m, 604, 5, 8, 2.5))
    luces = [((180, 120, 60), tuple(np.array(verde) * 0.3), 90), ((400, 110, 60), tuple(np.array(cian) * 0.3), 80)]
    c, _ = capa(h, w, m, al, alb, luces, 0.65, niebla, brillo=0.3)
    out = np.where(m[..., None], c, out)
    # reflejo: las filas de arriba del agua, al revés y oscurecidas, con ondas finas (en 140-150 y 150-160)
    for y in range(AGUA_B, AGUA_B + 22):
        src = 2 * AGUA_B - y - 1
        k = 0.55 * (1 - (y - AGUA_B) / 22)
        corr = int(round(1.5 * np.sin(y * 1.3)))
        out[y] = out[y] * (1 - k) + np.roll(out[src], corr, 0) * k
    # superficie: brillos sueltos
    brillo = (periodica(ruido.fbm(xx / 6, yy / 1.5, 3, 605)) > 0.66) & (np.abs(yy - AGUA_B) < 2)
    out = np.where(brillo[..., None], np.array([0.35, 0.6, 0.6]), out)
    # fondo sumergido (150-256): rocas, algas y cristales
    lejos = borde_p(w, 172, 12, 45, 640)
    ml = (yy > lejos[None]) & (yy >= AGUA_B + 4)
    alb = periodica(roca(h, w, 641, (0.3, 0.34, 0.32)))
    c, _ = capa(h, w, ml, periodica(alto_roca(ml, 642, 5, 8, 2.5)), alb,
                [((250, 170, 60), (0.2, 0.6, 0.5), 120)], 0.7, niebla, brillo=0.2)
    out = np.where(ml[..., None], c, out)
    rayos = np.zeros((h, w))
    for x0 in (70, 210, 330, 470):                  # haces de luz que entran por la superficie
        t = (yy - AGUA_B).clip(0)
        s_ = np.abs((xx - x0 - t * 0.35 + w / 2) % w - w / 2)
        rayos += np.exp(-(s_ / (5 + t * 0.12)) ** 2) * np.exp(-t / 50) * (yy > AGUA_B)
    out = out + rayos[..., None] * np.array([0.05, 0.12, 0.11])
    for k, (base, amp, esc, prof) in enumerate([(200, 14, 0.6, 0.5), (226, 12, 1.0, 0.1)]):
        piso = borde_p(w, base, amp, 60, 610 + k)
        m = (yy > piso[None]) & (yy >= AGUA_B + 8)
        m |= formaciones(h, w, 8, 612 + k, (10, 34 * esc), (10 * esc, 26 * esc), False, piso) & (yy >= AGUA_B + 8)
        alb = periodica(roca(h, w, 614 + k, (0.34, 0.36, 0.33)))
        al = periodica(alto_roca(m, 615 + k, 6 + 2 * k, 10 + 6 * k, 3 + k))
        luces = [((120, 220, 40), verde, 90), ((380, 230, 40), cian, 100)]
        c, _ = capa(h, w, m, al, alb, [(p, tuple(np.array(cc) * (0.4 + 0.6 * k)), r) for p, cc, r in luces],
                    prof, niebla, brillo=0.3)
        out = np.where(m[..., None], c, out)
        ma = algas(h, w, 30 + 20 * k, piso, (14, 40 + 16 * k), 620 + k) & (yy >= AGUA_B + 8)
        ca = np.array([0.12, 0.3, 0.12]) * (0.6 + 0.8 * periodica(ruido.fbm(xx / 3, yy / 6, 3, 622 + k)))[..., None]
        out = np.where(ma[..., None], ca * (1 - prof) + np.array(niebla) * prof, out)
    # techo cercano (0-72)
    techo = borde_p(w, 12, 7, 60, 630)
    m = (yy < techo[None]) | formaciones(h, w, 20, 631, (16, R1 - 4 - 20), (8, 22), True, techo)
    m &= yy < R1
    alb = periodica(roca(h, w, 632, (0.34, 0.33, 0.33)))
    al = periodica(alto_roca(m, 633, 8, 18, 4))
    c, _ = capa(h, w, m, al, alb, [((150, 40, 40), (0.3, 0.9, 0.7), 110), ((400, 40, 40), cian, 90)], 0.05,
                niebla, brillo=0.5)
    out = np.where(m[..., None], c, out)
    cm, ch = cristales(h, w, [(130, 228, 7, 18), (390, 236, 6, 16)], 21)
    out = np.where(cm[..., None], np.array([0.35, 0.9, 0.8]), out)
    out = R.halo(out, cm, (0.06, 0.35, 0.3), 9, 0.8)
    img = tono(out, 2.3, 0.2)
    bandas = [(0, R1, 0.5, 0.5, 0.0), (R1, AGUA_B, 0.22, 0.22, 0.0), (AGUA_B, h, 0.5, 0.8, 0.0)]
    return dict(marcos=[img], bandas=bandas, regiones=[], agua=AGUA)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    x = xx[0]
    techo = borde(w, 16, 7, 50, 701)
    piso = borde(w, 186, 5, 80, 702)
    cornisa = 1 / (1 + np.exp(-(x - 330) / 5)) * (1 - 1 / (1 + np.exp(-(x - 470) / 8)))
    piso = piso - 70 * cornisa + (ruido.fbm(x / 20, np.zeros(w), 3, 703) - .5) * 8 * cornisa
    m = (yy < techo[None]) | (yy > piso[None])
    m |= formaciones(h, w, 9, 704, (20, 64), (10, 24), True, techo)
    m |= formaciones(h, w, 5, 705, (10, 26), (12, 24), False, None) & (yy > 150)
    m |= xx < 26 + (ruido.fbm(yy / 18, np.zeros_like(yy), 4, 706) - 0.5) * 36
    alb = roca(h, w, 707, (0.28, 0.3, 0.27))
    alb = alb * np.where(ruido.fbm(xx / 10, yy / 40, 3, 708) > 0.55, 0.65, 1.0)[..., None]
    musgo = (ruido.fbm(xx / 7, yy / 7, 3, 709) > 0.6) & (np.abs(yy - AGUA) < 10)     # verdín en la línea del agua
    alb = np.where(musgo[..., None], np.array([0.12, 0.26, 0.14]), alb)
    al = alto_roca(m, 710, 9, 26, 6)
    luces = [((400, 100, 50), (0.3, 1.3, 1.0), 120), ((140, 60, 80), (0.8, 0.9, 0.8), 160)]
    c = R.sombrear(al, alb, luz=LUZ, luz_col=(0.1, 0.16, 0.18), amb=(0.02, 0.03, 0.035), puntuales=luces,
                   brillo=0.9, dureza=30)
    cm, ch = cristales(h, w, [(400, int(piso[400]) + 2, 7, 24)], 31)
    cc = R.sombrear(ch, np.ones((h, w, 3)) * np.array([0.3, 0.9, 0.75]), luz=LUZ, amb=(0.4, 1.0, 0.85),
                    brillo=1.2, dureza=10)
    c = np.where(cm[..., None], cc, c)
    m = m | cm
    c = R.halo(c * m[..., None], cm, (0.08, 0.4, 0.33), 8, 0.6)
    return tono(c, 1.5), m.astype(float)
