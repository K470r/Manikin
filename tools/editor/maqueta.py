#!/usr/bin/env python3
"""Imagen fija de cómo se vería el editor de mundos (para el visto bueno de Edwin antes de construirlo).
Usa los recursos reales del repo: el plano A trazado de la ferretería, su cuadrícula, puertas y cosas,
los sprites aprobados y el plano de la zona 1.  Uso: python3 tools/editor/maqueta.py salida.png"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "nivel1"))
import salas as S
from mapa import SALAS, CONEXIONES, PW, PH

F = "/usr/share/fonts/truetype/dejavu/"
def fnt(t, b=False): return ImageFont.truetype(F + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"), t)
f11, f12, f13, f14, f16, f20 = fnt(11), fnt(12), fnt(13), fnt(14), fnt(16, True), fnt(20, True)
fb12, fb13 = fnt(12, True), fnt(13, True)

BG, PANEL, PANEL2, LINE = (24, 27, 33), (34, 38, 46), (44, 49, 59), (64, 70, 82)
TXT, TXT2, ACC, CIAN = (226, 230, 236), (150, 158, 172), (255, 176, 59), (64, 220, 230)
CERR = {"libre": (120, 200, 120), "una_via": (230, 220, 90), "chispa": (255, 140, 40), "barrida": (90, 170, 255),
        "luz": (255, 80, 80), "jefe": (220, 40, 40), "terminal": (180, 120, 255), "desacople": (64, 220, 230),
        "guardia": (240, 240, 240), "cable": (255, 120, 200), "esfera": (160, 255, 200), "doble": (200, 200, 120)}

W, H = 1600, 960
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)

def boton(x, y, w, h, txt, on=False, prim=False, font=f12):
    col = ACC if prim else (PANEL2 if not on else (58, 92, 120))
    d.rounded_rectangle((x, y, x + w, y + h), 5, fill=col, outline=LINE if not prim else None)
    tw = d.textlength(txt, font=font)
    d.text((x + (w - tw) / 2, y + (h - font.size) / 2 - 1), txt, font=font, fill=(20, 20, 20) if prim else TXT)

def sprite(nombre, ancho_t):
    if nombre.startswith("en_"):            # la imagen fija: la hoja del juego trae todas las poses
        e = {"en_terrestre": "rastreador_terrestre"}.get(nombre, nombre[3:])
        return Image.open(os.path.join(ROOT, "docs", "img", "enemigos", f"enemigo_{e}.png")).convert("RGBA")
    s = Image.open(os.path.join(ROOT, "res", "sprite", nombre + ".png"))
    pal = s.getpalette(); s = s.crop((0, 0, ancho_t * 8, s.height))
    rgba = s.convert("RGBA"); px = rgba.load(); idx = s.load()
    for yy in range(s.height):
        for xx in range(s.width):
            if idx[xx, yy] % 16 == 0: px[xx, yy] = (0, 0, 0, 0)
    return rgba

# ---- barra de arriba ----
d.rectangle((0, 0, W, 48), fill=(16, 18, 22))
d.text((16, 13), "Editor de mundos", font=f20, fill=TXT)
d.text((222, 18), "SERA - Manikin", font=f13, fill=TXT2)
d.rounded_rectangle((330, 10, 560, 38), 5, fill=PANEL2, outline=LINE)
d.text((342, 16), "Zona 1 · Centro comercial   ▾", font=f13, fill=TXT)
for i, t in enumerate(["Deshacer", "Rehacer"]): boton(580 + i * 86, 10, 78, 28, t)
x = W - 16
for t, w, p in [("Probar en el emulador", 170, True), ("Compilar ROM", 120, False), ("Trazar arte", 104, False),
                ("Guardar", 80, False)]:
    x -= w; boton(x, 10, w, 28, t, prim=p); x -= 8

# ---- panel izquierdo: herramientas, bloques, enemigos, objetos ----
d.rectangle((0, 48, 248, H), fill=PANEL)
y = 60
d.text((14, y), "HERRAMIENTAS", font=fb12, fill=TXT2); y += 22
herr = ["Pincel", "Rectángulo", "Borrar", "Mover", "Puerta", "Inicio"]
for i, t in enumerate(herr):
    boton(14 + (i % 3) * 76, y + (i // 3) * 32, 70, 26, t, on=(t == "Rectángulo"), font=f11)
y += 74
d.text((14, y), "BLOQUES DE LA ZONA", font=fb12, fill=TXT2); y += 22
arte = Image.open(os.path.join(ROOT, "res", "gfx", "n1_ferreteria.png")).convert("RGB")
s12 = S.todas()[12]
_todas = S.todas()
_artes = {}
def _arte(n):
    if n not in _artes:
        _artes[n] = Image.open(os.path.join(ROOT, "res", "gfx", "n1_" + SALAS[n][1].lower() + ".png")).convert("RGB")
    return _artes[n]
def muestra(ch):
    """El trozo más claro del arte trazado donde aparece ese bloque (3x3 tiles, o 1x3 si es delgado)."""
    mejor, brillo = None, -1
    for n, sa in _todas.items():
        g = sa.g; a = None
        for (hh, ww) in ((3, 3), (1, 3)):
            for r in range(0, g.shape[0] - hh + 1):
                for c in range(0, g.shape[1] - ww + 1):
                    if (g[r:r + hh, c:c + ww] == ch).all():
                        if a is None: a = _arte(n)
                        cr = a.crop((c * 8, r * 8, c * 8 + ww * 8, r * 8 + hh * 8))
                        b = sum(cr.convert("L").getdata()) / (cr.width * cr.height)
                        if b > brillo: mejor, brillo = cr, b
            if mejor is not None and hh == 3: break
    if mejor is None: return None
    if mejor.height < 24:
        t = Image.new("RGB", (24, 24), (10, 10, 14)); t.paste(mejor, (0, 8)); mejor = t
    return mejor.resize((36, 36), Image.NEAREST)
bloques = [("#", "Concreto"), ("=", "Losa de piso"), ("-", "Plataforma"), ("x", "Escombro"),
           ("v", "Mostrador"), ("e", "Escalera"), ("c", "Auto"), ("b", "Butacas"), ("d", "Lám. ducto"),
           (".", "Vacío")]
for i, (ch, nom) in enumerate(bloques):
    cx, cy = 14 + (i % 2) * 114, y + (i // 2) * 46
    sel = ch == "-"
    d.rounded_rectangle((cx, cy, cx + 108, cy + 42), 4, fill=(58, 92, 120) if sel else PANEL2,
                        outline=ACC if sel else LINE, width=2 if sel else 1)
    m = muestra(ch)
    if m: im.paste(m, (cx + 3, cy + 3))
    else: d.rectangle((cx + 3, cy + 3, cx + 39, cy + 39), fill=(10, 10, 14))
    d.text((cx + 44, cy + 6), nom, font=f11, fill=TXT); d.text((cx + 44, cy + 22), f"'{ch}'", font=f11, fill=TXT2)
y += 5 * 46 + 10
d.text((14, y), "ENEMIGOS APROBADOS", font=fb12, fill=TXT2); y += 22
ens = [("en_rastreador", 9, "Rastreador"), ("en_terrestre", 9, "R. terrestre"), ("en_roedor", 9, "Roedor"),
       ("en_maniqui", 5, "Maniquí pos."), ("en_vaina", 6, "Vaina"), ("en_soldado", 8, "Soldado")]
for i, (f, t, nom) in enumerate(ens):
    cx, cy = 14 + (i % 3) * 76, y + (i // 3) * 84
    d.rounded_rectangle((cx, cy, cx + 70, cy + 78), 4, fill=PANEL2, outline=LINE)
    sp = sprite(f, t); k = min(62 / sp.width, 56 / sp.height)
    sp = sp.resize((max(1, int(sp.width * k)), max(1, int(sp.height * k))), Image.NEAREST)
    im.paste(sp, (cx + 35 - sp.width // 2, cy + 60 - sp.height), sp)
    d.text((cx + 35 - d.textlength(nom, font=f11) / 2, cy + 62), nom, font=f11, fill=TXT)
y += 2 * 84 + 8
d.text((14, y), "OBJETOS Y PELIGROS", font=fb12, fill=TXT2); y += 22
objs = [("ob_fragmento", 2, "Fragmento"), ("ob_celda", 2, "Celda"), ("ob_chispa", 2, "Chispa"),
        ("ob_barrida", 2, "Barrida"), ("ob_vapor", 2, "Vapor"), (None, 0, "Pedestal"), (None, 0, "Directorio"),
        (None, 0, "Terminal"), (None, 0, "Cable pelado"), (None, 0, "Ventilador"), (None, 0, "Salida"),
        (None, 0, "Jefe")]
for i, (f, t, nom) in enumerate(objs):
    cx, cy = 14 + (i % 3) * 76, y + (i // 3) * 30
    d.rounded_rectangle((cx, cy, cx + 70, cy + 26), 4, fill=PANEL2, outline=LINE)
    if f:
        sp = sprite(f, t); k = 20 / max(sp.width, sp.height)
        sp = sp.resize((max(1, int(sp.width * k)), max(1, int(sp.height * k))), Image.NEAREST)
        im.paste(sp, (cx + 4, cy + 3 + (20 - sp.height) // 2), sp); tx = cx + 26
    else: tx = cx + 6
    d.text((tx, cy + 6), nom, font=fnt(10), fill=TXT)

# ---- centro: la sala ----
X0, Y0 = 264, 60
d.text((X0, Y0), "Sala 12 · Ferretería", font=f16, fill=TXT)
d.text((X0 + 180, Y0 + 3), "2 x 1 pantallas · 80 x 28 tiles", font=f12, fill=TXT2)
xx = X0 + 1032
for t, on in [("Cosas", True), ("Rejilla", True), ("Colisión", True), ("Arte", True)]:
    w = int(d.textlength(t, font=f12)) + 26; xx -= w; boton(xx, Y0 - 2, w, 24, ("✓ " if on else "") + t, on=on)
    xx -= 6
K = 1.6
RX, RY = X0, Y0 + 32
sala = arte.resize((int(640 * K), int(224 * K)), Image.NEAREST)
ov = Image.new("RGBA", sala.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
g = s12.g
for r in range(g.shape[0]):
    for c in range(g.shape[1]):
        if g[r, c] != ".":
            o.rectangle((c * 8 * K, r * 8 * K, (c + 1) * 8 * K - 1, (r + 1) * 8 * K - 1), fill=(255, 60, 60, 46))
for c in range(81): o.line((c * 8 * K, 0, c * 8 * K, sala.height), fill=(255, 255, 255, 22))
for r in range(29): o.line((0, r * 8 * K, sala.width, r * 8 * K), fill=(255, 255, 255, 22))
o.line((320 * K, 0, 320 * K, sala.height), fill=(255, 255, 255, 120), width=2)
o.text((320 * K + 6, 4), "pantalla 2", font=f11, fill=(255, 255, 255, 160))
o.text((6, 4), "pantalla 1", font=f11, fill=(255, 255, 255, 160))
# rectángulo que se está dibujando (plataforma nueva)
r0, c0, c1 = 9, 56, 66
o.rectangle((c0 * 8 * K, r0 * 8 * K, (c1 + 1) * 8 * K, (r0 + 1) * 8 * K), fill=(255, 176, 59, 90),
            outline=(255, 176, 59, 255), width=2)
o.text((c0 * 8 * K, (r0 - 2) * 8 * K), "plataforma nueva · 11 x 1", font=f11, fill=(255, 210, 120, 255))
sala = Image.alpha_composite(sala.convert("RGBA"), ov)
# puertas
dd = ImageDraw.Draw(sala)
for i, p in enumerate(s12.puertas()):
    a0, a1, b0, b1 = s12.hueco(i, p); col = CERR[p["cerrojo"]]
    dd.rectangle((b0 * 8 * K, a0 * 8 * K, (b1 + 1) * 8 * K - 1, (a1 + 1) * 8 * K - 1), outline=col, width=3)
    dest = SALAS[p["destino"]][0]
    lbl = f"→ {dest} ({p['cerrojo'].replace('_', ' ')})" if p["lado"] == "der" else f"← {dest}"
    tx = b0 * 8 * K + (-d.textlength(lbl, font=f11) - 6 if p["lado"] == "der" else 26)
    dd.rectangle((tx - 3, a0 * 8 * K - 18, tx + d.textlength(lbl, font=f11) + 3, a0 * 8 * K - 3), fill=(0, 0, 0, 170))
    dd.text((tx, a0 * 8 * K - 17), lbl, font=f11, fill=col)
# cosas
nombres = {"roedor": ("en_roedor", 9), "maniqui": ("en_maniqui", 5), "barrida": ("ob_barrida", 2)}
for tipo, cx_, cy_, extra in s12.cosas:
    if tipo == "cable_pelado":
        dd.rectangle((cx_ * K, (cy_ - 4) * K, extra * K, cy_ * K), fill=(255, 220, 60, 200))
        dd.text((cx_ * K, (cy_ - 16) * K), "cable pelado", font=f11, fill=(255, 230, 120)); continue
    f, t = nombres[tipo]; sp = sprite(f, t); sp = sp.resize((int(sp.width * K), int(sp.height * K)), Image.NEAREST)
    pxx, pyy = int(cx_ * K - sp.width / 2), int(cy_ * K - sp.height) if tipo != "barrida" else int(cy_ * K - sp.height / 2)
    sala.paste(sp, (pxx, pyy), sp)
    sel = tipo == "maniqui"
    dd.rectangle((pxx - 2, pyy - 2, pxx + sp.width + 2, pyy + sp.height + 2), outline=ACC if sel else (255, 255, 255, 140),
                 width=2 if sel else 1)
# inicio de SERA
sx, sy = 60, 200
dd.polygon([(sx * K, sy * K), (sx * K - 9, sy * K - 16), (sx * K + 9, sy * K - 16)], fill=CIAN)
dd.text((sx * K - 22, sy * K - 32), "Inicio", font=f11, fill=CIAN)
im.paste(sala, (RX, RY))
d.rectangle((RX - 1, RY - 1, RX + sala.width, RY + sala.height), outline=LINE)
yb = RY + sala.height + 6
d.text((RX, yb), "Rectángulo · clic y arrastra para pintar el bloque elegido · clic derecho borra · rueda = zoom · espacio + arrastrar = moverse",
       font=f11, fill=TXT2)

# ---- centro abajo: el mapa de la zona ----
MY = yb + 30
d.text((RX, MY), "MAPA DE LA ZONA 1  ·  25 salas, 50 pantallas", font=fb12, fill=TXT2)
d.text((RX + 360, MY), "arrastra una sala para moverla · arrastra de una puerta a otra sala para enlazarlas · doble clic abre la sala",
       font=f11, fill=TXT2)
cw, ch_ = 80, 56; MX0, MY0 = RX + 30, MY + 26
for n, (nom, ide, gx, gy, w, h) in SALAS.items():
    x0, y0 = MX0 + gx * cw, MY0 + gy * ch_
    sel = n == 12
    d.rectangle((x0 + 2, y0 + 2, x0 + w * cw - 2, y0 + h * ch_ - 2), fill=(58, 92, 120) if sel else PANEL2,
                outline=ACC if sel else LINE, width=2 if sel else 1)
    for k in range(1, w): d.line((x0 + k * cw, y0 + 4, x0 + k * cw, y0 + h * ch_ - 4), fill=(52, 58, 70))
    for k in range(1, h): d.line((x0 + 4, y0 + k * ch_, x0 + w * cw - 4, y0 + k * ch_), fill=(52, 58, 70))
    words = nom.split(); lines, cur = [], ""
    for wd in words:
        if d.textlength(cur + " " + wd, font=f11) > w * cw - 12 and cur: lines.append(cur); cur = wd
        else: cur = (cur + " " + wd).strip()
    lines.append(cur)
    d.text((x0 + 6, y0 + 5), str(n), font=fb12, fill=ACC if sel else TXT2)
    for li, t in enumerate(lines[:3]): d.text((x0 + 6, y0 + 20 + li * 13), t, font=f11, fill=TXT)
pz = S.todas()
from mapa import puertas as _p
todas_p = _p()
for n, lst in todas_p.items():
    for p in lst:
        cx, cy = MX0 + (SALAS[n][2] + p["sx"]) * cw, MY0 + (SALAS[n][3] + p["sy"]) * ch_
        px_, py_ = {"izq": (cx, cy + ch_ * .6), "der": (cx + cw, cy + ch_ * .6), "arr": (cx + cw / 2, cy),
                    "aba": (cx + cw / 2, cy + ch_)}[p["lado"]]
        d.ellipse((px_ - 5, py_ - 5, px_ + 5, py_ + 5), fill=CERR[p["cerrojo"]], outline=(0, 0, 0))
# leyenda de cerrojos
lx, ly = MX0 + 11 * cw + 20, MY0
d.text((lx, ly), "Cerrojos", font=fb12, fill=TXT2); ly += 18
for k, col in CERR.items():
    d.ellipse((lx, ly + 3, lx + 10, ly + 13), fill=col); d.text((lx + 16, ly), k.replace("_", " "), font=f11, fill=TXT)
    ly += 16

# ---- panel derecho: propiedades ----
PX = 1312
d.rectangle((PX - 8, 48, W, H), fill=PANEL)
y = 60
d.text((PX, y), "LO SELECCIONADO", font=fb12, fill=TXT2); y += 22
d.rounded_rectangle((PX, y, W - 14, y + 200), 6, fill=PANEL2, outline=ACC)
sp = sprite("en_maniqui", 5).resize((40, 64), Image.NEAREST); im.paste(sp, (PX + 10, y + 12), sp)
d.text((PX + 60, y + 12), "Maniquí poseído", font=fb13, fill=TXT)
d.text((PX + 60, y + 30), "enemigo · zona 1", font=f11, fill=TXT2)
filas = [("Posición", "x 380   y 200 (pies)"), ("Mira hacia", "izquierda ▾"), ("Patrulla", "de x 300 a x 460"),
         ("Aparece", "siempre ▾"), ("Vida", "la del enemigo (fija)")]
for i, (k, v) in enumerate(filas):
    d.text((PX + 12, y + 86 + i * 22), k, font=f12, fill=TXT2)
    d.rounded_rectangle((PX + 98, y + 83 + i * 22, W - 24, y + 102 + i * 22), 3, fill=(28, 31, 38))
    d.text((PX + 104, y + 86 + i * 22), v, font=f12, fill=TXT)
y += 214
d.text((PX, y), "PUERTA DERECHA", font=fb12, fill=TXT2); y += 22
d.rounded_rectangle((PX, y, W - 14, y + 126), 6, fill=PANEL2, outline=LINE)
for i, (k, v) in enumerate([("Va a", "16 · Escalera de emergencia ▾"), ("Cerrojo", "una vía ▾"),
                            ("Hueco", "filas 15 a 24"), ("Pareja", "puerta izquierda de 16"), ("", "")]):
    if not k: continue
    d.text((PX + 12, y + 12 + i * 26), k, font=f12, fill=TXT2)
    d.rounded_rectangle((PX + 70, y + 9 + i * 26, W - 24, y + 29 + i * 26), 3, fill=(28, 31, 38))
    d.text((PX + 76, y + 12 + i * 26), v, font=f12, fill=TXT)
y += 140
d.text((PX, y), "LA SALA", font=fb12, fill=TXT2); y += 22
d.rounded_rectangle((PX, y, W - 14, y + 150), 6, fill=PANEL2, outline=LINE)
for i, (k, v) in enumerate([("Nombre", "Ferretería"), ("Tamaño", "2 x 1 pantallas ▾"), ("Fondo", "sin plano B ▾"),
                            ("Oscura", "no ▾"), ("Música", "zona 1 ▾")]):
    d.text((PX + 12, y + 12 + i * 26), k, font=f12, fill=TXT2)
    d.rounded_rectangle((PX + 70, y + 9 + i * 26, W - 24, y + 29 + i * 26), 3, fill=(28, 31, 38))
    d.text((PX + 76, y + 12 + i * 26), v, font=f12, fill=TXT)
y += 164
d.text((PX, y), "LÍMITES DE LA GENESIS", font=fb12, fill=TXT2); y += 22
def barra(lbl, v, mx, yy, col=(120, 200, 120)):
    d.text((PX, yy), lbl, font=f12, fill=TXT); t = f"{v} / {mx}"
    d.text((W - 16 - d.textlength(t, font=f12), yy), t, font=f12, fill=TXT2)
    d.rounded_rectangle((PX, yy + 18, W - 16, yy + 26), 3, fill=(28, 31, 38))
    d.rounded_rectangle((PX, yy + 18, PX + (W - 16 - PX) * v / mx, yy + 26), 3, fill=col)
barra("Tiles del plano A", 612, 880, y); y += 36
barra("Sprites en una línea", 6, 20, y); y += 36
barra("Enemigos en la sala", 5, 8, y, (230, 200, 90)); y += 40
d.text((PX, y), "✓ todas las puertas tienen pareja", font=f12, fill=(120, 200, 120)); y += 18
d.text((PX, y), "✓ SERA cabe en los huecos (56 px)", font=f12, fill=(120, 200, 120)); y += 18
d.text((PX, y), "! arte sin trazar: plataforma nueva", font=f12, fill=ACC); y += 18

im.save(sys.argv[1] if len(sys.argv) > 1 else "/tmp/maqueta_editor.png")
