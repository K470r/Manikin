/* Generado por tools/largo/exportar.py: no editar a mano. Fichas gráficas de las salas largas (inc/largo.h). */
#pragma once
#include "largo.h"
#include "largo_res.h"
#include "largo_res9.h"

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

static const u16 l3_pal0[16] = {0x000, 0x000, 0x222, 0x224, 0x444, 0x446, 0x666, 0x668, 0x88A, 0xCCE, 0x246, 0x468, 0x26A, 0x48C, 0x22A, 0x8AC};
static const u16 l3_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoAnim l3_anims[] = {{0, 188, 8, 8, 6, 0}, {0, 196, 8, 8, 6, 2048}};
static const FondoBanda l3_bandas[] = {{0, 24, 10, 34}, {24, 40, 16, 20}, {40, 56, 40, 0}, {56, 96, 56, 0}, {96, 112, 76, 0}, {112, 152, 56, 0}, {152, 168, 104, 0}, {168, 172, 72, 0}, {172, 176, 86, 0}, {176, 180, 100, 0}, {180, 184, 114, 0}, {184, 188, 128, 0}, {188, 192, 142, 0}, {192, 256, 156, 0}};
static const Fondo l3_fondo = { .nombre = "BODEGA", .b_tiles = l3_fondo_t, .nb = 204, .b_mapa = l3_fondo_m, .pal_b = l3_pal1, .pal_a = l3_pal0, .bandas = l3_bandas, .n_bandas = 14, .anims = l3_anims, .n_anims = 2, .anim = l3_fondo_a };
static const u8 *const l3_kit[] = { l3_kit0, l3_kit1, l3_kit2, l3_kit3, l3_kit4 };
static const HitoLargo l3_hitos[] = {
    { 3, 7, 9, 6, 91, (const u32 *)l3_h0_t, (const u16 *)l3_h0_c },
    { 64, 4, 6, 6, 19, (const u32 *)l3_h1_t, (const u16 *)l3_h1_c },
};
static const HumoZona l3_humo_z[] = {{232, 1}, {820, 3}, {1090, 1}, {1601, 2}};
static const s16 l3_humo_b[][2] = {{288, 56}, {400, 56}, {512, 56}, {624, 56}, {736, 56}};
static const HumoSala l3_humo = { l3_humo_z, l3_humo_b, 5, 26, 78, 0 };

static const u16 l4_pal0[16] = {0x000, 0x000, 0x222, 0x224, 0x246, 0x446, 0x668, 0x468, 0x68A, 0xAAC, 0xCCE, 0x006, 0x228, 0x44A, 0x48C, 0x004};
static const u16 l4_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoAnim l4_anims[] = {{0, 187, 8, 8, 6, 0}, {0, 195, 8, 8, 6, 2048}};
static const FondoBanda l4_bandas[] = {{0, 24, 10, 34}, {24, 40, 16, 20}, {40, 56, 40, 0}, {56, 96, 56, 0}, {96, 112, 76, 0}, {112, 152, 56, 0}, {152, 168, 104, 0}, {168, 172, 72, 0}, {172, 176, 86, 0}, {176, 180, 100, 0}, {180, 184, 114, 0}, {184, 188, 128, 0}, {188, 192, 142, 0}, {192, 256, 156, 0}};
static const Fondo l4_fondo = { .nombre = "VENTAS", .b_tiles = l4_fondo_t, .nb = 203, .b_mapa = l4_fondo_m, .pal_b = l4_pal1, .pal_a = l4_pal0, .bandas = l4_bandas, .n_bandas = 14, .anims = l4_anims, .n_anims = 2, .anim = l4_fondo_a };
static const u8 *const l4_kit[] = { l4_kit0, l4_kit1, l4_kit2, l4_kit3, l4_kit4 };
static const HitoLargo l4_hitos[] = {
    { 5, 5, 5, 8, 102, (const u32 *)l4_h0_t, (const u16 *)l4_h0_c },
    { 55, 0, 9, 13, 186, (const u32 *)l4_h1_t, (const u16 *)l4_h1_c },
};
static const HumoZona l4_humo_z[] = {{240, 1}, {700, 2}, {1120, 3}, {1400, 2}, {1601, 1}};
static const s16 l4_humo_b[][2] = {{128, 50}, {256, 50}, {384, 50}, {640, 50}, {944, 64}};
static const HumoSala l4_humo = { l4_humo_z, l4_humo_b, 5, 26, 78, 0 };

