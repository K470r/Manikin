#!/usr/bin/env python3
"""Recorre cada mecánica de SERA en la ROM real (Genesis Plus GX sin pantalla) y arma una hoja de capturas y un GIF.

Cada escena arranca la ROM desde cero, usa el menú de prueba (START) para elegir mejoras y lugar, y toca los botones.
Uso: python3 tests/escenas.py ROM CORE HARNESS SALIDA   (lo llama tests/run_headless_emulator_test.sh)
Deja en SALIDA: mecanicas.png (hoja con una captura rotulada por mecánica), sera.gif y los .ppm sueltos.
"""
import glob
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROM, CORE, HARNESS, OUT = sys.argv[1:5]
G = 218        # primer cuadro en que el juego ya corre tras pulsar START en el título y saltar el prólogo (START de 160 a 178)

# filas del menú de prueba (src/main.c, enum MI_*)
MI = dict(pared=0, overclock=1, barrida=2, esfera=3, desacople=4, cable=5, guardia=6, rastreador=7, paleta=8,
          energia=9, defecto=16, ir=17, sala=18, lastre=19, refrig=20, doble=21, mapa=22, fragmentos=23)
MI_TOTAL = 24
SALA_PRUEBA, SALA_INICIO = 1, 40         # inc/core/sala.h: la bodega larga
LUGAR = dict(inicio=0, columnas=1, tuneles=2, toma=3)
TIERRA = 35                 # cuadros desde que suelta el salto (tras 23 apretado) hasta que toca el piso


class Escena:
    def __init__(self, nombre):
        self.nombre, self.t, self.ord, self.fotos = nombre, G, [], []
        # el juego arranca en la bodega (con su entrada); las mecánicas se prueban en la sala de prueba
        self.menu(sala=-(SALA_INICIO - SALA_PRUEBA)).nada(30)     # cambiar de sala recarga los gráficos

    def pulsa(self, boton, n=2, espera=0):
        self.ord.append(f"{self.t}-{self.t + n - 1}:{boton}")
        self.t += n + espera
        return self

    def junto(self, botones, n):
        for b in botones:
            self.ord.append(f"{self.t}-{self.t + n - 1}:{b}")
        self.t += n
        return self

    def nada(self, n):
        self.t += n
        return self

    def foto(self, rotulo, dt=0):
        self.fotos.append((self.t + dt, rotulo))
        return self

    def menu(self, **cambios):
        """Abre el menú de prueba (pausa, luego abajo + START), cambia filas (pasos a la derecha, o a la
        izquierda si es negativo) y sale."""
        self.pulsa("start", 2, 20).junto(["down", "start"], 2).nada(15)
        fila = 0
        for clave, pasos in cambios.items():
            destino = MI[clave]
            while fila != destino:          # por el camino más corto (la lista da la vuelta)
                abajo = (destino - fila) % MI_TOTAL <= MI_TOTAL // 2
                self.pulsa("down" if abajo else "up", 2, 3)
                fila = (fila + (1 if abajo else -1)) % MI_TOTAL
            for _ in range(abs(pasos)):
                self.pulsa("right" if pasos > 0 else "left", 2, 3)
        self.pulsa("start", 2, 10)
        return self

    def gif(self, ruta, paso=3):
        """Graba toda la escena (desde que el juego corre) como GIF animado."""
        fotos, self.fotos = self.fotos, [(t, "") for t in range(G, self.t + 1, paso)]
        cuadros = [im for im, _ in self.correr(0)]
        self.fotos = fotos
        cuadros[0].save(ruta, save_all=True, append_images=cuadros[1:], duration=paso * 17, loop=0, optimize=True)

    def correr(self, total):
        cuadros = self.t + total + 20
        guion = ",".join(["60-62:start", "120-125:start", "160-178:start"] + self.ord + [f"shot@{t}" for t, _ in self.fotos])
        pre = os.path.join(OUT, self.nombre + "_")
        for f in glob.glob(pre + "*.ppm"):
            os.remove(f)
        subprocess.run([HARNESS, CORE, ROM, str(cuadros), guion, pre], check=True, capture_output=True)
        return [(Image.open(f"{pre}{t}.ppm").convert("RGB"), r) for t, r in self.fotos]


