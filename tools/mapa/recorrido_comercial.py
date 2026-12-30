#!/usr/bin/env python3
"""Recorrido aprobado (25 dic) del centro comercial en salas largas: mismas 25 salas y mismos cerrojos, a otro tamaño.

Comprueba que las salas no se pisen, que las que se conectan se toquen, y que el orden de mejoras siempre deje seguir y
volver. Dibuja docs/img/recorrido_comercial.png. Uso: python3 tools/mapa/recorrido_comercial.py"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(RAIZ, "tools", "nivel1"))
from mapa import CONEXIONES, SALAS          # noqa: E402

# n: x, y, ancho, alto en pantallas
P = {1: (0, 6, 5, 1), 3: (5, 6, 5, 1), 6: (10, 2, 2, 5), 15: (12, 6, 8, 1), 16: (20, 1, 1, 6), 20: (21, 6, 3, 1),
     2: (1, 5, 4, 1), 4: (5, 5, 2, 1), 5: (7, 5, 3, 1), 11: (12, 4, 3, 2), 13: (15, 5, 1, 1), 14: (16, 5, 1, 1),
     8: (5, 3, 5, 2), 9: (4, 4, 1, 1), 10: (2, 3, 2, 2), 12: (15, 4, 5, 1), 7: (10, 1, 4, 1), 17: (21, 1, 5, 1),
     18: (21, 3, 3, 2), 19: (24, 4, 3, 1), 24: (3, 7, 7, 2), 21: (10, 7, 2, 1), 22: (12, 7, 8, 1), 23: (20, 7, 3, 1),
     25: (15, 8, 1, 3)}
NUEVAS = [(8, 5, "una_via"), (14, 15, "una_via")]          # atajos nuevos: se cae y ya no hay que dar la vuelta
HECHAS = (1, 3, 5, 6, 8, 9, 10, 11, 12, 15, 16, 21, 22, 23, 13, 18, 19)
CORTO = {2: "Ducto", 4: "Trasera", 9: "Antesala", 13: "Oficina", 14: "Cámaras", 16: "Escalera", 21: "Rampa", 25: "Montacargas"}
CAMINO = [1, 3, 6, 5, 6, 11, 12, 16, 15, 6, 8, 9, 10, 9, 8, 6, 11, 13, 11, 6, 21, 22, 23]
GRUPO = {"camino": (58, 74, 112), "vuelta": (92, 62, 104), "hecha": (46, 104, 78)}
COLOR = dict(libre=(205, 205, 205), chispa=(80, 170, 255), barrida=(255, 150, 40), desacople=(0, 230, 230), doble=(255, 225, 60),
             luz=(255, 255, 255), jefe=(255, 50, 60), esfera=(190, 125, 85), guardia=(0, 165, 160), cable=(180, 180, 255),
             terminal=(120, 255, 120), una_via=(255, 110, 200))
NOMBRE = dict(libre="libre", chispa="Chispa", barrida="Barrida", desacople="Desacople", doble="Doble salto", luz="luz (jefe)", jefe="jefe",
              esfera="Esfera", guardia="Guardia I", cable="Cable de datos", terminal="terminal", una_via="atajo de una vía")


def pared(a, b):
    """La pared que comparten dos salas: ((x0, y0), (x1, y1)) o None."""
    ax, ay, aw, ah = P[a]; bx, by, bw, bh = P[b]
    x0, x1, y0, y1 = max(ax, bx), min(ax + aw, bx + bw), max(ay, by), min(ay + ah, by + bh)
    if x0 == x1 and y1 > y0 or y0 == y1 and x1 > x0: return (x0, y0), (x1, y1)


def comprobar():
    todas = CONEXIONES + [(a, b, c, None) for a, b, c in NUEVAS]
    assert set(P) == set(SALAS)
    usadas = {}
    for n, (x, y, w, h) in P.items():
        assert w * h <= 16, f"la sala {n} pasa de 16 pantallas"
        for c in ((x + i, y + j) for i in range(w) for j in range(h)):
            assert c not in usadas, f"las salas {n} y {usadas[c]} se pisan"
            usadas[c] = n
    for a, b, c, _ in todas: assert pared(a, b), f"{a} y {b} no se tocan"
    # con lo que se tiene en cada momento: a dónde se llega, y que desde cualquier parte se pueda volver a la recarga
    da = {5: "chispa", 12: "barrida", 10: "luz", 13: "terminal"}
    tiene, orden = {"libre", "una_via", "jefe"}, []
    while True:
        ida = {n: set() for n in P}
        for a, b, c, _ in todas:
            if c in tiene: ida[a].add(b); (None if c == "una_via" else ida[b].add(a))
        def llega(s):
            v, cola = {s}, [s]
            while cola:
                for q in ida[cola.pop()] - v: v.add(q); cola.append(q)
            return v
        v = llega(1)
        for n in v: assert 1 in llega(n), f"en la sala {n} se queda atrapada con {sorted(tiene)}"
        nuevas = {da[n] for n in v if n in da} - tiene
        orden.append((sorted(nuevas), len(v)))
        if not nuevas: break
        tiene |= nuevas
    assert 23 in v, "no se llega a la salida"
    # al volver con lo de otras zonas (docs/DISENO.md): antes de cada etapa lo suyo sigue cerrado, y después se abre
    zona1 = {"libre", "una_via", "jefe", "chispa", "barrida", "luz", "terminal"}
    assert tiene == zona1, "en la zona 1 se gana algo que no es de aquí"
    otras = [({"overclock", "doble", "desacople"}, {2, 7}, {16: 17}), ({"guardia"}, {14}, {}), ({"esfera", "cable"}, {24, 25}, {})]
    antes = set(v)
    for gana, abre, desde_fuera in otras:
        assert not abre & antes, f"{abre & antes} ya estaba abierta sin {sorted(gana)}"
        tiene |= gana
        cola = list(antes) + list(desde_fuera.values()); ahora = set(cola)
        while cola:
            s = cola.pop()
            for a, b, c, _ in todas:
                if c in tiene:
                    for p, q in ((a, b),) if c == "una_via" else ((a, b), (b, a)):
                        if p == s and q not in ahora: ahora.add(q); cola.append(q)
        assert abre <= ahora, f"con {sorted(gana)} no se abre {abre - ahora}"
        antes = ahora
    assert antes == set(P), f"nunca se llega a {set(P) - antes}"
    vistos = [CAMINO[0]]
    for a, b in zip(CAMINO, CAMINO[1:]):
        assert any({a, b} == {q[0], q[1]} for q in todas), f"el camino salta de {a} a {b}"
        vistos.append(b)
    return orden, sorted(set(P) - v)


def dibujar():
    U, V, X0, Y0 = 62, 72, 30, 92
    im = Image.new("RGB", (27 * U + 60, 1100), (16, 17, 24)); d = ImageDraw.Draw(im)
    fu = lambda s, b=False: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", s)
    d.text((X0, 16), "Centro comercial en salas largas", font=fu(26, True), fill="white")
    total = sum(w * h for _, _, w, h in P.values())
    d.text((X0, 54), f"Las mismas 25 salas, a escala: 1 cuadro = 1 pantalla. De {sum(s[4] * s[5] for s in SALAS.values())} a {total} pantallas.", font=fu(16), fill=(185, 190, 205))
    px = lambda x, y: (X0 + x * U, Y0 + (y - 1) * V)
    for n, (x, y, w, h) in P.items():
        a, b = px(x, y), px(x + w, y + h)
        g = "hecha" if n in HECHAS else "camino" if n in CAMINO else "vuelta"
        d.rectangle((a[0] + 1, a[1] + 1, b[0] - 1, b[1] - 1), fill=GRUPO[g], outline=(205, 210, 225), width=2)
        for i in range(1, w): d.line((a[0] + i * U, a[1] + 3, a[0] + i * U, b[1] - 3), fill=tuple(v + 16 for v in GRUPO[g]))
        for j in range(1, h): d.line((a[0] + 3, a[1] + j * V, b[0] - 3, a[1] + j * V), fill=tuple(v + 16 for v in GRUPO[g]))
        nom = CORTO.get(n, SALAS[n][0])
        t = 12
        if w == 1 and len(nom) > 7: t = 10
        d.text((a[0] + 7, a[1] + 8), str(n), font=fu(15, True), fill="white")
        d.text((a[0] + 7, a[1] + 27), nom, font=fu(t), fill="white")
        if w > 1 or h > 1: d.text((a[0] + 7, a[1] + 44), f"{w} x {h}", font=fu(11), fill=(190, 198, 215))
    puestos = {}
    for a, b, c, *_ in CONEXIONES + NUEVAS:
        (x0, y0), (x1, y1) = pared(a, b)
        k = puestos.get((a, b), 0); puestos[a, b] = k + 1
        nueva = (a, b, c) in NUEVAS
        if x0 == x1:
            q = px(x0, y1 - 0.3 - k); r = (q[0] - 5, q[1] - 13, q[0] + 5, q[1] + 13)
        else:
            q = px((x0 + x1) / 2, y0); r = (q[0] - 13, q[1] - 5, q[0] + 13, q[1] + 5)
        if c == "una_via":
            sx = (P[b][0] > P[a][0]) - (P[b][0] < P[a][0]) if x0 == x1 else 0
            if x0 == x1: pol = [(q[0] - 8 * sx, q[1] - 11), (q[0] - 8 * sx, q[1] + 11), (q[0] + 10 * sx, q[1])]
            else: pol = [(q[0] - 12, q[1] - 7), (q[0] + 12, q[1] - 7), (q[0], q[1] + 11)]
            d.polygon(pol, fill=COLOR[c], outline="white" if nueva else (20, 20, 20))
            if nueva: d.text((q[0] + 16, q[1] - 22), "nuevo", font=fu(11, True), fill=COLOR[c])
        else: d.rectangle(r, fill=COLOR[c], outline=(20, 20, 20))
    y = px(0, 11)[1] - 92
    x = X0
    for g, t in (("hecha", "ya hecha en largo"), ("camino", "camino principal"), ("vuelta", "fuera del camino: secretos y vueltas")):
        d.rectangle((x, y, x + 18, y + 18), fill=GRUPO[g], outline="white"); d.text((x + 26, y), t, font=fu(14), fill="white"); y += 28
    y = px(0, 11)[1] + 6; x = X0
    d.text((x, y), "Puertas:", font=fu(14, True), fill="white"); x += 80
    for c, t in NOMBRE.items():
        d.rectangle((x, y + 1, x + 14, y + 15), fill=COLOR[c]); d.text((x + 20, y), t, font=fu(13), fill="white"); x += 38 + int(fu(13).getlength(t))
    y += 40
    d.text((X0, y), "Camino principal: " + " > ".join(map(str, CAMINO)), font=fu(15), fill="white")
    im = im.crop((0, 0, im.width, y + 44))
    im.save(os.path.join(RAIZ, "docs", "img", "recorrido_comercial.png"))
    return total


if __name__ == "__main__":
    print(comprobar(), dibujar())
