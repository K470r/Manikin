"""Nivel 1: la forma de cada sala (cuadrícula de tiles de 8 px), sus puertas y lo que hay en ella.

Cada sala es una cuadrícula de caracteres; la colisión sale de ella tal cual y el plano A se traza con los mismos
bloques (tools/nivel1/arte.py), así lo que se ve y lo que se pisa coinciden.

  '#' concreto (muros, techo)     '=' losa de piso (mármol arriba)   '-' plataforma delgada de metal
  'x' escombro o cajas            'v' mostrador o vitrina            'e' tramo de escalera eléctrica
  'c' auto (estacionamiento)      'b' butacas (cine)                 'd' lámina de ducto
  '.' vacío

Las salas 1 (bodega de recarga) y 6 (atrio) ya tenían su cuadrícula: aquí solo se les abren las puertas.

Cosas (spawns): (tipo, x, y, extra) en px de la sala, con y = los pies (o el centro para lo que flota).
Tipos: rastreador, terrestre, roedor, maniqui, vaina, soldado, chispa, barrida, celda, fragmento, pedestal,
mapa (directorio "Usted está aquí"), terminal, cable_pelado (x0..x1 en el piso), ventilador, vapor."""
import numpy as np
from mapa import SALAS, PW, PH, puertas

SOLIDOS = "#=-xvecbd"
ALTO_PUERTA = 10            # filas del hueco de una puerta de lado (80 px; SERA mide 56)


class Sala:
    def __init__(self, n):
        self.n = n
        self.nombre, self.ident, self.gx, self.gy, self.pw, self.ph = SALAS[n]
        self.W, self.H = self.pw * PW, self.ph * PH
        self.g = np.full((self.H, self.W), ".", "<U1")
        self.cosas = []
        self.pisos_puerta = {}      # índice de puerta -> fila del piso bajo el hueco (puertas de lado)
        self.cols_puerta = {}       # índice de puerta -> (c0, c1) del hueco (puertas de piso o techo)
        self.inicio = None
        self.oscura = False
        self.despues = None         # retoque después de abrir las puertas

    # ---- dibujo de la cuadrícula ----
    def f(self, r0, r1, c0, c1, ch):
        self.g[r0:r1 + 1, c0:c1 + 1] = ch

    def casco(self, techo=3, muro=2):
        """Muros a los lados, techo arriba y el piso de cada fila de pantalla (filas 25 a 27)."""
        self.f(0, self.H - 1, 0, muro - 1, "#"); self.f(0, self.H - 1, self.W - muro, self.W - 1, "#")
        self.f(0, techo - 1, 0, self.W - 1, "#")
        self.f(self.H - 3, self.H - 1, 0, self.W - 1, "=")

    def piso(self, k, c0=None, c1=None):
        r = PH * k + 25
        self.f(r, r + 2, 2 if c0 is None else c0, self.W - 3 if c1 is None else c1, "=")

    def cosa(self, tipo, x, y, extra=0):
        self.cosas.append((tipo, x, y, extra))

    # ---- puertas ----
    def puertas(self):
        return puertas()[self.n]

    def hueco(self, i, p):
        """Filas y columnas del hueco de la puerta i: (r0, r1, c0, c1)."""
        if p["lado"] in ("izq", "der"):
            piso = self.pisos_puerta.get(i, PH * p["sy"] + 25)
            c0, c1 = (0, 1) if p["lado"] == "izq" else (self.W - 2, self.W - 1)
            return piso - ALTO_PUERTA, piso - 1, c0, c1
        c0, c1 = self.cols_puerta.get(i, (PW * p["sx"] + 16, PW * p["sx"] + 23))
        if p["lado"] == "arr":
            r1 = 0
            while r1 + 1 < self.H and self.g[r1 + 1, c0] == "#": r1 += 1
            return 0, max(r1, 2), c0, c1
        r0 = self.H - 1
        while r0 - 1 > 0 and self.g[r0 - 1, c0] in "=#": r0 -= 1
        return min(r0, self.H - 3), self.H - 1, c0, c1

    def abrir_puertas(self):
        for i, p in enumerate(self.puertas()):
            r0, r1, c0, c1 = self.hueco(i, p)
            self.f(r0, r1, c0, c1, ".")
        if self.despues: self.despues()

    def colision(self):
        return np.isin(self.g, list(SOLIDOS)).astype(np.uint8)

    def ascii(self):
        return "\n".join("".join(r) for r in self.g)


