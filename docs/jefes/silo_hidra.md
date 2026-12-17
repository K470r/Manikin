# Silo-Hidra (o Centinela Búnker), jefe de la zona 3: Base militar destruida

Idea de Edwin (17 dic, con imagen de referencia). Estado: anotado; falta la imagen fija en la Genesis (regla de
Edwin: ningún jefe se anima antes de que apruebe la imagen fija).

## Quién es

Cuando los invasores infectaron el complejo subterráneo de lanzamiento, fusionaron el silo con las baterías
antiaéreas, las antenas de radar y el blindaje de los búnkeres. Lo que salió es un torso colosal incrustado en el
hormigón del muro trasero: una pared armada viva.

- **Cabeza:** la cúpula de radar giratoria, rota y oxidada, con un ojo único rojo que brilla.
- **Tres cabezas-torreta** con cuellos de manguera hidráulica blindada (segmentos de metal con juntas rojas
  encendidas) y lanzamisiles pesados en la boca.
- **Torso:** placas de búnker con óxido, mangueras y cables rojos; abajo se hunde en el agua de la sala inundada.
- **Arena:** silo de misiles abierto al cielo de tormenta; relámpagos, lluvia, cascadas que caen por las grietas del
  hormigón, pasarelas de rejilla con barandas y compuertas metálicas en el piso que se abren y se cierran.

## Cómo se arma en la Genesis

Igual que los otros jefes gigantes: el torso y el muro son fondo de tiles (plano A), el cielo con la tormenta va en el
plano B (relámpago = cambio de paleta de un cuadro). Solo se animan como sprites las tres torretas (cabeza y los
segmentos del cuello, que siguen una curva), el ojo y las compuertas del piso. El núcleo del reactor de la fase 2 es
un juego de tiles que se cambia al abrirse el blindaje.

## Fases

1. **Bombardeo coordinado.** Las tres torretas disparan andanadas de misiles teledirigidos y ráfagas de metralla.
   SERA sube rebotando entre los muros laterales del silo (Adherentes) hasta la altura de las torretas y las rompe con
   el Granizo (cohetes).
2. **Pulso electromagnético y rayos.** Sin torretas, abre la compuerta central del blindaje: queda a la vista el núcleo
   del reactor, que dispara un láser que barre toda la sala y suelta una onda de choque.
3. **Colapso del silo.** Sobrecarga el sistema hidráulico e inunda el piso de combustible en llamas. SERA combina
   Doble salto y rebote para mantenerse en las paredes y pasarelas, y suelta la cabeza (Desacople) para desactivar los
   seguros de arriba del búnker: las compuertas blindadas le caen encima.

## Revisión contra el diseño (17 dic)

- **Mejoras que pide y dónde se ganan.** Adherentes, Granizo y Guardia I se ganan en la base; Doble salto y
  Desacople en la ciudad. Todas se tienen si la pelea va al final de la base, después de la sala de seguridad (Guardia
  I), los pozos (Adherentes) y el búnker del Granizo. Propuesta: el silo es la última sala antes de la sala de radares;
  al vencerlo, SERA llega al radar, reactiva el sismógrafo (descubre dónde perforó la nave) y luego los cohetes del
  Granizo rompen el muro sellado de los túneles a la selva, como dice la historia.
- **Guardia I no se "activa".** Hoy es blindaje pasivo del cuerpo (sobre todo cuando la cabeza está fuera). Propuesta
  para la fase 2, sin botón nuevo: con Guardia I, SERA agachada (abajo) se ancla al piso; la onda de choque no la
  empuja y le quita poco, y desde ahí dispara al núcleo en diagonal hacia arriba. Sin anclarse, la onda la lanza contra
  la pared. El láser que barre la sala se esquiva saltando por encima en el salto giratorio. [propuesta, a confirmar
  por Edwin]
- **Fase 3 y el alcance del dron.** Los seguros de arriba quedan justo más allá del alcance corto de la cabeza; con el
  alcance extra que da Guardia I sí llegan. Así la fase usa las tres mejoras de la zona y no hay forma de saltársela.
- **Silo y camino alternativo.** El mapa ya tiene el "silo de misiles, base → cuevas (Salto sierra corta la reja)".
  Encaja: después del jefe, el fondo del silo queda inundado y con una reja que se corta con el Salto sierra (se gana
  en la selva), así el jugador vuelve más tarde por ese atajo.

## Imagen fija realista (17 dic)

