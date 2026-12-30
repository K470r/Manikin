"""El ducto del cine en largo (sala 19): 3x1 pantallas a la escala de SERA, 32 px = 1 m. Detrás de la pantalla del cine.

  0..192      la cámara de llegada, detrás de la persiana (Barrida)
  192..320    primer tramo bajo: 32 px de alto, solo se cruza con la Barrida
  320..560    el pozo: se sube a la caja del ducto, a 2 m del piso
  560..688    segundo tramo bajo, arriba
  688..960    la bajada y la rejilla que mira a la ciudad; por ahora está cerrada

En cada cámara hay por lo menos 88 px para tomar carrera a los dos lados. Por los ventiladores y las mallas se ve la planta
del aire acondicionado (plano B) en cinco franjas, con sus propios ventiladores al fondo."""
import multiprocessing as mp
import os
import sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio_sala import letrero                     # noqa: E402
from bodega import ZF, per                         # noqa: E402
from electronica import usado                      # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H = 960, 224
SUELO, ALTO = 200, 136                          # y (px de la sala) del piso y de la caja del ducto
BAJOS = ((192, 320, SUELO), (560, 688, ALTO))   # x0, x1, piso de cada tramo bajo; el techo va 32 px más arriba
CAJA = (416, 800)
ASPAS = ((224, 72), (456, 40), (712, 40))       # ventiladores de 64x64
MALLAS = ((72, 168, 64, 120), (336, 400, 48, 144), (440, 536, 152, 192), (616, 744, 152, 192), (584, 664, 40, 88))      # x0, x1, y0, y1
CIUDAD = (848, 944, 64, 184)


def chapa(base, seed, paso=48, brillo=0.7, mugre=0.45):
    """Lámina galvanizada: paños con el doblez en cruz de los ductos, juntas y mugre que chorrea."""
    base = np.array(base)
    def color(p, n, u, v):
        a, b = (u % paso) / paso, (v % paso) / paso
        k = 0.92 + 0.16 * (np.abs(a - 0.5) > np.abs(b - 0.5)) * np.sign(0.5 - a) + 0.12 * (np.abs(b - 0.5) >= np.abs(a - 0.5)) * np.sign(b - 0.5)
        k = k * np.where(np.minimum(a, 1 - a) * paso < 1.2, 0.5, 1.0) * np.where(np.minimum(b, 1 - b) * paso < 1.0, 0.6, 1.0)
        m = (ruido.fbm((u % 192) / 9, v / 26, 4, seed) * 1.7 - 0.62).clip(0, 1) * mugre
        c = base[None] * k[:, None]; return c * (1 - m)[:, None] + np.array([0.07, 0.055, 0.04])[None] * m[:, None]
    return T.Material(color, brillo=brillo, dureza=30)


def marco(objs, x0, x1, y0, y1, z, mat, tor, g=5):
    """El marco de una boca (en y de la sala) con sus tornillos."""
    a, b = H - y1, H - y0
    for q in ((x0 - g, x1 + g, a - g, a), (x0 - g, x1 + g, b, b + g), (x0 - g, x0, a, b), (x1, x1 + g, a, b)): caja(objs, *q, z, z + 5, mat)
    for x in range(x0 + 4, x1, 24):
        for y in (a - g + 1.5, b + 1.5): caja(objs, x, x + 2.2, y, y + 2.2, z + 5, z + 6.2, tor)


