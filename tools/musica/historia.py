"""La música de la historia y del centro comercial, con el carácter de desolacion.py (aprobado el 30 dic 2026): una nota, el la, que
no se va nunca; un latido siempre igual; pocos acordes que vuelven sin resolver; el motivo de SERA muy despacio; y, en los momentos
culmen, un muro de sonido que se corta de golpe.

  intro     una sola canción, de la primera escena de la intro al final del título: muro en el rayo y en el título
  titulo    la parte del título, suelta: para quien salta la intro
  prologo   la nota y guitarras largas que no resuelven; sin muro
  lamento   vacío; el latido lejos          lamento2  más cerca; crece hacia un muro que no llega          lamento3  llega, dos veces"""
import math
from obra import *

# --- la intro y el título ------------------------------------------------------------------------------------------------
# (nombre de la cita, compás en que entra su escena). El juego espera a la canción: src/intro.c, "citas con la música".
CITAS_INTRO = [("CABLE", 5), ("MENTE", 7.5), ("RAYO", 9), ("ESCUCHA", 12), ("LLEGAN", 15), ("HUIDA", 19), ("DESPIERTA", 23), ("BAJA", 28), ("NUCLEO", 32), ("TITULO", 37)]
TI = 30


def parte_titulo(o, a):
    """24 compases desde a: doce de muro, y doce de lo que queda."""
    o.muro(a, "Dm Bb Gm F Bb E", [(a + c, t, n, d, b) for c, t, n, d, b in (
        (0, 0, "A5", 1, 1), (0, 1, "F6", 5, 0), (1, 2, "E6", 2, 1), (2, 0, "D6", 5, 0), (3, 1, "C6", 1, 2), (3, 2, "D6", 2, 1), (4, 0, "Bb5", 2, 1), (4, 2, "D6", 4, 0), (5, 2, "Bb5", 2, 1),
        (6, 0, "A5", 1, 1), (6, 1, "F6", 4, 0), (7, 1, "E6", 1, 1), (7, 2, "C6", 2, 1), (8, 0, "D6", 1, 1), (8, 1, "A6", 5, 0), (9, 2, "F6", 2, 0), (10, 0, "E6", 3, 0), (10, 3, "G6", 3, 0), (11, 2, "A6", 1.8, 0))], cada=2)
    z = a + 12; o.corte(z); f = lambda c: curva([(z, 17), (z + 4, 12), (z + 8, 14), (z + 10, 26)], c)
    o.hilo(z, a + 24, lambda c: curva([(z, 1), (z + 2, 5), (z + 7, 6), (z + 12, 34)], c))
    o.frase(0, [(z, 2, "A4", 2, 4), (z + 1, 0, "F5", 6, 2), (z + 2, 2, "E5", 2, 5), (z + 3, 0, "D5", 6, 5), (z + 5, 0, "A4", 4, 7), (z + 6, 0, "F5", 6, 5), (z + 7, 2, "E5", 2, 8), (z + 8, 0, "D5", 7, 9)])
    o.dos(z + 2, "Dm Bb Gm Dm", f, 2); o.raices(z + 2, "Dm Bb Gm Dm", lambda c: 11 + (c - z) * .4, 2)
    o.cambia(o.en(z + 2), 1, PULSO); o.latir(z + 2, "Dm Bb Gm Dm", lambda c: curva([(z + 2, 17), (z + 5, 11), (z + 10, 24)], c), 2)
    o.viento(o.en(z, 2), o.en(z + 11), 12)


def titulo(): o = Obra(24, TI); parte_titulo(o, 1); return o


