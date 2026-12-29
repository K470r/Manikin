/* Ver core/jefe.h. */
#include "core/jefe.h"
#include "core/partida.h"

#define VIDA_CODO   14
#define VIDA_VISOR  40
#define VIDA_NUCLEO 18

static uint16_t azar(Jefe *q) { q->semilla = (uint16_t)(q->semilla * 25173u + 13849u); return q->semilla >> 5; }
static int32_t absl(int32_t v) { return v < 0 ? -v : v; }
static int16_t hacia(int16_t v, int16_t meta, int16_t paso)
{
    return v < meta ? (v + paso > meta ? meta : v + paso) : (v - paso < meta ? meta : v - paso);
}

void jefe_init(Jefe *q, int vencido)
{
    uint8_t *b = (uint8_t *)q;
    for (unsigned i = 0; i < sizeof(*q); i++) b[i] = 0;
    q->codo_izq = q->codo_der = VIDA_CODO; q->visor = VIDA_VISOR; q->nucleo = VIDA_NUCLEO;
    q->semilla = 7;
    if (vencido) {                                      /* solo quedan los restos */
        q->estado = JE_VENCIDO; q->perdidas = JP_IZQ | JP_DER | JP_CABEZA;
        static const int16_t x[3] = {150, 262, 192};
        for (int i = 0; i < 3; i++) { q->cae[i].x = (int32_t)x[i] * SUB; q->cae[i].y = (int32_t)JEFE_PISO * SUB; q->cae[i].vida = 2; }
    }
}

/* ¿la caja de SERA toca esta? */
static int toca(const Jugador *j, int32_t x0, int32_t y0, int32_t x1, int32_t y1)
{
    int32_t x = a_px(j->x), y = a_px(j->y);
    return x + J_ANCHO / 2 > x0 && x - J_ANCHO / 2 < x1 && y > y0 && y - jugador_alto(j) < y1;
}

/* ¿un disparo da en este punto? Lo gasta. */
static int le_dan(Jugador *j, int32_t x, int32_t y, int32_t r)
{
    for (int i = 0; i < CHISPA_MAX; i++) {
        Chispa *c = &j->chispa[i];
        if (c->vida && absl(a_px(c->x) - x) <= r && absl(a_px(c->y) - y) <= r) { c->vida = 0; return 1; }
    }
    return 0;
}

static void estalla(Jefe *q, int16_t x, int16_t y) { q->boom_x = x; q->boom_y = y; q->boom_t = 1; }

static void ataca(Jefe *q, uint8_t a) { q->ataque = a; q->ta = 0; }

/* el siguiente ataque, de los que le quedan; el mismo, dos veces seguidas como mucho */
static void elige(Jefe *q)
{
    uint8_t v[4], n = 0;
    if (!(q->perdidas & JP_CABEZA)) v[n++] = JA_RAYO;
    if (!(q->perdidas & JP_IZQ)) v[n++] = JA_PUNO;
    if (!(q->perdidas & JP_DER)) v[n++] = JA_TELE;
    if (!n) { ataca(q, JA_NUCLEO); return; }
    uint8_t a = v[azar(q) % n];
    if (a == q->ultimo && ++q->veces >= 2 && n > 1) {
        uint8_t k = 0;
        while (v[k] != a) k++;
        a = v[(k + 1) % n];
    }
    if (a != q->ultimo) { q->ultimo = a; q->veces = 0; }
    ataca(q, a);
}

/* respira y se balancea; hacia la postura que pide el ataque, sin saltos */
static void postura(Jefe *q, int16_t inclina, int16_t dy, int16_t izq, int16_t der, int16_t paso)
{
    q->inclina = hacia(q->inclina, inclina, paso > 4 ? 3 : 1);
    if (!(q->ta & 1)) q->dy = hacia(q->dy, dy, 1);
    q->ang_izq = hacia(q->ang_izq, izq, paso); q->ang_der = hacia(q->ang_der, der, paso);
}

static int16_t vaiven(uint16_t t, int16_t a)            /* triángulo suavizado de 128 cuadros, de -a a a */
{
    int16_t v = t & 127;
    v = v < 64 ? v : 127 - v;                           /* 0..63 */
    int32_t u = (int32_t)v * v * (96 - v) >> 5;         /* 0..4095, con las puntas suaves */
    return (int16_t)((u * 2 * a + 2048) >> 12) - a;
}

static void guardia(Jefe *q)
{
    postura(q, vaiven(q->t, 6), vaiven(q->t * 2, 2), vaiven(q->t, 9), vaiven(q->t + 32, 9), 3);
}

