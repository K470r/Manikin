# Notas de trabajo

**Regla (22 dic):** toda tarea que cambie el juego actualiza [docs/ESTADO.md](ESTADO.md) (estado del juego, qué falta,
cómo se hace y el editor) en el mismo commit, con la fecha de arriba y una línea en su registro de cambios.

## 2026-12-16 — arranque
- Repo vacío; rama de trabajo `claude/project-thread-spojz8`.
- Regla: commit pequeño por avance, push inmediato y `git bundle` en `/mnt/project-files/manikin-bundles/`.

## 2026-12-16 — base en SGDK
- Compilador: gcc-m68k-linux-gnu 13.3 (apt) + SGDK ee6870a con libmd.a recompilada (tools/setup/setup.sh).
- Cuidado: `(s16)(x >> 8)` de una variable de 32 bits en memoria → GCC lee una palabra en dirección impar y el
  68000 da ADDRESS ERROR (pasó en main: `movew %a4@(1)`). Usar `a_px()` de inc/core/tipos.h.
- `make debug` falla en el último paso (convsym es .exe); usar release y out/release/symbol.txt.
- Pruebas: `bash tests/run_host_tests.sh` (física en el PC) y `bash tests/run_headless_emulator_test.sh`
  (arranca la ROM en Genesis Plus GX sin pantalla, camina, salta y dispara; capturas en tests/artifacts/).
- Controles provisionales: cruceta camina, C salta (alto según cuánto se sostiene), B dispara la Chispa.

## 2026-12-16 — primera escena precalculada
- `tools/precalc/emblema.py`: el emblema de SERA (ojo en marco hexagonal, cable de red, mancha alienígena) gira y
  "respira" en 64 cuadros de 96x96. numpy hace la rotación y la escala (muestreo inverso, vecino más cercano, así se
  conservan los 16 colores de PAL3) y corta cada cuadro en 144 tiles: 4608 bytes por cuadro, 288 KB en total.
- La Genesis (título, `titulo()` en src/main.c) solo copia: en cada borrado vertical pone el mapa sobre el banco que
  se llenó en el cuadro anterior y manda por DMA el cuadro siguiente al otro banco. 60 cuadros por segundo, sin
  cortes: `tests/check_emblema.py` compara 20 capturas seguidas con los cuadros precalculados (enteros y en orden).
- Siguiente paso posible: quitar tiles repetidos entre cuadros y comprimir; probar escenas más grandes a 30 cuadros
  por segundo, y suelos en perspectiva con desplazamiento por línea.

## 2026-12-16 — SERA como maniquí robótico articulado
- Edwin eligió el cuerpo: maniquí robótico estilo humanoide moderno (plata y gris, cabeza ovalada lisa, articulaciones
  visibles). Inspiración, no copia: nada de un modelo real, de la película ni de otros juegos.
- `tools/art/sera.py` es un esqueleto propio: cada pose son ángulos de hombro, codo, cadera y rodilla; dibuja cápsulas
  sombreadas en una hoja de 48x48 por cuadro (res/sprite/sera.png, vista previa docs/img/sera_hoja.png). Genera
  `inc/core/sera_anim.h` (enum de animaciones, cuadros por animación y posición de la mano por cuadro) y PAL2.
  `tools/art/gen_provisional.py` lo llama; correr ese script regenera todo el arte.
- En rescomp el sprite va con tiempo 0 y el núcleo elige animación y cuadro (`SPR_setAnimAndFrame`). La carrera
  avanza un cuadro cada 8 px recorridos.
- Controles: abajo quieto se agacha (caja de 26 px de alto, no camina; se levanta solo si hay lugar), arriba apunta
  arriba, arriba + lado en diagonal arriba, abajo + lado (o abajo en el aire) en diagonal abajo. Al cambiar de lado en
  el suelo se ve el giro de frente (6 cuadros). La Chispa sale de la mano en la dirección apuntada.
- El script del emulador sin pantalla ahora también se agacha, dispara arriba, corre en diagonal y gira (530 cuadros).
- 15:44: a Edwin no le gustó el aspecto de este maniquí; pasará una referencia. El sprite actual queda como provisional
  hasta entonces (no rehacer el dibujo antes). Regla de mecánicas anotada en DISENO.md: descripción propia primero,
  código y valores propios después; nada traducido ni copiado del decomp.
- 16:14: Edwin aclaró que se puede leer el decomp para entender una mecánica; el código, las tablas y los valores de Manikin se escriben desde cero y se afinan probando.

## 2026-12-16 — SERA según los dibujos de Edwin
- Edwin mandó dos hojas de dibujos suyos (pulidos con otro agente) y el nombre del juego: SERA - Manikin. Los dibujos
  son referencia: `tools/art/sera.py` redibuja todo desde el esqueleto (cápsulas con borde propio para separar piezas,
  casco con visor, núcleo en el pecho encima del brazo para que siempre se vea, cañón dorado en las poses de apuntar).
- Cuadros de 48x56 (rescomp `6 7`); el origen sigue en los pies. Antes eran 48x48 y apuntar arriba se salía del cuadro.
- PAL2: 1 contorno, 2-4 grises, 5-7 crema, 8-10 cian, 11-12 oro, 13 núcleo (cian en A, rojo en B), 14-15 libres.
  La Chispa usa 8-10. `pal_sera_danada` en inc/paletas_gen.h; en la sala de prueba A alterna las dos.
- Física: camina a 1.5 px/cuadro y tras 30 cuadros en la misma dirección acelera a 2.5 (corre). Derrape de 6 cuadros al
  dar la vuelta en el suelo. Pose de aterrizaje 6 cuadros si cae a más de 4 px/cuadro.
- La prueba de disparo hacia arriba se hace en x=200: en x=100 la plataforma de la fila 50 apagaba la Chispa.
- Diseño de la cabeza dron (mejora, vuelo corto al principio, barra verde-amarillo-rojo del cuerpo solo) anotado en
  DISENO.md para más adelante.
- `tools/art/hoja_poses.py` arma docs/img/sera_poses.png y sera_poses_danada.png (poses ordenadas como los dibujos de Edwin, para comparar).

## 2026-12-16 — SERA completo en la sala de prueba (tarea "todos sus estados y mecánicas")
- Núcleo reescrito como máquina de estados (`src/core/jugador.c`): NORMAL, PARED, DASH (Overclock), BARRIDA, BOLA,
  DESACOPLE, SOLO (cabeza dron), ACOPLE, ASCENSO, COLGADO, GOLPE, APAGADO. Valores ajustables en `aj`
  (`inc/core/ajustes.h`), que el menú de prueba cambia en vivo. `src/core/mundo.c` tiene la sala, los blancos, el
  rastreador, el piso eléctrico y Guardia II.
- Valores de partida (todos propios y tocables desde START): caminar 1.5 px/cuadro, correr 2.5, salto 5.46,
  gravedad 0.18, Overclock 5.0 durante 14 cuadros, aguante del cuerpo solo 3 s (x2 con Guardia I, x3.5 con Guardia II),
  alcance de la cabeza 96 / 200 / 300 px, energía 99, golpe del rastreador 12, piso eléctrico 8, barra vacía 20.
- Arte: corregí el signo de la inclinación del torso (correr y Overclock se iban hacia atrás). 28 animaciones; la cabeza
  dron es `res/sprite/dron.png` (16x16, 7 cuadros). Objetos de prueba en PAL3 (`pal_objetos`).
- HUD en el plano WINDOW: energía, barra del cuerpo (verde > 50 %, amarillo > 25 %, rojo), estado, apuntado y avisos.
  La fuente del HUD (`res/gfx/fuente.png`) es la de SGDK con fondo opaco, para que la ciudad no se vea entre letras.
- Menú de prueba (START): las letras usan el mismo fondo opaco; se borra el plano B mientras está abierto. Tarda unos
  cuadros en dibujarse: en los guiones del emulador conviene esperar ~12 cuadros antes del primer botón.
- La ROM pasó a 512 KB (`src/rom_header.c`, fin de ROM 0x07FFFF).
- `tests/escenas.py`: una escena por mecánica, cada una arranca la ROM de cero y usa el menú; arma una hoja de 40
  capturas rotuladas (docs/img/mecanicas.png) y GIF de pared, túneles y cable. En el harness cada botón va como rango
  `a-b:boton` (un cuadro suelto no se entiende).

