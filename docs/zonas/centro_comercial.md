# Zona 1: Centro comercial — diagrama de conexiones [propuesta para Edwin, 17 dic]

Sigue la guía [DISENO_SALAS.md](../DISENO_SALAS.md). Cada celda del diagrama es una pantalla de 320x224. Son 25 salas
y 42 pantallas; el mapa general estimaba 32 y crece por los recovecos. El diagrama sale de
`tools/mapa/diagrama_comercial.py`.

![Diagrama del centro comercial](../img/diagrama_comercial.png)

## Camino principal

1. **Bodega de recarga (1):** SERA despierta en su pedestal. Todavía no tiene arma, así que aquí no hay enemigos.
2. **Piso de ventas (3):** por el techo roto se ve arriba la vitrina de electrónica chisporroteando. Por ahí no se
   puede subir.
3. **Atrio (6):** las escaleras eléctricas caídas sirven de rampas hasta el piso 1.
4. **Electrónica (5):** SERA toma la **Chispa** de la fuente de la vitrina. Desde aquí aparecen los enemigos. El hueco
   del techo deja bajar al piso de ventas (primer atajo).
5. **Patio de comidas (11):** primera sala de combate, alta (1 x 2). Une los pisos 1 y 2 por el lado este.
6. **Ferretería (12):** SERA toma la **Barrida**. La puerta del fondo da a la escalera de emergencia y solo se abre
   desde la ferretería (atajo de vuelta a la planta baja).
7. **Juguetes y deportes (8):** al fondo hay una persiana a media altura que se pasa con la Barrida. Es el primer
   acertijo: la persiana baja y sube y hay que deslizarse a tiempo.
8. **Antesala (9):** recarga y guardado.
9. **Vitrina principal (10), jefe:** el maniquí estrella, poseído por un invasor, se arma en gigante con las
   vitrinas, el letrero y las escaleras eléctricas ([jefes/estrella.md](../jefes/estrella.md)). Al caer, su núcleo **devuelve la luz al centro comercial**: se abren todas las puertas blancas del
   diagrama y la zona cambia (luces, escaleras eléctricas que vuelven a moverse).
10. **Oficina de seguridad (13):** en la terminal SERA capta la transmisión militar que la manda a la ciudad. La
    terminal abre la persiana del estacionamiento.
11. **Rampa (21), Estacionamiento (22) y Salida (23):** salida principal a la ciudad.

## Salas

