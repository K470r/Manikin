"""La escalera de emergencia en largo (sala 16): 1x6 pantallas a la escala de SERA, 32 px = 1 m. La columna del este.

Un pozo de concreto de 42 m con luces rojas. Los tramos de escalera se cayeron: quedan los descansos, y se sube saltando
de uno a otro. Por el hueco se ve el otro lado del pozo (plano B), que sube a la mitad de la velocidad.

  piso 5 (azotea)  a la derecha, la puerta que solo se abre desde afuera
  piso 3           a la derecha, el cine de arriba (pide la luz)
  piso 2           a la izquierda, la ferretería; a la derecha, el cine de abajo (pide la luz)
  planta baja      a la izquierda, el pasillo de vitrinas; a la derecha, la entrada principal

Todos los pisos son el mismo, y uno sí y uno no van en espejo: así comparten tiles."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
from atrio import vista                            # noqa: E402
from atrio_sala import letrero, rota               # noqa: E402
from bodega import ZF, per                         # noqa: E402

W, H = 320, 1344
F = tuple(H - 24 - 224 * k for k in range(6))   # y del piso k, de la planta baja a la azotea
HUECO = (72, 208)                               # por donde se pasa de un piso a otro (en los pisos pares; los impares, en espejo)
BAJO = (216, 288, 72)                           # x0, x1, alto del primer descanso
ALTO = (96, 160, 144)                           # y del segundo, debajo del hueco
POZO = (64, 256)                                # sin muro: se ve el fondo
ROJO = np.array((1.6, 0.10, 0.05))
# (piso, a la derecha): letrero y si está cerrada
PUERTAS = {(2, 0): 0, (0, 0): 0, (5, 1): 1, (3, 1): 1, (2, 1): 1, (0, 1): 0}


def esp(k, a, b): return (a, b) if k % 2 == 0 else (W - b, W - a)


def caja(objs, a, b, y0, y1, z0, z1, mat): objs.append(T.Caja((min(a, b), y0, z0), (max(a, b), y1, z1), mat))


def escena():
    objs, luces = [], []
    negro = M.liso((0.018, 0.017, 0.018), brillo=0.3)
    acero = M.metal((0.33, 0.34, 0.35), panel=999, seed=701, brillo=1.2)
    marco = M.metal((0.17, 0.17, 0.18), panel=999, seed=702, brillo=0.8)
    hierro = M.metal((0.34, 0.20, 0.13), 999, seed=211, brillo=0.5)
    roja = M.liso((0.34, 0.022, 0.012), brillo=0.5)
    conc = M.concreto((0.33, 0.325, 0.32), seed=703)
    conc_l = M.concreto((0.36, 0.355, 0.345), seed=704, grietas=False)
    canto, piso = per(conc_l, 64), per(conc_l, 64)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array([0.74, 0.50, 0.05]), np.array([0.04, 0.04, 0.04])) * (0.7 + 0.5 * ruido.fbm((u % 64) / 6, v / 6, 3, 606))[:, None], brillo=0.2)
    def pared(p, n, u, v):                       # concreto con chorreaduras y una franja roja pintada, gastada
        a = (v - 24) % 224; c = conc.color(p, n, u, a)
        ch = ruido.fbm(u / 4, a / 60, 4, 705)
        c = c * (0.72 + 0.55 * ch)[:, None]
        f = (a > 42) & (a < 50) & (ruido.fbm(u / 6, a / 4, 3, 706) < 0.62)
        return np.where(f[:, None], np.array([0.33, 0.028, 0.018]), c)
    pared = T.Material(pared, brillo=0.05)
    for k in range(6):
        y = H - F[k]; techo = y + 200
        # muros a los lados del pozo, con sus pilares
        for a, b in ((-40, POZO[0]), (POZO[1], W + 40)): caja(objs, a, b, y, techo, ZF - 8, ZF, pared)
        for x in (POZO[0] - 8, POZO[1]): caja(objs, x, x + 8, y, techo, ZF, ZF + 12, canto)
        # la losa, con el hueco y sus bordes rotos
        if k == 0: caja(objs, -40, W + 40, -30, y, -120, 40, piso)
        else:
            h0, h1 = esp(k - 1, *HUECO)
            for a, b, s in ((-40, h0, 1), (h1, W + 40, -1)):
                caja(objs, a, b, y - 24, y - 3, -120, 6, canto); caja(objs, a, b, y - 3, y, -120, 8, piso)
                rota(objs, h0 if s > 0 else h1, s, y - 24, y - 1, canto, hierro, 710 + (s if k % 2 else -s))
            for a, b in ((40, h0 - 4), (h1 + 4, 280)):                      # baranda, por detrás de SERA
                caja(objs, a, b, y + 27, y + 30, -53, -50, roja); caja(objs, a, b, y + 14, y + 15.4, -52.5, -51, roja)
                for x in range(int(a), int(b) + 1, 16): caja(objs, x, x + 2, y, y + 28, -53, -51, roja)
        if k < 5:
            # los descansos que quedan, con el arranque del tramo que se cayó
            for (a, b, h), s in ((BAJO, -1), (ALTO, 1)):
                a, b = esp(k, a, b); q = y + h; s = s if k % 2 == 0 else -s
                caja(objs, a, b, q - 8, q - 2, -46, 4, canto); caja(objs, a, b, q - 2, q, -46, 6, piso); caja(objs, a, b, q - 7, q - 2.5, 4, 6, raya)
                x0 = a if s < 0 else b
                for i in range(3): caja(objs, x0 + s * i * 8, x0 + s * (i + 1) * 8, q - 10 - i * 7, q - 3 - i * 7, -44, -20, canto)
                for i in range(2): caja(objs, x0 + s * (24 + i * 5), x0 + s * (30 + i * 5), q - 24 - i * 6, q - 22.4 - i * 6, -34 + i * 6, -32 + i * 6, hierro)
                for x in (a + 3, b - 5): caja(objs, x, x + 2, q, q + 26, -48, -46, roja)
                caja(objs, a + 3, b - 3, q + 24, q + 27, -48.5, -45.5, roja)
                if h == ALTO[2]:                                            # este cuelga de sus varillas
                    for x in (a + 8, b - 10): caja(objs, x, x + 1.6, q, techo, -40, -38.4, hierro)
                else: xx = b if k % 2 == 0 else a; caja(objs, min(xx, xx + (32 if k % 2 == 0 else -32)), max(xx, xx + (32 if k % 2 == 0 else -32)), q - 8, q, ZF, ZF + 16, canto)
        # tubería contra incendios: baja derecha por los seis pisos
        for x, r, m in ((52, 3.4, roja), (W - 52, 3.4, roja), (44, 1.6, marco)): objs.append(T.Cilindro(x, ZF + 5, r, y, techo, m))
        for x in (52, W - 52): caja(objs, x - 5, x + 5, y + 118, y + 122, ZF, ZF + 10, marco)
        # la lámpara roja en su jaula, y un tubo que todavía prende cada dos pisos
        for der in (0, 1):
            x = 28 if not der else W - 28
            abre = (k, der) in PUERTAS
            yy = y + (106 if abre else 92)
            caja(objs, x - 9, x + 9, yy - 3, yy + 9, ZF, ZF + 3, marco); caja(objs, x - 6, x + 6, yy, yy + 6, ZF + 3, ZF + 8, M.emisor(ROJO, 1.0))
            for q in (-3, 2): caja(objs, x + q, x + q + 1, yy - 1, yy + 7, ZF + 8, ZF + 9, marco)
            luces.append(T.Luz(ROJO * 0.30, pos=(x, yy, -26), radio=46, sombra=False, corte=150))
            if not abre: continue
            # la puerta: vano de 2,5 m, su marco de seguridad y el letrero verde
            a, b = (-40, 34) if not der else (W - 34, W + 40)
            caja(objs, a, b, y, y + 80, ZF, ZF + 0.8, negro); c = b if not der else a
            caja(objs, c - 4, c + 4, y, y + 84, ZF, ZF + 12, raya if PUERTAS[k, der] else marco); caja(objs, a, b, y + 80, y + 86, ZF, ZF + 12, raya if PUERTAS[k, der] else marco)
            if not der: caja(objs, -40, 16, y + 80, techo, ZF, 6, canto)
            else: caja(objs, W - 16, W + 40, y + 80, techo, ZF, 6, canto)
            if PUERTAS[k, der]:                                             # cerrada: hoja de acero con barra
                caja(objs, a if not der else a + 4, b - 4 if not der else b, y, y + 80, ZF + 1, ZF + 5, acero)
                for q in (y + 6, y + 44): caja(objs, W - 27, W - 4, q, q + 30, ZF + 5, ZF + 5.6, marco); caja(objs, W - 25, W - 6, q + 2, q + 28, ZF + 5.6, ZF + 6, acero)
                caja(objs, W - 30, W, y + 38, y + 42, ZF + 5, ZF + 9, roja)
        for der in (0, 1):
            if (k, der) not in PUERTAS: caja(objs, *((-40, 16) if not der else (W - 16, W + 40)), y, techo, ZF, 6, canto)
        # el número del piso, pintado grande en el muro de la izquierda
        n = "PB" if k == 0 else str(k)
        letrero(objs, n, 36 if k else 32, y + 140, ZF, (0.75, 0.70, 0.62), fondo=(0.05, 0.05, 0.05), k=1)
        caja(objs, W - 40, W - 16, y + 136, y + 152, ZF, ZF + 3, M.metal((0.26, 0.28, 0.28), panel=999, seed=711, brillo=0.8))
        # luz blanca del pozo, floja
        luces.append(T.Luz((0.55, 0.52, 0.50), pos=(160, techo - 16, 40), radio=80, corte=210))
    # planta baja: el tramo caído, en pedazos
    rng = np.random.default_rng(712)
    for i in range(6): caja(objs, 120 + i * 12, 134 + i * 12, 24, 24 + (6, 13, 18, 14, 9, 5)[i], -52, -30, canto)
    for _ in range(20):
        x = rng.uniform(84, 236); w = rng.uniform(2, 8); z = rng.uniform(-50, -14); caja(objs, x, x + w, 24, 24 + rng.uniform(1.5, 5), z, z + rng.uniform(3, 8), canto)
    for x in (128, 171): caja(objs, x, x + 1.6, 24, 52, -36, -34.4, hierro)
    # la tapa del pozo
    caja(objs, -40, W + 40, H - 24, H + 40, -120, 6, canto)
    ls = [T.Luz((0.34, 0.33, 0.34), dir=(0.0, -0.52, -0.85))]
    return T.Escena(objs, ls + luces, ambiente=(0.046, 0.044, 0.048), ao=(6, 24), ao_fija=True)


def _franja(q):
    y, h, ss = q
    o, d = T.frontal(W, h, 0, H - y - h, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, W, h, ss, alfa=True)
    return T.tono(im, 1.4, contraste=0.55, sat=1.15), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(y, n, ss) for y in range(0, H, n)], chunksize=1)
    return [np.concatenate([q[i] for q in r], 0) for i in (0, 1)]


# --- el fondo: el otro lado del pozo; dos tramos en espejo que se repiten cada 256 px de alto ---
FAROL = (24, 72)                                # fila y columna de la lámpara roja lejana (tiles de 16x16)
PULSO = (.15, .3, .6, 1, 1, .6, .3, .15)


def capas():
    objs = []
    con = M.concreto((0.25, 0.25, 0.28), seed=720, grietas=False)
    fondo = per(M.concreto((0.17, 0.17, 0.20), seed=721), 200)
    caja(objs, -200, 700, -100, 600, -140, -130, fondo)
    m = M.metal((0.20, 0.20, 0.23), 999, seed=722, brillo=0.5)
    # medidas a 1,6: el tramo sube de izquierda a derecha en 128 px de pantalla; 320 px de ancho = 512
    k = 1.6; hh = 128 * k
    for r in (-1, 0, 1):
        y = r * hh * 2
        for s in (0, 1):                         # ida y vuelta
            q = y + s * hh; X = (lambda x: x) if not s else (lambda x: 512 - x)
            caja(objs, X(-60), X(150), q - 12, q, -120, -40, con); caja(objs, X(362), X(600), q + hh - 12, q + hh, -120, -40, con)
            for i in range(20):
                h = q + (i + 1) * hh / 20; x = 150 + i * 10.6
                caja(objs, X(x), X(x + 10.8), h - 24, h, -90, -44, con)
                if i % 3 == 0: caja(objs, X(x + 3), X(x + 6), h, h + 38, -46, -43, m)
                caja(objs, X(x), X(x + 10.8), h + 36, h + 42, -47, -42, m)
            for i in range(-60, 150, 30): caja(objs, X(i), X(i + 3), q, q + 38, -46, -43, m)
            caja(objs, X(-60), X(150), q + 36, q + 42, -47, -42, m)
    luz = [T.Luz((0.55, 0.55, 0.66), dir=(0.30, -0.6, -0.72))]
    f, c = FAROL
    for r in (-1, 0, 1):
        for s in (0, 1):
            x = (c + 8) * k; x = x if not s else 512 - x
            luz.append(T.Luz((0.45, 0.10, 0.12), pos=(x, r * 2 * hh + s * hh + (128 - f - 8) * k, -60), radio=90, sombra=False, corte=230))
    im = vista(T.Escena(objs, luz, ambiente=(0.05, 0.05, 0.075), ao=(6, 30), ao_fija=True), 320, 256, 0, 0, k, k, inclina=0.0, ss=2)
    im = T.tono(im, 0.75, contraste=0.35, sat=0.6)
    lum = im.mean(-1, keepdims=True); im = lum * np.array([0.82, 0.68, 1.06])      # noche violeta, como en el resto del centro comercial
    y, x = np.mgrid[0:16, 0:16] - 7.5; d = np.hypot(x, y)
    pulso = []
    for q in PULSO:                              # el foco que late en su jaula
        t = np.full((16, 16, 3), 0.115); t[0] = t[:, 0] = 0.30; t[-1] = t[:, -1] = 0.02; hal = np.exp(-(d / 5.5) ** 2) * q
        t = t * (1 - hal[..., None] * 0.6) + hal[..., None] * np.array([0.85, 0.07, 0.05]); t[d < 3] = np.array([1.0, 0.25, 0.12]) * (0.35 + 0.65 * q); pulso.append(t)
    b = np.zeros((256, 512, 3)); b[:, :320] = im; b[:, 320:] = im[:, :192]
    return [np.clip(b, 0, 1), np.clip(np.array(pulso), 0, 1)]


# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "222", "333", "444", "555", "211", "311", "422", "300", "500", "610", "321", "432", "740")
# la segunda, del pozo: la noche violeta de las demás salas, sin sus turquesas, y el rojo de la lámpara lejana
PAL_POZO = ("000", "111", "112", "212", "213", "223", "323", "324", "334", "445", "556", "777", "200", "400", "610")


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    import atrio
    h = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__): h.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_escalera_{h.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    if not os.path.exists(ruta): np.savez(ruta, *trazar(), *capas())
    z = np.load(ruta); im, al, fondo, pulso = (z[n] for n in z.files)
    s = Sala("ESCALERA", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, PAL_POZO)]
    s.bandas, s.vfactor = [(0, 256, 0, 0)], 128  # no hay desplazamiento a lo ancho; el pozo sube a la mitad
    s.anim, s.anim_cada = [(pulso, [((128 + FAROL[0]) // 8, FAROL[1] // 8)])], atrio.CADA
    s.fondo_max = 200
    s.img, s.al = im, al
    s.kit_max = 700
    s.nitido = [(16, 72, F[k] - 160, F[k] - 128) for k in range(6)]
    s.fija = np.zeros((H // 8, W // 8), int)
    s.fija_fondo = np.ones((32, 64), int)
    s.humo = dict(zonas=((500, 3), (900, 1), (H + 1, 2)), y0=26, y1=78, bocas=[(160, y - 100) for y in F[1:]], alta=1)
    s.sombra = np.zeros((H // 8, W // 8), bool)
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, F[0], H); pon(0, 16, 0, H); pon(W - 16, W, 0, H)
    for k in range(6):
        if k: pon(0, W, F[k], F[k] + 24); pon(*esp(k - 1, *HUECO), F[k], F[k] + 24, 0)
        if k < 5:
            for a, b, q in (BAJO, ALTO): pon(*esp(k, a, b), F[k] - q, F[k] - q + 8)
    def lado(k, der):
        a = W - 16 if der else 0; pon(a, a + 16, F[k] - 80, F[k], 0)
        return dict(lado="der" if der else "izq", r0=F[k] // 8 - 10, r1=F[k] // 8 - 1, c0=a // 8, c1=a // 8 + 1)
    s.puertas = [lado(2, 0), lado(0, 0), lado(5, 1), lado(3, 1), lado(2, 1), lado(0, 1)]
    s.como = "escalera"
    s.inicio = (40, F[2])
    s.lugares = [("FERRETERIA", 40, F[2]), ("PLANTA BAJA", 40, F[0]), ("PISO 4", 40, F[4]), ("AZOTEA", 40, F[5])]
    # sin enemigos frente a las puertas: la vaina en el piso 1 y los roedores en los tramos anchos
    # del 1 y el 4 (en un descanso colgado taparían la subida); el rastreador, en el pozo del 3 al 4
    s.cosas = [("COSA_VAINA", 0, 296, F[1] - 104), ("COSA_ROEDOR", 0, 256, F[1]), ("COSA_ROEDOR", 0, 60, F[4]), ("COSA_RASTREADOR", 0, 160, F[4] + 70)]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 escalera.py salida.png
    from PIL import Image
    i, a = trazar(1); b = np.tile(capas()[0], (6, 1, 1))[:H, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:448], v[448:896], v[896:]], 1)).resize((1920, 896), 0).save(sys.argv[1])
