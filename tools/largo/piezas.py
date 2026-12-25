"""Las piezas de cada kit. Un tema (Tema) da los colores y la pared; la geometría de casi todo se comparte."""
import numpy as np
from taller import Pieza, espejo, rgb


class Tema:
    def __init__(self, **k): self.__dict__.update(k)


METRO = Tema(nombre="metro", pared="ceramica",
             cer=rgb(0.30, 0.40, 0.38), cer2=rgb(0.22, 0.32, 0.31), junta=rgb(0.08, 0.10, 0.10),
             franja=rgb(0.42, 0.10, 0.07), conc=rgb(0.24, 0.24, 0.25), conc2=rgb(0.16, 0.165, 0.18),
             metal=rgb(0.26, 0.29, 0.33), oxido=rgb(0.30, 0.13, 0.05), aviso=rgb(0.75, 0.48, 0.05),
             paleta=dict(comun=6, rampa=3), lampara=(0.75, 0.95, 0.90), amb=(0.26, 0.31, 0.34), sol=(0.72, 0.80, 0.82))
BOMBAS = Tema(nombre="bombas", pared="ladrillo",
              cer=rgb(0.36, 0.15, 0.09), cer2=rgb(0.27, 0.10, 0.065), junta=rgb(0.12, 0.095, 0.08),
              franja=rgb(0.30, 0.26, 0.10), conc=rgb(0.25, 0.22, 0.19), conc2=rgb(0.17, 0.145, 0.13),
              metal=rgb(0.17, 0.28, 0.25), oxido=rgb(0.34, 0.15, 0.05), aviso=rgb(0.75, 0.48, 0.05),
              paleta=dict(comun=5, croma=True, rampa=4), lampara=(1.0, 0.72, 0.36), amb=(0.33, 0.27, 0.24), sol=(0.82, 0.72, 0.62))


def _r(p, t, **k): return p.render(amb=t.amb, sol=t.sol, **k)


# ---- superficies que se repiten --------------------------------------------------------------------------------
def pared(t, estado="sana", seed=1):
    """64x64, se repite. estado: sana, o rota: solo los huecos donde faltan piezas, para pegar encima de la sana."""
    p = Pieza(64, 64, True, True, fondo=t.junta)
    rng = np.random.default_rng(seed)
    rota = None
    if estado == "rota":                                # más huecos en el centro del parche que en los bordes
        rota = p.ruido(17, 15, 3, 40 + seed) + 0.22 - 0.4 * np.hypot((p.x - 32) / 32, (p.y - 32) / 32)
    entera = np.zeros(p.z.shape, bool)
    if t.pared == "ceramica":
        for j in range(8):
            for i in range(8):
                v = rng.random()
                col = (t.cer if v < 0.72 else t.cer2) * (0.92 + 0.16 * rng.random())
                x, y = i * 8, j * 8
                if rota is not None and rota[(y + 4) * 3, (x + 4) * 3] > 0.56: continue
                p.rect(x + 0.5, y + 0.5, x + 7.6, y + 7.6, 2.2, col, bisel=1.1, brillo=0.35)
                entera |= (p.x >= x) & (p.x < x + 8) & (p.y >= y) & (p.y < y + 8)
    else:
        for j in range(8):
            for i in range(-1, 5):
                x, y = i * 16 + (j % 2) * 8, j * 8
                col = (t.cer if rng.random() < 0.7 else t.cer2) * (0.8 + 0.4 * rng.random())
                if i in (-1, 4): col = t.cer * 0.95
                if rota is not None and rota[(y + 4) * 3, int(x + 8) % 64 * 3] > 0.57: continue
                p.rect(x + 0.6, y + 0.6, x + 15.4, y + 7.4, 2.0, col, bisel=1.0)
                entera |= (p.x >= x) & (p.x < x + 16) & (p.y >= y) & (p.y < y + 8)
    if rota is not None:
        m = p.z < 0.2
        p.c = np.where((m & (p.ruido(6, 6, 3, 9) > 0.3))[..., None], t.conc * 0.95, p.c)
        p.z = np.where(m, p.ruido(4, 4, 3, 5) * 1.6, p.z)
    mugre = p.ruido(22, 30, 4, 3 + seed)
    chorreo = p.ruido(5, 60, 3, 11 + seed)
    p.tinte(1 - 0.5 * np.clip(mugre * 0.9 + chorreo * 0.7 - 0.55, 0, 1))
    if rota is not None: p.hueco(entera)
    img, al = _r(p, t)
    return img, np.where(al > 0.5, 1.0, 0.0)


