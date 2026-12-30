"""Los efectos de sonido, hechos desde cero por síntesis: nada grabado ni tomado de otro lado.

Cada uno sale a 13.300 Hz y 8 bits (lo que toca el driver XGM2) y lleva su canal y su prioridad:
  canal 1  el cuerpo de SERA      canal 2  su arma y lo que recoge      canal 3  el mundo: enemigos, jefe, puertas
En un mismo canal, el de prioridad más alta (0 a 15) corta al otro; el más bajo no lo interrumpe.

Uso: python3 tools/sonidos/sonidos.py      (escribe res/sonidos/*.wav, res/sonidos_res.res e inc/sonidos_gen.h)"""
import os
import wave
import numpy as np

SR, X = 13300, 4                                # se calcula a 4 veces y se baja filtrando
R = SR * X
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
rng = np.random.default_rng(276)


def tm(d): return np.arange(int(d * R)) / R
def cae(t, tau): return np.exp(-t / tau)
def sube(t, d): return np.clip(t / d, 0, 1)
def barre(t, a, b, tau=None):
    """Fase de un tono que va de a hasta b Hz: en línea de razón constante, o cayendo con tau."""
    f = a * (b / a) ** (t / t[-1]) if tau is None else b + (a - b) * np.exp(-t / tau)
    return 2 * np.pi * np.cumsum(f) / R
def ruido(t): return rng.uniform(-1, 1, len(t))
def sierra(ph): return 2 * ((ph / (2 * np.pi)) % 1) - 1
def cuad(ph, w=.5): return np.where((ph / (2 * np.pi)) % 1 < w, 1.0, -1.0)
def filtro(x, bajo=0, alto=6400, orden=4):
    f = np.fft.rfftfreq(len(x) * 2, 1 / R); h = 1 / np.sqrt(1 + (f / alto) ** (2 * orden))
    if bajo: h = h * (1 - 1 / np.sqrt(1 + (f / bajo) ** (2 * orden)))
    return np.fft.irfft(np.fft.rfft(x, len(x) * 2) * h)[:len(x)]
def metal(t, f, tau, parciales=(1, 1.47, 2.09, 2.56, 3.41, 4.18)):
    """Una pieza que resuena: parciales que no son armónicos; los agudos se apagan antes."""
    return sum(np.sin(2 * np.pi * f * p * t + i * 1.7) * np.exp(-t * p ** .7 / tau) / (1 + i * .45) for i, p in enumerate(parciales)) / 2.5
def dist(x, g): return np.tanh(x * g) / np.tanh(g)
def eco(x, mezcla=.25, tau=.12):
    """Un poco de sala grande y vacía."""
    n = np.arange(int(tau * 4 * R)) / R; h = filtro(rng.normal(size=len(n)) * np.exp(-n / tau), 200, 3500, 2); h /= np.sqrt((h ** 2).sum()); L = len(x) + len(h)
    return np.concatenate([x, np.zeros(len(h))]) + mezcla * np.fft.irfft(np.fft.rfft(x, 2 * L) * np.fft.rfft(h, 2 * L))[:L]
def junta(*p):
    """(segundo, señal) sumadas."""
    n = max(int(a * R) + len(x) for a, x in p); y = np.zeros(n)
    for a, x in p: y[int(a * R):int(a * R) + len(x)] += x
    return y
def nota(n): return 440 * 2 ** ((n - 69) / 12)


S = {}          # nombre: (función, canal, prioridad, volumen)
def son(canal, prio, vol):
    def f(g): S[g.__name__] = (g, canal, prio, vol); return g
    return f


# --- SERA -------------------------------------------------------------------------------------------------------------
@son(1, 1, .26)
def paso_a():
    t = tm(.085); return np.sin(barre(t, 190, 85, .02)) * cae(t, .022) + .5 * filtro(ruido(t), 900, 3800) * cae(t, .007) + .25 * metal(t, 610, .018)
