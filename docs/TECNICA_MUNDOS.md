# Técnica de mundos largos

Estudio previo a la fase 1 (25 de diciembre de 2026). Explica cómo un juego de exploración de 16 bits arma mundos
grandes con salas de muchas pantallas, y cómo lo hacemos en Manikin.

**De dónde sale.** De leer dos proyectos y de lo ya probado en Manikin. Aquí solo hay ideas contadas con palabras
propias: ni código, ni tablas, ni constantes de esos juegos.

| Fuente | Qué se leyó | Qué no |
|---|---|---|
| Decomp en C de Super Metroid | Cámara y dibujo por columnas y filas, cabeceras de sala y de puerta, transición, fondos, bloques y colisión (la mayor parte), objetos de bloque (motor y rompibles), tiles animados, agua, activación de enemigos, ascensor, minimapa y guardado | IA de cada enemigo y jefe, sonido, menús, cinemáticas. Son unas 107 mil líneas; no se leyó entero |
| Megametroid (Genesis) | Documentación técnica y el dibujo del nivel | El resto del código |

En cada parte: **Idea** (la técnica general) y **En Manikin** (cómo la hacemos). Lo marcado **[fase 1]** está en el
prototipo; el resto es plan.

## 1. Salas y cabeceras

**Idea.** Una sala es una ficha corta con todo lo que hace falta para armarla: tamaño en pantallas, lugar en el mapa,
puertas y punteros al mapa de bloques, a los gráficos, a los enemigos y a la música. Los gráficos no son de la sala:
son de la zona, y muchas salas los comparten. Por eso una sala larga cuesta poco: solo crece su mapa, que comprimido
es pequeño.

**En Manikin [fase 1].** La ficha que ya existe (`Sala`) se queda con lo que usa la lógica: tamaño, puertas, inicio.
La capa de la Genesis tiene aparte la ficha gráfica de la sala larga: kit de la zona, mapa de bloques, colisión, fondo
e hitos. Así las reglas del juego se siguen probando en el PC sin consola.

**Límite.** El mapa abierto vive en RAM: 3 bytes por bloque (2 de dibujo, 1 de colisión). Una pantalla son 20x14
bloques, 840 bytes. Reservamos 16 pantallas (13,4 KB): 8x2, 4x4, 2x8 o 16x1. Una sala más grande se parte con una
puerta.

## 2. Estados de sala

**Idea.** La misma sala puede verse distinta según lo que pasó: jefe vencido, luz encendida, inundada. La ficha trae
una lista de condiciones en orden; gana la primera que se cumple y cada una apunta a su versión de enemigos, luz o
mapa. No hay salas duplicadas.

**En Manikin.** Una lista corta por sala con condición (bit de `Partida`) y qué cambia: paleta, lista de cosas,
fondo, parches del mapa. En vez de guardar otro mapa entero, un **parche** es una lista de rectángulos de bloques que
se escriben encima después de descomprimir. Sirve para "el atrio después del jefe" o "el sótano con luz".

## 3. Puertas y transición

**Idea.** La puerta es el truco que hace posible lo demás. Al tocarla se congela el juego, la imagen se va a negro, se
cambia todo lo de la VRAM y se vuelve. El jugador ve un corte corto y no una pantalla de carga. Se hace por pasos, uno
o varios cuadros cada uno, y cada paso termina antes de empezar el siguiente. La puerta dice a qué sala va, por cuál de
sus puertas se llega y a qué distancia aparece el personaje. Si la zona no cambia, los gráficos comunes no se recargan.

**En Manikin [fase 1].** Los pasos son: fundido a negro, pantalla apagada, reglas de la sala nueva, kit (solo si es
otro), mapa y colisión, fondo, hitos cercanos, dibujo completo de la ventana, pantalla encendida, fundido de entrada.
Con la pantalla apagada la DMA rinde unas diez veces más que en el borrado vertical, así que casi todo el tiempo se va
en descomprimir. La sala nueva sale ya completa, con su hito si está a la vista.

**Después.** Que la puerta deslice la imagen, como se propuso, es un adorno encima de esto. Entre zonas, el fundido
puede ser más largo porque lo tapa el ascensor o el tubo.

## 4. Scroll que dibuja lo que entra

**Idea.** El plano de la consola es un anillo un poco más grande que la pantalla. Cuando la cámara avanza un bloque se
dibuja solo la columna que está por aparecer, encima de la que ya salió por el otro lado. Lo mismo con las filas. El
costo es el mismo en una sala de 2 pantallas que en una de 16.

**En Manikin [fase 1].** Plano A de 64x32 tiles. La ventana dibujada es la pantalla y un bloque de margen.

- **Columna:** el plano mide justo 16 bloques de alto, así que la columna se arma ya en el orden del plano, girada.
  Se sube entera en una sola DMA por cada columna de tiles y nunca hay que partirla.
- **Fila:** se arma la ventana y se parte en dos solo cuando cruza el borde del anillo.
- Se arma en RAM durante el cuadro y se sube en el borrado vertical. Como mucho dos columnas y dos filas por cuadro,
  que alcanza para 32 px por cuadro: más de lo que corre SERA. Si la cámara salta más, se redibuja todo.

**Lección de Megametroid.** Escribir el plano con la CPU se pasa del borrado vertical y daña los colores del HUD; por
DMA no. Y muchas DMA cortas también cuestan, porque cada una tiene su preparación: por eso la columna va entera.

## 5. Bloques de 16x16

**Idea.** El mapa no guarda tiles sino bloques de 2x2 tiles, y cada casilla dice qué bloque es y si va volteado. Con
los volteos, una esquina sirve para las cuatro. Se ahorra memoria en el mapa y el nivel se arma más rápido.

**En Manikin [fase 1].** Cada casilla es una palabra: el número de bloque y los dos volteos **puestos en los mismos
bits que usa el VDP**. Así voltear un bloque es intercambiar sus tiles y un XOR, sin tablas. Cada bloque son 4 palabras
ya con paleta y volteo de cada tile. Un bloque puede mezclar las dos paletas.

## 6. Colisión

**Idea.** Cada bloque tiene una clase (aire, sólido, pendiente, pinchos, rompible, puerta, disparador) y un número
extra que afina: qué pendiente, qué rompe el bloque. El motor busca la clase en una tabla y llama a su regla. Las
pendientes son un perfil de alturas por columna, con volteo.

**En Manikin [fase 1].** Un byte por bloque, separado del dibujo. Los 4 bits bajos dicen qué cuartos de 8x8 son
sólidos: da la misma precisión que las salas de hoy con la cuarta parte de la memoria, y toda la física de SERA sigue
igual. Los 4 altos quedan para la clase.

**Después, con esos 4 bits:**

| Clase | Qué hace |
|---|---|
| Pendiente | Perfil de alturas nuestro, de 45 y 22 grados, con volteo. Pide cambiar la física de SERA para que los pies sigan la rampa |
| Rompible | Con Chispa, barrida, esfera u overclock; puede reaparecer |
| Se hunde | Aguanta un momento bajo los pies y cae |
| Disparador | Al pasar avisa: abre un secreto, prende la alarma, cambia la cámara |
| Daño | Cable pelado, magma |

El **agua** no va por bloque: es una línea de altura por sala, como ya la tenemos, y se le puede sumar marea o que suba.

## 7. Cámara y secretos

**Idea.** Cada pantalla de la sala tiene una marca que dice si la cámara puede mostrarla. Una zona secreta queda
bloqueada, y la cámara se detiene en su borde como si ahí acabara la sala; al descubrirla se desbloquea y la cámara se
corre suave. Además la cámara mira hacia donde camina el personaje.

**En Manikin.** Un bit por pantalla (16 bits por sala) y la cámara que ya hay, que solo tendría que preguntar por el
borde. El adelanto de la mirada se prueba con Edwin: cambia la sensación del juego. No está en la fase 1.

