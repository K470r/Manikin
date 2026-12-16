/* SERA en el maniquí robótico: máquina de estados con física, apuntado, disparos, cabeza dron, cable de datos y
 * daño. Código portable (sin SGDK): se prueba en el PC (tests/test_core.c). Posiciones en 1/256 de píxel;
 * (x, y) = centro de los pies. */
#pragma once
#include "core/tipos.h"
#include "core/sala.h"
#include "core/ajustes.h"
#include "core/sera_anim.h"

#define SUB 256
#define J_ANCHO     12          /* caja de colisión en píxeles */
#define J_ALTO      42
#define J_ALTO_AGA  26          /* agachado */
#define J_ALTO_BAR  20          /* barrida */
#define J_ALTO_BOLA 14          /* esfera */
#define J_COLGADO   50          /* de las manos a los pies, colgado del riel */
#define J_CUELLO    46          /* altura del cuello sobre los pies (donde se suelta la cabeza) */
#define J_CAIDA     1536        /* caída máxima: 6 px/cuadro */
#define J_ACEL      64
#define J_FRENO     96
#define J_ARRANQUE  30          /* cuadros caminando en la misma dirección antes de echar a correr */
#define J_ATERRIZA  6           /* cuadros de la pose de aterrizaje tras una caída larga */
#define J_CORTE     384         /* al soltar el salto subiendo, la velocidad baja a esto */
#define J_GIRO      6           /* cuadros del derrape al dar la vuelta */
#define J_POSE_TIRO 30          /* cuadros que mantiene el brazo apuntando después de disparar */
#define J_PARED_VY  224         /* resbalar por la pared: 0.875 px/cuadro como mucho */
#define J_PARED_BLOQ 10         /* cuadros sin control horizontal tras saltar de la pared */
#define J_DASH_T    14          /* cuadros del overclock */
#define J_BARRIDA_T 26          /* cuadros de la barrida a toda velocidad */
#define J_BARRIDA_V0 1152       /* 4.5 px/cuadro al empezar */
#define J_BARRIDA_V1 320        /* sigue a 1.25 px/cuadro si no cabe de pie */
#define J_DOBLE_ABAJO 14        /* cuadros entre dos toques de abajo para cerrar la esfera */
#define J_BOLA_SALTO 900        /* saltito de la esfera (~33 px) */
#define J_DESACOPLE_T 18
#define J_ACOPLE_T  12
#define J_GOLPE_T   18
#define J_INVULN    70
#define J_APAGADO_T 120
#define J_RIEL_V    320         /* colgado del riel: 1.25 px/cuadro */
#define J_ASCENSO_V 640         /* sube por el cable a 2.5 px/cuadro */
#define J_CABLE_DX  96          /* el cuerpo tiene que estar a esta distancia horizontal de la toma para subir */
#define ENERGIA_MAX 99

#define DRON_V      512         /* 2 px/cuadro */
#define DRON_ACEL   48
#define DRON_VUELTA 18          /* cuadros de la vuelta completa */
#define DRON_REGRESO (4 * SUB)
#define DRON_LADO   12          /* caja del dron */

#define CHISPA_MAX   4
#define CHISPA_VEL   (6 * SUB)
#define CHISPA_DIAG  1086       /* 6 px * 0.707 */
#define CHISPA_VIDA  40

enum { BTN_IZQ = 1, BTN_DER = 2, BTN_SALTO = 4, BTN_DISPARO = 8, BTN_ARRIBA = 16, BTN_ABAJO = 32, BTN_ESP = 64 };
enum { DIR_ADELANTE = 0, DIR_DIAG_ARR, DIR_ARRIBA, DIR_DIAG_ABA, DIR_ABAJO };

enum {
    E_NORMAL = 0,   /* de pie, caminando, corriendo, en el aire o agachada */
    E_PARED,        /* resbalando por una pared */
    E_DASH,         /* overclock */
    E_BARRIDA,
    E_BOLA,
    E_DESACOPLE,    /* la cabeza se está soltando */
    E_SOLO,         /* cuerpo inerte, se maneja la cabeza dron */
    E_ACOPLE,       /* la cabeza vuelve a su sitio */
    E_ASCENSO,      /* el cuerpo sube por el cable de datos */
    E_COLGADO,      /* colgada del riel del techo */
    E_GOLPE,        /* empujada por un golpe */
    E_APAGADO,      /* sin energía */
    E_TOTAL
};

typedef struct { int32_t x, y; int16_t vx, vy; uint8_t vida, del_cuerpo; } Chispa;

typedef struct {
    int32_t x, y;               /* centro, 1/256 px */
    int16_t vx, vy;
    uint8_t activo, mira_izq, vuelta, volviendo, conectado, al_limite;
} Dron;

typedef struct {
    int32_t x, y;               /* 1/256 px */
    int16_t vx, vy;
    int32_t x0, y0;             /* donde reaparece */
    uint16_t dist;              /* distancia recorrida (para el paso de la carrera) */
    uint16_t t, t_estado, t_abajo;
    uint8_t estado, en_suelo, mira_izq, agachado, apunta;
    uint8_t anim, cuadro, giro, pose_tiro, recarga, arranque, aterriza;
    uint8_t dash_usado, pared_lado, bloqueo, choco;   /* pared_lado / choco: 1 = derecha, 2 = izquierda */
    uint8_t energia, invuln;
    uint8_t prev;               /* botones del cuadro anterior */
    uint16_t barra, barra_max;  /* aguante del cuerpo solo */
    int16_t alcance;            /* píxeles que la cabeza puede alejarse del cuello */
    uint8_t aviso;              /* último aviso para el texto de estado (AVISO_*) */
    Dron dron;
    Chispa chispa[CHISPA_MAX];
} Jugador;

enum { AVISO_NADA = 0, AVISO_EXPUESTO, AVISO_LEJOS, AVISO_ENGANCHE, AVISO_SIN_TOMA };

void jugador_init(Jugador *j, int32_t px, int32_t py);
void jugador_paso(Jugador *j, const Sala *s, uint8_t botones);
/* Golpe a SERA (o al cuerpo solo, que no se mueve). desde_x: de dónde viene el golpe (1/256 px). */
void jugador_dano(Jugador *j, uint8_t cantidad, int32_t desde_x);
/* El cuerpo solo (Guardia II) dispara hacia (px, py) en píxeles. Devuelve 1 si disparó. */
int jugador_torreta(Jugador *j, int32_t px, int32_t py);
int32_t jugador_alto(const Jugador *j);
const char *jugador_nombre_estado(const Jugador *j);