@son(1, 1, .24)
def paso_b():
    t = tm(.085); return np.sin(barre(t, 165, 75, .02)) * cae(t, .024) + .5 * filtro(ruido(t), 700, 3200) * cae(t, .008) + .22 * metal(t, 540, .018)
@son(1, 5, .42)
def salto():            # los servos de las piernas empujan
    t = tm(.17); return (.6 * filtro(sierra(barre(t, 150, 520)), 0, 2600) + .5 * filtro(ruido(t), 700, 3000) * cae(t, .05)) * sube(t, .006) * cae(t, .07)
@son(1, 6, .42)
def giro():
    t = tm(.3); a = np.sin(np.pi * t / t[-1]) ** 1.5; return filtro(ruido(t), 500, 2200, 2) * a * (.65 + .35 * np.sin(barre(t, 14, 20))) + .22 * filtro(sierra(barre(t, 180, 400)), 0, 1800) * a
@son(1, 7, .5)
def doble():
    t = tm(.22); return (.6 * cuad(barre(t, 260, 980), .35) + .5 * filtro(ruido(t), 1500, 6000)) * sube(t, .004) * cae(t, .075)
@son(1, 6, .5)
def pared():
    t = tm(.16); return np.sin(barre(t, 260, 90, .02)) * cae(t, .03) + .6 * metal(t, 480, .04) + .5 * filtro(ruido(t), 600, 4000) * cae(t, .02)
@son(1, 3, .4)
def aterriza():
    t = tm(.13); return np.sin(barre(t, 170, 62, .025)) * cae(t, .04) + .4 * filtro(ruido(t), 400, 2600) * cae(t, .015) + .18 * metal(t, 420, .03)
@son(1, 6, .7)
def aterriza_fuerte():
    t = tm(.32); return dist(np.sin(barre(t, 150, 42, .04)) * cae(t, .09) * 1.2, 1.6) + .45 * filtro(ruido(t), 200, 2400) * cae(t, .04) + .3 * metal(t, 310, .09)
@son(1, 7, .5)
def barrida():
    t = tm(.4); a = sube(t, .02) * (1 - t / t[-1]) ** .8; return filtro(ruido(t) * (.6 + .4 * np.sign(np.sin(barre(t, 95, 40)))), 700, 3600, 2) * a + .25 * metal(t, 830, .1) * a
@son(1, 8, .6)
def impulso():          # el overclock
    t = tm(.36); a = sube(t, .03) * cae(np.maximum(t - .08, 0), .1); return (.7 * filtro(dist(sierra(barre(t, 90, 620)), 2), 0, 3600) + .6 * filtro(ruido(t), 900, 5500)) * a
@son(1, 5, .42)
def bola():
    t = tm(.05); g = lambda f: metal(t, f, .015) + .5 * filtro(ruido(t), 1200, 5000) * cae(t, .006); return junta((0, g(520)), (.055, g(640)), (.1, 1.3 * g(400)))
