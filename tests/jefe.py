#!/usr/bin/env python3
"""Juega en la ROM la pelea con el jefe del centro comercial, con las pulsaciones que gana el núcleo en el PC
(PELEA=archivo tests/.tmp/core_tests), y mide: cuadros perdidos, DMA, VRAM y lo que entra en cada línea de sprites.

Uso: python3 tests/jefe.py ROM CORE HARNESS SALIDA"""
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import largo as L          # noqa: E402  (se queda con los argumentos)
import escenas as E        # noqa: E402
from PIL import Image      # noqa: E402

JEFE = L.SALA_L1 + 17
ANTESALA = L.SALA_L1 + 11
BOTON = {1: "left", 2: "right", 4: "b", 8: "a", 16: "up", 32: "down"}


def ram(ruta):
    d = bytearray(open(ruta, "rb").read()); d[0::2], d[1::2] = d[1::2], d[0::2]
    return d


def pelea(descuido):
    """Las pulsaciones por cuadro y lo que tiene que pasar (estado y partes perdidas)."""
    f = os.path.join(E.OUT, f"pelea_{descuido}.txt")
    subprocess.run([os.path.join(L.RAIZ, "tests/.tmp/core_tests")], env={**os.environ, "PELEA": f, "DESCUIDO": str(descuido)}, check=True)
    return [tuple(map(int, l.split())) for l in open(f)]


def descuidada():
    """Una pelea ganada por alguien que cada tanto se queda quieto. Si cambia la dificultad, puede ser otra: se busca."""
    for d in range(70, 200, 10):
        if pelea(d)[-1][1] == 4: return d
    sys.exit("FALLA: jugando con descuidos no se gana ninguna pelea")


def entra(nombre, v):
    r = L.Recorrido(nombre, -1); r.menu(defecto=1, sala=1).nada(20).menu(defecto=1, sala=JEFE - E.SALA_INICIO).nada(20)
    t0 = r.t
    for bit, b in BOTON.items():
        a = None
        for i, (x, _, _) in enumerate(v + [(0, 0, 0)]):
            if x & bit and a is None: a = i
            elif not x & bit and a is not None: r.ord.append(f"{t0 + a}-{t0 + i - 1}:{b}"); a = None
    r.t += len(v)
    return r, t0


def corre(nombre, r, ts, fotos=()):
    pre = os.path.join(E.OUT, nombre + "_")
    guion = ["60-62:start", "120-125:start", "160-162:start"] + r.ord + [f"ram@{t}" for t in ts] + [f"shot@{t}" for t in fotos]
    subprocess.run([E.HARNESS, E.CORE, E.ROM, str(max(list(ts) + list(fotos)) + 2), ",".join(guion), pre], check=True, capture_output=True)
    return pre


def entera(descuido):
    v = pelea(descuido); r, t0 = entra(f"jefe{descuido}", v)
    fin = t0 + len(v); ts = list(range(t0 + 3, fin - 4, 3)); fotos = [t0 + k for k in range(200, len(v), 300)]
    pre = corre(r.nombre, r, ts + [fin + 90], fotos)
    med, sp, pol, est, par = L.simbolo("medida"), L.simbolo("vdpSpriteCache"), L.simbolo("b_polvo"), L.campo("jefe.estado"), L.campo("jefe.perdidas")
    fallos, linea, total, recorta, m = [], 0, 0, 0, None
    for t in ts:
        f = f"{pre}{t}.ram"; d = ram(f); m = L.leer(f, med); os.remove(f)
        # el jefe de la ROM va igual que el del PC (con un cuadro de más o de menos por la lectura del mando)
        if (d[est], d[par]) not in [q[1:] for q in v[t - t0 - 3:t - t0 + 4]]: fallos.append(f"cuadro {t - t0}: la ROM va por {d[est]}/{d[par]} y el PC por {v[t - t0][1:]}"); break
        p0 = struct.unpack(">H", d[pol:pol + 2])[0]
        ln, px = np.zeros(224, int), np.zeros(224, int); k = n = 0
        while n < 80:
            y, sl, a, _ = struct.unpack(">4H", d[sp + k * 8:sp + k * 8 + 8]); n += 1
            y = (y & 1023) - 128; q = np.s_[max(y, 0):max(0, y + 8 * ((sl >> 8 & 3) + 1))]
            ln[q] += 1; px[q] += 8 * ((sl >> 10 & 3) + 1)
            if not p0 <= (a & 2047) < p0 + 32 and px[q].size: recorta = max(recorta, px[q].max() - 320)      # el polvo va al final: puede faltar
            k = sl & 127
            if not k: break
        linea, total = max(linea, ln.max()), max(total, n)
    for c, ok in (("cuadros perdidos", m["perdidos"] == 0), ("DMA", m["fin_dma_max"] < 262 and m["dma_max"] <= 7200), ("VRAM", m["vram_fin"] <= m["vram_tope"]),
                  ("sprites por línea", linea <= 20 and recorta <= 0), ("sprites", total <= 80)):
        if not ok: fallos.append(f"{c}: {m}, línea {linea}, sobran {recorta} px, total {total}")
    d = ram(f"{pre}{fin + 90}.ram")
    if d[L.campo("sala_id")] != ANTESALA: fallos.append(f"vencido el jefe, no salió a la antesala (sala {d[L.campo('sala_id')]})")
    print(f"jefe, descuido {descuido}: {m['cuadros']} cuadros, {m['perdidos']} perdidos, trabajo {m['trabajo_max']}/262 líneas, DMA {m['dma_max']}/7200, "
          f"VRAM {m['vram_fin']}/{m['vram_tope']}, sprites {linea} por línea y {total} en total")
    return [f"descuido {descuido}: {f}" for f in fallos], [(Image.open(f"{pre}{t}.ppm").convert("RGB"), f"{(t - t0) // 60} S") for t in fotos]


