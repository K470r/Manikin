"""Los temas del juego. Todos nacen del motivo de SERA (la, fa, mi, re) y de las voces de lamento.py.

  intro_*   un tramo por escena de la intro: cada uno empieza con su escena y dura algo más que ella
  titulo    el motivo, ancho y lento
  pro_*     el prólogo: la red de cámaras y el cuerpo nuevo
  lamento2  Lamento con pulso: el centro comercial se cierra; un crescendo
  lamento3  sin salida: latido, cuerdas que tiemblan, notas que chocan y dos crescendos
  jefe      la pelea: metal

Uso: python3 temas.py carpeta        (escribe un .vgm por tema, también lamento.vgm)"""
import math
import sys
import lamento
from chip import Pista, Voz, hz, midi
from lamento import BAJO, CANTO, CUERDA, METAL, PIANO

GOLPE = Voz(4, 0, ((0, 0, 40, 31, 18, 8, 4, 8), (0, 1, 4, 31, 13, 10, 4, 8), (0, 1, 60, 31, 20, 9, 5, 8), (0, 1, 16, 31, 15, 11, 5, 8)))
SIERRA = Voz(4, 7, ((0, 1, 22, 31, 8, 3, 2, 8), (0, 1, 14, 31, 9, 3, 2, 8), (1, 2, 30, 31, 9, 3, 2, 8), (3, 1, 19, 31, 8, 3, 2, 8)))
BRONCE = Voz(4, 6, ((0, 1, 28, 17, 6, 0, 2, 7), (0, 1, 15, 16, 5, 0, 1, 7), (2, 1, 32, 15, 6, 0, 2, 7), (6, 1, 19, 15, 5, 0, 1, 7)))
GUITARRA = Voz(3, 7, ((0, 1, 20, 31, 4, 1, 1, 9), (3, 2, 34, 31, 5, 1, 1, 9), (0, 1, 24, 31, 4, 1, 1, 9), (0, 1, 13, 31, 4, 2, 1, 9)))
SOLISTA = Voz(3, 7, ((0, 1, 27, 28, 3, 0, 1, 8), (2, 3, 42, 28, 5, 0, 2, 8), (0, 1, 27, 26, 3, 0, 1, 8), (0, 1, 14, 26, 2, 0, 1, 8)))
CAMPANA = Voz(4, 2, ((0, 7, 38, 31, 9, 5, 4, 4), (0, 2, 16, 31, 9, 6, 3, 4), (3, 9, 44, 31, 10, 6, 4, 4), (1, 1, 18, 31, 8, 5, 3, 4)))


def curva(puntos, x):
    """Línea quebrada por (x, valor)."""
    for (a, va), (b, vb) in zip(puntos, puntos[1:]):
        if x <= b: return va + (vb - va) * max(0, x - a) / max(1e-6, b - a)
    return puntos[-1][1]


class Obra(Pista):
    """Pista contada en compases (desde 1) y tiempos (desde 0)."""
    def __init__(self, compases, T, tiempos=4):
        self.T, self.C, self.compases = T, T * tiempos, compases; super().__init__(compases * T * tiempos)
        self.usos = [[] for _ in range(6)]
        for c, (v, pan) in enumerate(((PIANO, "LR"), (PIANO, "L"), (CUERDA, "L"), (CUERDA, "LR"), (CUERDA, "R"), (BAJO, "LR"))): self.instrumento(0, c, v, pan)
        self.psg(0, 2, (400,), 15); self.psg(0, 3, None, 15, ruido=7)      # el ruido sigue al tercer tono

    def en(self, c, t=0): return int(round((c - 1) * self.C + t * self.T))

    def nota(self, t, c, n, dura, **k):
        t = int(t); dura = min(dura, self.n - t); self.usos[c].append((t, t + int(dura), n)); super().nota(t, c, n, dura, **k)

    def guardar(self, ruta):
        for c, u in enumerate(self.usos):       # dos notas a la vez en un canal: la primera callaría a la segunda
            u.sort(key=lambda q: q[0])
            for (a, b, n), (a2, _, n2) in zip(u, u[1:]): assert a2 >= b - 2, f"canal {c}: {n} en {a}-{b} pisa a {n2} en {a2} (compás {a2 / self.C + 1:.2f})"
        return super().guardar(ruta)

    def acordes(self, lista, fuerza, desde=1, cada=1, tiembla=0):
        """Tres cuerdas. fuerza(compás) = cuánto se atenúan; se mueve también con la nota puesta: así crecen. tiembla: ataques por tiempo."""
        for i, voces in enumerate(lista):
            a = desde + i * cada
            for k, n in enumerate(voces.split()):
                t0, t1 = self.en(a), self.en(a + cada); cents = (-5, 0, 5)[k]
                if tiembla:
                    paso = self.T / tiembla; m = int(round((t1 - t0) / paso))
                    for q in range(m):
                        t = t0 + q * paso; self.nota(t, 2 + k, n, paso, baja=max(0, fuerza(1 + t / self.C) + (q % 2) * 4), cents=cents)
                else:
                    self.nota(t0 + 3 * k, 2 + k, n, t1 - t0 - 3 * k - 2, baja=max(0, fuerza(a)), cents=cents); antes = None
                    for t in range(t0 + 6 + k * 2, t1 - 6, 6):
                        v = max(0, int(fuerza(1 + t / self.C)))
                        if v != antes: self.volumen(t, 2 + k, v); antes = v

    def melodia(self, c, notas, baja=0, eco=None, desde=0, octava=0, vibra=False):
        """notas: (compás, tiempo, nota, tiempos). eco: canal para repetirla tres cuartos de tiempo después."""
        for a, t, n, d in notas:
            x = self.en(a + desde, t); b = baja(a + desde + t * self.T / self.C) if callable(baja) else baja
            self.nota(x, c, midi(n) + octava, d * self.T, baja=max(0, b), cents=3, vibra_en=24 if vibra and d * self.T > 40 else None)
            if eco is not None: self.nota(x + int(self.T * .75), eco, midi(n) + octava, d * self.T - 2, baja=max(0, b) + 9)

    def golpe(self, t, c=1, fuerte=0, alto=150, bajo=44, cae=9, dura=18):
        """Un golpe de bombo: el tono cae en unos cuadros."""
        t = int(t); self.nota(t, c, 33, dura, baja=fuerte)
        for q in range(cae + 1): self.tono(t + q, c, alto * (bajo / alto) ** (q / cae))

    def ruido(self, t, dura, att, cae, tono=20, sube=0):
        for q in range(0, int(dura), 2):
            if t + q < self.n: self.psg(t + q, 2, (int(max(4, tono + sube * q)),), 15); self.psg(t + q, 3, None, att + q * cae)
        if t + dura < self.n: self.psg(t + dura, 3)

    def subida(self, a, b, desde=14, hasta=5):
        """Ruido que se aclara y crece hasta cortarse de golpe: anuncia el estallido."""
        for t in range(int(a), int(b), 4):
            x = (t - a) / (b - a); self.psg(t, 2, (int(300 * (1 - x) ** 1.5 + 12),), 15); self.psg(t, 3, None, desde + (hasta - desde) * x)
        if b < self.n: self.psg(b, 3)

    def viento(self, a, b, hondo=11):
        for t in range(int(a), int(b), 4):
            x = 2 * math.pi * t / self.n; s = .6 * math.sin(3 * x - 1.2) + .4 * math.sin(7 * x + .6); self.psg(t, 2, (int(46 - 22 * s),), 15); self.psg(t, 3, None, hondo + 2 - 2 * s)
        if b < self.n: self.psg(b, 3)

    def caja(self, t, n, att=8, eco=20, cae=4.6):
        """Caja de música: el tono limpio del PSG, con su caída y un eco."""
        t = int(t)
        for c, d, mas in ((0, 0, 0), (1, eco, 3.5)):
            for q in range(0, 28, 2):
                if t + d + q < self.n: self.psg(t + d + q, c, n if q == 0 else None, att + mas + q / cae)

    def latido(self, a, b, cada, fuerte, c=1):
        """tum-tum del corazón, desde a hasta b."""
        t = a
        while t + 26 < b: f = int(fuerte(t)) if callable(fuerte) else fuerte; self.golpe(t, c, f, 90, 40); self.golpe(t + 18, c, f + 5, 80, 38); t += cada


