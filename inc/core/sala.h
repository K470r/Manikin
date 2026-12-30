/* Sala: mapa de colisión por tiles de 8x8 y lo que la sala tiene (toma de datos, riel, líquidos).
 * Código portable: compila en el PC y en la Genesis. Las salas están en src/core/salas.c. */
#pragma once
#include "core/tipos.h"
#include "core/nivel1_ids.h"
#include "core/largo_ids.h"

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
    uint16_t r0, r1, c0, c1;    /* el hueco, en tiles (una sala larga pasa de 255) */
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
    const uint8_t *bloques;     /* salas largas, en vez de col: (w/2)*(h/2) bytes, uno por bloque de 16x16. Bits 0 a 3:
                                   sus cuartos de 8x8 sólidos, en orden de lectura; bits 4 a 7: clase (sin uso aún) */
    int16_t ram_x0, ram_y0, ram_x1, ram_y1;   /* piso inclinado, de punta a punta (px; ram_x1 = 0: no hay). La cuadrícula queda debajo */
} Sala;

/* Z1..Z9: vitrinas de las zonas realistas (la sala de muestra de cada zona, para recorrerla con SERA) */
enum { SALA_RECARGA = 0, SALA_PRUEBA, SALA_LIQUIDOS, SALA_Z1, SALA_Z2, SALA_Z3, SALA_Z4, SALA_Z5, SALA_Z6,
       SALA_Z7, SALA_Z8, SALA_Z9, SALA_ATRIO, N1_IDS, LARGO_IDS,
       SALA_JEFE_CENTRO, SALAS_N };      /* la vitrina principal: la arena del jefe, una pantalla (core/jefe.h) */
#define SALA_N1_PRIMERA SALA_N1_BODEGA
static inline int sala_es_n1(int s) { return s >= SALA_N1_PRIMERA && s < SALA_N1_PRIMERA + N1_SALAS; }
/* salas largas (docs/TECNICA_MUNDOS.md): su colisión va por bloques y se descomprime al entrar */
/* La bodega, el piso de ventas y el atrio largos ocupan el lugar de las salas 1, 3 y 6 (las SALA_N1_* de antes quedan solo en
 * el menú de prueba). El juego empieza en la bodega. */
#define SALA_INICIO SALA_L3
#define SALA_VENTAS_L SALA_L4
#define SALA_ATRIO_L SALA_L5
#define SALA_ELECTRONICA_L SALA_L6
#define SALA_PATIO_L SALA_L7
#define SALA_FERRETERIA_L SALA_L8
#define SALA_ESCALERA_L SALA_L9
#define SALA_PASILLO_L SALA_L10
#define SALA_JUGUETES_L SALA_L11
#define SALA_ANTESALA_L SALA_L12
#define SALA_RAMPA_L SALA_L13
#define SALA_ESTACIONA_L SALA_L14
#define SALA_SALIDA_L SALA_L15
#define SALA_OFICINA_L SALA_L16
#define SALA_CINE_L SALA_L17
#define SALA_DUCTO_CINE_L SALA_L18
static inline int sala_es_juego(int s) { return sala_es_n1(s) || s == SALA_INICIO || s == SALA_VENTAS_L || s == SALA_ATRIO_L || s == SALA_ELECTRONICA_L || s == SALA_PATIO_L || s == SALA_FERRETERIA_L || s == SALA_ESCALERA_L || s == SALA_PASILLO_L || s == SALA_JUGUETES_L || s == SALA_ANTESALA_L || s == SALA_RAMPA_L || s == SALA_ESTACIONA_L || s == SALA_SALIDA_L || s == SALA_OFICINA_L || s == SALA_CINE_L || s == SALA_DUCTO_CINE_L || s == SALA_JEFE_CENTRO; }     /* las demás son de prueba */
/* su lugar en el mapa */
static inline int sala_en_mapa(int s) { return s == SALA_INICIO ? 0 : (s == SALA_JEFE_CENTRO ? SALA_N1_VITRINA : s == SALA_VENTAS_L ? SALA_N1_VENTAS : s == SALA_ATRIO_L ? SALA_N1_ATRIO : s == SALA_ELECTRONICA_L ? SALA_N1_ELECTRONICA : s == SALA_PATIO_L ? SALA_N1_PATIO : s == SALA_FERRETERIA_L ? SALA_N1_FERRETERIA : s == SALA_ESCALERA_L ? SALA_N1_ESCALERA : s == SALA_PASILLO_L ? SALA_N1_PASILLO : s == SALA_JUGUETES_L ? SALA_N1_JUGUETES : s == SALA_ANTESALA_L ? SALA_N1_ANTESALA : s == SALA_RAMPA_L ? SALA_N1_RAMPA : s == SALA_ESTACIONA_L ? SALA_N1_ESTACIONAMIENTO : s == SALA_SALIDA_L ? SALA_N1_SALIDA : s == SALA_OFICINA_L ? SALA_N1_OFICINA : s == SALA_CINE_L ? SALA_N1_CINE : s == SALA_DUCTO_CINE_L ? SALA_N1_DUCTO_CINE : s) - SALA_N1_PRIMERA; }
static inline int sala_es_larga(int s) { return s >= SALA_L1 && s < SALA_JEFE_CENTRO; }
extern const Sala salas[SALAS_N];