- Escena 3D: `tools/jefes/blender_silo_real.py /tmp/silo_r 64 2` (capas cuerpo, torretas y solo_jefe).
- Conversión: `tools/jefes/silo_fija.py /tmp/silo_r salida.png`.
- Plano B: el plano B aprobado de la base militar (cuadro 0, fila 32, columna 130) con nubes, hangares y humo, un poco más oscuro, con la sombra suave del jefe. PAL0 entera para la base.
- Plano A: el silo en PAL3 (grises, amarillo de franjas, naranja de lámparas) y el torso con la cúpula de radar en PAL1, con contorno oscuro de 1 px y luz de borde fría arriba a la izquierda (relámpago) y cálida a la derecha.
- El render sale tibio por el óxido: el conversor devuelve el blindaje a gris frío y deja solo las luces rojas, el ojo y las franjas con color.
- Tiles: plano B 300, plano A 573, torretas 121 (sprites), SERA 72, lluvia 48 = 1114 de 1147.
- Imagen: `docs/img/jefe_silo_realista.png` y `_detalle.png`.
- Al animar: las torretas son sprites (sus cuellos y cabezas cargan tiles por cuadro con DMA); el torso y la cúpula quedan quietos en el plano A.

## Imagen fija nueva: máquina alienígena (17 dic, v3)

Edwin rechazó la v2 ("parece el robot de las películas viejas"). La v3 sigue de cerca su referencia en silueta y proporciones, sin copiarla:

- Torso en V con placas por capas, hombreras grandes, núcleo mecánico oscuro, mangueras y pistones hacia el muro; columna de anillos hacia abajo.
- Cabeza: cara cilíndrica con un ojo rojo grande, orejas-cánister con antenas, barba de cables y una cúpula de radar alta y rota (placas blancas viejas con agujeros, rejilla por dentro, costillas) con plato de radar al costado.
- Tres cuellos de serpiente blindados: manguitos de placa con bridas oscuras y una junta roja encendida entre cada uno, franjas rojas a los lados y cables a lo largo.
- Tres cabezas lanzamisiles tipo cocodrilo: cráneo y hocico de placa, mandíbula abierta con dientes de metal y garganta roja, ojo rojo, tres tubos encima con aros y punta roja.
- Escena 3D: `tools/jefes/blender_silo_alien.py /tmp/silo_a 48 2`. Conversión: `tools/jefes/silo_fija.py /tmp/silo_a salida.png`.
- Tiles: plano B 240, plano A 612, torretas 157 (sprites), SERA 72, lluvia 48 = 1129 de 1147.
- Imagen: `docs/img/jefe_silo_alien.png`, `_detalle.png` y `jefe_silo_alien_vs_referencia.png` (al lado de la referencia).
- Límite: SERA mide 72 px, así que el jefe no puede ser tan enorme en proporción como en la referencia; llena casi toda la pantalla.

## Imagen fija con los dibujos de Edwin (APROBADA por Edwin el 17 dic a las 14:18, sin aclarar el torso)
- Edwin mandó cuatro imágenes (en art/edwin/): el interior del silo inundado (silo_interior.png, plano A), el torso
  aislado (silo_torso.png), la composición final con los tres cuellos (silo_composicion.png) y la hoja de piezas
  (silo_piezas.png: tres estados de cabeza, segmentos de cuello, misiles, orbe, láser y cuatro cuadros de explosión).
- El jefe se saca de su composición restándole el fondo (`tools/jefes/silo_aislar.py`, sale
  art/edwin/silo_jefe_aislado.png) y se arma con `tools/jefes/jefe_planos.py silo`, con la cámara un poco más cerca
  (recorte 110,110 a 1130,824 de sus dos imágenes).
- Plano A (prioridad baja): el silo, con paletas a mano (concreto y óxido; tormenta, agua y cascadas).
  Plano B (prioridad alta): el torso, una sola pieza; la baranda de adelante queda delante de su base.
  Sprites: los tres cuellos con sus cabezas, anclados 4 píxeles dentro del hombro, y aparte los disparos de su
  composición (tres misiles, el láser y los orbes), sueltos.
- Medido: plano A 525 tiles, plano B 204, cuellos y disparos 233, SERA 72 = 1034 de 1147. 26 sprites de 32x32;
  máximo 12 por línea con SERA y 272 píxeles de sprite por línea (la Genesis dibuja hasta 320).
- Los tres cuellos caben enteros como sprites; no hace falta bajar ninguno al plano B. Al animar, los segmentos
  de la hoja de piezas se solapan en cada unión para que nunca se abra un hueco.
- Imágenes: docs/img/jefe_silo_edwin.png, _planos, _armado, _detalle y _vs_referencia.
