#!/usr/bin/env python3
"""Mide las salas largas en la ROM real (Genesis Plus GX sin pantalla): las recorre como un jugador y lee la
estructura `medida` (inc/largo.h) del volcado de RAM. Falla si se pasa de los límites de la Genesis.

Uso: python3 tests/largo.py ROM CORE HARNESS SALIDA
Deja en SALIDA: largo.png (hoja de capturas), largo.txt (la tabla de medidas) y los .ppm."""
import os
import re
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.argv = sys.argv[:5]
import escenas as E          # noqa: E402
from PIL import Image        # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUMO = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17)       # las salas que tienen humo: todas menos las dos de prueba
SALA_L1 = 13 + 25            # inc/core/sala.h: detrás de las 25 del nivel 1
CAMPOS = [("cuadros", "H"), ("perdidos", "H"), ("dma_max", "H"), ("dma_suma", "I"), ("trabajo_max", "H"),
          ("trabajo_suma", "I"), ("fin_dma_max", "H"), ("vram_kit", "H"), ("vram_fondo", "H"), ("vram_hito", "H"),
          ("vram_fin", "H"), ("vram_tope", "H"), ("carga", "H"), ("hito_subidas", "H"), ("hito_sueltas", "H"),
          ("hito_tarde", "H"), ("redibujos", "H"), ("hito_estado", "h"), ("ram_libre", "H")]


def simbolo(nombre):
    for l in open(os.path.join(os.path.dirname(E.ROM), "release", "symbol.txt")):
        p = l.split()
        if len(p) > 2 and (p[2] == nombre or p[2].startswith(nombre + ".")): return int(p[0], 16) & 0xFFFF
    sys.exit(f"no está el símbolo {nombre}")


def campo(nombre):
    """Dónde está un campo de Mundo en la RAM, según el compilador de la Genesis."""
    with tempfile.TemporaryDirectory() as d:
        c, o = os.path.join(d, "c.c"), os.path.join(d, "c.o")
        open(c, "w").write('#include "core/mundo.h"\n'
                           f'const unsigned char donde[__builtin_offsetof(Mundo, {nombre})] = {{ 1 }};\n')
        bin_ = os.path.join(RAIZ, "third_party", "bin", "m68k-elf-")
        subprocess.run([bin_ + "gcc", "-m68000", "-fms-extensions", "-I" + os.path.join(RAIZ, "inc"),
                        "-I" + os.path.join(RAIZ, "third_party", "SGDK", "inc"), "-c", c, "-o", o], check=True)
        t = subprocess.run([bin_ + "nm", "-S", o], check=True, capture_output=True, text=True).stdout
    return simbolo("m") + int(next(l for l in t.split("\n") if l.endswith(" donde")).split()[1], 16)


class Recorrido(E.Escena):
    def __init__(self, nombre, sala):
        self.nombre, self.t, self.ord, self.fotos, self.rams = nombre, E.G, [], [], []
        self.menu(sala=sala).nada(30)


def leer(ruta, dir_):
    d = bytearray(open(ruta, "rb").read()); d[0::2], d[1::2] = d[1::2], d[0::2]
    return dict(zip([c for c, _ in CAMPOS], struct.unpack(">" + "".join(f for _, f in CAMPOS),
                                                         d[dir_:dir_ + struct.calcsize(">" + "".join(f for _, f in CAMPOS))])))


def kits():
    """Tiles del kit de cada sala, de inc/largo_gen.h: distinguen una sala de otra en el volcado."""
    t = open(os.path.join(RAIZ, "inc", "largo_gen.h")).read()
    return [int(n) for n in re.findall(r"\{ \d+, l\d+_kit, (\d+),", t)]


KITS = kits()


def corre_saltando(r, dir_, n, cada=70):
    """Corre con A y salta cada tanto (así pasa por encima de lo que haya)."""
    while n > 0:
        r.junto([dir_, "a"], min(n, cada - 24)); r.junto([dir_, "a", "b"], 24); n -= cada
    return r


RUTA_ESCALERA = "DS60 -30 DA20 DAS60 -30 IS26 S34 -30 I8 IS60 -30 IS60 -30 DS26 S34 -30 D8 DS60 -30 DS60 -30 IS26 S34 -30 I8 IS60 -30 IS60 -30"      # de la ferretería a la azotea


