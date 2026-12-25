/* Generado por tools/enemigos/animaciones.py: filas de cada hoja de enemigo y su ancla (los pies, o el centro
 * en los que no pisan) contada desde arriba del marco. A lo ancho, el ancla es el centro. */
#pragma once

/* rastreador: marco de 80x80 */
enum { RASTREADOR_VUELA, RASTREADOR_ATACA, RASTREADOR_GOLPE, RASTREADOR_MUERE };
#define RASTREADOR_ANCLA_Y 41

/* terrestre: marco de 80x56 */
enum { TERRESTRE_CAMINA, TERRESTRE_ALERTA, TERRESTRE_GOLPE, TERRESTRE_MUERE };
#define TERRESTRE_ANCLA_Y 56

/* roedor: marco de 96x48 */
enum { ROEDOR_CORRE, ROEDOR_MUERDE, ROEDOR_PICA, ROEDOR_GOLPE, ROEDOR_MUERE };
#define ROEDOR_ANCLA_Y 48

/* maniqui: marco de 64x64 */
enum { MANIQUI_QUIETO, MANIQUI_CAMINA, MANIQUI_CAMINA_APUNTA, MANIQUI_DISPARA, MANIQUI_TROPIEZA, MANIQUI_GOLPE, MANIQUI_MUERE };
#define MANIQUI_ANCLA_Y 64

/* vaina: marco de 64x56 */
enum { VAINA_RESPIRA, VAINA_CARGA, VAINA_ESCUPE, VAINA_GOLPE, VAINA_MUERE };
#define VAINA_ANCLA_Y 24

/* soldado: marco de 128x88 */
enum { SOLDADO_MARCHA, SOLDADO_APUNTA, SOLDADO_DISPARA, SOLDADO_GOLPE, SOLDADO_MUERE };
#define SOLDADO_ANCLA_Y 88
