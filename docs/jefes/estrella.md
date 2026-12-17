# Jefe del centro comercial: La Estrella del Escaparate [propuesta, Edwin decide]

Pedido de Edwin (17 dic): jefes enormes y súper fluidos. Antes de que salga el jefe, una escena muestra cómo algo
empieza a poseerlo todo y arma un jefe gigante. A medida que SERA le dispara, va perdiendo partes hasta caer.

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
