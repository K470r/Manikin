#!/usr/bin/env python3
"""Lleva las 25 salas del nivel 1 a la ROM: colisión, puertas, cosas y gráficos.

Salidas:
  inc/core/nivel1_ids.h        lista de identificadores SALA_N1_* (la incluye core/sala.h)
  src/core/nivel1_salas.inc    las salas (la incluye src/core/salas.c): colisión, puertas, cosas, lugar en el mapa
  src/core/nivel1_col.c        colisión, puertas y cosas (código portable)
  res/gfx/n1_<sala>.png        plano A de cada sala (8 bits: el bit 4 del índice es la paleta)
  res/nivel1/*.bin             plano B (el fondo detrás de las salas que tienen huecos) o el vacío
  res/nivel1.res               recursos
  inc/nivel1_gen.h             paletas y tabla de gráficos de las salas (solo Genesis, la incluye src/main.c)

Los gráficos salen de tools/nivel1/arte.py (cada sala guarda su render en /tmp/nivel1/<n>.npz; --rapido usa el
boceto plano, sin trazar rayos).

Uso: python3 tools/nivel1/exportar.py [--rapido] [salas...]"""
import os, sys, struct
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
sys.path.insert(0, os.path.join(AQUI, "..", "fondos"))
import conv
import importlib.util as _iu
_sp = _iu.spec_from_file_location("exportar_realista", os.path.join(AQUI, "..", "realista", "exportar.py"))
exportar_realista = _iu.module_from_spec(_sp); _sp.loader.exec_module(exportar_realista)
sys.modules["exportar_realista"] = exportar_realista
from genesis import Tileset, tiles_de, vdp
from mapa import SALAS, CONEXIONES
import salas as S

LADOS = {"izq": "LADO_IZQ", "der": "LADO_DER", "arr": "LADO_ARR", "aba": "LADO_ABA"}
CERROJOS = ["libre", "una_via", "chispa", "barrida", "luz", "jefe", "terminal", "desacople", "guardia", "cable",
            "esfera", "doble", "overclock"]
COSAS = ["rastreador", "terrestre", "roedor", "maniqui", "vaina", "soldado", "chispa", "barrida", "celda",
         "fragmento", "pedestal", "mapa", "terminal", "cable_pelado", "ventilador", "vapor", "jefe", "salida"]
PRES_A = 880                # tiles del plano A de una sala sin fondo detrás
PRES_A_FONDO, PRES_B = 700, 360


def ident(n):
    return "SALA_N1_" + SALAS[n][1]


def destino(n):
    """A dónde lleva una puerta. Las salas 1, 3, 5, 6, 8, 9, 11, 12, 15, 13, 16, 18, 19, 21, 22 y 23 se juegan en su versión larga (tools/largo/)."""
    return {"BODEGA": "SALA_INICIO", "VENTAS": "SALA_VENTAS_L", "ATRIO": "SALA_ATRIO_L",
            "ELECTRONICA": "SALA_ELECTRONICA_L", "PATIO": "SALA_PATIO_L", "FERRETERIA": "SALA_FERRETERIA_L",
            "ESCALERA": "SALA_ESCALERA_L", "PASILLO": "SALA_PASILLO_L",
            "JUGUETES": "SALA_JUGUETES_L", "ANTESALA": "SALA_ANTESALA_L", "RAMPA": "SALA_RAMPA_L", "ESTACIONAMIENTO": "SALA_ESTACIONA_L", "SALIDA": "SALA_SALIDA_L", "OFICINA": "SALA_OFICINA_L", "CINE": "SALA_CINE_L", "DUCTO_CINE": "SALA_DUCTO_CINE_L", "VITRINA": "SALA_JEFE_CENTRO"}.get(SALAS[n][1]) or ident(n)


def bit_de_conexion():
    """Cada conexión con cerrojo que se abre una vez (una vía, chispa) tiene un bit de la partida."""
    bits, k = {}, 0
    for i, (a, b, cerr, _) in enumerate(CONEXIONES):
        if cerr in ("una_via", "chispa"):
            bits[i] = k; k += 1
    return bits


