/* Tipos enteros para el código portable: <stdint.h> en el PC, los de SGDK en la Genesis (chocan entre sí). */
#pragma once
#ifdef HOST_BUILD
#include <stdint.h>
#else
#include <types.h>
#endif

/* Subpíxel (1/256) a píxel. En la Genesis, GCC convierte "(s16)(v >> 8)" de una variable en memoria en una lectura
 * de palabra en dirección impar (move.w x+1), que el 68000 no admite (error de dirección). El asm vacío obliga a
 * pasar el valor por un registro antes del desplazamiento. */
static inline int32_t a_px(int32_t v)
{
#ifndef HOST_BUILD
    __asm__("" : "+d"(v));
#endif
    return v >> 8;
}
