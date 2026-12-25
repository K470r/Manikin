#!/usr/bin/env python3
"""Mapa del mundo de SERA - Manikin [propuesta para que Edwin la revise].

Dibuja docs/img/mapa_mundo.png: un corte del planeta, de la superficie al centro, con las 9 zonas que pidió Edwin.
Cada cuadrito es una pantalla de 320x224. La forma de las salas es un esquema (sale de un trazado aleatorio con
semilla fija dentro del área de cada zona); lo que importa es el tamaño de cada zona, por dónde se pasa de una a
otra y qué mejora abre cada paso. Además imprime el cálculo de ROM del mapa.

Uso: python3 tools/mundo/mapa_mundo.py
"""
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
C = 14          # píxeles por pantalla en el dibujo
MW, MH = 60, 44  # tamaño del mundo en pantallas

# Zonas en el orden de Edwin. area = (x0, y0, x1, y1) en pantallas; n = pantallas propuestas.
ZONAS = [
    # nombre,                 color,          area,              n
    ("Centro comercial",      (214, 170, 92), (1, 3, 10, 10),    32),
    ("Ciudad destruida",      (170, 120, 110), (11, 1, 27, 9),   46),
    ("Base militar destruida", (120, 140, 100), (28, 2, 43, 10), 42),
    ("Selva",                 (70, 170, 80),  (44, 1, 59, 11),   46),
    ("Cuevas",                (150, 120, 170), (42, 12, 59, 20), 40),
    ("Cuevas inundadas",      (70, 130, 200), (18, 13, 41, 21),  42),
    ("Cavernas de magma",     (220, 90, 50),  (1, 15, 19, 27),   40),
    ("Núcleo abisal",         (120, 70, 160), (12, 27, 47, 35),  44),
    ("Nave nodriza",          (80, 220, 200), (22, 36, 37, 43),  32),
]

# Entradas y salidas de cada zona (en pantallas) y pasos entre zonas.
# tipo: "camino" = paso principal (en orden), "atajo" = se abre desde el otro lado, "dron" = vuelta con la cabeza.
PASOS = [
    # (de, a, celda_a, celda_b, tipo, qué lo abre)
    (0, 1, (10, 7), (11, 7), "camino", "Jefe del centro comercial: abre el estacionamiento"),
    (1, 2, (27, 5), (28, 5), "camino", "Desacople: la cabeza alcanza el panel del portón"),
    (2, 3, (43, 8), (44, 8), "camino", "Granizo: cohetes rompen el muro sellado"),
    (3, 4, (52, 11), (52, 12), "camino", "Esfera: sumidero entre raíces del árbol hueco"),
    (4, 5, (42, 17), (41, 17), "camino", "Bajar al agua (sin traje SERA va lenta)"),
    (5, 6, (18, 19), (19, 19), "camino", "Lastre: la corriente del fondo solo se cruza con traje"),
    (6, 7, (12, 27), (12, 28), "camino", "Refrigerante: el lago de magma deja de dañar"),
    (7, 8, (29, 35), (29, 36), "camino", "Fase: atravesar la membrana de la nave"),
    (5, 1, (20, 13), (20, 9), "atajo", "Desagüe: se abre desde abajo con Lastre"),
    (6, 0, (5, 15), (5, 10), "atajo", "Montacargas de servicio: se enciende con Cable de datos"),
    (7, 2, (36, 27), (36, 10), "atajo", "Pozo del ascensor militar: se abre con Ancla"),
    # caminos alternativos: otra ruta entre zonas, bloqueada hasta tener la mejora
    (0, 1, (10, 4), (11, 4), "alterno", "Ducto del cine: Barrida"),
    (1, 5, (24, 9), (24, 13), "alterno", "Cuevas inundadas: Lastre"),
    (2, 4, (42, 10), (43, 12), "alterno", "Silo de misiles: Salto sierra corta la reja"),
    (3, 4, (57, 11), (57, 12), "alterno", "Río bajo las raíces: Lanza"),
    (4, 7, (46, 20), (46, 27), "alterno", "Grieta profunda: Ancla"),
    (6, 7, (3, 27), (13, 28), "alterno", "Río de lava: Refrigerante"),
    # secretos: salas escondidas con Celdas, guardia o atajos; también se abren con una mejora
    (0, 0, (2, 4), (2, 3), "secreto", "Bodega tras la pared falsa: Chispa"),
    (1, 1, (12, 2), (12, 1), "secreto", "Azotea: Adherentes (rebote en pared)"),
    (2, 2, (30, 9), (30, 10), "secreto", "Búnker bajo la pista: Granizo"),
    (3, 3, (59, 4), (59, 3), "secreto", "Nido en la copa: Cable de datos"),
    (5, 5, (33, 21), (34, 21), "secreto", "Gruta sin aire: Esfera"),
    (7, 7, (40, 34), (41, 35), "secreto", "Cámara del eco: Fase"),
    (8, 8, (36, 42), (37, 42), "secreto", "Bodega de la nave: Overclock"),
]