static const u16 l5_pal0[16] = {0x000, 0x000, 0x222, 0x224, 0x444, 0x446, 0x468, 0x68A, 0xAAC, 0xCCE, 0x006, 0x228, 0x08C, 0x06A, 0xA4A, 0xE6E};
static const u16 l5_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoAnim l5_anims[] = {{0, 155, 8, 8, 6, 0}, {0, 163, 8, 8, 6, 2048}};
static const FondoBanda l5_bandas[] = {{0, 48, 56, 0}, {48, 64, 76, 0}, {64, 112, 56, 0}, {112, 128, 76, 0}, {128, 176, 56, 0}, {176, 192, 76, 0}, {192, 240, 56, 0}, {240, 256, 76, 0}};
static const Fondo l5_fondo = { .nombre = "ATRIO", .b_tiles = l5_fondo_t, .nb = 171, .b_mapa = l5_fondo_m, .pal_b = l5_pal1, .pal_a = l5_pal0, .bandas = l5_bandas, .n_bandas = 8, .anims = l5_anims, .n_anims = 2, .anim = l5_fondo_a };
static const u8 *const l5_kit[] = { l5_kit0, l5_kit1, l5_kit2, l5_kit3, l5_kit4, l5_kit5 };
static const HitoLargo l5_hitos[] = {
};
static const HumoZona l5_humo_z[] = {{300, 3}, {640, 1}, {900, 2}, {1121, 3}};
static const s16 l5_humo_b[][2] = {{320, 100}, {240, 100}, {400, 100}};
static const HumoSala l5_humo = { l5_humo_z, l5_humo_b, 3, 26, 78, 1 };

static const u16 l6_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCCC, 0x642, 0x864, 0xA86, 0x226, 0x246, 0x468, 0x68A, 0x02A};
static const u16 l6_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoAnim l6_anims[] = {{0, -12, 6, 4, 4, 0}, {0, -6, 6, 4, 4, 768}, {0, 178, 8, 8, 6, 1536}, {0, 186, 8, 8, 6, 3584}};
static const FondoBanda l6_bandas[] = {{0, 24, 10, 34}, {24, 40, 16, 20}, {40, 56, 40, 0}, {56, 96, 56, 0}, {96, 112, 76, 0}, {112, 152, 56, 0}, {152, 168, 104, 0}, {168, 172, 72, 0}, {172, 176, 86, 0}, {176, 180, 100, 0}, {180, 184, 114, 0}, {184, 188, 128, 0}, {188, 192, 142, 0}, {192, 256, 156, 0}};
static const Fondo l6_fondo = { .nombre = "ELECTRONICA", .b_tiles = l6_fondo_t, .nb = 194, .b_mapa = l6_fondo_m, .pal_b = l6_pal1, .pal_a = l6_pal0, .bandas = l6_bandas, .n_bandas = 14, .anims = l6_anims, .n_anims = 4, .anim = l6_fondo_a };
static const u8 *const l6_kit[] = { l6_kit0, l6_kit1, l6_kit2, l6_kit3, l6_kit4, l6_kit5 };
static const HitoLargo l6_hitos[] = {
};
static const HumoZona l6_humo_z[] = {{200, 1}, {520, 2}, {800, 1}, {961, 2}};
static const s16 l6_humo_b[][2] = {{464, 50}, {648, 50}, {320, 50}};
static const HumoSala l6_humo = { l6_humo_z, l6_humo_b, 3, 26, 78, 0 };

static const u16 l7_pal0[16] = {0x000, 0x000, 0x222, 0x224, 0x444, 0x666, 0x888, 0x688, 0x8AA, 0xACE, 0x242, 0x462, 0x684, 0x028, 0x04C, 0x28C};
static const u16 l7_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoBanda l7_bandas[] = {{0, 88, 10, 26}, {88, 128, 24, 0}, {128, 184, 52, 0}, {184, 256, 92, 0}};
static const Fondo l7_fondo = { .nombre = "PATIO", .b_tiles = l7_fondo_t, .nb = 156, .b_mapa = l7_fondo_m, .pal_b = l7_pal1, .pal_a = l7_pal0, .bandas = l7_bandas, .n_bandas = 4 };
static const u8 *const l7_kit[] = { l7_kit0, l7_kit1, l7_kit2, l7_kit3, l7_kit4, l7_kit5 };
static const HitoLargo l7_hitos[] = {
};
static const HumoZona l7_humo_z[] = {{224, 2}, {449, 3}};
static const s16 l7_humo_b[][2] = {{400, 60}, {480, 60}, {560, 60}, {400, 270}, {480, 270}, {560, 270}};
static const HumoSala l7_humo = { l7_humo_z, l7_humo_b, 6, 26, 78, 1 };

