"""Pasa las canciones a módulos de Furnace (.fur), para oírlas y retocarlas en el tracker.

Lee lo que cada canción le escribe al YM2612 y al PSG, cuadro por cuadro, y lo ordena: notas y silencios en su fila, volúmenes en su
columna, y dentro de los instrumentos lo que se mueve más rápido que una fila (el tono que cae en un bombo, una nota que llega
estirándose, el vibrato que entra tarde, la caída de la caja de música). Escrito desde la descripción pública del formato.

Uso: python3 tools/musica/furnace.py CARPETA                  escribe un .fur por tema
     python3 tools/musica/furnace.py CARPETA --prueba FURNACE lo exporta a .vgm con el programa y compara nota por nota
Para volver al juego: en Furnace, Archivo > Exportar > VGM; ese .vgm reemplaza al de res/musica."""
import math
import os
import struct
import subprocess
import sys
import zlib
from bisect import bisect_right

import desolacion
import historia
import obra
import temas
from chip import FISICO, OPS, RELOJ_FM, RELOJ_PSG, SALIDAS, Voz

VOCES = {n: v for m in (obra, temas, desolacion) for n, v in vars(m).items() if isinstance(v, Voz)}
OFF, FM0, PSG0 = 180, 48, 24                    # FM0, PSG0: lo que se suma a la nota MIDI para tener la de Furnace
CANALES = ["Melodia", "Eco, canto, bateria", "Cuerda o guitarra izq", "Bajo", "Cuerda o guitarra der", "Cuerda centro (la tapan los efectos)", "Caja de musica", "Caja de musica, eco", "(tono del ruido)", "Ruido: viento, golpes"]
CORTOS = ["MEL", "ECO", "CIZ", "BAJ", "CDE", "CCE", "CA1", "CA2", "---", "RUI"]


def estados(ev, n):
    """El estado de los chips al final de cada cuadro. ev[t]: escrituras en orden."""
    reg = [bytearray(256), bytearray(256)]; alto = [0] * 6; frec = [0] * 6; per = [0] * 4; att = [15] * 4; lat = 0; sal = []
    for t in range(n):
        tecla, toco = [], set()
        for op, a, b in ev.get(t, ()):
            if op in (0x52, 0x53):
                p = op - 0x52; reg[p][a] = b
                if p == 0 and a == 0x28: tecla.append(((b & 3) + 3 * (b >> 2 & 1), b >> 4 > 0))
                elif 0xA4 <= a <= 0xA6: alto[p * 3 + a - 0xA4] = b
                elif 0xA0 <= a <= 0xA2: c = p * 3 + a - 0xA0; frec[c] = ((alto[c] & 7) << 8 | b) * 2.0 ** ((alto[c] >> 3) - 1) * RELOJ_FM / 144 / 2 ** 20
            elif op == 0x50:
                if a & 0x80:
                    lat = a >> 5 & 3
                    if a & 0x10: att[lat] = a & 15
                    elif lat < 3: per[lat] = per[lat] & 0x3F0 | a & 15; toco.add(lat)
                elif lat < 3: per[lat] = per[lat] & 15 | (a & 63) << 4
        fm = []
        for c in range(6):
            p, k = divmod(c, 3); r = reg[p]; fm.append((frec[c], tuple(r[0x40 + o + k] & 127 for o in OPS), r[0xB4 + k] >> 6, r[0xB4 + k] & 7, r[0xB0 + k], tuple(r[q + o + k] for q in (0x30, 0x50, 0x60, 0x70, 0x80) for o in OPS)))
        sal.append((tecla, fm, per[:], att[:], toco))
    return sal


def de_pista(p): return {t: [(op, a, b) for _, op, a, b in sorted(l, key=lambda q: q[0])] for t, l in p.ev.items()}


