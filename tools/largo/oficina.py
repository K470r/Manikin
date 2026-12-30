"""La oficina de seguridad en largo (sala 13): 1x1 pantalla a la escala de SERA, 32 px = 1 m. Un respiro, sin enemigos.

Por la izquierda se llega del patio de comidas, cuando vuelve la luz. El pedestal, una ventana con la persiana a medio bajar
que da a la ciudad (plano B: nubes, incendio y fachadas, cada una por su lado) y la consola: tres cámaras del centro
comercial y la pantalla de la terminal, con la transmisión militar que señala el punto de evacuación. A la derecha, la
puerta blindada de la sala de cámaras."""
import multiprocessing as mp
import os
import sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import electronica as E         # noqa: E402
import materiales as M          # noqa: E402
import pasillo                  # noqa: E402
import patio                    # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio_sala import _letras, letrero            # noqa: E402
from antesala import limpia                        # noqa: E402
from bodega import CIAN, ZF                        # noqa: E402
from electronica import suave, televisor, usado    # noqa: E402
from ferreteria import caja                        # noqa: E402

W, H, PISO = 320, 224, 24
SUELO = H - PISO
VENTANA = (88, 152, 56, 120)                    # x0, x1, y0, y1 en la sala: 2 m x 2 m
PED = 68
PANTALLA = (176, 96, 64, 40)                    # x, y, ancho, alto en la sala
CAMARAS = (168, 200, 232)                       # 24x16 cada una, en la fila 72
CAM_Y = 72
FUEGO = (96, 128)                               # fila y columna de la llama en el plano B
IMG = os.path.join(AQUI, "..", "..", "docs", "img")


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.4); marco = M.metal((0.22, 0.225, 0.24), 999, seed=1300, brillo=0.9)
    claro = M.metal((0.46, 0.47, 0.49), 999, seed=1301, brillo=1.2); canto = M.concreto((0.33, 0.33, 0.33), seed=1302, grietas=False)
    gris = usado((0.27, 0.28, 0.295), 0, W, 0, 200, 1303, brillo=0.5, mugre=0.35); papel = M.liso((0.60, 0.59, 0.55)); oliva = usado((0.42, 0.27, 0.12), 0, W, 0, 200, 1304, brillo=0.5, mugre=0.3)
    yeso = M.yeso((0.33, 0.335, 0.34), 0.45, seed=1305); zocalo = usado((0.15, 0.16, 0.18), 0, W, 0, 200, 1306, mugre=0.4)
    def baldosa(p, n, u, v):
        z = p[:, 2]; g = 0.65 + 0.55 * ruido.fbm(u / 11, z / 9, 4, 1307); par = ((np.floor(u / 32) + np.floor((z + 120) / 20)) % 2)[:, None]
        c = np.where(par > 0, np.array([0.30, 0.30, 0.31]), np.array([0.20, 0.205, 0.22])) * g[:, None]
        return np.where((((u % 32) < 0.8) | (((z + 120) % 20) < 0.8))[:, None], c * 0.45, c)
    caja(objs, -40, W + 40, -30, PISO - 3, ZF - 60, 38, canto); caja(objs, -40, W + 40, PISO - 3, PISO, ZF, 40, T.Material(baldosa, brillo=0.35))
    caja(objs, -40, W + 40, SUELO, H + 30, -40, 6, canto); caja(objs, -40, W + 40, SUELO - 3, SUELO, -44, 8, marco)
    # la pared, con el hueco de la ventana. La cámara mira un poco desde arriba: lo de atrás sube 8 px
    x0, x1, ya, yb = VENTANA; y0, y1 = H - yb - 8, H - ya - 8
    for a, b in ((-40, x0), (x1, W + 40)):
        caja(objs, a, b, PISO, PISO + 40, ZF - 8, ZF + 1, zocalo); caja(objs, a, b, PISO + 40, PISO + 42, ZF - 8, ZF + 3, claro); caja(objs, a, b, PISO + 42, H, ZF - 8, ZF, yeso)
    caja(objs, x0, x1, PISO, y0, ZF - 8, ZF, yeso); caja(objs, x0, x1, y1, H, ZF - 8, ZF, yeso)
    for q in (x0 - 4, x1): caja(objs, q, q + 4, y0 - 4, y1 + 4, ZF - 4, ZF + 6, claro)
    caja(objs, x0 - 4, x1 + 4, y1, y1 + 4, ZF - 4, ZF + 6, claro); caja(objs, x0 - 6, x1 + 6, y0 - 4, y0, ZF - 4, ZF + 10, claro); caja(objs, x0 + 31, x0 + 33, y0, y1, ZF - 3, ZF, marco)
    # la persiana: las láminas de arriba bajadas y las últimas torcidas
    caja(objs, x0, x1, y1 - 4, y1, ZF, ZF + 6, claro)
    for k in range(4):
        y = y1 - 8 - k * 4
        for q in range(x0, x1, 4): t = (q - x0) / 64 * max(0, k - 1) * 3.2; caja(objs, q, q + 4, y - t, y - t + 2.2, ZF + 1, ZF + 4, claro)
    caja(objs, x1 - 5, x1 - 4.2, y0 + 14, y1, ZF + 5, ZF + 5.8, papel)
    # el techo: un tubo prendido sobre la consola y otro muerto
    for x, w, on in ((176, 64, 1), (88, 48, 0)): caja(objs, x - 4, x + w + 4, SUELO - 11, SUELO - 6, ZF + 12, ZF + 24, marco); caja(objs, x, x + w, SUELO - 14, SUELO - 11, ZF + 15, ZF + 21, M.emisor((1.1, 1.15, 1.2), 1.0 if on else 0.10))
    luces.append(T.Luz((0.80, 0.86, 0.95), pos=(208, SUELO - 24, 14), radio=40, corte=190))
    # bajo la ventana: archivadores con una radio, papeles y una taza
    for k, a in enumerate((92, 122)):
        caja(objs, a, a + 28, PISO, PISO + 40, ZF, ZF + 24, oliva)
        for q in range(3): s = 7 if (k, q) == (1, 2) else 0; caja(objs, a + 1.5, a + 26.5, PISO + 2 + q * 13, PISO + 13 + q * 13, ZF + 24, ZF + 25 + s, marco if s else oliva); caja(objs, a + 10, a + 18, PISO + 8 + q * 13, PISO + 9.6 + q * 13, ZF + 25 + s, ZF + 27 + s, claro)
        for q in range(3): caja(objs, a + 9, a + 19, PISO + 10 + q * 13, PISO + 12 + q * 13, ZF + 25, ZF + 25.4, papel)
    for q in range(5): caja(objs, 121 + q * 3, 123.4 + q * 3, PISO + 38, PISO + 43 + q % 2, ZF + 26, ZF + 31, papel)
    caja(objs, 95, 113, PISO + 40, PISO + 50, ZF + 6, ZF + 14, negro); caja(objs, 97, 104, PISO + 42, PISO + 48, ZF + 14, ZF + 14.5, claro); caja(objs, 106, 111, PISO + 45, PISO + 48, ZF + 14, ZF + 14.5, M.emisor((1.4, 0.75, 0.10), 0.9)); caja(objs, 111, 112, PISO + 50, PISO + 68, ZF + 8, ZF + 9, claro)
    objs.append(T.Cilindro(117, ZF + 18, 2.6, PISO + 40, PISO + 46, M.liso((0.52, 0.04, 0.03), brillo=0.8)))
    # una lámpara de escritorio, prendida: la luz cálida del cuarto
    caja(objs, 136, 146, PISO + 40, PISO + 41.5, ZF + 6, ZF + 16, negro); caja(objs, 140.4, 141.6, PISO + 41, PISO + 54, ZF + 10, ZF + 11, claro)
    for k in range(4): objs.append(T.Cilindro(141, ZF + 11, 2.5 + k * 1.5, PISO + 58 - k * 2, PISO + 60 - k * 2, M.liso((0.10, 0.20, 0.13), brillo=0.7)))
    objs.append(T.Cilindro(141, ZF + 11, 5.5, PISO + 50.5, PISO + 52, M.emisor((1.5, 1.05, 0.50), 1.0)))
    suave(luces, (1.9, 1.10, 0.40), (141, PISO + 50, ZF + 26), 24, 110)
    # la consola: mueble, tablero inclinado con botones, las tres cámaras y la pantalla
    caja(objs, 162, 256, PISO, PISO + 28, ZF, ZF + 26, gris); caja(objs, 160, 258, PISO + 28, PISO + 31, ZF, ZF + 32, claro)
    for a in (166, 197, 228): caja(objs, a, a + 25, PISO + 3, PISO + 24, ZF + 26, ZF + 27, marco); [caja(objs, a + 3, a + 22, PISO + 7 + q * 3.4, PISO + 8.6 + q * 3.4, ZF + 27, ZF + 27.4, negro) for q in range(4)]
    for k in range(6): caja(objs, 164, 254, PISO + 31 + k * 3, PISO + 34 + k * 3, ZF, ZF + 24 - k * 3, marco)
    rng = np.random.default_rng(1310); tonos = ((1.5, 0.12, 0.08), (0.25, 1.1, 0.45), (1.4, 0.85, 0.12), CIAN)
    for k in range(5):
        for a in range(168, 250, 5):
            r = rng.random()
            if 200 < a < 222: continue
            caja(objs, a, a + 3, PISO + 32 + k * 3, PISO + 33.6 + k * 3, ZF + 24 - k * 3, ZF + 24.6 - k * 3, M.emisor(tonos[int(rng.integers(4))], 0.9) if r < 0.28 else claro if r < 0.75 else negro)
    caja(objs, 200, 222, PISO + 31, PISO + 34, ZF + 24, ZF + 31, negro)
    for q in range(7): caja(objs, 201 + q * 3, 203 + q * 3, PISO + 34, PISO + 34.6, ZF + 25, ZF + 30, claro)
    x, y, w, h = PANTALLA; televisor(objs, x, SUELO - y - h, w, h, "a", 1311)
    for x in CAMARAS: televisor(objs, x, SUELO - CAM_Y - 16, 24, 16, "a", 1312 + x)
    caja(objs, 160, 262, PISO + 47, PISO + 128, ZF, ZF + 8, marco)
    suave(luces, (0.10, 0.50, 0.30), (208, PISO + 56, 0), 26, 90)
    # la silla volcada y papeles en el piso
    for a, b, c, d, z in ((150, 153, 2, 24, -12), (152, 172, 11, 14, -12), (168, 171, 4, 22, -8)): caja(objs, a, b, PISO + c, PISO + d, z - 16, z, M.liso((0.07, 0.075, 0.09), brillo=0.4))
    objs.append(T.Cilindro(146, -20, 2.2, PISO, PISO + 4.4, negro)); caja(objs, 140, 150, PISO + 11, PISO + 13.4, -21, -18.6, claro)
    for _ in range(14): q, z = rng.uniform(96, 250), rng.uniform(ZF + 34, -4); caja(objs, q, q + 7, PISO, PISO + 0.5, z, z + 4, papel)
    # el pedestal del despertar, el mismo de la bodega
    osc = M.metal((0.10, 0.10, 0.115), panel=20, seed=108, brillo=1.0)
    for r, a, b, m in ((20, 0, 2.4, M.liso((0.05, 0.05, 0.055), brillo=0.6)), (19.4, 2.4, 3.2, M.emisor(CIAN, 1.4)), (16.6, 3.2, 3.6, M.liso((0.07, 0.07, 0.08), brillo=0.8))): objs.append(T.Cilindro(PED, -14, r, PISO + a, PISO + b, m))
    caja(objs, PED - 8, PED + 8, PISO + 3, PISO + 60, -42, -34, osc); caja(objs, PED - 10, PED + 10, PISO + 58, PISO + 63, -42, -32, osc)
    for y in range(PISO + 18, PISO + 54, 7): caja(objs, PED - 5, PED + 5, y, y + 3, -34, -33.4, M.emisor((0.22, 0.85, 1.25), 0.8))
    luces.append(T.Luz((0.10, 0.42, 0.50), pos=(PED, PISO + 26, 6), radio=26, sombra=False, corte=84))
    # la puerta del patio, abierta
    caja(objs, -40, 36, PISO, PISO + 80, ZF, ZF + 5, negro); caja(objs, 36, 43, PISO, PISO + 90, ZF, ZF + 18, claro); caja(objs, -40, 43, PISO + 80, PISO + 90, ZF, ZF + 18, claro)
    caja(objs, -40, 16, PISO + 80, SUELO, ZF, 6, canto); letrero(objs, "PATIO", 44, PISO + 100, ZF + 4, (0.95, 0.98, 1.05))
    # la puerta blindada de la sala de cámaras: paneles, remaches, franjas y su lector en rojo
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.80, 0.46, 0.04]), np.array([0.04, 0.04, 0.04])), brillo=0.2)
    caja(objs, 270, 278, PISO, PISO + 90, ZF, ZF + 18, marco); caja(objs, 270, W + 40, PISO + 80, PISO + 90, ZF, 6, marco); caja(objs, 304, W + 40, PISO + 90, SUELO, ZF, 6, canto)
    caja(objs, 278, W + 40, PISO, PISO + 80, ZF, ZF + 8, gris)
    for q in range(3): caja(objs, 281, 303, PISO + 5 + q * 25, PISO + 26 + q * 25, ZF + 8, ZF + 10, raya if q == 0 else marco); [caja(objs, 282.5 + i * 17, 284.5 + i * 17, PISO + 8 + q * 25, PISO + 10 + q * 25, ZF + 10, ZF + 11, claro) for i in (0, 1)]
    caja(objs, 304, W + 40, PISO, PISO + 80, -40, 2, gris)
    caja(objs, 262, 269, PISO + 36, PISO + 50, ZF, ZF + 6, negro); caja(objs, 263.5, 267.5, PISO + 45, PISO + 48, ZF + 6, ZF + 6.5, M.emisor((1.9, 0.12, 0.08), 1.0))
    letrero(objs, "CCTV", 284, PISO + 101, ZF + 4, (1.4, 0.80, 0.14))
    ls = [T.Luz((0.30, 0.31, 0.34), dir=(0.1, -0.55, -0.82)), T.Luz((0.26, 0.27, 0.30), pos=(110, PISO + 160, 40), radio=90, sombra=False, corte=240)]
    return T.Escena(objs, ls + luces, ambiente=(0.050, 0.052, 0.060), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.5, sat=1.12), a


