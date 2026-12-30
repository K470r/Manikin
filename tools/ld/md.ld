/* Mapa del cartucho de Manikin: el md.ld de SGDK con páginas del mapeador SSF2 (docs/DISENO.md, "Cartucho y mapeador").
 *
 *   $000000-$37FFFF  fijo: código, tablas y todo lo que se usa en cualquier sala
 *   $380000-$3FFFFF  ventana 7: la página de la sala larga abierta (cartucho_pagina)
 *   desde 4 MB       páginas de 512 KB, de la 8 a la 31 (16 MB en total)
 *
 * Cada página es un .res propio. Se enlaza en $380000, donde se lee, y se guarda en página * $80000. Para añadir una:
 * otra sección .pagina_N igual, y su archivo en la lista de los que no van en la parte fija.
 */
MEMORY
{
	rom (rx) : ORIGIN = 0x00000000, LENGTH = 0x00380000
	pagina (r) : ORIGIN = 0x00380000, LENGTH = 0x00080000
	ram : ORIGIN = 0xE0FF0000, LENGTH = 0x00010000
}

/*
 * allocate the stack to be at the top of memory, since the stack
 * grows down
 */

PROVIDE (__stack = 0xE1000000);


SECTIONS
{
  .text 0x00000000:
  {
    KEEP(*(.text.keepboot)) *(.text.*) *(.text)
    . = ALIGN(0x4);
     __CTOR_LIST__ = .;
    LONG((__CTOR_END__ - __CTOR_LIST__) / 4 - 2)
    *(.ctors)
    LONG(0)
    __CTOR_END__ = .;
    __DTOR_LIST__ = .;
    LONG((__DTOR_END__ - __DTOR_LIST__) / 4 - 2)
    *(.dtors)
     LONG(0)
    __DTOR_END__ = .;

    *(EXCLUDE_FILE(*largo_res.o *largo_res9.o) .rodata EXCLUDE_FILE(*largo_res.o *largo_res9.o) .rodata.*)
    *(.gcc_except_table .gcc_except_table.*)

    . = ALIGN(0x4);
    __INIT_SECTION__ = . ;
    *(.init)
    SHORT (0x4E75)	/* rts */

    __FINI_SECTION__ = . ;
    *(.fini)
    SHORT (0x4E75)	/* rts */

    _etext = .;
    *(.lit)

    *(EXCLUDE_FILE(*largo_res.o *largo_res9.o) .rodata_bin)
    *(EXCLUDE_FILE(*largo_res.o *largo_res9.o) .rodata_binf)
  } > rom
  _stext = SIZEOF (.text);

  .data 0xE0FF0000 :
  AT ( ADDR (.text) + SIZEOF (.text) )
  {
    *(.got.plt) *(.got)
    *(.shdata)
    *(.data .data.*)
    *(.ramprog .ramprog.*)
    _edata = .;
  } > ram
  _sdata = SIZEOF (.data);

  .bss 0xE0FF0000 + SIZEOF (.data) :
  {
    _start = . ;
    *(.shbss)
    *(.bss .bss.*)
    *(COMMON)
    _bend = . ;
  } > ram

  .pagina_8 0x380000 : AT (8 * 0x80000)
  {
    SHORT (8)      /* su número: sin esto la sección no se carga (las de rescomp no traen la marca) */
    *largo_res.o(.rodata .rodata_bin .rodata_binf)
  } > pagina
  ASSERT (SIZEOF (.pagina_8) <= 0x80000, "la pagina 8 pasa de 512 KB")

  .pagina_9 0x380000 : AT (9 * 0x80000)
  {
    SHORT (9)
    *largo_res9.o(.rodata .rodata_bin .rodata_binf)
  } > pagina
  ASSERT (SIZEOF (.pagina_9) <= 0x80000, "la pagina 9 pasa de 512 KB")
  ASSERT (SIZEOF (.text) + SIZEOF (.data) <= 0x380000, "la parte fija pasa de 3,5 MB: pasar datos a una pagina")

  .stab 0 (NOLOAD) :
  {
    *(.stab)
  }

  .stabstr 0 (NOLOAD) :
  {
    *(.stabstr)
  }

  .eh_frame 0 (NOLOAD) :
  {
    *(.eh_frame)
  }
}
