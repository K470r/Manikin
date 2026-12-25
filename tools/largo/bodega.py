"""La primera sala del juego, en largo: 5 pantallas trazadas con las MISMAS escenas ya aprobadas, no con piezas nuevas.

  0..230      la estación de recarga, el panel, la pared de madera y el perchero de tools/realista/sala_inicio.py
  232..824    la trastienda de tools/realista/zona_recarga.py: ladrillo, estantes naranjas, cajas y maniquíes
  832..1084   la vitrina, el mostrador y el frente de neón con la puerta rota (sala_inicio.py)
  1084..1600  el pasillo con columnas y jardinera, y la persiana medio levantada del piso de ventas (sala_inicio.py)

Para que quepa en la VRAM, los materiales de pisos, muros y techos se repiten cada PER px (la costura cae en una junta)
y la luz general es pareja; las lámparas, la estación y el neón alumbran solo cerca. Así lo que se repite sale con los
mismos tiles, y lo que no se repite se nota."""
import multiprocessing as mp
import os
import sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, "..", "realista"), os.path.join(AQUI, "..", "nivel1")]
import atrio                    # noqa: E402
import materiales as M          # noqa: E402
import sala_inicio as SI        # noqa: E402
import trazador as T            # noqa: E402
from zona_recarga import CIAN, ROJO, _maniqui     # noqa: E402

W, H, PISO, ZF = 1600, 224, SI.PISO, -60
TR0, TR1 = 232, 824             # trastienda
DX = 640                        # cuánto se corre la vitrina, el mostrador, el frente y el pasillo
FIN = 800                       # cuánto se corre el local de la persiana


def per(mat, pu, pv=0):
    """El mismo material, repetido cada pu px (y cada pv de alto)."""
    f = lambda u, v: (u % pu, v % pv if pv else v)
    color, rel, em = mat.color, mat.relieve, mat.emision
    return T.Material(lambda p, n, u, v: color(p, n, *f(u, v)), relieve=(lambda u, v: rel(*f(u, v))) if rel else None,
                      escala_relieve=mat.er, brillo=mat.brillo, dureza=mat.dureza, reflejo=mat.reflejo,
                      emision=(lambda p, n, u, v: em(p, n, *f(u, v))) if em else None)


def corre(o, dx):
    """Un objeto de sala_inicio corrido dx px, con su textura."""
    m = o.mat
    c, e, r = m.color, m.emision, m.relieve
    # la cara de lado usa z como u: solo se corre donde u es x
    mu = lambda n, u: np.where(np.abs(n).argmax(1) == 0, u, u - dx)
    mat = T.Material(lambda p, n, u, v: c(p, n, mu(n, u), v), relieve=(lambda u, v: r(u - dx, v)) if r else None,
                     escala_relieve=m.er, brillo=m.brillo, dureza=m.dureza, reflejo=m.reflejo,
                     emision=(lambda p, n, u, v: e(p, n, mu(n, u), v)) if e else None)
    if isinstance(o, T.Caja): return T.Caja(o.a + (dx, 0, 0), o.b + (dx, 0, 0), mat)
    return T.Cilindro(o.cx + dx, o.cz, o.r, o.y0, o.y1, mat)


def lim(o): return T._limites(o)


def estante(objs, a, b, z, seed):
    """La estantería de bodega de zona_recarga, a la altura de esta sala."""
    rng = np.random.default_rng(seed)
    poste = M.metal((0.75, 0.38, 0.1), panel=999, seed=81, brillo=0.6)
    viga = M.metal((0.3, 0.32, 0.36), panel=999, seed=82, brillo=0.5)
    carton = [(0.45, 0.32, 0.2), (0.5, 0.37, 0.24), (0.38, 0.27, 0.17)]
    for x in (a, b - 4):
        for zz in (z - 36, z - 4): objs.append(T.Caja((x, PISO, zz), (x + 4, 184, zz + 4), poste))
    for y in (56, 100, 144):
        objs.append(T.Caja((a, y - 3, z - 36), (b, y, z), viga))
        x = a + 6
        while x < b - 18:
            w, hh, d = int(rng.integers(14, 30)), int(rng.integers(12, 36)), int(rng.integers(18, 32))
            if x + w > b - 5: break
            if rng.random() < 0.22 and x + 38 < b:
                for k in range(3):
                    objs.append(T.Cilindro(x + 6 + k * 12, z - 18, 5, y, y + 13, M.liso((0.82, 0.78, 0.7), brillo=0.5)))
                x += 40; continue
            objs.append(T.Caja((x, y, z - 4 - d), (x + w, y + hh, z - 4), M.liso(carton[int(rng.integers(3))], brillo=0.05)))
            if rng.random() < 0.5:
                objs.append(T.Caja((x + w / 2 - 2, y, z - 4), (x + w / 2 + 2, y + hh, z - 3.5), M.liso((0.6, 0.55, 0.4))))
            x += w + int(rng.integers(1, 5))


