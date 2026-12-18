#!/usr/bin/env python3
"""Intro, escena nueva (El pulso llega a ellos): muy lejos de la Tierra, junto a un agujero negro, la nave nodriza
espera. El pulso azul de SERA llega como un hilo de luz desde la izquierda; la nave lo detecta y sus bahías se
encienden en rojo. A lo lejos se ve la galaxia de Andrómeda.

El agujero negro se calcula con numpy: cada píxel es un rayo de luz que se curva por la gravedad (geodésica nula de
Schwarzschild, integrada paso a paso). Así salen solos el anillo de fotones, el disco que se ve por encima y por
debajo de la sombra, y el lado que se acerca más brillante (efecto Doppler). La nave sale de Blender (tools/intro/nave.py)
con fondo transparente, iluminada por el disco desde atrás, y se compone encima.

Uso: python3 tools/intro/esc_agujero.py SALIDA_DIR [muestras] [escala]
"""
import sys, os, math
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d")); sys.path.insert(0, AQUI)
import comun, genesis

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/agujero"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ESC = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(OUT, exist_ok=True)
RW, RH = int(comun.W * ESC), int(comun.H * ESC)


# ------------------------------------------------------------------ agujero negro (numpy)
def _norm(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def ruido_valor(x, y, semilla=0):
    """Ruido de valor 2D suave (interpolado) para la textura del disco."""
    rng = np.random.default_rng(semilla)
    T = rng.random((256, 256))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = T[xi % 256, yi % 256]; b = T[(xi + 1) % 256, yi % 256]
    c = T[xi % 256, (yi + 1) % 256]; d = T[(xi + 1) % 256, (yi + 1) % 256]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fondo(d, A=(-0.55, 1.0, 0.22)):
    """Cielo para los rayos que escapan: estrellas, polvo tenue y Andrómeda."""
    h, w = d.shape[:2]
    col = np.zeros(d.shape)
    # estrellas: celdas en coordenadas esféricas, una estrella por celda con probabilidad
    th = np.arctan2(d[..., 1], d[..., 0]); ph = np.arcsin(np.clip(d[..., 2], -1, 1))
    for escala, dens, brillo in [(900, 0.02, 0.8), (350, 0.04, 1.4), (120, 0.05, 1.2)]:
        u, v = th / math.pi * escala, ph / math.pi * escala
        iu, iv = np.floor(u), np.floor(v)
        hsh = np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453
        hsh -= np.floor(hsh)
        hsh2 = np.sin(iu * 39.346 + iv * 11.135) * 24634.6345; hsh2 -= np.floor(hsh2)
        on = hsh < dens
        dx, dy = u - iu - 0.5 - (hsh2 - 0.5) * 0.6, v - iv - 0.5
        r2 = dx * dx + dy * dy
        s = np.exp(-r2 * 60) * on * brillo * (0.4 + hsh2)
        tinte = np.stack([1.0 - 0.3 * hsh2, 0.95 * np.ones_like(hsh2), 0.8 + 0.3 * hsh2], -1)
        col += s[..., None] * tinte
    # polvo de la Vía Láctea (banda diagonal)
    banda = np.exp(-((d[..., 2] + 0.35 * d[..., 0]) / 0.25) ** 2)
    n = ruido_valor((th + 4) * 30, (ph + 2) * 30, 3) * 0.6 + ruido_valor((th + 4) * 90, (ph + 2) * 90, 4) * 0.4
    col += (banda * np.clip(n - 0.35, 0, 1) * 0.035)[..., None] * np.array([0.6, 0.5, 0.75])
    # Andrómeda: espiral vista de canto, elipse con núcleo brillante
    A = _norm(np.array(A, float))
    e1 = _norm(np.cross(A, [0, 0, 1])); e2 = np.cross(e1, A)
    rot = math.radians(32)
    a1, a2 = math.cos(rot) * e1 + math.sin(rot) * e2, -math.sin(rot) * e1 + math.cos(rot) * e2
    pa, pb = (d @ a1) / 0.09, (d @ a2) / 0.025
    rr = np.sqrt(pa * pa + pb * pb)
    frente = (d @ A) > 0.9
    brazos = 0.55 + 0.45 * np.sin(rr * 9 + np.arctan2(pb, pa) * 2)
    gal = (np.exp(-rr * 2.2) * brazos * 0.9 + np.exp(-rr * 9) * 2.5) * frente
    col += gal[..., None] * np.array([1.0, 0.85, 0.7])
    return col


def color_disco(r, phi, g):
    """Brillo y color del disco en el radio r (en radios de Schwarzschild), ángulo phi y corrimiento g."""
    t = np.clip((r - 2.6) / (13 - 2.6), 0, 1)
    caliente = np.stack([np.ones_like(t), 0.85 - 0.55 * t, 0.6 - 0.6 * t ** 0.5], -1)
    # bandas en espiral y grumos
    u = np.log(r) * 6 - phi * 1.0
    tex = 0.55 + 0.12 * np.sin(u * 7) + 0.5 * (ruido_valor(phi * 18, r * 4, 1) - 0.5) + \
        0.25 * (ruido_valor(phi * 60, r * 14, 2) - 0.5)
    i = (1 - t) ** 1.6 * np.clip(tex, 0.05, 1.5) * 2.2
    i *= np.clip(1 - np.exp(-(r - 2.6) * 3), 0, 1)            # borde interior suave
    i *= np.clip((13 - r) / 3, 0, 1)                           # borde exterior suave
    i *= g ** 3
    return caliente * i[..., None]


def agujero(w, h, fov=40.0, cam=(0.0, -44.0, 5.0), mira=(-9.0, 0.0, 0.5)):
    cam = np.array(cam, float); f = _norm(np.array(mira) - cam)
    der = _norm(np.cross(f, [0, 0, 1])); arr = np.cross(der, f)
    xs = (np.arange(w) + 0.5) / w * 2 - 1
    ys = ((np.arange(h) + 0.5) / h * 2 - 1) * h / w
    t = math.tan(math.radians(fov) / 2)
    X, Y = np.meshgrid(xs * t, -ys * t)
    d = _norm(f + X[..., None] * der + Y[..., None] * arr).reshape(-1, 3)
    p = np.repeat(cam[None], d.shape[0], 0)
    v = d.copy()
    h2 = np.sum(np.cross(p, v) ** 2, -1)
    vivo = np.ones(len(p), bool)
    col = np.zeros((len(p), 3)); transp = np.ones(len(p))
    fin_dir = v.copy()
    for paso in range(900):
        idx = np.nonzero(vivo)[0]
        if len(idx) == 0: break
        pp, vv = p[idx], v[idx]
        r = np.linalg.norm(pp, axis=-1)
        dt = np.clip(0.08 * r, 0.03, 1.5)[:, None]
        # integración de velocidad-Verlet con la aceleración efectiva de los fotones: a = -1.5 h² p / r⁵
        a = -1.5 * h2[idx, None] * pp / r[:, None] ** 5
        vm = vv + a * dt * 0.5
        pn = pp + vm * dt
        rn = np.linalg.norm(pn, axis=-1)
        an = -1.5 * h2[idx, None] * pn / rn[:, None] ** 5
        vn = vm + an * dt * 0.5
        # cruce del plano del disco (z=0)
        cruza = np.sign(pp[:, 2]) != np.sign(pn[:, 2])
        if cruza.any():
            k = idx[cruza]
            s = pp[cruza, 2] / (pp[cruza, 2] - pn[cruza, 2])
            q = pp[cruza] + (pn[cruza] - pp[cruza]) * s[:, None]
            rq = np.linalg.norm(q[:, :2], axis=-1)
            en = (rq > 2.6) & (rq < 13.5)
            if en.any():
                q2, rq2, kk = q[en], rq[en], k[en]
                phi = np.arctan2(q2[:, 1], q2[:, 0])
                # velocidad orbital (giro antihorario visto desde arriba) y corrimiento Doppler + gravitatorio
                vel = np.sqrt(0.5 / rq2)[:, None] * np.stack([-np.sin(phi), np.cos(phi), np.zeros_like(phi)], -1)
                dirf = -_norm(vn[cruza][en])
                g = np.sqrt(np.clip(1 - 1 / rq2, 0.05, 1)) / (1 - np.sum(vel * dirf, -1)) * np.sqrt(1 - np.sum(vel * vel, -1))
                c = color_disco(rq2, phi, g)
                alfa = np.clip(np.max(c, -1) * 3.0, 0, 0.97)
                col[kk] += c * transp[kk, None]
                transp[kk] *= 1 - alfa
        p[idx], v[idx] = pn, vn
        caido = rn < 1.0
        escapo = (rn > 80) | (paso == 899)
        vivo[idx[caido]] = False; transp[idx[caido]] = 0
        vivo[idx[escapo]] = False; fin_dir[idx[escapo]] = _norm(vn[escapo])
    cielo = fondo(fin_dir.reshape(h, w, 3), f - 0.24 * der - 0.12 * arr).reshape(-1, 3)
    col += cielo * transp[:, None]
    return col.reshape(h, w, 3)


# ------------------------------------------------------------------ nave (Blender)
def render_nave(ruta):
    import bpy
    from mathutils import Vector
    import bl, nave
    bl.nueva_escena()
    bl.configurar_render(MUESTRAS, RW, RH, exposicion=0.3, look="AgX - Punchy")
    mundo = bpy.data.worlds.new("w"); bpy.context.scene.world = mundo
    mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.004, 0.008, 1)
    col = bl.coleccion("nave")
    obs, bocas = nave.construir(col, L=1.0, bahias_fuerza=40.0)
    nave.colocar(obs, (0, 0, 0), (0, 0, math.radians(215)), 1.0)
    # el disco ilumina desde atrás a la derecha (naranja); luz de las estrellas fría desde arriba a la izquierda
    comun.sol(bl, (0.85, 0.5, 0.05), energia=14.0, color=(1.0, 0.55, 0.25), angulo=0.25)
    comun.sol(bl, (-0.5, -0.6, 0.65), energia=7.0, color=(0.6, 0.72, 1.0), angulo=0.3)
    CAM = Vector((0.9, -3.9, 1.9))
    bl.camara(tuple(CAM), comun.mirar(CAM, (0.75, 0.15, -0.05)), lente=32)
    bl.actualizar()
    bl.render(ruta, transparente=True)


