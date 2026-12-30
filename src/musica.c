/* La música. El Z80 la toca solo; aquí nada más se decide qué suena y cuándo (docs/TECNICA_MUNDOS.md, sección 36). */
#include "musica.h"
#include "core/sala.h"
#include "core/jefe.h"

static const u8 *suena = NULL;

void musica_callar(void)
{
    if (!suena) return;
    suena = NULL;
    XGM2_fadeOutAndStop(60);
}

void musica_poner(const u8 *tema)
{
    if (tema == suena) return;                                          /* de una sala a otra no vuelve a empezar */
    if (!tema) { musica_callar(); return; }
    suena = tema;
    XGM2_loadDriver(TRUE);                                              /* sin él, lo que sigue no tiene efecto */
    Z80_setVIntCallback(NULL);                                          /* si el anterior se estaba apagando, que no apague a este */
    XGM2_setFMVolume(100); XGM2_setPSGVolume(100);
    XGM2_setLoopNumber(-1);
    XGM2_play(tema);
}

/* cuanto más adentro del centro comercial, más desesperada */
void musica_sala(u8 sala)
{
    switch (sala) {
    case SALA_JEFE_CENTRO: musica_callar(); break;                      /* silencio hasta que se arme */
    case SALA_JUGUETES_L: case SALA_ANTESALA_L: musica_poner(mus_lamento3); break;
    case SALA_PATIO_L: case SALA_FERRETERIA_L: case SALA_ESCALERA_L: case SALA_PASILLO_L: case SALA_OFICINA_L: case SALA_CINE_L:
    case SALA_DUCTO_CINE_L: musica_poner(mus_lamento2); break;
    default: musica_poner(mus_lamento);
    }
}

void musica_jefe(u8 estado)
{
    if (estado == JE_ARMA || estado == JE_PELEA) musica_poner(mus_jefe);
    else musica_callar();
}
