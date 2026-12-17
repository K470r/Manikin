#!/usr/bin/env python3
"""Diagrama de conexiones del centro comercial (zona 1) [propuesta para Edwin].

Cada celda es una pantalla de 320x224. Las salas llevan su número (ver docs/zonas/centro_comercial.md), las puertas
el color de la mejora que piden, y las flechas marcan pasos de un solo sentido o salidas a otras zonas.

Uso: python3 tools/mapa/diagrama_comercial.py [salida.png]
"""
import sys
from PIL import Image, ImageDraw, ImageFont

CW, CH = 112, 78                      # celda (proporción de una pantalla)
MX, MY = 70, 70                       # margen

FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

TIPOS = {   # color de relleno por tipo de sala
    "respiro": (54, 96, 70), "centro": (120, 84, 40), "pozo": (96, 72, 44), "pasillo": (58, 70, 96),
    "combate": (110, 52, 52), "tesoro": (120, 104, 30), "acertijo": (70, 60, 110), "jefe": (140, 30, 40),
    "secreto": (64, 64, 64), "vista": (40, 96, 110),
}
MEJ = {     # color de cada bloqueo
    "libre": (200, 200, 200), "Chispa": (90, 170, 255), "Barrida": (255, 150, 40),
    "Desacople": (0, 230, 230), "Doble salto": (255, 230, 60), "Overclock": (230, 60, 200),
    "Esfera": (150, 110, 80), "Cable de datos": (180, 180, 255), "Guardia I": (0, 160, 160),
    "Luz (jefe)": (255, 255, 255), "Jefe": (255, 40, 60),
}

# (número, nombre corto, x, y, ancho, alto, tipo)
SALAS = [
    (1, "Bodega de recarga", 0, 3, 2, 1, "respiro"),
    (2, "Ducto", 1, 2, 1, 1, "tesoro"),
    (3, "Piso de ventas", 2, 3, 2, 1, "pasillo"),
    (4, "Bodega trasera", 2, 2, 1, 1, "secreto"),
    (5, "Electrónica", 3, 2, 1, 1, "tesoro"),
    (6, "Atrio", 4, 1, 1, 3, "centro"),
    (7, "Joyería", 4, 0, 1, 1, "tesoro"),
    (8, "Juguetes y deportes", 2, 1, 2, 1, "acertijo"),
    (9, "Antesala", 1, 1, 1, 1, "respiro"),
    (10, "Vitrina principal", 0, 0, 1, 2, "jefe"),
    (11, "Patio de comidas", 5, 1, 1, 2, "combate"),
    (12, "Ferretería", 6, 1, 2, 1, "tesoro"),
    (13, "Oficina de seguridad", 6, 2, 1, 1, "respiro"),
    (14, "Sala de cámaras", 7, 2, 1, 1, "secreto"),
    (15, "Pasillo de vitrinas", 5, 3, 3, 1, "pasillo"),
    (16, "Escalera de emergencia", 8, 0, 1, 4, "pozo"),
    (17, "Azotea", 9, 0, 1, 1, "vista"),
    (18, "Cine", 9, 1, 1, 2, "combate"),
    (19, "Ducto del cine", 10, 2, 1, 1, "acertijo"),
    (20, "Entrada principal", 9, 3, 1, 1, "pasillo"),
    (21, "Rampa", 4, 4, 1, 1, "pasillo"),
    (22, "Estacionamiento", 5, 4, 3, 1, "combate"),
    (23, "Salida", 8, 4, 1, 1, "pasillo"),
    (24, "Calderas", 2, 4, 2, 1, "secreto"),
    (25, "Montacargas", 6, 5, 1, 1, "secreto"),
]