def trazar(ss=2):
    n = 16
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


def capas():
    """-> [la ciudad 512x256, cuadros de la llama]"""
    v = pasillo.capas()[0]; cielo = patio.capas()[0]; b = np.zeros((256, 512, 3)); y, x = np.mgrid[0:256, 0:512].astype(float)
    b[48:96] = cielo[36:84]; b[80:96] = cielo[100:116]; b[96:128] = v[90:122]
    b[56:128] += (np.exp(-((y[56:128] - 98) / 24) ** 2) * (0.5 + 0.5 * np.cos((x[56:128] - 136) / 512 * 4 * np.pi)))[..., None] * np.array([0.24, 0.075, 0.0])
    b = np.clip(b, 0, 1); f, c = FUEGO; base = b[f:f + 24, c:c + 16]; q = []; yy, xx = np.mgrid[0:24, 0:16].astype(float)
    for k in range(8):
        lengua = 0.55 * ruido.fbm(xx / 4, yy / 6 + k * 1.5, 3, 1330) + 0.45 * ruido.fbm(xx / 4, yy / 6 + (k - 8) * 1.5, 3, 1330)
        t = (yy / 23) * 1.15 + (lengua - 0.5) * 1.5 - (np.abs(xx - 7.5) / 8) ** 2 * 0.9
        q.append(np.where((t > 0.22)[..., None], np.stack([np.clip(t * 2.6, 0, 1), np.clip(t * 1.9 - 0.45, 0, 1), np.clip(t * 1.6 - 1.0, 0, 0.7)], -1), base))
    return [b, np.array(q)]