## 2026-12-16 — Lo que entendí del decomp sobre poses y animación (lectura, sin copiar nada)
Edwin pidió a SERA más grande que el personaje de Super Metroid y con mejores articulaciones. Leí en el decomp
(K470r/Megametroid, `src/core/samus_move.c`, `samus_pose.c`) cómo se organiza la animación, para entender la idea y
hacer la nuestra. No traduje funciones ni copié tablas ni valores.

- Tamaños de referencia: allá la caja de colisión es de 10 px de ancho (radio 5) y unos 42 de alto de pie, en una
  pantalla de 256. SERA tenía 12x42 en una de 320, o sea que en pantalla se veía más chica.
- Allá la "pose" junta tres cosas: hacia dónde mira, qué está haciendo (correr, saltar, agacharse…) y hacia dónde
  apunta. Cada pose trae su propia altura de caja y su tipo de movimiento.
- Cada pose tiene una lista de esperas, un número por cuadro (cuántos cuadros de pantalla dura ese dibujo). Algunos
  valores de la lista no son esperas sino órdenes: volver al principio, saltar a otro cuadro, o pasar a otra pose al
  terminar. Con eso hacen las poses de paso (arrancar un salto, darse vuelta, caer al piso) sin escribir lógica aparte.
- Al cambiar de pose se reinician el cuadro y el contador. El contador baja uno por cuadro y al llegar a cero avanza.
- En el agua o con mejoras de velocidad cambia el ritmo: se alarga o se acorta la espera, no se redibuja nada.
- El dibujo se arma con la mitad de arriba y la de abajo por separado, así el brazo que apunta se combina con
  cualquier cuadro de las piernas.

Lo que hice con eso, a mi manera (ver la sección siguiente): SERA mantiene sus estados de juego en `jugador.c`; la
animación es aparte. `tools/art/sera.py` exporta para cada animación sus esperas y qué hacer al terminar (repetir,
quedarse en el último cuadro o pasar a otra animación). `animar()` decide la animación que corresponde al estado y,
si viene de otra, intercala una de paso (arrancar, frenar, girar, despegar, aterrizar). Caminar y correr siguen
atados a la distancia recorrida para que los pies no patinen. No partí el dibujo en mitades: el esqueleto ya genera
cada combinación de brazo y piernas.

## 2026-12-16 — SERA más grande, con más articulaciones y transiciones

Pedido de Edwin: SERA era muy pequeña; la quiere más grande que el personaje de referencia y con mejores
articulaciones y movimientos.

- Medidas. Referencia del decomp: caja de 10x42 en una pantalla de 256 de ancho. SERA antes: caja 12x42, cuadros
  48x56. SERA ahora: caja 16x56 (agachada 34, barrida 26, esfera 18), cuadros 64x72 (sprite de 8x9 tiles). La
  pantalla nuestra es de 320x224, así que SERA ocupa la cuarta parte del alto de la pantalla.
- Física escalada por 4/3 (velocidades, salto, gravedad, dash, barrida, esfera, riel, cable, alcances de la cabeza y
  de los disparos), con valores redondeados a mano. El salto llega a ~100-118 px.
- Aterrizaje pesado solo cuando cae más rápido que `J_PESADO` (7,5 px por cuadro, más alto que un salto normal); un
  salto normal aterriza con `ATERRIZA_SUAVE`.
- Sala de prueba: columnas hasta la fila 46, hueco de barrida de 32 px y de esfera de 24 px, blancos y rastreador a
  la altura nueva del disparo (de pie -44, agachada -31).
- Esqueleto (`tools/art/sera.py`): muñeca y palma con pulgar, hombrera que gira con el brazo, pie en dos piezas
  (talón-planta crema y punta gris) que se dobla, tobillo, pelvis que se inclina, cintura segmentada, pecho que
  respira, cabeza que puede girar hacia la cámara. Las poses siguen escritas en las medidas viejas y `pose()` las
  escala por 4/3.
- Ciclos: quieta 8 cuadros (respira), camina 12 (pelvis, brazos con retraso, cabeceo), corre 10, sube y cae 3 cada
  uno. Transiciones nuevas: ARRANCA, FRENA, GIRA (de frente y tres cuartos), DESPEGA, ATERRIZA_SUAVE. Disparar o
  cambiar de familia corta la transición.
- Comparación: `tools/art/comparar_tamano.py` hace `docs/img/sera_tamano.png` (pantalla antes y ahora, y cuadros a
  escala x3 con las cajas) y `docs/img/sera_ciclos.gif`. La caja de referencia va como rectángulo gris, sin arte.
- La cabeza dron sigue de 16x16.

## 2026-12-16 — SERA como maniquí articulado en 3D (estilo para aprobar)

A Edwin no le gustó el sprite y mandó como inspiración fotos de maniquíes articulados genéricos. Rasgos tomados
(sin copiar ninguna figura ni sus marcas): cabeza facetada sin rostro, tronco en placas (pecho, abdomen, pelvis),
miembros en segmentos rectos de color, uniones negras a la vista (cuello, hombros, codos, muñecas, cintura, caderas,
rodillas, tobillos), manos negras grandes, pies tipo bota, proporciones esbeltas. Se mantienen el visor y el núcleo
cian de las hojas de Edwin.

- `tools/art/sera3d.py` arma el maniquí con piezas convexas (cajas con aristas biseladas, recortadas por planos) y
  lo dibuja con un rayo por píxel hacia la cámara y z-buffer, a 3x de resolución; cada píxel final toma el color
  que más se repite en su bloque. Luz fija; cada material tiene 4 tonos. Contorno por fuera, línea donde una pieza
  tapa a otra más atrás y costura de un píxel entre placas vecinas.
- La pose sigue saliendo de `sera.pose()` (las mismas 33 animaciones y transiciones): solo cambia el dibujo.
  El cuerpo gira 28° hacia la cámara para que se vean dos caras de cada pieza; `frente` y `giro` lo llevan a 90°.
- Carcasa en los índices 14, 5, 6, 7 de PAL2 (CAR0, CR_D, CR, CR_L): una mejora puede cambiar el color de la
  carcasa cambiando solo esos cuatro colores (ver la fila de colores en `docs/img/sera_estilo.png`).
- Hoja de aprobación: `tools/art/hoja_estilo.py` hace `docs/img/sera_estilo.png` (quieta, camina, corre, apunta,
  agachada, salto, x3, con el SERA anterior al lado) y `docs/img/sera_estilo.gif`.
- Pendiente tras la aprobación: afinar las poses una por una (barrida, pared, riel, cable, golpe, apagado), la
  esfera (sigue en 2D) y la cabeza dron 16x16 con la cabeza facetada nueva.

## 2026-12-16 — Salto sentado y salto giratorio

- Edwin: el salto normal estiraba demasiado brazos y piernas; ahora SUBE y CAE (y el segundo cuadro de DESPEGA) usan
  una pose recogida, como si fuera a sentarse: muslos al frente, rodillas dobladas, antebrazos hacia adelante.
- Edwin pidió un salto giratorio. Regla propia: `quizas_girar()` lo activa en cualquier salto que sale a más velocidad
  que caminar (carrera, overclock, barrida, pared); `gira_aire` se apaga al tocar el suelo, chocar, apuntar,
  disparar o cambiar de estado. Animación SALTO_GIRO: un ovillo que `sera.rotar()` gira 45° por cuadro (8 cuadros,
  3 de espera); el giro rota todos los puntos de la pose alrededor de su centro y lo deja en el medio de la caja.
- Prueba en `tests/test_core.c` (corriendo gira, caminando no, disparar lo corta) y escena "giro" con su GIF.

## 2026-12-16 — Contorno y rebote en la pared solo girando

- Edwin preguntó si con contorno quedaba mejor. `sera3d.dibujar(p, contorno=...)` pone un contorno de 1 px por fuera
  de la silueta; `sera3d.CONTORNO` elige el de la ROM: G2, el gris oscuro de las uniones (el negro casi no se ve sobre
  fondos oscuros; el gris se ve en los dos). La hoja de estilo compara sin contorno, negro y gris sobre fondo claro
  (el mismo tono de la carcasa, el peor caso) y oscuro.