def friso(t):
    """64x16: franja de color de la estación (o viga de la sala de bombas)."""
    p = Pieza(64, 16, True, False, fondo=t.franja * 0.8)
    for i in range(4): p.rect(i * 16 + 0.5, 2, i * 16 + 15.5, 14, 2.4, t.franja, bisel=1.2, brillo=0.5)
    p.rect(0, 0, 64, 2, 3.4, t.conc, bisel=0); p.rect(0, 14, 64, 16, 3.4, t.conc, bisel=0)
    p.tinte(1 - 0.45 * np.clip(p.ruido(14, 14, 3, 5) * 1.6 - 0.6, 0, 1))
    return _r(p, t)


def _concreto(p, t, seed=4, z=0.0):
    p.z = p.z + z + p.ruido(5, 5, 3, seed) * 1.2
    p.tinte(0.72 + 0.5 * p.ruido(20, 20, 4, seed + 1))
    g = p.ruido(34, 34, 3, seed + 2, "crestas") ** 12
    p.tinte(1 - 0.55 * g); p.z -= g * 2


def relleno(t):
    """64x64: concreto macizo, se repite. Va oscuro: es lo que no se pisa."""
    p = Pieza(64, 64, True, True, fondo=t.conc2 * 0.62)
    _concreto(p, t)
    for y in (0, 32): p.rect(0, y, 64, y + 1.2, -1.2, t.conc2 * 0.35, bisel=0)
    for x, y in ((8, 8), (40, 8), (24, 40), (56, 40)): p.disco(x, y, 1.7, -1.5, t.conc2 * 0.3)
    return _r(p, t)


def piso(t):
    """64x32: borde del andén (franja de aviso) y canto. La fila de abajo sigue con relleno."""
    p = Pieza(64, 32, True, False, fondo=t.conc2 * 0.62)
    _concreto(p, t, 4)
    p.rect(0, 0, 64, 4, 9, t.conc * 1.55, bisel=0)                  # cara de arriba
    p.rect(0, 4, 64, 14, 7, t.conc, bisel=1.5)                      # labio
    k = (np.floor((p.x + p.y) / 8) % 2) == 0
    m = (p.y >= 6) & (p.y < 11)
    p.c = np.where(m[..., None], np.where(k[..., None], t.aviso * 0.8, t.conc2 * 0.35), p.c)
    p.tinte(1 - 0.6 * np.clip(p.ruido(9, 9, 4, 8) * 1.9 - 0.9, 0, 1), m)
    for x in (0, 32): p.rect(x, 4, x + 1, 14, 5, t.conc2 * 0.5, bisel=0)
    return _r(p, t, exp=1.12)


def losa_abajo(t):
    """64x16: cara de abajo de una losa, con el canto de la viga y un tubo."""
    p = Pieza(64, 16, True, False, fondo=t.conc2 * 0.62)
    _concreto(p, t, 6)
    p.rect(0, 0, 64, 6, 4, t.conc2 * 0.9, bisel=1)
    p.tubo_h(0, 64, 10, 2.6, 4, t.oxido * 0.8, 0.4)
    p.rect(30, 6, 34, 14, 7, t.metal * 0.7)
    return _r(p, t)


def muro(t):
    """32x64: muro macizo visto de lado, se repite hacia abajo."""
    p = Pieza(32, 64, False, True, fondo=t.conc2 * 0.8)
    _concreto(p, t, 12)
    p.rect(0, 0, 3, 64, 4, t.conc * 0.9, bisel=1); p.rect(29, 0, 32, 64, 4, t.conc * 0.9, bisel=1)
    p.rect(3, 30, 29, 32, -1, t.conc2 * 0.4, bisel=0)
    return espejo(_r(p, t))


