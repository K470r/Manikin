/* Generado por tools/largo/exportar.py: no editar a mano. Fichas gráficas de las salas largas (inc/largo.h). */
#pragma once
#include "largo.h"
#include "largo_res.h"

static const u16 l1_pal0[16] = {0x000, 0x444, 0x666, 0x888, 0x664, 0x442, 0x222, 0xCE8, 0xAAC, 0x866, 0x4AA, 0x000, 0x668, 0xAC8, 0x200, 0x448};
static const u16 l1_pal1[16] = {0x000, 0x444, 0x666, 0x888, 0x664, 0x442, 0x222, 0x000, 0xCCC, 0xCAA, 0xAA8, 0x886, 0xEEE, 0x48A, 0x66A, 0x268};
static const FondoBanda l1_bandas[] = {{0, 256, 112, 0}};
static const Fondo l1_fondo = { .nombre = "ESTACION", .b_tiles = l1_fondo_t, .nb = 95, .b_mapa = l1_fondo_m, .pal_b = l1_pal1, .pal_a = l1_pal0, .bandas = l1_bandas, .n_bandas = 1 };
static const u8 *const l1_kit[] = { l1_kit0, l1_kit1, l1_kit2, l1_kit3, l1_kit4 };
static const HitoLargo l1_hitos[] = {
    { 44, 19, 10, 6, 213, (const u32 *)l1_h0_t, (const u16 *)l1_h0_c },
    { 118, 17, 8, 7, 212, (const u32 *)l1_h1_t, (const u16 *)l1_h1_c },
};

static const u16 l2_pal0[16] = {0x000, 0x224, 0x688, 0x444, 0x446, 0x222, 0x686, 0x466, 0xEEE, 0xCE8, 0x6CE, 0x666, 0x8AA, 0x000, 0x6AE, 0x002};
static const u16 l2_pal1[16] = {0x000, 0x224, 0x688, 0x444, 0x446, 0x222, 0x6CE, 0x8AA, 0x246, 0x248, 0x468, 0xACA, 0x8AC, 0x88A, 0x48A, 0x466};
static const FondoBanda l2_bandas[] = {{0, 256, 112, 0}};
static const Fondo l2_fondo = { .nombre = "BOMBAS", .b_tiles = l2_fondo_t, .nb = 93, .b_mapa = l2_fondo_m, .pal_b = l2_pal1, .pal_a = l2_pal0, .bandas = l2_bandas, .n_bandas = 1 };
static const u8 *const l2_kit[] = { l2_kit0, l2_kit1, l2_kit2, l2_kit3, l2_kit4 };
static const HitoLargo l2_hitos[] = {
    { 26, 6, 10, 6, 205, (const u32 *)l2_h0_t, (const u16 *)l2_h0_c },
};

static const SalaLarga salas_largas[2] = {
    { 8, l1_kit, 600, (const u16 *)l1_blq, l1_mapa, l1_col, 160, 28, l1_hitos, 2, &l1_fondo },
    { 8, l2_kit, 523, (const u16 *)l2_blq, l2_mapa, l2_col, 60, 14, l2_hitos, 1, &l2_fondo },
};

#define LARGO_LUGARES \
    [SALA_L1] = { { "INICIO", 56, 400 }, { "VAGON", 640, 400 }, { "TURBINA", 1840, 400 }, { "PUERTA", 2480, 400 } }, \
    [SALA_L2] = { { "INICIO", 60, 192 }, { "CALDERA", 480, 192 }, { "CENTRO", 640, 192 }, { "FINAL", 900, 192 } },
static const char *const largo_nombres[] = { "ESTACION", "BOMBAS" };