def de_vgm(ruta):
    d = open(ruta, "rb").read(); d = zlib.decompress(d, 31) if d[:2] == b"\x1f\x8b" else d
    i = 0x34 + struct.unpack_from("<I", d, 0x34)[0]; m = 0; ev = {}
    while i < len(d):
        op = d[i]
        if op == 0x66: break
        if op in (0x52, 0x53): ev.setdefault(int(m / 735 + .5), []).append((op, d[i + 1], d[i + 2])); i += 3
        elif op == 0x50: ev.setdefault(int(m / 735 + .5), []).append((op, d[i + 1], None)); i += 2
        elif op == 0x61: m += struct.unpack_from("<H", d, i + 1)[0]; i += 3
        elif op in (0x62, 0x63): m += 735 if op == 0x62 else 882; i += 1
        elif 0x70 <= op < 0x80: m += (op & 15) + 1; i += 1
        elif op == 0x67: i += 7 + struct.unpack_from("<I", d, i + 3)[0]
        elif op == 0x4F: i += 2
        elif 0x90 <= op <= 0x95: i += (5, 5, 6, 11, 2, 5)[op - 0x90]
        else: raise SystemExit(f"{ruta}: comando {op:02x} desconocido")
    return ev, m // 735


def semis(f): return 69 + 12 * math.log2(f / 440)
def cual_voz(fm):
    _, tl, _, _, b0, ops = fm
    for n, v in VOCES.items():
        q = tuple(x for grupo in ([o[0] << 4 | o[1] for o in v.ops], [o[3] for o in v.ops], [o[4] for o in v.ops], [o[5] for o in v.ops], [o[6] << 4 | o[7] for o in v.ops]) for x in grupo)
        if b0 == v.fb << 3 | v.alg and q == ops and all(tl[i] == v.ops[i][2] for i in range(4) if i not in SALIDAS[v.alg]): return n
    raise SystemExit(f"un instrumento que no conozco: {fm}")
def bajada(fm, v): return max(fm[1][i] - v.ops[i][2] for i in SALIDAS[v.alg])
def recorta(l):
    l = list(l)
    while len(l) > 1 and l[-1] == l[-2]: l.pop()
    return tuple(l)


