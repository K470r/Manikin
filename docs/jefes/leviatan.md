# Jefe de la ciudad destruida: Leviatán Vial (o Coloso de Asfalto) [idea de Edwin, 17 dic]

Idea y fases de Edwin (17 dic), con su imagen de referencia. Nombre: Edwin dio los dos; queda "Leviatán Vial"
hasta que elija.

## Quién es

Un monstruo mecánico gigantesco: el pulso alienígena fusionó el convoy militar destruido, grúas de construcción y
vehículos civiles sobre una autopista colapsada.
- Torso de grúa de carga pesada, blindaje de tanques soldados entre sí.
- Faros de autos que brillan como muchos ojos; cables de alta tensión que laten con la energía alienígena (rojo, como
  la posesión del centro comercial).
- Arena: un tramo roto de autopista elevada. El jefe sube desde el abismo frente a la carretera y se aferra al borde
  del asfalto con garras hechas de vigas de acero.

Encaja con la historia: es el convoy cuya caja negra SERA busca en el punto de evacuación (HISTORIA.md, nivel 2). Al
vencerlo, la caja negra queda en los restos y manda a SERA a la base militar [propuesta].

## Cómo se arma en la Genesis (de Edwin)

El cuerpo principal es fondo prerrenderizado gigante, por bloques de tiles con scroll (plano B), así es parte del
escenario. Solo se animan sus puntos débiles y las extremidades que se mueven (garras, grúas, torretas), como
sprites o tiles que cambian.

## Fases (de Edwin, con las mejoras de la ciudad)

1. **Artillería pesada.** Dispara ráfagas desde torretas incrustadas en el pecho y lanza escombros de autos. SERA
   esquiva los barridos bajos con la Barrida y dispara la Chispa al núcleo expuesto de la cabina.
2. **Sobrecarga** (a media vida). Electrifica el piso de la autopista. SERA se mantiene en el aire sobre plataformas
   de escombros flotantes con el Doble salto y el Overclock (en el aire, uno por salto).
3. **Blindaje cerrado.** Cierra la coraza del frente y los disparos normales no le hacen nada. SERA usa el Desacople:
   la cabeza dron entra por los ductos de ventilación del hombro y destruye el nodo de control interno desde adentro.

## Revisión contra el mapa

- Barrida y Chispa se ganan en el centro comercial: llegan antes. Overclock y Doble salto se ganan en la ciudad.
- **Desacople:** en la tabla de mejoras su área objetivo es el portón militar, a la salida de la ciudad. Para la
  fase 3 hay que ganarlo antes del jefe. Propuesta: orden de la ciudad Overclock (autopista colapsada) → Doble salto
  (puentes y azoteas) → Desacople → jefe en la autopista elevada → portón militar. El portón sigue siendo el primer
  uso del dron fuera de la pelea.
- **Alcance del dron:** al principio el vuelo es corto (el cuerpo queda indefenso). El ducto del hombro tiene que
  quedar dentro de ese alcance inicial. Propuesta: en la fase 3 el jefe clava una garra en el borde del asfalto y baja
  el hombro hasta la carretera; mientras está así, el ducto queda cerca del cuello de SERA. Las torretas siguen
  disparando al cuerpo sin cabeza, así la barra del cuerpo solo marca el tiempo.
- La caja negra del convoy y el portón no chocan con nada más del mapa.

## Imagen fija (17 dic, primera versión, RECHAZADA: no se distinguía del fondo ni se reconocía qué era)

- Escena 3D: `tools/jefes/blender_leviatan.py`, con las piezas de `tools/art3d/chatarra.py` (tanques, camión,
  autos, plumas de grúa en celosía, vigas doble T, orugas, faros) y el metal pintado con óxido de `bl.mat_oxido`.
  - Jefe: pecho de casco blindado con la cabina de grúa reventada en el centro y el núcleo rojo adentro (fase 1);
    dos torretas de doble caño en el pecho; cabeza de frente de camión con seis faros encendidos y cejas de blindaje;
    dos tanques enteros como hombros, con el cañón hacia adelante; ducto de ventilación con rejilla en el hombro
    izquierdo (fase 3); dos plumas de grúa con gancho que salen de la espalda; escapes; brazos de vigas con cables
    rojos; antebrazos con oruga de tanque; garras de tres dedos de viga clavadas en la barrera, con chispas; vientre de
    chatarra (autos, cajas) que se pierde en el abismo.
  - Autopista: tablero de concreto con asfalto agrietado y charcos, borde roto con varillas, losa caída, barreras,
    baranda y un auto chocado. Fondo: cielo de tormenta, torres en ruinas con pisos en llamas, tramos lejanos de
    autopista con pilares, un camión colgando, columnas de humo y bruma del abismo.
- Paso a la Genesis: `tools/jefes/leviatan_fija.py`. Plano B: cielo y ciudad con PAL0 (grises de tormenta) y PAL3
  (incendios, solo en los tiles con fuego). Plano A: jefe y autopista, cada tile elige PAL0 o PAL1 (oliva, óxido,
  amarillo de grúa, rojos y faros, a mano). Sprites: antebrazos y garras con PAL1. Medido: fondo 118 tiles, cuerpo 559,
  garras 140 y SERA 72, unos 890 de 1147. El cuerpo es grande: al animar, el pecho se mueve con scroll del plano A y
  solo garras, torretas y cabeza van como sprites.
