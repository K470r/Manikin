/* La sala de prueba con SERA y sus objetos de prueba (blancos, rastreador, piso eléctrico). Código portable. */
#pragma once
#include "core/jugador.h"

#define BLANCOS 4
#define ELECTRICO_X0 960       /* piso eléctrico bajo el riel: x de 960 a 1087, sobre el piso (y = 464) */
#define ELECTRICO_X1 1088
#define PISO_Y 464

typedef struct { int16_t x, y; uint8_t vida, golpe, reaparece; } Blanco;   /* (x, y) = centro, 16x16 */

typedef struct {
    int32_t x;                  /* 1/256 px, centro */
    int16_t y, x0, x1;
    int8_t dir;
    uint8_t vida, golpe, reaparece, activo;
} Rastreador;

typedef struct {
    Sala sala;
    Jugador j;
    Blanco blanco[BLANCOS];
    Rastreador ras;
    uint16_t t;
    uint8_t sala_id;
    uint8_t con_rastreador;     /* el menú lo puede apagar */
} Mundo;

void mundo_init(Mundo *m, uint8_t sala);   /* SALA_* (core/sala.h) */
void mundo_paso(Mundo *m, uint8_t botones);
