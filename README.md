# SERA - Manikin

Juego original de exploración y acción para Sega Genesis / Mega Drive, escrito en C con [SGDK](https://github.com/Stephane-D/SGDK).

Tras una invasión alienígena, una IA de laboratorio escapa por un cable de red que seguía conectado y solo encuentra un maniquí robótico de pruebas en su pedestal de recarga. Desde ahí tiene que sobrevivir, explorar y armarse un cuerpo con piezas humanas y alienígenas.

- **Estado al día (qué hay, qué falta, cómo se hace, editor de mundos): [docs/ESTADO.md](docs/ESTADO.md).**
- Diseño: [docs/DISENO.md](docs/DISENO.md)
- Notas de trabajo: [docs/NOTAS.md](docs/NOTAS.md)
- Editor de mundos: [tools/editor/LEEME.md](tools/editor/LEEME.md)

## Qué hay en la ROM

![Mecánicas de SERA](docs/img/mecanicas.png)

- Intro de 9 escenas, título con el fondo del planeta, opciones (idioma español/inglés y botones) y prólogo.
- Nivel 1, el centro comercial: 25 salas con arte prerenderizado, puertas con cerrojo, objetos y peligros.
- Seis enemigos animados (98 cuadros): rastreador, rastreador terrestre, roedor de cables, maniquí poseído, vaina
  centinela y soldado de asalto.
- SERA con todas sus mecánicas; menú de pausa con mapa, pantalla de SERA y opciones.
- Núcleo portable (`src/core/`, máquina de estados) probado en el PC; la capa de la Genesis está en `src/main.c`.

### Salas largas

El nivel se está rehaciendo en salas grandes, a la escala de SERA y con humo y fondo en movimiento
([recorrido](docs/zonas/centro_comercial_recorrido.md)). Las demás se juegan en su versión corta.

| Sala | Tamaño (pantallas) | Estado |
|---|---|---|
| 1 Bodega de recarga | 5 x 1 | Aprobada |
| 3 Piso de ventas | 5 x 1 | Aprobada |
| 6 Atrio colapsado | 2 x 5 | Aprobada |
| 5 Electrónica | 3 x 1 | Aprobada |
| 11 Patio de comidas | 3 x 2 | Aprobada |
| 12 Ferretería | 5 x 1 | Aprobada |
| 16 Escalera de emergencia | 1 x 6 | Aprobada |
| 15 Pasillo de vitrinas | 8 x 1 | Aprobada |
| 8 Juguetes y deportes | 5 x 2 | Aprobada |
| 9 Antesala del jefe | 1 x 1 | Aprobada |
| 10 Vitrina principal, pelea con el jefe | 1 x 1 | Aprobada |
| 21 Rampa del sótano | 2 x 1 | Aprobada |
| 22 Estacionamiento | 8 x 1 | Aprobada |
| 23 Salida a la ciudad | 3 x 1 | Aprobada |
| 13 Oficina de seguridad | 1 x 1 | Aprobada |
| 18 Cine | 3 x 2 | Aprobada |
| 19 Ducto del cine | 3 x 1 | Por aprobar |

![Bodega](docs/img/largo_bodega.png)
![Piso de ventas](docs/img/largo_ventas.png)
![Electrónica](docs/img/largo_electronica.png)
![Patio de comidas](docs/img/largo_patio.png)
![Ferretería](docs/img/largo_ferreteria.png)

![Escalera de emergencia](docs/img/largo_escalera.png)

![Pasillo de vitrinas](docs/img/largo_pasillo.png)

![Juguetes y deportes](docs/img/largo_juguetes.png)

![Antesala del jefe](docs/img/largo_antesala.png)

![Pelea con el jefe](docs/img/largo_jefe.png)

![Rampa del sótano](docs/img/largo_rampa.png)

![Estacionamiento](docs/img/largo_estaciona_luz.png)

![Salida a la ciudad](docs/img/largo_salida.png)

![Oficina de seguridad](docs/img/largo_oficina.png)

![Cine](docs/img/largo_cine.png)

![Ducto del cine](docs/img/largo_ducto_cine.png)

**Camino para probar:** bodega, piso de ventas, atrio, y en el piso 1 a la izquierda, electrónica. Ahí está la Chispa, el
primer disparo; al volver a ventas despiertan los maniquíes poseídos. A la derecha del atrio, en los pisos 1 y 2, el patio de comidas.

Lo que falta está en [docs/ESTADO.md](docs/ESTADO.md). Todo se ha probado en emulador, todavía no en una consola real.

## Controles (aprobados por Edwin el 17 dic; se cambian en Opciones)

| Botón | En el juego |
|---|---|
| Cruceta | camina; arriba o abajo al disparar apunta en diagonal; abajo se agacha (en el aire apunta abajo) |
| A | mantenido con una dirección: corre (tras ~2 s corriendo, overclock, solo en el suelo); pulsado: dispara la Chispa o usa la habilidad elegida |
| B | salta (más alto si se sostiene); girando junto a una pared, con la dirección contraria a la vez, rebota |
| C | elige la habilidad en ciclo (las que SERA ya tiene, por ejemplo la cabeza dron) |
| Abajo corriendo | Barrida |
| Abajo dos veces | Esfera (arriba para salir) |
| START | pausa: mapa (B cambia de zona), pantalla de SERA (C), opciones (A), START vuelve |

En las ROM de prueba, pausa + abajo + START abre el menú de prueba (mejoras, Guardia, ir a una sala…).

## Compilar y probar

    sudo apt install git build-essential gcc-m68k-linux-gnu binutils-m68k-linux-gnu default-jre-headless \
         python3 python3-numpy python3-pil
    sh tools/setup/setup.sh                       # SGDK + Genesis Plus GX en third_party/
    export GDK=$PWD/third_party/SGDK PATH=$PWD/third_party/bin:$PATH
    python3 tools/editor/compilar.py --pruebas    # salas del JSON → arte → C → pausa → make → pruebas
    # o a mano:
    make                                          # -> out/rom.bin
    bash tests/run_all.sh                         # pruebas en el PC y en el emulador sin pantalla
    python3 tools/largo/exportar.py               # solo al cambiar una sala larga (tools/largo/)