- Edwin decidió que el salto de pared solo funcione con el salto giratorio y sea el rebote clásico: dirección contraria
  a la pared + C a la vez. Implementación propia en `rebote()` (src/core/jugador.c): girando en el aire, con pared a
  `J_REBOTE_DIST` (6) px o menos, y la contraria y C pulsadas con `J_REBOTE_VENT` (6) cuadros de margen entre una y
  otra (se guardan en `t_salto`, `t_izq`, `t_der`). Sale a `vcorre` con 7/8 del salto, `J_PARED_BLOQ` cuadros sin
  control horizontal y sigue girando.
- Se quitó el estado E_PARED (pegarse y resbalar) y su salto: chocaba con el rebote clásico, que se hace sin
  pegarse. Los cuadros ANIM_PARED siguen en la hoja por si vuelven. Tocar una pared ya no corta el giro.
- Pruebas en `tests/test_core.c` (rebote, casi a la vez, demasiado separados, sin girar, sin la mejora) y escenas
  "rebote" (zigzag entre las columnas; los tiempos se midieron con el núcleo en el PC, 10 cuadros entre paredes) y
  "sin_giro".

## 2026-12-16 — Contorno gris aprobado; esfera y cabeza dron en 3D

- Edwin eligió el contorno gris (G2), el que ya llevaba la ROM.
- `sera3d.render_piezas(piezas, W, H)` rasteriza cualquier lista de piezas en un cuadro de cualquier tamaño;
  `render(p)` la usa para el cuerpo. `sera3d.cabeza()` arma el casco facetado y lo usan el cuerpo y el dron.
- Cabeza dron (`sera3d.dron`, `dron_hoja`): el mismo casco a 1.1x en 16x16, con la unión negra del cuello abajo,
  propulsor 2D atrás y la luz del cable al engancharse. Mismos 7 cuadros que antes en res/sprite/dron.png.
- Esfera (`sera3d.esfera`, la usa `sera.bola`): ocho placas de carcasa en anillo, anchas y angostas alternadas, sobre
  un centro negro con el núcleo cian; el anillo se inclina hacia la cámara. Rueda 22.5° por cuadro: con placas
  alternadas el dibujo se repite cada 90°, así que los 4 cuadros dan una vuelta continua. El 2D quedó en `bola2d`.
- Barrida: los dos brazos van adelante (el de atrás asomaba por encima de la cabeza).
- La hoja de estilo suma esfera, barrida, overclock, golpe, apagada, cable y riel, y la cabeza dron x6.

## 2026-12-16 — Mapa del mundo y fondos de ejemplo de las 9 zonas

- `tools/mundo/mapa_mundo.py` dibuja `docs/img/mapa_mundo.png`: corte del planeta con las 9 zonas de Edwin, cada
  cuadrito es una pantalla, rombos = mejoras, círculos = vueltas con la cabeza dron, cuadros azules = tomas de red,
  línea blanca = paso entre zonas, punteada amarilla = atajo. Imprime el cálculo de ROM del mapa (371 × 344 B).
- `tools/fondos/`: `genesis.py` (paleta de 9 bits, tiles 4bpp con quitar repetidos y espejos, mapas, `reducir()` que
  fusiona los tiles menos usados con el más parecido hasta caber en el presupuesto), `dibujo.py` (capas que se repiten
  en horizontal, degradados con trama Bayer, nubes, edificios), `zonas.py` (un fondo por zona: plano B 512×256,
  plano A 512×224, bandas de scroll, tiles animados, ciclos de color, ondas, agua, relámpago) y `fondos.py`
  (hoja `docs/img/fondos_zonas.png`, GIF por zona simulando el VDP línea por línea, y exportación).
- Presupuesto: plano B ≤ 480 tiles, plano A ≤ 640. Ciudad, base, selva y núcleo se pasaban; `reducir()` fusionó
  63/91/20/110 tiles. El núcleo usa un campo que se repite cada 64 px.
- Los datos para la ROM (`res/fondos/*.bin`, `inc/fondos_gen.h`) ya salen, pero la lista de recursos está en
  `res/fondos/fondos.res.pendiente` y no entra en la compilación: pesan 244 KB sin comprimir y la ROM es de 512 KB
  (452 usados). Se activa cuando exista el motor de fondos (con compresión o ROM más grande).
- Decidido para el motor: el HUD pasa a PAL3 para que el plano B tenga una paleta entera por zona; el plano B no usa
  el índice 0; el agua cambia PAL0 y PAL1 con una interrupción por línea (SERA en PAL2 no cambia).
  Cuidado: `MAP_scrollTo` en modo HSCROLL_LINE manda su propia tabla por DMA_QUEUE y pisa la nuestra si va después;
  `VDP_drawText` escribe por CPU y choca con la interrupción por línea (envolver el HUD con SYS_disableInts).

## 2026-12-16 — Sala de recarga, líquidos, motor de fondos, mapa con caminos y estilo realista

- El juego arranca en `SALA_RECARGA` (estación de recarga de la tienda) con una entrada: SERA apagada se dobla y
  despierta (`INTRO_T`). Salas: RECARGA, PRUEBA (mecánicas), LIQUIDOS (agua y magma; Lastre y Refrigerante son las
  mejoras que quitan el freno). El menú de prueba tiene filas nuevas: SALA, LASTRE y REFRIG (`MI_TOTAL` 21).
- Motor de fondos (`src/fondo.c`): plano B por bandas con su velocidad, línea del agua por H-int, ciclos de color
  de la sala. El HUD va en PAL3 y se carga una vez.
- Mapa: Edwin aprobó el recorrido principal; `tools/mundo/mapa_mundo.py` dibuja caminos alternativos (verde) y
  secretos (rosa); cada paso se abre con una mejora. 442 pantallas.
- Pruebas: `tests/escenas.py` primero pasa a la sala de prueba por el menú y espera 30 cuadros (cambiar de sala
  recarga gráficos y se come el START siguiente). La lista de `run_headless_emulator_test.sh` usa "rebote" (la escena
  "pared" ya no existe).
- Mapeador SSF2: cabecera `SEGA SSF` y SGDK con `ENABLE_BANK_SWITCH 1` (setup.sh lo pone y recompila la librería;
  marca `.manikin_lib_ssf`). Todas las pruebas pasan con la ROM así.
- Estilo realista (`tools/realista/`): `trazador.py` (rayos con grupos de 10 objetos para ir rápido: el centro
  comercial tarda ~80 s), `relieve.py`, `materiales.py`, `ruido.py`, `conv.py`, una `zona_*.py` por zona y
  `muestra.py` (hoja y GIF; `--cache` reusa /tmp/zN*.npy). Lecciones: la Genesis no tiene detalle por debajo del
  primer nivel de brillo (1/7), así que las sombras con textura deben quedar arriba de ese nivel; dos paletas sin
  colores en común dejan costuras de tile en las zonas lisas (por eso el núcleo común); copiar el tile más parecido
  deja escalones, mejor redibujar el promedio del grupo con trama.

### Paralaje por bandas (pedido de Edwin, Dec 16 22:40)
- Ciudad: tres franjas de nubes (filas 0–58) con velocidad y deriva propias, bruma lisa entre las nubes y los edificios (esconde que cambia la velocidad), edificios a 0,5 y piso con gradiente por línea. El humo son 8 cuadros en rectángulos alineados a tiles que se reescriben por DMA; solo vive debajo de la fila 58 para no cruzar bandas.
- Cuevas: techo (filas 0–72) a 0,5, galería del fondo sola en 72–176 a 0,22, piso 176–256 de 0,5 a 0,8. Las estalactitas y estalagmitas cercanas se recortan para no entrar en la banda del medio.
- Regla: nada puede cruzar el borde de una banda, o se corta al moverse. Todo el plano B debe empatar cada 512 px (periodica() / distancia que da la vuelta).

## 2026-12-16 — Las 9 zonas y la sala de recarga en estilo realista

- Una `zona_*.py` por zona en `tools/realista/` y `zona_recarga.py` para la primera sala. `muestra.py` arma la hoja
  completa (`docs/img/estilo_realista.png`) y un GIF por zona; `--zonas 3,4` hace solo algunas y `--hoja x.png`
  cambia el nombre. Para volver a renderizar una zona hay que borrar `/tmp/zN*`.
