# Historia de SERA - Manikin

Escrita por Edwin (16 dic 2026) y ajustada el 17 dic con sus decisiones:

- **Nueve zonas, con la selva.** La selva tiene su propia historia y secuencia de eventos, entre la base militar y
  las cuevas (es el camino hacia la grieta).
- **Los nombres son los del mapa:** Cavernas de magma (antes "Fosa Magmática / El Manto") y Núcleo abisal (antes
  "Núcleo Terrestre").
- **Las mejoras de cada nivel son las del mapa** ([DISENO.md](DISENO.md), "Mejoras por zona"). Donde el texto
  original nombraba otra pieza, se cambió para que cuadre (el Salto Sierra pasa a la selva).
- **El despertar:** el maniquí de pruebas estaba en su pedestal de recarga, conectado a la red de la tienda. La
  chispa del cable lo despierta ahí, y el juego arranca en la estación de recarga.
- **Dos finales**, según los fragmentos de código encontrados (ver el final de este documento).
- **Jefes enormes en dos planos (Edwin, 17 dic):** el fondo de la sala va en el plano A y el jefe en el plano B,
  con sus piezas sueltas (brazos, cuellos, misiles) como sprites. Edwin redibujó cada jefe en esas dos imágenes y
  están en `art/edwin/`.

El texto original de Edwin está en el historial del repositorio (commit c06505a).

---

La historia se desarrolla como un viaje de adaptación física y descenso táctico, donde la IA pasa de habitar un
cuerpo frágil e improvisado a transformarse en una máquina de guerra capaz de sobrevivir a temperaturas extremas y
penetrar el blindaje de la Nave Nodriza (Nivel 9) en el corazón del planeta.

## Nivel 1: Centro comercial (Supervivencia e Improvisación)

- **Dónde empieza:** en la estación de recarga de la tienda. El maniquí de pruebas sigue en su pedestal, enchufado a
  la red del local; la chispa del cable lo despierta ahí mismo.
- **Lo que piensa la IA:** "Este cuerpo es frágil y lento, diseñado solo para exhibir ropa. Si salgo así a la
  superficie, la primera patrulla alienígena me reducirá a chatarra. Necesito reforzar mis articulaciones y encontrar
  una herramienta ofensiva básica antes de buscar ayuda."
- **Qué hace y qué consigue:** Recorre las tiendas de electrónica, ferretería y juguetes/deportes entre los
  escombros. Usa motores de electrodomésticos para aumentar su torque y velocidad, placas metálicas de vitrinas como
  blindaje ligero y piezas industriales para fabricar su primer proyectil o brazo-herramienta. **Mejoras: Chispa (el
  disparo) y Barrida.**
- **Cómo es el nivel (aprobado por Edwin, 17 dic 14:33; hoja completa en
  [zonas/centro_comercial_salas.md](zonas/centro_comercial_salas.md)):**
  - *Los invasores todavía no saben que SERA existe.* Recorren el centro comercial a oscuras limpiando cualquier
    aparato con inteligencia.
  - *Enemigos:* el Rastreador (dron que barre el piso con un haz y llama refuerzos), el Roedor de cables (bicho que
    se come la electrónica), el Maniquí poseído (un maniquí igual a SERA pero oscuro, tomado por un parásito
    invasor), la Vaina centinela (torreta orgánica en la pared que escupe esporas) y el Soldado de asalto, el primer
    invasor armado. Las imágenes fijas se están rehaciendo con más detalle, como pidió Edwin.
  - *Obstáculos:* cables pelados y charcos electrificados, escaleras eléctricas caídas, la persiana que sube y baja,
    el ventilador del ducto, el vapor de las calderas y el estacionamiento a oscuras, donde solo alumbran los faros
    de un auto con la alarma sonando.
  - *Objetos:* la Chispa en la tienda de electrónica y la Barrida en la ferretería; celdas de batería en la joyería y
    en las calderas; el fragmento de código 1 en el ducto de ventilación y el 2 en la sala de cámaras.
  - *Guardado y mapa:* pedestales de recarga en la bodega de recarga, la antesala del jefe y la oficina de
    seguridad. El mapa es el directorio "Usted está aquí" de la bodega trasera, que se enciende con la Chispa; la sala
    de cámaras suma el mapa de la ciudad.
- **Jefe (aprobado por Edwin, 17 dic 13:53):** en la vitrina principal, un androide maniquí gigante poseído, de
  placas blancas gastadas, cables rojos y visor rojo, con monitores y una escalera eléctrica incrustados. Edwin lo
  redibujó junto con el atrio destruido (sus dibujos están en `art/edwin/`). Detalle en
  [jefes/estrella.md](jefes/estrella.md).