static const u16 l8_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0x246, 0x468, 0x68A, 0x8AC, 0x006, 0x028, 0x04A, 0x26C, 0x08E};
static const u16 l8_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x866, 0xA88, 0xCAA, 0xEEE, 0x442, 0xAA4, 0xEC4, 0x884, 0xA8C, 0x484};
static const FondoAnim l8_anims[] = {{0, 160, 4, 8, 6, 0}};
static const FondoBanda l8_bandas[] = {{0, 80, 28, 0}, {80, 136, 60, 0}, {136, 256, 104, 0}};
static const Fondo l8_fondo = { .nombre = "FERRETERIA", .b_tiles = l8_fondo_t, .nb = 164, .b_mapa = l8_fondo_m, .pal_b = l8_pal1, .pal_a = l8_pal0, .bandas = l8_bandas, .n_bandas = 3, .anims = l8_anims, .n_anims = 1, .anim = l8_fondo_a };
static const u8 *const l8_kit[] = { l8_kit0, l8_kit1, l8_kit2, l8_kit3, l8_kit4, l8_kit5 };
static const HitoLargo l8_hitos[] = {
};
static const HumoZona l8_humo_z[] = {{336, 1}, {864, 3}, {1328, 1}, {1601, 2}};
static const s16 l8_humo_b[][2] = {{352, 46}, {480, 46}, {608, 46}, {736, 46}};
static const HumoSala l8_humo = { l8_humo_z, l8_humo_b, 4, 26, 70, 0 };

static const u16 l9_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0x224, 0x226, 0x448, 0x006, 0x00A, 0x02C, 0x246, 0x468, 0x08E};
static const u16 l9_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x424, 0x624, 0x644, 0x646, 0x846, 0x866, 0xA88, 0xCAA, 0xEEE, 0x004, 0x008, 0x02C};
static const FondoAnim l9_anims[] = {{0, 182, 4, 8, 6, 0}};
static const FondoBanda l9_bandas[] = {{0, 256, 0, 0}};
static const Fondo l9_fondo = { .nombre = "ESCALERA", .b_tiles = l9_fondo_t, .nb = 186, .b_mapa = l9_fondo_m, .pal_b = l9_pal1, .pal_a = l9_pal0, .bandas = l9_bandas, .n_bandas = 1, .anims = l9_anims, .n_anims = 1, .anim = l9_fondo_a };
static const u8 *const l9_kit[] = { l9_kit0, l9_kit1, l9_kit2, l9_kit3, l9_kit4, l9_kit5 };
static const HitoLargo l9_hitos[] = {
};
static const HumoZona l9_humo_z[] = {{500, 3}, {900, 1}, {1345, 2}};
static const s16 l9_humo_b[][2] = {{160, 996}, {160, 772}, {160, 548}, {160, 324}, {160, 100}};
static const HumoSala l9_humo = { l9_humo_z, l9_humo_b, 5, 26, 78, 1 };

static const u16 l10_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0x224, 0x246, 0x468, 0x68A, 0x8AE, 0x228, 0x22A, 0x08E, 0xA6A};
static const u16 l10_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x424, 0x624, 0x644, 0x646, 0x846, 0x866, 0xA88, 0xECC, 0xAA4, 0x8A4, 0x24A, 0x08E};
static const FondoBanda l10_bandas[] = {{0, 56, 10, 26}, {56, 88, 28, 0}, {88, 152, 60, 0}, {152, 256, 104, 0}};
static const Fondo l10_fondo = { .nombre = "PASILLO", .b_tiles = l10_fondo_t, .nb = 187, .b_mapa = l10_fondo_m, .pal_b = l10_pal1, .pal_a = l10_pal0, .bandas = l10_bandas, .n_bandas = 4 };
static const u8 *const l10_kit[] = { l10_kit0, l10_kit1, l10_kit2, l10_kit3, l10_kit4, l10_kit5 };
static const HitoLargo l10_hitos[] = {
};
static const HumoZona l10_humo_z[] = {{560, 1}, {1280, 2}, {1760, 3}, {2561, 1}};
static const s16 l10_humo_b[][2] = {{450, 46}, {1170, 46}, {1410, 46}, {2130, 46}};
static const HumoSala l10_humo = { l10_humo_z, l10_humo_b, 4, 26, 70, 0 };

