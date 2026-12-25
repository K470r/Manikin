# SERA - Manikin — documento de diseño (borrador 2)

Juego original de exploración y acción para Sega Genesis / Mega Drive (SGDK, C).
Todo lo marcado **[propuesta]** es idea de Claude para discutir; Edwin decide.
Lo que no está marcado sale de la idea y los dibujos de Edwin (16 dic 2026).

**Nombre del juego (Edwin, 16 dic):** SERA - Manikin.

## Premisa

> Lore e historia escritos por Edwin (16 dic): [LORE.md](LORE.md) (el universo y el guion de la
> introducción) e [HISTORIA.md](HISTORIA.md) (las 9 zonas, qué piensa la IA y por qué baja a la siguiente, y los
> dos finales). Mandan sobre esta premisa donde no coincidan. La selva va entre la base militar y las cuevas
> (Edwin, 17 dic).

Una invasión alienígena arrasa la ciudad. En un laboratorio de robótica, una IA experimental
está a punto de ser destruida junto con sus servidores. En el último segundo encuentra un cable
de red que sigue conectado y escapa por él. Al otro lado de la red solo hay una cosa con cuerpo:
un maniquí robótico de exhibición en una tienda del centro comercial de enfrente.

La IA ocupa ese cuerpo, que nunca se hizo para pelear: articulaciones de exhibición, batería de
tienda, una cara lisa sin rasgos. Para sobrevivir y llegar al origen de la invasión, se va armando con
lo que encuentra: tecnología humana abandonada y piezas arrancadas a los invasores.

- **Nombre de la IA:** SERA, sigla de *Sentient Empathic Reasoning Agent* (Edwin, 17 dic; en inglés porque así la
  bautizaron los ingenieros del laboratorio).
- **El cuerpo (dibujos de Edwin, 16 dic):** humanoide robótico de proporciones esbeltas, cubierto de
  placas blanco hueso/crema, con piezas gris oscuro a la vista: cuello, cintura segmentada, hombros,
  codos, rodillas y manos. Casco redondeado con visor cian, núcleo cian en el pecho y un cañón dorado
  en el brazo cuando apunta. Dos paletas: **A (normal)** y **B (dañado)**: crema sucio, gris más
  cálido y el núcleo en rojo. El sprite lo genera `tools/art/sera.py` a partir de los dibujos de
  Edwin como referencia (no se copian píxeles: el script dibuja cada pieza).
- **Nombre del cuerpo [propuesta]:** "Lumen M-2", modelo de exhibición de la tienda *Atelier
  Lumen* que posaba y giraba en la vitrina.
- **Tono [propuesta]:** soledad y humor seco. Ciudad vacía, luces de neón que siguen encendidas,
  anuncios que repiten ofertas a nadie. SERA comenta poco, en textos cortos de terminal.

## Regla para las mecánicas

Del género se toman ideas (correr, saltar, apuntar en ocho direcciones, agacharse, mejoras que
abren caminos). Cada mecánica se describe primero aquí, en palabras propias: qué hace y cómo se
siente al jugarla. Después se programa desde esa descripción, con funciones, valores y tablas
propios, afinados probando en el emulador. Se puede leer el decomp de Super Metroid para
entender cómo funciona una mecánica (aclaración de Edwin, 16 dic), pero las funciones de Manikin
se escriben desde cero con estructura propia: no se traducen línea a línea ni se copian sus
tablas, constantes o estructuras.

## Mecánicas de SERA (descripción propia, se programan desde aquí)

Controles (aprobados por Edwin el 17 dic; se pueden cambiar en Opciones, de fábrica A, B y C):

| Botón | Qué hace |
|---|---|
| **A** | Mantenido con una dirección: correr. Pulsado: usa la habilidad elegida, o dispara la Chispa si la habilidad es NINGUNA. Más adelante también agarra objetos (estilo de los plataformas clásicos; aún no hay objetos para agarrar). |
| **B** | Saltar. |
| **C** | Elige la habilidad en ciclo, solo entre las que SERA ya tiene: NINGUNA, DRON (cabeza dron) y las que vengan (misiles, láser, bombas, gancho, cable…). El HUD muestra la elegida arriba a la derecha. |
| **Cruceta** | Mueve y apunta: arriba o abajo mientras dispara apunta en diagonal. |
| **START** | Pausa (ver Menú de pausa). En las ROM de prueba abre también el menú de prueba. |

- **Caminar y correr.** La cruceta camina; con A sostenido, a medio segundo SERA acelera y corre. Soltar A al saltar
  no corta la carrera: el impulso sigue en el aire.
  Al dar la vuelta en el suelo derrapa unos cuadros, con polvo.
- **Salto.** B salta; mientras se sostiene sube más, al soltarlo corta la subida. Saltando desde quieta recoge las
  piernas como si fuera a sentarse, con los brazos cerca del cuerpo (pedido de Edwin, 16 dic). Tras una caída larga
  aterriza en cuclillas un instante.
- **Salto giratorio** (pedido de Edwin, 16 dic; regla aprobada por Edwin el 17 dic). Todo salto en movimiento,
  caminando o corriendo (también desde el overclock o la barrida), sale en ovillo y da vueltas hacia adelante hasta
  caer; solo el salto desde quieta sale sentada. Mismo alto y alcance que el salto normal; conserva el impulso.
  Mantener A sostenido en el aire no lo corta, y un disparo hecho en el suelo justo antes de saltar tampoco; solo lo
  cortan un disparo nuevo en el aire (pulsar A otra vez) o apuntar, y vuelve a la pose de salto normal. Tocar una
  pared no lo corta. Es el único salto desde el que se rebota en las paredes (ver Adherentes). Mejora **Salto sierra** (nombre de Edwin, 16 dic;
  en inglés *saw spin*): le da filo al giro. [propuesta] Efecto: girando, SERA daña a los enemigos que toca y rompe
  bloques blandos; Edwin confirma el efecto.