MOTIVO = [(1, 0, "A4", 1), (1, 1, "F5", 1.5), (1, 2.5, "E5", .5), (1, 3, "D5", 1)]


# --- la intro ---------------------------------------------------------------------------------------------------------
def intro_lab():        # el festejo: la única música feliz del juego; la caja de música toca el motivo en mayor
    o = Obra(4, 40)
    o.acordes(["A3 D4 F#4", "B3 D4 G4", "A3 C#4 E4", "B3 D4 G4"], lambda c: 9 if c < 4 else 9 + (c - 4) * 4)
    for c, n in enumerate(("D2", "G1", "A1", "G1")): o.nota(o.en(c + 1), 5, n, o.C - 4, baja=12)
    for c, v in enumerate(("D5 F#5 A5 F#5", "D5 G5 B5 G5", "E5 A5 C#6 A5", "D5 G5 B5 G5")):
        for i in range(8): o.caja(o.en(c + 1, i / 2), v.split()[i % 4], 7 + i % 2)
    o.melodia(0, [(1, 0, "A4", 1), (1, 1, "F#5", 1.5), (1, 2.5, "E5", .5), (1, 3, "D5", 1), (2, 0, "B4", 1), (2, 1, "G5", 1.5), (2, 2.5, "F#5", .5), (2, 3, "D5", 1), (3, 0, "E5", 2), (3, 2, "C#5", 2), (4, 0, "D5", 3)], 3, eco=1)
    return o


def intro_cable():      # el puerto rojo y la mente que despierta: un latido que se acerca y un acorde que no resuelve
    o = Obra(4, 36); f = lambda c: curva([(1, 22), (3.6, 1), (5, 0)], c)
    o.acordes(["D4 Eb4 A4", "D4 Eb4 A4", "D4 E4 Bb4", "D4 E4 Bb4"], f, tiembla=4)
    o.nota(0, 5, "D2", 2 * o.C, baja=8); o.nota(2 * o.C, 5, "C#2", 2 * o.C, baja=3)
    o.latido(0, o.n, 48, lambda t: 14 - 14 * t / o.n)
    for i in range(16):
        if i % 4 != 3: o.nota(i * o.T, 0, ("A5", "Bb5", "E6")[i % 3], o.T - 6, baja=16 - i * .7)
    o.subida(o.en(3), o.en(4, 1), 14, 7)
    return o


def intro_haz():        # el rayo sale al cielo: todo suena a la vez, y queda el espacio, donde algo escucha
    o = Obra(4, 52)
    o.instrumento(0, 1, GOLPE); o.golpe(0, 1, 0, 200, 36, 16); o.golpe(24, 1, 5, 120, 36, 12)
    o.instrumento(60, 1, CANTO, "LR")
    o.acordes(["A3 D4 F4", "Bb3 D4 G4", "A3 D4 Eb4", "G#3 D4 Eb4"], lambda c: curva([(1, 0), (1.6, 0), (3, 7), (4.4, 3), (5, 6)], c))
    for k, (n, b) in enumerate((("D2", 0), ("Bb1", 3), ("G1", 7), ("G#1", 5))): o.nota(o.en(k + 1), 5, n, o.C - 3, baja=b)
    o.instrumento(0, 0, CAMPANA); o.nota(0, 0, "D4", 2 * o.T, baja=0)
    o.melodia(1, [(1, 2, "A4", .9), (1, 3, "F5", 1.4), (2, .5, "E5", .5), (2, 1, "D5", 2.5)], 2, vibra=True)
    for c, t, n in ((3, 0, "Eb5"), (3, 2, "D5"), (4, 0, "Eb5"), (4, 1, "D5"), (4, 2, "G#5")): o.nota(o.en(c, t), 0, n, o.T - 2, baja=9)
    o.ruido(0, 90, 2, .14, 14, .6); o.viento(o.en(3), o.n, 10)
    return o


