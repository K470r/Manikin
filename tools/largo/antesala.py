"""La antesala del jefe en largo (sala 9): 1x1 pantalla a la escala de SERA, 32 px = 1 m. Un respiro: el pedestal, sin enemigos.

Los probadores de la tienda principal. Por la derecha se llega desde juguetes, por debajo de la persiana; a la izquierda, la
puerta de la vitrina, con sus luces rojas. En medio, un vidrio de piso a techo da a la vitrina a oscuras: detrás (plano B)
espera el androide del dibujo de Edwin, del tamaño que tiene en la pelea, con el visor que late."""
import multiprocessing as mp
import os
import sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio_sala import letrero                     # noqa: E402
from bodega import CIAN, ZF, maniqui               # noqa: E402
from ferreteria import caja                        # noqa: E402
from pasillo import grieta                         # noqa: E402

W, H, PISO = 320, 224, 24
SUELO = H - PISO
VIDRIO = (96, 224, 40, 168)                     # x0, x1, y0, y1 en la sala: 4 m de ancho por 4 de alto
CABINAS = ((50, 90), (230, 270))
PED = 160
JEFE = os.path.join(AQUI, "..", "..", "docs", "img", "jefe_centro_planos.png")


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.022), brillo=0.4); marco = M.metal((0.22, 0.21, 0.21), 999, seed=960, brillo=0.9)
    laton = M.metal((0.60, 0.42, 0.18), 999, seed=961, brillo=1.3); yeso = M.yeso((0.34, 0.31, 0.28), 0.55, seed=962)
    canto = M.concreto((0.33, 0.33, 0.33), seed=963, grietas=False)
    madera = T.Material(lambda p, n, u, v: np.array([0.34, 0.19, 0.09])[None] * (0.55 + 0.8 * ruido.fbm(u / 4, (v + p[:, 2]) / 34, 4, 964))[:, None] * np.where((u % 16) < 1, 0.4, 1.0)[:, None], brillo=0.4)
    def pliegues(p, n, u, v):                    # terciopelo: los pliegues, más marcados abajo
        k = 0.5 + 0.5 * np.sin(u * 1.15 + 0.7 * np.sin(v / 21)); return np.array([0.46, 0.035, 0.05])[None] * (0.18 + 0.95 * k ** 1.4 * (0.75 + 0.4 * ruido.fbm(u / 5, v / 16, 3, 965)))[:, None]
    tela = T.Material(pliegues, brillo=0.12)
    def alfombra(p, n, u, v):
        z = p[:, 2]; g = 0.55 + 0.7 * ruido.fbm(u / 9, z / 7, 4, 966); borde = (np.abs(u - PED) > 92) & (np.abs(u - PED) < 95)
        c = np.where((np.abs(u - PED) < 96)[:, None], np.array([0.34, 0.03, 0.04]), np.array([0.30, 0.285, 0.27])) * g[:, None]
        c = np.where(borde[:, None], np.array([0.55, 0.40, 0.16]), c)
        return np.where(((np.abs(u - PED) >= 96) & (((u % 32) < 0.8) | (((z + 120) % 20) < 0.7)))[:, None], c * 0.45, c)
    caja(objs, -40, W + 40, -30, PISO - 3, ZF - 60, 38, canto); caja(objs, -40, W + 40, PISO - 3, PISO, ZF, 40, T.Material(alfombra, brillo=0.15))
    caja(objs, -40, W + 40, SUELO, H + 30, -40, 6, canto); caja(objs, -40, W + 40, SUELO - 3, SUELO, -44, 8, laton)
    x0, x1, ya, yb = VIDRIO; y0, y1 = H - yb - 8, H - ya - 8     # la cámara mira un poco desde arriba: lo de atrás sube 8 px
    # la pared: zócalo de madera, yeso y moldura; el hueco del vidrio queda libre
    for a, b in ((-40, x0), (x1, W + 40)):
        caja(objs, a, b, PISO, PISO + 44, ZF - 8, ZF + 1, madera); caja(objs, a, b, PISO + 44, PISO + 47, ZF - 8, ZF + 4, laton); caja(objs, a, b, PISO + 47, H, ZF - 8, ZF, yeso)
    caja(objs, x0, x1, PISO, y0, ZF - 8, ZF + 1, madera); caja(objs, x0, x1, y1, H, ZF - 8, ZF, yeso)
    for q in (x0 - 4, x1): caja(objs, q, q + 4, PISO, y1 + 4, ZF - 4, ZF + 7, laton)
    caja(objs, x0 - 4, x1 + 4, y1, y1 + 4, ZF - 4, ZF + 7, laton); caja(objs, x0, x1, y0 - 3, y0, ZF - 4, ZF + 7, laton)
    for q in (x0 + 42, x1 - 44): caja(objs, q, q + 2, y0, y1, ZF - 2, ZF + 1, marco)
    # el telón recogido a los lados del vidrio y la cenefa
    for s in (-1, 1):
        for k in range(26):
            yy = y1 - k * 4.6; w = 20 - 11 * np.sin(min(1, k / 17) * np.pi / 2) + max(0, k - 17) * 0.7; a, b = sorted(((x0 if s < 0 else x1) - s * -1, (x0 if s < 0 else x1) - s * w))
            caja(objs, a, b, yy - 4.7, yy, ZF + 7, ZF + 13, tela)
    # las cabinas: una con la cortina cerrada y alguien quieto detrás; la otra abierta, con el espejo roto
    vid = M.liso((0.55, 0.60, 0.64), brillo=0.8)
    for i, (a, b) in enumerate(CABINAS):
        for q in (a - 4, b): caja(objs, q, q + 4, PISO, PISO + 92, ZF, ZF + 22, madera)
        caja(objs, a - 4, b + 4, PISO + 88, PISO + 94, ZF, ZF + 24, madera); caja(objs, a - 4, b + 4, PISO + 94, PISO + 96, ZF, ZF + 26, laton)
        caja(objs, a, b, PISO, PISO + 88, ZF + 0.5, ZF + 4.6, M.liso((0.10, 0.07, 0.06)))
        if i == 0:
            maniqui(objs, (a + b) / 2 + 3, ZF + 10, PISO, M.liso((0.50, 0.45, 0.38), brillo=0.5)); caja(objs, a, b, PISO + 16, PISO + 86, ZF + 18, ZF + 20, tela)
        else:
            esp = T.Material(lambda p, n, u, v: np.array([0.20, 0.25, 0.30])[None] * (0.7 + 0.9 * np.exp(-(((u + v * 0.6) % 46 - 20) / 7) ** 2))[:, None], brillo=1.2, dureza=60)
            caja(objs, a + 6, b - 6, PISO + 12, PISO + 80, ZF + 4.6, ZF + 6, laton); caja(objs, a + 8, b - 8, PISO + 14, PISO + 78, ZF + 6, ZF + 6.6, esp)
            n = len(objs); grieta(objs, a + 8, b - 8, PISO + 14, PISO + 78, a + 22, PISO + 52, 967, vid)
            objs[n:] = [T.Caja(tuple(q.a - (0, 0, 20)), tuple(q.b - (0, 0, 20)), negro if k % 3 else vid) for k, q in enumerate(objs[n:])]
            for q, h in ((a + 12, 30), (a + 27, 22)): caja(objs, q, q + 6, PISO + h - 12, PISO + h - 2, ZF + 6.6, ZF + 7, negro)      # los pedazos que faltan
            caja(objs, b - 9, b, PISO + 16, PISO + 86, ZF + 16, ZF + 20, tela)
        caja(objs, a, b, PISO + 85, PISO + 86.6, ZF + 17, ZF + 21, laton)
        caja(objs, (a + b) / 2 - 7, (a + b) / 2 + 7, PISO + 99, PISO + 103, ZF, ZF + 9, M.emisor((1.2, 0.85, 0.45), 0.9 if i else 0.15))
    luces.append(T.Luz((1.05, 0.74, 0.40), pos=(250, PISO + 98, ZF + 34), radio=34, corte=130))
    rng = np.random.default_rng(968)
    for _ in range(16): q, w, z = rng.uniform(232, 268), rng.uniform(2, 6), rng.uniform(ZF + 24, -8); caja(objs, q, q + w, PISO, PISO + rng.uniform(0.6, 2), z, z + rng.uniform(2, 4), vid)
    # el pedestal del despertar, el mismo de la bodega
    osc = M.metal((0.10, 0.10, 0.115), panel=20, seed=108, brillo=1.0)
    for r, a, b, m in ((20, 0, 2.4, M.liso((0.05, 0.05, 0.055), brillo=0.6)), (19.4, 2.4, 3.2, M.emisor(CIAN, 1.4)), (16.6, 3.2, 3.6, M.liso((0.07, 0.07, 0.08), brillo=0.8))): objs.append(T.Cilindro(PED, -14, r, PISO + a, PISO + b, m))
    caja(objs, PED - 8, PED + 8, PISO + 3, PISO + 60, -42, -34, osc); caja(objs, PED - 10, PED + 10, PISO + 58, PISO + 63, -42, -32, osc)
    for y in range(PISO + 18, PISO + 54, 7): caja(objs, PED - 5, PED + 5, y, y + 3, -34, -33.4, M.emisor((0.22, 0.85, 1.25), 0.8))
    luces.append(T.Luz((0.10, 0.42, 0.50), pos=(PED, PISO + 26, 6), radio=26, sombra=False, corte=84))
    # la puerta de la vitrina: dos hojas, marco grueso, faros rojos y cables que ya la tomaron
    caja(objs, -40, 36, PISO, PISO + 80, ZF, ZF + 5, negro)
    for a, b in ((36, 44),): caja(objs, a, b, PISO, PISO + 92, ZF, ZF + 20, marco)
    caja(objs, -40, 44, PISO + 80, PISO + 92, ZF, ZF + 20, marco); caja(objs, -40, 16, PISO + 92, SUELO, ZF, 6, canto); caja(objs, -40, 16, PISO + 80, PISO + 92, ZF, 6, marco)
    for q in (19, 27, 35): caja(objs, q, q + 5, PISO + 84, PISO + 88, ZF + 20, ZF + 22, M.emisor((1.9, 0.10, 0.06), 1.0))
    for k in range(8): caja(objs, 38.5, 41.5, PISO + 6 + k * 10, PISO + 11 + k * 10, ZF + 20, ZF + 21, M.emisor((1.9, 0.10, 0.06), 1.0 if k % 3 else 0.25))
    for x, a, f in ((46, 0.6, 966), (30, 0.8, 971), (20, 0.5, 975)):
        r = np.random.default_rng(f); y = PISO + 100.0; xx = float(x)
        for _ in range(26): caja(objs, xx, xx + 1.8, y - 2.6, y, ZF + 21, ZF + 22.6, M.liso((0.30, 0.02, 0.03), brillo=0.8)); y -= 2.4; xx += r.uniform(-1.3, 1.3) * a
    letrero(objs, "VITRINA", 54, PISO + 116, ZF + 4, (1.7, 0.16, 0.10))
    luces.append(T.Luz((1.10, 0.07, 0.05), pos=(24, PISO + 74, 0), radio=34, sombra=False, corte=120))
    # la persiana por la que se llega: arriba, a 1 m del piso
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.80, 0.36, 0.04]), np.array([0.04, 0.04, 0.04])), brillo=0.2)
    lama = T.Material(lambda p, n, u, v: np.array([0.36, 0.365, 0.38])[None] * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.35)
    caja(objs, 284, W + 40, PISO, PISO + 80, ZF, ZF + 5, negro); caja(objs, 278, 284, PISO, PISO + 90, ZF, ZF + 14, marco); caja(objs, 278, W + 40, PISO + 80, PISO + 90, ZF, 6, raya)
    caja(objs, 284, W + 40, PISO + 32, PISO + 80, ZF + 5, ZF + 10, lama); caja(objs, 304, W + 40, PISO + 32, PISO + 80, -40, 4, lama); caja(objs, 284, W + 40, PISO + 30, PISO + 35, ZF + 1, ZF + 12, raya); caja(objs, 303, W + 40, PISO + 30, PISO + 35, -40, 5, raya)
    caja(objs, 304, W + 40, PISO + 90, SUELO, ZF, 6, canto)
    ls = [T.Luz((0.36, 0.34, 0.34), dir=(0.1, -0.55, -0.82)), T.Luz((0.34, 0.29, 0.24), pos=(PED, PISO + 160, 40), radio=90, sombra=False, corte=240)]
    return T.Escena(objs, ls + luces, ambiente=(0.055, 0.050, 0.055), ao=(6, 22), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.4, contraste=0.5, sat=1.12), a


