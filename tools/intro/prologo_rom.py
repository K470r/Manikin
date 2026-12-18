#!/usr/bin/env python3
"""Pasa el prólogo aprobado por Edwin (17 dic 20:35) a recursos de la ROM: res/prologo/*.png, res/prologo.res e
inc/prologo_gen.h.

Cada toma es la imagen fija aprobada más cuadros que solo cambian algunos tiles:
- dedos: los dedos de la mano derecha se mueven uno por uno y al final cierra el puño (renders de esc6_maniqui.py
  con DEDOS=...).
- cámaras: el reloj de las cuatro cámaras avanza segundo a segundo y el punto de grabación parpadea (pro2_hud.py);
  además una reserva de tiles de nieve con los que la ROM tapa cada cámara cuando se apaga.
- manos: SERA abre y cierra los dedos mirándoselos.

La imagen base se pasa como en la intro (tools/intro/intro_rom.armar: 4 paletas, PAL3 1..4 con los colores de la
fuente). En cada cuadro, un tile cambia solo si algún píxel del render se aleja más de UMBRAL del render de la base;
ese tile se vuelve a cuantizar entero con las mismas 4 paletas (la de la base si sirve, si no la que menos error deja),
con el mismo tramado ordenado. Así las tomas no parpadean fuera de lo que se mueve.

La ROM carga una vez el tileset de la toma (base + tiles de los cuadros + nieve), dibuja el mapa base y en cada
cambio de cuadro restaura los tiles del cuadro anterior y pone los del nuevo: unas decenas de escrituras de mapa.

Entradas guardadas en tools/intro/datos/prologo/ (cuadro_*.png: los renders reducidos a 320x168, antes de la Genesis).
Uso: python3 tools/intro/prologo_rom.py [DIR_RENDERS_CAMARAS]
  (DIR_RENDERS_CAMARAS: los cam03/07/11/14.png de pro2_camaras.py; sin él usa los guardados en datos/prologo/)
"""
import os, sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
RAIZ = os.path.normpath(os.path.join(AQUI, "..", ".."))
import genesis, comun                    # genesis ajusta conv (croma) al importarse
import conv
import intro_rom
import pro2_hud

DATOS = os.path.join(AQUI, "datos", "prologo")
DOC = os.path.join(RAIZ, "docs/img/prologo")
RES = os.path.join(RAIZ, "res/prologo")
UMBRAL = 16 / 255
FUERZA = 0.04
NIEVE_N = 32
SEGUNDOS = 12                            # cuadros del reloj de las cámaras: 0 .. 11 segundos

# toma -> (imagen aprobada, render de la base, [renders de cada cuadro])
TOMAS = {
    "dedos": ("pro1_dedos_genesis.png", "cuadro_dedos.png",
              ["cuadro_d1.png", "cuadro_d2.png", "cuadro_d3.png", "cuadro_d4.png", "cuadro_d5.png", "cuadro_d6.png"]),
    "manos": ("pro3_manos_genesis.png", "cuadro_manos.png", ["cuadro_m1.png", "cuadro_m2.png"]),
}


def cargar(ruta):
    return np.asarray(Image.open(ruta).convert("RGB"), float) / 255.0


def preparar(img, negro):
    """El mismo paso que genesis.a_genesis: lo casi negro se vuelve negro."""
    img = np.clip(img, 0, 1)
    lum = img.max(-1, keepdims=True)
    sat = lum - img.min(-1, keepdims=True)
    umbral = np.where(sat < 0.03, negro * 1.8, negro)
    return img * np.clip((lum - umbral) / 0.05, 0, 1)


def colores(tablas):
    """Las 4 paletas (3 bits) como colores de la vista previa (niveles de la Genesis)."""
    return [np.array([[conv.LV[v] for v in c] for c in t[1:]]) for t in tablas]


def cuantizar_tile(rgb, pals, p_base, desp):
    """rgb (8,8,3) -> (paleta, índices 0..15)."""
    t = rgb.reshape(-1, 3)
    err = [conv._d2(t, pal).min(1).sum() for pal in pals]
    p = p_base if err[p_base] <= min(err) * 1.15 + 1e-6 else int(np.argmin(err))
    g = conv.oklab(rgb)[..., 0]
    i = conv.tramar(rgb, pals[p], fuerza=FUERZA * np.clip(g / 0.45, 0.15, 1), desp=desp)
    i[(rgb.max(-1) < 0.02)] = 0
    if p == 3: i[i == 4] = 0                 # el negro del contorno de la fuente también es fondo
    return p, i


