"""El atrio colapsado en largo (sala 6): 2x5 pantallas a la escala de SERA, 32 px = 1 m. Es la columna del centro comercial.

Cinco pisos de 7 m con una galería a cada lado y el pozo en medio. Por fila de pantalla, de abajo arriba:
  4  planta baja: piso de ventas (izquierda), pasillo de vitrinas (derecha) y la rampa al sótano (piso, pide la luz)
  3  electrónica (izquierda) y patio de comidas (derecha)
  2  juguetes (izquierda) y patio de comidas, arriba (derecha)
  1  galería alta: se ve desde el 2, pero su cornisa está a 4,75 m y SERA salta 3,3: pide el doble salto
  0  bajo el tragaluz roto: la joyería, por el techo

Entre un piso y otro se sube con un escalón a 2,25 m y una losa colgada a 4,5 m en medio del pozo, que también sirve para
cruzar. Detrás del pozo se ven los pisos de enfrente (plano B), que se repiten cada 64 px y suben a la mitad de la velocidad."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import atrio                    # noqa: E402
import bodega as B              # noqa: E402
import materiales as M          # noqa: E402
import trazador as T            # noqa: E402
import ventas as V              # noqa: E402
from bodega import CIAN, ZF, maniqui, per      # noqa: E402
from ventas import ROSA, _letras, _texto       # noqa: E402

W, H = 640, 1120
ALTO = 224                                      # de piso a piso
GAL = 192                                       # ancho de cada galería
F = [H - 24 - ALTO * k for k in range(5)]       # y (px de la sala) del piso k; k = 0 es la planta baja
LOSA = (280, 360)                               # la losa colgada, en x
CORNISA = 152                                   # alto de la cornisa del doble salto sobre el piso 2 (SERA salta 107)
ESCALON = {1: (384, 432), 3: (208, 256)}        # a 72 px del piso
CAIDA = ((192, 224, 32), (224, 272, 64))        # el tramo de escalera eléctrica caído en la planta baja: x0, x1, alto
RAMPA = (480, 544)                              # la compuerta del sótano
JOYA = (288, 352)                               # el hueco del techo
AMARILLO = (0.85, 0.62, 0.08)
LETREROS = {(0, 0): "MODA", (0, 1): "VITRINAS", (1, 0): "ELECTRONICA", (1, 1): "COMIDAS", (2, 0): "JUGUETES", (2, 1): "COMIDAS"}
NEON = {"MODA": ROSA, "VITRINAS": (1.3, 0.9, 0.4), "ELECTRONICA": (0.35, 0.95, 1.5), "COMIDAS": (1.5, 0.55, 0.2), "JUGUETES": (1.4, 1.0, 0.3)}


class Lado:
    """Una galería: x se cuenta desde la pared de la calle hacia el pozo, así las dos son iguales, en espejo."""
    def __init__(self, objs, der): self.o, self.der = objs, der

    def x(self, a, b): return (W - b, W - a) if self.der else (a, b)

    def caja(self, a, b, y0, y1, z0, z1, mat):
        a, b = self.x(a, b); self.o.append(T.Caja((a, y0, z0), (b, y1, z1), mat))

    def cil(self, a, z, r, y0, y1, mat): self.o.append(T.Cilindro(W - a if self.der else a, z, r, y0, y1, mat))


def letrero(objs, texto, xc, y, z, color, fondo=(0.05, 0.04, 0.055), k=1):
    """Un cartel con letras de neón, centrado en xc; ocupa tiles enteros."""
    m = _letras(texto); n = len(texto) * 8 * k; a = int(xc - n / 2) // 8 * 8
    objs.append(T.Caja((a - 4, y - 4 * k, z), (a + n + 4, y + 12 * k, z + 3), M.liso(fondo, brillo=0.3)))
    y1 = y + 8 * k                               # la cámara mira un poco desde arriba: lo del fondo sube
    objs.append(T.Caja((a, y - 0.5, z + 3), (a + n, y1, z + 3.4), M.emisor(color, 0.95, lambda u, v: _texto(m, u - a, y1 - v, k))))


def rota(objs, x, s, y0, y1, canto, hierro, seed):
    """La punta quebrada de una losa en x; s = 1: hacia la derecha."""
    rng = np.random.default_rng(seed)
    for k in range(7):
        w, y, z = int(rng.integers(2, 11)), y0 + int(rng.integers(0, y1 - y0 - 7)), -52 + k * 8
        a, b = sorted((x, x + s * w)); objs.append(T.Caja((a, y, z), (b, y + int(rng.integers(3, 7)), z + 8), canto))
    for y, w in ((y0 + 4, 13), (y0 + 10, 19), (y0 + 15, 9)):
        a, b = sorted((x, x + s * w)); objs.append(T.Caja((a, y, -5), (b, y + 1.3, -3.7), hierro))
        a, b = sorted((x + s * w, x + s * (w - 1.3))); objs.append(T.Caja((a, y - 7, -5), (b, y + 1, -3.7), hierro))


def escena():
    objs, luces = [], []
    negro = M.liso((0.02, 0.02, 0.028))
    marmol = per(M.marmol((0.42, 0.38, 0.34), (0.16, 0.14, 0.12), losa=32, seed=102, reflejo=0.0), 64)
    canto = per(M.yeso((0.37, 0.33, 0.30), 0.22, seed=31), 32, 32)
    yeso = M.liso((0.33, 0.29, 0.26))
    liso = M.yeso((0.35, 0.29, 0.25), 0.10, seed=241)      # paneles de 32 px con su junta
    muro = per(T.Material(lambda p, n, u, v: np.where(((u < 1.2) | (v < 1.2))[:, None], np.array([0.15, 0.12, 0.10]), liso.color(p, n, u, v)), brillo=0.05), 32, 32)
    fach = per(M.metal((0.30, 0.10, 0.10), panel=32, seed=113, brillo=0.5), 32)
    marco = M.metal((0.22, 0.22, 0.25), panel=999, seed=104, brillo=1.0)
    cromo = M.metal((0.55, 0.56, 0.62), panel=999, seed=117, brillo=1.4)
    hierro = M.metal((0.34, 0.20, 0.13), 999, seed=211, brillo=0.5)
    car = M.liso((0.72, 0.64, 0.52), brillo=0.45)
    raya = T.Material(lambda p, n, u, v: np.where((((u + v) % 16) < 8)[:, None], np.array(AMARILLO), np.array([0.05, 0.05, 0.055])), brillo=0.2)
    corta = per(M.metal((0.30, 0.31, 0.35), panel=999, seed=123, brillo=0.7), 32)
    persiana = T.Material(lambda p, n, u, v: corta.color(p, n, u, v) * np.where((v % 8) < 1.6, 0.35, np.where((v % 8) < 3, 1.25, 1.0))[:, None], brillo=0.3)
    for k in range(5):
        y = H - F[k]                             # el piso, contado desde abajo
        for der in (0, 1):
            L = Lado(objs, der)
            txt = LETREROS.get((k, der))
            # losa del piso: canto con su línea de luz, y rota hacia el pozo (la planta baja es entera)
            if k:
                L.caja(-20, GAL, y - 24, y - 3, -120, 6, canto); L.caja(-20, GAL, y - 3, y, -120, 8, marmol)
                L.caja(0, GAL - 16, y - 13, y - 11, 6, 6.6, M.emisor((0.55, 0.42, 0.85), 0.5))
                rota(objs, W - GAL if der else GAL, -1 if der else 1, y - 24, y - 1, canto, hierro, 250 + der)
            techo = y + ALTO - 24
            # la pared del fondo, su zócalo y la viga donde van los letreros
            L.caja(-20, GAL - 14, y, techo, ZF - 6, ZF, muro)
            L.caja(-20, GAL - 14, y + 88, y + 112, ZF, ZF + 6, fach)
            L.caja(-20, GAL - 14, y, y + 6, ZF, ZF + 3, negro)
            L.caja(-20, GAL, techo - 5, techo, ZF, 4, yeso)
            # columna y baranda al borde del pozo
            L.cil(GAL - 22, -44, 8, y, techo, cromo); L.cil(GAL - 22, -44, 11, y, y + 10, marco)
            if k:
                for a in range(56, 186, 16): L.caja(a, a + 1.6, y, y + 28, -52, -50.4, marco)
                L.caja(54, 188, y + 28, y + 31, -53, -49, cromo)
            # el local de la vitrina: abierto con maniquíes en los pisos con puerta, cerrado arriba
            a, b = 64, 152
            if txt:
                L.caja(a, b, y + 6, y + 80, ZF, ZF + 0.6, M.liso((0.10, 0.075, 0.12)))
                for q in (a - 3, a + 28, a + 58, b): L.caja(q, q + 2.4, y + 4, y + 82, ZF, ZF + 5, marco)
                L.caja(a - 3, b + 3, y + 80, y + 84, ZF, ZF + 7, marco)
                L.caja(a, b, y + 77, y + 80, ZF + 1, ZF + 4, M.emisor(NEON[txt], 0.55))
                for q, tela in ((80, None), (110, V.TELAS[0]), (138, V.TELAS[1])):
                    x = W - q if der else q
                    maniqui(objs, x, ZF + 14, y, car)
                    if tela: objs.append(T.Cilindro(x, ZF + 14, 5.8, y + 20, y + 46, M.liso(tela, brillo=0.08)))
            else:
                L.caja(a, b, y + 6, y + 82, ZF, ZF + 3, persiana); L.caja(a - 3, b + 3, y + 80, y + 86, ZF, ZF + 8, marco)
                for q in (a - 3, b): L.caja(q, q + 3, y, y + 84, ZF, ZF + 6, marco)
                if k == 1 or der == (k == 4):    # persianas forzadas: detrás, el local a oscuras
                    L.caja(a + 24, b - 16, y + 6, y + 38, ZF + 3, ZF + 3.6, negro); L.caja(a + 22, b - 14, y + 36, y + 40, ZF + 3, ZF + 7, corta)
            # la puerta: un vano de 2,5 m con su marco; sin puerta, el muro sigue
            if txt:
                L.caja(-20, 40, y, y + 80, ZF, ZF + 0.8, negro)
                L.caja(38, 44, y, y + 84, ZF, 4, fach); L.caja(-20, 44, y + 80, y + 88, ZF, 6, fach)
                L.caja(0, 40, y + 81, y + 84, 6, 6.6, M.emisor(NEON[txt], 0.9))
                L.caja(-20, 16, y + 88, techo, ZF, 8, canto)
                xc = 108; letrero(objs, txt, W - xc if der else xc, y + 96, ZF + 6, NEON[txt])
            else: L.caja(-20, 16, y, techo, ZF, 8, canto)
            # luz del techo, igual en todos los pisos
            L.caja(76, 116, techo - 6, techo - 5, -40, 0, M.emisor((1.0, 0.92, 0.84), 0.6 if txt else 0.08))
            if txt:
                x = W - 96 if der else 96
                luces.append(T.Luz((0.80, 0.64, 0.62), pos=(x, y + 122, 44), radio=90, corte=180))
                luces.append(T.Luz(np.array(NEON[txt]) * 0.35, pos=(x, y + 60, -30), radio=34, sombra=False, corte=80))
    # planta baja: piso, compuerta de la rampa, y el tramo de escalera eléctrica que se cayó
    r0, r1 = RAMPA
    objs.append(T.Caja((-20, -20, -120), (r0, 24, 40), marmol)); objs.append(T.Caja((r1, -20, -120), (W + 20, 24, 40), marmol))
    objs.append(T.Caja((r0, -20, -120), (r1, 24, -40), marmol))
    objs.append(T.Caja((r0, -20, -40), (r1, 22, 38), per(M.metal((0.26, 0.27, 0.30), panel=16, seed=224, brillo=0.9), 32)))
    for a, b in ((r0, r0 + 5), (r1 - 5, r1)): objs.append(T.Caja((a, -20, -40), (b, 24, 40), raya))
    objs.append(T.Caja((r0, 20, -44), (r1, 24, -38), raya))
    grada = M.metal((0.42, 0.43, 0.48), panel=8, seed=261, brillo=1.0)
    for i, (a, b, h) in enumerate(CAIDA):
        objs.append(T.Caja((a, 24, -40), (b, 24 + h - 3, 2), M.metal((0.17, 0.17, 0.18), panel=16, seed=262, brillo=0.6)))
        objs.append(T.Caja((a, 24 + h - 3, -42), (b, 24 + h, 4), grada))
        objs.append(T.Caja((a, 24 + h - 7, 2), (b, 24 + h - 5, 2.6), M.liso(AMARILLO, brillo=0.2)))
    for i in range(15):                          # los peldaños, con su pasamanos negro, hasta donde se partió
        x, h = 184 + i * 8, 6 + i * 8
        objs.append(T.Caja((x, 24 + max(h - 12, 0), -58), (x + 8, 24 + h, -46), grada)); objs.append(T.Caja((x, 24 + h - 1.6, -58), (x + 8, 24 + h, -45), M.liso(AMARILLO, brillo=0.2)))
        objs.append(T.Caja((x, 24 + h + 18, -48), (x + 8, 24 + h + 26, -45), M.liso((0.05, 0.05, 0.06), brillo=0.5)))
        if i % 3 == 1: objs.append(T.Caja((x + 3, 24 + h, -48), (x + 5, 24 + h + 20, -46), marco))
    # planta baja: la jardinera seca y un maniquí caído
    objs.append(T.Caja((368, 24, -52), (440, 42, -20), per(M.concreto((0.33, 0.32, 0.33), seed=51, grietas=False), 32)))
    for i, x in enumerate(range(372, 436, 6)): objs.append(T.Caja((x, 42, -40 + i % 3 * 5), (x + 2 + i % 2, 47 + (i * 7) % 13, -36 + i % 3 * 5), M.liso(((0.17, 0.25, 0.12), (0.27, 0.21, 0.11))[i % 2])))
    rng = np.random.default_rng(263)
    for _ in range(22):                          # cascotes
        x, w = rng.uniform(280, 452), rng.integers(3, 10)
        objs.append(T.Caja((x, 24, -46 + rng.uniform(0, 34)), (x + w, 24 + int(rng.integers(2, 6)), -10 + rng.uniform(0, 12)), canto))
    # losas colgadas y escalones: cuelgan de sus varillas y cables
    def colgada(a, b, y, marca=False):
        objs.append(T.Caja((a, y - 8, -46), (b, y - 2, 4), canto)); objs.append(T.Caja((a, y - 2, -46), (b, y, 6), marmol))
        if marca: objs.append(T.Caja((a, y - 6, 4), (b, y - 1, 7), raya))
        for x in (a + 5, b - 7): objs.append(T.Caja((x, y, -40), (x + 1.6, y + 64, -38.4), M.liso((0.05, 0.05, 0.06))))
    for k in (0, 1, 3): colgada(*LOSA, H - F[k] + 144)
    for k, (a, b) in ESCALON.items(): colgada(a, b, H - F[k] + 72)
    colgada(*LOSA, H - F[2] + CORNISA, True); colgada(*LOSA, H - F[4] + 80)
    # el letrero del centro comercial, a medio caer, y el de la joyería que se ve desde el piso 2
    y = H - F[1] + 144
    objs.append(T.Caja((LOSA[0] - 8, y - 50, -44), (LOSA[1] + 8, y - 10, -40), M.metal((0.20, 0.17, 0.22), panel=999, seed=264, brillo=0.8)))
    letrero(objs, "CENTRO", 320, y - 28, -40, ROSA); letrero(objs, "COMERCIAL", 324, y - 44, -40, (0.45, 0.85, 1.4))
    y = H - F[2] + CORNISA
    letrero(objs, "JOYERIA", 324, y - 30, -40, (1.4, 1.05, 0.35))
    # el techo y el tragaluz
    objs.append(T.Caja((-20, H - 24, -120), (JOYA[0], H + 40, 8), canto)); objs.append(T.Caja((JOYA[1], H - 24, -120), (W + 20, H + 40, 8), canto))
    objs.append(T.Caja((JOYA[0], H - 24, -120), (JOYA[1], H + 40, -50), M.liso((0.07, 0.05, 0.03))))
    objs.append(T.Caja((JOYA[0] - 6, H - 26, 6), (JOYA[1] + 6, H - 23, 9), M.emisor((1.4, 1.05, 0.35), 0.7)))
    for x in range(GAL, W - GAL + 1, 64): objs.append(T.Caja((x - 1.5, H - 108, -58), (x + 1.5, H - 24, -55), marco))
    ls = [T.Luz((0.44, 0.40, 0.38), dir=(0.0, -0.52, -0.85))] + luces
    return T.Escena(objs, ls, ambiente=(0.06, 0.055, 0.058), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, ss = q
    o, d = T.frontal(w, H, x, 0, ss, inclina=B.SI.INCL)
    im, a = T.render(escena(), o, d, w, H, ss, alfa=True)
    return T.tono(im, 1.35, contraste=0.6, sat=1.2), a


def trazar(ss=2):
    n = 32
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, [(x, n, ss) for x in range(0, W, n)], chunksize=1)
    im, al = (np.concatenate([q[i] for q in r], 1) for i in (0, 1))
    # la noche por el tragaluz: donde no hay nada delante, en el pozo, encima de la galería más alta
    c = np.concatenate([atrio._cielo()[:, :64]] * 4, 1); g = np.s_[24:64, GAL:W - GAL]
    k = al[g][..., None]; im[g] = im[g] * k + c * (1 - k); al[g] = 1
    b = np.concatenate([atrio._borde()] * 2, 1)[::-1]; g = np.s_[64:80, GAL:W - GAL]
    losa = (b.max(-1) > 0.0) & ~(np.abs(b - np.array([0.15, 0.11, 0.29])).max(-1) < 1e-6)
    k = al[g][..., None]; im[g] = np.where(losa[..., None], im[g] * k + b * (1 - k), im[g]); al[g] = np.where(losa, 1, al[g])
    return im, al


def capas():
    """Los pisos de enfrente: cuatro de 64 px que llenan los 256 del plano B y se repiten al subir."""
    t = atrio._tiendas() * 0.62
    loc = [t[3:43, k * 64:(k + 1) * 64] for k in atrio.ELEGIDOS]
    b = np.zeros((256, 512, 3)); bal = np.concatenate([atrio._balcon()] * 16, 1) * 0.85
    for i, orden in enumerate(ORDEN):
        b[i * 64 + 8:i * 64 + 48] = np.concatenate([loc[k] for k in orden], 1); b[i * 64 + 48:i * 64 + 64] = bal
        b[i * 64:i * 64 + 8] = np.array([0.045, 0.04, 0.075])
    cuadros = []
    for k, luz in atrio.FALLA.items():
        le = loc[k][:8]; neon = np.clip((le.max(-1, keepdims=True) - 0.26) * 6, 0, 1)
        cuadros.append([le * (1 - neon * (1 - q) * 0.8) for q in luz])
    return b, np.array(cuadros)


ORDEN = atrio.ORDEN + ((1, 3, 0, 3, 3, 2, 3, 0), (3, 1, 3, 2, 3, 0, 1, 3))
# --- hasta aquí, lo que cambia el trazado (en_cache) ---
PAL = ("000", "111", "211", "222", "322", "432", "543", "655", "766", "300", "411", "640", "530", "525", "737")
BANDAS = [b for i in range(4) for b in ((i * 64, i * 64 + 48, 56, 0), (i * 64 + 48, i * 64 + 64, 76, 0))]


def sala():
    """La sala para tools/largo/exportar.py."""
    import hashlib
    from types import SimpleNamespace
    from salas import Sala
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"# --- hasta aqu")[0])
    for a in (T.__file__, M.__file__, atrio.__file__): k.update(open(a, "rb").read())
    ruta = os.path.join(arte.CACHE, f"largo_atriosala_{k.hexdigest()[:12]}.npz")
    os.makedirs(arte.CACHE, exist_ok=True)
    ss = int(os.environ.get("BORRADOR", 2))     # BORRADOR=1: menos muestras, para mirar
    if ss != 2: ruta = ruta.replace(".npz", f"_b{ss}.npz")
    if not os.path.exists(ruta): np.savez(ruta, *trazar(ss), *capas())
    z = np.load(ruta); im, al, fondo, letreros = (z[n] for n in z.files)
    s = Sala("ATRIO", SimpleNamespace(paleta=None), W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL, B.PAL_FRIA)]
    s.bandas, s.vfactor = BANDAS, 128
    s.anim_cada = atrio.CADA
    s.anim = [(letreros[i], [(f * 8 + 1, c * 8) for f, orden in enumerate(ORDEN) for c, q in enumerate(orden) if q == k]) for i, k in enumerate(atrio.FALLA)]
    s.fondo_max = 210
    s.img, s.al = im, al
    s.kit_max = 760                             # sin hitos: su lugar es para la sala
    s.nitido = []
    for (k, der), t in LETREROS.items():
        a, y = (456 if der else 56), F[k] - 128
        s.nitido.append((a, a + 128, y, y + 40))
    s.nitido += [(272, 368, F[1] - 144, F[1] - 88), (280, 368, F[2] - CORNISA - 8, F[2] - CORNISA + 48), (RAMPA[0] - 8, RAMPA[1] + 8, 1088, H)]
    # los muros, losas y pisos usan siempre la primera paleta: si cada tile eligiera, saldrían parches de otro tono
    s.fija = np.zeros((H // 8, W // 8), int)
    def libre(x0, x1, y0, y1, v=-1): s.fija[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = v
    for q in range(5):
        for a, b in ((160, 184), (56, 160)):    # las columnas y las persianas, siempre la segunda
            y0 = F[q] - (ALTO - 24 if a == 160 else 88)
            if a == 160 or q > 2: libre(a, b, y0, F[q], 1); libre(W - b, W - a, y0, F[q], 1)
    libre(64, 152, F[1] - 112, F[1] - 80); libre(272, 368, F[1] - 144, F[1] - 88)
    libre(RAMPA[0], RAMPA[1], F[0], H)
    libre(GAL, W - GAL, 24, 112, 1); libre(192, 448, F[0] - 128, F[0])
    s.humo = dict(zonas=((300, 3), (640, 1), (900, 2), (H + 1, 3)), y0=26, y1=78, bocas=[(320, 100), (240, 100), (400, 100)], alta=1)
    s.sombra = np.zeros((H // 8, W // 8), bool)
    # colisión
    def pon(x0, x1, y0, y1, v=1): s.solido(x0 / 16, y0 / 16, x1 / 16, y1 / 16, v)
    pon(0, W, 0, 24); pon(0, W, F[0], H); pon(0, 16, 0, H); pon(W - 16, W, 0, H)
    for k in range(1, 5): pon(0, GAL, F[k], F[k] + 24); pon(W - GAL, W, F[k], F[k] + 24)
    for a, b, h in CAIDA: pon(a, b, F[0] - h, F[0])
    for k in (0, 1, 3): pon(*LOSA, F[k] - 144, F[k] - 136)
    for k, (a, b) in ESCALON.items(): pon(a, b, F[k] - 72, F[k] - 64)
    pon(*LOSA, F[2] - CORNISA, F[2] - CORNISA + 8); pon(*LOSA, F[4] - 80, F[4] - 72)
    pon(*JOYA, 0, 24, 0); pon(*RAMPA, F[0], H, 0)
    def lado(k, der):
        a = W - 16 if der else 0; pon(a, a + 16, F[k] - 80, F[k], 0)
        return dict(lado="der" if der else "izq", r0=F[k] // 8 - 10, r1=F[k] // 8 - 1, c0=a // 8, c1=a // 8 + 1)
    s.puertas = [lado(0, 0), lado(1, 0), lado(2, 0), dict(lado="arr", r0=0, r1=2, c0=JOYA[0] // 8, c1=JOYA[1] // 8 - 1), lado(2, 1), lado(1, 1), lado(0, 1),
                 dict(lado="aba", r0=F[0] // 8, r1=H // 8 - 1, c0=RAMPA[0] // 8, c1=RAMPA[1] // 8 - 1)]
    s.como = "atrio"
    s.inicio = (60, F[0])
    # un rastreador ronda el pozo a la altura del piso 1 y otro a la del 2; un roedor en el letrero y otro en la cornisa
    s.cosas = [("COSA_RASTREADOR", 0, 320, F[1] - 32), ("COSA_RASTREADOR", 0, 320, F[2] - 58),
               ("COSA_ROEDOR", 0, 320, F[1] - 144), ("COSA_ROEDOR", 0, 320, F[2] - CORNISA)]
    s.lugares = [("PLANTA BAJA", 60, F[0]), ("PISO 1", 60, F[1]), ("PISO 2", 60, F[2]), ("ARRIBA", 60, F[4])]
    return s


if __name__ == "__main__":                      # borrador rápido: python3 atrio_sala.py salida.png
    from PIL import Image
    i, a = trazar(1); b, _ = capas()
    b = np.tile(b, (5, 2, 1))[:H, :W]
    v = (np.clip(np.where(a[..., None] > 0.5, i, b), 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:560], v[560:]], 1)).save(sys.argv[1])
