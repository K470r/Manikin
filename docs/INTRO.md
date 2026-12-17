# Intro de SERA - Manikin: guion visual [propuesta para Edwin, 17 dic]

El texto de cada escena es el de Edwin ([LORE.md](LORE.md), "Guion de la Introducción"). Aquí va cómo se ve y
cómo se hace en la Genesis: todo lo difícil lo calcula numpy en el PC; la consola solo copia tiles, gira paletas y
mueve el scroll. Las letras aparecen una por una en el plano de ventana, abajo, con su propia paleta.

Muestras animadas (vista previa con los límites de la Genesis: 320x224, colores de 9 bits, 15 colores por paleta):
`tools/intro/planeta.py` (escena 3) y `tools/intro/tunel.py` (escena 5).

| # | Escena | Qué se ve | Cómo se hace en la Genesis | Costo |
|---|---|---|---|---|
| 1 | El despertar en la oscuridad | Sala de servidores apagados, en 3D realista. Un punto azul late en el centro. La cámara se acerca despacio hasta el núcleo, y ondas de luz salen hacia los bordes. | Acercamiento: cuadros precalculados de 128x96 (192 tiles), 30 por segundo. Ondas: anillos en una imagen fija cuyos colores giran (como el túnel), sin copiar tiles. | ~0,7 MB |
| 2 | El error humano | Primer plano del puerto rojo que parpadea. Una mano conecta el cable. Destello blanco. Un haz sube al cielo de noche y atraviesa tres capas de nubes. | Puerto: color de paleta que parpadea. Mano y cable: 20 cuadros de 96x64. Destello: las 4 paletas a blanco y de vuelta. Nubes: scroll por línea en tres capas. Haz: columna de sprites que brilla. | ~0,3 MB |
| 3 | La llegada de la extinción | Tierra-276 gira vista desde la órbita, con continentes, nubes y ciudades encendidas en el lado de noche. La nave nodriza entra desde arriba y su sombra cubre el continente. Caen cápsulas con estela de fuego, estallan destellos naranjas, las luces de las ciudades se apagan y la pantalla tiembla. | Planeta: 192x184 (552 tiles) por cuadro, copiado en 3 borrados verticales con doble banco: gira a 20 cuadros por segundo. Nave: plano A, baja moviendo el scroll. Cápsulas y destellos: sprites. Temblor: scroll vertical. | ~2,1 MB |
| 4 | El descenso al núcleo | Corte del planeta en capas: corteza, cuevas, manto y núcleo. El rayo de la nave perfora todo y la cámara lo sigue hacia abajo. El color pasa de azul oscuro a rojo intenso. | Corte: imagen alta de 320x896 en el plano B, la cámara baja con el scroll vertical. Rayo: plano A con colores que giran (la energía corre hacia abajo). Degradado: cambio de color por línea (interrupción horizontal). | ~0,4 MB |
| 5 | La huida por el cable | Túnel de datos a toda velocidad: paredes de paneles, fibras ópticas con pulsos de luz y el punto azul de la IA en el centro. Al entrar, el destello de la explosión del búnker. | Una sola imagen por plano. Los colores giran (32 bytes por cuadro) y el túnel avanza a 60 cuadros por segundo a pantalla completa. Se guarda un cuarto de la pantalla y el resto sale con los volteos de tile (unos 390 tiles). Punto azul: sprite. | ~15 KB |
| 6 | El maniquí despierta | La tienda destruida, en el estilo realista del juego. El maniquí está en su pedestal de recarga. El cable hace chispa en su cuello, los ojos se encienden en azul, levanta la cabeza y cierra el puño. Fundido a negro y empieza el juego en la estación de recarga. | Tienda: la sala de recarga ya hecha (planos A y B). Acercamiento al maniquí: cuadros de 128x160. Chispas: las partículas que ya existen. Ojos: color de paleta. | ~0,6 MB |

Total: unos 4 MB de los 16 MB del cartucho con el mapeador SSF2. La música (XGM2) va aparte.

**Ritmo [propuesta]:** unos 70 segundos en total, 10 a 14 segundos por escena. Las escenas 3 y 5 son las más
rápidas y llamativas; las escenas 1, 4 y 6 son lentas, para que el contraste se note. Pulsar START salta la intro.
