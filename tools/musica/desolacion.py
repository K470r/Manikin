"""Tema de prueba (30 dic 2026): desolación que crece hasta reventar y se queda sola. Re menor, 76 s, compases de 6 pulsos.

Edwin pidió este carácter con una referencia. De ella se tomó cómo está construida, no su música: una nota que no se va nunca, un latido
que no para, pocos acordes que vuelven sin resolver, una voz lenta, un muro de sonido y, de golpe, nada. La melodía es el motivo de SERA.

  1-2    la nota sola (la) y el latido          11-14  la voz sube; las cuerdas tiemblan y aprietan
  3-6    entran el bajo y las cuerdas           15-22  el muro: guitarras, batería, la voz grita el motivo
  7-10   la voz de SERA, larga, estirándose     23-28  se corta: queda la nota, un piano a pedazos, y vuelve

Uso: python3 desolacion.py salida.vgm"""
import math
import sys
from chip import Voz, midi
from lamento import BAJO, CUERDA, PIANO
from temas import GOLPE, GUITARRA, SIERRA, SOLISTA, Obra, curva

T = 27
PULSO = Voz(4, 3, ((0, 1, 30, 31, 14, 9, 4, 7), (0, 1, 12, 31, 13, 9, 3, 7), (2, 4, 44, 31, 17, 12, 5, 7), (5, 2, 25, 31, 16, 11, 4, 7)))
VOZ = Voz(4, 5, ((0, 1, 30, 14, 5, 0, 2, 6), (1, 1, 14, 11, 4, 0, 1, 5), (1, 2, 42, 12, 5, 0, 2, 6), (5, 1, 21, 10, 0, 0, 0, 5)))
# todos los acordes llevan el la dentro: por eso la nota puede quedarse. bajo, cuerdas, latido
VUELTA = [("D2", "A3 D4 E4", "D4 A4 E5 A4 F5 A4"), ("Bb1", "Bb3 D4 F4", "D4 A4 F5 A4 D5 A4"), ("G1", "Bb3 D4 G4", "D4 A4 G4 Bb4 D5 A4"), ("F1", "A3 C4 F4", "C4 A4 F4 A4 C5 G4")]
CAIDA = ("E2", "G3 Bb3 E4", "E4 A4 G4 Bb4 E5 A4")            # la que cierra cada tramo: deja la pregunta abierta


def acorde(c): return CAIDA if c in (10, 14, 22) else VUELTA[(c - 3) % 4]


