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
    ANIM_APUNTA_ABAJO = 18,
    ANIM_BARRIDA = 19,
    ANIM_BOLA = 20,
    ANIM_DESACOPLE = 21,
    ANIM_INERTE = 22,
    ANIM_DEFENSA = 23,
    ANIM_ASCENSO = 24,
    ANIM_COLGADO = 25,
    ANIM_GOLPE = 26,
    ANIM_APAGADO = 27,
    ANIM_TOTAL = 28
};

static const unsigned char sera_cuadros[ANIM_TOTAL] = {4, 8, 8, 2, 2, 2, 1, 1, 1, 1, 1, 1, 8, 8, 8, 1, 2, 2, 1, 2, 4, 3, 2, 1, 2, 2, 1, 2};

/* punto de disparo (boca del cañón, o la mano si no hay cañón) respecto de los pies,
   mirando a la derecha: {dx, dy} */
static const signed char sera_mano[ANIM_TOTAL][8][2] = {
    {{6,-19}, {6,-19}, {6,-19}, {5,-19}},
    {{5,-20}, {2,-19}, {0,-19}, {2,-19}, {5,-20}, {8,-20}, {9,-20}, {8,-20}},
    {{11,-23}, {7,-22}, {5,-21}, {7,-22}, {11,-23}, {14,-25}, {16,-26}, {14,-25}},
    {{12,-23}, {13,-24}},
    {{15,-40}, {14,-42}},
    {{16,-31}, {16,-33}},
    {{16,-17}},
    {{13,-14}},
    {{24,-33}},
    {{17,-48}},
    {{5,-54}},
    {{18,-17}},
    {{26,-33}, {26,-32}, {26,-31}, {26,-32}, {26,-33}, {26,-32}, {26,-31}, {26,-32}},
    {{20,-48}, {20,-47}, {20,-47}, {20,-47}, {20,-48}, {20,-47}, {20,-47}, {20,-47}},
    {{20,-17}, {20,-17}, {20,-16}, {20,-17}, {20,-17}, {20,-17}, {20,-16}, {20,-17}},
    {{25,-23}},
    {{12,-44}, {12,-44}},
    {{2,-15}, {2,-14}},
    {{5,-17}},
    {{23,-13}, {23,-14}},
    {{0,-7}, {0,-7}, {0,-7}, {0,-7}},
    {{14,-21}, {13,-22}, {13,-24}},
    {{7,-18}, {7,-18}},
    {{24,-33}},
    {{3,-52}, {3,-51}},
    {{3,-47}, {3,-47}},
    {{7,-41}},
    {{11,-9}, {21,-7}},
};
