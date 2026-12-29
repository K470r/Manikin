/* Nivel 1: enemigos, objetos y peligros de cada sala (ver core/objetos.h). Código portable. */
#include "core/mundo.h"
#include "core/partida.h"
#include "core/ajustes.h"

#define GRAV      64            /* gravedad de los que caminan (1/256 px por cuadro²) */
#define CAIDA_MAX 1536
#define LEJOS     400           /* px: los enemigos más lejos que esto de SERA no se mueven */

typedef struct { uint8_t vida, dano; int16_t mw, alto; } Datos;
static const Datos DATOS[] = {
    [COSA_RASTREADOR] = {4, 12, 22, 34},
    [COSA_TERRESTRE]  = {5, 15, 26, 40},
    [COSA_ROEDOR]     = {1,  8, 22, 22},
    [COSA_MANIQUI]    = {8, 14,  8, 58},
    [COSA_VAINA]      = {4, 10, 16, 40},
    [COSA_SOLDADO]    = {8, 15, 10, 82},
};
#define ES_ENEMIGO(t) ((t) <= COSA_SOLDADO)

int objeto_caja(uint8_t tipo, int16_t *media_w, int16_t *alto)
{
    if (tipo == OBJ_ORBE) { *media_w = 6; *alto = 12; return 1; }
    if (!ES_ENEMIGO(tipo)) { *media_w = 10; *alto = 24; return 0; }
    *media_w = DATOS[tipo].mw; *alto = DATOS[tipo].alto;
    return 1;
}

static int16_t absi(int32_t v) { return (int16_t)(v < 0 ? -v : v); }

/* azar barato y repetible */
static uint16_t azar(Mundo *m, uint8_t k)
{
    uint16_t v = (uint16_t)(m->t * 25173u + k * 13849u + 0x3A5Cu);
    v ^= v >> 7; v ^= (uint16_t)(v << 9); v ^= v >> 13;
    return v;
}

/* ¿la caja de SERA toca la caja [cx - mw, cx + mw) x [y0, y1)? */
static int toca_sera(const Jugador *j, int32_t cx, int32_t mw, int32_t y0, int32_t y1)
{
    int32_t x = a_px(j->x), y = a_px(j->y), h = jugador_alto(j);
    return x + J_ANCHO / 2 > cx - mw && x - J_ANCHO / 2 < cx + mw && y > y0 && y - h < y1;
}

/* caja del objeto: arriba y abajo (px) */
static void caja(const Obj *o, int32_t *y0, int32_t *y1)
{
    int16_t mw, alto;
    objeto_caja(o->tipo, &mw, &alto);
    int32_t y = a_px(o->y);
    if (o->tipo == COSA_RASTREADOR || o->tipo == COSA_VAINA || o->tipo == OBJ_ORBE) { *y0 = y - alto / 2; *y1 = y + alto / 2; }
    else { *y0 = y - alto; *y1 = y; }
}

static void avisar(Mundo *m, uint8_t a, uint8_t n)
{
    m->aviso_obj = a; m->aviso_n = n; m->aviso_t = 150;
}

/* golpe a SERA, o al cuerpo solo (la barra baja de golpe, menos con Guardia) */
static void golpear(Jugador *j, uint8_t dano, int32_t desde_x)
{
    if (j->estado == E_SOLO || j->estado == E_DESACOPLE) {
        if (!j->invuln) {
            uint16_t q = aj.guardia ? 20 : 60;
            j->barra = j->barra > q ? j->barra - q : 0;
            j->invuln = 30;
        }
    } else jugador_dano(j, dano, desde_x);
}