## 8. Gráficos por zona y descompresión

**Idea.** En la VRAM conviven una parte común que no se va nunca (personaje, HUD, efectos) y una parte de la zona. La
riqueza no sale de tener muchos tiles sino de combinarlos bien, más paletas distintas para la misma forma.

**En Manikin [fase 1].** Kit por zona de hasta 600 tiles y 2 paletas compartidas con el fondo. Viene comprimido en
LZ4W por trozos de 4 KB: cada trozo se abre en un búfer de RAM que ya existía y sube por DMA, sin pedir 20 KB de golpe.
LZ4W y no APLIB, porque abre varias veces más rápido y la puerta queda corta; ocupa algo más de cartucho, que tenemos.

## 9. Hitos: piezas únicas por DMA

**Idea nuestra**, para que el kit no se note. En la VRAM hay un **lugar de hito** de 240 tiles. Un vagón, una caldera o
una turbina ocupan ese lugar mientras están cerca y lo dejan libre al alejarse.

**En Manikin [fase 1].** Cada hito dice dónde está y su tamaño en bloques. Pasa por tres estados:

1. **Libre.** No está en la VRAM. Si el plano se dibuja ahí, se ve el kit de abajo.
2. **Subiendo.** La cámara está cerca. Cada cuadro sube un trozo con lo que sobró de DMA después de SERA, el scroll y el
   HUD, con un tope.
3. **Listo.** Ya está completo: las columnas y filas que entran lo usan. Si alcanzó a verse antes, se redibuja su
   parte visible.

La distancia para soltarlo es mayor que la de cargarlo, para que no entre y salga si SERA va y viene en el borde. Dos
hitos comparten el lugar si están lo bastante separados; la herramienta lo revisa al compilar la sala.

## 10. Rompibles y animaciones de fondo

**Idea.** Un objeto de bloque es un programita pegado a una casilla: espera, cambia el bloque, espera, lo repone. Con
eso se hacen puertas, bloques que se rompen, estaciones y objetos ocultos. Cambia el mapa en RAM y redibuja solo si se
ve. Aparte, los tiles animados son una lista de cuadros que se copian siempre al mismo lugar: todo lo que use ese tile
se mueve solo, sin tocar el mapa.

**En Manikin.** Hasta 16 objetos de bloque por sala con pasos (cuadros, bloque nuevo) y un bit de `Partida` para lo que
no vuelve. El dibujo sale por la misma cola que las columnas. Los tiles animados ya existen para el plano B
(`FondoAnim`); falta llevarlos al kit. Lo que cambia de estado (una puerta abierta) se aplica al mapa antes de dibujar
la sala, para que no se vea el cambio.

## 11. Enemigos de la sala

**Idea.** Se crean todos al entrar, pero cada cuadro solo piensan, chocan y se dibujan los que están cerca de la
cámara; los marcados como importantes siguen siempre. Si se van los de la pantalla, los demás no cuestan casi nada.
Los que mueren no vuelven hasta que se sale de la sala.

**En Manikin.** Una revisión barata por cuadro (posición contra la cámara y margen) y una lista de activos. Los gráficos
van por zona, con 2 o 3 tipos por sala. El límite de verdad es el de sprites por línea, 20: la herramienta debe
revisarlo por pantalla y no por sala. No está en la fase 1.

## 12. Ascensores, mapa y guardado

- **Ascensor.** Es un objeto de la sala: se sube, se pulsa abajo o arriba, baja a velocidad fija y su final es una
  puerta. La sala siguiente empieza con el ascensor llegando. La carga queda escondida en el viaje. Un tubo es lo mismo
  con otra dirección. En Manikin se arma con la puerta de piso que ya existe y un sprite.
- **Mapa.** Una rejilla con una casilla por pantalla y un bit de "vista", que se prende según la posición. Hoy marcamos
  la sala entera; con salas de 16 pantallas hay que marcar cada pantalla. Son 32 bytes por zona de 16x16.
- **Guardado.** Se guardan mejoras, bits de lo que cambió para siempre, mapa visto y estación; nunca posiciones ni el
  mapa abierto. Dos copias con su suma de control, por si se corta la luz. Al cargar, la estación dice sala y lugar.

## 13. Presupuesto

| Recurso | Límite | Reparto |
|---|---|---|
| VRAM del jugador | 1.147 tiles con 240 reservados para sprites de SGDK | HUD 53, kit hasta 600, hito 240, fondo B lo que queda, enemigos |
| DMA por cuadro | 7.200 bytes | Scroll por línea 896, SERA hasta 2.304, columnas y filas hasta 768, hito con lo que sobra |
| Sprites | 80 en total, 20 por línea | Sin cambio |
| RAM | 64 KB | 13,4 KB de mapa y colisión |

Con kit de 600 e hito de 240, el fondo B y los enemigos se reparten unos 250 tiles. **No caben a la vez el kit de 700 y
el hito de 250 de la propuesta con un fondo B como los de hoy** (unos 350 a 500 tiles). Lo medido en el prototipo está
al final de este documento.

## 14. Lo medido en el prototipo (25 dic 2026)

Dos salas: ESTACION, de 160x28 bloques (8x2 pantallas) con dos hitos (vagón y turbina), y BOMBAS, de 60x14 (3x1) con
uno (caldera). **Son salas de prueba, no parte de la historia:** el tema de la estación de metro se eligió para el
prototipo porque un andén largo con un vagón pone a prueba el scroll y los hitos; no sale de LORE.md ni de HISTORIA.md.
En el plan no hay ningún metro: el paso de la ciudad baja a las cuevas inundadas (DISENO.md, zonas 2 y 6). Motor en `src/largo.c`, piezas y salas en `tools/largo/`. Medido en la ROM real con Genesis Plus GX sin
pantalla (`tests/largo.py`), **no en una consola**: cuatro recorridos corriendo y saltando, 88 puntos.

| Medida | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| DMA por cuadro, máximo | 3.424 bytes (media de 1.100 a 1.260) | 7.200 |
| Línea en que termina la DMA más cargada | 250 | 262 |
| Trabajo de la CPU por cuadro, máximo | 226 líneas (media de unas 120) | 262 |
| Tiles, ESTACION | HUD y acentos 69, kit 600, hito 240, fondo 95; libres 196 | 1.200 |
| Tiles, BOMBAS | HUD y acentos 69, kit 523, hito 240, fondo 93; libres 275 | 1.200 |
| Pantalla apagada al cruzar la puerta | 6 cuadros (0,1 s), más los fundidos | |
| Píxeles distintos entre la captura y la sala | 0 en casi todos los puntos, 28 como mucho | 60 |
| RAM libre | 22 KB | |
| ROM de las dos salas | unos 62 KB (24 KB de ellos en LZ4W) | |

La prueba compara cada captura con la vista de la sala en la posición de la cámara, sin contar el HUD, la caja de SERA
ni lo que deja ver el fondo. Falla si se pierde un cuadro, si la DMA pasa del borrado vertical o si un hito se ve antes
de estar completo.

Lo que se aprendió:

- **El scroll no era lo caro.** Al principio se perdían cuadros al saltar: `mundo_paso` llegaba a 200 líneas porque la
  caja de SERA se revisaba punto por punto. `sala_caja` mira cada tile una vez y baja ese máximo a 73; la prueba en PC
  comprueba que da lo mismo que mirar todos los puntos en todas las salas.
- **La línea del HUD cuesta unas 45 líneas** cuando cambia. En las salas largas se escribe en un cuadro libre, con 8
  cuadros de retraso como mucho.
- **Las salas de hoy también ganan, pero no todas llegan.** Corriendo y saltando 420 cuadros, el estacionamiento (entonces perdía
  189) pierde 111 y el atrio (perdía 151) pierde 83. Son salas con enemigos: hay que medir enemigos en las salas largas antes
  de prometer 60 cuadros con ellos.
