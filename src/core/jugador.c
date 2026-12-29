/* SERA: máquina de estados del maniquí. Cada estado tiene su función de paso; la física (gravedad y choques con la
 * sala) es común. Todo escrito para Manikin, con valores afinados probando en el emulador. */
#include "core/jugador.h"

Ajustes aj;

void ajustes_defecto(Ajustes *a)
{
    a->mejoras = M_TODAS & ~(M_LASTRE | M_REFRIG);   /* los trajes se prueban en la sala de líquidos */
    a->guardia = 0;
    a->vcamina = 512;       /* 2 px/cuadro (todo creció 4/3 con SERA) */
    a->vcorre = 853;        /* 3.33 */
    a->salto = 1867;        /* ~107 px de alto */
    a->grav = 64;           /* 0.25 px/cuadro^2 */
    a->vdash = 1707;        /* 6.67 */
    a->autonomia = 180;     /* 3 s */
}

static void limpiar(void *p, unsigned n) { uint8_t *b = p; while (n--) *b++ = 0; }

void jugador_init(Jugador *j, int32_t px, int32_t py)
{
    limpiar(j, sizeof(*j));
    j->x = j->x0 = px * SUB; j->y = j->y0 = py * SUB;
    j->energia = ENERGIA_MAX;
    j->t_abajo = j->t_salto = j->t_izq = j->t_der = 0x8000;
    j->meta = 255;
}

static int tiene(uint16_t m) { return (aj.mejoras & m) != 0; }

static int16_t caida_max = J_CAIDA;

/* ¿Choca una caja de alto h con los pies en (x, y) (en píxeles)? */
static int choca(const Sala *s, int32_t x, int32_t y, int32_t h)
{
    int32_t x0 = x - J_ANCHO / 2, x1 = x + J_ANCHO / 2 - 1;
    int32_t y0 = y - h, y1 = y - 1;
    if (sala_caja(s, x0, y0, x1, y1)) return 1;
    /* puertas cerradas */
    for (int i = 0; i < s->n_bloq; i++) {
        const Bloqueo *b = &s->bloq[i];
        if (x1 >= b->x0 && x0 < b->x1 && y1 >= b->y0 && y0 < b->y1) return 1;
    }
    return 0;
}

/* Hasta dónde llega un borde de la caja yendo de a hacia b (el paso entero choca). Todo lo sólido está en la cuadrícula
 * de 8 px: después del primer píxel (por si ya estaba encajada) solo puede chocar al cruzar una línea, y ahí se prueba. */
#define ACERCAR(a, b, borde, prueba) do { \
    if ((b) > (a)) while ((a) != (b) && !prueba((a) + 1)) { \
        (a)++; (a) += -((a) + (borde)) & 7; \
        if ((a) > (b)) (a) = (b); \
    } else while ((a) != (b) && !prueba((a) - 1)) { \
        (a)--; (a) -= ((a) + (borde)) & 7; \
        if ((a) < (b)) (a) = (b); \
    } \
} while (0)

int32_t jugador_alto(const Jugador *j)
{
    switch (j->estado) {
    case E_BARRIDA: return J_ALTO_BAR;
    case E_BOLA: return J_ALTO_BOLA;
    case E_COLGADO: return J_COLGADO;
    default: return j->agachado ? J_ALTO_AGA : J_ALTO;
    }
}

static int cabe(const Sala *s, const Jugador *j, int32_t h) { return !choca(s, a_px(j->x), a_px(j->y), h); }

static void mover_x(Jugador *j, const Sala *s)
{
    int32_t nx = j->x + j->vx, h = jugador_alto(j);
    int32_t px = a_px(nx), py = a_px(j->y);
    j->choco = 0;
    if (!choca(s, px, py, h)) { j->x = nx; return; }
    int32_t cx = a_px(j->x);
#define EN_X(v) choca(s, v, py, h)
    if (px - cx != 1 && px - cx != -1)          /* a un píxel ya se sabe que choca */
    ACERCAR(cx, px, j->vx > 0 ? J_ANCHO / 2 : -(J_ANCHO / 2), EN_X);
    j->x = (cx << 8) | (j->vx > 0 ? 0xFF : 0);
    j->choco = j->vx > 0 ? 1 : 2;
    j->vx = 0;
}

static void mover_y(Jugador *j, const Sala *s)
{
    int32_t ny = j->y + j->vy, h = jugador_alto(j);
    int32_t px = a_px(j->x), py = a_px(ny);
    j->en_suelo = 0;
    if (!choca(s, px, py, h)) {
        j->y = ny;
        if (j->vy >= 0 && choca(s, px, a_px(j->y) + 1, h)) j->en_suelo = 1;
        return;
    }
    int32_t cy = a_px(j->y);
#define EN_Y(v) choca(s, px, v, h)
    if (py - cy != 1 && py - cy != -1)          /* parada en el piso, la gravedad la baja un píxel en cada cuadro */
    ACERCAR(cy, py, j->vy > 0 ? 0 : -h, EN_Y);
    if (j->vy > 0) { j->en_suelo = 1; j->y = (cy << 8) | 0xFF; }
    else j->y = cy << 8;
    j->vy = 0;
}

/* el piso inclinado: la caja se apoya en su esquina de arriba. Subiendo, la rampa empuja los pies; bajando, los pies no se
 * despegan (si venía pisando) y no hay saltitos. La cuadrícula nunca queda por encima de la pendiente (tools/largo/rampa.py) */
static void rampa(Jugador *j, const Sala *s, uint8_t pisaba)
{
    int16_t largo = s->ram_x1 - s->ram_x0, alto = s->ram_y1 - s->ram_y0;
    int16_t d = (int16_t)a_px(j->x) - s->ram_x0;
    d = alto > 0 ? d - J_ANCHO / 2 : largo - d - J_ANCHO / 2;     /* desde la punta alta */
    if (d < 0 || d > largo) return;
    int32_t y = (alto > 0 ? s->ram_y0 : s->ram_y1) + (int16_t)((int32_t)d * (alto > 0 ? alto : -alto) / largo);
    int32_t py = a_px(j->y);
    if (py < y && !(pisaba && j->vy >= 0 && y - py <= J_PEGA)) return;
    j->y = (y << 8) | 0xFF;
    if (j->vy >= 0) { j->vy = 0; j->en_suelo = 1; }
}