/* --- creación ------------------------------------------------------------------------------------------------- */
static int ya_tomado(const Cosa *c)
{
    switch (c->tipo) {
    case COSA_CHISPA:    return (aj.mejoras & M_CHISPA) != 0;
    case COSA_BARRIDA:   return (aj.mejoras & M_BARRIDA) != 0;
    case COSA_CELDA:     return (partida.celdas >> (c->extra - 1)) & 1;
    case COSA_FRAGMENTO: return (partida.fragmentos >> (c->extra - 1)) & 1;
    case COSA_MAPA:      return 0;                  /* el directorio queda en la pared */
    case COSA_TERMINAL:  return 0;
    case COSA_MANIQUI:   return c->extra == 1 && !(aj.mejoras & M_CHISPA);    /* los de ventas: al volver con la Chispa */
    case COSA_JEFE:      return 1;                  /* el de la vitrina vieja: el de verdad es core/jefe.c */
    default:             return 0;
    }
}

void objetos_init(Mundo *m)
{
    m->n_obj = 0;
    for (int i = 0; i < TIRO_MAX; i++) m->tiro[i].vida = 0;
    const Sala *s = &m->sala;
    for (uint8_t i = 0; i < s->n_cosas && m->n_obj < OBJ_MAX; i++) {
        const Cosa *c = &s->cosas[i];
        if (ya_tomado(c)) continue;
        Obj *o = &m->obj[m->n_obj++];
        uint8_t *b = (uint8_t *)o;
        for (unsigned k = 0; k < sizeof(*o); k++) b[k] = 0;
        o->tipo = c->tipo; o->activo = 1; o->extra = c->extra;
        o->x = (int32_t)c->x * SUB; o->y = (int32_t)c->y * SUB;
        o->dir = c->x < s->w * 4 ? 1 : -1;             /* miran hacia el centro de la sala */
        o->x0 = c->x - 96; o->x1 = c->x + 96; o->y0 = c->y;
        if (ES_ENEMIGO(c->tipo)) o->vida = DATOS[c->tipo].vida;
        if (c->tipo == COSA_CABLE_PELADO) { o->x0 = c->x; o->x1 = c->extra; }
        if (c->tipo == COSA_MANIQUI && c->extra == 1) o->estado = OE_DUERME;    /* quieto entre los de la vitrina */
        if (c->tipo == COSA_SOLDADO && c->extra) o->dir = -o->dir;      /* empieza la patrulla hacia el otro lado */
        if (c->tipo == COSA_VAINA) { o->dir = c->x < s->w * 4 ? 1 : -1; o->t = 20; }     /* no empieza escupiendo */
        /* el rastreador de la alarma de electrónica entra al tomar la Chispa */
        if (c->tipo == COSA_RASTREADOR && c->extra == 1 && !(aj.mejoras & M_CHISPA)) o->activo = 0;
        /* los roedores del patio de comidas esperan a que el rastreador los llame */
        if (c->tipo == COSA_ROEDOR && c->extra == LLAMA) o->activo = 0;
    }
}

/* --- movimiento de los que caminan ------------------------------------------------------------------------------ */
static int en_piso(const Sala *s, int32_t x, int32_t y)
{
    if (sala_solida(s, x, y)) return 1;
    for (uint8_t i = 0; i < s->n_bloq; i++) {           /* una escotilla cerrada también se pisa */
        const Bloqueo *b = &s->bloq[i];
        if (x >= b->x0 && x < b->x1 && y >= b->y0 && y < b->y1) return 1;
    }
    return 0;
}

/* un paso horizontal de v (1/256 px) por el piso; devuelve 1 si chocó o llegó a un borde (y no se cae) */
static int andar(const Sala *s, Obj *o, int32_t v, int caer_bordes)
{
    int16_t mw, alto;
    objeto_caja(o->tipo, &mw, &alto);
    int32_t nx = o->x + v, px = a_px(nx), py = a_px(o->y);
    int32_t frente = px + (v > 0 ? mw : -mw);
    if (sala_solida(s, frente, py - 4) || sala_solida(s, frente, py - alto / 2) || sala_solida(s, frente, py - alto + 2))
        return 1;
    if (!caer_bordes && en_piso(s, a_px(o->x), py) && !en_piso(s, frente, py)) return 1;
    o->x = nx;
    return 0;
}