def escenas():
    # 1. Moverse: quieta, caminar, correr, derrape, salto, caída, agacharse
    e = Escena("mover").foto("QUIETA", 5).nada(6)
    e.junto(["right"], 20).foto("CAMINA").junto(["right", "a"], 45).foto("CORRE (A)")
    e.junto(["left", "a"], 3).foto("DERRAPE").junto(["left"], 20)
    e.nada(10).junto(["b"], 10).foto("SALTO").junto(["b"], 12).nada(8).foto("CAIDA").nada(30)
    e.junto(["down"], 8).foto("AGACHADA")
    yield e
    # 1b. Animaciones de paso entre estados: arrancar, frenar, darse vuelta, despegar y aterrizar
    e = Escena("pasos").nada(12).foto("RESPIRA (QUIETA)").nada(14).foto("RESPIRA (QUIETA) 2")
    e.junto(["right", "a"], 4).foto("ARRANCA").junto(["right", "a"], 56).foto("CORRIENDO").nada(10).foto("FRENA")
    e.nada(30).junto(["left"], 2).foto("GIRA DE FRENTE").junto(["left"], 2).foto("GIRA TRES CUARTOS").nada(20)
    e.junto(["b"], 3).foto("DESPEGA").junto(["b"], 20).nada(TIERRA).foto("ATERRIZA SUAVE").nada(20)
    yield e
    # 1c. Salto giratorio: a la carrera, el salto da vueltas; caminando es el salto sentado
    e = Escena("giro").nada(10).junto(["right", "a"], 40).junto(["right", "b"], 6).foto("SALTO GIRATORIO")
    e.junto(["right", "b"], 6).foto("SALTO GIRATORIO 2").junto(["right", "b"], 6).foto("SALTO GIRATORIO 3")
    e.junto(["right"], 30).nada(30).junto(["left"], 5).junto(["left", "b"], 8).foto("SALTO SENTADA (CAMINANDO)")
    e.junto(["left", "b"], 12).nada(30)
    yield e
    # 1d. Doble salto: solo girando; se suelta B y se pulsa otra vez justo cuando SERA empieza a caer
    #     (el punto más alto llega a los ~29 cuadros del salto)
    e = Escena("doble").nada(10).junto(["right", "a"], 40).junto(["right", "b"], 14).foto("SALTO GIRATORIO")
    e.junto(["right", "b"], 13).junto(["right"], 2).foto("PUNTO MAS ALTO")
    e.junto(["right", "b"], 6).foto("DOBLE SALTO (B AL EMPEZAR A CAER)").junto(["right", "b"], 18).foto("SEGUNDO ALTO")
    e.junto(["right"], 40).foto("ATERRIZA")
    yield e
    # 2. Apuntar y disparar en ocho direcciones
    e = Escena("apuntar").nada(10)
    e.junto(["a"], 2).nada(4).foto("DISPARO AL FRENTE").nada(10)
    e.junto(["up", "a"], 2).junto(["up"], 4).foto("ARRIBA").nada(10)
    e.junto(["up", "right", "a"], 2).junto(["up", "right"], 4).foto("DIAGONAL ARRIBA").nada(10)
    e.junto(["down", "a"], 2).junto(["down"], 4).foto("AGACHADA Y DISPARA").nada(14)
    e.junto(["b"], 14).junto(["b", "down", "right", "a"], 2).junto(["b", "down", "right"], 4).foto("DIAGONAL ABAJO EN EL AIRE")
    e.nada(40).junto(["b"], 14).junto(["b", "down", "a"], 2).junto(["b", "down"], 4).foto("ABAJO EN EL AIRE")
    yield e
    # 3. Adherentes: rebote en la pared, solo durante el salto giratorio. Desde debajo de las columnas se toma
    #    carrera, se salta girando hacia el hueco y en cada pared se pulsa la dirección contraria y B a la vez.
    #    Tiempos medidos con el núcleo en el PC (el mismo código): entre pared y pared van 10 cuadros. La carrera
    #    de vuelta dura 103 cuadros (de 102 a 104 llega arriba): la primera A dispara una chispa y atrasa 5 px.
    e = Escena("rebote").menu(ir=LUGAR["columnas"]).nada(10).junto(["left", "a"], 100).junto(["right", "a"], 103)
    e.junto(["right", "b"], 8).foto("SALTO GIRATORIO AL HUECO").junto(["right"], 7).foto("GIRANDO CONTRA LA PARED")
    lado = "left"
    for i in range(7):
        e.junto([lado, "b"], 8)
        if i == 0:
            e.foto("REBOTE (CONTRARIA + B)", dt=-5)
        e.junto([lado], 2)
        lado = "right" if lado == "left" else "left"
    e.foto("ZIGZAG ARRIBA").nada(70).foto("ATERRIZAJE PESADO")
    yield e
    # 3b. Sin girar no rebota: salto normal (caminando) contra la pared, contraria + B no hace nada
    e = Escena("sin_giro").menu(ir=LUGAR["columnas"]).nada(10).junto(["right", "b"], 10).junto(["right"], 6)
    e.junto(["left", "b"], 4).foto("SALTO NORMAL: NO REBOTA").nada(40)
    yield e
    # 4. Overclock: sale solo tras correr un rato con A sostenido (turbo)
    e = Escena("overclock").nada(10).junto(["left"], 90).nada(10)
    e.junto(["right", "a"], 60).foto("CORRE CON A").junto(["right", "a"], 63).foto("OVERCLOCK (TURBO)")
    e.junto(["right", "a"], 6).foto("OVERCLOCK 2")
    yield e
    # 5. Barrida bajo el bloque y esfera por el hueco de 16 px
    e = Escena("tuneles").menu(rastreador=1, ir=LUGAR["tuneles"])
    e.junto(["left"], 40).nada(10).junto(["right", "a"], 52).junto(["right", "a", "down"], 2).nada(4).foto("BARRIDA").nada(14).foto("BARRIDA BAJO EL BLOQUE")
    e.nada(40).junto(["right"], 30).junto(["down"], 2).nada(3).junto(["down"], 2).nada(2).foto("ESFERA")
    e.junto(["right"], 30).foto("ESFERA POR EL HUECO")
    yield e
    # 6. Cabeza dron sin Guardia: vuelo corto, barra del cuerpo y límite de alcance
    e = Escena("dron").nada(10).junto(["c"], 2).nada(4).foto("ELIGE DRON (C)").junto(["a"], 3).nada(6).foto("DESACOPLE")
    e.junto(["up", "right"], 30).foto("CABEZA DRON").junto(["up", "right"], 40).foto("LIMITE DE ALCANCE")
    e.junto(["b"], 2).nada(6).foto("VUELTA EN EL AIRE").nada(30).foto("BARRA EN AMARILLO").nada(30).foto("BARRA EN ROJO")
    e.nada(40).foto("CABEZA VUELVE")
    yield e
    # 7. Guardia I: cable de datos a la toma del techo, ascenso y riel
    e = Escena("cable").menu(guardia=1, ir=-1)          # IR A a la izquierda: de INICIO pasa a TOMA
    e.junto(["c"], 2).nada(4).junto(["a"], 3).nada(20).junto(["up", "right"], 45).junto(["up"], 40).foto("CABLE EN TOMA").nada(4)
    e.junto(["b"], 2).nada(20).foto("ASCENSO").nada(75).foto("COLGADA EN EL RIEL")
    e.junto(["right"], 30).foto("POR EL RIEL").junto(["down"], 2).nada(30).foto("SUELTA SOBRE EL PISO ELECTRICO")
    yield e
    # 8. Daño, paleta de dañado y apagado; Guardia II defiende al cuerpo solo
    e = Escena("dano").menu(energia=-9, ir=LUGAR["tuneles"])
    e.nada(2).foto("PALETA DE DANADO (ENERGIA BAJA)")
    e.nada(12).foto("GOLPE Y APAGADA").nada(124).foto("REINICIO CON ENERGIA LLENA")
    yield e
    e = Escena("guardia").menu(guardia=2, ir=LUGAR["tuneles"])
    e.foto("ANTES DEL DESACOPLE", 2).junto(["left"], 30).junto(["c"], 2).nada(4).junto(["a"], 3).nada(15).junto(["up"], 20).nada(12).foto("GUARDIA II DISPARA SOLA")
    yield e


def hoja(fotos, ruta, cols=4):
    w, h = 320, 224
    filas = (len(fotos) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, (h + 14) * filas), (16, 16, 24))
    d = ImageDraw.Draw(out)
    for i, (im, r) in enumerate(fotos):
        x, y = (i % cols) * w, (i // cols) * (h + 14)
        out.paste(im, (x, y + 14))
        d.text((x + 4, y + 2), f"{i + 1}. {r}", fill=(255, 230, 120))
    out.save(ruta)


def main():
    os.makedirs(OUT, exist_ok=True)
    todas = []
    solo = sys.argv[5:]
    for e in escenas():
        if solo and e.nombre not in solo:
            continue
        todas += e.correr(0)
    hoja(todas, os.path.join(OUT, "mecanicas.png"))
    if not solo or "gif" in solo:
        for e in escenas():
            if e.nombre in ("rebote", "cable", "tuneles", "pasos", "giro", "doble"):
                e.gif(os.path.join(OUT, f"sera_{e.nombre}.gif"))
    print(f"{len(todas)} capturas en {OUT}/mecanicas.png")


if __name__ == "__main__":
    main()