# ---- piezas sueltas ---------------------------------------------------------------------------------------------
def columna(t, parte):
    """48 de ancho: capitel (32), fuste (64, se repite) y base (32)."""
    h = {"capitel": 32, "fuste": 64, "base": 32}[parte]
    p = Pieza(48, h, False, parte == "fuste")
    p.rect(8, 0, 40, h, 8, t.conc * 1.05, bisel=2.5)
    for x in (14, 21, 28): p.rect(x, 0, x + 5, h, 6.4, t.conc * 0.72, bisel=1)
    if parte == "capitel":
        p.rect(0, 0, 48, 9, 13, t.conc * 1.1, bisel=1.5); p.rect(4, 9, 44, 16, 11, t.conc * 0.95, bisel=1.5)
        p.rect(8, 22, 40, 25, 9.5, t.franja, bisel=1, brillo=0.4)
    if parte == "base":
        p.rect(4, 14, 44, 22, 11, t.conc * 0.95, bisel=1.5); p.rect(0, 20, 48, 32, 14, t.conc * 1.1, bisel=1.5)
    if parte == "fuste":
        p.rect(8, 28, 40, 31, 9, t.metal, bisel=1, brillo=0.5)
        p.tuercas([(12, 29.5), (24, 29.5)], 9.4, t.metal * 1.2)
    p.tinte(0.75 + 0.45 * p.ruido(12, 20, 4, 21))
    return espejo(_r(p, t))


def arco(t):
    """128x112: vano con arco; por el hueco se ve el fondo."""
    p = Pieza(128, 112)
    dx = np.abs(p.x - 64)
    alto = np.where(p.y < 60, np.hypot(dx, (p.y - 60) * 1.0), dx)
    m = (alto < 60) | ((p.y >= 60) & (dx < 60))
    p.forma(m & (p.y < 112), 6, t.conc * 1.05)
    d = np.where(p.y < 60, np.hypot(dx, p.y - 60), dx)
    p.z = np.where(m, 6 + np.clip((60 - d) * 0.9, 0, 1.8) - np.clip((d < 51) * (51 - d) * 0.8, 0, 9), p.z)
    ang = np.where(p.y < 60, np.arctan2(p.y - 60, dx + 1e-6) * 60, p.y - 60)
    ju = (np.abs(((ang + 8) % 16) - 8) < 0.7) & (d > 50)
    p.tinte(0.5, ju & m); p.z = np.where(ju & m, p.z - 1.2, p.z)
    p.tinte(0.45, m & (d < 50))
    p.tinte(0.78 + 0.4 * p.ruido(12, 12, 4, 31))
    p.hueco(m & (d < 45))
    img, al = _r(p, t)
    al = np.where(al > 0.5, 1.0, 0.0)
    return espejo((img, al))


def reja(t):
    """64x16: baranda rota al pie de los vanos (se repite)."""
    p = Pieza(64, 32, True, False)
    p.tubo_h(0, 64, 4, 1.8, 3, t.metal * 1.3, 0.8)
    p.tubo_h(0, 64, 26, 1.4, 2, t.metal, 0.6)
    for x in range(4, 64, 8): p.tubo_v(x, 4, 26, 1.1, 1.5, t.metal, 0.6)
    for x in (32,): p.rect(x - 2, 2, x + 2, 32, 5, t.metal * 0.9, brillo=0.4)
    return _r(p, t)


def pasarela(t, parte):
    """Plataforma de metal: tramo (32x16, se repite) y punta (16x16)."""
    w = 32 if parte == "tramo" else 16
    p = Pieza(w, 16, parte == "tramo")
    p.rect(0, 0, w, 3, 8, t.metal * 1.9, bisel=0, brillo=0.6)
    p.rect(0, 3, w, 8, 6, t.metal * 1.1, bisel=1, brillo=0.4)
    if parte == "tramo":
        d1 = np.abs((p.x % 16) - (p.y - 8) * 2) < 1.4; d2 = np.abs((16 - p.x % 16) - (p.y - 8) * 2) < 1.4
        p.forma((d1 | d2) & (p.y >= 8) & (p.y < 15), 3, t.metal * 0.75)
        p.rect(0, 14, w, 16, 5, t.metal, bisel=0.6, brillo=0.3)
        p.tuercas([(8, 5.5), (24, 5.5)], 6.2, t.metal * 1.4, 1.2)
    else:
        p.rect(0, 0, 6, 8, 9, t.aviso * 0.7, bisel=1)
        p.forma((p.x > (p.y - 8) * 1.8) & (p.y >= 8), 4, t.metal * 0.9)
    p.mezcla(t.oxido * 0.7, np.clip(p.ruido(7, 6, 3, 13) * 2.4 - 1.35, 0, 0.8))
    return _r(p, t)


def lampara(t, prendida=True):
    """96x80: tubo de luz y su mancha sobre la pared (la mancha la pone aplicar_luz sobre lo que haya detrás)."""
    p = Pieza(96, 16)
    p.rect(24, 0, 72, 5, 6, t.metal * 0.8, bisel=1)
    p.rect(27, 5, 69, 9, 5, t.conc * 1.5, bisel=1)
    if prendida: p.emite((p.x > 28) & (p.x < 68) & (p.y > 4.6) & (p.y < 9), t.lampara, 3.0)
    return espejo(_r(p, t))


