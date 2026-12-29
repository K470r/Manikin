# Jefe del centro comercial: La Estrella del Escaparate [propuesta, Edwin decide]

Pedido de Edwin (17 dic): jefes enormes y súper fluidos. Antes de que salga el jefe, una escena muestra cómo algo
empieza a poseerlo todo y arma un jefe gigante. A medida que SERA le dispara, va perdiendo partes hasta caer.

**Quinta versión, limpia (17 dic):** Edwin pidió limpiar atrio y manos. El atrio usa dos paletas hechas a mano con
las rampas de su dibujo (concreto beige y gris tibio con óxido; pizarra, vidrio y cielo gris azul), sin los grises
que en la Genesis se van a rosado, y sin motas sueltas. Las manos tienen todos sus tiles (113) y sin puntitos.
Medido: atrio 625, androide 330, antebrazos 113 y SERA 72 = 1140 de 1147.

**Quinta versión (17 dic): dibujos de Edwin en dos planos.** Edwin redibujó el atrio destruido (plano A, fondo) y el
androide (plano B, jefe). Igual que la Matriarca: el androide va en el plano B con prioridad alta y el atrio en el
plano A con prioridad baja; los tiles del atrio que el androide tapa enteros quedan vacíos. Los dos antebrazos con sus
manos son sprites (15 de 32x32) que se llevan 4 px del codo para que no se abra hueco al moverlos. Medido: atrio 660,
androide 330, antebrazos 80 y SERA 72 = 1142 de 1147. Imagen: `docs/img/jefe_centro.png` (y `_planos`, `_armado`,
`_detalle`, `_vs_referencia`).

**Cambios de Edwin (17 dic, cuarta versión):** visor en la cabeza con luz, sin la gabardina y un fondo que se reconozca
como centro comercial. Hecho: visor de casco con marco negro y una ranura roja que brilla; pistones hidráulicos en
brazos y piernas; locales con letreros (MODA, JUGUETES, CAFE, ELECTRO, ZAPATOS, LIBROS), neones que aún prenden,
vitrinas con repisas, cajas y maniquíes de verdad (uno caído), cartel de OFERTAS colgando, palmera seca en su macetero,
banca, directorio con la pantalla prendida y un carrito. PAL3 del fondo ahora lleva los colores de los letreros y los
neones; los rojos del visor y los neones no se aclaran al pasar a la Genesis para que no se quemen a blanco.
Medido: fondo 300 tiles, cuerpo 160, brazos 66 y SERA 72, unos 600 de 1147.

**Tercera versión (17 dic): androide gigante en el centro comercial abandonado.** Edwin mandó una imagen
de referencia (androide enorme de placas blancas gastadas, musculatura de cables rojos que brilla entre las placas,
gabardina rota, cable que chispea en el piso, centro comercial abandonado con luz dura desde arriba) como dirección de
arte del jefe y de cómo cambia SERA. No se copia la imagen: se toma el tono (oscuro, sucio, con volumen y mucho
detalle mecánico).

- Escena 3D: `tools/jefes/blender_estrella2.py`. El jefe es el androide por piezas de `tools/art3d/androide.py`
  (el mismo armado de SERA) a 4,6 m y algo más ancho que una persona: placas partidas con canto duro, mugre y
  chorreado, haces de cables rojos entre las placas, gabardina rota y un cable suelto que chispea. Centro comercial:
  piso sucio con charcos, escombros, papeles, vidrios y maleza; locales con las cortinas metálicas a medio bajar;
  entrepiso con baranda de vidrio y pendones rotos; escalera mecánica detenida; el letrero ESTRELLA colgando torcido;
  polvo en el aire para que se vea la luz de las claraboyas.
- Paso a la Genesis: `tools/jefes/estrella2_fija.py`. PAL1 del jefe a mano (8 grises neutros, 2 marrones de la
  gabardina, 5 rojos); el fondo usa PAL0 y PAL3 a mano. Medido: fondo 199 tiles, cuerpo 185, brazos 67 y SERA 72:
  unos 520 de los 1147 que hay.
- Imágenes: `docs/img/jefe_estrella_genesis.png` (pantalla de la Genesis a 3x), `..._genesis_detalle.png` (recorte a
  4x) y `jefe_estrella_render.png` (render antes de pasar a la Genesis).
