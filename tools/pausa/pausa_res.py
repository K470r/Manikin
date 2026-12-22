#!/usr/bin/env python3
"""Gráficos y datos del menú de pausa (aprobado por Edwin el 17 dic).

Sale:
  res/gfx/pausa_ui.png    tiles de la interfaz (marco, salas del mapa, puertas, íconos), paleta pal_pausa (PAL0)
  res/gfx/pausa_sera.png  retrato de SERA al doble de resolución (se pinta con la paleta de SERA, PAL2)
  inc/pausa_gen.h         índices de los tiles, pal_pausa y el plano del nivel 1 (salas, puertas, pedestales)

El retrato no es el sprite agrandado: se vuelve a calcular el maniquí 3D de tools/art/sera3d.py con el doble de
píxeles (mismas piezas, misma luz), así se ven las placas y las uniones con más detalle."""
import os, sys
import numpy as np
from PIL import Image

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "tools", "art"))
sys.path.insert(0, os.path.join(RAIZ, "tools", "nivel1"))
import sera, sera3d, mapa

L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]
def g(r, gg, b): return (L[r], L[gg], L[b])

# --- paleta de la interfaz (PAL0 mientras dura la pausa) ---------------------------------------------------------
(T, BASE, GRID, PANEL, BOR_D, BOR, BOR_L, SALA, SALA_L, SALA_B, DESC, DESC_B, PED, PED_L, MARCA, ORO) = range(16)
PAL = [g(0, 0, 0), g(0, 0, 1), g(0, 1, 2), g(1, 1, 2), g(0, 2, 3), g(0, 4, 5), g(3, 7, 7), g(0, 2, 4),
       g(0, 3, 5), g(3, 7, 7), g(1, 1, 2), g(2, 3, 4), g(1, 6, 2), g(5, 7, 4), g(7, 7, 7), g(7, 5, 1)]


def tile(filas):
    """8 cadenas de 8 caracteres -> tile; cada carácter es un índice en hexadecimal ('.' = 0)."""
    return np.array([[0 if c == "." else int(c, 16) for c in f] for f in filas], np.uint8)


def nueve(borde_ext, borde_int, relleno, luz):
    """Esquina, borde de arriba y borde de la izquierda de un recuadro de 2 líneas, más el relleno con un brillo
    arriba a la izquierda (luz). Las otras esquinas y bordes salen de voltear estos."""
    e = np.full((8, 8), relleno, np.uint8)
    e[0, :] = borde_ext; e[:, 0] = borde_ext; e[1, 1:] = borde_int; e[1:, 1] = borde_int
    e[2, 2:] = luz; e[2:, 2] = luz
    t = np.full((8, 8), relleno, np.uint8); t[0, :] = borde_ext; t[1, :] = borde_int; t[2, :] = luz
    l = np.full((8, 8), relleno, np.uint8); l[:, 0] = borde_ext; l[:, 1] = borde_int; l[:, 2] = luz
    f = np.full((8, 8), relleno, np.uint8)
    return e, t, l, f


def puerta(t_borde, vertical):
    """El borde con un hueco en el medio (4 px): la puerta entre dos salas."""
    p = t_borde.copy()
    relleno = t_borde[7, 7]
    if vertical: p[2:6, :3] = relleno          # borde izquierdo: hueco en las filas 2..5
    else: p[:3, 2:6] = relleno                 # borde de arriba: hueco en las columnas 2..5
    return p


