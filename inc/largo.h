/* Salas largas (solo Genesis): kit de bloques de 16x16 por zona, scroll por columnas y filas, y piezas únicas
 * ("hitos") que entran y salen de la VRAM. La técnica está en docs/TECNICA_MUNDOS.md; los datos salen de
 * tools/largo/exportar.py. */
#pragma once
#include <genesis.h>
#include "fondo.h"
#include "humo.h"

#define LARGO_BLOQUES_MAX (20 * 14 * 16)    /* 16 pantallas */
#define LARGO_HITOS_MAX   8                 /* por sala */

typedef struct { u16 bx, by, bw, bh, n; const u32 *tiles; const u16 *celdas; } HitoLargo;    /* en bloques */

typedef struct {
    u16 pagina;                             /* página del cartucho donde están sus datos (tools/ld/md.ld) */
    const u8 *const *kit; u16 n_kit;        /* tiles, en trozos LZ4W de 128 */
    const u16 *bloques;                     /* 4 atributos por bloque */
    const u8 *mapa, *col;                   /* LZ4W: 1 palabra y 1 byte por casilla */
    u16 bw, bh;
    const HitoLargo *hitos; u16 n_hitos;
    const Fondo *fondo;
    const HumoSala *humo;                   /* NULL: sin humo, y sin Shadow/Highlight */
    u16 fondo_v;                            /* fondo_vertical (inc/fondo.h): 0 en las salas bajas */
    const s16 (*claros)[2]; u16 n_claros;   /* sala a oscuras: los tramos con luz (x0, x1). Fuera de ellos los enemigos van en sombra */
} SalaLarga;

/* Descomprime el mapa y la colisión en RAM. Devuelve la colisión, para Sala.bloques. */
const u8 *largo_abrir(const SalaLarga *s);
/* Devuelve esa RAM: hay que llamarla antes de cargar una sala que no es larga. */
void largo_cerrar(void);
/* Sube el kit a la VRAM desde el tile idx y reserva detrás el lugar de hito. Devuelve los tiles ocupados. */
u16 largo_cargar_kit(u16 idx);
/* El lugar de hito mide lo que el hito más grande de la sala. */
u16 largo_lugar_hito(void);
/* Con la pantalla apagada: sube el hito que esté cerca y dibuja toda la ventana. */
void largo_dibujar_todo(s32 cam_x, s32 cam_y);
/* Cada cuadro: encola las columnas y filas que entran. */
void largo_scroll(s32 cam_x, s32 cam_y);
/* Cada cuadro, después de todo lo que encola DMA: sube un trozo del hito cercano con lo que sobre. */
void largo_hitos(s32 cam_x, s32 cam_y);

/* --- medidas (se leen del volcado de RAM: tests/largo.py) ------------------------------------------------------- */
typedef struct {
    u16 cuadros, perdidos;                  /* desde que se entró a la sala */
    u16 dma_max; u32 dma_suma;              /* bytes por cuadro */
    u16 trabajo_max; u32 trabajo_suma;      /* líneas de la CPU por cuadro, de 262 */
    u16 fin_dma_max;                        /* línea en que termina el borrado vertical más cargado (empieza en 224) */
    u16 vram_kit, vram_fondo, vram_hito, vram_fin;      /* tiles; vram_fin: primer tile libre después de la sala */
    u16 vram_tope;                          /* TILE_USER_MAX_INDEX */
    u16 carga;                              /* cuadros con la pantalla apagada al cruzar la última puerta */
    u16 hito_subidas, hito_sueltas, hito_tarde;         /* tarde: se vio antes de estar completo */
    u16 redibujos;                          /* veces que hubo que dibujar la ventana entera en juego */
    s16 hito_estado;                        /* -1 libre; si no, el hito que ocupa el lugar */
    u16 ram_libre;
} Medida;
extern Medida medida;
