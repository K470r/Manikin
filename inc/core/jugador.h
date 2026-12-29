/* SERA en el maniquí robótico: máquina de estados con física, apuntado, disparos, cabeza dron, cable de datos y
 * daño. Código portable (sin SGDK): se prueba en el PC (tests/test_core.c). Posiciones en 1/256 de píxel;
 * (x, y) = centro de los pies. */
#pragma once
#include "core/tipos.h"
#include "core/sala.h"
#include "core/ajustes.h"
#include "core/sera_anim.h"

#define SUB 256
#define J_ANCHO     16          /* caja de colisión en píxeles (era 12x42; el personaje de referencia mide 10x42) */
#define J_ALTO      56
#define J_ALTO_AGA  34          /* agachado */
#define J_ALTO_BAR  26          /* barrida */
#define J_ALTO_BOLA 18          /* esfera */
#define J_COLGADO   66          /* de las manos a los pies, colgado del riel */
#define J_CUELLO    61          /* altura del cuello sobre los pies (donde se suelta la cabeza) */
#define J_CAIDA     2048        /* caída máxima: 8 px/cuadro */
#define J_PEGA      4           /* px que los pies bajan solos para seguir una rampa */
#define J_ACEL      85
#define J_FRENO     128
#define J_ARRANQUE  30          /* cuadros con A sostenido y una dirección hasta llegar a la carrera */
#define J_TURBO     120         /* cuadros corriendo con A sostenido hasta que sale solo el overclock */
#define J_ATERRIZA  6           /* cuadros de la pose de aterrizaje tras una caída larga */
#define J_PESADO    1920        /* cae a más de 7.5 px/cuadro (más alto que un salto): aterrizaje pesado */
#define J_CORTE     512         /* al soltar el salto subiendo, la velocidad baja a esto */
#define J_GIRO      6           /* cuadros del derrape al dar la vuelta */
#define J_RETRO 7               /* cuadros del culatazo de un disparo; los 3 últimos son la vuelta */
#define J_POSE_TIRO 30          /* cuadros que mantiene el brazo apuntando después de disparar */
#define J_PARED_BLOQ 10         /* cuadros sin control horizontal tras rebotar en la pared */
#define J_REBOTE_DIST 6         /* px como mucho entre SERA y la pared para rebotar */
#define J_REBOTE_VENT 6         /* cuadros de margen entre la dirección contraria y el salto ("al mismo tiempo") */
#define J_DASH_T    14          /* cuadros del overclock */
#define J_BARRIDA_T 26          /* cuadros de la barrida a toda velocidad */
#define J_BARRIDA_V0 1536       /* 6 px/cuadro al empezar */
#define J_BARRIDA_V1 427        /* sigue a 1.67 px/cuadro si no cabe de pie */
#define J_DOBLE_ANTES 6         /* doble salto: cuadros antes del punto más alto en que ya vale */
#define J_DOBLE_DESPUES 10      /* y cuadros de caída en que todavía vale */
#define J_DOBLE_ABAJO 14        /* cuadros entre dos toques de abajo para cerrar la esfera */
#define J_BOLA_SALTO 1200       /* saltito de la esfera (~44 px) */
#define J_DESACOPLE_T 18
#define J_ACOPLE_T  12
#define J_GOLPE_T   18
#define J_INVULN    70
#define J_APAGADO_T 120
#define J_RIEL_V    427         /* colgado del riel: 1.67 px/cuadro */
#define J_ASCENSO_V 853         /* sube por el cable a 3.33 px/cuadro */
#define J_CABLE_DX  128         /* el cuerpo tiene que estar a esta distancia horizontal de la toma para subir */
#define ENERGIA_MAX 99

