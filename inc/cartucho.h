/* Cartucho de hasta 16 MB (solo Genesis). La SRAM comparte sitio con la ROM desde $200000: solo se toca con estas
 * funciones. Ver docs/DISENO.md, "Cartucho y mapeador". */
#pragma once
#include <genesis.h>

/* Copian n bytes entre la RAM y la SRAM, desde la posición pos. */
void sram_leer(u16 pos, u8 *destino, u16 n);
void sram_escribir(u16 pos, const u8 *origen, u16 n);

/* Pone en la ventana $380000 la página de 512 KB donde están los datos de una sala larga (tools/ld/md.ld). Desde ahí se
 * leen como cualquier dato, también por DMA, hasta que se abra otra. */
#define cartucho_pagina(p) SYS_setBank(7, p)
