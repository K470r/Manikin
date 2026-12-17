#!/usr/bin/env python3
"""Intro, escena 5 (La huida por el cable): SERA viaja por dentro del cable de red como un cometa de luz cian.
Adentro, el cable es un haz de miles de fibras ópticas torcidas en espiral, agrupadas en mazos, que doblan hacia la
derecha y abajo (el cable hace curva): el punto de fuga no está en el centro y nada es simétrico. Cada fibra lleva
sus propios pulsos de datos, desfasados, que corren hacia la cámara. Cada tanto, un anillo de la funda del cable.

Cómo cabe en la Genesis:
- Una sola imagen indexada; el número de color es  1 + banda + 7 * nivel :  banda = tramo de profundidad (7 que se
  repiten, desplazado por fibra), nivel 0 = fibra apagada / funda, nivel 1 = fibra activa. La consola solo gira los
  colores de cada grupo de 7 y los pulsos corren por las fibras. El color 15 es la luz blanca del fondo.
- PAL0 para toda la pared (un cambio de paleta por tile hacía cuadros visibles en el centro).
- Plano A: unas pocas fibras sueltas que cruzan adelante, con su propio giro de colores (PAL2).
- El cometa de SERA y las chispas: sprites (PAL3).

Uso: python3 tools/intro/esc5_tunel.py SALIDA_DIR
"""
import sys, os
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun, genesis
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc5"
os.makedirs(OUT, exist_ok=True)
W, H = comun.W, comun.H          # 320 x 168 (franja de cine)
NB = 7
K = 300.0                        # radio en pantalla = K / z
SS = 4
C0 = np.array([150.0, 90.0])     # centro del cable cerca de la cámara
CURVA = np.array([82.0, 34.0])   # hacia dónde se va el punto de fuga a lo lejos (derecha y abajo)
ZS = 9.0
GIRO = 0.022                     # torsión de las fibras (vueltas por unidad de profundidad)
NF = 150                         # fibras alrededor
MAZO = 9                         # fibras por mazo
RLEJOS = 9.0
ZCERCA = 5.0


def h1(a, s=0):
    return (np.sin(a * 127.1 + s * 311.7) * 43758.5453) % 1.0


def centro(z):
    f = 1 - np.exp(-z / ZS)
    return C0[0] + CURVA[0] * f, C0[1] + CURVA[1] * f


def tunel(x, y):
    """Pantalla -> (z profundidad, u vuelta alrededor 0..1, r radio en pantalla). Punto fijo para el cable curvo."""
    z = np.full(x.shape, 6.0)
    for _ in range(14):
        cx, cy = centro(z)
        r = np.hypot(x - cx, (y - cy) * 1.2) + 1e-3
        z = 0.5 * z + 0.5 * (K / r)
    cx, cy = centro(z)
    r = np.hypot(x - cx, (y - cy) * 1.2) + 1e-3
    u = (np.arctan2((y - cy) * 1.2, x - cx) / (2 * np.pi)) % 1.0
    return z, u, r


def muestrear(x, y):
    z, u, r = tunel(x, y)
    ut = (u + GIRO * z) % 1.0                       # torsión: las fibras giran en espiral al alejarse
    fpos = ut * NF
    fi = np.floor(fpos); ff = fpos - fi
    mazo = np.floor(fi / MAZO)
    hueco_mazo = (fi % MAZO == 0) & (ff < 0.55)     # separación oscura entre mazos
    activa = h1(fi, 1) < 0.42                       # fibras que llevan datos
    activa |= h1(mazo, 7) < 0.15                    # algunos mazos enteros encendidos
    borde_fibra = (ff < 0.12) | (ff > 0.9)
    # funda del cable: anillos irregulares a ciertas profundidades
    zr = z * 0.55 + 0.6 * np.sin(u * 2 * np.pi * 3 + z * 0.3)
    anillo = (np.abs(zr - np.round(zr)) < 0.06) & (h1(np.round(zr), 3) < 0.6)
    nivel = activa & ~borde_fibra & ~hueco_mazo & ~anillo
    oscuro = hueco_mazo | anillo
    desfase = np.floor(h1(fi, 2) * NB)              # cada fibra tiene sus pulsos en otro lugar
    vel = 1.6 + 1.2 * h1(fi, 4)                     # y otro espaciado
    banda = (np.floor(z * vel) + desfase).astype(int) % NB
    banda = np.where(oscuro, (np.floor(z * 1.6)).astype(int) % NB, banda)
    return z, r, nivel, oscuro, banda