def intro_orbita():     # llegan: marcha pesada, metal y bronces en medio tono
    o = Obra(4, 32); o.instrumento(0, 5, SIERRA); o.instrumento(0, 1, GOLPE)
    for c in (2, 3, 4): o.instrumento(0, c, BRONCE, ("L", "LR", "R")[c - 2])
    o.acordes(["D3 A3 D4", "Eb3 Bb3 Eb4", "D3 A3 D4", "F3 Ab3 Eb4"], lambda c: curva([(1, 9), (4, 1), (5, 0)], c))
    for c, n in enumerate(("D2", "Eb2", "D2", "F2")):
        for i, d in enumerate((0, .75, 1.5, 2, 2.75, 3.5)): o.nota(o.en(c + 1, d), 5, midi(n) + (0, 0, 12, 0, 0, 11)[i], .5 * o.T, baja=5 + (i % 3) * 3)
        for t in (0, 2): o.golpe(o.en(c + 1, t), 1, 1)
        o.ruido(o.en(c + 1, 1), 16, 5, .5, 16); o.ruido(o.en(c + 1, 3), 16, 4, .5, 16)
    o.instrumento(0, 0, METAL)
    for c, n in ((1, "D3"), (3, "C#3"), (4, "G#2")): o.nota(o.en(c), 0, n, 2 * o.T, baja=0)
    return o


def intro_tunel():      # la huida: arpegio que no para y el motivo corriendo encima
    o = Obra(6, 26); a = ["A3 D4 F4", "Bb3 D4 F4", "G3 C4 E4", "A3 C4 F4", "Bb3 D4 G4", "A3 C#4 G4"]
    o.acordes(a, lambda c: curva([(1, 8), (6, 1), (7, 0)], c)); o.instrumento(0, 1, GOLPE)
    for c, (v, b) in enumerate(zip(a, ("D2", "Bb1", "C2", "F2", "G1", "A1"))):
        w = [midi(n) + 24 for n in v.split()]
        for i in range(16):
            t = o.en(c + 1) + int(i * o.T / 4); o.psg(t, i % 2, w[(0, 1, 2, 1)[i % 4]] + (12 if i % 8 == 6 else 0), 7.5 - c * .3); o.psg(t + 5, i % 2, None, 11)
        for i in range(8): o.nota(o.en(c + 1, i / 2), 5, midi(b) + 12 * (i % 2), o.T / 2, baja=5 + 4 * (i % 2))
        for t in range(4): o.golpe(o.en(c + 1, t), 1, 6); o.ruido(o.en(c + 1, t + .5), 8, 10, .6, 8)
    o.instrumento(0, 0, CANTO)
    o.melodia(0, [(1, 0, "A4", 1), (1, 1, "F5", 2), (1, 3, "E5", 1), (2, 0, "D5", 3), (3, 0, "C5", 1), (3, 1, "G5", 2), (3, 3, "F5", 1), (4, 0, "A5", 3), (5, 0, "Bb5", 2), (5, 2, "A5", 1), (5, 3, "G5", 1), (6, 0, "A5", 2), (6, 2, "C#6", 2)], 1, vibra=True)
    return o


def intro_despertar():  # el maniquí abre el visor: el piano solo
    o = Obra(4, 50)
    o.acordes(["A3 D4 F4", "Bb3 D4 F4", "A3 C4 F4", "A3 D4 E4"], lambda c: curva([(1, 22), (2, 14), (4, 9), (5, 16)], c))
    for k, n in enumerate(("D2", "Bb1", "F2", "D2")): o.nota(o.en(k + 1), 5, n, o.C - 3, baja=14)
    o.melodia(0, MOTIVO + [(2, 0, "D5", 1), (2, 1, "C5", 1), (2, 2, "A4", 2), (3, 0, "A4", 1), (3, 1, "A5", 1.5), (3, 2.5, "G5", .5), (3, 3, "F5", 1), (4, 0, "E5", 1), (4, 1, "D5", 2.5)], 0, eco=1)
    o.viento(0, o.n, 12)
    return o


def intro_descenso():   # la nave baja al núcleo: el bajo cae por semitonos y todo crece hasta el último mensaje
    o = Obra(8, 40); f = lambda c: curva([(1, 14), (5, 6), (8, 0), (9, 0)], c)
    o.acordes(["A3 D4 F4", "A3 C#4 F4", "A3 C4 F4", "G#3 B3 F4"], f); o.acordes(["Bb3 D4 G4", "A3 D4 F4", "Bb3 Eb4 G4", "A3 C#4 G4"], f, desde=5, tiembla=4)
    for k, n in enumerate(("D2", "C#2", "C2", "B1", "Bb1", "A1", "Eb2", "A1")): o.nota(o.en(k + 1), 5, n, o.C - 3, baja=9 - k)
    o.instrumento(0, 1, GOLPE); o.latido(0, o.n, 80, lambda t: 10 - 10 * t / o.n)
    o.instrumento(0, 0, METAL)
    for c, n in ((1, "D3"), (3, "C3")): o.nota(o.en(c), 0, n, 3 * o.T, baja=4)
    o.instrumento(o.en(5) - 3, 0, BRONCE)
    o.melodia(0, [(5, 0, "D4", 1), (5, 1, "Bb4", 1.5), (5, 2.5, "A4", .5), (5, 3, "G4", 1), (6, 0, "F4", 2), (6, 2, "D4", 2), (7, 0, "G4", 1), (7, 1, "Eb5", 2), (7, 3, "D5", 1), (8, 0, "C#5", 4)], lambda c: 7 - (c - 5) * 2, vibra=True)
    o.subida(o.en(6), o.en(8), 13, 7); o.ruido(o.en(8), 60, 4, .18, 20, 1)
    return o


