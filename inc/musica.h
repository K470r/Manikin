#ifndef MUSICA_H
#define MUSICA_H
#include <genesis.h>
#include "musica_res.h"

void musica_poner(const u8 *tema);  /* si ya suena, sigue; NULL la apaga */
void musica_sala(u8 sala);          /* el tema de la sala a la que se entra */
void musica_jefe(u8 estado);        /* JE_*: empieza cuando el jefe se arma y se apaga cuando cae */
void musica_una_vez(const u8 *tema); /* desde el principio, sin repetir: la intro, el título y el prólogo */
void musica_callar(void);           /* se apaga en un segundo */
void musica_apagar(u16 cuadros);

#endif
