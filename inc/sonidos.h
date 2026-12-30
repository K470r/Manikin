/* Efectos de sonido. La lógica (src/core) no sabe que existen: aquí se mira qué cambió en el Mundo de un cuadro al otro y se toca
 * lo que corresponde. Los sonidos salen de tools/sonidos/sonidos.py. */
#pragma once
#include <genesis.h>
#include "sonidos_gen.h"
#include "core/mundo.h"

void sonar(u8 son);                                     /* ya mismo (menús) */
void sonidos_sala(const Mundo *m);                      /* sala nueva: lo que hay no cuenta como cambio */
void sonidos_paso(const Mundo *m, s16 cam_x, s16 cam_y);
