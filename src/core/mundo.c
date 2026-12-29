/* Objetos de la sala de prueba y cómo se tocan con SERA: los disparos rompen blancos y al rastreador, el
 * rastreador golpea a SERA o a su cuerpo solo, el piso eléctrico quema, y Guardia II dispara sola. */
#include "core/mundo.h"
#include "core/partida.h"

static const int16_t blancos_pos[BLANCOS][2] = { {176, 433}, {240, 352}, {208, 290}, {336, 433} };

void mundo_init(Mundo *m, uint8_t sala)
{
    uint8_t *p = (uint8_t *)m;
    for (unsigned i = 0; i < sizeof(*m); i++) p[i] = 0;
    m->sala_id = sala;
    m->sala = salas[sala];
    jugador_init(&m->j, m->sala.inicio_x, m->sala.inicio_y);
    if (sala == SALA_JEFE_CENTRO) { jefe_init(&m->jefe, partida.jefe1); return; }
    if (sala_es_juego(sala)) { mundo_bloqueos(m); objetos_init(m); return; }
    if (sala_es_larga(sala)) { mundo_bloqueos(m); return; }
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

/* --- nivel 1: puertas ----------------------------------------------------------------------------------------- */
int mundo_puerta_cerrada(const Mundo *m, uint8_t i)
{
    const Puerta *p = &m->sala.puertas[i];
    uint32_t abierta = p->bit < 32 && (partida.puertas & ((uint32_t)1 << p->bit));
    switch (p->cerrojo) {
    case CERR_LIBRE: case CERR_BARRIDA: case CERR_JEFE: return 0;
    case CERR_UNA_VIA: return !p->entra && !abierta;
    case CERR_CHISPA: return !abierta;
    case CERR_LUZ: return !partida.jefe1;
    case CERR_TERMINAL: return !partida.terminal;
    case CERR_ESFERA: return !(aj.mejoras & M_ESFERA);
    case CERR_DOBLE: return !(aj.mejoras & M_DOBLE);
    default: return 1;          /* desacople, guardia, cable, overclock: mejoras de otras zonas */
    }
}

void mundo_bloqueos(Mundo *m)
{
    Sala *s = &m->sala;
    s->n_bloq = 0;
    for (uint8_t i = 0; i < s->n_puertas && s->n_bloq < BLOQ_MAX; i++) {
        const Puerta *p = &s->puertas[i];
        int barrida = p->cerrojo == CERR_BARRIDA;
        if (!barrida && !mundo_puerta_cerrada(m, i)) continue;
        if (p->cerrojo == CERR_DESACOPLE && sala_es_larga(m->sala_id)) continue;    /* el techo ya es sólido ahí; un bloqueo solo gasta CPU */
        if (p->cerrojo == CERR_UNA_VIA && p->bit == 255) continue;      /* un atajo que solo baja: igual, el techo ya es sólido */
        Bloqueo *b = &s->bloq[s->n_bloq++];
        b->x0 = p->c0 * 8; b->x1 = (p->c1 + 1) * 8; b->y0 = p->r0 * 8; b->y1 = (p->r1 + 1) * 8;
        if (barrida) b->y1 -= 32;               /* persiana a media altura: abajo quedan 32 px (barrida: 26) */
        b->puerta = i;
    }
}

/* ¿SERA (el cuerpo) sale por una puerta? Casi siempre está lejos de los cuatro bordes, y ahí no hay nada que mirar. */
static void revisar_puertas(Mundo *m)
{
    const Jugador *j = &m->j;
    if (m->espera) { m->espera--; return; }
    int16_t x = (int16_t)a_px(j->x), y = (int16_t)a_px(j->y);
    int16_t W = m->sala.w * 8, H = m->sala.h * 8;
    uint8_t lados = 0;
    if (x <= J_ANCHO / 2 + 1) lados |= 1 << LADO_IZQ;
    if (x >= W - 1 - J_ANCHO / 2) lados |= 1 << LADO_DER;
    if (y <= J_COLGADO + 2 && y - jugador_alto(j) <= 2) lados |= 1 << LADO_ARR;
    if (y >= H - 2) lados |= 1 << LADO_ABA;
    if (!lados || j->dron.activo || j->estado == E_SOLO || j->estado == E_APAGADO) return;
    const Puerta *p = m->sala.puertas;
    for (uint8_t i = 0; i < m->sala.n_puertas; i++, p++) {
        if (!(lados >> p->lado & 1)) continue;
        int en = p->lado == LADO_IZQ || p->lado == LADO_DER ? y > p->r0 * 8 && y <= (p->r1 + 1) * 8
                                                            : x >= p->c0 * 8 && x < (p->c1 + 1) * 8;
        if (en && !mundo_puerta_cerrada(m, i)) { m->pasar = i + 1; return; }
    }
}

void mundo_pasar(Mundo *m)
{
    if (!m->pasar) return;
    const Puerta *p = &m->sala.puertas[m->pasar - 1];
    if (p->bit < 32) partida.puertas |= (uint32_t)1 << p->bit;      /* una vía: ya queda abierta */
    uint8_t destino = p->destino, llega = p->pareja;
    Jugador j = m->j;
    uint8_t t = m->t;
    if (sala_es_juego(m->sala_id)) partida.visitadas |= (uint32_t)1 << sala_en_mapa(m->sala_id);   /* la primera sala */
    mundo_init(m, destino);
    m->t = t;
    if (sala_es_juego(destino)) partida.visitadas |= (uint32_t)1 << sala_en_mapa(destino);
    const Puerta *q = &m->sala.puertas[llega];
    int32_t x, y;
    switch (q->lado) {
    case LADO_IZQ: x = (q->c1 + 1) * 8 + J_ANCHO / 2 + 4; y = (q->r1 + 1) * 8; break;
    case LADO_DER: x = q->c0 * 8 - J_ANCHO / 2 - 4; y = (q->r1 + 1) * 8; break;
    case LADO_ARR: x = (q->c0 + q->c1 + 1) * 4; y = (q->r1 + 1) * 8 + J_ALTO + 2; j.vy = 0; break;
    default:       x = (q->c0 + q->c1 + 1) * 4; y = q->r0 * 8 + 4; j.vy = -aj.salto; j.impulso = 1; break;
    }
    j.x = j.x0 = x * SUB; j.y = j.y0 = y * SUB;
    if (q->lado == LADO_ARR || q->lado == LADO_ABA) { j.vx = 0; j.en_suelo = 0; m->espera = 24; }
    j.dron.activo = 0;
    for (int i = 0; i < CHISPA_MAX; i++) j.chispa[i].vida = 0;
    m->j = j;
}

void mundo_repetir(Mundo *m)
{
    int32_t x = m->j.x0, y = m->j.y0;
    uint8_t habilidad = m->j.habilidad;
    mundo_init(m, m->sala_id);
    jugador_init(&m->j, a_px(x), a_px(y));
    m->j.habilidad = habilidad; m->j.mira_izq = 1; m->j.energia = partida.energia_max;
    m->jefe.corta = 1;
}

/* la arena: el jefe entre SERA y la única salida */
static void paso_jefe(Mundo *m, uint8_t b)
{
    Jugador *j = &m->j;
    Jefe *q = &m->jefe;
    jugador_paso(j, &m->sala, jefe_escena(q) ? 0 : b);
    if (jefe_encierra(q) && j->x > (int32_t)(JEFE_LIMITE - J_ANCHO / 2) * SUB) {       /* contra las piernas del jefe */
        j->x = (int32_t)(JEFE_LIMITE - J_ANCHO / 2) * SUB;
        if (j->vx > 0) j->vx = 0;
    }
    if (jefe_paso(q, j)) partida.jefe1 = 1;             /* cayó: vuelve la luz y se abren las puertas que la piden */
    if (!jefe_encierra(q)) revisar_puertas(m);
    else if (j->estado == E_APAGADO && j->t_estado >= J_APAGADO_T - 1) m->repetir = 1;
}

void mundo_paso(Mundo *m, uint8_t b)
{
    Jugador *j = &m->j;
    Rastreador *r = &m->ras;
    m->t++;
    if (m->sala_id == SALA_JEFE_CENTRO) { paso_jefe(m, b); return; }
    jugador_paso(j, &m->sala, b);
    if (sala_es_juego(m->sala_id)) { revisar_puertas(m); objetos_paso(m); return; }
    if (sala_es_larga(m->sala_id)) { revisar_puertas(m); return; }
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