CAJAS = ((448, 504, 0, 32), (456, 496, 32, 56), (512, 552, 0, 24))         # x0, x1, y0, y1 sobre el piso; se pisan


def escena(con_hitos=True):
    base = SI.escena().objs
    objs = []
    hitos = []
    grande = lambda o: isinstance(o, T.Caja) and (o.b[0] - o.a[0] > 130 or o.b[1] - o.a[1] > 215)
    for o in base:
        a, b = lim(o); c = (a[0] + b[0]) / 2
        if a[0] >= 740 or (a[0] == 736): continue                              # la persiana se rehace abajo
        if grande(o) and not (a[0] == 192 or a[0] == -20): continue            # pisos, muros y techos: periódicos, abajo
        if a[0] == 196: continue
        if a[2] == ZF - 6 or (a[1] == 199 and b[1] == 200) or (a[1] == 203): continue       # muros y plafones
        if a[0] == 16 and b[0] == 440: continue
        if c < 196 or (c < 226 and a[0] < 226 and b[1] < 130):                 # estación, pared de madera, perchero, maniquí
            es = 34 <= a[0] and b[0] <= 134 and b[1] <= 201
            (hitos if es else objs).append(o)
        else:
            n = corre(o, DX)
            (hitos if 396 <= a[0] and b[0] <= 446 and a[1] > PISO - 1 and b[1] - a[1] > 9 else objs).append(n)
    # pisos: vinilo de la tienda y mármol del pasillo
    objs.append(T.Caja((-40, 0, -120), (440 + DX, PISO, 40), per(M.marmol((0.36, 0.3, 0.25), (0.2, 0.16, 0.13), losa=32,
                                                                         seed=101, reflejo=0.2), 64)))
    objs.append(T.Caja((440 + DX, 0, -120), (W + 40, PISO, 40), per(M.marmol((0.34, 0.33, 0.33), (0.12, 0.11, 0.13), losa=64,
                                                                             seed=102, reflejo=0.3), 64)))
    # muros del fondo
    yeso = per(M.yeso((0.42, 0.36, 0.31), 0.12, seed=103), 64)
    lad = per(M.ladrillo((0.34, 0.34, 0.33), (0.22, 0.22, 0.22), seed=84, hollin=0.2), 112, 48)
    objs.append(T.Caja((-20, PISO, ZF - 6), (TR0, 224, ZF), yeso))
    objs.append(T.Caja((TR0, PISO, ZF - 6), (TR1, 224, ZF), lad))
    ya, yb, d = 40, 167, DX
    for (a, b, y0, y1) in ((TR1, 196 + d, PISO, 224), (384 + d, 440 + d, PISO, 224), (196 + d, 384 + d, PISO, ya),
                           (196 + d, 384 + d, yb, 224)):
        objs.append(T.Caja((a, y0, ZF - 6), (b, y1, ZF), yeso))
    zoc = M.liso((0.12, 0.1, 0.09), brillo=0.4)
    objs.append(T.Caja((16, PISO, ZF), (440 + d, PISO + 8, ZF + 2), zoc))
    marco = M.metal((0.22, 0.22, 0.24), panel=999, seed=104, brillo=1.0)
    for x in (TR0 - 4, TR1 - 4): objs.append(T.Caja((x, PISO, ZF), (x + 12, 200, ZF + 22), marco))      # jambas de la trastienda
    # techos y plafones
    objs.append(T.Caja((-40, 200, -120), (440 + d, 240, 4), per(M.yeso((0.3, 0.28, 0.27), 0.3, seed=106), 64)))
    objs.append(T.Caja((440 + d, 204, -10), (W + 40, 240, 4), per(M.yeso((0.36, 0.34, 0.34), 0.5, seed=116), 64)))
    tubos = [(152, 200), (320, 200), (656, 200), (880, 200), (992, 200), (1120, 204), (1280, 204), (1440, 204)]
    for x, y in tubos:
        objs.append(T.Caja((x, y - 1, -40 if y == 200 else -10), (x + 56, y, 20 if y == 200 else 4), M.emisor((1.0, 0.92, 0.8), 0.9)))
    # trastienda: estantes, maniquíes, cajas y la rejilla del ducto con su luz cian (cabeza dron: para volver después)
    estante(objs, 256, 416, -20, 80); estante(objs, 640, 800, -20, 80)
    car = M.liso((0.78, 0.74, 0.66), brillo=0.5)
    for x in (572, 604): _maniqui(objs, x, -34, PISO, car)
    carton = M.liso((0.46, 0.33, 0.2), brillo=0.05); cinta = M.liso((0.62, 0.56, 0.4))
    for (a, b, y0, y1) in CAJAS:
        objs.append(T.Caja((a, PISO + y0, -26), (b, PISO + y1, 6), carton))
        objs.append(T.Caja(((a + b) / 2 - 3, PISO + y0, 6), ((a + b) / 2 + 3, PISO + y1, 6.4), cinta))
        objs.append(T.Caja(((a + b) / 2 - 3, PISO + y1, -26), ((a + b) / 2 + 3, PISO + y1 + 0.4, 6), cinta))
    objs.append(T.Caja((456, 136, ZF), (520, 176, ZF + 1), M.emisor(CIAN, 0.34)))
    for (a, b, y0, y1) in ((452, 524, 172, 178), (452, 524, 134, 140), (452, 458, 134, 178), (518, 524, 134, 178)):
        objs.append(T.Caja((a, y0, ZF), (b, y1, ZF + 5), marco))
    for y in range(144, 172, 6): objs.append(T.Caja((458, y, ZF + 1), (518, y + 3, ZF + 4), marco))
    # otra columna del pasillo, igual a las dos que ya había
    met = M.metal((0.6, 0.61, 0.66), panel=36, seed=117, brillo=1.4)
    x = 692 + d + 160
    objs.append(T.Cilindro(x, -20, 12, PISO, 204, met))
    objs.append(T.Cilindro(x, -20, 16, PISO, PISO + 14, M.metal((0.25, 0.25, 0.27), 999, seed=118, brillo=1.0)))
    # el local de la derecha, con la persiana medio levantada, como en tools/nivel1/adornos.py
    f = FIN
    objs.append(T.Caja((740 + f, 108, -40), (840 + f, 240, 10), per(M.yeso((0.32, 0.31, 0.32), 0.5, seed=122), 64)))
    objs.append(T.Caja((748 + f, 128, 10), (800 + f, 150, 12), M.liso((0.06, 0.06, 0.07), brillo=0.5)))
    objs.append(T.Caja((744 + f, 82, -40), (840 + f, 108, 6), M.metal((0.38, 0.39, 0.4), panel=999, seed=123, brillo=0.7)))
    for y in range(86, 104, 6):
        objs.append(T.Caja((744 + f, y, 6), (840 + f, y + 2, 7), M.metal((0.24, 0.25, 0.26), panel=999, seed=124)))
    objs.append(T.Caja((744 + f, 80, -40), (840 + f, 84, 9), M.metal((0.2, 0.2, 0.22), 999, brillo=1.0)))
    objs.append(T.Caja((736 + f, 104, -40), (840 + f, 110, 8), M.metal((0.26, 0.26, 0.28), panel=40, seed=113, brillo=0.8)))
    objs.append(T.Caja((744 + f, PISO - 4, -120), (840 + f, 110, -116), M.yeso((0.2, 0.19, 0.19), 0.5, seed=125)))
    # luces: pareja la general; las demás, solo cerca
    luces = [T.Luz((0.44, 0.38, 0.33), dir=(0.22, -0.52, -0.82))]
    for x, y in tubos:
        frio = y == 204
        luces.append(T.Luz((0.8, 0.88, 1.05) if frio else (1.45, 1.08, 0.78), pos=(x + 28, 186, 26), radio=90, corte=150))
    luces.append(T.Luz(np.array(CIAN) * 0.5, pos=(488, 150, -30), radio=40, sombra=False, corte=80))
    if con_hitos:
        objs += hitos
        luces.append(T.Luz(np.array(CIAN) * 0.9, pos=(84, 60, 30), radio=70, corte=130))
        luces.append(T.Luz((1.0, 0.45, 0.75), pos=(420 + d, 180, 30), radio=60, sombra=False, corte=110))
        luces.append(T.Luz(np.array(ROJO) * 0.5, pos=(470 + d, 150, 20), radio=60, sombra=False, corte=100))
    return T.Escena(objs, luces, ambiente=(0.05, 0.05, 0.062), ao=(6, 24), ao_fija=True)


