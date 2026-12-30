"""La salida del estacionamiento en largo (sala 23): 3x1 pantallas a la escala de SERA, 32 px = 1 m. Fin del nivel 1.

Del sótano se sube por la rampa de los carros (PEND, la línea de la física) hasta el portón roto, y afuera está la calle: cielo
abierto, la ciudad en llamas en varias capas, un carro quemado y la barricada. Se pasa de la luz de sodio al violeta de la noche."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import estacionamiento as E     # noqa: E402
import materiales as M          # noqa: E402
import pasillo                  # noqa: E402
import patio                    # noqa: E402
import rampa as R               # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio_sala import _letras, _texto, letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H, PISO = 960, 224, 24
SUELO, CALLE = H - PISO, 136                    # el piso del sótano y la calle, en filas de la pantalla
PEND = (288, 608)                               # la rampa: de (288, 200) a (608, 136)
PORTON = 520                                    # hasta aquí llega el techo
CARRO = 756
POSTE = 676
FUEGOS = ((104, 56), (104, 176))                # (fila, columna) de las llamas en el fondo


def linea(x):
    """Altura de lo que se pisa en x. La caja de SERA se apoya en su esquina derecha: el dibujo va 8 px corrido."""
    return PISO + (np.clip(x, PEND[0] - 8, PEND[1] - 8) - PEND[0] + 8) / 5


def escena():
    objs, luces = [], []
    t0 = H - 24; alto = H - CALLE
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.3); marco = M.metal((0.24, 0.24, 0.25), 999, seed=2301, brillo=0.9)
    canto = M.concreto((0.33, 0.325, 0.32), seed=2303, grietas=False); cromo = M.metal((0.55, 0.57, 0.60), 999, seed=2306, brillo=1.4)
    tubo = M.metal((0.42, 0.42, 0.43), 96, seed=2304, brillo=1.0, oxido=0.35); rojo = M.metal((0.46, 0.07, 0.05), 999, seed=2305, brillo=0.8)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.72, 0.48, 0.05]), np.array([0.045, 0.045, 0.045])), brillo=0.15)
    def encofrado(p, n, u, v):
        k = (0.62 + 0.62 * ruido.fbm(u / 24, v / 20, 5, 2308)) * np.where(((u % 64) < 1.2) | ((v % 40) < 1.2), 0.5, 1.0) * np.where(np.hypot((u % 32) - 16, (v % 40) - 20) < 1.7, 0.35, 1.0)
        return np.array([0.40, 0.385, 0.36])[None] * k[:, None]
    pared = T.Material(encofrado, relieve=lambda u, v: ruido.fbm(u / 2.5, v / 2.5, 3, 2310) * 1.1, escala_relieve=0.7)
    FLECHAS = ((_letras(">"), 176, 3), (_letras(">"), 208, 3))
    def suelo(p, n, u, v):
        x, z = p[:, 0], p[:, 2]; y = linea(x); g = 0.6 + 0.65 * ruido.fbm(x / 13, z / 9 + p[:, 1] / 13, 4, 2311)
        sube = (x > PEND[0] - 8) & (x < PEND[1] - 8); fuera = x > PEND[1] - 8
        c = np.array([0.30, 0.295, 0.29])[None] * (g * np.where(sube & ((x % 8) < 1.6), 0.55, 1.0) * np.where(~fuera & ((np.abs(z + 20) < 4) | (np.abs(z + 46) < 4)), 0.6, 1.0))[:, None]
        # la franja de seguridad del borde, y afuera las rayas blancas del cruce: pintadas en el suelo, con su perspectiva
        am = np.where((((x + z * 0.6) % 40) < 20)[:, None], np.array([0.80, 0.53, 0.05]), np.array([0.05, 0.05, 0.05])) * (0.6 + 0.6 * ruido.fbm((x % 40) / 6, z / 8, 3, 2313))[:, None]
        bl = np.where(((((x - z * 0.3) % 32) < 17) & (x > 612) & (x < 740))[:, None], np.array([0.62, 0.61, 0.64]) * g[:, None], np.array([0.17, 0.165, 0.18]) * g[:, None])
        c = np.where(((z > 20) & (z < 64) & ~fuera)[:, None], am, np.where(fuera[:, None], bl, c))
        hondo = y - p[:, 1]; f = np.array([0.36, 0.35, 0.335])[None] * (0.6 + 0.6 * ruido.fbm(x / 22, p[:, 1] / 18, 5, 2312))[:, None]
        f = np.where((((x % 80) < 1.2) & (hondo > 9))[:, None], f * 0.45, f)
        # bajo la calle: el corte del asfalto, el relleno y la tierra
        tierra = np.where((hondo < 9)[:, None], np.array([0.12, 0.12, 0.13]), np.where((hondo < 20)[:, None], np.array([0.34, 0.31, 0.27]) * (0.6 + 0.8 * (ruido.fbm(x / 4, p[:, 1] / 4, 3, 2320) > 0.5))[:, None], np.array([0.30, 0.17, 0.075]))) * (0.6 + 0.7 * ruido.fbm(x / 15, p[:, 1] / 9, 4, 2321))[:, None]
        f = np.where((x > PEND[1] + 6)[:, None], tierra, f)
        f = np.where((hondo < 1.5)[:, None], f * 1.35, np.where((hondo < 4)[:, None], f * 0.6, f)); return np.where((n[:, 1] > 0.5)[:, None], c, f)
    piso = T.Material(suelo, brillo=0.12)
    caja(objs, -40, PEND[0] - 8, -30, PISO, -100, 70, piso); caja(objs, PEND[1] - 8, W + 40, -30, alto, ZF - 20, 70, piso)
    for x in range(PEND[0] - 8, PEND[1] - 8, 2): caja(objs, x, x + 2, -30, float(linea(x + 1)), ZF - 20, 70, piso)
    # un registro de alcantarilla y un caño cortado, en el corte de la calle
    for k in range(-5, 6): g = np.sqrt(36 - k * k); caja(objs, 700 + k - 0.5, 700 + k + 0.5, 40 - g, 40 + g, 70, 73, tubo if abs(k) > 4 else marco)
    caja(objs, 780, 850, 28, 36, 70, 73, tubo); caja(objs, 812, 818, 26, 38, 73, 74, marco)
    # techo del sótano, roto en el portón
    caja(objs, -40, PORTON, t0, H + 30, -100, 6, canto); rota(objs, PORTON, 1, t0, H + 8, canto, marco, 2314)
    for x in range(8, PORTON - 40, 128): caja(objs, x, x + 32, t0 - 12, t0, -100, 0, canto)
    for y, r, z, m in ((t0 - 9, 3.6, ZF + 34, tubo), (t0 - 19, 2.4, ZF + 26, rojo)):
        for k in range(-3, 4): g = np.sqrt(max(0.2, 1 - (k / 3.5) ** 2)) * r; caja(objs, -40, PORTON - 50, y + k * r / 3.5, y + (k + 1) * r / 3.5, z - g, z + g, m)
        for x in range(56, PORTON - 50, 64): caja(objs, x, x + 3, y - r - 1, t0, z - r - 1, z + r + 1, marco)
    caja(objs, -40, PORTON - 26, 0, t0, ZF - 12, ZF, pared)
    def rotulo(p, n, u, v, base):
        k = 0.62 + 0.62 * ruido.fbm(u / 14, v / 22, 5, 2317); h = v - base; c = np.array([0.42, 0.405, 0.38])[None] * k[:, None]
        am = np.where((((u + v) % 16) < 8)[:, None], np.array([0.74, 0.49, 0.05]), np.array([0.05, 0.05, 0.05])) * k[:, None]
        return np.where((h < 40)[:, None], am, np.where(((h > 60) & (h < 76))[:, None], np.array([0.10, 0.22, 0.44]) * k[:, None], c))
    for c0 in (256, 384): g = float(linea(c0 + 2)); caja(objs, c0, c0 + 24, g - 4, t0, ZF, ZF + 18, T.Material(lambda p, n, u, v, g=g: rotulo(p, n, u, v, g))); caja(objs, c0 - 3, c0 + 27, t0 - 18, t0, ZF, ZF + 20, canto)
    # pasamanos de la subida
    for q in range(280, PORTON - 32, 2):
        g = float(linea(q + 1)); caja(objs, q, q + 2, g + 28, g + 31, ZF + 2, ZF + 6, cromo)
        if q % 48 == 24: caja(objs, q, q + 2, g + 20, g + 30, ZF, ZF + 4, marco)
    # la entrada desde el estacionamiento
    caja(objs, -40, 48, PISO, PISO + 96, ZF, ZF + 1, negro); caja(objs, 48, 56, PISO, PISO + 104, ZF, ZF + 16, raya); caja(objs, -40, 56, PISO + 96, PISO + 104, ZF, ZF + 18, marco)
    caja(objs, -40, 16, PISO + 80, PISO + 88, ZF, 6, raya); caja(objs, -40, 16, PISO + 88, t0, ZF, 6, canto)
    letrero(objs, "PARQUEO", 48, PISO + 116, ZF + 4, (1.0, 0.62, 0.15)); letrero(objs, "SALIDA >", 324, PISO + 120, ZF + 4, (0.35, 1.3, 0.55))
    # la caseta de cobro y la barrera levantada
    a = 104; pint = M.metal((0.60, 0.40, 0.08), 999, seed=2318, brillo=0.9, oxido=0.3); vid = M.liso((0.05, 0.075, 0.10), brillo=1.5, dureza=60)
    caja(objs, a, a + 72, PISO, PISO + 34, -56, -20, pint); caja(objs, a, a + 72, PISO + 34, PISO + 74, -56, -21, vid); caja(objs, a - 4, a + 76, PISO + 74, PISO + 82, -60, -14, marco); caja(objs, a - 2, a + 74, PISO + 32, PISO + 35, -56, -16, cromo)
    for q in (a, a + 34, a + 69): caja(objs, q, q + 3, PISO + 34, PISO + 74, -56, -20, pint)
    caja(objs, a + 42, a + 58, PISO + 38, PISO + 50, -40, -20.8, M.emisor((0.25, 0.85, 1.2), 0.7)); caja(objs, a + 8, a + 28, PISO + 12, PISO + 22, -20, -19, negro)
    for k in range(9): caja(objs, a + 12 + k, a + 13 + k, PISO + 42 + k * 3, PISO + 45 + k * 3, -21, -20.6, cromo)      # la rajadura
    q = 204; caja(objs, q, q + 14, PISO, PISO + 32, -40, -24, pint); caja(objs, q + 4, q + 9, PISO + 26, PISO + 128, -24, -21, T.Material(lambda p, n, u, v: np.where(((v % 20) < 10)[:, None], np.array([0.62, 0.06, 0.05]), np.array([0.62, 0.60, 0.56]))))
    caja(objs, q + 3, q + 11, PISO + 32, PISO + 37, -38, -28, M.emisor((1.6, 0.35, 0.1), 0.9))
    def lampara(m, y1=t0 - 22):
        caja(objs, m - 17, m + 17, y1, y1 + 5, -34, -18, marco); caja(objs, m - 15, m + 15, y1 - 2, y1, -32, -20, M.emisor((1.7, 0.98, 0.36), 1.0))
        for w in (-12, 12): caja(objs, m + w, m + w + 1, y1 + 5, t0, -27, -26, negro)
        luces.append(T.Luz(R.SODIO, pos=(m, y1 - 6, -24), radio=62, corte=230))
    lampara(144); lampara(340)
    # el portón: el marco rayado y la cortina arrancada, colgando
    g = float(linea(PORTON - 24)); caja(objs, PORTON - 30, PORTON - 14, g - 4, t0, ZF - 12, ZF + 18, raya); caja(objs, PORTON - 34, PORTON + 4, t0 - 24, t0, ZF - 8, ZF + 24, marco)
    lama = T.Material(lambda p, n, u, v: np.array([0.21, 0.21, 0.23])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.5)
    for k in range(14): h = 10 + 26 * ruido.fbm(np.array([k / 2.3]), np.array([0.5]), 3, 2322)[0]; caja(objs, PORTON - 12 + k * 3, PORTON - 9 + k * 3, t0 - 6 - h, t0, ZF, ZF + 3, lama)
    # afuera: baranda de la calle, poste torcido, señal, carro quemado y barricada
    muro = M.concreto((0.36, 0.34, 0.37), seed=2323)
    caja(objs, PORTON + 10, PEND[1] - 6, 0, alto + 12, ZF - 14, ZF, muro); caja(objs, PORTON + 8, PEND[1] - 4, alto + 12, alto + 15, ZF - 16, ZF + 2, canto)
    for q in range(PORTON + 16, PEND[1] - 8, 16): caja(objs, q, q + 2, alto + 15, alto + 38, ZF - 8, ZF - 6, marco)
    caja(objs, PORTON + 8, PEND[1] - 4, alto + 38, alto + 41, ZF - 9, ZF - 5, rojo)
    caja(objs, POSTE, POSTE + 4, alto, H - 34, -58, -54, marco); caja(objs, POSTE - 26, POSTE + 4, H - 37, H - 34, -58, -54, marco); caja(objs, POSTE - 28, POSTE - 12, H - 40, H - 37, -60, -52, M.emisor((1.5, 0.95, 0.5), 1.0)); caja(objs, POSTE - 3, POSTE + 7, alto, alto + 10, -61, -51, marco)
    luces.append(T.Luz((1.0, 0.60, 0.28), pos=(POSTE - 20, H - 46, -50), radio=60, corte=210))
    letrero(objs, "CIUDAD >", 716, alto + 62, -52, (0.85, 0.85, 0.95), fondo=(0.04, 0.13, 0.09)); caja(objs, 736, 739, alto, alto + 60, -56, -53, marco)
    quem = T.Material(lambda p, n, u, v: np.array([0.22, 0.19, 0.185])[None] * (0.35 + 1.1 * ruido.fbm(p[:, 0] / 9, p[:, 1] / 6, 4, 2324))[:, None] + np.array([0.16, 0.06, 0.015])[None] * (ruido.fbm(p[:, 0] / 7, p[:, 1] / 7, 4, 2325) > 0.56)[:, None], brillo=0.3)
    E.carro(objs, CARRO, -1, quem, negro, negro, marco, y=alto)
    luces += [T.Luz((1.5, 0.55, 0.12), pos=(CARRO + 60, alto + 58, -70), radio=70, sombra=False, corte=190), T.Luz((1.0, 0.35, 0.08), pos=(CARRO + 60, alto + 26, 8), radio=30, sombra=False, corte=90)]
    for q0, q1, h0, h1, z in ((W - 26, W + 40, 0, 30, -40), (W - 18, W + 40, 30, 56, -36), (W - 24, W + 40, 56, 78, -42), (W - 16, W + 40, 78, H, -38)): caja(objs, q0, q1, alto + h0, alto + h1 - 1, z, 4, muro if h0 != 30 else canto)
    caja(objs, W - 27, W - 17, alto + 34, alto + 46, 4, 5, raya)
    rng = np.random.default_rng(2326)
    for _ in range(46): q, w = rng.uniform(PORTON - 10, W - 30), rng.uniform(2, 8); z = rng.uniform(ZF + 6, -10); y = float(linea(q)); caja(objs, q, q + w, y - 1, y + rng.uniform(1, 6), z, z + rng.uniform(3, 8), canto)
    ls = [T.Luz((0.13, 0.14, 0.18), dir=(0.12, -0.5, -0.85)), T.Luz((0.30, 0.22, 0.42), dir=(-0.55, -0.62, -0.55))]
    return T.Escena(objs, ls + luces, ambiente=(0.060, 0.058, 0.075), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.2, contraste=0.35, sat=1.1), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


def capas():
    """-> [la calle 512x256, cuadros de las dos llamas]. Las fachadas y los carros son los que se ven desde el pasillo de vitrinas."""
    v = pasillo.capas()[0]; cielo = patio.capas()[0]; b = np.zeros((256, 512, 3)); y, x = np.mgrid[0:256, 0:512].astype(float)
    b[0:32] = cielo[36:68]; b[32:48] = cielo[100:116]; b[48:104] = v[90:146]; b[104:144] = v[152:192]; b[144:] = b[140:144].mean((0, 1))
    b[104:144] = np.where(b[104:144].sum(-1, keepdims=True) < 0.05, np.array([0.13, 0.085, 0.17]), b[104:144])       # sobre la acera, la sombra de los locales
    b[24:104] += (np.exp(-((y[24:104] - 96) / 34) ** 2) * (0.5 + 0.5 * np.cos((x[24:104] - 88) / 512 * 4 * np.pi)))[..., None] * np.array([0.34, 0.115, 0.02])      # el incendio, detrás de los techos
    b = np.clip(b, 0, 1); llamas = []; yy, xx = np.mgrid[0:24, 0:16].astype(float)
    for i, (f, c) in enumerate(FUEGOS):
        base = b[f:f + 24, c:c + 16]; q = []
        for k in range(8):
            lengua = 0.55 * ruido.fbm(xx / 4 + 7 * i, yy / 6 + k * 1.5, 3, 2330) + 0.45 * ruido.fbm(xx / 4 + 7 * i, yy / 6 + (k - 8) * 1.5, 3, 2330)
            t = (yy / 23) * 1.15 + (lengua - 0.5) * 1.5 - (np.abs(xx - 7.5) / 8) ** 2 * 0.9; col = np.stack([np.clip(t * 2.6, 0, 1), np.clip(t * 1.9 - 0.45, 0, 1), np.clip(t * 1.6 - 1.0, 0, 0.7)], -1)
            q.append(np.where((t > 0.22)[..., None], col, base))
        llamas.append(q)
    return [b, np.array(llamas)]


BANDAS = [(0, 32, 10, 26), (32, 48, 28, 0), (48, 104, 60, 0), (104, 256, 104, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = R.PAL
PAL_CALLE = ("000", "111", "112", "212", "213", "223", "323", "324", "334", "445", "667", "310", "521", "740", "762")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__, E.__file__, pasillo.__file__, patio.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_salida_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, fuego = (z[n] for n in z.files)
    s = Sala("SALIDA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_CALLE)]
    s.bandas = BANDAS
    s.anim_cada = atrio.CADA
    s.anim = [(fuego[i], [(f // 8, (c + 256 * r) // 8) for r in (0, 1)]) for i, (f, c) in enumerate(FUEGOS)]
    s.fondo_max = 200
    s.fija_fondo = np.ones((32, 64), int)
    g = im.mean(-1, keepdims=True)
    s.img = np.where((im.max(-1) - im.min(-1) < 0.20)[..., None] & (im[..., 2:] >= im[..., :1] - 0.03), g, im); s.al = al      # el concreto, gris como en la rampa
    s.kit_max = 800
    s.nitido = [(16, 80, 64, 80), (288, 360, 56, 72), (680, 752, 56, 72), (104, 176, 128, 168), (752, 896, 88, 136)]
    for x in range(0, PEND[1] - 8, 8): y = int(H - linea(x + 4)); s.nitido.append((x, x + 8, y, y + 11))      # la franja pintada en el piso
    s.fija = np.zeros((H // 8, W // 8), int)
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    for a in (256, 384): y = int(H - linea(a + 2)); libre(a, a + 24, y - 80, y - 56, 1)
    libre(104, 176, 120, 168); libre(280, 368, 56, 80); libre(672, 768, 56, 80)
    s.humo = dict(zonas=((420, 1), (620, 2), (W + 1, 3)), y0=26, y1=70, bocas=[(560, 40), (820, 60), (720, 30)])
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3, :PORTON // 8] = True
    # colisión: la cuadrícula queda por debajo de la pendiente, que la pone la física (ram_*)
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, PORTON, 0, 24); pon(PORTON, W, 0, 8)          # afuera el tope queda detrás del HUD
    pon(0, W, SUELO, H); pon(PEND[1], W, CALLE, H)
    for k in range(1, 8): pon(PEND[0] + 40 * k, PEND[0] + 40 * (k + 1), SUELO - 8 * k, H)
    pon(0, 16, 0, SUELO - 80); pon(W - 16, W, 0, CALLE)
    x = (CARRO + 4) // 8 * 8; pon(x, x + 136, CALLE - 32, CALLE); pon(x + 32, x + 104, CALLE - 48, CALLE)
    s.rampa = (PEND[0], SUELO, PEND[1], CALLE)
    s.puertas = [dict(lado="izq", r0=15, r1=24, c0=0, c1=1)]
    s.como = "salida"
    s.inicio = (60, SUELO)
    s.lugares = [("PARQUEO", 60, SUELO), ("RAMPA", 450, 168), ("CALLE", 640, CALLE)]
    s.cosas = [("COSA_SALIDA", 0, 918, CALLE), ("COSA_SOLDADO", 0, 690, CALLE), ("COSA_TERRESTRE", 0, 216, SUELO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 salida.py salida.png
    from PIL import Image
    c, f = capas()
    for i, (y, x) in enumerate(FUEGOS): c[y:y + 24, x:x + 16] = f[i][0]
    i, a = trazar(1); b = np.tile(c[:H], (1, 2, 1))[:, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :480], v[:, 480:]], 0)).resize((1920, 1792), 0).save(sys.argv[1])