static const u16 l11_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCCE, 0x246, 0x46A, 0x8AE, 0x006, 0x22A, 0x0AC, 0xA42, 0x482};
static const u16 l11_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x624, 0x644, 0x846, 0x866, 0xA88, 0x200, 0x642, 0xA64, 0x462, 0x448, 0x24A, 0x48A};
static const FondoBanda l11_bandas[] = {{0, 80, 10, 26}, {80, 112, 24, 0}, {112, 200, 52, 0}, {200, 256, 96, 0}};
static const Fondo l11_fondo = { .nombre = "JUGUETES", .b_tiles = l11_fondo_t, .nb = 181, .b_mapa = l11_fondo_m, .pal_b = l11_pal1, .pal_a = l11_pal0, .bandas = l11_bandas, .n_bandas = 4 };
static const u8 *const l11_kit[] = { l11_kit0, l11_kit1, l11_kit2, l11_kit3, l11_kit4, l11_kit5 };
static const HitoLargo l11_hitos[] = {
};
static const HumoZona l11_humo_z[] = {{448, 1}, {800, 2}, {1152, 3}, {1601, 1}};
static const s16 l11_humo_b[][2] = {{520, 70}, {700, 60}, {900, 70}, {1060, 60}, {620, 280}, {1040, 280}};
static const HumoSala l11_humo = { l11_humo_z, l11_humo_b, 6, 26, 78, 1 };

static const u16 l12_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCEE, 0x024, 0x268, 0x48C, 0x006, 0x00A, 0x22E, 0x246, 0xEC6};
static const u16 l12_pal1[16] = {0x000, 0x000, 0x200, 0x422, 0x644, 0x864, 0xA86, 0xCA8, 0x002, 0x004, 0x006, 0x008, 0x00A, 0x00C, 0x22E, 0x88E};
static const FondoAnim l12_anims[] = {{0, 214, 8, 8, 6, 0}};
static const FondoBanda l12_bandas[] = {{0, 256, 0, 0}};
static const Fondo l12_fondo = { .nombre = "ANTESALA", .b_tiles = l12_fondo_t, .nb = 222, .b_mapa = l12_fondo_m, .pal_b = l12_pal1, .pal_a = l12_pal0, .bandas = l12_bandas, .n_bandas = 1, .anims = l12_anims, .n_anims = 1, .anim = l12_fondo_a };
static const u8 *const l12_kit[] = { l12_kit0, l12_kit1, l12_kit2, l12_kit3, l12_kit4, l12_kit5 };
static const HitoLargo l12_hitos[] = {
};
static const HumoZona l12_humo_z[] = {{321, 1}};
static const s16 l12_humo_b[][2] = {{24, 60}};
static const HumoSala l12_humo = { l12_humo_z, l12_humo_b, 1, 26, 60, 0 };

static const u16 l13_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCCC, 0x024, 0x246, 0x468, 0x68A, 0x068, 0x08C, 0x008, 0x24E};
static const u16 l13_pal1[16] = {0x000, 0x000, 0x200, 0x422, 0x442, 0x644, 0x864, 0xA86, 0xCA8, 0xECC, 0x024, 0x246, 0x268, 0x28A, 0x4AE, 0x00C};
static const FondoAnim l13_anims[] = {{0, 197, 6, 12, 6, 0}, {0, 203, 6, 12, 6, 2304}};
static const FondoBanda l13_bandas[] = {{0, 56, 16, 22}, {56, 104, 40, 0}, {104, 152, 88, 0}, {152, 160, 104, 0}, {160, 168, 120, 0}, {168, 176, 136, 0}, {176, 256, 156, 0}};
static const Fondo l13_fondo = { .nombre = "RAMPA", .b_tiles = l13_fondo_t, .nb = 209, .b_mapa = l13_fondo_m, .pal_b = l13_pal1, .pal_a = l13_pal0, .bandas = l13_bandas, .n_bandas = 7, .anims = l13_anims, .n_anims = 2, .anim = l13_fondo_a };
static const u8 *const l13_kit[] = { l13_kit0, l13_kit1, l13_kit2, l13_kit3, l13_kit4, l13_kit5, l13_kit6 };
static const HitoLargo l13_hitos[] = {
};
static const HumoZona l13_humo_z[] = {{200, 1}, {430, 2}, {641, 3}};
static const s16 l13_humo_b[][2] = {{104, 40}, {30, 70}, {600, 100}};
static const HumoSala l13_humo = { l13_humo_z, l13_humo_b, 3, 26, 70, 0 };