/* gravedad, movimiento y aterrizaje */
static void fisica(Jugador *j, const Sala *s, int gravedad)
{
    if (gravedad) {
        j->vy += aj.grav;
        if (j->vy > caida_max) {            /* al entrar a un líquido cayendo rápido, frena de a poco */
            j->vy -= aj.grav * 3;
            if (j->vy < caida_max) j->vy = caida_max;
        }
    }
    int32_t x0 = j->x;
    uint8_t estaba = j->en_suelo;
    int16_t vy0 = j->vy;
    mover_x(j, s);
    mover_y(j, s);
    if (s->ram_x1) rampa(j, s, estaba);
    if (!estaba && j->en_suelo && vy0 >= J_PESADO && j->estado == E_NORMAL) j->aterriza = J_ATERRIZA;
    if (j->en_suelo) j->dash_usado = j->doble_usado = 0;
    int32_t d = j->x - x0;
    j->dist += (uint16_t)(d < 0 ? -d : d);
}

static void cambiar(Jugador *j, uint8_t e) { j->estado = e; j->t_estado = 0; j->gira_aire = 0; }

/* salto giratorio (regla aprobada por Edwin el 17 dic): todo salto en movimiento, caminando o corriendo, sale en
 * ovillo; solo el salto desde quieta sale sentada. La pose de un disparo hecho en el suelo no pasa al aire: el giro
 * solo lo corta un disparo nuevo en el aire o apuntar (mantener A sostenido no lo corta). */
static void quizas_girar(Jugador *j)
{
    j->gira_aire = j->vx != 0;
    if (j->gira_aire) j->pose_tiro = 0;
}

/* frena hacia 0 */
static void frenar(Jugador *j, int16_t f)
{
    if (j->vx > 0) { j->vx -= f; if (j->vx < 0) j->vx = 0; }
    else if (j->vx < 0) { j->vx += f; if (j->vx > 0) j->vx = 0; }
}

/* acelera hacia +-vmax según los botones; por encima de vmax baja de a poco (sirve después del overclock) */
static void acelerar(Jugador *j, uint8_t b, int16_t vmax)
{
    if (b & BTN_IZQ) { j->vx -= J_ACEL; if (j->vx < -vmax) j->vx = j->vx < -vmax - J_FRENO ? j->vx + J_FRENO : -vmax; }
    else if (b & BTN_DER) { j->vx += J_ACEL; if (j->vx > vmax) j->vx = j->vx > vmax + J_FRENO ? j->vx - J_FRENO : vmax; }
    else frenar(j, J_FRENO);
}

static int16_t dir(const Jugador *j) { return j->mira_izq ? -1 : 1; }

/* --- disparos -------------------------------------------------------------------------------------------------- */
static Chispa *chispa_libre(Jugador *j)
{
    for (int i = 0; i < CHISPA_MAX; i++) if (!j->chispa[i].vida) return &j->chispa[i];
    return 0;
}

static void lanzar(Jugador *j, Chispa *c, int16_t dx, int16_t dy, uint8_t del_cuerpo)
{
    int32_t mx = sera_mano[j->anim][j->cuadro][0], my = sera_mano[j->anim][j->cuadro][1];
    if (j->mira_izq) { dx = -dx; mx = -mx; }
    c->vx = dx; c->vy = dy;
    c->x = j->x + mx * SUB + dx / 2;           /* sale un poco delante de la boca del cañón */
    c->y = j->y + my * SUB + dy / 2;
    c->vida = CHISPA_VIDA;
    c->del_cuerpo = del_cuerpo;
}

static void animar(Jugador *j);

static void disparar(Jugador *j)
{
    Chispa *c = chispa_libre(j);
    if (!c) return;
    int16_t dx, dy;
    switch (j->apunta) {
    case DIR_ARRIBA:   dx = 0;           dy = -CHISPA_VEL;  break;
    case DIR_DIAG_ARR: dx = CHISPA_DIAG; dy = -CHISPA_DIAG; break;
    case DIR_DIAG_ABA: dx = CHISPA_DIAG; dy = CHISPA_DIAG;  break;
    case DIR_ABAJO:    dx = 0;           dy = CHISPA_VEL;   break;
    default:           dx = CHISPA_VEL;  dy = 0;            break;
    }
    j->pose_tiro = J_POSE_TIRO; j->giro = 0; j->aterriza = 0;
    animar(j);                                 /* la pose de tiro define de dónde sale */
    lanzar(j, c, dx, dy, 0);
    j->recarga = 10; j->retro = J_RETRO;      /* después: la bala sale de la boca en reposo */
}

int jugador_torreta(Jugador *j, int32_t px, int32_t py)
{
    if (j->estado != E_SOLO || j->recarga) return 0;
    Chispa *c = chispa_libre(j);
    if (!c) return 0;
    j->mira_izq = px < a_px(j->x);
    j->pose_tiro = J_POSE_TIRO;
    animar(j);
    int32_t mx = a_px(j->x) + (j->mira_izq ? -1 : 1) * sera_mano[j->anim][j->cuadro][0];
    int32_t my = a_px(j->y) + sera_mano[j->anim][j->cuadro][1];
    /* apunta derecho o un poco hacia arriba/abajo según dónde está el blanco */
    int32_t ddy = py - my, ddx = px - mx; if (ddx < 0) ddx = -ddx;
    int16_t vy = 0, vx = CHISPA_VEL;
    if (ddy * 2 < -ddx) { vx = CHISPA_DIAG; vy = -CHISPA_DIAG; }
    else if (ddy * 2 > ddx) { vx = CHISPA_DIAG; vy = CHISPA_DIAG; }
    lanzar(j, c, vx, vy, 1);
    j->recarga = 24;
    return 1;
}