def codigo(salas):
    bits = bit_de_conexion()
    # índice de conexión de cada puerta: el orden de puertas() sigue a CONEXIONES (a, luego b)
    con_de = {n: [] for n in SALAS}
    for i, (a, b, _, _) in enumerate(CONEXIONES):
        con_de[a].append(i); con_de[b].append(i)
    ids = ["/* Generado por tools/nivel1/exportar.py: no editar a mano. */", "#pragma once",
           "#define N1_IDS " + ", ".join(ident(n) for n in sorted(SALAS)),
           f"#define N1_SALAS {len(SALAS)}", f"#define N1_BITS_PUERTA {len(bits)}", ""]
    c = ["/* Generado por tools/nivel1/exportar.py: no editar a mano. Código portable. */",
         '#include "core/sala.h"', ""]
    inc = ["/* Generado por tools/nivel1/exportar.py: no editar a mano. La incluye src/core/salas.c. */"]
    ext = []
    for n in sorted(SALAS):
        s = salas[n]
        low = SALAS[n][1].lower()
        col = s.colision()
        filas = ",\n".join("    " + ",".join(str(int(v)) for v in r) for r in col)
        c.append(f"const unsigned char n1_{low}_col[{s.H * s.W}] = {{\n{filas}\n}};")
        pu = []
        for i, p in enumerate(s.puertas()):
            r0, r1, c0, c1 = s.hueco(i, p)
            ci = con_de[n][i]
            bit = bits.get(ci, 255)
            pu.append(f"{{{LADOS[p['lado']]}, CERR_{p['cerrojo'].upper()}, {destino(p['destino'])}, {p['pareja']}, "
                      f"{int(p['entra'])}, {bit}, {r0}, {r1}, {c0}, {c1}}}")
        c.append(f"const Puerta n1_{low}_puertas[{max(1, len(pu))}] = {{ " + (", ".join(pu) or "{0}") + " };")
        co = [f"{{COSA_{t.upper()}, {e}, {x}, {y}}}" for (t, x, y, e) in s.cosas]
        c.append(f"const Cosa n1_{low}_cosas[{max(1, len(co))}] = {{ " + (", ".join(co) or "{0}") + " };")
        c.append("")
        ext += [f"extern const unsigned char n1_{low}_col[];", f"extern const Puerta n1_{low}_puertas[];",
                f"extern const Cosa n1_{low}_cosas[];"]
        ix, iy = s.inicio if s.inicio else (s.W * 4, (s.H - 3) * 8)
        _, _, gx, gy, pw, ph = SALAS[n]
        inc.append(f"    [{ident(n)}] = {{ n1_{low}_col, {s.W}, {s.H}, 0, -1, 0, 0, {ix}, {iy}, 0, {{ {{ 0 }} }}, "
                   f"n1_{low}_puertas, {len(pu)}, n1_{low}_cosas, {len(co)}, {gx}, {gy}, {pw}, {ph}, "
                   f"{int(s.oscura)} }}, \\")
    open(os.path.join(ROOT, "inc/core/nivel1_ids.h"), "w").write("\n".join(ids) + "\n")
    open(os.path.join(ROOT, "src/core/nivel1_col.c"), "w").write("\n".join(c) + "\n")
    open(os.path.join(ROOT, "src/core/nivel1_salas.inc"), "w").write(
        "\n".join(inc[:1] + ext + ["", "#define N1_SALAS_TABLA \\"] + inc[1:] + [""]) + "\n")


# ---- gráficos -------------------------------------------------------------------------------------------------------
from exportar_realista import paleta16, tiles_y_mapa


def graficos(n, a, al, b, pres_a):
    """Plano A (y B si hay) -> PNG de 8 bits del plano A, tiles y mapa del plano B y las dos paletas."""
    planos = [(a, None if al is None else al)]
    if b is not None: planos.insert(0, (b, np.full(b.shape[:2], 0.35)))
    pals = conv.paletas_conjuntas(planos, 2, comun=4, oscuro_gris=True, rampa=6)
    ts_b, mapa_b = None, None
    if b is not None:
        ib, _ = conv.plano_multi(b, pals, PRES_B, 0.06)
        ts_b, mapa_b = tiles_y_mapa(ib)
    ia, nt = conv.plano_multi(a, pals, pres_a, 0.06, alfa=al)
    t = tiles_de(ia).copy()
    for y in range(t.shape[0]):
        for x in range(t.shape[1]):
            if t[y, x].max() >= 16: t[y, x][t[y, x] == 0] = 16
    ia = t.swapaxes(1, 2).reshape(ia.shape)
    im = Image.fromarray(ia.astype(np.uint8), "P")
    flat = []
    for p in pals: flat += [cc for col in paleta16(p) for cc in col]
    im.putpalette(flat + [0] * (768 - len(flat)))
    low = SALAS[n][1].lower()
    im.save(os.path.join(ROOT, f"res/gfx/n1_{low}.png"))
    vista = conv.a_rgb(ia, pals)
    return dict(pals=pals, ts_b=ts_b, mapa_b=mapa_b, nt=nt, vista=vista)


