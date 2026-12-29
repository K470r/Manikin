/* Las salas del juego: colisión, toma de datos, riel, punto de inicio y líquidos. Código portable. */
#include "core/sala.h"
#include "core/salas_col.h"
#include "core/vitrinas_col.h"
#include "nivel1_salas.inc"
#include "largo_salas.inc"

#define VITRINA(n, nl, ...) { &vitrina##n##_col[0][0], VITRINA_W, VITRINA_H, 0, -1, 0, 0, \
    VITRINA##n##_INICIO_X, VITRINA##n##_INICIO_Y, nl, { __VA_ARGS__ } }

/* la vitrina principal, arena del jefe: una pantalla con el piso en 216 y la única puerta a la derecha */
#define V8 0, 0, 0, 0, 0, 0, 0, 0
#define V40 V8, V8, V8, V8, V8
#define L8 1, 1, 1, 1, 1, 1, 1, 1
static const unsigned char jefe_col[40 * 28] = {
    V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40, V40,
    V40, V40, V40, V40, V40, V40, V40, V40, V40, L8, L8, L8, L8, L8 };
static const Puerta jefe_puertas[1] = { { LADO_DER, CERR_JEFE, SALA_ANTESALA_L, 1, 1, 255, 17, 26, 38, 39 } };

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
    [SALA_Z1] = VITRINA(1, 0, { 0 }), [SALA_Z2] = VITRINA(2, 0, { 0 }), [SALA_Z3] = VITRINA(3, 0, { 0 }),
    [SALA_Z4] = VITRINA(4, 0, { 0 }), [SALA_Z5] = VITRINA(5, 0, { 0 }),
    [SALA_Z6] = VITRINA(6, 1, VITRINA6_LIQ0), [SALA_Z7] = VITRINA(7, 1, VITRINA7_LIQ0),
    [SALA_Z8] = VITRINA(8, 0, { 0 }), [SALA_Z9] = VITRINA(9, 0, { 0 }),
    /* atrio colapsado del centro comercial: sala vertical de 4 pisos (tools/realista/sala_atrio.py) */
    [SALA_ATRIO] = { &atrio_col[0][0], ATRIO_W, ATRIO_H, 0, -1, 0, 0, ATRIO_INICIO_X, ATRIO_INICIO_Y, 0, { { 0 } } },
    /* nivel 1: las 25 salas del centro comercial (tools/nivel1/exportar.py) */
    N1_SALAS_TABLA
    /* salas largas: prototipo de la fase 1 (tools/largo/exportar.py) */
    LARGO_SALAS_TABLA
    [SALA_JEFE_CENTRO] = { .col = jefe_col, .w = 40, .h = 28, .toma_y = -1, .inicio_x = 290, .inicio_y = 216,
                           .puertas = jefe_puertas, .n_puertas = 1 },
};