def escena():
    objs, luces = [], []
    losa = chapa((0.24, 0.255, 0.28), 1906)
    frente = chapa((0.42, 0.44, 0.47), 1901); fondo = chapa((0.15, 0.165, 0.19), 1902, brillo=0.4); hondo = chapa((0.15, 0.16, 0.18), 1903, 32, 0.3)
    acero = M.metal((0.50, 0.52, 0.55), 999, seed=1904, brillo=1.2); osc = M.metal((0.13, 0.135, 0.15), 999, seed=1905, brillo=0.8); negro = M.liso((0.02, 0.02, 0.024), brillo=0.3)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.80, 0.36, 0.04]), np.array([0.04, 0.04, 0.04])), brillo=0.2)
    reja = T.Material(lambda p, n, u, v: np.array([0.34, 0.35, 0.38])[None] * np.where((u % 8) < 2, 0.35, np.where((u % 8) < 3.2, 1.35, 1.0))[:, None], brillo=0.5)
    lama = T.Material(lambda p, n, u, v: np.array([0.36, 0.365, 0.38])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.35)
    ab, ar, te = H - SUELO, H - ALTO, H - 24     # 24, 88 y 200
    # piso, techo y pared del fondo
    caja(objs, -40, W + 40, -30, ab - 5, ZF - 40, 5, losa); caja(objs, -40, W + 40, ab - 5, ab, ZF, 6, reja); caja(objs, -40, W + 40, ab - 7, ab - 5, 5, 6.5, osc)
    caja(objs, -40, W + 40, te, H + 40, -40, 6, losa); caja(objs, -40, W + 40, te - 3, te, ZF, 7, acero); caja(objs, -40, W + 40, ab, te, ZF - 8, ZF, fondo)
    for x in range(48, W, 96):                   # costillas de la pared y cables
        caja(objs, x - 3, x + 3, ab, te, ZF, ZF + 6, osc)
    for y, r, c in ((te - 14, 2.2, (0.05, 0.05, 0.06)), (te - 19, 1.8, (0.10, 0.10, 0.12)), (te - 23, 1.6, (0.05, 0.05, 0.06))): caja(objs, -40, W + 40, y - r, y + r, ZF + 3, ZF + 3 + r * 2, M.liso(c, brillo=0.4))
    # los tramos bajos: la caja de arriba, la boca con su franja y el interior oscuro con luces de guía
    for k, (a, b, y) in enumerate(BAJOS):
        p = H - y; t = p + 32
        caja(objs, a, b, t, te, ZF, 4, frente); caja(objs, a, b, p, t, ZF, ZF + 3, hondo); caja(objs, a - 2, b + 2, t, t + 7, ZF, 6, raya)
        for x in (a - 2, b - 3): caja(objs, x, x + 5, t + 7, te, 4, 7, acero)
        for x in range(a + 16, b - 8, 32): caja(objs, x, x + 8, p + 12, p + 15, ZF + 3, ZF + 4, M.emisor((0.25, 1.1, 1.3), 1.0)); luces.append(T.Luz((0.05, 0.24, 0.30), pos=(x + 4, p + 13, ZF + 12), radio=14, sombra=False, corte=40))
        for x in range(a + 4, b, 24): caja(objs, x, x + 2.4, t + 10, t + 12.4, 4, 5.4, acero)
    # la caja del ducto: se camina por encima; bridas cada 96 px
    a, b = CAJA
    caja(objs, a, b, ab, ar - 5, ZF, 4, frente); caja(objs, a - 2, b + 2, ar - 5, ar, ZF, 6, reja); caja(objs, a - 2, b + 2, ar - 7, ar - 5, 4, 6.5, osc)
    for x in (a, 556, 584, 764, b - 6): caja(objs, x, x + 6, ab, ar - 7, 4, 7, acero); [caja(objs, x + 2, x + 4, y, y + 2, 7, 8, osc) for y in range(ab + 6, ar - 10, 12)]
    caja(objs, a - 3, a + 1, ar - 14, ar - 7, -50, 5, raya); caja(objs, b - 1, b + 3, ar - 14, ar - 7, -50, 5, raya)
    # marcos de los ventiladores y de las mallas; lo de adentro se calcula aparte (compone)
    atras = lambda x, y: not (y >= ALTO or any(p <= x < q for p, q, _ in BAJOS))
    for x, y in ASPAS: z = ZF if atras(x, y) else 4; s = 8 if z == ZF else 0; marco(objs, x, x + 64, y + s, y + 64 + s, z, acero, osc, 6); luces.append(T.Luz((0.16, 0.40, 0.46), pos=(x + 32, H - y - 40, z + 26), radio=26, sombra=False, corte=110))
    for x0, x1, y0, y1 in MALLAS: z = ZF if atras(x0, y0) else 4; s = 8 if z == ZF else 0; marco(objs, x0, x1, y0 + s, y1 + s, z, acero, osc)
    # la persiana del cine, a media altura
    caja(objs, -40, 16, ab + 32, ab + 80, -40, 4, lama); caja(objs, -40, 17, ab + 30, ab + 36, -40, 5, raya); caja(objs, -40, 16, ab + 80, te, ZF, 6, frente); caja(objs, 15, 20, ab, ab + 88, ZF, ZF + 16, osc)
    caja(objs, -40, 16, ab, ab + 30, ZF, ZF + 2, M.emisor((0.30, 0.03, 0.03), 0.5, lambda u, v: 0.25 + 0.75 * np.clip((v - 24) / 30, 0, 1))); letrero(objs, "CINE", 40, ab + 104, ZF + 4, (1.4, 0.30, 0.16)); luces.append(T.Luz((0.26, 0.05, 0.035), pos=(26, ab + 24, -20), radio=26, sombra=False, corte=110))
    # la rejilla de la ciudad: marco, candado y barrotes; la vista se pinta aparte
    x0, x1, y0, y1 = CIUDAD
    marco(objs, x0, x1, y0 + 8, y1 + 8, ZF, acero, osc, 7); caja(objs, x0 - 8, x1 + 8, H - y1 - 21, H - y1 - 15, ZF, ZF + 9, raya)
    letrero(objs, "CIUDAD", 892, H - y0 + 6, ZF + 4, (1.4, 0.30, 0.16)); caja(objs, W - 16, W + 40, ab, te, ZF, 6, frente)
    luces.append(T.Luz((0.50, 0.30, 0.14), pos=(896, 100, ZF + 40), radio=40, sombra=False, corte=150))
    # tubos de luz del techo
    for x, c in ((112, (0.55, 0.60, 0.66)), (380, (0.55, 0.60, 0.66)), (832, (0.55, 0.60, 0.66))): caja(objs, x - 24, x + 24, te - 8, te - 3, -34, -26, M.emisor((1.0, 1.15, 1.25), 1.0)); luces.append(T.Luz(c, pos=(x, te - 14, -20), radio=46, corte=190))
    # basura que juntaron los roedores: pelusa, tuercas y cable mordido
    rng = np.random.default_rng(1910); pelusa = M.liso((0.20, 0.18, 0.16))
    for x, y in ((150, ab), (344, ab), (530, ar), (812, ab)):
        for _ in range(16): q, z, r = x + rng.normal(0, 9), rng.uniform(ZF + 8, ZF + 24), rng.uniform(1, 3.4); caja(objs, q - r, q + r, y, y + r * 1.1, z, z + r * 2, pelusa if rng.random() < 0.75 else acero)
    return T.Escena(objs, [T.Luz((0.34, 0.36, 0.40), dir=(0.1, -0.55, -0.82))] + luces, ambiente=(0.050, 0.056, 0.066), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.5, contraste=0.5, sat=1.12), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