- Imágenes: `docs/img/jefe_leviatan_genesis.png` (pantalla a 3x), `..._genesis_detalle.png` (recorte a 4x) y
  `jefe_leviatan_render.png`.
- Nota técnica: `bl.CAJA_APLICA = True` pone la medida de cada caja en la malla, así las texturas quedan en metros
  y no estiradas como cartón.

## Imagen fija, segunda versión (17 dic: Edwin aprobó la plataforma y la forma del jefe; el fondo lejano no)

Qué cambió para que se lea como convoy, grúas y tanques fusionados:

- Cabeza: el frente de un camión militar: parabrisas partido con luz roja adentro, parrilla cromada, dos faros
  redondos grandes como ojos, defensa y luces ámbar en el techo.
- Hombros: dos tanques de perfil con el cañón grueso hacia afuera y arriba, con freno de boca; se ven la oruga y
  las ruedas.
- Grúas de obra en amarillo, con su celosía, a la espalda. Un auto rojo y uno azul incrustados en el pecho.
- Luces de borde detrás del jefe (fría arriba a la izquierda, de fuego a la derecha) y una luz clave de frente.
- El humo y la bruma van en su propia colección: en Cycles un volumen no se tapa con holdout y se colaba en la
  capa del jefe (por eso en la primera versión el jefe y el cielo se mezclaban).
- Paso a la Genesis: cielo y ciudad más oscuros, fríos y con poco contraste; solo los tiles con fuego usan PAL3;
  el jefe tiene su propia PAL1 (oliva, amarillo de grúa, óxido, rojos, faros) con sombra suave alrededor y
  contorno oscuro; tramado solo en degradados.
- Medido: plano B 230 tiles, plano A (jefe y autopista) 644, garras 157, SERA 72 = 1103 de 1147. Queda justo:
  al animar, las garras pueden cargar sus tiles por DMA cuadro a cuadro.
- Imágenes: docs/img/jefe_leviatan_realista.png, jefe_leviatan_realista_detalle.png y el render
  jefe_leviatan_render_v2.png. Scripts: tools/jefes/blender_leviatan.py y leviatan_realista_fija.py.


## Imagen fija, tercera versión: fondo lejano de la ciudad (17 dic, para aprobar)

Edwin (03:55): aprueba la plataforma donde está SERA y la forma del jefe; el fondo lejano detrás de la cabeza no.
Debe parecerse a la sala de la ciudad del mapa, con humo y nubes en scroll.

- Plano B: el plano B aprobado de la ciudad (`zona_ciudad.fondo_b_capas`, cuadro 0), filas 16–240 y columnas
  60–380: las tres franjas de nubes, la bruma, los edificios con ventanas encendidas, la torre en llamas a la
  derecha de la cabeza y las columnas de humo. Algo más oscuro (valor 0,86) y con una sombra suave alrededor del
  jefe para que se lea delante; el color de atardecer no cambia.
- Paletas: PAL0 = la ciudad (15 colores); PAL1 = el jefe (igual que la versión 2); PAL3 = los grises de la
  autopista aprobada (también le sirven al humo). El jefe y la autopista no cambiaron.
- Scroll, cuando se anime: las nubes quedan arriba (filas 0–42 de la pantalla) con las tres velocidades de la
  zona de la ciudad; el humo, en sus rectángulos por DMA como en la zona. La franja de nubes completa (512 px, para
  que dé la vuelta) son 202 tiles contra 175 visibles: unos 27 tiles más que esta imagen.
- Medido: plano B 330 tiles, plano A (jefe y autopista) 597, garras 144, SERA 72 = 1143 de 1147. Con las nubes
  completas se pasa; al animar, las garras cargan sus tiles por DMA cuadro a cuadro y eso deja espacio.
- Imágenes: docs/img/jefe_leviatan_ciudad.png y jefe_leviatan_ciudad_detalle.png.
  Script: tools/jefes/leviatan_ciudad_fija.py (usa /tmp/z2capas.pkl de tools/realista/muestra.py, o lo
  vuelve a calcular).

## Imagen fija, cuarta versión: con los dibujos de Edwin (APROBADA por Edwin el 17 dic a las 14:06)
- Edwin redibujó la ciudad destruida (plano A) y el coloso de chatarra con cabeza de tanque (plano B); están en
  art/edwin/leviatan_ciudad.png y art/edwin/leviatan_coloso.png.
- Igual que la Matriarca y el jefe del centro: plano A (ciudad) con prioridad baja, plano B (coloso) con
  prioridad alta, y lo que se mueve como sprite. Solo el brazo excavadora es sprite (12 de 32x32, máximo 9 por
  línea con SERA, anclado 168 píxeles dentro del cuerpo). Las grúas y la garra derecha quedan en el plano B; como
  sprites salían con basura de tablero de ajedrez y no alcanzaban los tiles.
- Medido: plano A 530 tiles, plano B 430, brazo 96, SERA 72 = 1128 de 1147.
- Imágenes: docs/img/jefe_leviatan_edwin.png, _planos, _armado, _detalle y _vs_referencia.
  Script: `python3 tools/jefes/jefe_planos.py leviatan art/edwin/leviatan_ciudad.png art/edwin/leviatan_coloso.png SALIDA.png`.