def tubo(t, parte):
    """Tuberías: h (32x16, repite), v (16x32, repite), codo (32x32), valvula (32x32)."""
    if parte == "h":
        p = Pieza(32, 16, True); p.tubo_h(0, 32, 8, 5, 3, t.oxido, 0.7)
        p.rect(0, 2, 4, 14, 9.4, t.oxido * 0.8, bisel=1)
    elif parte == "v":
        p = Pieza(16, 32, False, True); p.tubo_v(8, 0, 32, 5, 3, t.oxido, 0.7)
        p.rect(2, 0, 14, 4, 9.4, t.oxido * 0.8, bisel=1)
    elif parte == "codo":
        p = Pieza(32, 32)
        d = np.hypot(p.x - 32, p.y - 32); m = np.abs(d - 24) < 5
        p.forma(m, 3 + np.sqrt(np.clip(25 - (d - 24) ** 2, 0, None)), t.oxido, 0.7)
        p.rect(2, 28, 14, 32, 9.4, t.oxido * 0.8, bisel=1); p.rect(28, 2, 32, 14, 9.4, t.oxido * 0.8, bisel=1)
    else:
        p = Pieza(32, 32); p.tubo_h(0, 32, 24, 5, 3, t.oxido, 0.7)
        p.rect(12, 16, 20, 30, 10, t.oxido * 0.8, bisel=1); p.tubo_v(16, 8, 17, 1.8, 6, t.metal, 0.8)
        d = np.hypot(p.x - 16, p.y - 8)
        p.forma((np.abs(d - 7) < 1.7) | ((d < 7) & ((np.abs(p.x - 16) < 1) | (np.abs(p.y - 8) < 1))), 10,
                t.franja * 1.5, 0.6)
    p.mezcla(t.conc2, np.clip(p.ruido(6, 6, 3, 17) * 2 - 1.1, 0, 0.7))
    return _r(p, t)


def escombro(t, w=64, h=32, seed=3):
    """Montón de concreto roto con varillas."""
    p = Pieza(w, h)
    rng = np.random.default_rng(seed)
    cima = lambda x: h - (h - 4) * np.clip(1 - np.abs(x / w * 2 - 1) ** 2.2, 0, 1)
    for k in range(int(w * h / 26)):
        x = rng.uniform(4, w - 4); y = rng.uniform(cima(x), h) + 2
        r = rng.uniform(3, 8); a = rng.uniform(0, np.pi)
        u = (p.x - x) * np.cos(a) + (p.y - y) * np.sin(a); v = -(p.x - x) * np.sin(a) + (p.y - y) * np.cos(a)
        z = 3 + k * 0.05
        m = (np.abs(u) < r) & (np.abs(v) < r * rng.uniform(0.5, 0.9))
        col = t.conc * rng.uniform(0.6, 1.25) if rng.random() < 0.8 else t.cer * rng.uniform(0.7, 1.1)
        p.forma(m, z + u * rng.uniform(-0.35, 0.35) + v * -0.25 + 2, col)
    for k in range(2):
        x = rng.uniform(w * 0.3, w * 0.7); s = rng.uniform(-0.6, 0.6)
        m = (np.abs(p.x - x - (h - p.y) * s) < 0.8) & (p.y > 1) & (p.y < h - 8)
        p.forma(m, 9, t.oxido)
    p.tinte(0.7 + 0.5 * p.ruido(4, 4, 3, seed))
    img, al = _r(p, t)
    return img, np.where(al > 0.5, 1.0, 0.0)


def caja_e(t):
    """32x48: tablero eléctrico."""
    p = Pieza(32, 48)
    p.rect(1, 1, 31, 47, 6, t.metal * 0.8, bisel=1.5, brillo=0.3); p.rect(4, 4, 28, 30, 5, t.metal * 0.55, bisel=1)
    for i in range(3):
        p.rect(7, 7 + i * 7, 18, 11 + i * 7, 7, t.conc2 * 0.4, bisel=0.5)
        m = (p.x > 21) & (p.x < 25) & (p.y > 7.5 + i * 7) & (p.y < 11 + i * 7)
        p.emite(m, (1.0, 0.25, 0.08) if i else (0.2, 1.0, 0.5), 1.3)
    k = np.abs(p.x - 16) + np.abs(p.y - 38)
    p.forma(k < 6, 7, t.aviso)
    p.forma((np.abs(p.x - 16 - (p.y - 38) * -0.5) < 1.0) & (np.abs(p.y - 38) < 4), 7.5, t.conc2 * 0.2)
    p.tinte(0.7 + 0.5 * p.ruido(8, 14, 3, 6))
    return _r(p, t)