def desolacion():
    o = Obra(28, T, 6); o.instrumento(0, 1, PULSO); o.instrumento(0, 0, VOZ)
    # la nota: el la no se va nunca; respira, y al cortarse todo es lo único que queda
    for t in range(0, o.n, 4):
        c = o.compas(t); a = curva([(1, 11), (2.5, 9), (11, 10), (15, 8), (22.9, 8), (23, 7), (25, 9), (28.5, 11), (29, 13)], c) + .8 * math.sin(t / 31); o.psg(t, 0, "A4" if t == 0 else None, a)
    # cuerdas: entran de la nada; en 11-14 tiemblan
    f = lambda c: curva([(3, 18), (5, 11), (7, 13), (10.9, 9), (11, 12), (14.9, 4), (23, 17), (25, 13), (29, 24)], c)
    o.acordes([acorde(c)[1] for c in range(3, 11)], f, desde=3); o.acordes([acorde(c)[1] for c in range(11, 15)], f, desde=11, tiembla=2)
    # el latido: doce por compás, siempre igual; se acentúa el primero de cada tres
    for c in list(range(1, 15)) + list(range(25, 29)):
        v = (VUELTA[0] if c < 3 or c > 26 else acorde(c))[2].split(); b = curva([(1, 11), (3, 8), (10, 8), (15, 4), (25, 17), (27, 13), (29, 14)], c)
        for i in range(12):
            t = o.en(c, i / 2)
            if t < o.en(14, 5): o.nota(t, 1, v[i % 6], T / 2, baja=b + (0, 6, 4, 3, 7, 5)[i % 6])
            elif c > 24: o.nota(t, 1, v[i % 6], T / 2, baja=b + (0, 6, 4, 3, 7, 5)[i % 6])
    # bajo: una nota por compás; en la subida empuja, en el muro no para
    for c in range(3, 23):
        b = acorde(c)[0]
        if c < 11: o.nota(o.en(c), 5, b, o.C - 3, baja=12 - (c - 3) * .8)
        elif c < 15:
            for i in range(6): o.nota(o.en(c, i), 5, b, T, baja=10 - (c - 11) * 1.6 + (0, 4, 3, 1, 4, 3)[i])
        else:
            if c == 15: o.cambia(o.en(15), 5, SIERRA)
            for i in range(12): o.nota(o.en(c, i / 2), 5, midi(b) + (12 if midi(b) < 32 else 0), T / 2, baja=(0, 4, 3, 1, 4, 3)[i % 6])
    # la voz: el motivo de SERA muy despacio, y cada nota llega desde la anterior
    lenta = [(7, 0, "A4", 4, 0), (7, 4, "F5", 5, -2), (8, 3, "E5", 3, 1), (9, 0, "D5", 6, 1), (10, 1, "C5", 2, 1), (10, 3, "Bb4", 3, 1),
             (11, 0, "A4", 3, 0), (11, 3, "A5", 6, -3), (12, 3, "G5", 3, 1), (13, 0, "F5", 3, 1), (13, 3, "Bb5", 5, -2), (14, 2, "A5", 3.8, 1)]
    for c, t, n, d, de in lenta: o.desliza(o.en(c, t), 0, n, d * T, desde=de, en=26, baja=curva([(7, 10), (10, 7), (11, 7), (15, 3)], c), vibra_en=40 if d > 2 else None)
    # el muro
    o.subida(o.en(13), o.en(15), 15, 4); corte = o.en(23); o.cambia(o.en(15), 0, SOLISTA); o.cambia(o.en(14, 5), 1, GOLPE)
    for i in range(4): o.golpe(o.en(14, 5 + i / 4), 1, 8 - i * 2, 300, 120, 5, 6)
    for c, pan in ((2, "L"), (3, "LR"), (4, "R")): o.cambia(o.en(15), c, GUITARRA, pan)
    for c in range(15, 23):
        r = midi(acorde(c)[0]); r += 12 if r < 38 else 0; quinta = 6 if c == 22 else 7
        for k, (n, b) in enumerate(((r, 0), (r + 12 + (3 if c % 2 else 4) if c != 22 else r + 15, 6), (r + quinta, 1))):    # raíz, tercera y quinta: abierto
            for t, d in ((0, 3), (3, 3)) if c % 2 else ((0, 4.5), (4.5, 1.5)): o.nota(o.en(c, t), 2 + k, n, d * T, baja=b, cents=(-7, 0, 7)[k])
        caja = (3,) if c < 22 else (3, 4, 4.5, 5, 5.5)
        for t in (0, 1.5, 2.5, 4) if c % 2 else (0, 2, 2.5, 5): (o.golpe(o.en(c, t), 1, 2 if t == 0 else 5, 190, 42, 8, 12) if t not in caja else None)
        for t in caja: o.golpe(o.en(c, t), 1, 2, 330, 140, 6, 12)
        for i in range(12):                 # el latido sigue debajo, en el segundo tono
            o.psg(o.en(c, i / 2), 1, midi(acorde(c)[2].split()[i % 6]) + 12, 8 + (0, 3, 2, 1, 3, 2)[i % 6]); o.psg(o.en(c, i / 2) + 9, 1, None, 13)
        for t in range(6):
            if t in caja: o.ruido(o.en(c, t), 20, 2, .55, 12)
            elif c in (15, 19) and t == 0: o.ruido(o.en(c), 3 * T - 4, 2, .13, 9, .25)
            elif not (c in (15, 19) and t < 3): o.ruido(o.en(c, t), 14, 7, .55, 5)
    o.psg(corte, 1); o.psg(corte, 3)
    grito = [(15, 0, "A5", 2, 0), (15, 2, "F6", 6, -3), (16, 2, "E6", 1, 0), (16, 3, "D6", 6, 1), (17, 3, "C6", 1, 0), (17, 4, "D6", 2, 0), (18, 0, "A5", 5.5, 2),
             (19, 0, "A5", 1, 0), (19, 1, "F6", 4, -3), (19, 5, "G6", 1, -1), (20, 0, "F6", 3, 1), (20, 3, "D6", 3, 1), (21, 0, "Bb5", 1, 0), (21, 1, "G6", 5, -3), (22, 0, "E6", 3, 1), (22, 3, "A6", 2.8, -5)]
    for c, t, n, d, de in grito: o.desliza(o.en(c, t), 0, n, d * T, desde=de, en=16 if d > 1 else 6, baja=1 if d > 1 else 3, vibra_en=30 if d > 2 else None)
    # nada: la nota, un golpe hondo que se apaga y el piano a pedazos
    o.golpe(corte, 1, 0, 120, 30, 16, 40); o.cambia(o.en(24, 5), 1, PULSO)
    o.cambia(corte, 0, PIANO); o.cambia(corte, 5, BAJO)
    for c, pan in ((2, "L"), (3, "LR"), (4, "R")): o.cambia(corte, c, CUERDA, pan)
    for c, t, n, d, b in ((23, 4, "A4", 2, 4), (24, 0, "F5", 5, 2), (25, 1, "E5", 4, 5), (26, 0, "D5", 6, 6), (27, 2, "A4", 6, 9)): o.nota(o.en(c, t), 0, n, d * T, baja=b)
    o.acordes(["A3 D4 E4", "Bb3 D4 F4", "Bb3 D4 G4", "A3 D4 E4"], f, desde=25)
    for c, b in ((25, "D2"), (26, "Bb1"), (27, "G1"), (28, "D2")): o.nota(o.en(c), 5, b, o.C - 3, baja=13)
    # viento, y el tic que marca el tiempo muerto
    o.viento(0, o.en(3), 12); o.viento(corte + 60, o.n, 11)
    for c in range(3, 13):
        for i in range(6): o.ruido(o.en(c, i), 4, 13 - (c - 3) * .3 - (i % 3 == 0), 1, 3)
    return o


if __name__ == "__main__": p = desolacion(); print(p.guardar(sys.argv[1]), "bytes,", round(p.n / 60, 1), "s")
