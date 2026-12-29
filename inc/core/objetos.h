/* Nivel 1: los enemigos, los objetos que se toman y los peligros de cada sala (salen de Sala.cosas, ver
 * tools/nivel1/salas.py). Código portable: compila en el PC y en la Genesis.
 *
 * Enemigos (imágenes fijas aprobadas por Edwin el 17 dic; docs/enemigos/nivel1.md):
 *   rastreador  vuela siempre la misma ronda, con una picada en el medio; si ve a SERA da la alarma y sigue.
 *   terrestre   ronda fija por el piso, que acortan paredes y bordes; si ve a SERA se queda quieto, da la alarma
 *               y sigue su ronda.
 *   roedor      corre rápido por su ronda; se muere de un disparo.
 *   maniquí     poseído, torpe (pedido de Edwin): camina recto hasta chocar y tarda en darse vuelta, ve a SERA
 *               con retraso, a veces se tropieza y se queda quieto, no salta y se cae por los bordes. Aguanta mucho.
 *   vaina       pegada a la pared; escupe esporas hacia SERA cuando la tiene cerca.
 *   soldado     camina; si ve a SERA dispara ráfagas de tres tiros y avanza hacia ella entre una y otra.
 * Solo el maniquí y el soldado van por SERA; los demás no cambian su camino por ella.
 * Objetos: Chispa y Barrida (mejoras), celdas (más energía), fragmentos de código, pedestal (recarga y guarda),
 * directorio (el mapa), terminal (abre la persiana del estacionamiento) y la salida (fin del nivel).
 * Peligros: cable pelado en el piso y chorros de vapor. */
#pragma once
#include "core/jugador.h"

#define OBJ_MAX  14
#define TIRO_MAX 8
#define OBJ_ORBE 100            /* energía que suelta un enemigo al caer (no viene de Sala.cosas) */

typedef struct {
    uint8_t tipo;               /* COSA_* o OBJ_ORBE */
    uint8_t activo;
    int8_t dir;                 /* 1 derecha, -1 izquierda */
    uint8_t vida, golpe, estado;
    uint16_t t;                 /* cuadros en el estado actual */
    int32_t x, y;               /* 1/256 px; y = pies (los voladores: centro) */
    int16_t vy;
    int16_t x0, x1;             /* patrulla (voladores) o tramo (cable pelado) en px */
    int16_t y0;                 /* altura de patrulla (voladores) */
    int16_t extra;
    uint8_t oleadas;            /* rastreador que llama: las que ya salieron */
} Obj;

typedef struct { int32_t x, y; int16_t vx, vy; uint8_t vida, dano, espora; } Tiro;

/* lo que hace cada enemigo (Obj.estado) */
enum { OE_ANDA = 0, OE_PARA, OE_MIRA, OE_VA, OE_TROPIEZA, OE_DISPARA, OE_MUERE, OE_DUERME };

/* cuadros de Obj.t en que pasa cada cosa: los usan la lógica y el dibujo */
#define VAINA_TIRA    100
#define VAINA_CARGA_T 84
#define MANIQUI_TIRA  30
#define MANIQUI_BAJA  56
#define MANIQUI_OJO   50         /* altura de los ojos sobre los pies */
#define SOLDADO_OJO   72
#define ROEDOR_PICA_T 24
#define ROEDOR_CALMA 40         /* cuadros sin volver a picar: lo que tarda en pasar de largo */
#define PICADA 48                /* px que baja el rastreador en el medio de su ronda */
#define TERRESTRE_CALLA 150      /* cuadros sin volver a dar la alarma */
#define SOLDADO_SIGUE 320        /* hasta dónde va por SERA */

/* patio de comidas: extra del rastreador que llama y de los roedores que le hacen caso */
#define LLAMA    2
#define OLEADAS  3
#define OLEADA_T 360
#define ENTRA_X  216             /* a qué distancia de SERA entran: fuera de la pantalla */

/* lo que pasó en el cuadro (para el HUD y main) */
enum { OAV_NADA = 0, OAV_CHISPA, OAV_BARRIDA, OAV_CELDA, OAV_FRAGMENTO, OAV_MAPA, OAV_GUARDADO, OAV_TERMINAL,
       OAV_SALIDA };

/* tamaño de cada enemigo: media anchura y alto de la caja (px) */
int objeto_caja(uint8_t tipo, int16_t *media_w, int16_t *alto);