# puertas: (celda a, celda b, mejora, sentido) ; sentido: 0 ida y vuelta, 1 solo de a hacia b
PUERTAS = [
    ((1, 3), (2, 3), "libre", 0),
    ((1, 3), (1, 2), "Desacople", 0),
    ((2, 3), (2, 2), "Chispa", 0),
    ((2, 2), (1, 2), "Desacople", 0),
    ((3, 2), (3, 3), "libre", 1),            # techo roto: solo se baja
    ((3, 3), (4, 3), "libre", 0),
    ((3, 2), (4, 2), "libre", 0),
    ((3, 1), (4, 1), "libre", 0),
    ((2, 1), (1, 1), "Barrida", 0),
    ((1, 1), (0, 1), "Jefe", 0),
    ((4, 1), (4, 0), "Doble salto", 0),
    ((4, 1), (5, 1), "libre", 0),
    ((4, 2), (5, 2), "libre", 0),
    ((4, 3), (5, 3), "libre", 0),
    ((5, 1), (6, 1), "libre", 0),
    ((5, 2), (6, 2), "Luz (jefe)", 0),
    ((6, 2), (7, 2), "Guardia I", 0),
    ((7, 1), (8, 1), "libre", 1),            # sale de la ferretería a la escalera: atajo
    ((7, 3), (8, 3), "libre", 0),
    ((9, 0), (8, 0), "libre", 1),            # la azotea abre hacia la escalera
    ((8, 1), (9, 1), "Luz (jefe)", 0),
    ((8, 2), (9, 2), "Luz (jefe)", 0),
    ((9, 2), (10, 2), "Barrida", 0),
    ((8, 3), (9, 3), "libre", 0),
    ((4, 3), (4, 4), "Luz (jefe)", 0),
    ((4, 4), (5, 4), "libre", 0),
    ((7, 4), (8, 4), "libre", 0),
    ((2, 3), (2, 4), "Esfera", 0),
    ((3, 4), (4, 4), "libre", 1),            # rejilla que se abre desde las calderas
    ((6, 5), (6, 4), "Cable de datos", 1),   # el montacargas sube desde el magma
]

# salidas a otras zonas: (celda, lado, texto, mejora)
SALIDAS = [
    ((8, 4), "e", "Ciudad (camino principal)", "libre"),
    ((10, 2), "e", "Ciudad (por el ducto)", "Barrida"),
    ((9, 3), "e", "Ciudad: se abre desde allá", "Overclock"),
    ((9, 0), "e", "Azoteas de la ciudad", "Doble salto"),
    ((6, 5), "s", "Cavernas de magma", "Cable de datos"),
]

# marcas en las salas: (celda, texto, color)
MARCAS = [
    ((1, 2), "F1", (255, 80, 200)), ((3, 2), "Chispa", MEJ["Chispa"]), ((7, 1), "Barrida", MEJ["Barrida"]),
    ((4, 0), "Celda", (120, 255, 120)), ((2, 4), "Celda", (120, 255, 120)), ((2, 2), "Mapa", (220, 220, 220)),
    ((7, 2), "Mapa 1+2", (220, 220, 220)), ((0, 0), "JEFE", (255, 80, 90)), ((6, 2), "Terminal", (220, 220, 220)),
    ((0, 3), "Inicio", (120, 255, 255)), ((9, 0), "Vista", (220, 220, 220)),
]

PISOS = ["Azotea", "Piso 2", "Piso 1", "Planta baja", "Sótano", "Sótano 2"]


