/* Sala: mapa de colisión por tiles de 8x8 y lo que la sala tiene (toma de datos, riel, líquidos).
 * Código portable: compila en el PC y en la Genesis. Las salas están en src/core/salas.c. */
#pragma once
#include "core/tipos.h"

#define SALA_PRUEBA_W 160
#define SALA_PRUEBA_H 64
extern const unsigned char sala_prueba_col[SALA_PRUEBA_H][SALA_PRUEBA_W];

enum { LIQ_NADA = 0, LIQ_AGUA, LIQ_MAGMA };
#define LIQ_MAX 2

/* Líquido: llena de x0 a x1 (px) desde la superficie y hasta el fondo de la sala. */
typedef struct { int16_t x0, x1, y; uint8_t tipo; } Liquido;

typedef struct {
    const unsigned char *col;   /* w*h bytes, 1 = sólido */
    int16_t w, h;               /* en tiles */
    int16_t toma_x, toma_y;     /* toma de datos del techo (px); toma_y < 0 si no hay */
    int16_t riel_x0, riel_x1;   /* riel colgante bajo el techo de la toma (px) */
    int16_t inicio_x, inicio_y; /* donde aparece SERA (pies, px) */
    uint8_t n_liq;
    Liquido liq[LIQ_MAX];
} Sala;

/* Z1..Z9: vitrinas de las zonas realistas (la sala de muestra de cada zona, para recorrerla con SERA) */
enum { SALA_RECARGA = 0, SALA_PRUEBA, SALA_LIQUIDOS, SALA_Z1, SALA_Z2, SALA_Z3, SALA_Z4, SALA_Z5, SALA_Z6,
       SALA_Z7, SALA_Z8, SALA_Z9, SALA_ATRIO, SALAS_N };
extern const Sala salas[SALAS_N];

static inline int sala_solida(const Sala *s, int32_t px, int32_t py)
{
    if (px < 0 || py < 0) return 1;
    int32_t tx = px >> 3, ty = py >> 3;
    if (tx >= s->w || ty >= s->h) return 1;
    return s->col[ty * s->w + tx];
}

/* ¿qué líquido hay en el punto (px, py)? */
static inline uint8_t sala_liquido(const Sala *s, int32_t px, int32_t py)
{
    for (int i = 0; i < s->n_liq; i++) {
        const Liquido *l = &s->liq[i];
        if (px >= l->x0 && px < l->x1 && py >= l->y) return l->tipo;
    }
    return LIQ_NADA;
}