class Modulo:
    def __init__(self, nombre, p, filas, tramos, pat, trozos=False):
        """filas: por tiempo. tramos: (cuadro, cuadros por tiempo). pat: filas por patrón."""
        self.nombre, self.n, self.pat = nombre, p.n, pat; self.ins, self.datos, self.usos = {}, [], []; self.avisos = {}
        self.fila_t, self.grooves, self.cambios = [], [], []
        for k, (a, T) in enumerate(tramos):
            b = tramos[k + 1][0] if k + 1 < len(tramos) else p.n; g = [round((i + 1) * T / filas) - round(i * T / filas) for i in range(filas)]
            self.grooves.append(g); self.cambios.append((len(self.fila_t), k)); t = a; i = 0
            while t < b: self.fila_t.append(t); t += g[i % filas]; i += 1
        self.celda = [{} for _ in range(10)]; e = estados(de_pista(p), p.n); self.e = e
        for r, k in self.cambios: self.efecto(0, r, 0x09, k)
        self.efecto(0, 0, 0x10, 0x10); self.efecto(9, 0, 0x20, 0x11)
        for c in range(6): self.fm(c, trozos)
        for c in (0, 1): self.caja(c)
        self.ruido(trozos)

    def aviso(self, q): self.avisos[q] = self.avisos.get(q, 0) + 1
    def donde(self, t): r = bisect_right(self.fila_t, t) - 1; return r, t - self.fila_t[r]
    def efecto(self, c, r, e, v): self.celda[c].setdefault(r, {}).setdefault("ef", {})[e] = v
    def instrumento(self, clave, nombre):
        if clave not in self.ins: self.ins[clave] = len(self.ins); self.datos.append((clave, nombre))
        return self.ins[clave]

    def pon(self, c, on, off, nota, ins, vol, afina):
        """Una nota de on a off (None: la calla la que sigue). afina: 1/128 de semitono."""
        r, d = self.donde(on); q = self.celda[c].setdefault(r, {})
        if "nota" in q:
            if q["nota"] != OFF: self.aviso("notas en la misma fila"); q.clear()
            else: q["ef"].pop(0xED, None) if "ef" in q else None         # el silencio de antes: la nota nueva ya corta a la otra
        q["nota"], q["ins"], q["vol"] = nota, ins, vol
        if d: self.efecto(c, r, 0xED, d)
        if afina != self.fino[c]: self.efecto(c, r, 0xE5, 0x80 + afina); self.fino[c] = afina
        self.vol[c] = vol
        if off is not None and off < self.n:
            r2, d2 = self.donde(off)
            if r2 == r: self.efecto(c, r, 0xEC, off - on)
            else:
                self.celda[c].setdefault(r2, {})["nota"] = OFF
                if d2: self.efecto(c, r2, 0xED, d2)
    fino = vol = None

    def curvas(self, v):
        """Alturas (semitonos) de cuadro en cuadro: nota de referencia, afinación y las dos macros."""
        ref = v[-1] if abs(v[-1] - v[0]) <= 3 else v[0]; nota = round(ref); fin = round((ref - nota) * 128); rel = [round((x - nota) * 128) - fin for x in v]
        if max(map(abs, rel)) <= 2: return nota, fin, (0,), (0,)
        arp = [int(round(x / 128)) for x in rel]; return nota, fin, recorta(arp), recorta([x - a * 128 for x, a in zip(rel, arp)])

    def fm(self, c, trozos):
        self.fino = self.fino or [0] * 10; self.vol = self.vol or [None] * 10
        e = self.e; ons = []; offs = []; suena = False
        for t in range(self.n):
            for k, s in e[t][0]:
                if k == c: (ons if s else offs).append(t)
        pan = 3
        for i, on in enumerate(ons):
            sig = ons[i + 1] if i + 1 < len(ons) else self.n; off = next((t for t in offs if on < t <= sig), None); fin = min(off or sig, sig)
            nv = cual_voz(e[on][1][c]); v = VOCES[nv]; est = [e[t][1][c] for t in range(on, fin)]
            nota, afina, arp, tono = self.curvas([semis(max(x[0], 10)) for x in est][:250]); fms = recorta([x[3] for x in est][:250])
            baj = [min(127, bajada(x, v)) for x in est]; vib = recorta(baj[::2][:250]) if trozos and len(set(baj)) > 3 else (0,); base = min(baj) if len(vib) > 1 else baj[0]
            clave = ("fm", nv, fms, arp, tono, tuple(127 - x + base for x in vib) if len(vib) > 1 else ()); extra = ("" if len(arp) + len(tono) == 2 else f" cae {-round(arp[-1])}" if arp[-1] < -3 else " estira") + (f" vibra a los {len(fms) - 1}" if len(fms) > 1 else " vibra" if fms[0] else "") + (" tiembla" if len(vib) > 1 else "")
            self.pon(c, on, off, nota + FM0, self.instrumento(clave, nv.capitalize() + extra), 127 - base, afina)
            r0 = self.donde(on)[0]
            if est[0][2] != pan: pan = est[0][2]; self.efecto(c, r0, 0x08, {1: 0x0F, 2: 0xF0, 3: 0xFF}[pan])
            for r in range(r0 + 1, len(self.fila_t)):
                t = self.fila_t[r]
                if t >= fin or len(vib) > 1: break
                vol = 127 - min(127, bajada(e[min(t + 1, fin - 1)][1][c], v))
                if vol != self.vol[c]: self.celda[c].setdefault(r, {}).setdefault("vol", vol); self.vol[c] = vol

    def caja(self, c):
        e = self.e; ts = [t for t in range(self.n) if c in e[t][4]] + [self.n]; segs = []
        for a, b in zip(ts, ts[1:]):
            s = [e[t][3][c] for t in range(a, b)]; k = len(s)
            while k and s[k - 1] == 15: k -= 1
            if k: segs.append((a, a + k if k < len(s) else None, tuple(s[:k])))
        for a, off, s in [q for q in segs if len(q[2]) > 240]:          # una nota larga: el volumen va por filas
            segs = [q for q in segs if q[0] != a]; self.pon(6 + c, a, off, round(semis(RELOJ_PSG / 32 / max(1, e[a][2][c]))) + PSG0, self.instrumento(("psg", (15,), (0,), (0,)), "Nota larga"), 15 - s[0], 0)
            for r in range(self.donde(a)[0] + 1, len(self.fila_t)):
                k = self.fila_t[r] - a
                if k >= len(s): break
                if 15 - s[k] != self.vol[6 + c]: self.celda[6 + c].setdefault(r, {}).setdefault("vol", 15 - s[k]); self.vol[6 + c] = 15 - s[k]
        formas = sorted({recorta(q[2]) for q in segs}, key=len, reverse=True); buena = []
        def igual(f, base, g, bg):              # f empieza como g (lo que ya no se oye da igual)
            return all(min(15, x - base) == min(15, y - bg) or (x == 15 and y - bg >= 15 - base) for x, y in zip(f, g + (g[-1],) * len(f)))
        for a, off, s in segs:
            f = recorta(s); g = next((g for g in buena if len(g) >= len(f) and igual(f, f[0], g, g[0])), None)
            if g is None: g = f; buena.append(g)
            n = semis(RELOJ_PSG / 32 / max(1, e[a][2][c])); nota = round(n)
            self.pon(6 + c, a, off, nota + PSG0, self.instrumento(("psg", tuple(15 - x + g[0] for x in g), (0,), (0,)), f"Caja {buena.index(g) + 1}"), 15 - s[0], 0)

    def ruido(self, trozos):
        e = self.e; alt = [semis(RELOJ_PSG / 32 / max(1, x[2][2])) for x in e]; att = [x[3][3] for x in e]; t = 0
        while t < self.n:
            if att[t] == 15: t += 1; continue
            a = t; t += 1
            while t < self.n and att[t] < 15 and att[t] > att[t - 1] - 3 and not (trozos and t - a >= 184): t += 1
            off = t if t < self.n and att[t] == 15 else None
            if t - a <= 40 or trozos:
                base = min(att[a:t]) if trozos else att[a]; nota, fin, arp, tono = self.curvas(alt[a:t]); m = recorta(15 - x + base for x in att[a:t]); clave = ("psg", m, arp, tono)
                self.pon(9, a, off, nota + PSG0, self.instrumento(clave, f"Aire {len(self.ins)}" if trozos else f"Golpe {len(self.ins)}"), 15 - base, 0)
                continue
            viento = self.instrumento(("psg", (15,), (0,), (0,)), "Viento"); r0 = self.donde(a)[0]; ultima = None
            for r in range(r0, len(self.fila_t)):
                u = max(a, self.fila_t[r])
                if u >= t: break
                nota = round(alt[u]); fin = round((alt[u] - nota) * 16) * 8; vol = 15 - att[u]; q = self.celda[9].setdefault(r, {})
                if u == a: self.pon(9, a, None, nota + PSG0, viento, vol, fin)
                else:
                    if nota != ultima: q["nota"], q["ins"] = nota + PSG0, viento
                    if vol != self.vol[9]: q["vol"] = vol; self.vol[9] = vol
                    if fin != self.fino[9]: self.efecto(9, r, 0xE5, 0x80 + fin); self.fino[9] = fin
                ultima = nota
            if off is not None: r, d = self.donde(off); self.celda[9].setdefault(r, {})["nota"] = OFF; self.efecto(9, r, 0xED, d) if d else None

    # --- el archivo
    def bloque_ins(self, clave, nombre):
        def parte(q, d): return q + struct.pack("<H", len(d)) + d
        def macro(cod, v, paso=1):
            ancho = 0 if min(v) >= 0 and max(v) < 256 else 1 if min(v) >= -128 and max(v) < 128 else 2
            return struct.pack("<BBBBBBBB", cod, len(v), 255, 255, 0, ancho << 6 | 1, 0, paso) + b"".join(struct.pack("<" + "Bbh"[ancho], x) for x in v)
        d = parte(b"NA", nombre.encode() + b"\0"); ms = b""
        if clave[0] == "fm":
            _, nv, fms, arp, tono, vib = clave; v = VOCES[nv]; f = bytes([0xF4, v.alg << 4 | v.fb, fms[0], 0x20, 0])
            for i in (0, 2, 1, 3): dt, mul, tl, ar, d1, d2, sl, rr = v.ops[i]; f += bytes([{0: 3, 1: 4, 2: 5, 3: 6, 4: 7, 5: 2, 6: 1, 7: 0}[dt] << 4 | mul, tl, ar, d1, 0x40 | d2, sl << 4 | rr, 0, 0])
            d += parte(b"FM", f)
            if vib: ms += macro(0, vib, 2)
            if len(fms) > 1: ms += macro(10, fms)
        else:
            _, vol, arp, tono = clave
            if len(vol) > 1 or vol[0] != 15: ms += macro(0, vol)
        if arp != (0,): ms += macro(1, arp)
        if tono != (0,): ms += macro(4, tono)
        if ms: d += parte(b"MA", struct.pack("<H", 8) + ms + b"\xFF")
        d = struct.pack("<HH", 228, 1 if clave[0] == "fm" else 0) + d + b"EN" + struct.pack("<H", 0); return b"INS2" + struct.pack("<I", len(d)) + d

    def bloque_pat(self, c, k):
        d = struct.pack("<BBH", 0, c, k) + b"\0"
        for r in range(k * self.pat, (k + 1) * self.pat):
            q = self.celda[c].get(r)
            if not q: d += b"\0"; continue
            ef = sorted(q.get("ef", {}).items(), key=lambda x: x[0] == 0xEC); m = ("nota" in q) | ("ins" in q) << 1 | ("vol" in q) << 2; m2 = m3 = 0
            for i in range(len(ef)):
                if i < 4: m2 |= 3 << 2 * i
                else: m3 |= 3 << 2 * (i - 4)
            d += bytes([m | (m2 > 0) << 5 | (m3 > 0) << 6]) + (bytes([m2]) if m2 else b"") + (bytes([m3]) if m3 else b"")
            d += bytes([q[x] for x in ("nota", "ins", "vol") if x in q]) + b"".join(bytes(x) for x in ef)
        d += b"\xFF"; return b"PATN" + struct.pack("<I", len(d)) + d

    def guardar(self, ruta):
        ordenes = math.ceil(len(self.fila_t) / self.pat); sobra = len(self.fila_t) % self.pat
        if sobra: self.efecto(8, len(self.fila_t) - 1, 0x0B, 0)
        st = lambda s: s.encode() + b"\0"; g0 = self.grooves[0]; por = len(g0); g16 = lambda g: bytes([len(g)]) + bytes(g + [6] * (16 - len(g)))
        cols = [max([len(q.get("ef", {})) for q in self.celda[c].values()] + [1]) for c in range(10)]; assert max(cols) <= 8 and len(self.ins) < 256
        npat = 10 * ordenes
        a = struct.pack("<BBBBfHHBBHHHI", 0, g0[0], g0[1 % por], 1, 60.0, self.pat, ordenes, por, por * 4, len(self.datos), 0, 0, npat) + bytes([0x83, 0x03]) + bytes(30) + bytes([64, 32]) + bytes(30) + bytes(32)
        b = st(f"SERA - {self.nombre}") + st("Manikin") + struct.pack("<f", 440.0) + bytes([0, 2, 2, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1])
        z = bytes(o for _ in range(10) for o in range(ordenes)) + bytes(cols) + bytes([3] * 10) + bytes(10) + b"".join(map(st, CANALES)) + b"".join(map(st, CORTOS))
        z += st("Escrito por tools/musica/furnace.py. Una fila = 1/%d de tiempo. El canal 6 calla mientras suena un efecto en el juego: no pongas ahi nada imprescindible." % por) + struct.pack("<f", 1.0)
        z += bytes([0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 4, 0, 0, 1, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0]) + struct.pack("<HH", 150, 150) + b"\0\0" + bytes(4) + st("Sega Genesis/Mega Drive") + b"\0" * 5
        z += struct.pack("<ffffff", 1.0, 0, 0, .5, 0, 0) + struct.pack("<I", 0) + b"\1" + bytes(8) + g16(g0) + bytes([len(self.grooves)]) + b"".join(map(g16, self.grooves))
        largo = len(a) + 128 + len(b) + 4 * (len(self.datos) + npat) + len(z) + 12; pos = 32 + 8 + largo; cuerpo = b""; dir_f, dir_i, dir_p, dir_c = [], [], [], []
        for lista, bloques in ((dir_f, [b"FLAG" + struct.pack("<I", len(x) + 1) + x + b"\0" for x in (b"chipType=1\nclockSel=0\n", b"noEasyNoise=true\nnoPhaseReset=true\n")]), (dir_i, [self.bloque_ins(*q) for q in self.datos]), (dir_p, [self.bloque_pat(c, k) for c in range(10) for k in range(ordenes)]), (dir_c, [b"ADIR" + struct.pack("<II", 4, 0)] * 3)):
            for x in bloques: lista.append(pos + len(cuerpo)); cuerpo += x
        info = a + struct.pack("<32I", *(dir_f + [0] * 30)) + b + struct.pack(f"<{len(dir_i) + npat}I", *dir_i, *dir_p) + z + struct.pack("<3I", *dir_c); assert len(info) == largo
        d = b"-Furnace module-" + struct.pack("<HHIII", 228, 0, 32, 0, 0) + b"INFO" + struct.pack("<I", largo) + info + cuerpo
        open(ruta, "wb").write(zlib.compress(d, 9)); return ordenes