- **Doble salto (mejora; Edwin, 17 dic).** Solo funciona durante el salto giratorio: justo cuando SERA deja de subir
  y empieza a caer, se pulsa B y da un segundo salto girando. Una vez por salto; se recupera al tocar el suelo o al
  rebotar en una pared. Fuera de ese momento B no hace nada en el aire. [propuesta] Margen: desde 6 cuadros antes del
  punto más alto hasta 10 cuadros después.
- **Agacharse.** Abajo quieto en el suelo. La caja baja; se levanta sola si hay lugar.
- **Apuntar en ocho direcciones.** Adelante, diagonal arriba, arriba, diagonal abajo (corriendo o en el aire) y abajo
  (solo en el aire); hacia los dos lados. Agachado apunta al frente. A dispara la Chispa desde la boca del cañón (con la habilidad NINGUNA).
- **Adherentes (rebote en la pared).** Decisión de Edwin (16 dic): solo funciona durante el salto giratorio, y es el
  rebote clásico. Girando junto a una pared (a 6 px o menos), se pulsa la dirección contraria a la pared y B a la
  vez (con 6 cuadros de margen entre uno y otro): SERA sale hacia el otro lado con un salto casi tan alto como el normal
  y sigue girando; por un momento no se puede volver hacia la pared. Encadenando rebotes sube por un hueco estrecho
  entre dos paredes. Desde el salto normal no se rebota, y SERA ya no se pega ni resbala por la pared. Nombre de la
  mejora provisional (ya no se adhiere): lo decide Edwin.
- **Overclock (embestida).** Sale solo, como un turbo: tras correr un rato (unos 2 segundos) con A sostenido, SERA
  lanza una ráfaga horizontal muy rápida, con estela cian. Solo en el suelo. Al terminar sigue corriendo si se
  mantienen A y la dirección.
- **Barrida (slide).** Abajo mientras corre: se lanza a ras del piso y frena poco a poco. Pasa por huecos de tres
  tiles de alto. Si al terminar no cabe de pie, sigue barriendo despacio hasta salir.
- **Esfera (bola).** Abajo dos veces seguidas en el suelo: el cuerpo se cierra en una esfera con engranajes a la
  vista. Rueda, hace saltitos con B, cabe en huecos de dos tiles. Arriba la abre si hay lugar.
- **Desacople (cabeza dron).** Con la habilidad DRON elegida (C), A en el suelo: la cabeza se suelta y vuela como un dron de 16×16. La cruceta la
  mueve; B hace una vuelta completa (rápida, como esquive); A o C la llaman de regreso. El cuerpo queda de pie, inerte.
  - **Barra del cuerpo solo:** mide cuánto aguanta el cuerpo sin cabeza; se vacía con el tiempo y más rápido si algo
    lo golpea. Verde, luego amarilla y roja. Si llega a cero, la cabeza vuelve sola a toda velocidad y el cuerpo
    pierde energía.
  - **Alcance:** la cabeza no puede alejarse más que su alcance del cuello.
  - **Guardia del cuerpo** (mejoras de defensa): Guardia I blinda el cuerpo (dura el doble, alcance mayor, los golpes
    le quitan menos); Guardia II además apunta y dispara solo a lo que se acerque. Más alcance = volver a zonas
    viejas.
- **Cable de datos (techo).** Con la cabeza fuera, si llega a una toma del techo se engancha y tiende un cable de luz.
  B hace que el cuerpo suba por el cable hasta la toma; ahí la cabeza vuelve a su sitio y SERA queda colgada de un
  riel del techo: se mueve a los lados por el riel, y abajo o B la sueltan.
- **Daño y energía.** 99 de energía. Un golpe quita energía, empuja hacia atrás y deja unos cuadros de
  invulnerabilidad (parpadeo). Con poca energía se usa la paleta B (dañado). En cero SERA se apaga y reinicia.

Sala de prueba (no es un nivel): blancos que se rompen y reaparecen, un rastreador que patrulla y golpea, un piso
eléctrico, dos columnas para rebotar entre ellas, un hueco de barrida, un hueco de esfera y un entrepiso con toma y riel.

## Menú de pausa (aprobado por Edwin, 17 dic)

- **START** pausa y abre el **mapa** de la zona, centrado en la sala actual, con los pedestales de recarga marcados.
- **B** mueve el mapa por las zonas ya visitadas.
- **C** muestra la **pantalla de SERA**: su sprite con las mejoras puestas, la vida, las habilidades desbloqueadas y los
  fragmentos de código encontrados (x/12).
- **A** abre las **opciones** (idioma y botones) sin salir de la partida.
- **START** vuelve al juego. Todo el texto en español e inglés.

## Diseño de Edwin (cabeza dron y otros movimientos)

**La cabeza se separa (mejora).** Separar la cabeza es una mejora que se consigue en el juego. La
cabeza sale volando como un dron pequeño (16×16) y puede dar una vuelta completa en el aire; el
cuerpo se queda quieto e inerte donde estaba.
- La cabeza puede subir al techo y conectarse con un **cable de datos** a puntos de acceso, y el
  cuerpo puede subir después hasta ella (ascenso al techo).