def cambia(a, b):
    """Cuánto cambian el atrio y el pecho entre dos fotos. El cuerpo se balancea inclinándose, así que se alinea línea por línea."""
    fondo = (np.abs(a[20:140, :110] - b[20:140, :110]).max(-1) > 40).mean()
    lineas = [min((np.abs(a[y, 192:236] - b[y + dy, 192 + dx:236 + dx]).max(-1) > 40).mean() for dy in range(-4, 5) for dx in range(-16, 17))
              for y in range(62, 100)]
    return fondo, float(np.mean(lineas))


def pausa():
    """En mitad de la pelea, con partes perdidas: al volver de la pausa la arena se carga otra vez y queda igual."""
    v = pelea(0); r, t0 = entra("pausa", v); fallos = []
    k = next(i for i, q in enumerate(v) if q[2] == 7) + 60
    r.ord = [o for o in r.ord if int(o.split("-")[0].split("@")[-1]) < t0 + k - 10]; r.t = t0 + k
    r.pulsa("start", 2, 40).pulsa("start", 2, 0)
    pre = corre("pausa", r, [], [t0 + k - 2 - d for d in range(0, 40, 6)] + [r.t + 60])
    # varias fotos de antes y la más parecida: en alguna, el estallido de un disparo tapa el pecho
    foto = lambda f: np.asarray(Image.open(f).convert("RGB")).astype(int)
    antes_ = [foto(f"{pre}{t0 + k - 2 - d}.ppm") for d in range(0, 40, 6)]; b = foto(f"{pre}{r.t + 60}.ppm")
    fondo, cuerpo = (min(q) for q in zip(*(cambia(a, b) for a in antes_)))
    if fondo > 0.02 or cuerpo > 0.08: fallos.append(f"después de la pausa la arena cambió (fondo {fondo:.3f}, cuerpo {cuerpo:.3f})")
    # que la comparación sirva: el jefe entero, antes de perder nada, tiene que salir distinto
    antes = corre("entero", entra("entero", v)[0], [], [t0 + next(i for i, q in enumerate(v) if q[1] == 2) + 20])
    otro = foto(f"{antes}{t0 + next(i for i, q in enumerate(v) if q[1] == 2) + 20}.ppm")
    otro = min(cambia(a, otro)[1] for a in antes_)
    if otro < 0.16: fallos.append(f"la comparación no distingue el pecho abierto del cerrado ({otro:.3f})")
    print(f"pausa: fondo {fondo:.3f}, cuerpo {cuerpo:.3f} (con el pecho cerrado daría {otro:.3f})")
    return fallos, [(Image.open(f"{pre}{t}.ppm").convert("RGB"), n) for t, n in ((t0 + k - 2, "ANTES DE LA PAUSA"), (r.t + 60, "DESPUES"))]


def vueltas():
    """Entra caminando desde la antesala; quieta, el jefe la vence y la pelea vuelve a empezar; y ya vencido, no vuelve a pelear."""
    fallos, fotos = [], []
    sala, est, par, ene = (L.campo(c) for c in ("sala_id", "jefe.estado", "jefe.perdidas", "j.energia"))

    def mira(nombre, r, marcas):
        pre = corre(nombre, r, [t for t, _ in marcas], [t for t, _ in marcas])
        fotos.extend((Image.open(f"{pre}{t}.ppm").convert("RGB"), n) for t, n in marcas)
        return [ram(f"{pre}{t}.ram") for t, _ in marcas]

    r = L.Recorrido("camina", -1); r.menu(defecto=1, sala=1).nada(20).menu(defecto=1, sala=ANTESALA - E.SALA_INICIO).nada(60)
    r.pulsa("left", 420, 0); t1 = r.t; r.nada(3600)
    ts = [(t1, "DESDE LA ANTESALA")] + [(t1 + k, f"QUIETA {k // 60} S") for k in range(300, 3600, 300)]
    ds = mira("camina", r, ts)
    if ds[0][sala] != JEFE: fallos.append(f"caminando desde la antesala no llega a la arena (sala {ds[0][sala]})")
    vistos = [(d[sala], d[est], d[par], d[ene]) for d in ds]
    print("quieta (sala, estado, partes, energía):", vistos)
    pelea_ = [i for i, q in enumerate(vistos) if q[1] == 2]
    if not pelea_ or not any(q[1] == 0 and q[0] == JEFE and q[3] == 99 for q in vistos[pelea_[0]:]): fallos.append("al caer SERA la pelea no vuelve a empezar")

    v = pelea(0); r, t0 = entra("vuelve", v); r.nada(120).pulsa("left", 420, 60)
    d, = mira("vuelve", r, [(r.t, "VUELVE VENCIDO")])
    print("vuelve: sala", d[sala], "estado", d[est], "energía", d[ene])
    if (d[sala], d[est]) != (JEFE, 4): fallos.append(f"al volver, la arena no está con el jefe vencido (sala {d[sala]}, estado {d[est]})")
    return fallos, fotos


def main():
    os.makedirs(E.OUT, exist_ok=True)
    for c in ("jefe.estado", "jefe.perdidas", "sala_id", "j.energia"): L.campo(c)
    d = descuidada()
    with ThreadPoolExecutor(3) as ex: res = list(ex.map(lambda f: f(), (lambda: entera(0), lambda: entera(d), pausa, vueltas)))
    E.hoja([q for _, h in res for q in h], os.path.join(E.OUT, "jefe.png"), cols=6)
    fallos = [f for q, _ in res for f in q]
    if fallos: sys.exit("FALLA:\n" + "\n".join(fallos))
    print("PASS: la pelea del jefe se gana en la ROM")


if __name__ == "__main__":
    main()
