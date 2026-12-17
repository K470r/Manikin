#!/usr/bin/env python3
"""Lleva las 9 zonas realistas a la ROM como salas de vitrina (una por zona) que se pueden recorrer con SERA.

Cada vitrina es la sala de muestra de su zona: plano A de 512x224 (la sala) y plano B de 512x256 (el fondo con sus
franjas de scroll, tiles animados, onda y agua). Los dos planos comparten 2 paletas de 15 colores: PAL0 y PAL1, y
cada tile lleva la suya en el mapa (el plano A sale como PNG de 8 bits para rescomp: el bit 4 del índice es la
paleta). La colisión es simple: el piso de la muestra y una pared a cada lado; en las cavernas de magma, el pozo
de lava, y en las cuevas inundadas, el agua.

Las regiones animadas del plano B guardan todos sus cuadros en ROM. Cada celda de una región usa la misma paleta
en todos los cuadros (la que mejor sirve a todos), así el mapa no cambia y el motor solo copia tiles por DMA.

Usa los renders de /tmp/zN* (muestra.py --cache los deja ahí; si faltan, los hace).

Salidas:
  res/gfx/real_zN.png                 plano A de cada vitrina (8 bits, paletas 0 y 1)
  res/real/zN_b_tiles.bin, _mapa.bin  plano B; zN_anim.bin, los cuadros de las regiones animadas
  res/real.res                        recursos
  inc/real_gen.h                      paletas, franjas, animaciones y la tabla de fondos (solo Genesis)
  src/core/vitrinas_col.c             colisión (código portable); inc/core/vitrinas_col.h, tamaños y líquidos

Uso: python3 tools/realista/exportar.py   (desde la raíz del repo)"""
import os, sys, struct
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "fondos"))
import conv, muestra
from genesis import Tileset, tiles_de, vdp, L

ROOT = os.path.abspath(os.path.join(AQUI, "..", ".."))
PRES_A, PRES_B = 560, 560       # tiles por plano; las regiones animadas van aparte, dentro de PRES_B
CADA = 5                        # cuadros de consola por cuadro de animación (12 por segundo)
B_Y0 = 16                       # la muestra ve el plano B desde la fila 16
# líquidos de las vitrinas: (x0, x1, y, tipo) en px de la sala; tipo 1 agua, 2 magma
LIQUIDOS = {6: [(0, 512, 134, 1)], 7: [(316, 432, 198, 2)]}
POZOS = {7: (316, 432, 208)}    # columnas sin piso hasta esta y (el pozo de lava)
# plataformas sólidas de las vitrinas: (y de arriba, x0, x1) en px, múltiplos de 8
PLATAFORMAS = {4: [(144, 280, 472), (104, 152, 256)]}
INICIO_N = 10                   # la sala de inicio va después de las 9 vitrinas: fondo_real(10)
PRES_INICIO = 690               # tiles del plano A de la sala de inicio (800 px de ancho)
PRES_B_INICIO = 420             # y del atrio detrás (solo se ve por la vitrina, la puerta y el pasillo)
ATRIO_N = 11                    # atrio colapsado (sala vertical de la zona 1): fondo_real(11)
PRES_ATRIO = 720                # tiles del plano A del atrio (384x672)
PRES_B_ATRIO = 400


def g8(c):
    """Color de la paleta (0..1, ya en niveles de la Genesis) -> 8 bits por canal como los lee rescomp."""
    return tuple(L[int(np.abs(conv.LV - v).argmin())] for v in c)


def paleta16(pal):
    return [(0, 0, 0)] + [g8(c) for c in pal] + [(0, 0, 0)] * (15 - len(pal))


