/* Generado por tools/realista/exportar.py: no editar a mano. Solo lo incluye src/fondo.c. */
#pragma once
#include "fondo.h"
#include "real.h"

#define REALES_N 11

static const u16 r1_pal0[16] = {0x000, 0x444, 0xA8A, 0x222, 0x868, 0xCCC, 0x224, 0x888, 0x646, 0xAAA, 0x228, 0xCC6, 0x666, 0xEEE, 0xA8C, 0x44C};
static const u16 r1_pal1[16] = {0x000, 0x444, 0xA8A, 0x222, 0x868, 0xCCC, 0x422, 0xCC6, 0xA66, 0x66E, 0x888, 0x448, 0xEEA, 0xAAC, 0x644, 0x8AA};
static const FondoBanda r1_bandas[] = {{0, 256, 128, 0}};
static const FondoAnim r1_anims[] = {{0, 0, 0, 0, 0, 0}};
static const FondoOnda r1_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r1_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r2_pal0[16] = {0x000, 0x446, 0x68C, 0x8CE, 0x46A, 0x224, 0x222, 0x6AC, 0x46C, 0x246, 0x448, 0x8EE, 0x468, 0x002, 0x48C, 0x226};
static const u16 r2_pal1[16] = {0x000, 0x446, 0x68C, 0x8CE, 0x46A, 0x224, 0x222, 0xCEE, 0x468, 0x8EE, 0x000, 0x448, 0x4AC, 0x002, 0x26C, 0x026};
static const FondoBanda r2_bandas[] = {{0, 24, 108, 77}, {24, 42, 77, 41}, {42, 58, 51, 18}, {58, 208, 128, 0}, {208, 256, 141, 0}};
static const FondoAnim r2_anims[] = {{0, 0, 117, 8, 5, 0}, {0, 117, 80, 8, 5, 29952}, {0, 197, 18, 8, 5, 50432}};
static const FondoOnda r2_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r2_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r3_pal0[16] = {0x000, 0x644, 0x422, 0x888, 0xACE, 0x866, 0x444, 0x222, 0x864, 0x68C, 0x000, 0x442, 0x468, 0xAAC, 0x46C, 0xEEE};
static const u16 r3_pal1[16] = {0x000, 0x644, 0x422, 0x888, 0xACE, 0x866, 0x444, 0x222, 0x864, 0x68C, 0x000, 0xA88, 0x448, 0x646, 0xAAA, 0x002};
static const FondoBanda r3_bandas[] = {{0, 22, 102, 115}, {22, 42, 72, 64}, {42, 60, 46, 26}, {60, 200, 128, 0}, {200, 256, 141, 0}};
static const FondoAnim r3_anims[] = {{0, 0, 128, 8, 5, 0}, {0, 128, 160, 8, 5, 32768}};
static const FondoOnda r3_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r3_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r4_pal0[16] = {0x000, 0x464, 0x8A8, 0xACA, 0x486, 0x222, 0x4A8, 0x244, 0x000, 0x468, 0xAEC, 0x446, 0x688, 0xAAA, 0x000, 0x000};
static const u16 r4_pal1[16] = {0x000, 0x464, 0x8A8, 0xACA, 0x486, 0x222, 0x4A8, 0x244, 0x000, 0x6C8, 0xE8E, 0x688, 0x444, 0x446, 0xCEA, 0x68A};
static const FondoBanda r4_bandas[] = {{0, 64, 128, 0}, {64, 112, 26, 0}, {112, 176, 64, 0}, {176, 256, 128, 0}};
static const FondoAnim r4_anims[] = {{0, 0, 40, 8, 5, 0}};
static const FondoOnda r4_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r4_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r5_pal0[16] = {0x000, 0x664, 0xCCA, 0x644, 0x222, 0x888, 0x000, 0xEEE, 0xEAC, 0x868, 0x444, 0x866, 0xA8A, 0xAAA, 0xECE, 0x200};
static const u16 r5_pal1[16] = {0x000, 0x664, 0xCCA, 0x644, 0x222, 0x888, 0x000, 0xA88, 0xEEC, 0x422, 0x866, 0x666, 0xCC8, 0x8AA, 0xAA6, 0xC8C};
static const FondoBanda r5_bandas[] = {{0, 72, 128, 0}, {72, 176, 56, 0}, {176, 256, 128, 0}};
static const FondoAnim r5_anims[] = {{0, 0, 0, 0, 0, 0}};
static const FondoOnda r5_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r5_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r6_pal0[16] = {0x000, 0x222, 0x886, 0x664, 0x864, 0xAC8, 0xEEA, 0x000, 0xAA8, 0x442, 0xCCA, 0xCE8, 0x000, 0x000, 0x000, 0x000};
static const u16 r6_pal1[16] = {0x000, 0x222, 0x886, 0x664, 0x864, 0xAC8, 0xEEA, 0x000, 0x8C8, 0x442, 0x8A6, 0x644, 0x8A8, 0x000, 0x000, 0x000};
static const u16 r6_agua0[16] = {0x000, 0x220, 0x862, 0x662, 0x862, 0xAA4, 0xCC4, 0x200, 0xA84, 0x440, 0xAA4, 0xAC4, 0x000, 0x000, 0x000, 0x000};
static const u16 r6_agua1[16] = {0x000, 0x220, 0x862, 0x662, 0x862, 0xAA4, 0xCC4, 0x200, 0x8A4, 0x440, 0x882, 0x642, 0x884, 0x000, 0x000, 0x000};
static const FondoBanda r6_bandas[] = {{0, 72, 128, 0}, {72, 150, 56, 0}, {150, 256, 128, 0}};
static const FondoAnim r6_anims[] = {{0, 0, 0, 0, 0, 0}};
static const FondoOnda r6_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r6_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r7_pal0[16] = {0x000, 0x022, 0x28E, 0x226, 0x248, 0x26C, 0x000, 0x224, 0x002, 0x246, 0x024, 0x28C, 0x26A, 0x4CE, 0x2AE, 0x24A};
static const u16 r7_pal1[16] = {0x000, 0x022, 0x28E, 0x226, 0x248, 0x26C, 0x000, 0x024, 0x2AE, 0x26A, 0x4CE, 0x002, 0x24A, 0x246, 0x48C, 0x000};
static const FondoBanda r7_bandas[] = {{0, 64, 128, 0}, {64, 168, 56, 0}, {168, 256, 128, 0}};
static const FondoAnim r7_anims[] = {{0, 0, 72, 8, 5, 0}, {0, 72, 72, 8, 5, 18432}};
static const FondoOnda r7_ondas[] = {{2, 168, 256, 24, 3640, 2190}};
static const FondoCiclo r7_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r8_pal0[16] = {0x000, 0xEAC, 0x422, 0xA48, 0x624, 0xC88, 0x846, 0x424, 0xEEA, 0x644, 0x222, 0x000, 0x866, 0xCA6, 0xE6A, 0x200};
static const u16 r8_pal1[16] = {0x000, 0xEAC, 0x422, 0xA48, 0x624, 0xC88, 0x846, 0x424, 0xEEA, 0x644, 0x222, 0xEC6, 0xA84, 0xE8C, 0x000, 0xC6A};
static const FondoBanda r8_bandas[] = {{0, 72, 90, 31}, {72, 176, 15, 0}, {176, 256, 128, 0}};
static const FondoAnim r8_anims[] = {{0, 0, 242, 8, 5, 0}};
static const FondoOnda r8_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r8_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r9_pal0[16] = {0x000, 0x664, 0x222, 0x442, 0xACA, 0x444, 0x686, 0x000, 0x242, 0x6AC, 0xCEA, 0x220, 0x8A8, 0x464, 0x48A, 0x000};
static const u16 r9_pal1[16] = {0x000, 0x664, 0x222, 0x442, 0xACA, 0x444, 0x686, 0x000, 0x8A6, 0xCEC, 0x464, 0x242, 0x48A, 0x684, 0xAC6, 0x6AC};
static const FondoBanda r9_bandas[] = {{0, 64, 128, 0}, {64, 176, 38, 0}, {176, 256, 128, 0}};
static const FondoAnim r9_anims[] = {{0, 0, 192, 8, 5, 0}};
static const FondoOnda r9_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r9_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r10_pal0[16] = {0x000, 0x222, 0xAAA, 0x666, 0x000, 0x444, 0xEEC, 0xCCC, 0xAA8, 0x468, 0x44A, 0x888, 0x664, 0x8C6, 0x220, 0x484};
static const u16 r10_pal1[16] = {0x000, 0x222, 0xAAA, 0x666, 0x000, 0x444, 0xCAC, 0xAA4, 0x668, 0x468, 0xCCC, 0x88A, 0xCC4, 0x646, 0x88C, 0xAE8};
static const FondoBanda r10_bandas[] = {{0, 256, 128, 0}};
static const FondoAnim r10_anims[] = {{0, 0, 0, 0, 0, 0}};
static const FondoOnda r10_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r10_ciclos[] = {{0, 0, 0, 0, NULL}};