# --- título y prólogo ---------------------------------------------------------------------------------------------------
def titulo():
    o = Obra(12, 60)
    o.acordes(["A3 D4 F4", "Bb3 D4 F4", "A3 C4 F4", "G3 C4 E4", "A3 D4 F4", "Bb3 D4 G4", "G3 Bb3 E4", "A3 C#4 E4", "Bb3 D4 F4", "A3 C4 F4", "Bb3 D4 G4", "A3 D4 E4"], lambda c: curva([(1, 13), (4, 8), (5, 6), (8.9, 0), (10, 1), (13, 13)], c))
    for k, n in enumerate(("D2", "Bb1", "F2", "C2", "D2", "G1", "E2", "A1", "Bb1", "F2", "G1", "D2")): o.nota(o.en(k + 1), 5, n, o.C - 3, baja=9 if k < 4 else 4)
    o.melodia(0, MOTIVO + [(2, 0, "D5", 1), (2, 1, "C5", 1), (2, 2, "A4", 2), (3, 0, "A4", 1), (3, 1, "A5", 1.5), (3, 2.5, "G5", .5), (3, 3, "F5", 1), (4, 0, "E5", 1), (4, 1, "C5", 2)], 1, eco=1)
    o.instrumento(o.en(5) - 3, 1, CANTO, "LR")
    o.melodia(1, [(5, 0, "A4", 1), (5, 1, "F5", 1.5), (5, 2.5, "E5", .5), (5, 3, "D5", 1), (6, 0, "Bb5", 2.5), (6, 2.5, "A5", .5), (6, 3, "G5", 1), (7, 0, "Bb5", 1.5), (7, 1.5, "A5", .5), (7, 2, "G5", 2), (8, 0, "A5", 2), (8, 2, "C#6", 2),
                  (9, 0, "D6", 3), (9, 3, "C6", 1), (10, 0, "A5", 3), (10, 3, "F5", 1), (11, 0, "G5", 2), (11, 2, "F5", 2), (12, 0, "E5", 1), (12, 1, "D5", 2.5)], lambda c: curva([(5, 5), (9, 0), (11, 4), (13, 12)], c), vibra=True)
    for c in range(5, 12):
        for i, n in enumerate(("D3", "A3", "D4", "A3") if c not in (6, 7, 8, 11) else {6: ("G3", "Bb3", "D4", "Bb3"), 7: ("E3", "Bb3", "E4", "Bb3"), 8: ("E3", "A3", "C#4", "A3"), 11: ("G3", "Bb3", "D4", "Bb3")}[c]): o.nota(o.en(c, i), 0, n, o.T, baja=6 + i % 2 * 3)
    for c, v in ((3, "F5 A5 C6 A5"), (4, "E5 G5 C6 G5"), (9, "F5 Bb5 D6 Bb5"), (10, "F5 A5 C6 A5"), (11, "G5 Bb5 D6 Bb5")):
        for i in range(8): o.caja(o.en(c, i / 2), v.split()[i % 4], 8.5 + i % 2)
    o.viento(0, o.en(5), 11); o.viento(o.en(12), o.n, 11)
    return o


def pro_red():          # los dedos y las cámaras: máquina despierta, gotas eléctricas y un bajo que vigila
    o = Obra(8, 32); f = lambda c: curva([(1, 24), (4, 10), (8, 3), (9, 6)], c)
    o.acordes(["A3 D4 E4", "A3 D4 Eb4", "Bb3 D4 E4", "A3 D4 Eb4"], f, cada=2); o.instrumento(0, 1, GOLPE)
    for c in range(1, 9):
        r = ("D2", "D2", "D2", "Eb2")[(c - 1) % 4]
        for i, d in enumerate((0, 1.5, 2, 3.5)): o.nota(o.en(c, d), 5, midi(r) + (0, 0, 12, 1)[i], .5 * o.T, baja=9 - c * .5 + i % 2 * 4)
        if c > 2: o.golpe(o.en(c), 1, 6); o.golpe(o.en(c, 2.5), 1, 10)
        for i, n in enumerate(("D6", "A6", "Eb6", "D7", "A6", "E6")):
            if (c * 5 + i * 3) % 4 != 1: o.caja(o.en(c, i * .625), n, 9 + (i + c) % 3, 14, 3)
    o.instrumento(0, 0, METAL)
    for c in (1, 5): o.nota(o.en(c), 0, "D3", 3 * o.T, baja=6)
    return o