ys, xs = np.mgrid[0:H * SS, 0:W * SS].astype(float)
z4, r4, nv4, os4, b4 = muestrear((xs + 0.5) / SS, (ys + 0.5) / SS)
red = lambda a: a.reshape(H, SS, W, SS).mean((1, 3))
nv = red(nv4.astype(float)) > 0.45
osc = red(os4.astype(float)) > 0.5
yy, xx = np.mgrid[0:H, 0:W].astype(float)
z1, _, r1, _, banda = (lambda t: (t[0], None, t[1], None, t[4]))(muestrear(xx + 0.5, yy + 0.5))
idx = 1 + banda + NB * nv.astype(int)
idx = np.where(osc, 1 + banda, idx)
fondo = r1 < RLEJOS
idx[fondo] = 15
pal_n = np.zeros((H, W), int)     # una sola paleta: un cambio de paleta por tile se veía en cuadros
pal_t = (pal_n.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) > 0.5).astype(int)
pal_n = np.kron(pal_t, np.ones((8, 8), int))
oscuro_px = osc

# plano A: 5 fibras sueltas que cruzan cerca de la cámara en curvas (no radiales), con pulsos propios
idx_a = np.zeros((H, W), int)
rng = np.random.default_rng(12)
for k in range(3):
    t = np.linspace(0, 1, 400)
    a0 = rng.uniform(0, 2 * np.pi)
    # curva que entra desde el borde y se hunde hacia el punto de fuga, torciéndose
    zz = 1.2 + t * rng.uniform(8, 20)
    cx, cy = centro(zz)
    ang = a0 + GIRO * 2 * np.pi * zz * 0.8
    rr = K / zz * rng.uniform(0.75, 0.95)
    px, py = cx + rr * np.cos(ang), cy + rr * np.sin(ang) / 1.2
    grosor = np.clip(3.2 / zz * 2.2, 0.6, 2.6)
    for i in range(len(t)):
        x0, y0, g = px[i], py[i], grosor[i]
        ya, yb = int(max(y0 - g - 1, 0)), int(min(y0 + g + 2, H))
        xa, xb = int(max(x0 - g - 1, 0)), int(min(x0 + g + 2, W))
        if ya >= yb or xa >= xb: continue
        sub = (xx[ya:yb, xa:xb] + 0.5 - x0) ** 2 + (yy[ya:yb, xa:xb] + 0.5 - y0) ** 2 < g * g
        idx_a[ya:yb, xa:xb][sub] = 1 + int(zz[i] * 2.2 + k * 3) % NB


L9 = np.array([0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]) / 255.0


def genesis_snap(t):
    return L9[np.abs(t[..., None] - L9).argmin(-1)]


def pal_base(cerca):
    f = 1.0 if cerca else 0.6
    onda = np.array([1.0, 0.5, 0.26, 0.14, 0.08, 0.05, 0.04])
    apagada = np.array([0.04, 0.07, 0.14])[None] + onda[:, None] * np.array([0.05, 0.12, 0.25])[None]
    activa = np.array([0.05, 0.18, 0.32])[None] + onda[:, None] * np.array([0.65, 0.95, 1.05])[None]
    return np.clip(apagada * f, 0, 1), np.clip(activa * f, 0, 1)


def pal_fibra(fase):
    onda = np.array([1.0, 0.4, 0.18, 0.08, 0.05, 0.05, 0.05])
    t = np.zeros((16, 3))
    for b in range(NB):
        o = onda[(b - fase) % NB]
        t[1 + b] = np.clip(np.array([0.25, 0.08, 0.3]) + o * np.array([1.0, 0.75, 0.9]), 0, 1)   # fibras magenta
    return t


def cuadro(fase):
    out = np.zeros((H, W, 3))
    for p in (0, 1):
        apag, act = pal_base(p == 0)
        tabla = np.zeros((16, 3))
        for b in range(NB):
            tabla[1 + b] = apag[(b - fase) % NB]
            tabla[1 + NB + b] = act[(b - fase) % NB]
        tabla[15] = (1.0, 1.0, 1.0)
        tabla = genesis_snap(tabla)
        m = pal_n == p
        out[m] = tabla[idx[m]]
    tf = genesis_snap(pal_fibra(fase))
    out[idx_a > 0] = tf[idx_a[idx_a > 0]]
    return out


