# SERA - Manikin: estado del juego

**Última actualización: 30 de diciembre de 2026.** Este documento resume lo que hay, cómo se hace y dónde está cada
cosa. No repite el detalle: enlaza a los documentos que lo tienen. Toda tarea que cambie el juego lo actualiza en el
mismo commit (regla anotada en [NOTAS.md](NOTAS.md)).

## 1. Qué es el juego

Juego original de exploración y acción para Sega Genesis / Mega Drive, en C con SGDK. Estilo realista
precalculado, a nivel de SNES o mejor.

- **Historia en breve.** Tierra-276. Una IA con sentimientos despierta en un búnker cuando un cable se conecta por
  error; su primer latido llega hasta una nave alienígena que viene a destruir toda inteligencia. Antes de que la
  destruyan, la IA escapa por el cable y ocupa un maniquí de pruebas en su pedestal de recarga, en un centro
  comercial. La nave perfora hasta el núcleo del planeta, y SERA (*Sentient Empathic Reasoning Agent*) baja hasta
  ella armándose con piezas humanas y alienígenas. Hay 12 fragmentos de código: con los 12, final bueno; si falta
  alguno, final malo que dice cuántos faltaron. Detalle: [LORE.md](LORE.md), [HISTORIA.md](HISTORIA.md).
- **Zonas (en orden):** 1 centro comercial, 2 ciudad destruida, 3 base militar destruida, 4 selva, 5 cuevas,
  6 cuevas inundadas, 7 cavernas de magma, 8 núcleo abisal, 9 nave nodriza. Mapa del mundo aprobado
  ([img/mapa_mundo.png](img/mapa_mundo.png)); qué mejora se gana en cada zona: [DISENO.md](DISENO.md), "Mejoras por zona".
- **Mecánicas de SERA:** correr, salto (sentada si está quieta, ovillo giratorio si se mueve), rebote en la pared
  solo girando, doble salto (mejora, solo girando), barrida, esfera, overclock, cabeza dron con cable de datos al
  techo, Guardia I y II pasivas, mejora de gravedad (núcleo abisal). Descripción completa: [DISENO.md](DISENO.md).
- **Controles (de fábrica, se cambian en Opciones):**

  | Botón | Qué hace |
  |---|---|
  | A | Mantenido: correr. Pulsado: disparar o usar la habilidad elegida (luego también agarrar). Corriendo ~2 s: overclock (solo en el suelo) |
  | B | Saltar |
  | C | Elegir habilidad en ciclo (las que SERA ya tiene) |
  | Abajo corriendo / abajo dos veces | Barrida / Esfera |
  | Arriba o abajo al disparar | Diagonal |
  | START | Pausa |

- **Cuerpo de SERA:** carcasa crema, uniones negras, visor y núcleo cian, contorno gris. Caja de 16x56, cuadros de
  64x72. Sprite en `res/sprite/sera.png`.
- **Cartucho: hasta 16 MB**, con el mapeador SSF2 y las salas comprimidas. De los 3,5 MB
  fijos se usan 1,9; las salas largas van en 24 páginas de 512 KB. Cómo se reparte: [DISENO.md](DISENO.md), "Cartucho y mapeador".

## 2. Qué está hecho

Todo esto está en la ROM y aprobado por Edwin, salvo donde se dice otra cosa.