ruta_nave = os.path.join(OUT, "nave.png")
if not os.path.exists(ruta_nave) or "--nave" in sys.argv:
    render_nave(ruta_nave)
    if "--solo-nave" in sys.argv: sys.exit()
ruta_bh = os.path.join(OUT, "agujero.npy")
if os.path.exists(ruta_bh) and "--bh" not in sys.argv:
    bh = np.load(ruta_bh)
else:
    bh = agujero(RW, RH)
    np.save(ruta_bh, bh)

lin = bh.copy()
# el pulso: un hilo azul que llega desde la izquierda y termina en la nave, con un frente más brillante
nv = comun.leer_png(ruta_nave)
alfa = nv[..., 3:4]
nave_lin = comun.a_lineal(nv[..., :3])
lin = lin * (1 - alfa) + nave_lin * alfa
ys, xs = np.nonzero(alfa[..., 0] > 0.5)
ax, ay = xs[ys.argmin()], ys.min()            # punta de las antenas del lomo
x0, y0 = -10, RH * 0.06
# FASE (para animar): avance del hilo de 0 a 1 y después tamaño de los anillos; sin FASE, la imagen aprobada
FASE = os.environ.get("FASE")
avance, anillo = (1.0, 1.0)
if FASE is not None:
    f = float(FASE)
    avance, anillo = (min(f, 1.0), max(f - 1.0, 0.0))
