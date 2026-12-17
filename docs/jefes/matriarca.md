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

Tercera versión (17 dic). Edwin rechazó la segunda: "parece una langosta, no quiero una langosta porque se ve muy
terrícola, quiero que se vea alienígena como mi dibujo". Se rehízo la silueta siguiendo su dibujo:
- Sin pinzas: dos patas raptoras de mantis (fémur, nudo, tibia plana con fila de dientes y una hoz curva al final;
  la de arriba lleva dos garfios). Son los sprites (antes eran las pinzas).
- Cabeza ancha en cuña de escamas en capas, ceja de escamas levantadas, racimo de seis ojos ámbar (dos grandes) en
  cuencas oscuras, cuatro colmillos curvos con diente y dos palpos con garfio.
- Tórax de cinco anillos con su banda de escamas; cinco patas de nudos gruesos clavadas en la bóveda y dos que se
  arquean a la derecha y bajan con garfio.
- Cola de tres anillos que baja del tórax a un saco de magma grande: celdas que arden distinto, escamas sueltas de
  obsidiana en la mitad derecha y espinas en el borde. Collar de cristales bajo el tórax y corona en el lomo.
- Armado: las metabolas dejan la piel al 68 % del tamaño dado; ahora el modelo lo corrige (la piel queda al 88 % del
  radio) y escamas (93 %), cristales (85 %) y ojos quedan encajados, nada flota.
- Tiles: plano B 340, plano A 596, hoces 95, SERA 72 = 1103 de 1147. Sprites: 14 de 32x32, máximo 6 por línea con
  SERA. Ancla: 420 píxeles del hombro dentro del sprite. La hoja de armado (hoces movidas 2 px) no abre huecos.

Segunda versión (17 dic), más cerca del dibujo de Edwin, como él pidió ("Acércala a mi dibujo"):
- Cristales: 13 racimos en el cuerpo (corona en los hombros, fila por el lomo y collar colgando bajo el tórax), todos
  nacen dentro del cuerpo (base al 85 % del radio, crecen por la normal), y 16 en las cornisas y las paredes.
- Cueva cálida: el plano B de las cuevas pasa a café con halos ámbar alrededor de los cristales y lava abajo; dos
  bocas de túnel en las esquinas (la Esfera entra por ahí en la fase 2). Los cafés oscuros se corrigen para que la
  Genesis no los redondee a granate ni a verde oliva.
- Obsidiana con más grietas encendidas; abdomen de magma mucho más grande (unos 3.5 m de saco) y brillante, con
  placas de costra más chicas para que el magma se vea.
- Tiles: plano B 380, plano A 530, pinzas 143, SERA 72 = 1125 de 1147. Armado: igual que antes, sin huecos.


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
