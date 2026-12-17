/* Opciones del jugador: idioma y botones. Se guardan en la SRAM del cartucho. Una sola dificultad (Edwin). */
#pragma once
#include <genesis.h>

enum { ACC_SALTO, ACC_DISPARO, ACC_HABILIDAD, ACCIONES };
enum { FIS_A, FIS_B, FIS_C, FIS_X, FIS_Y, FIS_Z, FISICOS };

typedef struct {
    u8 idioma;
    u8 boton[ACCIONES];          /* acción -> botón físico (FIS_*) */
} Config;

extern Config cfg;

void config_defecto(void);
void config_cargar(void);        /* lee la SRAM; si no hay nada válido deja los valores de fábrica */
void config_guardar(void);
/* mando -> bits BTN_* del juego (src/core), según los botones elegidos */
u8 config_botones(u16 pad);
/* pantalla de opciones; vuelve con START o con VOLVER. Usa los planos A y B y las paletas 0 y 1. */
void opciones_pantalla(void);
