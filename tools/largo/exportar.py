#!/usr/bin/env python3
"""Pasa las salas largas (tools/largo/salas.py) a lo que usa la ROM.

Salidas:
  res/largo/*.bin, res/largo_res*.res    kit por trozos, bloques, mapas, colisión, hitos y fondo B
  inc/core/largo_ids.h               SALA_L1, SALA_L2
  src/core/largo_salas.inc           fichas de la lógica (tamaño, puertas, inicio)
  inc/largo_gen.h                    fichas gráficas y paletas (solo Genesis; la incluye src/main.c)
  docs/img/largo_*.png               vista de cada sala con sus tiles de verdad
  tests/datos/largo_*_a.png          dónde se ve el plano A, para tests/largo.py

Formato (propio, explicado en docs/TECNICA_MUNDOS.md):
  bloque   4 palabras de atributo del VDP (tile del kit + paleta + volteos), en orden de lectura
  mapa     1 palabra por casilla: bloque en los bits 0 a 10 y volteos en los bits 11 y 12, donde los tiene el VDP
  colisión 1 byte por casilla: bits 0 a 3, los cuatro cuartos sólidos en orden de lectura; bits 4 a 7, clase
  hito     tiles sin comprimir (van por DMA desde el cartucho) y sus atributos en orden de lectura; 0 = se ve el kit

Uso: python3 tools/largo/exportar.py"""
import hashlib
import multiprocessing as mp
import os
import pickle
import re
import sys
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, AQUI)
sys.path.append(os.path.join(AQUI, "..", "realista"))
import conv          # noqa: E402
import salas as S    # noqa: E402
import bodega        # noqa: E402
import ventas        # noqa: E402
import atrio_sala    # noqa: E402
import electronica   # noqa: E402
import patio         # noqa: E402
import ferreteria    # noqa: E402
import escalera      # noqa: E402
import juguetes
import antesala      # noqa: E402
import pasillo       # noqa: E402
import rampa         # noqa: E402
import estacionamiento   # noqa: E402
import salida        # noqa: E402
import oficina       # noqa: E402
import cine          # noqa: E402
import ducto_cine    # noqa: E402
import arte          # noqa: E402

KIT_MAX = 600        # tiles del plano A por zona
HITO_MAX = 240       # el lugar de hito en la VRAM
FONDO_MAX = 200
TROZO = 128          # tiles por trozo comprimido (4 KB: lo que cabe en el búfer del motor)
CARGA, SUELTA = 10, 14   # bloques fuera de la pantalla a los que un hito se carga y se suelta (igual en src/largo.c)
PAGINA, POR_PAGINA = 8, 10   # primera página del cartucho y salas en cada una: res/largo_res.res, largo_res9.res... (tools/ld/md.ld)
FUERZA = 0.045       # trama
RES = os.path.join(ROOT, "res", "largo")
AVISO = "Generado por tools/largo/exportar.py: no editar a mano."


def voltea(t, h, v):
    if h: t = t[:, ::-1]
    if v: t = t[::-1]
    return t


def canon(rgb, al):
    """Orientación canónica de un tile por su imagen: así las piezas volteadas comparten tile aunque la trama no sea
    simétrica. Devuelve (clave, volteo h, volteo v)."""
    q = np.concatenate([np.round(rgb * 255 / 3) * al[..., None], al[..., None]], -1).astype(np.uint8)
    ops = [(h, v) for v in (0, 1) for h in (0, 1)]
    ks = [voltea(q, h, v).tobytes() for h, v in ops]
    i = min(range(4), key=lambda k: ks[k])
    return ks[i], ops[i][0], ops[i][1]