static void caer(const Sala *s, Obj *o)
{
    int32_t px = a_px(o->x), py = a_px(o->y);
    if (en_piso(s, px, py) && o->vy >= 0) { o->vy = 0; return; }
    o->vy += GRAV;
    if (o->vy > CAIDA_MAX) o->vy = CAIDA_MAX;
    int32_t ny = o->y + o->vy;
    for (int32_t y = py + 1; y <= a_px(ny); y++)
        if (en_piso(s, px, y)) { o->y = (int32_t)y * SUB; o->vy = 0; return; }
    o->y = ny;
    if (a_px(o->y) > s->h * 8 + 64) o->activo = 0;      /* se cayó fuera de la sala */
}

/* ¿ve a SERA? delante (o a cualquier lado si ambos = 1), a menos de dist px y a la misma altura más o menos */
static int ve(const Mundo *m, const Obj *o, int32_t dist, int32_t alto, int ambos)
{
    const Jugador *j = &m->j;
    if (j->estado == E_APAGADO) return 0;
    int32_t dx = a_px(j->x) - a_px(o->x), dy = a_px(j->y) - a_px(o->y);
    if (absi(dx) > dist || absi(dy) > alto) return 0;
    return ambos || (dx > 0) == (o->dir > 0);
}

/* ¿hay algo sólido entre dos puntos? Una muestra cada 8 px del eje más largo: ninguna losa es más delgada */
static int despejado(const Sala *s, int32_t x, int32_t y, int32_t x1, int32_t y1)
{
    int16_t dx = (int16_t)(x1 - x), dy = (int16_t)(y1 - y), ax = absi(dx), ay = absi(dy);
    int16_t n = (int16_t)((ax > ay ? ax : ay) >> 3);
    if (!n) return 1;
    int32_t px = x * SUB, py = y * SUB, vx = (int32_t)dx * SUB / n, vy = (int32_t)dy * SUB / n;
    while (n-- > 0) {
        if (sala_solida(s, a_px(px), a_px(py))) return 0;
        px += vx; py += vy;
    }
    return 1;
}

/* Nadie dispara sin ver a SERA (Edwin, 29 dic): tiene que estar delante de sus ojos, dentro de un cono de unos 60 grados
 * hacia arriba y hacia abajo, y sin paredes ni pisos en medio de su cabeza o su pecho. ojo: px sobre o->y */
static int mira(const Mundo *m, const Obj *o, int32_t dist, int32_t alto, int16_t ojo)
{
    if (!ve(m, o, dist, alto, 0)) return 0;
    const Jugador *j = &m->j;
    int32_t x = a_px(o->x) + o->dir * 8, y = a_px(o->y) - ojo, jx = a_px(j->x), jy = a_px(j->y), h = jugador_alto(j);
    int32_t frente = (jx - x) * o->dir, dy = jy - h / 2 - y;
    if (frente <= 0 || absi(dy) > 2 * frente) return 0;
    return despejado(&m->sala, x, y, jx, jy - h / 2) || despejado(&m->sala, x, y, jx, jy - h + 6);
}

static Tiro *disparar(Mundo *m, int32_t x, int32_t y, int16_t vx, int16_t vy, uint8_t dano)
{
    for (int i = 0; i < TIRO_MAX; i++) {
        Tiro *t = &m->tiro[i];
        if (t->vida) continue;
        t->x = x * SUB; t->y = y * SUB; t->vx = vx; t->vy = vy; t->vida = 150; t->dano = dano; t->espora = 0;
        return t;
    }
    return 0;
}

static void cambiar(Obj *o, uint8_t e) { o->estado = e; o->t = 0; }

/* el rastreador que llama (extra = LLAMA): cada OLEADA_T cuadros que ve a SERA entran los roedores, uno por cada lado, por el
 * borde de la pantalla y por el piso donde está ella. Los que ya cayeron vuelven a salir, hasta OLEADAS veces. */
