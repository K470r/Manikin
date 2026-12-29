/* Motor de fondos (solo Genesis): plano B por bandas con paralaje y deriva, tiles animados por DMA, ciclos de
 * color, ondas por línea y la línea del agua (cambio de paletas con la interrupción por línea).
 * Los datos de cada zona salen de tools/fondos/fondos.py (inc/fondos_gen.h y res/fondos.res). */
#pragma once
#include <genesis.h>

typedef struct { u16 y0, y1; u16 factor; s16 deriva; } FondoBanda;   /* filas del plano B; 1/256 */
/* base negativa: tiles del kit de una sala larga, que van justo antes de los del fondo */
typedef struct { u8 plano; s16 base; u16 n_tiles; u8 n_cuadros, cada; u16 off; } FondoAnim;   /* plano 0 = B */
typedef struct { u8 plano; u8 idx, cada, n; const u16 *cols; } FondoCiclo;
typedef struct { u8 planos; u16 y0, y1; s16 amp16; u16 frec, vel; } FondoOnda;   /* planos: 1 = A, 2 = B */

typedef struct {
    const char *nombre;
    const u8 *b_tiles; u16 nb; const u8 *b_mapa;
    const u8 *a_tiles; u16 na; const u8 *a_mapa;
    const u16 *pal_b, *pal_a;
    const FondoBanda *bandas; u16 n_bandas;
    const FondoAnim *anims; u16 n_anims; const u8 *anim;
    const FondoCiclo *ciclos; u16 n_ciclos;
    const FondoOnda *ondas; u16 n_ondas;
    u16 agua_y; const u16 *agua_b, *agua_a;
    u16 rel_cada; u16 rel_dur;   /* relámpago: cada cuántos cuadros y cuánto dura (se aclaran PAL0 y PAL1) */
    s16 b_y0;                    /* fila del plano B que queda arriba de la pantalla (scroll vertical base) */
} Fondo;

/* Zonas de los fondos de ejemplo (1..9 como en docs/DISENO.md) */
const Fondo *fondo_zona(u16 zona);
/* Zonas realistas (vitrinas, 1..9): las dos paletas, PAL0 (pal_a) y PAL1 (pal_b), son de los dos planos. */
const Fondo *fondo_real(u16 zona);

/* Carga el plano B de un fondo en VRAM a partir del tile idx y su paleta en PAL1. Devuelve los tiles usados. */
u16 fondo_cargar(const Fondo *f, u16 idx);
/* Búfer de 4 KB que solo se usa al cargar un fondo: sirve para descomprimir mientras se carga una sala. */
u16 *fondo_buf(void);
/* Fondo de una sola banda (la ciudad de la sala de prueba): el plano B ya está dibujado; factor en 1/256. */
void fondo_simple(u16 factor);

/* Agua de la sala: y de la superficie en px de la sala (o -1), paletas teñidas de la sala (PAL0) y del fondo
 * (PAL1), y las paletas normales para reponerlas en cada borrado vertical. */
void fondo_agua(s16 y, const u16 *sala_agua, const u16 *fondo_agua, const u16 *sala, const u16 *fondo);

/* Salas altas: el plano B sube a esta velocidad (1/256 de la cámara) y se repite cada 256 px. Se llama después de
 * fondo_cargar, que lo deja en 0: el alto que le sobra al plano se reparte a lo alto de la sala. */
void fondo_vertical(u16 factor);

/* Cada cuadro, después de MAP_scrollTo: tablas de scroll por línea de los dos planos, tiles animados, ciclos de
 * color y la interrupción de la línea del agua. sala_h: alto de la sala en px. */
void fondo_paso(s32 cam_x, s32 cam_y, u16 sala_h, u16 t);

/* La tabla de scroll por línea (plano A en la palabra alta, B en la baja), para quien la llene por su cuenta en vez de
 * fondo_paso: la arena del jefe. Quien la llena la sube. */
u32 *fondo_lineas(void);

/* Apaga la interrupción por línea (menú, cambio de sala). */
void fondo_parar(void);