def banca(t):
    """64x32: banca de andén (o banco de herramientas)."""
    p = Pieza(64, 32)
    p.rect(2, 14, 62, 18, 10, t.franja * 1.3, bisel=1, brillo=0.5)
    p.rect(4, 2, 60, 10, 6, t.franja, bisel=1.5, brillo=0.4)
    for x in (10, 50): p.rect(x, 18, x + 4, 32, 7, t.metal, bisel=1, brillo=0.4); p.rect(x, 9, x + 4, 14, 5, t.metal * 0.7)
    p.tinte(0.65 + 0.6 * p.ruido(7, 9, 3, 15))
    return espejo(_r(p, t))


def cables(t):
    """64x32: cables colgados del techo."""
    p = Pieza(64, 32, True)
    for a, z, c in ((22, 3, 0.5), (14, 4, 0.8), (8, 5, 0.35)):
        y = 2 + a * (1 - ((p.x - 32) / 32) ** 2)
        m = np.abs(p.y - y) < 1.3
        p.forma(m, z, t.conc2 * c)
    p.rect(0, 0, 3, 5, 6, t.metal); p.rect(61, 0, 64, 5, 6, t.metal)
    img, al = _r(p, t)
    return img, np.where(al > 0.45, 1.0, 0.0)


def senal(t):
    """64x32: letrero de salida con flecha (dibujo, sin letras)."""
    p = Pieza(64, 32)
    for x in (10, 52): p.rect(x, 0, x + 2, 8, 4, t.metal)
    p.rect(0, 6, 64, 28, 7, t.metal * 0.6, bisel=1.5)
    p.rect(3, 9, 61, 25, 6, t.conc2 * 0.2, bisel=0)
    m = ((p.x > 34) & (p.x < 48) & (np.abs(p.y - 17) < 2)) | ((p.x >= 47) & (p.x < 55) & (np.abs(p.y - 17) < (55 - p.x) * 0.9))
    x, y = p.x - 17, p.y - 17                                            # figura que corre
    f = (np.hypot(x - 3, y + 5.5) < 2.2) | ((np.abs(x - 1 - y * -0.3) < 1.8) & (np.abs(y) < 4)) | \
        ((np.abs(y - 4 - x * 0.7) < 1.4) & (x > 0) & (x < 6)) | ((np.abs(y - 4 + x * 0.6) < 1.4) & (x <= 0) & (x > -7)) | \
        ((np.abs(y + 2 - x * 0.5) < 1.2) & (np.abs(x) < 6))
    p.emite(m | f, (0.25, 1.0, 0.55), 1.4)
    return _r(p, t)


def marco_puerta(t):
    """32x96: marco de la puerta de la sala, con luz arriba."""
    p = Pieza(32, 96)
    p.rect(0, 0, 32, 16, 10, t.metal * 0.9, bisel=2, brillo=0.4)
    p.rect(18, 16, 32, 96, 8, t.metal * 0.7, bisel=2, brillo=0.3)
    k = (np.floor((p.x + p.y) / 6) % 2) == 0
    m = (p.x > 21) & (p.x < 29) & (p.y > 18)
    p.c = np.where(m[..., None], np.where(k[..., None], t.aviso * 0.7, t.conc2 * 0.3), p.c)
    p.emite((p.x > 6) & (p.x < 26) & (p.y > 5) & (p.y < 9), (0.3, 0.9, 1.0), 1.8)
    p.tinte(0.7 + 0.5 * p.ruido(7, 12, 3, 19))
    return _r(p, t)