static void chispas_paso(Jugador *j, const Sala *s)
{
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (!c->vida) continue;
        c->x += c->vx; c->y += c->vy;
        c->vida--;
        if (sala_solida(s, a_px(c->x), a_px(c->y))) c->vida = 0;
    }
}

/* --- daño ------------------------------------------------------------------------------------------------------ */
void jugador_dano(Jugador *j, uint8_t cantidad, int32_t desde_x)
{
    if (j->invuln || j->estado == E_APAGADO) return;
    j->energia = j->energia > cantidad ? j->energia - cantidad : 0;
    j->invuln = J_INVULN;
    if (!j->energia) {
        j->dron.activo = 0;
        cambiar(j, E_APAGADO); j->vx = 0; j->agachado = 0;
        return;
    }
    /* el cuerpo solo, la esfera, la barrida y SERA colgada no salen despedidos */
    if (j->estado != E_NORMAL && j->estado != E_DASH) return;
    int16_t lado = desde_x > j->x ? -1 : 1;
    j->vx = lado * 683; j->vy = -683; j->en_suelo = 0;
    j->mira_izq = lado > 0;
    j->agachado = 0;
    cambiar(j, E_GOLPE);
}

/* --- estados --------------------------------------------------------------------------------------------------- */
/* ¿hay pared a J_REBOTE_DIST px o menos del lado indicado (1 = derecha, 2 = izquierda)? */
static int pared_cerca(const Jugador *j, const Sala *s, uint8_t lado)
{
    int32_t px = a_px(j->x), py = a_px(j->y);
    for (int d = 1; d <= J_REBOTE_DIST; d++)
        if (choca(s, px + (lado == 1 ? d : -d), py, J_ALTO)) return 1;
    return 0;
}

/* Rebote en la pared: solo girando en el aire. Como el clásico: junto a la pared se pulsa la dirección contraria
 * y el salto a la vez (con J_REBOTE_VENT cuadros de margen entre uno y otro). */
static int rebote(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    if (!j->gira_aire || j->en_suelo || !tiene(M_ADHERENTES)) return 0;
    if (!(nuevo & (BTN_SALTO | BTN_IZQ | BTN_DER)) || !(b & BTN_SALTO)) return 0;
    if ((uint16_t)(j->t - j->t_salto) > J_REBOTE_VENT) return 0;
    for (uint8_t lado = 1; lado <= 2; lado++) {        /* lado de la pared; hay que alejarse hacia el otro */
        uint8_t lejos = lado == 1 ? BTN_IZQ : BTN_DER;
        uint16_t t_lejos = lado == 1 ? j->t_izq : j->t_der;
        if (!(b & lejos) || (uint16_t)(j->t - t_lejos) > J_REBOTE_VENT) continue;
        if (!pared_cerca(j, s, lado)) continue;
        j->mira_izq = lado == 1;
        j->vx = dir(j) * aj.vcorre; j->vy = -aj.salto * 7 / 8;
        j->bloqueo = J_PARED_BLOQ; j->arranque = J_ARRANQUE; j->giro = 0;
        j->gira_aire = 1;                               /* sigue girando */
        j->doble_usado = 0;                             /* el rebote devuelve el doble salto */
        return 1;
    }
    return 0;
}

/* Doble salto (mejora): solo durante el salto giratorio, pulsando el salto justo cuando SERA deja de subir y
 * empieza a caer (de J_DOBLE_ANTES cuadros antes del punto más alto a J_DOBLE_DESPUES después). Uno por salto. */
static int doble_salto(Jugador *j, uint8_t nuevo)
{
    if (!(nuevo & BTN_SALTO) || !j->gira_aire || j->en_suelo || j->doble_usado || !tiene(M_DOBLE)) return 0;
    if (j->vy < -aj.grav * J_DOBLE_ANTES || j->vy > aj.grav * J_DOBLE_DESPUES) return 0;
    j->vy = -aj.salto * 7 / 8;
    j->doble_usado = 1;
    return 1;
}

static void empezar_desacople(Jugador *j)
{
    j->vx = 0; j->agachado = 0;
    cambiar(j, E_DESACOPLE);
    j->barra_max = aj.guardia == 0 ? aj.autonomia : aj.guardia == 1 ? aj.autonomia * 2 : aj.autonomia * 7 / 2;
    j->barra = j->barra_max;
    j->alcance = aj.guardia == 0 ? 128 : aj.guardia == 1 ? 260 : 400;
}

/* ¿SERA tiene la mejora de esta habilidad? */
static int habilidad_lista(uint8_t h)
{
    if (h == HAB_DRON) return tiene(M_DESACOPLE);
    return h == HAB_NINGUNA;
}

