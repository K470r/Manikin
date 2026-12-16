#!/usr/bin/env python3
"""Salas jugables de SERA - Manikin, dibujadas por código (todo original).

Genera:
  res/gfx/sala_recarga.png     tienda Atelier Lumen con la estación de recarga (inicio del juego), 800x224 (PAL0)
  res/gfx/sala_liquidos.png    sala de prueba del agua y el magma, 960x448 (PAL0)
  res/salas.res                tilesets y mapas de las dos salas
  src/core/salas_col.c         colisión de las salas (1 byte por tile de 8x8)
  inc/core/salas_col.h         tamaños, punto de inicio y líquidos de cada sala (código portable)
  inc/salas_gen.h              paletas de las salas, la del agua y los ciclos de color (solo Genesis)

El plano B de cada sala es el fondo de su zona (tools/fondos): la tienda usa el del centro comercial (zona 1) y la
sala de líquidos el de las cuevas (zona 5). El índice 0 de la paleta es transparente: por ahí se ve el plano B.

Uso: python3 tools/salas/salas.py   (desde la raíz del repo)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "fondos"))
from genesis import g, vdp, tinte, tiles_de  # noqa: E402
import zonas  # noqa: E402


def guardar_png(arr, pal, ruta):
    im = Image.fromarray(arr.astype(np.uint8), "P")
    flat = []
    for c in pal: flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(os.path.join(ROOT, ruta), bits=4, optimize=False)


class Lienzo:
    """Imagen de índices con colisión por tiles."""

    def __init__(self, wt, ht):
        self.wt, self.ht = wt, ht
        self.img = np.zeros((ht * 8, wt * 8), np.uint8)
        self.col = np.zeros((ht, wt), np.uint8)
        self.d = None

    def r(self, x0, y0, x1, y1, c):          # rectángulo lleno, x1/y1 exclusivos
        self.img[max(0, y0):y1, max(0, x0):x1] = c

    def solido(self, x0, y0, x1, y1):         # en px, múltiplos de 8
        self.col[y0 // 8:y1 // 8, x0 // 8:x1 // 8] = 1

    def dibujo(self):
        im = Image.fromarray(self.img, "P")
        return im, ImageDraw.Draw(im)

    def volcar(self, im):
        self.img[:] = np.array(im)


def roca(lz, x0, y0, x1, y1, base, claro, oscuro, borde=True):
    """Roca con textura que se repite cada 16 px (pocos tiles distintos) y borde claro arriba."""
    pat = np.full((16, 16), base, np.uint8)
    for (x, y) in [(2, 3), (3, 3), (9, 1), (12, 9), (13, 9), (5, 11), (6, 12), (1, 14), (10, 14)]:
        pat[y, x] = oscuro
    for (x, y) in [(3, 2), (10, 0), (13, 8), (6, 11), (11, 13)]:
        pat[y, x] = claro
    for y in range(y0, y1):
        for x in range(x0, x1, 16):
            w = min(16, x1 - x)
            lz.img[y, x:x + w] = pat[y % 16, (x % 16):(x % 16) + w] if x % 16 == 0 else pat[y % 16, :w]
    if borde:
        lz.r(x0, y0, x1, y0 + 2, claro)
        lz.r(x0, y0 + 2, x1, y0 + 3, base)


# =================================================================================================================
# Tienda Atelier Lumen: la estación de recarga donde la IA entra al cuerpo
# =================================================================================================================
PAL_RECARGA = [
    g(0, 0, 0),   # 0 transparente
    g(0, 0, 0),   # 1 negro
    g(1, 1, 2),   # 2 sombra
    g(2, 2, 3),   # 3 muro oscuro
    g(3, 3, 4),   # 4 muro
    g(5, 5, 6),   # 5 claro
    g(6, 6, 6),   # 6 más claro
    g(7, 7, 7),   # 7 blanco
    g(3, 2, 1),   # 8 madera
    g(7, 6, 5),   # 9 carcasa de maniquí (crema)
    g(3, 2, 3),   # 10 muro cálido de la tienda
    g(0, 3, 4),   # 11 vidrio
    g(1, 6, 7),   # 12 luz cian
    g(0, 2, 3),   # 13 cable (pulso 1)
    g(0, 2, 3),   # 14 cable (pulso 2)
    g(0, 2, 3),   # 15 cable (pulso 3)
]
# el pulso del cable: el color brillante pasa por 13 -> 14 -> 15 (baja hacia la cápsula)
CABLE_BRILLO = [g(0, 2, 3), g(1, 5, 6), g(3, 7, 7)]


def maniqui(d, x, y_pie, c_cuerpo=9, c_union=1):
    """Silueta de un maniquí apagado sobre su pedestal (decorado: los otros cuerpos de la tienda)."""
    d.rectangle([x - 10, y_pie - 4, x + 10, y_pie - 1], fill=4)               # pedestal
    d.rectangle([x - 1, y_pie - 10, x + 1, y_pie - 5], fill=3)                # barra
    d.ellipse([x - 5, y_pie - 58, x + 5, y_pie - 47], fill=c_cuerpo)          # cabeza
    d.rectangle([x - 2, y_pie - 47, x + 2, y_pie - 44], fill=c_union)         # cuello
    d.polygon([(x - 8, y_pie - 44), (x + 8, y_pie - 44), (x + 5, y_pie - 26), (x - 5, y_pie - 26)], fill=c_cuerpo)
    d.rectangle([x - 5, y_pie - 26, x + 5, y_pie - 22], fill=c_union)         # cadera
    d.rectangle([x - 5, y_pie - 22, x - 1, y_pie - 11], fill=c_cuerpo)        # piernas
    d.rectangle([x + 1, y_pie - 22, x + 5, y_pie - 11], fill=c_cuerpo)
    d.rectangle([x - 11, y_pie - 43, x - 8, y_pie - 27], fill=c_cuerpo)       # brazos
    d.rectangle([x + 8, y_pie - 43, x + 11, y_pie - 27], fill=c_cuerpo)
    d.rectangle([x - 3, y_pie - 54, x + 3, y_pie - 52], fill=3)               # visor apagado


def sala_recarga():
    W, H = 100, 28
    lz = Lienzo(W, H)
    PISO = 200
    # ---- piso de toda la sala ----
    lz.r(0, PISO, W * 8, PISO + 2, 6); lz.r(0, PISO + 2, W * 8, PISO + 8, 5)
    for x in range(0, W * 8, 16):
        lz.r(x, PISO + 8, x + 16, H * 8, 3 if (x // 16) % 2 else 4)
        lz.r(x, PISO + 8, x + 16, PISO + 9, 2)
    lz.solido(0, PISO, W * 8, H * 8)
    # ---- la tienda (0..440): muro del fondo opaco, techo bajo ----
    lz.r(0, 0, 440, PISO, 10)
    for y in range(24, PISO, 32): lz.r(16, y, 440, y + 1, 3)                  # paneles del muro
    lz.r(0, 0, 440, 24, 3); lz.r(0, 22, 440, 24, 2)                           # techo
    for x in (60, 180, 300): lz.r(x, 24, x + 24, 27, 12)                      # luces del techo
    lz.r(0, 0, 16, PISO, 4); lz.r(14, 0, 16, PISO, 2)                         # muro izquierdo
    lz.solido(0, 0, 16, PISO)
    im, d = lz.dibujo()
    # vitrina grande del fondo: deja ver el atrio del centro comercial (plano B) detrás del vidrio
    d.rectangle([196, 48, 383, 175], fill=3)
    d.rectangle([200, 52, 379, 171], fill=0)
    for k in range(3):                                                        # reflejos del vidrio (líneas sueltas)
        x = 220 + k * 56
        d.line([(x, 60), (x + 18, 78)], fill=11)
        d.line([(x + 6, 60), (x + 30, 84)], fill=11)
    d.rectangle([288, 52, 291, 171], fill=3)                                  # parante
    # ---- estación de recarga (x 40..128): nicho, cápsula, anillo de luz y cable del techo ----
    d.rectangle([40, 32, 128, 199], fill=2)                                   # nicho
    d.rectangle([44, 36, 124, 199], fill=1)
    d.rectangle([48, 40, 120, 52], fill=4); d.rectangle([52, 44, 116, 48], fill=12)      # cabezal con luz
    d.rectangle([48, 188, 120, 199], fill=4); d.rectangle([52, 190, 116, 192], fill=12)  # base con luz
    for x in (48, 117):                                                       # columnas de la cápsula
        d.rectangle([x, 52, x + 3, 188], fill=5)
    for y in range(60, 186, 18):                                              # vidrio curvo de la cápsula
        d.line([(53, y), (56, y + 6)], fill=11)
        d.line([(112, y), (115, y + 6)], fill=11)
    d.rectangle([130, 140, 150, 170], fill=4); d.rectangle([133, 143, 147, 152], fill=12)  # panel de control
    d.rectangle([134, 156, 138, 160], fill=7); d.rectangle([142, 156, 146, 160], fill=11)
    # cable de datos: baja del techo al cabezal en tramos de 4 px que alternan los colores 13, 14 y 15
    for y in range(0, 40, 4):
        c = 13 + (y // 4) % 3
        d.rectangle([82, y, 85, y + 3], fill=c)
    for x in range(86, 160, 4):                                               # y otro que viene por el techo
        d.rectangle([x, 12, x + 3, 15], fill=13 + ((160 - x) // 4) % 3)
    d.rectangle([158, 8, 166, 18], fill=4); d.rectangle([160, 11, 164, 15], fill=12)      # toma de red del techo
    # ---- muebles: mostrador (se puede subir), percheros y dos maniquíes apagados ----
    d.rectangle([232, 176, 343, 199], fill=8); d.rectangle([232, 176, 343, 178], fill=9)
    d.rectangle([236, 182, 339, 196], fill=3)
    lz.volcar(im)
    lz.solido(232, 176, 344, PISO)
    im, d = lz.dibujo()
    for x in (168, 392):                                                      # percheros con ropa
        d.rectangle([x, 120, x + 40, 122], fill=5); d.rectangle([x, 122, x + 2, 199], fill=5)
        d.rectangle([x + 38, 122, x + 40, 199], fill=5)
        for k in range(5):
            c = (11, 8, 4, 12, 9)[k]
            d.rectangle([x + 4 + k * 7, 124, x + 9 + k * 7, 150 + (k * 5) % 12], fill=c)
    maniqui(d, 214, PISO)
    maniqui(d, 364, PISO)
    # ---- frente de la tienda (400..440): letrero y vidrio roto ----
    d.rectangle([400, 24, 440, 199], fill=4)
    d.rectangle([404, 28, 436, 44], fill=1)
    for k in range(4): d.rectangle([408 + k * 7, 32, 411 + k * 7, 40], fill=12)                 # letrero de neón
    d.rectangle([404, 60, 436, 199], fill=0)                                  # puerta (abierta)
    d.polygon([(404, 60), (436, 60), (420, 96), (410, 74)], fill=11)          # vidrio roto que queda arriba
    d.polygon([(404, 199), (416, 186), (424, 199)], fill=11)                  # vidrios en el piso
    # ---- pasillo del centro comercial (440..800): se ve el atrio (plano B); columnas y una jardinera ----
    for x in (520, 680):
        d.rectangle([x, 0, x + 23, 199], fill=4)
        d.rectangle([x + 2, 0, x + 5, 199], fill=5); d.rectangle([x + 19, 0, x + 23, 199], fill=3)
        d.rectangle([x - 4, 184, x + 27, 199], fill=3); d.rectangle([x - 4, 184, x + 27, 185], fill=5)
    d.rectangle([576, 168, 647, 199], fill=4); d.rectangle([576, 168, 647, 171], fill=6)          # jardinera
    for k in range(6):
        x = 582 + k * 11
        d.polygon([(x, 168), (x + 4, 146 + (k % 3) * 6), (x + 8, 168)], fill=11 if k % 2 else 12)
    d.rectangle([740, 120, 799, 199], fill=3)                                 # persiana cerrada al final
    for y in range(124, 199, 6): d.rectangle([742, y, 799, y + 1], fill=4)
    d.rectangle([740, 116, 799, 119], fill=5)
    lz.volcar(im)
    lz.solido(576, 168, 648, PISO)
    lz.solido(744, 0, 800, PISO)                                              # la persiana cierra la sala
    return lz


# =================================================================================================================
# Sala de prueba del agua y el magma (cuevas)
# =================================================================================================================
PAL_LIQUIDOS = [
    g(0, 0, 0),   # 0 transparente
    g(0, 0, 0),   # 1 negro
    g(1, 1, 1),   # 2 roca sombra
    g(2, 1, 2),   # 3 roca
    g(3, 2, 3),   # 4 roca clara
    g(4, 3, 4),   # 5 borde
    g(1, 1, 2),   # 6 roca fría
    g(2, 2, 3),   # 7 roca fría clara
    g(3, 5, 6),   # 8 espuma del agua
    g(5, 7, 7),   # 9 brillo del agua
    g(1, 3, 5),   # 10 agua profunda (detalles)
    g(4, 1, 0),   # 11 roca caliente
    g(6, 2, 0),   # 12 brasa
    g(7, 3, 0),   # 13 magma (ciclo)
    g(7, 5, 0),   # 14 magma (ciclo)
    g(7, 7, 2),   # 15 magma (ciclo)
]
MAGMA_CICLO = [[g(7, 3, 0), g(7, 5, 0), g(7, 7, 2)], [g(7, 5, 0), g(7, 7, 2), g(7, 3, 0)],
               [g(7, 7, 2), g(7, 3, 0), g(7, 5, 0)]]
AGUA = dict(y=288, f=(0.4, 0.7, 1.0), suma=(0, 12, 40))
MAGMA = dict(x0=720, x1=864, y=240)


def sala_liquidos():
    W, H = 120, 56
    lz = Lienzo(W, H)
    piezas = []                       # (x0, y0, x1, y1) sólidos de roca
    piezas += [(0, 0, 16, H * 8), (W * 8 - 16, 0, W * 8, H * 8), (0, 0, W * 8, 32), (0, H * 8 - 16, W * 8, H * 8)]
    piezas.append((16, 224, 128, H * 8))                                       # repisa de inicio
    # escalera de bajada a la pileta (32 px de alto por escalón) y de subida del otro lado
    for k, top in enumerate((256, 288, 320, 352, 384, 416)):
        piezas.append((128 + k * 32, top, 160 + k * 32, H * 8))
    for k, top in enumerate((400, 368, 336, 304, 272, 240)):
        piezas.append((448 + k * 32, top, 480 + k * 32, H * 8))
    piezas.append((640, 224, 720, H * 8))                                      # meseta derecha
    piezas.append((720, 264, 864, H * 8))                                      # fondo de la fosa de magma
    piezas.append((864, 224, W * 8 - 16, H * 8))
    piezas.append((288, 432, 448, H * 8))                                      # fondo de la pileta
    for (x0, y0, x1, y1) in piezas:
        lz.solido(x0, y0, x1, y1)
    # roca: fría abajo del agua y a la izquierda, caliente cerca del magma
    for (x0, y0, x1, y1) in piezas:
        caliente = x0 >= 640 and y0 >= 200
        roca(lz, x0, y0, x1, y1, 11 if caliente else 3, 12 if caliente else 5, 2)
    # estalactitas del techo
    im, d = lz.dibujo()
    for x in range(40, W * 8 - 40, 56):
        largo = 10 + (x * 7) % 22
        d.polygon([(x, 32), (x + 12, 32), (x + 5, 32 + largo)], fill=4)
        d.polygon([(x + 2, 32), (x + 6, 32), (x + 5, 30 + largo)], fill=3)
    # superficie del agua: línea clara y algunas burbujas
    y = AGUA["y"]
    for x in range(16, 640, 8):
        if lz.col[y // 8, x // 8]: continue
        d.rectangle([x, y, x + 7, y], fill=9)
        d.rectangle([x + 2 * ((x // 8) % 3), y + 1, x + 4, y + 1], fill=8)
    for (bx, by) in [(330, 380), (360, 352), (400, 400), (260, 330), (500, 360)]:
        d.ellipse([bx, by, bx + 3, by + 3], outline=9)
    # magma: tres colores que ciclan (13 -> 14 -> 15) en franjas que bajan
    m = MAGMA
    for yy in range(m["y"], 264):
        for xx in range(m["x0"], m["x1"]):
            d.point((xx, yy), fill=13 + ((xx // 6 + yy // 3) % 3))
    d.rectangle([m["x0"], m["y"], m["x1"] - 1, m["y"]], fill=15)
    # cascada de magma que cae de la pared
    for yy in range(96, 240):
        d.rectangle([848, yy, 855, yy], fill=13 + ((yy // 4) % 3))
    d.rectangle([840, 88, 863, 96], fill=11)
    lz.volcar(im)
    return lz


# =================================================================================================================
def c_arreglo(nombre, col):
    h, w = col.shape
    filas = [",".join(str(int(v)) for v in fila) for fila in col]
    return f"const unsigned char {nombre}[{h}][{w}] = {{\n" + "\n".join("    {" + f + "}," for f in filas) + "\n};\n"


def contar_tiles(img):
    t = tiles_de(img).reshape(-1, 64)
    vistos = set()
    for x in t:
        a = x.reshape(8, 8)
        k = min(a.tobytes(), a[:, ::-1].tobytes(), a[::-1, :].tobytes(), a[::-1, ::-1].tobytes())
        vistos.add(k)
    return len(vistos)


def main():
    rec = sala_recarga()
    liq = sala_liquidos()
    guardar_png(rec.img, PAL_RECARGA, "res/gfx/sala_recarga.png")
    guardar_png(liq.img, PAL_LIQUIDOS, "res/gfx/sala_liquidos.png")
    print(f"recarga: {rec.wt}x{rec.ht} tiles, {contar_tiles(rec.img)} tiles distintos")
    print(f"liquidos: {liq.wt}x{liq.ht} tiles, {contar_tiles(liq.img)} tiles distintos")

    open(os.path.join(ROOT, "res/salas.res"), "w").write(
        "# Salas jugables. Generado por tools/salas/salas.py: no editar a mano.\n"
        'TILESET ts_recarga  "gfx/sala_recarga.png" BEST ALL\n'
        'MAP     map_recarga "gfx/sala_recarga.png" ts_recarga BEST 0\n'
        'TILESET ts_liquidos  "gfx/sala_liquidos.png" BEST ALL\n'
        'MAP     map_liquidos "gfx/sala_liquidos.png" ts_liquidos BEST 0\n')

    with open(os.path.join(ROOT, "src/core/salas_col.c"), "w") as f:
        f.write("/* Generado por tools/salas/salas.py: no editar a mano. */\n#include \"core/salas_col.h\"\n\n")
        f.write(c_arreglo("sala_recarga_col", rec.col) + "\n" + c_arreglo("sala_liquidos_col", liq.col))
    with open(os.path.join(ROOT, "inc/core/salas_col.h"), "w") as f:
        f.write(f"""/* Generado por tools/salas/salas.py: no editar a mano. Código portable. */
