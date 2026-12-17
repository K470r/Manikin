/* Ajustes de prueba: mejoras activas y valores de la física que el menú de prueba (START) puede cambiar en vivo.
 * Código portable (sin SGDK). Velocidades en 1/256 de píxel por cuadro. */
#pragma once
#include "core/tipos.h"

/* Mejoras (bits de Ajustes.mejoras). Nombres provisionales, propios del juego. */
enum {
    M_ADHERENTES = 1,   /* rebotar en la pared durante el salto giratorio */
    M_OVERCLOCK  = 2,   /* embestida horizontal */
    M_BARRIDA    = 4,   /* slide a ras del suelo */
    M_ESFERA     = 8,   /* bola */
    M_DESACOPLE  = 16,  /* la cabeza se separa como dron */
    M_CABLE      = 32,  /* la cabeza se engancha a tomas del techo y el cuerpo sube por el cable */
    M_LASTRE     = 64,  /* moverse normal en el agua */
    M_REFRIG     = 128, /* el magma no daña ni frena */
    M_DOBLE      = 256, /* doble salto: solo girando, pulsando el salto justo al empezar a caer */
    M_CHISPA     = 512, /* el disparo (en el juego se toma en la vitrina de electrónica) */
    M_TODAS      = 1023
};

typedef struct {
    uint16_t mejoras;
    uint8_t guardia;        /* defensa del cuerpo solo: 0, 1 (blindaje) o 2 (además dispara solo) */
    int16_t vcamina;        /* velocidad al caminar */
    int16_t vcorre;         /* velocidad al correr */
    int16_t salto;          /* velocidad inicial del salto */
    int16_t grav;           /* gravedad por cuadro */
    int16_t vdash;          /* velocidad del overclock */
    uint16_t autonomia;     /* cuadros que aguanta el cuerpo solo sin Guardia */
} Ajustes;

extern Ajustes aj;
void ajustes_defecto(Ajustes *a);