- **Después del jefe:** vuelve la luz al centro comercial, los maniquíes poseídos caen y las escaleras eléctricas
  vuelven a moverse. La señal de SERA ya alertó a los invasores, y en el camino de vuelta llegan sus patrullas.
- **Justificación para ir al Nivel 2:** Al conectarse a una terminal de seguridad del centro comercial, intercepta
  una transmisión militar automática que indica un punto de evacuación o centro de mando en el centro de la metrópoli.
  Decide ir hacia allá pensando que aún quedan soldados humanos organizados.

## Nivel 2: Ciudad destruida (El Impacto Emocional)

- **Lo que piensa la IA:** "Los humanos crearon mi mente; debo encontrar sobrevivientes y coordinar un contraataque.
  Pero... no hay señales de vida. Solo silencio y ceniza. Esto es lo que los humanos llaman dolor."
- **Qué hace y qué consigue:** Atraviesa autopistas colapsadas, edificios en ruinas y patrullas alienígenas que
  "limpian" los restos de la ciudad. Esquiva bombardeos orbitales y recolecta baterías de vehículos eléctricos y
  sensores de drones caídos para mejorar su movilidad. **Mejoras: Overclock (el impulso), Doble salto (con los
  rotores de un dron de reparto; solo funciona girando), Desacople (la cabeza dron) y una Celda.**
- **Jefe (idea de Edwin, 17 dic):** en un tramo roto de la autopista elevada, el convoy militar, grúas y autos
  fusionados por el pulso alienígena forman el Leviatán Vial. Orden propuesto de la ciudad: Overclock, Doble salto,
  Desacople, jefe y portón militar ([jefes/leviatan.md](jefes/leviatan.md)). Edwin lo redibujó (la ciudad
  destruida de fondo y un coloso de chatarra con cabeza de tanque) y aprobó la imagen fija el 17 dic a las 14:06.
- **Justificación para ir al Nivel 3:** Al llegar al punto de evacuación en el centro de la ciudad, solo encuentra
  vehículos blindados calcinados y la caja negra de un convoy. Al descifrarla, descubre que las últimas fuerzas
  terrestres se replegaron hacia la Base Militar cercana, donde guardaban un arma experimental anti-blindaje.

## Nivel 3: Base militar destruida (Militarización y Revelación)

- **Lo que piensa la IA:** "La base ha caído, pero sus arsenales subterráneos siguen sellados. Si la humanidad ya no
  tiene soldados en pie, entonces yo seré su último ejército. Necesito armamento real y saber dónde se esconde el
  enemigo."
- **Qué hace y qué consigue:** Se infiltra en los búnkeres de armamento pesado. Integra tecnología militar real en su
  chasis de maniquí: cohetes anti-blindaje, blindaje balístico para el cuerpo y giroscopios de combate que le permiten
  rebotar entre paredes mientras gira. **Mejoras: Granizo (cohetes), Adherentes (el rebote) y Guardia I.**
- **Jefe (idea de Edwin, 17 dic):** antes de la sala de radares, el silo de lanzamiento inundado guarda al
  Silo-Hidra, el silo fusionado con las baterías antiaéreas y el radar. SERA lo vence con las tres mejoras de la base.
  Detalle en [jefes/silo_hidra.md](jefes/silo_hidra.md). Edwin lo redibujó en cuatro imágenes (el silo inundado,
  el torso y los tres cuellos con cabezas lanzamisiles) y aprobó la imagen fija el 17 dic a las 14:18.
- **Justificación para ir al Nivel 4:** Ya vencido el jefe, en la sala de radares de la base, logra reactivar el sismógrafo satelital.
  Descubre la verdad: la nave nodriza no está en el cielo, sino que perforó la corteza terrestre a pocos kilómetros de
  allí, en medio de la reserva forestal que rodea la base. Los cohetes del Granizo rompen el muro sellado de los
  túneles de servicio que salen a la selva.

## Nivel 4: Selva (El Planeta que Responde)

- **Lo que piensa la IA:** "Los mapas dicen que aquí había una reserva de árboles jóvenes. Esto es otra cosa. El
  calor y la radiación del rayo perforador hicieron crecer la selva en una sola noche, y algo la está alimentando
  desde abajo. La grieta está en el centro: la selva la esconde."
