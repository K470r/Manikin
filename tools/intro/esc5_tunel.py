#!/usr/bin/env python3
"""Intro, escena 5 (La huida por el cable): SERA viaja por dentro del cable como un punto de luz azul. Las paredes
del túnel son placas de circuito (pistas, vías y chips) en perspectiva; la luz corre hacia la cámara en ondas.

Cómo cabe en la Genesis (igual idea que tools/intro/tunel.py, con más detalle):
- Una sola imagen por plano; el número de color de cada píxel es  banda + 7 * nivel  (+1 por el transparente):
  banda = anillo de profundidad (7 bandas que se repiten), nivel 0 = placa, nivel 1 = pista de cobre que brilla.
  La consola no mueve tiles: gira los colores de cada grupo de 7 (pocos bytes por cuadro) y las ondas de luz corren
  hacia fuera por las placas y, más fuerte, por las pistas.
- PAL0 para la parte cercana (borde de la pantalla) y PAL1 para la lejana (más oscura, el centro).
- Simetría de espejo en x y en y: se guarda un cuarto y el mapa usa los volteos de tile.
- El punto azul de SERA y las chispas que pasan: sprites (PAL2).
Esta herramienta hace la imagen indexada, una vista previa de un cuadro y un GIF de prueba del giro de colores.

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
CX, CY = W / 2, 80.0              # centro en borde de tile, para usar los volteos
NB = 7                           # bandas de profundidad que giran
K = 260.0                        # profundidad = K / r
SS = 4                           # supermuestreo para decidir placa/pista sin moiré
NU = 40                          # celdas alrededor (en un cuarto: 10)
NZ = 2.4                         # celdas por unidad de profundidad
RLEJOS = 7.0                     # radio del fondo (luz blanca del final del túnel)
RCERCA = 70.0                    # desde aquí hacia fuera usa PAL0


def h2(a, b, s=0):
    return ((np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453) % 1.0)


def nivel_en(x, y):
    """1 donde hay pista/vía/borde de chip, 0 en la placa."""
    dx, dy = np.abs(x - CX), np.abs(y - CY)          # espejo en x y en y
    r = np.hypot(dx, dy * 1.25) + 1e-6
    th = np.arctan2(dy * 1.25, dx)                   # 0..pi/2
    u = th / (np.pi / 2) * (NU / 4)
    z = K / r
    cu, cz = np.floor(u), np.floor(z * NZ)
    fu, fz = u - cu, z * NZ - cz
    hh = h2(cu, cz); hb = h2(cu, cz, 1); hc = h2(cu, cz, 2)
    w = 0.07
    radial = (hh < 0.55) & (np.abs(fu - 0.5) < w)
    anillo = (hb < 0.35) & (np.abs(fz - 0.5) < w * 1.4)
    # pista en L: medio radial y medio anillo
    ele = (hb >= 0.35) & (hb < 0.5) & (((np.abs(fu - 0.5) < w) & (fz < 0.5)) | ((np.abs(fz - 0.5) < w * 1.4) & (fu > 0.5)))
    via = (np.hypot(fu - 0.5, (fz - 0.5) * 0.8) < 0.13) & (hc < 0.5)
    chip = (hc > 0.86) & (np.abs(fu - 0.5) < 0.36) & (np.abs(fz - 0.5) < 0.3)
    chip_borde = chip & ~((np.abs(fu - 0.5) < 0.3) & (np.abs(fz - 0.5) < 0.24))
    pata = (hc > 0.86) & (np.abs(fz - 0.5) < 0.36) & (np.abs(fz - 0.5) > 0.3) & ((fu * 10) % 1 < 0.4) & (np.abs(fu - 0.5) < 0.33)
    junta = (fu < 0.03) | (fz < 0.03)                # junta entre placas: oscura (va como placa)
    niv = (radial | anillo | ele | via | chip_borde | pata) & ~junta
    return niv.astype(float), z, r


# ---- imagen indexada ----
ys, xs = np.mgrid[0:H * SS, 0:W * SS].astype(float)
nv, z, r = nivel_en((xs + 0.5) / SS, (ys + 0.5) / SS)
nv = nv.reshape(H, SS, W, SS).mean((1, 3)) > 0.4
yy, xx = np.mgrid[0:H, 0:W].astype(float)
dx, dy = np.abs(xx + 0.5 - CX), np.abs(yy + 0.5 - CY)
r1 = np.hypot(dx, dy * 1.25)
z1 = K / np.maximum(r1, 1e-3)
banda = np.floor(z1 * NZ * 2.0).astype(int) % NB
idx = 1 + banda + NB * nv.astype(int)               # 1..14 ; 15 queda para el fondo blanco
idx[r1 < RLEJOS] = 15
pal_n = np.where(r1 >= RCERCA, 0, 1)                # paleta por píxel (en la consola: por tile)
# por tile: mayoría
pal_t = (pal_n.reshape(H // 8, 8, W // 8, 8).mean((1, 3)) > 0.5).astype(int)
pal_n = np.kron(pal_t, np.ones((8, 8), int))


# plano A: fibras ópticas radiales (16 alrededor), más anchas cerca; sus pulsos giran por su cuenta (PAL2)
ang = np.arctan2((yy + 0.5 - CY) * 1.25, xx + 0.5 - CX)
NF = 16
fa = (ang / (2 * np.pi) * NF + 0.5) % 1.0 - 0.5          # distancia angular a la fibra más cercana (en vueltas)
ancho_f = (0.6 + r1 / 40.0) / np.maximum(r1, 1) / (2 * np.pi) * NF
fibra = (np.abs(fa) < ancho_f) & (r1 > 14)
banda_f = np.floor(z1 * 5.0).astype(int) % NB
idx_a = np.where(fibra, 1 + banda_f, 0)


def pal_fibra(fase):
    onda = np.array([1.0, 0.35, 0.15, 0.08, 0.05, 0.05, 0.05])
    t = np.zeros((16, 3))
    for b in range(NB):
        o = onda[(b - fase) % NB]
        t[1 + b] = np.clip(np.array([0.1, 0.2, 0.35]) + o * np.array([0.9, 1.0, 1.0]), 0, 1)
    return t


def pal_base(cerca):
    """Colores de las 7 bandas para placa y pista; la onda brillante está en la banda 0."""
    f = 1.0 if cerca else 0.55
    onda = np.array([1.0, 0.55, 0.3, 0.17, 0.1, 0.06, 0.04])
    placa = np.array([0.05, 0.10, 0.2])[None] + onda[:, None] * np.array([0.08, 0.28, 0.55])[None] * 0.4
    pista = np.array([0.08, 0.25, 0.4])[None] + onda[:, None] * np.array([0.6, 0.95, 1.1])[None]
    return np.clip(placa * f, 0, 1), np.clip(pista * f, 0, 1)


def cuadro(fase):
    out = np.zeros((H, W, 3))
    for p in (0, 1):
        placa, pista = pal_base(p == 0)
        tabla = np.zeros((16, 3))
        for b in range(NB):
            tabla[1 + b] = placa[(b - fase) % NB]
            tabla[1 + NB + b] = pista[(b - fase) % NB]
        tabla[15] = (1.0, 1.0, 1.0)
        tabla = genesis_snap(tabla)
        m = pal_n == p
        out[m] = tabla[idx[m]]
    tf = genesis_snap(pal_fibra(fase * 2))
    out[idx_a > 0] = tf[idx_a[idx_a > 0]]
    return out


L9 = np.array([0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]) / 255.0


def genesis_snap(t):
    return L9[np.abs(t[..., None] - L9).argmin(-1)]


def sprites(img, fase):
    """Punto azul de SERA (sprite de 32x32 con halo) y unos destellos de datos que pasan."""
    lin = comun.a_lineal(img)
    yy, xx = np.mgrid[0:H, 0:W]
    sx, sy = CX + 6 * np.sin(fase * 0.4), CY + 22 + 3 * np.cos(fase * 0.3)
    d = np.hypot(xx - sx, yy - sy)
    spr = (d < 14)
    glow = np.exp(-(d / 4.0) ** 2) * 3.0 + np.exp(-(d / 8.0) ** 2) * 0.8
    col = np.array([0.25, 0.65, 1.0])
    lin = np.where(spr[..., None], lin + glow[..., None] * col + (np.exp(-(d / 1.8) ** 2) * 3)[..., None], lin)
    rng = np.random.default_rng(fase)
    for _ in range(6):     # chispas de datos: trazos cortos radiales
        a = rng.uniform(0, 2 * np.pi); r0 = rng.uniform(25, 120)
        x0, y0 = CX + r0 * np.cos(a), CY + r0 * np.sin(a) / 1.25
        x1, y1 = CX + (r0 + 14) * np.cos(a), CY + (r0 + 14) * np.sin(a) / 1.25
        comun.trazo(lin, x0, y0, x1, y1, np.array([0.6, 0.9, 1.0]) * 1.6, ancho=1)
    return genesis_snap(np.clip(comun.a_srgb(lin), 0, 1))


frames = []
for f in range(NB * 2):
    c = sprites(cuadro(f), f)
    frames.append(Image.fromarray((comun.formato_cine(c) * 255).astype(np.uint8)).resize((640, 448), Image.NEAREST))
frames[0].save(os.path.join(OUT, "tunel.gif"), save_all=True, append_images=frames[1:], duration=50, loop=0)
c = comun.formato_cine(sprites(cuadro(2), 2))
genesis.guardar(os.path.join(OUT, "genesis.png"), c)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), c, 3)
# tiles únicos contando volteos (lo que de verdad ocupa VRAM)
q = idx + 16 * pal_n
vis = set()
for ty in range(H // 8):
    for tx in range(W // 8):
        b = q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
        vis.add(min(b.tobytes(), b[:, ::-1].tobytes(), b[::-1].tobytes(), b[::-1, ::-1].tobytes()))
print("tiles únicos con volteos:", len(vis))
Image.fromarray(idx.astype(np.uint8)).save(os.path.join(OUT, "indices.png"))
