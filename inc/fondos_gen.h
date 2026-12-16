/* Generado por tools/fondos/fondos.py: no editar a mano. */
#pragma once
#include <genesis.h>
#include "resources.h"

#define FONDOS_N 9

static const u16 z1_pal_b[16] = {0x000, 0x200, 0x402, 0x624, 0x648, 0x422, 0x644, 0x866, 0xAAA, 0x6AC, 0x8CE, 0x880, 0xCC2, 0x82C, 0x226, 0xCEE};
static const u16 z1_pal_a[16] = {0x000, 0x000, 0x422, 0x644, 0x866, 0xCAA, 0xCCC, 0xEEE, 0x468, 0x6AC, 0x860, 0xEC2, 0x6CC, 0x224, 0x44A, 0xCA6};
static const FondoBanda z1_bandas[] = {{0, 24, 16, 0}, {24, 56, 32, 38}, {56, 128, 96, 0}, {128, 256, 128, 0}};
static const FondoAnim z1_anims[] = {{0, 1, 12, 4, 4, 0}};
static const u16 z1_ciclo0[] = {0x82C, 0x82C, 0x204, 0x82C, 0x204, 0x82C, 0x82C, 0x82C};
static const FondoCiclo z1_ciclos[] = {{0, 13, 6, 8, z1_ciclo0}};
static const FondoOnda z1_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const u16 z2_pal_b[16] = {0x000, 0x200, 0x202, 0x204, 0x226, 0x24A, 0x222, 0x224, 0x446, 0x468, 0x06E, 0x2CE, 0x02C, 0x6A0, 0x68A, 0xAEE};
static const u16 z2_pal_a[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0x224, 0x248, 0x26C, 0x4CE, 0x8AA, 0x422, 0x866, 0x02C, 0x08E, 0x8EE};
static const FondoBanda z2_bandas[] = {{0, 32, 8, -64}, {32, 56, 15, 31}, {56, 80, 26, 64}, {80, 104, 41, 154}, {104, 152, 64, 0}, {152, 256, 128, 0}};
static const FondoAnim z2_anims[] = {{0, 1, 6, 4, 5, 0}, {0, 7, 6, 4, 5, 768}, {0, 13, 6, 4, 5, 1536}, {0, 19, 6, 4, 5, 2304}, {0, 25, 6, 4, 5, 3072}, {0, 31, 6, 4, 5, 3840}, {0, 37, 6, 4, 5, 4608}, {0, 43, 6, 4, 5, 5376}, {1, 1, 6, 4, 4, 6144}};
static const FondoCiclo z2_ciclos[] = {{0, 0, 0, 0, NULL}};
static const FondoOnda z2_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const u16 z3_pal_b[16] = {0x000, 0x200, 0x222, 0x422, 0x444, 0x644, 0x666, 0x222, 0x244, 0x466, 0x04C, 0x2AE, 0x226, 0x888, 0x000, 0xEEC};
static const u16 z3_pal_a[16] = {0x000, 0x000, 0x222, 0x244, 0x466, 0x688, 0x464, 0x486, 0x242, 0xAAA, 0xECA, 0xA86, 0x2AC, 0x422, 0x228, 0xEEE};
static const FondoBanda z3_bandas[] = {{0, 32, 15, 77}, {32, 56, 26, 141}, {56, 88, 36, 205}, {88, 112, 51, 256}, {112, 168, 77, 0}, {168, 256, 154, 0}};
static const FondoAnim z3_anims[] = {{0, 1, 6, 4, 5, 0}, {1, 1, 4, 4, 1, 768}};
static const FondoCiclo z3_ciclos[] = {{0, 0, 0, 0, NULL}};
static const FondoOnda z3_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const u16 z4_pal_b[16] = {0x000, 0x46A, 0x48C, 0x6CE, 0x646, 0x644, 0x88A, 0x242, 0x262, 0x484, 0x4A6, 0x220, 0xCC6, 0xEEC, 0x422, 0xAEE};
static const u16 z4_pal_a[16] = {0x000, 0x000, 0x020, 0x042, 0x262, 0x284, 0x4A6, 0x224, 0x246, 0x468, 0xA2A, 0xC6E, 0x4CC, 0x222, 0x244, 0x6C8};
static const FondoBanda z4_bandas[] = {{0, 48, 10, 26}, {48, 104, 20, 0}, {104, 120, 31, 90}, {120, 168, 64, 0}, {168, 256, 128, 0}};
static const FondoAnim z4_anims[] = {{0, 1, 12, 4, 2, 0}, {0, 13, 12, 4, 2, 1536}};
static const u16 z4_ciclo0[] = {0xC6E, 0xE4C, 0xEAE, 0xE4C};
static const FondoCiclo z4_ciclos[] = {{1, 11, 10, 4, z4_ciclo0}};
static const FondoOnda z4_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const u16 z5_pal_b[16] = {0x000, 0x202, 0x424, 0x624, 0x846, 0x222, 0xA80, 0xEC4, 0xEEA, 0x402, 0xA48, 0xE8C, 0x866, 0x200, 0x422, 0xEEE};
static const u16 z5_pal_a[16] = {0x000, 0x000, 0x202, 0x424, 0x646, 0x868, 0x422, 0x860, 0xEC2, 0xEEC, 0xC6A, 0xEAE, 0x644, 0x866, 0x402, 0xEEE};
static const FondoBanda z5_bandas[] = {{0, 64, 128, 0}, {64, 224, 96, 0}, {224, 256, 64, 0}};
static const FondoAnim z5_anims[] = {{0, 0, 0, 0, 0, 0}};
static const u16 z5_ciclo0[] = {0xA80, 0xEC4, 0xEEA};
static const u16 z5_ciclo1[] = {0xEC4, 0xEEA, 0xA80};
static const u16 z5_ciclo2[] = {0xEEA, 0xA80, 0xEC4};
static const u16 z5_ciclo3[] = {0xEC2, 0xEEC};
static const u16 z5_ciclo4[] = {0xEEC, 0xEC2};
static const FondoCiclo z5_ciclos[] = {{0, 6, 12, 3, z5_ciclo0}, {0, 7, 12, 3, z5_ciclo1}, {0, 8, 12, 3, z5_ciclo2}, {1, 8, 16, 2, z5_ciclo3}, {1, 9, 16, 2, z5_ciclo4}};
static const FondoOnda z5_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const u16 z6_pal_b[16] = {0x000, 0x220, 0x420, 0x642, 0x662, 0x222, 0x880, 0xCC2, 0xEEA, 0x220, 0x864, 0xCA8, 0x644, 0x200, 0x422, 0xEEE};
static const u16 z6_pal_a[16] = {0x000, 0x000, 0x220, 0x442, 0x664, 0x886, 0x422, 0xAA4, 0xEEA, 0xEEE, 0xCA6, 0x862, 0x644, 0x866, 0x402, 0xEEC};
static const u16 z6_agua_b[16] = {0x200, 0x420, 0x620, 0x840, 0x840, 0x420, 0xA60, 0xEA0, 0xEA4, 0x420, 0xA42, 0xE84, 0x842, 0x400, 0x620, 0xEA6};
static const u16 z6_agua_a[16] = {0x200, 0x200, 0x420, 0x640, 0x842, 0xA62, 0x620, 0xC82, 0xEA4, 0xEA6, 0xE82, 0xA40, 0x842, 0xA42, 0x600, 0xEA4};
static const FondoBanda z6_bandas[] = {{0, 64, 128, 0}, {64, 224, 96, 0}, {224, 256, 64, 0}};
static const FondoAnim z6_anims[] = {{1, 1, 2, 4, 3, 0}};
static const FondoCiclo z6_ciclos[] = {{0, 0, 0, 0, NULL}};
static const FondoOnda z6_ondas[] = {{3, 134, 224, 32, 2978, 5242}};

