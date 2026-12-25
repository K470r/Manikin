/* Partículas con sprites: lluvia (base militar), brasas (ciudad y magma) y pulsos de datos por los cables de la
   estación de recarga. Solo Genesis. */
#pragma once
#include <genesis.h>

void particulas_sala(u8 sala);      /* elige qué partículas tiene la sala: pide sus sprites y devuelve los de la anterior */
void particulas_paso(s32 cam_x, s32 cam_y, u32 t, bool intro);
void particulas_ocultar(void);
