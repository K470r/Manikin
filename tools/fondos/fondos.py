#!/usr/bin/env python3
"""Fondos de ejemplo de las 9 zonas: corta cada plano en tiles como la Genesis, cuenta la VRAM, exporta los datos
para la ROM y arma la hoja y los GIF de vista previa desde esos mismos tiles y mapas.

Uso: python3 tools/fondos/fondos.py [--sin-gif]

Salidas:
  res/fondos/zN_*.bin, inc/fondos_gen.h      datos de cada zona para la ROM (visor de fondos)
  docs/img/fondos_zonas.png                  hoja: por zona, pantalla compuesta, plano B con sus franjas y plano A
  docs/img/fondo_N.gif                       la cámara avanza por la zona (60 cuadros por segundo de juego, 1 de 2)
"""
import os, sys, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from genesis import Tileset, cortar, plano_desde, vdp, tinte, a_rgb, tiles_de, reducir
import zonas

ROOT = os.path.abspath(os.path.join(AQUI, "..", ".."))
SW, SH = 320, 224
PRESUP_B, PRESUP_A = 480, 640           # tiles de VRAM por plano (ver DISENO.md, "VRAM por zona")


def preparar_anims(z, plano, img):
    """Agrupa las posiciones de cada animación por lo que hay debajo y reserva tiles para cada grupo.
    Devuelve (lista de grupos, dict celda -> índice reservado relativo)."""
    grupos = []
    for an in z["anims"]:
        if an["plano"] != plano: continue
        h, w = an["frames"][0].shape
        por_fondo = {}
        for (x, y) in an["pos"]:
            assert x % 8 == 0 and y % 8 == 0, (z["nombre"], x, y)
            fondo = img[y:y + h, x:x + w].copy()
            cuadros = []
            for f in an["frames"]:
                c = fondo.copy(); m = f != 0; c[m] = f[m]
                cuadros.append(c)
            clave = b"".join(c.tobytes() for c in cuadros)
            por_fondo.setdefault(clave, {"cuadros": cuadros, "pos": [], "cada": an["cada"], "w": w, "h": h})
            por_fondo[clave]["pos"].append((x, y))
        grupos += list(por_fondo.values())
    return grupos