# ---- hitos: piezas únicas ------------------------------------------------------------------------------------------
def vagon(t):
    """160x96: vagón de metro descarrilado, hundido de un lado."""
    p = Pieza(160, 96)
    x, y = p.x, p.y
    inc = 0.10
    yy = y - (80 - x) * inc * 0.5                       # todo el vagón va inclinado
    cuerpo = (x > 4) & (x < 156) & (yy > 14) & (yy < 80)
    red = (x < 16) & (yy < 26) & (np.hypot(x - 16, yy - 26) > 12)
    cuerpo &= ~red
    base = rgb(0.40, 0.43, 0.46)
    z = 14 - np.clip(26 - yy, 0, 12) ** 2 * 0.05
    p.forma(cuerpo, z, base, 0.6)
    fr = lambda a, b: cuerpo & (yy > a) & (yy < b)
    p.c = np.where(fr(55, 62)[..., None], t.franja * 1.7, p.c); p.c = np.where(fr(64, 66)[..., None], t.franja, p.c)
    for k in range(9):                                   # chapa corrugada
        q = fr(66 + k * 1.6, 66.6 + k * 1.6); p.z = np.where(q, p.z - 1.2, p.z)
    vidrio = rgb(0.035, 0.05, 0.06)
    def ventana(x0, x1, y0=28, y1=50, luz=0.0, rota=False):
        m = (x > x0 - 2) & (x < x1 + 2) & (yy > y0 - 2) & (yy < y1 + 2)
        p.forma(m, 15.5, base * 0.6, 0.4)
        m = (x > x0) & (x < x1) & (yy > y0) & (yy < y1)
        p.forma(m, 11, vidrio, 1.0)
        if luz: p.emite(m & (yy > y0 + 2), (0.9, 0.62, 0.2), luz)
        if luz: p.emite(m & (np.abs(x - (x0 + x1) / 2) < 1), (0.02, 0.02, 0.02), 1)
        if rota:
            g = (np.abs((x - x0 - 5) * 0.8 - (yy - y0 - 6)) < 0.5) | (np.abs((x - x0 - 5) + (yy - y0 - 6) * 0.7) < 0.5) | \
                (np.abs((yy - y0 - 6) - (x - x0 - 5) * 0.1) < 0.4)
            p.c = np.where((g & m)[..., None], rgb(0.5, 0.55, 0.58), p.c)
    ventana(24, 40, rota=True); ventana(74, 90, luz=0.35); ventana(98, 114); ventana(144, 153, rota=True)
    for x0 in (48, 122):                                 # puertas; la segunda, abierta
        m = (x > x0) & (x < x0 + 18) & (yy > 24) & (yy < 78)
        p.forma(m, 13, base * 0.85, 0.5)
        p.forma(m & (np.abs(x - x0 - 9) < 0.7), 11, base * 0.2)
        for a in (2, 11):
            p.forma((x > x0 + a) & (x < x0 + a + 5) & (yy > 29) & (yy < 50), 11.5, vidrio, 1.0)
        if x0 == 122:
            m2 = (x > x0 + 5) & (x < x0 + 18) & (yy > 25) & (yy < 78)
            p.forma(m2, 4, rgb(0.02, 0.022, 0.025))
            p.emite(m2 & (yy > 60) & (np.abs(x - 134) < 4), (0.4, 0.12, 0.03), 0.25)
    p.forma((x > 6) & (x < 154) & (yy > 80) & (yy < 86), 9, base * 0.3)      # bastidor
    for xc in (26, 48, 112, 134):                        # ruedas
        yc = 87 + (80 - xc) * inc * 0.5
        yc = min(yc, 87)
        p.disco(xc, yc, 9, 6, base * 0.35, brillo=0.4); p.disco(xc, yc, 5.5, 8, base * 0.6, domo=1, brillo=0.6)
        p.disco(xc, yc, 2, 10, base * 0.9)
    # tajo de garra alienígena
    for k in range(3):
        g = (np.abs((yy - 34 - k * 7) - (x - 92) * -0.32) < 1.3 - np.abs(x - 96) / 34) & cuerpo
        p.z = np.where(g, p.z - 6, p.z); p.c = np.where(g[..., None], rgb(0.03, 0.03, 0.03), p.c)
    p.mezcla(t.oxido, np.clip(p.ruido(16, 12, 4, 23) * 2.2 - 1.25, 0, 0.8) * (yy > 14))
    p.tinte(0.62 + 0.55 * p.ruido(10, 40, 4, 25))
    p.tinte(1 - 0.35 * np.clip((yy - 60) / 25, 0, 1))
    # escombro que lo sostiene
    e = ruido_monton(p, 8, 100, 10, 9, t); del e
    img, al = _r(p, t, exp=1.05)
    return img, np.where(al > 0.5, 1.0, 0.0)


