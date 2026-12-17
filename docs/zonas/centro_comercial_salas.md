# Zona 1: Centro comercial — hoja sala por sala [aprobada por Edwin, 17 dic 14:33]

Sale de la propuesta del nivel 1 que Edwin aprobó, sobre el diagrama de 25 salas y 42 pantallas
([centro_comercial.md](centro_comercial.md)). Los números de sala son los del diagrama.

**Idea del nivel:** los invasores todavía no saben que SERA existe. Recorren el centro comercial limpiando cualquier
aparato con inteligencia. Al vencer al jefe vuelve la luz, caen los maniquíes poseídos y llegan patrullas
invasoras, porque la señal de SERA ya los alertó.

Regla de Edwin: cada enemigo se ve como imagen fija aprobada antes de animarlo. Ninguno se anima todavía.

## Enemigos del nivel

| Enemigo | Qué hace | Dónde | Vida | Suelta | Sprite (propuesta) |
|---|---|---|---|---|---|
| Rastreador | Dron explorador que barre el piso con un haz. Si el haz toca a SERA, pita y llama refuerzos (llegan roedores o un maniquí por la puerta más cercana). Se le dispara al ojo. | Electrónica en adelante, sobre todo en salas grandes | Baja | Energía | 72x56 (39 tiles), cuerpo en un sprite; el haz es otro sprite de 16x48 que cambia de largo |
| Rastreador terrestre | Idea y dibujo de Edwin (17 dic). Versión de piso del rastreador: camina y barre hacia adelante con el ojo ámbar; si ve a SERA, pita y llama refuerzos. Se le dispara al ojo. Aprobado el 17 dic 15:28. | Ductos anchos, bodegas y pasillos de servicio | Baja | Energía | 72x56 (46 tiles) |
| Roedor de cables | Bicho alienígena pequeño que se come la electrónica. Va en grupos de 3 a 5 por ductos y techos y se deja caer sobre SERA. | Ductos, techos, estantes y calderas | Muy baja | Energía chica | 72x40 (31 tiles) |
| Maniquí poseído | Maniquí igual a SERA pero oscuro, tomado por los invasores. Lento, aguanta mucho y empuja. IA torpe (Edwin): camina recto hasta chocar, reacciona tarde, se tropieza, no salta ni esquiva y se cae por los bordes. Anticipa al jefe: es su versión chica. | Piso de ventas (de vuelta), juguetes, patio de comidas, cine, pasillo de vitrinas | Alta | Energía grande | 40x64 (26 tiles) |
| Vaina centinela | Torreta orgánica pegada a la pared. Se abre, escupe tres esporas en abanico y se cierra; solo recibe daño abierta. | Pasillo de vitrinas (y una en la escalera de emergencia) | Media | Energía | 48x56 (33 tiles), fija; esporas aparte |
| Soldado de asalto | El primer invasor armado. Camina, se cubre detrás de los autos y dispara ráfagas cortas a la altura de SERA. | Estacionamiento oscuro; tras el jefe, patrullas en el camino de vuelta | Media | Energía grande | 64x88 con el arma (47 tiles) |

## Obstáculos del nivel

- **Cables pelados y charcos electrificados:** chispean a ritmo; se pasan saltando entre chispazos.
- **Escaleras eléctricas caídas:** rampas inclinadas. Tras el jefe vuelven a moverse y empujan.
- **Persiana que sube y baja:** se pasa con la Barrida cuando está a media altura.
- **Ventilador del ducto:** empuja a SERA hacia atrás; las aspas lastiman. Se pasa entre ráfagas.
- **Vapor de las calderas:** chorros intermitentes que lastiman y tapan la vista.
- **Oscuridad del estacionamiento:** solo alumbran los faros del auto con la alarma; los soldados se ven cuando cruzan
  la luz o cuando disparan.

## Objetos

- **Chispa** en electrónica (5) y **Barrida** en la ferretería (12).
- **Celdas de batería** (más energía máxima) en la joyería (7) y en las calderas (24).
- **Energía** que sueltan los enemigos.
- **Fragmento 1** en el ducto (2) y **fragmento 2** en la sala de cámaras (14): los fragmentos quedaron en nodos de la
  red, como las cámaras.

## Guardado y mapa

- **Pedestales de recarga** (guardan y llenan energía), iguales al del despertar: bodega de recarga (1), antesala (9)
  y oficina de seguridad (13).
- **Mapa:** el directorio "Usted está aquí" de la bodega trasera (4). Está apagado hasta que SERA le da la Chispa al
  panel de fusibles. La sala de cámaras (14) suma el mapa de la ciudad.

## Sala por sala

"Antes" es la primera pasada, con el centro comercial a oscuras. "Después" es tras vencer al jefe: vuelve la luz, los
maniquíes poseídos caen y llegan las patrullas.

