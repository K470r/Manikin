/* Las salas del juego: colisión, toma de datos, riel, punto de inicio y líquidos. Código portable. */
#include "core/sala.h"
#include "core/salas_col.h"

const Sala salas[SALAS_N] = {
    [SALA_RECARGA] = { &sala_recarga_col[0][0], SALA_RECARGA_W, SALA_RECARGA_H, 0, -1, 0, 0,
                       RECARGA_INICIO_X, RECARGA_INICIO_Y, 0, { { 0 } } },
    [SALA_PRUEBA] = { &sala_prueba_col[0][0], SALA_PRUEBA_W, SALA_PRUEBA_H,
                      1024, 256,            /* toma bajo el entrepiso (filas 30-31) */
                      904, 1160, 64, 464, 0, { { 0 } } },
    [SALA_LIQUIDOS] = { &sala_liquidos_col[0][0], SALA_LIQUIDOS_W, SALA_LIQUIDOS_H, 0, -1, 0, 0,
                        LIQUIDOS_INICIO_X, LIQUIDOS_INICIO_Y, 2,
                        { { LIQUIDOS_AGUA_X0, LIQUIDOS_AGUA_X1, LIQUIDOS_AGUA_Y, LIQ_AGUA },
                          { LIQUIDOS_MAGMA_X0, LIQUIDOS_MAGMA_X1, LIQUIDOS_MAGMA_Y, LIQ_MAGMA } } },
};
