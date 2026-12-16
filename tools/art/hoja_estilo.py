#!/usr/bin/env python3
"""Hoja corta para aprobar el estilo del maniquí 3D de SERA (16 dic).

  docs/img/sera_estilo.png  quieta, camina, corre, apunta, agachada y salto, ampliados x3; a la izquierda el SERA
                            anterior (commit 6fd9883) en la misma pose y escala; abajo, la carcasa en otros colores
                            (solo cambian los índices de paleta de la carcasa)
  docs/img/sera_estilo.gif  los mismos ciclos en movimiento, x3
Uso: python3 tools/art/hoja_estilo.py"""
import io, os, subprocess, sys, numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
import sera, sera3d
ROOT = sera.ROOT
Z = 3
FONDO = (22, 30, 44)
FW, FH = sera.FW, sera.FH

def lut(pal, fondo=FONDO): return np.array([fondo] + list(pal[1:]), np.uint8)
def grande(img, pal=sera.PAL_A, fondo=FONDO):
    return Image.fromarray(lut(pal, fondo)[img]).resize((FW * Z, FH * Z), Image.NEAREST)

vieja = np.array(Image.open(io.BytesIO(subprocess.run(
    ["git", "-C", ROOT, "show", "6fd9883:res/sprite/sera.png"], capture_output=True, check=True).stdout)))
nombres = [a[0] for a in sera.ANIMS]
VIEJOS = set(nombres[:33])   # las animaciones que ya existían en el commit 6fd9883
def cuadro_viejo(nombre, k):
    r = nombres.index(nombre)
    return vieja[r * FH:(r + 1) * FH, k * FW:(k + 1) * FW]

FILAS = [
    ("QUIETA (respira)", [("QUIETO", k) for k in (0, 2, 4, 6)]),
    ("CAMINA", [("CAMINA", k) for k in (0, 2, 4, 6, 8, 10)]),
    ("CORRE", [("CORRE", k) for k in (0, 2, 4, 6, 8)]),
    ("APUNTA", [("APUNTA", 0), ("APUNTA_DIAG_ARR", 0), ("APUNTA_ARRIBA", 0), ("APUNTA_DIAG_ABA", 0),
                ("CORRE_APUNTA", 3)]),
    ("AGACHADA", [("AGACHADO", 0), ("AGACHADO_APUNTA", 0)]),
    ("SALTO (sentada)", [("DESPEGA", 1), ("SUBE", 0), ("SUBE", 2), ("CAE", 0), ("CAE", 2), ("ATERRIZA_SUAVE", 0)]),
    ("SALTO GIRATORIO", [("SALTO_GIRO", k) for k in range(8)]),
    ("ESFERA", [("BOLA", k) for k in range(4)]),
    ("BARRIDA, OVERCLOCK,\nGOLPE, APAGADA", [("BARRIDA", 0), ("DASH", 0), ("GOLPE", 0), ("APAGADO", 0), ("APAGADO", 1)]),
    ("CABLE Y RIEL", [("DESACOPLE", 1), ("INERTE", 0), ("DEFENSA", 0), ("ASCENSO", 0), ("COLGADO", 0)]),
]

def render(nombre, k):
    fn = sera.ANIMS[nombres.index(nombre)][1]
    p = fn(k)
    return p[0] if isinstance(p, tuple) else sera3d.dibujar(p)

def colores():
    """Misma pose con la carcasa en otros colores: solo cambian CAR0, CR_D, CR y CR_L."""
    L = sera.L
    def g(r, gg, b): return (L[r], L[gg], L[b])
    variantes = [("crema", None),
                 ("verde", [g(0, 2, 0), g(1, 4, 1), g(2, 6, 1), g(4, 7, 3)]),
                 ("rojo", [g(2, 0, 0), g(4, 1, 0), g(6, 2, 1), g(7, 4, 3)]),
                 ("azul", [g(0, 0, 3), g(0, 1, 5), g(1, 3, 7), g(3, 5, 7)]),
                 ("amarillo", [g(3, 2, 0), g(5, 4, 0), g(7, 6, 1), g(7, 7, 4)]),
                 ("negro", [g(0, 0, 0), g(1, 1, 1), g(2, 2, 2), g(3, 3, 4)])]
    img = sera3d.dibujar(sera.quieto(0))
    out = []
    for nom, rampa in variantes:
        pal = list(sera.PAL_A)
        if rampa:
            for i, c in zip(sera3d.CARCASA, rampa): pal[i] = c
        out.append((nom, grande(img, pal)))
    return out

