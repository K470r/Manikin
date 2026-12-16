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
