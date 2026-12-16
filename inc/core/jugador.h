/* SERA en el maniquí robótico: física, apuntado, animación y disparos. Código portable (sin SGDK): se prueba en
 * el PC (tests/test_core.c). Posiciones en 1/256 de píxel. (x, y) = centro de los pies. */
#pragma once
#include "core/tipos.h"
#include "core/sala.h"
#include "core/sera_anim.h"

#define SUB 256
#define J_ANCHO     12          /* caja de colisión en píxeles */
#define J_ALTO      42
#define J_ALTO_AGA  26          /* agachado */
#define J_GRAV      48          /* 0.1875 px/cuadro^2 */
#define J_SALTO     1400        /* velocidad inicial del salto (~80 px de alto) */
#define J_CAIDA     1536        /* caída máxima: 6 px/cuadro */
#define J_ACEL      64
#define J_FRENO     96
#define J_VCAMINA   384         /* caminar: 1.5 px/cuadro */
#define J_VMAX      640         /* correr: 2.5 px/cuadro */
#define J_ARRANQUE  30          /* cuadros caminando en la misma dirección antes de echar a correr */
#define J_ATERRIZA  6           /* cuadros de la pose de aterrizaje tras una caída larga */
#define J_CORTE     384         /* al soltar el salto subiendo, la velocidad baja a esto */
#define J_GIRO      6           /* cuadros del derrape al dar la vuelta */
#define J_POSE_TIRO 30          /* cuadros que mantiene el brazo apuntando después de disparar */

#define CHISPA_MAX   3
#define CHISPA_VEL   (6 * SUB)
#define CHISPA_DIAG  1086       /* 6 px * 0.707 */
#define CHISPA_VIDA  40

enum { BTN_IZQ = 1, BTN_DER = 2, BTN_SALTO = 4, BTN_DISPARO = 8, BTN_ARRIBA = 16, BTN_ABAJO = 32 };
enum { DIR_ADELANTE = 0, DIR_DIAG_ARR, DIR_ARRIBA, DIR_DIAG_ABA };

typedef struct { int32_t x, y; int16_t vx, vy; uint8_t vida; } Chispa;

typedef struct {
    int32_t x, y;             /* 1/256 px */
    int16_t vx, vy;
    uint16_t dist;            /* distancia recorrida (para el paso de la carrera) */
    uint8_t en_suelo, mira_izq, agachado, apunta;
    uint8_t anim, cuadro, t, giro, pose_tiro, recarga, arranque, aterriza;
    uint8_t prev;             /* botones del cuadro anterior */
    Chispa chispa[CHISPA_MAX];
} Jugador;

void jugador_init(Jugador *j, int32_t px, int32_t py);
void jugador_paso(Jugador *j, const Sala *s, uint8_t botones);