def transmision():
    """La pantalla, 64x40, 8 cuadros: el plano de la ciudad, el punto de evacuación que late y la onda de la radio."""
    x, y, w, h = PANTALLA; yy, xx = np.mgrid[0:h, 0:w]; fondo, linea, vivo, luz = (np.array([int(c) / 7 for c in t]) for t in ("020", "141", "263", "677"))
    calle = np.zeros((h, w), bool)
    for q in (5, 17, 31, 44, 57): calle |= xx == q
    for q in (11, 17, 24, 30): calle |= yy == q
    calle |= np.abs(xx - 2 * (yy - 6)) < 1                      # la avenida
    calle &= (yy >= 9) & (yy < 31)
    m = _letras("EVACUAR"); m = np.asarray(m) > 0; cx, cy, r = 45, 20, []
    for k in range(8):
        c = np.where(calle[..., None], linea, fondo) * np.where(yy % 2 == 0, 1.0, 1.0)[..., None]
        d = np.hypot(xx - cx, (yy - cy) * 1.1)
        c = np.where((np.abs(d - 2 - k * 1.2) < 0.7)[..., None] & ((yy >= 9) & (yy < 31))[..., None], vivo, c); c = np.where((d < 2.2)[..., None], luz if k < 5 else vivo, c)
        if k < 6: t = np.zeros((h, w), bool); t[1:1 + m.shape[0], 4:4 + m.shape[1]] = m; c = np.where(t[..., None], luz, c)
        amp = 4 * np.abs(np.sin(np.arange(w) * 0.13 + k * 0.8)) * np.sin(np.arange(w) * 1.9 + k * 2.4); on = np.zeros((h, w), bool)
        for i in range(w): a, z = sorted((35, int(round(35 + amp[i])))); on[a:min(z, h - 1) + 1, i] = True
        r.append(np.where((on & (yy > 31))[..., None], vivo, c))
    return np.array(r)