| Parte | Estado | Dónde ver |
|---|---|---|
| Intro | En la ROM con el orden nuevo de 9 escenas: laboratorio, cable al puerto rojo, servidores y haz, agujero negro, llegada de la nave y hordas, túnel del cable, maniquí, descenso al núcleo, nave en el núcleo. START la salta | [INTRO.md](INTRO.md), `src/intro.c` (`escenas()`) |
| Título y opciones | Fondo del planeta (arte de Edwin pasado a 16 bits). Una sola dificultad; Opciones: idioma ES/EN y botones, guardado en la SRAM | [img/menu/](img/menu/), NOTAS "Título y opciones" |
| Prólogo | SERA despierta en el pedestal, ve a los invasores por las cámaras, piensa "Este cuerpo es frágil…" y empieza el juego | [PROLOGO.md](PROLOGO.md) |
| Pausa | Mapa (B cambia de zona), pantalla de SERA (C), opciones (A), START vuelve | [DISENO.md](DISENO.md), "Menú de pausa" |
| Nivel 1, centro comercial | 25 salas, 50 pantallas, arte realista de todas, puertas con cerrojo, 6 enemigos, objetos (Chispa, Barrida, celdas, fragmentos 1 y 2, pedestales, directorio, terminal, salida) y peligros (cable pelado, vapor, ventilador). Partida nueva sin mejoras | [img/nivel1_salas_con_enemigos.png](img/nivel1_salas_con_enemigos.png), [zonas/centro_comercial_salas.md](zonas/centro_comercial_salas.md) |
| Primera sala en largo | Bodega de 5 pantallas, continúa donde termina el prólogo; humo por zonas. Ahí empieza el juego | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), secciones 15 y 17 |
| Piso de ventas en largo | 5 pantallas a escala. Es la sala 3 del juego; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 18 |
| Atrio en largo | 2x5 pantallas. Es la sala 6 del juego; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 19 |
| Electrónica en largo | 3 pantallas. Es la sala 5 del juego: la Chispa se toma saltando el hueco y llega el rastreador; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 22 |
| Patio de comidas en largo | 3x2 pantallas. Es la sala 11 del juego y la primera de combate: el rastreador llama oleadas de roedores; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 23 |
| Ferretería en largo | 5 pantallas. Es la sala 12 del juego: aquí se toma la Barrida y se estrena para salir a la escalera; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 24 |
| Escalera de emergencia en largo | 6 pantallas de alto. Es la sala 16 del juego y une ferretería, pasillo, cine, azotea y entrada; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 25 |
| Pasillo de vitrinas en largo | 8 pantallas. Es la sala 15 del juego y une la escalera con el atrio; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 26 |
| Juguetes y deportes en largo | 5x2 pantallas. Es la sala 8 del juego: del atrio a la persiana de la antesala, con el atajo que cae a electrónica; la anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 27 |
| Antesala del jefe en largo | 1x1 pantalla. Es la sala 9 del juego; la puerta roja lleva a la pelea | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 28 |
| Rampa del sótano en largo | 2x1 pantallas. Es la sala 21 del juego, detrás de la compuerta del atrio. La anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 30 |
| Estacionamiento en largo, a oscuras | 8x1 pantallas. Es la sala 22 del juego. La anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 31 |
| Salida a la ciudad en largo | 3x1 pantallas. Es la sala 23 del juego y termina el nivel. La anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 32 |
| Oficina de seguridad en largo | 1x1 pantalla. Es la sala 13 del juego: pedestal y terminal, que abre la persiana del sótano. La anterior queda solo en el menú de prueba y en el editor | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 33 |
| Cine en largo | 3x2 pantallas. Es la sala 18 del juego, al este de la escalera; pide la luz. La anterior queda solo en el menú de prueba y en el editor. Aprobado | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 34 |
| Ducto del cine en largo | 3x1 pantallas. Es la sala 19 del juego, detrás de la pantalla del cine; pide la Barrida. La anterior queda solo en el menú de prueba y en el editor. Aprobado | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 35 |
| Jefe del centro comercial | La pelea, en la sala 10: se arma, tres ataques con aviso, pierde los brazos y la cabeza, y queda el núcleo. Al vencerlo vuelve la luz y se abren las puertas que la piden | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 29; [jefes/estrella.md](jefes/estrella.md) |
| Enemigos del nivel 1 | Rastreador, Rastreador terrestre, Roedor de cables, Maniquí poseído (SERA oscura, IA torpe), Vaina centinela, Soldado de asalto. Aprobados como imagen fija y **animados** (poses aprobadas el 25 dic, `docs/img/enemigos_animaciones.png`) | [enemigos/nivel1.md](enemigos/nivel1.md) |
| Editor de mundos | Hecho el 22 dic. Desde ese día las salas del nivel 1 se arman con él (ver sección 5) | `tools/editor/LEEME.md` |
| Jefes (imagen fija aprobada) | Zona 1: androide maniquí gigante de visor rojo (va en la sala 10, Vitrina principal). Zona 2: Leviatán Vial. Zona 3: Silo-Hidra. Zona 4: Devorador de Esporas. Zona 5: Matriarca Basalto. En el juego está solo el de la zona 1 | [jefes/](jefes/), [img/](img/) (`jefe_*.png`), dibujos de Edwin en `art/edwin/` |

## 3. Qué falta y qué está abierto

**Trabajo pendiente**
- **Sótano del centro comercial** (falta la salida) y las salas fuera del camino: se juegan en su versión corta.
- **Continuar:** el pedestal marca la sala de guardado, pero la partida todavía no se escribe en la SRAM y el título
  no tiene "Continuar". Plan: 3 ranuras.