def _franja(q):
    x, w, con = q
    esc = escena(con)
    o, d = T.frontal(w, H, x, 0, 2, inclina=SI.INCL)
    im, a = T.render(esc, o, d, w, H, 2, alfa=True)
    return T.tono(im, 1.35, contraste=0.6, sat=1.2), a


def trazar():
    """-> (imagen sin hitos, alfa, imagen con hitos, alfa)."""
    n = 100
    q = [(x, n, c) for c in (False, True) for x in range(0, W, n)]
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as p: r = p.map(_franja, q, chunksize=1)
    k = len(r) // 2
    une = lambda v: (np.concatenate([a for a, _ in v], 1), np.concatenate([b for _, b in v], 1))
    return une(r[:k]) + une(r[k:])


def en_cache(nombre, f, *archivos):
    """Los trazados tardan: se guardan mientras no cambie el código que los hace (de este archivo, hasta aquí)."""
    import hashlib
    import arte
    k = hashlib.sha1(open(__file__, "rb").read().split(b"def en_cache")[0])
    for a in archivos + (T.__file__, M.__file__, SI.__file__): k.update(open(a, "rb").read())
    os.makedirs(arte.CACHE, exist_ok=True)
    ruta = os.path.join(arte.CACHE, f"largo_{nombre}_{k.hexdigest()[:12]}.npz")
    if not os.path.exists(ruta): np.savez(ruta, *f())
    z = np.load(ruta)
    return [z[n] for n in z.files]


