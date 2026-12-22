# Intro de SERA - Manikin

**En la ROM desde el 18 dic, con el orden nuevo que pidió Edwin el 17 dic (22:10).** Todas las imágenes y los textos
están aprobados por Edwin (el laboratorio el 18 dic a las 02:16, la frase de los servidores a las 03:27). Código:
`escenas()` en `src/intro.c`; se llama desde `main` antes del título. START la salta en cualquier momento. Todo el
texto va en español y en inglés, letra por letra en el plano de ventana.

Todo lo difícil lo calcula numpy o Blender en el PC; la consola solo copia tiles, gira paletas y mueve el scroll.
Imágenes aprobadas en [img/intro/](img/intro/) (`*_genesis.png`); hoja de la ROM en
[img/intro/intro_rom_hoja.png](img/intro/intro_rom_hoja.png).

| # | Escena | Qué se ve | Texto (español) |
|---|---|---|---|
| 1 | El laboratorio | Los científicos festejan alrededor de la máquina; el mensajero de la pizza en la puerta | "TIERRA-276. EN UN BÚNKER AISLADO DEL MUNDO, LA HUMANIDAD CREÓ LA PRIMERA MENTE ARTIFICIAL CON SENTIMIENTOS." |
| 2 | El error humano | El mensajero conecta el cable al puerto rojo | "UN CABLE CONECTADO POR ERROR ABRIÓ UNA PUERTA INVISIBLE." |
| 3 | La mente despierta | Sala de servidores con el núcleo que late; el haz sube al cielo entre las nubes | "Y EN ESE INSTANTE, LA MENTE DESPERTÓ." / "EL PRIMER LATIDO DE SU CONCIENCIA SE FILTRÓ HACIA LAS ESTRELLAS." |
| 4 | El agujero negro | Junto a un agujero negro, la nave nodriza recibe el pulso | "A MILLONES DE AÑOS LUZ, ALGO ESCUCHÓ." |
| 5 | La llegada | La nave llega a Tierra-276 y lanza sus hordas; la pantalla tiembla | "ELLOS NO BUSCAN RECURSOS. DESTRUYEN TODA INTELIGENCIA ANTES DE QUE PUEDA DESAFIARLOS." |
| 6 | La huida por el cable | Túnel de fibras con colores que giran y el cometa de SERA | "ANTES DE SER DESTRUIDA, LA IA VIO EL SUFRIMIENTO DEL MUNDO EN LAS NOTICIAS." / "Y DECIDIÓ ESCAPAR POR EL ÚNICO HILO QUE QUEDABA." |
| 7 | El maniquí despierta | SERA en su pedestal, la chispa en la nuca, el visor se enciende; toma de cerca | "SIN UN CUERPO DE GUERRA, TOMÓ EL ÚNICO RECEPTOR DISPONIBLE." / "UNA MENTE HUMANA EN UN CUERPO IMPROVISADO." |
| 8 | El descenso al núcleo | Corte del planeta: el rayo baja por la corteza, las cuevas y el manto | "LA NAVE NODRIZA PERFORÓ HASTA EL CORAZÓN DEL PLANETA." |
| 9 | La nave en el núcleo | La nave clava sus anclas una por una en la roca y laten | "DESDE EL NÚCLEO, DIRIGE EL FIN DE LA HUMANIDAD." / "EL DESCENSO COMIENZA AHORA..." |

Después vienen el título y el prólogo ([PROLOGO.md](PROLOGO.md)).

## Cómo se rehace

- Escenas: `tools/intro/esc0_laboratorio.py`, `esc2_servidores.py`, `esc3_puerto.py`, `esc3b_haz.py`,
  `esc_agujero.py`, `esc1_orbita.py`, `esc5_tunel.py`, `esc6_maniqui.py`, `esc4_corte.py`, `esc_nucleo_nave.py`
  (personas con `tools/art3d/humano3d.py`, SERA con `tools/art3d/sera3d.py`).
- A la ROM: `tools/intro/intro_rom.py` (escenas reusadas, `res/intro/`, `res/cine.res`, `inc/intro_gen.h`) y
  `tools/intro/intro_nueva_rom.py` (laboratorio, agujero negro y núcleo, `res/intro_nueva/`, con tilesets sin
  comprimir para que START salte rápido).
- Las pruebas del emulador saltan la intro con START; si cambia su duración hay que mover los cuadros de las pruebas.

El guion de la primera versión (6 escenas, 17 dic) queda en el historial del repositorio.