def celdas_fijas(marcos, pals, fuerza=0.06):
    """Paleta por celda que sirve a todos los cuadros de una región, y cada cuadro con esas paletas."""
    h, w = marcos[0].shape[:2]
    tot = np.zeros((len(pals), h // 8, w // 8))
    cands = []
    for img in marcos:
        cc = []
        for i, p in enumerate(pals):
            q = conv.tramar(img, p, fuerza)
            lut = np.zeros((16, 3)); lut[1:1 + len(p)] = p
            e = ((conv.oklab(lut[q]) - conv.oklab(img)) ** 2).sum(-1)
            tot[i] += e.reshape(h // 8, 8, w // 8, 8).sum((1, 3))
            cc.append(q + 16 * i)
        cands.append(cc)
    sel = np.kron(np.argmin(tot, 0), np.ones((8, 8), int))
    return [np.choose(sel, cc).astype(np.uint8) for cc in cands]


def tiles_y_mapa(idx, ts=None, fijos=None):
    """idx (h, w) con paleta*16+color -> (Tileset, mapa de palabras). fijos: celda -> tile reservado."""
    ts = ts or Tileset()
    t = tiles_de(idx)
    fh, fw = t.shape[:2]
    m = np.zeros((fh, fw), np.uint16)
    for y in range(fh):
        for x in range(fw):
            pal = int(t[y, x].max()) // 16
            if fijos and (y, x) in fijos:
                i, hf, vf = fijos[(y, x)], 0, 0
            else:
                i, hf, vf = ts.buscar(t[y, x] % 16)
            m[y, x] = (pal << 13) | (vf << 12) | (hf << 11) | i
    return ts, m


def zona(mod, n, piso):
    b, a, al, capas = muestra.render(mod, n, True)
    zm = __import__("zona_" + mod)
    return sala(n, mod, b, a, al, capas, getattr(zm, "COMUN", 6), getattr(zm, "OSCURO_GRIS", True), PRES_A, piso)


def inicio():
    """La sala de inicio del juego (SALA_RECARGA): plano A de tools/realista/sala_inicio.py (800 px, la colisión
    sigue siendo la de tools/salas/salas.py) y, detrás, el atrio de la zona 1."""
    import sala_inicio
    fa, fl = "/tmp/inicio_a.npy", "/tmp/inicio_al.npy"
    if os.path.exists(fa) and os.path.exists(fl):
        a, al = np.load(fa), np.load(fl)
    else:
        a, al = sala_inicio.sala_a()
        np.save(fa, a); np.save(fl, al)
    b, _, _, capas = muestra.render("comercial", 1, True)
    zm = __import__("zona_comercial")
    return sala(INICIO_N, "inicio", b, a, al, capas, sala_inicio.COMUN, True, PRES_INICIO, None, PRES_B_INICIO,
                peso_b=sala_inicio.PESO_B)


def atrio():
    """Atrio colapsado (tools/realista/sala_atrio.py): sala vertical de 4 pisos con su propia colisión (la
    cuadrícula de la sala) y, detrás, el atrio lejano de la zona 1."""
    import sala_atrio as S
    fa, fl = "/tmp/atrio_a.npy", "/tmp/atrio_al.npy"
    if os.path.exists(fa) and os.path.exists(fl):
        a, al = np.load(fa), np.load(fl)
    else:
        a, al = S.sala_a()
        np.save(fa, a); np.save(fl, al)
    b, _, _, capas = muestra.render("comercial", 1, True)
    z = sala(ATRIO_N, "atrio", b, S.neutro(a), al, capas, S.COMUN, True, PRES_ATRIO, None, PRES_B_ATRIO,
             peso_b=S.PESO_B, rampa=S.RAMPA, peso_croma=S.PESO_CROMA)
    z["propia"] = ("atrio", "ATRIO", S.colision(), S.INICIO)
    return z


def sala(n, mod, b, a, al, capas, comun, oscuro_gris, pres_a, piso, pres_b=PRES_B, peso_b=1.0, rampa=0,
         peso_croma=1.0):
    # peso_croma > 1: el tinte pesa más que la luz al elegir color (salas grandes de concreto)
    conv.croma(peso_croma)
    try:
        return _sala(n, mod, b, a, al, capas, comun, oscuro_gris, pres_a, piso, pres_b, peso_b, rampa)
    finally:
        conv.croma(1.0)


def _sala(n, mod, b, a, al, capas, comun, oscuro_gris, pres_a, piso, pres_b, peso_b, rampa):
    # peso_b < 1: el fondo pesa menos al elegir las paletas (en la sala de inicio casi todo es plano A)
    pals = conv.paletas_conjuntas([(b, None if peso_b == 1 else np.full(b.shape[:2], peso_b)), (a, al)], 2,
                                   comun=comun, oscuro_gris=oscuro_gris, rampa=rampa)
    capas = capas or {}
    regiones = capas.get("regiones", [])
    # regiones animadas: celdas reservadas al principio del tileset del plano B
    ts_b = Tileset()
    fijos, anims, blob = {}, [], bytearray()
    for (y0, y1, x0, x1) in regiones:
        cuadros = celdas_fijas([m[y0:y1, x0:x1] for m in capas["marcos"]], pals)
        nt = (y1 - y0) * (x1 - x0) // 64
        base = ts_b.reservar(nt)
        for k, c in enumerate(cuadros):
            tt = tiles_de(c % 16).reshape(-1, 8, 8)
            if k == 0:
                for j in range(nt): ts_b.poner(base + j, tt[j])
            t = Tileset(); t.tiles = list(tt)
            if k == 0: off = len(blob)
            blob += t.bytes()
        for ty in range((y1 - y0) // 8):
            for tx in range((x1 - x0) // 8):
                fijos[(y0 // 8 + ty, x0 // 8 + tx)] = (base + ty * ((x1 - x0) // 8) + tx,
                                                      int(cuadros[0][ty * 8, tx * 8]) // 16)
        anims.append((base, nt, len(cuadros), off))
    n_reg = len(ts_b.tiles)
    # el resto del plano B, sin gastar tiles en las regiones (quedan en 0 y se cambian por las reservadas)
    alfa = np.ones(b.shape[:2])
    for (y0, y1, x0, x1) in regiones: alfa[y0:y1, x0:x1] = 0
    ib, _ = conv.plano_multi(b, pals, pres_b - n_reg, 0.06, alfa=alfa if regiones else None)
    ts_b, mapa_b = tiles_y_mapa(ib, ts_b, {k: v[0] for k, v in fijos.items()})
    for (y, x), (i, pal) in fijos.items():
        mapa_b[y, x] = (pal << 13) | i
    # plano A: transparente = 0 en PAL0 y 16 en PAL1 (rescomp pide un solo valor de paleta por tile)
    ia, _ = conv.plano_multi(a, pals, pres_a, 0.06, alfa=al)
    t = tiles_de(ia).copy()
    for y in range(t.shape[0]):
        for x in range(t.shape[1]):
            if t[y, x].max() >= 16: t[y, x][t[y, x] == 0] = 16
    ia = t.swapaxes(1, 2).reshape(ia.shape)
    im = Image.fromarray(ia.astype(np.uint8), "P")
    flat = []
    for p in pals: flat += [c for col in paleta16(p) for c in col]
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(os.path.join(ROOT, f"res/gfx/real_z{n}.png"))
    na = len({tuple((tt % 16).flatten()) for tt in tiles_de(ia).reshape(-1, 8, 8)})
    if piso is None:            # sala con su propia colisión (la de inicio)
        return dict(n=n, mod=mod, pals=pals, ts_b=ts_b, mapa_b=mapa_b, anims=anims, blob=bytes(blob),
                    bandas=capas.get("bandas", [(0, 256, 0.5, 0.5, 0)]), agua=capas.get("agua"),
                    destellos=capas.get("destellos"), col=None, na=na)
    # colisión: piso de la muestra y paredes; el pozo de lava baja el piso
    W, H = 64, 28
    col = np.zeros((H, W), np.uint8)
    fila = (224 - piso + 7) // 8
    col[fila:, :] = 1
    col[:, 0] = 1; col[:, W - 1] = 1
    for (y, x0, x1) in PLATAFORMAS.get(n, []):
        col[y // 8, x0 // 8:x1 // 8] = 1
    if n in POZOS:
        x0, x1, y = POZOS[n]
        col[fila:y // 8, x0 // 8:x1 // 8] = 0
    return dict(n=n, mod=mod, pals=pals, ts_b=ts_b, mapa_b=mapa_b, anims=anims, blob=bytes(blob),
                bandas=capas.get("bandas", [(0, 256, 0.5, 0.5, 0)]), agua=capas.get("agua"),
                destellos=capas.get("destellos"), col=col, inicio=(96, fila * 8), na=na)


def onda_de(banda):
    if len(banda) < 6: return None
    amp, per = banda[5]
    return (2, banda[0], banda[1], int(amp * 16), int(65536 / per), int(0.21 / (2 * np.pi) * 65536))


def main():
    os.makedirs(os.path.join(ROOT, "res/real"), exist_ok=True)
    zs = [zona(mod, n, piso) for (mod, nombre, n, piso) in muestra.ZONAS if n >= 1] + [inicio(), atrio()]
    res = ["# Vitrinas de las zonas realistas. Generado por tools/realista/exportar.py: no editar a mano."]
    h = ["/* Generado por tools/realista/exportar.py: no editar a mano. Solo lo incluye src/fondo.c. */",
         "#pragma once", '#include "fondo.h"', '#include "real.h"', "", f"#define REALES_N {len(zs)}", ""]
    for z in zs:
        n, p = z["n"], f"r{z['n']}"
        open(os.path.join(ROOT, f"res/real/z{n}_b_tiles.bin"), "wb").write(z["ts_b"].bytes())
        open(os.path.join(ROOT, f"res/real/z{n}_b_mapa.bin"), "wb").write(
            b"".join(struct.pack(">H", int(v)) for v in z["mapa_b"].flatten()))
        res.append(f'BIN {p}_b_tiles "real/z{n}_b_tiles.bin" 2 2 0 NONE FALSE')
        res.append(f'BIN {p}_b_mapa "real/z{n}_b_mapa.bin" 2 2 0 NONE FALSE')
        if z["blob"]:
            open(os.path.join(ROOT, f"res/real/z{n}_anim.bin"), "wb").write(z["blob"])
            res.append(f'BIN {p}_anim "real/z{n}_anim.bin" 2 2 0 NONE FALSE')
        res.append(f'TILESET ts_real_z{n} "gfx/real_z{n}.png" NONE ALL')
        res.append(f'MAP map_real_z{n} "gfx/real_z{n}.png" ts_real_z{n} NONE 0')
        p0, p1 = (paleta16(q) for q in z["pals"])
        h.append(f"static const u16 {p}_pal0[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in p0) + "};")
        h.append(f"static const u16 {p}_pal1[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in p1) + "};")
        agua = "0, NULL, NULL"
        if z["agua"] is not None:
            for k, q in enumerate(muestra.tinte_agua(z["pals"])):
                h.append(f"static const u16 {p}_agua{k}[16] = {{" + ", ".join(
                    f"0x{vdp(c):03X}" for c in paleta16(q)) + "};")
            agua = f"{z['agua']}, {p}_agua1, {p}_agua0"
        h.append(f"static const FondoBanda {p}_bandas[] = {{" + ", ".join(
            f"{{{bd[0]}, {bd[1]}, {int(round(bd[2] * 256))}, {int(round(bd[4] * 256))}}}" for bd in z["bandas"])
            + "};")
        an = z["anims"]
        h.append(f"static const FondoAnim {p}_anims[] = {{" + (", ".join(
            f"{{0, {base}, {nt}, {nf}, {CADA}, {off}}}" for (base, nt, nf, off) in an) if an else
            "{0, 0, 0, 0, 0, 0}") + "};")
        ondas = [o for o in (onda_de(bd) for bd in z["bandas"]) if o]
        h.append(f"static const FondoOnda {p}_ondas[] = {{" + (", ".join(
            "{" + ", ".join(str(v) for v in o) + "}" for o in ondas) if ondas else "{0, 0, 0, 0, 0, 0}") + "};")
        h.append(f"static const FondoCiclo {p}_ciclos[] = {{{{0, 0, 0, 0, NULL}}}};")
        rel = "180, 6" if z["destellos"] else "0, 0"
        z["_fila"] = (f'    {{"{z["mod"].upper()}", {p}_b_tiles, {len(z["ts_b"].tiles)}, {p}_b_mapa, NULL, 0, NULL, '
                      f'{p}_pal1, {p}_pal0, {p}_bandas, {len(z["bandas"])}, {p}_anims, {len(an)}, '
                      f'{p + "_anim" if an else "NULL"}, {p}_ciclos, 0, {p}_ondas, {len(ondas)}, {agua}, {rel}, '
                      f'{B_Y0}}},')
        h.append("")
        print(f"z{n} {z['mod']:10s} B {len(z['ts_b'].tiles):4d} tiles (regiones {sum(a[1] for a in an):3d})  "
              f"A {z['na']:4d}  anim {len(z['blob']) // 32:5d} tiles en ROM")
    h.append("static const Fondo reales[REALES_N] = {")
    h += [z["_fila"] for z in zs]
    h.append("};")
    open(os.path.join(ROOT, "res/real.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(ROOT, "inc/real_gen.h"), "w").write("\n".join(h) + "\n")
    # colisión y tamaños (portable)
    c = ["/* Generado por tools/realista/exportar.py: no editar a mano. Código portable. */",
         '#include "core/vitrinas_col.h"', ""]
    hh = ["/* Generado por tools/realista/exportar.py: no editar a mano. Código portable. */", "#pragma once", "",
          "#define VITRINA_W 64", "#define VITRINA_H 28", f"#define VITRINAS_N {sum(z['col'] is not None for z in zs)}", ""]
    for z in zs:
        if "propia" in z:           # sala con su cuadrícula: nombre_col[NOMBRE_H][NOMBRE_W] y su punto de inicio
            nom, NOM, col, ini = z["propia"]
            filas = ",\n".join("    {" + ",".join(str(int(v)) for v in r) + "}" for r in col)
            c.append(f"const unsigned char {nom}_col[{NOM}_H][{NOM}_W] = {{\n{filas}\n}};\n")
            hh += [f"#define {NOM}_W {col.shape[1]}", f"#define {NOM}_H {col.shape[0]}",
                   f"extern const unsigned char {nom}_col[{NOM}_H][{NOM}_W];",
                   f"#define {NOM}_INICIO_X {ini[0]}", f"#define {NOM}_INICIO_Y {ini[1]}", ""]
            continue
        if z["col"] is None: continue
        filas = ",\n".join("    {" + ",".join(str(int(v)) for v in r) + "}" for r in z["col"])
        c.append(f"const unsigned char vitrina{z['n']}_col[VITRINA_H][VITRINA_W] = {{\n{filas}\n}};\n")
        hh.append(f"extern const unsigned char vitrina{z['n']}_col[VITRINA_H][VITRINA_W];")
        hh.append(f"#define VITRINA{z['n']}_INICIO_X {z['inicio'][0]}")
        hh.append(f"#define VITRINA{z['n']}_INICIO_Y {z['inicio'][1]}")
        for k, (x0, x1, y, tipo) in enumerate(LIQUIDOS.get(z["n"], [])):
            hh.append(f"#define VITRINA{z['n']}_LIQ{k} {{ {x0}, {x1}, {y}, {tipo} }}")
        hh.append("")
    open(os.path.join(ROOT, "src/core/vitrinas_col.c"), "w").write("\n".join(c))
    open(os.path.join(ROOT, "inc/core/vitrinas_col.h"), "w").write("\n".join(hh))


if __name__ == "__main__":
    main()