TILES = {}
TILES["FONDO"] = np.full((8, 8), BASE, np.uint8)
pt = np.full((8, 8), BASE, np.uint8); pt[0, 0] = GRID; pt[0, 1] = GRID; pt[1, 0] = GRID
TILES["FONDO_PUNTO"] = pt
lin = np.full((8, 8), BASE, np.uint8); lin[3, :] = GRID
TILES["FONDO_LINEA"] = lin
e, t, l, f = nueve(BOR_D, BOR_L, PANEL, BOR)
f = f.copy(); f[::2, ::2] = PANEL; f[1::4, 3::4] = BASE      # trama fina de pantalla de terminal
TILES.update(PANEL_E=e, PANEL_T=t, PANEL_L=l, PANEL_F=f)
# separador horizontal dentro de un panel
s = np.full((8, 8), PANEL, np.uint8); s[1::4, 3::4] = BASE; s[3, :] = BOR_D; s[4, :] = BOR
TILES["PANEL_SEP"] = s
e, t, l, f = nueve(SALA_B, SALA_L, SALA, SALA_L)
f = f.copy(); f[3::4, 3::4] = SALA_L
TILES.update(SALA_E=e, SALA_T=t, SALA_L=l, SALA_F=f, SALA_TP=puerta(t, False), SALA_LP=puerta(l, True))
e, t, l, f = nueve(DESC_B, DESC, DESC, DESC)
TILES.update(DESC_E=e, DESC_T=t, DESC_L=l, DESC_F=f, DESC_TP=puerta(t, False), DESC_LP=puerta(l, True))

# íconos (fondo transparente: van en el plano B sobre el mapa)
TILES["PEDESTAL"] = tile([
    "..1dd1..",
    ".1dccd1.",
    ".1dccd1.",
    "..1dd1..",
    "...11...",
    ".1cccc1.",
    "1cdddd c1".replace(" ", "")[:8],
    "11111111"])
TILES["MARCA"] = tile([          # la cabeza de SERA con el visor
    "..1111..",
    ".1eeee1.",
    "1eeeeee1",
    "1e6666e1",
    "1e6666e1",
    "1eeeeee1",
    ".1eeee1.",
    "..1111.."])
TILES["FRAG_SI"] = tile([        # fragmento de código: chip dorado
    ".f.f.f..",
    "1111111.",
    "f1ffff1f",
    ".1f11f1.",
    "f1ffff1f",
    "1111111.",
    ".f.f.f..",
    "........"])
TILES["FRAG_NO"] = tile([
    ".4.4.4..",
    "4444444.",
    "44...444",
    ".4.44.4.",
    "44...444",
    "4444444.",
    ".4.4.4..",
    "........"])
TILES["BARRA_SI"] = tile(["........", "66666666", "55555555", "55555555", "55555555", "44444444", "........", "........"])
TILES["BARRA_NO"] = tile(["........", "22222222", "11111111", "11111111", "11111111", "22222222", "........", "........"])
TILES["PUNTO_SI"] = tile(["........", "..6666..", ".666665.", ".666655.", ".666555.", ".665555.", "..5555..", "........"])
TILES["PUNTO_NO"] = tile(["........", "..4444..", ".4....4.", ".4....4.", ".4....4.", ".4....4.", "..4444..", "........"])

ORDEN = list(TILES)


def retrato():
    """SERA quieta al doble de resolución: cada pieza se evalúa en coordenadas de 1x."""
    class Doble:
        def __init__(self, pz): self.pz = pz
        def __getattr__(self, k): return getattr(self.pz, k)
        def golpe(self, px, py): return self.pz.golpe(px / 2, py / 2)
        def local(self, px, py, z): return self.pz.local(px / 2, py / 2, z)
    p = sera.quieto(0)
    piezas = [Doble(pz) for pz in sera3d.armar(p)]
    img = sera3d.render_piezas(piezas, sera.FW * 2, sera.FH * 2)
    m = img > 0
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    img[o & ~m] = sera3d.CONTORNO
    ys, xs = np.nonzero(img)
    y0, y1 = ys.min() // 8 * 8, (ys.max() // 8 + 1) * 8
    x0, x1 = xs.min() // 8 * 8, (xs.max() // 8 + 1) * 8
    return img[y0:y1, x0:x1]


def guardar(arr, paleta, ruta):
    im = Image.fromarray(arr, "P")
    flat = []
    for c in paleta: flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(ruta)