def ruido_monton(p, x0, x1, alto, seed, t):
    rng = np.random.default_rng(seed)
    for k in range(46):
        xc = rng.uniform(0, p.w); yc = p.h - rng.uniform(0, alto) + 3; r = rng.uniform(2.5, 6)
        a = rng.uniform(0, 3.1)
        u = (p.x - xc) * np.cos(a) + (p.y - yc) * np.sin(a); v = -(p.x - xc) * np.sin(a) + (p.y - yc) * np.cos(a)
        p.forma((np.abs(u) < r) & (np.abs(v) < r * 0.7), 12 + k * 0.05 - v * 0.3 + u * 0.2, t.conc * rng.uniform(0.55, 1.1))


def turbina(t):
    """128x112: ventilador gigante de la ventilación, con una pala rota."""
    p = Pieza(128, 112)
    cx, cy = 64, 56
    p.rect(2, 0, 126, 112, 5, t.metal * 0.75, bisel=2.5, brillo=0.3)
    d = np.hypot(p.x - cx, p.y - cy); an = np.arctan2(p.y - cy, p.x - cx)
    m = d < 52
    p.forma(m, 9 - np.clip(np.abs(d - 49) - 2, 0, 3), t.metal * 1.15, 0.6)
    p.forma(d < 45, -10, rgb(0.018, 0.024, 0.03))
    for k in range(6):                                   # palas alabeadas
        a0 = k * np.pi / 3 + 0.35
        da = (an - a0 - (d - 12) * 0.008 + np.pi) % (2 * np.pi) - np.pi
        ancho = 0.36 * (1 - d / 160)
        largo = 24 + 3 * np.sin(p.x * 0.9) if k == 1 else 43
        b = (d > 9) & (d < largo) & (np.abs(da) < ancho)
        p.forma(b, 0 + da * 16 * (d / 43), t.metal * 1.25, 0.7)
    p.disco(cx, cy, 12, 5, t.metal * 0.9, domo=6, brillo=0.7); p.disco(cx, cy, 4, 12, t.franja * 1.4, domo=2, brillo=0.5)
    for q in (-1, 1):                                    # cruz de soporte
        s = np.abs((p.x - cx) * np.sin(0.785 * q) + (p.y - cy) * np.cos(0.785 * q)) < 2.2
        p.forma(s & (d > 12) & (d < 48), 8, t.metal * 0.8, 0.4)
    p.tuercas([(cx + 49 * np.cos(a), cy + 49 * np.sin(a)) for a in np.arange(0, 6.28, 0.5236)], 9.2, t.metal * 1.5, 1.8)
    p.tuercas([(8, 6), (120, 6), (8, 106), (120, 106)], 5.5, t.metal * 1.5, 2)
    for x0 in (6, 104):
        k = (np.floor((p.x + p.y) / 6) % 2) == 0
        mm = (p.x > x0) & (p.x < x0 + 18) & (p.y > 99) & (p.y < 104) & (d > 53)
        p.c = np.where(mm[..., None], np.where(k[..., None], t.aviso * 0.8, t.conc2 * 0.25), p.c)
    p.mezcla(t.oxido, np.clip(p.ruido(13, 13, 4, 27) * 2.3 - 1.3, 0, 0.85) * (p.z > -8))
    p.tinte(0.7 + 0.5 * p.ruido(9, 24, 4, 29))
    p.luz(64, 100, 6, (0.10, 0.45, 0.55), 30)
    return _r(p, t, exp=1.05)


