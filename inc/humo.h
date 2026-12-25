/* Humo de las salas largas, con el modo Shadow/Highlight del VDP. Los sprites de humo usan los colores 14 (aclara) y
 * 15 (oscurece) de la cuarta paleta: no pintan, cambian el brillo de lo que hay detrás. Un tile del plano A sin
 * prioridad se ve en sombra; con prioridad, normal. Explicado en docs/TECNICA_MUNDOS.md. */
#pragma once
#include <genesis.h>

#define HUMO_N 12                           /* bocanadas como mucho a la vez */
#define HUMO_TILES 64

typedef struct { s16 x1; u8 nivel; } HumoZona;      /* hasta la x x1, nivel de 0 (limpio) a 3 (muy cargado) */
typedef struct {
    const HumoZona *zonas;                  /* de izquierda a derecha; la última llega al final de la sala */
    const s16 (*bocas)[2]; u8 n_bocas;      /* por dónde entra: ventanas altas (x, y de la sala) */
    s16 y0, y1;                             /* la franja donde se junta */
    u8 alta;                                /* sala alta: las zonas y la franja van con la cámara en vertical */
} HumoSala;

/* Al cargar los gráficos de una sala (h NULL: sin humo). Pide sus sprites y sube sus tiles en idx,
 * o devuelve los sprites si no hay humo: el motor solo tiene 80 para todo. Devuelve los tiles ocupados. */
u16 humo_sala(const HumoSala *h, u16 idx);
void humo_ocultar(void);
void humo_paso(s32 cam_x, s32 cam_y);