def pro_cuerpo():       # se mira las manos: el motivo, y al final decide pelear
    o = Obra(6, 46); o.acordes(["A3 D4 F4", "Bb3 D4 F4", "G3 C4 E4", "A3 C4 F4", "Bb3 D4 G4", "A3 C#4 E4"], lambda c: curva([(1, 16), (4, 8), (7, 0)], c))
    for k, n in enumerate(("D2", "Bb1", "C2", "F2", "G1", "A1")): o.nota(o.en(k + 1), 5, n, o.C - 3, baja=13 - 2 * k)
    o.melodia(0, MOTIVO + [(2, 0, "D5", 2), (2, 2, "F5", 2), (3, 0, "G5", 1), (3, 1, "E5", 2), (3, 3, "C5", 1), (4, 0, "A4", 1), (4, 1, "A5", 1.5), (4, 2.5, "G5", .5), (4, 3, "F5", 1)], 1, eco=1)
    o.instrumento(o.en(5, 1), 1, GOLPE, "LR"); o.latido(o.en(5, 1), o.n, 46, lambda t: 8 - 8 * (t - o.en(5)) / (o.n - o.en(5)))
    o.melodia(0, [(5, 0, "Bb5", 2), (5, 2, "A5", 1), (5, 3, "G5", 1), (6, 0, "A5", 2), (6, 2, "C#6", 2)], 0); o.subida(o.en(5), o.n - 4, 14, 7)
    return o


# --- el centro comercial, cada vez peor -----------------------------------------------------------------------------------
def lamento2():
    o = Obra(20, 54); f = lambda c: curva([(1, 15), (4.9, 7), (5, 11), (8.9, 4), (9, 8), (12.9, 2), (13, 10), (16.9, 0), (17, 9), (21, 15)], c)
    A = ["A3 D4 F4", "A3 D4 F4", "Bb3 D4 F4", "A3 C#4 E4"]
    o.acordes(A + ["A3 D4 F4", "Bb3 Eb4 G4", "Bb3 D4 G4", "A3 C#4 G4", "A3 D4 F4", "Bb3 D4 F4", "Bb3 Eb4 G4", "A3 C#4 G4"], f)
    o.acordes(["A3 D4 F4", "Bb3 Eb4 F#4", "B3 E4 G4", "C4 F4 G#4"], f, desde=13, tiembla=4); o.acordes(["A3 D4 E4", "A3 D4 F4", "Bb3 D4 F4", "A3 C#4 E4"], f, desde=17)
    bajo = ["D2", "D2", "Bb1", "A1", "D2", "Eb2", "G1", "A1", "D2", "Bb1", "Eb2", "A1"]
    for c, b in enumerate(bajo, 1):                                         # el pulso: corcheas que tropiezan
        for i, (d, m) in enumerate(((0, 0), (.5, 0), (1.5, 12), (2, 0), (2.5, 0), (3.5, 7))): o.nota(o.en(c, d), 5, midi(b) + m, .5 * o.T, baja=(12 if c < 5 else 8) + (0, 5, 5, 1, 5, 4)[i])
    for i, b in enumerate(("D2", "Eb2", "E2", "F2", "F#2", "G2", "G#2", "A2")):  # el crescendo: sube por semitonos
        for q in range(4): o.nota(o.en(13, i * 2 + q / 2), 5, midi(b), .5 * o.T, baja=9 - i + q % 2 * 3)
    for c in range(17, 21): o.nota(o.en(c), 5, ("D2", "D2", "Bb1", "A1")[c - 17], o.C - 4, baja=9 + (c - 17))
    o.melodia(0, [(1, 1, "A4", 1), (1, 2, "F5", 2), (2, 1, "E5", 1), (2, 2, "D5", 2), (3, 1, "D5", 1), (3, 2, "F5", 2), (4, 0, "E5", 2), (4, 2, "C#5", 1)], 3, eco=1)
    o.melodia(0, MOTIVO + [(2, 0, "Eb5", 1.5), (2, 1.5, "D5", .5), (2, 2, "Bb4", 2), (3, 0, "Bb4", 1), (3, 1, "G5", 1.5), (3, 2.5, "F5", .5), (3, 3, "D5", 1), (4, 0, "E5", 2), (4, 2, "C#5", 1)], 0, eco=1, desde=4)
    o.instrumento(o.en(9) - 3, 1, CANTO, "LR")
    o.melodia(1, [(9, 0, "A5", 2), (9, 2, "F5", 1), (9, 3, "D5", 1), (10, 0, "Bb5", 2.5), (10, 2.5, "A5", .5), (10, 3, "F5", 1), (11, 0, "G5", 1), (11, 1, "Eb5", 1), (11, 2, "Bb5", 2), (12, 0, "A5", 2), (12, 2, "C#6", 1.8)], 1, vibra=True)
    for c in range(9, 13):
        for t in (0, 2): o.nota(o.en(c, t), 0, ("D4", "F4", "Eb4", "E4")[c - 9], o.T, baja=7)
    o.instrumento(o.en(13) - 2, 1, GOLPE)
    for i in range(16): o.golpe(o.en(13, i), 1, 9 - i * .6)
    for i, n in enumerate(("D5", "Eb5", "E5", "F5", "F#5", "G5", "G#5", "A5")): o.nota(o.en(13, i * 2), 0, n, 2 * o.T, baja=9 - i)
    o.subida(o.en(14), o.en(17), 14, 5); o.golpe(o.en(17), 1, 0, 170, 36, 14); o.ruido(o.en(17), 80, 3, .16, 24, 1)
    o.instrumento(o.en(17, 1), 1, PIANO, "L"); o.melodia(0, [(17, 2, "A4", 1), (17, 3, "F5", 1), (18, 2, "E5", 2), (19, 1, "D5", 2), (20, 1, "C#5", 2)], 4, eco=1)
    for c in range(5, 13):
        v = [midi(n) + 24 for n in {5: "D3 F3 A3", 6: "Eb3 G3 Bb3", 7: "D3 G3 Bb3", 8: "E3 G3 C#4", 9: "D3 F3 A3", 10: "D3 F3 Bb3", 11: "Eb3 G3 Bb3", 12: "E3 G3 C#4"}[c].split()]
        for i in range(8): o.caja(o.en(c, i / 2), v[(0, 1, 2, 1, 2, 0, 1, 2)[i]], 9 + i % 2, 13)
    o.viento(0, o.en(9), 12); o.viento(o.en(18), o.n, 11)
    return o


