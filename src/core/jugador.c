#include "core/jugador.h"

void jugador_init(Jugador *j, int32_t px, int32_t py)
{
    uint8_t *p = (uint8_t *)j;
    for (unsigned i = 0; i < sizeof(*j); i++) p[i] = 0;
    j->x = px * SUB; j->y = py * SUB;
}

/* ¿Choca una caja de alto h con los pies en (x, y) (en píxeles)? */
static int choca(const Sala *s, int32_t x, int32_t y, int32_t h)
{
    int32_t x0 = x - J_ANCHO / 2, x1 = x + J_ANCHO / 2 - 1;
    int32_t y0 = y - h, y1 = y - 1;
    for (int32_t yy = y0; ; yy += 8) {
        if (yy > y1) yy = y1;
        if (sala_solida(s, x0, yy) || sala_solida(s, x1, yy) || sala_solida(s, x, yy)) return 1;
        if (yy == y1) break;
    }
    return 0;
}

static int32_t alto(const Jugador *j) { return j->agachado ? J_ALTO_AGA : J_ALTO; }

static void mover_x(Jugador *j, const Sala *s)
{
    int32_t nx = j->x + j->vx, h = alto(j);
    int32_t px = a_px(nx), py = a_px(j->y);
    if (!choca(s, px, py, h)) { j->x = nx; return; }
    int32_t paso = j->vx > 0 ? 1 : -1, cx = a_px(j->x);
    while (cx != px && !choca(s, cx + paso, py, h)) cx += paso;
    j->x = (cx << 8) | (j->vx > 0 ? 0xFF : 0);
    j->vx = 0;
}

static void mover_y(Jugador *j, const Sala *s)
{
    int32_t ny = j->y + j->vy, h = alto(j);
    int32_t px = a_px(j->x), py = a_px(ny);
    j->en_suelo = 0;
    if (!choca(s, px, py, h)) {
        j->y = ny;
        if (j->vy >= 0 && choca(s, px, a_px(j->y) + 1, h)) j->en_suelo = 1;
        return;
    }
    int32_t paso = j->vy > 0 ? 1 : -1, cy = a_px(j->y);
    while (cy != py && !choca(s, px, cy + paso, h)) cy += paso;
    if (j->vy > 0) { j->en_suelo = 1; j->y = (cy << 8) | 0xFF; }
    else j->y = cy << 8;
    j->vy = 0;
}

/* Elige la animación y el cuadro según el estado (también fija desde dónde sale el disparo). */
static void animar(Jugador *j)
{
    uint8_t a, c = 0;
    uint8_t tiro = j->pose_tiro > 0;
    if (j->giro) { a = ANIM_DERRAPE; c = j->giro > J_GIRO / 2 ? 0 : 1; }
    else if (!j->en_suelo) {
        if (j->apunta == DIR_ARRIBA) a = ANIM_APUNTA_ARRIBA;
        else if (j->apunta == DIR_DIAG_ARR) a = ANIM_APUNTA_DIAG_ARR;
        else if (j->apunta == DIR_DIAG_ABA) a = ANIM_APUNTA_DIAG_ABA;
        else if (tiro) a = ANIM_APUNTA;
        else { a = j->vy < 0 ? ANIM_SUBE : ANIM_CAE; c = (j->t >> 3) & 1; }
    }
    else if (j->agachado) a = tiro ? ANIM_AGACHADO_APUNTA : ANIM_AGACHADO;
    else if (j->vx) {
        if (j->apunta == DIR_DIAG_ARR) a = ANIM_CORRE_DIAG_ARR;
        else if (j->apunta == DIR_DIAG_ABA) a = ANIM_CORRE_DIAG_ABA;
        else if (tiro) a = ANIM_CORRE_APUNTA;
        else if (j->vx > J_VCAMINA || j->vx < -J_VCAMINA) a = ANIM_CORRE;
        else a = ANIM_CAMINA;
        /* la zancada sigue al suelo: un cuadro cada 8 px corriendo, cada 4 px caminando */
        c = (a == ANIM_CAMINA ? (j->dist >> 10) : (j->dist >> 11)) & 7;
    }
    else if (j->aterriza && !tiro && j->apunta == DIR_ADELANTE) a = ANIM_ATERRIZA;
    else {
        if (j->apunta == DIR_ARRIBA) a = ANIM_APUNTA_ARRIBA;
        else if (j->apunta == DIR_DIAG_ARR) a = ANIM_APUNTA_DIAG_ARR;
        else if (j->apunta == DIR_DIAG_ABA) a = ANIM_APUNTA_DIAG_ABA;
        else if (tiro) a = ANIM_APUNTA;
        else { a = ANIM_QUIETO; c = (j->t >> 4) & 3; }
    }
    if (c >= sera_cuadros[a]) c = 0;
    j->anim = a; j->cuadro = c;
}