- **La RAM de las salas largas no puede ser fija.** La primera versión reservaba 13 KB para el mapa y la colisión, y a 17
  de las 25 salas del nivel 1 no les quedaba dónde descomprimir sus tiles: salían rotas y ninguna prueba lo veía. Ahora
  esa RAM se pide del tamaño justo al entrar y se devuelve al salir, una carga sin RAM para el juego con un mensaje, y
  `tests/salas_n1.py` compara las 25 salas con su arte.
- **No probado todavía:** una consola de verdad, ni música y efectos sonando mientras
  se carga una sala.

## 15. La primera sala en largo: arte trazado y fondo por capas (25 dic 2026, aprobada)

BODEGA, 100x14 bloques (5x1 pantallas). Es la sala 1 y ahí empieza el juego (`SALA_INICIO`). La bodega anterior queda en
el menú de prueba y en el editor: cambiarla allí no cambia esta, que se hace en `tools/largo/bodega.py`. En el mapa de la
pausa ocupa las 2 casillas de siempre.

**De dónde sale el arte.** `tools/largo/bodega.py` arma una sola escena 3D de 1.600 px con el estilo ya aprobado. La sala
empieza donde termina el prólogo, así que el primer rincón es el de la intro (`tools/intro/esc6_maniqui.py`): pared de
listones, poste con barras de luz, pedestal oscuro con aro cian, escombros y maniquí en su cajón. Lo demás sale de
`sala_inicio.py` y `zona_recarga.py`, a otra escala.

**Proporciones.** SERA mide 56 px y representa 1,75 m: 32 px son un metro. Poste 2 m, aro 1,2 m, maniquíes como SERA,
mostrador 1 m, puerta 2,2 m, estantes 2,9 m, cajas de 30 a 90 cm.

**Cómo cabe.** Pisos, muros y techos se repiten cada 64 o 112 px, la luz general es pareja y cada lámpara se apaga del
todo a cierta distancia: lo repetido sale con los mismos tiles. Salían 4.517 tiles; quedan 573, más dos hitos (la
estación con el perchero, 91, y el frente de neón, 19). Las dos paletas se eligieron a mano, con los tonos de la bodega aprobada.

**Fondo por capas.** La Genesis tiene dos planos. El plano B se reparte en 14 franjas y cada una se mueve a su velocidad
(`tools/largo/atrio.py`): nubes de humo que pasan solas (dos velocidades), borde del techo roto, locales de arriba,
balcón, locales de abajo, jardineras y escaleras, y el piso en líneas de 4 px que dan la perspectiva. Dos letreros
parpadean con tiles animados. Regla para dibujarlo: cada capa ocupa sus propias filas; dos capas no pueden compartir
una fila en el mismo plano. Lo que tape a otra capa en la misma fila va en el plano A o en sprites.