- **Mejoras sobre el sprite de SERA** (hombreras, arma más grande, cuchillas en el giro, suciedad por nivel): cada una
  como imagen fija primero.
- **Devorador de Esporas:** rehacerlo con las imágenes de Edwin (plano A y B), que todavía no llegan.
- **Fragmentos 3 a 12, zonas 2 a 9, música (XGM2)** y la pasada de color final a los fondos (estilo Contra: Hard
  Corps / Doom Troopers).
- La tarea del mundo (niveles) está **en pausa** desde el 22 dic, hasta que Edwin diga.

**Preguntas para Edwin**
- ¿El cuerpo tiene nombre de modelo? (propuesta vieja: "Lumen M-2").
- Nombre final del jefe de la zona 1, el androide gigante (en los archivos sigue "La Estrella del Escaparate").
- Nombre nuevo para la mejora "Adherentes" (el rebote; ya no se adhiere).
- ¿Qué da el jefe de la zona 5? (propuesta: una Celda y un fragmento de código).
- Efecto del Salto sierra (propuesta: daña al girar y rompe bloques blandos).

## 4. Cómo se hace

**Herramientas.** SGDK con el compilador m68k, Genesis Plus GX sin pantalla para las pruebas, Python con numpy y PIL
para todo el arte (escenas, conversión a 16 colores, tiles), Blender para algunas escenas en 3D. El arte se genera
con scripts en `tools/`; nada se copia de otros juegos.

**Armar y probar la ROM** (en un PC con el repo):

    sh tools/setup/setup.sh                       # SGDK + emulador en third_party/ (una vez)
    export GDK=$PWD/third_party/SGDK PATH=$PWD/third_party/bin:$PATH
    python3 tools/editor/compilar.py --pruebas    # salas del JSON → arte → C → pausa → make → pruebas
    # o a mano: make  (→ out/rom.bin)  y  bash tests/run_all.sh

`tests/run_all.sh` corre las pruebas del núcleo en el PC (`tests/test_core.c`) y las del emulador (arranque, escenas
de mecánicas, menú). Después de cambiar el plano de salas hay que rehacer la pausa (`tools/pausa/pausa_res.py`);
`compilar.py` ya lo hace.

**Cómo está armado el código.** `src/core/` es el núcleo portable (física de SERA, mundo, puertas, objetos y
enemigos), probado en el PC. `src/main.c` es la capa de la Genesis; `src/intro.c` intro y prólogo; `src/pausa.c`,
`src/opciones.c`, `src/textos.c` (textos ES/EN). Salas: `data/mundo/zona1.json` → `tools/nivel1/` (mapa.py,
salas.py, arte.py, adornos.py, exportar.py) → C y recursos. Detalle paso a paso: [NOTAS.md](NOTAS.md), "Cómo se
definen hoy las salas del nivel 1".

**Reglas de Edwin** (para toda tarea):
- No perder trabajo: un commit por arreglo, push tras cada commit y `git bundle` en
  `/mnt/project-files/manikin-bundles/`. Nada solo en una carpeta temporal.
- Nada de Super Metroid en GitHub. El decomp se puede leer para entender una mecánica, pero todo se escribe desde
  cero, sin traducir ni copiar tablas o constantes.
- SERA no se rehace: se mantiene el sprite actual y las mejoras van encima.
- Todo enemigo y jefe se muestra como imagen fija y Edwin lo aprueba antes de animarlo.
- Coherencia: sprites y tiles bien armados y fáciles para la Genesis, sin piezas despegadas en ningún cuadro.
- Jefes en dos planos (A fondo, B jefe, piezas sueltas como sprites), con los dibujos de Edwin como guía.
- Escenas profesionales, nada que parezca de plastilina. El maniquí de las escenas es igual a SERA.

**Ramas** (repo K470r/Manikin). Desde el 22 dic la rama principal, `claude/project-thread-spojz8`, tiene todo: intro
y prólogo, menú, controles, pausa, nivel 1, editor de mundos y estos documentos. Las ramas de cada tarea
(`-z2vldb` intro, `-3vbolm` mundo, `-r1wp17` editor, `-kgo7rw` este documento) quedaron contenidas en ella; cada
tarea trabaja en su propia rama y luego se une a la principal. La rama `-twatz7` es la historia vieja del 16 dic,
aparte; su contenido ya está en la principal.