def celda(x, y):
    return MX + x * CW, MY + y * CH


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/diagrama_comercial.png"
    W, H = MX * 2 + 11 * CW + 200, MY * 2 + 6 * CH + 150
    im = Image.new("RGB", (W, H), (18, 18, 24))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FUENTE, 11); fb = ImageFont.truetype(NEGRITA, 13); ft = ImageFont.truetype(NEGRITA, 18)
    d.text((MX, 18), "Centro comercial (zona 1): diagrama de conexiones [propuesta]", font=ft, fill=(240, 240, 240))
    for j, p in enumerate(PISOS):
        d.text((8, MY + j * CH + CH // 2 - 6), p, font=f, fill=(150, 150, 160))
    for (n, nom, x, y, w, h, tipo) in SALAS:
        x0, y0 = celda(x, y)
        d.rectangle([x0 + 3, y0 + 3, x0 + w * CW - 3, y0 + h * CH - 3], fill=TIPOS[tipo], outline=(220, 220, 220), width=2)
        for i in range(1, w):
            d.line([x0 + i * CW, y0 + 6, x0 + i * CW, y0 + h * CH - 6], fill=(255, 255, 255, 60), width=1)
        for j in range(1, h):
            d.line([x0 + 6, y0 + j * CH, x0 + w * CW - 6, y0 + j * CH], fill=(90, 90, 90), width=1)
        d.text((x0 + 8, y0 + 6), str(n), font=fb, fill=(255, 255, 255))
        lineas, cur = [], ""
        for pal in nom.split():
            prueba = (cur + " " + pal).strip()
            if d.textlength(prueba, font=f) > w * CW - 16 and cur:
                lineas.append(cur); cur = pal
            else:
                cur = prueba
        lineas.append(cur)
        for k, l in enumerate(lineas):
            d.text((x0 + 8, y0 + 22 + k * 13), l, font=f, fill=(235, 235, 235))
    for ((cx, cy), txt, col) in MARCAS:
        x0, y0 = celda(cx, cy)
        d.text((x0 + 8, y0 + CH - 22), txt, font=fb, fill=col)
    for (a, b, mej, sentido) in PUERTAS:
        ax, ay = celda(*a); bx, by = celda(*b)
        col = MEJ[mej]
        if a[1] == b[1]:            # puerta en pared vertical
            px = max(ax, bx); py = ay + CH // 2
            d.rectangle([px - 5, py - 9, px + 5, py + 9], fill=col, outline=(0, 0, 0))
            if sentido:
                s = 1 if bx > ax else -1
                d.polygon([(px + s * 14, py), (px + s * 6, py - 6), (px + s * 6, py + 6)], fill=col)
        else:                       # paso en piso o techo
            py = max(ay, by); px = ax + CW // 2
            d.rectangle([px - 9, py - 5, px + 9, py + 5], fill=col, outline=(0, 0, 0))
            if sentido:
                s = 1 if by > ay else -1
                d.polygon([(px, py + s * 14), (px - 6, py + s * 6), (px + 6, py + s * 6)], fill=col)
    for ((cx, cy), lado, txt, mej) in SALIDAS:
        x0, y0 = celda(cx, cy); col = MEJ[mej]
        if lado == "e":
            px, py = x0 + CW, y0 + CH // 2
            d.line([px, py, px + 26, py], fill=col, width=3)
            d.polygon([(px + 34, py), (px + 24, py - 6), (px + 24, py + 6)], fill=col)
            d.text((px + 38, py - 7), txt, font=f, fill=col)
        else:
            px, py = x0 + CW // 2, y0 + CH
            d.line([px, py, px, py + 20], fill=col, width=3)
            d.polygon([(px, py + 28), (px - 6, py + 18), (px + 6, py + 18)], fill=col)
            d.text((px + 10, py + 12), txt, font=f, fill=col)
    # leyendas
    ly = MY + 6 * CH + 30
    d.text((MX, ly), "Tipos de sala:", font=fb, fill=(230, 230, 230))
    x = MX + 110
    for t, c in TIPOS.items():
        d.rectangle([x, ly + 2, x + 14, ly + 14], fill=c, outline=(200, 200, 200)); d.text((x + 18, ly), t, font=f, fill=(220, 220, 220)); x += 100
    ly += 26
    d.text((MX, ly), "Puertas (lo que piden):", font=fb, fill=(230, 230, 230))
    x = MX + 170
    for t, c in MEJ.items():
        d.rectangle([x, ly + 2, x + 14, ly + 14], fill=c, outline=(0, 0, 0)); d.text((x + 18, ly), t, font=f, fill=(220, 220, 220))
        x += 30 + int(d.textlength(t, font=f))
    ly += 26
    d.text((MX, ly), "Flecha en una puerta: paso de un solo sentido (atajo). F1: fragmento de código. "
           "Luz (jefe): se abre cuando el jefe cae y vuelve la luz.", font=f, fill=(200, 200, 200))
    im.save(out)
    print("listo", out, len(SALAS), "salas,", sum(s[4] * s[5] for s in SALAS), "pantallas")


if __name__ == "__main__":
    main()