def recursos(salas, gfx):
    os.makedirs(os.path.join(ROOT, "res/nivel1"), exist_ok=True)
    res = ["# Salas del nivel 1. Generado por tools/nivel1/exportar.py: no editar a mano."]
    h = ["/* Generado por tools/nivel1/exportar.py: no editar a mano. Solo lo incluye src/main.c. */", "#pragma once",
         '#include "fondo.h"', '#include "nivel1.h"', ""]
    open(os.path.join(ROOT, "res/nivel1/vacio_tiles.bin"), "wb").write(bytes(32))
    open(os.path.join(ROOT, "res/nivel1/vacio_mapa.bin"), "wb").write(bytes(64 * 32 * 2))
    res.append('BIN n1_vacio_tiles "nivel1/vacio_tiles.bin" 2 2 0 NONE FALSE')
    res.append('BIN n1_vacio_mapa "nivel1/vacio_mapa.bin" 2 2 0 NONE FALSE')
    filas = []
    for n in sorted(SALAS):
        low = SALAS[n][1].lower()
        g = gfx[n]
        p = f"n1_{low}"
        if g["ts_b"] is not None:
            open(os.path.join(ROOT, f"res/nivel1/{low}_b_tiles.bin"), "wb").write(g["ts_b"].bytes())
            mb = np.zeros((32, 64), np.uint16)
            hh, ww = g["mapa_b"].shape
            mb[:min(32, hh), :min(64, ww)] = g["mapa_b"][:32, :64]
            open(os.path.join(ROOT, f"res/nivel1/{low}_b_mapa.bin"), "wb").write(
                b"".join(struct.pack(">H", int(v)) for v in mb.flatten()))
            res.append(f'BIN {p}_b_tiles "nivel1/{low}_b_tiles.bin" 2 2 0 NONE FALSE')
            res.append(f'BIN {p}_b_mapa "nivel1/{low}_b_mapa.bin" 2 2 0 NONE FALSE')
            bt, bm, nb = f"{p}_b_tiles", f"{p}_b_mapa", len(g["ts_b"].tiles)
        else:
            bt, bm, nb = "n1_vacio_tiles", "n1_vacio_mapa", 1
        res.append(f'TILESET ts_{p} "gfx/{p}.png" FAST ALL')
        res.append(f'MAP map_{p} "gfx/{p}.png" ts_{p} NONE 0')
        p0, p1 = (paleta16(q) for q in g["pals"])
        h.append(f"static const u16 {p}_pal0[16] = {{" + ", ".join(f"0x{vdp(cc):03X}" for cc in p0) + "};")
        h.append(f"static const u16 {p}_pal1[16] = {{" + ", ".join(f"0x{vdp(cc):03X}" for cc in p1) + "};")
        h.append(f"static const Fondo {p}_fondo = {{\"{SALAS[n][1]}\", {bt}, {nb}, {bm}, NULL, 0, NULL, "
                 f"{p}_pal1, {p}_pal0, n1_bandas, 1, n1_anims, 0, NULL, n1_ciclos, 0, n1_ondas, 0, 0, NULL, NULL, "
                 f"0, 0, 0}};")
        filas.append(f"    [{ident(n)}] = {{ &ts_{p}, &map_{p}, NULL, 0, NULL, NULL, 0, &{p}_fondo }},")
    h.insert(5, "static const FondoBanda n1_bandas[] = {{0, 256, 64, 0}};")
    h.insert(6, "static const FondoAnim n1_anims[] = {{0, 0, 0, 0, 0, 0}};")
    h.insert(7, "static const FondoCiclo n1_ciclos[] = {{0, 0, 0, 0, NULL}};")
    h.insert(8, "static const FondoOnda n1_ondas[] = {{0, 0, 0, 0, 0, 0}};")
    h.append("#define N1_GFX \\")
    h += [f + " \\" for f in filas]
    h.append("")
    h.append("static const char *const n1_nombres[N1_SALAS] = {" + ", ".join(
        f'"{SALAS[n][1]}"' for n in sorted(SALAS)) + "};")
    open(os.path.join(ROOT, "res/nivel1.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(ROOT, "inc/nivel1_gen.h"), "w").write("\n".join(h) + "\n")


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("-")]
    rapido = "--rapido" in sys.argv
    salas = S.todas()
    codigo(salas)
    import arte
    gfx = {}
    for n in sorted(SALAS):
        a, al, b = arte.plano_a(salas[n], rapido=rapido or (args and str(n) not in args))
        tiene_b = b is not None
        g = graficos(n, a, al, b, PRES_A_FONDO if tiene_b else PRES_A)
        gfx[n] = g
        print(f"{n:2d} {SALAS[n][0]:24s} {salas[n].W}x{salas[n].H}  A {g['nt']:4d} tiles"
              + (f"  B {len(g['ts_b'].tiles)}" if tiene_b else ""))
    recursos(salas, gfx)


if __name__ == "__main__":
    main()