static inline int sala_solida(const Sala *s, int32_t px, int32_t py)
{
    if (px < 0 || py < 0) return 1;
    int32_t tx = px >> 3, ty = py >> 3;
    if (tx >= s->w || ty >= s->h) return 1;
    if (s->bloques) {
        uint8_t b = s->bloques[(uint16_t)((uint16_t)(ty >> 1) * (uint16_t)(s->w >> 1)) + (tx >> 1)];
        if (b >> (((ty & 1) << 1) | (tx & 1)) & 1) return 1;
    } else if (s->col[ty * s->w + tx]) return 1;
    for (int i = 0; i < s->n_bloq; i++) {
        const Bloqueo *b = &s->bloq[i];
        if (px >= b->x0 && px < b->x1 && py >= b->y0 && py < b->y1) return 1;
    }
    return 0;
}

/* ¿hay algún tile sólido (o borde de la sala) en la caja de píxeles x0..x1, y0..y1? Sin contar los bloqueos. Mira cada
 * tile una sola vez, con cuentas de 16 bits: preguntar punto por punto le costaba a la 68000 medio cuadro. */
static inline int sala_caja(const Sala *s, int32_t x0, int32_t y0, int32_t x1, int32_t y1)
{
    if (x0 < 0 || y0 < 0) return 1;
    int16_t c0 = (int16_t)x0 >> 3, c1 = (int16_t)x1 >> 3, r0 = (int16_t)y0 >> 3, r1 = (int16_t)y1 >> 3;
    if (c1 >= s->w || r1 >= s->h) return 1;
    if (s->bloques) {
        /* máscaras de los cuartos que toca la caja: en las columnas de los bordes, en la primera fila y en la última.
         * SERA y casi todo lo demás ocupa uno o dos bloques de ancho: esos casos van aparte, sin nada de más. */
        int16_t paso = s->w >> 1, n = (c1 >> 1) - (c0 >> 1), filas = (r1 >> 1) - (r0 >> 1);
        uint8_t izq = c0 & 1 ? 10 : 15, der = c1 & 1 ? 15 : 5, fila = r0 & 1 ? 12 : 15, ult = r1 & 1 ? 15 : 3;
        const uint8_t *f = s->bloques + (uint16_t)((uint16_t)(r0 >> 1) * (uint16_t)paso) + (c0 >> 1);
        if (!filas) fila &= ult;
        if (n == 0) {
            izq &= der;
            if (f[0] & izq & fila) return 1;
            while (--filas > 0) { f += paso; if (*f & izq) return 1; }
            return filas == 0 && (f[paso] & izq & ult);
        }
        if (n == 1) {
            if (((f[0] & izq) | (f[1] & der)) & fila) return 1;
            while (--filas > 0) { f += paso; if ((f[0] & izq) | (f[1] & der)) return 1; }
            return filas == 0 && (((f[paso] & izq) | (f[paso + 1] & der)) & ult);
        }
        for (;; filas--, f += paso) {
            uint8_t v = (f[0] & izq) | (f[n] & der);
            for (int16_t b = n - 1; b > 0; b--) v |= f[b];
            if (v & fila) return 1;
            if (!filas) return 0;
            fila = filas == 1 ? ult : 15;
        }
    }
    const uint8_t *f = s->col + (uint32_t)((uint16_t)r0 * (uint16_t)s->w);
    for (int16_t r = r0; r <= r1; r++, f += s->w)
        for (int16_t c = c0; c <= c1; c++) if (f[c]) return 1;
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