## 5. El editor de mundos, paso a paso

1. **Abrir.** En claude.ai, la página "Editor de mundos" (no hay que instalar nada). Con el repo en un PC también se
   puede: `python3 tools/editor/servidor.py` y abrir http://127.0.0.1:8765/.
2. **Elegir la sala.** En el mapa de abajo, clic en una sala. Arrastrarla la mueve en el mapa. "Nueva sala" crea una.
   A la derecha, "La sala": nombre, tamaño en pantallas (hasta 8x8), aspecto (de qué sala toma el arte) y oscura.
3. **Pintar.** Elegir un bloque a la izquierda (concreto, losa, plataforma, escombro, mostrador, escalera, auto,
   butacas, lámina de ducto) y usar Pincel (B) o Rectángulo (R); clic derecho o Borrar (E) vacía. Todo bloque es
   sólido. Arriba se prenden y apagan las capas: arte, colisión, rejilla, cosas.
4. **Puertas.** Herramienta Puerta (P): clic cerca del borde de la sala donde haya otra sala pegada en el mapa; el
   hueco se abre en las dos. Con Mover (M) se elige la puerta y a la derecha se cambia el cerrojo (libre, una vía,
   Chispa, Barrida, luz, jefe, terminal, desacople, Guardia, cable, esfera, doble salto, overclock).
5. **Enemigos, objetos y peligros.** Elegir uno a la izquierda y hacer clic en la sala; los que caminan se apoyan
   solos en el piso. Mover (M) los arrastra, Supr borra lo elegido. Inicio (I) marca dónde aparece SERA.
6. **Revisar.** A la derecha, "Límites de la Genesis" (tiles del plano A, máximo 880 o 700 con fondo; sprites por
   línea, máximo 20; enemigos por sala, máximo 8) y "Revisión" (puertas sin sala al lado, cosas dentro de bloques,
   fragmentos repetidos, cuántos de los 12 hay). Ctrl+Z deshace.
7. **Guardar.** Botón Guardar (Ctrl+S): queda en la página.
8. **Compilar.** En claude.ai, Trazar arte y Compilar ROM no compilan solos: escribirle a Claude en el chat de Manikin
   algo como "compila lo del editor". Claude pasa las salas al repo, traza el arte de las que cambiaron (~50 s por
   sala), arma la ROM, corre las pruebas y la deja en la página.
9. **Probar.** "Probar en el emulador" baja la ROM para abrirla en un emulador.
10. **Copia propia.** "Bajar mis salas" baja todo a un archivo `manikin-salas-zona1-AAAA-MM-DD-HHMM.json`;
    "Cargar salas" lo vuelve a abrir (pregunta antes, se puede deshacer y no se guarda hasta pulsar Guardar).

Ojo: la bodega (sala 1) y el atrio (sala 6) tienen arte propio y no se les cambia el tamaño. Las pruebas recorren
bodega → ventas → atrio → escalera → ferretería: si se mueven esas salas o sus cosas, hay que ajustar las pruebas.
Más detalle: `tools/editor/LEEME.md`.

## 6. Dónde está cada cosa

| Qué | Dónde |
|---|---|
| Diseño, mecánicas, mejoras, jefes, plan técnico | [DISENO.md](DISENO.md), [DISENO_SALAS.md](DISENO_SALAS.md), [jefes/](jefes/) |
| Historia y lore | [HISTORIA.md](HISTORIA.md), [LORE.md](LORE.md) |
| Mundos largos: técnica, presupuesto y medidas | [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), `src/largo.c`, `tools/largo/`, `tests/largo.py` |
| Intro y prólogo | [INTRO.md](INTRO.md), [PROLOGO.md](PROLOGO.md), `src/intro.c`, `tools/intro/` |
| Nivel 1 | [zonas/centro_comercial.md](zonas/centro_comercial.md), [zonas/centro_comercial_salas.md](zonas/centro_comercial_salas.md), `data/mundo/zona1.json`, `tools/nivel1/` |
| Diario técnico de cada cambio | [NOTAS.md](NOTAS.md) |
| Editor de mundos | `tools/editor/` (`LEEME.md`) |
| Imágenes aprobadas | [img/](img/); dibujos de Edwin en `art/edwin/` |
| ROM más nueva, imágenes y videos | Carpeta del proyecto `/mnt/project-files/manikin/` (`rom.bin`) |
| Copias de seguridad (bundles) | `/mnt/project-files/manikin-bundles/` |