class Banco:
    """Tiles únicos y sus atributos."""
    def __init__(self, pals, vacio=True):
        self.pals = pals
        self.luts = [np.vstack([np.zeros((1, 3)), np.array(p), np.zeros((15 - len(p), 3))]) for p in pals]
        self.tiles, self.rgb, self.uso, self.pal, self.por = [], [], [], [], {}
        self.por_idx = {}
        if vacio: self.tiles.append(np.zeros((8, 8), np.uint8)); self.rgb.append(None); self.uso.append(10 ** 9); self.pal.append(0)

    def mete(self, rgb, al):
        """-> atributo VDP (sin base)."""
        al = (al > 0.5).astype(np.uint8)
        if not al.any(): return 0
        k, h, v = canon(rgb, al)
        if k not in self.por:
            r, a = voltea(rgb, h, v), voltea(al, h, v)
            mejor = None
            for pi, pal in enumerate(self.pals):
                q = conv.tramar(r, pal, FUERZA)
                e = (((conv.oklab(self.luts[pi][q]) - conv.oklab(r)) ** 2).sum(-1) * a).sum()
                if mejor is None or e < mejor[0]: mejor = (e, pi, np.where(a, q, 0).astype(np.uint8))
            _, pi, q = mejor
            ki = None                                      # el mismo dibujo con otra paleta vale igual
            for hh in (0, 1):
                for vv in (0, 1):
                    kk = voltea(q, hh, vv).tobytes()
                    if kk in self.por_idx: ki = (self.por_idx[kk], hh, vv)
            if ki is None:
                n = len(self.tiles)
                self.tiles.append(q); self.rgb.append(self.luts[pi][q]); self.uso.append(0); self.pal.append(pi)
                self.por_idx[q.tobytes()] = n
                self.por[k] = (n, 0, 0, pi)
            else: self.por[k] = (ki[0], ki[1], ki[2], pi)
        n, h2, v2, pi = self.por[k]
        self.uso[n] += 1
        return n | ((h ^ h2) << 11) | ((v ^ v2) << 12) | (pi << 13)

    def mete_idx(self, q):
        """Un tile ya dibujado (paleta * 16 + color) -> atributo VDP (sin base)."""
        if not q.any(): return 0
        pi = int(q.max()) >> 4; q = np.where(q > 0, q & 15, 0).astype(np.uint8)
        for h in (0, 1):
            for v in (0, 1):
                n = self.por_idx.get(voltea(q, h, v).tobytes())
                if n is not None: return n | h << 11 | v << 12 | pi << 13
        n = len(self.tiles); self.tiles.append(q); self.por_idx[q.tobytes()] = n
        return n | pi << 13

    def reduce(self, tope):
        """Junta los tiles menos usados con el más parecido hasta que quepan. Devuelve índice viejo -> nuevo."""
        n = len(self.tiles)
        dest = np.arange(n)
        if n > tope:
            X = np.array([np.zeros(192) if r is None else conv.oklab(r).reshape(-1) for r in self.rgb])
            hueco = np.array([(t == 0).tobytes() for t in self.tiles])
            pal = np.array(self.pal); uso = np.array(self.uso, float)
            D = ((X[:, None, ::3] - X[None, :, ::3]) ** 2).sum(-1) + ((X[:, None] - X[None]) ** 2).sum(-1) * 0.5
            D[pal[:, None] != pal[None]] = np.inf          # cada celda ya tiene su paleta en el atributo
            D[hueco[:, None] != hueco[None]] = np.inf
            np.fill_diagonal(D, np.inf); D[0] = np.inf; D[:, 0] = np.inf
            vivo = np.ones(n, bool)
            for _ in range(n - tope):
                C = np.where(vivo[:, None] & vivo[None], D * uso[:, None], np.inf)
                i, j = np.unravel_index(C.argmin(), C.shape)
                vivo[i] = False; uso[j] += uso[i]; dest[dest == i] = j
        vivos = sorted(set(dest)); nuevo = {v: k for k, v in enumerate(vivos)}
        self.tiles = [self.tiles[v] for v in vivos]
        return np.array([nuevo[d] for d in dest]), n

    def datos(self):
        t = np.array(self.tiles, np.uint8)
        return ((t[:, :, 0::2] << 4) | t[:, :, 1::2]).tobytes()


def celdas(img, al, banco):
    h, w = al.shape
    return np.array([[banco.mete(img[y:y + 8, x:x + 8], al[y:y + 8, x:x + 8]) for x in range(0, w, 8)]
                     for y in range(0, h, 8)], dtype=np.int64)


