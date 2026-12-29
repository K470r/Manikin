# Enemigos del nivel 1 (centro comercial): imagen fija

Estado: Edwin aprobó la segunda versión el 17 dic a las 15:24: "El maniquí poseído está perfecto, pero su IA debe ser
más torpe. Apruebo todo lo demás". Pidió además un rastreador terrestre como el de su dibujo (abajo), que aprobó a las 15:28. Los 6
enemigos del nivel 1 quedan aprobados como imagen fija. Las animaciones (abajo) son del 25 dic, aprobadas por Edwin ese día.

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

## Rastreador terrestre (idea y dibujo de Edwin, 17 dic 15:24) [APROBADO por Edwin el 17 dic a las 15:28]

Edwin mandó el dibujo ya hecho en pixel art, a 72x56 (`art/edwin/rastreador_terrestre_chico.png`, y la versión
grande x8 en `art/edwin/rastreador_terrestre.png`): caparazón morado de placas con espinas atrás, cabeza oscura con un
ojo ámbar encendido al frente y una luz roja encima, carne roja en la unión y cuatro patas con nudillos que caminan
por el piso.

Se pasa a la Genesis sin cambiar el dibujo (`tools/enemigos/rastreador_terrestre.py`): cada color de Edwin va a un
tono de PAL1 elegido a mano, en el mismo orden de claro a oscuro, así cabe en la misma paleta que los otros cinco.
72x56 px, 46 tiles, 6 piezas de 32x32, 12 colores de PAL1, cuerpo en una sola pieza. Hoja:
`docs/img/enemigos_rastreador_terrestre.png`.

**Qué hace (aprobado con la imagen):** la versión de piso del rastreador. Camina por el suelo y barre hacia adelante
con el ojo ámbar; si ve a SERA, la luz roja de arriba parpadea, pita y llama refuerzos como el volador. Se le dispara al
ojo. Va donde el volador no cabe: ductos anchos, bodegas y pasillos de servicio.

## Quién va por SERA y quién no (pedido de Edwin, 29 dic) [aprobado el 29 dic]

Los voladores, los escorpiones y similares hacen una rutina de ir y volver; los soldados y los maniquíes poseídos van por SERA.

| Enemigo | Qué hace |
|---|---|
| Rastreador | Va y viene 192 px y baja 48 px en el medio. Si ve a SERA enciende el ojo y da la alarma, sin dejar su curva |
| Roedor de cables | Va y viene 192 px por el piso; paredes y bordes la acortan. Pica si tiene a SERA delante y sigue de largo |
| Rastreador terrestre | Igual, más lento; si la ve se planta, pita y sigue su ronda |
| Vaina | Fija en la pared; escupe si SERA está cerca |
| Maniquí poseído | Va por SERA, torpe, como antes |
| Soldado | Ráfaga, avanza hacia SERA hasta 88 px y otra ráfaga; no se cae por los bordes |

En el patio, los roedores que llama el rastreador entran corriendo y su ronda es todo el piso. `tests/test_core.c` corre a
cada uno en todas las salas con SERA lejos, a los lados y en medio, y comprueba que no cambia su recorrido.

## IA del maniquí poseído (Edwin, 17 dic 15:24: "su IA debe ser más torpe")

[propuesta de cómo se ve torpe, Edwin decide] Camina recto hasta chocar con algo y tarda en darse vuelta; reacciona a
SERA con retraso (se queda un momento mirando antes de ir hacia ella); de vez en cuando se tropieza y se queda quieto
un instante; no salta, no esquiva y se cae por los bordes. Sigue aguantando mucho y empujando.

## Animaciones (25 dic 2026, aprobadas)

Edwin las pidió el 25 dic: el maniquí "igual que manekin en su rutina de caminar y disparar", los voladores moviendo alas y
patas, y poses para todos "sin relentizar el juego". Hoja: `docs/img/enemigos_animaciones.png`. Se rehacen con:

    pip install bpy
    python3 tools/enemigos/blender_poses.py /tmp/poses 48
    python3 tools/enemigos/animaciones.py /tmp/poses

| Enemigo | Animaciones (cuadros) | De dónde salen |
|---|---|---|
| Rastreador | vuela 6, ataca 4, golpe 1, muere 2 | Modelo aprobado: alas, cinco patas, cola y mandíbulas |
| Roedor | corre 6, muerde 3, pica 2, golpe 1, muere 2 | Modelo aprobado: corre en dos trípodes; la cola se arquea |
| Vaina | respira 4, carga 2, escupe 2, golpe 1, muere 2 | Modelo aprobado: bulbo y cuchillas |
| Soldado | marcha 8, apunta 1, dispara 2, golpe 1, muere 2 | Modelo aprobado: piernas de rodilla invertida |
| Maniquí | quieto 2, camina 12, camina apuntando 12, dispara 2, tropieza 2, golpe 1, muere 2 | Poses de SERA (`tools/art/sera.py`) en oscuro |
| Terrestre | camina 8, alerta 2, golpe 1, muere 2 | El dibujo de Edwin, moviendo patas, púas y luces |

- **Pies que no patinan.** El dibujo de una caminata lo marca la distancia recorrida, no el tiempo.
- **Lo que cambió en la lógica.** El maniquí ahora dispara: se planta, tarda medio segundo en apuntar y tira una vez, recto
  (8 de daño). El roedor se queda un momento clavando el aguijón cuando toca a SERA. Lo demás se mueve como antes.
- **VRAM.** Los cuadros están en el cartucho y se suben al cambiar. Cada enemigo tiene su lugar si cabe; si no, los iguales
  comparten uno y hacen lo mismo que el primero que se ve. Solo cambia uno por cuadro de pantalla (`vestir`, en `src/main.c`).
- **Prueba.** `tests/salas_n1.py` falla si en alguna de las 25 salas un enemigo se queda sin VRAM.

## Nadie dispara sin ver a SERA (pedido de Edwin, 29 dic) [por aprobar en el juego]

"Siempre que un enemigo dispare, debe ser porque vio físicamente a SERA." Vale para todos los que disparan, los de ahora y
los que vengan: usan `mira()` en `src/core/objetos.c`. Ve a SERA si está delante de sus ojos, dentro de un cono de unos 60
grados hacia arriba y hacia abajo, y sin paredes ni pisos entre los ojos y su cabeza o su pecho.

- **Vaina centinela:** antes escupía a los dos lados. Ahora respira hasta que la ve, carga (se nota) y escupe; si SERA se pone
  detrás mientras carga, no escupe.
- **Soldado:** ya no gira en plena ráfaga; si la pierde de vista la corta, se da vuelta y tiene que volver a apuntar.
- **Maniquí poseído:** si SERA se le va mientras apunta, baja el arma.
- **Prueba** (`tests/test_core.c`): cada tiro de cada enemigo, en todas las salas, sale hacia SERA y con la vista libre.