static int entrar_en(Mundo *m, Obj *r, int32_t x)
{
    const Sala *s = &m->sala;
    int32_t y = a_px(m->j.y) - 8;
    if (x < 40 || x > s->w * 8 - 40) return 0;
    for (int n = 0; n < 40; n++, y += 8) {
        /* un piso con sitio encima; ni una cercha ni el borde de la fuente */
        if (!sala_solida(s, x, y) || !sala_solida(s, x - 56, y) || !sala_solida(s, x + 56, y)) continue;
        y &= ~7;
        if (sala_solida(s, x - 24, y - 4) || sala_solida(s, x, y - 4) || sala_solida(s, x + 24, y - 4)) continue;
        r->x = x * SUB; r->y = y * SUB; r->vy = 0; r->golpe = 0;
        r->vida = DATOS[COSA_ROEDOR].vida; r->dir = a_px(m->j.x) > x ? 1 : -1; r->activo = 1;
        r->x0 = 0; r->x1 = s->w * 8;     /* entra corriendo y sigue de largo: su ronda es todo el piso */
        cambiar(r, OE_ANDA);
        return 1;
    }
    return 0;
}

static int entrar_roedor(Mundo *m, Obj *r, int lado)       /* si de ese lado no cabe, por el otro y más atrás */
{
    int32_t sx = a_px(m->j.x);
    for (int d = ENTRA_X; d <= ENTRA_X + 144; d += 48)
        if (entrar_en(m, r, sx + lado * d) || entrar_en(m, r, sx - lado * (d + 24))) return 1;
    return 0;
}

static void llamar(Mundo *m, Obj *o)
{
    if (o->oleadas >= OLEADAS || (o->oleadas && ++o->t < OLEADA_T)) return;
    int lado = 1, salen = 0;
    for (uint8_t i = 0; i < m->n_obj; i++) {
        Obj *r = &m->obj[i];
        if (r->tipo != COSA_ROEDOR || r->extra != LLAMA) continue;
        if (!r->activo) salen += entrar_roedor(m, r, lado);
        lado = -lado;
    }
    if (salen) { o->oleadas++; o->t = 0; m->alarma = 90; }
}

/* --- cada enemigo ---------------------------------------------------------------------------------------------- */
/* Los que vuelan y los bichos del piso hacen siempre la misma ronda, esté donde esté SERA (Edwin, 29 dic): así se aprende y
 * se esquiva. Solo el maniquí poseído y el soldado van por ella. */

/* el rastreador va y viene de x0 a x1: en las puntas vuela a su altura y en el medio baja PICADA px */
static void paso_rastreador(Mundo *m, Obj *o)
{
    const Sala *s = &m->sala;
    if (ve(m, o, 176, 140, 1)) {        /* la vio: ojo encendido y alarma, pero no deja su ronda */
        if (o->estado != OE_VA) { cambiar(o, OE_VA); m->alarma = 90; }
        if (o->extra == LLAMA) llamar(m, o);
    } else if (o->estado == OE_VA) cambiar(o, OE_ANDA);
    int32_t px = a_px(o->x);
    if (px >= o->x1) o->dir = -1; else if (px <= o->x0) o->dir = 1;
    if (sala_solida(s, px + o->dir * DATOS[COSA_RASTREADOR].mw, a_px(o->y))) o->dir = -o->dir;     /* una pared acorta la ronda */
    o->x += o->dir * 192;
    int16_t media = (int16_t)((o->x1 - o->x0) >> 1), d = (int16_t)(a_px(o->x) - o->x0 - media);
    if (d < 0) d = -d;
    int32_t meta = o->y0;
    if (d < media) { int16_t q = (int16_t)(((int32_t)d << 6) / media); meta += PICADA - ((PICADA * q * q) >> 12); }
    int32_t dy = meta * SUB - o->y;     /* hasta tomar su curva, sin saltos */
    o->y += dy > 320 ? 320 : dy < -320 ? -320 : dy;
}

/* la ronda de los del piso: de x0 a x1, y antes si hay pared o borde */
static void ronda(const Sala *s, Obj *o, int16_t v)
{
    int32_t px = a_px(o->x);
    if (px >= o->x1) o->dir = -1; else if (px <= o->x0) o->dir = 1;
    if (andar(s, o, o->dir * v, 0)) o->dir = -o->dir;
}