- Efectos nuevos y cómo los hará el motor:
  - Lluvia (base militar) y brasas (magma): sprites compartidos (`gota_sprites()`, `lluvia(t)` da las posiciones).
  - Relámpago: en los cuadros de `destellos` se aclaran las paletas (solo CRAM, cero tiles).
  - Agua (cuevas inundadas): debajo de la fila `agua` la H-int cambia a paletas teñidas y el scroll por línea hace
    ondular los dos planos; los sprites se tiñen pero no ondulan.
  - Onda por línea (calor del río de lava): sexto elemento de una banda, `(amplitud, periodo)`.
  - Regiones animadas (humo, cascadas, plasma, pulsos de energía, baliza): rectángulos alineados a tiles de 8
    cuadros reescritos por DMA; sus tiles extra van en ROM (de 300 a 2100 por zona, sobra lugar en 16 MB).
- Paletas: `paletas_conjuntas` toma `COMUN` (tamaño del núcleo común, 10 en escenas grises o moradas para quitar
  costuras de tile) y `OSCURO_GRIS` (los oscuros del núcleo se fuerzan a gris; magma lo apaga para no verse gris).
- Lección: un halo grande y suave sobre fondo oscuro deja escalones de tile si es muy fuerte; bajarle intensidad y
  alargar la caída los quita (núcleo abisal). Todo halo se multiplica por una ventana que lo apaga en el borde de su
  banda.
- `materiales.ladrillo`: el relieve restaba booleanos (numpy no lo permite); arreglado.


## 2026-12-16 — Las salas realistas dentro del motor

- `tools/realista/exportar.py` convierte cada zona (plano B en BIN, plano A en PNG de 8 bpp, dos paletas PAL0/PAL1
  compartidas) y genera `inc/real_gen.h` y `src/core/vitrinas_col.c`. Las 9 zonas entran como "vitrinas" (salas de
  muestra planas, SALA_Z1..Z9) y la sala de inicio (`sala_inicio.py`, 800x224) es la primera sala jugable.
- VRAM: `SPR_initEx(240)` deja unos 1200 tiles de usuario; con el HUD (≈53) el plano A + el plano B de una sala
  deben quedar en ≤ ~1147. Sprites: 144 base + lluvia 56 + brasas 8.
- Recursos SIN compresión (`TILESET … NONE ALL`, `MAP … NONE 0`): con BEST la sala tardaba en cargar y la escena de
  prueba perdía pulsaciones del menú. Cada vez que la ROM crece hay que mover el fin de ROM en `src/rom_header.c`
  (rom_sanity lo revisa).
- `peso_b` baja el peso del plano B al escoger las paletas; en la sala de inicio el B dominaba (0,3).
- `PLATAFORMAS = {zona: [(fila_px, x0, x1)]}` agrega filas sólidas a la colisión de una vitrina (selva: tronco y rama).
- Partículas (`src/particulas.c`): lluvia en Z3, brasas en Z2 y Z7, pulsos cian por los cables en la sala de
  recarga (más rápidos durante la intro). Arte en `tools/art/particulas.py`.
- Prueba: `tests/vitrinas.py` entra a cada vitrina y juega la sala de inicio; deja `vitrinas.png` e `inicio.png`.


## 2026-12-17 — Colores del atrio, doble salto e intro

- Atrio (z11) con colores sucios: la paleta 0 se juntaba en 7 colores porque varios tonos caían en el mismo nivel de
  la Genesis. `conv.paleta()` ahora quita repetidos después de `ajustar` y llena los huecos con los píxeles peor
  representados. Grises con tinte (malva, manchas verdes): `sala_atrio.neutro()` vuelve gris lo casi gris (con un
  toque azul), `rampa` fija una escala de grises en la paleta 0 y `conv.croma(p)` pesa más el color que la luz en la
  distancia OKLab (2,5 en el atrio). `exportar.sala(..., rampa=, peso_croma=)`.
- Doble salto (`M_DOBLE`): solo en el salto giratorio, pulsando C entre 6 cuadros antes y 10 después del punto más
  alto (`J_DOBLE_ANTES/DESPUES`). Da `-salto*7/8` y se gasta hasta tocar suelo o rebotar en pared.
- Intro (`docs/INTRO.md`, `tools/intro/`):
  - Túnel (escena 5): una imagen fija por plano con índices de color por banda de profundidad; avanza girando la
    paleta (cero tiles por cuadro, 60 fps). Se calcula un cuarto y el resto sale con volteos H/V. Tres paletas por
    distancia (cerca, medio, lejos) y bordes de banda con tramado bayer para que no se vea plano.
  - Planeta (escena 3): región de 192x184 copiada en 3 borrados verticales con doble banco (20 fps). Nave en el plano
    A movida por scroll, cápsulas como sprites, temblor con scroll vertical.

## 2026-12-17 — Jefe gigante del centro comercial

- Edwin pidió jefes enormes y súper fluidos, con escena de armado y partes que se pierden al dispararles. Regla en
  DISENO.md ("Jefes"); propuesta en docs/jefes/estrella.md.
- tools/jefes/sdf.py: trazador de campos de distancia con numpy (luz principal, contorno, luces de punto, sombra
  suave, oclusión). estrella_partes.py arma las piezas; estrella.py hace la muestra (SS=1 para probar rápido).
- La primera versión del cuerpo con máscaras 2.5D se veía tosca; se rehízo en 3D. La luz magenta del núcleo teñía
  todo el torso: radio bajado a 26.
- Medido: cuerpo entero 402 tiles distintos, fondo 297. Los recortes de los brazos por ángulo (36 tiles) son una
  estimación, falta medirlos.
- Rechazada la versión de campos de distancia. Segunda versión realista con Blender (bpy 5.3 por pip, Cycles CPU,
  denoise OIDN, vista AgX). Ojo en bpy: después de cambiar location/scale, `matrix_world` no se actualiza solo; las
  cajas y esferas ponen la matriz directa y se llama `view_layer.update()` antes de componer matrices. Luces
  invisibles a la cámara y a los reflejos (si no, salen como rectángulos o bolas rosadas).
- Escala: 1 m = 40 píxeles (SERA de 1,8 m = 72 px). Cámara 90 mm a 20 m; el piso cae en la fila 196.
- Paso a la Genesis (`estrella_fija.py`): paletas de la tienda a mano (PAL0 fría y PAL3 cálida con 8 grises
  compartidos), PAL1 del jefe por k-medias. Los tiles del fondo tapados del todo por el cuerpo se ponen negros (no
  gastan VRAM). Las dos primeras filas del render traen ruido: se copian de la tercera.
- Pantallas de televisor: el ruido fino del material se promediaba a 320 x 224 y quedaban lisas; el ruido ahora es
  grueso (escala 16 a 28) con bandas anchas y emisión 1,6.
- La fibra del jefe usa solo PAL1 (al elegir paleta por tile salían parches grises); el montón elige entre PAL0 y
  PAL1 (filas de tiles 0 a 15 siempre fibra; abajo, por luz y tono cálido del tile).
- Tercera versión del jefe (referencia de Edwin: androide gigante sucio en un centro comercial abandonado):
  `blender_estrella2.py` + `estrella2_fija.py`. Con k-medias el jefe salía todo rosado: PAL1 a mano (8 grises
  neutros; con grises tintados las placas salían verdosas). La luz roja de relleno del pecho teñía la gabardina por
  dentro: bajada de 25 a 6 W. Máscara de enfoque antes de cuantizar (los cantos se ablandan al bajar a 320 px).
- `art3d/bl.py`: en `malla` con grosor, la subdivisión va antes del SOLIDIFY (si va después, el canto se redondea y
  la placa parece un almohadón). `mat_placa` suma mugre fina y chorreado vertical.
- `art3d/androide.py`: músculos de brazos y piernas como haces de cables alrededor de un alma oscura; placas de
  brazos y piernas partidas en dos con un hueco; hombreras en dos capas (la toma redonda parecía un ojo).
- Vista de tres cuartos (giro de 28 grados en el jefe, 58 en SERA): de frente el androide parece de tubos.
- Etapas de SERA: `tools/sera/blender_etapas.py` y `etapas_hoja.py`. Cámara ortográfica de 1,7 m de ancho para
  los sprites (el `ortho_scale` cuenta el ancho porque la cámara tiene `sensor_fit` horizontal).

