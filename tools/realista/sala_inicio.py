"""Sala de inicio del juego (SALA_RECARGA, 800x224) en estilo realista: la tienda Atelier Lumen con la estación de
recarga donde la IA entra al cuerpo, y el pasillo del centro comercial a la derecha.

Respeta la colisión de tools/salas/salas.py (no cambia): piso en la fila 200, muro izquierdo 0..16, mostrador sólido
232..344 con la cara de arriba en la fila 176, jardinera 576..648 en la fila 168 y la persiana que cierra la sala en
744..800. SERA empieza en x 84, sobre la estación.

Plano A (esta escena): la tienda con su muro del fondo, una vitrina grande (196..383, filas 48..175) por la que se ve
el atrio, la estación (pedestal con anillo cian, tótem con pantalla, brazos y cables al techo), percheros, dos
maniquíes apagados, el mostrador, el frente de la tienda con la puerta de vidrio rota y, en el pasillo, columnas
forradas de metal, la jardinera y un local cerrado con su persiana. Plano B: el atrio de la zona 1
(zona_comercial), que se ve por la vitrina, la puerta y el pasillo.

Cámara: 1 unidad = 1 px; la cara de adelante (z = 0) a la altura y sale en la fila 224 - y; lo que está más al fondo
(z < 0) sube 0.15 px por unidad."""
import numpy as np
import ruido, trazador as T, materiales as M
from zona_recarga import _maniqui, CIAN, ROJO

AMB = (0.03, 0.03, 0.04)
CALIDA = (1.25, 0.95, 0.7)
W, H = 800, 224
PISO = 24          # y de la cara de arriba del piso: la fila 200
INCL = 0.15
COMUN = 4          # colores comunes a las dos paletas
PESO_B = 0.3       # el atrio pesa menos al elegir las paletas: casi toda la sala es plano A