static const u16 l14_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCCC, 0x024, 0x246, 0x468, 0x68A, 0x068, 0x08C, 0x008, 0x24E};
static const u16 l14_pal1[16] = {0x000, 0x000, 0x200, 0x422, 0x442, 0x644, 0x864, 0xA86, 0xCA8, 0xECC, 0x024, 0x246, 0x268, 0x28A, 0x4AE, 0x00C};
static const FondoAnim l14_anims[] = {{0, -12, 6, 8, 4, 0}, {0, -6, 6, 8, 4, 1536}, {0, 153, 6, 12, 6, 3072}, {0, 159, 6, 12, 6, 5376}};
static const FondoBanda l14_bandas[] = {{0, 56, 16, 22}, {56, 104, 40, 0}, {104, 152, 88, 0}, {152, 160, 104, 0}, {160, 168, 120, 0}, {168, 176, 136, 0}, {176, 256, 156, 0}};
static const Fondo l14_fondo = { .nombre = "ESTACIONA", .b_tiles = l14_fondo_t, .nb = 165, .b_mapa = l14_fondo_m, .pal_b = l14_pal1, .pal_a = l14_pal0, .bandas = l14_bandas, .n_bandas = 7, .anims = l14_anims, .n_anims = 4, .anim = l14_fondo_a };
static const u8 *const l14_kit[] = { l14_kit0, l14_kit1, l14_kit2, l14_kit3, l14_kit4, l14_kit5 };
static const HitoLargo l14_hitos[] = {
};
static const HumoZona l14_humo_z[] = {{700, 1}, {1700, 2}, {2100, 3}, {2561, 1}};
static const s16 l14_humo_b[][2] = {{1888, 40}, {900, 40}, {1300, 60}};
static const HumoSala l14_humo = { l14_humo_z, l14_humo_b, 3, 26, 70, 0 };

static const s16 l14_claros[][2] = {{0, 248}, {1072, 1536}, {2312, 2560}};
static const u16 l15_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xCCC, 0x024, 0x246, 0x468, 0x68A, 0x068, 0x08C, 0x008, 0x24E};
static const u16 l15_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x424, 0x624, 0x644, 0x646, 0x846, 0x866, 0xA88, 0xECC, 0x026, 0x24A, 0x08E, 0x4CE};
static const FondoAnim l15_anims[] = {{0, 171, 6, 8, 6, 0}, {0, 177, 6, 8, 6, 1536}};
static const FondoBanda l15_bandas[] = {{0, 32, 10, 26}, {32, 48, 28, 0}, {48, 104, 60, 0}, {104, 256, 104, 0}};
static const Fondo l15_fondo = { .nombre = "SALIDA", .b_tiles = l15_fondo_t, .nb = 183, .b_mapa = l15_fondo_m, .pal_b = l15_pal1, .pal_a = l15_pal0, .bandas = l15_bandas, .n_bandas = 4, .anims = l15_anims, .n_anims = 2, .anim = l15_fondo_a };
static const u8 *const l15_kit[] = { l15_kit0, l15_kit1, l15_kit2, l15_kit3, l15_kit4, l15_kit5, l15_kit6 };
static const HitoLargo l15_hitos[] = {
};
static const HumoZona l15_humo_z[] = {{420, 1}, {620, 2}, {961, 3}};
static const s16 l15_humo_b[][2] = {{560, 40}, {820, 60}, {720, 30}};
static const HumoSala l15_humo = { l15_humo_z, l15_humo_b, 3, 26, 70, 0 };