## Sombreado tipo cómic para fondos (17 dic)

- `tools/jefes/blender_comic_fondo.py` + `estrella_comic_fija.py`: en vez de render fotográfico + cuantizar, Blender
  saca pasadas exactas (clase de material por emisión con vista "Raw", luz en blanco mate, profundidad y normal) a
  la resolución de la Genesis con `cycles.filter_width = 0.01` (un rayo al centro de cada píxel: sin suavizado).
  Cada material es una "clase" que se reconstruye por pasada (`construir`).
- Umbrales de tono relativos al percentil 80 de la luz de cada clase; con umbrales fijos las caras planas quedaban
  justo en el borde y salía grano (y tiles distintos de sobra). Mediana 3x3 dentro de la clase antes de cuantizar.
- Líneas finas (juntas, grietas) de al menos 0,03 m y centradas en un píxel; de 0,02 m se cortan.
- Cámara ortográfica alineada: múltiplos de 0,2 m = bordes de tile, las piezas repetidas comparten tiles.
- Leviatán: `bl.CAJA_APLICA = True` pone la medida de la caja en la malla (texturas por coordenadas del objeto en
  metros); `chatarra.viga` compone con la matriz que ya tiene (antes perdía la escala).

## Jefes en estilo realista (17 dic)

- Edwin rechazó el cómic de colores planos ("parece del juego de los Simpsons"). Se vuelve al estilo de las zonas
  aprobadas. Para que el jefe se lea: fondo más oscuro y frío, sombra suave alrededor del jefe, luz de borde,
  partes encendidas y contorno oscuro de 1 píxel (tools/jefes/realista_fija.py).
- Tramado solo en degradados: conv.tramar, plano_multi y reducir_rgb aceptan la fuerza de la trama por píxel.
- conv.reducir ya no junta un tile con huecos transparentes con uno lleno (antes se veían tiles ajenos en el cielo).
- En Cycles un volumen (humo, bruma) no se tapa con holdout: va en una colección aparte y se excluye de las capas
  del jefe.


### Leviatán Vial, fondo lejano de la ciudad (17 dic)
- Edwin aprobó el jefe del centro comercial en estilo realista y, del Leviatán, la plataforma y la forma del jefe.
  El fondo lejano ahora es el plano B aprobado de la ciudad (nubes en tres franjas, humo, edificios en llamas):
  `tools/jefes/leviatan_ciudad_fija.py`. Lección: las paletas del fondo calculadas junto con la autopista gris
  ensuciaban el cielo de rojo pardo; mejor una paleta entera para la ciudad y otra de grises para la autopista.
  1143 de 1147 tiles; las garras por DMA al animar.

## Silo-Hidra, imagen fija realista (17 dic)
- 1114/1147 tiles con lluvia (48) y SERA (72). El render de Blender sale rojizo: `silo_fija.py` enfría el blindaje (DESAT 0.45, TINTE 0.9,1.0,1.04) sin tocar luces rojas ni franjas amarillas, y pinta el ojo-radar rojo con centro claro.

## Silo-Hidra v3, máquina alienígena (17 dic)
- `silo_fija.py`: el brillo rosado de las juntas (rojo > 1.4 verde y azul > 0.7 verde) se vuelve rojo saturado antes de enfriar;
  el óxido es naranja (azul mucho menor que verde) y no entra. Mediana 3x3 fuera de las luces para que el blindaje haga
  placas limpias. Los grises oscuros con algo de rojo se redondean en la Genesis a granate puro (36,0,0): se dejan neutros.
  El ojo se busca cerca de su sitio en pantalla (OJO=fila,columna), porque la cúpula blanca también brilla.

## Devorador de Esporas, imagen fija (17 dic)
- Metabolas: con el umbral por defecto (0.6) las piezas no se funden y la bestia queda en bolas sueltas; con
  `mb.threshold = 0.3` y elipsoides solapados a lo largo de cada hueso de la pata, el cuerpo sale de una pieza.
- Las luces puntuales pegadas a los sacos emisivos los queman a blanco: van a más de un metro del cuerpo.
- `devorador_fija.py` reconoce los sacos por el color (verde alto, azul bajo) y los pasa a amarillo-verde encendido.

## Matriarca Basalto, imagen fija (17 dic)

- Obsidiana: casi negra (0.012-0.05), rugosidad 0.22 y capa de barniz; con base gris clara se veía como piedra pómez.
- Escamas: elipsoides de 8 segmentos sin suavizar, colocados sobre la superficie del elipsoide del cuerpo y
  orientados por su normal. Las cajas se veían de juguete.
- La caja de lava con emisión 8 pintaba todo de dorado; con 2.5 y más abajo, la obsidiana queda gris fría.
- Armado: el cuerpo se renderiza sin hueco detrás de las pinzas (sin holdout) y el sprite se lleva 4 px del hombro.
- Plano B: los oscuros rojizos de la paleta del fondo se fuerzan a neutros (si no, la Genesis los vuelve granate),
  menos los naranjas de verdad (r > 1.8 b).
- Matriarca v2: un café oscuro que en la Genesis redondea a R=G con poco azul se ve verde oliva; se baja el verde un
  nivel (función cafe() en matriarca_fija.py). Desenfocar 1.2 px el plano B lejano reduce los bloques del reductor.

### Jefe del centro v5.1 (17 dic): atrio y manos limpios
- Edwin: el atrio salía con manchas rosadas y verdosas. Causa: `paletas_conjuntas` elige grises tibios (433, 322,
  211) que en la Genesis se ven rosados. Arreglo: `pal_a` con las dos paletas del fondo a mano: concreto beige y gris
  tibio con óxido (R≥G≥B, sin R>G=B) y pizarra/vidrio/cielo (G≥R). Las medias de color quedan iguales a su dibujo.
- `red_a="rgb"` (reducir_rgb: junta tiles por su imagen y los redibuja) deja el fondo con menos escalones que
  `reducir`. BOX en vez de NEAREST: menos motas en el piso. `sin_motas` (píxel sin vecino de su color → el color
  común de sus vecinos) en el fondo y en los antebrazos; en el cuerpo NO: borra los puntos oscuros del detalle.
- Manos: los antebrazos sin juntar tiles (113, todo lo que piden); el atrio baja a 625. Total 1140 de 1147.

### Jefe del centro v5 (17 dic): atrio de Edwin en el plano A, androide en el plano B
- `tools/jefes/jefe_planos.py centro art/edwin/centro_atrio.png art/edwin/centro_androide.png docs/img/jefe_centro.png`.
  A 660, B 330, antebrazos 80, SERA 72 = 1142 de 1147. 15 sprites de 32x32, máx 8 por línea con SERA.
- `conv.reducir` con huecos devuelve más tiles que el presupuesto (cada borde recortado queda distinto); `reducir_hasta`
  baja el presupuesto interno hasta que la cuenta real quepa.
- El atrio de Edwin tiene mucho detalle fino: BOX + `suave` 0.8 + `comun` 6 y `croma` 1 lo deja con menos motas.
- `un_cuerpo`: el plano B queda en una sola pieza (lo que cuelga de un antebrazo se va con su sprite) y cada brazo es
  una sola pieza; después de juntar tiles se quitan los píxeles aislados. Las chispas del dibujo se van por esto.

### Matriarca v4 (17 dic): arte de Edwin, caverna en el plano A y criatura en el plano B
- Edwin redibuja cada jefe separado en plano A (fondo) y plano B (jefe). Se pasan a la Genesis con
  `tools/jefes/jefe_planos.py` (antes `matriarca_planos.py`); sus imágenes van en `art/edwin/`.
- Plano A delante del B: criatura (B) con prioridad alta, caverna (A) con prioridad baja; la roca de adelante se
  recorta a píxel en la criatura (píxeles en 0). Tiles de A tapados enteros por B = tile vacío.
- Su caverna viene a ~4 px por píxel: bajarla con NEAREST queda más nítida que con BOX.
- La paleta de la criatura necesita la rampa de grises fríos fija; si no, las placas salen cafés.

### Matriarca v3 (17 dic): alienígena, no langosta
- Edwin rechazó las pinzas (palma + dos dedos): leen como crustáceo terrícola. Para bichos alienígenas usar patas
  raptoras (hoz curva, dientes en fila) y patas finas de nudos gruesos.
