# Manikin — documento de diseño (borrador 1)

Juego original de exploración y acción para Sega Genesis / Mega Drive (SGDK, C).
Todo lo marcado **[propuesta]** es idea de Claude para discutir; Edwin decide.
Lo que no está marcado sale de la idea de Edwin (16 dic 2026).

## Premisa

Una invasión alienígena arrasa la ciudad. En un laboratorio de robótica, una IA experimental
está a punto de ser destruida junto con sus servidores. En el último segundo encuentra un cable
de red que sigue conectado y escapa por él. Al otro lado de la red solo hay una cosa con cuerpo:
un maniquí robótico de exhibición en una tienda del centro comercial de enfrente.

La IA ocupa ese cuerpo, que nunca se hizo para pelear: articulaciones de plástico, batería de
tienda, una sonrisa pintada. Para sobrevivir y llegar al origen de la invasión, se va armando con
lo que encuentra: tecnología humana abandonada y piezas arrancadas a los invasores.

- **Nombre de la IA [propuesta]:** SERA (Sistema Experimental de Razonamiento Autónomo).
- **El cuerpo [propuesta]:** un maniquí "Lumen M-2" de la tienda de moda *Atelier Lumen*, modelo
  de exhibición que posa y gira solo. (La alternativa de Edwin, un robot asistente del hogar,
  sirve igual; ver "Preguntas abiertas".)
- **Tono [propuesta]:** soledad y humor seco. Ciudad vacía, luces de neón que siguen encendidas,
  anuncios que repiten ofertas a nadie. SERA comenta poco, en textos cortos de terminal.

## Pilares

1. **Un cuerpo que se arma por piezas.** Cada mejora se ve en el sprite: el maniquí empieza
   desnudo y blanco y termina como un collage de piezas humanas (grises, amarillas de obra,
   naranjas de seguridad) y alienígenas (orgánicas, verde-violeta, brillantes).
2. **La red como segundo mundo.** El cable por el que escapó SERA es la mecánica propia del
   juego (ver abajo).
3. **Exprimir la Genesis.** Dos planos con parallax por línea, paletas que cambian a mitad de
   pantalla, escenas de rotación y escala precalculadas en el PC con numpy para que la consola
   solo las reproduzca.

## El cable de red como mecánica [propuesta]

- **Tomas de red = puntos de guardado.** SERA se conecta a una toma, hace copia de sí misma y
  recarga batería. Las tomas conectadas entre sí permiten viajar rápido.
- **Salir del cuerpo.** En una toma, SERA puede dejar el maniquí y viajar por el cableado como
  un pulso de luz (sección corta en vista lateral dentro de un "cable" con su propio estilo).
  Sale en otra máquina conectada y la controla un rato:
  - **Robot aspiradora:** pasa por ductos y bajo muebles (el equivalente del género a entrar en
    pasajes estrechos, pero con un huésped distinto).
  - **Cámara de seguridad:** revela el mapa de la zona.
  - **Montacargas / ascensor / puerta automática:** abre caminos desde el otro lado.
  - **Dron alienígena dañado (tarde en el juego):** vuela por zonas imposibles.
- Mientras SERA está fuera, el maniquí queda quieto y puede ser atacado: hay que volver.
- Los invasores también usan la red: algunas zonas tienen "nodos infectados" que hay que limpiar
  para poder usar sus tomas.

## Mejoras [propuesta, nombres provisionales]

| Mejora | Origen | Qué hace | Cómo se ve en el sprite |
|---|---|---|---|
| Chispa | Humano (fuente de la vitrina) | Disparo básico de estática desde la mano | Dedos con chispas azules |
| Celda de batería | Humano | +energía máxima (se encuentran varias) | Barra del HUD más larga |
| Brazo de obra | Humano (robot de construcción) | Golpe que rompe paredes de ladrillo y cajas | Antebrazo derecho amarillo con taladro |
| Hélices de reparto | Humano (dron de mensajería) | Doble salto y caída lenta | Dos rotores en la espalda |
| Botas de carga | Humano (almacén logístico) | Pegarse y caminar por superficies metálicas marcadas | Botas negras con franjas naranja |
| Granizo | Humano (estación meteorológica antigranizo) | Cohetes que abren compuertas selladas | Tubo lanzador en el hombro |
| Refrigerante | Humano (centro de datos) | Resiste zonas de calor extremo | Mangueras azules y placas de disipador en torso |
| Lastre | Alienígena | Movimiento normal bajo el agua y en gravedad alterada | Núcleo violeta en el pecho |
| Lanza | Alienígena | Rayo cargado que atraviesa enemigos | Brazo izquierdo orgánico que brilla al cargar |
| Ancla | Alienígena | Gancho de energía que se engancha a nodos alienígenas | Cordón verde que sale de la muñeca |
| Fase | Alienígena | Atravesar barreras de energía de los invasores | El sprite parpadea con contorno verde |
| Corona de enlace | Alienígena (final) | Permite poseer máquinas alienígenas por la red | Antena orgánica en la cabeza |