static void paso_terrestre(Mundo *m, Obj *o)
{
    const Sala *s = &m->sala;
    caer(s, o);
    o->t++;
    if (o->estado == OE_MIRA) {         /* se planta, barre con el ojo y pita; después sigue su ronda */
        if (o->t > 36) cambiar(o, OE_ANDA);
        return;
    }
    ronda(s, o, 160);
    if (o->t > TERRESTRE_CALLA && ve(m, o, 160, 48, 0)) { cambiar(o, OE_MIRA); m->alarma = 90; }
}

static void paso_roedor(Mundo *m, Obj *o)
{
    const Sala *s = &m->sala;
    caer(s, o);
    if (o->estado == OE_PARA) {         /* muerde el cable un rato */
        if (++o->t > 40) cambiar(o, OE_ANDA);
        return;
    }
    if (o->estado == OE_DISPARA) {      /* clava el aguijón (acaba de tocar a SERA) */
        if (++o->t > ROEDOR_PICA_T) cambiar(o, OE_ANDA);
        return;
    }
    ronda(s, o, 352);
    if (++o->t > 120 && !(azar(m, o->tipo) & 3)) cambiar(o, OE_PARA);
}

/* el maniquí torpe (Edwin, 17 dic: "su IA debe ser más torpe") */
static void paso_maniqui(Mundo *m, Obj *o, uint8_t k)
{
    const Sala *s = &m->sala;
    caer(s, o);
    if (o->vy) return;                  /* cayendo: no hace nada */
    o->t++;
    switch (o->estado) {
    case OE_DUERME:                     /* parece un maniquí más hasta que SERA está cerca */
        o->t = 0;
        if (ve(m, o, 112, 64, 1)) cambiar(o, OE_MIRA);
        break;
    case OE_ANDA:
        if (andar(s, o, o->dir * 150, 1)) { cambiar(o, OE_PARA); break; }
        if (ve(m, o, 192, 64, 1)) { cambiar(o, OE_MIRA); break; }
        if (o->t > 90 && !(azar(m, k) & 127)) cambiar(o, OE_TROPIEZA);
        break;
    case OE_PARA:                       /* chocó: tarda en darse vuelta */
        if (o->t > 45) { o->dir = -o->dir; cambiar(o, OE_ANDA); }
        break;
    case OE_MIRA:                       /* la ve con retraso: se queda mirando */
        if (o->t > 50) { o->dir = a_px(m->j.x) > a_px(o->x) ? 1 : -1; cambiar(o, OE_VA); }
        break;
    case OE_VA:                         /* va hacia SERA, recto; no se da vuelta en seguida si ella lo pasa */
        if (andar(s, o, o->dir * 200, 1)) { cambiar(o, mira(m, o, 224, 40, MANIQUI_OJO) ? OE_DISPARA : OE_PARA); break; }     /* algo le corta el paso */
        if (o->t > 70) {
            int dir = a_px(m->j.x) > a_px(o->x) ? 1 : -1;
            if (dir != o->dir || !ve(m, o, 256, 96, 1)) cambiar(o, ve(m, o, 256, 96, 1) ? OE_MIRA : OE_ANDA);
            else if (mira(m, o, 224, 40, MANIQUI_OJO)) cambiar(o, OE_DISPARA);
            else o->t = 40;
        }
        if (!(azar(m, k) & 255)) cambiar(o, OE_TROPIEZA);
        break;
    case OE_DISPARA:                    /* se planta, tarda en apuntar y tira una vez, siempre recto */
        if (o->t == MANIQUI_TIRA && !mira(m, o, 256, 96, MANIQUI_OJO)) { cambiar(o, OE_MIRA); break; }      /* se le fue: baja el arma */
        if (o->t == MANIQUI_TIRA) disparar(m, a_px(o->x) + o->dir * 34, a_px(o->y) - 44, o->dir * 512, 0, 8);
        if (o->t > MANIQUI_BAJA) cambiar(o, OE_MIRA);
        break;
    default:                            /* se tropieza y se queda quieto */
        if (o->t > 30) cambiar(o, OE_ANDA);
        break;
    }
}

