/* Acceso al cartucho: ver inc/cartucho.h. */
#include "cartucho.h"

/* Con la SRAM puesta ($A130F1) la ROM desde $200000 no se ve: en una consola tapa los 2 MB de arriba, en Genesis Plus
 * GX solo 64 KB. Mientras dura, nadie más puede leer de ahí: ni una interrupción ni el Z80. El código de estas
 * funciones queda siempre en la parte baja, porque el enlazador pone el código delante de los datos. */
static u16 sr;
static bool z80;

static void sram_poner(bool solo_lectura)
{
    sr = SYS_getAndSetInterruptMaskLevel(7);
    z80 = Z80_getAndRequestBus(TRUE);
    if (solo_lectura) SRAM_enableRO(); else SRAM_enable();
}

static void sram_quitar(void)
{
    SRAM_disable();
    if (!z80) Z80_releaseBus();
    SYS_setInterruptMaskLevel(sr);
}

void sram_leer(u16 pos, u8 *destino, u16 n)
{
    sram_poner(TRUE);
    while (n--) *destino++ = SRAM_readByte(pos++);
    sram_quitar();
}

void sram_escribir(u16 pos, const u8 *origen, u16 n)
{
    sram_poner(FALSE);
    while (n--) SRAM_writeByte(pos++, *origen++);
    sram_quitar();
}