# --- el fondo: la planta del aire acondicionado, en cinco franjas
FONDO_F, FONDO_C = 72, 40                       # fila y columna de los ventiladores del fondo, 48x48, cada 128 px
BANDAS = [(0, 40, 144, 0), (40, 64, 96, 0), (64, 128, 56, 0), (128, 160, 96, 0), (160, 256, 144, 0)]


def _tubo(b, y0, y1, col, brida):
    """Un tubo horizontal, con su brillo y sus bridas cada tantos px."""
    y, x = np.mgrid[y0:y1, 0:512].astype(float); t = (y - y0 + 0.5) / (y1 - y0); k = 0.18 + 0.95 * np.exp(-((t - 0.30) / 0.20) ** 2) + 0.20 * np.exp(-((t - 0.92) / 0.08) ** 2)
    k = k * np.where((x % brida) < 6, 1.35, np.where((x % brida) < 7.5, 0.35, 1.0)); b[y0:y1] = np.array(col) * k[..., None]


def aspas(n, k, nasp, giro, r, eje):
    """Máscara y tono de unas aspas de n x n px en el cuadro k de 4."""
    y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2; d = np.hypot(x, y); a = np.arctan2(y, x) - giro * k * 2 * np.pi / nasp / 4 + d / r * 0.55 * giro
    f = (a * nasp / 2 / np.pi) % 1; return (f < 0.56) & (d < r) & (d > eje), f / 0.56, d


