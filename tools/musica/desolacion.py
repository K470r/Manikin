"""Tema de prueba (30 dic 2026): desolación que crece hasta reventar y se queda sola. Re menor, 76 s, compases de 6 pulsos.

Segunda versión: la melodía la llevan el piano y una cuerda, sin resbalar, y la nota fija es una cuerda y no un tono electrónico.
Edwin pidió este carácter con una referencia. De ella se tomó cómo está construida, no su música: una nota que no se va nunca, un latido
que no para, pocos acordes que vuelven sin resolver, una voz lenta, un muro de sonido y, de golpe, nada. La melodía es el motivo de SERA.

  1-2    la nota sola (la) y el latido          11-14  lo toma una cuerda; las otras tiemblan y aprietan
  3-6    entran el bajo y las cuerdas           15-22  el muro: guitarras, batería, el motivo encima
  7-10   el motivo de SERA en el piano          23-28  se corta: queda la nota, un piano a pedazos, y vuelve

Uso: python3 desolacion.py salida.vgm"""
import math
import sys
from chip import Voz, midi
from lamento import BAJO, CANTO, CUERDA, PIANO
from temas import GOLPE, GUITARRA, SIERRA, SOLISTA, Obra, curva

T = 27
PULSO = Voz(4, 3, ((0, 1, 30, 31, 14, 9, 4, 7), (0, 1, 12, 31, 13, 9, 3, 7), (2, 4, 44, 31, 17, 12, 5, 7), (5, 2, 25, 31, 16, 11, 4, 7)))
# todos los acordes llevan el la dentro: por eso la nota puede quedarse. bajo, cuerdas, latido
VUELTA = [("D2", "D4 E4", "D4 A4 E5 A4 F5 A4"), ("Bb1", "D4 F4", "D4 A4 F5 A4 D5 A4"), ("G1", "D4 G4", "D4 A4 G4 Bb4 D5 A4"), ("F1", "C4 F4", "C4 A4 F4 A4 C5 G4")]
CAIDA = ("E2", "Bb3 E4", "E4 A4 G4 Bb4 E5 A4")            # la que cierra cada tramo: deja la pregunta abierta


def acorde(c): return CAIDA if c in (10, 14, 22) else VUELTA[(c - 3) % 4]


def desolacion():
    o = Obra(28, T, 6); o.instrumento(0, 1, PULSO); o.instrumento(0, 0, PIANO); o.instrumento(0, 2, CUERDA, "LR")
    # la nota: una cuerda sostiene el la hasta el muro, y vuelve cuando se corta; respira
    def hilo(a, b, fuerza):
        a, b = o.en(a), o.en(b) - 3; o.nota(a, 2, "A3", b - a, baja=fuerza(o.compas(a))); antes = None
        for t in range(a + 6, b - 4, 6):
            v = max(0, int(fuerza(o.compas(t)) + 1.5 * math.sin(t / 47)))
            if v != antes: o.volumen(t, 2, v); antes = v
    def cuerdas(desde, lista, fuerza, tiembla=0):
        for i, voces in enumerate(lista):
            for k, n in enumerate(voces.split()):
                a, b, antes = o.en(desde + i), o.en(desde + i + 1), None
                if tiembla:
                    for q in range(6 * tiembla): t = a + int(q * T / tiembla); o.nota(t, 3 + k, n, T / tiembla, baja=max(0, fuerza(o.compas(t)) + q % 2 * 4), cents=5 * k)
                    continue
                o.nota(a + 3 * k, 3 + k, n, b - a - 3 * k - 2, baja=max(0, fuerza(desde + i)), cents=5 * k)
                for t in range(a + 8 + k * 2, b - 6, 6):
                    v = max(0, int(fuerza(o.compas(t))))
                    if v != antes: o.volumen(t, 3 + k, v); antes = v
    f = lambda c: curva([(3, 18), (5, 11), (7, 13), (10.9, 9), (11, 12), (14.9, 4), (23, 17), (25, 13), (29, 24)], c)
    hilo(1, 15, lambda c: curva([(1, 12), (2.5, 6), (5, 8), (11, 8), (15, 2)], c)); hilo(23, 29, lambda c: curva([(23, 1), (25, 5), (27, 7), (29, 16)], c))
    cuerdas(3, [acorde(c)[1] for c in range(3, 11)], f); cuerdas(11, [acorde(c)[1] for c in range(11, 15)], f, 2)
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
    # el motivo de SERA muy despacio: el piano y, en la subida, una cuerda. Sin resbalar de una nota a otra
    for c, t, n, d, b in ((7, 0, "A4", 4, 5), (7, 4, "F5", 5, 2), (8, 3, "E5", 3, 4), (9, 0, "D5", 6, 3), (10, 1, "C5", 2, 4), (10, 3, "Bb4", 2.8, 3)): o.nota(o.en(c, t), 0, n, d * T, baja=b)
    o.cambia(o.en(11), 0, CANTO)
    for c, t, n, d, b in ((11, 0, "A4", 3, 8), (11, 3, "F5", 6, 6), (12, 3, "D5", 3, 6), (13, 0, "D5", 3, 5), (13, 3, "G5", 5, 3), (14, 2, "E5", 3.8, 2)): o.nota(o.en(c, t), 0, n, d * T, baja=b, vibra_en=40)
    # el muro
    o.subida(o.en(13), o.en(15), 15, 4); corte = o.en(23); o.cambia(o.en(15), 0, SOLISTA); o.cambia(o.en(14, 5), 1, GOLPE)
    for i in range(4): o.golpe(o.en(14, 5 + i / 4), 1, 8 - i * 2, 300, 120, 5, 6)
    for c, pan in ((2, "L"), (3, "LR"), (4, "R")): o.cambia(o.en(15), c, GUITARRA, pan)
    o.instrumento(0, 3, CUERDA, "L")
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
    for c, t, n, d, de in grito: o.nota(o.en(c, t), 0, midi(n) - 12, d * T, baja=1 if d > 1 else 3, vibra_en=30 if d > 2 else None)
    # nada: la nota, un golpe hondo que se apaga y el piano a pedazos
    o.golpe(corte, 1, 0, 120, 30, 16, 40); o.cambia(o.en(24, 5), 1, PULSO)
    o.cambia(corte, 0, PIANO); o.cambia(corte, 5, BAJO)
    for c, pan in ((2, "LR"), (3, "L"), (4, "R")): o.cambia(corte, c, CUERDA, pan)
    for c, t, n, d, b in ((23, 4, "A4", 2, 4), (24, 0, "F5", 5, 2), (25, 1, "E5", 4, 5), (26, 0, "D5", 6, 6), (27, 2, "A4", 6, 9)): o.nota(o.en(c, t), 0, n, d * T, baja=b)
    cuerdas(25, ["D4 E4", "D4 F4", "D4 G4", "D4 E4"], f)
    for c, b in ((25, "D2"), (26, "Bb1"), (27, "G1"), (28, "D2")): o.nota(o.en(c), 5, b, o.C - 3, baja=13)
    # viento, y el tic que marca el tiempo muerto
    o.viento(0, o.en(3), 12); o.viento(corte + 60, o.n, 11)
    for c in range(3, 13):
        for i in range(6): o.ruido(o.en(c, i), 4, 13 - (c - 3) * .3 - (i % 3 == 0), 1, 3)
    return o


if __name__ == "__main__": p = desolacion(); print(p.guardar(sys.argv[1]), "bytes,", round(p.n / 60, 1), "s")
