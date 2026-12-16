/* Generado por tools/art/sera.py: no editar a mano. */
#pragma once

#define SERA_FW 48
#define SERA_FH 56
#define SERA_OX 24
#define SERA_OY 56

enum {
    ANIM_QUIETO = 0,
    ANIM_CAMINA = 1,
    ANIM_CORRE = 2,
    ANIM_DERRAPE = 3,
    ANIM_SUBE = 4,
    ANIM_CAE = 5,
    ANIM_ATERRIZA = 6,
    ANIM_AGACHADO = 7,
    ANIM_APUNTA = 8,
    ANIM_APUNTA_DIAG_ARR = 9,
    ANIM_APUNTA_ARRIBA = 10,
    ANIM_APUNTA_DIAG_ABA = 11,
    ANIM_CORRE_APUNTA = 12,
    ANIM_CORRE_DIAG_ARR = 13,
    ANIM_CORRE_DIAG_ABA = 14,
    ANIM_AGACHADO_APUNTA = 15,
    ANIM_PARED = 16,
    ANIM_DASH = 17,
    ANIM_TOTAL = 18
};

static const unsigned char sera_cuadros[ANIM_TOTAL] = {4, 8, 8, 2, 2, 2, 1, 1, 1, 1, 1, 1, 8, 8, 8, 1, 1, 2};

/* punto de disparo (boca del cañón, o la mano si no hay cañón) respecto de los pies,
   mirando a la derecha: {dx, dy} */
static const signed char sera_mano[ANIM_TOTAL][8][2] = {
    {{4,-19}, {5,-19}, {4,-19}, {4,-19}},
    {{3,-20}, {0,-19}, {-1,-19}, {0,-19}, {3,-20}, {6,-20}, {7,-20}, {6,-20}},
    {{5,-23}, {1,-22}, {0,-21}, {1,-22}, {5,-23}, {9,-25}, {10,-26}, {9,-25}},
    {{17,-23}, {15,-24}},
    {{12,-40}, {11,-42}},
    {{15,-31}, {15,-33}},
    {{9,-17}},
    {{8,-14}},
    {{23,-33}},
    {{18,-48}},
    {{6,-54}},
    {{16,-17}},
    {{21,-33}, {21,-32}, {21,-31}, {21,-32}, {21,-33}, {21,-32}, {21,-31}, {21,-32}},
    {{14,-48}, {14,-47}, {14,-47}, {14,-47}, {14,-48}, {14,-47}, {14,-47}, {14,-47}},
    {{14,-17}, {14,-17}, {14,-16}, {14,-17}, {14,-17}, {14,-17}, {14,-16}, {14,-17}},
    {{20,-23}},
    {{10,-44}},
    {{-12,-15}, {-12,-14}},
};