# Mejoras [propuesta]: zona, celda aproximada, nombre.
MEJORAS = [
    (0, (3, 8), "Chispa"), (0, (7, 5), "Barrida"),
    (1, (15, 3), "Overclock"), (1, (23, 7), "Desacople"), (1, (13, 8), "Celda"),
    (2, (31, 4), "Granizo"), (2, (39, 8), "Adherentes"), (2, (35, 3), "Guardia I"),
    (3, (47, 3), "Esfera"), (3, (56, 6), "Cable de datos"), (3, (50, 9), "Salto sierra"),
    (4, (46, 14), "Lanza"), (4, (56, 18), "Guardia II"),
    (5, (30, 16), "Lastre"), (5, (24, 20), "Celda"),
    (6, (8, 21), "Refrigerante"), (6, (15, 25), "Ancla"),
    (7, (22, 31), "Fase"), (7, (42, 30), "Celda"),
    (8, (29, 40), "Corona de enlace"),
]
# Vueltas con la cabeza dron: el cuerpo se queda atrás y la cabeza vuela más allá de lo que alcanza al principio.
VUELTAS = [
    (0, (8, 4), "Sala de seguridad: cámaras (revela el mapa)", "Guardia I"),
    (1, (17, 2), "Subestación: enciende el desagüe", "Guardia II"),
    (2, (41, 4), "Armería: Celda de batería", "Guardia II"),
    (3, (58, 2), "Torre de radio: viaje rápido", "Guardia I"),
]
GUARDADOS = [(0, (2, 9)), (1, (19, 5)), (2, (33, 7)), (3, (48, 6)), (4, (50, 16)), (5, (26, 17)),
             (6, (10, 19)), (7, (26, 30)), (8, (26, 38))]


def trazar(zona, idx):
    """Celdas ocupadas por la zona: caminos aleatorios dentro de su área que pasan por sus puntos clave."""
    x0, y0, x1, y1 = zona[2]
    n = zona[3]
    rnd = random.Random(1000 + idx)
    clave = [p[2] for p in PASOS if p[0] == idx] + [p[3] for p in PASOS if p[1] == idx]
    clave += [m[1] for m in MEJORAS if m[0] == idx] + [v[1] for v in VUELTAS if v[0] == idx]
    clave += [g[1] for g in GUARDADOS if g[0] == idx]
    clave = [c for c in clave if x0 <= c[0] <= x1 and y0 <= c[1] <= y1]
    cel = set()
    # une los puntos clave con caminos en L, primero horizontal (pasillos) y luego vertical (pozos)
    pts = sorted(clave, key=lambda c: (c[0], c[1]))
    for a, b in zip(pts, pts[1:]):
        x, y = a
        cel.add((x, y))
        while x != b[0]:
            x += 1 if b[0] > x else -1; cel.add((x, y))
        while y != b[1]:
            y += 1 if b[1] > y else -1; cel.add((x, y))
    # ramas hasta llegar a n pantallas
    lista = sorted(cel)
    while len(cel) < n:
        x, y = rnd.choice(lista)
        dx, dy = rnd.choice([(1, 0), (-1, 0), (1, 0), (-1, 0), (0, 1), (0, -1)])
        for _ in range(rnd.randint(1, 2)):
            x, y = x + dx, y + dy
            if not (x0 <= x <= x1 and y0 <= y <= y1) or len(cel) >= n: break
            if (x, y) not in cel: cel.add((x, y)); lista.append((x, y))
    return cel