static const u16 l16_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xEEC, 0x246, 0x48A, 0x040, 0x282, 0x6C4, 0x00E, 0x08E, 0xEC6};
static const u16 l16_pal1[16] = {0x000, 0x000, 0x222, 0x422, 0x424, 0x624, 0x644, 0x646, 0x846, 0x866, 0xA88, 0xECC, 0x026, 0x24A, 0x08E, 0x4CE};
static const FondoAnim l16_anims[] = {{0, -58, 40, 8, 4, 0}, {0, -18, 6, 4, 4, 10240}, {0, -12, 6, 4, 4, 11008}, {0, -6, 6, 4, 4, 11776}, {0, 83, 6, 8, 6, 12544}};
static const FondoBanda l16_bandas[] = {{0, 64, 0, 30}, {64, 80, 0, 18}, {80, 256, 0, 0}};
static const Fondo l16_fondo = { .nombre = "OFICINA", .b_tiles = l16_fondo_t, .nb = 89, .b_mapa = l16_fondo_m, .pal_b = l16_pal1, .pal_a = l16_pal0, .bandas = l16_bandas, .n_bandas = 3, .anims = l16_anims, .n_anims = 5, .anim = l16_fondo_a };
static const u8 *const l16_kit[] = { l16_kit0, l16_kit1, l16_kit2, l16_kit3, l16_kit4, l16_kit5, l16_kit6 };
static const HitoLargo l16_hitos[] = {
};
static const HumoZona l16_humo_z[] = {{321, 1}};
static const s16 l16_humo_b[][2] = {{120, 44}};
static const HumoSala l16_humo = { l16_humo_z, l16_humo_b, 1, 26, 52, 0 };

static const u16 l17_pal0[16] = {0x000, 0x000, 0x222, 0x444, 0x666, 0x888, 0xAAA, 0xACC, 0x004, 0x006, 0x228, 0x246, 0x468, 0x68A, 0x4AE, 0x00A};
static const u16 l17_pal1[16] = {0x000, 0x000, 0x002, 0x004, 0x204, 0x206, 0x226, 0x228, 0x224, 0x246, 0x468, 0x68A, 0x48C, 0x6AE, 0x222, 0x444};
static const FondoAnim l17_anims[] = {{0, -96, 64, 12, 14, 0}, {0, -32, 16, 4, 4, 24576}, {0, -16, 16, 4, 4, 26624}, {0, 106, 6, 8, 10, 28672}};
static const FondoBanda l17_bandas[] = {{0, 48, 56, 0}, {48, 144, 84, 0}, {144, 168, 112, 0}, {168, 196, 140, 0}, {196, 256, 176, 0}};
static const Fondo l17_fondo = { .nombre = "CINE", .b_tiles = l17_fondo_t, .nb = 112, .b_mapa = l17_fondo_m, .pal_b = l17_pal1, .pal_a = l17_pal0, .bandas = l17_bandas, .n_bandas = 5, .anims = l17_anims, .n_anims = 4, .anim = l17_fondo_a };
static const u8 *const l17_kit[] = { l17_kit0, l17_kit1, l17_kit2, l17_kit3, l17_kit4, l17_kit5, l17_kit6 };
static const HitoLargo l17_hitos[] = {
};
static const HumoZona l17_humo_z[] = {{304, 1}, {961, 2}};
static const s16 l17_humo_b[][2] = {{400, 60}, {520, 70}, {760, 90}, {240, 262}};
static const HumoSala l17_humo = { l17_humo_z, l17_humo_b, 4, 26, 78, 1 };

static const u16 l18_pal0[16] = {0x000, 0x000, 0x222, 0x422, 0x444, 0x664, 0x886, 0xAA8, 0xCCA, 0xEEC, 0x48A, 0x08E, 0x02E, 0xA62, 0xEC6, 0x006};
static const u16 l18_pal1[16] = {0x000, 0x000, 0x220, 0x420, 0x442, 0x642, 0x662, 0x862, 0x864, 0xA84, 0xCA6, 0xEC8, 0x224, 0x246, 0x468, 0x28E};
static const FondoAnim l18_anims[] = {{0, -64, 64, 4, 4, 0}, {0, 149, 36, 4, 6, 8192}};
static const FondoBanda l18_bandas[] = {{0, 40, 144, 0}, {40, 64, 96, 0}, {64, 128, 56, 0}, {128, 160, 96, 0}, {160, 256, 144, 0}};
static const Fondo l18_fondo = { .nombre = "DUCTO_CINE", .b_tiles = l18_fondo_t, .nb = 185, .b_mapa = l18_fondo_m, .pal_b = l18_pal1, .pal_a = l18_pal0, .bandas = l18_bandas, .n_bandas = 5, .anims = l18_anims, .n_anims = 2, .anim = l18_fondo_a };
static const u8 *const l18_kit[] = { l18_kit0, l18_kit1, l18_kit2, l18_kit3, l18_kit4, l18_kit5, l18_kit6 };
static const HitoLargo l18_hitos[] = {
};
static const HumoZona l18_humo_z[] = {{192, 1}, {560, 2}, {961, 1}};
static const s16 l18_humo_b[][2] = {{256, 104}, {488, 72}, {744, 72}};
static const HumoSala l18_humo = { l18_humo_z, l18_humo_b, 3, 26, 70, 0 };

