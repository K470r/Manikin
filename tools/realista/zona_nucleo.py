"""Zona 8, núcleo abisal: el corazón del planeta, donde la invasión echó raíces. Cristales enormes, rocas que
flotan y, al fondo, el núcleo: una esfera de plasma con anillos de energía.

Plano B, cada franja con su scroll:
  0-72     rocas flotantes que derivan solas (0,35 y deriva propia)
  72-176   el núcleo, muy lejos (0,06): su plasma gira en 8 cuadros animados
  176-256  agujas de cristal cercanas (0,5 a 0,8)
Plano A: piso de obsidiana con vetas que brillan, racimos de cristal y una roca flotante (plataforma)."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, relieve as R
from zona_cuevas import roca, alto_roca, borde_p, borde, periodica, tono, _yx

LUZ = (-0.4, 0.5, 0.75)
COMUN = 10
MORADO = np.array([0.7, 0.25, 1.2]); CIAN = np.array([0.25, 1.0, 1.3])


def cristal_capa(h, w, lista, seed, vuelta=True, luces=()):
    """Agujas de cristal (prisma con punta): dos caras con arista al centro, borde claro, brillo interior.
    lista: (x base, y base, alto, ancho, inclinación, color). Devuelve (color, máscara)."""
    yy, xx = _yx(h, w)
    out = np.zeros((h, w, 3)); m = np.zeros((h, w), bool)
    for (x0, y0, H, W, a, col) in lista:
        col = np.asarray(col)
        for dxw in ((-w, 0, w) if vuelta else (0,)):
            im = Image.new("L", (w, h), 0); dr = ImageDraw.Draw(im)
            ta = np.tan(a)
            ax = lambda y: x0 + dxw + (y0 - y) * ta
            pts = [(ax(y0) - W / 2, y0), (ax(y0) + W / 2, y0), (ax(y0 - H * 0.82) + W / 2, y0 - H * 0.82),
                   (ax(y0 - H), y0 - H), (ax(y0 - H * 0.82) - W / 2, y0 - H * 0.82)]
            dr.polygon(pts, fill=255)
            mm = np.array(im) > 0
            if not mm.any(): continue
            dx = (xx - ax(yy)) / (W / 2)
            punta = ((yy - (y0 - H)) / (H * 0.18)).clip(0, 1)
            alto = (1 - np.abs(dx)) * W * 0.45 * punta + (1 - punta) * (1 - np.abs(dx)) * 4
            c = R.sombrear(alto * mm, np.ones((h, w, 3)) * col * 0.35, luz=LUZ, luz_col=(0.8, 0.7, 1.0),
                           amb=col * 0.25, puntuales=luces, brillo=1.3, dureza=40, cavidad=(3, 0.5))
            interior = np.exp(-np.abs(dx) * 2.5) * (0.4 + 0.6 * (y0 - yy).clip(0, H) / H)
            c = c + col[None, None] * interior[..., None] * 0.35
            borde_c = (np.abs(dx) > 0.82) & mm
            c = np.where(borde_c[..., None], col * 0.9 + 0.15, c)
            out = np.where(mm[..., None], c, out)
            m |= mm
    return out, m


def nucleo(h, w, cx, cy, r, t, T=8):
    """La esfera de plasma: remolinos en coordenadas polares que giran con t, borde encendido y halo."""
    yy, xx = _yx(h, w)
    dx, dy = (xx - cx) / r, (yy - cy) / r
    d = np.hypot(dx, dy)
    dentro = d < 1
    z = np.sqrt((1 - d * d).clip(0))
    ang = np.arctan2(dy, dx)
    lon = np.arctan2(dx, z) + 2 * np.pi * t / T / 6         # gira: 1/6 de vuelta por ciclo, el ciclo empata
    def capa(off):
        return ruido.fbm(np.cos(lon + off) * 2.2 + 5, dy * 2.4 + np.sin(lon + off) * 1.5, 5, 901)
    n = capa(0)
    plasma = (0.35 + n * 0.9) * (0.55 + 0.45 * z)
    col = (MORADO[None, None] * (1 - plasma[..., None]) * 0.45 + np.array([0.9, 0.5, 1.1])[None, None]
           * plasma[..., None] ** 2.5)
    col = col + CIAN[None, None] * ((1 - z) ** 3)[..., None] * 0.9         # limbo encendido
    halo = np.exp(-((d - 1).clip(0) * 4)) * (~dentro)
    return dentro, col, halo


def anillos(h, w, cx, cy, r, t, T=8):
    yy, xx = _yx(h, w)
    m = np.zeros((h, w));
    for k, (rx, ry, inc) in enumerate([(1.55, 0.32, 0.18), (1.9, 0.42, -0.12)]):
        x = (xx - cx) / r; y = (yy - cy) / r
        xr = x * np.cos(inc) + y * np.sin(inc); yr = -x * np.sin(inc) + y * np.cos(inc)
        e = np.abs(np.hypot(xr / rx, yr / ry) - 1)
        detras = (yr < 0) & (np.hypot(x, y) < 1)                  # la parte de atrás la tapa la esfera
        fase = np.arctan2(yr / ry, xr / rx) + 2 * np.pi * t / T * (1 if k == 0 else -1) / 4
        brillo = 0.5 + 0.5 * np.sin(fase * 6) ** 8
        m += np.exp(-(e / 0.025) ** 2) * brillo * (~detras)
    return m


def fondo_b_capas(w=512, h=256, R1=72, R2=176, cuadros=8):
    yy, xx = _yx(h, w)
    vacio = np.array([0.02, 0.01, 0.04])[None, None] * np.ones((h, w, 1)) * (1 + yy / h)[..., None]
    motas = periodica(ruido.valor(xx / 1.0, yy / 1.0, 905)) > 0.985
    vacio = np.where(motas[..., None], np.array([0.3, 0.25, 0.5]), vacio)
    cx, cy, r = 256, 124, 40
    base_halo = np.exp(-np.hypot(xx - cx, (yy - cy) * 1.2) / 95)[..., None] * MORADO * 0.22
    ventana = (np.sin(np.pi * ((yy - R1) / (R2 - R1)).clip(0, 1)) ** 1.5)[..., None]   # nada toca el borde
    base = vacio + base_halo * ventana
    # rocas flotantes arriba (0-72): cada una con cristales por debajo
    rng = np.random.default_rng(910)
    rocas = np.zeros((h, w), bool)
    for i in range(9):
        x0 = rng.uniform(0, w); y0 = rng.uniform(18, 46); a = rng.uniform(16, 40); b = a * rng.uniform(0.35, 0.5)
        dx = (xx - x0 + w / 2) % w - w / 2
        forma = (dx / a) ** 2 + ((yy - y0) / b) ** 2 * np.where(yy > y0, 0.45, 1.6)
        forma += (periodica(ruido.fbm(xx / 8, yy / 8, 3, 911 + i)) - 0.5) * 0.5
        rocas |= (forma < 1) & (yy < R1 - 4)
    alb = periodica(roca(h, w, 920, (0.2, 0.17, 0.24)))
    al = periodica(alto_roca(rocas, 921, 5, 10, 3))
    luces = [((cx, cy + 30, 60), tuple(MORADO * 0.8), 260)]
    cr = R.sombrear(al, alb, luz=LUZ, luz_col=(0.3, 0.25, 0.45), amb=(0.02, 0.015, 0.04), puntuales=luces,
                    brillo=0.4)
    base = np.where(rocas[..., None], cr, base)
    filo = rocas & ~np.roll(rocas, -2, 0)                          # borde de abajo encendido por el núcleo
    base = np.where(filo[..., None], base + MORADO * 0.35, base)
    # agujas de cristal cercanas (176-256)
    lista = []
    for i in range(22):
        x0 = rng.uniform(0, w); H = rng.uniform(26, 70); W = H * rng.uniform(0.18, 0.3)
        col = MORADO if rng.random() < 0.6 else CIAN
        lista.append((x0, rng.uniform(244, 262), H, W, rng.uniform(-0.35, 0.35), col * rng.uniform(0.6, 1.0)))
    lista.sort(key=lambda c: c[1])
    cc, cm = cristal_capa(h, w, lista, 930, luces=[((cx, cy, 80), tuple(MORADO), 300)])
    cm &= yy >= R2
    suelo = yy > borde_p(w, 244, 6, 40, 931)[None]
    cs = R.sombrear(periodica(alto_roca(suelo, 932, 5, 8, 3)), np.ones((h, w, 3)) * 0.07, luz=LUZ,
                    luz_col=(0.4, 0.3, 0.6), amb=(0.02, 0.01, 0.04), brillo=0.6)
    base = np.where(suelo[..., None], cs, base)
    base = np.where(cm[..., None], cc, base)
    marcos = []
    for k in range(cuadros):
        img = base.copy()
        dentro, col, halo = nucleo(h, w, cx, cy, r, k, cuadros)
        banda = (yy >= R1) & (yy < R2)
        img = img + (halo[..., None] * MORADO * 0.5) * ventana
        img = np.where((dentro & banda)[..., None], col, img)
        an = anillos(h, w, cx, cy, r, k, cuadros) * ventana[..., 0]
        img = img + an[..., None] * np.array([0.6, 0.9, 1.4])
        marcos.append(tono(img, 1.4, 0.3))
    regiones = [(R1 + 8, R2 - 8, (cx - int(r * 2.1)) & ~7, (cx + int(r * 2.1) + 8) & ~7)]
    bandas = [(0, R1, 0.35, 0.35, 0.12), (R1, R2, 0.06, 0.06, 0.0), (R2, h, 0.5, 0.8, 0.0)]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    x = xx[0]
    piso = borde(w, 190, 4, 60, 950)
    m = yy > piso[None]
    # roca flotante (plataforma)
    forma = ((xx - 400) / 64) ** 2 + ((yy - 118) / 14) ** 2 * np.where(yy > 118, 0.35, 2.0)
    forma += (ruido.fbm(xx / 8, yy / 8, 3, 951) - 0.5) * 0.4
    flota = forma < 1
    m = m | flota
    alb = roca(h, w, 952, (0.12, 0.1, 0.15)) * 0.8
    vetas = (ruido.crestas(xx / 30, yy / 30, 4, 953) ** 10 > 0.3) & m
    al = alto_roca(m, 954, 8, 18, 4)
    luces = [((300, 120, 80), tuple(MORADO * 1.2), 200), ((150, 170, 40), tuple(CIAN * 0.8), 90)]
    c = R.sombrear(al, alb, luz=LUZ, luz_col=(0.3, 0.25, 0.4), amb=(0.02, 0.015, 0.035), puntuales=luces,
                   brillo=0.9, dureza=40)
    c = np.where(vetas[..., None], MORADO * 0.9, c)
    lista = [(150, piso[150] + 6, 64, 18, -0.15, CIAN), (172, piso[172] + 6, 40, 12, 0.3, CIAN * 0.8),
             (132, piso[132] + 6, 34, 11, -0.45, MORADO), (470, piso[470] + 6, 70, 20, 0.1, MORADO),
             (492, piso[492] + 6, 38, 12, 0.4, MORADO * 0.8), (372, 110, 24, 9, -0.25, CIAN * 0.9),
             (420, 112, 16, 7, 0.3, CIAN * 0.7)]
    cc, cm = cristal_capa(h, w, lista, 960, vuelta=False, luces=luces)
    c = np.where(cm[..., None], cc, c)
    m = m | cm
    c = R.halo(c * m[..., None], cm, MORADO * 0.12, 10, 1.0)
    return tono(c, 1.4, 0.35), m.astype(float)