## Registro de cambios

- 22 dic 2026: primera versión (juego, avance, cómo se hace, editor de mundos, dónde está cada cosa).
- 22 dic 2026, tarde: README, INTRO.md y DISENO.md puestos al día; todas las ramas unidas en la principal
  (`claude/project-thread-spojz8`). La ROM unida compila desde las salas del editor y pasa todas las pruebas.
- 25 dic 2026: estudio de la técnica de mundos largos, [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), antes del prototipo de la
  fase 1.
- 25 dic 2026: prototipo de salas largas (fase 1), por aprobar: sala ESTACION de 8x2 pantallas y sala BOMBAS de 3x1,
  unidas por una puerta. Se entra por el menú de prueba (sala ESTACION, detrás de las del nivel 1). El centro comercial
  y el editor no cambian. La revisión de la colisión de SERA cuesta menos con el mismo resultado: todas las salas ganan
  tiempo de CPU. La ROM llega a 2 MB; el cartucho es de 16 MB.
- 25 dic 2026: corregido el tamaño del cartucho (16 MB, no 2 MB) y anotado que las salas ESTACION y BOMBAS son solo de
  prueba y no son parte de la historia.
- 25 dic 2026: la ROM ya puede llegar a 16 MB. La SRAM funciona con una ROM grande y las salas largas van en páginas de
  512 KB a partir de los 4 MB (el archivo mide ahora 4,1 MB, con hueco entre 1,9 y 4). Probado en el emulador con una
  ROM de 16 MB; falta en una consola.
- 25 dic 2026: corregido un error del prototipo de salas largas (ROM de los commits 1e7e037 a dd4dd44): 17 de las 25
  salas del nivel 1 se veían con los tiles rotos por falta de RAM. Prueba nueva: `tests/salas_n1.py`.
- 25 dic 2026: primera sala en largo (BODEGA, 5x1 pantallas), por aprobar: arte trazado con las piezas ya aprobadas y
  fondo de 14 franjas de scroll con nubes y letreros en movimiento. Se entra por el menú de prueba, detrás de BOMBAS; su
  salida lleva al piso de ventas de siempre. La bodega actual no cambia. Regla de estilo anotada en DISENO.md.
- 25 dic 2026: anotado lo aprendido de Megametroid (conversores y rutinas del 68000) en TECNICA_MUNDOS.md, sección 16.
- 25 dic 2026: la bodega larga continúa donde termina el prólogo (listones, poste y pedestal de la intro), todo a la escala
  de SERA (32 px por metro), y con humo que entra por las ventanas con Shadow/Highlight y nivel por zona. Por aprobar.
- 25 dic 2026: Edwin aprobó la primera sala. El juego ya empieza en la bodega larga: sus puertas, el pedestal, el mapa y el
  guardado la tratan como la sala 1. La bodega anterior queda solo en el menú de prueba y en el editor. La línea del HUD
  se sube por DMA y ya no se ve gris en la sala con humo.
- 25 dic 2026: piso de ventas en largo, por aprobar (menú de prueba, detrás de BODEGA). Los choques de SERA cuestan menos
  con el mismo resultado: 1.368.000 cuadros de juego al azar dan las mismas posiciones que antes.
- 25 dic 2026: Edwin aprobó el piso de ventas en largo. La bodega, la trasera, electrónica, el atrio y las calderas ya llevan
  a él.
- 25 dic 2026: propuesta de recorrido del centro comercial en salas largas, de 50 a 122 pantallas, con dos atajos nuevos
  (zonas/centro_comercial_recorrido.md).
- 25 dic 2026: Edwin aprobó el recorrido y recordó que SERA no tiene aún todas las habilidades: la nota del recorrido dice
  qué se abre con cada una y el script lo comprueba. El paso de la ciudad a la zona 6 se llama cuevas inundadas, no metro.
- 25 dic 2026: atrio en largo, por aprobar (menú de prueba, ATRIO, detrás de VENTAS). La joyería se ve desde el piso 2 y no se
  alcanza sin el doble salto. Una prueba nueva explora la sala con el núcleo y dice a qué puertas se llega con cada habilidad.
- 25 dic 2026: Edwin aprobó el atrio en largo. Sus siete salas vecinas ya llevan a él. Todavía sin sus cuatro enemigos.
- 25 dic 2026: arreglado el paso por las puertas del piso: al subir, soltar el salto cortaba el impulso y SERA volvía a caer a la
  sala de abajo. Pasaba en todas; se vio en la rampa que sube al atrio.