def modulos():
    i = temas.intro(); largo = lambda f, *k, **q: (f.__name__, f, k, q)
    yield Modulo("intro", i, 8, [(0, historia.TI)], 128)
    yield Modulo("titulo", historia.titulo(), 8, [(0, historia.TI)], 128)
    yield Modulo("prologo", historia.prologo(), 8, [(0, 46)], 128, trozos=True)
    yield Modulo("lamento", historia.lamento(), 4, [(0, 27)], 96)
    yield Modulo("lamento2", historia.lamento2(), 4, [(0, 24)], 96)
    yield Modulo("lamento3", historia.lamento3(), 4, [(0, 21)], 96)
    yield Modulo("jefe", temas.jefe(), 4, [(0, 22)], 64)
    yield Modulo("desolacion", desolacion.desolacion(), 4, [(0, desolacion.T)], 96)


def comparar(m, vgm):
    """Lo que suena en Furnace contra lo que suena en el juego."""
    ev, n = de_vgm(vgm); f = estados(ev, min(n, m.n)); e = m.e; sal = []
    on = lambda s: {(c, t) for t, x in enumerate(s) for c, q in x[0] if q}
    a, b = on(e[:len(f)]), on(f); cerca = lambda q, z: any((q[0], q[1] + d) in z for d in (0, -1, 1)); faltan = [q for q in sorted(a) if not cerca(q, b)]; sobran = [q for q in sorted(b) if not cerca(q, a)]
    cents, vol, pa, av, otros = [], [], [], [], 0; suena = [False] * 6
    for x, y in zip(e, f):
        for c, q in x[0]: suena[c] = q
        for c in range(6):
            if suena[c] and y[1][c][0] > 0 and x[1][c][0] > 0:
                otros += x[1][c][2:] != y[1][c][2:]
                cents.append(abs(1200 * math.log2(y[1][c][0] / x[1][c][0]))); s = SALIDAS[x[1][c][4] & 7]; vol.append(max(abs(x[1][c][1][i] - y[1][c][1][i]) for i in s) if min(x[1][c][1][i] for i in s) < 60 else 0)
        for c in (0, 1, 3):
            av.append(abs(x[3][c] - y[3][c])); k = 2 if c == 3 else c
            if x[3][c] < 15 and y[2][k]: pa.append(abs(1200 * math.log2(max(1, x[2][k]) / y[2][k])))
    p = lambda l, q: sorted(l)[min(len(l) - 1, int(len(l) * q))] if l else 0
    return f"dura {n}/{m.n} cuadros; notas FM {len(a)}, faltan {len(faltan)}, sobran {len(sobran)}; tono FM p95 {p(cents, .95):.1f} cents, peor {p(cents, 1):.0f}; volumen FM p95 {p(vol, .95) * .75:.1f} dB; instrumento, lado o vibrato distintos en {otros} cuadros; PSG tono p95 {p(pa, .95):.1f} cents, volumen distinto en {100 * sum(q > 1 for q in av) / len(av):.1f} % de los cuadros", faltan[:5], sobran[:5]


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True); prueba = sys.argv[3] if "--prueba" in sys.argv else None
    for m in modulos():
        ruta = os.path.join(sys.argv[1], m.nombre + ".fur"); o = m.guardar(ruta); print(f"{m.nombre:9s} {o} patrones, {len(m.ins)} instrumentos", m.avisos or "")
        if prueba:
            v = ruta[:-4] + "_furnace.vgm"; r = subprocess.run([prueba, "-loglevel", "error", "-vgmout", v, ruta], capture_output=True, text=True)
            if r.returncode or not os.path.exists(v): sys.exit(f"Furnace no lo abrió:\n{r.stdout}{r.stderr}")
            print("   ", *comparar(m, v))
