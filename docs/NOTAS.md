# Notas de trabajo

## 2026-12-16 — arranque
- Repo vacío; rama de trabajo `claude/project-thread-spojz8`.
- Regla: commit pequeño por avance, push inmediato y `git bundle` en `/mnt/project-files/manikin-bundles/`.

## 2026-12-16 — base en SGDK
- Compilador: gcc-m68k-linux-gnu 13.3 (apt) + SGDK ee6870a con libmd.a recompilada (tools/setup/setup.sh).
- Cuidado: `(s16)(x >> 8)` de una variable de 32 bits en memoria → GCC lee una palabra en dirección impar y el
  68000 da ADDRESS ERROR (pasó en main: `movew %a4@(1)`). Usar `a_px()` de inc/core/tipos.h.
- `make debug` falla en el último paso (convsym es .exe); usar release y out/release/symbol.txt.
- Pruebas: `bash tests/run_host_tests.sh` (física en el PC) y `bash tests/run_headless_emulator_test.sh`
  (arranca la ROM en Genesis Plus GX sin pantalla, camina, salta y dispara; capturas en tests/artifacts/).
- Controles provisionales: cruceta camina, C salta (alto según cuánto se sostiene), B dispara la Chispa.

## 2026-12-16 — primera escena precalculada
- `tools/precalc/emblema.py`: el emblema de SERA (ojo en marco hexagonal, cable de red, mancha alienígena) gira y
  "respira" en 64 cuadros de 96x96. numpy hace la rotación y la escala (muestreo inverso, vecino más cercano, así se
  conservan los 16 colores de PAL3) y corta cada cuadro en 144 tiles: 4608 bytes por cuadro, 288 KB en total.
- La Genesis (título, `titulo()` en src/main.c) solo copia: en cada borrado vertical pone el mapa sobre el banco que
  se llenó en el cuadro anterior y manda por DMA el cuadro siguiente al otro banco. 60 cuadros por segundo, sin
  cortes: `tests/check_emblema.py` compara 20 capturas seguidas con los cuadros precalculados (enteros y en orden).
- Siguiente paso posible: quitar tiles repetidos entre cuadros y comprimir; probar escenas más grandes a 30 cuadros
  por segundo, y suelos en perspectiva con desplazamiento por línea.

## 2026-12-16 — SERA como maniquí robótico articulado
- Edwin eligió el cuerpo: maniquí robótico estilo humanoide moderno (plata y gris, cabeza ovalada lisa, articulaciones
  visibles). Inspiración, no copia: nada de un modelo real, de la película ni de otros juegos.
- `tools/art/sera.py` es un esqueleto propio: cada pose son ángulos de hombro, codo, cadera y rodilla; dibuja cápsulas
  sombreadas en una hoja de 48x48 por cuadro (res/sprite/sera.png, vista previa docs/img/sera_hoja.png). Genera
  `inc/core/sera_anim.h` (enum de animaciones, cuadros por animación y posición de la mano por cuadro) y PAL2.
  `tools/art/gen_provisional.py` lo llama; correr ese script regenera todo el arte.
- En rescomp el sprite va con tiempo 0 y el núcleo elige animación y cuadro (`SPR_setAnimAndFrame`). La carrera
  avanza un cuadro cada 8 px recorridos.
- Controles: abajo quieto se agacha (caja de 26 px de alto, no camina; se levanta solo si hay lugar), arriba apunta
  arriba, arriba + lado en diagonal arriba, abajo + lado (o abajo en el aire) en diagonal abajo. Al cambiar de lado en
  el suelo se ve el giro de frente (6 cuadros). La Chispa sale de la mano en la dirección apuntada.
- El script del emulador sin pantalla ahora también se agacha, dispara arriba, corre en diagonal y gira (530 cuadros).
- 15:44: a Edwin no le gustó el aspecto de este maniquí; pasará una referencia. El sprite actual queda como provisional
  hasta entonces (no rehacer el dibujo antes). Regla de mecánicas anotada en DISENO.md: descripción propia primero,
  código y valores propios después; nada traducido ni copiado del decomp.
- 16:14: Edwin aclaró que se puede leer el decomp para entender una mecánica; el código, las tablas y los valores de Manikin se escriben desde cero y se afinan probando.

## 2026-12-16 — SERA según los dibujos de Edwin
- Edwin mandó dos hojas de dibujos suyos (pulidos con otro agente) y el nombre del juego: SERA - Manikin. Los dibujos
  son referencia: `tools/art/sera.py` redibuja todo desde el esqueleto (cápsulas con borde propio para separar piezas,
  casco con visor, núcleo en el pecho encima del brazo para que siempre se vea, cañón dorado en las poses de apuntar).
- Cuadros de 48x56 (rescomp `6 7`); el origen sigue en los pies. Antes eran 48x48 y apuntar arriba se salía del cuadro.
- PAL2: 1 contorno, 2-4 grises, 5-7 crema, 8-10 cian, 11-12 oro, 13 núcleo (cian en A, rojo en B), 14-15 libres.
  La Chispa usa 8-10. `pal_sera_danada` en inc/paletas_gen.h; en la sala de prueba A alterna las dos.
- Física: camina a 1.5 px/cuadro y tras 30 cuadros en la misma dirección acelera a 2.5 (corre). Derrape de 6 cuadros al
  dar la vuelta en el suelo. Pose de aterrizaje 6 cuadros si cae a más de 4 px/cuadro.
- La prueba de disparo hacia arriba se hace en x=200: en x=100 la plataforma de la fila 50 apagaba la Chispa.
- Diseño de la cabeza dron (mejora, vuelo corto al principio, barra verde-amarillo-rojo del cuerpo solo) anotado en
  DISENO.md para más adelante.
- `tools/art/hoja_poses.py` arma docs/img/sera_poses.png y sera_poses_danada.png (poses ordenadas como los dibujos de Edwin, para comparar).