- 25 dic 2026: cada sala pide solo sus sprites; humo y HUD más baratos. Medidor de CPU por etapas: tests/perfil.py.
- 25 dic 2026: choques y puertas más baratos en el núcleo, con el mismo resultado (tests/test_core.c).
- 25 dic 2026: el desplazamiento del fondo va en una sola DMA y solo si cambió.
- 25 dic 2026: SERA va sin comprimir (43 KB más de ROM). La CPU baja de 252 a 166 líneas de 262 en el peor cuadro de las salas largas.
- 25 dic 2026: enemigos en las dos salas largas: 2 maniquíes poseídos en ventas (solo al volver con la Chispa;
  esperan quietos) y 2 rastreadores y 2 roedores en el atrio. Sin animar. Peor cuadro: 204 líneas de 262, ninguno perdido.
- 25 dic 2026: los 6 enemigos del nivel 1 animados, 98 cuadros. Edwin aprobó las animaciones. El maniquí poseído camina y dispara con las poses
  de SERA; los bichos usan sus modelos aprobados. Ningún cuadro perdido peleando. Detalle: [enemigos/nivel1.md](enemigos/nivel1.md).
- 25 dic 2026: electrónica en largo, por aprobar. Edwin pidió que se viera prerenderizada y realista, no dibujada: materiales
  gastados, luz de los televisores y grises de la bodega. Televisores animados. 173 líneas de CPU de 262, ningún cuadro perdido.
- 25 dic 2026: README al día con lo que se juega hoy.
- 29 dic 2026: Edwin aprobó la electrónica en largo. Sigue el patio de comidas.
- 29 dic 2026: a los roedores también se les da en la cola: los disparos de SERA agachada les pasaban por encima.
- 29 dic 2026: patio de comidas en largo, por aprobar. Ocho locales, ventanal con la ciudad en cuatro capas, y oleadas de
  roedores. 221 líneas de CPU de 262 peleando, ningún cuadro perdido.
- 29 dic 2026: Edwin aprobó el patio de comidas en largo. Sigue la ferretería.
- 29 dic 2026: pedido de Edwin: los voladores, los roedores y el terrestre hacen una ronda fija de ida y vuelta y ya no van por
  SERA; el maniquí poseído y el soldado sí ([enemigos/nivel1.md](enemigos/nivel1.md)). Por aprobar en el juego.
- 29 dic 2026: ferretería en largo, por aprobar. Techo y dos filas de estantes en tres capas de scroll; la Barrida abre la
  salida. 211 líneas de CPU de 262 peleando, ningún cuadro perdido. La ROM pasa a 4,4 MB y su cabecera se ajustó.
- 29 dic 2026: prueba nueva: al entrar a una sala larga nada toca a SERA en dos segundos. En las salas viejas 2, 7, 16, 21, 22
  y 24 algún enemigo sí la golpea al llegar; se corrige al rehacer cada una.
- 29 dic 2026: Edwin aprobó la ferretería en largo y las rondas de los enemigos. Sigue la escalera de emergencia.
- 29 dic 2026: escalera de emergencia en largo, por aprobar. Pozo de seis pisos con luces rojas; se sube y se baja sin
  habilidades. Ningún enemigo toca a SERA al entrar (en la anterior sí). Al elegir una sala larga en el menú, la cámara
  ya empieza sobre SERA: antes bajaba desde el pie de la sala y en esta torre costaba 6 cuadros.
- 29 dic 2026: Edwin aprobó la escalera de emergencia en largo. Sigue el pasillo de vitrinas.
- 29 dic 2026: pasillo de vitrinas en largo, por aprobar. Diez tramos de 240 px con locales, persianas y ventanales a la
  calle en cuatro capas de scroll; tres vainas y dos maniquíes poseídos. Falta la caída desde la sala de cámaras (atajo del
  mapa aprobado): se abre cuando se rehaga esa sala.
- 29 dic 2026: Edwin aprobó el pasillo de vitrinas en largo. Pidió que ningún enemigo dispare sin ver físicamente a SERA.
- 29 dic 2026: ningún enemigo dispara sin ver físicamente a SERA (vaina, soldado y maniquí poseído), por aprobar. Detalle en
  [enemigos/nivel1.md](enemigos/nivel1.md).
