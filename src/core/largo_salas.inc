/* Generado por tools/largo/exportar.py: no editar a mano. La incluye src/core/salas.c. */
static const Puerta l1_puertas[] = { { LADO_DER, CERR_LIBRE, SALA_L2, 0, 1, 255, 40, 49, 318, 319 } };
static const Puerta l2_puertas[] = { { LADO_IZQ, CERR_LIBRE, SALA_L1, 0, 1, 255, 14, 23, 0, 1 } };
#define LARGO_SALAS_TABLA \
    [SALA_L1] = { .w = 320, .h = 56, .toma_y = -1, .inicio_x = 56, .inicio_y = 400, .puertas = l1_puertas, .n_puertas = 1 }, \
    [SALA_L2] = { .w = 120, .h = 28, .toma_y = -1, .inicio_x = 60, .inicio_y = 192, .puertas = l2_puertas, .n_puertas = 1 },
