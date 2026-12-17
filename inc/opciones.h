/* Opciones del jugador: idioma y botones. Se guardan en la SRAM del cartucho. Una sola dificultad (Edwin). */
#pragma once
#include <genesis.h>

/* acciones (controles de Edwin, 17 dic): A correr/disparar/agarrar, B saltar, C elegir habilidad */
enum { ACC_DISPARO, ACC_SALTO, ACC_HABILIDAD, ACCIONES };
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
/* pantalla de opciones; vuelve con START o con VOLVER. Va sobre el fondo del título (plano A) y escribe en el plano B. */
void opciones_pantalla(void);
