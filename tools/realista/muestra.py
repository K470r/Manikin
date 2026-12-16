#!/usr/bin/env python3
"""Hoja de estilo realista: 3 zonas de muestra convertidas a lo que la Genesis muestra de verdad.

Cada zona se precalcula (trazador de rayos o relieve), se convierte con conv.py a tiles de 8x8 y paletas de la
Genesis (2 paletas de 15 colores compartidas por los planos A y B, cada tile elige la suya) y se arma la pantalla
desde esos tiles, con SERA encima. También un GIF corto con el paralaje (el plano B a media velocidad).

Uso: python3 tools/realista/muestra.py [--cache]   (--cache reusa los renders de /tmp/zN*.npy)"""
import os, sys, pickle, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
import conv

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ZONAS = [("recarga", "0. Sala de recarga", 0, 32), ("comercial", "1. Centro comercial", 1, 32), ("ciudad", "2. Ciudad destruida", 2, 24),
         ("militar", "3. Base militar destruida", 3, 24), ("selva", "4. Selva", 4, 30),
         ("cuevas", "5. Cuevas", 5, 38),
         ("inundadas", "6. Cuevas inundadas", 6, 38), ("magma", "7. Cavernas de magma", 7, 40),
         ("nucleo", "8. Núcleo abisal", 8, 34), ("nave", "9. Nave nodriza", 9, 32)]   # (módulo, nombre, n, piso)
PRES_B, PRES_A = 640, 640        # tiles de VRAM por plano (ver DISENO: Tamaño de los niveles)


def fuente(t):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, t)
    return ImageFont.load_default()


def render(mod, n, cache):
    """Devuelve (b, a, alfa_a, capas). capas: None, o dict con marcos (animación del plano B), bandas (scroll por
    filas) y regiones (rectángulos que cambian entre marcos)."""
    fb, fa, fl, fc = f"/tmp/z{n}b.npy", f"/tmp/z{n}a.npy", f"/tmp/z{n}al.npy", f"/tmp/z{n}capas.pkl"
    m = __import__("zona_" + mod)
    con_capas = hasattr(m, "fondo_b_capas")
    if cache and all(os.path.exists(f) for f in (fa, fl)) and os.path.exists(fc if con_capas else fb):
        a, al = np.load(fa), np.load(fl)
    else:
        a, al = m.sala_a()
        np.save(fa, a); np.save(fl, al)
        if con_capas: pickle.dump(m.fondo_b_capas(), open(fc, "wb"))
        else: np.save(fb, m.fondo_b())
    if con_capas:
        capas = pickle.load(open(fc, "rb"))
        return capas["marcos"][0], a, al, capas
    return np.load(fb), a, al, None


def sera():
    im = Image.open(os.path.join(ROOT, "res/sprite/sera.png"))
    pal = np.array(im.getpalette()[:48]).reshape(16, 3) / 255
    idx = np.array(im)[0:72, 0:64]
    return conv.ajustar(pal)[idx], idx > 0


def desplazar_b(rb, x, xb, bandas=None, t=0):
    """Plano B tal como lo deja la tabla de scroll por línea: cada fila con su velocidad y su deriva."""
    if not bandas:
        return np.roll(rb, -xb, axis=1)
    out = np.empty_like(rb)
    h = rb.shape[0]
    vel = np.full(h, 0.5); der = np.zeros(h); onda = np.zeros(h)
    for banda in bandas:
        y0, y1, f0, f1, d = banda[:5]
        r = np.arange(y0, y1)
        vel[y0:y1] = f0 + (f1 - f0) * (r - y0) / max(1, y1 - y0 - 1)
        der[y0:y1] = d
        if len(banda) > 5:       # ondas: cada línea se corre un poco según un seno (agua, calor)
            amp, per = banda[5]
            onda[y0:y1] = amp * np.sin(2 * np.pi * r / per + t * 0.21)
    for y in range(h):
        out[y] = np.roll(rb[y], -int(x * vel[y] + der[y] * t + onda[y]), axis=0)
    return out