def caldera(t):
    """160x96: caldera horizontal con hogar encendido y manómetros."""
    p = Pieza(160, 96)
    v = rgb(0.12, 0.24, 0.20)
    p.tubo_h(12, 148, 44, 36, 0, v, 0.5)
    for x0 in (12, 46, 80, 114, 144): p.forma((np.abs(p.x - x0 - 2) < 2.4) & (np.abs(p.y - 44) < 37.5),
                                             3 + np.sqrt(np.clip(37.5 ** 2 - (p.y - 44) ** 2, 0, None)), v * 1.5, 0.5)
    p.disco(30, 48, 21, 34, t.metal * 0.7, domo=6, brillo=0.5)
    p.disco(30, 48, 14, 36, rgb(0.03, 0.02, 0.02))
    dd = np.hypot(p.x - 30, p.y - 48)
    fuego = p.ruido(5, 9, 3, 33)
    f = (dd < 13) & (((p.x - 18) % 5) > 1.5)
    p.e = np.where(f[..., None], np.stack([1.5 + fuego, 0.35 + 0.9 * fuego, 0.05 + 0.12 * fuego], -1), p.e)
    p.tuercas([(30 + 17.5 * np.cos(a), 48 + 17.5 * np.sin(a)) for a in np.arange(0, 6.28, 0.785)], 40, t.metal * 1.6, 1.6)
    for x0 in (64, 97, 130):
        p.disco(x0, 34, 7, 40, t.metal * 1.2, brillo=0.6); p.disco(x0, 34, 5.2, 41, rgb(0.62, 0.60, 0.5))
        a = 0.8 + x0 * 0.03
        u = (p.x - x0) * np.cos(a) + (p.y - 34) * np.sin(a); w = -(p.x - x0) * np.sin(a) + (p.y - 34) * np.cos(a)
        p.forma((np.abs(w) < 0.7) & (u > -1) & (u < 4.5), 42, rgb(0.4, 0.03, 0.02))
    for x0 in (22, 126): p.rect(x0, 74, x0 + 16, 96, 30, t.conc, bisel=2)
    p.tubo_v(76, 0, 12, 6, 14, t.oxido, 0.6); p.rect(68, 7, 84, 12, 26, t.oxido * 0.8)
    p.tubo_h(40, 124, 88, 4, 18, t.oxido, 0.6)
    p.mezcla(t.oxido, np.clip(p.ruido(15, 11, 4, 37) * 2.3 - 1.3, 0, 0.8))
    p.tinte(0.65 + 0.55 * p.ruido(9, 28, 4, 39))
    p.luz(30, 60, 60, (1.1, 0.42, 0.10), 26)
    img, al = _r(p, t, exp=1.05)
    return img, np.where(al > 0.5, 1.0, 0.0)


# ---- remates y fondo -----------------------------------------------------------------------------------------------
def canto(t):
    """16x32: punta rota de una losa, con varillas."""
    p = Pieza(16, 32)
    b = 12 - 5 * p.ruido(9, 5, 2, 41) - np.clip(p.y - 16, 0, 16) * 0.25
    m = p.x < b
    p.forma(m, 5, t.conc2 * 0.8); p.forma(m & (p.y < 4), 9, t.conc * 1.55); p.forma(m & (p.y >= 4) & (p.y < 14), 7, t.conc)
    p.z = np.where(m, p.z + p.ruido(3, 3, 3, 43) * 2.5 - np.clip(p.x - b + 3, 0, 3), p.z)
    for y in (10, 22): p.forma((np.abs(p.y - y - (p.x - 8) * 0.15) < 0.9) & (p.x >= b - 1) & (p.x < b + 5), 4, t.oxido)
    img, al = _r(p, t)
    return img, np.where(al > 0.5, 1.0, 0.0)


def vano(t):
    """16x80: la oscuridad detrás de una puerta."""
    p = Pieza(16, 80, fondo=t.conc2 * 0.10)
    return _r(p, t)


def lejos(t):
    """64x256: el plano B, túnel al fondo (se repite). Oscuro para que el plano A y SERA se despeguen."""
    p = Pieza(64, 256, True, True, fondo=t.conc2 * 0.5)
    p.tinte(0.7 + 0.5 * p.ruido(20, 24, 3, 51))
    for y in range(0, 256, 32): p.rect(0, y, 64, y + 1.5, -1, t.conc2 * 0.18, bisel=0)
    p.rect(26, 0, 38, 256, 9, t.conc2 * 0.95, bisel=3)
    for y in (24, 152): p.rect(20, y, 44, y + 8, 12, t.conc2 * 1.1, bisel=2)
    p.tubo_h(0, 64, 70, 5, 10, t.metal * 0.55, 0.3); p.tubo_h(0, 64, 82, 3, 10, t.oxido * 0.5, 0.3)
    p.tubo_h(0, 64, 198, 5, 10, t.metal * 0.55, 0.3); p.tubo_h(0, 64, 210, 3, 10, t.oxido * 0.5, 0.3)
    for y in (112, 238):
        m = (np.abs(p.x) < 9) | (np.abs(p.x - 64) < 9)
        p.forma(m & (np.abs(p.y - y) < 3), 5, t.metal * 0.5)
        p.emite(m & (np.abs(p.y - y) < 1.6), t.lampara, 0.55)
        d = np.hypot(np.minimum(p.x, 64 - p.x), (p.y - y) * 0.8)
        p.e = p.e + np.exp(-d / 13)[..., None] * rgb(*t.lampara) * 0.045
    img, al = _r(p, t, exp=0.42)
    return espejo((img, al))