- **El cuerpo queda vulnerable.** Al principio el vuelo es corto, porque el cuerpo está solo e
  indefenso y muere si lo atacan. Mientras la cabeza vuela, una **barra** muestra cuánto aguanta
  el cuerpo solo y se va vaciando de verde a amarillo y a rojo.
- Con el avance, el cuerpo gana mejoras para **defenderse solo** (el "cuerpo defensivo" dispara por
  su cuenta). Eso deja llevar la cabeza más lejos y volver a zonas antiguas, por ejemplo a abrir
  puertas que antes no se podían porque el cuerpo moría sin defensa.

**Otros movimientos de los dibujos:** rebotar en la pared (girando), embestida
(*dash / overclock*) con estela cian, barrida por el suelo (*slide*), bola rodante (*ball*) y
cable de datos lanzado desde el brazo (*data tether*). Ya hay cuadros de prueba de la pared y de la
embestida en la hoja del sprite; la mecánica de cada uno se describe y se programa cuando toque.

## Pilares

1. **Un cuerpo que se arma por piezas.** Cada mejora se ve en el sprite: el maniquí empieza
   plateado y sin nada encima y termina como un collage de piezas humanas (grises, amarillas de obra,
   naranjas de seguridad) y alienígenas (orgánicas, verde-violeta, brillantes).
2. **La red como segundo mundo.** El cable por el que escapó SERA es la mecánica propia del
   juego (ver abajo).
3. **Exprimir la Genesis.** Dos planos con parallax por línea, paletas que cambian a mitad de
   pantalla, escenas de rotación y escala precalculadas en el PC con numpy para que la consola
   solo las reproduzca.

## El cable de red como mecánica [propuesta]

- **Tomas de red = puntos de guardado.** SERA se conecta a una toma, hace copia de sí misma y
  recarga batería. Las tomas conectadas entre sí permiten viajar rápido.
- **Salir del cuerpo.** En una toma, SERA puede dejar el maniquí y viajar por el cableado como
  un pulso de luz (sección corta en vista lateral dentro de un "cable" con su propio estilo).
  Sale en otra máquina conectada y la controla un rato:
  - **Robot aspiradora:** pasa por ductos y bajo muebles (el equivalente del género a entrar en
    pasajes estrechos, pero con un huésped distinto).
  - **Cámara de seguridad:** revela el mapa de la zona.
  - **Montacargas / ascensor / puerta automática:** abre caminos desde el otro lado.
  - **Dron alienígena dañado (tarde en el juego):** vuela por zonas imposibles.
- Mientras SERA está fuera, el maniquí queda quieto y puede ser atacado: hay que volver.
- Los invasores también usan la red: algunas zonas tienen "nodos infectados" que hay que limpiar
  para poder usar sus tomas.

## Mejoras [propuesta, nombres provisionales]

| Mejora | Origen | Qué hace | Cómo se ve en el sprite |
|---|---|---|---|
| Chispa | Humano (fuente de la vitrina) | Disparo básico de estática desde la mano | Dedos con chispas azules |
| Celda de batería | Humano | +energía máxima (se encuentran varias) | Barra del HUD más larga |
| Brazo de obra | Humano (robot de construcción) | Golpe que rompe paredes de ladrillo y cajas | Antebrazo derecho amarillo con taladro |
| Hélices de reparto | Humano (dron de mensajería) | Doble salto, solo girando | Dos rotores en la espalda |
| Botas de carga | Humano (almacén logístico) | Pegarse y caminar por superficies metálicas marcadas | Botas negras con franjas naranja |
| Granizo | Humano (estación meteorológica antigranizo) | Cohetes que abren compuertas selladas | Tubo lanzador en el hombro |
| Refrigerante | Humano (centro de datos) | Resiste zonas de calor extremo | Mangueras azules y placas de disipador en torso |
| Lastre | Humano (equipo minero submarino) | Movimiento normal bajo el agua | Juntas selladas con resina ámbar |
| Gravedad [nombre provisional] | Alienígena (estabilizadores de la guardia de élite) | Caminar normal donde la gravedad está alterada | Núcleo violeta en el pecho |
| Lanza | Alienígena | Rayo cargado que atraviesa enemigos | Brazo izquierdo orgánico que brilla al cargar |
| Ancla | Alienígena | Gancho de energía que se engancha a nodos alienígenas | Cordón verde que sale de la muñeca |
| Fase | Alienígena | Atravesar barreras de energía de los invasores | El sprite parpadea con contorno verde |
| Corona de enlace | Alienígena (final) | Permite poseer máquinas alienígenas por la red | Antena orgánica en la cabeza |

Las mecánicas son las habituales del género (doble salto, rayo cargado, gancho, resistencias);
los nombres, el aspecto y la historia de cada pieza son propios.

## Mundo y zonas [propuesta para Edwin, Dec 16]

![Mapa del mundo](img/mapa_mundo.png)

Los invasores llegan al planeta, mandan hordas a destruir la superficie y su nave nodriza se
asienta en el centro del planeta. SERA baja desde la superficie hasta la nave. El orden de las
zonas es el de Edwin:

