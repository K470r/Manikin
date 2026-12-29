"""El estacionamiento del sótano en largo (sala 22): 8x1 pantallas a la escala de SERA, 32 px = 1 m. A oscuras.

Diez tramos de 8 m entre columnas. Casi todo va en el modo de sombra de la consola: solo están claras la entrada, los faros
del carro con alarma y la salida (CLAROS). Los enemigos usan la misma sombra: se ven bien al cruzar la luz o al disparar.
El dibujo se traza ya oscuro; a los tiles en sombra se les guarda el doble de brillo y el VDP lo baja a la mitad."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import rampa as R               # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio_sala import letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H, PISO, TRAMO = 2560, 224, 24, 256
SUELO = H - PISO
CLAROS = ((0, 248), (1072, 1536), (2312, W))
CARROS = ((304, 1), (566, -1), (2152, 1))       # x y hacia dónde mira
ALARMA = 1384                                   # mira a la izquierda: los faros alumbran hacia SERA
ESCOTILLA = (1104, 1168)
PASARELA = (1560, 1784, 88)
ESCOMBRO = ((1816, 1960, 16), (1840, 1936, 32), (1864, 1912, 48))
LARGO = 138


def carro(objs, x0, s, lado, vid, osc, cromo, y=PISO):
    """El mismo carro de la rampa, en piso plano; s = -1: mira a la izquierda."""
    X = (lambda a: x0 + a) if s > 0 else (lambda a: x0 + LARGO - a)
    def c(a, b, *r): caja(objs, *sorted((X(a), X(b))), *r)
    techo = lambda t: np.interp(t, (0, 2, 5, 22, 44, 82, 106, 132, 136, 138), (18, 25, 28, 30, 46, 46, 31, 27, 23, 16))
    for t in range(0, LARGO, 2):
        h = float(techo(t + 1)); rueda = min(abs(t + 1 - 26), abs(t + 1 - 110)); bajo = 7.0 if rueda > 13 else 7 + np.sqrt(169 - rueda ** 2)
        c(t, t + 2, y + bajo, y + min(h, 29), -56, -10, lado)
        if 24 < t < 104 and h > 31:
            c(t, t + 2, y + 29, y + h - 3, -53, -14, lado if t in (62, 64) or h < 35 else vid); c(t, t + 2, y + h - 3, y + h, -53, -13, lado)
        if t in (64, 98, 34): c(t, t + 1, y + 9, y + 29, -10, -9.6, osc)
        if t in (54, 88): c(t, t + 6, y + 24, y + 25.6, -10, -9, cromo)
        if bajo < 8: c(t, t + 2, y + 6, y + 9, -12, -9, osc)
    for q in (26, 110):
        for w in range(-10, 11):
            g = np.sqrt(110 - w * w); x = X(q) + w; k = y + 10.3; caja(objs, x - 0.5, x + 0.5, k - g, k + g, -22, -11, osc)
            if abs(w) < 6: g = np.sqrt(36 - w * w); caja(objs, x - 0.5, x + 0.5, k - g, k + g, -11, -10.2, cromo if abs(w) % 3 else osc)


def escena():
    objs, luces = [], []
    t0 = H - 24
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.3); marco = M.metal((0.24, 0.24, 0.25), 999, seed=2201, brillo=0.9)
    canto = per(M.concreto((0.33, 0.325, 0.32), seed=2203, grietas=False), 128); suelto = M.concreto((0.36, 0.35, 0.34), seed=2204, grietas=False)
    tubo = per(M.metal((0.42, 0.42, 0.43), 96, seed=2205, brillo=1.0, oxido=0.35), 128); rojo = per(M.metal((0.50, 0.07, 0.05), 999, seed=2206, brillo=0.8), 128)
    cromo = M.metal((0.55, 0.57, 0.60), 999, seed=2207, brillo=1.4)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.72, 0.48, 0.05]), np.array([0.045, 0.045, 0.045])), brillo=0.15)
    def encofrado(p, n, u, v):
        u = u % 128; k = (0.62 + 0.62 * ruido.fbm(u / 24, v / 20, 5, 2208)) * np.where(((u % 64) < 1.2) | ((v % 40) < 1.2), 0.5, 1.0) * np.where(np.hypot((u % 32) - 16, (v % 40) - 20) < 1.7, 0.35, 1.0)
        return np.array([0.40, 0.385, 0.36])[None] * k[:, None]
    pared = T.Material(encofrado, relieve=lambda u, v: ruido.fbm((u % 128) / 2.5, v / 2.5, 3, 2210) * 1.1, escala_relieve=0.7)
    # el piso: losa pulida con aceite, la raya blanca del carril y, de frente, el corte
    def suelo(p, n, u, v):
        x, z = p[:, 0] % 128, p[:, 2]; g = 0.6 + 0.6 * ruido.fbm(x / 21, z / 14, 4, 2211)
        c = np.array([0.31, 0.305, 0.30])[None] * (g * np.where(ruido.fbm(x / 26, z / 12, 3, 2212) > 0.60, 0.45, 1.0))[:, None]
        c = np.where(((z > 30) & (z < 44) & (x % 64 < 36))[:, None], np.array([0.66, 0.64, 0.58]) * g[:, None], c); c = np.where(((x % 128) < 1.0)[:, None], c * 0.4, c)
        h = PISO - p[:, 1]; f = np.array([0.34, 0.33, 0.32])[None] * (0.6 + 0.6 * ruido.fbm(x / 22, p[:, 1] / 18, 4, 2213))[:, None]; f = np.where((h < 1.5)[:, None], f * 1.35, np.where((h < 4)[:, None], f * 0.6, f))
        return np.where((n[:, 1] > 0.5)[:, None], c, f)
    piso = T.Material(suelo, brillo=0.25, dureza=40)
    a, b = ESCOTILLA
    caja(objs, -40, W + 40, -30, PISO, -100, 70, piso); caja(objs, -40, W + 40, PISO, PISO + 5, -100, -92, canto)
    # techo, vigas y tubos
    caja(objs, -40, W + 40, t0, H + 30, -100, 6, canto)
    for x in range(0, W, 128): caja(objs, x + 8, x + 40, t0 - 12, t0, -100, 0, canto)
    for y, r, z, m in ((t0 - 9, 3.6, ZF + 34, tubo), (t0 - 19, 2.4, ZF + 26, rojo)):
        for k in range(-3, 4): g = np.sqrt(max(0.2, 1 - (k / 3.5) ** 2)) * r; caja(objs, -40, W + 40, y + k * r / 3.5, y + (k + 1) * r / 3.5, z - g, z + g, m)
        for x in range(56, W, 64): caja(objs, x, x + 3, y - r - 1, t0, z - r - 1, z + r + 1, marco)
    # columnas
    def rotulo(p, n, u, v):
        k = 0.62 + 0.62 * ruido.fbm((u % 256) / 14, v / 22, 5, 2217); h = v - PISO; c = np.array([0.42, 0.405, 0.38])[None] * k[:, None]
        am = np.where((((u + v) % 16) < 8)[:, None], np.array([0.74, 0.49, 0.05]), np.array([0.05, 0.05, 0.05])) * k[:, None]
        return np.where((h < 40)[:, None], am, np.where(((h > 60) & (h < 76))[:, None], np.array([0.10, 0.22, 0.44]) * k[:, None], c))
    col = T.Material(rotulo)
    for x in range(TRAMO, W, TRAMO): caja(objs, x, x + 24, PISO - 4, t0, ZF, ZF + 18, col); caja(objs, x - 3, x + 27, t0 - 18, t0, ZF, ZF + 20, canto)
    # los tramos con pared; en los demás se ve el resto del estacionamiento
    for x0, x1 in ((-40, TRAMO), (3 * TRAMO, 4 * TRAMO), (6 * TRAMO, 7 * TRAMO), (9 * TRAMO, W + 40)): caja(objs, x0, x1, 0, t0, ZF - 12, ZF, pared)
    def lampara(m, luz=1.0, y1=t0 - 22):
        caja(objs, m - 17, m + 17, y1, y1 + 5, -34, -18, marco); caja(objs, m - 15, m + 15, y1 - 2, y1, -32, -20, M.emisor((1.7, 0.98, 0.36), 1.0) if luz else negro)
        for w in (-12, 12): caja(objs, m + w, m + w + 1, y1 + 5, t0, -27, -26, negro)
        if luz: luces.append(T.Luz(np.array(R.SODIO) * luz, pos=(m, y1 - 6, -24), radio=62, corte=200))
    lampara(130); lampara(2440)
    for k in (1, 2, 3, 5, 6, 8): lampara(k * TRAMO + 140, 0)
    # las dos puntas: la persiana de la rampa y el paso a la salida
    lama = T.Material(lambda p, n, u, v: np.array([0.40, 0.41, 0.43])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.5)
    caja(objs, -40, 64, PISO, PISO + 96, ZF, ZF + 6, lama); caja(objs, 64, 72, PISO, PISO + 112, ZF, ZF + 16, raya); caja(objs, -40, 72, PISO + 96, PISO + 112, ZF, ZF + 20, marco)
    caja(objs, W - 48, W + 40, PISO, PISO + 96, ZF, ZF + 1, negro); caja(objs, W - 56, W - 48, PISO, PISO + 104, ZF, ZF + 16, raya); caja(objs, W - 56, W + 40, PISO + 96, PISO + 104, ZF, ZF + 18, marco)
    for q, r in ((-40, 16), (W - 16, W + 40)): caja(objs, q, r, PISO + 80, PISO + 88, ZF, 6, raya); caja(objs, q, r, PISO + 88, t0, ZF, 6, canto)
    letrero(objs, "RAMPA", 40, PISO + 122, ZF + 4, (1.0, 0.62, 0.15)); letrero(objs, "SALIDA >", 200, PISO + 100, ZF + 4, (0.35, 1.3, 0.55)); letrero(objs, "SALIDA", 2512, PISO + 116, ZF + 4, (0.35, 1.3, 0.55))
    ex = 104
    for ex in (104, 3 * TRAMO + 60): caja(objs, ex - 8, ex + 8, PISO + 26, PISO + 56, ZF, ZF + 3, M.liso((0.05, 0.05, 0.06))); objs.append(T.Cilindro(ex, ZF + 7, 4.4, PISO + 30, PISO + 48, rojo)); caja(objs, ex - 2, ex + 4, PISO + 48, PISO + 52, ZF + 5, ZF + 9, marco)
    # cajero y barrera junto a la salida
    k0 = 2368
    caja(objs, k0 + 2, k0 + 18, PISO, PISO + 42, -42, -22, M.metal((0.66, 0.42, 0.06), 999, seed=2119, brillo=0.9)); caja(objs, k0 + 5, k0 + 15, PISO + 27, PISO + 36, -22, -21.5, M.emisor((0.25, 0.85, 1.2), 0.9)); caja(objs, k0 + 6, k0 + 14, PISO + 15, PISO + 18, -22, -21.5, negro)
    caja(objs, k0 + 26, k0 + 36, PISO, PISO + 30, -40, -26, marco); caja(objs, k0 + 29, k0 + 33, PISO + 24, PISO + 124, -26, -23, T.Material(lambda p, n, u, v: np.where(((v % 20) < 10)[:, None], np.array([0.62, 0.06, 0.05]), np.array([0.62, 0.60, 0.56]))))
    # la jaula del montacargas: marco, malla y la compuerta en el piso, junto al borde de acá
    caja(objs, a - 24, b + 24, PISO, t0, -96, -90, pared); caja(objs, a, b, PISO, PISO + 118, -90, -86, negro)
    for q in (a - 16, b + 8): caja(objs, q, q + 8, PISO, PISO + 128, -64, -54, raya)
    caja(objs, a - 16, b + 16, PISO + 120, PISO + 132, -64, -52, marco)
    for q in range(a - 8, b + 8, 8): caja(objs, q, q + 1.2, PISO, PISO + 120, -60, -59, cromo)
    for q in range(8, 120, 8): caja(objs, a - 8, b + 8, PISO + q, PISO + q + 1.2, -60, -59, cromo)
    for q in (a + 20, b - 22): caja(objs, q, q + 2, PISO + 40, t0, -76, -74, negro)
    caja(objs, a, b, PISO - 0.1, PISO + 0.5, -46, 62, T.Material(lambda p, n, u, v: np.array([0.26, 0.265, 0.28])[None] * np.where(((u + v) % 8 < 1.5) | ((u - v) % 8 < 1.5), 1.6, 0.8)[:, None], brillo=0.8))
    for q in (a - 6, b): caja(objs, q, q + 6, PISO, PISO + 0.8, -46, 62, raya)
    for z in (-50, 60): caja(objs, a - 6, b + 6, PISO, PISO + 0.9, z, z + 8, raya)
    letrero(objs, "CARGA", (a + b) / 2, PISO + 140, -52, (1.4, 0.16, 0.10))
    luces.append(T.Luz((0.9, 0.08, 0.05), pos=((a + b) / 2, PISO + 130, -30), radio=30, sombra=False, corte=90))
    # el carro de la alarma y los que quedaron
    vid = M.liso((0.035, 0.05, 0.075), brillo=1.4, dureza=60)
    pint = T.Material(lambda p, n, u, v: np.array([0.34, 0.45, 0.58])[None] * (0.72 + 0.5 * ruido.fbm((p[:, 0] % 64) / 16, p[:, 1] / 5, 4, 2218))[:, None], brillo=1.3, dureza=40)
    taxi = T.Material(lambda p, n, u, v: np.where(((v > PISO + 17) & (v < PISO + 21))[:, None], np.where((((np.floor(u / 4) + np.floor(v / 2)) % 2) > 0)[:, None], np.array([0.03, 0.03, 0.03]), np.array([0.7, 0.68, 0.6])), np.array([0.74, 0.48, 0.05])) * (0.72 + 0.5 * ruido.fbm(p[:, 0] / 16, p[:, 1] / 5, 4, 2219))[:, None], brillo=1.2, dureza=40)
    for x, s in CARROS: carro(objs, x, s, pint, vid, negro, cromo)
    carro(objs, ALARMA, -1, taxi, vid, negro, cromo); caja(objs, ALARMA + 60, ALARMA + 80, PISO + 46, PISO + 53, -38, -26, M.emisor((1.5, 1.2, 0.6), 0.9))
    caja(objs, ALARMA - 3, ALARMA + 4, PISO + 14, PISO + 22, -20, -9.4, M.emisor((1.9, 1.75, 1.3), 1.0)); caja(objs, ALARMA + 134, ALARMA + 139, PISO + 18, PISO + 25, -20, -9.4, M.emisor((1.7, 0.12, 0.06), 0.8))
    luces += [T.Luz((1.9, 1.7, 1.2), pos=(ALARMA - 14, PISO + 26, 6), radio=130, corte=330), T.Luz((0.5, 0.30, 0.05), pos=(ALARMA + 70, PISO + 66, 10), radio=40, sombra=False, corte=120)]
    # pared del tramo 6: ductos y la pasarela de servicio, colgada
    x0, x1, h = PASARELA
    for y in (PISO + 118, PISO + 136): caja(objs, x0 - 16, x1 + 6, y, y + 12, ZF, ZF + 14, tubo)
    caja(objs, x0, x1, PISO + h - 3, PISO + h, -44, 6, per(M.metal((0.40, 0.41, 0.43), 16, seed=2220, brillo=0.9), 32)); caja(objs, x0, x1, PISO + h - 8, PISO + h - 3, 2, 6, raya); caja(objs, x0, x1, PISO + h - 8, PISO + h - 3, -44, -40, marco)
    for q in range(x0 + 12, x1, 64): caja(objs, q, q + 2, PISO + h, t0, -42, -40, marco)
    # tramo 7: se cayó un pedazo de techo
    rng = np.random.default_rng(2221)
    for q0, q1, alto in ESCOMBRO:
        for q in range(q0, q1, 16): w = 16 if q + 16 <= q1 else q1 - q; d = int(rng.integers(0, 4)); caja(objs, q, q + w, PISO, PISO + alto - 1 - d % 2, -58 + d * 3, 4 - d, suelto); caja(objs, q + 1, q + w - 1, PISO + alto - 4, PISO + alto, -50, 2, suelto)
    for _ in range(40): q, w = rng.uniform(1800, 1972), rng.uniform(3, 11); caja(objs, q, q + w, PISO, PISO + rng.uniform(2, 9), z := rng.uniform(-60, -6), z + rng.uniform(4, 10), suelto)
    for q in (1846, 1878, 1902, 1930): caja(objs, q, q + 1.4, PISO + 20, PISO + 58 + (q % 9), -30, -28.6, M.liso((0.30, 0.16, 0.08)))
    caja(objs, 1836, 1940, t0 - 16, t0 + 1, -96, 8, negro); rota(objs, 1836, 1, t0 - 14, t0 + 4, suelto, marco, 2222); rota(objs, 1940, -1, t0 - 14, t0 + 4, suelto, marco, 2223)
    ls = [T.Luz((0.115, 0.13, 0.19), dir=(0.12, -0.5, -0.85))]
    return T.Escena(objs, ls + luces, ambiente=(0.030, 0.032, 0.046), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.5, contraste=0.35, sat=1.12), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- hasta aquí, lo que cambia el trazado (en_cache) ---

PAL = R.PAL
PAL_FONDO = ("000", "001", "112", "122", "223", "234", "345", "456", "667", "210", "321", "431", "541", "752", "600")
LUCES = (1376, 1512)                            # las del taxi: adelante y atrás (x del tile de la izquierda)


def iguala(im, al):
    """Lo que se repite, idéntico: así comparte tiles. Solo en lo oscuro, donde la luz es pareja."""
    def copia(x, a, w, y0, y1, espejo=False):
        for q in (im, al): t = q[y0:y1, x:x + w].copy(); q[y0:y1, a:a + w] = t[:, ::-1] if espejo else t
    copia(296, 552, 160, 128, 200, True); copia(296, 2144, 160, 128, 200)
    ocupado = [(x - 16, x + LARGO + 24) for x, _ in CARROS] + [(ALARMA - 16, ALARMA + LARGO + 24), (1064, 1208), (1792, 1984)] + [(k * TRAMO - 8, k * TRAMO + 40) for k in range(1, 10)]
    oscuro = lambda x: not any(a <= x < b for a, b in CLAROS)
    for x in range(0, W, 8):
        if not oscuro(x): continue
        m = 896 + x % 128 if x % 128 < 120 else 888      # el tramo 3, que no tiene nada delante
        if not 1792 <= x < 1984: copia(640 + x % 128 if x % 128 < 120 else 760, x, 8, 0, 24)
        copia(640 + x % 128, x, 8, 208, 224)
        if not any(a <= x < b for a, b in ocupado): copia(m, x, 8, 192, 208)
    for a in (256, 768, 1536, 1792, 2048): copia(512, a, 24, 48, 200)


def alarma(im, al):
    """Las direccionales del taxi: cuatro cuadros encendidas y cuatro apagadas, a cada lado."""
    sale = []; yy, xx = np.mgrid[0:24, 0:16].astype(float)
    for x, cx in zip(LUCES, (9.0, 7.0)):
        base = im[168:192, x:x + 16]; r = np.hypot(xx - cx, yy - 13)
        sale.append([np.where(al[168:192, x:x + 16, None] > 0.5, np.clip(base * (0.75 if not q else 1) + q * (np.exp(-(r / 5) ** 2) * 0.9 + (r < 2.5) * 0.5)[..., None] * np.array([1.0, 0.52, 0.06]), 0, 1), np.nan) for q in (1, 1, 1, 1, 0, 0, 0, 0)])
    return np.array(sale)


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__, R.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_estacionamiento_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *R.capas())
    z = np.load(ruta); im, al, fondo, lejos = (z[n] for n in z.files)
    iguala(im, al)
    # la sombra: todo, menos lo que en los claros pasa de la mitad del brillo
    th = lambda q: q.reshape(H // 8, 8, W // 8, 8).max((1, 3))
    claro = np.zeros((H // 8, W // 8), bool)
    for a, b in CLAROS: claro[3:26, a // 8:b // 8] = True
    luz = claro & (th(im.mean(-1) * al) > 0.46)
    # el taxi, sin sombra, menos los tiles que dejan ver el fondo: la prioridad también aclararía lo de atrás
    lleno = (al > 0.5).reshape(H // 8, 8, W // 8, 8).mean((1, 3)) > 0.85
    t = np.s_[17:25, ALARMA // 8 - 1:(ALARMA + LARGO) // 8 + 1]; luz[t] = lleno[t]
    luces = alarma(im, al)
    for x in LUCES: luz[21:24, x // 8:x // 8 + 2] = lleno[21:24, x // 8:x // 8 + 2]
    luces = np.where(np.kron(luz[21:24, [[x // 8, x // 8 + 1] for x in LUCES]].transpose(1, 0, 2), np.ones((8, 8)))[:, None, ..., None] > 0, luces, np.clip(luces * 2, 0, 1))
    s = Sala("ESTACIONA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(np.clip(fondo * 1.7, 0, 1), np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_FONDO)]
    s.bandas = R.BANDAS
    s.anim_cada = atrio.CADA
    s.anim = [(np.clip(lejos[i] * 1.7, 0, 1), [(16, (R.LUCES[i] + 256 * r) // 8) for r in (0, 1)]) for i in (0, 1)]
    s.anim_kit = [(luces[i], [(21, LUCES[i] // 8)]) for i in (0, 1)]
    s.fondo_max = 170
    s.fija_fondo = np.ones((32, 64), int)
    oscuro = np.kron(~luz, np.ones((8, 8))) > 0
    im = np.where(oscuro[..., None], im * 2 / np.maximum(1, im.max(-1, keepdims=True) * 2), im); g = im.mean(-1, keepdims=True)
    s.img = np.where((im.max(-1) - im.min(-1) < 0.26)[..., None] & (im[..., 2:] >= im[..., :1]), g, im); s.al = al      # el concreto, gris como el de la rampa
    s.kit_max = 770
    s.repetidos = 3
    s.nitido = [(16, 56, 56, 72), (168, 240, 80, 96), (1112, 1160, 40, 56), (2488, 2536, 64, 80), (1280, 1528, 144, 200), (96, 112, 128, 168), (820, 840, 128, 168), (2368, 2392, 152, 200)]
    # el concreto y lo demás, con la paleta de grises; los carros y la banda de las columnas, con la fría
    s.fija = np.zeros((H // 8, W // 8), int)
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    for x, _ in CARROS: libre(x // 8 * 8, x + 144, 144, 192, 1)
    libre(ALARMA - 16, ALARMA + 152, 144, 200)
    for x in range(TRAMO, W, TRAMO): libre(x, x + 24, 120, 144, 1)
    libre(0, 72, 56, 72); libre(160, 240, 80, 96); libre(2480, 2544, 64, 80); libre(1112, 1160, 40, 72); libre(2368, 2408, 48, 200)
    s.claros = CLAROS
    s.humo = dict(zonas=((700, 1), (1700, 2), (2100, 3), (W + 1, 1)), y0=26, y1=70, bocas=[(1888, 40), (900, 40), (1300, 60)])
    s.sombra = ~luz
    # colisión
    y = lambda alto: (SUELO - alto) / 16
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y(y1), x1 / 16, y(y0), v)
    s.solido(0, 0, W / 16, 1.5); s.solido(0, y(0), W / 16, H / 16)
    pon(0, 16, 80, 200); pon(W - 16, W, 80, 200)
    for x, d in CARROS + ((ALARMA, -1),):
        x = (x + 4) // 8 * 8; pon(x, x + 136, 0, 32); c = x + (32 if d > 0 else 32); pon(c, c + 72, 32, 48)
    for a, b, h in ESCOMBRO: pon(a, b, 0, h)
    a, b, h = PASARELA; pon(a, b, h - 8, h)
    pon(*ESCOTILLA, -24, 0, 0)
    s.puertas = [dict(lado="izq", r0=15, r1=24, c0=0, c1=1), dict(lado="der", r0=15, r1=24, c0=W // 8 - 2, c1=W // 8 - 1),
                 dict(lado="aba", r0=25, r1=27, c0=ESCOTILLA[0] // 8, c1=ESCOTILLA[1] // 8 - 1)]
    s.como = "estacionamiento"
    s.inicio = (60, SUELO)
    s.lugares = [("RAMPA", 60, SUELO), ("TAXI", 1330, SUELO), ("PASARELA", 1670, SUELO - PASARELA[2]), ("SALIDA", 2500, SUELO)]
    s.cosas = [("COSA_SOLDADO", 1, 900, SUELO), ("COSA_SOLDADO", 0, 1250, SUELO), ("COSA_SOLDADO", 0, 2050, SUELO), ("COSA_RASTREADOR", 0, 1890, 76)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 estacionamiento.py salida.png
    from PIL import Image
    i, a = trazar(1); v = (np.clip(np.where(a[..., None] > 0.5, i, 0.1), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, q:q + 640] for q in range(0, W, 640)], 0)).resize((1920, 2688), 0).save(sys.argv[1])
