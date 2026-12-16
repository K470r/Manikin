# SERA - Manikin

Juego original de exploración y acción para Sega Genesis / Mega Drive, escrito en C con [SGDK](https://github.com/Stephane-D/SGDK).

Tras una invasión alienígena, una IA de laboratorio escapa por un cable de red que seguía conectado y solo encuentra un maniquí robótico de exhibición. Desde ahí tiene que sobrevivir, explorar y armarse un cuerpo con piezas humanas y alienígenas.

- Diseño: [docs/DISENO.md](docs/DISENO.md)
- Notas de trabajo: [docs/NOTAS.md](docs/NOTAS.md)

## Estado

![Título](docs/img/titulo.png) ![Sala de prueba](docs/img/sala_prueba.png)

- Título con el emblema de SERA girando: escena precalculada en el PC con numpy (`tools/precalc/emblema.py`).
- Sala de prueba de 160x64 tiles con desplazamiento: SERA camina, salta (alto variable) y dispara la Chispa.
- Arte provisional generado por código (`tools/art/gen_provisional.py`).

Controles provisionales: START empieza, cruceta camina (y corre si se sostiene), abajo se agacha, arriba o diagonal apunta, C salta, B dispara, A alterna la paleta normal y la de dañado.

## Compilar y probar

    sudo apt install git build-essential gcc-m68k-linux-gnu binutils-m68k-linux-gnu default-jre-headless \
         python3 python3-numpy python3-pil
    sh tools/setup/setup.sh                       # SGDK + Genesis Plus GX en third_party/
    export GDK=$PWD/third_party/SGDK PATH=$PWD/third_party/bin:$PATH
    python3 tools/art/gen_provisional.py          # (ya están generados en el repo)
    python3 tools/precalc/emblema.py
    make                                          # -> out/rom.bin
    bash tests/run_host_tests.sh                  # física en el PC
    bash tests/run_headless_emulator_test.sh      # arranca la ROM sin pantalla y revisa las capturas
