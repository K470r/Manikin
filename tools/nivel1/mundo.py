"""El mundo armado con el editor de mundos (tools/editor/): data/mundo/zona1.json.

Ese archivo es la fuente de las salas del nivel 1 desde el 22 dic. Lo escribe el editor (o
tools/editor/desde_python.py, que lo sacó una vez de mapa.py y salas.py) y lo leen mapa.py y salas.py, así que
exportar.py, render_todo.py y la pausa siguen igual.

Formato (todo en tiles de 8 px salvo las cosas, que van en píxeles de la sala):
  salas: [{n, nombre, ident, x, y, w, h (en pantallas), tema, oscura, inicio [x, y] o null,
           filas: [cadenas de W caracteres, una por fila de tiles], cosas: [{tipo, x, y, extra}]}]
  conexiones: [{a, b, cerrojo, celda [x, y] (pantalla del mapa de la sala a), hueco_a, hueco_b [r0, r1, c0, c1]}]
  afuera: [{sala, celda [x, y], lado, a}]
Con la variable MANIKIN_SALAS_PY=1 se usan las definiciones viejas en Python (para comparar)."""
import json, os
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
RUTA = os.path.join(ROOT, "data", "mundo", "zona1.json")
SOLIDOS = "#=-xvecbd"


def activo():
    return os.path.exists(RUTA) and not os.environ.get("MANIKIN_SALAS_PY")


def cargar(ruta=RUTA):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def tablas(m):
    """SALAS, CONEXIONES y AFUERA con la forma de mapa.py."""
    salas = {s["n"]: (s["nombre"], s["ident"], s["x"], s["y"], s["w"], s["h"]) for s in m["salas"]}
    con = [(c["a"], c["b"], c["cerrojo"], tuple(c["celda"])) for c in m["conexiones"]]
    afuera = [(a["sala"], tuple(a["celda"]), a["lado"], a["a"]) for a in m.get("afuera", [])]
    return salas, con, afuera


def huecos(m):
    """Por sala, el hueco de cada puerta en el orden de mapa.puertas() (conexiones en orden, primero a, luego b)."""
    h = {s["n"]: [] for s in m["salas"]}
    for c in m["conexiones"]:
        h[c["a"]].append(tuple(c["hueco_a"]))
        h[c["b"]].append(tuple(c["hueco_b"]))
    return h


class SalaJ:
    """Una sala leída del JSON, con la misma cara que salas.Sala (g, cosas, puertas, hueco, colision...)."""

    def __init__(self, d, puertas, huecos_sala):
        self.n = d["n"]; self.nombre = d["nombre"]; self.ident = d["ident"]
        self.gx, self.gy, self.pw, self.ph = d["x"], d["y"], d["w"], d["h"]
        self.g = np.array([list(f) for f in d["filas"]], dtype="<U1")
        self.H, self.W = self.g.shape
        self.cosas = [(c["tipo"], int(c["x"]), int(c["y"]), int(c.get("extra", 0))) for c in d["cosas"]]
        self.inicio = tuple(d["inicio"]) if d.get("inicio") else None
        self.oscura = bool(d.get("oscura"))
        self.tema = int(d.get("tema", self.n))
        self._puertas = puertas
        self._huecos = huecos_sala

    def puertas(self):
        return self._puertas

    def hueco(self, i, p):
        return self._huecos[i]

    def abrir_puertas(self):
        pass                       # el JSON ya trae los huecos abiertos

    def colision(self):
        return np.isin(self.g, list(SOLIDOS)).astype(np.uint8)

    def ascii(self):
        return "\n".join("".join(r) for r in self.g)


def salas_de(m, puertas):
    hu = huecos(m)
    return {d["n"]: SalaJ(d, puertas[d["n"]], hu[d["n"]]) for d in m["salas"]}


def escribir(m):
    """JSON legible: una fila de tiles por línea, para que los cambios se vean bien en git."""
    import re
    txt = json.dumps(m, ensure_ascii=False, indent=1)
    # listas cortas de números en una sola línea
    txt = re.sub(r"\[\s*(-?\d+),\s*(-?\d+)\s*\]", r"[\1, \2]", txt)
    txt = re.sub(r"\[\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\]", r"[\1, \2, \3, \4]", txt)
    txt = re.sub(r'\{\s*"tipo": ("[^"]+"),\s*"x": (-?\d+),\s*"y": (-?\d+),\s*"extra": (-?\d+)\s*\}',
                 r'{"tipo": \1, "x": \2, "y": \3, "extra": \4}', txt)
    return txt + "\n"
