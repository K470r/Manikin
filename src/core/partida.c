/* La partida en curso. Código portable. */
#include "core/partida.h"
#include "core/sala.h"
#include "core/jugador.h"

Partida partida;

void partida_nueva(Partida *p)
{
    uint8_t *b = (uint8_t *)p;
    for (unsigned i = 0; i < sizeof(*p); i++) b[i] = 0;
    p->energia_max = ENERGIA_MAX;
    p->sala_guardado = SALA_N1_BODEGA;
}