- Metabolas de blender con radio 1, rigidez 2 y umbral 0.3: la superficie queda al 68.4 % del tamaño del elipsoide.
  `metabolas()` ahora escala el tamaño para que la piel quede al 88 % del radio dado (PIEL), y así escamas y
  cristales colocados con ese radio quedan encajados.
- Un aro de ojo más ancho y más adelantado que el ojo lo tapa: la cuenca va detrás (esc y 0.3).
- El saco grande se veía en bloques con plano A 515: se pasó presupuesto de B a A (B 340, A 575). `reducir_rgb`
  (promediar grupos) queda apagado: emborrona el saco.

## Leviatán Vial con los dibujos de Edwin (17 dic)
- Mismo método que la Matriarca y el jefe del centro (`tools/jefes/jefe_planos.py leviatan`).
- El cielo sacaba manchas naranja y granate: venían de las paletas del fondo (432, 321, 211, 653) y de que el
  fondo podía tomar la paleta del jefe. Arreglo: paletas del fondo a mano en grises neutros (R≥G≥B, sin rosado),
  `solo_fondo` (el plano A solo usa PAL0 y PAL3), `desat` 0.25 y 332 en vez de tonos de óxido.
- El humo sobre el coloso entraba al jefe: se saca con el polígono `fuera`.
- Las grúas como sprites salían con tablero de ajedrez con 90 tiles: se quedan en el plano B y solo el brazo
  excavadora es sprite (120 de presupuesto, usa 96).
- Cuerpo: `motas_b=1` (limpia píxeles sueltos sin lavar el detalle) y acentos verde oliva y amarillo para el
  blindaje y la excavadora. 1128 de 1147 tiles.
- Edwin la aprobó el 17 dic a las 14:06 tal como está (jefe_leviatan_edwin.png). Para el Silo-Hidra y el
  Devorador se esperan sus imágenes de planos A y B antes de rehacerlos; nada se anima sin imagen aprobada.

## Silo-Hidra con los dibujos de Edwin (17 dic)
- Edwin no mandó el jefe aislado con sus cuellos, sino la composición final. `tools/jefes/silo_aislar.py` lo saca
  restando su fondo: diferencia con 2 píxeles de tolerancia de posición (sus dos fondos no coinciden al píxel),
  umbral 0.15, cierre de 11, huecos de menos de 9000 píxeles rellenos, pedazos de menos de 500 fuera; abajo, entre
  los barrotes de la baranda, se cierra menos para que la baranda quede delante.
- jefe_planos.py ganó `alinear` (el jefe toma la escala y el lugar del fondo), `marco` (recorte de las dos imágenes),
  `disparos` (sprites sueltos sin ancla), `SIN_PAL_A` para probar paletas automáticas y la cuenta de píxeles de
  sprite por línea. La Matriarca y el Leviatán salen idénticos.
- Edwin la aprobó el 17 dic a las 14:18 tal como está, sin aclarar el torso (jefe_silo_edwin.png). Falta el
  Devorador: se esperan sus imágenes de planos A y B antes de rehacerlo.

## Enemigos del nivel 1 (17 dic)

- Hoja sala por sala del centro comercial en docs/zonas/centro_comercial_salas.md (enemigos, obstáculos, objetos,
  secretos, pedestales de recarga y mapa), con lo que Edwin pasó a la tarea a las 14:33.
- Imagen fija de los 5 enemigos en docs/img/enemigos_nivel1.png; detalle en docs/enemigos/nivel1.md.
  Scripts en tools/enemigos/. Esperando la aprobación de Edwin; no se anima nada antes.

### Enemigos del nivel 1, segunda versión (17 dic, 15:10)
- Edwin rechazó la primera ("bolitas de plastilina"). Bichos rehechos en `tools/enemigos/blender_bichos.py` con
  quitina oscura con relieve, espinas, garras y cuchillas; maniquí poseído = sprite de SERA con carcasa morada oscura.
- Lo que hizo falta para que el sprite chico no se vea plano: albedo casi negro + barniz y contraluz fuerte, bajar los
  bichos a 53 px/m (no 40), sin filtro de mediana (borraba los anillos), paleta PAL1 a mano con rampa morada fría y luz
  de contorno de dos tonos en el borde de arriba y de atrás.
- Tamaños: rastreador 72x56, roedor 72x40, maniquí 40x64, vaina 48x56, soldado 64x88; unos 188 tiles con el haz.
- Historia y lore pasados a la rama principal (claude/project-thread-spojz8) con el sí de Edwin (15:00).

### Enemigos del nivel 1 aprobados (17 dic, 15:24)
- Edwin aprobó la segunda versión de los 5 enemigos. Maniquí poseído "perfecto", con IA más torpe (anotada en la hoja
  de salas). Nuevo: rastreador terrestre según su dibujo (art/edwin/), pasado a PAL1 sin cambiar el dibujo; espera su
  aprobación.
- 15:28: Edwin aprobó el rastreador terrestre (imagen y comportamiento). Los 6 enemigos del nivel 1 aprobados como
  imagen fija; ninguno animado todavía.

## Prólogo aprobado (17 dic, 15:41)

Edwin aprobó el prólogo: SERA despierta en su pedestal, ve por las cámaras de la tienda a los invasores limpiando el centro comercial, piensa "este cuerpo es frágil…" y arranca el juego. Detalle en docs/PROLOGO.md.

## Intro y prólogo pasan a una tarea nueva (17 dic, 15:46)

Edwin pidió una tarea nueva solo para la intro y el prólogo. Lo que dejó esta tarea:
- tools/intro/blender_nave.py: escena 1, toma 1 en Blender (panza de la nave en flecha, planeta grande abajo, horda con estelas). Borrador a medias, NO llega al listón de Edwin ("escenas profesionales, que no parezcan muñecos de plastilina"). Render de prueba en docs/img/intro/escena1_toma1_borrador.png.
- tools/intro/planeta.py y tools/intro/tunel.py: escenas 1 y 5 en numpy (versiones anteriores).
- docs/INTRO.md: guion de las 6 escenas. docs/PROLOGO.md: prólogo aprobado por Edwin a las 15:41.
Esta tarea ya no toca los archivos de la intro ni del prólogo.

## Título y menú de opciones (17 dic, 16:05)

Edwin (15:35): una sola dificultad; el menú de opciones sirve para elegir inglés o español y reconfigurar los botones.
- Título: el emblema girando, "EMPEZAR" y "OPCIONES" (arriba/abajo elige, START, A, B o C acepta).
- Opciones: IDIOMA (español/inglés, cambia todo al instante), SALTO, DISPARO y HABILIDAD (se elige la fila, se pulsa
  A, B o C y luego el botón nuevo; si otra acción lo tenía, se cambian; acepta X, Y, Z del mando de 6 botones),
  BOTONES DE FÁBRICA (C salto, B disparo, A habilidad), VOLVER. Al salir se guarda en la SRAM.
- Textos: src/textos.c, todos en español e inglés. src/textos.c dibuja UTF-8 con tildes, ñ, ¿ y ¡
  (res/gfx/acentos.png, lo hace tools/art/acentos.py desde la fuente).
- Botones del juego: src/opciones.c (config_botones) traduce el mando según lo elegido.
- SRAM: 10 bytes en la dirección 0 ("SERA", versión, idioma, 3 botones, suma). Mientras la ROM no pase de 2 MB se lee
  y escribe sin tocar el registro $A130F1: Genesis Plus GX se cuelga si se escribe ahí con el encabezado "SEGA SSF"
  (el código que corre queda fuera del mapa). Cuando la ROM pase de 2 MB: activar ROM_GRANDE en src/opciones.c y
  correr el acceso a la SRAM desde la RAM, y probarlo en ese momento.
- Pruebas: tests/run_all.sh pasa; la prueba del emblema exige que el fondo del título sea el color 1 del emblema.
- Imagen: docs/img/menu_opciones.png.

