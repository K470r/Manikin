"""Las dos salas del prototipo de niveles largos, armadas con piezas del kit. Medidas en bloques de 16x16.

La colisión va en cuartos de bloque (8x8), como en el resto del juego. Los hitos no se dibujan en el plano A de la
sala: van aparte, con lo que tienen detrás ya incluido."""
import numpy as np
import piezas as P

B = 16


class Sala:
    def __init__(self, nombre, tema, bw, bh, kit):
        self.nombre, self.t, self.bw, self.bh, self.kit = nombre, tema, bw, bh, kit
        self.img = np.zeros((bh * B, bw * B, 3)); self.al = np.zeros((bh * B, bw * B))
        self.col = np.zeros((bh * 2, bw * 2), np.uint8)
        self.hitos, self.puertas, self.inicio, self.lugares = [], [], (40, 100), []

    def pon(self, pieza, x, y, vf=False, hf=False):
        """Pega una pieza en px (se recorta en los bordes)."""
        im, al = pieza
        if hf: im, al = im[:, ::-1], al[:, ::-1]
        if vf: im, al = im[::-1], al[::-1]
        h, w = al.shape; H, W = self.al.shape
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
        if x0 >= x1 or y0 >= y1: return
        im, al = im[y0 - y:y1 - y, x0 - x:x1 - x], al[y0 - y:y1 - y, x0 - x:x1 - x]
        a = al[..., None]
        s = np.s_[y0:y1, x0:x1]
        self.img[s] = self.img[s] * (1 - a) + im * a
        self.al[s] = np.maximum(self.al[s], al)

    def llena(self, pieza, x0, y0, x1, y1, ox=0, oy=0):
        """Repite una pieza en un rectángulo de px; ox, oy: origen de la repetición."""
        im, al = pieza
        h, w = al.shape
        ys, xs = np.mgrid[y0:y1, x0:x1]
        i, j = (ys - oy) % h, (xs - ox) % w
        self.pon((im[i, j], al[i, j]), x0, y0)

    def abre(self, mascara_al, x, y):
        h, w = mascara_al.shape
        self.al[y:y + h, x:x + w] = np.where(mascara_al, 0, self.al[y:y + h, x:x + w])

    def luz(self, x, y, w, h, k, col=(1, 1, 1)):
        """Mancha de luz: aclara lo que haya detrás (gana k en el centro de arriba)."""
        yy, xx = np.mgrid[0:h, 0:w] + 0.5
        d = np.hypot((xx - w / 2) / (w / 2), yy / h)
        g = 1 + (k - 1) * np.clip(1 - d, 0, 1)[..., None] ** 1.3 * np.asarray(col)
        s = np.s_[y:y + h, x:x + w]
        self.img[s] = np.clip(self.img[s] * g, 0, 1)

    def solido(self, bx0, by0, bx1, by1, v=1):
        """Bloques bx0..bx1-1, by0..by1-1 (se aceptan medios)."""
        self.col[int(by0 * 2):int(by1 * 2), int(bx0 * 2):int(bx1 * 2)] = v

    def hito(self, pieza, bx, by):
        im, al = pieza
        h, w = al.shape
        self.hitos.append((im, al, bx, by, w // B, h // B))


def oscurece(p, k): return p[0] * np.asarray(k), p[1]


class Kit:
    def __init__(self, t):
        self.t = t
        n = 0.62                                          # la pared va más oscura que lo que se pisa
        self.pared = oscurece(P.espejo(P.pared(t)), n); self.rota = oscurece(P.pared(t, "rota"), n)
        self.friso = oscurece(P.friso(t), n + 0.08)
        self.relleno, self.piso, self.bajo, self.muro = P.relleno(t), P.piso(t), P.losa_abajo(t), P.muro(t)
        self.cap, self.fus, self.bas = (oscurece(P.columna(t, q), 0.82) for q in ("capitel", "fuste", "base"))
        self.arco = oscurece(P.arco(t), 0.85); self.reja = oscurece(P.reja(t), 0.9)
        self.tramo, self.punta = P.pasarela(t, "tramo"), P.pasarela(t, "punta")
        self.lamp = P.lampara(t)
        self.th, self.tv, self.tc, self.tx = (oscurece(P.tubo(t, q), 0.85) for q in ("h", "v", "codo", "valvula"))
        self.esc, self.esc2 = P.escombro(t), P.escombro(t, 32, 16, 8)
        self.tab, self.banca, self.cab, self.senal = P.caja_e(t), P.banca(t), P.cables(t), P.senal(t)
        self.marco, self.canto, self.vano, self.lejos = P.marco_puerta(t), P.canto(t), P.vano(t), P.lejos(t)


class Armador:
    """Piezas compuestas sobre una sala: vanos, columnas, losas y pasarelas."""
    def __init__(self, s): self.s, self.k = s, s.kit

    def muro_fondo(self, bx0, bx1, by0, piso):
        """Pared de fondo desde by0 hasta el piso (bloques); la trama se cuenta desde el piso."""
        s, k = self.s, self.k
        y = piso * B
        s.llena(k.pared, bx0 * B, by0 * B, bx1 * B, y, 0, y)
        s.llena(k.friso, bx0 * B, y - 144, bx1 * B, y - 128, 0, y)

    def rota(self, x, piso):
        self.s.pon(self.k.rota, x, piso * B - 64)

    def arco(self, x, piso, reja=True):
        s, k = self.s, self.k
        y = piso * B - 112
        yy, xx = np.mgrid[0:112, 0:128] + 0.5
        dx = np.abs(xx - 64)
        d = np.where(yy < 60, np.hypot(dx, yy - 60), dx)
        s.abre(d < 50, x, y); s.pon(k.arco, x, y)
        if reja:
            r = k.reja
            m = (d < 46)[-32:]
            im = np.concatenate([r[0], r[0]], 1); al = np.concatenate([r[1], r[1]], 1) * m
            s.pon((im, np.where(al > 0.5, 1.0, 0)), x, y + 80)

    def columna(self, x, by0, piso):
        s, k = self.s, self.k
        y0, y1 = by0 * B, piso * B
        s.llena(k.fus, x, y0 + 32, x + 48, y1 - 32, x, y1 - 32)
        s.pon(k.cap, x, y0); s.pon(k.bas, x, y1 - 32)

    def lampara(self, x, piso):
        """x: borde de un vano de 128; lámpara al centro y su mancha."""
        y = piso * B - 160
        self.s.luz(x, y, 128, 112, 2.0, self.s.t.lampara)
        self.s.pon(self.k.lamp, x + 16, y)

    def piso(self, bx0, bx1, by, by1):
        s, k = self.s, self.k
        s.llena(k.relleno, bx0 * B, by * B + 16, bx1 * B, by1 * B, 0, by * B)
        s.llena((k.piso[0][:16], k.piso[1][:16]), bx0 * B, by * B, bx1 * B, by * B + 16, 0, by * B)
        s.solido(bx0, by, bx1, by1)

    def losa(self, bx0, bx1, by, izq=False, der=False):
        """Losa de 2 bloques de alto; izq, der: punta rota en ese extremo."""
        s, k = self.s, self.k
        a, b = bx0 + izq, bx1 - der
        s.llena((k.piso[0][:16], k.piso[1][:16]), a * B, by * B, b * B, by * B + 16, 0, by * B)
        s.llena(k.bajo, a * B, by * B + 16, b * B, by * B + 32, 0, by * B + 16)
        if der: s.pon(k.canto, b * B, by * B)
        if izq: s.pon(k.canto, bx0 * B, by * B, hf=True)
        s.solido(a - 0.5 * izq, by, b + 0.5 * der, by + 2)

    def techo(self, bx0, bx1):
        s, k = self.s, self.k
        s.llena(k.relleno, bx0 * B, 0, bx1 * B, 16)
        s.llena(k.bajo, bx0 * B, 16, bx1 * B, 32, 0, 16)
        s.solido(bx0, 0, bx1, 2)

    def pasarela(self, bx0, bx1, by):
        """Plataforma de metal; solo es sólida su mitad de arriba (8 px)."""
        s, k = self.s, self.k
        s.pon(k.punta, bx0 * B, by * B, hf=False); s.pon(k.punta, (bx1 - 1) * B, by * B, hf=True)
        s.llena(k.tramo, (bx0 + 1) * B, by * B, (bx1 - 1) * B, by * B + 16, (bx0 + 1) * B, by * B)
        s.solido(bx0, by, bx1, by + 0.5)

    def muro(self, bx, lado, by0, by1, puerta=None):
        """Muro de un bloque en el borde de la sala. puerta: fila del piso de un hueco de 5 bloques."""
        s, k = self.s, self.k
        m = (k.muro[0][:, :16], k.muro[1][:, :16])
        if lado == "der": m = (m[0][:, ::-1], m[1][:, ::-1])
        s.llena(m, bx * B, by0 * B, (bx + 1) * B, by1 * B)
        s.solido(bx, by0, bx + 1, by1)
        if puerta is not None:
            s.pon(k.vano, bx * B, (puerta - 5) * B); s.solido(bx, puerta - 5, bx + 1, puerta, 0)
            s.pon(k.marco, bx * B - 16 if lado == "der" else bx * B, (puerta - 6) * B, hf=lado == "izq")
            s.solido(bx, puerta - 6, bx + 1, puerta - 5)
            s.puertas.append(dict(lado=lado, r0=(puerta - 5) * 2, r1=puerta * 2 - 1, c0=bx * 2, c1=bx * 2 + 1))

    def escombro(self, x, piso, chico=False):
        e = self.k.esc2 if chico else self.k.esc
        self.s.pon(e, x, piso * B - e[1].shape[0])


def estacion():
    """8x2 pantallas: estación de metro hundida. Un vestíbulo arriba, el andén abajo y un salón alto en medio."""
    s = Sala("ESTACION", P.METRO, 160, 28, Kit(P.METRO)); a = Armador(s); k = s.kit
    ARR, ABA = 12, 25                                     # filas donde se pisa
    losas = [(1, 28), (34, 60), (85, 104), (110, 142), (148, 159)]
    salon = (60, 85)
    # paredes de fondo
    a.muro_fondo(1, 60, 2, ARR); a.muro_fondo(85, 159, 2, ARR)
    a.muro_fondo(1, 60, 12, ABA); a.muro_fondo(85, 159, 12, ABA)
    a.muro_fondo(60, 85, 2, ABA)
    for x in (64, 704, 1472, 2176): a.rota(x, ARR)
    for x in (256, 832, 1408, 2240): a.rota(x, ABA)
    # vanos, columnas y lámparas: el ritmo de la estación, cada 384 px
    for q in range(7):
        x = q * 384
        en_salon = salon[0] * B <= x + 64 < salon[1] * B
        for piso, techo, sin in ((ARR, 2, ()), (ABA, 14, (5,))):
            if en_salon and piso == ARR: continue
            if q not in sin: a.arco(x + 0, piso)
            cx = (x + 136, x + 328)
            for c in cx:
                if c + 48 > 2540: continue
                if salon[0] * B - 24 <= c < salon[1] * B: continue
                if q == 4 and c == x + 328 and piso == ABA: continue        # ahí va la turbina
                a.columna(c, techo, piso)
            if x + 320 < 2540 and not salon[0] * B - 128 < x + 192 < salon[1] * B: a.lampara(x + 192, piso)
    # salón: columnas de los dos pisos de alto y arcos arriba
    for c in (968, 1096, 1288): a.columna(c, 2, ABA)
    a.arco(1152, 13, reja=False)
    a.lampara(1152, ABA)
    s.llena(k.th, 60 * B, 15 * B, 85 * B, 16 * B)
    # estructura
    a.techo(1, 159); a.piso(0, 160, ABA, 28)
    for i, (x0, x1) in enumerate(losas): a.losa(x0, x1, ARR, izq=i > 0, der=i < 4)
    a.muro(0, "izq", 0, 28); a.muro(159, "der", 0, 28, puerta=ABA)
    # subidas
    a.pasarela(29, 33, 21); a.pasarela(28, 31, 17)
    a.pasarela(63, 67, 21); a.pasarela(68, 73, 17); a.pasarela(73, 81, 12); a.pasarela(63, 67, 13)
    a.pasarela(105, 109, 21); a.pasarela(104, 107, 17)
    a.pasarela(143, 147, 21); a.pasarela(145, 148, 17)
    # detalle
    for x, y in ((208, 14), (1344, 14), (1600, 14), (464, 2), (1536, 2), (2432, 2), (992, 2)):
        s.llena(k.cab, x, y * B, x + 128, y * B + 32, x)
    for x, p in ((224, ABA), (608, ARR), (1376, ARR), (2144, ABA)): s.pon(k.banca, x, p * B - 32)
    for x, p in ((592, ABA), (1808, ARR), (2064, ABA)): s.pon(k.tab, x, p * B - 80)
    for x, p in ((192, ARR), (1728, ABA), (2368, ABA)): s.pon(k.senal, x, p * B - 128)
    for x, p in ((336, ABA), (1040, ABA), (1696, ABA), (2256, ABA), (880, ARR), (2096, ARR)): a.escombro(x, p)
    for x, p in ((96, ARR), (1344, ABA), (1472, ARR)): a.escombro(x, p, True)
    # hitos: comparten el mismo lugar de la VRAM
    s.hito(P.vagon(P.METRO), 44, 19)
    s.hito(oscurece(P.turbina(P.METRO), 0.9), 118, 17)
    s.inicio = (56, ABA * B)
    s.lugares = [("INICIO", 56, 400), ("VAGON", 640, 400), ("TURBINA", 1840, 400), ("PUERTA", 2480, 400)]
    return s


def bombas():
    """3x1 pantallas: sala de bombas, con otro kit. Se llega por la puerta de la estación."""
    s = Sala("BOMBAS", P.BOMBAS, 60, 14, Kit(P.BOMBAS)); a = Armador(s); k = s.kit
    PISO = 12
    a.muro_fondo(1, 59, 2, PISO)
    a.rota(256, PISO); a.rota(640, PISO)
    a.arco(128, PISO); a.arco(704, PISO)
    for c in (72, 264, 648, 840): a.columna(c, 2, PISO)
    a.lampara(320, PISO); a.lampara(512, PISO)
    s.llena(k.th, 16, 40, 944, 56)
    for x in (288, 896): s.llena(k.tv, x, 56, x + 16, 160); s.pon(k.tx, x - 8, 144)
    a.techo(1, 59); a.piso(0, 60, PISO, 14)
    a.muro(0, "izq", 0, 14, puerta=PISO); a.muro(59, "der", 0, 14)
    a.pasarela(16, 21, 8); a.pasarela(38, 43, 8)
    s.pon(k.tab, 592, PISO * B - 80); s.pon(k.banca, 320, PISO * B - 32); a.escombro(848, PISO); a.escombro(208, PISO, True)
    s.hito(P.caldera(P.BOMBAS), 26, 6)
    s.inicio = (60, PISO * B)
    s.lugares = [("INICIO", 60, 192), ("CALDERA", 480, 192), ("CENTRO", 640, 192), ("FINAL", 900, 192)]
    return s


def todas(): return [estacion(), bombas()]
