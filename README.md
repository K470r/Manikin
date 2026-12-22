# SERA - Manikin

Juego original de exploración y acción para Sega Genesis / Mega Drive, escrito en C con [SGDK](https://github.com/Stephane-D/SGDK).

Tras una invasión alienígena, una IA de laboratorio escapa por un cable de red que seguía conectado y solo encuentra un maniquí robótico de exhibición. Desde ahí tiene que sobrevivir, explorar y armarse un cuerpo con piezas humanas y alienígenas.

- **Estado al día (qué hay, qué falta, cómo se hace, editor de mundos): [docs/ESTADO.md](docs/ESTADO.md).** Las secciones de abajo son de los primeros días y no están al día.
- Diseño: [docs/DISENO.md](docs/DISENO.md)
- Notas de trabajo: [docs/NOTAS.md](docs/NOTAS.md)

## Estado

![Mecánicas de SERA](docs/img/mecanicas.png)

- Título con el emblema de SERA girando: escena precalculada en el PC con numpy (`tools/precalc/emblema.py`).
- SERA completo en una sala de prueba plana: todos sus estados y mecánicas (lista abajo), sin niveles todavía.
- SERA mide 16x56 de caja y se dibuja en cuadros de 64x72, con transiciones entre animaciones. Antes y ahora, a escala: [docs/img/sera_tamano.png](docs/img/sera_tamano.png); ciclos: [docs/img/sera_ciclos.gif](docs/img/sera_ciclos.gif).
- Núcleo portable (`src/core/`, máquina de estados) probado en el PC; la capa de la Genesis está en `src/main.c`.
- Arte provisional generado por código (`tools/art/sera.py`, `tools/art/gen_provisional.py`).

## Controles (propuesta)

| Botón | En el juego |
|---|---|
| Cruceta | camina (corre si se sostiene); arriba o diagonal apunta; abajo se agacha (en el aire apunta abajo) |
| C | salta (más alto si se sostiene); girando junto a una pared, con la dirección contraria a la vez, rebota; con la cabeza fuera, vuelta en el aire o subir por el cable |
| B | dispara la Chispa en la dirección apuntada |
| A | Overclock (una vez por salto) |
| Abajo + A | Barrida |
| Abajo dos veces | Esfera (abajo o salto para salir) |
| Arriba + A | Desacople: la cabeza sale como dron; A la llama de vuelta |
| START | menú de prueba: mejoras, Guardia del cuerpo, rastreador, paleta, energía, velocidades, aguante del cuerpo, ir a una parte de la sala |

Para el cable de datos hace falta Guardia I o II en el menú (con Guardia 0 la cabeza no llega a la toma del techo) y
dejar el cuerpo cerca de la toma (menú, IR A: TOMA).

## Compilar y probar

    sudo apt install git build-essential gcc-m68k-linux-gnu binutils-m68k-linux-gnu default-jre-headless \
         python3 python3-numpy python3-pil
    sh tools/setup/setup.sh                       # SGDK + Genesis Plus GX en third_party/
    export GDK=$PWD/third_party/SGDK PATH=$PWD/third_party/bin:$PATH
    python3 tools/art/gen_provisional.py          # (ya están generados en el repo)
    python3 tools/precalc/emblema.py
    make                                          # -> out/rom.bin
    bash tests/run_host_tests.sh                  # física en el PC
    bash tests/run_headless_emulator_test.sh      # arranca la ROM sin pantalla; tests/escenas.py arma
                                                  # tests/artifacts/escenas/mecanicas.png y los GIF
