/* Generado por tools/art/sera.py: no editar a mano. */
#pragma once

#define SERA_FW 64
#define SERA_FH 72
#define SERA_OX 32
#define SERA_OY 72
#define SERA_MAXC 12
#define SIG_REPITE 255
#define SIG_QUEDA 254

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
    ANIM_ARRANCA = 28,
    ANIM_FRENA = 29,
    ANIM_GIRA = 30,
    ANIM_DESPEGA = 31,
    ANIM_ATERRIZA_SUAVE = 32,
    ANIM_SALTO_GIRO = 33,
    ANIM_CAMINA_APUNTA = 34,
    ANIM_CAMINA_DIAG_ARR = 35,
    ANIM_CAMINA_DIAG_ABA = 36,
    ANIM_CAMINA_TIRA = 37,
    ANIM_CAMINA_TIRA_ARR = 38,
    ANIM_CAMINA_TIRA_ABA = 39,
    ANIM_CORRE_TIRA = 40,
    ANIM_CORRE_TIRA_ARR = 41,
    ANIM_CORRE_TIRA_ABA = 42,
    ANIM_TOTAL = 43
};

static const unsigned char sera_cuadros[ANIM_TOTAL] = {8, 12, 10, 2, 3, 3, 1, 1, 3, 3, 3, 3, 10, 10, 10, 3, 2, 2, 3, 2, 4, 3, 2, 1, 2, 2, 1, 2, 2, 3, 2, 2, 2, 8, 12, 12, 12, 12, 12, 12, 10, 10, 10};

/* cuadros de pantalla que dura cada dibujo */
static const unsigned char sera_espera[ANIM_TOTAL][SERA_MAXC] = {
    {10, 8, 8, 10, 12, 8, 8, 12},   /* QUIETO */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE */
    {3, 3},   /* DERRAPE */
    {5, 6, 8},   /* SUBE */
    {6, 7, 8},   /* CAE */
    {6},   /* ATERRIZA */
    {1},   /* AGACHADO */
    {1, 1, 1},   /* APUNTA */
    {1, 1, 1},   /* APUNTA_DIAG_ARR */
    {1, 1, 1},   /* APUNTA_ARRIBA */
    {1, 1, 1},   /* APUNTA_DIAG_ABA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_APUNTA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_DIAG_ARR */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_DIAG_ABA */
    {1, 1, 1},   /* AGACHADO_APUNTA */
    {8, 8},   /* PARED */
    {4, 4},   /* DASH */
    {1, 1, 1},   /* APUNTA_ABAJO */
    {4, 4},   /* BARRIDA */
    {4, 4, 4, 4},   /* BOLA */
    {6, 6, 6},   /* DESACOPLE */
    {32, 32},   /* INERTE */
    {1},   /* DEFENSA */
    {4, 4},   /* ASCENSO */
    {8, 8},   /* COLGADO */
    {1},   /* GOLPE */
    {12, 1},   /* APAGADO */
    {4, 4},   /* ARRANCA */
    {4, 5, 6},   /* FRENA */
    {3, 3},   /* GIRA */
    {2, 3},   /* DESPEGA */
    {3, 4},   /* ATERRIZA_SUAVE */
    {3, 3, 3, 3, 3, 3, 3, 3},   /* SALTO_GIRO */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_APUNTA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_DIAG_ARR */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_DIAG_ABA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_TIRA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_TIRA_ARR */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CAMINA_TIRA_ABA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_TIRA */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_TIRA_ARR */
    {3, 3, 3, 3, 3, 3, 3, 3, 3, 3},   /* CORRE_TIRA_ABA */
};

/* al terminar: SIG_REPITE, SIG_QUEDA o la animación que sigue */
static const unsigned char sera_sig[ANIM_TOTAL] = {
    SIG_REPITE,   /* QUIETO */
    SIG_REPITE,   /* CAMINA */
    SIG_REPITE,   /* CORRE */
    SIG_QUEDA,   /* DERRAPE */
    SIG_QUEDA,   /* SUBE */
    SIG_REPITE,   /* CAE */
    SIG_QUEDA,   /* ATERRIZA */
    SIG_QUEDA,   /* AGACHADO */
    SIG_QUEDA,   /* APUNTA */
    SIG_QUEDA,   /* APUNTA_DIAG_ARR */
    SIG_QUEDA,   /* APUNTA_ARRIBA */
    SIG_QUEDA,   /* APUNTA_DIAG_ABA */
    SIG_REPITE,   /* CORRE_APUNTA */
    SIG_REPITE,   /* CORRE_DIAG_ARR */
    SIG_REPITE,   /* CORRE_DIAG_ABA */
    SIG_QUEDA,   /* AGACHADO_APUNTA */
    SIG_REPITE,   /* PARED */
    SIG_REPITE,   /* DASH */
    SIG_QUEDA,   /* APUNTA_ABAJO */
    SIG_REPITE,   /* BARRIDA */
    SIG_REPITE,   /* BOLA */
    SIG_QUEDA,   /* DESACOPLE */
    SIG_REPITE,   /* INERTE */
    SIG_QUEDA,   /* DEFENSA */
    SIG_REPITE,   /* ASCENSO */
    SIG_REPITE,   /* COLGADO */
    SIG_QUEDA,   /* GOLPE */
    SIG_QUEDA,   /* APAGADO */
    ANIM_CAMINA,   /* ARRANCA */
    ANIM_QUIETO,   /* FRENA */
    ANIM_QUIETO,   /* GIRA */
    ANIM_SUBE,   /* DESPEGA */
    ANIM_QUIETO,   /* ATERRIZA_SUAVE */
    SIG_REPITE,   /* SALTO_GIRO */
    SIG_REPITE,   /* CAMINA_APUNTA */
    SIG_REPITE,   /* CAMINA_DIAG_ARR */
    SIG_REPITE,   /* CAMINA_DIAG_ABA */
    SIG_REPITE,   /* CAMINA_TIRA */
    SIG_REPITE,   /* CAMINA_TIRA_ARR */
    SIG_REPITE,   /* CAMINA_TIRA_ABA */
    SIG_REPITE,   /* CORRE_TIRA */
    SIG_REPITE,   /* CORRE_TIRA_ARR */
    SIG_REPITE,   /* CORRE_TIRA_ABA */
};

