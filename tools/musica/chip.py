"""Escribe música para el sonido de la Genesis (YM2612 y PSG) como un archivo .vgm, el que rescomp convierte a XGM2.

Todo se anota en cuadros de 1/60 s. Una Pista guarda qué se le escribe al chip en cada cuadro; guardar() arma el archivo."""
import math
import struct
from collections import defaultdict

RELOJ_FM, RELOJ_PSG = 7670453, 3579545
OPS = (0, 8, 4, 12)                             # dónde quedan los operadores 1, 2, 3 y 4 en los registros
SALIDAS = {0: (3,), 1: (3,), 2: (3,), 3: (3,), 4: (1, 3), 5: (1, 2, 3), 6: (1, 2, 3), 7: (0, 1, 2, 3)}    # los operadores que suenan
# Los efectos de sonido tapan el sexto canal FM mientras suenan: ahí va la voz de en medio de las cuerdas (la 3), que es la que
# menos se extraña, y el bajo (el 5) toma su sitio.
FISICO = (0, 1, 2, 5, 4, 3)
NOTAS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(n):
    """'C#5' -> 73. Un número pasa tal cual."""
    if not isinstance(n, str): return n
    return NOTAS[n[0]] + n.count("#") - n[1:].count("b") + 12 * (int(n[-1]) + 1)


def hz(n): return 440.0 * 2 ** ((midi(n) - 69) / 12)


class Voz:
    """Un instrumento FM. ops: cuatro tuplas (desafinado, múltiplo, volumen TL, ataque, caída 1, caída 2, nivel, soltar)."""
    def __init__(self, alg, fb, ops, vibra=0): self.alg, self.fb, self.ops, self.vibra = alg, fb, ops, vibra


class Pista:
    def __init__(self, cuadros):
        self.n = cuadros; self.ev = defaultdict(list); self.voz = {}; self.pan = {}
        self.fm(0, 0, 0x22, 0x08)               # vibrato lento, 3,98 Hz
        self.fm(0, 0, 0x27, 0); self.fm(0, 0, 0x2B, 0)
        for k in (0, 1, 2, 4, 5, 6): self.fm(0, 0, 0x28, k, 0)      # suelta lo que dejó sonando el tema anterior
        for c in range(4): self.psg(0, c, None)

    # --- FM
    def fm(self, t, puerto, reg, v, orden=1): self.ev[int(t)].append((orden, 0x53 if puerto else 0x52, reg, int(v) & 0xFF))

    def instrumento(self, t, c, voz, pan="LR"):
        p, k = divmod(FISICO[c], 3); self.voz[c] = voz; self.pan[c] = 0x80 * ("L" in pan) | 0x40 * ("R" in pan)
        for o, (dt, mul, tl, ar, d1, d2, sl, rr) in zip(OPS, voz.ops):
            for reg, v in ((0x30, dt << 4 | mul), (0x40, tl), (0x50, ar), (0x60, d1), (0x70, d2), (0x80, sl << 4 | rr), (0x90, 0)): self.fm(t, p, reg + o + k, v, 0)
        self.fm(t, p, 0xB0 + k, voz.fb << 3 | voz.alg, 0); self.fm(t, p, 0xB4 + k, self.pan[c] | voz.vibra, 0)

    def volumen(self, t, c, baja):
        """baja: cuánto se atenúan los operadores que suenan, en pasos de 0,75 dB."""
        p, k = divmod(FISICO[c], 3); v = self.voz[c]
        for i in SALIDAS[v.alg]: self.fm(t, p, 0x40 + OPS[i] + k, min(127, v.ops[i][2] + int(baja)), 0)

    def tono(self, t, c, f):
        p, k = divmod(FISICO[c], 3); b = 0
        while b < 7 and 144 * f * 2 ** 20 / RELOJ_FM / 2 ** (b - 1) > 2047: b += 1
        while b < 7 and b < 1 + int(math.log2(max(f, 32) / 32)): b += 1
        n = int(round(144 * f * 2 ** 20 / RELOJ_FM / 2 ** (b - 1))); assert n < 2048
        self.fm(t, p, 0xA4 + k, b << 3 | n >> 8); self.fm(t, p, 0xA0 + k, n & 255)

    def nota(self, t, c, n, dura, baja=0, cents=0, vibra_en=None):
        """Suelta dos cuadros antes de que acabe: así la siguiente vuelve a atacar."""
        p, k = divmod(FISICO[c], 3); canal = p << 2 | k; t = int(t)
        self.volumen(t, c, baja); self.tono(t, c, hz(n) * 2 ** (cents / 1200)); self.fm(t, 0, 0x28, 0xF0 | canal, 2); self.fm(t + max(1, int(dura) - 2), 0, 0x28, canal, 0)
        if vibra_en: self.fm(t, p, 0xB4 + k, self.pan[c]); self.fm(t + vibra_en, p, 0xB4 + k, self.pan[c] | 2)

    # --- PSG
    def psg(self, t, c, n=None, att=15, ruido=None):
        """n: nota, o el periodo directo si es una tupla de un elemento. att: 0 fuerte, 15 en silencio."""
        t = int(t)
        if n is not None:
            q = n[0] if isinstance(n, tuple) else int(round(RELOJ_PSG / 32 / hz(n))); q = max(1, min(1023, q)); self.ev[t].append((1, 0x50, 0x80 | c << 5 | q & 15, None)); self.ev[t].append((1, 0x50, q >> 4, None))
        if ruido is not None: self.ev[t].append((1, 0x50, 0xE0 | ruido, None))
        self.ev[t].append((1, 0x50, 0x90 | c << 5 | max(0, min(15, int(round(att)))), None))

    def guardar(self, ruta):
        d = bytearray(); inicio = 0
        for t in range(self.n):
            for _, op, a, b in sorted(self.ev.get(t, ()), key=lambda q: q[0]): d += bytes([op, a] if b is None else [op, a, b])
            d += b"\x62"
        d += b"\x66"; h = bytearray(0x100); h[0:4] = b"Vgm "
        for pos, v in ((0x04, 0x100 + len(d) - 4), (0x08, 0x150), (0x0C, RELOJ_PSG), (0x18, self.n * 735), (0x1C, 0x100 - 0x1C + inicio), (0x20, self.n * 735), (0x24, 60), (0x2C, RELOJ_FM), (0x34, 0x100 - 0x34)): struct.pack_into("<I", h, pos, v)
        struct.pack_into("<HBB", h, 0x28, 9, 16, 0); open(ruta, "wb").write(h + d); return len(d)