/* Líquidos sin el traje (Lastre en el agua, Refrigerante en el magma): valores en 1/256 de los normales */
#define J_MEDIO_ALTO 16         /* SERA está en el líquido si este punto sobre los pies está bajo la superficie */
#define AGUA_CAMINA 140         /* 55 % */
#define AGUA_CORRE  128
#define AGUA_SALTO  154         /* con la gravedad a la mitad: ~72 % de la altura, y más lento */
#define AGUA_GRAV   128
#define AGUA_CAIDA  768         /* cae a 3 px/cuadro como mucho */
#define MAGMA_CAMINA 100        /* 39 % */
#define MAGMA_CORRE  90
#define MAGMA_SALTO  160        /* sale de una fosa de 40 px, no de mucho más */
#define MAGMA_GRAV   154
#define MAGMA_CAIDA  640
#define J_QUEMA_T   10          /* cada cuántos cuadros quema el magma */
#define J_QUEMA     2           /* energía que quita cada vez */

#define DRON_V      512         /* 2 px/cuadro */
#define DRON_ACEL   48
#define DRON_VUELTA 18          /* cuadros de la vuelta completa */
#define DRON_REGRESO (4 * SUB)
#define DRON_LADO   12          /* caja del dron */

#define CHISPA_MAX   4
#define CHISPA_VEL   (8 * SUB)
#define CHISPA_DIAG  1448       /* 8 px * 0.707 */
#define CHISPA_VIDA  40

/* Botones del juego (controles aprobados por Edwin el 17 dic; src/opciones.c los asigna al mando):
 * BTN_DISPARO = A de fábrica: correr si se sostiene, disparar (la habilidad elegida o la Chispa) y agarrar objetos.
 * BTN_SALTO   = B de fábrica: saltar.
 * BTN_ESP     = C de fábrica: elegir habilidad (pasa a la siguiente que SERA tenga). */
enum { BTN_IZQ = 1, BTN_DER = 2, BTN_SALTO = 4, BTN_DISPARO = 8, BTN_ARRIBA = 16, BTN_ABAJO = 32, BTN_ESP = 64 };
/* Habilidades que se eligen con C. Con NINGUNA, A dispara la Chispa. Misiles, láser, bombas y gancho vendrán aquí. */
enum { HAB_NINGUNA = 0, HAB_DRON, HAB_TOTAL };
enum { DIR_ADELANTE = 0, DIR_DIAG_ARR, DIR_ARRIBA, DIR_DIAG_ABA, DIR_ABAJO };

enum {
    E_NORMAL = 0,   /* de pie, caminando, corriendo, en el aire o agachada */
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
    uint8_t anim, cuadro, giro, pose_tiro, recarga, arranque, aterriza, retro;
    uint8_t reloj;              /* cuadros que le quedan al dibujo actual */
    uint8_t fam;                /* familia de la animación anterior (quieta, andando, en el aire), para las de paso */
    uint8_t meta;               /* animación a la que lleva la de paso que se está viendo (255 = ninguna) */
    uint8_t corria;             /* 1 si venía corriendo (para frenar con su animación) */
    uint16_t t_anim;            /* cuadro en el que se avanzó la animación por última vez */
    uint8_t impulso;            /* sube empujada por una puerta del piso: soltar el salto no lo corta */
    uint8_t gira_aire;          /* salto giratorio: saltó a la carrera; se corta al apuntar, disparar o tocar algo */
    uint8_t dash_usado, doble_usado, bloqueo, choco;   /* choco: 1 = derecha, 2 = izquierda */
    uint16_t t_salto, t_izq, t_der;       /* cuadro en que se pulsó cada botón por última vez (para el rebote) */
    uint8_t energia, invuln;
    uint8_t prev;               /* botones del cuadro anterior */
    uint16_t barra, barra_max;  /* aguante del cuerpo solo */
    int16_t alcance;            /* píxeles que la cabeza puede alejarse del cuello */
    uint8_t aviso;              /* último aviso para el texto de estado (AVISO_*) */
    uint8_t medio;              /* LIQ_* donde está SERA */
    uint8_t lento;              /* 1 si el líquido la frena (no tiene el traje) */
    uint8_t t_quema;
    uint8_t habilidad;          /* HAB_* elegida con C */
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
/* nombre (en español, clave de tx_estado) de la habilidad elegida */
const char *jugador_nombre_habilidad(const Jugador *j);
