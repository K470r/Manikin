# Centro comercial en salas largas: recorrido [propuesta para Edwin, 25 dic]

Edwin pidió recorridos grandes, de metroidvania. De Super Metroid se toma la idea (salas largas, pozos altos, vueltas con
mejoras nuevas); el plano y las salas son los de SERA. Son las 25 salas de [centro_comercial.md](centro_comercial.md), con
sus cerrojos: cambia el tamaño y se agregan dos atajos.

![Recorrido propuesto](../img/recorrido_comercial.png)

Lo dibuja y lo comprueba `tools/mapa/recorrido_comercial.py`: las salas no se pisan, las conectadas se tocan, ninguna pasa
de 16 pantallas (el límite del motor) y con cada mejora siempre se puede seguir y volver a la recarga.

- **Tamaño:** de 50 a 122 pantallas. A unos 7 KB por pantalla son cerca de 0,8 MB de los 16.
- **Columnas:** el atrio (2 x 5) une todos los pisos; la escalera de emergencia (1 x 6) hace lo mismo al este.
- **Atajos nuevos:** el piso roto de juguetes cae a electrónica, y la sala de cámaras cae al pasillo de vitrinas.
- **Salas chicas a propósito:** antesala, oficina y cámaras son respiros entre salas grandes.

**Orden sugerido.** Atrio, electrónica, patio de comidas, ferretería, escalera, pasillo de vitrinas, juguetes, antesala y
jefe, sótano; al final, las salas fuera del camino. Antes del patio, donde empieza el combate, hay que aligerar la CPU.

**Sin decidir:** el tamaño de las otras 8 zonas. El mapa del mundo suma 442 pantallas y casi todas sus salas van en fila; esta
zona sirve de medida antes de tocarlo.