def main():
    ui = np.zeros((8, 8 * len(ORDEN)), np.uint8)
    for i, k in enumerate(ORDEN):
        ui[:, i * 8:(i + 1) * 8] = TILES[k]
    guardar(ui, PAL, os.path.join(RAIZ, "res", "gfx", "pausa_ui.png"))
    r = retrato()
    guardar(r, sera.PAL_A, os.path.join(RAIZ, "res", "gfx", "pausa_sera.png"))
    rh, rw = r.shape[0] // 8, r.shape[1] // 8

    def gen(v): return "0x%03X" % (((v[2] >> 5) << 9) | ((v[1] >> 5) << 5) | ((v[0] >> 5) << 1))
    salas = mapa.SALAS
    pu = mapa.puertas()
    pedestales = {1, 9, 13}
    import salas as _S          # con el editor de mundos, los pedestales salen de las cosas de cada sala
    pedestales = {n for n, sa in _S.todas().items() if any(c[0] == "pedestal" for c in sa.cosas)}
    lineas = ["/* Generado por tools/pausa/pausa_res.py: no editar a mano. */", "#pragma once", "#include <genesis.h>", ""]
    lineas.append("enum { " + ", ".join(f"PZ_{k}" for k in ORDEN) + ", PZ_TOTAL };")
    lineas.append(f"#define PAUSA_SERA_TW {rw}")
    lineas.append(f"#define PAUSA_SERA_TH {rh}")
    lineas.append(f"#define PAL_PAUSA_MARCA {MARCA}")
    lineas.append("static const u16 pal_pausa[16] = {" + ", ".join(gen(c) for c in PAL) + "};")
    lineas.append("")
    lineas.append("/* plano del nivel 1 en pantallas (tools/nivel1/mapa.py): x, y, ancho, alto, pedestal */")
    lineas.append(f"#define N1_MAPA_W {max(s[2] + s[4] for s in salas.values())}")
    lineas.append(f"#define N1_MAPA_H {max(s[3] + s[5] for s in salas.values())}")
    lineas.append("typedef struct { u8 x, y, w, h, pedestal; } SalaMapa;")
    lineas.append("static const SalaMapa n1_mapa[%d] = {" % len(salas))
    for n in sorted(salas):
        _, ident, x, y, w, h = salas[n]
        lineas.append(f"    {{ {x}, {y}, {w}, {h}, {1 if n in pedestales else 0} }},   /* {n} {ident} */")
    lineas.append("};")
    lado = {"izq": 0, "der": 1, "arr": 2, "aba": 3}
    puertas = []
    for n in sorted(salas):
        for d in pu[n]:
            _, _, x, y, _, _ = salas[n]
            puertas.append((n - 1, x + d["sx"], y + d["sy"], lado[d["lado"]]))
    for n, (cx, cy), l, _ in mapa.AFUERA:
        puertas.append((n - 1, cx, cy, lado[l]))
    lineas.append("/* puertas: sala (0 = bodega), pantalla x, y del mapa, lado (0 izq, 1 der, 2 arr, 3 aba) */")
    lineas.append("typedef struct { u8 sala, x, y, lado; } PuertaMapa;")
    lineas.append(f"#define N1_PUERTAS {len(puertas)}")
    lineas.append("static const PuertaMapa n1_puertas_mapa[N1_PUERTAS] = {")
    for i in range(0, len(puertas), 6):
        lineas.append("    " + " ".join("{ %d, %d, %d, %d }," % p for p in puertas[i:i + 6]))
    lineas.append("};")
    open(os.path.join(RAIZ, "inc", "pausa_gen.h"), "w").write("\n".join(lineas) + "\n")
    print(f"pausa: {len(ORDEN)} tiles de interfaz, retrato {rw}x{rh} tiles, {len(puertas)} puertas")


if __name__ == "__main__":
    main()
