"""El atrio que se ve detrás de la primera sala, separado en capas para el plano B.

Son las mismas tiendas, balcones y jardineras del atrio de la zona 1 (tools/realista/zona_comercial.py), trazadas de
frente y cada una por su lado. La Genesis solo tiene un plano para el fondo: cada capa ocupa sus propias filas y el
motor (src/fondo.c) mueve cada franja a su velocidad. Lo lejano va despacio, lo cercano rápido, el piso por líneas de
4 px, y las nubes de humo pasan solas aunque SERA esté quieta. Los letreros con falla son tiles animados."""
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import materiales as M          # noqa: E402
import ruido                    # noqa: E402
import trazador as T            # noqa: E402
import zona_comercial as ZC     # noqa: E402

LOCAL, PISO_ALTO = 168, 140             # medidas de las tiendas de la zona 1
EX, EY = LOCAL / 64, PISO_ALTO / 56     # cada local mide 64 px y cada piso 56 px en la pantalla

# (fila de arriba, de abajo, velocidad en 1/256 de la cámara, deriva propia)
BANDAS = [(0, 24, 10, 34), (24, 40, 16, 20), (40, 56, 40, 0), (56, 96, 56, 0), (96, 112, 76, 0), (112, 152, 56, 0),
          (152, 168, 104, 0)] + [(168 + 4 * k, 172 + 4 * k, 72 + 14 * k, 0) for k in range(6)] + [(192, 256, 156, 0)]
CADA = 6                                # cuadros de juego por cuadro de letrero


def vista(esc, w, h, x0, y0, ex=1.0, ey=1.0, inclina=0.12, ss=3):
    o, d = T.frontal(w, h, 0, 0, ss, inclina=inclina)
    alza = inclina * 2000.0
    o[:, 0] = x0 + o[:, 0] * ex
    o[:, 1] = (o[:, 1] - alza) * ey + y0 + alza
    return T.render(esc, o, d, w, h, ss)


def _tiendas():
    """Doce locales de frente, 64x56 cada uno; abajo, 40 filas de local, y arriba queda su dintel con el letrero."""
    objs, luces = [], []
    ZC._tiendas(objs, luces, 0, PISO_ALTO, 0, LOCAL * 12, 0, np.random.default_rng(7))
    for L in luces: L.corte = 260
    luces.append(T.Luz((0.22, 0.27, 0.42), dir=(0.2, -0.6, -0.8)))
    esc = T.Escena(objs, luces, ambiente=ZC.AMB, ao=(2, 30), ao_fija=True)
    return T.tono(vista(esc, 64 * 12, 56, 0, 0, EX, EY, inclina=0.0), 0.55, contraste=0.5, sat=1.25)


def _balcon():
    """La losa del piso de arriba con el barandal de vidrio, 128x16."""
    objs = []
    objs.append(T.Caja((-900, 0, -40), (900, 14, 0), M.concreto((0.36, 0.34, 0.33), seed=31, grietas=False)))
    objs.append(T.Caja((-900, 14, -4), (900, 34, -2), M.liso((0.05, 0.08, 0.1), brillo=0.8)))
    objs.append(T.Caja((-900, 34, -6), (900, 38, 0), M.metal((0.7, 0.7, 0.72), panel=999, brillo=1.2)))
    for x in range(-900, 900, 80): objs.append(T.Caja((x - 2, 0, -2), (x + 2, 36, 1), M.metal((0.3, 0.3, 0.33), 999)))
    luces = [T.Luz((0.5, 0.52, 0.75), dir=(0.3, -0.7, -0.6))]
    esc = T.Escena(objs, luces, ambiente=(0.06, 0.06, 0.1), ao_fija=True)
    return T.tono(vista(esc, 32, 16, 0, 0, 2.5, 2.5, inclina=0.0), 0.9, contraste=0.5, sat=1.1)


def _cielo():
    """La noche por el techo roto: humo iluminado por la nave. 128x40, se repite sin costura."""
    y, x = np.mgrid[0:40, 0:128].astype(float)
    n = lambda s: ruido.fbm(x / 22 + s, y / 9, 4, 11)
    k = x / 128
    humo = (n(0) * (1 - k) + ruido.fbm((x - 128) / 22, y / 9, 4, 11) * k - 0.40).clip(0, 1) * 2.6
    c = np.array([0.05, 0.06, 0.15]) + (y / 40)[..., None] * np.array([0.10, 0.05, 0.14])
    return np.clip(c + humo[..., None] * np.array([0.30, 0.22, 0.38]), 0, 1)


def _borde():
    """El borde del techo caído: vigas y losa rota contra el cielo. 128x16."""
    y, x = np.mgrid[0:16, 0:128].astype(float)
    alto = 4 + 7 * ruido.valor(np.floor(x / 5) % 25.6, np.zeros_like(x), 5)
    losa = y >= alto
    c = np.broadcast_to(np.array([0.15, 0.11, 0.29]), y.shape + (3,)).copy()
    gris = 0.16 + 0.10 * ruido.fbm(x / 6, y / 4, 3, 41)
    canto = losa & (y < alto + 1.5)
    c = np.where(losa[..., None], gris[..., None] * np.array([1.0, 0.98, 1.08]), c)
    c = np.where(canto[..., None], np.array([0.42, 0.42, 0.55]), c)
    varilla = ((x % 32) < 1.5) & ~losa & (y > 1)
    return np.where(varilla[..., None], np.array([0.10, 0.09, 0.14]), c)