def intro():
    """120 por minuto; 36 compases de escenas y 24 de título."""
    o = Obra(60, TI); o.instrumento(0, 1, PIANO, "L"); o.instrumento(0, 2, CUERDA, "LR"); o.instrumento(0, 3, CUERDA, "L")
    # 1-8  la nota ya está ahí en el festejo, cuando todavía suena feliz; con el cable llega el latido y ya no para
    o.hilo(1, 9, lambda c: curva([(1, 13), (3, 9), (5, 8), (9, 1)], c))
    for c, v in enumerate(("D5 F#5 A5", "D5 G5 B5", "C#5 E5 A5", "D5 F5 Bb5", "D5 F5 A5", "D5 F5 A5"), 1):
        w = [midi(n) for n in v.split()]
        for i in range(8 if c < 5 else 4): o.caja(o.en(c, i / 2 if c < 5 else i), w[(0, 1, 2, 1)[i % 4]] + (12 if i == 6 else 0), (7.5 if c < 5 else 6 + c) + i % 2, 15 if c < 5 else 22)
    o.raices(1, "D G A Bb Dm Bb", lambda c: curva([(1, 15), (5, 11)], c)); o.raices(7, "E Eb", lambda c: curva([(7, 10), (9, 3)], c), pulso=2)
    o.frase(0, [(1, 0, "A4", 1, 4), (1, 1, "F#5", 1.5, 3), (1, 2.5, "E5", .5, 5), (1, 3, "D5", 1, 4), (2, 0, "B4", 1, 4), (2, 1, "G5", 1.5, 3), (2, 2.5, "F#5", .5, 5), (2, 3, "D5", 1, 4), (3, 0, "E5", 2, 3), (3, 2, "C#5", 2, 4), (4, 0, "D5", 2, 4), (4, 2, "F5", 2, 4),
                (5, 1, "A4", 1, 5), (5, 2, "F5", 4, 3), (6, 2, "E5", 2, 4), (7, 0, "D5", 3, 4), (7, 3, "Bb4", 1, 5), (8, 0, "A4", 1, 4), (8, 1, "G5", 2.8, 1)])
    f = lambda c: curva([(3, 18), (5, 12), (7, 10), (8.9, 1)], c); o.dos(3, "A Bb Dm Bb", f); o.dos(7, "E Eb", f, tiembla=2)
    o.cambia(o.en(5), 1, PULSO); o.latir(5, "Dm Bb E Eb", lambda c: curva([(5, 11), (7, 8), (9, 1)], c)); o.subida(o.en(7, 2), o.en(9), 15, 4)
    # 9-11  el rayo: el muro. 12-14  algo escuchó: nada, la nota, unas campanas que no son de aquí
    o.muro(9, "Dm Bb E", [(9, 0, "A5", 1, 0), (9, 1, "F6", 3, 0), (10, 0, "D6", 3, 0), (10, 3, "F6", 1, 1), (11, 0, "E6", 2, 0), (11, 2, "G6", 1.8, 0)])
    o.corte(12); o.cambia(o.en(12), 0, CAMPANA); o.hilo(12, 23, lambda c: curva([(12, 2), (14, 7), (19, 5), (23, 0)], c)); o.viento(o.en(12, 1), o.en(14), 11)
    o.frase(0, [(12, 2, "F5", 2, 8), (13, 0, "E5", 3, 10), (13, 3, "Bb5", 2, 12), (14, 1, "Eb5", 2, 11)])
    for i in range(4): o.golpe(o.en(14, i), 1, 14 - i * 2, 110, 40, 9, 16)
    # 15-18  llegan: pasos pesados y el latido encima
    o.cambia(o.en(15), 1, PULSO); o.cambia(o.en(15), 0, BRONCE); l = "Dm Eb Dm A"
    o.latir(15, l, lambda c: curva([(15, 8), (19, 4)], c)); o.raices(15, l, lambda c: curva([(15, 7), (19, 3)], c), pulso=1); o.dos(15, l, lambda c: curva([(15, 16), (19, 6)], c))
    o.frase(0, [(15, 0, "A3", 1, 7), (15, 1, "F4", 3, 5), (16, 0, "Eb4", 2, 5), (16, 2, "Bb3", 2, 5), (17, 0, "A3", 1, 4), (17, 1, "A4", 3, 3), (18, 0, "G4", 2, 3), (18, 2, "E4", 2, 3)], vibra=30)
    for c in range(15, 19):
        for t in (0, 2): o.paso(o.en(c, t), 6 - (c - 15) * .8)
    # 19-22  la huida: todo tiembla y sube, y se corta antes de llegar
    l = "Dm Bb Gm A"; o.cambia(o.en(19), 0, CANTO); o.latir(19, l, lambda c: curva([(19, 3), (23, 0)], c)); o.raices(19, l, lambda c: curva([(19, 4), (23, 0)], c), pulso=2); o.dos(19, l, lambda c: curva([(19, 9), (22.9, 1)], c), tiembla=2)
    o.frase(0, [(19, 0, "A4", 1, 4), (19, 1, "F5", 3, 2), (20, 0, "D5", 2, 3), (20, 2, "F5", 2, 2), (21, 0, "D5", 1, 2), (21, 1, "G5", 3, 1), (22, 0, "E5", 2, 1), (22, 2, "A5", 1.8, 0)], vibra=30)
    for c in range(19, 22):
        for t in range(4): o.ruido(o.en(c, t), 14, 5 + t % 2 * 2, .6, 160 if t % 2 == 0 else 20)
    o.subida(o.en(22), o.en(23), 12, 4)
    # 23-27  despierta: la nota y el piano; al rato, otra vez el latido
    o.corte(23, 2); o.hilo(23, 37, lambda c: curva([(23, 2), (25, 6), (32, 8), (37, 0)], c)); l = "Dm Bb F E"
    o.frase(0, [(23, 2, "A4", 2, 4), (24, 0, "F5", 3, 2), (24, 3, "E5", 2, 4), (25, 1, "D5", 3, 3), (26, 0, "C5", 1, 4), (26, 1, "A5", 2.5, 2), (26, 3.5, "G5", .5, 5), (27, 0, "E5", 4, 3)])
    o.dos(24, l, lambda c: curva([(24, 17), (28, 10)], c)); o.raices(24, l, lambda c: 11); o.cambia(o.en(25), 1, PULSO); o.latir(25, "Bb F E", lambda c: curva([(25, 15), (28, 9)], c)); o.viento(o.en(23, 2), o.en(28), 12)
    # 28-31  la nave baja: el bajo cae por semitonos
    l = "Dm Db C Bb"; o.cambia(o.en(28), 0, CANTO); g = lambda c: curva([(28, 9), (32, 5)], c); o.latir(28, l, g); o.raices(28, l, g, pulso=1); o.dos(28, l, lambda c: 1 + g(c))
    o.frase(0, [(28, 2, "A3", 2, 7), (29, 0, "F4", 4, 6), (30, 0, "E4", 4, 5), (31, 0, "D4", 2, 5), (31, 2, "F4", 2, 4)], vibra=30)
    for c in range(28, 32): o.paso(o.en(c), 6); o.paso(o.en(c, 2), 8)
    # 32-36  en el núcleo: sube hacia el título
    g = lambda c: curva([(32, 6), (36.9, 0)], c); o.latir(32, "Gm Dm Eb A", g); o.raices(32, "Gm Dm", g, pulso=1); o.raices(34, "Eb A A", g, pulso=2); h = lambda c: curva([(32, 9), (36.9, 1)], c); o.dos(32, "Gm Dm", h); o.dos(34, "Eb A A", h, tiembla=2)
    o.latir(36, "A", g, salvo=(6, 7)); o.cambia(o.en(36, 3), 1, GOLPE)
    for i in range(4): o.golpe(o.en(36, 3 + i / 4), 1, 6 - i * 2, 300, 120, 5, 7)
    o.frase(0, [(32, 0, "Bb4", 3, 4), (32, 3, "A4", 1, 5), (33, 0, "F4", 1, 4), (33, 1, "D5", 3, 3), (34, 0, "Bb4", 1, 3), (34, 1, "Eb5", 3, 2), (35, 0, "C#5", 2, 2), (35, 2, "E5", 2, 1), (36, 0, "G5", 2, 0), (36, 2, "A5", 1.8, 0)], vibra=30)
    for c in (32, 33): o.paso(o.en(c), 5); o.paso(o.en(c, 2), 7)
    o.subida(o.en(34), o.en(37), 15, 3); parte_titulo(o, 37); return o