static void paso_vaina(Mundo *m, Obj *o)
{
    /* respira hasta que ve a SERA delante; entonces carga (se nota) y escupe. Si la pierde de vista, no escupe */
    if (o->t < VAINA_CARGA_T - 1) { o->t++; return; }
    if (o->t == VAINA_CARGA_T - 1) { if (!(m->t & 3) && mira(m, o, 208, 120, 0)) o->t++; return; }
    if (++o->t >= VAINA_TIRA) {
        if (!mira(m, o, 208, 120, 0)) { o->t = VAINA_CARGA_T - 1; return; }
        int32_t px = a_px(o->x) + o->dir * 14, py = a_px(o->y);
        int32_t dx = a_px(m->j.x) - px, dy = a_px(m->j.y) - 28 - py;
        int32_t ax = absi(dx), ay = absi(dy), mx = ax > ay ? ax : ay;
        if (!mx) mx = 1;
        int16_t vx = (int16_t)(dx * 384 / mx), vy = (int16_t)(dy * 384 / mx);
        Tiro *t = disparar(m, px, py, vx, vy, 8);
        if (t) t->espora = 1;
        o->t = 0;
    }
}

/* patrulla; si ve a SERA dispara una ráfaga, avanza hacia ella y vuelve a disparar */
static void paso_soldado(Mundo *m, Obj *o)
{
    const Sala *s = &m->sala;
    caer(s, o);
    o->t++;
    int32_t dx = a_px(m->j.x) - a_px(o->x);
    switch (o->estado) {
    case OE_DISPARA:
        if (o->t == 20 || o->t == 30 || o->t == 40) {       /* no gira en plena ráfaga: si la pierde de vista, la corta */
            if (!mira(m, o, 256, 96, SOLDADO_OJO)) { cambiar(o, OE_VA); break; }
            disparar(m, a_px(o->x) + o->dir * 30, a_px(o->y) - 52, o->dir * 768, 0, 10);
        }
        if (o->t > 70) cambiar(o, ve(m, o, SOLDADO_SIGUE, 96, 1) ? OE_VA : OE_ANDA);
        break;
    case OE_VA: {
        int quieto = 1;
        o->dir = dx > 0 ? 1 : -1;
        if (absi(dx) > 88) { quieto = andar(s, o, o->dir * 192, 0); }      /* guarda distancia y no se cae */
        if (o->t > 60 || (quieto && o->t > 30)) {
            if (mira(m, o, 224, 64, SOLDADO_OJO)) cambiar(o, OE_DISPARA);
            else if (quieto || !ve(m, o, SOLDADO_SIGUE, 96, 1)) cambiar(o, OE_ANDA);
        }
        break; }
    default:
        if (andar(s, o, o->dir * 128, 0)) o->dir = -o->dir;
        if (mira(m, o, 224, 64, SOLDADO_OJO)) cambiar(o, OE_DISPARA);
        break;
    }
}

/* --- objetos y peligros ------------------------------------------------------------------------------------------ */
static void tomar(Mundo *m, Obj *o)
{
    Jugador *j = &m->j;
    switch (o->tipo) {
    case COSA_CHISPA:
        aj.mejoras |= M_CHISPA; partida.mejoras |= M_CHISPA; avisar(m, OAV_CHISPA, 0);
        for (uint8_t i = 0; i < m->n_obj; i++) {      /* la alarma: entra el rastreador */
            Obj *r = &m->obj[i];
            if (r->tipo != COSA_RASTREADOR || r->extra != 1) continue;
            r->activo = 1; m->alarma = 120;
            int32_t a = a_px(o->x), b = a_px(r->x);       /* su ronda: de donde entra hasta donde estaba la Chispa */
            r->x0 = a < b ? a : b; r->x1 = a < b ? b : a; r->dir = a > b ? 1 : -1;
        }
        break;
    case COSA_BARRIDA: aj.mejoras |= M_BARRIDA; partida.mejoras |= M_BARRIDA; avisar(m, OAV_BARRIDA, 0); break;
    case COSA_CELDA:
        partida.celdas |= (uint8_t)(1 << (o->extra - 1));
        partida.energia_max += 25;
        j->energia = partida.energia_max;
        avisar(m, OAV_CELDA, 0);
        break;
    case COSA_FRAGMENTO:
        partida.fragmentos |= (uint16_t)(1 << (o->extra - 1));
        avisar(m, OAV_FRAGMENTO, (uint8_t)o->extra);
        break;
    case OBJ_ORBE:
        j->energia = j->energia + 10 > partida.energia_max ? partida.energia_max : j->energia + 10;
        break;
    default: return;
    }
    o->activo = 0;
}