| # | Zona | Pantallas | Qué se gana | Cómo se pasa a la siguiente |
|---|---|---|---|---|
| 1 | Centro comercial (inicio en la estación de recarga de la tienda) | 50 (construido: 25 salas; el plan era 32) | Chispa, Barrida | El jefe abre el estacionamiento |
| 2 | Ciudad destruida | 53 | Overclock, Doble salto, Desacople, Celda | La cabeza dron alcanza el panel del portón militar |
| 3 | Base militar destruida (lluvia y humo) | 55 | Granizo, Adherentes, Guardia I | Los cohetes del Granizo rompen el muro sellado |
| 4 | Selva | 50 | Esfera, Cable de datos, Salto sierra | La Esfera entra al sumidero entre las raíces |
| 5 | Cuevas | 49 | Lanza, Guardia II | Bajar al agua (sin traje SERA va lenta) |
| 6 | Cuevas inundadas | 50 | Lastre, Celda | Con Lastre se cruza la corriente del fondo |
| 7 | Cavernas de magma | 53 | Refrigerante, Ancla | Con Refrigerante el lago de magma deja de dañar |
| 8 | Núcleo abisal | 68 | Gravedad, Fase, Celda | Fase atraviesa la membrana de la nave |
| 9 | Nave nodriza (final) | 32 | Corona de enlace | — |

Total: **442 pantallas** en el plan del mapa (`tools/mundo/mapa_mundo.py`); con el centro comercial ya construido
(50 en vez de 32) son unas 460. Una pantalla = 320×224, 20×14 metatiles de 16×16.

**Atajos de vuelta** (se abren desde abajo): desagüe de las cuevas inundadas a la ciudad (Lastre),
montacargas de servicio del magma al centro comercial (Cable de datos), pozo del ascensor
militar del núcleo a la base (Ancla).

**Recorrido principal aprobado** (Edwin, 16 dic): el orden de las 9 zonas queda como camino
principal. Sobre él van caminos alternativos y secretos, y **cada paso bloqueado se abre solo
con una mejora** [propuesta de cuáles]:

- **Caminos alternativos** (otra ruta entre zonas): ducto del cine, centro comercial → ciudad
  (Barrida); bajada a las cuevas inundadas, desde la ciudad (Lastre); silo de misiles, base → cuevas
  (Salto sierra corta la reja); río bajo las raíces, selva → cuevas (Lanza); grieta profunda,
  cuevas → núcleo (Ancla); río de lava, magma → núcleo (Refrigerante).
- **Secretos** (salas escondidas con Celdas, guardia o atajos): bodega tras una pared falsa
  (Chispa), azotea (Adherentes), búnker bajo la pista (Granizo), nido en la copa del árbol
  (Cable de datos), gruta sin aire (Esfera), cámara del eco (Fase), bodega de la nave (Overclock).

**Vueltas con la cabeza dron** (piden más alcance de vuelo, es decir más Guardia en el cuerpo):
sala de seguridad con cámaras que revela el mapa (Guardia I), subestación que enciende el
desagüe (Guardia II), armería con una Celda (Guardia II), torre de radio que da viaje rápido
(Guardia I).

Los nombres de las mejoras siguen siendo provisionales; la forma de cada sala en el mapa es
un esquema y se dibuja al construirla.

## Diseño de salas

Edwin (17 dic) quiere salas de metroidvania bien diseñadas, pensadas como funcionan las áreas en Super Metroid y en
Castlevania: Symphony of the Night (ideas de diseño, nunca salas, tamaños ni formas copiadas). La guía está en
[DISENO_SALAS.md](DISENO_SALAS.md): principios, tipos y tamaños de sala, el bloqueo que abre cada mejora y ejemplos
para el centro comercial. Antes de construir las salas de una zona se lleva a Edwin su diagrama de conexiones.

Diagramas por zona: [centro comercial](zonas/centro_comercial.md) [propuesta].

## Mejoras por zona [Edwin, 17 dic: cada mejora tiene su área objetivo; el detalle es propuesta]

Cada mejora se gana en una zona y está pensada para un área objetivo: el lugar donde se usa por primera vez a fondo.
Luego abre vueltas a zonas anteriores, donde hay secretos, Celdas y fragmentos de código.

| Mejora | Se gana en | Área objetivo | Vueltas que abre |
|---|---|---|---|
| Chispa | 1 Centro comercial | Tiendas del centro comercial | Bodega tras la pared falsa (1) |
| Barrida | 1 Centro comercial | Ducto del cine | Camino alternativo del cine a la ciudad (1→2) |
| Overclock | 2 Ciudad | Autopista colapsada | Bodega de la nave (9), puertas de vidrio de la ciudad (2) |
| Doble salto | 2 Ciudad | Puentes caídos y azoteas de la ciudad | Copas altas del centro comercial (1), selva entera (4) |
| Desacople (cabeza dron) | 2 Ciudad | Portón militar | Torre de radio (viaje rápido) y sala de cámaras (2, 3) con más Guardia |
| Granizo | 3 Base militar | Muro sellado de los túneles | Búnker bajo la pista (3), compuertas selladas en todo el mapa |
| Adherentes (rebote) | 3 Base militar | Pozos de la base | Azotea de la ciudad (2) |
| Guardia I | 3 Base militar | Sala de seguridad | Sala de cámaras que revela el mapa (1, 2) |
| Cable de datos | 4 Selva | Torre de la estación forestal | Nido en la copa (4), montacargas del magma al centro comercial (7→1) |
| Salto sierra | 4 Selva | Lianas y capullos de espora | Silo de misiles de la base a las cuevas (3→5) |
| Esfera | 4 Selva | Sumidero de raíces | Gruta sin aire (5), rendijas de toda la superficie (1, 2, 3) |
| Lanza | 5 Cuevas | Exploradores blindados de la grieta | Río bajo las raíces de la selva (4→5) |
| Guardia II | 5 Cuevas | Subestación de las cuevas | Desagüe y armería con Celda (2, 6) |
| Lastre | 6 Cuevas inundadas | Corriente del fondo | Bajada de la ciudad a las cuevas inundadas (2→6), desagüe a la ciudad (6→2) |
| Refrigerante | 7 Cavernas de magma | Lago de magma | Río de lava al núcleo (7→8) |
| Ancla | 7 Cavernas de magma | Nodos de las unidades mineras | Grieta profunda (5→8), pozo del ascensor militar (8→3) |
| Gravedad | 8 Núcleo abisal | Salas de gravedad alterada del núcleo | Fondo de las cuevas inundadas (6) y zonas de gravedad de la nave (9) |
| Fase | 8 Núcleo abisal | Membrana de la nave | Cámara del eco (5) |
| Corona de enlace | 9 Nave nodriza | Máquinas alienígenas de la nave | Ninguna: es la última |