/* punto de disparo (boca del cañón, o la mano si no hay cañón) respecto de los pies,
   mirando a la derecha: {dx, dy} */
static const signed char sera_mano[ANIM_TOTAL][SERA_MAXC][2] = {
    {{9,-23}, {9,-23}, {9,-24}, {9,-24}, {9,-24}, {9,-24}, {9,-24}, {9,-23}},
    {{8,-24}, {4,-23}, {1,-22}, {0,-22}, {1,-22}, {4,-23}, {7,-23}, {11,-24}, {14,-25}, {16,-26}, {15,-25}, {12,-25}},
    {{17,-27}, {12,-27}, {10,-29}, {10,-28}, {14,-28}, {18,-31}, {22,-36}, {24,-40}, {24,-37}, {22,-31}},
    {{18,-30}, {19,-30}},
    {{20,-33}, {20,-34}, {20,-34}},
    {{20,-33}, {20,-33}, {20,-33}},
    {{24,-24}},
    {{20,-18}},
    {{32,-44}, {26,-45}, {29,-44}},
    {{22,-64}, {18,-62}, {20,-63}},
    {{7,-72}, {5,-68}, {6,-70}},
    {{24,-23}, {21,-28}, {23,-25}},
    {{35,-41}, {36,-43}, {36,-44}, {36,-43}, {36,-41}, {35,-41}, {36,-43}, {36,-44}, {36,-43}, {36,-41}},
    {{27,-61}, {27,-63}, {27,-64}, {27,-63}, {27,-61}, {27,-61}, {27,-63}, {27,-64}, {27,-63}, {27,-61}},
    {{27,-21}, {27,-23}, {27,-24}, {27,-23}, {27,-21}, {27,-21}, {27,-23}, {27,-24}, {27,-23}, {27,-21}},
    {{33,-31}, {27,-33}, {30,-32}},
    {{16,-62}, {16,-62}},
    {{2,-18}, {2,-17}},
    {{7,-22}, {7,-25}, {7,-23}},
    {{34,-18}, {34,-19}},
    {{0,-9}, {0,-9}, {0,-9}, {0,-9}},
    {{21,-28}, {20,-30}, {19,-32}},
    {{11,-23}, {11,-23}},
    {{32,-44}},
    {{5,-71}, {5,-71}},
    {{5,-65}, {5,-65}},
    {{12,-56}},
    {{17,-11}, {30,-10}},
    {{6,-23}, {3,-22}},
    {{19,-30}, {15,-25}, {11,-23}},
    {{15,-24}, {12,-24}},
    {{24,-32}, {20,-33}},
    {{22,-26}, {15,-24}},
    {{18,-30}, {14,-17}, {2,-10}, {-11,-14}, {-18,-26}, {-14,-39}, {-2,-46}, {11,-42}},
    {{32,-44}, {33,-43}, {33,-43}, {33,-43}, {33,-43}, {33,-43}, {32,-44}, {33,-43}, {33,-43}, {33,-43}, {33,-43}, {33,-43}},
    {{24,-64}, {24,-64}, {24,-63}, {25,-63}, {24,-63}, {24,-64}, {24,-64}, {24,-64}, {24,-63}, {25,-63}, {24,-63}, {24,-64}},
    {{24,-24}, {24,-23}, {24,-23}, {25,-23}, {24,-23}, {24,-23}, {24,-24}, {24,-23}, {24,-23}, {25,-23}, {24,-23}, {24,-23}},
    {{26,-46}, {27,-45}, {27,-45}, {27,-45}, {27,-45}, {27,-45}, {26,-46}, {27,-45}, {27,-45}, {27,-45}, {27,-45}, {27,-45}},
    {{19,-63}, {20,-62}, {20,-62}, {20,-62}, {20,-62}, {20,-62}, {19,-63}, {20,-62}, {20,-62}, {20,-62}, {20,-62}, {20,-62}},
    {{20,-28}, {21,-28}, {21,-27}, {21,-27}, {21,-27}, {21,-28}, {20,-28}, {21,-28}, {21,-27}, {21,-27}, {21,-27}, {21,-28}},
    {{29,-43}, {30,-45}, {30,-47}, {30,-45}, {30,-43}, {29,-43}, {30,-45}, {30,-47}, {30,-45}, {30,-43}},
    {{22,-60}, {23,-62}, {23,-63}, {23,-62}, {23,-60}, {22,-60}, {23,-62}, {23,-63}, {23,-62}, {23,-60}},
    {{23,-25}, {24,-27}, {24,-29}, {24,-27}, {24,-25}, {23,-25}, {24,-27}, {24,-29}, {24,-27}, {24,-25}},
};