static void paso_normal(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    uint8_t b0 = b;                              /* los botones de verdad, aunque haya bloqueo */
    uint8_t horiz = b & (BTN_IZQ | BTN_DER);
    if (j->bloqueo) { j->bloqueo--; horiz = 0; b &= ~(BTN_IZQ | BTN_DER); }

    /* C: pasa a la siguiente habilidad que SERA tenga (NINGUNA siempre está: A dispara la Chispa) */
    if (nuevo & BTN_ESP) {
        do j->habilidad = (j->habilidad + 1) % HAB_TOTAL;
        while (!habilidad_lista(j->habilidad));
    }
    /* A con una habilidad elegida la usa */
    if ((nuevo & BTN_DISPARO) && j->habilidad == HAB_DRON && j->en_suelo && tiene(M_DESACOPLE)) {
        empezar_desacople(j); return;
    }
    uint8_t corriendo = j->en_suelo && horiz && j->arranque >= J_ARRANQUE && !j->agachado;
    /* barrida: abajo mientras corre */
    if ((nuevo & BTN_ABAJO) && corriendo && tiene(M_BARRIDA)) {
        j->agachado = 0; cambiar(j, E_BARRIDA); j->vx = dir(j) * J_BARRIDA_V0; return;
    }
    /* overclock: sale solo tras correr un rato con A sostenido, como un turbo */
    if (corriendo && (b & BTN_DISPARO) && j->arranque >= J_TURBO && !j->giro && tiene(M_OVERCLOCK)) {
        j->agachado = 0; j->giro = 0; j->vy = 0;
        cambiar(j, E_DASH); return;
    }

    /* dos toques de abajo en el suelo cierran la esfera */
    if ((nuevo & BTN_ABAJO) && j->en_suelo && !horiz) {
        if ((uint16_t)(j->t - j->t_abajo) <= J_DOBLE_ABAJO && tiene(M_ESFERA)) {
            j->agachado = 0; j->vx = 0; cambiar(j, E_BOLA); j->t_abajo = j->t - 0x8000; return;
        }
        j->t_abajo = j->t;
    }

    /* agacharse: abajo en el suelo sin dirección; se levanta si hay lugar arriba */
    if (j->en_suelo && (b & BTN_ABAJO) && !horiz) j->agachado = 1;
    else if (j->agachado && cabe(s, j, J_ALTO)) j->agachado = 0;

    /* girar en el suelo cuando cambia la dirección */
    uint8_t izq = j->mira_izq;
    if (b & BTN_IZQ) izq = 1; else if (b & BTN_DER) izq = 0;
    if (izq != j->mira_izq) { j->mira_izq = izq; if (j->en_suelo && !j->agachado) j->giro = J_GIRO; }
    if (j->giro) j->giro--;
    if (j->aterriza) j->aterriza--;

    /* caminar; con A sostenido, tras J_ARRANQUE cuadros echa a correr (como en los juegos de plataformas clásicos) */
    if (horiz && !j->agachado && !j->giro && (b0 & BTN_DISPARO)) { if (j->arranque < 255) j->arranque++; }
    else if (j->en_suelo && !(nuevo & BTN_SALTO)) j->arranque = 0;   /* al saltar se conserva el impulso */
    if (j->agachado) frenar(j, J_FRENO);
    else if (horiz || j->en_suelo || j->vx == 0) acelerar(j, b, j->arranque >= J_ARRANQUE ? aj.vcorre : aj.vcamina);

    /* apuntar */
    if (b & BTN_ARRIBA) j->apunta = horiz ? DIR_DIAG_ARR : DIR_ARRIBA;
    else if ((b & BTN_ABAJO) && !j->en_suelo) j->apunta = horiz ? DIR_DIAG_ABA : DIR_ABAJO;
    else if ((b & BTN_ABAJO) && horiz) j->apunta = DIR_DIAG_ABA;
    else j->apunta = DIR_ADELANTE;

    /* saltar: alto variable según cuánto se sostiene el botón */
    if ((nuevo & BTN_SALTO) && j->en_suelo && cabe(s, j, J_ALTO)) {
        j->vy = -aj.salto; j->en_suelo = 0; j->agachado = 0; j->giro = 0; j->aterriza = 0;
        quizas_girar(j);
    }
    if (j->vy >= 0) j->impulso = 0;
    if (!(b & BTN_SALTO) && !j->impulso && j->vy < -J_CORTE) j->vy = -J_CORTE;

    if (!rebote(j, s, b0, nuevo)) doble_salto(j, nuevo);

    fisica(j, s, 1);
    if (j->en_suelo || j->apunta != DIR_ADELANTE) j->gira_aire = 0;

    if ((nuevo & BTN_DISPARO) && j->habilidad == HAB_NINGUNA && !j->recarga && tiene(M_CHISPA)) disparar(j);
}

static void paso_dash(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    j->vx = dir(j) * aj.vdash;
    if (j->en_suelo && (nuevo & BTN_SALTO)) {  /* saltar desde el overclock conserva el impulso */
        j->vy = -aj.salto; j->en_suelo = 0; j->arranque = J_ARRANQUE;
        cambiar(j, E_NORMAL); quizas_girar(j); fisica(j, s, 1); return;
    }
    fisica(j, s, j->en_suelo);
    if (!j->en_suelo) j->vy = 0;               /* en el aire la embestida no cae */
    if (j->choco || j->t_estado >= J_DASH_T) {
        j->vx = j->choco ? 0 : dir(j) * aj.vcorre;
        j->arranque = (b & (BTN_IZQ | BTN_DER)) && (b & BTN_DISPARO) ? J_ARRANQUE : 0;
        cambiar(j, E_NORMAL);
    }
    (void)b;
}

static void paso_barrida(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    /* se puede corregir la dirección mientras está en un hueco */
    if ((b & BTN_IZQ) && !j->mira_izq) { j->mira_izq = 1; j->vx = -j->vx; }
    else if ((b & BTN_DER) && j->mira_izq) { j->mira_izq = 0; j->vx = -j->vx; }
    int16_t v = j->t_estado < J_BARRIDA_T / 2 ? J_BARRIDA_V0
              : J_BARRIDA_V0 - (int32_t)(J_BARRIDA_V0 - J_BARRIDA_V1) * (j->t_estado - J_BARRIDA_T / 2) / (J_BARRIDA_T / 2);
    if (v < J_BARRIDA_V1) v = J_BARRIDA_V1;
    j->vx = dir(j) * v;
    if ((nuevo & BTN_SALTO) && j->en_suelo && cabe(s, j, J_ALTO)) {
        cambiar(j, E_NORMAL); j->vy = -aj.salto; j->en_suelo = 0; j->arranque = J_ARRANQUE; quizas_girar(j);
        fisica(j, s, 1); return;
    }
    fisica(j, s, 1);
    if (j->t_estado >= J_BARRIDA_T || !j->en_suelo || j->choco) {
        if (cabe(s, j, J_ALTO)) { j->vx = j->en_suelo ? dir(j) * aj.vcamina : j->vx; cambiar(j, E_NORMAL); }
        else if (cabe(s, j, J_ALTO_AGA) && j->en_suelo) { j->agachado = 1; j->vx = 0; cambiar(j, E_NORMAL); }
        else if (j->choco && tiene(M_ESFERA)) cambiar(j, E_BOLA);   /* atascada: se cierra */
    }
}

