"""Nivel 1 (zona 1, centro comercial): el plano de las 25 salas, sus puertas y sus cerrojos.

Sale del diagrama aprobado (docs/zonas/centro_comercial.md, docs/img/diagrama_comercial.png): cada sala ocupa
celdas de una cuadrícula de pantallas de 320x224 (40x28 tiles). Las puertas se ponen donde dos salas se tocan.

  puerta de lado (izquierda/derecha): hueco de las filas 15 a 24 de esa fila de pantalla (80 px, SERA mide 56)
  puerta de piso o techo: hueco de las columnas 16 a 23 de esa columna de pantalla (64 px)

Cerrojos (lo que pide la puerta): libre, chispa (panel de fusibles: se abre a disparos con la Chispa), barrida
(persiana a media altura: solo se pasa deslizándose), desacople (rejilla: solo pasa la cabeza dron), doble (sin
cerrojo, solo alto), luz (cerrada hasta vencer al jefe), jefe (puerta roja de la vitrina), esfera (túnel bajo),
guardia, cable, overclock (de otras zonas), terminal (persiana que abre la terminal de la oficina) y una_via
(se abre solo desde un lado)."""

PW, PH = 40, 28          # una pantalla en tiles

# n: (nombre, identificador C, x, y, ancho, alto) en pantallas; y = 0 es la azotea.
# Dec 18: Edwin pidió tramos largos entre entrada y salida; se alargaron el ducto (2), la joyería (3), la azotea (2),
# el estacionamiento (4), la salida (2) y las calderas (4): el plano pasa de 42 a 50 pantallas.
SALAS = {
    1: ("Bodega de recarga", "BODEGA", 0, 3, 2, 1),
    2: ("Ducto de ventilación", "DUCTO", 0, 2, 2, 1),
    3: ("Piso de ventas", "VENTAS", 2, 3, 2, 1),
    4: ("Bodega trasera", "TRASERA", 2, 2, 1, 1),
    5: ("Electrónica", "ELECTRONICA", 3, 2, 1, 1),
    6: ("Atrio colapsado", "ATRIO", 4, 1, 1, 3),
    7: ("Joyería", "JOYERIA", 4, 0, 3, 1),
    8: ("Juguetes y deportes", "JUGUETES", 2, 1, 2, 1),
    9: ("Antesala", "ANTESALA", 1, 1, 1, 1),
    10: ("Vitrina principal", "VITRINA", 0, 0, 1, 2),
    11: ("Patio de comidas", "PATIO", 5, 1, 1, 2),
    12: ("Ferretería", "FERRETERIA", 6, 1, 2, 1),
    13: ("Oficina de seguridad", "OFICINA", 6, 2, 1, 1),
    14: ("Sala de cámaras", "CAMARAS", 7, 2, 1, 1),
    15: ("Pasillo de vitrinas", "PASILLO", 5, 3, 3, 1),
    16: ("Escalera de emergencia", "ESCALERA", 8, 0, 1, 4),
    17: ("Azotea", "AZOTEA", 9, 0, 2, 1),
    18: ("Cine", "CINE", 9, 1, 1, 2),
    19: ("Ducto del cine", "DUCTO_CINE", 10, 2, 1, 1),
    20: ("Entrada principal", "ENTRADA", 9, 3, 1, 1),
    21: ("Rampa al sótano", "RAMPA", 4, 4, 1, 1),
    22: ("Estacionamiento", "ESTACIONAMIENTO", 5, 4, 4, 1),
    23: ("Salida", "SALIDA", 9, 4, 2, 1),
    24: ("Calderas", "CALDERAS", 0, 4, 4, 1),
    25: ("Montacargas", "MONTACARGAS", 6, 5, 1, 1),
}