- Versiones anteriores: maniquí liso sobre vitrinas y televisores (`blender_estrella.py`, `estrella_fija.py`) y la
  de campos de distancia (`estrella.py`, `estrella_partes.py`, `sdf.py`). Quedan solo como referencia.

## La pelea (aprobada por Edwin el 29 dic 2026)

Hoja de poses: `docs/img/jefe_centro_poses.png` (`tools/jefes/centro_poses.py`). Reemplaza la secuencia de abajo, que es de la
versión con corona de letrero.

- **Se arma:** se va la luz, los cables bajan sobre el maniquí estrella, una línea roja sube dejando el cuerpo y se enciende el visor.
- **Ataques, todos con aviso:** rayo del visor que barre el piso (línea fina antes); puñetazo izquierdo, con el antebrazo que sale
  disparado sujeto por sus cables y levanta una onda (levanta el brazo antes); televisor lanzado con la derecha (lo arranca de la
  espalda antes), que se puede romper a disparos.
- **Pierde partes:** los codos sueltan los antebrazos, en cualquier orden, y con cada uno se va su ataque; el visor suelta la cabeza.
  Sin brazos ni cabeza se abre el televisor del pecho y queda el núcleo, que dispara a ciegas en abanico.
- **Cae** de rodillas entre explosiones. Vuelve la luz y se abren las puertas que la piden.
- **En la consola:** cuerpo en el plano B, solo con desplazamiento e inclinación por línea; antebrazos girados desde el codo como
  sprites; daños cambiando unos pocos tiles. El atrio baja a 478 tiles para dejar sitio a los brazos, disparos y restos. Medidas:
  [TECNICA_MUNDOS.md](../TECNICA_MUNDOS.md), sección 29.

## Quién es

(Esta sección y la secuencia de abajo son de la versión anterior; se rehacen cuando Edwin apruebe la imagen nueva.
La idea sigue: el maniquí estrella poseído crece y se arma, y pierde partes a medida que SERA le dispara.)

El maniquí estrella de la vitrina principal, poseído por el invasor, se arma con lo que tiene alrededor:
- **Base:** las vitrinas de la tienda, rotas y apiladas.
- **Torso y cabeza:** crecen a partir del maniquí; el núcleo alienígena (magenta) late en el pecho y le salen venas
  por la carcasa.
- **Corona:** el letrero colgante del centro comercial, con su tubo de neón, encajado sobre la cabeza.
- **Alas:** esquirlas de vidrio de las vitrinas que flotan detrás de los hombros.
- **Brazos:** dos tramos de escalera eléctrica por brazo (con peldaños y pasamanos), terminados en manos de maniquí.

Mide 224 x 192 píxeles solo el cuerpo (70 % del ancho de la pantalla); con los brazos ocupa la pantalla entera.
SERA mide 64 x 72 a su lado.

## Secuencia (cuadros a 60 por segundo)

| Cuadros | Qué pasa |
|---|---|
| 0 a 72 | El maniquí estrella está en su vitrina iluminada. Desde el cuadro 30 las luces de la tienda parpadean en magenta y el maniquí se tiñe: algo lo está poseyendo. |
| 72 a 122 | Revienta el vidrio de la vitrina. El maniquí flota hasta la altura del pecho y las vitrinas rotas suben desde el piso y se apilan. |
| 122 a 188 | Una línea magenta sube desde el montón: debajo de ella aparece el cuerpo gigante (torso, alas, cabeza). Al pasar por el pecho, el maniquí chico se funde y es el núcleo. |
| 188 a 214 | El letrero cae desde arriba, rebota y se encaja como corona; se enciende el neón. |
| 214 a 252 | Los brazos de escalera se despliegan desde los hombros. |
| 252 | Rugido: destello magenta y temblor. Empieza la pelea. |
| 262 a 440 | SERA entra y dispara a la corona. Cada impacto hace parpadear al jefe en blanco. El brazo izquierdo sube y golpea el piso (cuadro 370): la onda corre por el piso y SERA la salta. |
| 440 | La corona se suelta, cae girando y se hace pedazos contra el piso (vidrio, metal y chispas de neón). El neón de la cabeza queda apagado. |
| 440 a 528 | SERA dispara al hombro izquierdo. |
| 528 | El brazo izquierdo se suelta: los dos tramos y la mano caen girando, rebotan y quedan en el piso. El jefe se inclina hacia el lado que perdió. |

