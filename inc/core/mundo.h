/* La sala de prueba con SERA y sus objetos de prueba (blancos, rastreador, piso eléctrico). Código portable. */
#pragma once
#include "core/jugador.h"
#include "core/objetos.h"
#include "core/jefe.h"

#define BLANCOS 4
#define ELECTRICO_X0 960       /* piso eléctrico bajo el riel: x de 960 a 1087, sobre el piso (y = 464) */
#define ELECTRICO_X1 1088
#define PISO_Y 464

typedef struct { int16_t x, y; uint8_t vida, golpe, reaparece; } Blanco;   /* (x, y) = centro, 16x16 */

typedef struct {
    int32_t x;                  /* 1/256 px, centro */
    int16_t y, x0, x1;
    int8_t dir;
    uint8_t vida, golpe, reaparece, activo;
} Rastreador;

typedef struct {
    Sala sala;
    Jugador j;
    Blanco blanco[BLANCOS];
    Rastreador ras;
    uint16_t t;
    uint8_t sala_id;
    uint8_t con_rastreador;     /* el menú lo puede apagar */
    uint8_t pasar;              /* nivel 1: puerta por la que SERA sale (índice + 1); main hace el cambio */
    uint8_t espera;             /* cuadros sin revisar puertas (al llegar por una de piso o techo) */
    /* nivel 1: enemigos, objetos y peligros de la sala (core/objetos.h) */
    Obj obj[OBJ_MAX];
    uint8_t n_obj;
    Tiro tiro[TIRO_MAX];
    uint8_t aviso_obj, aviso_n; /* OAV_* y su número (fragmento k); main lo muestra */
    uint16_t aviso_t;           /* cuadros que le quedan al aviso */
    uint8_t guardar;            /* 1: SERA tocó un pedestal; main guarda la partida */
    uint8_t fin;                /* 1: SERA llegó a la salida del nivel */
    uint8_t alarma;             /* cuadros de la alarma de un rastreador */
    uint8_t repetir;            /* 1: SERA cayó ante el jefe; main vuelve a empezar la pelea (mundo_repetir) */
    Jefe jefe;                  /* el jefe del centro comercial (core/jefe.h) */
} Mundo;

void mundo_init(Mundo *m, uint8_t sala);   /* SALA_* (core/sala.h) */
void mundo_paso(Mundo *m, uint8_t botones);
/* Nivel 1: puertas cerradas de la sala según la partida (core/partida.h). */
void mundo_bloqueos(Mundo *m);
/* Nivel 1: cambia a la sala de la puerta m->pasar y deja a SERA en la puerta de llegada, con su energía. */
void mundo_pasar(Mundo *m);
/* Vuelve a empezar la pelea con el jefe: SERA en la puerta, con la energía llena, y la escena más corta. */
void mundo_repetir(Mundo *m);
/* Nivel 1: crea los objetos de la sala (Sala.cosas) y los mueve un cuadro (src/core/objetos.c). */
void objetos_init(Mundo *m);
void objetos_paso(Mundo *m);
/* ¿está cerrada la puerta i de la sala? */
int mundo_puerta_cerrada(const Mundo *m, uint8_t i);
