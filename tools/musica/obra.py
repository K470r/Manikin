"""Con qué se escriben los temas: los instrumentos y la Obra, una pista que se cuenta en compases y tiempos."""
import math
from chip import Pista, Voz, hz, midi

PIANO = Voz(4, 4, ((0, 1, 34, 31, 12, 6, 4, 5), (1, 1, 8, 31, 10, 6, 3, 5), (3, 7, 46, 31, 15, 9, 5, 6), (5, 2, 21, 31, 13, 8, 4, 6)))
CUERDA = Voz(4, 3, ((1, 1, 40, 11, 0, 0, 0, 5), (0, 1, 26, 9, 0, 0, 0, 5), (5, 2, 46, 10, 4, 0, 2, 5), (3, 1, 28, 8, 0, 0, 0, 5)), vibra=1)
CANTO = Voz(4, 5, ((0, 1, 31, 16, 6, 0, 2, 6), (0, 1, 17, 13, 5, 0, 1, 6), (1, 3, 48, 14, 6, 0, 3, 6), (2, 1, 25, 12, 0, 0, 0, 6)))
BAJO = Voz(4, 5, ((0, 1, 33, 20, 8, 2, 3, 6), (0, 1, 13, 18, 5, 2, 2, 6), (1, 0, 40, 18, 0, 0, 0, 6), (0, 1, 22, 16, 4, 1, 1, 6)))
METAL = Voz(4, 7, ((3, 11, 26, 31, 9, 6, 3, 4), (0, 1, 26, 31, 11, 8, 3, 4), (7, 7, 22, 31, 10, 6, 3, 4), (2, 3, 32, 31, 12, 9, 3, 4)))
GOLPE = Voz(4, 0, ((0, 0, 40, 31, 18, 8, 4, 8), (0, 1, 4, 31, 13, 10, 4, 8), (0, 1, 60, 31, 20, 9, 5, 8), (0, 1, 16, 31, 15, 11, 5, 8)))
SIERRA = Voz(4, 7, ((0, 1, 22, 31, 8, 3, 2, 8), (0, 1, 14, 31, 9, 3, 2, 8), (1, 2, 30, 31, 9, 3, 2, 8), (3, 1, 19, 31, 8, 3, 2, 8)))
BRONCE = Voz(4, 6, ((0, 1, 28, 17, 6, 0, 2, 7), (0, 1, 15, 16, 5, 0, 1, 7), (2, 1, 32, 15, 6, 0, 2, 7), (6, 1, 19, 15, 5, 0, 1, 7)))
GUITARRA = Voz(3, 7, ((0, 1, 20, 31, 4, 1, 1, 9), (3, 2, 34, 31, 5, 1, 1, 9), (0, 1, 24, 31, 4, 1, 1, 9), (0, 1, 13, 31, 4, 2, 1, 9)))
SOLISTA = Voz(3, 7, ((0, 1, 27, 28, 3, 0, 1, 8), (2, 3, 42, 28, 5, 0, 2, 8), (0, 1, 27, 26, 3, 0, 1, 8), (0, 1, 14, 26, 2, 0, 1, 8)))
PULSO = Voz(4, 3, ((0, 1, 30, 31, 14, 9, 4, 7), (0, 1, 12, 31, 13, 9, 3, 7), (2, 4, 44, 31, 17, 12, 5, 7), (5, 2, 25, 31, 16, 11, 4, 7)))      # el latido
CAMPANA = Voz(4, 2, ((0, 7, 38, 31, 9, 5, 4, 4), (0, 2, 16, 31, 9, 6, 3, 4), (3, 9, 44, 31, 10, 6, 4, 4), (1, 1, 18, 31, 8, 5, 3, 4)))


def curva(puntos, x):
    """Línea quebrada por (x, valor)."""
    for (a, va), (b, vb) in zip(puntos, puntos[1:]):
        if x <= b: return va + (vb - va) * max(0, x - a) / max(1e-6, b - a)
    return puntos[-1][1]