#pragma once

#define SALA_RECARGA_W {rec.wt}
#define SALA_RECARGA_H {rec.ht}
#define RECARGA_INICIO_X 84         /* SERA aparece en la cápsula de recarga */
#define RECARGA_INICIO_Y 200
extern const unsigned char sala_recarga_col[SALA_RECARGA_H][SALA_RECARGA_W];

#define SALA_LIQUIDOS_W {liq.wt}
#define SALA_LIQUIDOS_H {liq.ht}
#define LIQUIDOS_INICIO_X 64
#define LIQUIDOS_INICIO_Y 224
#define LIQUIDOS_AGUA_Y {AGUA['y']}
#define LIQUIDOS_AGUA_X0 16
#define LIQUIDOS_AGUA_X1 640
#define LIQUIDOS_MAGMA_Y {MAGMA['y']}
#define LIQUIDOS_MAGMA_X0 {MAGMA['x0']}
#define LIQUIDOS_MAGMA_X1 {MAGMA['x1']}
extern const unsigned char sala_liquidos_col[SALA_LIQUIDOS_H][SALA_LIQUIDOS_W];
""")

    cuevas = zonas.cuevas()
    pals = [("pal_recarga", PAL_RECARGA), ("pal_liquidos", PAL_LIQUIDOS),
            ("pal_liquidos_agua", tinte(PAL_LIQUIDOS, AGUA["f"], AGUA["suma"])),
            ("pal_cuevas_agua", tinte(cuevas["pal_b"], AGUA["f"], AGUA["suma"]))]
    with open(os.path.join(ROOT, "inc/salas_gen.h"), "w") as f:
        f.write("/* Generado por tools/salas/salas.py: no editar a mano. */\n#pragma once\n#include <genesis.h>\n\n")
        for n, p in pals:
            f.write(f"static const u16 {n}[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in p) + "};\n")
        f.write("\n/* pulso del cable de la cápsula: el color brillante recorre los índices 13, 14 y 15 */\n")
        f.write("static const u16 recarga_cable[3] = {" + ", ".join(f"0x{vdp(c):03X}" for c in CABLE_BRILLO) + "};\n")
        f.write("/* magma: tres pasos de los índices 13, 14 y 15 */\n")
        f.write("static const u16 liquidos_magma[3][3] = {" + ", ".join(
            "{" + ", ".join(f"0x{vdp(c):03X}" for c in paso) + "}" for paso in MAGMA_CICLO) + "};\n")
    print("listo")


if __name__ == "__main__":
    main()
