#!/usr/bin/env python3
"""Intro, escena 4 (El descenso al núcleo): corte del planeta en capas. Una franja alta (320x896 en la consola) que la
cámara recorre hacia abajo con el scroll vertical: la superficie en ruinas con el cielo rojo, la corteza en estratos,
las cuevas, el manto con venas de magma y, al fondo, el núcleo incandescente. El rayo de la nave baja por el centro
y abre un túnel con bordes fundidos. El color pasa de azul oscuro arriba a rojo intenso abajo.

Todo en numpy: mapas de altura con ruido fractal, luz del rayo con normales (relieve) y luz propia del magma.

Uso: python3 tools/intro/esc4_corte.py SALIDA_DIR [escala]
Salidas: franja.png (la tira entera), cuadros de 320x168 a distintas alturas y su versión de Genesis.
"""
import sys, os
import numpy as np
from scipy.ndimage import zoom, gaussian_filter
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun, genesis

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/esc4"
ESC = int(sys.argv[2]) if len(sys.argv) > 2 else 2
os.makedirs(OUT, exist_ok=True)
W1, H1 = 320, 896
W, H = W1 * ESC, H1 * ESC
rng = np.random.default_rng(42)
yy, xx = np.mgrid[0:H, 0:W].astype(float)
Y = yy / ESC; X = xx / ESC            # coordenadas en píxeles de consola
BX = 160.0                            # el rayo baja por el centro

# límites de las capas (en píxeles de consola, antes de deformar)
SUP, CORTEZA, CUEVAS, MANTO, NUCLEO = 96, 120, 330, 520, 760


def fbm(escala, octavas=5, semilla=0, ganancia=0.5):
    r = np.random.default_rng(semilla)
    out = np.zeros((H, W)); amp = 1.0; tot = 0.0
    for o in range(octavas):
        s = escala / 2 ** o * ESC
        gh, gw = int(H / s) + 3, int(W / s) + 3
        g = zoom(r.random((gh, gw)), s, order=3)[:H, :W]
        out += amp * g; tot += amp; amp *= ganancia
    out /= tot
    lo, hi = np.percentile(out, 0.5), np.percentile(out, 99.5)
    return np.clip((out - lo) / (hi - lo), 0, 1)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- deformación común: los límites entre capas no son rectos ----
ond = fbm(90, 4, 1) - 0.5
Yw = Y + ond * 34
detalle = fbm(6, 4, 2)
grano = fbm(1.5, 2, 3)

# ---- relieve (altura) y color base por capa ----
alt = np.zeros((H, W)); base = np.zeros((H, W, 3))
# corteza: estratos de grosor variable
f_estr = Yw + fbm(40, 3, 4) * 10
f_estr = f_estr + 6 * np.sin(f_estr / 23.0)                  # grosor variable
idx = np.floor(f_estr / 15.0)
tono = (np.sin(idx * 12.9898) * 43758.5453) % 1.0
tono2 = (np.sin(idx * 78.233) * 12543.123) % 1.0
PAL_ESTR = np.array([[0.30, 0.24, 0.20], [0.20, 0.18, 0.17], [0.36, 0.30, 0.22], [0.14, 0.14, 0.16],
                     [0.26, 0.20, 0.17], [0.22, 0.22, 0.24]])
