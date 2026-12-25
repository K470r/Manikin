/* Partículas con sprites: lluvia (base militar), brasas (ciudad y magma) y pulsos de datos por los cables de la
   estación de recarga. Solo Genesis. */
#pragma once
#include <genesis.h>

void particulas_init(void);
void particulas_soltar(void);                         /* crea los sprites (después de los de SERA: quedan detrás) */
void particulas_sala(u8 sala);                      /* elige qué partículas tiene la sala */
void particulas_paso(s32 cam_x, s32 cam_y, u32 t, bool intro);
void particulas_ocultar(void);
