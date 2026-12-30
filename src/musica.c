/* La música. El Z80 la toca solo; aquí nada más se decide qué suena en cada sala (docs/TECNICA_MUNDOS.md, sección 36). */
#include "musica.h"
#include "musica_res.h"
#include "core/sala.h"

static const u8 *suena = NULL;

void musica_callar(void)
{
    if (!suena) return;
    suena = NULL;
    XGM2_fadeOutAndStop(60);
}

void musica_sala(u8 sala)
{
    const u8 *tema = sala == SALA_JEFE_CENTRO ? NULL : mus_lamento;     /* el jefe espera su propio tema: mientras, silencio */
    if (tema == suena) return;                                          /* de una sala a otra no vuelve a empezar */
    if (!tema) { musica_callar(); return; }
    suena = tema;
    XGM2_loadDriver(TRUE);                                              /* sin él, lo que sigue no tiene efecto */
    Z80_setVIntCallback(NULL);                                          /* si el anterior se estaba apagando, que no apague a este */
    XGM2_setFMVolume(100); XGM2_setPSGVolume(100);
    XGM2_setLoopNumber(-1);
    XGM2_play(tema);
}
