/* Objetos de la sala de prueba y cómo se tocan con SERA: los disparos rompen blancos y al rastreador, el
 * rastreador golpea a SERA o a su cuerpo solo, el piso eléctrico quema, y Guardia II dispara sola. */
#include "core/mundo.h"

static const int16_t blancos_pos[BLANCOS][2] = { {176, 433}, {240, 352}, {208, 290}, {336, 433} };

void mundo_init(Mundo *m, uint8_t sala)
{
    uint8_t *p = (uint8_t *)m;
    for (unsigned i = 0; i < sizeof(*m); i++) p[i] = 0;
    m->sala_id = sala;
    m->sala = salas[sala];
    jugador_init(&m->j, m->sala.inicio_x, m->sala.inicio_y);
    if (sala != SALA_PRUEBA) return;        /* los blancos, el rastreador y el piso eléctrico son de la sala de prueba */
    for (int i = 0; i < BLANCOS; i++) {
        m->blanco[i].x = blancos_pos[i][0]; m->blanco[i].y = blancos_pos[i][1]; m->blanco[i].vida = 3;
    }
    m->con_rastreador = 1;
    Rastreador *r = &m->ras;
    r->x0 = 480; r->x1 = 552; r->y = PISO_Y - 38; r->x = (int32_t)r->x0 * SUB; r->dir = 1; r->vida = 4; r->activo = 1;
}

static int dentro(int32_t px, int32_t py, int32_t cx, int32_t cy, int32_t r)
{
    return px >= cx - r && px < cx + r && py >= cy - r && py < cy + r;
}

/* ¿la caja de SERA toca el cuadrado de lado 2r centrado en (cx, cy)? */
static int toca_jugador(const Jugador *j, int32_t cx, int32_t cy, int32_t r)
{
    int32_t x = a_px(j->x), y = a_px(j->y), h = jugador_alto(j);
    return x + J_ANCHO / 2 > cx - r && x - J_ANCHO / 2 < cx + r && y > cy - r && y - h < cy + r;
}

void mundo_paso(Mundo *m, uint8_t b)
{
    Jugador *j = &m->j;
    Rastreador *r = &m->ras;
    m->t++;
    jugador_paso(j, &m->sala, b);
    if (m->sala_id != SALA_PRUEBA) return;

    /* blancos */
    for (int i = 0; i < BLANCOS; i++) {
        Blanco *bl = &m->blanco[i];
        if (bl->golpe) bl->golpe--;
        if (!bl->vida) { if (!--bl->reaparece) bl->vida = 3; continue; }
        for (int k = 0; k < CHISPA_MAX; k++) {
            Chispa *c = &j->chispa[k];
            if (c->vida && dentro(a_px(c->x), a_px(c->y), bl->x, bl->y, 8)) {
                c->vida = 0; bl->golpe = 6;
                if (!--bl->vida) bl->reaparece = 120;
            }
        }
    }

    /* rastreador: va y viene; los disparos lo rompen; reaparece a los 4 s */
    r->activo = m->con_rastreador;
    if (r->activo) {
        if (r->golpe) r->golpe--;
        if (!r->vida) { if (!--r->reaparece) { r->vida = 4; r->x = (int32_t)r->x0 * SUB; r->dir = 1; } }
        else {
            r->x += r->dir * SUB;
            if (a_px(r->x) >= r->x1) r->dir = -1;
            if (a_px(r->x) <= r->x0) r->dir = 1;
            int32_t rx = a_px(r->x), ry = r->y + ((m->t >> 3) & 1);
            for (int k = 0; k < CHISPA_MAX; k++) {
                Chispa *c = &j->chispa[k];
                if (c->vida && dentro(a_px(c->x), a_px(c->y), rx, ry, 8)) {
                    c->vida = 0; r->golpe = 6;
                    if (!--r->vida) { r->reaparece = 240; break; }
                }
            }
            if (r->vida && toca_jugador(j, rx, ry, 7)) {
                if (j->estado == E_SOLO || j->estado == E_DESACOPLE) {
                    /* golpea al cuerpo solo: la barra baja de golpe (menos con Guardia) */
                    if (!j->invuln) {
                        uint16_t q = aj.guardia ? 20 : 60;
                        j->barra = j->barra > q ? j->barra - q : 0;
                        j->invuln = 30;
                    }
                } else jugador_dano(j, 12, r->x);
            }
            /* Guardia II: el cuerpo solo dispara a lo que se acerca */
            if (aj.guardia >= 2 && j->estado == E_SOLO && !j->dron.volviendo) {
                int32_t dx = rx - a_px(j->x), dy = ry - (a_px(j->y) - 30);
                if (dx < 0) dx = -dx;
                if (dy < 0) dy = -dy;
                if (dx < 144 && dy < 64) jugador_torreta(j, rx, ry);
            }
        }
    }

    /* piso eléctrico: quema a quien lo pise (la esfera y la barrida también) */
    if (j->en_suelo && a_px(j->y) >= PISO_Y - 1) {
        int32_t x = a_px(j->x);
        if (x + J_ANCHO / 2 > ELECTRICO_X0 && x - J_ANCHO / 2 < ELECTRICO_X1) {
            int32_t centro = (ELECTRICO_X0 + ELECTRICO_X1) / 2;
            jugador_dano(j, 8, (int32_t)(x < centro ? x + 40 : x - 40) * SUB);
            if (j->estado == E_GOLPE) j->vy = -3 * SUB;   /* salta del susto */
        }
    }
}
