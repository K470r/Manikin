/* Textos del juego en español e inglés, y cómo se dibujan (con tildes, ñ, ¿ y ¡). */
#pragma once
#include <genesis.h>

enum { IDIOMA_ES = 0, IDIOMA_EN = 1, IDIOMAS = 2 };
extern u8 idioma;

typedef enum {
    TX_TITULO, TX_SUBTITULO, TX_EMPEZAR, TX_OPCIONES,
    TX_IDIOMA, TX_IDIOMA_NOMBRE, TX_BOTONES, TX_SALTO, TX_DISPARO, TX_HABILIDAD, TX_RESTABLECER, TX_VOLVER,
    TX_AYUDA_MOVER, TX_AYUDA_IDIOMA, TX_AYUDA_BOTON, TX_AYUDA_ELEGIR, TX_AYUDA_SALIR,
    TX_APUNTA, TX_FRENTE, TX_DIAG_ARR, TX_ARRIBA, TX_DIAG_ABA, TX_ABAJO,
    TX_AV_EXPUESTO, TX_AV_LIMITE, TX_AV_TOMA, TX_AV_LEJOS,
    TX_PAUSA, TX_MAPA, TX_SERA, TX_ZONA1, TX_SIN_MAPA, TX_AQUI, TX_PEDESTAL, TX_VIDA, TX_HABILIDADES, TX_MEJORAS,
    TX_FRAGMENTOS, TX_BLOQUEADA, TX_AYUDA_PAUSA_MAPA, TX_AYUDA_PAUSA_SERA, TX_AYUDA_PAUSA_JUEGO, TX_HAB_CHISPA,
    TX_HAB_DRON, TX_GUARDIA1, TX_GUARDIA2, TX_SIN_MEJORAS,
    TX_OB_CHISPA, TX_OB_BARRIDA, TX_OB_CELDA, TX_OB_FRAGMENTO, TX_OB_MAPA, TX_OB_GUARDADO, TX_OB_TERMINAL,
    TX_OB_SALIDA, TX_FIN_NIVEL1, TX_FIN_FRAGMENTOS, TX_FIN_SIGUE,
    TX_N
} Texto;

const char *tx(Texto t);
/* nombre del estado de SERA (jugador_nombre_estado da la clave en español) en el idioma elegido */
const char *tx_estado(const char *clave);
/* nombre de la mejora del bit n (M_* = 1 << n) en el idioma elegido */
const char *tx_mejora(u16 bit);

/* dónde están en la VRAM los 16 tiles de res/gfx/acentos.png (los carga quien dibuja) */
void texto_acentos(u16 idx);
/* fuente del menú en el tile idx (0 vuelve a la fuente normal); ver textos.c */
void texto_fuente_menu(u16 idx);
/* dibuja s (UTF-8) en el plano; devuelve cuántas casillas ocupó */
u16 texto(VDPPlane plano, const char *s, u16 x, u16 y, u16 pal, bool prio);
/* lo mismo, pero en una fila en RAM (para subirla por DMA) */
u16 texto_fila(u16 *fila, const char *s, u16 pal, bool prio);
u16 texto_largo(const char *s);
void texto_centro(VDPPlane plano, const char *s, u16 y, u16 pal, bool prio);
/* borra n casillas con el fondo de la fuente (espacio) */
void texto_borrar(VDPPlane plano, u16 x, u16 y, u16 n, u16 pal, bool prio);
