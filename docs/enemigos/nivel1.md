# Enemigos del nivel 1 (centro comercial): imagen fija

Estado: imagen fija enviada a Edwin para aprobar el 17 dic. Ninguno se anima hasta que la apruebe.

Hoja: `docs/img/enemigos_nivel1.png`. Sprites sueltos en `docs/img/enemigos/`.
Se rehacen con:

    python3 tools/enemigos/blender_nivel1.py /tmp/enem 128
    python3 tools/enemigos/hoja_nivel1.py /tmp/enem /tmp/enem/hoja.png

Todos son invasores (o cosas que los invasores poseyeron) y llevan su rojo; SERA es la única con cian.
Están modelados en 3D (Blender), de perfil y mirando a la derecha, y bajados a la escala del juego (40 px por metro).

| Enemigo | Cómo es | Sprite | Tiles | Piezas de 32x32 |
|---|---|---|---|---|
| Rastreador | Dron de caparazón oscuro con un ojo rojo, antenas, aletas y tres patas de tentáculo colgando. El haz sale del emisor bajo el ojo. | 40x32, haz aparte de 16x48 | 13 + 12 | 2 + 2 |
| Roedor de cables | Bicho de seis patas con el abdomen rojo encendido y placas en el lomo, mordiendo un cable con los cobres al aire. | 32x16 | 7 | 1 |
| Maniquí poseído | Maniquí blanco de tienda (sin visor ni núcleo), cabeza caída y brazos estirados. Un parásito rojo oscuro con un ojo le cubre la espalda y le rodea el cuello y el pecho con tentáculos. | 40x72 | 26 | 5 |
| Vaina centinela | Vaina de pétalos duros pegada a la pared con raíces; la boca roja con dientes en medio. Escupe tres esporas (disparo aparte). | 40x32 | 10 | 1 |
| Soldado de asalto | Invasor de más de 2 m con blindaje gris oscuro (pecho, mochila, hombreras, muslos y espinilleras), casco con cresta hacia atrás, visor rojo y un rifle largo con celda roja, sostenido con las dos manos. | 56x80 | 33 | 4 |

Armado: el cuerpo de cada uno sale en una sola pieza (nada flota). Lo suelto es a propósito: el haz y las esporas son
disparos, sprites aparte. Los cinco comparten una paleta de 15 colores (PAL1, la de enemigos en las salas normales).
Entre todos, con disparos, unos 102 tiles.