## Nivel 1: salas y puertas (Dec 17)
- El nivel 1 sale de `tools/nivel1/`: `mapa.py` (25 salas en celdas de pantalla y sus conexiones con cerrojo), `salas.py` (la forma de cada sala en una cuadrícula de caracteres), `arte.py` (boceto plano por ahora; el arte de calidad irá en `adornos.py`) y `exportar.py` (genera `inc/core/nivel1_ids.h`, `src/core/nivel1_col.c`, `src/core/nivel1_salas.inc`, `res/nivel1.res`, `res/gfx/n1_*.png` e `inc/nivel1_gen.h`). `python3 tools/nivel1/exportar.py --rapido` rehace todo con bocetos (~4 min); con números de sala solo rehace esas.
- Puertas: `Puerta` en `inc/core/sala.h`; `mundo_bloqueos` pone un rectángulo sólido por cada puerta cerrada según `partida` (una vía, Chispa, Barrida a media altura, luz tras el jefe, terminal, mejoras de otras zonas cerradas). `revisar_puertas` marca `m.pasar`; `main.c` hace el fundido y `mundo_pasar` coloca a SERA en la puerta pareja.
- El juego arranca en la bodega del nivel 1 (`SALA_N1_BODEGA`); los tests de escenas llegan a las salas de prueba restando su id.
- Por ahora SERA empieza con todas las mejoras de prueba; cuando existan la Chispa (electrónica) y la Barrida (ferretería) como objetos, la partida nueva empieza sin mejoras.
- La ROM pasó de 1.25 MB a 1.75 MB: el fin de ROM en `src/rom_header.c` hay que subirlo cuando crece (lo avisa el test).

## Título y opciones con el fondo del planeta (Dec 17)
- Edwin aprobó sin cambios el fondo del planeta (docs/img/menu/fondo_menu.png, 320x224, 3 paletas, 908 tiles; lo hace
  tools/menu/fondo_menu.py desde art/edwin/menu_fondo.png en la rama de la intro). Va tal cual en el plano A del título
  y de las opciones (IMAGE img_menu); el emblema giratorio del título se quitó (ROM de 1,75 a 1,5 MB, fin $17FFFF).
- tools/menu/menu_res.py copia el fondo a res/gfx/menu_fondo.png y hace la fuente del menú (transparente, contorno negro
  y sombra, blanco/cian/gris en la paleta 3, 336 tiles), SERA al doble (9x3 tiles) e inc/menu_gen.h (pal_menu).
- textos.c: texto_fuente_menu(idx) pone esa fuente; mientras está puesta, PAL0 = blanco (elegido), PAL2 = cian
  (títulos), PAL1 = gris. El título la quita al salir.
- En opciones el fondo baja a 10/16 de luz (solo paleta, el arte no cambia) para que se lean las 6 filas y la ayuda.
- Durante el título no hay sprites, así que los tiles del menú usan también la VRAM de sprites; el juego la rellena.
- tests/check_menu.py compara la captura del título con el PNG (100% igual arriba) y busca EMPEZAR en blanco.

## Controles nuevos (Dec 17, aprobados por Edwin a las 16:27)

- Botones lógicos: BTN_DISPARO = A (correr mantenido, disparar o usar la habilidad), BTN_SALTO = B, BTN_ESP = C
  (habilidad siguiente). Opciones guarda la versión 2 de la SRAM (filas Correr/disparar, Saltar, Habilidad;
  de fábrica A, B, C); una partida guardada con la versión 1 vuelve a los botones de fábrica.
- Correr: `arranque` solo sube con A sostenido y una dirección; a J_ARRANQUE (30) corre. Al saltar no se pone a 0
  aunque se suelte A ese cuadro (prueba en test_core.c).
- Overclock = turbo: corriendo con A sostenido J_TURBO (120) cuadros. Ya no hay overclock en el aire.
- Barrida: abajo recién pulsado mientras corre. Esfera: abajo dos veces quieta (igual que antes).
- Habilidades: `Jugador.habilidad` (HAB_NINGUNA, HAB_DRON por ahora). C pasa a la siguiente que SERA tenga. Con
  NINGUNA, A dispara la Chispa; con DRON, A en el suelo suelta la cabeza. El HUD muestra el nombre (ES/EN).
- Agarrar objetos con A: pendiente, todavía no hay objetos.
- Escenas del emulador: la carrera de vuelta del rebote dura 103 cuadros (102 a 104 llegan arriba), porque la
  primera A dispara una chispa y atrasa 5 px. Medido repitiendo la escena en el PC con el núcleo.
- El pasaje del piso con la boca de tubo de 32 px (sala de ventas, x 190..236) se cruza saltando; caminando se cae.
  Duda de diseño para más adelante.

## Menú de pausa (Dec 17)
- START en el juego abre la pausa en el mapa (src/pausa.c). B pasa de zona (hoy solo hay zona 1), C muestra a SERA,
  A abre idioma y botones sin salir de la partida, START vuelve. Gráficos generados con tools/pausa/pausa_res.py
  (marco, salas, íconos y retrato 2x de SERA; inc/pausa_gen.h trae el plano del nivel 1 y sus 64 puertas).
- El mapa muestra las salas vistas (partida.visitadas) y, con el directorio (partida.mapa), las demás en gris.
- Pantalla de SERA: energía, habilidades (6 casillas, las que faltan en gris), mejoras en dos columnas sin
  viñeta (los nombres largos llenan la columna), Guardia I y II, y los 12 fragmentos.
- Pendiente: las mejoras todavía no se dibujan sobre el retrato; se suman cuando existan sus sprites.
- Menú de prueba: ahora es pausa + abajo + START. Filas nuevas MAPA (VISTAS / DIRECT / MEDIO / TODO) y
  FRAGMENTOS (0 a 12) para probar la pausa. En la ROM de prueba todas las mejoras salen puestas salvo lastre y
  enfriador.
- Edwin (Dec 17 16:46): las salas deben tener tramos mucho más largos entre entrada y salida para usar las
  habilidades; el centro comercial es más apretado, pero donde quepa (estacionamiento, bodegas, ducto) y en las
  zonas grandes que vienen, recorridos largos. Regla del salto aprobada por Edwin (17:13) y en la ROM:
  ovillo en todo salto en movimiento, sentada solo desde quieta; A sostenido no corta el giro, solo un disparo nuevo
  en el aire o apuntar (quizas_girar en src/core/jugador.c). Con esto el doble salto sale también saltando caminando;
  la prueba de la escalera de la pileta lo apaga. Pausa aprobada por Edwin (17:13) tal como está.

## Nivel 1: salas más largas (18 dic)

Edwin (17 dic): las salas eran muy cortas entre la entrada y la salida; pidió tramos largos para aprovechar las
habilidades. El plano del centro comercial pasa de 42 a 50 pantallas (tools/nivel1/mapa.py):

- Ducto 1→2 pantallas: túnel largo, fragmento 1 al fondo a la izquierda, ventilador en el medio.
- Joyería 2→3: galería de vitrinas con entrepiso de exhibidores; la celda en la caja fuerte del fondo.
- Azotea 1→2, Salida 1→2 (rampa a la calle con la barrera levantada).
- Estacionamiento 3→4: autos a la entrada y antes de la salida, y en medio un tramo libre de ~580 px para el
  overclock, con la escotilla del montacargas en el piso.
- Calderas 2→4: se cae desde ventas cerca del extremo derecho; la celda está al fondo izquierdo, sobre las calderas.

Ojo: tras cambiar el mapa hay que correr tools/pausa/pausa_res.py (mapa de la pausa) y tools/nivel1/exportar.py.
Arreglo: adornos.py no importaba PIL.Image (fallaba _mascara_texto).

## Nivel 1: enemigos, objetos y peligros en las salas (22 dic)

- Lógica en src/core/objetos.c (portable, con pruebas en tests/test_core.c): los 6 enemigos aprobados como imagen
  fija, todavía sin animar (solo se dan vuelta, flotan o dan el paso de un píxel), cada uno con su comportamiento;
  el maniquí es torpe como pidió Edwin. Objetos: Chispa, Barrida, celdas (+25 de energía), fragmentos, pedestal
  (recarga y marca la sala de guardado; la SRAM de la partida todavía no se escribe: falta "Continuar" en el
  título), directorio (el mapa), terminal (abre la persiana) y salida (pantalla de fin del nivel). Peligros: cable
  pelado y vapor. Los enemigos que caen sueltan a veces un orbe de energía.