def capas():
    """-> [la planta 512x256, 4 cuadros del ventilador del fondo]"""
    b = np.zeros((256, 512, 3)); y, x = np.mgrid[0:256, 0:512].astype(float)
    # pared del fondo: resplandor frío detrás de los ventiladores
    g = np.exp(-((y - FONDO_F - 24) / 30) ** 2) * (0.45 + 0.55 * np.cos((x - FONDO_C - 23.5) / 128 * 2 * np.pi)); b[:] = np.array([0.03, 0.09, 0.13]) + g[..., None] * np.array([0.06, 0.34, 0.42])
    pil = (x % 128 < 14); b = np.where(pil[..., None], np.array([0.05, 0.11, 0.15]) * (1.6 - np.abs(x % 128 - 5) / 7)[..., None], b)
    # cerchas
    y2, x2 = y - 40, x % 32; c = (y2 < 3) | (y2 > 20) | (np.abs(np.abs(x2 - 16) - y2 * 16 / 23) < 1.6); m = (y >= 40) & (y < 64); b = np.where(m[..., None], np.where((c & (y2 < 24))[..., None], np.array([0.12, 0.22, 0.28]), np.array([0.02, 0.05, 0.08])), b)
    # tubos de cerca, arriba
    b[:40] = 0.01; _tubo(b, 0, 14, (0.20, 0.34, 0.40), 64); _tubo(b, 18, 36, (0.36, 0.20, 0.12), 128)
    # equipos medianos: cajas con rejilla y un piloto
    q = b[128:160]; yy, xx = np.mgrid[0:32, 0:512].astype(float); u = xx % 64; e = (u > 4) & (u < 58) & (yy > 4); lin = (u > 10) & (u < 38) & (yy > 9) & (yy < 27) & (yy % 4 < 2)
    q[:] = np.array([0.02, 0.05, 0.07]); q[e] = np.array([0.12, 0.23, 0.28]); q[e & (yy < 7)] = np.array([0.24, 0.42, 0.48]); q[e & (u > 55)] = np.array([0.06, 0.12, 0.16]); q[lin] = np.array([0.03, 0.07, 0.09]); q[(np.abs(u - 47) < 2) & (np.abs(yy - 12) < 2)] = np.array([0.95, 0.50, 0.12])
    # las máquinas de cerca y sus tubos
    b[160:] = np.array([0.015, 0.03, 0.045]); _tubo(b, 162, 182, (0.24, 0.40, 0.46), 128); _tubo(b, 186, 196, (0.36, 0.20, 0.12), 64); _tubo(b, 200, 224, (0.18, 0.30, 0.36), 128)
    f, c = FONDO_F, FONDO_C; base = b[f:f + 48, c:c + 48]; q = []
    for k in range(4):
        m, t, d = aspas(48, k, 5, -1, 21, 4); v = base * 1.25; v = np.where(m[..., None], np.array([0.05, 0.13, 0.18]) * (0.6 + 1.1 * t)[..., None], v); v = np.where((d <= 5)[..., None], np.array([0.16, 0.30, 0.36]), v)
        q.append(np.where((np.abs(d - 22) < 1.6)[..., None], np.array([0.22, 0.40, 0.46]), np.where((d > 23.5)[..., None], base, v)))
    return [np.clip(b, 0, 1), np.clip(np.array(q), 0, 1)]


# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "112", "222", "233", "344", "455", "566", "677", "542", "740", "710", "135", "367", "300")
PAL_SALA = ("000", "011", "012", "122", "123", "133", "134", "234", "245", "356", "467", "211", "321", "432", "741")


def ventilador():
    """Cuatro cuadros de 64x64; donde es NaN se ve el fondo."""
    tono = lambda t: np.array([int(c) / 7 for c in t]); r = []
    y, x = np.mgrid[0:64, 0:64] - 31.5
    for k in range(4):
        m, t, d = aspas(64, k, 5, 1, 27, 6); v = np.full((64, 64, 3), np.nan)
        s = np.where(t < 0.16, 5, np.where(t < 0.5, 4, np.where(t < 0.8, 3, 2))); v[m] = (s[..., None] / 7 * np.ones(3))[m]
        reja = (np.abs(d - 18) < 0.6) | ((np.abs(x) < 1) | (np.abs(y) < 1)) & (d > 6) & (d < 28); v[reja] = tono("111")
        v[d <= 7] = tono("333"); v[(np.hypot(x + 1.5, y + 1.5) < 3.5)] = tono("555")
        v[d > 27] = tono("111"); v[(d > 28) & (d < 31)] = tono("444"); v[(d > 28) & (d < 31) & (x + y > 6)] = tono("222")
        e = (d >= 31); v[e] = tono("222"); v[np.hypot(np.abs(x) - 27, np.abs(y) - 27) < 2] = tono("555"); r.append(v)
    return np.array(r)


def ciudad(w, h):
    """Lo que se ve por la rejilla: cielo de noche con resplandor, dos filas de edificios y barrotes."""
    tono = lambda t: np.array([int(c) / 7 for c in t]); y, x = np.mgrid[0:h, 0:w]; t = y / h; v = np.where((t < 0.45)[..., None], tono("112"), tono("112") * (1 - np.clip((t - 0.45) * 1.8, 0, 1))[..., None] + tono("321") * np.clip((t - 0.45) * 1.8, 0, 1)[..., None])
    rng = np.random.default_rng(1920)
    for paso, alto, col, luz in ((16, (40, 66), "111", 0.30), (24, (16, 40), "000", 0.16)):
        for a in range(0, w, paso):
            q = h - int(rng.integers(*alto)); m = (x >= a) & (x < a + paso - 1) & (y > q); v[m] = tono(col)
            for i in range(a + 3, a + paso - 4, 4):
                for j in range(q + 4, h - 4, 6):
                    if rng.random() < luz: v[j:j + 2, i:i + 2] = tono(("740", "542", "367")[int(rng.integers(3)) if rng.random() < 0.4 else 1])
    b = x % 16; v[b >= 13] = tono("222"); v[b == 13] = tono("444"); v[(y % 40) < 3] = tono("333"); v[(y % 40) == 0] = tono("555"); return v