static void paso_cosa(Mundo *m, Obj *o)
{
    Jugador *j = &m->j;
    int32_t ox = a_px(o->x), oy = a_px(o->y);
    switch (o->tipo) {
    case COSA_CHISPA: case COSA_BARRIDA: case COSA_CELDA: case COSA_FRAGMENTO:
        if (j->estado != E_SOLO && toca_sera(j, ox, 10, oy - 24, oy)) tomar(m, o);
        break;
    case OBJ_ORBE:
        if (++o->t > 400) { o->activo = 0; break; }
        if (toca_sera(j, ox, 6, oy - 6, oy + 6)) tomar(m, o);
        break;
    case COSA_PEDESTAL:                 /* parada sobre el pedestal: recarga y guarda (una vez por visita) */
        if (!o->estado && j->en_suelo && j->estado == E_NORMAL && absi(a_px(j->x) - ox) < 12) {
            o->estado = 1;
            j->energia = partida.energia_max;
            partida.sala_guardado = m->sala_id;
            m->guardar = 1;
            avisar(m, OAV_GUARDADO, 0);
        }
        if (o->estado && absi(a_px(j->x) - ox) > 40) o->estado = 0;
        break;
    case COSA_MAPA:
        if (!partida.mapa && toca_sera(j, ox, 16, oy - 48, oy)) { partida.mapa = 1; avisar(m, OAV_MAPA, 0); }
        break;
    case COSA_TERMINAL:
        if (!partida.terminal && toca_sera(j, ox, 16, oy - 48, oy)) {
            partida.terminal = 1; avisar(m, OAV_TERMINAL, 0); mundo_bloqueos(m);
        }
        break;
    case COSA_SALIDA:
        if (!m->fin && toca_sera(j, ox, 24, oy - 64, oy)) { m->fin = 1; avisar(m, OAV_SALIDA, 0); }
        break;
    case COSA_CABLE_PELADO:             /* quema a quien lo pise; chisporrotea */
        if (j->en_suelo && absi(a_px(j->y) - oy) < 4 && a_px(j->x) + J_ANCHO / 2 > o->x0 && a_px(j->x) - J_ANCHO / 2 < o->x1)
            jugador_dano(j, 8, (int32_t)(a_px(j->x) < (o->x0 + o->x1) / 2 ? a_px(j->x) + 40 : a_px(j->x) - 40) * SUB);
        break;
    case COSA_VAPOR:                    /* chorro: 40 cuadros de cada 120, 16 px de ancho y 64 de alto */
        o->t = (uint16_t)((m->t + (uint16_t)ox) % 120);
        o->estado = o->t < 40;
        if (o->estado && toca_sera(j, ox, 8, oy - 64, oy)) jugador_dano(j, 6, (int32_t)(ox + (a_px(j->x) < ox ? 40 : -40)) * SUB);
        break;
    default: break;
    }
}

/* --- un cuadro ------------------------------------------------------------------------------------------------- */
static void soltar_orbe(Mundo *m, const Obj *o, uint8_t k)
{
    if (azar(m, k) % 3) return;
    for (int i = 0; i < OBJ_MAX; i++) {
        Obj *n = &m->obj[i];
        if (i < m->n_obj && (n->activo || n->extra == LLAMA)) continue;      /* ese lugar es de un roedor que puede volver */
        uint8_t *b = (uint8_t *)n;
        for (unsigned q = 0; q < sizeof(*n); q++) b[q] = 0;
        n->tipo = OBJ_ORBE; n->activo = 1;
        n->x = o->x;
        int32_t y0, y1;
        caja(o, &y0, &y1);
        n->y = (int32_t)((y0 + y1) / 2) * SUB;
        if (i >= m->n_obj) m->n_obj = (uint8_t)(i + 1);
        return;
    }
}