# ------------------------------------------------------------------------------------------------------------------
def s1():
    """Bodega de recarga: la tienda donde SERA despierta (la cuadrícula de tools/salas/salas.py, 100x28). La puerta
    de la derecha es la persiana medio levantada al fondo; la rejilla cian del techo lleva al ducto."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "salas"))
    s = Sala(1)
    s.W, s.H = 100, 28
    s.g = np.full((28, 100), ".", "<U1")
    s.f(0, 27, 0, 1, "#"); s.f(0, 27, 93, 99, "#")
    s.f(25, 27, 0, 99, "=")
    s.f(22, 24, 29, 42, "v"); s.f(21, 24, 72, 80, "v")
    s.f(0, 2, 0, 99, "#")
    s.cols_puerta[1] = (54, 61)                     # rejilla del techo, sobre el pasillo
    s.inicio = (84, 200)
    s.despues = lambda: s.f(15, 24, 93, 99, ".")    # la persiana medio levantada
    s.cosa("pedestal", 84, 200)
    return s


def s2():
    """Ducto de ventilación (dos pantallas): se sube desde la rejilla de la bodega a un túnel largo entre dos láminas.
    A la izquierda, al fondo del ducto, el fragmento 1; a la derecha, la salida a la bodega trasera. El ventilador
    gigante empuja en el medio y los roedores corren por la lámina. El túnel mide 64 px: SERA cabe de pie."""
    s = Sala(2); s.casco()
    s.f(3, 10, 2, 77, "d"); s.f(19, 24, 2, 77, "d")      # lámina de arriba y de abajo: queda un túnel de 8 filas
    s.f(17, 18, 20, 23, "d"); s.f(17, 18, 44, 47, "d")    # costuras del ducto: escalones bajos para saltar
    s.pisos_puerta[1] = 19
    s.cols_puerta[0] = (54, 61)                           # la rejilla sobre el pasillo de la bodega
    s.f(19, 27, 54, 61, ".")
    s.cosa("fragmento", 40, 144, 1)
    s.cosa("ventilador", 280, 152)
    s.cosa("roedor", 100, 152); s.cosa("roedor", 270, 152); s.cosa("roedor", 560, 152)
    s.inicio = (420, 152)                       # en el túnel (el centro cae dentro de la lámina)
    return s


def s3():
    """Piso de ventas: dos pantallas de tienda por departamentos. Mostradores para subir a la repisa bajo la
    escotilla del panel de fusibles (a la bodega trasera, se abre con la Chispa); a la derecha, el techo roto bajo
    electrónica (por ahí se cae desde arriba, pero desde aquí no se alcanza). En el piso, la boca de la tubería de
    las calderas (solo la esfera)."""
    s = Sala(3); s.casco()
    s.f(22, 24, 8, 15, "v")                     # mostrador
    s.f(13, 13, 18, 25, "-")                    # repisa bajo la escotilla
    s.f(22, 24, 40, 45, "v")
    s.f(23, 24, 66, 73, "x")                    # escombro del techo roto
    s.cols_puerta[1] = (18, 25)
    s.cols_puerta[2] = (56, 63)
    s.cols_puerta[4] = (28, 31)                 # boca de tubería
    s.cosa("cable_pelado", 384, 200, 424)
    return s


def s4():
    """Bodega trasera: cajas de inventario y el directorio 'Usted está aquí' (el mapa)."""
    s = Sala(4); s.casco()
    s.cols_puerta[1] = (18, 25)
    s.f(18, 24, 4, 11, "x"); s.f(21, 24, 30, 35, "x"); s.f(12, 12, 28, 35, "-")
    s.cosa("mapa", 240, 200)
    s.cosa("roedor", 64, 144); s.cosa("roedor", 260, 168)
    return s


def s5():
    """Electrónica: el muro de televisores y la vitrina de la Chispa. El piso se hundió en medio: es el atajo de
    vuelta al piso de ventas."""
    s = Sala(5); s.casco()
    s.f(22, 24, 3, 9, "v")                      # vitrina de la Chispa
    s.f(14, 14, 26, 33, "-")
    s.cosa("chispa", 48, 176)
    s.cosa("cable_pelado", 216, 200, 248)
    s.cosa("rastreador", 160, 120, 1)           # entra al tomar la Chispa (extra 1 = alarma)
    s.inicio = (272, 200)                       # el inicio por defecto (el centro) cae justo en el hueco del piso
    return s


def s6():
    """Atrio colapsado (tools/realista/sala_atrio.py): se le abren las puertas en cada piso."""
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "realista"))
    import sala_atrio as A
    s = Sala(6)
    s.g = A.MAPA.copy()
    s.W, s.H = s.g.shape[1], s.g.shape[0]
    # puertas: 0 izq planta baja (56), 1 izq primer piso (32), 2 izq arriba (12), 3 techo, 4 der arriba (12),
    # 5 der primer piso (32), 6 der planta baja (56), 7 piso del sótano (a la rampa)
    s.pisos_puerta.update({0: 56, 1: 32, 2: 12, 4: 12, 5: 32, 6: 56})
    s.cols_puerta[3] = (18, 29)
    s.cols_puerta[7] = (12, 19)
    s.inicio = A.INICIO
    s.cosa("rastreador", 192, 300); s.cosa("rastreador", 120, 480)
    s.cosa("roedor", 160, 168); s.cosa("roedor", 176, 168)
    return s


def s7():
    """Joyería (tres pantallas): se sube del atrio por la izquierda a una galería larga de vitrinas blindadas. Por el
    piso se corre de punta a punta; arriba, un entrepiso de exhibidores con huecos para saltar. La celda de batería
    está en la caja fuerte del fondo, a la derecha, sobre el último exhibidor."""
    s = Sala(7); s.casco()
    s.cols_puerta[0] = (18, 29)
    for c in (36, 58, 80):                                 # vitrinas sueltas en la galería
        s.f(22, 24, c, c + 5, "v")
    s.f(16, 16, 34, 47, "-"); s.f(16, 16, 54, 67, "-"); s.f(16, 16, 74, 87, "-")   # entrepiso con huecos
    s.f(10, 10, 92, 101, "-")                              # repisa de la caja fuerte
    s.f(19, 24, 104, 117, "x")                             # mostrador de la caja fuerte
    s.f(3, 9, 102, 103, "#")                               # marco de la caja fuerte
    s.cosa("celda", 784, 72, 1)
    s.cosa("roedor", 300, 200); s.cosa("roedor", 620, 200)
    s.cosa("maniqui", 520, 200); s.cosa("vaina", 700, 80)
    return s


def s8():
    """Juguetes y deportes: tobogán de juegos y canastas. Al fondo (izquierda) la persiana que sube y baja."""
    s = Sala(8); s.casco()
    s.f(17, 17, 46, 55, "-"); s.f(11, 11, 60, 66, "-")            # tobogán: dos plataformas
    s.f(21, 24, 56, 59, "x")
    s.f(22, 24, 20, 27, "v")
    s.cosa("maniqui", 200, 200); s.cosa("maniqui", 440, 200)
    return s


def s9():
    """Antesala: probadores con espejos rotos, el pedestal y la puerta del jefe con luces rojas."""
    s = Sala(9); s.casco()
    s.cosa("pedestal", 160, 200)
    return s


def s10():
    """Vitrina principal: la arena del jefe, dos pisos de vitrina."""
    s = Sala(10); s.casco()
    s.f(39, 39, 4, 9, "-"); s.f(39, 39, 30, 35, "-")
    s.cosa("jefe", 160, 424)
    return s


def s11():
    """Patio de comidas: dos pisos. Arriba, el piso con un hueco al patio; abajo, la fuente seca y los locales."""
    s = Sala(11); s.casco()
    s.piso(0, 2, 13); s.piso(0, 26, 37)
    s.f(39, 39, 4, 9, "-"); s.f(39, 39, 30, 35, "-")              # mesas altas / letreros caídos
    s.f(49, 52, 16, 23, "x")                                      # fuente seca
    s.cosa("rastreador", 160, 300, 2)                             # llama oleadas
    s.cosa("maniqui", 64, 424); s.cosa("maniqui", 260, 424)
    s.cosa("cable_pelado", 40, 424, 88)
    return s


def s12():
    """Ferretería: estantes volcados (cajas para saltar) y la sierra de banco; la Barrida en la mesa del fondo."""
    s = Sala(12); s.casco()
    s.f(20, 24, 14, 19, "x"); s.f(16, 16, 24, 31, "-"); s.f(22, 24, 36, 43, "x")
    s.f(18, 24, 52, 53, "x"); s.f(22, 24, 62, 69, "v")
    s.cosa("barrida", 528, 176)
    s.cosa("roedor", 136, 160); s.cosa("roedor", 216, 128); s.cosa("roedor", 320, 176)
    s.cosa("maniqui", 380, 200)
    s.cosa("cable_pelado", 456, 200, 480)
    return s


def s13():
    """Oficina de seguridad: consola con la terminal y el pedestal."""
    s = Sala(13); s.casco()
    s.f(22, 24, 24, 33, "v")
    s.cosa("pedestal", 64, 200); s.cosa("terminal", 232, 176)
    return s


def s14():
    """Sala de cámaras: muro de monitores; el fragmento 2."""
    s = Sala(14); s.casco()
    s.f(22, 24, 12, 27, "v")
    s.cosa("fragmento", 160, 160, 2)
    return s


def s15():
    """Pasillo de vitrinas: tres pantallas de vitrinas rotas, vainas en las paredes."""
    s = Sala(15); s.casco()
    for c in (22, 54, 86):
        s.f(22, 24, c, c + 5, "v")
    for c in (34, 70, 100):
        s.f(14, 14, c, c + 6, "-")
    s.cosa("vaina", 260, 120); s.cosa("vaina", 540, 120); s.cosa("vaina", 820, 120)
    s.cosa("maniqui", 360, 200); s.cosa("maniqui", 640, 200)
    return s


def s16():
    """Escalera de emergencia: cuatro pantallas de alto. Descansos llenos en las filas de las puertas (25, 53, 81,
    109) con un hueco para bajar, y entre ellos tramos de escalera alternados (cada 9 o 10 filas) para subir."""
    s = Sala(16); s.casco()
    for k in range(4):
        s.piso(k)
    # huecos para bajar: arriba a la izquierda, en el descanso de la ferretería al medio, abajo a la izquierda
    s.f(25, 27, 2, 11, "."); s.f(53, 55, 16, 23, "."); s.f(81, 83, 2, 11, ".")
    for r, c0, c1 in ((34, 4, 11), (43, 18, 25), (62, 16, 23), (71, 4, 11), (90, 2, 9), (99, 14, 21)):
        s.f(r, r, c0, c1, "-")
    s.cosa("vaina", 296, 600); s.cosa("roedor", 96, 416); s.cosa("roedor", 200, 640)
    return s


def s17():
    """Azotea (dos pantallas): la ciudad ardiendo y la nave al fondo. Equipos de aire acondicionado y el tanque de agua
    entre tramos abiertos de techo."""
    s = Sala(17); s.casco(techo=0)
    s.f(21, 24, 18, 25, "x")                               # equipo de aire
    s.f(19, 24, 46, 53, "x"); s.f(13, 13, 44, 55, "-")     # tanque de agua y su pasarela
    s.f(21, 24, 66, 71, "x")
    s.cosa("rastreador", 360, 96); s.cosa("vaina", 560, 80)
    return s


def s18():
    """Cine: butacas en gradas que bajan hacia la pantalla (derecha); el ducto detrás de la pantalla."""
    s = Sala(18); s.casco()
    s.piso(0, 2, 14)
    for i, c in enumerate(range(2, 30, 4)):         # gradas
        r = 33 + i * 3
        s.f(r, 52, c, c + 3, "b")
    s.cosa("maniqui", 120, 360); s.cosa("rastreador", 200, 200)
    return s


def s19():
    """Ducto del cine: ductos estrechos con ventiladores."""
    s = Sala(19); s.casco()
    s.f(3, 12, 2, 37, "d"); s.f(13, 14, 10, 37, "d")
    s.cosa("ventilador", 200, 200); s.cosa("roedor", 120, 200); s.cosa("roedor", 260, 200)
    return s


def s20():
    """Entrada principal: puertas giratorias de vidrio; se ve la calle por el vidrio."""
    s = Sala(20); s.casco()
    s.f(22, 24, 14, 21, "v")
    return s


def s21():
    """Rampa al sótano: se cae desde el atrio (escotilla) a una rampa que baja a la derecha; la persiana
    eléctrica del estacionamiento al fondo."""
    s = Sala(21); s.casco()
    s.cols_puerta[0] = (12, 19)
    for i, c in enumerate(range(2, 38, 6)):
        s.f(19 + i, 24, c, c + 5, "=")
    s.f(13, 13, 22, 27, "-")                    # repisa para volver a subir a la escotilla
    s.pisos_puerta[2] = 19
    s.cosa("rastreador", 200, 120)
    return s


def s22():
    """Estacionamiento (cuatro pantallas, a oscuras): autos a la entrada para cubrirse, luego un tramo libre largo
    para el overclock con la escotilla del montacargas en el piso, y otro grupo de autos antes de la barrera de la
    salida. Vigas colgadas del techo y columnas."""
    s = Sala(22); s.casco(); s.oscura = True
    for c in (12, 26, 108, 120):
        s.f(21, 24, c, c + 7, "c")
    for c in (40, 80, 140):                                # vigas
        s.f(3, 6, c, c + 1, "#")
    s.f(15, 15, 104, 127, "-")                             # pasarela de servicio sobre los autos
    s.cols_puerta[2] = (56, 63)
    s.cosa("soldado", 300, 200); s.cosa("soldado", 760, 200); s.cosa("soldado", 1100, 200)
    s.cosa("rastreador", 560, 120); s.cosa("terrestre", 920, 200)
    return s


def s23():
    """Salida (dos pantallas): la barrera del estacionamiento y la rampa que sube a la calle (fin del nivel 1)."""
    s = Sala(23); s.casco()
    for i, c in enumerate(range(30, 60, 5)):               # la rampa sube en escalones de una fila
        s.f(24 - i, 24, c, c + 4, "=")
    s.f(19, 24, 60, 77, "=")
    s.f(22, 24, 12, 13, "x"); s.f(18, 18, 14, 27, "-")    # la barrera levantada: poste y brazo
    s.cosa("salida", 580, 152)
    s.cosa("soldado", 200, 200)
    return s


def s24():
    """Calderas (cuatro pantallas): se cae por la tubería desde el piso de ventas (solo la esfera). Al fondo, a la
    izquierda, la celda de batería sobre la caldera más alta; a la derecha, la rejilla hacia la rampa. Calderas con
    vapor y tuberías para subir entre ellas."""
    s = Sala(24); s.casco()
    s.cols_puerta[0] = (108, 111)
    for c0, c1, r in ((8, 15, 13), (30, 37, 17), (56, 63, 13), (130, 137, 17)):  # calderas
        s.f(r, 24, c0, c1, "x")
    s.f(9, 9, 18, 27, "-"); s.f(15, 15, 20, 26, "-"); s.f(11, 11, 42, 51, "-"); s.f(15, 15, 86, 97, "-")   # tuberías
    s.f(18, 24, 100, 103, "x")                             # válvula bajo la tubería de entrada
    s.cosa("celda", 96, 96, 2)
    s.cosa("vapor", 200, 200); s.cosa("vapor", 600, 200); s.cosa("vapor", 960, 200)
    s.cosa("roedor", 360, 200); s.cosa("roedor", 760, 200); s.cosa("roedor", 1180, 200)
    return s


def s25():
    """Montacargas: la jaula de carga."""
    s = Sala(25); s.casco()
    return s


def todas():
    import mundo
    if mundo.activo():
        from mapa import puertas as _pu
        return mundo.salas_de(mundo.cargar(), _pu())
    return todas_py()


def todas_py():
    """Las salas como estaban definidas en Python (antes del editor de mundos)."""
    out = {}
    for n in sorted(SALAS):
        s = globals()[f"s{n}"]()
        s.abrir_puertas()
        out[n] = s
    return out


if __name__ == "__main__":
    import sys
    ss = todas()
    for n in (sys.argv[1:] or ss):
        s = ss[int(n)]
        print(f"== {n} {s.nombre} {s.W}x{s.H}")
        print(s.ascii())