static const u16 z7_pal_b[16] = {0x000, 0x002, 0x004, 0x224, 0x226, 0x222, 0x02A, 0x06E, 0x4CE, 0x024, 0x246, 0x248, 0x04C, 0x000, 0x202, 0xAEE};
static const u16 z7_pal_a[16] = {0x000, 0x000, 0x002, 0x224, 0x226, 0x248, 0x46A, 0x006, 0x02C, 0x06E, 0x2CE, 0x8EE, 0x222, 0x444, 0x02A, 0xEEE};
static const FondoBanda z7_bandas[] = {{0, 64, 128, 0}, {64, 184, 96, 0}, {184, 256, 64, 26}};
static const FondoAnim z7_anims[] = {{1, 1, 6, 4, 4, 0}};
static const u16 z7_ciclo0[] = {0x06E, 0x08E, 0x04C};
static const u16 z7_ciclo1[] = {0x4CE, 0x6EE, 0x2AE};
static const FondoCiclo z7_ciclos[] = {{0, 7, 8, 3, z7_ciclo0}, {0, 8, 8, 3, z7_ciclo1}};
static const FondoOnda z7_ondas[] = {{3, 120, 200, 16, 7281, 16384}};

static const u16 z8_pal_b[16] = {0x000, 0x200, 0x402, 0x604, 0x826, 0x422, 0x808, 0xC2C, 0xE8E, 0x660, 0x8A2, 0xCE6, 0x224, 0x000, 0xE6A, 0xEEE};
static const u16 z8_pal_a[16] = {0x000, 0x000, 0x202, 0x424, 0x626, 0x848, 0x440, 0x682, 0xAC4, 0xEEC, 0x80A, 0xC4E, 0x222, 0x444, 0x666, 0xEEE};
static const FondoBanda z8_bandas[] = {{0, 112, 64, 0}, {112, 256, 102, 0}};
static const FondoAnim z8_anims[] = {{0, 0, 0, 0, 0, 0}};
static const u16 z8_ciclo0[] = {0xC2C, 0xE4E, 0xA0A, 0x606};
static const u16 z8_ciclo1[] = {0xE8E, 0xECE, 0xE6C, 0xA2A};
static const u16 z8_ciclo2[] = {0xAC4, 0xCE8, 0x882};
static const FondoCiclo z8_ciclos[] = {{0, 7, 9, 4, z8_ciclo0}, {0, 8, 9, 4, z8_ciclo1}, {1, 8, 11, 3, z8_ciclo2}};
static const FondoOnda z8_ondas[] = {{2, 0, 224, 96, 1638, 2621}};