static const SalaLarga salas_largas[18] = {
    { 8, l1_kit, 600, (const u16 *)l1_blq, l1_mapa, l1_col, 160, 28, l1_hitos, 2, &l1_fondo, NULL, 0, NULL, 0 },
    { 8, l2_kit, 523, (const u16 *)l2_blq, l2_mapa, l2_col, 60, 14, l2_hitos, 1, &l2_fondo, NULL, 0, NULL, 0 },
    { 8, l3_kit, 573, (const u16 *)l3_blq, l3_mapa, l3_col, 100, 14, l3_hitos, 2, &l3_fondo, &l3_humo, 0, NULL, 0 },
    { 8, l4_kit, 634, (const u16 *)l4_blq, l4_mapa, l4_col, 100, 14, l4_hitos, 2, &l4_fondo, &l4_humo, 0, NULL, 0 },
    { 8, l5_kit, 717, (const u16 *)l5_blq, l5_mapa, l5_col, 40, 70, l5_hitos, 0, &l5_fondo, &l5_humo, 128, NULL, 0 },
    { 8, l6_kit, 751, (const u16 *)l6_blq, l6_mapa, l6_col, 60, 14, l6_hitos, 0, &l6_fondo, &l6_humo, 0, NULL, 0 },
    { 8, l7_kit, 664, (const u16 *)l7_blq, l7_mapa, l7_col, 60, 28, l7_hitos, 0, &l7_fondo, &l7_humo, 36, NULL, 0 },
    { 8, l8_kit, 697, (const u16 *)l8_blq, l8_mapa, l8_col, 100, 14, l8_hitos, 0, &l8_fondo, &l8_humo, 0, NULL, 0 },
    { 8, l9_kit, 675, (const u16 *)l9_blq, l9_mapa, l9_col, 20, 84, l9_hitos, 0, &l9_fondo, &l9_humo, 128, NULL, 0 },
    { 8, l10_kit, 736, (const u16 *)l10_blq, l10_mapa, l10_col, 160, 14, l10_hitos, 0, &l10_fondo, &l10_humo, 0, NULL, 0 },
    { 9, l11_kit, 758, (const u16 *)l11_blq, l11_mapa, l11_col, 100, 28, l11_hitos, 0, &l11_fondo, &l11_humo, 36, NULL, 0 },
    { 9, l12_kit, 689, (const u16 *)l12_blq, l12_mapa, l12_col, 20, 14, l12_hitos, 0, &l12_fondo, &l12_humo, 0, NULL, 0 },
    { 9, l13_kit, 788, (const u16 *)l13_blq, l13_mapa, l13_col, 40, 14, l13_hitos, 0, &l13_fondo, &l13_humo, 0, NULL, 0 },
    { 9, l14_kit, 745, (const u16 *)l14_blq, l14_mapa, l14_col, 160, 14, l14_hitos, 0, &l14_fondo, &l14_humo, 0, l14_claros, 3 },
    { 9, l15_kit, 792, (const u16 *)l15_blq, l15_mapa, l15_col, 60, 14, l15_hitos, 0, &l15_fondo, &l15_humo, 0, NULL, 0 },
    { 9, l16_kit, 807, (const u16 *)l16_blq, l16_mapa, l16_col, 20, 14, l16_hitos, 0, &l16_fondo, &l16_humo, 0, NULL, 0 },
    { 9, l17_kit, 891, (const u16 *)l17_blq, l17_mapa, l17_col, 60, 28, l17_hitos, 0, &l17_fondo, &l17_humo, 36, NULL, 0 },
    { 9, l18_kit, 814, (const u16 *)l18_blq, l18_mapa, l18_col, 60, 14, l18_hitos, 0, &l18_fondo, &l18_humo, 0, NULL, 0 },
};

