"""Tema de prueba (30 dic 2026): lento, en re menor. 16 compases de 4 tiempos a 56 por minuto, 68 s, y vuelve a empezar.

  1-2    viento y un bajo que se queda; golpes de metal a lo lejos
  3-6    el motivo de SERA en un piano roto, con su eco
  7-10   el motivo sube; entra una caja de música
  11-14  lo canta una cuerda; pasos graves lo empujan
  15-16  queda el motivo solo, a pedazos

El motivo de SERA: la, fa (un salto de sexta) y baja por mi y re. Uso: python3 lamento.py salida.vgm"""
import math
import sys
from chip import Pista, Voz, midi

T = 64                                          # cuadros por tiempo
C = 4 * T
PIANO = Voz(4, 4, ((0, 1, 34, 31, 12, 6, 4, 5), (1, 1, 8, 31, 10, 6, 3, 5), (3, 7, 46, 31, 15, 9, 5, 6), (5, 2, 21, 31, 13, 8, 4, 6)))
CUERDA = Voz(4, 3, ((1, 1, 40, 11, 0, 0, 0, 5), (0, 1, 26, 9, 0, 0, 0, 5), (5, 2, 46, 10, 4, 0, 2, 5), (3, 1, 28, 8, 0, 0, 0, 5)), vibra=1)
CANTO = Voz(4, 5, ((0, 1, 31, 16, 6, 0, 2, 6), (0, 1, 17, 13, 5, 0, 1, 6), (1, 3, 48, 14, 6, 0, 3, 6), (2, 1, 25, 12, 0, 0, 0, 6)))
BAJO = Voz(4, 5, ((0, 1, 33, 20, 8, 2, 3, 6), (0, 1, 13, 18, 5, 2, 2, 6), (1, 0, 40, 18, 0, 0, 0, 6), (0, 1, 22, 16, 4, 1, 1, 6)))
METAL = Voz(4, 7, ((3, 11, 26, 31, 9, 6, 3, 4), (0, 1, 26, 31, 11, 8, 3, 4), (7, 7, 22, 31, 10, 6, 3, 4), (2, 3, 32, 31, 12, 9, 3, 4)))

# un acorde por compás: el bajo y tres voces
ACORDES = [("D2", "A3 D4 E4"), ("D2", "A3 D4 F4"),
           ("D2", "A3 D4 F4"), ("Bb1", "A3 D4 F4"), ("G1", "Bb3 D4 F4"), ("A1", "A3 D4 E4"),
           ("F2", "A3 C4 F4"), ("C2", "G3 C4 E4"), ("Bb1", "F3 A3 D4"), ("A1", "G3 C#4 E4"),
           ("D2", "A3 D4 F4"), ("Bb1", "Bb3 D4 F4"), ("F2", "A3 C4 F4"), ("A1", "G3 C#4 E4"),
           ("D2", "A3 D4 E4"), ("D2", "A3 D4 F4")]
# (compás, tiempo, nota, tiempos que dura)
PIANO_M = [(3, 0, "A4", 1), (3, 1, "F5", 1.5), (3, 2.5, "E5", .5), (3, 3, "D5", 1), (4, 0, "D5", 1), (4, 1, "C5", 1), (4, 2, "A4", 2),
           (5, 0, "G4", 1), (5, 1, "D5", 1.5), (5, 2.5, "C5", .5), (5, 3, "Bb4", 1), (6, 0, "A4", 2), (6, 2, "E4", 2),
           (7, 0, "A4", 1), (7, 1, "A5", 1.5), (7, 2.5, "G5", .5), (7, 3, "F5", 1), (8, 0, "E5", 1.5), (8, 1.5, "F5", .5), (8, 2, "G5", 1), (8, 3, "E5", 1),
           (9, 0, "D5", 1.5), (9, 1.5, "C5", .5), (9, 2, "F5", 1), (9, 3, "D5", 1), (10, 0, "E5", 2), (10, 2, "C#5", 2),
           (11, 0, "D4", 1), (11, 2, "A4", 1), (12, 0, "D4", 1), (12, 2, "F4", 1), (13, 0, "C4", 1), (13, 2, "F4", 1), (14, 0, "E4", 1), (14, 2, "G4", 1),
           (15, 1, "A4", 1), (15, 2, "F5", 2), (16, 1, "E5", 1), (16, 2, "D5", 2)]
CANTO_M = [(11, 0, "D5", 1.9), (11, 2, "F5", 1), (11, 3, "A5", 1), (12, 0, "Bb5", 2.5), (12, 2.5, "A5", .5), (12, 3, "F5", 1),
           (13, 0, "C6", 1.5), (13, 1.5, "Bb5", .5), (13, 2, "A5", 1), (13, 3, "F5", 1), (14, 0, "G5", 1), (14, 1, "E5", 1), (14, 2, "C#5", 2)]