def trazado(img, al, pals, tope, quietos=None, fija=None):
    """El arte trazado se convierte como el de las demás salas del juego (conv.plano_multi): cada grupo de tiles
    parecidos se dibuja de nuevo con su trama; los de quietos (máscara de tiles) quedan tal cual. -> (celdas, banco, tiles que salían)."""
    mejor = None
    for k in (0.8, 0.87, 0.94, 1.0, 1.08, 1.18, 1.3, 1.45, 1.65):           # al redibujar, varios grupos quedan iguales: se piden más
        idx, _ = conv.plano_multi(img, pals, int((tope - 1) * k), fuerza=0.07, alfa=al, quietos=quietos, fija=fija)
        b = Banco(pals); h, w = idx.shape
        cel = np.array([[b.mete_idx(idx[y:y + 8, x:x + 8]) for x in range(0, w, 8)] for y in range(0, h, 8)], dtype=np.int64)
        if len(b.tiles) <= tope and (mejor is None or len(b.tiles) > len(mejor[1].tiles)): mejor = cel, b
    if mejor is None: raise RuntimeError(f"no se pudo bajar a {tope} tiles")
    cel, b = mejor
    return cel, b, int((al.reshape(h // 8, 8, w // 8, 8).max((1, 3)) > 0.5).sum())


def animado(cuadros, pals):
    """Cuadros (n, h, w, 3) -> índices y la paleta de cada tile, que es la misma en todos los cuadros."""
    n, h, w = cuadros.shape[:3]
    qs, es = [], []
    for p in pals:
        lut = np.vstack([np.zeros((1, 3)), np.array(p), np.zeros((15 - len(p), 3))])
        q = np.array([conv.tramar(c, p, FUERZA) for c in cuadros])
        e = ((conv.oklab(lut[q]) - conv.oklab(cuadros)) ** 2).sum(-1).sum(0)
        qs.append(q); es.append(e.reshape(h // 8, 8, w // 8, 8).sum((1, 3)))
    pt = np.argmin(es, 0)
    return np.where(np.kron(pt, np.ones((8, 8), int))[None] == 0, qs[0], qs[1]).astype(np.uint8), pt


def aplica(cel, dest): return (cel & ~0x7FF) | dest[cel & 0x7FF]


def pinta(cel, banco):
    """Celdas -> RGB y alfa, para la vista de la documentación: sale de los tiles de verdad."""
    h, w = cel.shape
    img = np.zeros((h * 8, w * 8, 3)); al = np.zeros((h * 8, w * 8))
    for y in range(h):
        for x in range(w):
            c = int(cel[y, x]); t = voltea(banco.tiles[c & 0x7FF], c >> 11 & 1, c >> 12 & 1)
            s = np.s_[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
            img[s] = banco.luts[c >> 13 & 1][t]; al[s] = t > 0
    return img, al


def bloques(cel):
    """Celdas -> (bloques únicos, mapa)."""
    h, w = cel.shape
    por, lista, mapa = {}, [], np.zeros((h // 2, w // 2), np.int64)
    def vuelta(b, fh, fv):
        a = np.array(b).reshape(2, 2)
        if fh: a = a[:, ::-1] ^ 0x800
        if fv: a = a[::-1] ^ 0x1000
        a = np.where((a & 0x7FF) == 0, a & 0x8000, a)               # el tile vacío no tiene volteo ni paleta
        return tuple(int(v) for v in a.reshape(-1))
    for y in range(h // 2):
        for x in range(w // 2):
            b = vuelta(cel[y * 2:y * 2 + 2, x * 2:x * 2 + 2].reshape(-1), 0, 0)
            for fv in (0, 1):
                for fh in (0, 1):
                    k = vuelta(b, fh, fv)
                    if k in por: break
                else: continue
                break
            else:
                k, fh, fv = b, 0, 0
                por[k] = len(lista); lista.append(k)
            mapa[y, x] = por[k] | fh << 11 | fv << 12
    assert len(lista) <= 2048
    return lista, mapa


def bin_(nombre, datos):
    with open(os.path.join(RES, nombre + ".bin"), "wb") as f: f.write(datos)


def palabras(a): return np.asarray(a, dtype=">u2").tobytes()


def vdp(c):
    r, g, b = (int(round(v * 7)) for v in c)
    return b << 9 | g << 5 | r << 1


def como(nombre, puertas):
    """Una sala larga que hace el papel de una del nivel 1 lleva sus mismas puertas, en el mismo orden, con otro hueco."""
    t = open(os.path.join(ROOT, "src", "core", "nivel1_col.c")).read()
    lista = re.search(rf"n1_{nombre}_puertas\[\d+\] = \{{(.*)\}};", t)[1]
    filas = [[q.strip() for q in f.split(",")] for f in re.findall(r"\{([^{}]*)\}", lista)]
    assert [f[0] for f in filas] == [f"LADO_{p['lado'].upper()}" for p in puertas], nombre
    return ", ".join("{ " + ", ".join(f[:6] + [str(p[k]) for k in ("r0", "r1", "c0", "c1")]) + " }" for f, p in zip(filas, puertas))


def huella(n, *mas):
    """De qué salió y cómo quedaron los datos de una sala: si nada cambió, no se vuelve a convertir."""
    h = hashlib.sha1(b"".join(mas))
    for f in sorted(f for f in os.listdir(RES) if f.startswith(n + "_")): h.update(f.encode() + open(os.path.join(RES, f), "rb").read())
    return h.hexdigest()


def una(par):
    i, s, ntot = par
    if s.nombre in ("ESTACION", "BOMBAS"): return convertir(par)
    fuente = pickle.dumps((i, ntot, sorted(vars(s).items(), key=lambda q: q[0]))) + b"".join(open(f, "rb").read() for f in (__file__, conv.__file__, os.path.join(ROOT, "src", "core", "nivel1_col.c")))
    vistas = [os.path.join(ROOT, d, f"largo_{s.nombre.lower()}{q}.png") for d, q in (("docs/img", ""), ("tests/datos", "_a"), ("tests/datos", "_s"))]
    ruta = os.path.join(arte.CACHE, f"exportada_{s.nombre.lower()}.pkl")
    ve = lambda: huella(f"l{i + 1}", fuente, *(open(v, "rb").read() for v in vistas if os.path.exists(v)))
    if os.path.exists(ruta):
        k, sale = pickle.load(open(ruta, "rb"))
        if k == ve(): return sale
    sale = convertir(par)
    pickle.dump((ve(), sale), open(ruta, "wb"))
    return sale


def convertir(par):
    """Convierte una sala (cada una en su proceso). Devuelve lo que aporta a cada archivo generado."""
    i, s, ntot = par
    res, gen, inc, tabla, dice = [], [], [], [], []
    n = f"l{i + 1}"
    planos = [(s.img, s.al)] + [(a, b) for a, b, *_ in s.hitos] * 2
    lj = s.kit.lejos
    pals = getattr(s, "paletas", None) or conv.paletas_conjuntas([(np.asarray(a), np.asarray(b)) for a, b in planos + [lj]], n=2,
                                  **s.t.paleta)
    # kit
    traz = getattr(s, "trazada", False)
    quietos = np.zeros((s.bh * 2, s.bw * 2), bool)
    for x0, x1, y0, y1 in getattr(s, "nitido", []): quietos[y0 // 8:-(-y1 // 8), x0 // 8:-(-x1 // 8)] = True
    if getattr(s, "repetidos", 0):      # lo que se repite exacto (o es igual a algo nítido) cuesta un solo tile: tampoco se toca
        q = np.concatenate([s.img * s.al[..., None], s.al[..., None]], 2).round(4)
        q = q.reshape(s.bh * 2, 8, s.bw * 2, 8, 4).swapaxes(1, 2).reshape(quietos.size, -1)
        _, cual, veces = np.unique(q, axis=0, return_inverse=True, return_counts=True); cual = cual.reshape(-1)
        nit = np.zeros(len(veces), bool); nit[cual[quietos.reshape(-1)]] = True
        quietos |= (nit | (veces >= s.repetidos))[cual].reshape(quietos.shape)
    if traz: cel, kit, antes = trazado(s.img, s.al, pals, getattr(s, "kit_max", KIT_MAX), quietos, getattr(s, "fija", None))
    else:
        kit = Banco(pals)
        cel = celdas(s.img, s.al, kit)
        dest, antes = kit.reduce(KIT_MAX)
        cel = aplica(cel, dest)
    # tiles del kit que cambian (los televisores): van al final del kit, justo antes de los del fondo
    fichas, pasos, vivos = [], b"", np.zeros(cel.shape, bool)
    anim_kit = getattr(s, "anim_kit", [])
    assert not (anim_kit and s.hitos), "entre el kit y el fondo estaría el lugar de hito"
    faltan = sum(c.shape[1] * c.shape[2] // 64 for c, _ in anim_kit)
    cada = getattr(s, "kit_cada", [4] * len(anim_kit))      # cuadros de juego por cuadro de cada uno
    for (cuadros, lugares), ritmo in zip(anim_kit, cada):
        base = len(kit.tiles); nc, ah, aw = cuadros.shape[:3]; nt = ah * aw // 64
        hueco = np.isnan(cuadros[..., 0]); q, pt = animado(np.nan_to_num(cuadros), pals); q[hueco] = 0      # NaN: se ve el fondo
        fichas.append(f"{{0, {-faltan}, {nt}, {nc}, {ritmo}, {len(pasos)}}}"); faltan -= nt
        for k in range(nc):
            for y in range(0, ah, 8):
                for x in range(0, aw, 8):
                    tt = q[k, y:y + 8, x:x + 8]
                    if k == 0: kit.tiles.append(tt)
                    pasos += ((tt[:, 0::2] << 4) | tt[:, 1::2]).astype(np.uint8).tobytes()
        for f, c in lugares:
            for y in range(ah // 8):
                for x in range(aw // 8):
                    cel[f + y, c + x] = (base + y * (aw // 8) + x) | int(pt[y, x]) << 13; vivos[f + y, c + x] = True
    sombra = getattr(s, "sombra", None)                    # tiles en sombra; con humo, los demás llevan prioridad
    if sombra is not None: cel = cel | np.where(sombra, 0, 0x8000)
    lista, mapa = bloques(cel)
    datos = kit.datos()
    for k in range(0, len(kit.tiles), TROZO):
        bin_(f"{n}_kit{k // TROZO}", datos[k * 32:(k + TROZO) * 32])
        res.append(f'BIN {n}_kit{k // TROZO} "largo/{n}_kit{k // TROZO}.bin" 2 2 0 LZ4W')
    ntr = (len(kit.tiles) + TROZO - 1) // TROZO
    bin_(f"{n}_blq", palabras(lista)); res.append(f'BIN {n}_blq "largo/{n}_blq.bin" 2 2 0 NONE')
    bin_(f"{n}_mapa", palabras(mapa)); res.append(f'BIN {n}_mapa "largo/{n}_mapa.bin" 2 2 0 LZ4W')
    c = s.col
    col = c[0::2, 0::2] | c[0::2, 1::2] << 1 | c[1::2, 0::2] << 2 | c[1::2, 1::2] << 3
    bin_(f"{n}_col", col.astype(np.uint8).tobytes()); res.append(f'BIN {n}_col "largo/{n}_col.bin" 2 2 0 LZ4W')
    # fondo
    anim = getattr(s, "anim", [])
    if traz: cb, fb, antes_b = trazado(lj[0], lj[1], pals, s.fondo_max - sum(c.shape[1] * c.shape[2] // 64 for c, _ in anim), fija=getattr(s, "fija_fondo", None))
    else:
        fb = Banco(pals)
        cb = celdas(lj[0], lj[1], fb); db, antes_b = fb.reduce(FONDO_MAX); cb = aplica(cb, db)
    cb = np.tile(cb, (1, 64 // cb.shape[1]))
    for cuadros, lugares in anim:
        base = len(fb.tiles); nc, ah, aw = cuadros.shape[:3]
        q, pt = animado(cuadros, pals)
        fichas.append(f"{{0, {base}, {ah * aw // 64}, {nc}, {s.anim_cada}, {len(pasos)}}}")
        for c in range(nc):
            for y in range(0, ah, 8):
                for x in range(0, aw, 8):
                    tt = q[c, y:y + 8, x:x + 8]
                    if c == 0: fb.tiles.append(tt)
                    pasos += ((tt[:, 0::2] << 4) | tt[:, 1::2]).astype(np.uint8).tobytes()
        for f, c in lugares:
            for y in range(ah // 8):
                for x in range(aw // 8): cb[f + y, c + x] = (base + y * (aw // 8) + x) | int(pt[y, x]) << 13
    if anim or anim_kit: bin_(f"{n}_fondo_a", pasos); res.append(f'BIN {n}_fondo_a "largo/{n}_fondo_a.bin" 2 2 0 NONE')
    bin_(f"{n}_fondo_t", fb.datos()); bin_(f"{n}_fondo_m", palabras(cb))
    res += [f'BIN {n}_fondo_t "largo/{n}_fondo_t.bin" 2 2 0 NONE', f'BIN {n}_fondo_m "largo/{n}_fondo_m.bin" 2 2 0 NONE']
    # hitos: con lo que tienen detrás ya puesto; donde no tapan nada queda el kit
    vista, va = pinta(cel, kit)
    hs = []
    for k, (im, al, bx, by, bw, bh) in enumerate(s.hitos):
        q = np.s_[by * 16:(by + bh) * 16, bx * 16:(bx + bw) * 16]
        a = al[..., None]
        comp = im * a + s.img[q] * (1 - a); ca = np.maximum(al, s.al[q])
        toca = al.reshape(bh * 2, 8, bw * 2, 8).max((1, 3)) > 0.5
        ca = ca * np.kron(toca, np.ones((8, 8)))
        if traz: ch, hb, antes_h = trazado(comp, ca, pals, HITO_MAX)
        else:
            hb = Banco(pals); ch = celdas(comp, ca, hb); dh, antes_h = hb.reduce(HITO_MAX); ch = aplica(ch, dh)
        hv, ha = pinta(ch, hb)
        if sombra is not None:
            ch = ch | np.where((ch != 0) & ~sombra[by * 2:(by + bh) * 2, bx * 2:(bx + bw) * 2], 0x8000, 0)
        m = np.kron(ch & 0x7FF, np.ones((8, 8))) > 0
        vista[q] = np.where(m[..., None], hv, vista[q]); va[q] = np.where(m, ha, va[q])
        bin_(f"{n}_h{k}_t", hb.datos()); bin_(f"{n}_h{k}_c", palabras(ch))
        res += [f'BIN {n}_h{k}_t "largo/{n}_h{k}_t.bin" 2 2 0 NONE', f'BIN {n}_h{k}_c "largo/{n}_h{k}_c.bin" 2 2 0 NONE']
        hs.append(f"    {{ {bx}, {by}, {bw}, {bh}, {len(hb.tiles)}, (const u32 *){n}_h{k}_t, (const u16 *){n}_h{k}_c }},")
        dice.append(f"  hito {k}: {len(hb.tiles)} tiles (salían {antes_h})")
        for (_, _, ox, oy, ow, oh) in s.hitos[:k]:     # comparten el lugar: nunca los dos cerca a la vez
            libre = max(bx - (ox + ow), ox - (bx + bw)) - 21 >= CARGA + SUELTA or \
                    max(by - (oy + oh), oy - (by + bh)) - 15 >= CARGA + SUELTA
            if not libre: raise RuntimeError(f"{s.nombre}: los hitos {k} y otro están muy cerca para compartir el lugar")
    # vista
    H, W = va.shape
    bv, _ = pinta(cb, fb)
    bv = np.tile(bv, (H // 256 + 1, W // 512 + 1, 1))[:H, :W]
    out = np.where(va[..., None] > 0, vista, bv)
    Image.fromarray(conv.png(out)).save(os.path.join(ROOT, "docs", "img", f"largo_{s.nombre.lower()}.png"))
    # dónde se ve el plano A: con la vista, sirve para comprobar las capturas de la ROM (tests/largo.py)
    os.makedirs(os.path.join(ROOT, "tests", "datos"), exist_ok=True)
    Image.fromarray(((va > 0) & ~np.kron(vivos, np.ones((8, 8), bool))).astype(np.uint8) * 255).convert("1").save(
        os.path.join(ROOT, "tests", "datos", f"largo_{s.nombre.lower()}_a.png"))
    if sombra is not None:
        Image.fromarray(np.kron(sombra, np.ones((8, 8), np.uint8)).astype(np.uint8) * 255).convert("1").save(
            os.path.join(ROOT, "tests", "datos", f"largo_{s.nombre.lower()}_s.png"))
    # fichas
    for pi, nom in ((0, "pal0"), (1, "pal1")):
        v = [0] + [vdp(x) for x in pals[pi]]; v += [0] * (16 - len(v))
        gen.append(f"static const u16 {n}_{nom}[16] = {{{', '.join(f'0x{x:03X}' for x in v)}}};")
    bandas = getattr(s, "bandas", [(0, 256, 112, 0)])
    if fichas: gen.append(f"static const FondoAnim {n}_anims[] = {{{', '.join(fichas)}}};")
    gen += [f"static const FondoBanda {n}_bandas[] = {{{', '.join('{%d, %d, %d, %d}' % b for b in bandas)}}};",
            f"static const Fondo {n}_fondo = {{ .nombre = \"{s.nombre}\", .b_tiles = {n}_fondo_t, .nb = {len(fb.tiles)}, "
            f".b_mapa = {n}_fondo_m, .pal_b = {n}_pal1, .pal_a = {n}_pal0, .bandas = {n}_bandas, .n_bandas = {len(bandas)}"
                + (f", .anims = {n}_anims, .n_anims = {len(fichas)}, .anim = {n}_fondo_a" if fichas else "") + " };",
            f"static const u8 *const {n}_kit[] = {{ {', '.join(f'{n}_kit{k}' for k in range(ntr))} }};",
            f"static const HitoLargo {n}_hitos[] = {{"] + hs + ["};", ""]
    humo = getattr(s, "humo", None)
    if humo:
        gen[-1:] = [f"static const HumoZona {n}_humo_z[] = {{{', '.join('{%d, %d}' % z for z in humo['zonas'])}}};",
                    f"static const s16 {n}_humo_b[][2] = {{{', '.join('{%d, %d}' % b for b in humo['bocas'])}}};",
                    f"static const HumoSala {n}_humo = {{ {n}_humo_z, {n}_humo_b, {len(humo['bocas'])}, {humo['y0']}, {humo['y1']}, {humo.get('alta', 0)} }};", ""]
    claros = getattr(s, "claros", ())
    if claros: gen.append(f"static const s16 {n}_claros[][2] = {{{', '.join('{%d, %d}' % c for c in claros)}}};")
    tabla.append(f"    {{ {PAGINA + i // POR_PAGINA}, {n}_kit, {len(kit.tiles)}, (const u16 *){n}_blq, {n}_mapa, {n}_col, {s.bw}, {s.bh}, "
                 f"{n}_hitos, {len(hs)}, &{n}_fondo, {f'&{n}_humo' if humo else 'NULL'}, {getattr(s, 'vfactor', 0)}, {f'{n}_claros, {len(claros)}' if claros else 'NULL, 0'} }},")
    dice.append(f"{s.nombre}: {s.bw}x{s.bh} bloques, kit {len(kit.tiles)} tiles (salían {antes}), {len(lista)} bloques, "
          f"fondo {len(fb.tiles)} (salían {antes_b})")
    # lógica
    pu = ", ".join("{ LADO_%s, CERR_%s, %s, 0, 1, 255, %d, %d, %d, %d }"
                   % (p["lado"].upper(), p.get("cerrojo", "libre").upper(), p.get("destino", f"SALA_L{2 - i}"), p["r0"], p["r1"], p["c0"], p["c1"]) for p in s.puertas)
    if hasattr(s, "como"): pu = como(s.como, s.puertas)
    for p in getattr(s, "extra", []): pu += ", { LADO_%s, CERR_%s, %s, %d, %d, 255, %d, %d, %d, %d }" % p     # los atajos nuevos no están en el editor
    cosas = getattr(s, "cosas", [])
    cab = [f"static const Puerta {n}_puertas[] = {{ {pu} }};"]
    if cosas: cab.append(f"static const Cosa {n}_cosas[] = {{ {', '.join('{ %s, %d, %d, %d }' % c for c in cosas)} }};")
    inc.append(("#define LARGO_SALAS_TABLA \\\n" if i == 0 else "") +
               f"    [SALA_L{i + 1}] = {{ .w = {s.bw * 2}, .h = {s.bh * 2}, .toma_y = -1, .inicio_x = {s.inicio[0]}, "
               f".inicio_y = {s.inicio[1]}, " + (".ram_x0 = %d, .ram_y0 = %d, .ram_x1 = %d, .ram_y1 = %d, " % s.rampa if hasattr(s, "rampa") else "") + f".puertas = {n}_puertas, .n_puertas = {len(s.puertas) + len(getattr(s, 'extra', []))}" +
               (f", .cosas = {n}_cosas, .n_cosas = {len(cosas)}" if cosas else "") + " }," +
               (" \\" if i + 1 < ntot else ""))
    return res, gen, cab, inc, tabla, dice


def main():
    os.makedirs(RES, exist_ok=True)
    gen = [f"/* {AVISO} Fichas gráficas de las salas largas (inc/largo.h). */", "#pragma once", '#include "largo.h"', ""]
    inc, filas, tabla = [f"/* {AVISO} La incluye src/core/salas.c. */"], [], []
    todas = S.todas() + [bodega.sala(), ventas.sala(), atrio_sala.sala(), electronica.sala(), patio.sala(), ferreteria.sala(), escalera.sala(), pasillo.sala(), juguetes.sala(), antesala.sala(), rampa.sala(), estacionamiento.sala(), salida.sala(), oficina.sala(), cine.sala(), ducto_cine.sala()]
    with mp.Pool(min(len(todas), max(1, (os.cpu_count() or 2) - 1))) as p:
        partes = p.map(una, [(i, s, len(todas)) for i, s in enumerate(todas)], chunksize=1)
    paginas = [[f"# Salas largas, página {PAGINA + k} del cartucho. {AVISO}"] for k in range((len(todas) - 1) // POR_PAGINA + 1)]
    nombre = lambda k: "largo_res" + (str(PAGINA + k) if k else "")
    gen[-1:] = [f'#include "{nombre(k)}.h"' for k in range(len(paginas))] + [""]
    for i, (r, g, c, f, t, d) in enumerate(partes):
        paginas[i // POR_PAGINA] += r; gen += g; inc += c; filas += f; tabla += t
        print("\n".join(d))
    inc += filas
    gen += [f"static const SalaLarga salas_largas[{len(todas)}] = {{"] + tabla + ["};", "",
            "#define LARGO_LUGARES \\"]
    gen += [f"    [SALA_L{i + 1}] = {{ " + ", ".join('{ "%s", %d, %d }' % l for l in s.lugares) + " }," +
            (" \\" if i + 1 < len(todas) else "") for i, s in enumerate(todas)]
    gen.append("static const char *const largo_nombres[] = { " + ", ".join(f'"{s.nombre}"' for s in todas) + " };")
    for ruta, lineas in [(f"res/{nombre(k)}.res", r) for k, r in enumerate(paginas)] + [("inc/largo_gen.h", gen), ("src/core/largo_salas.inc", inc),
                         ("inc/core/largo_ids.h", [f"/* {AVISO} */", "#pragma once",
                                                   "#define LARGO_IDS " + ", ".join(f"SALA_L{i + 1}" for i in range(len(todas)))])]:
        with open(os.path.join(ROOT, ruta), "w") as f: f.write("\n".join(lineas) + "\n")
    t = sum(os.path.getsize(os.path.join(RES, f)) for f in os.listdir(RES))
    print(f"res/largo: {t} bytes sin comprimir")


if __name__ == "__main__":
    main()