def trazar(ss=2):
    n = 16
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 1) for i in (0, 1)]


PULSO = (112, 144, 64, 80)                      # dónde cae el visor en el plano B


def capas():
    """Detrás del vidrio: la vitrina a oscuras y el androide aprobado, a 1:1. -> [fondo, cuadros del visor]"""
    a = np.asarray(Image.open(JEFE).convert("RGB")).astype(float)[::2, 648:1288:2] / 255
    x0, x1, y0, y1 = VIDRIO; r = a[16:16 + y1 - y0, 144:144 + x1 - x0]
    m = np.abs(r - a[2, 2]).sum(-1) > 0.08
    rojo = m & (r[..., 0] > 0.5) & (r[..., 0] > 2.0 * r[..., 1])
    rojo &= sum(np.roll(rojo, d, e) for d in (-1, 1) for e in (0, 1)) > 0       # sin puntos sueltos
    y, x = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(float)
    n = ruido.fbm(x / 30, y / 14, 4, 980)
    f = np.array([0.030, 0.035, 0.085])[None, None] * (0.6 + 1.5 * n)[..., None] + np.array([0.16, 0.18, 0.30]) * (np.exp(-((x - 58) / 46) ** 2 - ((y - 8) / 50) ** 2) * (0.35 + 0.5 * n))[..., None]
    lum = r.mean(-1)
    borde = m & ~(np.roll(m, 1, 0) & np.roll(m, 2, 0) & np.roll(m, -1, 1) & np.roll(m, 1, 1))
    cuerpo = np.array([0.50, 0.58, 0.80])[None, None] * (lum ** 1.25 * (1.15 - 0.6 * y / y.max()))[..., None]      # la luz fría de arriba
    cuerpo = np.where(borde[..., None], cuerpo + np.array([0.16, 0.19, 0.30]), cuerpo)
    # todo en tonos exactos de su paleta, con la trama puesta aquí solo en el aire: así se lee la silueta
    tonos = np.array([[int(c) / 7 for c in q] for q in ("000", "001", "112", "223", "234", "345", "456")]); nivel = tonos.sum(1)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47
    trama = np.tile(bayer, (f.shape[0] // 4, f.shape[1] // 4))
    cuerpo = tonos[np.abs(cuerpo.sum(-1)[..., None] - nivel).argmin(-1)]
    aire = tonos[1:4][np.abs((f.sum(-1) * 1.1 + trama * 0.35)[..., None] - nivel[1:4]).argmin(-1)]
    f = np.where(m[..., None], cuerpo, aire)
    rojos = np.array([[int(c) / 7 for c in q] for q in ("200", "300", "400", "500", "600", "711")])
    cx, cy = (PULSO[0] + PULSO[1]) / 2 - x0, (PULSO[2] + PULSO[3]) / 2 - y0
    halo = np.exp(-((x - cx) / 13) ** 2 - ((y - cy) / 5) ** 2)
    def cuadro(k):
        n = np.clip(np.round((r[..., 0] * (0.35 + 0.75 * k)) * 6 - 0.6), 0, 5).astype(int)
        q = np.where((halo * k + trama * 0.5 > 0.55)[..., None], rojos[0], f)
        return np.where(rojo[..., None], rojos[n], q)
    b = np.zeros((256, 512, 3)); b[y0:y1, x0:x1] = cuadro(1.0)
    p = np.s_[PULSO[2] - y0:PULSO[3] - y0, PULSO[0] - x0:PULSO[1] - x0]
    return [b, np.array([cuadro(k)[p] for k in (1.0, 1.0, 0.7, 0.4, 0.1, 0.1, 0.4, 0.7)])]


BANDAS = [(0, 256, 0, 0)]
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "776", "210", "431", "642", "300", "500", "711", "321", "367")
PAL_JEFE = ("000", "001", "112", "223", "234", "345", "456", "100", "200", "300", "400", "500", "600", "711", "744")


def limpia(im):
    """Lo casi gris, gris del todo, y el concreto sin tanto grano: si no, la trama lo llena de motas pardas."""
    g = im.mean(-1); g = np.where(g < 0.2, np.where(g < 0.075, 0, 1 / 7), g); gris = im.max(-1) - im.min(-1) < 0.115
    im = np.where(gris[..., None], g[..., None], im)
    for y0, y1 in ((0, 24), (H - 14, H)):
        q = g[y0:y1]; s = sum(np.roll(np.roll(q, a, 1), b, 0) for a in range(-3, 4) for b in range(-2, 3)) / 35
        im[y0:y1] = np.where(gris[y0:y1, :, None], (0.75 * s + 0.25 * q)[..., None], im[y0:y1])
    return im


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__, JEFE): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_antesala_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, visor = (z[n] for n in z.files)
    # los tiles del fondo que lo de adelante tapa enteros van vacíos: el jefe guarda todos los que se ven
    tapa = np.kron((al.reshape(H // 8, 8, W // 8, 8).min((1, 3)) > 0.5), np.ones((8, 8))) > 0
    fondo = fondo.copy(); fondo[:H, :W][tapa] = 0
    s = Sala("ANTESALA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_JEFE)]
    s.bandas = BANDAS
    s.fondo_max = 240                            # con el kit, deja sitio en la VRAM para el humo
    s.fija_fondo = np.ones((32, 64), int)
    s.img, s.al = limpia(im), al
    s.kit_max = 800
    s.nitido = [(0, 48, 72, 96), (112, 208, 16, 40), (136, 184, 136, 208), (224, 280, 96, 200), (8, 88, 64, 96)]
    s.fija = np.zeros((H // 8, W // 8), int)
    s.anim, s.anim_cada = [(visor, [(PULSO[2] // 8, PULSO[0] // 8)])], atrio.CADA
    s.sombra = np.zeros((H // 8, W // 8), bool); s.sombra[:3] = True
    s.humo = dict(zonas=((W + 1, 1),), y0=26, y1=60, bocas=[(24, 60)])
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, SUELO, H); pon(0, 16, 0, SUELO - 80); pon(W - 16, W, 0, SUELO - 80)
    r = dict(r0=15, r1=24)
    s.puertas = [dict(lado="der", c0=W // 8 - 2, c1=W // 8 - 1, **r), dict(lado="izq", c0=0, c1=1, **r)]
    s.como = "antesala"
    s.inicio = (270, SUELO)
    s.lugares = [("PERSIANA", 270, SUELO), ("PEDESTAL", PED + 30, SUELO), ("VIDRIO", 110, SUELO), ("PUERTA ROJA", 50, SUELO)]
    s.cosas = [("COSA_PEDESTAL", 0, PED, SUELO)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 antesala.py salida.png
    i, a = trazar(1); b = capas()[0][:H, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(v).resize((W * 4, H * 4), 0).save(sys.argv[1])