def lamento3():
    o = Obra(24, 44); f = lambda c: curva([(1, 14), (4.9, 6), (5, 9), (8.95, 0), (9, 12), (12.9, 5), (13, 6), (16.9, 2), (17, 11), (20.95, 0), (21, 8), (25, 14)], c)
    o.acordes(["A3 D4 Eb4", "A3 D4 Eb4", "Bb3 D4 E4", "G#3 D4 F4"], f)
    o.acordes(["A3 D4 F4", "Bb3 Eb4 G4", "B3 F4 G#4", "C#4 E4 Bb4"], f, desde=5, tiembla=4)
    o.acordes(["A3 D4 F4", "Bb3 D4 F4", "Bb3 Eb4 G4", "A3 C#4 G4", "A3 D4 F4", "Bb3 D4 G4", "G#3 D4 F4", "A3 C#4 Bb4"], f, desde=9)
    o.acordes(["D4 F4 A4", "Eb4 F#4 Bb4", "E4 G4 C#5", "F4 G#4 D5"], f, desde=17, tiembla=4); o.acordes(["A3 D4 Eb4", "A3 D4 Eb4"], f, desde=21, cada=2)
    for c in list(range(1, 5)) + list(range(9, 17)):
        b = midi({1: "D2", 2: "D2", 3: "D2", 4: "D2", 9: "D2", 10: "Bb1", 11: "Eb2", 12: "A1", 13: "D2", 14: "G1", 15: "G#1", 16: "A1"}[c])
        for i in range(8): o.nota(o.en(c, i / 2), 5, b + (0, 0, 12, 0, 0, 1, 0, 11)[i], .5 * o.T, baja=(8 if c < 5 else 5) + (0, 4, 3, 5, 1, 2, 5, 3)[i])
    for a, notas in ((5, "D2 Eb2 F2 F#2 G2 G#2 A2 Bb2"), (17, "D2 Eb2 E2 F2 F#2 G2 G#2 A2")):
        for i, b in enumerate(notas.split()):
            for q in range(8): o.nota(o.en(a, i * 2 + q / 4), 5, midi(b), o.T / 4, baja=8 - i + (q % 2) * 3)
    for c in (21, 23): o.nota(o.en(c), 5, "D2", 2 * o.C - 4, baja=c - 13)
    o.instrumento(0, 1, GOLPE)
    for c in range(1, 25):
        if 17 <= c < 21 or 5 <= c < 9:
            for t in range(4): o.golpe(o.en(c, t), 1, max(0, 8 - (c - (17 if c > 16 else 5)) * 2 - t * .5))
        else: o.golpe(o.en(c), 1, 5, 90, 40); o.golpe(o.en(c, .5), 1, 9, 80, 38); o.golpe(o.en(c, 2), 1, 7, 90, 40); o.golpe(o.en(c, 2.5), 1, 11, 80, 38)
    o.melodia(0, [(1, 1, "A4", .5), (1, 1.5, "F5", 1.5), (2, 1, "E5", 1), (2, 2, "Eb5", 2), (3, 1, "A4", .5), (3, 1.5, "F5", 1.5), (4, 1, "E5", .5), (4, 1.5, "G#5", 2)], 1)
    for i, n in enumerate("A5 Bb5 B5 C6 C#6 D6 Eb6 E6".split()):              # un grito que sube
        o.nota(o.en(5, i * 2), 0, midi(n) - 12, 2 * o.T, baja=8 - i)
    o.instrumento(o.en(9) - 2, 0, CANTO)
    o.melodia(0, [(9, 0, "A4", 1), (9, 1, "F5", 1.5), (9, 2.5, "E5", .5), (9, 3, "D5", 1), (10, 0, "D5", 1), (10, 1, "Bb5", 1.5), (10, 2.5, "A5", .5), (10, 3, "F5", 1), (11, 0, "Bb5", 2), (11, 2, "G5", 1), (11, 3, "Eb5", 1), (12, 0, "E5", 2), (12, 2, "C#5", 2),
                  (13, 0, "A5", 1), (13, 1, "D6", 2), (13, 3, "C6", 1), (14, 0, "Bb5", 2), (14, 2, "G5", 2), (15, 0, "G#5", 1.5), (15, 1.5, "F5", .5), (15, 2, "D6", 2), (16, 0, "C#6", 2), (16, 2, "Bb5", 1), (16, 3, "A5", 1)], lambda c: 3 if c < 13 else 0, vibra=True)
    o.instrumento(o.en(17) - 2, 0, BRONCE)
    o.melodia(0, [(17, 0, "A4", 1), (17, 1, "F5", 3), (18, 0, "Bb4", 1), (18, 1, "F#5", 3), (19, 0, "C#5", 1), (19, 1, "G5", 3), (20, 0, "D5", 1), (20, 1, "G#5", 1), (20, 2, "A5", 2)], lambda c: 7 - (c - 17) * 2, vibra=True)
    o.instrumento(o.en(21), 0, METAL); o.nota(o.en(21), 0, "D3", 4 * o.T, baja=0); o.instrumento(o.en(22) - 2 + o.T, 0, PIANO)
    o.melodia(0, [(22, 2, "A4", 1), (22, 3, "F5", 1), (23, 2, "E5", 2), (24, 1, "Eb5", 2)], 3)
    for a, b in ((6, 9), (18, 21)): o.subida(o.en(a), o.en(b), 14, 4); o.ruido(o.en(b), 80, 3, .15, 24, 1)
    for c in range(9, 17):
        for t in (1, 3): o.ruido(o.en(c, t), 10, 9, .6, 10)
        for i in range(8): o.caja(o.en(c, i / 2), ("D6", "A5", "Eb6", "D6", "A5", "F6", "E6", "Bb5")[i], 10, 11)
    o.viento(0, o.en(5), 11); o.viento(o.en(22), o.n, 11)
    return o


