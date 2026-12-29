/* Dibujo del jefe del centro comercial (la lógica es core/jefe.h). El atrio va en el plano A y el cuerpo en el B: el cuerpo
 * se corre y se inclina con el scroll por línea, y al perder partes solo cambian unas celdas. Los antebrazos son sprites con un
 * dibujo cada 4 grados, que suben por DMA de a uno por cuadro. */
#pragma once
#include <genesis.h>
#include "core/mundo.h"

/* Carga la arena entera a partir del tile idx, tal como esté la pelea. Devuelve el primer tile libre. */
u16 jefe_cargar(const Jefe *q, u16 idx);
/* Cada cuadro, después de mover y de dibujar a SERA y antes de SPR_update. */
void jefe_dibujar(const Mundo *m);
void jefe_ocultar(void);
/* Suelta los sprites (al salir de la arena). */
void jefe_soltar(void);