static void paso_bola(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    if (b & BTN_IZQ) j->mira_izq = 1; else if (b & BTN_DER) j->mira_izq = 0;
    acelerar(j, b, aj.vcamina + 171);
    if ((nuevo & BTN_SALTO) && j->en_suelo) { j->vy = -J_BOLA_SALTO; j->en_suelo = 0; }
    fisica(j, s, 1);
    if ((nuevo & BTN_ARRIBA) && j->en_suelo && cabe(s, j, J_ALTO_AGA)) {
        j->agachado = !cabe(s, j, J_ALTO);
        cambiar(j, E_NORMAL);
    }
}

static void paso_dron(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo);

static void paso_solo(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    frenar(j, J_FRENO);
    fisica(j, s, 1);
    if (j->barra) j->barra--;
    if (!j->barra && !j->dron.volviendo) {     /* el cuerpo ya no aguanta: la cabeza vuelve sola */
        j->dron.volviendo = 1; j->dron.conectado = 0;
        j->aviso = AVISO_EXPUESTO;
        uint8_t inv = j->invuln; j->invuln = 0;
        jugador_dano(j, 20, j->x);
        if (j->estado == E_APAGADO) return;
        j->invuln = inv;
    }
    paso_dron(j, s, b, nuevo);
}

/* --- la cabeza dron -------------------------------------------------------------------------------------------- */
static int dron_choca(const Sala *s, int32_t x, int32_t y)
{
    int32_t h = DRON_LADO / 2;
    return sala_solida(s, x - h, y - h) || sala_solida(s, x + h - 1, y - h) ||
           sala_solida(s, x - h, y + h - 1) || sala_solida(s, x + h - 1, y + h - 1);
}

static int32_t cuello_y(const Jugador *j) { return j->y - J_CUELLO * SUB; }

/* distancia aproximada (octógono), en píxeles */
static int32_t dist_aprox(int32_t dx, int32_t dy)
{
    if (dx < 0) dx = -dx;
    if (dy < 0) dy = -dy;
    return dx > dy ? dx + dy * 3 / 8 : dy + dx * 3 / 8;
}

static void paso_dron(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    Dron *d = &j->dron;
    if (d->volviendo) {                        /* vuela directo al cuello, atraviesa lo que haya */
        int32_t dx = j->x - d->x, dy = cuello_y(j) - d->y;
        int32_t n = dist_aprox(dx >> 8, dy >> 8);
        if (n <= 4) { d->x = j->x; d->y = cuello_y(j); cambiar(j, E_ACOPLE); return; }
        d->x += (int32_t)dx * 4 / n; d->y += (int32_t)dy * 4 / n;
        d->mira_izq = dx < 0;
        return;
    }
    if (nuevo & (BTN_DISPARO | BTN_ESP)) { d->volviendo = 1; d->conectado = 0; return; }   /* A o C la traen */

    if (d->conectado) {                         /* enganchada a la toma del techo */
        if (nuevo & BTN_SALTO) {
            int32_t dx = a_px(j->x) - s->toma_x; if (dx < 0) dx = -dx;
            if (dx <= J_CABLE_DX) { cambiar(j, E_ASCENSO); j->vx = j->vy = 0; }
            else j->aviso = AVISO_SIN_TOMA;
        }
        return;
    }

    if (d->vuelta) d->vuelta--;
    else if (nuevo & BTN_SALTO) {               /* vuelta completa: impulso en la dirección que lleva */
        d->vuelta = DRON_VUELTA;
        d->vx = d->vx * 3 / 2; d->vy = d->vy * 3 / 2;
    }
    if (!d->vuelta) {
        int16_t tx = (b & BTN_IZQ) ? -DRON_V : (b & BTN_DER) ? DRON_V : 0;
        int16_t ty = (b & BTN_ARRIBA) ? -DRON_V : (b & BTN_ABAJO) ? DRON_V : 0;
        if (d->vx < tx) { d->vx += DRON_ACEL; if (d->vx > tx) d->vx = tx; }
        else if (d->vx > tx) { d->vx -= DRON_ACEL; if (d->vx < tx) d->vx = tx; }
        if (d->vy < ty) { d->vy += DRON_ACEL; if (d->vy > ty) d->vy = ty; }
        else if (d->vy > ty) { d->vy -= DRON_ACEL; if (d->vy < ty) d->vy = ty; }
        if (tx) d->mira_izq = tx < 0;
    }
    /* mover con choques, un eje por vez */
    int32_t nx = d->x + d->vx;
    if (dron_choca(s, a_px(nx), a_px(d->y))) d->vx = 0; else d->x = nx;
    int32_t ny = d->y + d->vy;
    if (dron_choca(s, a_px(d->x), a_px(ny))) d->vy = 0; else d->y = ny;
    /* alcance: no se aleja del cuello más que j->alcance */
    int32_t dx = a_px(d->x) - a_px(j->x), dy = a_px(d->y) - a_px(cuello_y(j));
    int32_t n = dist_aprox(dx, dy);
    d->al_limite = n >= j->alcance - 12;
    if (n > j->alcance) {
        d->x = j->x + (dx * j->alcance / n) * SUB;
        d->y = cuello_y(j) + (dy * j->alcance / n) * SUB;
        d->vx = d->vy = 0;
        j->aviso = AVISO_LEJOS;
    }
    /* toma del techo: si la cabeza llega debajo, se engancha */
    if (tiene(M_CABLE) && s->toma_y >= 0) {
        int32_t tx = a_px(d->x) - s->toma_x, ty = a_px(d->y) - (s->toma_y + DRON_LADO / 2);
        if (tx >= -14 && tx <= 14 && ty >= -4 && ty <= 16) {
            d->conectado = 1; d->vx = d->vy = 0;
            d->x = (int32_t)s->toma_x * SUB; d->y = (int32_t)(s->toma_y + DRON_LADO / 2) * SUB;
            j->aviso = AVISO_ENGANCHE;
        }
    }
}

