/* Sala: mapa de colisión por tiles de 8x8 (código portable: compila en el PC y en la Genesis). */
#pragma once
#include "core/tipos.h"

#define SALA_PRUEBA_W 160
#define SALA_PRUEBA_H 64
extern const unsigned char sala_prueba_col[SALA_PRUEBA_H][SALA_PRUEBA_W];

typedef struct {
    const unsigned char *col;   /* w*h bytes, 1 = sólido */
    int16_t w, h;               /* en tiles */
} Sala;

static inline int sala_solida(const Sala *s, int32_t px, int32_t py)
{
    if (px < 0 || py < 0) return 1;
    int32_t tx = px >> 3, ty = py >> 3;
    if (tx >= s->w || ty >= s->h) return 1;
    return s->col[ty * s->w + tx];
}