def sprites(img, fase):
    """Cometa de SERA (sprite 32x24 con estela hacia la cámara) y chispas de datos."""
    lin = comun.a_lineal(img)
    zc = 7.0 + 0.6 * np.sin(fase * 0.45)
    cx, cy = centro(zc)
    sx, sy = cx - 14 + 4 * np.sin(fase * 0.4), cy + 6 + 2 * np.cos(fase * 0.3)
    # la estela apunta hacia donde viene (afuera, hacia la cámara): abajo a la izquierda
    vx, vy = C0[0] - cx, C0[1] - cy
    n = np.hypot(vx, vy); vx, vy = vx / n, vy / n
    d_lat = np.abs((xx - sx) * (-vy) + (yy - sy) * vx)
    d_lon = (xx - sx) * vx + (yy - sy) * vy
    estela = np.exp(-(d_lat / (1.2 + np.clip(d_lon, 0, 40) * 0.08)) ** 2) * np.exp(-np.clip(d_lon, 0, None) / 14) * (d_lon > 0)
    d = np.hypot(xx - sx, yy - sy)
    glow = np.exp(-(d / 3.0) ** 2) * 3.0 + np.exp(-(d / 7.0) ** 2) * 0.7 + estela * 1.4
    col = np.array([0.2, 0.75, 1.0])
    lin = lin + glow[..., None] * col + (np.exp(-(d / 1.5) ** 2) * 3)[..., None]
    rr = np.random.default_rng(fase)
    for _ in range(7):
        zz = rr.uniform(1.5, 6); a = rr.uniform(0, 2 * np.pi)
        cx2, cy2 = centro(zz)
        rad = K / zz * 0.9
        x0, y0 = cx2 + rad * np.cos(a), cy2 + rad * np.sin(a) / 1.2
        cx3, cy3 = centro(zz + 0.6)
        x1, y1 = cx3 + K / (zz + 0.6) * 0.9 * np.cos(a), cy3 + K / (zz + 0.6) * 0.9 * np.sin(a) / 1.2
        comun.trazo(lin, x0, y0, x1, y1, np.array([0.6, 0.95, 1.0]) * 1.8, ancho=1)
    return genesis_snap(np.clip(comun.a_srgb(lin), 0, 1))


frames = []
for f in range(NB * 2):
    c = sprites(cuadro(f % NB), f)
    frames.append(Image.fromarray((comun.formato_cine(c) * 255).astype(np.uint8)).resize((640, 448), Image.NEAREST))
frames[0].save(os.path.join(OUT, "tunel.gif"), save_all=True, append_images=frames[1:], duration=60, loop=0)
c = comun.formato_cine(sprites(cuadro(2), 2))
genesis.guardar(os.path.join(OUT, "genesis.png"), c)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), c, 3)
q = idx + 16 * pal_n
vis = set()
for ty in range(H // 8):
    for tx in range(W // 8):
        b = q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
        vis.add(min(b.tobytes(), b[:, ::-1].tobytes(), b[::-1].tobytes(), b[::-1, ::-1].tobytes()))
qa = idx_a
va = set(qa[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].tobytes() for ty in range(H // 8) for tx in range(W // 8))
print("tiles plano B:", len(vis), " plano A:", len(va))
Image.fromarray(idx.astype(np.uint8)).save(os.path.join(OUT, "indices.png"))

# datos para la ROM (tools/intro/intro_rom.py): índices de los dos planos y las 7 fases de las dos paletas
fases_b, fases_a = [], []
for f in range(NB):
    apag, act = pal_base(True)
    tabla = np.zeros((16, 3))
    for b in range(NB):
        tabla[1 + b] = apag[(b - f) % NB]
        tabla[1 + NB + b] = act[(b - f) % NB]
    tabla[15] = (1.0, 1.0, 1.0)
    fases_b.append(genesis_snap(tabla))
    fases_a.append(genesis_snap(pal_fibra(f)))
np.savez(os.path.join(OUT, "rom.npz"), idx=idx.astype(np.uint8), idx_a=idx_a.astype(np.uint8),
         pal_b=np.array(fases_b), pal_a=np.array(fases_a))