xa, ya = x0 + (ax - x0) * avance, y0 + (ay - y0) * avance
for ancho, fuerza in [(2.0, 0.35), (1.0, 1.6)]:
    comun.trazo(lin, x0, y0, xa, ya, (0.25 * fuerza, 0.65 * fuerza, 1.0 * fuerza), ancho=ancho)
yy, xx = np.mgrid[0:RH, 0:RW]
if avance < 1.0:
    # el frente del pulso: un punto brillante en la punta del hilo
    dp = np.hypot(xx - xa, yy - ya)
    lin += (np.exp(-(dp / (2.5 * ESC)) ** 2) * 2.5)[..., None] * np.array([0.4, 0.8, 1.0])
# el pulso toca la antena: un anillo de luz azul
d = np.hypot(xx - ax, yy - ay)
if anillo > 0:
    for r, f in [(6 * ESC * anillo, 0.9), (13 * ESC * anillo, 0.35)]:
        lin += (np.exp(-((d - r) / (0.7 * ESC)) ** 2) * f)[..., None] * np.array([0.3, 0.7, 1.0]) * (d < r * 1.3)[..., None]
lin = comun.halo(lin, umbral=0.7, radios=(1 * ESC, 4 * ESC, 14 * ESC), fuerza=0.6)
img = comun.vineta(comun.a_srgb(lin), 0.3)
from PIL import Image
Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, "post.png"))
peq = genesis.reducir(np.clip(img, 0, 1), comun.W, comun.H)
if FASE is not None:
    genesis.guardar(os.path.join(OUT, f"cuadro_f{FASE}.png"), peq)
    sys.exit()
genesis.guardar(os.path.join(OUT, "cuadro.png"), peq)
g = genesis.a_genesis(peq, fuerza=0.05, negro=0.02)
pant = comun.formato_cine(g["prev"])
genesis.guardar(os.path.join(OUT, "genesis.png"), pant)
genesis.guardar(os.path.join(OUT, "genesis_x3.png"), pant, 3)
print("tiles", g["tiles"])