def tema():
    p = Pista(16 * C); lugar = lambda c, t: int((c - 1) * C + t * T)
    p.instrumento(0, 0, PIANO); p.instrumento(0, 1, PIANO, "L"); p.instrumento(0, 5, BAJO)
    for c, pan in ((2, "L"), (3, "LR"), (4, "R")): p.instrumento(0, c, CUERDA, pan)
    # acordes: cada voz entra un poco después que la otra; crecen hasta el compás 13
    for k, (bajo, voces) in enumerate(ACORDES):
        t = k * C; f = (16, 12, 8, 7, 6, 5, 4, 3, 2, 2, 0, 0, 0, 1, 8, 14)[k]
        for i, n in enumerate(voces.split()): p.nota(t + 3 * i, 2 + i, n, C - 6 - 3 * i, baja=f, cents=(-4, 0, 5)[i])
        if 10 <= k < 14:
            for q, (d, m) in enumerate(((0, 0), (1.5, 12), (2, 0), (3.5, 7))): p.nota(t + d * T, 5, midi(bajo) + m, (1.5, .5, 1.5, .5)[q] * T, baja=(5, 13, 8, 13)[q])
        else: p.nota(t, 5, bajo, C - 4, baja=(13, 13, 11, 11, 11, 11, 9, 9, 9, 8, 0, 0, 0, 0, 12, 14)[k])
    # el piano y su eco, tres cuartos de tiempo después, del otro lado; en el canto calla el eco
    for c, t, n, d in PIANO_M:
        fondo = 11 <= c <= 14; a = lugar(c, t) + (3 if t % 1 else 0); p.nota(a, 0, n, d * T, baja=8 if fondo else (t % 2) * 2, cents=(-3 if c % 2 else 4))
        if not fondo and c != 10: p.nota(a + 48, 1, n, max(20, d * T - 4), baja=16)
    # el canto entra por el canal del eco
    p.instrumento(lugar(11, 0) - 4, 1, CANTO); fin = 0
    for c, t, n, d in CANTO_M: p.nota(lugar(c, t), 1, n, d * T, baja=2 if c < 13 else 0, vibra_en=26 if d >= 1 else None)
    p.instrumento(lugar(15, 0) + 8, 1, PIANO, "L")
    # metal lejano: usa el canal del eco donde está libre, o el del piano en silencio
    for c, t, n, b in ((1, 0, "D2", 0), (2, 2, "A1", 5)): p.instrumento(lugar(c, t), 1, METAL, "R" if t else "LR"); p.nota(lugar(c, t), 1, n, 2 * T, baja=b)
    p.instrumento(lugar(3, 0) - 6, 1, PIANO, "L"); p.instrumento(lugar(10, 0) + 60, 1, METAL, "R"); p.nota(lugar(10, 2), 1, "E2", 1.6 * T, baja=2)
    # caja de música en el PSG, compases 7 a 14: arpegio con caída y un eco más bajo
    for c in range(7, 15):
        v = [midi(n) + 12 for n in ACORDES[c - 1][1].split()]; orden = (v[0], v[1], v[2], v[1] + 12, v[2], v[1], v[0], v[1])
        for i, n in enumerate(orden):
            a = lugar(c, i / 2); base = (8.5 if c < 11 else 7) + (i % 2)
            for q in range(0, 32, 2): p.psg(a + q, 0, n if q == 0 else None, base + q / 4.6)
            for q in range(0, 32, 2): p.psg(a + 20 + q, 1, n if q == 0 else None, base + 3.5 + q / 5) if a + 20 + q < p.n - 40 else None
    for c in (0, 1): p.psg(lugar(15, 0) + 56, c)
    # viento: ruido que sigue al tercer tono; sube y baja sin repetirse igual
    for t in range(0, p.n, 4):
        x = 2 * math.pi * t / p.n; s = 0.55 * math.sin(3 * x - 1.2) + 0.30 * math.sin(7 * x + 0.6) + 0.15 * math.sin(13 * x); cerca = 1.0 if t < 2 * C or t > 14 * C else 0.35
        tono, att = int(46 - 22 * s), 14.4 - 2.6 * (s + 1) * (0.45 + 0.55 * cerca)
        q = t % (2 * T)                         # los pasos del clímax: ruido grave que cae en medio segundo
        if 10 * C <= t < 14 * C and q < 28: tono, att = 520 + 12 * q, 4 + q * 0.36
        p.psg(t, 2, (tono,), 15); p.psg(t, 3, None, att, ruido=7 if t == 0 else None)
    return p


if __name__ == "__main__": p = tema(); print(p.guardar(sys.argv[1]), "bytes,", p.n / 60, "s")