static void disparar(Jugador *j)
{
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (c->vida) continue;
        int16_t dx, dy;
        switch (j->apunta) {
        case DIR_ARRIBA:   dx = 0;           dy = -CHISPA_VEL;  break;
        case DIR_DIAG_ARR: dx = CHISPA_DIAG; dy = -CHISPA_DIAG; break;
        case DIR_DIAG_ABA: dx = CHISPA_DIAG; dy = CHISPA_DIAG;  break;
        default:           dx = CHISPA_VEL;  dy = 0;            break;
        }
        int32_t mx = sera_mano[j->anim][j->cuadro][0], my = sera_mano[j->anim][j->cuadro][1];
        if (j->mira_izq) { dx = -dx; mx = -mx; }
        c->vx = dx; c->vy = dy;
        c->x = j->x + mx * SUB + dx / 2;           /* sale un poco delante de la mano */
        c->y = j->y + my * SUB + dy / 2;
        c->vida = CHISPA_VIDA;
        j->recarga = 10;
        return;
    }
}

void jugador_paso(Jugador *j, const Sala *s, uint8_t b)
{
    uint8_t nuevo = b & ~j->prev;
    uint8_t horiz = b & (BTN_IZQ | BTN_DER);
    j->prev = b;
    j->t++;

    /* agacharse: abajo en el suelo sin dirección; se levanta si hay lugar arriba */
    if (j->en_suelo && (b & BTN_ABAJO) && !horiz) j->agachado = 1;
    else if (j->agachado && !choca(s, a_px(j->x), a_px(j->y), J_ALTO)) j->agachado = 0;

    /* girar en el suelo cuando cambia la dirección */
    uint8_t izq = j->mira_izq;
    if (b & BTN_IZQ) izq = 1; else if (b & BTN_DER) izq = 0;
    if (izq != j->mira_izq) { j->mira_izq = izq; if (j->en_suelo) j->giro = J_GIRO; }
    if (j->giro) j->giro--;
    if (j->aterriza) j->aterriza--;

    /* caminar (agachado no camina) */
    /* caminar; tras J_ARRANQUE cuadros en la misma dirección echa a correr */
    if (horiz && !j->agachado && !j->giro) { if (j->arranque < 255) j->arranque++; }
    else if (j->en_suelo) j->arranque = 0;
    if (horiz && !j->agachado) {
        int16_t vmax = j->arranque >= J_ARRANQUE ? J_VMAX : J_VCAMINA;
        if (b & BTN_IZQ) { j->vx -= J_ACEL; if (j->vx < -vmax) j->vx = j->vx < -vmax - J_FRENO ? j->vx + J_FRENO : -vmax; }
        else             { j->vx += J_ACEL; if (j->vx >  vmax) j->vx = j->vx >  vmax + J_FRENO ? j->vx - J_FRENO :  vmax; }
    }
    else if (j->vx > 0) { j->vx -= J_FRENO; if (j->vx < 0) j->vx = 0; }
    else if (j->vx < 0) { j->vx += J_FRENO; if (j->vx > 0) j->vx = 0; }

    /* apuntar */
    if (b & BTN_ARRIBA) j->apunta = horiz ? DIR_DIAG_ARR : DIR_ARRIBA;
    else if ((b & BTN_ABAJO) && (horiz || !j->en_suelo)) j->apunta = DIR_DIAG_ABA;
    else j->apunta = DIR_ADELANTE;

    /* saltar: alto variable según cuánto se sostiene el botón */
    if ((nuevo & BTN_SALTO) && j->en_suelo) { j->vy = -J_SALTO; j->en_suelo = 0; j->agachado = 0; j->giro = 0; }
    if (!(b & BTN_SALTO) && j->vy < -J_CORTE) j->vy = -J_CORTE;

    j->vy += J_GRAV;
    if (j->vy > J_CAIDA) j->vy = J_CAIDA;

    int32_t x0 = j->x;
    uint8_t estaba = j->en_suelo;
    int16_t vy0 = j->vy;
    mover_x(j, s);
    mover_y(j, s);
    if (!estaba && j->en_suelo && vy0 >= 4 * SUB) j->aterriza = J_ATERRIZA;
    int32_t d = j->x - x0;
    j->dist += (uint16_t)(d < 0 ? -d : d);

    /* Chispa */
    if (j->recarga) j->recarga--;
    if (j->pose_tiro) j->pose_tiro--;
    if ((nuevo & BTN_DISPARO) && !j->recarga) { j->pose_tiro = J_POSE_TIRO; j->giro = 0; animar(j); disparar(j); }
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (!c->vida) continue;
        c->x += c->vx; c->y += c->vy;
        c->vida--;
        if (sala_solida(s, a_px(c->x), a_px(c->y))) c->vida = 0;
    }
    animar(j);
}
