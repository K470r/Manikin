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

# 4. Recorrido: C salta, B dispara (Chispa), START entra desde el título.
SCRIPT="${SCRIPT:-shot@40,shot@60,120-125:start,180-320:right,220-235:c,270-272:b,shot@275,shot@370,ram@370,380-405:down,395-396:b,shot@399,420-450:up,430-431:b,shot@434,460-490:right,460-490:up,470-471:b,shot@474,495-500:left,shot@496,505-506:a,shot@520}"
# 4. Smoke playthrough: snapshot the title, press START, hold RIGHT, snapshot.
#    Tune the frame ranges/buttons to your game's real states. Also dumps work
#    RAM at the end (inspect with tests/ramsym.py) and prints audio energy at
#    two checkpoints; add HARNESS_WAV=file.wav to keep what was played.
"$TMP/harness" "$CORE" "$ROOT/out/rom.bin" 530 \
  "$SCRIPT" \
  "$ART/frame_" | tee "$TMP/harness.out"

# 5. Assert on the dumped frames: lit, colourful, changed over time, and not
#    SGDK's exception (crash) screen.
python3 "$ROOT/tests/check_frames.py" "$ART/frame_40.ppm" "$ART/frame_60.ppm"    # título: el emblema gira
python3 "$ROOT/tests/check_frames.py" "$ART/frame_60.ppm" "$ART/frame_275.ppm"   # sala: camina, salta, dispara
python3 "$ROOT/tests/check_frames.py" "$ART/frame_275.ppm" "$ART/frame_370.ppm"
python3 "$ROOT/tests/check_frames.py" "$ART/frame_370.ppm" "$ART/frame_399.ppm"   # agachado y disparo
python3 "$ROOT/tests/check_frames.py" "$ART/frame_399.ppm" "$ART/frame_434.ppm"   # apunta arriba
python3 "$ROOT/tests/check_frames.py" "$ART/frame_434.ppm" "$ART/frame_474.ppm"   # corre en diagonal
python3 "$ROOT/tests/check_emblema.py" "$ART/frame_"                             # el título muestra cuadros enteros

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

echo "PASS: headless emulator boot + playthrough"
