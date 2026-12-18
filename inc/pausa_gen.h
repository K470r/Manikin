/* Generado por tools/pausa/pausa_res.py: no editar a mano. */
#pragma once
#include <genesis.h>

enum { PZ_FONDO, PZ_FONDO_PUNTO, PZ_FONDO_LINEA, PZ_PANEL_E, PZ_PANEL_T, PZ_PANEL_L, PZ_PANEL_F, PZ_PANEL_SEP, PZ_SALA_E, PZ_SALA_T, PZ_SALA_L, PZ_SALA_F, PZ_SALA_TP, PZ_SALA_LP, PZ_DESC_E, PZ_DESC_T, PZ_DESC_L, PZ_DESC_F, PZ_DESC_TP, PZ_DESC_LP, PZ_PEDESTAL, PZ_MARCA, PZ_FRAG_SI, PZ_FRAG_NO, PZ_BARRA_SI, PZ_BARRA_NO, PZ_PUNTO_SI, PZ_PUNTO_NO, PZ_TOTAL };
#define PAUSA_SERA_TW 6
#define PAUSA_SERA_TH 16
#define PAL_PAUSA_MARCA 14
static const u16 pal_pausa[16] = {0x000, 0x200, 0x420, 0x422, 0x640, 0xA80, 0xEE6, 0x840, 0xA60, 0xEE6, 0x422, 0x864, 0x4C2, 0x8EA, 0xEEE, 0x2AE};

/* plano del nivel 1 en pantallas (tools/nivel1/mapa.py): x, y, ancho, alto, pedestal */
#define N1_MAPA_W 11
#define N1_MAPA_H 6
typedef struct { u8 x, y, w, h, pedestal; } SalaMapa;
static const SalaMapa n1_mapa[25] = {
    { 0, 3, 2, 1, 1 },   /* 1 BODEGA */
    { 0, 2, 2, 1, 0 },   /* 2 DUCTO */
    { 2, 3, 2, 1, 0 },   /* 3 VENTAS */
    { 2, 2, 1, 1, 0 },   /* 4 TRASERA */
    { 3, 2, 1, 1, 0 },   /* 5 ELECTRONICA */
    { 4, 1, 1, 3, 0 },   /* 6 ATRIO */
    { 4, 0, 3, 1, 0 },   /* 7 JOYERIA */
    { 2, 1, 2, 1, 0 },   /* 8 JUGUETES */
    { 1, 1, 1, 1, 1 },   /* 9 ANTESALA */
    { 0, 0, 1, 2, 0 },   /* 10 VITRINA */
    { 5, 1, 1, 2, 0 },   /* 11 PATIO */
    { 6, 1, 2, 1, 0 },   /* 12 FERRETERIA */
    { 6, 2, 1, 1, 1 },   /* 13 OFICINA */
    { 7, 2, 1, 1, 0 },   /* 14 CAMARAS */
    { 5, 3, 3, 1, 0 },   /* 15 PASILLO */
    { 8, 0, 1, 4, 0 },   /* 16 ESCALERA */
    { 9, 0, 2, 1, 0 },   /* 17 AZOTEA */
    { 9, 1, 1, 2, 0 },   /* 18 CINE */
    { 10, 2, 1, 1, 0 },   /* 19 DUCTO_CINE */
    { 9, 3, 1, 1, 0 },   /* 20 ENTRADA */
    { 4, 4, 1, 1, 0 },   /* 21 RAMPA */
    { 5, 4, 4, 1, 0 },   /* 22 ESTACIONAMIENTO */
    { 9, 4, 2, 1, 0 },   /* 23 SALIDA */
    { 0, 4, 4, 1, 0 },   /* 24 CALDERAS */
    { 6, 5, 1, 1, 0 },   /* 25 MONTACARGAS */
};
/* puertas: sala (0 = bodega), pantalla x, y del mapa, lado (0 izq, 1 der, 2 arr, 3 aba) */
typedef struct { u8 sala, x, y, lado; } PuertaMapa;
#define N1_PUERTAS 64
static const PuertaMapa n1_puertas_mapa[N1_PUERTAS] = {
    { 0, 1, 3, 1 }, { 0, 1, 3, 2 }, { 1, 1, 2, 3 }, { 1, 1, 2, 1 }, { 2, 2, 3, 0 }, { 2, 2, 3, 2 },
    { 2, 3, 3, 2 }, { 2, 3, 3, 1 }, { 2, 2, 3, 3 }, { 3, 2, 2, 0 }, { 3, 2, 2, 3 }, { 4, 3, 2, 3 },
    { 4, 3, 2, 1 }, { 5, 4, 3, 0 }, { 5, 4, 2, 0 }, { 5, 4, 1, 0 }, { 5, 4, 1, 2 }, { 5, 4, 1, 1 },
    { 5, 4, 2, 1 }, { 5, 4, 3, 1 }, { 5, 4, 3, 3 }, { 6, 4, 0, 3 }, { 7, 3, 1, 1 }, { 7, 2, 1, 0 },
    { 8, 1, 1, 1 }, { 8, 1, 1, 0 }, { 9, 0, 1, 1 }, { 10, 5, 1, 0 }, { 10, 5, 2, 0 }, { 10, 5, 1, 1 },
    { 10, 5, 2, 1 }, { 11, 6, 1, 0 }, { 11, 7, 1, 1 }, { 12, 6, 2, 0 }, { 12, 6, 2, 1 }, { 13, 7, 2, 0 },
    { 14, 5, 3, 0 }, { 14, 7, 3, 1 }, { 15, 8, 1, 0 }, { 15, 8, 3, 0 }, { 15, 8, 0, 1 }, { 15, 8, 1, 1 },
    { 15, 8, 2, 1 }, { 15, 8, 3, 1 }, { 16, 9, 0, 0 }, { 17, 9, 1, 0 }, { 17, 9, 2, 0 }, { 17, 9, 2, 1 },
    { 18, 10, 2, 0 }, { 19, 9, 3, 0 }, { 20, 4, 4, 2 }, { 20, 4, 4, 1 }, { 20, 4, 4, 0 }, { 21, 5, 4, 0 },
    { 21, 8, 4, 1 }, { 21, 6, 4, 3 }, { 22, 9, 4, 0 }, { 23, 2, 4, 2 }, { 23, 3, 4, 1 }, { 24, 6, 5, 2 },
    { 16, 10, 0, 1 }, { 18, 10, 2, 1 }, { 19, 9, 3, 1 }, { 22, 10, 4, 1 },
};