Las mecánicas son las habituales del género (doble salto, rayo cargado, gancho, resistencias);
los nombres, el aspecto y la historia de cada pieza son propios.

## Zonas [propuesta]

1. **Centro comercial Atelier** (inicio): tiendas, escaleras eléctricas detenidas, vitrinas.
   Tutorial: Chispa, primera toma de red, primer viaje por el cable a una aspiradora.
2. **Laboratorio Vértice** (ruinas del lugar donde nació SERA): primeros enemigos alienígenas,
   Brazo de obra en la zona de reconstrucción.
3. **Centro de datos** (calor): servidores en llamas, Refrigerante. Mucha red, muchas tomas.
4. **Planta de agua y alcantarillas** (agua): Lastre.
5. **Puerto logístico** (contenedores, grúas, imanes): Botas de carga, Hélices de reparto.
6. **Colmena** (la nave enterrada de los invasores, gravedad alterada): Lanza, Ancla, Fase.
7. **Torre de comunicaciones** (final): los invasores usan la antena para coordinar la
   invasión; SERA tiene que entrar a su red.

Mapa interconectado en una sola pieza, con atajos que se abren con las mejoras.

## Enemigos [propuesta, primeros ejemplos]

- **Rastreadores:** drones alienígenas pequeños que patrullan en línea.
- **Asistentes infectados:** robots domésticos tomados por la red alienígena (atacan con
  aspiradoras, brazos de cocina...).
- **Esporas de hielo/fuego** según la zona.
- **Jefe de la zona 1:** el maniquí "estrella" de la vitrina principal, poseído por un
  invasor, que pelea con piezas de las otras vitrinas.

## Plan técnico

**Pantalla:** 320×224 (H40), 60 Hz NTSC (y PAL 50 Hz con lógica a paso fijo).

**Planos:** A = sala (primer plano y colisión), B = fondo con parallax por línea (tabla de
H-scroll por línea). WINDOW para el HUD.

**Paletas (4 × 16):**

| Paleta | Uso |
|---|---|
| PAL0 | Sala (plano A) |
| PAL1 | Fondo (plano B) y HUD |
| PAL2 | SERA: colores fijos de cada pieza (blanco maniquí, gris/amarillo/naranja humano, violeta/verde alienígena) |
| PAL3 | Enemigos y disparos; cambios de paleta por línea para cielos y agua |

Regla: los colores de las piezas de SERA y de los objetos son siempre los mismos en cualquier
sala (no dependen de la paleta de la sala).

**VRAM (64 KB) — presupuesto inicial:**

| Bloque | Tamaño |
|---|---|
| Tiles de la sala (plano A) | 20 KB (640 tiles) |
| Tiles del fondo (plano B) | 8 KB (256 tiles) |
| Sprites (SERA + enemigos + disparos) | 12 KB (≈384 tiles, el motor de sprites de SGDK) |
| Mapas de los planos A, B y WINDOW | 3 × 4 KB (64×32) |
| Tabla de sprites + H-scroll | ≈2 KB |
| Fuente / HUD | 3 KB |
| Libre para escenas precalculadas | resto |

**Escenas precalculadas (numpy, fuera de la consola):** la herramienta en `tools/` gira, escala
o deforma una imagen en el PC, la cuantiza a 16 colores de la Genesis, la corta en tiles 8×8,
quita repetidos y guarda cada cuadro como datos listos para DMA. La Genesis solo copia
≤ 7 KB por cuadro durante el borrado vertical. Usos previstos: entrada a la Colmena (nave
girando), viajes por el cable, el logo del título, suelos en perspectiva con desplazamiento por
línea.
Ya hay una prueba funcionando: el emblema de SERA girando en el título (`tools/precalc/emblema.py`,
ver docs/NOTAS.md).

**Cuerpo de SERA:** sprite de 32×48 compuesto por partes (cabeza, torso, brazos, piernas) para
que cada mejora cambie solo su pieza sin redibujar todos los cuadros.

**Guardado:** SRAM, 3 ranuras.

**Sonido:** XGM2. Música original (por definir quién compone).

## Preguntas abiertas para Edwin

- ¿Tienda de moda (maniquí de exhibición) o tienda de asistentes del hogar (robot humanoide)?
- ¿Nombre de la IA y del cuerpo?
- ¿Textos del juego en español, en inglés o en ambos?
- ¿Cartucho estándar (hasta 4 MB) o mapeador grande como en MegaMetroid?