void objetos_paso(Mundo *m)
{
    Jugador *j = &m->j;
    if (m->aviso_t) m->aviso_t--;
    if (m->alarma) m->alarma--;
    for (uint8_t i = 0; i < m->n_obj; i++) {
        Obj *o = &m->obj[i];
        if (!o->activo) continue;
        if (!ES_ENEMIGO(o->tipo)) { paso_cosa(m, o); continue; }
        if (o->golpe) o->golpe--;
        if (o->estado == OE_MUERE) { if (++o->t > 16) { o->activo = 0; soltar_orbe(m, o, i); } continue; }
        if (absi(a_px(o->x) - a_px(j->x)) > LEJOS) continue;
        switch (o->tipo) {
        case COSA_RASTREADOR: paso_rastreador(m, o); break;
        case COSA_TERRESTRE:  paso_terrestre(m, o); break;
        case COSA_ROEDOR:     paso_roedor(m, o); break;
        case COSA_MANIQUI:    paso_maniqui(m, o, i); break;
        case COSA_VAINA:      paso_vaina(m, o); break;
        default:              paso_soldado(m, o); break;
        }
        if (!o->activo) continue;
        int16_t mw = DATOS[o->tipo].mw;
        int32_t ox = a_px(o->x), y0, y1;
        caja(o, &y0, &y1);
        /* los disparos de SERA */
        for (int k = 0; k < CHISPA_MAX; k++) {
            Chispa *c = &j->chispa[k];
            if (!c->vida) continue;
            int32_t cx = a_px(c->x), cy = a_px(c->y);
            if (cx >= ox - mw && cx < ox + mw && cy >= y0 - (o->tipo == COSA_ROEDOR ? 14 : 0) && cy < y1) {      /* al roedor, también en la cola: agachada, SERA le acierta */
                c->vida = 0; o->golpe = 6;
                if (o->vida) o->vida--;
                if (!o->vida) { cambiar(o, OE_MUERE); break; }
                if (o->tipo == COSA_MANIQUI && (o->estado == OE_ANDA || o->estado == OE_DUERME)) cambiar(o, OE_MIRA);   /* torpe hasta para eso */
            }
        }
        if (o->estado == OE_MUERE) continue;
        if (toca_sera(j, ox, mw - 2, y0 + 2, y1)) {
            golpear(j, DATOS[o->tipo].dano, o->x);
            /* el roedor pica si la tiene delante y después sigue de largo: no se da vuelta por ella */
            if (o->tipo == COSA_ROEDOR && o->estado == OE_ANDA && o->t > ROEDOR_CALMA && (a_px(j->x) > ox) == (o->dir > 0)) cambiar(o, OE_DISPARA);
        }
        /* Guardia II: el cuerpo solo dispara a lo que se acerca */
        if (aj.guardia >= 2 && j->estado == E_SOLO && !j->dron.volviendo) {
            int32_t dx = absi(ox - a_px(j->x)), dy = absi((y0 + y1) / 2 - (a_px(j->y) - 30));
            if (dx < 144 && dy < 64) jugador_torreta(j, ox, (y0 + y1) / 2);
        }
    }
    /* tiros de los enemigos */
    for (int i = 0; i < TIRO_MAX; i++) {
        Tiro *t = &m->tiro[i];
        if (!t->vida) continue;
        t->vida--;
        t->x += t->vx; t->y += t->vy;
        int32_t tx = a_px(t->x), ty = a_px(t->y);
        if (sala_solida(&m->sala, tx, ty)) { t->vida = 0; continue; }
        if (toca_sera(j, tx, 3, ty - 3, ty + 3)) { golpear(j, t->dano, t->x); t->vida = 0; }
    }
}
