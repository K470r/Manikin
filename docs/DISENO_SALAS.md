# Guía de diseño de salas de SERA (metroidvania)

Referencias de ambiente: Super Metroid y Castlevania: Symphony of the Night. Se toman las ideas de diseño, nunca las salas, tamaños, tablas ni formas exactas.

## 1. Principios
1. **Ver antes de poder.** Cada zona enseña algo que aún no se alcanza: una mejora tras un vidrio, una cornisa alta, un ducto estrecho, un camino al otro lado del magma. El jugador recuerda y vuelve.
2. **Cada bloqueo es una pregunta y cada mejora su respuesta.** Los obstáculos se leen de un vistazo (color, forma, textura propia) y siempre son los mismos para la misma mejora en todo el juego.
3. **Atajos que cierran el círculo.** Al final de un tramo, una puerta de un solo sentido, un ascensor o una pared que se rompe desde el otro lado devuelve al jugador cerca de la sala de recarga. Nunca obligar a repetir un camino largo vacío.
4. **Salas con personalidad.** Cada sala tiene un hito que la identifica (escalera eléctrica caída, letrero de neón, tanque volcado, árbol hueco gigante, fuente congelada en magma). Si dos salas se pueden confundir, a una le falta su hito.
5. **Ritmo.** Alternar tipos: pozo vertical, pasillo largo, sala de combate, sala de acertijo, respiro (recarga, mapa, vista amplia). Nunca tres salas iguales seguidas.
6. **Recovecos en todas partes.** Muros con grietas, techos falsos, plataformas que solo se ven con el dron, huecos bajo el piso para la esfera. Un secreto debe tener una pista visible (grieta, tile un poco distinto, enemigo que entra por un hueco, goteo).
7. **Antesala del jefe.** Sala tranquila con recarga o guardado justo antes, y una puerta que se distingue.
8. **Vistas.** De vez en cuando una sala ancha que deja ver la zona entera o la siguiente (la nave al fondo, la grieta que baja), para orientar y motivar.

## 2. Tipos de sala (tamaño en pantallas de 320x224)
| Tipo | Tamaño típico | Uso |
|---|---|---|
| Pozo vertical | 1 x 3 a 1 x 8 | Columna vertebral de la zona; puertas a varios niveles, cada una a otra rama |
| Pasillo | 3 x 1 a 6 x 1 | Correr, overclock, enemigos en oleada |
| Centro (hub) | 2 x 2 a 3 x 3 | Muchas puertas; se vuelve aquí con cada mejora nueva |
| Acertijo | 1 x 1 a 2 x 2 | Usar bien una mejora (dron, cable, esfera) |
| Tesoro | 1 x 1 | Mejora o secuencia de código; se ve desde otra sala antes |
| Respiro | 1 x 1 | Recarga, mapa, guardado |
| Jefe | 1 x 1 a 2 x 2 | Arena con forma propia |

Una zona sana: 1 o 2 centros, 2 o 3 pozos, la mitad de las salas de 1 o 2 pantallas, y unas pocas salas grandes memorables.

## 3. Lo que enseña Super Metroid (cómo se siente, no cómo está hecho)
- La primera zona ya muestra puertas y huecos que no se pueden usar; volver con mejoras convierte la zona inicial en otra.
- Pozos verticales enormes que conectan todo y se recorren muchas veces.
- Una mejora clave cambia una zona entera de estado (la energía vuelve, el agua deja de frenar).
- Las paredes y bloques secretos tienen reglas fijas; el jugador aprende a sospechar.
- El mapa guía sin decir qué hacer: salas grises sin visitar, marcas de objetos.

## 4. Lo que enseña Symphony of the Night
- Un solo mundo conectado en forma de red, no de línea: muchas salas tienen dos o tres salidas.
- Salas largas con varias alturas (piso, cornisas, techo) por las que se pasa distinto según las mejoras.
- Hitos memorables en cada área y atajos frecuentes (puertas que se abren desde un lado, teletransportes).
- Recompensas pequeñas por explorar en casi todas las salas, y porcentaje de mapa como meta.

## 5. Bloqueos de SERA (cada mejora con su lenguaje visual)
| Mejora | Obstáculo que abre | Cómo se lee |
|---|---|---|
| Cabeza dron | Ductos y rejillas altas, interruptores lejanos | Rejilla de ventilación con luz cian |
| Cable de datos | Techos con riel o conector, abismos | Riel metálico con conector en el techo |
| Esfera | Túneles de 1 tile, tuberías | Boca de tubería oscura |
| Barrida | Rendijas bajas bajo persianas o escombros | Persiana metálica a media altura |
| Overclock | Bloques que solo se rompen a gran velocidad, pasillos largos | Bloques con grietas en chevron |
| Salto sierra | Bloques de escombro frágil, enemigos con escudo | Escombro con varillas a la vista |
| Rebote en pared | Pozos estrechos sin plataformas | Pared lisa doble |
| Doble salto (solo girando) | Cornisas un poco más altas que el salto giratorio | Cornisa con marca amarilla de seguridad |
| Lastre (agua) | Cuevas inundadas a velocidad normal | Agua que frena |
| Refrigerante (magma) | Magma y salas calientes | Ondas de calor, daño continuo |
| Gravedad | Núcleo abisal, zonas con gravedad rara | Escombros flotando |

## 6. Ejemplos para el centro comercial (primera zona)
- **Bodega de recarga (inicio).** 1 x 1. SERA despierta; salida a la derecha. Detrás de los maniquíes se ve un ducto con rejilla cian (dron, se vuelve mucho después) con una secuencia de código.
- **Atrio colapsado (centro).** 2 x 3. Cuatro pisos con barandas rotas y escaleras eléctricas caídas como rampas. Puertas en cada piso a distintas alas. El piso más alto se ve pero solo se llega con cable o doble salto. Hito: el gran letrero colgante del centro comercial a medio caer.
- **Pasillo de vitrinas.** 4 x 1. Para correr; vitrinas rotas con enemigos dentro. Al final, bloques de grieta en chevron (overclock) que llevan a un atajo hacia el atrio.
- **Cuarto de servicio.** 1 x 2. Persiana a media altura (barrida) y tubería al sótano (esfera). Primer acertijo sencillo.
- **Estacionamiento subterráneo.** 3 x 2, oscuro, con columnas. Enlace a la ciudad y un auto con la alarma sonando como hito.
- **Azotea.** Vista amplia de la ciudad ardiendo y la nave al fondo: orientación y motivación. Su puerta se abre desde dentro (atajo).

## 7. Reglas para las tareas
- Antes de construir una zona, dibujar su diagrama de conexiones: salas, puertas, qué mejora pide cada paso, qué se ve antes de poder y qué atajo cierra cada vuelta.
- Cada sala lleva en su nota: tipo, tamaño, hito, secreto y su pista, mejoras que usa.
- Las secuencias de código (final bueno) van en recovecos exigentes, repartidas por todas las zonas, más o menos una o dos por zona.
- Probar cada sala jugándola: se tiene que poder salir de ella siempre (no quedar atrapado sin la mejora).