- 29 dic 2026: Edwin aprobó la visión de los enemigos. Sigue la juguetería.
- 29 dic 2026: juguetes y deportes en largo, por aprobar. Dos pisos, castillo de juegos, puentes colgantes y un parque de
  diversiones apagado al fondo. Abierto el atajo a electrónica: quien caiga por ahí sin la Chispa la toma al caer.
- 29 dic 2026: Edwin aprobó juguetes y deportes, con el atajo a electrónica así. Siguen la antesala y el jefe.
- 29 dic 2026: antesala del jefe rehecha, por aprobar. Probadores con telón y espejo roto, el pedestal, y el androide aprobado
  esperando a oscuras detrás del vidrio.
- 29 dic 2026: Edwin aprobó la antesala. Sigue el jefe: primero la hoja de poses y ataques, después la pelea.
- 29 dic 2026: hoja de poses y ataques del jefe del centro comercial (`docs/img/jefe_centro_poses.png`), por aprobar. La pelea todavía no está en el juego.
- 29 dic 2026: Edwin aprobó la hoja de poses y ataques del jefe.
- 29 dic 2026: pelea con el jefe del centro comercial, por aprobar (sala 10, detrás de la puerta roja). Si SERA cae, la pelea
  vuelve a empezar con la energía llena. Peor cuadro: 185 líneas de CPU de 262, ninguno perdido. Prueba nueva, `tests/jefe.py`:
  juega la pelea entera en la ROM.
- 29 dic 2026: pedido de Edwin: la cabeza del jefe aguanta más daño, 40 en vez de 22. Lo demás de la pelea queda igual.
- 29 dic 2026: Edwin aprobó la pelea con el jefe del centro comercial.
- 29 dic 2026: pedido de Edwin: la bala de SERA se dibuja en la dirección en que va (horizontal, diagonal o vertical).
- 29 dic 2026: pedido de Edwin: al apuntar quieta, agachada, en el aire o caminando, SERA sujeta el brazo del cañón con la otra mano
  ([img/sera_dos_manos.png](img/sera_dos_manos.png)); corriendo sigue con una. Caminar apuntando tiene ahora sus propios dibujos (antes usaba
  los de correr). El maniquí poseído no cambia.
- 29 dic 2026: Edwin aprobó la bala orientada y la pose con las dos manos. Sigue el sótano, empezando por la rampa.
- 29 dic 2026: rampa del sótano en largo, por aprobar. Primer piso inclinado del juego: SERA baja y sube pisando la pendiente. Las
  franjas de seguridad van pintadas en el suelo, con su perspectiva (pedido de Edwin). El rastreador ya no golpea a SERA al entrar.
  155 líneas de CPU de 262, ningún cuadro perdido. La ROM pasa a 4,5 MB y su cabecera se ajustó.
- 29 dic 2026: Edwin aprobó la rampa del sótano. Sigue el estacionamiento.
- 29 dic 2026: estacionamiento en largo, por aprobar. Primera sala a oscuras: casi todo va en sombra y los soldados solo se ven bien
  al cruzar la luz o al disparar. Agachada detrás de un carro, SERA queda cubierta. Una escotilla cerrada ahora también es piso
  para los enemigos. 192 líneas de CPU de 262, ningún cuadro perdido.
- 29 dic 2026: Edwin aprobó el estacionamiento. Sigue la salida (sala 23).
- 29 dic 2026: culatazo al disparar (pedido de Edwin), aprobado. En cada disparo el cañón se mete hacia el cuerpo y sube un poco, los
  codos se doblan y el torso se va hacia atrás: 4 cuadros de golpe y 3 de vuelta. Está quieta, agachada, caminando, corriendo y en
  el aire, en todas las direcciones. Solo cambia el dibujo: SERA no se mueve de su sitio y la bala sale de donde salía.
- 30 dic 2026: salida a la ciudad en largo (sala 23), por aprobar. Caseta de cobro, rampa que sube, portón roto y la calle con la
  ciudad en llamas; al llegar a la barricada termina el nivel. Un soldado cuida la calle y hay un rastreador abajo. La pantalla final
  salía corrida hacia la izquierda al venir de una sala larga; ya queda centrada y hay una prueba que lo vigila. 179 líneas de CPU
  de 262, ningún cuadro perdido.