Partes que se pierden en la pelea completa (propuesta): corona, brazo izquierdo, brazo derecho, alas y cabeza; al
final queda el núcleo expuesto. Cada parte perdida cambia sus ataques (sin corona deja de lanzar ráfagas de neón,
sin un brazo barre solo con el otro, sin cabeza dispara a ciegas desde el núcleo).

## Cómo se ve enorme y fluido en la Genesis

El render sale en capas y cada una va a su lugar en la consola:

| Capa | Dónde va | Qué lleva |
|---|---|---|
| Tienda | Plano A, prioridad baja | locales, pilares, techo, piso |
| Cuerpo | Plano B, prioridad alta | torso, cabeza, letrero-corona, montón de vitrinas y televisores |
| Brazos | Sprites | hombro, brazo, antebrazo y mano de cada lado |
| SERA | Sprites (PAL2) | la jugadora |

- **Cuerpo en el plano B:** respira e inclina con el scroll vertical y el scroll por línea (cero tiles por cuadro,
  60 cuadros por segundo).
- **Brazos como sprites** precalculados por ángulo desde la misma escena 3D y movidos con cinemática de dos huesos.
- **Armado y partes que se sueltan:** igual que en la propuesta anterior (el plano B se reescribe por filas detrás de
  la línea magenta; la corona y los brazos pasan a sprites al soltarse).
- **Núcleo, grietas, neón y estática:** cambios de paleta (cero tiles).

## Presupuesto medido en la imagen fija

| Cosa | Tiles distintos |
|---|---|
| Tienda (plano A); los tiles tapados por el cuerpo no se guardan | ~260 |
| Cuerpo (plano B) | ~420 |
| Brazos (sprites) | ~100 |
| SERA | 72 |
| **Total** | **~850** de ~1147 libres |

Paletas:
- **PAL0 (tienda fría):** rampa de 8 grises + local azul + ropa roja y verde. Hecha a mano: con solo 8 niveles por
  canal, el agrupado automático teñía los tonos suaves (paredes moradas o verdes).
- **PAL3 (tienda cálida):** la misma rampa de grises + local ámbar + grises cálidos (un malva daba manchas). Compartir los grises
  evita costuras entre tiles vecinos de paletas distintas.
- **PAL1 (jefe):** fibra crema, grietas y núcleo magenta, pantallas. La fibra usa solo PAL1 (si elige entre
  paletas salen parches); el montón elige entre PAL1 y PAL0, que le da grises y vidrio azulado.
- **PAL2:** SERA.

Lo oscuro se levanta antes de pasar a la Genesis (exposición y curva): las sombras muy oscuras caen todas en uno o
dos niveles y se ven sucias.

## Arena

Vitrina principal (10) del diagrama, 1 x 2 pantallas: la pelea es con la cámara fija en la pantalla de abajo; la de
arriba es el segundo piso de donde cuelga el letrero que baja como corona.

## Regla para todos los jefes

Ver DISENO.md: todos los jefes son enormes y fluidos (60 cuadros por segundo), se arman en una escena antes de la
pelea y pierden partes a medida que se les dispara.

## Fondo con sombreado tipo cómic (17 dic, RECHAZADO por Edwin: "parece del juego de los Simpsons")

Edwin aprobó el jefe de la cuarta versión (visor rojo, sin capa), pero el fondo se veía casi todo gris y sin formas:
el render fotográfico bajado a pocos colores junta los tonos medios en grises y el tramado borra las formas. Se rehízo
solo el fondo con cuatro técnicas (propuesta que Edwin aprobó):

1. **Sombreado tipo cómic con contorno.** `tools/jefes/blender_comic_fondo.py` arma el centro comercial y Blender
   calcula cuatro pasadas exactas a 320 x 224, sin suavizado: clase de material, luz (todo blanco mate con un sol de
   costado y las luces de las tiendas), profundidad y normal. `tools/jefes/estrella_comic_fija.py` da a cada clase de 1
   a 4 tonos planos según la luz (relativa a la cara iluminada típica de esa clase, con mediana 3x3 para quitar el
   grano) y dibuja un contorno de 1 píxel en siluetas, bordes entre materiales y pliegues. Sin tramado.