| # | Sala | Tipo y tamaño | Hito | Secreto y su pista | Mejoras |
|---|---|---|---|---|---|
| 1 | Bodega de recarga | Respiro, 2 x 1 (ya en la ROM, 2,5 pantallas) | Pedestal de recarga y maniquíes en fila | Rejilla cian en el techo, visible desde el inicio | Desacople (vuelta) |
| 2 | Ducto de ventilación | Tesoro, 1 x 1 | Ventilador gigante | Fragmento de código 1 de 12 | Desacople |
| 3 | Piso de ventas | Pasillo, 2 x 1 | Maniquíes caídos; techo roto con la vitrina encendida arriba | Pared con panel de fusibles chamuscado; boca de tubería en el piso | Chispa, Esfera (vueltas) |
| 4 | Bodega trasera | Secreto, 1 x 1 | Cajas de inventario | Terminal con el mapa de la zona | Chispa |
| 5 | Electrónica | Tesoro, 1 x 1 | Muro de televisores con estática | — | Da la Chispa |
| 6 | Atrio colapsado | Centro y pozo, 1 x 3 (ya en la ROM) | Letrero colgante a medio caer, escaleras eléctricas caídas | Neón de la joyería en la galería alta | Doble salto (vuelta) |
| 7 | Joyería | Tesoro, 1 x 1 | Vitrinas blindadas | Celda de batería | Doble salto |
| 8 | Juguetes y deportes | Acertijo, 2 x 1 | Tobogán de juegos, canastas de básquet | — | Barrida |
| 9 | Antesala | Respiro, 1 x 1 | Probadores con espejos rotos | Puerta del jefe distinta (vitrina con luces rojas) | — |
| 10 | Vitrina principal | Jefe, 1 x 2 | Vitrina gigante de dos pisos | — | — |
| 11 | Patio de comidas | Combate, 1 x 2 | Fuente seca y letreros de neón de comida | — | — |
| 12 | Ferretería | Tesoro, 2 x 1 | Estantes volcados y sierra de banco | — | Da la Barrida |
| 13 | Oficina de seguridad | Respiro, 1 x 1 | Consola con la terminal | Rejilla cian con un ducto largo | Desacople con Guardia I (vuelta) |
| 14 | Sala de cámaras | Secreto, 1 x 1 | Muro de monitores | Revela el mapa del centro comercial y de la ciudad | Desacople con Guardia I |
| 15 | Pasillo de vitrinas | Pasillo, 3 x 1 | Vitrinas rotas con enemigos dentro | — | — |
| 16 | Escalera de emergencia | Pozo, 1 x 4 | Concreto y luces rojas de emergencia | — | — |
| 17 | Azotea | Vista, 1 x 1 | La ciudad ardiendo y la nave al fondo | Su puerta a la escalera se abre solo desde afuera | Doble salto (desde la ciudad) |
| 18 | Cine | Combate, 1 x 2 | Pantalla rota con el proyector aún encendido | Persiana del ducto detrás de la pantalla | Barrida |
| 19 | Ducto del cine | Acertijo, 1 x 1 | Ductos estrechos con ventiladores | Camino alternativo a la ciudad | Barrida |
| 20 | Entrada principal | Pasillo, 1 x 1 | Puertas giratorias de vidrio | Se ve la calle por el vidrio: bloques que solo se rompen corriendo | Overclock (desde la ciudad) |
| 21 | Rampa al sótano | Pasillo, 1 x 1 | Persiana eléctrica del estacionamiento | — | — |
| 22 | Estacionamiento | Combate, 3 x 1, oscuro | Auto con la alarma sonando | Jaula del montacargas cerrada | Cable de datos (vuelta) |
| 23 | Salida | Pasillo, 1 x 1 | Barrera de salida del estacionamiento | — | — |
| 24 | Calderas | Secreto, 2 x 1 | Calderas y vapor | Celda de batería; rejilla que se abre hacia la rampa | Esfera |
| 25 | Montacargas | Secreto, 1 x 1 | Jaula de carga | Atajo desde las Cavernas de magma | Cable de datos |

## Ver antes de poder

- Desde el inicio: la rejilla cian del techo (fragmento 1). Se vuelve con la cabeza dron de la ciudad.
- Desde el piso de ventas: la vitrina de la Chispa por el techo roto, el panel de fusibles de la bodega trasera y la
  boca de la tubería de las calderas.
- Desde el atrio: el neón de la joyería en la galería alta. Se llega con el doble salto.
- Desde el pasillo de vitrinas y la entrada principal: la calle detrás del vidrio.
- Desde el estacionamiento: la jaula del montacargas, cerrada desde abajo.

## Atajos y vueltas

- **Atajos dentro de la zona:** el techo roto de electrónica al piso de ventas; la puerta de la ferretería a la
  escalera de emergencia; la rejilla de las calderas a la rampa.
- **Desde otras zonas:** entrada principal (Overclock, desde la calle de la ciudad), azotea (Doble salto, desde las
  azoteas de la ciudad) y montacargas (Cable de datos, desde las Cavernas de magma).
- **Vueltas con premio:** ducto y fragmento 1 (Desacople), joyería (Doble salto), sala de cámaras (Desacople con
  Guardia I), calderas (Esfera).
- **Dos salidas a la ciudad** tras el jefe: el estacionamiento (camino principal) y el ducto del cine (Barrida).

## Ritmo del camino principal

Respiro (1) → pasillo corto (3) → centro (6) → tesoro (5) → combate alto (11) → tesoro (12) → pozo de bajada (16) →
pasillo (15) → acertijo (8) → respiro (9) → jefe (10) → respiro con historia (13) → combate (22) → salida.
Nunca hay tres salas del mismo tipo seguidas.

## Para decidir [propuesta]

- La zona crece de 32 a 42 pantallas.
- La Chispa sirve para abrir paneles de fusibles chamuscados: esto se suma a la tabla de bloqueos de la guía.
- Al vencer al jefe vuelve la luz y la zona cambia de estado, como pide la guía ("una mejora clave cambia una zona").