#define LARGO_LUGARES \
    [SALA_L1] = { { "INICIO", 56, 400 }, { "VAGON", 640, 400 }, { "TURBINA", 1840, 400 }, { "PUERTA", 2480, 400 } }, \
    [SALA_L2] = { { "INICIO", 60, 192 }, { "CALDERA", 480, 192 }, { "CENTRO", 640, 192 }, { "FINAL", 900, 192 } }, \
    [SALA_L3] = { { "INICIO", 84, 200 }, { "TRASTIENDA", 430, 200 }, { "VITRINA", 1010, 200 }, { "SALIDA", 1500, 200 } }, \
    [SALA_L4] = { { "INICIO", 100, 200 }, { "PROBADORES", 500, 200 }, { "TECHO ROTO", 900, 200 }, { "SALIDA", 1500, 200 } }, \
    [SALA_L5] = { { "PLANTA BAJA", 60, 1096 }, { "PISO 1", 60, 872 }, { "PISO 2", 60, 648 }, { "ARRIBA", 60, 200 } }, \
    [SALA_L6] = { { "ENTRADA", 900, 200 }, { "ALTILLO", 648, 112 }, { "HUECO", 384, 200 }, { "TELEVISORES", 200, 200 } }, \
    [SALA_L7] = { { "ARRIBA", 60, 200 }, { "ABAJO", 60, 424 }, { "FUENTE", 400, 424 }, { "SEGURIDAD", 880, 424 } }, \
    [SALA_L8] = { { "ENTRADA", 60, 200 }, { "SIERRA", 880, 200 }, { "BANCO", 1160, 200 }, { "SALIDA", 1450, 200 } }, \
    [SALA_L9] = { { "FERRETERIA", 40, 872 }, { "PLANTA BAJA", 40, 1320 }, { "PISO 4", 40, 424 }, { "AZOTEA", 40, 200 } }, \
    [SALA_L10] = { { "ESCALERA", 2500, 200 }, { "VIDRIO ROTO", 1500, 200 }, { "CABLE", 1290, 200 }, { "ATRIO", 60, 200 } }, \
    [SALA_L11] = { { "ENTRADA", 1540, 424 }, { "CASTILLO", 800, 280 }, { "DEPORTES", 120, 200 }, { "PERSIANA", 100, 424 } }, \
    [SALA_L12] = { { "PERSIANA", 270, 200 }, { "PEDESTAL", 190, 200 }, { "VIDRIO", 110, 200 }, { "PUERTA ROJA", 50, 200 } }, \
    [SALA_L13] = { { "COMPUERTA", 104, 136 }, { "CARRO", 250, 156 }, { "BARRERA", 460, 200 }, { "PERSIANA", 590, 200 } }, \
    [SALA_L14] = { { "RAMPA", 60, 200 }, { "TAXI", 1330, 200 }, { "PASARELA", 1670, 112 }, { "SALIDA", 2500, 200 } }, \
    [SALA_L15] = { { "PARQUEO", 60, 200 }, { "RAMPA", 450, 168 }, { "CALLE", 640, 136 } }, \
    [SALA_L16] = { { "PUERTA", 36, 200 }, { "PEDESTAL", 68, 200 }, { "TERMINAL", 208, 200 }, { "PUERTA BLINDADA", 284, 200 } }, \
    [SALA_L17] = { { "CABINA", 60, 200 }, { "VESTIBULO", 60, 424 }, { "GRADAS", 480, 320 }, { "PANTALLA", 640, 424 }, { "DUCTO", 900, 424 } }, \
    [SALA_L18] = { { "PERSIANA", 60, 200 }, { "POZO", 370, 200 }, { "CAJA", 490, 136 }, { "REJILLA", 860, 200 } },
static const char *const largo_nombres[] = { "ESTACION", "BOMBAS", "BODEGA", "VENTAS", "ATRIO", "ELECTRONICA", "PATIO", "FERRETERIA", "ESCALERA", "PASILLO", "JUGUETES", "ANTESALA", "RAMPA", "ESTACIONA", "SALIDA", "OFICINA", "CINE", "DUCTO_CINE" };
