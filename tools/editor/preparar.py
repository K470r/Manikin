#!/usr/bin/env python3
"""Arma tools/editor/recursos/ para el editor de mundos: el mundo (data/mundo/zona1.json), el catálogo de bloques,
enemigos, objetos y cerrojos, el arte trazado de cada sala, los sprites aprobados y las muestras de cada bloque.
Correr después de exportar.py (para que el arte de res/gfx esté al día). Uso: python3 tools/editor/preparar.py"""
import os, sys, json, shutil, re
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "tools", "editor", "recursos")
sys.path.insert(0, os.path.join(ROOT, "tools", "nivel1"))
import mundo

BLOQUES = [("#", "Concreto", "muros y techo"), ("=", "Losa de piso", "piso con mármol arriba"),
           ("-", "Plataforma", "plataforma delgada de metal"), ("x", "Escombro", "escombro o cajas"),
           ("v", "Mostrador", "mostrador o vitrina"), ("e", "Escalera", "tramo de escalera eléctrica"),
           ("c", "Auto", "auto del estacionamiento"), ("b", "Butacas", "butacas del cine"),
           ("d", "Lámina de ducto", "lámina de los ductos"), (".", "Vacío", "aire: se puede pasar")]
# tipo, nombre, grupo, sprite, (ancho, alto en tiles del cuadro), flota (y = centro), qué es 'extra'
COSAS = [
    ("rastreador", "Rastreador", "enemigo", "en_rastreador", (9, 7), True, ("alarma", "Aparece", ["siempre", "con la alarma de la Chispa"])),
    ("terrestre", "Rastreador terrestre", "enemigo", "en_terrestre", (9, 7), False, None),
    ("roedor", "Roedor de cables", "enemigo", "en_roedor", (9, 5), False, None),
    ("maniqui", "Maniquí poseído", "enemigo", "en_maniqui", (5, 8), False, None),
    ("vaina", "Vaina centinela", "enemigo", "en_vaina", (6, 7), True, None),
    ("soldado", "Soldado de asalto", "enemigo", "en_soldado", (8, 11), False, None),
    ("fragmento", "Fragmento de código", "objeto", "ob_fragmento", (2, 2), True, ("numero", "Número (1 a 12)", 12)),
    ("celda", "Celda de energía", "objeto", "ob_celda", (2, 3), True, ("numero", "Número de celda", 16)),
    ("chispa", "Mejora: Chispa", "objeto", "ob_chispa", (2, 2), True, None),
    ("barrida", "Mejora: Barrida", "objeto", "ob_barrida", (2, 2), True, None),
    ("pedestal", "Pedestal de recarga", "escenario", None, (4, 3), False, None),
    ("mapa", "Directorio (mapa)", "escenario", None, (4, 5), False, None),
    ("terminal", "Terminal", "escenario", None, (3, 4), False, None),
    ("salida", "Salida del nivel", "escenario", None, (4, 8), False, None),
    ("jefe", "Jefe de la zona", "escenario", None, (12, 14), False, None),
    ("cable_pelado", "Cable pelado", "peligro", "ob_chispazo", (2, 2), False, ("hasta", "Llega hasta x", None)),
    ("vapor", "Chorro de vapor", "peligro", "ob_vapor", (2, 8), False, None),
    ("ventilador", "Ventilador", "peligro", None, (6, 6), True, None),
]
CERROJOS = [("libre", "Libre", "#78c878", "se pasa siempre"),
            ("una_via", "Una vía", "#e6dc5a", "solo se abre desde la sala A (la que tiene la puerta primero)"),
            ("chispa", "Chispa", "#ff8c28", "panel de fusibles: se abre a disparos con la Chispa"),
            ("barrida", "Barrida", "#5aaaff", "persiana a media altura: solo deslizándose"),
            ("luz", "Luz", "#ff5050", "cerrada hasta vencer al jefe"),
            ("jefe", "Jefe", "#dc2828", "puerta roja de la vitrina del jefe"),
            ("terminal", "Terminal", "#b478ff", "persiana que abre la terminal de la oficina"),
            ("desacople", "Desacople", "#40dce6", "rejilla: solo pasa la cabeza dron"),
            ("guardia", "Guardia", "#f0f0f0", "pide la Guardia"),
            ("cable", "Cable", "#ff78c8", "pide el cable de datos"),
            ("esfera", "Esfera", "#a0ffc8", "túnel bajo: solo en esfera"),
            ("doble", "Doble salto", "#c8c878", "sin cerrojo, solo muy alto"),
            ("overclock", "Overclock", "#ff9a9a", "pide el overclock")]
