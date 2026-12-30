/* Qué suena y cuándo (docs/TECNICA_MUNDOS.md, sección 37). Cada canal toca como mucho un sonido nuevo por cuadro: el más importante. */
#include "sonidos.h"
#include "sonidos_res.h"
#include "core/sera_anim.h"

typedef struct { const u8 *datos; u32 largo; u8 canal, prio; } Son;
static const Son SONES[SON_TOTAL] = {
#define SON(n, c, p) { n, sizeof(n), c, p },
    SONIDOS
#undef SON
};
static const SoundPCMChannel CANAL[4] = { SOUND_PCM_CH1, SOUND_PCM_CH1, SOUND_PCM_CH2, SOUND_PCM_CH3 };

u16 sonidos_n[SON_TOTAL];                               /* cuántas veces se pidió cada uno (lo leen las pruebas) */

void sonar(u8 son)
{
    const Son *s = &SONES[son];
    sonidos_n[son]++;
    XGM2_playPCMEx(s->datos, s->largo, CANAL[s->canal], s->prio, FALSE, FALSE);
}

static u8 pide[4];                                      /* por canal: el sonido + 1 */
static void quiero(u8 son)
{
    const Son *s = &SONES[son];
    u8 *q = &pide[s->canal];
    if (!*q || SONES[*q - 1].prio < s->prio) *q = son + 1;
}

/* lo del cuadro anterior */
static struct {
    u8 estado, en_suelo, retro, aterriza, doble, bloqueo, gira, energia, habilidad, anim, cuadro, alarma;
    s16 vy;
    u16 aviso_t;
    u8 chispa[CHISPA_MAX], tiro[TIRO_MAX];
    struct { u8 activo, estado, golpe; } obj[OBJ_MAX];
    u8 j_estado, j_golpe, j_perdidas, j_rayo, j_onda, j_tele, j_bolas, j_boom, j_cae[3];
    u16 j_t;
} a;

static u8 hay_bolas(const Jefe *q) { for (u16 i = 0; i < JEFE_BOLAS; i++) if (q->bola[i].vida == 255) return 1; return 0; }

static void guarda(const Mundo *m)
{
    const Jugador *j = &m->j;
    a.estado = j->estado; a.en_suelo = j->en_suelo; a.retro = j->retro; a.aterriza = j->aterriza; a.doble = j->doble_usado;
    a.bloqueo = j->bloqueo; a.gira = j->gira_aire; a.energia = j->energia; a.habilidad = j->habilidad; a.anim = j->anim;
    a.cuadro = j->cuadro; a.vy = j->vy; a.alarma = m->alarma; a.aviso_t = m->aviso_t;
    for (u16 i = 0; i < CHISPA_MAX; i++) a.chispa[i] = j->chispa[i].vida;
    if (m->sala_id == SALA_JEFE_CENTRO) {
        const Jefe *q = &m->jefe;
        a.j_estado = q->estado; a.j_t = q->t; a.j_golpe = q->golpe; a.j_perdidas = q->perdidas; a.j_rayo = q->rayo;
        a.j_onda = q->onda.vida; a.j_tele = q->tele.vida; a.j_boom = q->boom_t; a.j_bolas = hay_bolas(q);
        for (u16 i = 0; i < 3; i++) a.j_cae[i] = q->cae[i].vida;
        return;
    }
    const Obj *o = m->obj;
    for (u16 i = 0; i < m->n_obj; i++, o++) { a.obj[i].activo = o->activo; a.obj[i].estado = o->estado; a.obj[i].golpe = o->golpe; }
    for (u16 i = 0; i < TIRO_MAX; i++) a.tiro[i] = m->tiro[i].vida;
}

void sonidos_sala(const Mundo *m) { memset(&a, 0, sizeof(a)); guarda(m); memset(pide, 0, sizeof(pide)); }

/* --- SERA --------------------------------------------------------------------------------------------------------- */
static void de_sera(const Mundo *m)
{
    const Jugador *j = &m->j;
    if (j->estado != a.estado) switch (j->estado) {
        case E_DASH:      quiero(SON_IMPULSO); break;
        case E_BARRIDA:   quiero(SON_BARRIDA); break;
        case E_BOLA:      quiero(SON_BOLA); break;
        case E_DESACOPLE: quiero(SON_SUELTA_CABEZA); break;
        case E_ACOPLE:    quiero(SON_UNE_CABEZA); break;
        case E_APAGADO:   quiero(SON_APAGADO); break;
        default: break;
    }
    if (j->energia < a.energia) quiero(j->medio && a.energia - j->energia <= J_QUEMA ? SON_QUEMA : SON_HERIDA);
    if (j->bloqueo > a.bloqueo) quiero(SON_PARED);
    else if (j->doble_usado && !a.doble) quiero(SON_DOBLE);
    else if (a.en_suelo && !j->en_suelo && j->vy < 0 && j->estado == E_NORMAL) quiero(j->gira_aire ? SON_GIRO : SON_SALTO);
    if (j->en_suelo && !a.en_suelo && a.vy > 300) quiero(j->aterriza > a.aterriza ? SON_ATERRIZA_FUERTE : SON_ATERRIZA);
    if (j->retro == J_RETRO && a.retro != J_RETRO) quiero(SON_CHISPA);
    if (j->habilidad != a.habilidad) quiero(SON_ELIGE);
    if (j->cuadro != a.cuadro && j->en_suelo) {         /* el cuadro en que el pie toca el piso */
        u8 n = j->anim, camina = n == ANIM_CAMINA || (n >= ANIM_CAMINA_APUNTA && n <= ANIM_CAMINA_TIRA_ABA);
        u8 corre = n == ANIM_CORRE || (n >= ANIM_CORRE_APUNTA && n <= ANIM_CORRE_DIAG_ABA) || (n >= ANIM_CORRE_TIRA && n <= ANIM_CORRE_TIRA_ABA);
        if ((camina && j->cuadro == 3) || (corre && j->cuadro == 4)) quiero(SON_PASO_A);
        else if ((camina || corre) && j->cuadro == 9) quiero(SON_PASO_B);
    }
    for (u16 i = 0; i < CHISPA_MAX; i++)                /* la bala dio en algo (si se le acabó la vida, no) */
        if (a.chispa[i] > 1 && !j->chispa[i].vida) quiero(SON_CHOCA);
}