static void paso_ascenso(Jugador *j, const Sala *s)
{
    /* el cable tira del cuerpo en línea recta hasta dejar las manos en la toma */
    int32_t tx = (int32_t)s->toma_x * SUB, ty = (int32_t)(s->toma_y + J_COLGADO) * SUB;
    int32_t dx = tx - j->x, dy = ty - j->y;
    int32_t n = dist_aprox(dx >> 8, dy >> 8);
    if (j->barra) j->barra--;
    if (n <= 3) {
        j->x = tx; j->y = ty; j->vx = j->vy = 0;
        j->dron.activo = 0; j->dron.conectado = 0;
        cambiar(j, E_COLGADO);
        return;
    }
    j->x += dx * 5 / 2 / n; j->y += dy * 5 / 2 / n;
    j->en_suelo = 0;
}

static void paso_colgado(Jugador *j, const Sala *s, uint8_t b, uint8_t nuevo)
{
    if (b & BTN_IZQ) { j->mira_izq = 1; j->vx = -J_RIEL_V; }
    else if (b & BTN_DER) { j->mira_izq = 0; j->vx = J_RIEL_V; }
    else j->vx = 0;
    int32_t x = j->x + j->vx, px = a_px(x);
    if (px < s->riel_x0) x = (int32_t)s->riel_x0 * SUB;
    if (px > s->riel_x1) x = (int32_t)s->riel_x1 * SUB;
    int32_t d = x - j->x; j->dist += (uint16_t)(d < 0 ? -d : d);
    j->x = x;
    if (((nuevo & BTN_ABAJO) || (nuevo & BTN_SALTO)) && cabe(s, j, J_ALTO)) {
        cambiar(j, E_NORMAL); j->vy = 0; j->vx = 0; j->en_suelo = 0;
    }
}

static void paso_golpe(Jugador *j, const Sala *s)
{
    frenar(j, 16);
    fisica(j, s, 1);
    if (j->t_estado >= J_GOLPE_T && (j->en_suelo || j->t_estado >= J_GOLPE_T * 2)) cambiar(j, E_NORMAL);
}

static void paso_apagado(Jugador *j, const Sala *s)
{
    frenar(j, J_FRENO);
    fisica(j, s, 1);
    if (j->t_estado >= J_APAGADO_T) {           /* reinicio: vuelve al punto de partida con energía llena */
        int32_t x0 = j->x0, y0 = j->y0;
        Chispa c[CHISPA_MAX];
        for (int i = 0; i < CHISPA_MAX; i++) c[i] = j->chispa[i];
        jugador_init(j, a_px(x0), a_px(y0));
        for (int i = 0; i < CHISPA_MAX; i++) j->chispa[i] = c[i];
        j->invuln = J_INVULN;
    }
}

/* --- animación ------------------------------------------------------------------------------------------------- */
/* La animación va aparte de los estados. Primero se elige el dibujo que corresponde a lo que hace SERA; después, si
 * pasó de un grupo a otro (quieta, andando, en el aire), se intercala una animación de paso (arrancar, frenar,
 * despegar, aterrizar). Las esperas de cada cuadro y qué hacer al terminar vienen de tools/art/sera.py. Caminar,
 * correr, la esfera y el riel avanzan con la distancia, para que los pies no patinen. */
enum { FAM_OTRA = 0, FAM_QUIETA, FAM_ANDA, FAM_AIRE };

static uint8_t paso_entre(const Jugador *j, uint8_t de, uint8_t a_fam, uint8_t a)
{
    if (de == FAM_QUIETA && a_fam == FAM_ANDA && (a == ANIM_CAMINA || a == ANIM_CORRE)) return ANIM_ARRANCA;
    if (de == FAM_ANDA && a_fam == FAM_QUIETA && a == ANIM_QUIETO && j->corria) return ANIM_FRENA;
    if ((de == FAM_QUIETA || de == FAM_ANDA) && a == ANIM_SUBE) return ANIM_DESPEGA;
    if (de == FAM_AIRE && (a == ANIM_QUIETO || a == ANIM_CAMINA || a == ANIM_CORRE)) return ANIM_ATERRIZA_SUAVE;
    return 255;
}

/* El culatazo: solo cambia el dibujo. Apuntando sin andar, el cuadro 1 es el golpe y el 2 la vuelta; caminando o
 * corriendo, el mismo paso con el brazo atrás. */
static void culatazo(const Jugador *j, uint8_t *a, uint8_t *c)
{
    uint8_t golpe = j->retro > 3;
    switch (*a) {
    case ANIM_APUNTA: case ANIM_APUNTA_DIAG_ARR: case ANIM_APUNTA_ARRIBA: case ANIM_APUNTA_DIAG_ABA:
    case ANIM_APUNTA_ABAJO: case ANIM_AGACHADO_APUNTA: *c = golpe ? 1 : 2; break;
    case ANIM_CAMINA_APUNTA:   if (golpe) *a = ANIM_CAMINA_TIRA; break;
    case ANIM_CAMINA_DIAG_ARR: if (golpe) *a = ANIM_CAMINA_TIRA_ARR; break;
    case ANIM_CAMINA_DIAG_ABA: if (golpe) *a = ANIM_CAMINA_TIRA_ABA; break;
    case ANIM_CORRE_APUNTA:    if (golpe) *a = ANIM_CORRE_TIRA; break;
    case ANIM_CORRE_DIAG_ARR:  if (golpe) *a = ANIM_CORRE_TIRA_ARR; break;
    case ANIM_CORRE_DIAG_ABA:  if (golpe) *a = ANIM_CORRE_TIRA_ABA; break;
    default: break;
    }
}