def tinte_agua(pals):
    """Paletas bajo el agua: el motor las cambia por H-int en la línea del agua (solo cambia CRAM)."""
    return [conv.ajustar(np.clip(np.asarray(p) * np.array([0.4, 0.72, 0.78]) + np.array([0.0, 0.07, 0.1]), 0, 1))
            for p in pals]


def pantalla(ib, ia, pals, x, xb, spr=None, sx=0, sy=0, bandas=None, t=0, agua=None):
    w = 320
    def capa(pl):
        rb = conv.a_rgb(ib, pl); ra = conv.a_rgb(ia, pl)
        b = desplazar_b(rb, x, xb, bandas, t)[16:240, :w]
        a = ra[:, x:x + w]
        return np.where((ia[:, x:x + w] % 16 == 0)[..., None], b, a)
    scr = capa(pals)
    if agua is not None:
        bajo = capa(tinte_agua(pals))
        for y in range(agua, scr.shape[0]):          # bajo el agua los dos planos ondulan (scroll por línea)
            scr[y] = np.roll(bajo[y], int(round(1.6 * np.sin(y / 5.0 + t * 0.35))), axis=0)
        scr[agua] = scr[agua] * 0.5 + 0.5                       # la superficie: una línea clara
    if spr is not None:                                         # los sprites no ondulan, pero sí cambian de paleta
        s, m = spr
        h, ww = m.shape
        s = s.copy()
        if agua is not None and agua < sy + h:
            k = max(0, agua - sy)
            s[k:] = np.clip(s[k:] * np.array([0.4, 0.72, 0.78]) + np.array([0.0, 0.07, 0.1]), 0, 1)
        sub = scr[sy:sy + h, sx:sx + ww]
        scr[sy:sy + h, sx:sx + ww] = np.where(m[..., None], s, sub)
    return scr


def con_lluvia(scr, gotas, pos):
    """Sprites de lluvia encima de la pantalla (recortados al borde, como hace el VDP)."""
    out = scr.copy()
    H, W = out.shape[:2]
    for (x, y, k) in pos:
        rgb, m = gotas[k]
        sh, sw = m.shape
        x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + sw, W), min(y + sh, H)
        if x0 >= x1 or y0 >= y1: continue
        mm = m[y0 - y:y1 - y, x0 - x:x1 - x]
        out[y0:y1, x0:x1] = np.where(mm[..., None], rgb[y0 - y:y1 - y, x0 - x:x1 - x], out[y0:y1, x0:x1])
    return out


def animar_b(ib, capas, pals):
    """Convierte cada marco de la animación solo en sus regiones (tiles que el motor reescribe por DMA). Todos los
    marcos, el primero incluido, se convierten igual para que el borde de la región no se note."""
    if not capas:
        return [ib], 0
    marcos, extra = [], 0
    for img in capas["marcos"]:
        nuevo = ib.copy()
        for (y0, y1, x0, x1) in capas["regiones"]:
            n = (y1 - y0) * (x1 - x0) // 64
            q, nt = conv.plano_multi(img[y0:y1, x0:x1], pals, n, 0.06)
            nuevo[y0:y1, x0:x1] = q
            extra += nt
        marcos.append(nuevo)
    return marcos, extra