CLARO = sera.g(6, 6, 5)                      # el peor caso: fondo del mismo tono que la carcasa
OSCURO = sera.g(1, 1, 2)
CONTORNOS = [("sin contorno", None), ("contorno negro", sera.G1), ("contorno gris (ROM)", sera.G2)]

def contornos(d, im, y):
    """Quieta y giro con y sin contorno exterior, sobre fondo claro y oscuro."""
    for fondo, rot in ((CLARO, "CONTORNO\nfondo claro"), (OSCURO, "CONTORNO\nfondo oscuro")):
        d.text((10, y + FH * Z // 2), rot, fill=(230, 230, 230))
        x = 150 + FW * Z + 30
        for nom, c in CONTORNOS:
            for p in (sera.quieto(0), sera.salto_giro(3)):
                im.paste(grande(sera3d.dibujar(p, contorno=c), fondo=fondo), (x, y)); x += FW * Z
            d.text((x - 2 * FW * Z + 6, y + FH * Z + 2), nom, fill=(200, 210, 220))
        y += FH * Z + 20
    return y

def hoja():
    ancho = 150 + FW * Z + 30 + 8 * FW * Z
    alto = 40 + (len(FILAS) + 3) * (FH * Z + 20) + 116
    im = Image.new("RGB", (ancho, alto), FONDO)
    d = ImageDraw.Draw(im)
    d.text((10, 10), "SERA - Manikin: estilo maniqui articulado (x3). Izquierda: el SERA anterior en la misma pose.",
           fill=(150, 230, 255))
    y = 40
    for rot, cuadros in FILAS:
        d.text((10, y + FH * Z // 2), rot, fill=(230, 230, 230))
        if cuadros[0][0] in VIEJOS: im.paste(grande(cuadro_viejo(*cuadros[0])), (150, y))
        else: d.text((160, y + FH * Z // 2), "(nuevo)", fill=(150, 160, 170))
        for i, (n, k) in enumerate(cuadros):
            im.paste(grande(render(n, k)), (150 + FW * Z + 30 + i * FW * Z, y))
        y += FH * Z + 20
    # cabeza dron (16x16), ampliada al doble que el resto para que se vea
    d.text((10, y + 30), "CABEZA DRON\n(16x16, x6)", fill=(230, 230, 230))
    dron = sera3d.dron_hoja()
    for i in range(dron.shape[1] // 16):
        c = Image.fromarray(lut(sera.PAL_A)[dron[:, i * 16:(i + 1) * 16]]).resize((96, 96), Image.NEAREST)
        im.paste(c, (150 + FW * Z + 30 + i * 110, y))
    y += 96 + 20
    y = contornos(d, im, y)
    d.text((10, y + FH * Z // 2), "COLORES DE\nCARCASA\n(paleta)", fill=(230, 230, 230))
    for i, (nom, g) in enumerate(colores()):
        x = 150 + FW * Z + 30 + i * FW * Z
        im.paste(g, (x, y)); d.text((x + 70, y + FH * Z - 14), nom, fill=(200, 210, 220))
    im.save(os.path.join(ROOT, "docs/img/sera_estilo.png"))

def gif():
    cuadros, tiempos = [], []
    for nombre, vueltas in (("QUIETO", 2), ("ARRANCA", 1), ("CAMINA", 2), ("CORRE", 2), ("FRENA", 1),
                            ("QUIETO", 1), ("APUNTA", 1), ("APUNTA_DIAG_ARR", 1), ("APUNTA_ARRIBA", 1),
                            ("AGACHADO", 1), ("AGACHADO_APUNTA", 1), ("DESPEGA", 1), ("SUBE", 1), ("CAE", 1),
                            ("ATERRIZA_SUAVE", 1), ("SALTO_GIRO", 3), ("BARRIDA", 3), ("BOLA", 4)):
        _, fn, n, esperas, _ = sera.ANIMS[nombres.index(nombre)]
        for _ in range(vueltas):
            for k in range(n):
                fr = Image.new("RGB", (FW * Z + 20, FH * Z + 34), FONDO)
                fr.paste(grande(render(nombre, k)), (10, 24))
                ImageDraw.Draw(fr).text((8, 6), nombre.replace("_", " "), fill=(255, 230, 120))
                cuadros.append(fr)
                tiempos.append(max(20, round((esperas[k] if n > 1 else 30) * 1000 / 60)))
    cuadros[0].save(os.path.join(ROOT, "docs/img/sera_estilo.gif"), save_all=True, append_images=cuadros[1:],
                    duration=tiempos, loop=0)

if __name__ == "__main__":
    hoja(); gif(); print("listo")