**Fragmentos de código (los dos finales, Edwin 17 dic).** 12 fragmentos repartidos por las 9 zonas [propuesta: uno
por zona y tres más en las vueltas más difíciles]. Casi todos piden una mejora de una zona posterior. Con los 12, final
bueno (SERA levanta el campo de fuerza, aguanta la explosión y sale a la superficie); si falta alguno, final malo
(sacrificio) con el conteo de lo que faltó. Ver [HISTORIA.md](HISTORIA.md).

## Tamaño de los niveles [propuesta]

- **Mapa en ROM:** cada pantalla son 20×14 metatiles = 280 bytes, más ~64 bytes de objetos
  (puertas, enemigos, mejoras). 442 pantallas ≈ **148 KB**. El mapa no es el límite.
- **Regla de estilo (Edwin, 25 dic 2026):** arte prerenderizado, muchas capas de scroll y fondos móviles. Las salas nuevas
  salen del mismo trazador y de las piezas ya aprobadas (`tools/realista/`, `tools/nivel1/adornos.py`), no de un estilo
  nuevo. Cómo se logran las capas con dos planos: [TECNICA_MUNDOS.md](TECNICA_MUNDOS.md), sección 15.
- **Proporciones (Edwin, 25 dic 2026):** todo se mide contra SERA, 56 px = 1,75 m (32 px por metro).
- **Humo (Edwin, 25 dic 2026):** el humo de afuera va entrando y se mueve solo; unas zonas tienen más que otras. Se hace
  con Shadow/Highlight: TECNICA_MUNDOS.md, sección 17.
- **Arte por zona (estilo realista):** cada sala trae su propio juego de tiles precalculado (plano A ≤ 640
  tiles = 20 KB) y su fondo (plano B ≤ 640 tiles = 20 KB), más tiles animados y escenas. Con varias salas
  distintas por zona, ≈ 0,5 a 1 MB por zona sin comprimir, ≈ 5 a 9 MB para las 9.
- **Total estimado:** 8 a 12 MB con música, sprites de enemigos, escenas precalculadas y tiles animados grandes.
  Cabe en el cartucho de **16 MB con el mapeador SSF2** (ver Cartucho y mapeador).
- **Una sala** puede medir hasta 16 pantallas de ancho o de alto (el plano de 64×32 tiles se
  redibuja por columnas y filas al avanzar la cámara).

## Cartucho y mapeador [decidido por Edwin, 16 dic]

- Hasta **16 MB** con el mapeador **SSF2** (el de Super Street Fighter II, que leen los emuladores y las flash
  carts): la ROM se ve en 8 ventanas de 512 KB; las ventanas 1 a 7 ($080000–$3FFFFF) se eligen escribiendo el
  número de banco en $A130F3, $A130F5 … $A130FF. La ventana 0 (código, tablas y lo que se usa siempre) no cambia.
- **Reparto** (`tools/ld/md.ld`, desde el 25 dic):

  | En el cartucho | Se lee en | Qué lleva |
  |---|---|---|
  | 0 a 3,5 MB | $000000–$37FFFF, siempre a la vista | Código, tablas, SERA, enemigos, sonido, HUD, intro y las salas de hoy |
  | 4 a 16 MB: 24 páginas de 512 KB, de la 8 a la 31 | $380000–$3FFFFF (ventana 7), una a la vez | Salas largas: kit, mapa, colisión, fondo e hitos |

- Al abrir una sala larga se pone su página (`cartucho_pagina`, `inc/cartucho.h`) y queda puesta mientras dure la sala;
  sus datos se leen como cualquier otro, también por DMA. Una sala no puede repartir sus datos en dos páginas. El kit y
  los mapas van comprimidos (LZ4W) y se descomprimen con la pantalla en negro de la puerta.
- El sonido va siempre en la parte fija: el Z80 no sabe qué página está puesta.
- La cabecera es la normal, `SEGA MEGA DRIVE`. Con `SEGA SSF` (el mapeador ampliado de EverDrive) $A130F1 deja de
  encender la SRAM: en Genesis Plus GX cambiaba de sitio el código y el juego se colgaba.
- La SRAM está en $200000 y tapa la ROM mientras está encendida: en una consola, los 2 MB de arriba. Solo se toca con
  `sram_leer` y `sram_escribir` (`src/cartucho.c`), que paran las interrupciones y el Z80 mientras tanto.
- `tests/cartucho.py` lo comprueba con una ROM de 16 MB y los datos en la página 31. **Falta probarlo en una consola.**

## Estilo realista precalculado [aprobado el 16 dic; las 9 zonas y la sala de recarga hechas]

![Muestra del estilo realista](img/estilo_realista.png)