static void animar(Jugador *j)
{
    uint8_t a = ANIM_QUIETO, c = 0, fam = FAM_OTRA, por_tiempo = 0;
    uint8_t tiro = j->pose_tiro > 0;
    uint8_t nuevo = j->t != j->t_anim;          /* animar() puede llamarse más de una vez por cuadro */
    j->t_anim = j->t;
    switch (j->estado) {
    case E_DASH:      a = ANIM_DASH; por_tiempo = 1; break;
    case E_BARRIDA:   a = ANIM_BARRIDA; por_tiempo = 1; break;
    case E_BOLA:      a = ANIM_BOLA; c = (j->dist >> 11) & 3; break;
    case E_DESACOPLE: a = ANIM_DESACOPLE; c = j->t_estado * 3 / J_DESACOPLE_T; break;
    case E_ACOPLE:    a = ANIM_DESACOPLE; c = 2 - j->t_estado * 3 / J_ACOPLE_T; break;
    case E_SOLO:      if (tiro) a = ANIM_DEFENSA; else { a = ANIM_INERTE; por_tiempo = 1; } break;
    case E_ASCENSO:   a = ANIM_ASCENSO; por_tiempo = 1; break;
    case E_COLGADO:   a = ANIM_COLGADO; c = (j->dist >> 11) & 1; break;
    case E_GOLPE:     a = ANIM_GOLPE; break;
    case E_APAGADO:   a = ANIM_APAGADO; c = j->t_estado < 12 ? 0 : 1; break;
    default:
        if (j->giro) {
            /* darse vuelta: a la carrera derrapa; despacio gira el cuerpo (de frente y tres cuartos) */
            int16_t v = j->vx < 0 ? -j->vx : j->vx;
            a = v > aj.vcamina ? ANIM_DERRAPE : ANIM_GIRA;
            c = j->giro > J_GIRO / 2 ? 0 : 1;
            fam = a == ANIM_DERRAPE ? FAM_ANDA : FAM_QUIETA;
        }
        else if (!j->en_suelo) {
            fam = FAM_AIRE;
            if (j->apunta == DIR_ARRIBA) a = ANIM_APUNTA_ARRIBA;
            else if (j->apunta == DIR_DIAG_ARR) a = ANIM_APUNTA_DIAG_ARR;
            else if (j->apunta == DIR_DIAG_ABA) a = ANIM_APUNTA_DIAG_ABA;
            else if (j->apunta == DIR_ABAJO) a = ANIM_APUNTA_ABAJO;
            else if (tiro) { a = ANIM_APUNTA; j->gira_aire = 0; }
            else if (j->gira_aire) { a = ANIM_SALTO_GIRO; por_tiempo = 1; }
            else { a = j->vy < 0 ? ANIM_SUBE : ANIM_CAE; por_tiempo = 1; }
        }
        else if (j->agachado) a = tiro ? ANIM_AGACHADO_APUNTA : ANIM_AGACHADO;
        else if (j->vx) {
            fam = FAM_ANDA;
            uint8_t corre = j->vx > aj.vcamina || j->vx < -aj.vcamina;
            /* apuntando: caminando sujeta el cañón con las dos manos; corriendo, con una */
            if (j->apunta == DIR_DIAG_ARR) a = corre ? ANIM_CORRE_DIAG_ARR : ANIM_CAMINA_DIAG_ARR;
            else if (j->apunta == DIR_DIAG_ABA) a = corre ? ANIM_CORRE_DIAG_ABA : ANIM_CAMINA_DIAG_ABA;
            else if (tiro) a = corre ? ANIM_CORRE_APUNTA : ANIM_CAMINA_APUNTA;
            else a = corre ? ANIM_CORRE : ANIM_CAMINA;
            /* la zancada sigue al suelo: un cuadro cada 4 px caminando, cada 8 px corriendo */
            c = (uint16_t)(j->dist >> (corre ? 11 : 10)) % (uint16_t)sera_cuadros[a];
            if (corre) j->corria = 1;
        }
        else {
            fam = FAM_QUIETA;
            if (j->aterriza && !tiro && j->apunta == DIR_ADELANTE) a = ANIM_ATERRIZA;
            else if (j->apunta == DIR_ARRIBA) a = ANIM_APUNTA_ARRIBA;
            else if (j->apunta == DIR_DIAG_ARR) a = ANIM_APUNTA_DIAG_ARR;
            else if (j->apunta == DIR_DIAG_ABA) a = ANIM_APUNTA_DIAG_ABA;
            else if (tiro) a = ANIM_APUNTA;
            else { a = ANIM_QUIETO; por_tiempo = 1; }
        }
    }
    /* animación de paso en curso: sigue mientras SERA no cambie de grupo ni dispare */
    if (j->meta != 255) {
        if (fam != j->fam || tiro) j->meta = 255;
        else {
            if (nuevo && --j->reloj == 0) {
                if (++j->cuadro >= sera_cuadros[j->anim]) j->meta = 255;
                else j->reloj = sera_espera[j->anim][j->cuadro];
            }
            if (j->meta != 255) return;
        }
    }
    /* cambio de grupo: ¿hay una de paso entre los dos? */
    if (nuevo && fam != j->fam && !tiro) {
        uint8_t p = paso_entre(j, j->fam, fam, a);
        j->fam = fam;
        if (p != 255) { j->meta = a; j->anim = p; j->cuadro = 0; j->reloj = sera_espera[p][0]; j->corria = 0; return; }
    }
    j->fam = fam;
    if (fam != FAM_ANDA) j->corria = 0;

    /* las que van por tiempo: cada cuadro dura lo que dice su espera; al terminar repiten o se quedan */
    if (por_tiempo) {
        if (a != j->anim) { c = 0; j->reloj = sera_espera[a][0]; }
        else {
            c = j->cuadro;
            if (nuevo && --j->reloj == 0) {
                if (++c >= sera_cuadros[a]) c = sera_sig[a] == SIG_REPITE ? 0 : sera_cuadros[a] - 1;
                j->reloj = sera_espera[a][c];
            }
        }
    }
    if (j->retro) culatazo(j, &a, &c);
    if (c >= sera_cuadros[a]) c = sera_cuadros[a] - 1;
    j->anim = a; j->cuadro = c;
}

