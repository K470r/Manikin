#!/bin/sh
# Manikin — prepara el compilador y el emulador de pruebas (Debian/Ubuntu). Todo queda en third_party/ (fuera de git).
#   sudo apt install git build-essential gcc-m68k-linux-gnu binutils-m68k-linux-gnu default-jre-headless \
#        python3 python3-numpy python3-pil
#   sh tools/setup/setup.sh
#   export GDK=$PWD/third_party/SGDK PATH=$PWD/third_party/bin:$PATH
#   make && bash tests/run_all.sh
# SGDK ee6870a (2.x) con libmd.a recompilada con este gcc (evita la trampa del LTO); Genesis Plus GX 58c3414.
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
TP=$ROOT/third_party; mkdir -p $TP/bin
for t in gcc as ld objcopy nm ar ranlib objdump strip cpp size addr2line gcc-ar gcc-nm gcc-ranlib; do
  ln -sf "$(command -v m68k-linux-gnu-$t)" $TP/bin/m68k-elf-$t
done
export PATH=$TP/bin:$PATH
if [ ! -f $TP/SGDK/makefile.gen ]; then
  git clone -q https://github.com/Stephane-D/SGDK $TP/SGDK && git -C $TP/SGDK checkout -q ee6870a6010b1e341ca36078f581a68a26c9a543
fi
G=$TP/SGDK
# Cartucho de hasta 16 MB con mapeador SSF2 (bancos de 512 KB en $A130F3-$A130FF): SGDK cambia de banco solo al
# leer datos "far" si ENABLE_BANK_SWITCH vale 1. Ver docs/DISENO.md, "Cartucho y mapeador".
sed -i 's/^#define ENABLE_BANK_SWITCH .*/#define ENABLE_BANK_SWITCH      1/' $G/inc/config.h
if [ ! -f $G/.manikin_lib_ssf ]; then
  (cd $G/tools/sjasm/src && make -s && cp sjasm $G/bin/sjasm)
  (cd $G/tools/bintos && gcc -O2 -o bintos src/*.c && cp bintos $G/bin/bintos)
  for t in as ld nm ar objcopy ranlib; do ln -sf $TP/bin/m68k-elf-$t $G/bin/$t; done
  rm -rf $G/out/release
  (cd $G && PATH="$G/bin:$PATH" make -s -f makelib.gen PREFIX=m68k-elf- release)
  touch $G/.manikin_lib_ssf
fi
if [ ! -f $TP/genesis_plus_gx_libretro.so ]; then
  [ -d $TP/gpgx ] || { git clone -q https://github.com/libretro/Genesis-Plus-GX $TP/gpgx && \
                       git -C $TP/gpgx checkout -q 58c341487e5bfcf979ea68413c7987633adb0c56; }
  make -s -C $TP/gpgx -f Makefile.libretro platform=unix -j4 >/dev/null
  cp $TP/gpgx/genesis_plus_gx_libretro.so $TP/
fi
echo "listo: export GDK=$G PATH=$TP/bin:\$PATH"