static const u16 r11_pal0[16] = {0x000, 0x888, 0x444, 0x000, 0x664, 0x666, 0xAAA, 0x266, 0xC6C, 0x44A, 0x226, 0x222, 0x46E, 0x848, 0xA42, 0xC86};
static const u16 r11_pal1[16] = {0x000, 0x888, 0x444, 0x000, 0xA42, 0x226, 0xCCC, 0x666, 0x48C, 0x68C, 0x222, 0xAAA, 0x446, 0x668, 0x248, 0x46A};
static const FondoBanda r11_bandas[] = {{0, 256, 128, 0}};
static const FondoAnim r11_anims[] = {{0, 0, 0, 0, 0, 0}};
static const FondoOnda r11_ondas[] = {{0, 0, 0, 0, 0, 0}};
static const FondoCiclo r11_ciclos[] = {{0, 0, 0, 0, NULL}};

static const Fondo reales[REALES_N] = {
    {"COMERCIAL", r1_b_tiles, 527, r1_b_mapa, NULL, 0, NULL, r1_pal1, r1_pal0, r1_bandas, 1, r1_anims, 0, NULL, r1_ciclos, 0, r1_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"CIUDAD", r2_b_tiles, 536, r2_b_mapa, NULL, 0, NULL, r2_pal1, r2_pal0, r2_bandas, 5, r2_anims, 3, r2_anim, r2_ciclos, 0, r2_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"MILITAR", r3_b_tiles, 528, r3_b_mapa, NULL, 0, NULL, r3_pal1, r3_pal0, r3_bandas, 5, r3_anims, 2, r3_anim, r3_ciclos, 0, r3_ondas, 0, 0, NULL, NULL, 180, 6, 16},
    {"SELVA", r4_b_tiles, 497, r4_b_mapa, NULL, 0, NULL, r4_pal1, r4_pal0, r4_bandas, 4, r4_anims, 1, r4_anim, r4_ciclos, 0, r4_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"CUEVAS", r5_b_tiles, 482, r5_b_mapa, NULL, 0, NULL, r5_pal1, r5_pal0, r5_bandas, 3, r5_anims, 0, NULL, r5_ciclos, 0, r5_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"INUNDADAS", r6_b_tiles, 488, r6_b_mapa, NULL, 0, NULL, r6_pal1, r6_pal0, r6_bandas, 3, r6_anims, 0, NULL, r6_ciclos, 0, r6_ondas, 0, 134, r6_agua1, r6_agua0, 0, 0, 16},
    {"MAGMA", r7_b_tiles, 477, r7_b_mapa, NULL, 0, NULL, r7_pal1, r7_pal0, r7_bandas, 3, r7_anims, 2, r7_anim, r7_ciclos, 0, r7_ondas, 1, 0, NULL, NULL, 0, 0, 16},
    {"NUCLEO", r8_b_tiles, 471, r8_b_mapa, NULL, 0, NULL, r8_pal1, r8_pal0, r8_bandas, 3, r8_anims, 1, r8_anim, r8_ciclos, 0, r8_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"NAVE", r9_b_tiles, 484, r9_b_mapa, NULL, 0, NULL, r9_pal1, r9_pal0, r9_bandas, 3, r9_anims, 1, r9_anim, r9_ciclos, 0, r9_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"INICIO", r10_b_tiles, 376, r10_b_mapa, NULL, 0, NULL, r10_pal1, r10_pal0, r10_bandas, 1, r10_anims, 0, NULL, r10_ciclos, 0, r10_ondas, 0, 0, NULL, NULL, 0, 0, 16},
    {"ATRIO", r11_b_tiles, 347, r11_b_mapa, NULL, 0, NULL, r11_pal1, r11_pal0, r11_bandas, 1, r11_anims, 0, NULL, r11_ciclos, 0, r11_ondas, 0, 0, NULL, NULL, 0, 0, 16},
};