Edwin rechazó los fondos de la primera propuesta por infantiles y pidió un juego "realista" a nivel SNES o mejor.
El arte de salas y fondos se hace en el PC con `tools/realista/` y se convierte a la Genesis:
- **Render:** trazador de rayos en numpy (cajas y cilindros, materiales con relieve, luces con sombra, reflejo
  del piso, niebla) para lo construido (centro comercial, ciudad, base, nave), y relieve 2,5D (alturas sombreadas,
  roca fracturada por caras) para lo natural (selva, cuevas, magma).
- **Conversión:** dos paletas de 15 colores por sala con un núcleo de 6 tonos en común (los dos planos las
  comparten; cada tile elige la suya mirando a sus vecinos), trama ordenada 4×4, y tiles agrupados hasta caber en
  el presupuesto (cada grupo se dibuja de nuevo con el promedio de sus tiles). PAL2 queda para SERA y PAL3 para
  objetos y HUD.
- **Trucos de cielo y agua:** los cielos se repiten cada 128 px para gastar pocos tiles; los degradados largos se
  harán con cambios de color por línea (H-int) en vez de tiles.
- Muestras: `docs/img/realista_<zona>.gif` para recarga, comercial, ciudad, militar, selva, cuevas, inundadas,
  magma, nucleo y nave (paralaje y animaciones). Efectos por zona en NOTAS (16 dic, "Las 9 zonas").

## Fondos por zona [primera propuesta, rechazada por Edwin: se rehacen con el estilo realista]

![Fondos de las 9 zonas](img/fondos_zonas.png)

Animaciones: `docs/img/fondo_1.gif` … `fondo_9.gif` (cámara avanzando, SERA caminando).

Cada fondo usa todas las capas:
- **Plano B por bandas:** la tabla de scroll por línea mueve cada franja horizontal a su
  propia velocidad (cielo, nubes lejanas, nubes cercanas, humo, ciudad, montes) y algunas
  franjas además derivan solas (nubes y humo que avanzan con el viento).
- **Plano A:** la sala y su primer plano, con prioridad alta para lo que pasa delante de SERA.
- **Sprites:** SERA, enemigos, chispas y gotas grandes.
- **Tiles animados por DMA:** fuego, lluvia, cascadas, lava, hojas.
- **Ciclos de color:** letreros, lava, luces de la nave, relámpagos (flash de paleta).
- **Interrupción por línea (H-int):** línea del agua con cambio de paleta y ondas.

| Zona | Capas del plano B | Efectos |
|---|---|---|
| Centro comercial | techo, luces, tiendas del fondo, pasillo | letrero que parpadea |
| Ciudad destruida | 6 bandas: cielo rojo, 3 capas de nubes, edificios, escombros | incendios en 3 capas, nubes que derivan |
| Base militar | 6 bandas: nubes de tormenta en 4 capas, hangares, alambrado | lluvia animada en el plano A, humo que deriva, relámpago |
| Selva | 5 bandas: cielo, copas, troncos, raíces | hojas, flores con ciclo de color |
| Cuevas | 3 bandas de roca | cristales con brillo |
| Cuevas inundadas | roca + agua | línea del agua con paleta propia y ondas |
| Cavernas de magma | roca + lago de lava | lava animada, ondas de calor |
| Núcleo abisal | tejido orgánico | venas que laten (ciclo) |
| Nave nodriza | paneles y luces | luces en ciclo |

Presupuesto medido de los ejemplos (tiles únicos tras quitar repetidos y fusionar parecidos):
todos caben en ≤ 480 tiles del plano B y ≤ 640 del plano A.

**Paletas con fondos completos:** el HUD pasa de PAL1 a PAL3 para que el plano B tenga sus 16
colores propios en cada zona (PAL0 sala, PAL1 fondo, PAL2 SERA, PAL3 objetos y HUD).

## Agua y magma [propuesta]

- **Agua sin Lastre:** SERA camina y salta más lento y pesado, cae despacio y el salto alcanza
  menos altura. Con Lastre se mueve normal.
- **Magma sin Refrigerante:** movimiento lento como en el agua y daño constante; con
  Refrigerante se mueve más rápido que en el agua y no se daña.
- **Cómo se ve:** a la altura de la superficie una interrupción por línea cambia las paletas
  de la sala y del fondo a versiones teñidas (SERA conserva sus colores) y la tabla de scroll
  ondula las líneas bajo la superficie.

## Enemigos [propuesta, primeros ejemplos]

- **Rastreadores:** drones alienígenas pequeños que patrullan en línea.
- **Asistentes infectados:** robots domésticos tomados por la red alienígena (atacan con
  aspiradoras, brazos de cocina...).
- **Esporas de hielo/fuego** según la zona.
- **Jefe de la zona 1 (aprobado por Edwin como imagen fija, 17 dic):** el androide maniquí poseído gigante, con
  visor de casco y ranura roja, sobre el atrio destruido (los dos planos redibujados por Edwin). Va en la sala 10,
  la vitrina principal. Imagen: `docs/img/jefe_centro.png`; detalle en [jefes/estrella.md](jefes/estrella.md)
  (el archivo conserva el nombre de la primera propuesta, "La Estrella del Escaparate"; falta el nombre final).
- **Jefe de la zona 2 (idea de Edwin, 17 dic):** Leviatán Vial (o Coloso de Asfalto), el convoy militar, grúas y
  autos fusionados por el pulso alienígena, aferrado al borde de una autopista elevada rota. Cuerpo como fondo
  prerrenderizado por tiles; solo se animan puntos débiles y extremidades. Tres fases: artillería (Barrida y Chispa),
  sobrecarga con piso eléctrico (Doble salto y Overclock), blindaje cerrado (Desacople por los ductos del hombro).
  Pide ganar el Desacople antes del jefe. Detalle en [jefes/leviatan.md](jefes/leviatan.md).
