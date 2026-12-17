#!/usr/bin/env python3
"""Hoja de aprobación de los 5 enemigos del nivel 1 (imágenes fijas, sin animar).

Lee los renders de blender_nivel1.py (160 px por metro, fondo transparente), los baja a la escala del juego
(40 px por metro), los recorta a múltiplos de 8 y los pasa a sprites de Genesis con UNA paleta de 15 colores
compartida por los cinco (PAL1, la de los enemigos en las salas normales). Revisa el armado: el cuerpo de cada
enemigo es una sola pieza; lo que va suelto (el haz del rastreador y las esporas de la vaina) son disparos, sprites
aparte. Cuenta tiles de 8x8 y piezas de 32x32.

Uso: python3 tools/enemigos/hoja_nivel1.py RENDERS SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
sys.path.insert(0, os.path.join(AQUI, "..", "art"))
sys.path.insert(0, os.path.join(AQUI, "..", "jefes"))
import conv, sera, sera3d
from jefe_planos import sin_motas, sin_sueltos
from estrella2_fija import nitidez, preparar

D = sys.argv[1] if len(sys.argv) > 1 else "/tmp/enem"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/enem/hoja.png"
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
F = ImageFont.truetype(FUENTE, 15); FB = ImageFont.truetype(FUENTE.replace("Sans", "Sans-Bold"), 18)
FC = ImageFont.truetype(FUENTE, 13)

ENEM = [("rastreador", "Rastreador", "dron que vuela; barre el piso con su haz"),
        ("roedor", "Roedor de cables", "muerde cables; cola con aguijón"),
        ("maniqui", "Maniquí poseído", "igual a SERA, oscuro, con luz roja"),
        ("vaina", "Vaina centinela", "en la pared; escupe esporas"),
        ("soldado", "Soldado de asalto", "invasor armado; dispara en ráfagas")]


def poseido():
    """El maniquí poseído es el mismo cuerpo de SERA (mismo modelo y sprite) con carcasa oscura y la luz roja de
    los invasores en el visor, el núcleo y las uniones. Se dibuja con sera3d en el paso de caminar."""
    L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
    g = lambda r, gg, b: (L[r], L[gg], L[b])
    P = list(sera.PAL_A)
    P[sera.G1], P[sera.G2], P[sera.G3] = g(0, 0, 0), g(1, 0, 1), g(1, 1, 1)
    P[sera.CR_D], P[sera.CR], P[sera.CR_L] = g(1, 0, 2), g(2, 1, 3), g(3, 2, 4)
    P[sera.CY_D], P[sera.CY], P[sera.CY_L] = g(3, 0, 0), g(7, 0, 0), g(7, 4, 3)
    P[sera.GD_D], P[sera.GD], P[sera.CORE] = g(2, 0, 0), g(5, 1, 0), g(7, 1, 0)
    P[14], P[15] = g(2, 1, 1), g(4, 0, 0)
    spr = sera3d.dibujar(sera.camina(3))
    lut = np.array(P, float) / 255.0
    rgb, m = lut[spr], spr > 0
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    hh, ww = (y1 - y0 + 7) // 8 * 8, (x1 - x0 + 7) // 8 * 8
    oy, ox = hh - (y1 - y0), (ww - (x1 - x0)) // 2
    R_ = np.zeros((hh, ww, 3)); M_ = np.zeros((hh, ww), bool)
    R_[oy:, ox:ox + x1 - x0] = rgb[y0:y1, x0:x1]; M_[oy:, ox:ox + x1 - x0] = m[y0:y1, x0:x1]
    a = np.dstack([(R_ * 255).astype(np.uint8), (M_ * 255).astype(np.uint8)])
    big = Image.fromarray(a).resize((ww * 4, hh * 4), Image.NEAREST)
    return big, R_, M_


def cargar(nom):
    if nom == "maniqui": return poseido()
    im = Image.open(os.path.join(D, nom + ".png")).convert("RGBA")
    big = im
    w, h = im.size
    f = 4 if nom == "soldado" else 3        # bichos a 53 px/m: más grandes que en la vida real y con más detalle
    im = im.resize((w // f, h // f), Image.BOX)
    a = np.asarray(im).astype(float) / 255
    al = a[..., 3]
    rgb = np.where(al[..., None] > 0.02, a[..., :3] / np.maximum(al[..., None], 1e-3), 0)
    rgb = preparar(nitidez(np.clip(rgb, 0, 1), 0.6), exp=1.2, gamma=0.95, sat=1.15)
    # mediana 3x3: quita el granito de las texturas sin comerse los bordes (el sprite chico se ve limpio)
    from PIL import ImageFilter
    if os.environ.get("MEDIANA", "0") == "1":
        rgb = np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3))) / 255.0
    m = al > 0.45
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    hh, ww = (y1 - y0 + 1 + 7) // 8 * 8, (x1 - x0 + 2 + 7) // 8 * 8   # un píxel de margen para el contorno
    oy, ox = hh - (y1 - y0), (ww - (x1 - x0)) // 2      # apoyado abajo y centrado
    R = np.zeros((hh, ww, 3)); M = np.zeros((hh, ww), bool)
    R[oy:, ox:ox + x1 - x0] = rgb[y0:y1, x0:x1]; M[oy:, ox:ox + x1 - x0] = m[y0:y1, x0:x1]
    return big, R, M


def componentes(m):
    """Piezas conectadas (8 vecinos) de la máscara, de mayor a menor."""
    visto = np.zeros_like(m); out = []
    h, w = m.shape
    for y0, x0 in zip(*np.nonzero(m)):
        if visto[y0, x0]: continue
        pila, comp = [(y0, x0)], []; visto[y0, x0] = True
        while pila:
            y, x = pila.pop(); comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    v, u = y + dy, x + dx
                    if 0 <= v < h and 0 <= u < w and m[v, u] and not visto[v, u]:
                        visto[v, u] = True; pila.append((v, u))
        out.append(comp)
    return sorted(out, key=len, reverse=True)


datos = {n: cargar(n) for n, _, _ in ENEM}
# disparos: lo que no toca el cuerpo es un sprite aparte (esporas); el cuerpo queda en una sola pieza
disparos = {}
for n in datos:
    big, R, M = datos[n]
    comps = componentes(M)
    cuerpo = np.zeros_like(M)
    for y, x in comps[0]: cuerpo[y, x] = True
    resto = M & ~cuerpo
    grandes = [c for c in comps[1:] if len(c) >= 6]       # esporas de verdad; lo demás era ruido del borde
    if n != "vaina": grandes = []                        # el cable que muerde el roedor es del escenario, no del sprite
    sueltos = np.zeros_like(M)
    for c in grandes:
        for y, x in c: sueltos[y, x] = True
    disparos[n] = sueltos
    datos[n] = (big, R, cuerpo)

# paleta compartida (PAL1), hecha a mano: contorno, rampa de quitina fría, rampa de rojo de los invasores y hueso
L8 = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
PAL1 = ["000","101","102","212","213","324","435","657","200","400","610","721","753","433","765"]
pal = np.array([[L8[int(ch)] for ch in t] for t in PAL1], float) / 255.0
CONTORNO = 1          # índice 1 = negro
sprites = {}
def crecer(m):
    g = m.copy()
    g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    return g
for n, (big, R, M) in datos.items():
    mm = M | disparos[n]
    i, _ = conv.plano_multi(R, [pal], 999, 0.0, alfa=mm.astype(float))
    if n != "maniqui":
        i = sin_motas(i, 2)
        # luz de contorno: el borde de arriba y de atrás sube dos tonos en la rampa de quitina (2..7), así la
        # forma se lee aunque el sprite sea chico
        arriba = M & ~np.roll(M, 1, 0); izq = M & ~np.roll(M, 1, 1)
        quit = (i >= 2) & (i <= 6)
        i = np.where((arriba | izq) & quit, np.minimum(i + 2, 7), i)
        i = np.where(crecer(M) & ~mm, CONTORNO, i)      # contorno negro de un píxel alrededor del cuerpo
    sprites[n] = i
    datos[n] = (big, R, crecer(M) if n != "maniqui" else M)

# el haz del rastreador: sprite aparte, un cono rojo dibujado a mano con los rojos de la paleta
P = conv.a_rgb(np.arange(16)[None], [pal])[0]
rojos = sorted(range(1, 16), key=lambda k: -(P[k][0] - max(P[k][1], P[k][2])))[:3]
rojos = sorted(rojos, key=lambda k: P[k].sum())          # oscuro, medio, claro
haz = np.zeros((48, 16), int)
for y in range(48):
    a = 2 + y * 5 // 47
    for x in range(8 - a, 8 + a):
        d = abs(x - 7.5) / a
        haz[y, x] = rojos[2] if d < 0.3 else rojos[1] if d < 0.7 else rojos[0]
    if y % 6 == 3: haz[y, 8 - a:8 + a] = np.where(haz[y, 8 - a:8 + a] == rojos[2], rojos[1], haz[y, 8 - a:8 + a])
haz = np.where(haz == 0, 0, haz)

# ---- cuentas
def cuentas(i):
    h, w = i.shape
    t = (i != 0).reshape(h // 8, 8, w // 8, 8).any((1, 3))
    bl = {(y // 32, x // 32) for y, x in zip(*np.nonzero(i))}
    return int(t.sum()), len(bl)

info = {}
for n in sprites:
    i = sprites[n]
    cuerpo = datos[n][2]
    cuerpo_i = np.where(cuerpo, i, 0)
    piezas = len(componentes(cuerpo_i != 0))
    info[n] = (i.shape[1], i.shape[0]) + cuentas(np.where(cuerpo, i, 0)) + (piezas,)
t_haz, s_haz = cuentas(haz)

# ---- hoja
COLW, MARG = 300, 20
ALTO_REN = 330
img = Image.new("RGB", (MARG * 2 + COLW * 5, 1120), (34, 34, 40))
dr = ImageDraw.Draw(img)
dr.text((MARG, 14), "Nivel 1, centro comercial: los 5 enemigos (imagen fija, sin animar)", font=FB, fill=(235, 235, 235))
dr.text((MARG, 40), "Arriba el modelo; en medio el sprite de Genesis x3 con la rejilla de tiles (8x8) y de piezas (32x32); "
        "abajo todos a tamaño real junto a SERA.", font=F, fill=(190, 190, 190))
dr.text((MARG, 60), "Los cinco comparten una paleta de 15 colores (PAL1). El cuerpo de cada uno es una sola pieza; "
        "el haz y las esporas son disparos aparte.", font=F, fill=(190, 190, 190))
FON = (58, 58, 66)
for k, (n, titulo, desc) in enumerate(ENEM):
    x0 = MARG + k * COLW
    big = datos[n][0]
    esc = min((COLW - 16) / big.width, ALTO_REN / big.height, 1.0)
    b = big.resize((int(big.width * esc), int(big.height * esc)), Image.LANCZOS)
    caja = Image.new("RGB", (COLW - 10, ALTO_REN + 10), FON)
    caja.paste(b, ((caja.width - b.width) // 2, caja.height - b.height - 5), b)
    img.paste(caja, (x0, 90))
    dr.text((x0, 440), titulo, font=FB, fill=(240, 240, 240))
    dr.text((x0, 464), desc, font=FC, fill=(185, 185, 185))
    i = sprites[n]
    rgb = conv.a_rgb(i, [pal])
    h, w = i.shape
    E = 3
    s = np.zeros((h, w, 3)); s[:] = np.array(FON) / 255
    s = np.where((i != 0)[..., None], rgb, s)
    S = Image.fromarray((s * 255).astype(np.uint8)).resize((w * E, h * E), Image.NEAREST)
    d2 = ImageDraw.Draw(S)
    for gx in range(0, w + 1, 8):
        d2.line([(gx * E, 0), (gx * E, h * E)], fill=(80, 80, 92) if gx % 32 else (120, 140, 170))
    for gy in range(0, h + 1, 8):
        d2.line([(0, gy * E), (w * E, gy * E)], fill=(80, 80, 92) if gy % 32 else (120, 140, 170))
    yy = 490
    img.paste(S, (x0, yy))
    if n == "rastreador":
        hr = conv.a_rgb(haz, [pal]); hs = np.zeros((48, 16, 3)); hs[:] = np.array(FON) / 255
        hs = np.where((haz != 0)[..., None], hr, hs)
        H3 = Image.fromarray((hs * 255).astype(np.uint8)).resize((16 * E, 48 * E), Image.NEAREST)
        img.paste(H3, (x0 + w * E + 12, yy))
        dr.text((x0 + w * E + 12, yy + 48 * E + 4), "haz 16x48", font=FC, fill=(185, 185, 185))
    ww, hh, t, p, piezas = info[n]
    lin = "%dx%d px, %d tiles, %d piezas de 32x32" % (ww, hh, t, p)
    dr.text((x0, yy + h * E + 6), lin, font=FC, fill=(200, 200, 200))
    dr.text((x0, yy + h * E + 24), "cuerpo en %d pieza%s" % (piezas, "" if piezas == 1 else "s"), font=FC,
            fill=(140, 220, 140) if piezas == 1 else (240, 120, 100))
    if disparos[n].any():
        nd = len(componentes(disparos[n]))
        dr.text((x0, yy + h * E + 42), "%d esporas (disparo aparte)" % nd, font=FC, fill=(185, 185, 185))

# ---- tira a escala real, x2, con SERA
spr = sera3d.dibujar(sera.quieto(0))
lut = np.array(sera.PAL_A, float) / 255.0
s_img, s_m = lut[spr], spr > 0
tira_w, tira_h = (img.width - 2 * MARG) // 2, 150
T = np.zeros((tira_h, tira_w, 3)); T[:] = np.array((50, 52, 60)) / 255
suelo = tira_h - 18
T[suelo:] = np.array((90, 86, 80)) / 255
def poner(rgb, m, x, ybase):
    h, w = m.shape
    y = ybase - h
    sub = T[y:y + h, x:x + w]
    T[y:y + h, x:x + w] = np.where(m[:, :sub.shape[1], None], rgb[:, :sub.shape[1]], sub)
x = 12
hs, ws = s_m.shape
poner(s_img, s_m, x, suelo + 2); x += ws + 14
for n, _, _ in ENEM:
    i = sprites[n]; h, w = i.shape
    if n == "vaina":   # la vaina va en una pared: la dibujamos sobre un pilar
        T[suelo - 70:suelo, x:x + 6] = np.array((90, 86, 80)) / 255
        poner(conv.a_rgb(i, [pal]), i != 0, x + 4, suelo - 20); x += w + 18; continue
    yb = suelo - 33 if n == "rastreador" else suelo + 1
    if n == "rastreador":   # el haz sale del emisor bajo el ojo y llega al piso (se dibuja debajo del dron)
        poner(conv.a_rgb(haz, [pal])[:44], (haz != 0)[:44], x + w * 3 // 4 - 8, suelo)
    poner(conv.a_rgb(i, [pal]), i != 0, x, yb)
    x += w + 14
Ti = Image.fromarray((T[:, :x + 4] * 255).astype(np.uint8))
Ti = Ti.resize((Ti.width * 2, Ti.height * 2), Image.NEAREST)
yt = 820
dr.text((MARG, yt), "A tamaño del juego (x2): SERA, rastreador con su haz, roedor, maniquí, vaina en la pared, soldado",
        font=F, fill=(220, 220, 220))
img.paste(Ti, (MARG, yt + 24))
pal8 = (conv.a_rgb(np.arange(16)[None], [pal])[0] * 255).astype(int)
for k in range(16):
    dr.rectangle([MARG + Ti.width + 30 + (k % 8) * 30, yt + 40 + (k // 8) * 30,
                  MARG + Ti.width + 56 + (k % 8) * 30, yt + 66 + (k // 8) * 30], fill=tuple(pal8[k]))
dr.text((MARG + Ti.width + 30, yt + 110), "PAL1 compartida (el 0 es transparente)", font=FC, fill=(185, 185, 185))
tot = sum(v[2] for v in info.values()) + t_haz + sum(int(np.ceil(disparos[n].sum() / 64)) for n in disparos)
dr.text((MARG + Ti.width + 30, yt + 132), "tiles de los cinco con disparos: unos %d" % tot, font=FC, fill=(185, 185, 185))
img.save(OUT)
for n in info: print(n, info[n])
print("haz", t_haz, s_haz, "total", tot)
# sprites sueltos para el repo
for n, i in sprites.items():
    rgb = conv.a_rgb(i, [pal]); a = (i != 0)
    Image.fromarray(np.dstack([(rgb * 255).astype(np.uint8), (a * 255).astype(np.uint8)])).save(
        os.path.join(os.path.dirname(OUT), "enemigo_%s.png" % n))