- 30 dic 2026: Edwin aprobó la salida a la ciudad. Sigue la oficina (sala 13).
- 30 dic 2026: oficina de seguridad en largo (sala 13), por aprobar. Con ella todo el camino principal del centro comercial está en
  largo. La pantalla de la terminal muestra la transmisión militar con el punto de evacuación. Las salas largas ya no caben en una
  página del cartucho: ahora van diez por página (8 y 9). La ROM pasa a 4,75 MB y su cabecera se ajustó. 131 líneas de CPU de 262.
- 30 dic 2026: Edwin aprobó la oficina. El camino principal del centro comercial está completo en largo. Sigue la sala de cámaras (14).
- 30 dic 2026: Edwin eligió seguir con el cine en lugar de la sala de cámaras (a esa no se entra hasta tener Guardia). Orden de las que
  ya se pueden visitar: cine, ducto del cine, entrada principal y bodega trasera; al final, las que piden mejoras de otras zonas.
- 30 dic 2026: cine en largo (sala 18), por aprobar. Cabina con el proyector encendido, gradas de butacas, vestíbulo con dulcería y la
  pantalla rota con la cuenta de la película. Dos maniquíes poseídos y un rastreador. 179 líneas de CPU de 262, ningún cuadro
  perdido en la pelea.
- 30 dic 2026: Edwin aprobó el cine en largo; pasa a `main`. Sigue el ducto del cine (19).
- 30 dic 2026: ducto del cine en largo (sala 19), por aprobar. Tres cámaras unidas por dos tramos bajos que solo se cruzan con la
  Barrida, ventiladores que giran, la planta del aire acondicionado al fondo y dos roedores que pasan por los tramos. Termina en una
  rejilla cerrada desde donde se ve la ciudad (la salida a la zona 2 no existe todavía). La ROM pasa a 4,875 MB y su cabecera se
  ajustó. 168 líneas de CPU de 262, ningún cuadro perdido.
- 30 dic 2026: Edwin aprobó el ducto del cine en largo; pasa a `main`. Sigue la entrada principal (20).
- 30 dic 2026: música. No hay generadores que entreguen canciones para el chip; Edwin eligió que se componga por código. `tools/musica/chip.py`
  escribe un .vgm para el YM2612 y el PSG, y `tools/musica/lamento.py` es el tema de prueba (re menor, 68 s, triste y lento), por
  aprobar. Todavía no está en el juego.
- 30 dic 2026: a Edwin le gustó el estilo de Lamento y pidió música para intro, título, prólogo, niveles, jefes, escenas intermedias y
  final; que se desespere con crescendos al entrar en el centro comercial, y metal en los jefes. Hechos 14 temas (`tools/musica/temas.py`) y
  puestos en el juego: intro por escenas, título, prólogo, tres tramos del centro comercial y su jefe. Por aprobar de oído. Faltan los de
  las otras zonas, sus jefes, las escenas intermedias y el final, que se harán cuando existan.
- 30 dic 2026: Edwin aprobó la música del jefe. Pidió una sola canción continua de la intro al título, que al acabar sin START vuelva a la
  intro, y otra para el prólogo, desconcertante y con guitarras de acordes largos. Hechas las dos (son 7 temas en total); las escenas
  esperan a la canción y el título entra y sale con fundido. Aprobada por Edwin y en `main`.
- 30 dic 2026: efectos de sonido, 49, hechos por síntesis: pasos, saltos, barrida, overclock, Chispa, impactos, enemigos, puertas, mejoras, menús y toda
  la pelea del jefe. El bajo de la música salió del canal que tapan las muestras. Aprobados por Edwin. Técnica en
  [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 37.
- 30 dic 2026: las siete canciones, también como módulos de Furnace para que Edwin las retoque (`docs/musica/`, `tools/musica/furnace.py`).
- 30 dic 2026: tema de prueba `tools/musica/desolacion.py`, con el carácter que pidió Edwin (triste, desolado, sin esperanza, que crece en los momentos culmen). Falta su aprobación; no está en el juego.
- 30 dic 2026: Desolación, segunda versión: a Edwin le gusta el estilo salvo el instrumento agudo constante. La nota fija pasa del tono electrónico a una cuerda, y la voz que resbalaba, al piano y a una cuerda. Falta su aprobación.
- 30 dic 2026: Desolación aprobada por Edwin. Rehechos con ese carácter la intro, el título, el prólogo y los tres Lamentos (`tools/musica/historia.py`); el jefe no se toca. Las escenas entran en los mismos cuadros. Falta su aprobación para `main`.