- **Jefe de la zona 3 (idea de Edwin, 17 dic):** Silo-Hidra (o Centinela Búnker), torso colosal incrustado en el muro
  de un silo de misiles abierto a la tormenta, con una cúpula de radar como ojo rojo y tres cabezas-torreta con cuellos
  de manguera hidráulica. Tres fases: torretas (Adherentes para subir y Granizo), núcleo con láser y onda de choque
  (Guardia I: propuesta de anclarse agachada, porque la Guardia es pasiva), piso en llamas (Doble salto, rebote y
  Desacople para soltar los seguros y dejarle caer las compuertas). Va al final de la base, cuando ya se tienen las
  tres mejoras de la zona. Detalle en [jefes/silo_hidra.md](jefes/silo_hidra.md).
- **Jefe de la zona 4 (idea de Edwin, 17 dic):** El Devorador de Esporas (o Behemoth Fúngico), reemplaza al
  Sembrador. Bestia reptil-fúngica de cuatro patas con musgo bioluminiscente, placas óseas, sacos de esporas y
  mandíbulas triples, en un claro hundido junto a la grieta. Su vapor de esporas es lo que mutó la selva (Edwin).
  Tres fases: medio enterrado (espinas como plataformas, Doble salto, rebote y Granizo a la garganta), se levanta a
  dos pantallas de alto (ácido y esporas, Salto sierra a lianas y bulbos), embestida (Barrida; la Guardia I va
  siempre puesta y aguanta las ondas). Da la Esfera como cápsula orgánica. Detalle en [jefes/devorador.md](jefes/devorador.md).
- **Jefe de la zona 5 (idea de Edwin, 17 dic):** La Matriarca Basalto (o Gorgona Cristalina), insectoide de obsidiana
  incrustada en la bóveda de una cámara de dos pisos, con ojos ámbar, pinzas excavadoras y abdomen de magma y cuarzo.
  Tres fases: desde el techo (rebote, Doble salto y Lanza a los cristales), derrumbe y túneles (Esfera; Guardia II
  siempre puesta contra el rugido), furia magmática (Salto sierra, Lanza y Granizo al corazón) y huida a las Cuevas
  inundadas. Pide la Lanza y la Guardia II antes de la cámara. [propuesta] Da una Celda y un fragmento de código.
  Detalle en [jefes/matriarca.md](jefes/matriarca.md).

## Sprite de SERA y sus mejoras (regla de Edwin, 17 dic)

- **SERA no se rehace.** Se mantiene el sprite actual: maniquí articulado 3D con carcasa crema, uniones negras,
  visor y núcleo cian y contorno gris (`res/sprite/sera.png`, hecho con `tools/art/sera3d.py`). Edwin rechazó la
  hoja de etapas con el androide nuevo (`docs/img/sera_etapas.png`).
- **Las mejoras se dibujan sobre ese mismo sprite:** hombreras más grandes, arma más grande, cuchillas en el salto
  giratorio, y así con cada pieza nueva.
- **Con cada nivel se ensucia un poco:** algo de polvo y abolladuras, sin perder el sprite ni su contorno.
- Cada variante se muestra primero como imagen fija sobre el sprite actual, antes de animarla.

## Jefes (regla de Edwin, 17 dic)

- **Todos los jefes son enormes y fluidos:** ocupan buena parte de la pantalla y se mueven a 60 cuadros por
  segundo. Cuerpo grande en el plano B (se mueve con scroll y se inclina con scroll por línea), partes articuladas
  como sprites precalculados en muchos ángulos, efectos con paleta.
- **Se arman antes de pelear:** una escena corta muestra cómo el invasor posee lo que hay en la sala y arma al jefe.
- **Primero una imagen fija (regla de Edwin, 17 dic):** todo enemigo, de cualquier tipo y jefes incluidos, se
  muestra primero como imagen fija con el detalle y el sombreado finales, tal como quedará en la Genesis. Solo se
  anima cuando Edwin aprueba el aspecto.
- **Pierden partes al recibir disparos:** cada parte rota se suelta y cae, y el jefe cambia sus ataques, hasta que
  queda expuesto el núcleo.
- **Armado coherente (regla de Edwin, 17 dic):** ninguna pieza se ve despegada en ningún cuadro. Dientes pegados a
  la boca, patas unidas al cuerpo, cuellos unidos al torso y a la cabeza, sin huecos ni costuras entre el cuerpo en
  el plano y las piezas en sprite. Al armar y al animar cada jefe y enemigo se revisa así:
  - Cada pieza en sprite se monta sobre un punto de anclaje del cuerpo, con un traslape de al menos 4 px que el
    render ya trae (la pieza nace dentro del cuerpo, no al borde).
  - Las uniones se comprueban en todos los cuadros de la animación con una hoja de contacto antes de enviarla.
  - Piezas alineadas a la rejilla de 8 px siempre que se pueda, para repetir tiles y que la Genesis las mueva fácil.
  - Presupuesto de sprites por línea (20 sprites, 320 px) y total (80) contado por cuadro, con margen para SERA,
    disparos y efectos; si una fila se pasa, esa pieza va al plano.
  - Tiles por cuadro que entran por DMA contados contra el tiempo de VBlank.

## Plan técnico

**Pantalla:** 320×224 (H40), 60 Hz NTSC (y PAL 50 Hz con lógica a paso fijo).

