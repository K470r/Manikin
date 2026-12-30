#!/usr/bin/env python3
"""Efectos de sonido: juega en la sala de prueba, en varias salas y contra el jefe en la ROM y comprueba que cada acción toca lo suyo (sonidos_n en src/sonidos.c), que
nada satura y que la música no se atrasa por los efectos.

Uso: python3 tests/sonidos.py ROM CORE HARNESS SALIDA"""
import os
import re
import struct
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import largo as L          # noqa: E402
import escenas as E        # noqa: E402
import jefe as J           # noqa: E402

NOMBRES = re.findall(r"SON_(\w+),", open(os.path.join(L.RAIZ, "inc", "sonidos_gen.h")).read())
SUELO = E.SALA_INICIO


def corre(r, fin=30):
    pre = os.path.join(E.OUT, f"son_{r.nombre}"); t = r.t + fin
    guion = ",".join(["60-62:start", "120-125:start", "160-178:start"] + r.ord + [f"ram@{t}"])
    subprocess.run([E.HARNESS, E.CORE, E.ROM, str(t + 2), guion, pre + "_"], check=True, capture_output=True, env={**os.environ, "HARNESS_WAV": pre + ".wav"})
    d = J.ram(f"{pre}_{t}.ram"); a = L.simbolo("sonidos_n"); n = struct.unpack(f">{len(NOMBRES)}H", d[a:a + 2 * len(NOMBRES)])
    w = wave.open(pre + ".wav"); x = np.frombuffer(w.readframes(w.getnframes()), "<i2")
    return dict(zip(NOMBRES, n)), int((np.abs(x.astype(int)) > 32700).sum()), int(np.abs(x.astype(int)).max())


def pelea(descuido):
    v = J.pelea(descuido); r, _ = J.entra(f"jefe{descuido}", v); r.nada(260); return r


def enemigos(sala, dir_, n):
    r = L.Recorrido(f"sala{sala}", L.SALA_L1 + sala - SUELO)
    for k in range(n):
        r.junto([dir_], 22)
        for _ in range(4): r.junto(["a"], 2).nada(9)
        if k % 3 == 2: r.junto([dir_, "b"], 20)
        r.nada(12)
    return r


def quieta(ruido):      # 25 s en la misma sala, haciendo ruido o sin tocar nada, y 6 s de música sola
    r = L.Recorrido("ruido" if ruido else "calla", 0); r.nada(120); t0 = r.t
    while ruido and r.t < t0 + 1500: r.junto(["b"], 4).nada(56).junto(["down"], 6).nada(4)
    r.nada(t0 + 1500 - r.t + 360); return r


def atraso():
    """Cuántos milisegundos se corrió la música después de 25 s de efectos."""
    x = []
    for n in ("calla", "ruido"):
        w = wave.open(os.path.join(E.OUT, f"son_{n}.wav")); f = w.getframerate(); y = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1); x.append(y[-5 * f:])
    n = min(map(len, x)); a, b = (q[-n:] - q[-n:].mean() for q in x); c = np.fft.irfft(np.fft.rfft(a, 2 * n) * np.conj(np.fft.rfft(b, 2 * n)))
    k = int(np.argmax(c)); k = k - 2 * n if k > n else k; return 1000 * k / f, c.max() / np.sqrt((a ** 2).sum() * (b ** 2).sum())


ESPERA = {"jefe0": "JEFE_LUZ JEFE_ARMA JEFE_ENCAJA JEFE_RUGE JEFE_PUNO JEFE_LANZA JEFE_ABANICO JEFE_PIERDE JEFE_CAE ACIERTA EXPLOTA"}


SUENAN = "PASO_A PASO_B SALTO GIRO DOBLE PARED ATERRIZA BARRIDA IMPULSO BOLA HERIDA SUELTA_CABEZA CHISPA CHOCA ACIERTA ALARMA TIRO EXPLOTA PUERTA GUARDA"


def main():
    os.makedirs(E.OUT, exist_ok=True)
    rs = [pelea(0), pelea(70), quieta(False), quieta(True), *E.escenas(), enemigos(6, "right", 14), enemigos(12, "right", 14), enemigos(5, "right", 14), enemigos(8, "right", 14)]
    with ThreadPoolExecutor(3) as ex: res = list(ex.map(corre, rs))
    total, fallos = dict.fromkeys(NOMBRES, 0), []
    for r, (n, sat, pico) in zip(rs, res):
        print(f"  {r.nombre:8s} pico {pico:5d}  " + " ".join(f"{k.lower()}:{v}" for k, v in n.items() if v))
        if sat: fallos.append(f"{r.nombre}: {sat} muestras saturadas")
        for k in ESPERA.get(r.nombre, "").split():
            if not n[k]: fallos.append(f"{r.nombre}: no sonó {k}")
        for k in n: total[k] += n[k]
    for k in SUENAN.split():
        if not total[k]: fallos.append(f"en ningún recorrido sonó {k}")
    ms, igual = atraso(); print(f"  la música tras 25 s de efectos: corrida {ms:.1f} ms, parecido {igual:.2f}")
    if abs(ms) > 34 or igual < .5: fallos.append("los efectos atrasan la música")
    print("  sin oír en esta prueba:", " ".join(k.lower() for k, v in total.items() if not v))
    if fallos: sys.exit("FALLA:\n" + "\n".join(fallos))
    print("PASS: efectos de sonido")


if __name__ == "__main__": main()
