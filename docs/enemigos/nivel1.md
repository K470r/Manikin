# Enemigos del nivel 1 (centro comercial): imagen fija

Estado: segunda versión enviada a Edwin para aprobar el 17 dic. Ninguno se anima hasta que la apruebe.

La primera versión (modelos de esferas y cajas) la rechazó Edwin el 17 dic a las 14:48: "Hay que rehacerlas con más
detalle, los maniquí poseídos me gustaría que fueran igual a SERA pero de color oscuro, los bichos alienígenas deben
ser más detallados, más amenazantes, no estamos haciendo bolitas de plastilina". Sus scripts siguen en
`tools/enemigos/blender_nivel1.py` como historial.

Hoja: `docs/img/enemigos_nivel1.png`. Sprites sueltos en `docs/img/enemigos/`. Se rehacen con:

    python3 tools/enemigos/blender_bichos.py /tmp/en2 128
    python3 tools/enemigos/hoja_nivel1.py /tmp/en2 /tmp/en2/hoja.png

## Cómo se hicieron (segunda versión)

- Los cuatro bichos se modelan en Blender con cuerpos de sección variable (no esferas): quitina casi negra y
  brillante con relieve de anillos y poros, espinas, garras, cuchillas y carne roja encendida en las uniones.
  Contraluz fría fuerte para que el borde marque la forma.
- Los bichos se bajan a 53 px por metro (más grandes que en la vida real, para que se lea el detalle); el soldado a
  40 px por metro, como SERA.
- El maniquí poseído es el sprite de SERA caminando, con la carcasa morada casi negra y el visor y el núcleo en rojo.
- Paleta PAL1 hecha a mano: negro, una rampa de quitina fría morada, una rampa de rojo invasor y hueso para garras y
  dientes. En el sprite, el borde de arriba y de atrás sube dos tonos (luz de contorno) y todo lleva contorno negro.

| Enemigo | Cómo es | Sprite | Tiles | Piezas de 32x32 |
|---|---|---|---|---|
| Rastreador | Dron de quitina con cinco placas en el lomo erizadas de espinas, racimo de ojos rojos, mandíbulas en gancho, aletas de cuchilla, cola y cinco patas colgantes con garras. El haz sale del emisor. | 72x56, haz aparte de 16x48 | 39 + 12 | 6 + 2 |
| Roedor de cables | Abdomen de placas con espinas, cabeza en cuña con cuatro ojos, pinzas, seis patas largas y cola de escorpión con bulbo encendido y aguijón. El cable que muerde es parte del escenario. | 72x40 | 31 | 4 |
| Maniquí poseído | Igual a SERA, pero oscuro: carcasa morada casi negra, uniones negras, visor y núcleo rojos. | 40x64 | 26 | 3 |
| Vaina centinela | Bulbo acanalado pegado a la pared con seis raíces con garras; garganta roja con dientes y una corona de seis cuchillas aserradas. | 48x56 | 33 | 4 |
| Soldado de asalto | Invasor de más de 2 m con patas de ave, espolones y garras, cintura de anillos, espinas en la espalda, casco alargado con una ranura roja y cuchillas en la mandíbula, hombreras con púas y rifle de dos puntas con celdas rojas. | 64x88 | 47 | 6 |

Armado: el cuerpo de cada uno sale en una sola pieza (nada flota, nada despegado). El haz es un disparo, sprite
aparte. Entre todos, con el haz, unos 188 tiles.