**Planos:** A = sala (primer plano y colisión), B = fondo con parallax por línea (tabla de
H-scroll por línea). WINDOW para el HUD.

**Paletas (4 × 16):**

| Paleta | Uso |
|---|---|
| PAL0 | Sala (plano A) |
| PAL1 | Fondo (plano B), 16 colores propios por zona |
| PAL2 | SERA: colores fijos de cada pieza (plata y gris del cuerpo, cian del pecho, amarillo/naranja humano, violeta/verde alienígena) |
| PAL3 | Enemigos, disparos y HUD |

Regla: los colores de las piezas de SERA y de los objetos son siempre los mismos en cualquier
sala (no dependen de la paleta de la sala).

**VRAM (64 KB) — presupuesto inicial:**

| Bloque | Tamaño |
|---|---|
| Tiles de la sala (plano A) | 20 KB (640 tiles) |
| Tiles del fondo (plano B) | 20 KB (640 tiles) + tiles animados |
| Sprites (SERA + enemigos + disparos) | 12 KB (≈384 tiles, el motor de sprites de SGDK) |
| Mapas de los planos A, B y WINDOW | 3 × 4 KB (64×32) |
| Tabla de sprites + H-scroll | ≈2 KB |
| Fuente / HUD | 3 KB |
| Libre | casi nada: las escenas precalculadas usan el espacio de la sala mientras corren |

**Escenas precalculadas (numpy, fuera de la consola):** la herramienta en `tools/` gira, escala
o deforma una imagen en el PC, la cuantiza a 16 colores de la Genesis, la corta en tiles 8×8,
quita repetidos y guarda cada cuadro como datos listos para DMA. La Genesis solo copia
≤ 7 KB por cuadro durante el borrado vertical. Usos previstos: entrada a la Colmena (nave
girando), viajes por el cable, el logo del título, suelos en perspectiva con desplazamiento por
línea.
Ya hay una prueba funcionando: el emblema de SERA girando en el título (`tools/precalc/emblema.py`,
ver docs/NOTAS.md).

**Cuerpo de SERA:** cuadros de 48×56 (origen en los pies) que salen de un esqueleto propio en
Python (`tools/art/sera.py`): cada pose es una lista de ángulos de hombro, codo, cadera y
rodilla, y el script dibuja cada hueso como una cápsula sombreada. Así se agregan o corrigen
animaciones sin dibujar a mano y todo el arte es nuestro (nada de cuadros de otros juegos).

Animaciones que ya están en el juego: quieto (respira), caminar y correr (8 cuadros cada una; avanzan
con la distancia recorrida para que los pies no patinen; SERA camina y, tras medio segundo en la
misma dirección, echa a correr), derrape al dar la vuelta, subir, caer y aterrizar, agacharse,
apuntar al frente, en diagonal arriba, arriba y en diagonal abajo (quieto, en el aire y
corriendo) y agachado apuntando. En la hoja también están la pared y la embestida, todavía sin
mecánica. La Chispa sale de la boca del cañón: el script exporta ese punto por cada cuadro
(`inc/core/sera_anim.h`). En la sala de prueba, el botón A alterna las paletas A y B.

**Plan por piezas (metasprite):** el cuerpo base es un sprite y cada mejora es una pieza aparte
(casco, hombreras, botas, cañón del brazo) que se dibuja encima. El esqueleto exporta, cuadro a
cuadro, el ancla de cada pieza (cabeza, hombro, mano, pie), así una mejora nueva solo necesita su
propio dibujo pequeño y se coloca sola en todas las poses. Con la Genesis: 48×56 son 2 a 4 sprites
de hardware por línea para el cuerpo, más 1 o 2 por pieza; hay que vigilar el límite de 20 por
línea cuando haya enemigos.

**Guardado:** SRAM, 3 ranuras.

**Sonido:** XGM2. Música original (por definir quién compone).

## Preguntas abiertas para Edwin

- ~~¿Tienda de moda o de asistentes del hogar?~~ Resuelta: maniquí robótico articulado (ver Premisa).
- ~~Aspecto del cuerpo~~ Resuelta con los dibujos de Edwin (ver Premisa).
- ~~Nombre~~ Resuelta: el juego se llama SERA - Manikin. ¿El cuerpo tiene nombre de modelo?
- ~~¿Textos del juego en español, en inglés o en ambos?~~ Resuelta: en ambos, se elige en Opciones (Edwin, 17 dic).
- ~~¿Cartucho estándar o mapeador grande?~~ Resuelta: hasta 16 MB con SSF2 (ver Cartucho y mapeador).
- ~~¿Aprobado el mapa del mundo?~~ Sí (16 dic), con caminos alternativos y secretos.
- ~~¿Aprobado el estilo realista?~~ Sí (16 dic, 22:40).

## Pasada de color planeada (Edwin, 17 dic)

Al final, cuando se vea el juego en emulador y en consola, si los fondos prerrenderizados se ven demasiado grises se
les hace una pasada de color con tonos más vivos, del tipo Contra: Hard Corps o Doom Troopers. Para que sea barato:
- Cada fondo guarda sus paletas por separado (PAL0 y PAL3 de cada zona y de cada jefe), y los índices de color de los
  tiles no cambian al cambiar la paleta: se puede reteñir una paleta sin volver a convertir.
- Los conversores (`tools/realista/`, `tools/jefes/*_fija.py`) son repetibles: aceptan un tinte o una paleta objetivo
  (variables de entorno como TINTE, VALOR, SAT) para rehacer la reducción de color con otra paleta si hace falta.