def compone(im, al):
    """Abre las bocas y pone los ventiladores -> im, al, cuadros"""
    im, al = im.copy(), al.copy(); tono = lambda n: n / 7
    for x0, x1, y0, y1 in MALLAS:
        y, x = np.mgrid[y0:y1, x0:x1]; m = ((x + y) % 16 == 0) | ((x - y) % 16 == 0); som = y < y0 + 3
        im[y0:y1, x0:x1] = np.where(som[..., None], 0, tono(3)); al[y0:y1, x0:x1] = np.where(m | som, 1, 0)
    x0, x1, y0, y1 = CIUDAD; im[y0:y1, x0:x1] = ciudad(x1 - x0, y1 - y0)
    q = ventilador()
    for x, y in ASPAS: im[y:y + 64, x:x + 64] = np.nan_to_num(q[0]); al[y:y + 64, x:x + 64] = np.where(np.isnan(q[0][..., 0]), 0, 1)
    return im, al, q


def gris(im):
    """El metal casi gris, todo del mismo acero azulado: sin motas de otro color."""
    g = im.mean(-1, keepdims=True); return np.where((im.max(-1) - im.min(-1) < 0.17)[..., None], np.where(g < 0.07, 0, np.clip(g * np.array([0.86, 1.02, 1.05]), 0, 1)), im)


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_ducto_cine_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, lejos = (z[n] for n in z.files)
    im, al, giro = compone(gris(im), al)
    s = Sala("DUCTO_CINE", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_SALA)]
    s.bandas = BANDAS
    s.anim, s.anim_cada = [(lejos, [(FONDO_F // 8, (FONDO_C + 128 * q) // 8) for q in range(4)])], 6
    s.anim_kit = [(giro, [(y // 8, x // 8) for x, y in ASPAS])]
    s.kit_cada = [4]
    s.fondo_max = 210
    s.fija_fondo = np.ones((32, 64), int)
    s.img, s.al = im, al
    for x, y in ASPAS: s.al[y:y + 64, x:x + 64] = 0      # llevan sus propios tiles
    s.kit_max = 760
    s.nitido = [(24, 56, 72, 96), (376, 440, 40, 56), (192, 320, 160, 184), (560, 688, 96, 120), (CIUDAD[0], CIUDAD[1], 48, CIUDAD[3]), (856, 920, 40, 56), (0, 24, 160, 200)] + [tuple(m) for m in MALLAS]
    s.fija = np.zeros((H // 8, W // 8), int)
    s.sombra = np.zeros((H // 8, W // 8), bool)
    s.humo = dict(zonas=((192, 1), (560, 2), (W + 1, 1)), y0=26, y1=70, bocas=[(256, 104), (488, 72), (744, 72)])
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, SUELO, H); pon(0, 16, 0, SUELO - 80); pon(W - 16, W, 0, H); pon(*CAJA, ALTO, SUELO)
    for a, b, y in BAJOS: pon(a, b, 24, y - 32)
    s.puertas = [dict(lado="izq", r0=15, r1=24, c0=0, c1=1)]
    s.como = "ducto_cine"
    s.inicio = (60, SUELO)
    s.lugares = [("PERSIANA", 60, SUELO), ("POZO", 370, SUELO), ("CAJA", 490, ALTO), ("REJILLA", 860, SUELO)]
    s.cosas = [("COSA_ROEDOR", 0, 300, SUELO), ("COSA_ROEDOR", 0, 650, ALTO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 ducto_cine.py salida.png
    i, a = trazar(1); i, a, _ = compone(i, a); b, q = capas()
    for c in range(4): b[FONDO_F:FONDO_F + 48, FONDO_C + 128 * c:FONDO_C + 128 * c + 48] = q[0]
    b = np.tile(b[:H], (1, 2, 1))[:, :W]; v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :480], v[:, 480:]], 0)).resize((1920, 1792), 0).save(sys.argv[1])
