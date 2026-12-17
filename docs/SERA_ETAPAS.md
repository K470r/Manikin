# Etapas de SERA [rechazada por Edwin, 17 dic]

> Edwin, 17 dic: no se rehace a SERA. Se queda el sprite actual con contorno gris y las mejoras se dibujan sobre
> él (hombreras más grandes, arma más grande, cuchillas en el giro), un poco más sucia y abollada con cada nivel.
> Ver "Sprite de SERA y sus mejoras" en DISENO.md. Lo de abajo queda solo como registro.

Idea de Edwin (17 dic): ver en qué se convierte la IA maniquí, cada vez más fuerte pero más sucia. Imagen fija para
aprobar antes de hacer sprites: `docs/img/sera_etapas.png` (arriba en 3D, abajo como sprite de la Genesis de 64x72
con 15 colores, ampliado 3 veces).

| Etapa | Zona | Cómo se ve |
|---|---|---|
| 1. Despertar | Centro comercial | Maniquí de prueba limpio: carcasa crema, rótulas negras, visor y núcleo cian. |
| 2. Rayada | Ciudad destruida | El mismo maniquí con rayones y polvo; el antebrazo derecho ya es el cañón. |
| 3. Blindada | Base militar | Placas militares grises sobre una musculatura de cables cian, hollín. |
| 4. Embarrada | Selva y cuevas | Barro, la hombrera derecha arrancada (se ven los cables), placas gastadas. |
| 5. Quemada | Magma y núcleo abisal | Quemaduras, placas que faltan, venas cian en todo el cuerpo y una gabardina rota. |

Cómo se hace: `tools/sera/blender_etapas.py` arma las cinco con el androide por piezas (`tools/art3d/androide.py`)
y deja la hoja en 3D y un render de cada una con cámara ortográfica; `tools/sera/etapas_hoja.py` pasa cada una a
sprite de la Genesis y arma la hoja.

En el juego: cada etapa es un juego de cuadros distinto que se carga al cambiar de zona (las placas que faltan y
la suciedad no se pueden lograr solo con la paleta). La paleta PAL2 sigue siendo de SERA, y el cian puede pasar a
otro color con cada traje.

Pendiente de Edwin: si aprueba las etapas, cuántas son (cinco o una por zona) y si la gabardina es de la etapa 5 o
la recoge antes.
