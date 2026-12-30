"""Escribe todos los temas del juego. Todos nacen del motivo de SERA (la, fa, mi, re).

  historia.py   intro, titulo, prologo, lamento, lamento2, lamento3: desolación que crece
  aquí          jefe, la pelea: metal

Uso: python3 temas.py res/musica inc/citas_gen.h     (un .vgm por tema y las citas de las escenas)"""
import sys
import historia
from chip import Voz, midi
from historia import CITAS_INTRO, CITAS_PROLOGO, intro, prologo, titulo
from obra import *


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


CITAS = '''/* Generado por tools/musica/temas.py: el cuadro de la canción en que entra cada escena. No editar. */
#pragma once
'''


if __name__ == "__main__":
    for t in historia.HISTORIA + [jefe]:
        p, nombre = t(), t.__name__; print(f"{nombre:16s}{p.guardar(f'{sys.argv[1]}/{nombre}.vgm'):7d} bytes  {p.n / 60:5.1f} s")
    texto = CITAS
    for pre, n, l, o in (("CI", "INTRO", CITAS_INTRO, intro()), ("CP", "PROLOGO", CITAS_PROLOGO, prologo())):
        texto += "enum { " + ", ".join(f"{pre}_{k}" for k, _ in l) + " };\n" + f"#define CITAS_{n} {{ " + ", ".join(str(o.en(c)) for _, c in l) + " }\n"
    texto += f"#define CANCION_INTRO {intro().n}      /* cuadros que dura, con el título */\n#define CANCION_TITULO {titulo().n}\n"
    open(sys.argv[2], "w").write(texto)