def armar_plano(z, plano, img, pal_n, presupuesto=None):
    """Tileset + mapa de un plano, con los tiles animados reservados al principio. Si se pasa del presupuesto,
    los tiles menos usados se cambian por el más parecido (genesis.reducir)."""
    ts = Tileset()
    ts.buscar(np.zeros((8, 8), np.uint8))       # tile 0 = vacío (transparente en el plano A)
    grupos = preparar_anims(z, plano, img)
    fijos = {}
    for gr in grupos:
        n = (gr["w"] // 8) * (gr["h"] // 8)
        gr["base"] = ts.reservar(n)
        t0 = tiles_de(gr["cuadros"][0])
        for k in range(n): ts.poner(gr["base"] + k, t0.reshape(-1, 8, 8)[k])
        for (x, y) in gr["pos"]:
            img[y:y + gr["h"], x:x + gr["w"]] = gr["cuadros"][0]
            for ty in range(gr["h"] // 8):
                for tx in range(gr["w"] // 8):
                    fijos[(y // 8 + ty, x // 8 + tx)] = gr["base"] + ty * (gr["w"] // 8) + tx
    z["_fus" + plano] = 0
    if presupuesto:
        nuevo, z["_fus" + plano] = reducir(img, z["pal_" + plano.lower()], presupuesto - 1, set(fijos))
        img[:] = nuevo
    mapa = cortar(img, ts, pal=pal_n, fijos=fijos)
    return ts, mapa, grupos


def paleta_en(z, plano, t, bajo_agua=False):
    pal = list(z["pal_" + plano.lower()])
    for c in z["ciclos"]:
        if c["plano"] != plano: continue
        paso = c["pasos"][(t // c["cada"]) % len(c["pasos"])]
        for i, col in zip(c["idx"], paso): pal[i] = col
    r = z["relampago"]
    if r and plano == "B" and (t % r["cada"]) < r["dur"]:
        pal = tinte(pal, (1.8, 1.8, 2.0), (60, 60, 80))
    if bajo_agua and z["agua"]:
        pal = tinte(pal, z["agua"]["f"], z["agua"]["suma"])
    return pal


def plano_en(base, grupos, t):
    img = base.copy()
    for gr in grupos:
        f = gr["cuadros"][(t // gr["cada"]) % len(gr["cuadros"])]
        for (x, y) in gr["pos"]: img[y:y + gr["h"], x:x + gr["w"]] = f
    return img


def onda(z, plano, y, t):
    d = 0.0
    for o in z["ondas"]:
        if plano in o["plano"] and o["y0"] <= y < o["y1"]:
            d += o["amp"] * np.sin(2 * np.pi * (y / o["largo"] + t * o["vel"]))
    return int(round(d))


def factor(z, fila):
    for (y0, y1, f, dv) in z["bandas"]:
        if y0 <= fila < y1: return f, dv
    return 0.5, 0.0


SERA = None
def sera_cuadro(k):
    """Cuadro k de la animación de caminar de SERA (hoja res/sprite/sera.png: una fila por animación)."""
    global SERA
    if SERA is None:
        im = Image.open(os.path.join(ROOT, "res/sprite/sera.png"))
        SERA = (np.array(im), im.getpalette()[:48])
    a, p = SERA
    fila, col = 1, k % 12                       # ANIM_CAMINA = 1, 12 cuadros
    return a[fila * 72:(fila + 1) * 72, col * 64:(col + 1) * 64], [tuple(p[i * 3:i * 3 + 3]) for i in range(16)]


def pantalla(z, cam_x, t, con_sera=True):
    b = plano_en(z["_b"], z["_gb"], t)
    a = plano_en(z["_a"], z["_ga"], t)
    out = np.zeros((SH, SW, 3), np.uint8)
    y_agua = z["agua"]["y"] if z["agua"] else 999
    pb, pa = [np.array(paleta_en(z, p, t, False), np.uint8) for p in "BA"]
    pbw, paw = [np.array(paleta_en(z, p, t, True), np.uint8) for p in "BA"]
    xs = np.arange(SW)
    for y in range(SH):
        f, dv = factor(z, y)
        hb = int(cam_x * f + t * dv) - onda(z, "B", y, t)
        ha = int(cam_x) - onda(z, "A", y, t)
        fb = b[y, (xs + hb) % b.shape[1]]
        fa = a[y, (xs + ha) % a.shape[1]]
        agua = y >= y_agua
        out[y] = np.where((fa != 0)[:, None], (paw if agua else pa)[fa], (pbw if agua else pb)[fb])
    if con_sera:
        sx = 128
        wx = (cam_x + sx + 32) % zonas.WA
        piso = 200
        for yy in range(110, SH):
            if a[yy, wx] != 0 and a[yy - 1, wx] == 0: piso = yy; break
        img, pal = sera_cuadro(int(cam_x / 6))
        p = np.array(pal, np.uint8)
        y0 = piso - 72
        for yy in range(72):
            sy = y0 + yy
            if not 0 <= sy < SH: continue
            fila = img[yy]
            m = fila != 0
            out[sy, sx:sx + 64][m] = p[fila[m]]
    return out


def fuente(t):
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(f, t) if os.path.exists(f) else ImageFont.load_default()


def hoja(zs):
    """Por zona: pantalla compuesta | plano B con sus franjas | plano A sobre gris."""
    pad, cab = 8, 18
    W = 3 * SW + 4 * pad + 170
    H = len(zs) * (SH + cab + pad) + pad + 30
    im = Image.new("RGB", (W, H), (16, 16, 24))
    d = ImageDraw.Draw(im)
    f12, f11, f16 = fuente(12), fuente(11), fuente(16)
    d.text((pad, 6), "SERA - Manikin: fondos de ejemplo por zona [propuesta]  "
           "pantalla | plano B (paralaje) | plano A (primer plano)", fill=(230, 230, 230), font=f16)
    for i, z in enumerate(zs):
        y = 30 + i * (SH + cab + pad)
        d.text((pad, y), f"{i + 1}. {z['nombre']}", fill=(255, 255, 255), font=f12)
        im.paste(Image.fromarray(pantalla(z, 96, 37)), (pad, y + cab))
        b = plano_en(z["_b"], z["_gb"], 0)[:SH, :SW]
        im.paste(Image.fromarray(a_rgb(b, z["pal_b"])), (2 * pad + SW, y + cab))
        for (y0, y1, f, dv) in z["bandas"]:
            if y0 >= SH: continue
            yy = y + cab + y0
            d.line([2 * pad + SW, yy, 2 * pad + 2 * SW, yy], fill=(255, 255, 255))
            t = f"x{f:g}" + (f" {dv:+g}/c" if dv else "")
            d.text((2 * pad + SW + 2, yy + 1), t, fill=(255, 255, 0), font=f11, stroke_width=2, stroke_fill=(0, 0, 0))
        a = plano_en(z["_a"], z["_ga"], 0)[:, :SW]
        fondo = np.full((SH, SW, 3), 60, np.uint8)
        fondo[(np.arange(SH)[:, None] // 8 + np.arange(SW)[None, :] // 8) % 2 == 0] = 72
        pa = np.array(z["pal_a"], np.uint8)
        fondo[a != 0] = pa[a[a != 0]]
        im.paste(Image.fromarray(fondo), (3 * pad + 2 * SW, y + cab))
        x = 4 * pad + 3 * SW
        info = [f"plano B: {z['_nb']} tiles", f"plano A: {z['_na']} tiles",
                f"capas en B: {len(z['bandas'])}", f"anim: {z['_dma']} B/cuadro"]
        if z["ondas"]: info.append("ondulación por línea")
        if z["agua"]: info.append("paleta de agua (línea)")
        if z["relampago"]: info.append("relámpagos")
        if z["ciclos"]: info.append("colores que ciclan")
        for k, s in enumerate(info): d.text((x, y + cab + k * 15), s, fill=(200, 200, 200), font=f11)
    im.save(os.path.join(ROOT, "docs/img/fondos_zonas.png"))


def gif(z, n, ruta):
    cuadros = []
    for k in range(120):
        t = k * 2
        cuadros.append(Image.fromarray(pantalla(z, k * 3, t)).quantize(colors=64, method=Image.Quantize.MEDIANCUT))
    cuadros[0].save(ruta, save_all=True, append_images=cuadros[1:], duration=33, loop=0, optimize=False)


# Zonas cuyo plano B va en la ROM (las que usan las salas de ahora). El resto queda con punteros NULL hasta que
# tengan salas: los 9 fondos completos pesan 244 KB sin comprimir.
EN_ROM = (1, 5)


def exportar(zs):
    os.makedirs(os.path.join(ROOT, "res/fondos"), exist_ok=True)
    res = ["# Planos B de las zonas que usan las salas. Generado por tools/fondos/fondos.py: no editar a mano."]
    h = ["/* Generado por tools/fondos/fondos.py: no editar a mano. Solo lo incluye src/fondo.c. */", "#pragma once",
         '#include "fondo.h"', '#include "fondos.h"', "", "#define FONDOS_N %d" % len(zs), ""]
    for i, z in enumerate(zs):
        n = i + 1
        for p in ("b", "a"):
            ts, mapa = z["_ts" + p], z["_map" + p]
            open(os.path.join(ROOT, f"res/fondos/z{n}_{p}_tiles.bin"), "wb").write(ts.bytes())
            open(os.path.join(ROOT, f"res/fondos/z{n}_{p}_mapa.bin"), "wb").write(
                b"".join(struct.pack(">H", int(v)) for v in mapa.flatten()))
            if n in EN_ROM and p == "b":
                res.append(f'BIN z{n}_{p}_tiles "fondos/z{n}_{p}_tiles.bin" 2 2 0 NONE FALSE')
                res.append(f'BIN z{n}_{p}_mapa "fondos/z{n}_{p}_mapa.bin" 2 2 0 NONE FALSE')
        # animaciones: un bloque por grupo, todos los cuadros seguidos
        anims = []
        blob = bytearray()
        for p in ("b", "a"):
            for gr in z["_g" + p]:
                n_t = (gr["w"] // 8) * (gr["h"] // 8)
                off = len(blob)
                for c in gr["cuadros"]:
                    t = Tileset(); t.tiles = list(tiles_de(c).reshape(-1, 8, 8))
                    blob += t.bytes()
                anims.append((p, gr["base"], n_t, len(gr["cuadros"]), gr["cada"], off))
        if blob:
            open(os.path.join(ROOT, f"res/fondos/z{n}_anim.bin"), "wb").write(bytes(blob))
            if n in EN_ROM: res.append(f'BIN z{n}_anim "fondos/z{n}_anim.bin" 2 2 0 NONE FALSE')
        nombre = z["nombre"].upper().replace("Ú", "U").replace("Í", "I").replace("Ó", "O").replace("Á", "A")
        pre = f"z{n}"
        h.append(f"static const u16 {pre}_pal_b[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in z["pal_b"]) + "};")
        h.append(f"static const u16 {pre}_pal_a[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in z["pal_a"]) + "};")
        if z["agua"]:
            for p in ("b", "a"):
                pal = tinte(z["pal_" + p], z["agua"]["f"], z["agua"]["suma"])
                h.append(f"static const u16 {pre}_agua_{p}[16] = {{" + ", ".join(f"0x{vdp(c):03X}" for c in pal) + "};")
        h.append(f"static const FondoBanda {pre}_bandas[] = {{" + ", ".join(
            f"{{{y0}, {min(y1, 256)}, {int(round(f * 256))}, {int(round(dv * 256))}}}" for (y0, y1, f, dv) in z["bandas"]) + "};")
        h.append(f"static const FondoAnim {pre}_anims[] = {{" + (", ".join(
            f"{{{1 if p == 'a' else 0}, {base}, {nt}, {nf}, {cada}, {off}}}" for (p, base, nt, nf, cada, off) in anims)
            if anims else "{0, 0, 0, 0, 0, 0}") + "};")
        cic = []
        for c in z["ciclos"]:
            for k, idx in enumerate(c["idx"]):
                cols = [vdp(paso[k]) for paso in c["pasos"]]
                cic.append((1 if c["plano"] == "A" else 0, idx, c["cada"], cols))
        for j, (p, idx, cada, cols) in enumerate(cic):
            h.append(f"static const u16 {pre}_ciclo{j}[] = {{" + ", ".join(f"0x{v:03X}" for v in cols) + "};")
        h.append(f"static const FondoCiclo {pre}_ciclos[] = {{" + (", ".join(
            f"{{{p}, {idx}, {cada}, {len(cols)}, {pre}_ciclo{j}}}" for j, (p, idx, cada, cols) in enumerate(cic))
            if cic else "{0, 0, 0, 0, NULL}") + "};")
        h.append(f"static const FondoOnda {pre}_ondas[] = {{" + (", ".join(
            f"{{{(1 if 'A' in o['plano'] else 0) | (2 if 'B' in o['plano'] else 0)}, {o['y0']}, {o['y1']}, "
            f"{int(o['amp'] * 16)}, {int(65536 / o['largo'])}, {int(o['vel'] * 65536)}}}" for o in z["ondas"])
            if z["ondas"] else "{0, 0, 0, 0, 0, 0}") + "};")
        h.append("")
        z["_c"] = dict(nombre=nombre, pre=pre, anims=len(anims), ciclos=len(cic), ondas=len(z["ondas"]),
                       anim=bool(blob) and n in EN_ROM, rom=n in EN_ROM)
    h.append("static const Fondo fondos[FONDOS_N] = {")
    for i, z in enumerate(zs):
        c = z["_c"]; p = c["pre"]
        agua = f"{z['agua']['y']}, {p}_agua_b, {p}_agua_a" if z["agua"] else "0, NULL, NULL"
        rel = f"{z['relampago']['cada']}, {z['relampago']['dur']}" if z["relampago"] else "0, 0"
        bt, bm = (f"{p}_b_tiles", f"{p}_b_mapa") if c["rom"] else ("NULL", "NULL")
        h.append(f'    {{"{c["nombre"]}", {bt}, {z["_tsb"].tiles.__len__()}, {bm}, NULL, '
                 f'{len(z["_tsa"].tiles)}, NULL, {p}_pal_b, {p}_pal_a, {p}_bandas, {len(z["bandas"])}, '
                 f'{p}_anims, {c["anims"]}, {p + "_anim" if c["anim"] else "NULL"}, {p}_ciclos, {c["ciclos"]}, '
                 f'{p}_ondas, {c["ondas"]}, {agua}, {rel}, 0}},')
    h.append("};")
    open(os.path.join(ROOT, "res/fondos.res"), "w").write("\n".join(res) + "\n")
    open(os.path.join(ROOT, "inc/fondos_gen.h"), "w").write("\n".join(h) + "\n")


def main():
    zs = []
    for i, fn in enumerate(zonas.ZONAS):
        z = fn()
        z["b"][z["b"] == 0] = 1
        z["_tsb"], z["_mapb"], z["_gb"] = armar_plano(z, "B", z["b"], 1, PRESUP_B)
        z["_tsa"], z["_mapa"], z["_ga"] = armar_plano(z, "A", z["a"], 0)
        z["_b"] = plano_desde(z["_tsb"], z["_mapb"])
        z["_a"] = plano_desde(z["_tsa"], z["_mapa"])
        assert (z["_b"] == z["b"]).all() and (z["_a"] == z["a"]).all()
        z["_nb"], z["_na"] = len(z["_tsb"].tiles), len(z["_tsa"].tiles)
        z["_dma"] = sum(len(gr["cuadros"][0].flatten()) // 2 for gr in z["_gb"] + z["_ga"])
        estado = "OK" if z["_nb"] <= PRESUP_B and z["_na"] <= PRESUP_A else "SE PASA"
        print(f"{i + 1}. {z['nombre']:24s} plano B {z['_nb']:4d} tiles  plano A {z['_na']:4d} tiles  "
              f"anim {z['_dma']:4d} B  fusionados {z['_fusB']:3d}  {estado}")
        zs.append(z)
    hoja(zs)
    exportar(zs)
    if "--sin-gif" not in sys.argv:
        for i, z in enumerate(zs):
            gif(z, i + 1, os.path.join(ROOT, f"docs/img/fondo_{i + 1}.gif"))
    return zs


if __name__ == "__main__":
    main()