# --- el jefe del centro comercial --------------------------------------------------------------------------------------
def bateria(o, c, bombo, caja, plato=(0, 1, 2, 3), fuerte=0):
    """Un compás de batería: bombo y caja en el canal 1 (la caja es un golpe agudo con ruido), plato en el ruido."""
    for t in sorted(set(bombo) - set(caja)): o.golpe(o.en(c, t), 1, fuerte + (5 if t % 1 == 0 else 7), 190, 46, 7, 10)
    for t in caja: o.golpe(o.en(c, t), 1, fuerte + 5, 330, 150, 6, 10)
    for t in sorted(set(plato) | set(caja)):
        if t in caja: o.ruido(o.en(c, t), 14, 1 + fuerte / 4, .75, 11)
        else: o.ruido(o.en(c, t), 6, 8 + fuerte / 4, .9, 3)


def guitarras(o, c, riff, raiz, baja=0):
    """El riff en quintas: la nota grave a la izquierda, su quinta a la derecha y el bajo una octava más abajo.
    riff: (tiempo, semitonos, tiempos, apagada)."""
    for t, m, d, muda in riff:
        n = midi(raiz) + m; dura = d * o.T * (.62 if muda else 1); b = baja + (4 if muda else 0)
        o.nota(o.en(c, t), 2, n, dura, baja=b, cents=-6); o.nota(o.en(c, t), 4, n + 7, dura, baja=b + 1, cents=6); o.nota(o.en(c, t), 5, n - 12 if n > 45 else n, dura, baja=max(0, b - 1))


GALOPE = [(0, 0, .5, 1), (.5, 0, .25, 1), (.75, 0, .25, 1), (1, 0, .5, 1), (1.5, 0, .25, 1), (1.75, 0, .25, 1), (2, 3, .5, 0), (2.5, 0, .25, 1), (2.75, 0, .25, 1), (3, 6, .5, 0), (3.5, 5, .5, 0)]
GALOPE_B = GALOPE[:6] + [(2, 1, 1, 0), (3, 0, .5, 1), (3.5, 1, .5, 0)]
PESADO = [(0, 0, 1.5, 0), (1.5, 0, .5, 1), (2, 1, 1, 0), (3, 0, .5, 1), (3.5, 6, .5, 0)]
CORRE = [(i / 4, (0, 0, 0, 3, 0, 0, 0, 1, 0, 0, 0, 6, 0, 5, 3, 1)[i], .25, i % 4 != 3) for i in range(16)]
ABIERTO = [(0, 0, 1, 0), (1, 0, .5, 1), (1.5, 0, .5, 1), (2, 0, 1, 0), (3, 0, .5, 1), (3.5, 0, .5, 1)]