/* --- ataques --------------------------------------------------------------------------------------------------- */
static void rayo(Jefe *q, Jugador *j)
{
    int rapido = q->perdidas & JP_DER;                  /* sin nada que lanzar, el rayo es más seguido y más rápido */
    uint16_t aviso = rapido ? RAYO_AVISO - 14 : RAYO_AVISO, barre = rapido ? 44 : 60;
    if (q->ta < aviso) {
        postura(q, 6, 1, -8, 6, 3);
        q->rayo = q->ta > 10; q->rayo_x = RAYO_X0;
    } else if (q->ta < aviso + barre) {
        q->rayo = 2;
        uint16_t k = q->ta - aviso;
        q->rayo_x = RAYO_X0 + (int16_t)((int32_t)(RAYO_X1 - RAYO_X0) * k / barre);
        postura(q, -6 + (k >> 3), -1, -12, 10, 3);
        if (toca(j, q->rayo_x - 9, JEFE_PISO - 22, q->rayo_x + 9, JEFE_PISO + 1)) jugador_dano(j, 14, (int32_t)(q->rayo_x + 12) * SUB);
    } else { q->rayo = 0; ataca(q, JA_GUARDIA); }
}

static void puno(Jefe *q, Jugador *j)
{
    uint16_t t = q->ta;
    if (t < PUNO_AVISO) { postura(q, 10, -3, -118, 8, 7); return; }
    t -= PUNO_AVISO;
    if (t < PUNO_BAJA) {
        q->ang_izq = hacia(q->ang_izq, 14, 16); q->inclina = hacia(q->inclina, -16, 4); q->dy = hacia(q->dy, 4, 1);
        q->dx = hacia(q->dx, -10, 2); q->extiende = (int16_t)(256 * t / PUNO_BAJA);
        return;
    }
    t -= PUNO_BAJA;
    if (!t) {
        q->ang_izq = 14; q->extiende = 256; q->tiembla = 14;
        q->onda.x = (int32_t)(PUNO_X - 10) * SUB; q->onda.y = JEFE_PISO * (int32_t)SUB; q->onda.vx = -ONDA_V; q->onda.vida = 1;
    }
    if (t < PUNO_CLAVA) {
        if (t < 8 && toca(j, PUNO_X - 24, JEFE_PISO - 60, JEFE_LIMITE, JEFE_PISO + 1)) jugador_dano(j, 18, (int32_t)JEFE_LIMITE * SUB);
        return;
    }
    t -= PUNO_CLAVA;
    if (t < PUNO_VUELVE) {
        q->extiende = (int16_t)(256 - 256 * (int32_t)t / PUNO_VUELVE); q->dx = hacia(q->dx, 0, 1);
        postura(q, 0, 0, 0, 0, 2);
        return;
    }
    q->extiende = 0; q->dx = 0; ataca(q, JA_GUARDIA);
}

static void tele(Jefe *q, Jugador *j)
{
    uint16_t t = q->ta;
    if (t < TELE_AVISO) { postura(q, 8, -2, 6, -128, 6); q->tele_en_mano = t > 18; return; }
    t -= TELE_AVISO;
    if (t < TELE_LANZA) { q->ang_der = hacia(q->ang_der, -52, 9); q->inclina = hacia(q->inclina, -14, 4); q->dy = hacia(q->dy, 2, 1); }
    if (t == 3) {                                       /* sale de la mano, en arco hacia donde está SERA */
        q->tele_en_mano = 0;
        int32_t x0 = 197, y0 = 82, xs = a_px(j->x), ys = JEFE_PISO - 14;
        q->tele.x = x0 * SUB; q->tele.y = y0 * SUB; q->tele.vida = 2;
        q->tele.vx = (int16_t)((xs - x0) * SUB / TELE_VUELO);
        q->tele.vy = (int16_t)((ys - y0) * SUB / TELE_VUELO - 24 * TELE_VUELO / 2);
    }
    if (t >= TELE_LANZA) guardia(q);
    if (t >= TELE_LANZA + TELE_FIN) ataca(q, JA_GUARDIA);
}

/* el núcleo no la ve: siempre los mismos dos abanicos, por turnos */
#define ABANICO 7
static const int16_t abanico[2][ABANICO][2] = {     /* 1,6 px por cuadro, una cada 26 grados; el hueco queda cerca de él o lejos */
    { {-71, 404}, {-241, 332}, {-362, 192}, {-410, 14}, {-375, -167}, {-264, -314}, {-99, -398} },
    { {-154, 380}, {-305, 274}, {-394, 113}, {-404, -71}, {-332, -241}, {-192, -362}, {-14, -410} },
};
static void nucleo(Jefe *q)
{
    uint16_t cada = q->nucleo <= VIDA_NUCLEO / 2 ? NUCLEO_CADA - 18 : NUCLEO_CADA, t = q->ta % cada;
    postura(q, t > cada - 24 ? 8 : vaiven(q->t, 9), vaiven(q->t * 2, 2), 0, 0, 3);
    if (t != cada - 1) return;
    const int16_t (*v)[2] = abanico[(q->ta / cada) & 1];
    uint8_t k = 0;
    for (int i = 0; i < JEFE_BOLAS && k < ABANICO; i++) {
        JefeCosa *b = &q->bola[i];
        if (b->vida) continue;
        b->x = (int32_t)JEFE_PX(q, JEFE_NUCLEO_X, JEFE_NUCLEO_Y) * SUB; b->y = (int32_t)JEFE_PY(q, JEFE_NUCLEO_Y) * SUB;
        b->vx = v[k][0]; b->vy = v[k][1]; b->vida = 255; k++;
    }
}

