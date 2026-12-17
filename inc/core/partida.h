/* La partida: lo que SERA lleva ganado en el juego (mejoras, puertas abiertas, objetos, salas vistas, jefes).
 * Código portable. Se guarda en los pedestales de recarga (src/opciones.c, SRAM). */
#pragma once
#include "core/tipos.h"

typedef struct {
    uint16_t mejoras;           /* M_* que ya tiene (core/ajustes.h) */
    uint32_t puertas;           /* puertas de una vía y paneles de fusibles ya abiertos (Puerta.bit) */
    uint32_t visitadas;         /* salas del nivel 1 que ya vio (bit = sala - SALA_N1_PRIMERA) */
    uint16_t fragmentos;        /* fragmentos de código (bit k-1 = fragmento k, de 12) */
    uint8_t celdas;             /* celdas de batería (bits) */
    uint8_t jefe1;              /* 1: el maniquí estrella cayó y volvió la luz */
    uint8_t terminal;           /* 1: la terminal de la oficina abrió la persiana del estacionamiento */
    uint8_t mapa;               /* 1: SERA tiene el mapa de la zona (directorio de la bodega trasera) */
    uint8_t energia_max;
    uint8_t sala_guardado;      /* sala del último pedestal (SALA_*) */
} Partida;

extern Partida partida;

void partida_nueva(Partida *p);
