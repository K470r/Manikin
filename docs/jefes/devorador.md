# Jefe de la zona 4: El Devorador de Esporas (Behemoth Fúngico)

Idea de Edwin (17 dic, 04:12), con su imagen de concepto (`/mnt/project-files/manikin/ref_devorador.png`, no va al
repo). Reemplaza al Sembrador aprobado el 17 dic a las 00:25 y sigue dando la **Esfera**.

## Concepto

- Bestia reptil-fúngica 100 % biológica, de cuatro patas: piel escamosa gruesa con musgo bioluminiscente, placas
  óseas como corteza y espinas en el lomo, sacos de esporas amarillo-verde que laten en el lomo y el vientre, hongos
  que le crecen encima, cabeza pesada con mandíbulas triples que se abren hacia los lados y garras enormes que hunden
  el suelo.
- **El vapor del Devorador mutó la selva (idea de Edwin, 17 dic, 04:14).** La niebla verde de esporas que suelta es lo
  que hizo crecer la selva en una noche: árboles retorcidos, hongos gigantes y lianas. En la arena la niebla es más
  espesa y el fondo está más deformado que en el resto de la zona.
- **Arena:** claro hundido junto a la grieta, con árboles gigantes retorcidos, lianas gruesas, escalones de piedra con
  musgo a la izquierda (SERA entra por ahí), luciérnagas y niebla verde a ras de suelo. Un tronco gigante en la pared
  opuesta recibe las espinas de la fase 1.
- Diseño propio: la idea de un jefe gigante que llena la sala viene del género (Kraid), pero el cuerpo, las fases y la
  arena son nuestros.

## Fases

1. **Medio enterrado en el lodo.** Dispara espinas óseas que se clavan en el tronco gigante de la pared opuesta y
   quedan como plataformas. Disparar a los ojos lo hace rugir y abrir la garganta; SERA sube por las espinas con
   Doble salto y rebote (Adherentes) y mete el Granizo en la garganta abierta.
2. **Se levanta entero (a la mitad de la vida).** Pasa a medir dos pantallas de alto; la cámara sube con él. Escupe
   ácido y nubes de esporas paralizantes a ras de suelo. El Salto sierra corta lianas y bulbos aéreos que le caen
   encima o mantienen a SERA en el aire, lejos de las esporas.
3. **Embestida.** Avanza despacio aplastando el terreno y le caen semillas explosivas del lomo. SERA pasa bajo las
   embestidas con la Barrida; la **Guardia I va siempre puesta (Edwin, 17 dic, 04:13)**: es pasiva y es la que deja
   aguantar las ondas de choque mientras remata el órgano brillante del paladar o la nuca.
- **Recompensa:** la Esfera, como una cápsula orgánica y glandular que SERA asimila. Con ella entra al sumidero de
  raíces del claro, el camino a las cuevas.

## Orden de mejoras (revisado)

Todo lo que pide la pelea se tiene antes de entrar al claro:

| Lo que pide | Se gana en | ¿Antes del jefe? |
|---|---|---|
| Doble salto | 2 Ciudad | Sí |
| Adherentes (rebote) | 3 Base militar | Sí |
| Granizo | 3 Base militar | Sí |
| Guardia I | 3 Base militar | Sí |
| Barrida | 1 Centro comercial | Sí |
| Salto sierra | 4 Selva, aserradero | Sí: el aserradero va antes del claro en la secuencia de la zona |

La Esfera es lo que da el jefe, así que la pelea no la pide.

## Fase 2 a dos pantallas de alto [propuesta]

- El plano B se queda en 64x32 celdas (el tamaño normal), y al subir la cámara se escriben las filas nuevas del
  mapa de tiles, como en cualquier sala con scroll vertical. Un plano de 64x64 costaría 4 KB más de VRAM (128 tiles)
  y no hace falta.
- Lo que cambia es la cantidad de tiles: el cuerpo entero no cabe a la vez junto al fondo. Mientras la cámara sube
  (una escena corta de 1 a 2 segundos, cuando se levanta), se cargan por DMA los tiles de la parte de arriba y se
  sueltan los de la parte enterrada. A unos 7 KB por pausa vertical caben unos 200 tiles por cuadro, de sobra para
  cambiar el juego entero de tiles en menos de 10 cuadros.
- En la fase 2 la cámara sigue a SERA: la ventana visible lleva la cabeza o el torso, nunca las dos pantallas a la
  vez. Presupuesto por ventana como en los otros jefes: fondo ~300, cuerpo ~550, partes móviles ~120, SERA 72.

## Imagen fija

Primera imagen fija (17 dic), con el concepto de Edwin como dirección de arte (sin copiarlo):

- Escena 3D: `tools/jefes/blender_devorador.py /tmp/dev_r 48 2`. Bestia de metabolas fundidas (cuerpo, patas gruesas, cuello) con piel de escamas y placas, musgo, espinas de hueso y placas de corteza en el lomo, sacos de esporas en el flanco y el vientre, hongos, cabeza enorme con la boca abierta, colmillos, mandíbulas laterales de hueso y cuernos.
- Conversión: `tools/jefes/devorador_fija.py /tmp/dev_r salida.png`.
- Plano B: la selva aprobada mucho más oscura, con niebla verde que sube del suelo (el bosque mutado por el vapor del jefe), y los troncos retorcidos y lianas del render encima.
- Plano A: el suelo del claro (lodo, escalones con musgo a la izquierda, raíces, espinas clavadas) en PAL3 y el cuerpo en PAL1 con contorno oscuro.
- Sprites: la cabeza con las mandíbulas (PAL1), esporas que flotan y SERA (PAL2) al pie de los escalones.
- Los sacos de esporas y los ojos se pasan a amarillo-verde encendido: son la luz propia del jefe y lo separan del bosque oscuro.
- Tiles: plano B 300, plano A 588, cabeza 123, SERA 72, esporas 4 = 1087 de 1147.
- Imagen: `docs/img/jefe_devorador.png`, `_detalle.png` y `jefe_devorador_vs_referencia.png`.
- Diferencias con el concepto: la cola queda fuera de cuadro y las patas traseras se cortan a la derecha, porque SERA mide 72 px y la bestia tiene que caber en 320x224.