def escena():
    objs, luces = [], []
    # ---- pisos: vinilo cálido en la tienda, mármol pulido en el pasillo ----
    objs.append(T.Caja((-40, 0, -70), (440, PISO, 40), M.marmol((0.36, 0.3, 0.25), (0.2, 0.16, 0.13), losa=32,
                                                                  seed=101, reflejo=0.2)))
    objs.append(T.Caja((440, 0, -70), (840, PISO, 40), M.marmol((0.34, 0.33, 0.33), (0.12, 0.11, 0.13), losa=64,
                                                                  seed=102, reflejo=0.3)))
    # ---- muro del fondo de la tienda (z = -60) con la vitrina recortada: filas 48..175 -> y 41..168 ----
    zf = -60
    ya, yb = H - 9 - 175, H - 9 - 48          # 40, 167
    pared = M.yeso((0.42, 0.36, 0.31), 0.12, seed=103)
    objs.append(T.Caja((0, PISO, zf - 6), (196, 224, zf), pared))
    objs.append(T.Caja((384, PISO, zf - 6), (440, 224, zf), pared))
    objs.append(T.Caja((196, PISO, zf - 6), (384, ya, zf), pared))
    objs.append(T.Caja((196, yb, zf - 6), (384, 224, zf), pared))
    zocalo = M.liso((0.12, 0.1, 0.09), brillo=0.4)
    objs.append(T.Caja((16, PISO, zf), (440, PISO + 8, zf + 2), zocalo))
    marco = M.metal((0.22, 0.22, 0.24), panel=999, seed=104, brillo=1.0)
    for (a, b, c, d) in ((192, ya - 4, 388, ya), (192, yb, 388, yb + 4), (192, ya, 196, yb), (384, ya, 388, yb),
                         (288, ya, 292, yb)):
        objs.append(T.Caja((a, b, zf), (c, d, zf + 3), marco))
    # paneles de madera a los lados de la vitrina
    madera = M.metal((0.34, 0.22, 0.13), panel=24, seed=105, brillo=0.25)
    objs.append(T.Caja((136, PISO + 8, zf), (186, 190, zf + 1), madera))
    # ---- techo de la tienda con plafones de luz ----
    objs.append(T.Caja((0, 200, zf), (440, 240, 4), M.yeso((0.3, 0.28, 0.27), 0.3, seed=106)))
    for x in (150, 300):
        objs.append(T.Caja((x, 199, -40), (x + 56, 200, 20), M.emisor((1.0, 0.92, 0.8), 0.9)))
    # ---- muro izquierdo (sólido 0..16) ----
    objs.append(T.Caja((-20, 0, -80), (16, 240, 40), M.concreto((0.3, 0.28, 0.27), seed=107, grietas=False)))
    # ---- estación de recarga (x 40..128), centro 84 ----
    cx = 84
    oscuro = M.metal((0.14, 0.15, 0.17), panel=20, seed=108, brillo=1.0)
    objs.append(T.Caja((40, PISO, zf + 1), (128, 196, zf + 4), M.liso((0.04, 0.045, 0.05))))      # nicho
    objs.append(T.Caja((36, PISO, zf + 1), (40, 196, zf + 10), marco))
    objs.append(T.Caja((128, PISO, zf + 1), (132, 196, zf + 10), marco))
    objs.append(T.Caja((36, 192, zf + 1), (132, 200, zf + 10), marco))
    objs.append(T.Cilindro(cx, -14, 34, PISO, PISO + 3, M.metal((0.5, 0.52, 0.56), 999, seed=109, brillo=1.4)))
    objs.append(T.Cilindro(cx, -14, 35, PISO + 3, PISO + 4, M.emisor(CIAN, 1.2)))
    objs.append(T.Caja((cx - 20, PISO + 4, -52), (cx + 20, 170, -40), oscuro))                     # tótem
    objs.append(T.Caja((cx - 14, 112, -40), (cx + 14, 150, -39), M.emisor(CIAN, 0.32,
                lambda u, v: 0.2 + 0.8 * ((v % 6) > 3) * (ruido.valor(np.floor(u / 2), np.floor(v / 6), 5) > 0.35))))
    for y in (66, 84):
        objs.append(T.Caja((cx - 16, y, -40), (cx + 16, y + 3, -38), M.emisor(CIAN, 0.3)))
    for s in (-1, 1):                         # brazos de sujeción
        xa, xb = sorted((cx + s * 20, cx + s * 32))
        objs.append(T.Caja((xa, 118, -48), (xb, 126, -38), oscuro))
        xa, xb = sorted((cx + s * 27, cx + s * 32))
        objs.append(T.Caja((xa, 114, -48), (xb, 130, -32), oscuro))
    cable = M.liso((0.05, 0.05, 0.06), brillo=0.6)
    for x, r in ((cx - 8, 2.2), (cx + 6, 1.6), (cx + 13, 2.4)):
        objs.append(T.Cilindro(x, -50, r, 170, 200, cable))
    objs.append(T.Caja((cx, 196, -20), (164, 199, -16), cable))                               # cable por el techo
    objs.append(T.Caja((156, 186, -22), (168, 199, -12), marco))                              # toma de red
    objs.append(T.Caja((159, 189, -12), (165, 195, -11), M.emisor(CIAN, 0.8)))
    # panel de control al lado de la estación
    objs.append(T.Caja((132, 92, -30), (150, 122, -24), oscuro))
    objs.append(T.Caja((135, 108, -24), (147, 118, -23), M.emisor(CIAN, 0.6)))
    objs.append(T.Caja((136, 98, -24), (140, 102, -23), M.emisor((1.0, 0.95, 0.85), 0.8)))
    objs.append(T.Caja((143, 98, -24), (147, 102, -23), M.emisor((0.3, 1.2, 0.5), 0.7)))
    # ---- perchero con ropa (168..208) y maniquíes apagados (214 y 364) ----
    cromo = M.metal((0.6, 0.6, 0.63), 999, seed=110, brillo=1.4)
    for (a, b) in ((164, 210),):
        objs.append(T.Caja((a, 120, -36), (b, 123, -32), cromo))
        for x in (a, b - 3):
            objs.append(T.Caja((x, PISO, -36), (x + 3, 123, -32), cromo))
        ropa = [(0.55, 0.12, 0.14), (0.15, 0.2, 0.35), (0.7, 0.62, 0.5), (0.12, 0.3, 0.28), (0.4, 0.38, 0.4),
                (0.6, 0.45, 0.2)]
        for k, c in enumerate(ropa):
            x = a + 4 + k * 7
            objs.append(T.Caja((x, 74 - (k * 7) % 16, -40 + k), (x + 6, 119, -30 + k), M.liso(c, brillo=0.1)))
    car = M.liso((0.78, 0.74, 0.66), brillo=0.5)
    _maniqui(objs, 214, -20, PISO, car)
    _maniqui(objs, 364, -20, PISO, car)
    # ---- mostrador (sólido 232..344, cara de arriba en y 48) ----
    objs.append(T.Caja((232, PISO, -22), (344, 46, 10), M.metal((0.32, 0.2, 0.12), panel=28, seed=111, brillo=0.3)))
    objs.append(T.Caja((230, 46, -24), (346, 48, 12), M.marmol((0.8, 0.78, 0.74), (0.5, 0.48, 0.46), seed=112,
                                                                reflejo=0.3)))
    objs.append(T.Caja((290, 48, -16), (310, 62, -6), oscuro))                                  # caja registradora
    objs.append(T.Caja((292, 56, -6), (308, 61, -5), M.emisor((0.3, 1.1, 0.5), 0.4)))
    # ---- frente de la tienda (400..440): pilar, letrero de neón y puerta con el vidrio roto ----
    fachada = M.metal((0.26, 0.26, 0.28), panel=40, seed=113, brillo=0.8)
    objs.append(T.Caja((400, 164, -30), (444, 224, 6), fachada))
    objs.append(T.Caja((396, PISO, -30), (404, 164, 6), fachada))
    objs.append(T.Caja((436, PISO, -30), (444, 164, 6), fachada))
    objs.append(T.Caja((404, 176, 6), (440, 190, 7), M.emisor((1.2, 0.5, 0.85), 0.9,
                lambda u, v: 0.25 + 0.75 * ((np.floor(u / 3) % 3) != 0))))
    rng = np.random.default_rng(114)
    vid = M.vidrio((0.1, 0.14, 0.16), reflejo=0.5, seed=115)
    for k in range(5):                         # astillas que quedan arriba de la puerta
        x = 404 + k * 7
        objs.append(T.Caja((x, 164 - rng.integers(10, 34), -14), (x + 6, 164, -12), vid))
    for k in range(7):                         # vidrios en el piso
        x = 392 + rng.integers(0, 70)
        objs.append(T.Caja((x, PISO, -20 + rng.integers(0, 30)), (x + rng.integers(3, 9), PISO + 1, -14 +
                           rng.integers(0, 30)), vid))
    # ---- pasillo (440..800): plafón, columnas, jardinera, escombro y el local cerrado del final ----
    objs.append(T.Caja((440, 204, -10), (840, 240, 4), M.yeso((0.36, 0.34, 0.34), 0.5, seed=116)))
    for x in (470, 620):
        objs.append(T.Caja((x, 203, -10), (x + 56, 204, 4), M.emisor((0.9, 0.95, 1.0), 0.6)))
    met = M.metal((0.6, 0.61, 0.66), panel=36, seed=117, brillo=1.4)
    for x in (532, 692):
        objs.append(T.Cilindro(x, -20, 12, PISO, 204, met))
        objs.append(T.Cilindro(x, -20, 16, PISO, PISO + 14, M.metal((0.25, 0.25, 0.27), 999, seed=118, brillo=1.0)))
    jard = M.concreto((0.42, 0.4, 0.37), seed=119)
    objs.append(T.Caja((576, PISO, -24), (648, 54, 8), jard))
    objs.append(T.Caja((576, 54, -24), (648, 56, 8), M.concreto((0.55, 0.53, 0.5), seed=120, grietas=False)))
    hoja = [M.liso((0.12, 0.32, 0.12), brillo=0.3), M.liso((0.2, 0.42, 0.16), brillo=0.3)]
    for k in range(14):                        # arbusto: matas de hojas en capas
        x = 580 + (k * 37) % 62
        y = 58 + (k * 11) % 30
        z = -20 + (k * 7) % 24
        w = 8 + (k * 5) % 9
        objs.append(T.Caja((x, y, z), (x + w, y + 5 + k % 4, z + 4), hoja[k % 2]))
    for x in (590, 612, 634):
        objs.append(T.Caja((x, 56, -10), (x + 2, 84, -8), M.liso((0.18, 0.12, 0.06))))
    for i in range(10):
        x = 460 + rng.integers(0, 100); w = rng.integers(5, 16); hh = rng.integers(2, 6)
        objs.append(T.Caja((x, PISO, -40 + rng.integers(0, 30)), (x + w, PISO + hh, -14 + rng.integers(0, 30)),
                           M.concreto((0.4, 0.38, 0.36), seed=121)))
    # local cerrado (sólido 744..800): pared, letrero apagado y persiana de lamas
    objs.append(T.Caja((740, 108, -40), (840, 240, 10), M.yeso((0.32, 0.31, 0.32), 0.5, seed=122)))
    objs.append(T.Caja((748, 128, 10), (800, 150, 12), M.liso((0.06, 0.06, 0.07), brillo=0.5)))
    objs.append(T.Caja((740, PISO, -40), (840, 108, 6), M.metal((0.38, 0.39, 0.4), panel=999, seed=123, brillo=0.7)))
    for y in range(PISO + 4, 104, 6):
        objs.append(T.Caja((740, y, 6), (840, y + 2, 7), M.metal((0.24, 0.25, 0.26), panel=999, seed=124)))
    objs.append(T.Caja((736, 104, -40), (840, 110, 8), fachada))
    # ---- luces ----
    luces.append(T.Luz(CALIDA, pos=(260, 190, 20), radio=240))                       # la tienda
    luces.append(T.Luz(np.array(CIAN) * 0.8, pos=(cx, 60, 30), radio=70))            # la estación
    luces.append(T.Luz((1.0, 0.45, 0.75), pos=(420, 180, 30), radio=60, sombra=False))  # neón del frente
    luces.append(T.Luz((0.6, 0.68, 0.85), pos=(600, 200, 30), radio=220))            # pasillo (luz fría)
    luces.append(T.Luz((0.7, 0.75, 0.85), pos=(760, 170, 60), radio=120))            # el local cerrado
    luces.append(T.Luz(np.array(ROJO) * 0.5, pos=(470, 150, 20), radio=60, sombra=False))  # emergencia
    luces.append(T.Luz((0.16, 0.15, 0.15), pos=(400, 30, 200), radio=600, sombra=False))  # relleno del frente
    return T.Escena(objs, luces, ambiente=AMB, ao=(3, 24))


def sala_a(w=W, h=H, ss=2):
    esc = escena()
    o, d = T.frontal(w, h, 0, 0, ss, inclina=INCL)
    img, a = T.render(esc, o, d, w, h, ss, alfa=True)
    return T.tono(img, 1.35, contraste=0.6, sat=1.2), a


if __name__ == "__main__":
    import os, sys, time
    from PIL import Image
    t = time.time()
    img, a = sala_a()
    np.save("/tmp/inicio_a.npy", img); np.save("/tmp/inicio_al.npy", a)
    rgb = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    fondo = np.zeros_like(rgb); fondo[..., 2] = 120
    out = np.where(a[..., None] > 0.5, rgb, fondo)
    Image.fromarray(out).save(sys.argv[1] if len(sys.argv) > 1 else "/tmp/inicio.png")
    print(f"{time.time() - t:.0f} s")