- Sprites: tools/enemigos/sprites_juego.py pasa las imágenes aprobadas a PAL3 del nivel 1 sin redibujarlas
  (comparación en docs/img/enemigos_en_juego.png); tools/objetos/sprites_objetos.py hace los objetos.
- VRAM: los sprites del nivel 1 van en la VRAM de la sala, después de sus tiles (en el nivel 1 sobra); los enemigos
  iguales comparten tiles. El área de sprites sigue en 240 porque las vitrinas realistas piden hasta 1134 tiles.
- Los tiles de las salas del nivel 1 van comprimidos (FAST): sin eso la ROM pasaba de 2 MB.
- Partida nueva sin mejoras; al ir a una sala de prueba con el menú, vuelven las mejoras de prueba.
- Arreglo: el menú de prueba desbordaba un búfer de 12 bytes con nombres de sala largos (la ROM se colgaba).
- Pendiente: animar a los enemigos (con imágenes antes), el jefe de la sala 10, "Continuar" con la partida guardada.

## Cómo se definen hoy las salas del nivel 1 (para el editor de mundos, 22 dic)

Edwin pidió (22 dic) un editor de mundos gráfico para armar los niveles él mismo. Así funciona hoy todo, de la
definición a la ROM. Todo es Python en tools/nivel1/ y se genera con `python3 tools/nivel1/exportar.py`
(`--rapido` dibuja bocetos planos en vez del arte; `exportar.py 3 7` regenera solo esas salas).

1. **El plano: tools/nivel1/mapa.py.**
   - `PW, PH = 40, 28`: una pantalla mide 40x28 tiles de 8 px (320x224).
   - `SALAS = {n: (nombre, IDENT, x, y, ancho, alto)}`: cada sala ocupa un rectángulo de pantallas en una
     cuadrícula de la zona (x, y en pantallas; y = 0 arriba). IDENT da `SALA_N1_IDENT` en C.
   - `CONEXIONES = [(a, b, cerrojo, (cx, cy))]`: una puerta entre las salas a y b en la celda (cx, cy) de a; el lado
     (izq, der, arr, aba) sale de dónde se tocan. Cerrojos: libre, una_via (solo de a hacia b), chispa, barrida, luz
     (hasta vencer al jefe), jefe, terminal, desacople, guardia, cable, esfera, doble, overclock.
   - `AFUERA`: bordes que dan al exterior (para el mapa de la pausa).
   - `puertas()` arma la lista de puertas de cada sala con su pareja en la sala de al lado.
   - Hueco de una puerta de lado: filas 15 a 24 de esa fila de pantalla (se puede mover con `pisos_puerta`);
     de piso o techo: columnas 16 a 23 de esa columna (se cambia con `cols_puerta`).
2. **La forma de cada sala: tools/nivel1/salas.py**, una función `sN()` por sala.
   - Cuadrícula de caracteres, un carácter por tile: `#` concreto, `=` losa de piso, `-` plataforma delgada,
     `x` escombro o cajas, `v` vitrina o mostrador, `e` escalera eléctrica, `c` auto, `b` butacas, `d` lámina de
     ducto, `.` vacío. Todo lo que no es `.` es sólido; la colisión sale de aquí tal cual.
   - Ayudas: `s.casco(techo, muro)` (muros, techo y piso), `s.f(r0, r1, c0, c1, ch)` (rellena un rectángulo),
     `s.piso(k)` (piso de la fila de pantalla k).
   - `s.cosa(tipo, x, y, extra)`: lo que hay en la sala, en píxeles, con y = los pies (o el centro de lo que flota).
     Tipos: rastreador, terrestre, roedor, maniqui, vaina, soldado (enemigos); chispa, barrida, celda (extra = número),
     fragmento (extra = número de 1 a 12), pedestal, mapa, terminal, salida; cable_pelado (x a extra en el piso),
     vapor, ventilador; jefe.
   - `s.inicio = (x, y)`: dónde aparece SERA al entrar con el menú de prueba; `s.oscura = True` sala a oscuras.
   - Las salas 1 (bodega) y 6 (atrio) toman su cuadrícula de tools/salas/salas.py y tools/realista/sala_atrio.py.
3. **El arte: tools/nivel1/arte.py y adornos.py.** El plano A se traza a partir de la misma cuadrícula (bloques,
   materiales, luz y los adornos de cada sala por tema), a 320x224 por pantalla, y se guarda en /tmp/nivel1/N.npz
   (tarda ~50 s por sala de 2 pantallas; `tools/nivel1/render_todo.py` traza todas en paralelo). Si cambia la
   cuadrícula de una sala hay que borrar su .npz para que se vuelva a trazar.
4. **A la ROM (exportar.py):**
   - `inc/core/nivel1_ids.h`: los `SALA_N1_*` (siguen a `SALA_ATRIO` en el enum de inc/core/sala.h).
   - `src/core/nivel1_col.c`: por sala, la colisión (`n1_X_col`, 1 byte por tile, 1 = sólido), las puertas
     (`Puerta`: lado, cerrojo, destino, pareja, entra, bit de una vía, hueco r0 r1 c0 c1) y las cosas (`Cosa`: tipo,
     extra, x, y). Tipos en inc/core/sala.h.
   - `src/core/nivel1_salas.inc`: la tabla `Sala` de cada una (colisión, tamaño, inicio, puertas, cosas, lugar en
     el mapa, oscura).
   - `res/gfx/n1_X.png` (plano A, PNG de 8 bits con dos paletas: los índices 16-31 usan la segunda),
     `res/nivel1.res` (TILESET comprimido FAST + MAP de cada sala) e `inc/nivel1_gen.h` (paletas y fondo de cada
     sala, la tabla `N1_GFX` que usa src/main.c).
   - Presupuesto: 880 tiles del plano A por sala sin fondo detrás (700 si hay plano B, que tiene 360).
5. **Después de cambiar el plano:** `python3 tools/pausa/pausa_res.py` (mapa de la pausa, inc/pausa_gen.h), luego
   `make` y `bash tests/run_all.sh`. tests/test_core.c recorre bodega → ventas → atrio → escalera → ferretería y
   prueba los objetos en ducto, electrónica, estacionamiento, juguetes, antesala y salida: si se mueven esas salas o
   sus cosas, hay que ajustar esas pruebas.
6. **En el juego:** src/core/mundo.c (puertas, bloqueos, paso de una sala a otra), src/core/objetos.c (enemigos,
   objetos y peligros desde `Sala.cosas`) y src/main.c (gráficos de la sala y sprites de las cosas).

Jefe del centro comercial: se empezó y se dejó por el cambio de plan. tools/jefes/jefe_planos.py ahora exporta
(variable EXPORTAR) los planos, los brazos y las paletas de la imagen aprobada, y tools/jefes/centro_rom.py (sin
probar todavía, no está en la ROM) los pasa a recursos. Sin el jefe, las puertas de la luz siguen cerradas.

## Editor de mundos (22 dic)

Edwin pidió armar él los niveles. Desde el 22 dic las salas del nivel 1 viven en `data/mundo/zona1.json` y se
editan con el editor de tools/editor/ (ver tools/editor/LEEME.md): en claude.ai sin instalar nada o con
`python3 tools/editor/servidor.py`. `python3 tools/editor/compilar.py [--json mundo.json] [--pruebas]` hace todo el
camino a la ROM. mapa.py y salas.py leen el JSON (con MANIKIN_SALAS_PY=1 vuelven a las definiciones viejas en
Python, que quedan como historia). El C y el arte que salen del JSON son idénticos a los de antes. La caché del arte
va por forma de sala (tema, cuadrícula, puertas, cosas del escenario) en /mnt/project-files/manikin/cache_arte.

## Salas largas, prototipo de la fase 1 (25 dic)

Las piezas y las salas ESTACION y BOMBAS se arman en `tools/largo/`; `python3 tools/largo/exportar.py` regenera
`res/largo/`, `res/largo_res.res`, las tablas de C y las vistas de `docs/img/largo_*.png` (~20 s). El motor es
`src/largo.c`; técnica y medidas en TECNICA_MUNDOS.md. Las salas largas van al final del enum de salas para no mover
los números de las demás. `tests/largo.py` recorre y compara; con `VER=1` guarda las diferencias en magenta.
No se hizo el `git bundle`: la carpeta `/mnt/project-files/` no existía en esta sesión.
