/* Menú de pausa: mapa, pantalla de SERA y opciones (src/pausa.c). */
#pragma once
#include <genesis.h>
#include "core/mundo.h"

enum { PAUSA_JUEGO, PAUSA_PRUEBA };

/* abre la pausa con los tiles desde vram (la zona de la sala: quien llama la vuelve a cargar al salir).
 * Devuelve PAUSA_PRUEBA si se salió con abajo + START (menú de prueba). */
u8 pausa(const Mundo *m, u16 vram);
