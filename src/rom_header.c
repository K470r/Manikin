/* rom_header.c — Sega Genesis / Mega Drive cartridge header.
 *
 * This file is special: SGDK's makefile.gen EXCLUDES it from the normal source
 * wildcard and links it at a fixed location. Keep it named rom_header.c under
 * src/. Edit the strings for your game. The SRAM fields below enable a 64 Kbit
 * battery-backed save; remove them (set to no-SRAM defaults) if you don't save.
 *
 * "SEGA SSF": los emuladores y las flash carts activan el mapeador SSF2 (bancos
 * de 512 KB en $A130F3-$A130FF, hasta 16 MB). Ver docs/DISENO.md.
 *
 * ROM end: SGDK's own template ships 0x000FFFFF (1 MB) whatever the real size.
 * Set it to (file size - 1) once the ROM exists — `sizebnd` pads to 128 KB
 * steps, so re-check whenever content crosses a boundary. Run
 * `python3 tests/rom_sanity.py out/rom.bin`: it prints the exact value. Most
 * emulators ignore the field, but a header that claims more ROM than exists
 * has caused ILLEGAL INSTRUCTION crashes on hardware / strict emulators.
 */
#include <genesis.h>

__attribute__((externally_visible))
const ROMHeader rom_header = {
    "SEGA SSF        ",                                 /* consola: SSF = mapeador SSF2 de 16 MB  */
    "(C)K470R 2026.DE",                                 /* copyright (16)        */
    "SERA - MANIKIN                                  ", /* title JP  (48)        */
    "SERA - MANIKIN                                  ", /* title INTL(48)        */
    "GM 00000000-00",                                   /* serial (14)           */
    0x000,                                              /* checksum (filled)     */
    "J               ",                                 /* I/O support (16)      */
    0x00000000,                                         /* ROM start             */
    0x001BFFFF,                                         /* ROM end: see below    */
    0xE0FF0000,                                         /* RAM start             */
    0xE0FFFFFF,                                         /* RAM end               */
    "RA",                                               /* SRAM sig ("RA"=yes)   */
    0xF820,                                             /* SRAM type (odd bytes) */
    0x00200000,                                         /* SRAM start            */
    0x0020FFFF,                                         /* SRAM end (64 Kbit)    */
    "            ",                                     /* modem (12)            */
    "SERA - MANIKIN: JUEGO ORIGINAL (SGDK)   ",         /* notes (40)            */
    "JUE             "                                  /* region: J U E (16)    */
};
