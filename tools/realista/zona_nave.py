"""Zona 9, nave nodriza: el interior de la nave enterrada en el centro del planeta. Costillas biomecánicas que se
pierden en la distancia, tiras de luz alienígena y conductos por donde corre la energía.

Plano B, cada franja con su scroll:
  0-64     techo cercano: costillas grandes y placas (0,5)
  64-176   la sala al fondo: tres filas de arcos con niebla verde y un conducto con pulsos de energía (0,15),
           los pulsos corren en 8 cuadros animados
  176-256  maquinaria cercana: cápsulas, tubos y lomos acanalados (0,5 a 0,8)
Plano A: cubierta de paneles con juntas que brillan, columnas acanaladas, una plataforma flotante con luces debajo y
cápsulas de incubación."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, relieve as R
from zona_cuevas import borde_p, borde, periodica, tono, _yx

LUZ = (-0.35, 0.6, 0.72)
COMUN = 8
VERDE = np.array([0.3, 1.15, 0.65]); AMBAR = np.array([1.2, 0.6, 0.18])
CASCO = np.array([0.13, 0.13, 0.14])


def casco(h, w, seed, base=CASCO):
    """Metal orgánico: placas grandes con juntas, poros y un brillo grasoso que varía."""
    yy, xx = _yx(h, w)
    f = periodica(ruido.fbm(xx / 40, yy / 40, 4, seed))
    c = np.asarray(base)[None, None] * (0.8 + 0.45 * f)[..., None]
    poros = periodica(ruido.celdas(xx / 6, yy / 6, seed + 3)[0]) < 0.12
    return np.where(poros[..., None], c * 0.6, c)


def arcos(h, w, P, apice, arranque, piso, grueso, seed, desfase=0.0):
    """Fila de arcos ojivales que se repite cada P px (P divide a w, así el plano empata).
    Devuelve (máscara, alto, distancia al eje de la costilla en [0,1])."""
    yy, xx = _yx(h, w)
    u = ((xx + desfase) % P) / P - 0.5                        # -0.5..0.5 dentro de cada arco
    au = np.abs(u)
    curva = apice + (arranque - apice) * (2 * au) ** 1.6      # la costilla del arco
    d_arco = np.abs(yy - curva) / grueso
    d_col = (0.5 - au) * P / (grueso * 1.2)                   # columna: pegada al borde de cada celda
    nudos = 1 + 0.25 * np.sin(yy / 3.0) ** 8                  # segmentos, como vértebras
    d = np.where(yy < arranque, d_arco, d_col) / nudos
    d = np.minimum(d, np.where(yy >= apice - grueso, d_col, 9))
    m = (d < 1) & (yy >= apice - grueso) & (yy <= piso)
    alto = (1 - d.clip(0, 1) ** 2) * grueso * 0.8 + (ruido.fbm(xx / 5, yy / 5, 2, seed) - 0.5) * 2
    return m, alto * m, d


def costillas_techo(h, w, P, abajo, seed):
    """Costillas que cuelgan del techo hacia el espectador: anchas arriba, finas al bajar."""
    yy, xx = _yx(h, w)
    u = ((xx % P) / P - 0.5)
    lim = borde_p(w, abajo, 4, 40, seed)[None]
    ancho = 0.16 * (1 - (yy / lim).clip(0, 1)) ** 0.6 + 0.04
    d = np.abs(u) / ancho
    m = (d < 1) & (yy < lim)
    placa = yy < 14 + 6 * np.cos(u * 2 * np.pi)              # la placa del techo entre costillas
    return m, placa & ~m, d


def fondo_b_capas(w=512, h=256, R1=64, R2=176, cuadros=8):
    yy, xx = _yx(h, w)
    niebla = np.array([0.015, 0.04, 0.035])
    base = niebla[None, None] * (0.4 + 0.9 * np.exp(-((yy - 128) / 40) ** 2))[..., None] * np.ones((h, w, 1))
    # pared del fondo: hexágonos tenues y tiras de luz horizontales
    f1, f2 = ruido.celdas(xx / 10, yy / 10, 1201)
    hexa = periodica(f2 - f1) < 0.06
    base = np.where((hexa & (yy > 78) & (yy < 168))[..., None], base * 1.6, base)
    for y0 in (96, 118):
        tira = np.exp(-((yy - y0) / 0.8) ** 2) * (0.5 + 0.5 * np.sin(xx / 9) ** 2)
        base = base + (tira * 0.25)[..., None] * VERDE
    # tres filas de arcos, de lejos a cerca, cada vez más grandes y menos tapados por la niebla
    filas = [(64, 84, 120, 166, 3, 0.25, 1210, 0), (128, 78, 128, 170, 5, 0.5, 1211, 32),
             (256, 72, 136, 174, 8, 0.85, 1212, 96)]
    for (P, ap, arr, piso, gr, cerca, sd, des) in filas:
        m, alto, d = arcos(h, w, P, ap, arr, piso, gr, sd, des)
        m &= (yy > R1 + 6) & (yy < R2 - 2)
        luces = [((x, 128, 60), tuple(VERDE * 0.6), 140) for x in range(0, w + 1, 128)]
        c = R.sombrear(alto, casco(h, w, sd) * (0.5 + 0.5 * cerca), luz=LUZ, luz_col=(0.3, 0.32, 0.34),
                       amb=(0.01, 0.015, 0.015), puntuales=luces, brillo=0.8, dureza=30)
        c = c + VERDE[None, None] * (np.exp(-(d / 0.07) ** 2) * m * 0.45 * cerca)[..., None]   # luz por el eje
        c = c * cerca + niebla * 2.0 * (1 - cerca)
        base = np.where(m[..., None], c, base)
    # piso del fondo: una banda oscura con reflejos
    piso_m = (yy > 166) & (yy < R2)
    base = np.where(piso_m[..., None], niebla * 0.5 + VERDE * 0.05 * (np.sin(xx / 4) > 0.9)[..., None], base)
    # techo cercano (0-64)
    cm, placa, dc = costillas_techo(h, w, 128, R1 - 6, 1220)
    alto = (1 - dc.clip(0, 1) ** 2) * 10 * cm + (ruido.fbm(xx / 6, yy / 6, 3, 1221) - 0.5) * 3 * cm
    ct = R.sombrear(alto, casco(h, w, 1222) * 1.2, luz=LUZ, luz_col=(0.4, 0.5, 0.48), amb=(0.03, 0.04, 0.04),
                    brillo=1.0, dureza=28)
    nervio = (dc < 0.12) & cm & (np.sin(yy / 2.5) > -0.3)
    ct = np.where(nervio[..., None], VERDE * 0.9, ct)
    pl = R.sombrear(periodica(ruido.fbm(xx / 10, yy / 10, 3, 1223)) * 4 * placa, casco(h, w, 1224) * 0.7,
                    luz=LUZ, luz_col=(0.3, 0.35, 0.35), amb=(0.02, 0.025, 0.025))
    puntos = placa & (ruido.valor(xx / 1.0, yy / 1.0, 1225) > 0.97)
    pl = np.where(puntos[..., None], AMBAR * 0.8, pl)
    base = np.where(placa[..., None], pl, base)
    base = np.where(cm[..., None], ct, base)
    # maquinaria cercana (176-256): lomos acanalados y cápsulas
    lomo = yy > borde_p(w, 206, 12, 50, 1230)[None]
    acan = np.sin(xx / 3.0) * 1.5
    al = periodica(R.domo(lomo, 12, 3, 22)) + acan * lomo
    cl = R.sombrear(al, casco(h, w, 1231) * 0.9, luz=LUZ, luz_col=(0.35, 0.42, 0.4), amb=(0.02, 0.03, 0.03),
                    brillo=0.9, dureza=26)
    base = np.where(lomo[..., None], cl, base)
    rng = np.random.default_rng(1240)
    capsulas = np.zeros((h, w), bool); brillo_c = np.zeros((h, w))
    for i in range(6):
        cx = rng.uniform(0, w); cy = rng.uniform(206, 224); a = rng.uniform(9, 14); b = a * 1.7
        dx = (xx - cx + w / 2) % w - w / 2
        e = (dx / a) ** 2 + ((yy - cy) / b) ** 2
        capsulas |= (e < 1) & (yy >= R2 + 6)
        brillo_c = np.maximum(brillo_c, np.exp(-e * 2.2) * (e < 1))
    alc = R.domo(capsulas, 6, 3, 12)
    cc = R.sombrear(alc, np.ones((h, w, 3)) * 0.12, luz=LUZ, luz_col=(0.5, 0.6, 0.55), amb=(0.02, 0.03, 0.03),
                    brillo=1.6, dureza=40)
    cc = cc + AMBAR[None, None] * brillo_c[..., None] * 0.7
    base = np.where(capsulas[..., None], cc, base)
    base = R.halo(base, capsulas, AMBAR * 0.12, 8, 1.0) * np.where((yy >= R2 + 2)[..., None], 1, 0) + \
        base * np.where((yy >= R2 + 2)[..., None], 0, 1)
    # conducto de energía en la sala del fondo (148-164): los pulsos corren 8 px por cuadro, el ciclo empata
    tubo = (yy >= 150) & (yy < 162)
    perfil = 1 - ((yy - 156) / 6) ** 2
    altt = perfil.clip(0) * 6 * tubo
    ctb = R.sombrear(altt, np.ones((h, w, 3)) * 0.14, luz=LUZ, luz_col=(0.4, 0.5, 0.45), amb=(0.03, 0.04, 0.04),
                     brillo=1.4, dureza=34)
    abraz = tubo & ((xx % 32) < 3)
    ctb = np.where(abraz[..., None], ctb * 0.5, ctb)
    foco = abraz & (np.abs(yy - 156) < 1.5)
    ctb = np.where(foco[..., None], AMBAR, ctb)
    marcos = []
    for k in range(cuadros):
        img = np.where(tubo[..., None], ctb, base)
        fase = ((xx - 8 * k) % 64) / 64
        pulso = np.exp(-((fase - 0.5) / 0.08) ** 2) * perfil.clip(0) ** 0.5 * tubo * ~abraz
        img = img + VERDE[None, None] * (pulso * 1.1)[..., None]
        marcos.append(tono(img, 0.9, 0.5))
    regiones = [(144, 168, 0, w)]
    bandas = [(0, R1, 0.5, 0.5, 0.0), (R1, R2, 0.15, 0.15, 0.0), (R2, h, 0.5, 0.8, 0.0)]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    piso = 192
    cub = yy >= piso
    # cubierta: paneles con juntas que brillan
    jx = (xx % 48) < 1.5; jy = np.abs(yy - 200) < 0.8
    altc = (1 - jx - jy).clip(0) * 3 * cub + (ruido.fbm(xx / 9, yy / 9, 3, 1300) - 0.5) * 2 * cub
    cc = R.sombrear(altc, casco(h, w, 1301) * 0.8, luz=LUZ, luz_col=(0.45, 0.5, 0.5), amb=(0.03, 0.04, 0.04),
                    brillo=1.0, dureza=30, puntuales=[((250, 170, 40), tuple(VERDE * 0.7), 120)])
    junta = cub & (jx | jy)
    cc = np.where(junta[..., None], VERDE * 0.3, cc)
    filo = np.abs(yy - piso) < 1
    cc = np.where(filo[..., None], cc + VERDE * 0.35, cc)
    m = cub.copy(); c = cc
    # columnas acanaladas a los lados, con una costilla que las une arriba
    for (x0, ancho) in ((40, 34), (488, 30)):
        col = (np.abs(xx - x0) < ancho / 2) & (yy < piso)
        dx = (xx - x0) / (ancho / 2)
        altp = (1 - dx ** 2).clip(0) * 14 + np.sin(xx / 2.2) ** 2 * 2 + np.sin(yy / 4) ** 16 * 3
        cp = R.sombrear(altp * col, casco(h, w, 1310 + x0) * 1.2, luz=LUZ, luz_col=(0.45, 0.5, 0.5),
                        amb=(0.03, 0.04, 0.04), brillo=1.0, dureza=26)
        luz = col & (np.abs(dx) < 0.1) & (np.sin(yy / 6) > 0.2)
        cp = np.where(luz[..., None], VERDE * 0.9, cp)
        c = np.where(col[..., None], cp, c); m |= col
    arco = (yy < 26 - 18 * np.sin(np.pi * ((xx - 40) / 448).clip(0, 1))) & (yy < 26)
    alta = R.domo(arco, 6, 3, 10)
    ca = R.sombrear(alta, casco(h, w, 1320), luz=LUZ, luz_col=(0.4, 0.45, 0.45), amb=(0.03, 0.04, 0.04),
                    brillo=0.8)
    c = np.where(arco[..., None], ca, c); m |= arco
    # plataforma flotante (y 140-150) con luces debajo
    plat = (xx > 300) & (xx < 420) & (yy >= 140) & (yy < 150 - 4 * ((np.abs(xx - 360) / 60) ** 4))
    altp = R.domo(plat, 3, 2, 6)
    cpl = R.sombrear(altp, casco(h, w, 1330) * 1.2, luz=LUZ, luz_col=(0.5, 0.55, 0.55), amb=(0.03, 0.04, 0.04),
                     brillo=1.2, dureza=30)
    cpl = np.where(((yy >= 146) & ((xx % 20) < 5))[..., None] & plat[..., None], VERDE, cpl)
    c = np.where(plat[..., None], cpl, c); m |= plat
    # cápsulas de incubación sobre la cubierta, con algo dormido adentro
    for (cx, a) in ((190, 13), (222, 10)):
        b = a * 2.1; cy = piso - b + 2
        e = ((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2
        cap = e < 1
        alc = R.domo(cap, 6, 3, 14)
        dentro = np.exp(-e * 1.5) * (ruido.fbm(xx / 4, yy / 4, 3, 1340 + cx) > 0.45)
        ccap = R.sombrear(alc, np.ones((h, w, 3)) * 0.1, luz=LUZ, luz_col=(0.6, 0.7, 0.65),
                          amb=(0.02, 0.03, 0.03), brillo=1.8, dureza=50)
        ccap = ccap + VERDE[None, None] * (np.exp(-e * 2.0) * 0.6 + dentro * 0.4)[..., None]
        aro = (e >= 1) & (e < 1.25) & (yy > cy + b * 0.55)
        c = np.where(cap[..., None], ccap, c); m |= cap
        c = np.where(aro[..., None], casco(h, w, 1345) * 1.4, c); m |= aro
    c = R.halo(c * m[..., None], junta | plat, VERDE * 0.08, 6, 1.0)
    return tono(c, 0.95, 0.5), m.astype(float)