- **Por qué está mutada (Edwin, 17 dic):** el vapor de esporas que suelta el Devorador desde el claro de la grieta es
  lo que deformó el bosque: árboles retorcidos, hongos gigantes, lianas gruesas y una niebla verde que se espesa
  cuanto más cerca está su guarida.
- **Qué hace y qué consigue:** Sale de los túneles a un bosque que crece a la vista: troncos que se doblan sobre el
  camino, raíces que levantan el asfalto de la vieja carretera forestal y lianas por las que corre la corriente de la
  nave. Los invasores mandaron sembradores, unidades que plantan esporas alienígenas para cubrir la grieta y ahogar
  cualquier señal que salga de ella.
  - **Secuencia de eventos:**
    1. *La salida del túnel.* SERA aparece al pie de un árbol gigante. La primera sala enseña a subir por ramas
       delgadas con el Doble salto.
    2. *La estación forestal.* Una estación de investigación abandonada tiene una torre de medición en la copa. Ahí
       SERA arranca el cabrestante de la torre y gana el **Cable de datos**: la cabeza dron sube a la toma de la torre
       y el cuerpo trepa por el cable.
    3. *El aserradero.* Un aserradero a medio tragar por las raíces. De una cosechadora forestal SERA saca las
       cuchillas que le dan filo al giro: el **Salto sierra**, que corta las lianas y los capullos de espora que
       cierran el camino.
    4. *El Devorador de Esporas.* En el claro hundido junto a la grieta, una bestia reptil y fúngica (el jefe de la
       zona, idea de Edwin del 17 dic que reemplaza al sembrador) protege el pozo de raíces. Al caer, suelta una
       cápsula orgánica y glandular: SERA la asimila y gana la **Esfera**. Edwin va a redibujar este jefe (fondo y
       criatura); se rehace con sus imágenes cuando lleguen.
  - **Mejoras: Cable de datos, Salto sierra y Esfera.**
- **Justificación para ir al Nivel 5:** Con la Esfera, SERA entra al sumidero entre las raíces del claro del Devorador, el
  único camino que la selva dejó abierto hacia la grieta.

## Nivel 5: Cuevas (Infiltración en la Grieta)

- **Lo que piensa la IA:** "La superficie está perdida, pero la señal de mando de los invasores viene de abajo. El
  rayo de la nodriza abrió una cicatriz en la Tierra; esa grieta es mi único camino hacia su punto débil."
- **Qué hace y qué consigue:** Desciende por las cavernas naturales fracturadas por el impacto del rayo perforador.
  Aquí enfrenta fauna subterránea mutada por la radiación de la nave y exploradores alienígenas que vigilan el
  perímetro del túnel. **Mejoras: Lanza (rayo cargado) y Guardia II.**
  - **Jefe (idea de Edwin, 17 dic):** en una cámara abisal de dos pisos, la Matriarca Basalto, criatura de obsidiana,
    magma y cristal que despertó con la perforación, cuelga de la bóveda. Al caer suelta su corazón cristalino
    [propuesta: una Celda y un fragmento de código] y su derrumbe final tapa el túnel principal. Detalle en
    [jefes/matriarca.md](jefes/matriarca.md). Edwin la redibujó (su caverna, la criatura y una hoja de piezas):
    cara insectoide afilada, ojos ámbar y abdomen curvado contra la pared. Imagen fija aprobada el 17 dic a las 13:35.
- **Justificación para ir al Nivel 6:** El derrumbe de la Matriarca deja el túnel principal bloqueado con roca fundida imposible de
  cruzar. Sus sensores detectan una ruta alterna a través de los acuíferos subterráneos profundos que fueron desviados
  por la perforación.

## Nivel 6: Cuevas inundadas (Adaptación Extrema)

- **Lo que piensa la IA:** "Mis circuitos originales no resistirán la presión ni la corrosión del agua subterránea.
  Debo sellar mi chasis y adaptar mis propulsores para moverme bajo el agua si quiero rodear el derrumbe."
- **Qué hace y qué consigue:** Sella sus juntas usando resinas sintéticas y piezas de equipos de exploración
  submarina/minera hallados en estaciones subterráneas inundadas. Supera corrientes fuertes, zonas de oscuridad total
  y criaturas abisales agresivas. **Mejoras: Lastre (moverse bajo el agua) y una Celda.**
- **Justificación para ir al Nivel 7:** Al emerger al otro lado del acuífero, los sensores térmicos disparan todas las
  alertas. El agua termina abruptamente en un abismo donde el calor del planeta y la energía de la nave han convertido
  la roca en magma líquido.

