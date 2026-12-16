#include "core/jugador.h"

void jugador_init(Jugador *j, int32_t px, int32_t py)
{
    uint8_t *p = (uint8_t *)j;
    for (unsigned i = 0; i < sizeof(*j); i++) p[i] = 0;
    j->x = px * SUB; j->y = py * SUB;
}

/* ¿Choca la caja del jugador si sus pies están en (x, y) (en píxeles)? */
static int choca(const Sala *s, int32_t x, int32_t y)
{
    int32_t x0 = x - J_ANCHO / 2, x1 = x + J_ANCHO / 2 - 1;
    int32_t y0 = y - J_ALTO, y1 = y - 1;
    for (int32_t yy = y0; ; yy += 8) {
        if (yy > y1) yy = y1;
        if (sala_solida(s, x0, yy) || sala_solida(s, x1, yy)) return 1;
        if (J_ANCHO > 8 && sala_solida(s, x, yy)) return 1;
        if (yy == y1) break;
    }
    return 0;
}

static void mover_x(Jugador *j, const Sala *s)
{
    int32_t nx = j->x + j->vx;
    int32_t px = a_px(nx), py = a_px(j->y);
    if (!choca(s, px, py)) { j->x = nx; return; }
    /* acercarse píxel a píxel hasta tocar */
    int32_t paso = j->vx > 0 ? 1 : -1, cx = a_px(j->x);
    while (cx != px && !choca(s, cx + paso, py)) cx += paso;
    j->x = (cx << 8) | (j->vx > 0 ? 0xFF : 0);
    j->vx = 0;
}

static void mover_y(Jugador *j, const Sala *s)
{
    int32_t ny = j->y + j->vy;
    int32_t px = a_px(j->x), py = a_px(ny);
    j->en_suelo = 0;
    if (!choca(s, px, py)) {
        j->y = ny;
        if (j->vy >= 0 && choca(s, px, a_px(j->y) + 1)) j->en_suelo = 1;
        return;
    }
    int32_t paso = j->vy > 0 ? 1 : -1, cy = a_px(j->y);
    while (cy != py && !choca(s, px, cy + paso)) cy += paso;
    if (j->vy > 0) { j->en_suelo = 1; j->y = (cy << 8) | 0xFF; }
    else j->y = cy << 8;
    j->vy = 0;
}

static void disparar(Jugador *j)
{
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (c->vida) continue;
        c->vx = j->mira_izq ? -CHISPA_VEL : CHISPA_VEL;
        c->x = j->x + (j->mira_izq ? -14 : 14) * SUB;
        c->y = j->y - 29 * SUB;
        c->vida = CHISPA_VIDA;
        j->recarga = 10;
        return;
    }
}

void jugador_paso(Jugador *j, const Sala *s, uint8_t b)
{
    uint8_t nuevo = b & ~j->prev;
    j->prev = b;

    /* caminar */
    if (b & BTN_IZQ)      { j->vx -= J_ACEL; if (j->vx < -J_VMAX) j->vx = -J_VMAX; j->mira_izq = 1; }
    else if (b & BTN_DER) { j->vx += J_ACEL; if (j->vx >  J_VMAX) j->vx =  J_VMAX; j->mira_izq = 0; }
    else if (j->vx > 0)   { j->vx -= J_FRENO; if (j->vx < 0) j->vx = 0; }
    else if (j->vx < 0)   { j->vx += J_FRENO; if (j->vx > 0) j->vx = 0; }

    /* saltar: alto variable según cuánto se sostiene el botón */
    if ((nuevo & BTN_SALTO) && j->en_suelo) { j->vy = -J_SALTO; j->en_suelo = 0; }
    if (!(b & BTN_SALTO) && j->vy < -J_CORTE) j->vy = -J_CORTE;

    j->vy += J_GRAV;
    if (j->vy > J_CAIDA) j->vy = J_CAIDA;

    mover_x(j, s);
    mover_y(j, s);

    /* Chispa */
    if (j->recarga) j->recarga--;
    if ((nuevo & BTN_DISPARO) && !j->recarga) disparar(j);
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (!c->vida) continue;
        c->x += c->vx;
        c->vida--;
        if (sala_solida(s, a_px(c->x), a_px(c->y))) c->vida = 0;
    }

    j->anim = !j->en_suelo ? ANIM_SALTA : (j->vx ? ANIM_CAMINA : ANIM_QUIETO);
}