def jefe():
    """Metal, 164 por minuto: riff en quintas, doble bombo y dos guitarras que cantan el motivo de SERA a dúo."""
    T = 22; o = Obra(48, T); o.instrumento(0, 5, SIERRA); o.instrumento(0, 1, GOLPE); o.instrumento(0, 2, GUITARRA, "L"); o.instrumento(0, 4, GUITARRA, "R")
    o.instrumento(0, 0, SOLISTA); o.instrumento(0, 3, SOLISTA)
    doble = [i / 2 for i in range(8)]; plato = (0, .5, 1.5, 2, 2.5, 3.5)
    def duo(notas, desde, baja=0):              # la segunda guitarra, una tercera o cuarta por debajo dentro de re menor
        escala = [n for n in range(40, 100) if n % 12 in (2, 4, 5, 7, 9, 10, 0)]
        for c, t, n, d in notas:
            m = midi(n); abajo = max(q for q in escala if m - q >= 3); b = baja + (0 if d >= 1 else 1)
            for canal, nn, bb, cc in ((0, m, b, 0), (3, abajo, b + 4, 7)): o.nota(o.en(c + desde - 1, t), canal, nn, d * T, baja=bb, cents=cc, vibra_en=16 if d >= 1.5 else None)
    # 1-4  el jefe entra: acordes sueltos, golpes y silencio
    for c, m in ((1, 0), (2, 1), (3, 0), (4, 6)): guitarras(o, c, [(0, m, 3 if c < 4 else 2, 0)] + ([(3, m, .5, 1), (3.5, m, .5, 1)] if c < 4 else [(2 + i / 4, m, .25, 0) for i in range(8)]), "D2"); bateria(o, c, (0, 3, 3.5) if c < 4 else (0, 1), (2, 2.5, 3, 3.5) if c == 4 else (), (0,))
    # 5-12  el riff
    for c in range(5, 13): guitarras(o, c, GALOPE if c % 4 != 0 else CORRE, "D2"); bateria(o, c, (0, .5, 2, 2.5) if c < 9 else doble, (1, 3), plato if c < 12 else (0, 2))
    for c, n in ((9, "D6"), (11, "Eb6")): duo([(1, 0, n, 1), (1, 1, "A5", .5), (1, 1.5, "Bb5", .5), (1, 2, "G#5", 2)], c, 3)
    # 13-20  el motivo de SERA, ancho, sobre el galope
    for c, r in zip(range(13, 21), "D2 Bb1 C2 A1 D2 F2 Eb2 A1".split()): guitarras(o, c, ABIERTO, r, 2); bateria(o, c, (0, 1.5, 2, 2.5), (1, 3), plato)
    duo([(1, 0, "A4", 1), (1, 1, "F5", 2), (1, 3, "E5", 1), (2, 0, "D5", 2.5), (2, 2.5, "E5", .5), (2, 3, "F5", 1), (3, 0, "G5", 2), (3, 2, "E5", 1), (3, 3, "C5", 1), (4, 0, "E5", 2), (4, 2, "C#5", 2),
         (5, 0, "A4", 1), (5, 1, "A5", 2), (5, 3, "G5", 1), (6, 0, "F5", 1), (6, 1, "C6", 2), (6, 3, "A5", 1), (7, 0, "Bb5", 1.5), (7, 1.5, "A5", .5), (7, 2, "G5", 2), (8, 0, "A5", 2), (8, 2, "C#6", 2)], 13)
    # 21-28  pesado: a medio paso, luego crece por semitonos
    for c in range(21, 25): guitarras(o, c, PESADO, "D2"); bateria(o, c, (0, 1.5, 3.5), (2,), (0, 1, 2, 3))
    duo([(1, 2, "Eb5", 1), (1, 3, "D5", 1), (2, 2, "G#5", 1), (2, 3, "A5", 1), (3, 2, "Eb6", 1), (3, 3, "D6", 1), (4, 1, "Bb5", 1), (4, 2, "G#5", 2)], 21, 2)
    for c, r in zip(range(25, 29), ("D2", "Eb2", "F2", "F#2")):
        guitarras(o, c, [(i / 4, 0, .25, i % 4 > 0) for i in range(16)], r, 6 - (c - 25) * 2); bateria(o, c, doble, (1, 3) if c < 28 else (2, 2.5, 3, 3.5), ()) if c == 25 else [o.golpe(o.en(c, t), 1, max(4, 10 - (c - 25) * 2), 190, 46, 7, 10) for t in doble]
    for i, n in enumerate("D5 Eb5 F5 F#5 G5 G#5 A5 C#6".split()): o.nota(o.en(25, i * 2), 0, n, 2 * T, baja=8 - i, vibra_en=14); o.nota(o.en(25, i * 2), 3, midi(n) - 6, 2 * T, baja=11 - i, cents=6)
    o.subida(o.en(26), o.en(29), 13, 4)
    # 29-32  la solista corre: escala de re menor con la segunda rebajada
    for c in range(29, 33): guitarras(o, c, ABIERTO, ("D2", "Eb2", "C2", "A1")[c - 29], 2); bateria(o, c, doble, (1, 3), (0, 2))
    corre = ["D6 A5 F5 A5 D6 A5 F5 A5 E6 A5 F5 A5 F6 A5 D6 A5", "G6 Eb6 Bb5 Eb6 G6 Eb6 Bb5 Eb6 F6 Eb6 Bb5 Eb6 Eb6 Bb5 G5 Bb5", "E6 C6 G5 C6 E6 C6 G5 C6 G6 E6 C6 E6 C6 G5 E5 G5", "A5 C#6 E6 G6 E6 C#6 A5 G5 A5 Bb5 C#6 D6 E6 F6 G6 G#6"]
    for c, l in enumerate(corre): [o.nota(o.en(29 + c, i / 4), 0, n, T / 4, baja=i % 2) for i, n in enumerate(l.split())]
    for c, n in enumerate(("D5", "Eb5", "E5", "C#5")): o.nota(o.en(29 + c), 3, n, 4 * T, baja=6, vibra_en=20)
    # 33-44  todo a la vez: el motivo arriba, doble bombo sin parar
    for c, r in zip(range(33, 45), "D2 Bb1 G1 A1 D2 Bb1 Eb2 A1 D2 F2 Eb2 A1".split()): guitarras(o, c, [(i / 2, 0, .5, i % 4 not in (0, 3)) for i in range(8)], r); bateria(o, c, doble, (1, 3), (0, 1, 2, 3))
    duo([(1, 0, "A5", 1), (1, 1, "F6", 2), (1, 3, "E6", 1), (2, 0, "D6", 3), (2, 3, "C6", 1), (3, 0, "Bb5", 1), (3, 1, "D6", 2), (3, 3, "G5", 1), (4, 0, "A5", 2), (4, 2, "C#6", 2), (5, 0, "D6", 1), (5, 1, "A5", 1), (5, 2, "F6", 2), (6, 0, "E6", .5), (6, .5, "F6", .5), (6, 1, "D6", 3),
         (7, 0, "Eb6", 1), (7, 1, "G6", 2), (7, 3, "F6", 1), (8, 0, "E6", 2), (8, 2, "C#6", 2), (9, 0, "A5", 1), (9, 1, "F6", 1), (9, 2, "A5", 1), (9, 3, "E6", 1), (10, 0, "A5", 1), (10, 1, "C6", 1), (10, 2, "F6", 2), (11, 0, "G6", 2), (11, 2, "Eb6", 1), (11, 3, "Bb5", 1), (12, 0, "C#6", 1), (12, 1, "E6", 1), (12, 2, "A6", 2)], 33)
    # 45-48  el riff solo, y vuelve a entrar el jefe
    for c in range(45, 49): guitarras(o, c, GALOPE_B if c < 48 else CORRE, "D2"); bateria(o, c, (0, .5, 2, 2.5), (1, 3) if c < 48 else (1, 2, 3, 3.5), plato if c < 48 else (0,))
    return o


TEMAS = [intro_lab, intro_cable, intro_haz, intro_orbita, intro_tunel, intro_despertar, intro_descenso, titulo, pro_red, pro_cuerpo, lamento2, lamento3, jefe]

if __name__ == "__main__":
    for nombre, t in [("lamento", lamento.tema)] + [(f.__name__, f) for f in TEMAS]:
        p = t(); print(f"{nombre:16s}{p.guardar(f'{sys.argv[1]}/{nombre}.vgm'):7d} bytes  {p.n / 60:5.1f} s")