c_corteza = PAL_ESTR[(tono * len(PAL_ESTR)).astype(int) % len(PAL_ESTR)] * (0.85 + 0.3 * tono2)[..., None]
fr = (f_estr / 15.0) % 1.0
borde_estr = suave(0.0, 0.12, fr) * (1 - suave(0.88, 1.0, fr))   # cada estrato es una losa con canto
alt += (0.9 * borde_estr + 0.25 * fbm(10, 3, 18) + 0.08 * grano) * (Yw < CUEVAS)
base += c_corteza * (Yw < CUEVAS)[..., None]
# cuevas: roca azulada; huecos grandes con fondo oscuro, estalactitas
c_cueva = np.array([0.10, 0.13, 0.19])
en_cuevas = (Yw >= CUEVAS) & (Yw < MANTO)
hueco_n = gaussian_filter(fbm(38, 4, 5), (2 * ESC, 6 * ESC))
dentro = suave(CUEVAS + 10, CUEVAS + 40, Yw) * (1 - suave(MANTO - 40, MANTO - 10, Yw))
hueco = (hueco_n > 0.6 - 0.14 * dentro) & en_cuevas & (dentro > 0.05)
# estalactitas y estalagmitas: puntas que cuelgan del techo y suben del piso de cada hueco
def _corrida(m):
    r = np.zeros(m.shape); acc = np.zeros(m.shape[1])
    for y in range(m.shape[0]):
        acc = (acc + 1) * m[y]; r[y] = acc
    return r
