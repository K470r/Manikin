/* Generado por tools/jefes/centro_rom.py: no editar a mano. */
#pragma once
#include <genesis.h>

static const u16 pal_jf_a0[16] = {0x000, 0x222, 0x244, 0x444, 0x466, 0x666, 0x468, 0x688, 0x888, 0x68A, 0x8AA, 0xAAA, 0x8AC, 0xACC, 0xCCC, 0x246};
static const u16 pal_jf_cuerpo[16] = {0x000, 0x000, 0x222, 0x444, 0x888, 0xAAA, 0xCCC, 0x22E, 0x248, 0xEC8, 0x002, 0xEEE, 0x88E, 0x666, 0x226, 0x448};
static const u16 pal_jf_a3[16] = {0x000, 0x000, 0x422, 0x866, 0x444, 0xEEE, 0x644, 0x22C, 0x664, 0x4EE, 0x666, 0x4C6, 0x886, 0x888, 0xAAA, 0xCCC};
#define JF_ATRIO_N 478
#define JF_CUERPO_N 330
#define JF_DANOS_N 37
#define JF_CUELLO_N 35
#define JF_PECHO_N 18
#define JF_PASO 4
static const s8 jf_izq_dx[37] = {-34, -38, -42, -46, -50, -53, -56, -59, -62, -64, -66, -68, -70, -72, -73, -75, -75, -76, -76, -76, -75, -74, -73, -71, -69, -68, -65, -63, -60, -57, -54, -50, -47, -43, -40, -36, -75};
static const s8 jf_izq_dy[37] = {-72, -70, -69, -66, -64, -61, -58, -55, -52, -49, -45, -42, -38, -34, -30, -26, -23, -21, -18, -16, -14, -13, -11, -10, -10, -9, -8, -8, -7, -6, -6, -6, -6, -6, -6, -6, -14};
#define JF_IZQ_MIN (-120)
#define JF_IZQ_MAX 20
#define JF_IZQ_CAIDO 36
#define JF_IZQ_CAIDO_W 81
#define JF_IZQ_CAIDO_H 39
static const s8 jf_der_dx[46] = {-71, -73, -76, -78, -80, -82, -84, -85, -86, -86, -86, -86, -85, -84, -82, -81, -78, -76, -74, -71, -68, -65, -61, -57, -53, -49, -44, -41, -37, -33, -28, -24, -20, -16, -12, -11, -10, -10, -10, -10, -10, -10, -11, -11, -11, -86};
static const s8 jf_der_dy[46] = {-59, -55, -51, -47, -43, -39, -35, -30, -26, -22, -18, -14, -11, -11, -10, -10, -10, -10, -10, -11, -11, -11, -11, -11, -11, -10, -10, -10, -10, -10, -10, -10, -10, -11, -11, -11, -11, -11, -11, -12, -12, -12, -13, -13, -13, -14};
#define JF_DER_MIN (-132)
#define JF_DER_MAX 44
#define JF_DER_CAIDO 45
#define JF_DER_CAIDO_W 97
#define JF_DER_CAIDO_H 41
static const s8 jf_der_mx[45] = {-58, -61, -65, -68, -70, -72, -74, -76, -77, -78, -78, -78, -78, -77, -76, -74, -72, -70, -68, -65, -61, -58, -54, -50, -46, -41, -37, -32, -27, -21, -16, -11, -5, 0, 5, 11, 16, 21, 27, 32, 37, 41, 46, 50, 54};
static const s8 jf_der_my[45] = {-52, -48, -44, -39, -34, -29, -24, -19, -14, -8, -3, 3, 8, 14, 19, 24, 29, 34, 39, 44, 48, 52, 56, 60, 63, 66, 69, 71, 73, 75, 76, 77, 78, 78, 78, 77, 76, 75, 73, 71, 69, 66, 63, 60, 56};
#define JF_CABEZA_X 152
#define JF_CABEZA_Y 24
#define JF_CABEZA_ALTO 42
