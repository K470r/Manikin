/* Intro de SERA - Manikin: las 6 escenas aprobadas por Edwin (17 dic), con el texto letra por letra en el idioma
 * elegido. START la salta en cualquier momento. Va antes del título. */
#pragma once
#include <genesis.h>

/* La intro y el título comparten una sola canción (mus_intro); cancion es el cuadro (vtimer) en que empezó. */
extern u32 cancion;
bool intro_cine(void);     /* TRUE si la saltaron con START */

/* Prólogo (docs/PROLOGO.md): SERA despierta, mira las cámaras y piensa "este cuerpo es frágil...". Va después del
 * título, antes de que el jugador tome el control en la bodega de recarga. START lo salta. */
void prologo_cine(void);