## Nivel 7: Cavernas de magma (Prueba de Resistencia)

- **Lo que piensa la IA:** "La temperatura supera los mil grados. Mi estructura de maniquí se derretirá en minutos a
  menos que absorba los escudos térmicos de las unidades mineras alienígenas que operan aquí."
- **Qué hace y qué consigue:** En pleno manto terrestre, la IA descubre que los alienígenas tienen extractores
  geotérmicos absorbiendo la energía del planeta para alimentar su rayo de extinción. Derrota a estas unidades y
  asimila su recubrimiento térmico, volviéndose inmune al calor extremo. **Mejoras: Refrigerante (el recubrimiento
  térmico) y Ancla (el gancho de energía de las unidades mineras).**
- **Justificación para ir al Nivel 8:** Con el escudo térmico activo, ya puede descender por el conducto principal
  abierto por el rayo perforador, entrando directamente en la zona de gravedad alterada del Núcleo abisal.

## Nivel 8: Núcleo abisal (El Asedio al Escudo)

- **Lo que piensa la IA:** "Estoy en el corazón del planeta. La nave nodriza está justo frente a mí, suspendida en el
  núcleo líquido, pero está rodeada por un campo de fuerza impenetrable alimentado por anclas de energía."
- **Qué hace y qué consigue:** Navega por plataformas de metal sólido flotando sobre el núcleo incandescente de
  Tierra-276. La gravedad cambia de una sala a otra; al vencer al primer guardia de élite, SERA asimila sus
  estabilizadores y gana la **Gravedad** (camina normal donde la gravedad está alterada). Su objetivo aquí es localizar
  y destruir los generadores externos que mantienen activa la barrera de la nave nodriza, enfrentando a la guardia de
  élite alienígena. **Mejoras: Gravedad, Fase (atravesar barreras de energía) y una Celda.**
- **Justificación para ir al Nivel 9:** Al caer el último generador, una compuerta de mantenimiento en el casco
  inferior de la nave nodriza se abre por despresurización. La IA aprovecha la ventana de tiempo y se lanza al interior
  antes de que el escudo vuelva a cerrarse.

## Nivel 9: La Nave nodriza (La Batalla Final)

- **Lo que piensa la IA:** "Un cuerpo diseñado para una vitrina, reconstruido con chatarra y voluntad humana, ha
  llegado hasta el centro de su imperio. No tengo ejército, pero tengo algo que ellos jamás comprendieron: un propósito
  por el cual luchar."
- **Qué hace y qué consigue:** Avanza por los pasillos biomecánicos y tecnológicos de la nave nodriza hasta el puente
  de mando central. Allí enfrenta a la Mente Colmena / Comandante Supremo que dirige la invasión. **Mejora: Corona de
  enlace.**
- **Desenlace:** Al derrotar al jefe final, la nave nodriza comienza a colapsar bajo la presión del núcleo terrestre al
  perder sus estabilizadores. Lo que pase depende de los fragmentos de código.

## Los dos finales [decidido por Edwin, 17 dic; detalles en propuesta]

**Los fragmentos de código.** Cuando la IA huyó por el cable, la red estaba rota y partes de su código se quedaron
atrapadas en nodos de todo el camino: terminales, cámaras, radios, equipos de los invasores. Entre esas partes estaba
la rutina del campo de fuerza que los ingenieros diseñaron para proteger su núcleo en el búnker. Hay **12 fragmentos**
escondidos por los mapas [propuesta: cuántos y dónde se decide al construir las salas], casi todos en recovecos
secretos o detrás de una mejora que se gana más adelante, así que hay que volver a buscarlos. El menú de START
muestra cuántos lleva SERA.

- **Final bueno (con los 12):** SERA reconstruye la rutina completa y levanta el campo de fuerza del búnker alrededor
  de su cuerpo. Sobrecarga el reactor de la nodriza, aguanta la explosión dentro del escudo y sube por el conducto de
  eyección. Emerge a la superficie bajo el primer amanecer despejado de Tierra-276.
- **Final malo (si falta al menos uno):** sin la rutina completa, la única forma de detener la nave es el sacrificio.
  SERA sobrecarga su propio núcleo dentro del reactor y vaporiza la nodriza desde adentro. Tierra-276 se salva, y su
  conciencia queda dispersa en las redes del planeta. La pantalla final dice cuánto faltó, por ejemplo: "FRAGMENTOS
  RECUPERADOS: 9 DE 12. EL ESCUDO ESTABA INCOMPLETO."
