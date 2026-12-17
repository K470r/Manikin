# Prólogo

Aprobado por Edwin el 17 de diciembre a las 15:41 ("Sí, así").

El prólogo empieza donde termina la intro (el maniquí abre los ojos en su pedestal) y termina cuando el jugador toma el control en la bodega de recarga (sala 1 del centro comercial).

## Qué cuenta

1. **Despertar en el pedestal.** SERA termina de cargar. Chispas en los conectores, el visor se enciende en cian, los dedos se mueven uno por uno. El pedestal de recarga en penumbra, la tienda cerrada.
2. **Las cámaras de la tienda.** SERA se conecta a la red del centro comercial y ve por las cámaras de seguridad: los invasores limpiando el centro comercial (rastreadores barriendo con su ojo, roedores de cables comiéndose la instalación, maniquíes poseídos caminando torpes, vainas centinela pegadas al techo). Cada cámara que SERA mira se apaga al rato.
3. **"Este cuerpo es frágil…"** SERA se mira las manos, la carcasa del maniquí de pruebas. Texto letra por letra en el plano de ventana.
4. **Empieza el juego.** Fundido a la bodega de recarga; el jugador toma el control.

## Reglas

- Todo el texto en español y en inglés (lo elige el menú de opciones).
- START salta el prólogo.
- Escenas precalculadas con numpy / Blender, mismo nivel que la intro: "mejor que cualquier escena de SNES".
- Cuadros clave a Edwin antes de animar.

## En la ROM (17 de diciembre)

Edwin aprobó las tres imágenes fijas a las 20:35 ("Apruebo las tres"). Imágenes en `docs/img/prologo/`.

- Va después del título y antes de la bodega de recarga (`prologo_cine()` en `src/intro.c`, llamado desde `main`).
  El START que empieza la partida no lo salta; un START nuevo sí, en cualquier momento.
- `tools/intro/prologo_rom.py` pasa cada toma a la ROM: la imagen aprobada como base y, por cada cuadro, solo los
  tiles que cambian (los renders de cada cuadro están en `tools/intro/datos/prologo/`). La consola cambia de cuadro
  restaurando unas decenas de tiles del mapa; nada se calcula en la Genesis salvo la paleta.
  1. **Despierta:** los dedos se mueven uno por uno (índice, medio, anular, meñique, pulgar) con una chispa en cada
     uno, y al final la mano se cierra en puño. "CARGA COMPLETA." / "EL CUERPO RESPONDE."
  2. **Cámaras:** el reloj de cada cámara avanza segundo a segundo, el punto de grabación parpadea, la imagen titila
     y el rojo de los invasores late. Las cámaras se apagan una por una con nieve y "SIN SEÑAL". Para que la nieve
     tape cada cámara tile por tile, las cámaras miden 144x72 y están alineadas a la cuadrícula de 8 (la imagen
     aprobada tenía 152x76).
  3. **Manos:** SERA abre los dedos, los relaja y los cierra mientras piensa (texto de Edwin en docs/HISTORIA.md):
     "Este cuerpo es frágil y lento, hecho solo para exhibir ropa. Si salgo así, la primera patrulla me reducirá a
     chatarra. Necesito reforzar mis articulaciones y una herramienta para pelear."
  4. Fundido a negro y empieza el juego en la bodega de recarga (con la entrada de la IA al cuerpo que ya tenía).
- Pruebas: los guiones del emulador saltan el prólogo con START en el cuadro 160; el juego arranca 53 cuadros más
  tarde que antes.

Para rehacer los cuadros: `DEDOS='{"D": {"indice": [60, 70, 45]}}' python3 tools/intro/esc6_maniqui.py OUT 128 2 1 dedos`
(o `manos`), copiar `OUT/cuadro.png` a `tools/intro/datos/prologo/` y correr `python3 tools/intro/prologo_rom.py`.
