# Jefe de la zona 5: La Matriarca Basalto (Gorgona Cristalina)

Idea de Edwin (17 dic, 04:16), con su imagen de concepto (`/mnt/project-files/manikin/ref_matriarca.png`, no va al
repo). La imagen sirve de guía; la nuestra no la copia.

## Concepto

- Criatura subterránea colosal, insectoide y geológica, que despertó con la perforación del rayo: caparazón de
  obsidiana agrietada, varios ojos compuestos ámbar, pinzas excavadoras enormes que cuelgan de la bóveda, abdomen
  translúcido que brilla con magma por dentro y cristales de cuarzo cargados por el rayo.
- **Arena:** cámara abisal de dos pisos con estalactitas colosales, túneles estrechos en las esquinas de abajo y
  paredes escarpadas con cristales que dan luz. El cuerpo está incrustado en el techo y la pared del fondo.
- En la Genesis: el cuerpo del techo va como fondo prerrenderizado por tiles (plano B), y las pinzas y el núcleo como
  sprites articulados.

## Fases

1. **Emboscada desde el techo.** Colgada de la bóveda, deja caer estalactitas y dispara haces de energía que se
   refractan en sus cristales. SERA sube por las paredes con rebote y Doble salto y rompe los cristales de los
   hombros con la Lanza (rayo cargado).
2. **Derrumbe y túneles.** Sin cristales, cae al nivel medio con un derrumbe de roca incandescente y barre la sala con
   ondas sísmicas. SERA se mete en la Esfera por los túneles bajo el suelo para esquivar las embestidas. La
   **Guardia II va siempre puesta, como la Guardia I**: es pasiva y la protege del rugido sónico sin activarse
   [propuesta: el rugido aturde a SERA medio segundo con Guardia I y nada con Guardia II].
3. **Furia magmática.** La coraza se abre y deja el corazón cristalino del tórax al aire, y el piso se agrieta con
   lava. El Salto sierra rompe las rocas que tapan los disparos; se remata el núcleo con la Lanza y el Granizo antes
   de que el derrumbe final obligue a huir.

## Orden de mejoras (revisado)

| Lo que pide | Se gana en | ¿Antes del jefe? |
|---|---|---|
| Adherentes (rebote) y Granizo | 3 Base militar | Sí |
| Doble salto | 2 Ciudad | Sí |
| Esfera y Salto sierra | 4 Selva | Sí |
| Lanza | 5 Cuevas, exploradores blindados de la grieta | Sí, si la sala de los exploradores va antes de la cámara del jefe |
| Guardia II | 5 Cuevas, subestación | Sí, si la subestación va antes de la cámara del jefe |

Para que cuadre, el recorrido de la zona 5 queda: grieta (Lanza) → subestación (Guardia II) → cámara de la Matriarca.

## Recompensa y salida a la zona 6 [propuesta]

- La zona 5 ya da sus dos mejoras antes del jefe, así que la Matriarca no da una mejora nueva. Al caer suelta su
  corazón cristalino: es una **Celda** (más energía) y uno de los 12 **fragmentos de código**.
- **La huida es el paso a la zona 6.** El derrumbe final tapa el túnel principal con roca fundida (es el derrumbe que
  ya cuenta HISTORIA.md al cerrar el Nivel 5) y abre una grieta en el piso hacia los acuíferos desviados: SERA cae
  por ella a las Cuevas inundadas. Es una huida con tiempo (la lava sube por el piso) por dos o tres salas.

## Imagen fija

Primera versión (17 dic), esperando aprobación de Edwin: `docs/img/jefe_matriarca.png`, detalle en
`jefe_matriarca_detalle.png`, comparación con su imagen de referencia en `jefe_matriarca_vs_referencia.png`.

- Modelo: `tools/jefes/blender_matriarca.py` (Blender). Cefalotórax de metabolas con escamas de obsidiana talladas
  (elipsoides de pocas caras orientados por la normal), cresta de cuernos, seis ojos ámbar, quelíceros, seis patas
  clavadas en la bóveda, dos pinzas con dedos de sierra y el abdomen de magma (celdas de Voronoi con costra encima).
- Conversión: `tools/jefes/matriarca_fija.py`. Plano B = fondo aprobado de las cuevas, neutro y con resplandor de lava
  abajo, más las estalactitas del render. Plano A = cornisas (PAL3) y cuerpo (PAL1). Sprites = las dos pinzas (PAL1)
  y SERA (PAL2).
- Tiles: plano B 340, plano A 472, pinzas 143, SERA 72 = 1027 de 1147.
- Sprites: 19 de 32x32 para las pinzas; máximo 7 por línea con SERA (límite 20).
- Armado coherente (regla de Edwin): el render del cuerpo es entero, también lo que tapan las pinzas, así que mover
  una pinza nunca deja ver un hueco. El sprite de cada pinza se lleva 4 px del hombro (567 píxeles) y el contorno
  oscuro no se dibuja en la unión. `jefe_matriarca_armado.png` muestra las pinzas movidas 2 px en seis direcciones:
  ninguna unión se abre.
