# Jefe del centro comercial: La Estrella del Escaparate [propuesta, Edwin decide]

Pedido de Edwin (17 dic): jefes enormes y súper fluidos. Antes de que salga el jefe, una escena muestra cómo algo
empieza a poseerlo todo y arma un jefe gigante. A medida que SERA le dispara, va perdiendo partes hasta caer.

Muestra: `tools/jefes/estrella.py` (piezas 3D en `estrella_partes.py`, trazador de luz `sdf.py`, todo con numpy).
Deja un vídeo de 620 cuadros a 60 por segundo (10,3 s), un GIF a 30 y una hoja con 8 momentos
(`docs/img/jefe_estrella_hoja.png`).

## Quién es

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

**Cuerpo en el plano B** (prioridad alta), 28 x 24 tiles. Se mueve entero con el scroll vertical (respira) y se
inclina con el scroll por línea: cada línea se corre un poco más que la de abajo. Moverlo cuesta cero tiles por
cuadro, así que va a 60.

**Fondo en el plano A** con prioridad baja (queda detrás del cuerpo) y **piso en el plano A con prioridad alta**
(queda delante). Así el cuerpo se inclina sin arrastrar el fondo y el montón puede subir desde debajo del piso.

**Brazos como sprites**: cada tramo de escalera y cada mano están precalculados en 64 ángulos y se ensamblan con
cinemática inversa de dos huesos (hombro, codo, mano). La posición se mueve los 60 cuadros; el dibujo de cada brazo
se renueva en cuadros alternos (el izquierdo en los pares, el derecho en los impares).

**Armado:** el montón sube con el scroll vertical del plano B. El cuerpo aparece reescribiendo el plano B fila a
fila detrás de la línea magenta (una fila de tiles cada 3 cuadros, menos de 1 KB de DMA). La corona baja como
sprite y, al encajar, se escribe en el plano B.

**Partes que se sueltan:** la corona sale del plano B (se reescriben sus tiles) y pasa a ser un sprite que cae con
32 dibujos de giro precalculados. Las piezas del brazo usan los mismos 64 ángulos que ya están en la ROM. Los
pedazos y chispas son sprites de 8 x 8.

**Núcleo, neón, destellos y posesión:** cambios de paleta (cero tiles).

**Temblores:** scroll vertical de los dos planos.

## Presupuesto

| Cosa | Tiles de VRAM | DMA por cuadro |
|---|---|---|
| Cuerpo entero (plano B) | 402 distintos (417 con dibujo) | 0 (solo al armarse o perder partes) |
| Fondo de la tienda (plano A) | 297 distintos | 0 |
| Brazos: 2 tramos + mano por brazo, 6 piezas | estimado al recortar cada ángulo a su caja: hasta 36 por pieza, 216 | un brazo por cuadro, 3,4 KB |
| SERA | 72 | 2,3 KB |
| Corona suelta | 45 | 1,4 KB cada 2 cuadros |
| Disparos, chispas, polvo | unos 16 | 0 |
| **Total** | **unos 1050** (cabe en los ~1147 libres) | **unos 6,4 KB** (de 7,2 KB) |

ROM: 64 ángulos x (tramo 64x64 + mano 48x48) = unos 200 KB sin comprimir; el cuerpo en sus tres estados, unos
40 KB. Cabe sin problema en los 16 MB del mapeador SSF2.

Paletas: PAL0 fondo; PAL1 cuerpo (11 colores fijos + 2 del núcleo + 2 del neón que laten); PAL2 SERA; PAL3 brazos,
maniquí chico y piezas sueltas.

## Arena

Vitrina principal (10) del diagrama, 1 x 2 pantallas: la pelea es con la cámara fija en la pantalla de abajo; la de
arriba es el segundo piso de donde cuelga el letrero que baja como corona.

## Regla para todos los jefes

Ver DISENO.md: todos los jefes son enormes y fluidos (60 cuadros por segundo), se arman en una escena antes de la
pelea y pierden partes a medida que se les dispara.