void jugador_paso(Jugador *j, const Sala *s, uint8_t b)
{
    uint8_t nuevo = b & ~j->prev;
    j->prev = b;
    j->t++; j->t_estado++;
    if (nuevo & BTN_SALTO) j->t_salto = j->t;
    if (nuevo & BTN_IZQ) j->t_izq = j->t;
    if (nuevo & BTN_DER) j->t_der = j->t;
    if (j->invuln) j->invuln--;
    if (j->recarga) j->recarga--;
    if (j->retro) j->retro--;
    if (j->pose_tiro) j->pose_tiro--;

    /* líquidos: sin el traje, el agua y el magma frenan; el magma además quema */
    j->medio = sala_liquido(s, a_px(j->x), a_px(j->y) - J_MEDIO_ALTO);
    j->lento = (j->medio == LIQ_AGUA && !tiene(M_LASTRE)) || (j->medio == LIQ_MAGMA && !tiene(M_REFRIG));
    Ajustes normal;
    if (j->lento) {
        normal = aj;
        int agua = j->medio == LIQ_AGUA;
        aj.vcamina = (int16_t)((int32_t)aj.vcamina * (agua ? AGUA_CAMINA : MAGMA_CAMINA) >> 8);
        aj.vcorre = (int16_t)((int32_t)aj.vcorre * (agua ? AGUA_CORRE : MAGMA_CORRE) >> 8);
        aj.vdash = (int16_t)((int32_t)aj.vdash * (agua ? AGUA_CORRE : MAGMA_CORRE) >> 8);
        aj.salto = (int16_t)((int32_t)aj.salto * (agua ? AGUA_SALTO : MAGMA_SALTO) >> 8);
        aj.grav = (int16_t)((int32_t)aj.grav * (agua ? AGUA_GRAV : MAGMA_GRAV) >> 8);
        caida_max = agua ? AGUA_CAIDA : MAGMA_CAIDA;
    }
    if (j->medio == LIQ_MAGMA && !tiene(M_REFRIG) && j->estado != E_APAGADO) {
        if (++j->t_quema >= J_QUEMA_T) {
            j->t_quema = 0;
            j->energia = j->energia > J_QUEMA ? j->energia - J_QUEMA : 0;
            if (!j->energia) { j->dron.activo = 0; cambiar(j, E_APAGADO); j->vx = 0; j->agachado = 0; }
        }
    } else j->t_quema = 0;

    switch (j->estado) {
    case E_NORMAL:   paso_normal(j, s, b, nuevo); break;
    case E_DASH:     paso_dash(j, s, b, nuevo); break;
    case E_BARRIDA:  paso_barrida(j, s, b, nuevo); break;
    case E_BOLA:     paso_bola(j, s, b, nuevo); break;
    case E_DESACOPLE:
        if (j->t_estado == J_DESACOPLE_T * 2 / 3) {    /* la cabeza salta del cuello */
            Dron *d = &j->dron;
            d->activo = 1; d->volviendo = 0; d->conectado = 0; d->vuelta = 0;
            d->x = j->x; d->y = cuello_y(j) - 4 * SUB; d->vx = 0; d->vy = -2 * SUB; d->mira_izq = j->mira_izq;
        }
        if (j->dron.activo) paso_dron(j, s, 0, 0);
        fisica(j, s, 1);
        if (j->t_estado >= J_DESACOPLE_T) cambiar(j, E_SOLO);
        break;
    case E_SOLO:     paso_solo(j, s, b, nuevo); break;
    case E_ACOPLE:
        j->dron.activo = 0;
        fisica(j, s, 1);
        if (j->t_estado >= J_ACOPLE_T) cambiar(j, E_NORMAL);
        break;
    case E_ASCENSO:  paso_ascenso(j, s); break;
    case E_COLGADO:  paso_colgado(j, s, b, nuevo); break;
    case E_GOLPE:    paso_golpe(j, s); break;
    case E_APAGADO:  paso_apagado(j, s); break;
    }
    if (j->estado != E_SOLO && j->estado != E_ASCENSO && j->estado != E_DESACOPLE) j->barra = 0;
    chispas_paso(j, s);
    animar(j);
    if (j->lento) { aj = normal; caida_max = J_CAIDA; }
}

const char *jugador_nombre_estado(const Jugador *j)
{
    switch (j->estado) {
    case E_DASH: return "OVERCLOCK";
    case E_BARRIDA: return "BARRIDA";
    case E_BOLA: return "ESFERA";
    case E_DESACOPLE: return "DESACOPLE";
    case E_SOLO: return j->dron.volviendo ? "CABEZA VUELVE" : j->dron.conectado ? "CABLE EN TOMA" : "CABEZA DRON";
    case E_ACOPLE: return "ACOPLE";
    case E_ASCENSO: return "ASCENSO";
    case E_COLGADO: return "COLGADA";
    case E_GOLPE: return "GOLPE";
    case E_APAGADO: return "APAGADA";
    }
    if (!j->en_suelo) return j->gira_aire ? "SALTO GIRO" : j->vy < 0 ? "SALTO" : "CAIDA";
    if (j->agachado) return "AGACHADA";
    if (j->giro) return (j->vx > aj.vcamina || j->vx < -aj.vcamina) ? "DERRAPE" : "GIRA";
    if (j->aterriza) return "ATERRIZA";
    if (j->vx > aj.vcamina || j->vx < -aj.vcamina) return "CORRE";
    if (j->vx) return "CAMINA";
    return "QUIETA";
}

const char *jugador_nombre_habilidad(const Jugador *j)
{
    return j->habilidad == HAB_DRON ? "DRON" : "NINGUNA";
}