# (sala a, sala b, cerrojo, celda): celda = (x, y) de la pantalla de 'a' que toca a 'b'. Una vía: de a hacia b.
CONEXIONES = [
    (1, 3, "libre", (1, 3)),
    (1, 2, "desacople", (1, 3)),
    (2, 4, "desacople", (1, 2)),
    (3, 4, "chispa", (2, 3)),
    (5, 3, "una_via", (3, 2)),          # el techo roto de electrónica deja caer al piso de ventas
    (3, 6, "libre", (3, 3)),
    (3, 24, "esfera", (2, 3)),
    (5, 6, "libre", (3, 2)),
    (8, 6, "libre", (3, 1)),
    (6, 7, "doble", (4, 1)),
    (6, 11, "libre", (4, 1)),
    (6, 11, "libre", (4, 2)),
    (6, 15, "libre", (4, 3)),
    (6, 21, "luz", (4, 3)),
    (9, 8, "barrida", (1, 1)),
    (10, 9, "jefe", (0, 1)),
    (11, 12, "libre", (5, 1)),
    (11, 13, "luz", (5, 2)),
    (12, 16, "una_via", (7, 1)),        # la puerta de la ferretería a la escalera solo se abre desde la ferretería
    (13, 14, "guardia", (6, 2)),
    (15, 16, "libre", (7, 3)),
    (17, 16, "una_via", (9, 0)),        # la azotea abre a la escalera solo desde afuera
    (16, 18, "luz", (8, 1)),
    (16, 18, "luz", (8, 2)),
    (16, 20, "libre", (8, 3)),
    (18, 19, "barrida", (9, 2)),
    (21, 22, "terminal", (4, 4)),     # persiana eléctrica: la abre la terminal de la oficina (13)
    (24, 21, "una_via", (3, 4)),        # la rejilla de las calderas se abre hacia la rampa
    (22, 23, "libre", (8, 4)),
    (22, 25, "cable", (6, 4)),
]

# salidas fuera de la zona (sala, celda, lado, a dónde): por ahora son paredes con su puerta cerrada
AFUERA = [
    (17, (10, 0), "der", "Azoteas de la ciudad"),
    (19, (10, 2), "der", "Ciudad (por el ducto)"),
    (20, (9, 3), "der", "Ciudad (se abre desde allá)"),
    (23, (10, 4), "der", "Ciudad (camino principal)"),
]

LADO_OPUESTO = {"izq": "der", "der": "izq", "arr": "aba", "aba": "arr"}


def celdas(n):
    _, _, x, y, w, h = SALAS[n]
    return {(x + i, y + j) for i in range(w) for j in range(h)}


def puertas():
    """Lista de puertas por sala: n -> [dict(lado, sx, sy (pantalla dentro de la sala), destino, cerrojo, entra)]
    'entra' dice si se puede pasar desde esta sala (las de una vía solo desde 'a'). Cada puerta sabe el índice de
    su pareja en la sala de destino."""
    pu = {n: [] for n in SALAS}
    for a, b, cerr, (cx, cy) in CONEXIONES:
        ca, cb = celdas(a), celdas(b)
        assert (cx, cy) in ca, (a, b)
        lado = None
        for d, (dx, dy) in {"izq": (-1, 0), "der": (1, 0), "arr": (0, -1), "aba": (0, 1)}.items():
            if (cx + dx, cy + dy) in cb:
                lado, ob = d, (cx + dx, cy + dy)
        assert lado, (a, b, cx, cy)
        _, _, ax, ay, _, _ = SALAS[a]
        _, _, bx, by, _, _ = SALAS[b]
        ia, ib = len(pu[a]), len(pu[b])
        pu[a].append(dict(lado=lado, sx=cx - ax, sy=cy - ay, destino=b, cerrojo=cerr, pareja=ib,
                          entra=True))
        pu[b].append(dict(lado=LADO_OPUESTO[lado], sx=ob[0] - bx, sy=ob[1] - by, destino=a, cerrojo=cerr,
                          pareja=ia, entra=cerr != "una_via"))
    return pu


# Desde el 22 dic las salas salen del editor de mundos (data/mundo/zona1.json); lo de arriba queda como origen.
import mundo as _mundo
if _mundo.activo():
    _m = _mundo.cargar()
    SALAS, CONEXIONES, AFUERA = _mundo.tablas(_m)


if __name__ == "__main__":
    for n, l in puertas().items():
        print(n, SALAS[n][0], [(p["lado"], p["sx"], p["sy"], p["destino"], p["cerrojo"]) for p in l])