def cuadro(q_base, ref, img, pals, negro):
    """Índices (168x320, paleta*16 + color) del cuadro img: tiles de la base salvo donde el render cambió."""
    q = q_base.copy()
    ref = preparar(ref, negro); img = preparar(img, negro)
    dif = np.abs(img - ref).max(-1)
    for ty in range(21):
        for tx in range(40):
            ys, xs = slice(ty * 8, ty * 8 + 8), slice(tx * 8, tx * 8 + 8)
            if dif[ys, xs].max() <= UMBRAL: continue
            p, i = cuantizar_tile(img[ys, xs], pals, int(q_base[ys, xs].max() // 16), (tx * 8, ty * 8))
            q[ys, xs] = p * 16 + i
    return q


class Tiles:
    """Tiles únicos de una toma (con volteos) y el atributo de cada uno."""
    def __init__(self):
        self.lista, self.claves = [], {}

    def attr(self, b, pal):
        b = b.astype(np.uint8)
        for hf, vf, v in ((0, 0, b), (1, 0, b[:, ::-1]), (0, 1, b[::-1]), (1, 1, b[::-1, ::-1])):
            k = v.tobytes()
            if k in self.claves: return (pal << 13) | (vf << 12) | (hf << 11) | self.claves[k]
        self.claves[b.tobytes()] = len(self.lista)
        self.lista.append(b)
        return (pal << 13) | (len(self.lista) - 1)

    def mapa(self, q):
        m = np.zeros((21, 40), np.int32)
        for ty in range(21):
            for tx in range(40):
                b = q[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                pal = int(b.max() // 16) if b.max() else 0
                m[ty, tx] = self.attr(b & 15, pal)
        return m

    def png(self, ruta):
        a = np.concatenate(self.lista, 0) if self.lista else np.zeros((8, 8), np.uint8)
        im = Image.fromarray(a.astype(np.uint8), "P")
        im.putpalette([v * 17 for i in range(16) for v in (i, i, i)] + [0] * (768 - 48))
        im.save(ruta)


def palabra(c):
    r, g, b = c
    return (b << 9) | (g << 5) | (r << 1)


def c_u16(nombre, vals, por_linea=16):
    out = [f"static const u16 {nombre}[{len(vals)}] = {{"]
    for k in range(0, len(vals), por_linea):
        out.append("    " + ", ".join("0x%04X" % v for v in vals[k:k + por_linea]) + ",")
    out.append("};")
    return out


def deltas(m_base, m):
    """Lista u16: cantidad y luego (fila << 6 | columna, atributo) de cada tile que cambia."""
    d = []
    for ty, tx in zip(*np.nonzero(m != m_base)):
        d += [(int(ty) << 6) | int(tx), int(m[ty, tx])]
    return [len(d) // 2] + d


def toma(nombre, base8, ref, cuadros, negro, h, res, nieve=None, prefijo="pro", carpeta="prologo", res_dir=None, compresion="BEST"):
    res_dir = res_dir or RES
    q_base, tablas, _ = intro_rom.armar(base8)
    pals = colores(tablas)
    ts = Tiles()
    m_base = ts.mapa(q_base)
    nb = len(ts.lista)
    ms = [ts.mapa(cuadro(q_base, ref, c, pals, negro)) for c in cuadros]
    lineas = []
    nieve_pal = 0
    if nieve is not None:
        # la nieve va a la paleta con más grises, y solo con sus grises (sin el rojo ni el cian)
        grises = [[k for k, (r, g_, b) in enumerate(t[1:]) if g_ >= b >= r and g_ - r <= 1 and g_ > 0] for t in tablas]
        nieve_pal = int(np.argmax([len(g) for g in grises]))
        g = grises[nieve_pal]
        n0 = len(ts.lista)
        for k, t in enumerate(nieve):
            i = conv.tramar(t, pals[nieve_pal][g], fuerza=0.02, desp=(0, 0))
            ts.lista.append(np.array(g)[i - 1].astype(np.uint8) + 1)   # sin buscar duplicados: la ROM los elige al azar
        h.append(f"#define PRO_NIEVE0 {n0}")
        h.append(f"#define PRO_NIEVE_N {len(nieve)}")
        h.append(f"#define PRO_NIEVE_PAL PAL{nieve_pal}")
    ts.png(os.path.join(res_dir, nombre + ".png"))
    res.append(f'TILESET ts_{prefijo}_{nombre} "{carpeta}/{nombre}.png" {compresion} NONE')
    N = nombre.upper()
    P = prefijo.upper()
    h.append(f"#define {P}_{N}_CUADROS {len(ms)}")
    h += c_u16(f"{prefijo}_{nombre}_pal", [palabra(c) for t in tablas for c in t])
    h += c_u16(f"{prefijo}_{nombre}_mapa", [int(v) for v in m_base.ravel()], 20)
    nombres = []
    tam = 0
    for k, m in enumerate(ms):
        d = deltas(m_base, m)
        tam = max(tam, d[0])
        h += c_u16(f"{prefijo}_{nombre}_c{k}", d)
        nombres.append(f"{prefijo}_{nombre}_c{k}")
    h.append(f"static const u16 *const {prefijo}_{nombre}_cuadros[{len(ms)}] = {{ " + ", ".join(nombres) + " };")
    print(f"{nombre:8s} tiles base {nb:4d}  total {len(ts.lista):4d}  cuadros {len(ms)}  tiles por cuadro (máx) {tam}")
    return q_base, tablas


def vista(q, tablas):
    """Vista previa RGB 320x168 de unos índices."""
    t = np.array([[conv.LV[v] for v in c] for tab in tablas for c in tab])
    return t[q]


def main():
    os.makedirs(RES, exist_ok=True)
    cam_dir = sys.argv[1] if len(sys.argv) > 1 else DATOS
    res = ["# Prólogo: lo genera tools/intro/prologo_rom.py desde las tomas aprobadas por Edwin (17 dic). No editar a mano."]
    h = ["/* Generado por tools/intro/prologo_rom.py: no editar a mano. Solo lo incluye src/intro.c. */", "#pragma once",
         "/* cuadros: [n, (fila << 6 | columna, atributo) x n]; fila y columna dentro de la imagen de 40x21 tiles */"]
    for nombre, (aprob, ref, cuadros) in TOMAS.items():
        base8 = np.asarray(Image.open(os.path.join(DOC, aprob)).convert("RGB"))[8:176]
        toma(nombre, base8, cargar(os.path.join(DATOS, ref)), [cargar(os.path.join(DATOS, c)) for c in cuadros],
             0.02, h, res)
    # cámaras: la base sale de pro2_hud con el reloj en 0 y el punto de grabación prendido
    ref = pro2_hud.componer(cam_dir, 0, True)
    g = genesis.a_genesis(ref, fuerza=0.04, negro=0.02)
    pant = comun.formato_cine(g["prev"])
    genesis.guardar(os.path.join(DOC, "pro2_camaras_genesis.png"), pant)
    base8 = (np.asarray(Image.open(os.path.join(DOC, "pro2_camaras_genesis.png")).convert("RGB"))[8:176])
    cuadros = [pro2_hud.componer(cam_dir, s, r) for s in range(SEGUNDOS) for r in (True, False)]
    toma("camaras", base8, ref, cuadros, 0.02, h, res, nieve=pro2_hud.estatica(NIEVE_N))
    h.append(f"#define PRO_CAM_SEGUNDOS {SEGUNDOS}       /* cuadro = segundo * 2 + (punto de grabación apagado) */")
    # cámaras en tiles de la imagen: columna, fila, ancho, alto
    h.append("static const u8 pro_cam_rect[4][4] = { "
             + ", ".join("{ %d, %d, %d, %d }" % (x // 8, y // 8, pro2_hud.FW // 8, pro2_hud.FH // 8)
                         for x, y in pro2_hud.POS) + " };")
    open(os.path.join(RAIZ, "res/prologo.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(RAIZ, "inc/prologo_gen.h"), "w").write("\n".join(h) + "\n")


if __name__ == "__main__":
    main()