/* --- lo que anda suelto ------------------------------------------------------------------------------------------ */
static void sueltos(Jefe *q, Jugador *j)
{
    JefeCosa *c = &q->onda;
    if (c->vida) {
        c->x += c->vx;
        int32_t x = a_px(c->x);
        if (toca(j, x - 9, JEFE_PISO - 18, x + 9, JEFE_PISO + 1)) jugador_dano(j, 10, c->x + 16 * SUB);
        if (x < -16) c->vida = 0;
    }
    c = &q->tele;
    if (c->vida) {
        c->x += c->vx; c->y += c->vy; c->vy += 24;
        int32_t x = a_px(c->x), y = a_px(c->y);
        int roto = 0;
        if (le_dan(j, x, y, 17) && !--c->vida) {
            roto = 1;
            if (++q->orbe_toca & 1) { q->orbe.x = c->x; q->orbe.y = c->y; q->orbe.vy = -256; q->orbe.vida = 255; }   /* uno sí y uno no */
        } else if (c->vida && toca(j, x - 11, y - 9, x + 11, y + 9)) { jugador_dano(j, 12, c->x + 8 * SUB); roto = 1; }
        else if (y > JEFE_PISO - 12) { roto = 1; q->tiembla = 6; }
        if (roto) { c->vida = 0; estalla(q, (int16_t)x, (int16_t)y); }
    }
    c = &q->orbe;
    if (c->vida) {
        c->vida--; c->vy += 16; c->y += c->vy;
        if (c->y > (int32_t)(JEFE_PISO - 5) * SUB) { c->y = (int32_t)(JEFE_PISO - 5) * SUB; c->vy = 0; }
        int32_t x = a_px(c->x), y = a_px(c->y);
        if (toca(j, x - 7, y - 7, x + 7, y + 7) && j->estado != E_APAGADO) {
            c->vida = 0; j->energia = j->energia + 15 > partida.energia_max ? partida.energia_max : j->energia + 15;
        }
    }
    for (int i = 0; i < JEFE_BOLAS; i++) {
        c = &q->bola[i];
        if (!c->vida) continue;
        c->x += c->vx; c->y += c->vy;
        int32_t x = a_px(c->x), y = a_px(c->y);
        if (x < -8 || y < 26 || y > JEFE_PISO - 2) { c->vida = 0; continue; }
        if (toca(j, x - 4, y - 4, x + 4, y + 4)) { jugador_dano(j, 8, c->x); c->vida = 0; }
    }
    for (int i = 0; i < 3; i++) {                       /* las partes que se sueltan caen y se quedan en el piso */
        c = &q->cae[i];
        if (c->vida != 1) continue;
        c->vy += 48; c->x += c->vx; c->y += c->vy;
        if (c->y >= (int32_t)JEFE_PISO * SUB) { c->y = (int32_t)JEFE_PISO * SUB; c->vida = 2; q->tiembla = 10; }
    }
}

static void suelta(Jefe *q, uint8_t parte, int k, int16_t x, int16_t y, int16_t vx)
{
    q->perdidas |= parte; q->golpe = 10; q->tiembla = 16;
    JefeCosa *c = &q->cae[k];
    q->ultima = (uint8_t)k;
    c->x = (int32_t)x * SUB; c->y = (int32_t)y * SUB; c->vx = vx; c->vy = -256; c->vida = 1;
    estalla(q, x, y);
    q->rayo = 0; q->extiende = 0; q->dx = 0; q->tele_en_mano = 0;
    ataca(q, JA_GUARDIA);
}

