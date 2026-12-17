/* Sala: mapa de colisión por tiles de 8x8 y lo que la sala tiene (toma de datos, riel, líquidos).
 * Código portable: compila en el PC y en la Genesis. Las salas están en src/core/salas.c. */
#pragma once
#include "core/tipos.h"
#include "core/nivel1_ids.h"

#define SALA_PRUEBA_W 160
#define SALA_PRUEBA_H 64
extern const unsigned char sala_prueba_col[SALA_PRUEBA_H][SALA_PRUEBA_W];

enum { LIQ_NADA = 0, LIQ_AGUA, LIQ_MAGMA };
#define LIQ_MAX 2

/* Líquido: llena de x0 a x1 (px) desde la superficie y hasta el fondo de la sala. */
typedef struct { int16_t x0, x1, y; uint8_t tipo; } Liquido;

/* --- nivel 1: puertas entre salas, cosas de cada sala y bloqueos (puertas cerradas) --- */
enum { LADO_IZQ = 0, LADO_DER, LADO_ARR, LADO_ABA };
/* lo que pide una puerta (tools/nivel1/mapa.py) */
enum { CERR_LIBRE = 0, CERR_UNA_VIA, CERR_CHISPA, CERR_BARRIDA, CERR_LUZ, CERR_JEFE, CERR_TERMINAL, CERR_DESACOPLE,
       CERR_GUARDIA, CERR_CABLE, CERR_ESFERA, CERR_DOBLE, CERR_OVERCLOCK };
typedef struct {
    uint8_t lado, cerrojo, destino, pareja;  /* destino: SALA_*; pareja: su puerta en la sala de destino */
    uint8_t entra;              /* 0: puerta de una vía que no se abre desde este lado */
    uint8_t bit;                /* bit de Partida.puertas que la deja abierta (255 = ninguno) */
    uint8_t r0, r1, c0, c1;     /* el hueco, en tiles */
} Puerta;

enum { COSA_RASTREADOR = 0, COSA_TERRESTRE, COSA_ROEDOR, COSA_MANIQUI, COSA_VAINA, COSA_SOLDADO, COSA_CHISPA,
       COSA_BARRIDA, COSA_CELDA, COSA_FRAGMENTO, COSA_PEDESTAL, COSA_MAPA, COSA_TERMINAL, COSA_CABLE_PELADO,
       COSA_VENTILADOR, COSA_VAPOR, COSA_JEFE, COSA_SALIDA };
typedef struct { uint8_t tipo; int16_t extra; int16_t x, y; } Cosa;   /* px de la sala; y = pies */

#define BLOQ_MAX 8
typedef struct { int16_t x0, y0, x1, y1; uint8_t puerta; } Bloqueo;   /* px; x1, y1 fuera */

typedef struct {
    const unsigned char *col;   /* w*h bytes, 1 = sólido */
    int16_t w, h;               /* en tiles */
    int16_t toma_x, toma_y;     /* toma de datos del techo (px); toma_y < 0 si no hay */
    int16_t riel_x0, riel_x1;   /* riel colgante bajo el techo de la toma (px) */
    int16_t inicio_x, inicio_y; /* donde aparece SERA (pies, px) */
    uint8_t n_liq;
    Liquido liq[LIQ_MAX];
    const Puerta *puertas; uint8_t n_puertas;
    const Cosa *cosas; uint8_t n_cosas;
    uint8_t mapa_x, mapa_y, mapa_w, mapa_h;   /* lugar en el mapa de la zona, en pantallas */
    uint8_t oscura;
    uint8_t n_bloq;             /* puertas cerradas de la sala (las pone mundo_init según la partida) */
    Bloqueo bloq[BLOQ_MAX];
} Sala;

/* Z1..Z9: vitrinas de las zonas realistas (la sala de muestra de cada zona, para recorrerla con SERA) */
enum { SALA_RECARGA = 0, SALA_PRUEBA, SALA_LIQUIDOS, SALA_Z1, SALA_Z2, SALA_Z3, SALA_Z4, SALA_Z5, SALA_Z6,
       SALA_Z7, SALA_Z8, SALA_Z9, SALA_ATRIO, N1_IDS, SALAS_N };
#define SALA_N1_PRIMERA SALA_N1_BODEGA
static inline int sala_es_n1(int s) { return s >= SALA_N1_PRIMERA && s < SALAS_N; }
extern const Sala salas[SALAS_N];

static inline int sala_solida(const Sala *s, int32_t px, int32_t py)
{
    if (px < 0 || py < 0) return 1;
    int32_t tx = px >> 3, ty = py >> 3;
    if (tx >= s->w || ty >= s->h) return 1;
    if (s->col[ty * s->w + tx]) return 1;
    for (int i = 0; i < s->n_bloq; i++) {
        const Bloqueo *b = &s->bloq[i];
        if (px >= b->x0 && px < b->x1 && py >= b->y0 && py < b->y1) return 1;
    }
    return 0;
}

/* ¿qué líquido hay en el punto (px, py)? */
static inline uint8_t sala_liquido(const Sala *s, int32_t px, int32_t py)
{
    for (int i = 0; i < s->n_liq; i++) {
        const Liquido *l = &s->liq[i];
        if (px >= l->x0 && px < l->x1 && py >= l->y) return l->tipo;
    }
    return LIQ_NADA;
}