/* --- enemigos, objetos y peligros: solo lo que está en la pantalla o al borde ------------------------------------------- */
static void del_mundo(const Mundo *m, s16 cx, s16 cy)
{
    if (m->alarma > a.alarma) quiero(SON_ALARMA);
    if (m->aviso_t > a.aviso_t) switch (m->aviso_obj) {
        case OAV_CHISPA: case OAV_BARRIDA: case OAV_CELDA: case OAV_FRAGMENTO: quiero(SON_MEJORA); break;
        case OAV_GUARDADO: quiero(SON_GUARDA); break;
        default: quiero(SON_TERMINAL); break;
    }
    const Obj *o = m->obj;
    for (u16 i = 0; i < m->n_obj; i++, o++) {
        u8 antes = a.obj[i].estado;
        if (o->estado == antes && o->golpe <= a.obj[i].golpe && o->activo == a.obj[i].activo) continue;     /* casi siempre */
        if (o->tipo == OBJ_ORBE) { if (a.obj[i].activo && !o->activo && o->t < 400) quiero(SON_ORBE); continue; }
        s16 dx = a_px(o->x) - cx, dy = a_px(o->y) - cy;
        if (dx < -24 || dx > 344 || dy < -8 || dy > 296) continue;
        u8 blando = o->tipo == COSA_VAINA;
        if (o->golpe > a.obj[i].golpe) quiero(blando ? SON_ACIERTA_BLANDO : SON_ACIERTA);
        if (o->estado == antes) continue;
        if (o->tipo == COSA_VAPOR) { if (o->estado) quiero(SON_VAPOR); }
        else if (o->tipo > COSA_SOLDADO) ;
        else if (o->estado == OE_MUERE) quiero(blando ? SON_EXPLOTA_BLANDO : SON_EXPLOTA);
        else if (o->estado == OE_TROPIEZA) quiero(SON_TROPIEZA);
        else if (o->estado == OE_DISPARA && o->tipo == COSA_ROEDOR) quiero(SON_PICA);
    }
    for (u16 i = 0; i < TIRO_MAX; i++) if (m->tiro[i].vida > a.tiro[i]) quiero(m->tiro[i].espora ? SON_ESCUPE : SON_TIRO);
}

/* --- el jefe -------------------------------------------------------------------------------------------------------- */
#define CRUZA(n) (q->t >= (n) && a.j_t < (n))            /* la escena corta avanza de a dos o tres cuadros */
static void del_jefe(const Jefe *q)
{
    if (q->estado != a.j_estado) {
        if (q->estado == JE_ARMA) quiero(SON_JEFE_LUZ);
        else if (q->estado == JE_CAE) quiero(SON_JEFE_PIERDE);
        else if (q->estado == JE_VENCIDO) quiero(SON_JEFE_CAE);
    } else if (q->estado == JE_ARMA) {
        if (CRUZA(JEFE_LUZ_T)) quiero(SON_JEFE_ARMA);
        if (CRUZA(JEFE_LUZ_T + JEFE_LINEA_T + JEFE_BRAZOS_T - 2)) quiero(SON_JEFE_ENCAJA);
        if (CRUZA(JEFE_ARMA_T - JEFE_RUGE_T + 6)) quiero(SON_JEFE_RUGE);
    }
    if (q->perdidas != a.j_perdidas) quiero(SON_JEFE_PIERDE);
    else if (q->golpe > a.j_golpe && q->estado == JE_PELEA) quiero(SON_ACIERTA);
    if (q->rayo != a.j_rayo && q->rayo) quiero(q->rayo == 1 ? SON_JEFE_CARGA : SON_JEFE_RAYO);
    if (q->onda.vida && !a.j_onda) quiero(SON_JEFE_PUNO);
    if (q->tele.vida && !a.j_tele) quiero(SON_JEFE_LANZA);
    if ((a.j_tele && !q->tele.vida && q->estado == JE_PELEA) || (q->estado == JE_CAE && q->boom_t && (q->t & 1))) quiero(SON_EXPLOTA);
    if (hay_bolas(q) && !a.j_bolas) quiero(SON_JEFE_ABANICO);
    for (u16 i = 0; i < 3; i++) if (q->cae[i].vida == 2 && a.j_cae[i] == 1) quiero(SON_JEFE_ENCAJA);
}

void sonidos_paso(const Mundo *m, s16 cam_x, s16 cam_y)
{
    de_sera(m);
    if (m->sala_id == SALA_JEFE_CENTRO) del_jefe(&m->jefe); else del_mundo(m, cam_x, cam_y);
    guarda(m);
    for (u16 c = 1; c < 4; c++) if (pide[c]) { sonar(pide[c] - 1); pide[c] = 0; }
}