def _cerca():
    """Jardineras, bancas y la escalera eléctrica del piso del atrio, casi a contraluz. 128x16."""
    objs = [T.Caja((-900, -10, -300), (900, 0, 60), M.marmol((0.42, 0.4, 0.38), (0.15, 0.15, 0.17), losa=80, seed=3)),
            T.Caja((-900, 0, -300), (900, 80, -290), M.liso((0.05, 0.05, 0.075)))]
    jard = M.concreto((0.32, 0.31, 0.3), seed=51, grietas=False)
    objs.append(T.Caja((20, 0, -40), (110, 18, 0), jard))
    for i, x in enumerate(range(26, 106, 9)):
        objs.append(T.Caja((x, 18, -26), (x + 8, 24 + (i * 7) % 11, -14), M.liso((0.12, 0.3, 0.16))))
    esc = M.metal((0.45, 0.45, 0.48), panel=999, brillo=0.8)
    for i in range(10): objs.append(T.Caja((160 + i * 9, 0, -60), (172 + i * 9, 3 + i * 4, -20), esc))
    luces = [T.Luz((0.55, 0.45, 0.7), dir=(0.3, -0.7, -0.6)), T.Luz((1.2, 0.5, 0.8), pos=(280, 40, 30), radio=60, corte=160)]
    e = T.Escena(objs, luces, ambiente=(0.05, 0.05, 0.08), ao=(3, 24), ao_fija=True)
    return T.tono(vista(e, 128, 16, 0, -2, 2.5, 2.5), 0.7, contraste=0.5, sat=1.15)


def _piso():
    """Piso pulido: losas de 64 px y el reflejo de los letreros. 64x24."""
    y, x = np.mgrid[0:24, 0:64].astype(float)
    veta = ruido.crestas((x % 64) / 14, y / 5, 3, 3)
    c = (0.20 + 0.012 * y)[..., None] * np.array([1.0, 0.92, 1.12]) + (veta ** 6 * 0.06)[..., None]
    refl = np.exp(-((x - 32) / 13) ** 2) * (1 - y / 30) * (0.75 + 0.25 * (y % 4 < 2))
    c = c + refl[..., None] * np.array([0.30, 0.10, 0.24])
    junta = (y % 8 < 1) | (x < 1)
    return np.clip(np.where(junta[..., None], c * 0.6, c), 0, 1)


ELEGIDOS = (9, 3, 1, 5)                   # maniquíes con luz rosa, vidrio roto azul, estantes, y uno cerrado
ORDEN = ((0, 3, 1, 3, 2, 1, 3, 1), (3, 2, 3, 1, 0, 3, 1, 3))      # cuál va en cada lugar, por piso
FALLA = {0: (1, 1, .2, 1, .1, .5, 1, 1), 1: (1, .3, 1, 1, 1, .15, .15, .8)}      # letreros que parpadean


def capas():
    """-> (imagen 512x256, cuadros de los letreros (2, 8, 8, 64, 3))."""
    t = _tiendas() * 0.72
    loc = [t[3:43, k * 64:(k + 1) * 64] for k in ELEGIDOS]
    b = np.zeros((256, 512, 3))
    rep = lambda im: np.concatenate([im] * (512 // im.shape[1]), 1)
    b[0:40] = rep(_cielo()); b[40:56] = rep(_borde())
    for fila, orden in ((56, ORDEN[0]), (112, ORDEN[1])):
        b[fila:fila + 40] = np.concatenate([loc[k] for k in orden], 1)
    b[96:112] = rep(_balcon()); b[152:168] = rep(_cerca()); b[168:192] = rep(_piso())
    b[192:] = b[184:192].mean((0, 1))
    cuadros = []
    for k, luz in FALLA.items():
        le = loc[k][:8]
        neon = np.clip((le.max(-1, keepdims=True) - 0.30) * 6, 0, 1)            # solo el tubo se apaga
        cuadros.append([le * (1 - neon * (1 - q) * 0.8) for q in luz])
    return b, np.array(cuadros)


def animados(cuadros):
    """Para el exportador: (cuadros (n, 8, 64, 3), lugares (fila, columna) en tiles)."""
    return [(cuadros[i], [(fila // 8, c * 8) for fila, orden in ((56, ORDEN[0]), (112, ORDEN[1]))
                          for c, q in enumerate(orden) if q == k]) for i, k in enumerate(FALLA)]


if __name__ == "__main__":
    from PIL import Image
    b = capas()[0]
    Image.fromarray((b * 255).astype(np.uint8)[:200]).resize((1536, 600), 0).save(sys.argv[1])
