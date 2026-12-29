/* El jefe del centro comercial (docs/jefes/estrella.md): se arma, pelea, pierde partes y cae. Código portable: aquí está todo
 * lo que decide la pelea; src/jefe.c solo la dibuja. Las medidas del dibujo salen de tools/jefes/centro_rom.py. */
#pragma once
#include "core/jugador.h"
#include "core/jefe_gen.h"

#define JEFE_Y          4       /* el dibujo va 4 px más abajo: su piso (212) queda en el de la sala (216) */
#define JEFE_PISO       (JEFE_SUELO + JEFE_Y)
#define JEFE_DESPIERTA_X 72     /* SERA cruza la vitrina hasta aquí y el jefe se arma entre ella y la salida */
#define JEFE_LIMITE     136     /* de aquí a la derecha está él: SERA no pasa */
#define JEFE_BOLAS      14

/* la escena, en cuadros */
#define JEFE_LUZ_T      70      /* se va la luz y bajan los cables */
#define JEFE_LINEA_T    150     /* la línea roja sube y deja el cuerpo */
#define JEFE_BRAZOS_T   30      /* los antebrazos llegan a los codos */
#define JEFE_RUGE_T     70      /* enciende el visor y ruge */
#define JEFE_ARMA_T     (JEFE_LUZ_T + JEFE_LINEA_T + JEFE_BRAZOS_T + JEFE_RUGE_T)
#define JEFE_CAE_T      200

enum { JE_ESPERA = 0, JE_ARMA, JE_PELEA, JE_CAE, JE_VENCIDO };
enum { JA_GUARDIA = 0, JA_RAYO, JA_PUNO, JA_TELE, JA_NUCLEO };
enum { JP_IZQ = 1, JP_DER = 2, JP_CABEZA = 4 };         /* partes que ya perdió */

/* ataques: en qué cuadro de Jefe.ta pasa cada cosa */
#define RAYO_AVISO      52
#define RAYO_X0         12      /* barre el piso desde la pared hacia él */
#define RAYO_X1         104
#define PUNO_AVISO      44      /* el brazo en alto */
#define PUNO_BAJA       9       /* lo que tarda en bajar */
#define PUNO_CLAVA      34      /* se queda en el piso */
#define PUNO_VUELVE     22
#define PUNO_X          108     /* dónde pega el puño */
#define TELE_AVISO      46
#define TELE_LANZA      10
#define TELE_FIN        34
#define TELE_VUELO      58      /* cuadros que tarda en llegar */
#define NUCLEO_CADA     104
#define ONDA_V          640     /* 2,5 px por cuadro */

typedef struct { int32_t x, y; int16_t vx, vy; uint8_t vida; } JefeCosa;   /* 1/256 px */

typedef struct {
    uint8_t estado, ataque, perdidas, golpe;    /* golpe: cuadros en blanco */
    uint16_t t, ta;                             /* cuadros en el estado y en el ataque */
    uint8_t codo_izq, codo_der, visor, nucleo;  /* lo que aguanta cada punto débil */
    uint8_t ultimo, veces, tiembla;
    uint8_t rayo;                               /* 0 nada, 1 aviso, 2 disparando */
    uint8_t corta;                              /* ya lo vio armarse: la escena va al doble */
    uint8_t tele_en_mano, orbe_toca, ultima;    /* ultima: la parte que se soltó más tarde (índice de cae) */
    int16_t rayo_x;                             /* dónde toca el piso */
    int16_t ang_izq, ang_der;                   /* giro de los antebrazos desde el codo, en grados */
    int16_t extiende;                           /* puñetazo: 0 a 256, cuánto salió el antebrazo */
    int16_t dx, dy, inclina;                    /* cuerpo: px; la inclinación es la de la línea de arriba */
    uint16_t semilla;
    JefeCosa tele, onda, orbe, bola[JEFE_BOLAS];
    JefeCosa cae[3];                            /* lo que se desprende: izq, der y cabeza (vida: ya en el piso = 2) */
    int16_t boom_x, boom_y; uint8_t boom_t;     /* último estallido que pidió la lógica */
} Jefe;

/* corrimiento del cuerpo en la línea y del dibujo (la inclinación se reparte de los pies a la cabeza) */
static inline int16_t jefe_corre(const Jefe *q, int16_t y)
{
    return q->dx + (y < JEFE_SUELO ? (int16_t)(((int32_t)q->inclina * (JEFE_SUELO - y) * 309) >> 16) : 0);
}
/* un punto del cuerpo en px de la sala */
#define JEFE_PX(q, x, y) ((x) + jefe_corre(q, y))
#define JEFE_PY(q, y)    ((y) + (q)->dy + JEFE_Y)

void jefe_init(Jefe *q, int vencido);
/* un cuadro. Devuelve 1 cuando el jefe acaba de caer. */
int jefe_paso(Jefe *q, Jugador *j);
static inline int jefe_escena(const Jefe *q) { return q->estado == JE_ARMA; }          /* SERA no se maneja */
static inline int jefe_encierra(const Jefe *q) { return q->estado == JE_ARMA || q->estado == JE_PELEA || q->estado == JE_CAE; }