def ruta(r, pasos):
    """Una ruta buscada con el núcleo en el PC. Cada paso: botones (I, D, A correr, S saltar, - nada) y cuadros."""
    for q in pasos.split():
        letras = q.rstrip("0123456789")
        r.junto([{"I": "left", "D": "right", "S": "b", "A": "a"}[c] for c in letras if c != "-"], int(q[len(letras):]))
    return r


class Comparador:
    """Compara una captura con la vista de la sala (docs/img/largo_*.png) donde dice la cámara: si una columna, una
    fila o un hito quedó mal dibujado, salta aquí. No cuenta el HUD, a SERA ni lo que deja ver el fondo."""
    def __init__(self):
        self.salas = []
        for n in ("estacion", "bombas", "bodega", "ventas", "atrio", "electronica", "patio", "ferreteria", "escalera", "pasillo", "juguetes", "antesala", "rampa", "estaciona", "salida", "oficina", "cine", "ducto_cine"):
            v = np.asarray(Image.open(os.path.join(RAIZ, "docs", "img", f"largo_{n}.png")).convert("RGB"))
            a = np.asarray(Image.open(os.path.join(RAIZ, "tests", "datos", f"largo_{n}_a.png")).convert("L")) > 0
            f = os.path.join(RAIZ, "tests", "datos", f"largo_{n}_s.png")
            s = np.asarray(Image.open(f).convert("L")) > 0 if os.path.exists(f) else np.zeros_like(a)
            self.salas.append((self.niveles(v), a, s))
        self.cx, self.cy = simbolo("cam_x"), simbolo("cam_y")

    @staticmethod
    def niveles(v):         # de la vista; las fotos del emulador guardan el nivel en los 3 bits altos
        return np.round(v.astype(float) / 255 * 7).astype(int)

    def malos(self, foto, ram, sala):
        d = bytearray(open(ram, "rb").read()); d[0::2], d[1::2] = d[1::2], d[0::2]
        s32 = lambda a: struct.unpack(">i", d[a:a + 4])[0]
        x, y = s32(self.cx), max(s32(self.cy), 0)
        v, a, s = self.salas[sala]
        q = np.s_[y:y + 224, x:x + 320]
        f = np.asarray(foto)
        mal = ((f >> 5) != v[q]).any(-1) & a[q]
        self.humo = (0, 0)
        if sala in HUMO:        # Shadow/Highlight: el techo en sombra; en la franja del humo vale normal, sombra o luz
            som = np.abs(f.astype(int) - v[q] * 16).max(-1) <= 18
            luz = np.abs(f.astype(int) - v[q] * 16 - 128).max(-1) <= 18
            techo = s[q].copy()
            if sala != 13: techo[24:] = False       # el estacionamiento está casi todo en sombra
            if sala == 13: luz[24:96] |= ~mal[24:96]     # humo claro sobre lo oscuro: vuelve al brillo normal
            franja = ~techo; franja[160 if sala in (4, 6, 8) else 120:] = False       # en la sala alta sube y baja con la cámara
            self.humo = int((som & mal & franja).sum()), int((luz & mal & franja).sum())
            mal = np.where(techo, ~(som | luz) & a[q], np.where(franja, mal & ~som & ~luz, mal))
        mal[:16] = False
        # SERA (y sus disparos): se quita la caja donde más se junta lo distinto, 72x80
        c = np.pad(mal.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        h, w = 80, 72
        t = c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
        j, i = np.unravel_index(t.argmax(), t.shape)
        mal[j:j + h, i:i + w] = False
        self.ultimo = foto, mal
        return int(mal.sum()), x, y

    def ver(self, ruta):
        """La captura con lo distinto en magenta (VER=1)."""
        im = np.asarray(self.ultimo[0]).copy(); im[self.ultimo[1]] = (255, 0, 255)
        Image.fromarray(im).resize((640, 448), 0).save(ruta)


def main():
    os.makedirs(E.OUT, exist_ok=True)
    med = simbolo("medida")
    pasos = E.SALA_INICIO
    rs = []

    def punto(r, rotulo, sala, t=None):
        """Captura y medidas en el cuadro t (o ahora, que gasta dos cuadros). La cámara de la foto es la de t - 1."""
        if t is None: r.nada(1); t = r.t; r.nada(1)
        r.ord += [f"ram@{t - 1}", f"ram@{t}"]; r.fotos.append((t, rotulo)); r.rams.append((t, rotulo, sala))

    # 1. De punta a punta corriendo, cruza la puerta, recorre la sala de bombas y vuelve
    r = Recorrido("larga", SALA_L1 - pasos); punto(r, "ANDEN", 0)
    for k in range(20): corre_saltando(r, "right", 35, 70); punto(r, f"CORRE {k + 1}", None)
    rs.append(r)
    # 2. La puerta, de ida y vuelta
    r = Recorrido("puerta", SALA_L1 - pasos); r.menu(ir=3).nada(30); punto(r, "JUNTO A LA PUERTA", 0)
    r.junto(["right"], 70).nada(30); punto(r, "BOMBAS: LLEGA", 1)
    for k in range(6): corre_saltando(r, "right", 50, 90); punto(r, f"BOMBAS {k + 1}", 1)
    for k in range(6): corre_saltando(r, "left", 50, 90); punto(r, f"BOMBAS VUELTA {k + 1}", None)
    r.junto(["left", "a"], 70).nada(60); punto(r, "DE VUELTA EN LA ESTACION", 0)
    for k in range(4): corre_saltando(r, "left", 70); punto(r, f"ESTACION VUELTA {k + 1}", 0)
    rs.append(r)
    # 3. Vagón y turbina: ir y volver para que el lugar de hito cambie de dueño; pausa y salto de cámara
    r = Recorrido("hitos", SALA_L1 - pasos); r.menu(ir=1).nada(30); punto(r, "VAGON", 0)
    r.menu(ir=1).nada(30); punto(r, "TURBINA", 0)
    r.junto(["left", "a"], 90); punto(r, "SE ALEJA DE LA TURBINA", 0)
    r.pulsa("start", 2, 25).pulsa("start", 2, 25); punto(r, "DESPUES DE LA PAUSA", 0)
    for k in range(5): corre_saltando(r, "left", 70); punto(r, f"DE VUELTA {k + 1}", 0)
    rs.append(r)
    # 4. Al piso de arriba saltando por las pasarelas (ruta buscada con el núcleo en el PC), caminar por él y caer por
    #    el hueco: la cámara sube y baja las dos pantallas
    r = Recorrido("subida", SALA_L1 - pasos); r.nada(5)
    t0 = r.t
    for q in "D192 S6 DS6 D24 DS6 D6 DS6 IS6 D6 DS6 I12 D6".split():
        letras, n = q.rstrip("0123456789"), int(q.lstrip("IDS-"))
        r.junto([{"I": "left", "D": "right", "S": "b"}[c] for c in letras if c != "-"], n)
    fin = r.t
    r.nada(20); punto(r, "PISO DE ARRIBA", 0)
    t1 = r.t
    r.junto(["left", "a"], 50).junto(["left", "a", "b"], 24).junto(["left"], 40).nada(30); punto(r, "CAMINA ARRIBA", 0)
    r.junto(["right", "a"], 200); punto(r, "CAYO POR EL HUECO", 0)
    fin1 = r.t
    for t in range(t0 + 190, fin, 12): punto(r, "SUBE", 0, t)
    for t in range(t1 + 10, fin1 - 12, 12): punto(r, "ARRIBA Y CAE", 0, t)
    rs.append(r)

    # 5. La primera sala: SERA despierta, va hasta la persiana y vuelve; fondo por capas, letreros y nubes en marcha
    r = Recorrido("bodega", SALA_L1 + 2 - pasos); r.nada(200); punto(r, "DESPIERTA", 2)
    for k in range(9): corre_saltando(r, "right", 45, 45); punto(r, f"BODEGA {k + 1}", 2)
    r.nada(120); punto(r, "BODEGA QUIETA", 2)
    r.menu(ir=3).nada(30); punto(r, "BODEGA: SALIDA", 2)
    for k in range(13): corre_saltando(r, "left", 60, 60); punto(r, f"BODEGA VUELTA {k + 1}", 2)
    rs.append(r)

    # 6. El piso de ventas: de la persiana al atrio, se sube al altillo y vuelve
    r = Recorrido("ventas", SALA_L1 + 3 - pasos); r.nada(120); punto(r, "VENTAS: ENTRA", 3)
    for k in range(9): corre_saltando(r, "right", 40, 45); punto(r, f"VENTAS {k + 1}", 3)
    r.menu(ir=2).nada(120); punto(r, "BAJO EL TECHO ROTO", 3)
    r.menu(ir=1).nada(30)
    for k in range(7): corre_saltando(r, "left", 45, 60); punto(r, f"VENTAS VUELTA {k + 1}", 3)
    r.menu(ir=1).nada(20).junto(["left"], 110).nada(60); punto(r, "DE VENTAS A LA BODEGA", 2)
    r.junto(["right"], 80).nada(60); punto(r, "DE LA BODEGA A VENTAS", 3)
    r.menu(ir=3).nada(20).junto(["right"], 70).nada(70); punto(r, "DE VENTAS AL ATRIO", 4)
    r.junto(["left"], 60).nada(70); punto(r, "DEL ATRIO A VENTAS", 3)
    rs.append(r)

    # 7. El atrio: sube sin ninguna habilidad de la planta baja al piso 2, cruza el pozo, y desde arriba cae los cinco pisos
    r = Recorrido("atrio", SALA_L1 + 4 - pasos); r.nada(100); punto(r, "ATRIO: ENTRA", 4)
    t0 = r.t
    ruta(r, "DA20 DAS26 S34 -30 S14 DS46 -30 I20 -30 DA36 DAS60 -30 IA20 IAS26 S34 -30 IS60 -30 I8 IS60 -30"); t1 = r.t
    punto(r, "ATRIO: PISO 2", 4)
    r.menu(ir=2).nada(60); ruta(r, "DA20 DAS60 -30 DA20 DAS60 -30"); punto(r, "ATRIO: CRUZA EL POZO", 4)
    t2 = r.t
    r.menu(ir=1).nada(60); punto(r, "ATRIO: ARRIBA", 4)
    t3 = r.t; r.junto(["right"], 76).nada(80).junto(["left"], 40).nada(140); t4 = r.t; punto(r, "ATRIO: CAYO", 4)
    for t in range(t0 + 20, t1 - 10, 40): punto(r, "ATRIO: SUBE", 4, t)
    for t in range(t3 + 50, t4 - 10, 14): punto(r, "ATRIO: CAE", 4, t)
    rs.append(r)

    # 8. Electrónica: del atrio al fondo saltando el hueco (sin la Chispa todavía), y por el hueco al piso de ventas
    r = Recorrido("electron", SALA_L1 + 5 - pasos); r.nada(120); punto(r, "ELECTRONICA: ENTRA", 5)
    for k in range(3): corre_saltando(r, "left", 40, 45); punto(r, f"ELECTRONICA {k + 1}", 5)
    for l in ("ALTILLO", "HUECO", "TELEVISORES"): r.menu(ir=1).nada(60); punto(r, f"ELECTRONICA: {l}", 5)
    for k in range(2): corre_saltando(r, "left", 30, 45); punto(r, f"ELECTRONICA FONDO {k + 1}", 5)
    r.menu(ir=3).nada(20).junto(["left"], 40).nada(130); punto(r, "CAE A VENTAS", 3)
    rs.append(r)

    # 9. El patio de comidas: arriba de lado a lado por las cerchas, cae al piso de abajo, lo recorre y vuelve a subir
    r = Recorrido("patio", SALA_L1 + 6 - pasos); r.nada(120); punto(r, "PATIO: ENTRA", 6)
    for k in range(3): corre_saltando(r, "right", 45, 200); punto(r, f"PATIO ARRIBA {k + 1}", 6)
    r.nada(60); punto(r, "PATIO: CAYO", 6)
    for l in ("ABAJO", "FUENTE", "SEGURIDAD"): r.menu(ir=1).nada(60); punto(r, f"PATIO: {l}", 6)
    for k in range(5): corre_saltando(r, "left", 45, 60); punto(r, f"PATIO ABAJO {k + 1}", 6)
    rs.append(r)

    # 10. La ferretería: por el piso y por las repisas hasta el banco, y sale por debajo del estante caído con la Barrida
    r = Recorrido("ferrete", SALA_L1 + 7 - pasos); r.nada(120); punto(r, "FERRETERIA: ENTRA", 7)
    for k in range(6): corre_saltando(r, "right", 45, 45); punto(r, f"FERRETERIA {k + 1}", 7)
    for l in ("SIERRA", "BANCO", "SALIDA"):
        r.menu(ir=1).nada(60); punto(r, f"FERRETERIA: {l}", 7)
    for k in range(3): corre_saltando(r, "left", 30, 45); punto(r, f"FERRETERIA FONDO {k + 1}", 7)
    rs.append(r)

    # 10b. La escalera: sube de la ferretería a la azotea por los descansos, y se deja caer hasta abajo
    r = Recorrido("escale", SALA_L1 + 8 - pasos); r.nada(120); punto(r, "ESCALERA: ENTRA", 8)
    t0 = r.t; ruta(r, RUTA_ESCALERA); t1 = r.t; punto(r, "ESCALERA: SUBIO", 8)
    for t in range(t0 + 20, t1 - 10, 40): punto(r, "ESCALERA: SUBE", 8, t)
    r.menu(ir=3).nada(60); punto(r, "ESCALERA: AZOTEA", 8)
    r.menu(ir=2).nada(60); punto(r, "ESCALERA: PLANTA BAJA", 8)
    rs.append(r)

    # 10c. El pasillo: de la escalera al atrio, por el piso y por los letreros caídos
    r = Recorrido("pasillo", SALA_L1 + 9 - pasos); r.nada(120); punto(r, "PASILLO: ENTRA", 9)
    for k in range(9): corre_saltando(r, "left", 45, 45); punto(r, f"PASILLO {k + 1}", 9)
    for l in ("VIDRIO ROTO", "CABLE", "ATRIO"): r.menu(ir=1).nada(60); punto(r, f"PASILLO: {l}", 9)
    rs.append(r)

    # 10d. Juguetes: los dos pisos, el vacío y la persiana
    r = Recorrido("juguetes", SALA_L1 + 10 - pasos); r.nada(120); punto(r, "JUGUETES: ENTRA", 10)
    for k in range(4): corre_saltando(r, "left", 40, 45); punto(r, f"JUGUETES {k + 1}", 10)
    for l in ("CASTILLO", "DEPORTES", "PERSIANA"):
        r.menu(ir=1).nada(60); punto(r, f"JUGUETES: {l}", 10)
        for k in range(2): corre_saltando(r, "right", 30, 45); punto(r, f"JUGUETES: {l} {k + 1}", 10)
    rs.append(r)

    # 10e. La antesala: una pantalla, el pedestal y el visor detrás del vidrio
    r = Recorrido("antesala", SALA_L1 + 11 - pasos); r.nada(120); punto(r, "ANTESALA: ENTRA", 11)
    for l in ("PEDESTAL", "VIDRIO", "PUERTA ROJA"): r.menu(ir=1).nada(60); punto(r, f"ANTESALA: {l}", 11)
    for k in range(3): corre_saltando(r, "right" if k % 2 == 0 else "left", 30, 45); punto(r, f"ANTESALA {k + 1}", 11)
    rs.append(r)

    # 10f. La rampa: la pendiente bajando y subiendo, y el salto a la compuerta
    r = Recorrido("rampa", SALA_L1 + 12 - pasos); r.nada(120); punto(r, "RAMPA: ENTRA", 12)
    r.pulsa("right", 190).nada(20); punto(r, "RAMPA: ABAJO", 12); r.pulsa("left", 90).nada(20); punto(r, "RAMPA: A MITAD", 12)
    for l in ("CARRO", "BARRERA", "PERSIANA"): r.menu(ir=1).nada(60); punto(r, f"RAMPA: {l}", 12)
    for k in range(3): corre_saltando(r, "left" if k % 2 == 0 else "right", 30, 45); punto(r, f"RAMPA {k + 1}", 12)
    rs.append(r)

    # 10g. El estacionamiento: a oscuras, de punta a punta y de vuelta, saltando los carros
    r = Recorrido("estac", SALA_L1 + 13 - pasos); r.nada(120); punto(r, "ESTACIONA: ENTRA", 13)
    for k in range(7): corre_saltando(r, "right", 96, 48); punto(r, f"ESTACIONA: IDA {k + 1}", 13)
    for l in ("TAXI", "PASARELA", "SALIDA", "RAMPA"):
        r.menu(ir=1).nada(60); punto(r, f"ESTACIONA: {l}", 13)
    rs.append(r)

    # 10h. La salida: del sótano a la calle por la rampa, y de vuelta
    r = Recorrido("salida", SALA_L1 + 14 - pasos); r.nada(120); punto(r, "SALIDA: ENTRA", 14)
    for k in range(5): r.junto(["right"], 64); punto(r, f"SALIDA: SUBE {k + 1}", 14)
    for k in range(4): r.junto(["left"], 64); punto(r, f"SALIDA: BAJA {k + 1}", 14)
    for l in ("RAMPA", "CALLE", "PARQUEO"): r.menu(ir=1).nada(60); punto(r, f"SALIDA: {l}", 14)
    rs.append(r)

    # 10i. La oficina: una pantalla, el pedestal, la terminal y la ciudad por la ventana
    r = Recorrido("oficina", SALA_L1 + 15 - pasos); r.nada(120); punto(r, "OFICINA: ENTRA", 15)
    for l in ("PEDESTAL", "TERMINAL", "PUERTA BLINDADA"): r.menu(ir=1).nada(60); punto(r, f"OFICINA: {l}", 15)
    for k in range(3): corre_saltando(r, "left" if k % 2 == 0 else "right", 24, 45); punto(r, f"OFICINA {k + 1}", 15)
    rs.append(r)

    # 10j. El cine: la cabina, bajar las gradas, el pie de la pantalla y de vuelta por el vestíbulo
    r = Recorrido("cine", SALA_L1 + 16 - pasos); r.nada(120); punto(r, "CINE: ENTRA", 16)
    for k in range(6): r.junto(["right"], 56); punto(r, f"CINE: BAJA {k + 1}", 16)
    for l in ("VESTIBULO", "GRADAS", "PANTALLA", "DUCTO"): r.menu(ir=1).nada(60); punto(r, f"CINE: {l}", 16)
    for k in range(4): corre_saltando(r, "left", 56, 45); punto(r, f"CINE: VUELVE {k + 1}", 16)
    rs.append(r)

    # 10k. El ducto del cine: las cámaras, y los dos tramos bajos con la Barrida, de ida y de vuelta
    r = Recorrido("ducto", SALA_L1 + 17 - pasos); r.nada(60); punto(r, "DUCTO: ENTRA", 17)
    r.junto(["right", "a"], 46).junto(["right", "a", "down"], 4); punto(r, "DUCTO: BARRIDA", 17); r.junto(["right"], 60); punto(r, "DUCTO: SALE DEL PRIMERO", 17)
    for l in ("POZO", "CAJA", "REJILLA"): r.menu(ir=1).nada(60); punto(r, f"DUCTO: {l}", 17)
    r.junto(["left"], 40).junto(["left", "b"], 34).junto(["left", "a"], 60).junto(["left", "a", "down"], 4).junto(["left"], 40); punto(r, "DUCTO: VUELVE", 17)
    rs.append(r)

    # Hasta aquí se mira el dibujo de la sala: sin enemigos, que taparían el arte y empujarían a SERA fuera de la ruta
    sin = campo("n_obj")
    for r in rs:
        if r.nombre in ("ventas", "atrio", "electron", "patio", "ferrete", "escale", "pasillo", "juguetes", "antesala", "rampa", "estac", "salida", "oficina", "cine", "ducto"): r.ord.append(f"poke@0-{r.t}:{sin:x}=0")
    # 11 a 15. Con enemigos: solo cuenta el tiempo. TODO POR DEFECTO da la Chispa, que en ventas despierta a los maniquíes
    # (hay que volver a entrar a la sala), y SERA pelea
    for nombre, sala in (("ventasen", 3), ("atrioen", 4), ("electroen", 5), ("patioen", 6), ("ferreen", 7), ("escaleen", 8), ("pasillen", 9), ("jugueten", 10), ("rampaen", 12), ("estacen", 13), ("salidaen", 14), ("cineen", 16), ("ductoen", 17)):
        r = Recorrido(nombre, SALA_L1 + sala - pasos); r.menu(defecto=1, sala=-1).nada(20).menu(sala=1).nada(60)
        punto(r, "ENEMIGOS: ENTRA", sala)
        if sala in (6, 16, 17): r.ord.append(f"poke@{r.t}-{r.t + 1300}:{campo('j.energia'):x}=99")      # que no caiga: al reaparecer se redibuja todo
        for k in range(12):
            if sala == 4 and k % 4 == 0 and k < 8: r.menu(ir=1).nada(10).junto(["right"], 44)      # piso 1, y luego el 2
            if sala == 3 and k == 0: r.menu(ir=1)
            if sala == 5 and k == 0: r.menu(ir=2)
            if sala == 6 and k == 0: r.menu(ir=2).nada(10)
            if sala == 10 and k in (0, 6): r.menu(ir=1).nada(10)      # el castillo, y deportes
            if sala == 10: r.junto(["left"] if k % 6 < 5 else ["right"], 16)      # sin llegar al piso roto
            if sala == 13 and k in (0, 3, 6, 9): r.menu(ir=1).nada(10)      # el taxi, la pasarela, la salida y la rampa
            if sala == 17 and k in (0, 6): r.menu(ir=1).nada(10)      # el pozo y la caja
            if sala == 16 and k in (0, 5): r.menu(ir=2 if k == 0 else 1).nada(10)      # las gradas y el pie de la pantalla
            if sala == 14 and k in (0, 6, 9): r.menu(ir=1).nada(10)         # la rampa, la calle y la entrada
            if sala == 14: r.junto(["right"] if k % 3 != 2 else ["left"], 24)
            if sala == 13: r.junto(["left"] if k % 3 == 0 or k > 5 else ["right"], 24)
            if sala == 12: r.junto(["right"] if k % 6 < 4 else ["left"], 24)      # bajando la rampa, hacia el rastreador
            if sala == 9 and k in (0, 6): r.menu(ir=1).nada(10)      # el vidrio roto y el cable
            if sala == 9: r.junto(["left"] if k % 6 < 4 else ["right"], 30)
            if sala == 8 and k in (0, 6): r.menu(ir=2 if k == 0 else 3).nada(10)
            if sala == 8: r.junto(["left"] if k < 3 or k > 8 else ["right"], 24)      # en el piso 4; luego abajo, sin llegar a las puertas
            if sala == 7 and k in (0, 6): r.menu(ir=1).nada(10)
            if sala == 7: r.junto(["left"] if k % 6 < 4 else ["right"], 30)
            if sala == 6: r.junto(["right"] if k % 6 < 3 else ["left"], 14)
            if sala == 5: r.junto(["right"] if k % 6 < 4 else ["left"], 20)
            if sala == 3: r.junto(["right"] if k % 6 < 4 else ["left"], 26)
            for _ in range(5): r.junto(["a"], 2).nada(8)
            if k % 4 == 3: r.junto(["left" if sala == 10 else "right", "b"], 20)
            r.nada(20); punto(r, f"ENEMIGOS {k + 1}", sala)
        rs.append(r)

    comp, hoja, tabla, fallos = Comparador(), [], [], []
    # El fin del nivel, desde la calle: el texto queda centrado aunque la sala traiga su propio desplazamiento
    r = Recorrido("fin", SALA_L1 + 14 - pasos); r.menu(ir=1).nada(4).menu(ir=1).nada(10)
    r.junto(["right"], 60)
    for _ in range(4): r.junto(["right", "b"], 24).junto(["right"], 50)
    r.nada(240).foto("FIN DEL NIVEL").nada(1)
    foto = r.correr(0)[0][0]; im = np.asarray(foto); c = np.where((im.max(-1) > 80).any(0))[0]
    if not len(c) or abs(c[0] + c[-1] - 319) > 16 or (im.max(-1) > 80).mean() > 0.1: fallos.append(f"fin del nivel: el texto va de {c[:1]} a {c[-1:]}")
    hoja.append((foto, "FIN DEL NIVEL"))
    alturas, humos = set(), []
    with ThreadPoolExecutor(3) as ex: corridas = list(ex.map(lambda r: r.correr(0), rs))       # cada una es su emulador
    for r, fotos in zip(rs, corridas):
        for (im, rot), (t, _, sala) in zip(fotos, r.rams):
            ram = os.path.join(E.OUT, f"{r.nombre}_{t}.ram")
            f = leer(ram, med)
            if f["vram_kit"] not in KITS: fallos.append(f"{r.nombre}/{rot}: salió a una sala vieja"); continue
            real = KITS.index(f["vram_kit"])        # en qué sala está de verdad
            if sala is not None and real != sala: fallos.append(f"{r.nombre}/{rot}: está en la sala {real}, no en la {sala}")
            n, x, y = comp.malos(im, os.path.join(E.OUT, f"{r.nombre}_{t - 1}.ram"), real)
            if os.environ.get("VER") and n > 60: comp.ver(os.path.join(E.OUT, f"mal_{r.nombre}_{t}.png"))
            if real == 0: alturas.add(y)
            if real in HUMO: humos.append(comp.humo)
            tabla.append((r.nombre, rot, x, y, n, f)); hoja.append((im, rot))
            if n > 60 and not r.nombre.endswith("en"): fallos.append(f"{r.nombre}/{rot}: {n} px distintos de la sala (cámara {x},{y})")
            if f["perdidos"]: fallos.append(f"{r.nombre}/{rot}: {f['perdidos']} cuadros perdidos")
            if f["fin_dma_max"] >= 262: fallos.append(f"{r.nombre}/{rot}: la DMA acaba en la línea {f['fin_dma_max']}")
            if f["vram_fin"] > f["vram_tope"]: fallos.append(f"{r.nombre}/{rot}: VRAM pasada")
            if f["hito_tarde"]: fallos.append(f"{r.nombre}/{rot}: un hito se vio antes de estar completo")
    if sum(h[0] for h in humos) < 5000 or sum(h[1] for h in humos) < 5000: fallos.append(f"no se ve el humo: {humos}")
    if min(alturas) > 0 or max(alturas) < 224: fallos.append(f"la cámara no recorrió las dos pantallas de alto: {sorted(alturas)}")
    E.hoja(hoja, os.path.join(E.OUT, "largo.png"), cols=6)
    with open(os.path.join(E.OUT, "largo.txt"), "w") as g:
        g.write("prueba   punto                      camara    distintos cuadros perdidos  dma_max prom  linea_dma  trabajo_max prom  hito\n")
        for n, rot, x, y, mal, f in tabla:
            c = max(f["cuadros"], 1)
            g.write(f"{n:8s} {rot:26s} {x:4d},{y:3d}  {mal:8d} {f['cuadros']:7d} {f['perdidos']:8d} {f['dma_max']:8d} "
                    f"{f['dma_suma'] // c:4d} {f['fin_dma_max']:10d} {f['trabajo_max']:12d} {f['trabajo_suma'] // c:4d}  {f['hito_estado']:3d}\n")
        for n, rot, x, y, mal, f in tabla:
            if rot in ("ANDEN", "BOMBAS: LLEGA", "DESPIERTA", "VENTAS: ENTRA", "ATRIO: ENTRA", "ELECTRONICA: ENTRA", "PATIO: ENTRA", "FERRETERIA: ENTRA", "ESCALERA: ENTRA", "PASILLO: ENTRA", "JUGUETES: ENTRA", "ANTESALA: ENTRA", "RAMPA: ENTRA", "ESTACIONA: ENTRA", "SALIDA: ENTRA", "OFICINA: ENTRA", "CINE: ENTRA", "DUCTO: ENTRA"):
                g.write(f"\n{rot}: tiles kit {f['vram_kit']}, fondo {f['vram_fondo']}, lugar de hito {f['vram_hito']}, "
                        f"libres {f['vram_tope'] - f['vram_fin']}; puerta {f['carga']} cuadros en negro; "
                        f"RAM libre {f['ram_libre']} bytes\n")
    print(open(os.path.join(E.OUT, "largo.txt")).read())
    if fallos: sys.exit("FALLA:\n" + "\n".join(fallos))
    print(f"PASS: salas largas, {len(tabla)} puntos revisados")


if __name__ == "__main__":
    main()