def camaras():
    """Tres cámaras de 24x16, 4 cuadros: estacionamiento, atrio y una sin señal. La raya que baja es la del tubo."""
    r = []; y = np.arange(16)[:, None]
    for n, q in (("largo_estaciona_luz", (560, 40, 800, 200)), ("largo_atrio", (0, 880, 320, 1093))):
        a = Image.open(os.path.join(IMG, n + ".png")).convert("L"); q = (q[0], min(q[1], a.height - (q[3] - q[1])), q[2], min(q[3], a.height))
        g = np.asarray(a.crop(q).resize((24, 16), Image.LANCZOS)).astype(float) / 255; g = (g - g.min()) / (g.max() - g.min() + 1e-6)
        r.append(np.array([(np.clip(0.08 + 0.75 * g, 0, 1) * np.where((y - 4 * k) % 16 < 2, 1.35, 1.0))[..., None] * np.array([0.90, 1.0, 1.0]) for k in range(4)]).clip(0, 1))
    return r + [E.estatica()[0]]


BANDAS = [(0, 64, 0, 30), (64, 80, 0, 18), (80, 256, 0, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "677", "321", "542", "020", "141", "263", "700", "740", "367")
PAL_CIUDAD = ("000", "111", "112", "212", "213", "223", "323", "324", "334", "445", "667", "310", "521", "740", "762")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__, E.__file__, pasillo.__file__, patio.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_oficina_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, llama = (z[n] for n in z.files)
    fondo = fondo.copy(); fondo[:VENTANA[2] - 8] = 0; fondo[VENTANA[3] + 8:] = 0       # por la ventana no se ve más
    s = Sala("OFICINA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_CIUDAD)]
    s.bandas = BANDAS
    s.anim, s.anim_cada = [(llama, [(FUEGO[0] // 8, FUEGO[1] // 8)])], atrio.CADA
    x, y, w, h = PANTALLA
    s.anim_kit = [(transmision(), [(y // 8, x // 8)])] + [(q, [(CAM_Y // 8, a // 8)]) for a, q in zip(CAMARAS, camaras())]
    s.fondo_max = 190
    s.fija_fondo = np.ones((32, 64), int)
    s.img, s.al = limpia(im.copy()), al
    s.kit_max = 800
    s.nitido = [(160, 264, 64, 200), (88, 152, 136, 200), (48, 88, 128, 208), (16, 72, 80, 96), (264, 304, 80, 96), (84, 156, 48, 128)]
    s.fija = np.zeros((H // 8, W // 8), int)
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    s.humo = dict(zonas=((W + 1, 1),), y0=26, y1=52, bocas=[(120, 44)])
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, SUELO, H); pon(0, 16, 0, SUELO - 80); pon(W - 16, W, 0, SUELO - 80)
    r = dict(r0=15, r1=24)
    s.puertas = [dict(lado="izq", c0=0, c1=1, **r), dict(lado="der", c0=W // 8 - 2, c1=W // 8 - 1, **r)]
    s.como = "oficina"
    s.inicio = (36, SUELO)
    s.lugares = [("PUERTA", 36, SUELO), ("PEDESTAL", PED, SUELO), ("TERMINAL", 208, SUELO), ("PUERTA BLINDADA", 284, SUELO)]
    s.cosas = [("COSA_PEDESTAL", 0, PED, SUELO), ("COSA_TERMINAL", 0, 208, SUELO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 oficina.py salida.png
    i, a = trazar(1); b = capas()[0][:H, :W].copy(); f, c = FUEGO; b[f:f + 24, c:c + 16] = capas()[1][0]
    x, y, w, h = PANTALLA; i[y:y + h, x:x + w] = transmision()[2]
    for x, q in zip(CAMARAS, camaras()): i[CAM_Y:CAM_Y + 16, x:x + 24] = q[1]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(v).resize((W * 4, H * 4), 0).save(sys.argv[1])