def main():
    cache = "--cache" in sys.argv
    elegidas = None
    if "--zonas" in sys.argv:
        elegidas = [int(v) for v in sys.argv[sys.argv.index("--zonas") + 1].split(",")]
    hoja_nombre = "estilo_realista.png"
    if "--hoja" in sys.argv:
        hoja_nombre = sys.argv[sys.argv.index("--hoja") + 1]
    f12, f14, f20 = fuente(12), fuente(14), fuente(20)
    S = 2
    filas = []
    gifs = []
    spr = sera()
    for mod, nombre, n, piso in ZONAS:
        if elegidas and n not in elegidas: continue
        b, a, al, capas = render(mod, n, cache)
        zm = __import__("zona_" + mod)
        gotas = zm.gota_sprites() if capas and capas.get("lluvia") else None
        destellos = set()
        for (t0, dur) in (capas or {}).get("destellos", []):
            destellos |= set(range(t0, t0 + dur))
        pals = conv.paletas_conjuntas([(b, None), (a, al)], 2, comun=getattr(zm, "COMUN", 6),
                                       oscuro_gris=getattr(zm, "OSCURO_GRIS", True))
        ib, nb = conv.plano_multi(b, pals, PRES_B, 0.06)
        ia, na = conv.plano_multi(a, pals, PRES_A, 0.06, alfa=al)
        ibs, n_anim = animar_b(ib, capas, pals)
        bandas = capas["bandas"] if capas else None
        agua = (capas or {}).get("agua")
        scr = pantalla(ib, ia, pals, 96, 48, spr, 150, 224 - piso - 72 + 3, bandas, agua=agua)
        if gotas: scr = con_lluvia(scr, gotas, zm.lluvia(0))
        filas.append((nombre, scr, a, b, al, pals, nb, na))
        xs = list(range(0, 192, 4)); xs += xs[::-1]
        cuadros = []
        for i, x in enumerate(xs):                  # un cuadro del GIF = 3 de la consola
            t = i * 3
            pl = [np.clip(p * 1.9 + 0.1, 0, 1) for p in pals] if i in destellos else pals   # relámpago
            c = pantalla(ibs[(t // 5) % len(ibs)], ia, pl, x, x // 2, bandas=bandas, t=t, agua=agua)
            if gotas: c = con_lluvia(c, gotas, zm.lluvia(t))
            cuadros.append(conv.png(c))
        if capas:
            print(f"{mod}: {len(ibs)} marcos de animación, {n_anim} tiles extra en ROM")
        gifs.append((mod, cuadros))
        Image.fromarray(conv.png(scr)).resize((640, 448), Image.NEAREST).save(
            os.path.join(ROOT, f"docs/img/realista_{mod}.png"))
    # hoja: por zona, el render original y la pantalla de Genesis (lo que se verá) lado a lado
    W = 40 + 640 * 2 + 40 + 260
    H = 70 + len(filas) * (448 + 50)
    hoja = Image.new("RGB", (W, H), (16, 16, 20))
    d = ImageDraw.Draw(hoja)
    d.text((40, 20), "SERA - Manikin: estilo realista precalculado [muestra para aprobar]", fill=(240, 240, 240),
           font=f20)
    y = 70
    for nombre, scr, a, b, al, pals, nb, na in filas:
        orig = np.where(al[:, 96:416, None] > 0.5, a[:, 96:416], np.roll(b, -48, 1)[16:240, :320])
        d.text((40, y), f"{nombre}: render precalculado (izquierda) y lo que muestra la Genesis (derecha)",
               fill=(220, 220, 220), font=f14)
        hoja.paste(Image.fromarray(conv.png(orig)).resize((640, 448), Image.LANCZOS), (40, y + 22))
        hoja.paste(Image.fromarray(conv.png(scr)).resize((640, 448), Image.NEAREST), (40 + 640 + 10, y + 22))
        x0 = 40 + 1290 + 10
        d.text((x0, y + 22), "2 paletas x 15 colores", fill=(200, 200, 200), font=f12)
        for p, pal in enumerate(pals):
            for i, c in enumerate(pal):
                cc = tuple(int(v * 255) for v in c)
                d.rectangle([x0 + i * 15, y + 42 + p * 18, x0 + i * 15 + 13, y + 42 + p * 18 + 15], fill=cc)
        d.text((x0, y + 90), f"plano B: {nb} tiles\nplano A: {na} tiles\ntope 640 + 640\nde 2048 en VRAM",
               fill=(200, 200, 200), font=f12)
        y += 448 + 50
    hoja.save(os.path.join(ROOT, "docs/img", hoja_nombre))
    for mod, cuadros in gifs:
        ims = [Image.fromarray(c).resize((640, 448), Image.NEAREST) for c in cuadros]
        ims[0].save(os.path.join(ROOT, f"docs/img/realista_{mod}.gif"), save_all=True, append_images=ims[1:],
                    duration=50, loop=0)
    print("hoja lista:", [(f[0], f[6], f[7]) for f in filas])


if __name__ == "__main__":
    main()