2. **Paletas a mano** en niveles de la Genesis: sombras azul violeta, luz cálida ámbar en las vitrinas, neón rosado,
   cian, amarillo y verde, cielo de noche azul con luna. El contorno es el mismo violeta casi negro en todas.
3. **Cambio de paleta por franja**: una interrupción horizontal en la fila 72 cambia PAL0. Arriba, PAL0 del techo
   (cielo, nubes, luna, vigas, vidrios y baranda); abajo, PAL0 de la estructura (columnas, entrepiso, persianas,
   escalera, piso). PAL3 (tiendas, maniquíes, letreros y pendón) es la misma en toda la pantalla. Cada tile usa la
   paleta que cubre más píxeles. El fondo usa 41 colores distintos de 45.
4. **Piezas modulares.** Cámara ortográfica de frente, 1 m = 40 px, y todo múltiplo de 0,2 m cae en borde de tile:
   columnas cada 2,8 m, parantes del techo cada 1,6 m, postes de la baranda cada 0,8 m, baldosas de 0,8 m y lamas de
   persiana iguales dan los mismos tiles. El cielo va en franjas horizontales con pocas nubes grandes por la misma razón.

Qué se ve: fachada de vidrio del atrio con cielo de tormenta, luna y dos vidrios rotos; pendón "OFERTAS 70%" colgando;
lámparas colgantes; baranda de vidrio del entrepiso; locales JUGUETES (amarillo), MODA (rosado, detrás del jefe) y CAFE
(verde, cerrado), con vitrinas iluminadas, maniquíes, repisas con cajas y reflejos en el vidrio; columnas; escalera
mecánica detenida a la derecha; palmera seca en maceta y escombros; piso de baldosas.

El jefe es el aprobado (capas de `blender_estrella2.py`), ahora sin tramado y con contorno negro de 1 píxel para que
vaya con el fondo. SERA es su sprite de siempre.

Medido: fondo 585 tiles (615 sin contar los que tapa el jefe del todo), cuerpo 155, brazos 65 y SERA 72: unos 877 de
1147. Colores: 41 en el fondo (dos PAL0 por franja y PAL3), 15 del jefe (PAL1) y 15 de SERA (PAL2).

Imágenes: `docs/img/jefe_estrella_comic_genesis.png` (pantalla a 3x), `jefe_estrella_comic_detalle.png` (recorte a 4x)
y `jefe_estrella_comic_fondo.png` (solo el fondo).

Uso: `python3 tools/jefes/blender_comic_fondo.py /tmp/comic 32` (unos 10 segundos) y
`python3 tools/jefes/estrella_comic_fija.py /tmp/comic DIR_CAPAS_JEFE salida.png`.

## Fondo en estilo realista (17 dic, tercera versión del fondo, para aprobar)

Edwin rechazó el cómic de colores planos. Ahora el fondo es el atrio de la zona 1 tal como él lo aprobó
(tools/realista/zona_comercial.py) y el jefe se separa con luz y contraste:

- Plano B: el atrio aprobado (balcones, tiendas, tragaluz), más oscuro (66 %), un poco menos saturado y frío.
- Plano A: el piso del pasillo de la zona 1 y el cuerpo del jefe.
- El jefe: luz de borde fría desde arriba a la izquierda y rosada a la derecha, sombra suave sobre el fondo
  alrededor de la silueta y contorno oscuro de 1 píxel. El visor y las venas rojas quedan encendidos.
- Tramado solo en degradados suaves (conv acepta la fuerza de la trama por píxel); nunca sobre bordes.
- Medido: plano B 454 tiles, plano A 262, brazos 74, SERA 72 = 862 de 1147.
- Imágenes: docs/img/jefe_estrella_realista.png y jefe_estrella_realista_detalle.png.
- Script: tools/jefes/estrella_realista_fija.py (usa las capas de blender_estrella2.py y los renders de la zona 1).