ZONAS = ["Centro comercial", "Ciudad destruida", "Base militar destruida", "Selva", "Cuevas", "Cuevas inundadas",
         "Cavernas de magma", "Núcleo abisal", "Nave nodriza"]


def sprite(nombre, wt, ht):
    if nombre.startswith("en_"):            # los enemigos, con su imagen fija: la hoja del juego trae todas sus poses
        e = {"en_terrestre": "rastreador_terrestre"}.get(nombre, nombre[3:])
        return Image.open(os.path.join(ROOT, "docs", "img", "enemigos", f"enemigo_{e}.png")).convert("RGBA")
    s = Image.open(os.path.join(ROOT, "res", "sprite", nombre + ".png"))
    s = s.crop((0, 0, wt * 8, ht * 8))
    a = np.array(s); rgba = np.array(s.convert("RGBA"))
    rgba[(a % 16) == 0, 3] = 0
    return Image.fromarray(rgba, "RGBA")


def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    for d in ("arte", "sprites", "bloques"): os.makedirs(os.path.join(OUT, d))
    m = mundo.cargar()
    shutil.copy(mundo.RUTA, os.path.join(OUT, "zona1.json"))
    arte = {}
    for s in m["salas"]:
        low = s["ident"].lower()
        src = os.path.join(ROOT, "res", "gfx", f"n1_{low}.png")
        if not os.path.exists(src): continue
        im = Image.open(src)
        im.convert("RGB").save(os.path.join(OUT, "arte", f"{low}.png"), optimize=True)
        t = np.array(im).reshape(im.height // 8, 8, im.width // 8, 8).swapaxes(1, 2).reshape(-1, 64)
        unicos = len({bytes(r) for r in t})
        arte[s["ident"]] = {"archivo": f"arte/{low}.png", "filas": s["filas"], "tiles": unicos,
                            "cosas": [c for c in s["cosas"] if c["tipo"] in ("pedestal", "mapa", "terminal", "salida")]}
    # muestras de cada bloque: el trozo de 3x3 tiles más claro del arte donde aparece
    for ch, _, _ in BLOQUES:
        mejor, brillo = None, -1
        for s in m["salas"]:
            a = arte.get(s["ident"])
            if not a: continue
            g = np.array([list(f) for f in s["filas"]])
            img = None
            for hh, ww in ((3, 3), (1, 3)):
                for r in range(g.shape[0] - hh + 1):
                    for c in range(g.shape[1] - ww + 1):
                        if (g[r:r + hh, c:c + ww] == ch).all():
                            if img is None: img = Image.open(os.path.join(OUT, a["archivo"]))
                            cr = img.crop((c * 8, r * 8, c * 8 + ww * 8, r * 8 + hh * 8))
                            b = np.asarray(cr.convert("L")).mean()
                            if b > brillo: mejor, brillo = cr, b
                if mejor is not None and hh == 3: break
        if mejor is not None:
            if mejor.height < 24:
                t = Image.new("RGB", (24, 24), (20, 20, 26))
                for k in range(3): t.paste(mejor, (0, k * 8))
                mejor = t
            mejor.save(os.path.join(OUT, "bloques", f"b{ord(ch)}.png"))
    cosas = []
    for tipo, nom, grupo, spr, (wt, ht), flota, extra in COSAS:
        d = {"tipo": tipo, "nombre": nom, "grupo": grupo, "w": wt * 8, "h": ht * 8, "flota": flota,
             "sprite": None, "extra": None}
        if spr:
            sprite(spr, wt, ht).save(os.path.join(OUT, "sprites", f"{tipo}.png")); d["sprite"] = f"sprites/{tipo}.png"
        if extra: d["extra"] = {"clase": extra[0], "nombre": extra[1], "valores": extra[2]}
        cosas.append(d)
    catalogo = {
        "bloques": [{"ch": ch, "nombre": n, "ayuda": a, "solido": ch != ".", "muestra": f"bloques/b{ord(ch)}.png"}
                    for ch, n, a in BLOQUES],
        "cosas": cosas,
        "cerrojos": [{"id": i, "nombre": n, "color": c, "ayuda": a} for i, n, c, a in CERROJOS],
        "temas": [{"n": s["n"], "nombre": s["nombre"]} for s in m["salas"]],
        "zonas": [{"n": i + 1, "nombre": z, "activa": i == 0} for i, z in enumerate(ZONAS)],
        "arte": arte,
        "presupuesto": {"plano_a": 880, "plano_a_con_fondo": 700, "sprites_linea": 20, "enemigos": 8},
    }
    with open(os.path.join(OUT, "catalogo.json"), "w", encoding="utf-8") as f:
        json.dump(catalogo, f, ensure_ascii=False)
    print("recursos listos en", OUT)


if __name__ == "__main__":
    main()