static void puntos_debiles(Jefe *q, Jugador *j)
{
    int16_t x, y;
    if (!(q->perdidas & JP_IZQ)) {
        x = JEFE_PX(q, JEFE_CODO_IZQ_X, JEFE_CODO_IZQ_Y); y = JEFE_PY(q, JEFE_CODO_IZQ_Y);
        if (le_dan(j, x, y, 14)) {
            q->golpe = 4; estalla(q, x - 8, y);
            if (!--q->codo_izq) suelta(q, JP_IZQ, 0, x, y, -90);
        }
    }
    if (!(q->perdidas & JP_DER)) {
        x = JEFE_PX(q, JEFE_CODO_DER_X, JEFE_CODO_DER_Y); y = JEFE_PY(q, JEFE_CODO_DER_Y);
        /* con el brazo cruzado delante, el antebrazo entero está a tiro */
        if (le_dan(j, x, y, 18) || (q->ang_der < -40 && le_dan(j, x - 34, y - (q->ang_der < -90 ? 12 : -8), 22))) {
            q->golpe = 4; estalla(q, x - 10, y);
            if (!--q->codo_der) suelta(q, JP_DER, 1, x, y, -40);
        }
    }
    if (!(q->perdidas & JP_CABEZA)) {
        x = JEFE_PX(q, JEFE_VISOR_X, JEFE_VISOR_Y); y = JEFE_PY(q, JEFE_VISOR_Y);
        if (le_dan(j, x, y, 13)) {
            q->golpe = 4; estalla(q, x - 10, y);
            if (!--q->visor) suelta(q, JP_CABEZA, 2, x, y, 180);
        }
    }
    if (q->perdidas == (JP_IZQ | JP_DER | JP_CABEZA) && q->ataque == JA_NUCLEO) {
        x = JEFE_PX(q, JEFE_NUCLEO_X, JEFE_NUCLEO_Y); y = JEFE_PY(q, JEFE_NUCLEO_Y);
        if (le_dan(j, x, y, 13)) {
            q->golpe = 4; estalla(q, x, y);
            if (!--q->nucleo) {
                q->estado = JE_CAE; q->t = 0; q->golpe = 16; q->tiembla = 40;
                for (int i = 0; i < JEFE_BOLAS; i++) q->bola[i].vida = 0;
                q->onda.vida = q->tele.vida = 0;
            }
        }
    }
}

/* --- el jefe ----------------------------------------------------------------------------------------------------- */
int jefe_paso(Jefe *q, Jugador *j)
{
    q->t++;
    if (q->golpe) q->golpe--;
    if (q->tiembla) q->tiembla--;
    q->boom_t = 0;
    switch (q->estado) {
    case JE_ESPERA:
        if (a_px(j->x) <= JEFE_DESPIERTA_X) { q->estado = JE_ARMA; q->t = 0; }
        return 0;
    case JE_ARMA:
        if (q->corta && q->t < JEFE_LUZ_T + JEFE_LINEA_T) q->t += 2;
        if (j->en_suelo) j->mira_izq = 0;
        q->ang_izq = q->ang_der = 0; q->dy = 0;
        if (q->t >= JEFE_ARMA_T - JEFE_RUGE_T) {        /* el rugido: abre los brazos */
            uint16_t r = q->t - (JEFE_ARMA_T - JEFE_RUGE_T);
            int16_t k = r < 12 ? r : r > JEFE_RUGE_T - 14 ? (JEFE_RUGE_T - r > 0 ? JEFE_RUGE_T - r : 0) : 12;
            if (k > 12) k = 12;
            q->ang_izq = -38 * k / 12; q->ang_der = 42 * k / 12; q->dy = -3 * k / 12;
            if (r > 8 && r < JEFE_RUGE_T - 20) q->tiembla = 2;
        }
        if (q->t >= JEFE_ARMA_T) { q->estado = JE_PELEA; q->t = 0; ataca(q, JA_GUARDIA); }
        return 0;
    case JE_PELEA:
        q->ta++;
        switch (q->ataque) {
        case JA_RAYO: rayo(q, j); break;
        case JA_PUNO: puno(q, j); break;
        case JA_TELE: tele(q, j); break;
        case JA_NUCLEO: nucleo(q); break;
        default:
            guardia(q);
            if (q->ta >= (q->perdidas == JP_DER || q->perdidas == (JP_DER | JP_IZQ) ? 30 : 48) && !q->onda.vida && j->estado != E_APAGADO) elige(q);
        }
        sueltos(q, j);
        puntos_debiles(q, j);
        return 0;
    case JE_CAE:                                        /* se dobla, se hunde y estalla por todos lados */
        sueltos(q, j);
        q->inclina = (int16_t)-(q->t < 90 ? q->t >> 1 : 45);
        if (q->t > 30) q->dy = (int16_t)(q->t < 110 ? (q->t - 30) / 3 : 26 + (q->t - 110) * 7 / 4);
        if (q->t % 9 == 0) estalla(q, (int16_t)(140 + azar(q) % 130), (int16_t)(q->dy > 100 ? 166 : 60 + q->dy + azar(q) % (110 - q->dy)));
        if (q->t < JEFE_CAE_T - 40) q->tiembla = 3;
        if (q->t < JEFE_CAE_T) return 0;
        q->estado = JE_VENCIDO; q->t = 0; q->inclina = 0; q->dy = 0;
        return 1;
    default:
        return 0;
    }
}
