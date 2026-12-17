#!/usr/bin/env python3
"""Imagen fija de La Estrella del Escaparate con el fondo nuevo, en sombreado tipo cómic (pedido de Edwin, 17 dic).

Toma las pasadas de `blender_comic_fondo.py` y arma el fondo sin tramado:
1. Sombreado tipo cómic: cada clase de material tiene 2 a 6 tonos planos y la luz del render decide el tono.
2. Paletas escogidas a mano (en niveles de 0 a 7 por canal, los de la Genesis), con colores fuertes: luz cálida en
   las tiendas, sombras azul violeta, neón saturado.
3. Cambio de paleta por franja: una interrupción horizontal en la fila 72 cambia PAL0. Arriba (cielo, vigas del
   techo y baranda) PAL0 es la del techo; abajo (tiendas y piso) es la de la estructura. PAL3 (tiendas y neón) es la
   misma en toda la pantalla.
4. Contorno oscuro de 1 píxel en las siluetas, entre materiales y en los pliegues, como el contorno de SERA.
Después pone encima al jefe aprobado (capas de blender_estrella2.py, PAL1) y a SERA (PAL2).

Uso: python3 tools/jefes/estrella_comic_fija.py DIR_PASADAS DIR_JEFE SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import estrella2_fija as e2
from estrella2_fija import conv, sera, sera3d, W, H, PISO

FRANJA = 72          # fila donde la interrupción horizontal cambia PAL0 (borde de tile)

# ---------------------------------------------------------------- paletas, a mano, en niveles de la Genesis (0 a 7)
OUT = (1, 0, 2)                        # contorno: casi negro violeta, el mismo en todas las paletas
P0_TECHO = [(0, 0, 0), OUT, (1, 1, 3), (2, 2, 4), (3, 3, 5), (5, 4, 6), (6, 6, 7),
            (0, 0, 1), (0, 1, 2), (1, 1, 3), (1, 2, 4), (2, 3, 5), (4, 4, 6), (7, 7, 6), (3, 5, 7), (6, 7, 7)]
P0_ESTRUCTURA = [(0, 0, 0), OUT, (1, 1, 3), (2, 2, 4), (3, 2, 5), (4, 3, 5), (6, 4, 4), (7, 6, 5),
                 (1, 1, 2), (2, 2, 3), (3, 3, 4), (4, 4, 5), (3, 1, 1), (5, 2, 1), (2, 3, 1), (4, 4, 2)]
P3_TIENDAS = [(0, 0, 0), OUT, (2, 1, 3), (4, 3, 5), (4, 2, 1), (6, 4, 1), (7, 6, 3), (7, 7, 6),
              (7, 1, 4), (7, 5, 6), (1, 5, 7), (5, 7, 7), (2, 3, 5), (7, 6, 1), (2, 6, 3), (5, 5, 5)]

# Tonos de cada clase, de oscuro a claro: (paleta, índice). "E" = PAL0 de la franja, "T" = PAL3.
# Si una clase tiene tonos distintos arriba y abajo, se da (arriba, abajo).
E, T = "E", "T"
def r(p, *ix): return [(p, i) for i in ix]
RAMPAS = {
    "cielo": r(E, 7, 8, 9, 10),
    "nube": r(E, 10, 11, 12),
    "luna": r(E, 13),
    "acero_techo": r(E, 2, 3, 4, 5),
    "brillo_alto": r(E, 15),
    "grieta": r(E, 1),
    "baranda": r(E, 2, 4, 5),
    "pasamanos": r(E, 2, 4, 6),
    "brillo_bajo": (r(E, 15), r(T, 11)),
    "losa": r(E, 2, 3, 4, 5),
    "fascia": r(T, 1, 2, 3),
    "neon_rosa": r(T, 8, 9),
    "neon_cian": r(T, 10, 11),
    "neon_amarillo": r(T, 5, 13),
    "neon_verde": r(T, 14, 7),
    "letra_apagada": r(T, 2, 3),
    "columna": r(E, 2, 3, 4, 5, 6),
    "marco": r(T, 1, 2, 3),
    "zocalo": r(E, 3, 4, 6, 7),
    "interior_luz": r(T, 2, 4, 5, 6),
    "interior_osc": r(T, 1, 2),
    "repisa": r(T, 2, 3, 15),
    "caja_rosa": r(T, 2, 8, 9), "caja_cian": r(T, 2, 10, 11), "caja_amarilla": r(T, 4, 5, 13),
    "maniqui": r(T, 2, 3, 15, 6),
    "persiana": r(E, 2, 3, 4, 5),
    "oxido": r(E, 12, 13),
    "lampara": r(E, 13),
    "pendon": r(T, 1, 2, 8),
    "pendon_letra": r(T, 13),
    "piso": r(E, 8, 9, 10),
    "piso_borde": r(E, 10, 11, 7),
    "junta": r(E, 1),
    "escalera": r(E, 2, 3, 4, 5),
    "peldano": r(E, 3, 5, 6),
    "goma": r(E, 1, 2),
    "maceta": r(E, 12, 13, 6),
    "hoja_seca": r(E, 14, 15),
    "tronco": r(E, 12, 15),
    "escombro": r(E, 2, 3, 4, 5),
    "banca": r(E, 2, 4, 6),
    "carro": r(E, 2, 4, 6),
    "pantalla": r(T, 10, 11, 7),
}
# Umbrales de luz para pasar de un tono al siguiente, según cuántos tonos tiene la clase
# (relativos a la luz que recibe la cara iluminada típica de esa clase, su percentil 80: 1,0 = cara al sol)
UMBRALES = {1: [], 2: [0.72], 3: [0.55, 0.86], 4: [0.42, 0.66, 0.9], 5: [0.35, 0.55, 0.75, 0.95],
            6: [0.2, 0.3, 0.4, 0.5, 0.62]}
SIN_CONTORNO = {"cielo", "luna", "brillo_alto", "brillo_bajo", "neon_rosa", "neon_cian", "neon_amarillo",
                "neon_verde", "lampara", "pantalla", "grieta", "junta", "pendon_letra"}
NEON = {"neon_rosa", "neon_cian", "neon_amarillo", "neon_verde"}


def a01(p): return np.array(p, float) / 7.0


def leer(d, n, bits16=False):
    a = np.asarray(Image.open(os.path.join(d, n + ".png"))).astype(float)
    return a / (65535.0 if a.max() > 255 else 255.0)


def pasadas(d):
    nombres = {}
    for ln in open(os.path.join(d, "clases.txt")):
        k, n, t = ln.split(); nombres[int(k)] = n
    cl = np.rint(leer(d, "clase")[..., 0] * 255 / 4).astype(int)
    prof = leer(d, "prof")[..., 0] * 128.0
    nrm = leer(d, "normal")[..., :3] * 2 - 1
    luz = leer(d, "luz")[..., :3].mean(-1)
    return nombres, cl, prof, nrm, luz


def contorno(nombres, cl, prof, nrm):
    """Píxeles de contorno: borde de la silueta del objeto de adelante, borde entre materiales y pliegues."""
    sin = np.isin(cl, [k for k, n in nombres.items() if n in SIN_CONTORNO])
    o = np.zeros(cl.shape, bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        q_cl = np.roll(cl, (-dy, -dx), (0, 1)); q_pr = np.roll(prof, (-dy, -dx), (0, 1))
        q_n = np.roll(nrm, (-dy, -dx), (0, 1)); q_sin = np.roll(sin, (-dy, -dx), (0, 1))
        dprof = q_pr - prof
        silueta = dprof > 0.12
        cerca = np.abs(dprof) <= 0.12
        borde = cerca & (cl != q_cl) & (cl > q_cl) & ~q_sin
        pliegue = cerca & (cl == q_cl) & ((nrm * q_n).sum(-1) < 0.75) & (dprof >= 0)
        o |= (silueta | borde | pliegue)
    o &= ~sin
    o[:, [0, -1]] = False; o[[0, -1], :] = False
    return o


def pintar(nombres, cl, prof, nrm, luz):
    """Devuelve, por píxel, la paleta ('E' o 'T') y el índice de color."""
    pal = np.full(cl.shape, "E", dtype="<U1"); idx = np.ones(cl.shape, int)
    arriba = np.arange(H)[:, None] < FRANJA
    luz_c = luz.copy()
    for k in nombres:                       # mediana 3x3 dentro de cada clase: quita el grano del render
        m = cl == k
        if m.any():
            x = np.pad(np.where(m, luz, np.nan), 1, mode="edge")
            med = np.nanmedian(np.stack([x[dy:dy + H, dx:dx + W] for dy in range(3) for dx in range(3)]), 0)
            luz_c[m] = np.where(np.isnan(med[m]), luz[m], med[m])
    luz_c = np.nan_to_num(luz_c)
    for k, n in nombres.items():
        m = cl == k
        if not m.any(): continue
        rp = RAMPAS.get(n, r(E, 2, 3, 4))
        for zona, rr in ((arriba, rp[0] if isinstance(rp, tuple) else rp), (~arriba, rp[1] if isinstance(rp, tuple) else rp)):
            mm = m & zona
            if not mm.any(): continue
            if n == "cielo":
                t = np.clip(luz, 0, 0.999)
                tono = (t * len(rr)).astype(int)
            else:
                ref = max(np.percentile(luz_c[m], 80), 0.05)
                tono = np.digitize(luz_c / ref, UMBRALES[len(rr)])
            for j, (p, i) in enumerate(rr):
                s = mm & (tono == j)
                pal[s] = p; idx[s] = i
    # neón: la letra en el tono claro y un halo de 1 píxel en el tono fuerte sobre la fascia
    for k, n in nombres.items():
        if n not in NEON: continue
        m = cl == k
        rr = RAMPAS[n]
        idx[m] = rr[-1][1]; pal[m] = "T"
        halo = np.zeros_like(m)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                halo |= np.roll(m, (dy, dx), (0, 1))
        fascia = np.isin(cl, [kk for kk, nn in nombres.items() if nn == "fascia"])
        h = halo & ~m & fascia
        idx[h] = rr[0][1]; pal[h] = "T"
    o = contorno(nombres, cl, prof, nrm)
    idx[o] = 1; pal[o] = "E"
    return pal, idx


def reflejos(nombres, cl, pal, idx):
    """Piso pulido: debajo de cada vitrina con luz, su reflejo en franjas cálidas que se cortan hacia abajo."""
    k_piso = [k for k, n in nombres.items() if n == "piso"]
    k_luz = [k for k, n in nombres.items() if n in ("interior_luz", "maniqui")]
    fuente = np.isin(cl[PISO - 30:PISO - 6], k_luz).mean(0) > 0.3
    for y in range(PISO + 2, H):
        d = y - PISO
        if d > 4 and d % 2: continue
        if d > 16: break
        m = np.isin(cl[y], k_piso) & fuente & (idx[y] != 1)
        idx[y, m] = 13 if d < 6 else 12
        pal[y, m] = "E"


def a_tiles(pal, idx):
    """Cada tile de 8x8 usa una sola paleta: la que cubre más píxeles (el neón pesa más). Los píxeles de la otra
    paleta pasan al color más parecido de la elegida."""
    out = np.zeros(idx.shape, int)       # índice global: PAL0 = 0..15, PAL3 = 48..63
    for ty in range(H // 8):
        P0 = P0_TECHO if ty * 8 < FRANJA else P0_ESTRUCTURA
        for tx in range(W // 8):
            sl = np.s_[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            p, i = pal[sl], idx[sl]
            peso_t = ((p == "T") * np.where(np.isin(i, (8, 9, 10, 11, 13, 14)), 3, 1)).sum()
            usa_t = peso_t > (p == "E").sum()
            dest = np.array(P3_TIENDAS if usa_t else P0, float)
            orig_e = np.array(P0, float); orig_t = np.array(P3_TIENDAS, float)
            col = np.where((p == "T")[..., None], orig_t[i], orig_e[i])
            d = ((col[..., None, :] - dest[None, None, 1:]) ** 2).sum(-1)
            ni = d.argmin(-1) + 1
            out[sl] = ni + (48 if usa_t else 0)
    return out


def a_rgb(g):
    """Índice global a color, con PAL0 según la franja."""
    rgb = np.zeros(g.shape + (3,))
    arriba = np.arange(H)[:, None] < FRANJA
    for pal_, sel in ((P0_TECHO, arriba & (g < 16)), (P0_ESTRUCTURA, ~arriba & (g < 16)), (P3_TIENDAS, g >= 48)):
        a = a01(pal_)
        rgb[sel] = a[g[sel] % 16]
    return rgb


def contar_tiles(g, ocultos=None):
    vistos = set()
    for ty in range(H // 8):
        for tx in range(W // 8):
            if ocultos is not None and ocultos[ty, tx]: continue
            t = g[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] % 16
            vistos.add(conv._canon(t))
    return len(vistos)


def main():
    dp = sys.argv[1] if len(sys.argv) > 1 else "/tmp/comic"
    dj = sys.argv[2] if len(sys.argv) > 2 else "/tmp/est4f"
    out = sys.argv[3] if len(sys.argv) > 3 else "/tmp/comic/genesis.png"
    nombres, cl, prof, nrm, luz = pasadas(dp)
    pal, idx = pintar(nombres, cl, prof, nrm, luz)
    g = a_tiles(pal, idx)
    fondo = a_rgb(g)
    Image.fromarray(conv.png(fondo)).resize((W * 3, H * 3), Image.NEAREST).save(out.replace(".png", "_solo_fondo.png"))
    n_solo = contar_tiles(g)

    # jefe aprobado (PAL1) con el mismo proceso de estrella2_fija.py, más un contorno oscuro de 1 píxel
    cuerpo, a_c = e2.cargar(dj, "cuerpo"); brazos, a_b = e2.cargar(dj, "brazos")
    m_c, m_b = a_c > 0.5, a_b > 0.5
    rojo = (cuerpo[..., 0] - cuerpo[..., 1:].max(-1)) > 0.25
    crudo = cuerpo.copy()
    cuerpo = e2.preparar(e2.nitidez(cuerpo, 0.8), exp=1.7, gamma=0.8)
    cuerpo[rojo] = np.clip(crudo[rojo] * 1.15, 0, 1)
    brazos = e2.preparar(e2.nitidez(brazos, 0.8), exp=1.7, gamma=0.8)
    pals = [None, e2.PAL_JEFE, None]
    trama = float(os.environ.get("TRAMA_JEFE", "0.0"))     # sin tramado, para que vaya con el fondo de cómic
    i_c, _ = conv.plano_multi(cuerpo, [e2.PAL_JEFE], e2.PRES_CUERPO, trama, alfa=m_c.astype(float))
    i_b, n_b = conv.plano_multi(brazos, [e2.PAL_JEFE], e2.PRES_BRAZOS, trama, alfa=m_b.astype(float))
    for i_, m_ in ((i_c, m_c), (i_b, m_b)):
        borde = m_ & ~(np.roll(m_, 1, 0) & np.roll(m_, -1, 0) & np.roll(m_, 1, 1) & np.roll(m_, -1, 1))
        i_[borde] = 1                                   # índice 1 de PAL_JEFE = negro
    n_c = len({conv._canon(x) for x in conv._tiles(i_c)})
    n_b = len({conv._canon(x) for x in conv._tiles(i_b)})
    r_c = conv.a_rgb(i_c, [e2.PAL_JEFE]); r_b = conv.a_rgb(i_b, [e2.PAL_JEFE])
    scr = fondo.copy()
    scr = np.where((m_c & (i_c % 16 != 0))[..., None], r_c, scr)
    scr = np.where((m_b & (i_b % 16 != 0))[..., None], r_b, scr)
    # tiles del fondo tapados del todo por el cuerpo: no gastan VRAM
    tapado = a_c.reshape(H // 8, 8, W // 8, 8).min((1, 3)) > 0.5
    n_f = contar_tiles(g, tapado)
    # SERA a la izquierda, mirando al jefe (su sprite de siempre, PAL2)
    spr = sera3d.dibujar(sera.apunta(135)(0))
    lut = np.array(sera.PAL_A, float) / 255.0
    img, msk = lut[spr], (spr > 0)
    h, w = msk.shape
    x0, y0 = 30, PISO - h + 2
    sub = scr[y0:y0 + h, x0:x0 + w]
    scr[y0:y0 + h, x0:x0 + w] = np.where(msk[:h, :sub.shape[1], None], img[:, :sub.shape[1]], sub)
    scr = conv.ajustar(scr)
    Image.fromarray(conv.png(scr)).resize((W * 3, H * 3), Image.NEAREST).save(out)
    Image.fromarray(conv.png(scr[0:200, 0:200])).resize((200 * 4, 200 * 4), Image.NEAREST).save(out.replace(".png", "_detalle.png"))
    usados = {(("T" if v >= 48 else ("A" if y < FRANJA else "B")), v % 16) for (y, x), v in np.ndenumerate(g)}
    print("tiles distintos: fondo", n_f, "(sin el jefe encima:", n_solo, ") cuerpo", n_c, "brazos", n_b,
          "SERA 72 =", n_f + n_c + n_b + 72)
    print("colores del fondo usados:", len(usados), "(PAL0 techo, PAL0 estructura y PAL3, 15 cada una)")


if __name__ == "__main__":
    main()