# Las dos paletas, en niveles de la Genesis (0-7): los tonos de la bodega aprobada, elegidos a mano porque en una sala
# tan larga la elección automática gasta casi todo en grises. Cada tile usa la que mejor le queda.
PAL_CALIDA = ("000", "111", "211", "222", "322", "333", "433", "544", "766", "321", "432", "531", "642", "511", "654")
PAL_FRIA = ("000", "111", "112", "213", "223", "334", "445", "556", "777", "122", "255", "267", "244", "645", "242")


def sala():
    """La sala para tools/largo/exportar.py."""
    from types import SimpleNamespace
    from salas import Sala
    i0, a0, i1, a1 = en_cache("bodega", trazar)
    fondo, letreros = en_cache("atrio", atrio.capas, atrio.__file__, atrio.ZC.__file__)
    t = SimpleNamespace(paleta=dict(comun=5, croma=True, rampa=3))
    s = Sala("BODEGA", t, W // 16, H // 16, SimpleNamespace(lejos=(fondo, np.ones(fondo.shape[:2]))))
    s.trazada = True
    s.paletas = [[tuple(int(c) / 7 for c in t) for t in p] for p in (PAL_CALIDA, PAL_FRIA)]
    s.bandas = atrio.BANDAS
    s.anim, s.anim_cada = atrio.animados(letreros), atrio.CADA
    s.fondo_max = 285                           # aquí no hay enemigos: su lugar en la VRAM es del atrio
    s.img, s.al = i0, a0
    for bx, by, bw, bh in ((2, 2, 6, 11), (64, 1, 6, 12)):                 # la estación; el frente de neón
        q = np.s_[by * 16:(by + bh) * 16, bx * 16:(bx + bw) * 16]
        dif = np.abs(i1[q] - i0[q]).max(-1) + np.abs(a1[q] - a0[q])
        toca = dif.reshape(bh * 2, 8, bw * 2, 8).max((1, 3)) > 0.10
        s.hitos.append((i1[q], np.kron(toca, np.ones((8, 8))) * a1[q], bx, by, bw, bh))
    # colisión, en bloques: la misma de la sala de hoy, corrida, más las cajas de la trastienda
    y = lambda alto: (200 - alto) / 16
    s.solido(0, 0, 100, 1.5); s.solido(0, y(0), 100, 14); s.solido(0, 0, 1, 14)
    for x0, x1, y0, y1 in CAJAS: s.solido(x0 / 16, y(y1), x1 / 16, y(y0))
    s.solido((232 + DX) / 16, y(24), (344 + DX) / 16, y(0))                # mostrador
    s.solido((576 + DX) / 16, y(32), (648 + DX) / 16, y(0))                # jardinera
    s.solido((744 + FIN) / 16, 0, 100, y(80))                              # el local de la persiana
    s.puertas.append(dict(lado="der", r0=15, r1=24, c0=198, c1=199, destino="SALA_N1_VENTAS"))
    s.inicio = (84, 200)
    s.lugares = [("INICIO", 84, 200), ("TRASTIENDA", 430, 200), ("VITRINA", 1010, 200), ("SALIDA", 1500, 200)]
    s.cosas = [("COSA_PEDESTAL", 0, 84, 200)]
    return s


if __name__ == "__main__":
    from PIL import Image
    i0, a0, i1, a1 = trazar()
    np.savez(sys.argv[1], i0=i0, a0=a0, i1=i1, a1=a1)
    v = np.where(a1[..., None] > 0.5, i1, (0.05, 0.05, 0.2))
    v = (np.clip(v, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.concatenate([v[:, :800], v[:, 800:]], 0)).resize((1600, 896), 0).save(sys.argv[1].replace(".npz", ".png"))
