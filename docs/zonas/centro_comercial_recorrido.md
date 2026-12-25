# Centro comercial en salas largas: recorrido [aprobado por Edwin, 25 dic]

Edwin pidió recorridos grandes, de metroidvania. De Super Metroid se toma la idea (salas largas, pozos altos, vueltas con
mejoras nuevas); el plano y las salas son los de SERA. Son las 25 salas de [centro_comercial.md](centro_comercial.md), con
sus cerrojos: cambia el tamaño y se agregan dos atajos.

![Recorrido aprobado](../img/recorrido_comercial.png)

Lo dibuja y lo comprueba `tools/mapa/recorrido_comercial.py`: las salas no se pisan, las conectadas se tocan, ninguna pasa
de 16 pantallas (el límite del motor) y con cada mejora siempre se puede seguir y volver a la recarga.

- **Tamaño:** de 50 a 122 pantallas. A unos 7 KB por pantalla son cerca de 0,8 MB de los 16.
- **Columnas:** el atrio (2 x 5) une todos los pisos; la escalera de emergencia (1 x 6) hace lo mismo al este.
- **Atajos nuevos:** el piso roto de juguetes cae a electrónica, y la sala de cámaras cae al pasillo de vitrinas.
- **Salas chicas a propósito:** antesala, oficina y cámaras son respiros entre salas grandes.

## Lo que SERA todavía no puede hacer

SERA empieza sin ninguna habilidad. En esta zona solo gana la Chispa y la Barrida; las demás están en zonas posteriores,
así que estos pasos se ven y no se pueden cruzar hasta volver. `recorrido_comercial.py` lo comprueba etapa por etapa.

| Etapa | Gana | Salas del centro comercial que se abren |
|---|---|---|
| Despierta | nada | 1, 3, 5, 6, 8, 11, 12, 15, 16, 20 (hasta la persiana de juguetes) |
| 1 Centro comercial | Chispa (5) | 4 Bodega trasera, por el panel de fusibles |
| 1 Centro comercial | Barrida (12) | 9 Antesala y 10 jefe, por la persiana baja |
| 1 Centro comercial | Luz, al vencer al jefe | 13 Oficina, 18 Cine y 21 Rampa; el Cine deja pasar al 19 con la Barrida |
| 1 Centro comercial | Terminal de la oficina | 22 Estacionamiento y 23 Salida a la ciudad |
| 2 Ciudad | Overclock, Doble salto, Desacople | 7 Joyería, 17 Azotea (desde la ciudad), 2 Ducto con el fragmento 1 |
| 3 Base militar | Guardia I | 14 Cámaras: la cabeza llega hasta allá y vuelve |
| 4 Selva | Esfera, Cable de datos | 24 Calderas; el 25 Montacargas se enciende al subir del magma |

**Regla al construir:** el cerrojo no basta. La sala misma tiene que impedir el paso (altura, rendija, tubería) y mostrar
con su marca qué habilidad pide. Cada sala lleva una prueba que intenta pasar sin la habilidad y no debe poder.

**Orden sugerido.** Atrio, electrónica, patio de comidas, ferretería, escalera, pasillo de vitrinas, juguetes, antesala y
jefe, sótano; al final, las salas fuera del camino. Antes del patio, donde empieza el combate, hay que aligerar la CPU.

**Sin decidir:** el tamaño de las otras 8 zonas. El mapa del mundo suma 442 pantallas y casi todas sus salas van en fila; esta
zona sirve de medida antes de tocarlo.
