#!/usr/bin/env bash
# Tier 2 — headless emulator. Boots the real out/rom.bin under Genesis Plus GX
# (libretro) with no display, feeds scripted input, dumps frames, and asserts
# the ROM is lit, colourful, and advances (i.e. NOT a black screen).
#
# Requires: GDK set, a native cc, git, make. No X server / GPU / audio device.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${GDK:?Set GDK to your SGDK dir (or run inside the doragasu docker image).}"
TMP="$ROOT/tests/.tmp"; ART="$ROOT/tests/artifacts"; mkdir -p "$TMP" "$ART"
CORE="${GPGX_CORE:-$ROOT/third_party/genesis_plus_gx_libretro.so}"
[[ -f "$CORE" ]] || CORE="$TMP/genesis_plus_gx_libretro.so"

# 1. Build (or reuse) the Genesis Plus GX libretro core.
if [[ ! -f "$CORE" ]]; then
  [[ -d "$TMP/gpgx" ]] || git clone --depth 1 https://github.com/ekeeke/Genesis-Plus-GX.git "$TMP/gpgx"
  make -C "$TMP/gpgx" -f Makefile.libretro platform=unix -j"$(nproc)"
  cp "$TMP/gpgx/genesis_plus_gx_libretro.so" "$CORE"
fi

# 2. Build the headless harness. It needs libretro.h: use LIBRETRO_INC if set,
#    else the GPGX checkout (cloned here even when GPGX_CORE was supplied).
LIBRETRO_INC="${LIBRETRO_INC:-$ROOT/third_party/gpgx/libretro/libretro-common/include}"
if [[ ! -f "$LIBRETRO_INC/libretro.h" ]]; then
  [[ -d "$TMP/gpgx" ]] || git clone --depth 1 https://github.com/ekeeke/Genesis-Plus-GX.git "$TMP/gpgx"
  LIBRETRO_INC="$TMP/gpgx/libretro/libretro-common/include"
fi
cc -O2 -o "$TMP/harness" "$ROOT/tests/libretro_harness.c" -I"$LIBRETRO_INC" -ldl -lm

# 3. Build the ROM.
make -C "$ROOT" clean >/dev/null
make -C "$ROOT"
test -f "$ROOT/out/rom.bin" || { echo "FAIL: out/rom.bin not produced"; exit 1; }

# 3b. Static header checks (ROM-end vs file size, checksum, SRAM fields).
#     Add --strict to fail on a ROM-end mismatch instead of warning.
python3 "$ROOT/tests/rom_sanity.py" "$ROOT/out/rom.bin"

# 4. Recorrido: B salta, A dispara (Chispa), C elige habilidad, START entra desde el título.
SCRIPT="${SCRIPT:-60-62:start,shot@105,shot@115,120-125:start,160-178:start,233-373:right,273-288:b,323-325:a,shot@328,shot@423,ram@423,433-458:down,448-449:a,shot@452,473-503:up,483-484:a,shot@487,513-543:right,513-543:up,523-524:a,shot@527,548-553:left,shot@549,558-559:c,shot@573}"
# 4. Smoke playthrough: snapshot the title, press START, skip the prologue (START at 160), hold RIGHT, snapshot.
#    The prologue skip delays the game by 53 frames.
#    Tune the frame ranges/buttons to your game's real states. Also dumps work
#    RAM at the end (inspect with tests/ramsym.py) and prints audio energy at
#    two checkpoints; add HARNESS_WAV=file.wav to keep what was played.
"$TMP/harness" "$CORE" "$ROOT/out/rom.bin" 583 \
  "$SCRIPT" \
  "$ART/frame_" | tee "$TMP/harness.out"

# 5. Assert on the dumped frames: lit, colourful, changed over time, and not
#    SGDK's exception (crash) screen.
python3 "$ROOT/tests/check_menu.py" "$ART/frame_105.ppm" "$ART/frame_115.ppm"      # título: el fondo del planeta y el menú
python3 "$ROOT/tests/check_frames.py" "$ART/frame_115.ppm" "$ART/frame_328.ppm"   # sala: camina, salta, dispara
python3 "$ROOT/tests/check_frames.py" "$ART/frame_328.ppm" "$ART/frame_423.ppm"
python3 "$ROOT/tests/check_frames.py" "$ART/frame_423.ppm" "$ART/frame_452.ppm"   # agachado y disparo
python3 "$ROOT/tests/check_frames.py" "$ART/frame_452.ppm" "$ART/frame_487.ppm"   # apunta arriba
python3 "$ROOT/tests/check_frames.py" "$ART/frame_487.ppm" "$ART/frame_527.ppm"   # corre en diagonal

# 5b. (Optional) prove sound actually plays, not just links: assert the energy
#     printed at a checkpoint after a sound-triggering input is far above a
#     quiet one, e.g.
#       grep -o 'audiostat@250.*avg_energy=[0-9.]*' "$TMP/harness.out"

# 6. (Optional) on-target self-test marker in SRAM — see testing.md.
#    Build with -DSELFTEST, run, and grep the printed SRAM head for your marker,
#    matching BOTH the plain and 0xFF-interleaved forms (odd-byte SRAM).

# 7. Cada mecánica de SERA, una escena por arranque: hoja de capturas rotuladas y GIF (tests/escenas.py).
python3 "$ROOT/tests/escenas.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/escenas"
for e in mover apuntar rebote overclock tuneles dron cable dano guardia; do
  mapfile -t fs < <(ls "$ART/escenas/${e}_"*.ppm | sort -t_ -k2 -n)
  python3 "$ROOT/tests/check_frames.py" "${fs[0]}" "${fs[-1]}" >/dev/null || { echo "FAIL: escena $e"; exit 1; }
done

# 8. Vitrinas de las 9 zonas realistas: cada sala carga (sin pasarse de VRAM) y se mueve.
python3 "$ROOT/tests/vitrinas.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/vitrinas"
for z in 1 2 3 4 5 6 7 8 9; do
  mapfile -t fs < <(ls "$ART/vitrinas/z${z}_"*.ppm | sort -t_ -k2 -n)
  python3 "$ROOT/tests/check_frames.py" "${fs[0]}" "${fs[-1]}" >/dev/null || { echo "FAIL: vitrina z$z"; exit 1; }
done

# 9. Salas largas (prototipo): scroll, hitos y puerta comparados con la vista de la sala, y medidas (tests/largo.py).
python3 "$ROOT/tests/largo.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/largo"

# 10. Cartucho: ROM de 16 MB con los datos en la última página, y la SRAM después de un RESET (tests/cartucho.py).
python3 "$ROOT/tests/cartucho.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/cartucho"

# 11. Las 25 salas del nivel 1 comparadas con su arte, entrando desde una sala larga (tests/salas_n1.py).
python3 "$ROOT/tests/salas_n1.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/salas_n1"

# 12. La pelea con el jefe del centro comercial, entera, con las pulsaciones que gana el núcleo (tests/jefe.py).
python3 "$ROOT/tests/jefe.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/jefe"

# 13. Los efectos de sonido: cada acción toca el suyo, nada satura y la música no se atrasa (tests/sonidos.py).
python3 "$ROOT/tests/sonidos.py" "$ROOT/out/rom.bin" "$CORE" "$TMP/harness" "$ART/sonidos"

echo "PASS: headless emulator boot + playthrough"