| # | Sala | Enemigos antes | Enemigos después | Obstáculos | Objetos y secretos | Guardado o mapa |
|---|---|---|---|---|---|---|
| 1 | Bodega de recarga | Ninguno: SERA aún no tiene arma | Ninguno | — | Rejilla cian del techo hacia el ducto | Pedestal de recarga |
| 2 | Ducto de ventilación | 3 roedores | 3 roedores | Ventilador del ducto | Fragmento 1 | — |
| 3 | Piso de ventas | Ninguno en la primera pasada; al volver con la Chispa se levantan 2 maniquíes poseídos | 1 rastreador y 1 soldado | Un cable pelado que enseña a saltar | Panel de fusibles a la bodega trasera; boca de tubería a las calderas | — |
| 4 | Bodega trasera | 2 roedores en las cajas | 2 roedores | — | — | Directorio "Usted está aquí" (se enciende con la Chispa) |
| 5 | Electrónica | Al tomar la Chispa suena la alarma y entra el primer rastreador | 1 rastreador | Cables pelados del muro de televisores | Chispa | — |
| 6 | Atrio colapsado | 2 rastreadores y roedores en el letrero colgante | 1 soldado arriba, 1 rastreador | Escaleras eléctricas caídas (después se mueven); charco electrificado en la fuente | Neón de la joyería en la galería alta | — |
| 7 | Joyería | 2 roedores dentro de las vitrinas | 2 roedores | — | Celda de batería | — |
| 8 | Juguetes y deportes | 2 maniquíes poseídos | 1 soldado | Persiana que sube y baja | — | — |
| 9 | Antesala | Ninguno | Ninguno | — | Puerta del jefe con luces rojas | Pedestal de recarga |
| 10 | Vitrina principal | Jefe: el maniquí estrella poseído | — | — | Al caer devuelve la luz al centro comercial | — |
| 11 | Patio de comidas | Combate: 1 rastreador que llama oleadas de roedores, y 2 maniquíes poseídos | 2 soldados | Charcos electrificados de los neones caídos | — | — |
| 12 | Ferretería | Roedores en los estantes volcados y 1 maniquí poseído | 1 rastreador | Cables pelados de la sierra de banco | Barrida | — |
| 13 | Oficina de seguridad | Ninguno | Ninguno | — | Terminal: transmisión militar y persiana del estacionamiento | Pedestal de recarga |
| 14 | Sala de cámaras | Ninguno | Ninguno | — | Fragmento 2 | Suma el mapa de la ciudad |
| 15 | Pasillo de vitrinas | 3 vainas centinela en las paredes; maniquíes poseídos que rompen el vidrio | 2 soldados y 1 rastreador | — | — | — |
| 16 | Escalera de emergencia | Roedores por las barandas y 1 vaina centinela | 1 rastreador | Luces rojas de emergencia (poca vista) | — | — |
| 17 | Azotea | Ninguno (se llega desde la ciudad) | 1 rastreador | — | Puerta a la escalera que solo abre desde afuera | — |
| 18 | Cine | Combate: maniquíes poseídos entre las butacas y 1 rastreador | 2 soldados | — | Persiana del ducto detrás de la pantalla | — |
| 19 | Ducto del cine | Roedores | Roedores | Ventiladores del ducto | Camino alternativo a la ciudad | — |
| 20 | Entrada principal | Ninguno | 2 soldados | — | Calle detrás del vidrio | — |
| 21 | Rampa al sótano | 1 rastreador | 1 soldado | Persiana eléctrica (la abre la terminal de la sala 13) | — | — |
| 22 | Estacionamiento | Combate: 2 o 3 soldados de asalto y 1 rastreador | Igual | Oscuridad: solo los faros del auto con alarma | Jaula del montacargas cerrada | — |
| 23 | Salida | Ninguno | Ninguno | — | Barrera de salida | — |
| 24 | Calderas | Roedores | Roedores | Vapor de las calderas | Celda de batería; rejilla hacia la rampa | — |
| 25 | Montacargas | Ninguno | Ninguno | — | Atajo desde las Cavernas de magma | — |

## Ritmo del camino principal

El orden de salas es el del diagrama aprobado y no cambia: respiro (1) → pasillo corto (3) → centro (6) → tesoro (5)
→ combate alto (11) → tesoro (12) → pozo de bajada (16) → pasillo (15) → acertijo (8) → respiro (9) → jefe (10) →
respiro con historia (13) → combate (22) → salida. Nunca hay tres salas del mismo tipo seguidas. Las tres salas
sin enemigos del camino (1, 9 y 13) son las de los pedestales.

Tamaños medidos en la imagen fija de los cinco (docs/img/enemigos_nivel1.png). Comparten la paleta PAL1; entre los cinco y sus disparos son unos 102 tiles, que caben de sobra junto al fondo de cualquier sala.