@son(1, 12, .75)
def herida():           # el golpe y el circuito que falla
    t = tm(.34); r = np.repeat(rng.uniform(.5, 1.6, 40), len(t) // 40 + 1)[:len(t)]; g = cuad(2 * np.pi * np.cumsum(420 * r * np.exp(-t * 3)) / R, .4)
    return dist(np.sin(barre(t, 230, 60, .03)) * cae(t, .06) * 1.4, 2) + .55 * filtro(ruido(t), 300, 4500) * cae(t, .03) + .35 * filtro(g, 0, 3500) * sube(t, .03) * cae(t, .12)
@son(1, 15, .75)
def apagado():
    t = tm(1.25); f = barre(t, 520, 28); a = sube(t, .01) * (1 - t / t[-1]) ** .7; return (.6 * filtro(sierra(f) + .6 * sierra(f * 1.011), 0, 2200) + .15 * filtro(ruido(t), 500, 2500) * (np.sin(barre(t, 30, 4)) > .3)) * a
@son(1, 9, .5)
def suelta_cabeza():
    t = tm(.1); u = tm(.28); return junta((0, metal(t, 720, .03) + .6 * filtro(ruido(t), 1500, 6000) * cae(t, .01)), (.05, .7 * filtro(ruido(u), 2200, 6000) * cae(u, .06)), (.07, .4 * filtro(sierra(barre(u, 240, 760)), 0, 3000) * sube(u, .03) * cae(u, .09)))
@son(1, 9, .5)
def une_cabeza():
    t = tm(.2); u = tm(.16); return junta((0, .4 * filtro(sierra(barre(u, 760, 260)), 0, 3000) * sube(u, .02)), (.15, metal(t, 560, .05) + np.sin(barre(t, 260, 90, .02)) * cae(t, .03) + .6 * filtro(ruido(t), 900, 5000) * cae(t, .012)))
@son(1, 8, .4)
def quema():
    t = tm(.2); return filtro(ruido(t) * (ruido(t) > .2), 1800, 6000) * cae(t, .07)


# --- su arma y lo que recoge ---------------------------------------------------------------------------------------------
@son(2, 5, .55)
def chispa():           # un arco eléctrico que sale de la mano
    t = tm(.17); m = np.sin(barre(t, 1900, 300)) * 5 * cae(t, .06); z = np.sin(barre(t, 2600, 380, .035) + m)
    return (.8 * z + .55 * filtro(ruido(t) * (np.sin(barre(t, 420, 130)) > 0), 1600, 6200)) * sube(t, .001) * cae(t, .05) + .5 * np.sin(barre(t, 320, 95, .015)) * cae(t, .022)
@son(2, 2, .3)
def choca():
    t = tm(.08); return filtro(ruido(t), 1500, 6000) * cae(t, .012) + .4 * np.sin(barre(t, 1700, 500)) * cae(t, .018)
@son(2, 6, .55)
def acierta():
    t = tm(.17); return metal(t, 640, .05) + .7 * filtro(ruido(t), 900, 5500) * cae(t, .014) + .5 * np.sin(barre(t, 300, 110, .02)) * cae(t, .03)
@son(2, 6, .55)
def acierta_blando():
    t = tm(.17); return filtro(ruido(t), 150, 1300) * cae(t, .035) * 1.3 + .8 * np.sin(barre(t, 260, 70, .04)) * cae(t, .05) * (1 + .5 * np.sin(barre(t, 70, 25)))
@son(2, 8, .42)
def orbe():
    t = tm(.07); u = tm(.16); return junta((0, np.sin(2 * np.pi * nota(81) * t) * cae(t, .05)), (.06, (np.sin(2 * np.pi * nota(86) * u) + .3 * np.sin(4 * np.pi * nota(86) * u)) * cae(u, .05)))
@son(2, 13, .6)
def mejora():           # el motivo de SERA en mayor: la, fa sostenido, mi, re
    g = lambda n, d: (lambda t: (cuad(2 * np.pi * nota(n) * t, .3) * .45 + np.sin(2 * np.pi * nota(n) * t) + .4 * np.sin(2 * np.pi * nota(n - 12) * t)) * sube(t, .004) * cae(t, d / 2.2))(tm(d))
    return eco(junta((0, g(69, .3)), (.11, g(78, .4)), (.27, g(76, .3)), (.38, 1.1 * g(74, .75)), (.38, .5 * g(81, .75))), .3, .13)
@son(2, 13, .5)
def guarda():
    g = lambda n, d: (lambda t: (np.sin(2 * np.pi * nota(n) * t) + .35 * np.sin(6 * np.pi * nota(n) * t) * cae(t, .03)) * sube(t, .004) * cae(t, d / 2.5))(tm(d))
    t = tm(.5); return eco(junta((0, .25 * filtro(ruido(t), 1200, 4500) * np.sin(np.pi * t / t[-1])), (0, .5 * g(62, .7)), (.1, g(74, .5)), (.2, g(81, .7))), .3, .12)
@son(2, 12, .5)
def terminal():
    t = tm(.05); return junta(*[(i * .065, cuad(2 * np.pi * f * t, .4) * cae(t, .03)) for i, f in enumerate((880, 1175, 880, 1568, 1568))])
@son(2, 4, .3)
def elige():
    t = tm(.06); return junta((0, cuad(2 * np.pi * 900 * t, .3) * cae(t, .015)), (.035, cuad(2 * np.pi * 1350 * t, .3) * cae(t, .02)))
@son(2, 9, .32)
def menu_mueve():
    t = tm(.045); return (np.sin(2 * np.pi * 740 * t) + .3 * metal(t, 1300, .01)) * cae(t, .014)
@son(2, 10, .45)
def menu_acepta():
    t = tm(.22); return junta((0, np.sin(2 * np.pi * nota(74) * t) * cae(t, .05)), (.05, (np.sin(2 * np.pi * nota(81) * t) + .4 * np.sin(4 * np.pi * nota(81) * t)) * cae(t, .06)), (0, .5 * np.sin(barre(t, 200, 80, .03)) * cae(t, .04)))
@son(2, 10, .42)
def pausa():
    t = tm(.16); return junta((0, cuad(2 * np.pi * nota(76) * t, .4) * cae(t, .03)), (.07, cuad(2 * np.pi * nota(69) * t, .4) * cae(t, .045)))


# --- el mundo --------------------------------------------------------------------------------------------------------------
@son(3, 9, .85)
def explota():          # una máquina que revienta: golpe, fuego y pedazos
    t = tm(.62); b = filtro(ruido(t), 0, 2600, 2) * cae(t, .13) + .5 * filtro(ruido(t), 1800, 6000) * cae(t, .035)
    p = junta((.12, .22 * metal(tm(.2), 760, .05)), (.21, .16 * metal(tm(.2), 1040, .05)), (.3, .12 * metal(tm(.2), 590, .06)), (0, 0 * t))
    return dist(1.3 * b + 1.1 * np.sin(barre(t, 130, 34, .09)) * cae(t, .17), 1.7) + p[:len(t)]
@son(3, 9, .75)
def explota_blando():
    t = tm(.42); return dist(filtro(ruido(t), 80, 1100, 2) * cae(t, .09) * 1.6 + np.sin(barre(t, 190, 45, .08)) * cae(t, .11) * (1 + .6 * np.sin(barre(t, 60, 18))), 1.4)
@son(3, 6, .55)
def tiro():             # el arma de los invasores: más grave y más seca que la de SERA
    t = tm(.18); return dist((.9 * cuad(barre(t, 980, 130, .045), .35) + .5 * filtro(ruido(t), 500, 3800) * cae(t, .02)) * cae(t, .055), 1.5)
@son(3, 6, .5)
def escupe():
    t = tm(.2); return filtro(ruido(t), 300, 1900) * sube(t, .01) * cae(t, .04) * 1.4 + .7 * np.sin(barre(t, 170, 420)) * cae(t, .05) * (1 + .7 * np.sin(barre(t, 55, 90)))
@son(3, 5, .5)
def pica():
    t = tm(.14); return .8 * filtro(cuad(barre(t, 1500, 2600), .2), 600, 6000) * cae(t, .025) + .6 * filtro(ruido(t), 2000, 6000) * cae(t, .03)
@son(3, 2, .4)
def tropieza():
    g = lambda f, k: (lambda t: k * (metal(t, f, .03) + .5 * filtro(ruido(t), 500, 3000) * cae(t, .01)))(tm(.12)); return junta((0, g(330, 1)), (.09, g(420, .7)), (.15, g(290, .8)), (.26, g(500, .35)))
@son(3, 10, .5)
def alarma():
    g = lambda f: (lambda t: filtro(cuad(2 * np.pi * f * t, .5) + .5 * cuad(2 * np.pi * f * 1.006 * t, .5), 300, 4000) * sube(t, .004))(tm(.1)); return junta(*[(i * .11, g(f)) for i, f in enumerate((988, 740, 988, 740))])
@son(3, 1, .24)
def vapor():
    t = tm(.55); return filtro(ruido(t), 1700, 6200, 2) * sube(t, .03) * (1 - t / t[-1]) ** .6
@son(3, 3, .4)
def corriente():
    t = tm(.24); return filtro(dist(sierra(2 * np.pi * 118 * t), 3) * (.4 + .6 * (np.repeat(ruido(tm(.24))[::900], 900)[:len(t)] > -.2)), 250, 5000) * cae(t, .12) + .3 * filtro(ruido(t), 2500, 6200) * cae(t, .05)
@son(3, 8, .42)
def puerta():
    t = tm(.3); u = tm(.16); return junta((0, (.6 * filtro(ruido(t), 400, 2600) + .3 * filtro(sierra(barre(t, 120, 210)), 0, 1500)) * np.sin(np.pi * t / t[-1]) ** .6), (.27, np.sin(barre(u, 150, 60, .02)) * cae(u, .04) + .5 * metal(u, 350, .04)))


# --- el jefe del centro comercial ---------------------------------------------------------------------------------------------
@son(3, 12, .7)
def jefe_luz():         # se va la corriente del edificio
    t = tm(.95); u = tm(.2); return junta((0, 1.1 * np.sin(barre(u, 180, 60, .03)) * cae(u, .05) + .6 * metal(u, 240, .07)), (.04, .7 * filtro(sierra(barre(t, 230, 24)), 0, 1300) * (1 - t / t[-1])))
@son(3, 11, .6)
def jefe_arma():        # la línea roja levanta el cuerpo
    t = tm(1.3); a = sube(t, .5) * np.minimum(1, (t[-1] - t) / .06); return (.6 * filtro(dist(sierra(barre(t, 42, 168)), 2), 0, 1800) + .25 * filtro(ruido(t) * (np.sin(barre(t, 11, 34)) > .5), 1800, 6000) + .25 * np.sin(barre(t, 300, 900)) * (np.sin(barre(t, 11, 34)) > 0)) * a
@son(3, 13, .9)
def jefe_encaja():
    t = tm(.5); return dist(np.sin(barre(t, 140, 48, .04)) * cae(t, .11) * 1.2 + .9 * metal(t, 210, .16) + .5 * filtro(ruido(t), 500, 4500) * cae(t, .03), 1.5)
@son(3, 14, .95)
def jefe_ruge():
    t = tm(1.15); f = 78 * (1 + .35 * np.sin(np.pi * t / t[-1])) * (1 + .03 * np.sin(2 * np.pi * 23 * t)); ph = 2 * np.pi * np.cumsum(f) / R
    v = sierra(ph + 2.2 * np.sin(ph * .503)) + .8 * sierra(ph * 1.498); g = filtro(v, 60, 900, 2) + .9 * filtro(v, 1100, 2100, 2) + .4 * filtro(ruido(t), 400, 2800)
    return dist(g * 1.4, 2.4) * sube(t, .07) * np.minimum(1, (t[-1] - t) / .35)
@son(3, 11, .55)
def jefe_carga():
    t = tm(.62); return (.7 * np.sin(barre(t, 180, 1500) + 1.5 * np.sin(barre(t, 60, 420))) + .3 * filtro(ruido(t), 1500, 6000)) * sube(t, .5) * np.minimum(1, (t[-1] - t) / .02)
@son(3, 12, .75)
def jefe_rayo():
    t = tm(.8); z = dist(sierra(2 * np.pi * 164 * t + 3 * np.sin(2 * np.pi * 47 * t)) + .8 * sierra(2 * np.pi * 247 * t), 2.5); return (.7 * filtro(z, 0, 4200) + .4 * filtro(ruido(t), 1500, 6200)) * sube(t, .008) * np.minimum(1, (t[-1] - t) / .15)
@son(3, 13, 1)
def jefe_puno():
    t = tm(.7); return dist(1.5 * np.sin(barre(t, 120, 30, .06)) * cae(t, .2) + filtro(ruido(t), 0, 1500, 2) * cae(t, .1) + .4 * metal(t, 160, .12), 2)
@son(3, 10, .6)
def jefe_lanza():
    t = tm(.32); a = np.sin(np.pi * np.minimum(1, t / t[-1]) ** .7); return (filtro(ruido(t), 300, 1700, 2) * 1.3 + .3 * filtro(sierra(barre(t, 70, 190)), 0, 1200)) * a
@son(3, 10, .6)
def jefe_abanico():
    t = tm(.36); return (.8 * np.sin(barre(t, 760, 170) + 3 * np.sin(barre(t, 390, 90))) + .4 * filtro(ruido(t), 700, 4000) * cae(t, .04)) * sube(t, .003) * cae(t, .13)
@son(3, 14, 1)
def jefe_pierde():      # se le desprende una parte
    t = tm(.85); return dist(1.2 * filtro(ruido(t), 0, 3000, 2) * cae(t, .15) + 1.2 * np.sin(barre(t, 150, 30, .1)) * cae(t, .22) + .6 * metal(t, 190, .22) * sube(t, .02), 2)
@son(3, 15, 1)
def jefe_cae():         # el último estallido
    t = tm(1.7); a = filtro(ruido(t), 0, 2200, 2) * (cae(t, .35) + .5 * cae(np.abs(t - .28), .08) + .4 * cae(np.abs(t - .55), .1)); return dist(1.4 * a + 1.2 * np.sin(barre(t, 110, 24, .25)) * cae(t, .5), 2.2) * np.minimum(1, (t[-1] - t) / .3)


def lista(nombre):
    g, canal, prio, vol = S[nombre]; x = np.asarray(g(), float); x = filtro(x, 45, 5900, 8)
    x = x[::X]; x = x / np.abs(x).max() * vol
    for lado in (1, -1): q = x[::lado]; k = 12 if lado > 0 else 200; q[:k] *= np.linspace(0, 1, k)      # sin chasquidos al empezar ni al acabar
    fin = np.where(np.abs(x) > .006)[0][-1] + 60; return x[:fin]


if __name__ == "__main__":
    d = os.path.join(RAIZ, "res", "sonidos"); os.makedirs(d, exist_ok=True); total = 0
    for f in os.listdir(d): os.remove(os.path.join(d, f)) if f.endswith(".wav") else None
    for n in S:
        x = lista(n); b = np.clip(np.round(x * 127) + 128, 1, 255).astype(np.uint8); total += len(b)
        with wave.open(os.path.join(d, n + ".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(1); w.setframerate(SR); w.writeframes(b.tobytes())
    open(os.path.join(RAIZ, "res", "sonidos_res.res"), "w").write("# Generado por tools/sonidos/sonidos.py. Va en la parte fija del cartucho, como la música.\n" + "".join(f'WAV son_{n} "sonidos/{n}.wav" XGM2 13300\n' for n in S))
    h = "/* Generado por tools/sonidos/sonidos.py: no editar a mano. */\n#pragma once\nenum {\n" + "".join(f"    SON_{n.upper()},\n" for n in S) + "    SON_TOTAL\n};\n"
    h += "/* SON(muestra, canal, prioridad) */\n#define SONIDOS \\\n" + "".join(f"    SON(son_{n}, {S[n][1]}, {S[n][2]}) \\\n" for n in S) + "\n"
    open(os.path.join(RAIZ, "inc", "sonidos_gen.h"), "w").write(h); print(len(S), "sonidos,", total, "bytes,", round(total / SR, 1), "s")
