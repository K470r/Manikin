/* Generado por tools/largo/exportar.py: no editar a mano. La incluye src/core/salas.c. */
static const Puerta l1_puertas[] = { { LADO_DER, CERR_LIBRE, SALA_L2, 0, 1, 255, 40, 49, 318, 319 } };
static const Puerta l2_puertas[] = { { LADO_IZQ, CERR_LIBRE, SALA_L1, 0, 1, 255, 14, 23, 0, 1 } };
static const Puerta l3_puertas[] = { { LADO_DER, CERR_LIBRE, SALA_N1_VENTAS, 0, 1, 255, 15, 24, 198, 199 }, { LADO_ARR, CERR_DESACOPLE, SALA_N1_DUCTO, 0, 1, 255, 0, 2, 58, 63 } };
static const Cosa l3_cosas[] = { { COSA_PEDESTAL, 0, 84, 200 } };
static const Puerta l4_puertas[] = { { LADO_IZQ, CERR_LIBRE, SALA_INICIO, 0, 1, 255, 16, 24, 0, 1 }, { LADO_ARR, CERR_CHISPA, SALA_N1_TRASERA, 1, 1, 0, 0, 2, 60, 67 }, { LADO_ARR, CERR_UNA_VIA, SALA_N1_ELECTRONICA, 0, 0, 1, 0, 2, 116, 123 }, { LADO_DER, CERR_LIBRE, SALA_N1_ATRIO, 0, 1, 255, 10, 24, 198, 199 }, { LADO_ABA, CERR_ESFERA, SALA_N1_CALDERAS, 0, 1, 255, 25, 27, 142, 145 } };
static const Cosa l4_cosas[] = { { COSA_CABLE_PELADO, 864, 808, 200 } };
#define LARGO_SALAS_TABLA \
    [SALA_L1] = { .w = 320, .h = 56, .toma_y = -1, .inicio_x = 56, .inicio_y = 400, .puertas = l1_puertas, .n_puertas = 1 }, \
    [SALA_L2] = { .w = 120, .h = 28, .toma_y = -1, .inicio_x = 60, .inicio_y = 192, .puertas = l2_puertas, .n_puertas = 1 }, \
    [SALA_L3] = { .w = 200, .h = 28, .toma_y = -1, .inicio_x = 84, .inicio_y = 200, .puertas = l3_puertas, .n_puertas = 2, .cosas = l3_cosas, .n_cosas = 1 }, \
    [SALA_L4] = { .w = 200, .h = 28, .toma_y = -1, .inicio_x = 100, .inicio_y = 200, .puertas = l4_puertas, .n_puertas = 5, .cosas = l4_cosas, .n_cosas = 1 },