| Medida (emulador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| DMA por cuadro, máximo | 2.680 bytes | 7.200 |
| Trabajo de la CPU, máximo (con humo) | 251 líneas (media hasta 153); desde el 25 dic, 156 (105), ver la sección 20 | 262 |
| Tiles | HUD 69, kit 573, hito 91, fondo 204, humo 64; libres 199 | 1.200 |

La CPU se aligeró después (sección 20): ya caben enemigos.

## 16. Lo aprendido de Megametroid: conversores y rutinas del 68000 (25 dic 2026)

Megametroid (proyecto de Edwin) se estudió para ver cómo resuelve cada cosa en la Genesis. Se compiló completo: la ROM
mide 13,2 MB (SSF2) y arranca en el emulador; se vieron el logo y la introducción, no la partida. Aquí solo hay ideas, con
palabras propias: ni código, ni tablas, ni datos.

**Qué hacen los conversores (todo en el PC, antes de compilar)**

| Conversor | Qué entrega a la Genesis | Qué sirve para Manikin |
|---|---|---|
| Salas | Tiles sin repetir (contando volteos), 2 o 3 paletas de 15 y una tabla de bloques de 16x16 con sus celdas ya armadas | Es lo que hace `tools/largo/exportar.py` |
| Tiles comunes | Cada tile distinto se guarda una vez para todo el juego; cada sala lleva la lista de cuáles usa. Los de una sola sala van en trozos de 2 KB y los compartidos en trozos chicos | Conviene cuando haya muchas salas de la misma zona |
| Compresión | LZ propio con el descompresor en ensamblador: queda al 53 %. Solo se comprime lo que se carga al entrar; lo que se lee jugando va sin comprimir y sin repeticiones | Hoy usamos LZ4W; el cambio puede esperar |
| Sprites | De cada cuadro, la lista de piezas ya lista para copiar a la tabla de sprites, buscada por una clave | Sirve si dibujar enemigos resulta caro |
| Cinemáticas y sonido | Van en páginas; una ventana del cartucho para los datos y otra solo para la música del momento | Reservar la ventana 6 para el sonido cuando la música pase de lo fijo |
| Enemigos | Un traductor pasa la lógica del original a C para el 68000 | No aplica: los nuestros se escriben desde cero |

**Cómo quedan las funciones para el 68000**

- **Casi todo es C.** En ensamblador están solo las rutinas que más se repiten: dibujar listas de sprites, el recorrido de
  proyectiles, el descompresor, las copias por DMA de muchas filas cortas y las interrupciones por línea. Lo que se gana
  es tener todo en registros: dibujar un cuadro de sprites en C les costaba unos 1.800 ciclos.
- **Multiplicar y dividir en 16 bits.** En C, dos números de 16 bits se multiplican en 32 bits por software. Fue lo mismo
  que hizo perder un cuadro a la bodega larga.
- **La DMA detiene al 68000.** Se sube solo lo que cambió, aunque el juego original lo suba siempre.
- **Recordar en vez de buscar.** Las tablas que se consultan muchas veces por cuadro guardan la última respuesta.
- **Cuadros en cadena.** La lógica escribe en un búfer y la interrupción vertical lo sube. Un cuadro pesado puede usar el
  tiempo que le sobró al anterior. Es la idea más útil para tener salas largas con enemigos.
- **Colores a media pantalla.** Cambiar la paleta con la imagen en curso deja puntos en una consola real, que el emulador
  no muestra. Se escriben de a 4 colores en el borrado de cada línea. Nuestra línea del agua escribe 32 de una vez: hay
  que revisarla en consola.
- **Lecturas de dos bytes seguidos.** El compilador puede juntarlas en una palabra; si la dirección es impar, el 68000 se
  detiene con un error.

**Lo que muestran sus medidas.** Con enemigos y jefes, su propio registro da entre 93 % y 161 % de un cuadro: ahí se pierden
cuadros. El scroll no es el límite; lo son los enemigos, los proyectiles y su dibujo. En Manikin hay que medir cada enemigo
antes de llenar una sala.

## 17. Humo con Shadow/Highlight (25 dic 2026, aprobado)

El humo de afuera entra por las ventanas altas y se junta bajo el techo (`src/humo.c`, `inc/humo.h`).

**Cómo se ve transparente.** En el modo Shadow/Highlight, dos colores de la cuarta paleta no pintan cuando los usa un
sprite: el 14 aclara lo que hay detrás y el 15 lo oscurece. Las bocanadas (`tools/art/humo.py`) son sprites de 32x32 con
esos colores y el borde en trama. Van detrás de SERA, que conserva sus colores.

**Zonas en sombra.** Un tile sin prioridad en los dos planos se ve a la mitad de brillo. En las salas con humo el plano A
lleva prioridad, menos donde se quiere sombra: el techo y lo alto de la trastienda. No cuesta tiles ni CPU.

**Nivel por zona.** Cada sala larga lleva su ficha de humo: tramos con nivel de 0 a 3 (0, 4, 8 o 12 bocanadas), ventanas
por donde entra y franja donde se junta. En la bodega: rincón 1, trastienda 3, tienda 1, pasillo 2.

**Límites.**

- El motor tiene 80 sprites para todo. El humo los pide al entrar a la sala y suelta los de lluvia y brasas.
- El HUD lleva prioridad en todos sus tiles; sin ella se ve en sombra.
- En una línea caben 320 px de sprites. Con demasiado humo, se corta el humo antes que SERA.
- En una sala con humo, los sprites de la cuarta paleta no pueden usar los colores 14 y 15: se volverían luz o sombra. Hoy
  los usan el cable, el piso eléctrico, el vapor, la celda de barrida, el fragmento, el rastreador, la toma y las brasas.
  Hay que cambiarles esos colores antes de ponerlos en una sala así. En la bodega no aparece ninguno.
- Las 25 salas del nivel 1 aún no tienen humo: sus mapas no llevan la prioridad que hace falta.
- Medido en el emulador. Falta en consola.

## 18. El piso de ventas en largo (25 dic 2026, aprobado)

VENTAS, 100x14 bloques (5x1 pantallas), en `tools/largo/ventas.py`. Sigue donde termina la bodega: SERA sale por debajo de
la misma persiana. Es la sala 3 del juego (`SALA_VENTAS_L`): la bodega, la trasera, electrónica, el atrio y las calderas
llevan a ella. La anterior queda en el menú de prueba y en el editor.

| Tramo (px) | Qué hay |
|---|---|
| 0 a 300 | Persiana, maniquíes en tarima con su neón, perchero y maniquí caído |
| 300 a 760 | Góndola de 1 m para subir al altillo; probadores; panel de fusibles y escotilla de la bodega trasera (Chispa) |
| 760 a 1104 | Techo roto: arriba se ve electrónica y la vitrina de la Chispa; abajo, escombro y cable pelado |
| 1104 a 1480 | Boca de tubería con rejilla (esfera), cajas y escaparate de vidrio hacia el atrio |
| 1480 a 1600 | Frente de neón y salida al atrio |

- **Mismas puertas.** Son las cinco de la sala 3, en el mismo orden y con sus cerrojos: el exportador las lee de
  `src/core/nivel1_col.c` y aquí solo se da el hueco de cada una (`s.como`).
- **Fondo.** Es el del atrio, con la misma paleta fría que la bodega, para que se vea igual desde las dos salas.
- **Humo.** Baja por el techo roto (nivel 3) y se aclara hacia los extremos (1).
- **Lo que hay que leer bien.** `s.nitido` lista rectángulos que el conversor no junta con otros tiles: carteles, ropa,
  fusibles. De 5.049 tiles quedan 634. Ayudó poner plafones y ventanas en la misma cuadrícula de 64 px y quitar reflejos.
- **Lugar de hito.** Ya no son 240 tiles fijos: mide lo que el hito más grande de la sala. Lo que sobra es para el arte.

| Medida (emulador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| DMA por cuadro, máximo | 3.920 bytes | 7.200 |
| Trabajo de la CPU, máximo | 250 líneas (media hasta 158); desde el 25 dic, 166 (108), ver la sección 20 | 262 |
| Tiles libres | 41 | |

**Choques más baratos.** Las puertas cerradas de la sala costaban 22 cuadros perdidos: cada choque probaba hasta 24 puntos
contra cada una. Ahora se compara caja con caja. Al aterrizar o dar con una pared se prueba solo al cruzar una línea de la
cuadrícula de 8 px, no píxel por píxel. Los 2 maniquíes poseídos están en la sección 21.

## 19. El atrio en largo (25 dic 2026, aprobado)

ATRIO, 40x70 bloques (2x5 pantallas), en `tools/largo/atrio_sala.py`. Es la primera sala alta del juego: une cinco pisos de
7 m. Es la sala 6 del juego (`SALA_ATRIO_L`): sus siete salas vecinas llevan a ella. La anterior queda en el menú de prueba.

| Piso | Izquierda | Derecha | Qué pide |
|---|---|---|---|
| Techo | Joyería, por el hueco | | Doble salto |
| 3 y 4 | Galerías abandonadas | Galerías abandonadas | Doble salto |
| 2 | Juguetes | Patio de comidas, arriba | Nada |
| 1 | Electrónica | Patio de comidas | Nada |
| Planta baja | Piso de ventas | Pasillo de vitrinas; en el piso, la rampa al sótano | La rampa, la luz |

- **Se sube** con un escalón a 2,25 m y una losa colgada a 4,5 m; la losa también sirve para cruzar el pozo.
- **La cornisa de la joyería** está a 4,75 m (152 px). SERA salta 107 px y unos 180 con el doble salto. Lleva la marca amarilla
  de la guía de diseño y su letrero se ve desde el piso 2.
- **Comprobar un paso.** `explorar()`, en `tests/test_core.c`, juega la sala de apoyo en apoyo y dice a qué puertas llega. Sin
  habilidades son las seis libres; con los cerrojos quitados se suma la rampa y nada más; con el doble salto, la joyería.
  Prueba muchas formas de saltar, no todas: si dice que no se llega, es un indicio fuerte, no una demostración.
- **Fondo de las salas altas.** `fondo_vertical` mueve el plano B a la mitad de la cámara y lo repite cada 256 px: cuatro
  pisos de 64. El humo sigue a la cámara en vertical (`HumoSala.alta`).
- **Color.** Con dos paletas, cada tile elegía la suya y los muros salían a parches. `s.fija` obliga la paleta por zonas.
- **Sin hitos:** su lugar de VRAM se usa en el kit (717 tiles).

| Medida (emulador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| DMA por cuadro, máximo | 2.544 bytes | 7.200 |
| Trabajo de la CPU, máximo | 252 líneas (media hasta 152); después de aligerar, 154 (93), ver la sección 20 | 262 |
| Tiles libres | 178 | |

Los 4 enemigos están en la sección 21.

## 20. Aligerar la CPU (25 dic 2026)

Líneas de CPU por cuadro, de 262, en las mismas pruebas (`tests/largo.py`):

| Sala | Peor cuadro, antes | Peor cuadro, ahora | Media más alta, antes | Media más alta, ahora |
|---|---|---|---|---|
| Bodega | 251 | 156 | 153 | 105 |
| Ventas | 250 | 166 | 158 | 108 |
| Atrio | 252 | 154 | 152 | 93 |

Quedan unas 95 líneas libres en el peor caso. En qué se iba el tiempo:

- **Sprites escondidos.** `SPR_update` recorre todos los sprites que existen, se vean o no. El cable de datos, los blancos y
  los cables eléctricos de la sala de prueba existían en todas las salas. Ahora cada sala pide solo los suyos: al añadir un
  sprite nuevo hay que pedirlo al cargar la sala que lo usa y devolverlo al salir.
- **SERA sin comprimir.** Descomprimir sus tiles costaba unas 25 líneas en cada cambio de cuadro de animación. Sin comprimir
  ocupa 43 KB más de ROM y se lee directo.
- **Fondo.** Los dos planos van en una sola tabla de 224 palabras largas y una sola DMA. Si nada se movió, no se escribe.
- **Choques.** `sala_caja` tiene un camino corto para cajas de uno o dos bloques de ancho, y ya no se repite la prueba de un
  píxel que se sabe que choca (parada en el piso pasaba en cada cuadro).
- **Puertas.** Solo se miran si SERA está junto a un borde de la sala.
- **HUD.** La línea de estado se arma sin llamar a una función por letra: de 37 líneas a 18.
- **Cuentas.** `mulu`, `muls`, `divu` y `modu` de SGDK en vez de las de 32 bits, que en la 68000 son llamadas a función.

**Medir otra vez.** `make clean`, `make EXTRA_FLAGS=-DPERFIL` y `python3 tests/perfil.py ROM CORE HARNESS SALIDA` dicen cuántas
líneas gasta cada etapa, de media y en el peor cuadro. Después hay que volver a compilar sin PERFIL.

## 21. Enemigos en las salas largas (25 dic 2026)

Son los de siempre; sus animaciones están en `docs/enemigos/nivel1.md`. Se ponen en `s.cosas` del trazado de cada sala.

| Sala | Enemigos | Dónde |
|---|---|---|
| Ventas | 2 maniquíes poseídos | Junto a los percheros (x 700) y ante el escaparate (x 1290) |
| Atrio | 2 rastreadores | En el pozo, a la altura de los pisos 1 y 2 |
| Atrio | 2 roedores de cables | Sobre el letrero CENTRO COMERCIAL y en la cornisa de la joyería |

- **Los maniquíes de ventas** solo están si SERA ya tiene la Chispa (`extra` = 1). Esperan quietos y despiertan cuando ella
  llega a 112 px o les dispara.
- **Paleta.** El humo usa los colores 14 y 15 de PAL3 para aclarar y oscurecer, y ningún enemigo los usa. La Barrida, los
  fragmentos y el vapor sí: antes de ponerlos en una sala con humo hay que cambiarles esos colores.
- **Prueba.** `tests/largo.py` compara el arte de la sala sin enemigos (orden `poke@` del emulador de pruebas) y tiene dos
  recorridos más con ellos, peleando, que cuentan los cuadros.

| Peor caso con enemigos (emulador) | Ventas | Atrio | Límite |
|---|---|---|---|
| Cuadros perdidos | 0 | 0 | 0 |
| Trabajo de la CPU, máximo | 190 líneas | 204 líneas | 262 |
| DMA por cuadro, máximo | 3.248 bytes | 2.616 bytes | 7.200 |

## 22. Electrónica en largo (25 dic 2026, aprobada)

ELECTRONICA, 60x14 bloques (3 pantallas), en `tools/largo/electronica.py`. Es la sala 5 del juego (`SALA_ELECTRONICA_L`) y está
justo encima del techo roto de ventas: la vitrina de la Chispa es la que se ve desde abajo.

| Tramo (px) | Qué hay |
|---|---|
| 16 a 272 | Muro de televisores, sofá y parlantes (se sube a ellos) |
| 288 a 352 | El hueco que cae a ventas; encima flota la Chispa |
| 352 a 704 | Cable pelado, repisas, lavadoras y el altillo sobre las neveras |
| 704 a 960 | Mostrador de celulares, escaparate y salida al atrio |

- **La Chispa** se toma cruzando el hueco de un salto, desde cualquier lado. Suena la alarma y el rastreador viene volando.
  Quien cae sin ella vuelve por el atrio.
- **Que no parezca dibujada.** La primera versión tenía cajas de un solo color. Ahora cada pieza lleva `usado()` (borde
  redondeado, reflejo, rayones y mugre), los tubos dan sombra blanda (`suave()`) y las pantallas iluminan lo que tienen cerca.
- **Una sola gama para paredes y techo** (`s.fija`): con dos paletas parecidas la pared salía a manchas azules y moradas.
- **Televisores.** Los del mismo tipo comparten tiles. La nieve y las barras son tiles del kit que cambian cada 4 cuadros
  (`s.anim_kit`): van al final del kit y su base en `FondoAnim` es negativa, contada desde el fondo. No sirve con hitos.
- **Exportar.** `exportar.py` guarda las salas convertidas y solo rehace las que cambiaron.

| Medida (emulador, con el rastreador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 173 líneas | 262 |
| DMA por cuadro, máximo | 3.488 bytes | 7.200 |
| Tiles libres | 121 | |

## 23. Patio de comidas en largo (29 dic 2026, aprobado)

PATIO, 60x28 bloques (3x2 pantallas), en `tools/largo/patio.py`. Es la sala 11 del juego (`SALA_PATIO_L`).

| Tramo (px) | Qué hay |
|---|---|
| 0 a 352 | Dos pisos de locales; a la izquierda, el atrio, arriba y abajo. En el de abajo, un neón caído sobre un charco |
| 352 a 608 | El vacío bajo el tragaluz: la fuente seca, tres cerchas para subir y cruzar, y el ventanal |
| 608 a 960 | Más locales; arriba, la ferretería; abajo, la reja de seguridad, que pide la luz del jefe |

- **Todo se repite cada 144 px.** Los ocho locales tienen la misma forma y cambian de letrero, luz y persiana: 672 tiles
  como mucho para seis pantallas.
- **La ciudad** es un plano B propio: cielo con humo, horizonte, edificios y azoteas, cada uno a su velocidad. Detrás de cada
  fila va el color de la anterior, así no se ve el corte. Al bajar un piso sube 31 px.
- **Oleadas** (`llamar` en `src/core/objetos.c`). El rastreador con `extra` = `LLAMA` hace entrar dos roedores, uno por cada
  lado y fuera de la pantalla, cada 6 segundos que ve a SERA y hasta 3 veces. Los que siguen vivos no se repiten.
- **Prueba.** `tests/test_core.c` pone a SERA en todas las posiciones de la sala y comprueba que siempre entra alguno, de pie y
  sin quedar metido en nada. También que se sube y se cruza sin habilidades, y que la reja no se abre sin la luz.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 221 líneas | 262 |
| DMA por cuadro, máximo | 3.664 bytes | 7.200 |
| Tiles libres, sin contar enemigos | 246 | |

Al caer SERA y reaparecer lejos se redibuja la pantalla entera y se pierden 2 cuadros; pasa en todas las salas largas.

## 24. Ferretería en largo (29 dic 2026, aprobada)

FERRETERIA, 100x14 bloques (5x1 pantallas), en `tools/largo/ferreteria.py`. Es la sala 12 del juego (`SALA_FERRETERIA_L`).

| Tramo (px) | Qué hay |
|---|---|
| 0 a 336 | Mostrador y tableros de herramientas; a la izquierda, el patio de comidas |
| 336 a 848 | Estantes volcados: se cruza por el piso o por arriba, por cajas y repisas a 72 y 104 px |
| 848 a 1136 | Taller de maderas: cable pelado y sierra de banco |
| 1136 a 1328 | El banco con la **Barrida**, delante del plano de las piernas de SERA |
| 1328 a 1424 | Un estante caído que deja 32 px: agachada (34) no cabe, con la Barrida (26) sí |
| 1424 a 1600 | Salida de emergencia a la escalera; se abre desde aquí y queda abierta |

- **La Barrida se aprende usándola:** se toma a dos pasos del único lugar que la pide para seguir.
- **Fondo** (plano B propio): techo con cerchas y lámparas, estantes lejanos y pasillo de en medio, a 28, 60 y 104 de 256.
  Se ve por encima de los tableros y entre las cajas de los estantes de adelante. Una lámpara lejana parpadea.
- **Tamaños:** un martillo mide 11 px (35 cm), un estante 132 (4 m). Tableros cada 64 px y estantes cada 128, para compartir tiles.
- **Paleta:** en 9 bits el concreto cálido sale rosa u oliva; los grises van neutros y el calor lo ponen cartón, madera y naranja.
- **Enemigos:** tres roedores y un rastreador con ronda fija, y un maniquí poseído junto al banco.
- **Prueba** (`tests/test_core.c`): sin la Barrida no se llega a la salida, ni con doble salto; con ella se pasa de ida y de vuelta.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 211 líneas | 262 |
| DMA por cuadro, máximo | 3.920 bytes | 7.200 |
| Tiles libres, sin contar enemigos | 205 | |

## 25. Escalera de emergencia en largo (29 dic 2026, aprobada)

ESCALERA, 20x84 bloques (1x6 pantallas), en `tools/largo/escalera.py`. Es la sala 16 del juego (`SALA_ESCALERA_L`).

| Piso | Izquierda | Derecha | Enemigos |
|---|---|---|---|
| 5 | | Azotea: solo se abre desde afuera | |
| 4 | | | Roedor; un rastreador ronda el pozo |
| 3 | | Cine de arriba: pide la luz | |
| 2 | Ferretería | Cine de abajo: pide la luz | |
| 1 | | | Roedor y vaina centinela |
| Planta baja | Pasillo de vitrinas | Entrada principal | |

- **Subir:** los tramos se cayeron y quedan los descansos, a 72 y 144 px de cada piso. Se sube sin habilidades. Para bajar
  basta dejarse caer por el hueco, de 136 px, que cambia de lado en cada piso.
- **Enemigos:** lejos de las puertas y en los tramos anchos. En un descanso colgado (64 px) un roedor taparía la subida.
- **Arte:** todos los pisos son el mismo, uno sí y uno no en espejo, para compartir tiles.
- **Fondo:** el otro lado del pozo, que sube a la mitad de la velocidad, con una lámpara roja que late. La sala mide 320 px
  de ancho: no hay scroll horizontal.
- **Paleta:** la segunda es propia (`PAL_POZO`: noche violeta y el rojo de la lámpara) y el fondo la usa entero
  (`s.fija_fondo`); si cada tile elige, salen parches rojos.
- **Pruebas:** desde cada puerta se llega a las demás y al piso 5, con luz y sin ella; las vecinas llegan bien.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 201 líneas | 262 |
| DMA por cuadro, máximo | 3.288 bytes | 7.200 |
| Tiles libres, sin contar enemigos | 205 | |

## 26. Pasillo de vitrinas en largo (29 dic 2026, aprobada)

PASILLO, 160x14 bloques (8x1 pantallas), en `tools/largo/pasillo.py`. Es la sala 15 del juego (`SALA_PASILLO_L`).
Diez tramos de 240 px entre el atrio (izquierda) y la escalera (derecha):

| Tramo | Qué hay | Peligro |
|---|---|---|
| 0 | Moda | |
| 1, 4 y 8 | Ventanal a la calle y letreros caídos que se pisan (72 y 104 px) | Cable pelado y vaina en el 4 |
| 2, 6 y 9 | Locales cerrados; carrito de venta en el 2 y el 6 | Vaina en el 2 y en el 6 |
| 3 y 7 | Zapatos y libros | |
| 5 | Moda, con el vidrio roto desde adentro y dos pedestales vacíos | De ahí salieron los dos maniquíes poseídos |

- **Fondo:** nubes que se mueven solas, ciudad, acera de enfrente y carros quemados, a 10, 28, 60 y 104 de 256. Se ve por los
  ventanales y por la ventana alta que corre encima de todos los locales.
- **Repetir exacto** (`iguala()` y `s.repetidos`): la luz hace distintos a dos módulos iguales y el agrupador de tiles los
  emborrona. Aquí se copian píxel a píxel de un tramo modelo (pilar, dintel, persiana, estantes, techo, piso), y lo que se
  repite cuatro veces o más queda intacto y cuesta un solo tile. Lo ahorrado va a letreros, maniquíes y mercancía.
- **Trazado:** cada franja usa solo los objetos y luces cercanos; el borrador bajó de más de 2 minutos a 16 segundos.
- **Paleta:** grises neutros con rojo y ámbar para las vitrinas; la segunda (`PAL_CALLE`) es la noche violeta.
- **Pruebas:** de punta a punta en los dos sentidos sin habilidades; las salas vecinas llegan bien.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 187 líneas | 262 |
| DMA por cuadro, máximo | 3.152 bytes | 7.200 |
| Tiles libres, sin contar enemigos | 143 | |

## 27. Juguetes y deportes en largo (29 dic 2026, aprobada)

JUGUETES, 100x28 bloques (5x2 pantallas), en `tools/largo/juguetes.py`. Es la sala 8 del juego (`SALA_JUGUETES_L`).

- **Recorrido:** un muro corta el piso de abajo a cada lado del vacío. Se entra desde el atrio, se sube por los tableros de
  las góndolas (72 y 144 px), se cruza por los puentes y el castillo, y se baja por deportes hasta la persiana a media altura
  de la antesala, que pide la Barrida. Sin habilidades se cruza en los dos sentidos.
- **Atajo:** el piso roto (x 928 a 992) cae a electrónica por el techo partido que ya estaba dibujado allá. Solo baja. Las dos
  puertas no están en el editor: van en `s.extra` de cada sala. El hueco queda encima de la Chispa y del hueco a ventas: quien
  cae recto toma la Chispa y sigue a ventas; moviéndose a un lado se queda en electrónica.
- **Estantes por franjas:** siete franjas de 96x24 (cajas, osos, balones, carros, cubos, cascos y lo saqueado), hechas de una
  mitad repetida. Se combinan de cinco en cinco en 14 estantes. El muro repite su grano cada 16 px.
- **Dos capas de arte:** lo de adelante se traza entero y se pone encima de los estantes ya armados.
- **Fondo:** cielo, ciudad, parque de diversiones apagado y árboles, a 10, 24, 52 y 96 de 256.
- **Enemigos:** un rastreador que ronda el castillo (solo alcanza a quien salta) y un maniquí poseído abajo. Al volver con la
  Chispa despiertan dos maniquíes más, uno arriba en cada lado.
- **Pruebas:** desde ocho lugares se llega a todo; la persiana solo deja pasar con la Barrida; el atajo cae bien hacia los
  dos lados y recto.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 191 líneas | 262 |
| DMA por cuadro, máximo | 3.288 bytes | 7.200 |
| Tiles libres, sin contar enemigos | 127 | |

## 28. Antesala del jefe (29 dic 2026, aprobada)

ANTESALA, 20x14 bloques (una pantalla), en `tools/largo/antesala.py`. Es la sala 9 del juego (`SALA_ANTESALA_L`).

- **Recorrido:** se entra barriendo bajo la persiana de juguetes; en medio, el pedestal que recarga y guarda; a la izquierda, la
  puerta roja de la vitrina. Sin enemigos, a propósito.
- **El jefe, en el plano B:** sale de `docs/img/jefe_centro_planos.png` (la imagen aprobada), a su tamaño real, con luz fría y en
  tonos exactos de su paleta. La trama va solo en el aire de atrás, para que se lea la silueta. El visor late: 8 tiles animados.
- **Ahorro de tiles:** los del fondo que lo de adelante tapa enteros (telón, pedestal, marco) van vacíos. Así el jefe conserva
  todos los que se ven. Si el kit y el fondo crecen más, el humo se queda sin VRAM y el juego se detiene con un aviso.
- **Limpieza del gris:** `limpia()` deja neutro lo casi gris y suaviza el grano del concreto; sin eso sale lleno de motas pardas.

| Medida (emulador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 116 líneas | 262 |
| DMA por cuadro, máximo | 1.080 bytes | 7.200 |
| Tiles libres | 155 | |

## 29. La pelea con el jefe (29 dic 2026, aprobada)

Sala `SALA_JEFE_CENTRO`, una pantalla con la cámara quieta. La lógica está en `src/core/jefe.c` (portable) y el dibujo en
`src/jefe.c`. Los datos salen de la imagen aprobada con `tools/jefes/centro_rom.py`.

- **Lados:** SERA entra por la derecha y cruza la vitrina; el jefe se arma entre ella y la salida, mirándola.
- **Planos:** el atrio en el A y el cuerpo en el B, por delante. El cuerpo se balancea con el desplazamiento por línea: los pies
  quedan quietos y la cabeza se mueve más. Romperle la cabeza o abrirle el pecho cambia solo unas decenas de tiles.
- **Antebrazos:** sprites girados desde el codo, un dibujo cada 4 grados, y se sube uno por cuadro. Traslapan con el codo.
- **Vidas:** 14 cada codo, 40 el visor (eran 22; Edwin pidió que la cabeza aguantara más) y 18 el núcleo. Los antebrazos y la cabeza se sueltan en cualquier orden.
- **Al caer** se hunde y se borra fila por fila: si no, daría la vuelta al plano y saldría por arriba.
- **320 px de sprites por línea:** durante la pelea solo se ve en el piso la última parte caída, y al final se ven todas. El polvo
  va al final de la lista: si en una línea no cabe todo, falta polvo y no un pedazo del jefe.
- **Pruebas:** en el PC, 12 peleas simuladas y la esquiva de cada ataque. `tests/jefe.py` pasa a la ROM las pulsaciones de dos
  peleas ganadas y comprueba que va igual; también la pausa, la entrada desde la antesala, la derrota y la vuelta con él vencido.

| Medida (emulador, dos peleas enteras) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 185 líneas | 262 |
| DMA por cuadro, máximo | 4.344 bytes | 7.200 |
| Tiles de VRAM | 1.159 | 1.200 |
| Sprites por línea / en total, máximo | 15 / 34 | 20 / 80 |

## 30. Rampa del sótano en largo (29 dic 2026, aprobada)

RAMPA, 40x14 bloques (2x1 pantallas), en `tools/largo/rampa.py`. Es la sala 21 del juego (`SALA_RAMPA_L`).

- **Recorrido:** se cae por la compuerta del atrio (pide la luz) a un descanso, y desde ahí se vuelve a subir con un salto. A la
  izquierda, la rejilla de calderas, que solo se abre del otro lado. Abajo, la persiana eléctrica del estacionamiento (pide la terminal).
- **Piso inclinado:** la sala lo declara con `ram_x0, ram_y0, ram_x1, ram_y1` y lo resuelve `rampa()` en `src/core/jugador.c`. La caja
  de SERA se apoya en su esquina de arriba; al bajar, los pies siguen el piso hasta `J_PEGA` px por cuadro. La cuadrícula de 8x8
  queda como escalera por debajo de la línea y nunca la tapa. Solo lo usa SERA: los que caminan siguen pisando la cuadrícula. En las
  demás salas la física es la de antes.
- **Perspectiva del piso:** el suelo sigue 70 px hacia la cámara, y ahí van pintadas las rayas amarillas y negras. Se repiten cada
  40 px, que en esta pendiente son 8 px de alto: así comparten tiles.
- **Fondo:** el estacionamiento de al lado en siete franjas: humo que corre solo, dos filas de carros y el piso. Uno tiene la alarma puesta.
- **Enemigo:** un rastreador que ronda del otro lado del carro.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 155 líneas | 262 |
| DMA por cuadro, máximo | 2.672 bytes | 7.200 |
| Tiles libres | 69 | |

## 31. Estacionamiento en largo, a oscuras (29 dic 2026, aprobada)

ESTACIONA, 160x14 bloques (8x1 pantallas), en `tools/largo/estacionamiento.py`. Es la sala 22 del juego (`SALA_ESTACIONA_L`).

- **Recorrido:** persiana de la rampa, dos carros, jaula y escotilla del montacargas (piden el cable), el taxi con la alarma, la
  pasarela de servicio, el techo caído, otro carro, y la barrera junto a la salida. Se cruza en los dos sentidos sin habilidades.
- **Oscuridad:** es el modo Shadow del VDP. Los tiles sin prioridad se ven a la mitad de su brillo, así que se guardan al doble. Con
  prioridad van solo los que tienen luz: la entrada, el haz de los faros y el taxi, y la salida. No se marca con luz un tile que deje
  ver el fondo, porque su prioridad también aclara lo que hay detrás.
- **Enemigos:** `SalaLarga.claros` da los tramos con luz. Fuera de ellos el sprite va sin prioridad, en sombra; `a_la_luz()` en
  `src/main.c` se la devuelve al tocar un claro (si no, los tiles con luz lo taparían), al disparar y al recibir un golpe.
- **Cubrirse:** los carros son sólidos. Agachada detrás de uno ningún soldado ve a SERA; de pie, la bala va alta y agachada le pasa por encima.
- **Tres soldados y un rastreador.** El primero patrulla hacia SERA (`extra` = 1 en su ficha). `en_piso()` cuenta las
  escotillas cerradas como piso para los que caminan.
- **Tiles:** diez tramos de 8 m que comparten dibujo (`iguala`): 745 en el kit. Las direccionales del taxi son tiles animados con huecos (NaN en `anim_kit`).

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 192 líneas | 262 |
| DMA por cuadro, máximo | 3.960 bytes | 7.200 |
| Tiles libres | 156 | |

## 32. Salida a la ciudad en largo (30 dic 2026, aprobada)

SALIDA, 60x14 bloques (3x1 pantallas), en `tools/largo/salida.py`. Es la sala 23 del juego (`SALA_SALIDA_L`).

- **Recorrido:** la caseta y la barrera, la rampa que sube, el portón roto, el cruce peatonal, el carro quemado (sólido, se salta) y la
  barricada, donde `COSA_SALIDA` termina el nivel. Se puede volver al estacionamiento.
- **Rampa:** la misma física de la sección 30, ahora subiendo hacia la derecha: la caja se apoya en su esquina derecha.
- **Dos ambientes:** adentro, techo en sombra; afuera, el cielo y la ciudad al fondo, con llamas animadas y más humo.
- **Enemigos:** un soldado en la calle y un rastreador terrestre abajo. Los que caminan no suben la rampa.
- **Pantalla final:** `fin_nivel()` vuelve al desplazamiento por plano. La sala deja el suyo por líneas, y el texto salía corrido.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 179 líneas | 262 |
| DMA por cuadro, máximo | 3.752 bytes | 7.200 |
| Tiles libres | 91 | |

## 33. Oficina de seguridad en largo (30 dic 2026, aprobada)

OFICINA, 20x14 bloques (1x1 pantalla), en `tools/largo/oficina.py`. Es la sala 13 del juego (`SALA_OFICINA_L`). Un respiro, sin enemigos.

- **Recorrido:** se llega del patio de comidas cuando vuelve la luz. El pedestal recarga y guarda; al pasar frente a la consola, la
  terminal abre la persiana del sótano. La puerta de la sala de cámaras pide Guardia.
- **Consola:** la pantalla grande (64x40, 8 cuadros) y las tres cámaras (24x16, 4 cuadros) son tiles del kit que cambian (`anim_kit`).
  Las dos primeras cámaras muestran el estacionamiento y el atrio, sacados de sus propias vistas.
- **Ventana:** el plano B, con nubes en dos franjas que corren solas y una llama animada. El resto del plano va vacío.
- **Páginas del cartucho:** las salas largas van de diez en diez (`POR_PAGINA` en `tools/largo/exportar.py`): `res/largo_res.res` en la
  página 8 y `res/largo_res9.res` en la 9. Para la 10 hace falta otra sección en `tools/ld/md.ld`. El fundido a negro vacía la cola
  de DMA antes de cambiar de página. `tests/cartucho.py` prueba el paso de una página a otra.

| Medida (emulador) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 131 líneas | 262 |
| DMA por cuadro, máximo | 3.664 bytes | 7.200 |
| Tiles libres | 170 | |

## 34. Cine en largo (30 dic 2026, aprobado)

CINE, 60x28 bloques (3x2 pantallas), en `tools/largo/cine.py`. Es la sala 18 del juego (`SALA_CINE_L`).

- **Recorrido:** por arriba se llega a la cabina y se baja por las gradas; por abajo, al vestíbulo, que pasa por debajo de ellas. El
  parlante caído sirve para volver a subir. La persiana del ducto, detrás de la pantalla, pide la Barrida.
- **La película:** el número (64x64, 12 cuadros) y los dos rollos del proyector (32x32, 4 cuadros) son tiles del kit que cambian.
  `kit_cada` da el ritmo de cada uno; sin él, cambian cada 4 cuadros de juego. Donde van, la imagen queda vacía para no gastar tiles.
- **El haz:** un punto claro de cada ocho sobre lo transparente del plano A (`haz()`); por dentro es siempre el mismo tile.
- **Fondo:** el resto de la sala en cinco franjas: techo, muro con cortinajes y apliques que fallan, y tres filas de butacas.
- **Enemigos:** un maniquí poseído en las gradas, otro al pie de la pantalla y un rastreador que ronda el haz.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 179 líneas | 262 |
| DMA por cuadro, máximo | 5.512 bytes | 7.200 |
| Tiles libres | 63 | |

Si SERA cae, al reaparecer se redibuja la pantalla entera y se pierden 2 cuadros, como en las demás salas largas.

## 35. Ducto del cine en largo (30 dic 2026, aprobado)

DUCTO_CINE, 60x14 bloques (3x1 pantallas), en `tools/largo/ducto_cine.py`. Es la sala 19 del juego (`SALA_DUCTO_CINE_L`).

- **Tramos bajos:** dos, de 128 px de largo y 32 de alto. Agachada, SERA mide 34 y no cabe; en la Barrida mide 26 y sigue
  deslizándose hasta que puede pararse, así que no se queda atascada. A cada lado hay por lo menos 88 px para tomar carrera. La prueba
  de núcleo cruza la sala entera de ida y de vuelta, y comprueba que sin la Barrida no se pasa de la primera cámara.
- **Ventiladores:** los tres de 64x64 son los mismos tiles del kit (4 cuadros, 2.048 bytes por cambio); las aspas se repiten cada 72
  grados y cada cuadro gira 18. Entre las aspas es transparente y se ve el plano B.
- **Fondo:** la planta del aire acondicionado en cinco franjas, con ventiladores de 48x48 que giran al revés, a otro ritmo.
- **Rejilla de la ciudad:** pintada en el plano A (`ciudad()`). Está cerrada: la zona 2 no existe todavía.
- **Enemigos:** dos roedores; su ronda atraviesa los tramos bajos.

| Medida (emulador, peleando) | Resultado | Límite |
|---|---|---|
| Cuadros perdidos | 0 | 0 |
| Trabajo de la CPU, máximo | 168 líneas | 262 |
| DMA por cuadro, máximo | 5.464 bytes | 7.200 |
| Tiles libres | 67 | |

## 36. Música (30 dic 2026, aprobada)

Se compone por código: `tools/musica/chip.py` escribe los registros del YM2612 y del PSG en un .vgm; `obra.py` tiene los instrumentos y las
piezas (la nota, el latido, el muro, el corte), `historia.py` la música de la historia y del centro comercial, y `temas.py` la del jefe.
`python3 tools/musica/temas.py res/musica inc/citas_gen.h` escribe todas; rescomp las convierte a XGM2 y el Z80 las toca solo.

- **Carácter (segunda versión, falta aprobarla en el juego):** triste, desolado, y crece en los momentos culmen. Una nota, el la, que no se va
  nunca; un latido siempre igual; pocos acordes que vuelven sin resolver, casi todos con el la dentro (`ACORDE` en `obra.py`); el motivo muy
  despacio, sin resbalar de una nota a otra; y un muro de guitarras y batería que se corta de golpe. El modelo es `desolacion.py`, el tema de prueba
  aprobado. El muro cae en el rayo y en el título, y en Lamento III dos veces; Lamento II sube hacia uno que no llega. Nada de tonos electrónicos
  agudos y sostenidos: suenan raros.
- **Motivo de SERA:** la, fa, mi, re (un salto de sexta que cae). Está en todos los temas; en el festejo de la intro, en mayor.
- **Canales:** FM 0 melodía, 1 latido o batería, 2 la nota, 3 y 4 cuerdas (en el muro, 2 a 4 guitarras), 5 bajo (el 3 y el 5 van cambiados en el chip: sección 37); PSG 0 y 1 caja de música, 2 y 3 ruido.
  `Obra.guardar` se detiene si dos notas de un canal se pisan.
- **Intro y título:** una sola canción de 2 minutos (`intro`), sin cortes; la nota suena desde el festejo. Si termina en el título y nadie dio
  START, vuelve a empezar la intro. Quien salta la intro oye solo la parte del título (`titulo`).
- **Prólogo:** una sola canción (`prologo`): la nota quieta y encima guitarras largas que no resuelven; en la red, el bajo se vuelve latido. Sin muro.
- **Citas:** la canción no espera; las escenas la esperan a ella. `temas.py` escribe en `inc/citas_gen.h` el cuadro en que entra cada escena, y
  `sale()` y `entra()` (`src/intro.c`) se quedan en la imagen lo que falte. Así caen en su compás en los dos idiomas, aunque los textos
  duren distinto. `citas_llega` guarda cuándo llegó cada una: si pasa de su cita, hay que darle más compases o reservar más para la carga.
- **Centro comercial:** Lamento I, II y III según lo adentro que esté la sala (`musica_sala` en `src/musica.c`). De una sala a otra del
  mismo tramo el tema sigue.
- **Jefe:** silencio al entrar, el tema empieza cuando se arma y se apaga cuando cae (`musica_jefe`). Metal: dos guitarras en quintas, una
  a cada lado, doble bombo y dos solistas a dúo.
- **Dónde va:** en la parte fija del cartucho, porque el Z80 no sabe qué página está puesta en la ventana.
- **Lo que cuesta:** unas 3 líneas por cuadro de la CPU. La DMA de los dibujos animados grandes acababa tarde en el cine y en el ducto; ahora
  suben en dos cuadros seguidos (`src/fondo.c`).
- **Para retocarla a mano:** `docs/musica/*.fur` son las siete canciones, y `desolacion`, como módulos de Furnace (0.6.8.3), escritos por `tools/musica/furnace.py`.
  Una fila es 1/8 de tiempo (1/4 en los Lamentos y el jefe). Exportadas desde Furnace y comparadas con el juego: ninguna nota falta ni sobra, y coinciden el tono y
  el volumen FM y los instrumentos. Lo aproximado: el viento cambia de tono por filas (hasta un cuarto de tono) y algún golpe de ruido se corre un cuadro.
  De vuelta: Furnace exporta .vgm y ese archivo reemplaza al de `res/musica`; desde ahí manda el .vgm, porque `temas.py` lo volvería a pisar.

## 37. Efectos de sonido (30 dic 2026, aprobados)

Los 49 se hacen por síntesis en `tools/sonidos/sonidos.py`, desde cero (13.300 Hz, 8 bits, 284 KB en la parte fija del cartucho). El mismo programa
escribe los .wav, `res/sonidos_res.res` y la tabla de canales y prioridades (`inc/sonidos_gen.h`).

- **Quién decide:** `src/sonidos.c` compara el Mundo con el del cuadro anterior y toca lo que cambió. La lógica (`src/core`) no sabe que hay sonido.
- **Canales:** 1 el cuerpo de SERA, 2 su arma y lo que recoge, 3 el mundo y el jefe. Uno nuevo por canal y por cuadro, el de mayor prioridad.
- **Pasos:** suenan en el cuadro en que el pie toca el piso (3 y 9 al caminar, 4 y 9 al correr), medido en los dibujos.
- **Lo que está fuera de la pantalla no suena,** salvo la alarma.
- **El sexto canal FM** sale por el mismo sitio que las muestras: calla mientras suena un efecto. Ahí estaba el bajo de todas las canciones; se cambió
  por la cuerda de en medio (`FISICO` en `tools/musica/chip.py`), que se extraña menos. Las notas y los instrumentos son los mismos.
- **Prueba:** `tests/sonidos.py` cuenta los sonidos que pide cada acción (`sonidos_n`), mira que nada sature y que, tras 25 s de efectos seguidos, la
  música siga a tiempo (corrida: 0 ms).