static const u16 z9_pal_b[16] = {0x000, 0x200, 0x422, 0x644, 0x442, 0x664, 0x886, 0xAC0, 0xEE8, 0x440, 0x82A, 0xC6E, 0x222, 0x460, 0x846, 0xEEE};
static const u16 z9_pal_a[16] = {0x000, 0x000, 0x422, 0x644, 0x866, 0xAA8, 0xEEC, 0x680, 0xCE2, 0x828, 0xC6E, 0x222, 0x444, 0xCAA, 0xA86, 0xEEE};
static const FondoBanda z9_bandas[] = {{0, 24, 64, 512}, {24, 96, 64, 0}, {96, 120, 64, -384}, {120, 256, 128, 0}};
static const FondoAnim z9_anims[] = {{0, 0, 0, 0, 0, 0}};
static const u16 z9_ciclo0[] = {0x82A, 0xA4C, 0xC6E, 0xA4C};
static const u16 z9_ciclo1[] = {0xC6E, 0xEAE, 0xEEE, 0xEAE};
static const u16 z9_ciclo2[] = {0xCE2, 0x680};
static const FondoCiclo z9_ciclos[] = {{0, 10, 6, 4, z9_ciclo0}, {0, 11, 6, 4, z9_ciclo1}, {1, 8, 20, 2, z9_ciclo2}};
static const FondoOnda z9_ondas[] = {{0, 0, 0, 0, 0, 0}};

static const Fondo fondos[FONDOS_N] = {
    {"CENTRO COMERCIAL", z1_b_tiles, 246, z1_b_mapa, z1_a_tiles, 49, z1_a_mapa, z1_pal_b, z1_pal_a, z1_bandas, 4, z1_anims, 1, z1_anim, z1_ciclos, 1, z1_ondas, 0, 0, NULL, NULL, 0, 0},
    {"CIUDAD DESTRUIDA", z2_b_tiles, 478, z2_b_mapa, z2_a_tiles, 100, z2_a_mapa, z2_pal_b, z2_pal_a, z2_bandas, 6, z2_anims, 9, z2_anim, z2_ciclos, 0, z2_ondas, 0, 0, NULL, NULL, 0, 0},
    {"BASE MILITAR DESTRUIDA", z3_b_tiles, 460, z3_b_mapa, z3_a_tiles, 52, z3_a_mapa, z3_pal_b, z3_pal_a, z3_bandas, 6, z3_anims, 2, z3_anim, z3_ciclos, 0, z3_ondas, 0, 0, NULL, NULL, 150, 5},
    {"SELVA", z4_b_tiles, 474, z4_b_mapa, z4_a_tiles, 127, z4_a_mapa, z4_pal_b, z4_pal_a, z4_bandas, 5, z4_anims, 2, z4_anim, z4_ciclos, 1, z4_ondas, 0, 0, NULL, NULL, 0, 0},
    {"CUEVAS", z5_b_tiles, 239, z5_b_mapa, z5_a_tiles, 68, z5_a_mapa, z5_pal_b, z5_pal_a, z5_bandas, 3, z5_anims, 0, NULL, z5_ciclos, 5, z5_ondas, 0, 0, NULL, NULL, 0, 0},
    {"CUEVAS INUNDADAS", z6_b_tiles, 258, z6_b_mapa, z6_a_tiles, 37, z6_a_mapa, z6_pal_b, z6_pal_a, z6_bandas, 3, z6_anims, 1, z6_anim, z6_ciclos, 0, z6_ondas, 1, 134, z6_agua_b, z6_agua_a, 0, 0},
    {"CAVERNAS DE MAGMA", z7_b_tiles, 229, z7_b_mapa, z7_a_tiles, 63, z7_a_mapa, z7_pal_b, z7_pal_a, z7_bandas, 3, z7_anims, 1, z7_anim, z7_ciclos, 2, z7_ondas, 1, 0, NULL, NULL, 0, 0},
    {"NUCLEO ABISAL", z8_b_tiles, 479, z8_b_mapa, z8_a_tiles, 95, z8_a_mapa, z8_pal_b, z8_pal_a, z8_bandas, 2, z8_anims, 0, NULL, z8_ciclos, 3, z8_ondas, 1, 0, NULL, NULL, 0, 0},
    {"NAVE NODRIZA", z9_b_tiles, 117, z9_b_mapa, z9_a_tiles, 47, z9_a_mapa, z9_pal_b, z9_pal_a, z9_bandas, 4, z9_anims, 0, NULL, z9_ciclos, 3, z9_ondas, 0, 0, NULL, NULL, 0, 0},
};
