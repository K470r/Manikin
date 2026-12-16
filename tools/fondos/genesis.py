"""Ayudas para preparar fondos con las reglas de la Genesis (todo en numpy).

- Colores: 3 bits por canal (niveles reales de la Genesis).
- Tiles de 8x8 a 4 bits; se quitan repetidos, también volteados en x o y.
- Un plano es una imagen de índices (0..15) + su paleta; se corta en tiles y mapa (como lo guarda la VRAM).
- La vista previa se dibuja desde esos tiles y mapas, con scroll por línea, así lo que se ve es lo que la consola
  puede mostrar.
"""
import numpy as np

L = [0x00, 0x24, 0x49, 0x6D, 0x92, 0xB6, 0xDB, 0xFF]


def g(r, gg, b):
    """Color de la Genesis a partir de niveles 0..7."""
    return (L[r], L[gg], L[b])


def vdp(c):
    """(r, g, b) de la Genesis -> palabra de CRAM 0000 BBB0 GGG0 RRR0."""
    r, gg, b = (L.index(v) for v in c)
    return (b << 9) | (gg << 5) | (r << 1)


def nivel(v):
    return int(np.argmin([abs(v - x) for x in L]))


def tinte(pal, f_rgb, suma=(0, 0, 0)):
    """Paleta derivada (bajo el agua, flash...): multiplica y suma por canal y vuelve a niveles de la Genesis."""
    out = []
    for c in pal:
        rgb = [min(255, max(0, c[k] * f_rgb[k] + suma[k])) for k in range(3)]
        out.append(tuple(L[nivel(v)] for v in rgb))
    return out


def tiles_de(img):
    """Imagen de índices (alto y ancho múltiplos de 8) -> arreglo (filas, cols, 8, 8)."""
    h, w = img.shape
    return img.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2)


class Tileset:
    """Tiles únicos (con volteo). Los primeros pueden quedar reservados para tiles animados."""

    def __init__(self):
        self.tiles = []
        self.idx = {}

    def reservar(self, n):
        base = len(self.tiles)
        for k in range(n):
            self.tiles.append(np.zeros((8, 8), np.uint8))
        return base

    def poner(self, i, t):
        self.tiles[i] = t.copy()

    def buscar(self, t):
        """Devuelve (índice, hflip, vflip); agrega el tile si es nuevo."""
        for hf in (0, 1):
            for vf in (0, 1):
                v = t
                if hf: v = v[:, ::-1]
                if vf: v = v[::-1, :]
                k = v.tobytes()
                if k in self.idx: return self.idx[k] + (hf, vf)
        self.idx[t.tobytes()] = (len(self.tiles),)
        self.tiles.append(t.copy())
        return (len(self.tiles) - 1, 0, 0)

    def bytes(self):
        out = bytearray()
        for t in self.tiles:
            for fila in t:
                for x in range(0, 8, 2):
                    out.append((int(fila[x]) << 4) | int(fila[x + 1]))
        return bytes(out)


def cortar(img, ts, pal=0, prio=0, fijos=None):
    """Corta un plano en tiles. fijos: dict (fila, col) -> índice de tile reservado (animado).
    Devuelve el mapa como arreglo de palabras de la Genesis (prio, paleta, volteo, índice)."""
    t = tiles_de(img)
    fh, fw = t.shape[:2]
    m = np.zeros((fh, fw), np.uint16)
    for y in range(fh):
        for x in range(fw):
            if fijos and (y, x) in fijos:
                i, hf, vf = fijos[(y, x)], 0, 0
            else:
                i, hf, vf = ts.buscar(t[y, x])
            m[y, x] = (prio << 15) | (pal << 13) | (vf << 12) | (hf << 11) | i
    return m


def plano_desde(ts, mapa):
    """Vuelve a armar la imagen de índices de un plano desde su tileset y su mapa (para la vista previa)."""
    fh, fw = mapa.shape
    out = np.zeros((fh * 8, fw * 8), np.uint8)
    for y in range(fh):
        for x in range(fw):
            v = int(mapa[y, x])
            t = ts.tiles[v & 0x7FF]
            if v & 0x800: t = t[:, ::-1]
            if v & 0x1000: t = t[::-1, :]
            out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = t
    return out


def a_rgb(img, pal):
    p = np.array(pal, np.uint8)
    return p[img]


def reducir(img, pal, presupuesto, fijos=()):
    """Si el plano tiene más tiles únicos que el presupuesto, cambia los tiles menos usados por el más parecido
    (diferencia de color) hasta que quepa. fijos: celdas (fila, col) que no se tocan (tiles animados).
    Devuelve (imagen nueva, tiles que se fusionaron)."""
    t = tiles_de(img)
    fh, fw = t.shape[:2]
    clave, uso, rep, celdas = {}, [], [], []
    for y in range(fh):
        for x in range(fw):
            if (y, x) in fijos: continue
            k = t[y, x].tobytes()
            if k not in clave:
                clave[k] = len(rep); rep.append(t[y, x].copy()); uso.append(0); celdas.append([])
            i = clave[k]; uso[i] += 1; celdas[i].append((y, x))
    n = len(rep)
    meta = presupuesto - len(set(fijos))
    if n <= meta: return img, 0
    p = np.array(pal, np.float64)
    rgb = np.stack([p[r].reshape(-1) for r in rep])                 # n x 192
    d = ((rgb[:, None, :] - rgb[None, :, :]) ** 2).sum(-1)
    np.fill_diagonal(d, np.inf)
    uso = np.array(uso, np.float64)
    vivo = np.ones(n, bool)
    destino = np.arange(n)
    fusiones = 0
    while vivo.sum() > meta:
        costo = d * uso[:, None]                                   # quitar el tile i cuesta su uso x diferencia
        costo[~vivo, :] = np.inf; costo[:, ~vivo] = np.inf
        i, j = np.unravel_index(np.argmin(costo), costo.shape)
        vivo[i] = False; destino[destino == i] = j; uso[j] += uso[i]
        fusiones += 1
    out = img.copy()
    for i in range(n):
        if destino[i] != i:
            for (y, x) in celdas[i]: out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = rep[destino[i]]
    return out, fusiones