class Obra(Pista):
    """Pista contada en compases (desde 1) y tiempos (desde 0)."""
    def __init__(self, compases, T, tiempos=4):
        self.T, self.C, self.compases, self.base = T, T * tiempos, compases, 0; super().__init__(compases * T * tiempos)
        self.usos = [[] for _ in range(6)]
        for c, (v, pan) in enumerate(((PIANO, "LR"), (PIANO, "L"), (CUERDA, "L"), (CUERDA, "LR"), (CUERDA, "R"), (BAJO, "LR"))): self.instrumento(0, c, v, pan)
        self.psg(0, 2, (400,), 15); self.psg(0, 3, None, 15, ruido=7)      # el ruido sigue al tercer tono

    def en(self, c, t=0): return int(round(self.base + (c - 1) * self.C + t * self.T))

    def compas(self, t): return 1 + (t - self.base) / self.C

    def desde(self, cuadro, T, tiempos=4):
        """Otro pulso a partir de un cuadro: los compases vuelven a contar desde 1."""
        self.base, self.T, self.C = int(cuadro), T, T * tiempos

    def cambia(self, t, c, voz, pan="LR"): self.instrumento(max(0, int(t) - 1), c, voz, pan)

    def desliza(self, t, c, n, dura, desde=-1, en=14, **k):
        """Una nota que llega estirando la cuerda desde `desde` semitonos."""
        self.nota(t, c, n, dura, **k)
        for q in range(0, en + 1, 2): self.tono(int(t) + q, c, hz(midi(n) + desde * (1 - q / en) ** 1.5) * 2 ** (k.get("cents", 0) / 1200))

    def nota(self, t, c, n, dura, **k):
        t = int(t); dura = min(dura, self.n - t); self.usos[c].append((t, t + int(dura), n)); super().nota(t, c, n, dura, **k)

    def guardar(self, ruta):
        for c, u in enumerate(self.usos):       # dos notas a la vez en un canal: la primera callaría a la segunda
            u.sort(key=lambda q: q[0])
            for (a, b, n), (a2, _, n2) in zip(u, u[1:]): assert a2 >= b - 2, f"canal {c}: {n} en {a}-{b} pisa a {n2} en {a2} (compás {a2 / self.C + 1:.2f})"
        return super().guardar(ruta)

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


    # --- las piezas de Desolación: la nota que no se va, dos cuerdas, el latido, el bajo, el muro y el corte
    def hilo(self, a, b, fuerza, nota="A3", canal=2):
        """Una sola nota sostenida del compás a al b; respira."""
        a, b = self.en(a), self.en(b) - 3; self.nota(a, canal, nota, b - a, baja=max(0, fuerza(self.compas(a)))); antes = None
        for t in range(a + 6, b - 4, 6):
            v = max(0, int(fuerza(self.compas(t)) + 1.5 * math.sin(t / 47)))
            if v != antes: self.volumen(t, canal, v); antes = v

    def dos(self, desde, acordes, fuerza, cada=1, tiembla=0):
        """Dos cuerdas (canales 3 y 4); la tercera es el hilo. tiembla: ataques por tiempo."""
        for i, x in enumerate(acordes.split()):
            a, b = self.en(desde + i * cada), self.en(desde + (i + 1) * cada)
            for k, n in enumerate(ACORDE[x][1].split()):
                if tiembla:
                    paso = self.T / tiembla
                    for q in range(int(round((b - a) / paso))): t = a + int(q * paso); self.nota(t, 3 + k, n, paso, baja=max(0, fuerza(self.compas(t)) + q % 2 * 4), cents=5 * k)
                    continue
                antes = None; self.nota(a + 3 * k, 3 + k, n, b - a - 3 * k - 2, baja=max(0, fuerza(self.compas(a))), cents=5 * k)
                for t in range(a + 8 + k * 2, b - 6, 6):
                    v = max(0, int(fuerza(self.compas(t))))
                    if v != antes: self.volumen(t, 3 + k, v); antes = v

    def figura(self, x, i):
        """La nota i del latido sobre el acorde x, y su acento. En compases de seis tiempos, de tres en tres; de cuatro, 3+3+2."""
        v = ACORDE[x][2].split()
        if self.C > 5 * self.T: return v[i % 6], (0, 6, 4, 3, 7, 5)[i % 6]
        return v[(0, 1, 2, 0, 1, 4, 2, 3)[i % 8]], (0, 6, 4, 2, 7, 5, 3, 5)[i % 8]

    def latir(self, desde, acordes, fuerza, cada=1, salvo=()):
        """El latido: siempre igual, dos notas por tiempo. salvo: pasos del compás que calla."""
        m = int(round(2 * self.C / self.T))
        for i, x in enumerate(acordes.split()):
            for q in range(int(m * cada)):
                if q % m in salvo: continue
                t = self.en(desde + i * cada, q / 2); n, a = self.figura(x, q); self.nota(t, 1, n, self.T / 2, baja=max(0, fuerza(self.compas(t)) + a))

    def raices(self, desde, acordes, fuerza, cada=1, pulso=0):
        """El bajo: largo, o empujando `pulso` veces por tiempo."""
        for i, x in enumerate(acordes.split()):
            a, b = self.en(desde + i * cada), self.en(desde + (i + 1) * cada); n = ACORDE[x][0]
            if not pulso: self.nota(a, 5, n, b - a - 3, baja=max(0, fuerza(self.compas(a)))); continue
            paso = self.T / pulso
            for q in range(int(round((b - a) / paso))): t = a + int(q * paso); self.nota(t, 5, n, paso, baja=max(0, fuerza(self.compas(t)) + (0, 4, 3, 1, 4, 3)[q % 6]))

    def frase(self, canal, notas, sube=0, vibra=None, desde=0):
        """notas: (compás, tiempo, nota, tiempos, atenuación). Nunca resbala de una a otra."""
        for c, t, n, d, b in notas: self.nota(self.en(c + desde, t), canal, midi(n) + sube, d * self.T, baja=b, vibra_en=vibra if d * self.T > 50 else None)

    def muro(self, desde, acordes, grito, cada=1, baja=0, remate=True):
        """Todo a la vez: guitarras, bajo sucio, batería, el latido debajo y el motivo en la solista, una octava abajo para que no chille."""
        l = acordes.split(); seis = self.C > 5 * self.T; tt = self.C // self.T; fin = desde + len(l) * cada; a = self.en(desde)
        self.cambia(a, 0, SOLISTA); self.cambia(a, 1, GOLPE); self.cambia(a, 5, SIERRA)
        for c, pan in ((2, "L"), (3, "LR"), (4, "R")): self.cambia(a, c, GUITARRA, pan)
        for j, c in enumerate(range(desde, fin)):
            x = l[j // cada]; n = midi(ACORDE[x][0]); r = n + (12 if n < 38 else 0); tercera, quinta = ACORDE[x][3]; ultimo = remate and c == fin - 1
            golpes = (((0, 3), (3, 3)), ((0, 4.5), (4.5, 1.5))) if seis else (((0, 2.5), (2.5, 1.5)), ((0, 1.5), (1.5, 2.5)))
            for k, (m, b) in enumerate(((r, 0), (r + 12 + tercera, 6), (r + quinta, 1))):
                for t, d in golpes[j % 2]: self.nota(self.en(c, t), 2 + k, m, d * self.T, baja=b + baja, cents=(-7, 0, 7)[k])
            for i in range(2 * tt): self.nota(self.en(c, i / 2), 5, n + (12 if n < 32 else 0), self.T / 2, baja=(0, 4, 3, 1, 4, 3)[i % 6] + baja)
            caja = ((3, 4, 4.5, 5, 5.5) if ultimo else (3,)) if seis else ((2, 3, 3.5) if ultimo else (2,))
            bombo = ((0, 1.5, 2.5, 4), (0, 2, 2.5, 5))[j % 2] if seis else ((0, 1.5, 3), (0, .5, 1.5, 3.5))[j % 2]; dura = min(12, self.T // 2)
            for t in bombo:
                if t not in caja: self.golpe(self.en(c, t), 1, (2 if t == 0 else 5) + baja, 190, 42, 8, dura)
            for t in caja: self.golpe(self.en(c, t), 1, 2 + baja, 330, 140, 6, dura)
            for i in range(2 * tt): m, ac = self.figura(x, i); t = self.en(c, i / 2); self.psg(t, 1, midi(m) + 12, 8 + ac // 2); self.psg(t + 9, 1, None, 13)
            platillo = j % 4 == 0
            for t in range(tt):
                if t in caja: self.ruido(self.en(c, t), 18, 2, .55, 12)
                elif platillo and t == 0: self.ruido(self.en(c), min(caja) * self.T - 4, 2, .13, 9, .25)
                elif not (platillo and t < min(caja)): self.ruido(self.en(c, t), 12, 7, .55, 5)
        self.psg(self.en(fin), 1); self.psg(self.en(fin), 3); self.frase(0, grito, -12, 30)

    def corte(self, c, fuerte=0):
        """De golpe, nada: un golpe hondo que se apaga y los instrumentos quietos otra vez en su sitio."""
        t = self.en(c); self.cambia(t, 1, GOLPE); self.golpe(t, 1, fuerte, 120, 30, 16, 40); self.cambia(t, 0, PIANO); self.cambia(t, 5, BAJO)
        for k, pan in ((2, "LR"), (3, "L"), (4, "R")): self.cambia(t, k, CUERDA, pan)

    def paso(self, t, att=5): self.ruido(t, 28, att, .36, 520, 12)      # algo pesado, lejos

    def tic(self, a, b, desde=13, hasta=10):
        """El tiempo muerto, marcado."""
        tt = self.C // self.T
        for c in range(a, b):
            for i in range(tt): self.ruido(self.en(c, i), 4, desde + (hasta - desde) * (c - a) / max(1, b - a) - (i % 3 == 0), 1, 3)


# nombre: bajo, dos cuerdas, las seis notas del latido, tercera y quinta (en semitonos). Casi todos llevan el la, o lo rozan:
# por eso la nota puede quedarse quieta mientras lo demás se mueve
ACORDE = {"Dm": ("D2", "D4 E4", "D4 A4 E5 A4 F5 A4", (3, 7)), "Bb": ("Bb1", "D4 F4", "D4 A4 F5 A4 D5 A4", (4, 7)), "Gm": ("G1", "D4 G4", "D4 A4 G4 Bb4 D5 A4", (3, 7)),
          "F": ("F1", "C4 F4", "C4 A4 F4 A4 C5 G4", (4, 7)), "E": ("E2", "Bb3 E4", "E4 A4 G4 Bb4 E5 A4", (3, 6)), "C": ("C2", "C4 E4", "C4 A4 E4 G4 C5 A4", (4, 7)),
          "Eb": ("Eb2", "Eb4 G4", "Eb4 A4 G4 Bb4 D5 A4", (4, 7)), "A": ("A1", "C#4 E4", "C#4 A4 E4 A4 C#5 G4", (4, 7)), "Db": ("C#2", "C#4 F4", "C#4 A4 F4 A4 C#5 F4", (4, 8)),
          "D": ("D2", "D4 F#4", "D4 A4 F#4 A4 D5 A4", (4, 7)), "G": ("G1", "D4 G4", "D4 A4 G4 B4 D5 A4", (4, 7))}
