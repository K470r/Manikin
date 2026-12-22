# Editor de mundos

Editor gráfico de las salas de SERA - Manikin (pedido de Edwin, 22 dic). Edita `data/mundo/zona1.json`, que desde
ese día es la fuente de las salas del nivel 1 (lo leen tools/nivel1/mapa.py y salas.py; ver tools/nivel1/mundo.py).
El JSON y el editor están en la rama principal, `claude/project-thread-spojz8` (unida el 22 dic); se compila desde ahí.

## Cómo se abre
- **En claude.ai** (sin instalar nada): la página "Editor de mundos" de Edwin. Guarda en su base de datos
  (documento `mundos/zona1`, campo `json`). Para compilar, Claude lee ese documento, lo guarda como JSON y corre
  `python3 tools/editor/compilar.py --json <archivo> --pruebas`; luego vuelve a subir la página con
  `tools/editor/recursos/` nuevos y `rom.bin` (Probar en el emulador baja ese archivo).
- **En un PC con el repo**: `python3 tools/editor/servidor.py` abre http://127.0.0.1:8765/. Guardar escribe el
  JSON del repo, Trazar arte y Compilar ROM corren compilar.py, Probar baja out/rom.bin. Necesita lo de
  tools/setup/setup.sh para compilar.
- Abierto como archivo suelto guarda en el navegador y deja copiar el JSON.
- "Bajar mis salas" baja todo el mundo a un archivo manikin-salas-zona1-AAAA-MM-DD-HHMM.json; "Cargar salas" lo vuelve
  a abrir (pregunta antes, se puede deshacer y no se guarda en la página hasta pulsar Guardar). Pedido de Edwin, 22 dic.

## Archivos
- `index.html`, `editor.js`, `editor.css`: el editor (JavaScript sin dependencias).
- `preparar.py`: arma `recursos/` (mundo, catálogo de bloques/enemigos/objetos/cerrojos, arte de cada sala desde
  res/gfx, sprites aprobados, muestras de bloques). compilar.py lo corre al final.
- `compilar.py`: JSON → arte (render_todo con caché por forma de sala en /mnt/project-files/manikin/cache_arte)
  → exportar.py → pausa_res.py → make (→ pruebas) → preparar.py.
- `servidor.py`: el modo local. `desde_python.py`: sacó el JSON de las definiciones viejas (una vez).
- `prueba_editor.js`: prueba sin navegador con jsdom (`NODE_PATH=<carpeta con jsdom> node tools/editor/prueba_editor.js salida.json`).
- `maqueta.py`: la imagen fija que Edwin aprobó (docs/img/editor_maqueta.png).

## Qué guarda el JSON
Por sala: n (1, 2, 3… sin huecos), nombre, ident (SALA_N1_<ident> en C), x, y, w, h en pantallas del mapa, tema
(qué sala da el aspecto del arte; 1 bodega y 6 atrio tienen arte propio), oscura, inicio, filas (un carácter por
tile: # = - x v e c b d sólidos, . vacío) y cosas (tipo, x, y en px, extra). Conexiones: a, b, cerrojo, celda (la
pantalla del mapa de a que toca a b) y el hueco de la puerta en cada sala (filas r0-r1, columnas c0-c1), ya abierto
en las filas. Una vía se abre solo desde a.

## Límites que conviene saber
- La sala 1 (bodega) mide 100 tiles de ancho aunque ocupa 2 pantallas del mapa: no cambiarle el tamaño.
- Cambiar la forma de la bodega o del atrio no cambia su arte (tienen trazado propio).
- tests/test_core.c recorre bodega → ventas → atrio → escalera → ferretería y prueba objetos de varias salas: si se
  mueven esas salas o sus cosas, hay que ajustar esas pruebas.