def salas(cel, idx):
    """Agrupa las celdas en salas: tramos horizontales de 1 a 4 pantallas y algunos pozos de 2 o 3."""
    rnd = random.Random(2000 + idx)
    libres = set(cel)
    out = []
    for (x, y) in sorted(cel, key=lambda c: (c[1], c[0])):
        if (x, y) not in libres: continue
        if rnd.random() < 0.25 and (x, y + 1) in libres:
            alto = 2 + (rnd.random() < 0.4 and (x, y + 2) in libres)
            grupo = [(x, y + k) for k in range(alto)]
        else:
            largo = 1
            while largo < rnd.choice([1, 2, 3, 4]) and (x + largo, y) in libres: largo += 1
            grupo = [(x + k, y) for k in range(largo)]
        for g in grupo: libres.discard(g)
        out.append(grupo)
    return out


def fuente(t):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, t)
    return ImageFont.load_default()


def main():
    M = 20
    LEY = 900
    W, H = MW * C + 2 * M + LEY, MH * C + 2 * M + 120
    im = Image.new("RGB", (W, H), (14, 14, 22))
    d = ImageDraw.Draw(im)
    f10, f12, f14, f18 = fuente(10), fuente(12), fuente(14), fuente(18)
    def px(c): return (M + c[0] * C, M + 30 + c[1] * C)

    # corte del planeta: cielo arriba, capas de roca más calientes hacia el centro
    top = M + 30
    capa = Image.new("RGB", (MW * C, MH * C), (34, 28, 30))
    dc = ImageDraw.Draw(capa)
    dc.rectangle([0, 0, MW * C, 12 * C], fill=(30, 26, 44))
    cx, cy = MW * C // 2, MH * C + 2 * C
    for r, col in ((40, (44, 32, 30)), (30, (58, 36, 30)), (20, (74, 38, 30)), (12, (96, 42, 34))):
        dc.ellipse([cx - r * C * 1.6, cy - r * C, cx + r * C * 1.6, cy + r * C], fill=col)
    im.paste(capa, (M, top))
    d.text((M, M - 4), "SERA - Manikin: mapa del mundo [propuesta]   1 cuadrito = 1 pantalla (320x224)", fill=(230, 230, 230), font=f18)
    d.line([M, top + 12 * C, M + MW * C, top + 12 * C], fill=(90, 80, 60), width=1)
    d.text((M + 4, top + 12 * C + 2), "superficie", fill=(150, 140, 120), font=f10)

    total = 0
    for i, z in enumerate(ZONAS):
        cel = trazar(z, i)
        total += len(cel)
        oscuro = tuple(v // 3 for v in z[1])
        for grupo in salas(cel, i):
            xs = [g[0] for g in grupo]; ys = [g[1] for g in grupo]
            a = px((min(xs), min(ys))); b = px((max(xs) + 1, max(ys) + 1))
            d.rectangle([a[0], a[1], b[0] - 1, b[1] - 1], fill=z[1], outline=oscuro)
        x0, y0, _, _ = z[2]
        p = px((x0, y0))
        d.text((p[0] + 1, p[1] - 13), f"{i + 1}. {z[0]} ({len(cel)})", fill=(240, 240, 240), font=f12,
               stroke_width=2, stroke_fill=(0, 0, 0))
        z_cel = cel
        ZONAS[i] = z + (z_cel,)

    def centro(c): p = px(c); return (p[0] + C // 2, p[1] + C // 2)
    for (a, b, ca, cb, tipo, _) in PASOS:
        col = {"camino": (255, 255, 255), "atajo": (255, 210, 60), "alterno": (120, 255, 120),
               "secreto": (255, 90, 220)}[tipo]
        pa, pb = centro(ca), centro(cb)
        if tipo != "camino":
            n = 12 if tipo != "secreto" else 6
            for k in range(n):
                if k % 2 == 0:
                    t0, t1 = k / n, (k + 1) / n
                    d.line([pa[0] + (pb[0] - pa[0]) * t0, pa[1] + (pb[1] - pa[1]) * t0,
                            pa[0] + (pb[0] - pa[0]) * t1, pa[1] + (pb[1] - pa[1]) * t1], fill=col, width=3)
            if tipo == "secreto":
                d.ellipse([pb[0] - 4, pb[1] - 4, pb[0] + 4, pb[1] + 4], outline=col, width=2)
        else:
            d.line([pa, pb], fill=col, width=4)
            d.ellipse([pb[0] - 4, pb[1] - 4, pb[0] + 4, pb[1] + 4], fill=col)
    for k, (zi, c, nombre) in enumerate(MEJORAS):
        p = centro(c)
        d.polygon([(p[0], p[1] - 6), (p[0] + 6, p[1]), (p[0], p[1] + 6), (p[0] - 6, p[1])], fill=(255, 255, 255),
                  outline=(0, 0, 0))
        d.text((p[0] - 3, p[1] - 6), chr(ord("a") + k), fill=(0, 0, 0), font=f10)
    for k, (zi, c, _, _) in enumerate(VUELTAS):
        p = centro(c)
        d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=(60, 230, 240), outline=(0, 0, 0))
        d.text((p[0] - 3, p[1] - 6), str(k + 1), fill=(0, 0, 0), font=f10)
    for zi, c in GUARDADOS:
        p = centro(c)
        d.rectangle([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=(60, 200, 255), outline=(0, 40, 80))
    p = centro((2, 9))
    d.text((p[0] + 8, p[1] - 2), "INICIO", fill=(255, 255, 255), font=f12, stroke_width=2, stroke_fill=(0, 0, 0))

    # leyenda
    lx, ly = M + MW * C + 20, M + 30
    d.text((lx, ly), "Mejoras (rombos) [nombres provisionales]", fill=(255, 255, 255), font=f14); ly += 20
    for k, (zi, c, nombre) in enumerate(MEJORAS):
        d.text((lx, ly), f"{chr(ord('a') + k)}  {nombre}  ({ZONAS[zi][0]})", fill=ZONAS[zi][1], font=f12); ly += 15
    ly += 8
    d.text((lx, ly), "Vueltas con la cabeza dron (círculos)", fill=(255, 255, 255), font=f14); ly += 20
    for k, (zi, c, que, req) in enumerate(VUELTAS):
        d.text((lx, ly), f"{k + 1}  {que}  [{req}]", fill=(60, 230, 240), font=f12); ly += 15
    ly += 8
    d.text((lx, ly), "cuadro azul: toma de red (guardar y recargar)", fill=(60, 200, 255), font=f12); ly += 15
    d.text((lx, ly), f"Total: {total} pantallas", fill=(255, 255, 255), font=f14)
    lx, ly = lx + 430, M + 30
    cols = {"camino": (255, 255, 255), "atajo": (255, 210, 60), "alterno": (120, 255, 120), "secreto": (255, 90, 220)}
    titulos = {"camino": "Recorrido principal (línea blanca)", "atajo": "Atajos de vuelta (punteado amarillo)",
               "alterno": "Caminos alternativos (punteado verde)", "secreto": "Secretos (punteado rosa)"}
    for tipo in ("camino", "atajo", "alterno", "secreto"):
        d.text((lx, ly), titulos[tipo], fill=(255, 255, 255), font=f14); ly += 20
        for (a, b, _, _, t, que) in PASOS:
            if t != tipo: continue
            sig = "->" if t in ("camino", "alterno") else "<-" if t == "atajo" else "  "
            zz = f"{a + 1}{sig}{b + 1}" if t != "secreto" else f"{a + 1}"
            d.text((lx, ly), f"{zz}  {que}", fill=cols[t], font=f12); ly += 15
        ly += 8
    d.text((lx, ly), "Cada paso bloqueado se abre con la mejora\nque nombra; sin ella no se puede pasar.",
           fill=(200, 200, 200), font=f12)
    d.text((M, top + MH * C + 8), "Corte del planeta: la superficie arriba y la nave nodriza en el centro.\n"
           "La forma de las salas es un esquema; el tamaño, los pasos y las mejoras son la propuesta.", fill=(170, 170, 170), font=f12)

    os.makedirs(os.path.join(ROOT, "docs/img"), exist_ok=True)
    im.save(os.path.join(ROOT, "docs/img/mapa_mundo.png"))

    # cálculo de ROM del mapa (ver DISENO.md, "Tamaño del mundo")
    meta = 20 * 14            # bloques de 16x16 por pantalla, 1 byte cada uno
    obj = 64                  # objetos, enemigos y puertas por pantalla (estimado)
    print(f"pantallas: {total}")
    for z in ZONAS: print(f"  {z[0]}: {len(z[4])}")
    print(f"mapa: {total} x ({meta} + {obj}) = {total * (meta + obj) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