arr = _corrida(hueco); aba = _corrida(hueco[::-1])[::-1]
pic = np.random.default_rng(77)
fase = np.cumsum(pic.uniform(0.25, 0.9, W)) / ESC
punta = np.abs(np.sin(fase)) ** 6 * (0.3 + 0.7 * zoom(pic.random(W // (8 * ESC) + 4), 8 * ESC, order=1)[:W])
hueco = hueco & (arr > punta * 16 * ESC) & (aba > punta[::-1] * 9 * ESC)
# estalactitas: el borde superior de cada hueco se alarga hacia abajo en puntas
gotas = fbm(2.5, 2, 6)
alt += (0.35 * detalle + 0.6 * fbm(14, 3, 7) + 0.05 * grano) * en_cuevas
base += c_cueva * en_cuevas[..., None]
# manto: roca oscura rojiza, con venas de magma
en_manto = (Yw >= MANTO) & (Yw < NUCLEO)
c_manto = np.array([0.16, 0.06, 0.05])
alt += (0.35 * detalle + 0.7 * fbm(20, 3, 8)) * en_manto
base += c_manto * en_manto[..., None]
vn = fbm(26, 5, 9)
vena = np.exp(-((vn - 0.5) / 0.018) ** 2) * suave(MANTO, MANTO + 80, Yw) * (Yw < NUCLEO + 20)
vena2 = np.exp(-((fbm(12, 4, 10) - 0.5) / 0.012) ** 2) * suave(MANTO + 60, NUCLEO, Yw) * (Yw < NUCLEO + 20)
magma = np.clip(vena + 0.7 * vena2, 0, 1.5)
# núcleo: borde de una esfera enorme y brillante; superficie fundida
en_nucleo = Yw >= NUCLEO
turb = fbm(16, 5, 11)
nucleo_e = suave(NUCLEO - 6, NUCLEO + 120, Yw) * (0.55 + 0.6 * turb)

# ---- superficie y cielo ----
cielo = Yw < SUP
# ruinas: siluetas de edificios rotos sobre la línea del suelo
suelo_y = SUP + (fbm(60, 3, 12)[0] - 0.5) * 6
sil = np.zeros(W)
x = 0
while x < W:
    ancho = rng.integers(10, 34) * ESC
    alto = rng.integers(4, 34) * ESC if rng.random() < 0.75 else rng.integers(1, 4) * ESC
    perfil = alto + (rng.random(ancho) * 3 * ESC).astype(int) * (rng.random() < 0.6)
    # techo roto: una muesca diagonal
    if rng.random() < 0.6:
        k = rng.integers(ancho // 3, ancho)
        perfil[k:] = (perfil[k:] - np.linspace(0, alto * 0.6, ancho - k)).astype(int)
    sil[x:x + ancho] = perfil[:max(0, min(ancho, W - x))]
    x += ancho + rng.integers(0, 6) * ESC
sil[np.abs(xx[0] - BX * ESC) < 34 * ESC] = 0      # el rayo ya abrió el cráter
ruinas = (yy > (suelo_y * ESC - sil)[None, :]) & (Y < SUP + 12)

# ---- el rayo y el túnel ----
dx = np.abs(X - BX)
ancho_tunel = 8 + 4 * fbm(30, 3, 13) + 3 * suave(MANTO, NUCLEO, Y)
tunel = dx < ancho_tunel
borde_t = np.exp(-((dx - ancho_tunel) / 2.2) ** 2)          # roca fundida en la pared del túnel
grietas_n = fbm(22, 5, 14)
grieta = np.exp(-((grietas_n - 0.5) / 0.008) ** 2) * np.exp(-np.maximum(dx - ancho_tunel, 0) / 12) * (Y > SUP)

# ---- iluminación ----
alt = alt - gaussian_filter(hueco.astype(float), 2.5 * ESC) * 1.6   # el labio de roca se curva hacia el hueco
gy, gx = np.gradient(gaussian_filter(alt, 0.8 * ESC))
nrm = np.stack([-gx * 9, -gy * 9, np.ones_like(alt)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
Lx = (BX - X); Lz = np.full_like(X, 26.0)
Ln = np.stack([Lx, np.zeros_like(X), Lz], -1); Ln /= np.linalg.norm(Ln, axis=-1, keepdims=True)
dif = np.clip((nrm * Ln).sum(-1), 0, 1)
caida = 1.0 / (1 + (dx / 48) ** 2)
col_rayo = np.array([1.0, 0.35, 0.55])                     # rayo de la nave: rojo magenta con centro blanco
luz = dif[..., None] * caida[..., None] * col_rayo * 2.2
# luz del magma (resplandor que ilumina la roca vecina)
brillo_magma = gaussian_filter(magma, 5 * ESC) * 2.5
luz += (brillo_magma * dif)[..., None] * np.array([1.0, 0.4, 0.1])
# luz ambiente por profundidad: azul oscuro arriba, rojo abajo
prof = np.clip((Y - CORTEZA) / (NUCLEO - CORTEZA), 0, 1)[..., None]
amb = (1 - prof) * np.array([0.10, 0.14, 0.26]) + prof * np.array([0.45, 0.10, 0.06])
luz += amb * (0.6 + 1.0 * dif[..., None])
lin = base * luz
# cuevas: los huecos son más oscuros, con fondo lejano y luz azul fría filtrada
lab_in = gaussian_filter(hueco.astype(float), 3 * ESC)
borde_luz = 0
# pared del fondo de la cueva: otra roca, más lejos y más oscura, con su propio relieve
alt2 = fbm(20, 3, 15)
g2y, g2x = np.gradient(gaussian_filter(alt2, 1.0 * ESC))
n2 = np.stack([-g2x * 7, -g2y * 7, np.ones_like(alt2)], -1); n2 /= np.linalg.norm(n2, axis=-1, keepdims=True)
dif2 = np.clip((n2 * Ln).sum(-1), 0, 1)
fondo_cueva = c_cueva * 1.0 * (amb * (0.4 + 0.6 * dif2[..., None]) + (dif2 * caida * 0.9)[..., None] * col_rayo)
fondo_cueva *= (0.45 + 0.55 * (1 - lab_in))[..., None]       # sombra de contacto junto al borde
lin = np.where(hueco[..., None], fondo_cueva, lin)
lin += (borde_luz * (~hueco))[..., None] * col_rayo * 0.0
# borde de los huecos: algo más claro (labio de roca) y estalactitas oscuras colgando del techo del hueco
lab = gaussian_filter(hueco.astype(float), 1.2 * ESC)
lin += ((lab > 0.15) & (lab < 0.6) & ~hueco)[..., None] * np.array([0.012, 0.018, 0.03])
# cristales cian en las cuevas (puntos que brillan)
crist = (fbm(2, 2, 16) > 0.985) & en_cuevas & ~hueco & (lab > 0.05)
lin += crist[..., None] * np.array([0.2, 0.8, 1.0]) * 0.9
# magma
lin += magma[..., None] * np.array([3.0, 0.9, 0.18])
# núcleo
celdas = np.abs(fbm(9, 4, 19) - 0.5) * 2
nuc = nucleo_e[..., None] * (np.array([1.6, 0.35, 0.06]) + (1 - celdas)[..., None] ** 3 * np.array([2.6, 1.4, 0.4]))
nuc += np.exp(-((Yw - NUCLEO - 4) / 5) ** 2)[..., None] * np.array([2.5, 1.2, 0.4])
lin = np.where(en_nucleo[..., None], lin * (1 - suave(NUCLEO, NUCLEO + 40, Yw))[..., None] + nuc, lin)
# cielo rojo de incendios con humo, detrás de las ruinas
humo = fbm(22, 5, 17)
cielo_c = (np.array([0.02, 0.02, 0.05]) + (Y / SUP)[..., None] ** 2 * np.array([0.35, 0.07, 0.03]) * (0.6 + humo[..., None]))
cielo_c *= (0.7 + 0.6 * humo)[..., None]
lin = np.where(cielo[..., None] & ~ruinas[..., None], cielo_c, lin)
lin = np.where(ruinas[..., None], np.array([0.012, 0.01, 0.014]) + (caida[..., None] * col_rayo * 0.05), lin)
# túnel: hueco negro-rojizo por donde baja el rayo, con paredes fundidas y grietas que brillan
lin = np.where((tunel & (Y > SUP - 4))[..., None], np.array([0.05, 0.01, 0.02]), lin)
lin += (borde_t * (Y > SUP - 4))[..., None] * np.array([1.3, 0.35, 0.08])
lin += grieta[..., None] * np.array([1.8, 0.45, 0.1])
# el rayo: núcleo blanco, halo magenta; chispas y escombros que suben
nuc_r = np.exp(-(dx / 2.2) ** 2); halo_r = np.exp(-(dx / 7.0) ** 2)
pulso = 0.85 + 0.15 * np.sin(Y / 9.0)
lin += (nuc_r * pulso)[..., None] * np.array([4.0, 3.4, 3.8]) + (halo_r * 0.8)[..., None] * col_rayo
for _ in range(160):
    py = rng.uniform(SUP - 20, NUCLEO); px = BX + rng.normal(0, 5)
    largo = rng.uniform(3, 10)
    c = np.array([2.2, 0.8, 0.25]) if rng.random() < 0.7 else np.array([2.0, 1.4, 1.8])
    comun.trazo(lin, px * ESC, py * ESC, (px + rng.normal(0, 1.5)) * ESC, (py - largo) * ESC, c * rng.uniform(0.3, 1.0), ancho=1)

lin = comun.halo(lin, umbral=0.7, radios=(1 * ESC, 4 * ESC, 14 * ESC), fuerza=0.55)
img = np.clip(comun.a_srgb(lin), 0, 1)
from PIL import Image
Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(OUT, "franja.png"))
peq = genesis.reducir(img, W1, H1)
genesis.guardar(os.path.join(OUT, "franja_320.png"), peq)
# tres cuadros a distintas alturas (lo que la cámara ve al bajar) en Genesis
cuadros = []
for k, y0 in enumerate([0, 300, 728]):
    c = peq[y0:y0 + comun.H]
    g = genesis.a_genesis(c, fuerza=0.06, negro=0.02)
    pant = comun.formato_cine(g["prev"])
    genesis.guardar(os.path.join(OUT, f"genesis_{k}.png"), pant)
    genesis.guardar(os.path.join(OUT, f"genesis_{k}_x3.png"), pant, 3)
    print("cuadro", k, "tiles", g["tiles"])
    cuadros.append(g["prev"])
# hoja de prueba: la franja completa pasada por tramos a la Genesis
tira = np.zeros((H1, W1, 3))
for y0 in range(0, H1, comun.H):
    c = peq[y0:y0 + comun.H]
    tira[y0:y0 + len(c)] = genesis.a_genesis(c, fuerza=0.06, negro=0.02)["prev"]
genesis.guardar(os.path.join(OUT, "franja_genesis.png"), tira)
