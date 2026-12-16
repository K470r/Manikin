/* Generado por tools/art/sera.py: no editar a mano. */
#pragma once

#define SERA_FW 48
#define SERA_FH 48
#define SERA_OX 24
#define SERA_OY 48

enum {
    ANIM_QUIETO = 0,
    ANIM_CORRE = 1,
    ANIM_SUBE = 2,
    ANIM_CAE = 3,
    ANIM_AGACHADO = 4,
    ANIM_APUNTA = 5,
    ANIM_APUNTA_DIAG_ARR = 6,
    ANIM_APUNTA_ARRIBA = 7,
    ANIM_APUNTA_DIAG_ABA = 8,
    ANIM_CORRE_APUNTA = 9,
    ANIM_CORRE_DIAG_ARR = 10,
    ANIM_CORRE_DIAG_ABA = 11,
    ANIM_AGACHADO_APUNTA = 12,
    ANIM_GIRA = 13,
    ANIM_TOTAL = 14
};

static const unsigned char sera_cuadros[ANIM_TOTAL] = {4, 8, 2, 2, 1, 1, 1, 1, 1, 8, 8, 8, 1, 2};

/* punto de la mano delantera respecto de los pies, mirando a la derecha: {dx, dy} */
static const signed char sera_mano[ANIM_TOTAL][8][2] = {
    {{4,-17}, {4,-17}, {4,-17}, {4,-16}},
    {{4,-18}, {-1,-17}, {-3,-17}, {-1,-17}, {4,-18}, {8,-19}, {9,-19}, {8,-19}},
    {{12,-41}, {10,-43}},
    {{15,-26}, {16,-28}},
    {{8,-12}},
    {{16,-31}},
    {{12,-42}},
    {{4,-46}},
    {{12,-21}},
    {{15,-32}, {15,-32}, {15,-31}, {15,-32}, {15,-32}, {15,-32}, {15,-31}, {15,-32}},
    {{11,-43}, {11,-42}, {11,-41}, {11,-42}, {11,-43}, {11,-42}, {11,-41}, {11,-42}},
    {{11,-21}, {11,-21}, {11,-20}, {11,-21}, {11,-21}, {11,-21}, {11,-20}, {11,-21}},
    {{13,-22}},
    {{9,-17}, {8,-17}},
};