# --- el prólogo ------------------------------------------------------------------------------------------------------------
CITAS_PROLOGO = [("RED", 4), ("CUERPO", 8), ("FIN", 12)]


def prologo():
    """Desconcierto: la nota quieta y, encima, guitarras con acordes largos que no resuelven y gotas que no van con el pulso. En la
    red, el bajo se vuelve latido. 78 por minuto, 11 compases; una sola canción para las tres tomas."""
    T = 46; o = Obra(11, T); o.instrumento(0, 1, CUERDA)
    for c, pan in ((2, "L"), (3, "LR"), (4, "R")): o.instrumento(0, c, GUITARRA, pan)
    fin_ = lambda c: curva([(1, 0), (11.5, 0), (12, 34)], c)
    o.hilo(1, 12, lambda c: curva([(1, 9), (2, 3), (4, 5), (7.8, 1), (8, 7), (11.5, 5), (12, 34)], c), canal=1)
    # (compás, tiempo, tiempos, notas, bajo): abiertos y raros; cada cuerda entra un poco después
    ac = [(1, 2, 4, "D3 A3 E4", "D2"), (2, 2, 6, "D3 A3 G#4", "D2"), (4, 0, 6, "D3 Bb3 E4", "Bb1"), (5, 2, 4, "Eb3 Bb3 D4", "Eb2"), (6, 2, 6, "C#3 G3 D4", "C#2"),
          (8, 0, 6, "D3 A3 E4", "D2"), (9, 2, 5, "Bb2 F3 C4", "Bb1"), (10, 3, 5, "A2 E3 Bb3", "A1")]
    for k, (c, t, d, notas, bajo) in enumerate(ac):
        a = o.en(c, t); fin = a + d * T; b = (7, 6, 4, 3, 2, 8, 7, 6)[k]
        for i, n in enumerate(notas.split()):
            x = a + i * 7; o.nota(x, 2 + i, n, fin - x - 2, baja=b + i, cents=(-7, 0, 8)[i])
            for q in range(12, fin - x - 10, 4):         # no se queda quieta: respira y, en la red, tiembla
                u = o.compas(x + q); v = b + i + 2.2 * math.sin(q / 23 + i * 2) + q / (d * T) * 5 + (3 if 4 <= c < 8 and (q // 4) % 2 else 0) + fin_(u); o.volumen(x + q, 2 + i, max(0, v))
        if 4 <= c < 8:
            for i in range(2 * d): o.nota(a + int(i * T / 2), 5, bajo, T / 2, baja=9 - (o.compas(a) - 4) * .9 + (0, 4, 3, 1, 4, 3)[i % 6])
        else:
            for i in range(0, d, 2): o.nota(a + i * T, 5, bajo, min(2, d - i) * T, baja=8 + i + (8 if c == 10 else 0))
    # el motivo a pedazos; en la red, medio tono mal
    o.frase(0, [(2, 0, "A4", 1.5, 5), (3, 0, "F5", 2.5, 3), (3, 2.5, "E5", 1.5, 5), (4, 1.5, "Bb4", 1.5, 4), (5, 0, "F5", 2.5, 2), (6, 0, "E5", 2, 3), (6, 3, "D5", 1, 4), (7, 0, "Eb5", 3, 2),
                (8, 1, "A4", 1, 3), (8, 2, "F5", 2.5, 2), (9, .5, "E5", .5, 4), (9, 1, "D5", 2.5, 3), (10, 0, "A4", 1, 4), (10, 1, "F5", 2.5, 3), (11, 0, "E5", 3.6, 6)])
    k = x = 0                                     # gotas: cada cinco semicorcheas, así nunca caen donde se esperan
    while x < o.en(11, 2): o.caja(x, ("D5", "A5", "Eb5", "G#5", "E5", "C#6")[k % 6], 10 + k % 3, 26, 3.4); k += 1; x += int(T / 4 * (5 if k % 4 else 7))
    for t in range(0, o.n - 40, 4):               # aire y estática
        c = o.compas(t); h = curva([(1, 13.5), (4, 12), (7, 10), (8, 13), (11, 13), (12, 15)], c); est = 4 <= c < 8 and (t * 7919 // 4) % 11 < 2
        o.psg(t, 2, (6 if est else int(60 + 25 * math.sin(t / 97)),), 15); o.psg(t, 3, None, h - (3 if est else 0) + math.sin(t / 41))
    o.psg(o.n - 40, 3); return o


# --- el centro comercial, cada vez peor -----------------------------------------------------------------------------------
def base(compases, T): o = Obra(compases, T, 6); o.instrumento(0, 1, PULSO); o.instrumento(0, 2, CUERDA, "LR"); o.instrumento(0, 3, CUERDA, "L"); return o


def lamento():
    """32 compases de seis tiempos, 86 s. Casi nada: la nota, el latido lejos y el piano. Crece una vez y se deshace."""
    o = base(32, 27); f = lambda c: curva([(5, 19), (8, 12), (11, 13), (19, 10), (23, 5), (25, 14), (31, 24)], c)
    o.hilo(1, 33, lambda c: curva([(1, 9), (3, 6), (11, 9), (19, 7), (24.9, 2), (26, 6), (33, 9)], c))
    l = "Dm Bb Gm F Dm Bb Gm E Dm Bb Gm F Bb C Dm E"; o.latir(3, l, lambda c: curva([(3, 15), (6, 10), (11, 11), (19, 9)], c))
    o.raices(5, l[6:], lambda c: curva([(5, 14), (11, 11), (19, 9)], c)); o.dos(5, l[6:], f)
    o.frase(0, [(6, 3, "A4", 3, 7), (7, 0, "D5", 6, 7), (9, 3, "A4", 3, 6), (10, 0, "G4", 6, 6),
                (11, 0, "A4", 4, 4), (11, 4, "F5", 5, 2), (12, 3, "E5", 3, 4), (13, 0, "D5", 6, 3), (14, 1, "C5", 2, 4), (14, 3, "A4", 3, 4), (15, 0, "Bb4", 3, 4), (15, 3, "F5", 6, 2), (16, 3, "E5", 3, 4), (17, 0, "D5", 6, 3), (18, 1, "Bb4", 5, 4)])
    l = "Dm Bb F C Gm E"; o.cambia(o.en(19), 0, CANTO); o.latir(19, l, lambda c: curva([(19, 9), (25, 5)], c)); o.raices(19, l, lambda c: curva([(19, 9), (25, 4)], c), pulso=1); o.dos(19, l, f)
    o.frase(0, [(19, 0, "A4", 3, 8), (19, 3, "F5", 6, 6), (20, 3, "D5", 3, 6), (21, 0, "C5", 3, 5), (21, 3, "A5", 5, 3), (22, 2, "G5", 4, 4), (23, 0, "Bb4", 3, 4), (23, 3, "G5", 5, 2), (24, 2, "E5", 3.8, 3)], vibra=40)
    for c in range(21, 25): o.paso(o.en(c), 9 - (c - 21)); o.paso(o.en(c, 3), 10 - (c - 21))
    o.cambia(o.en(25), 0, PIANO); o.frase(0, [(25, 1, "A4", 2, 4), (25, 3, "F5", 6, 3), (27, 0, "E5", 6, 5), (28, 3, "D5", 6, 6), (30, 2, "A4", 8, 9)])
    o.dos(26, "Bb Gm F E Dm", f); o.raices(25, "Dm Bb Gm F E Dm", lambda c: 11 + (c - 25) * .6); o.viento(0, o.en(5), 12); o.viento(o.en(25), o.n, 12); o.tic(5, 19, 14, 12); return o


def lamento2():
    """Más cerca: el latido aprieta y todo sube hacia un muro que no llega. 36 compases, 86 s."""
    o = base(36, 24); f = lambda c: curva([(5, 17), (8, 11), (13, 12), (20, 7), (21, 9), (28.9, 0), (30, 17), (33, 13), (37, 24)], c); g = lambda c: curva([(1, 10), (5, 8), (13, 8), (21, 5), (28, 1), (29, 1)], c)
    o.hilo(1, 29, lambda c: curva([(1, 7), (5, 8), (13, 9), (21, 6), (29, 0)], c))
    l = "Dm Bb Dm E Dm Bb Gm F Dm Eb Gm E Dm Bb F C Dm Eb Gm A Dm Eb E F Gm Gm A"; o.latir(1, l, g); o.latir(28, "A", g, salvo=(10, 11)); m = l.split()
    o.raices(1, " ".join(m[:4]), lambda c: 12); o.raices(5, " ".join(m[4:12]), lambda c: curva([(5, 10), (13, 7)], c), pulso=1); o.raices(13, " ".join(m[12:] + ["A"]), lambda c: curva([(13, 9), (21, 5), (29, 0)], c), pulso=2)
    o.dos(5, " ".join(m[4:20]), f); o.dos(21, " ".join(m[20:] + ["A"]), f, tiembla=2)
    o.frase(0, [(2, 3, "A4", 3, 6), (3, 0, "F5", 4, 4), (3, 4, "E5", 5, 5), (5, 0, "A4", 3, 4), (5, 3, "F5", 6, 2), (6, 3, "E5", 3, 4), (7, 0, "D5", 6, 3), (8, 0, "C5", 3, 4), (8, 3, "A4", 3, 4), (9, 0, "A4", 3, 3), (9, 3, "G5", 6, 1), (10, 3, "Eb5", 3, 3), (11, 0, "D5", 6, 2), (12, 0, "E5", 5.8, 3)])
    o.cambia(o.en(13), 0, CANTO)
    o.frase(0, [(13, 0, "A4", 3, 7), (13, 3, "F5", 6, 5), (14, 3, "D5", 3, 5), (15, 0, "C5", 3, 5), (15, 3, "A5", 5, 3), (16, 2, "G5", 4, 4), (17, 0, "F5", 3, 4), (17, 3, "A5", 3, 3), (18, 0, "G5", 6, 3), (19, 0, "D5", 3, 3), (19, 3, "G5", 3, 3), (20, 0, "E5", 6, 3),
                (21, 0, "D5", 6, 5), (22, 0, "Eb5", 6, 4), (23, 0, "E5", 6, 4), (24, 0, "F5", 6, 3), (25, 0, "G5", 6, 2), (26, 0, "Bb5", 6, 1), (27, 0, "A5", 6, 1), (28, 0, "E5", 2, 1), (28, 2, "G5", 2, 0), (28, 4, "A5", 1.8, 0)], vibra=36)
    o.tic(1, 13, 14, 10)
    for c in range(13, 25): o.paso(o.en(c), 9 - (c - 13) * .4); o.paso(o.en(c, 3), 10 - (c - 13) * .4)
    o.cambia(o.en(28, 5), 1, GOLPE); [o.golpe(o.en(28, 5 + i / 4), 1, 8 - i * 2, 300, 120, 5, 5) for i in range(4)]; o.subida(o.en(25), o.en(29), 15, 4)
    # 29-36  y no hay nada
    o.corte(29); o.hilo(29, 37, lambda c: curva([(29, 1), (31, 6), (37, 7)], c)); l = "Dm Bb Gm F Bb E"
    o.frase(0, [(29, 4, "A4", 2, 4), (30, 0, "F5", 6, 2), (31, 1, "E5", 5, 4), (32, 0, "D5", 6, 4), (33, 3, "C5", 3, 6), (34, 0, "A4", 6, 6), (35, 3, "Bb4", 3, 8), (36, 0, "A4", 5, 9)])
    o.dos(31, l, f); o.raices(31, l, lambda c: 12); o.cambia(o.en(31), 1, PULSO); o.latir(31, l, lambda c: curva([(31, 17), (34, 12), (37, 10)], c)); o.viento(o.en(29, 3), o.n, 12); return o


def lamento3():
    """Sin salida: el latido corre, todo sube, y ahora sí llega el muro; se corta, vuelve a subir y llega otro más largo. 40 compases, 84 s."""
    o = base(40, 21); l = "Dm Eb Dm E Dm Eb E F Gm"; g = lambda c: curva([(1, 8), (5, 6), (10, 1), (11, 0)], c); f = lambda c: curva([(1, 16), (5, 10), (10.9, 1)], c)
    o.hilo(1, 11, lambda c: curva([(1, 7), (5, 6), (11, 0)], c)); o.latir(1, l, g); o.latir(10, "A", g, salvo=(10, 11)); o.raices(1, l + " A", lambda c: curva([(1, 9), (5, 7), (11, 0)], c), pulso=2)
    o.dos(1, "Dm Eb Dm E", f); o.dos(5, "Dm Eb E F Gm A", f, tiembla=2)
    o.frase(0, [(1, 3, "A4", 3, 4), (2, 0, "G5", 5, 2), (2, 5, "Eb5", 1, 4), (3, 0, "D5", 3, 3), (3, 3, "F5", 3, 2), (4, 0, "E5", 5.8, 2)]); o.cambia(o.en(5), 0, CANTO)
    o.frase(0, [(5, 0, "A4", 2, 6), (5, 2, "F5", 4, 4), (6, 0, "Eb5", 2, 4), (6, 2, "G5", 4, 3), (7, 0, "E5", 6, 3), (8, 0, "F5", 2, 2), (8, 2, "A5", 4, 1), (9, 0, "Bb5", 6, 1), (10, 0, "E5", 2, 1), (10, 2, "G5", 2, 0), (10, 4, "A5", 1.8, 0)], vibra=32)
    for c in range(1, 8): o.paso(o.en(c), 7); o.paso(o.en(c, 3), 8)
    def redoble(c): o.cambia(o.en(c, 5), 1, GOLPE); [o.golpe(o.en(c, 5 + i / 4), 1, 8 - i * 2, 300, 120, 5, 5) for i in range(4)]
    redoble(10); o.subida(o.en(8), o.en(11), 15, 4)
    o.muro(11, "Dm Bb Gm F Dm Bb Eb E", [(11, 0, "A5", 2, 0), (11, 2, "F6", 6, 0), (12, 2, "E6", 1, 1), (12, 3, "D6", 6, 0), (13, 3, "Bb5", 1, 1), (13, 4, "D6", 2, 1), (14, 0, "C6", 5.5, 0),
                                         (15, 0, "A5", 1, 0), (15, 1, "F6", 4, 0), (15, 5, "G6", 1, 0), (16, 0, "F6", 3, 0), (16, 3, "D6", 3, 0), (17, 0, "Bb5", 1, 0), (17, 1, "G6", 5, 0), (18, 0, "E6", 3, 0), (18, 3, "A6", 2.8, 0)])
    # 19-26  se corta; el bajo cae y todo vuelve a apretar
    o.corte(19); o.hilo(19, 27, lambda c: curva([(19, 1), (21, 6), (24, 6), (27, 0)], c)); l = "Dm Db C Bb Gm"; g = lambda c: curva([(21, 13), (24, 6), (27, 0)], c)
    o.frase(0, [(19, 3, "A4", 3, 4), (20, 0, "F5", 6, 2), (21, 1, "E5", 5, 3), (22, 0, "F5", 3, 4), (22, 3, "C#5", 3, 4), (23, 0, "C5", 5.8, 3)]); o.cambia(o.en(24), 0, CANTO)
    o.frase(0, [(24, 0, "D5", 2, 4), (24, 2, "F5", 4, 3), (25, 0, "G5", 3, 2), (25, 3, "Bb5", 3, 1), (26, 0, "A5", 3, 1), (26, 3, "C#6", 2.8, 0)], vibra=32)
    o.cambia(o.en(21), 1, PULSO); o.latir(21, l, g); o.latir(26, "A", g, salvo=(10, 11)); o.raices(21, "Dm Db C", g); o.raices(24, "Bb Gm A", g, pulso=2); f = lambda c: curva([(20, 17), (24, 9), (26.9, 0)], c); o.dos(20, "Dm Dm Db C", f); o.dos(24, "Bb Gm A", f, tiembla=2)
    o.viento(o.en(19, 3), o.en(23), 12); redoble(26); o.subida(o.en(23), o.en(27), 15, 3)
    o.muro(27, "Dm Eb F C Dm Bb Gm Eb E E", [(27, 0, "A5", 2, 0), (27, 2, "F6", 4, 0), (28, 0, "Eb6", 2, 0), (28, 2, "G6", 4, 0), (29, 0, "A5", 1, 0), (29, 1, "A6", 5, 0), (30, 0, "G6", 3, 0), (30, 3, "E6", 3, 0),
                                             (31, 0, "D6", 2, 0), (31, 2, "F6", 4, 0), (32, 0, "D6", 3, 0), (32, 3, "Bb5", 3, 1), (33, 0, "Bb5", 1, 0), (33, 1, "G6", 5, 0), (34, 0, "Eb6", 3, 0), (34, 3, "G6", 3, 0), (35, 0, "E6", 6, 0), (36, 0, "G6", 3, 0), (36, 3, "A6", 2.8, 0)])
    # 37-40  la nota, y otra vez el latido
    o.corte(37); o.hilo(37, 41, lambda c: curva([(37, 1), (39, 6), (41, 7)], c)); o.frase(0, [(37, 3, "A4", 3, 4), (38, 0, "F5", 6, 2), (39, 1, "E5", 4, 5), (39, 5, "D5", 6, 6)])
    o.cambia(o.en(39), 1, PULSO); o.latir(39, "Dm E", lambda c: curva([(39, 16), (41, 8)], c)); o.dos(39, "Dm E", lambda c: 16); o.raices(39, "Dm E", lambda c: 11); o.viento(o.en(37, 3), o.n, 12); return o


HISTORIA = [intro, titulo, prologo, lamento, lamento2, lamento3]
