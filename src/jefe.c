/* Ver inc/jefe.h. */
#include "jefe.h"
#include "jefe_gen.h"
#include "fondo.h"
#include "jefe_res.h"

#define FX_N     4
#define POLVO_N  4
#define RAYO_N   10
#define LINEA_N  6
#define CABLES   3
#define CABLE_N  5
#define PISTON_N 3

typedef struct { Sprite *s; s16 x, y; u8 t; } Suelto;

static Sprite *izq, *der, *visor, *orbe, *cabeza, *tele[2], *maniqui;
static Sprite *s_bola[JEFE_BOLAS], *s_rayo[RAYO_N], *s_linea[LINEA_N], *s_cable[CABLES * CABLE_N], *s_piston[PISTON_N];
static Suelto fx[FX_N], polvo[POLVO_N];
static u16 b_boom[4], b_polvo[2], b_bola[2], b_cable[2];
static u16 vram, base_cuerpo;
static u8 filas;                /* primera fila del cuerpo que ya está en el plano B (28: ninguna) */
static u8 quedan;               /* al hundirse se borra de abajo arriba: filas que quedan */
static u8 danos;                /* celdas cambiadas: 1 el cuello, 2 el pecho */
static u8 luz, blanco, escena;
static u8 fr_izq, fr_der, espera_brazo;
static u8 sera_anim, sera_cuadro;
static s16 h_dx, h_inc, h_dy;   /* con qué se llenó la tabla de scroll */
static bool listo;

/* --- carga ------------------------------------------------------------------------------------------------------ */
static u16 reserva(u16 n)
{
    u16 v = vram;
    vram += n;
    if (vram > TILE_USER_MAX_INDEX) SYS_die("JEFE: SIN VRAM");
    return v;
}

static Sprite *nuevo(const SpriteDefinition *d, u16 base, u16 modo)
{
    Sprite *s = SPR_addSpriteEx(d, 0, 0, TILE_ATTR_FULL(PAL1, TRUE, FALSE, FALSE, base), SPR_FLAG_AUTO_VISIBILITY | modo);
    if (!s) SYS_die("JEFE: SIN SPRITES");
    SPR_setVisibility(s, HIDDEN);
    return s;
}

/* los que suben su dibujo cuando cambia, a un sitio suyo */
static Sprite *propio(const SpriteDefinition *d)
{
    return nuevo(d, reserva(d->maxNumTile), SPR_FLAG_AUTO_TILE_UPLOAD | SPR_FLAG_DISABLE_DELAYED_FRAME_UPDATE);
}

/* los que se repiten: todos sus dibujos quedan en la VRAM y los sprites solo eligen */
static void fijos(const SpriteDefinition *d, u16 *base, u16 n)
{
    for (u16 f = 0; f < n; f++) {
        const TileSet *t = d->animations[0]->frames[f]->tileset;
        base[f] = reserva(t->numTile);
        VDP_loadTileSet(t, base[f], DMA);
    }
}

static void elige(Sprite *s, const u16 *base, u16 f) { SPR_setFrame(s, f); SPR_setVRAMTileIndex(s, base[f]); }

static void ver(Sprite *s, bool si) { SPR_setVisibility(s, si ? AUTO_FAST : HIDDEN); }
static void en(Sprite *s, s16 x, s16 y) { SPR_setPosition(s, x, y); SPR_setVisibility(s, AUTO_FAST); }

static void fuera(Sprite **s, u16 n) { for (u16 i = 0; i < n; i++) if (s[i]) { SPR_releaseSprite(s[i]); s[i] = NULL; } }

static void quitar_escena(void)
{
    fuera(&maniqui, 1); fuera(s_linea, LINEA_N); fuera(s_cable, CABLES * CABLE_N);
    escena = 0;
}

void jefe_soltar(void)
{
    if (!listo) return;
    quitar_escena();
    fuera(&izq, 1); fuera(&der, 1); fuera(&visor, 1); fuera(&orbe, 1); fuera(&cabeza, 1); fuera(tele, 2);
    fuera(s_bola, JEFE_BOLAS); fuera(s_rayo, RAYO_N); fuera(s_piston, PISTON_N);
    for (u16 i = 0; i < FX_N; i++) fuera(&fx[i].s, 1);
    for (u16 i = 0; i < POLVO_N; i++) fuera(&polvo[i].s, 1);
    listo = FALSE;
}

void jefe_ocultar(void)
{
    if (!listo) return;
    Sprite *u[] = { izq, der, visor, orbe, cabeza, tele[0], tele[1], maniqui };
    for (u16 i = 0; i < 8; i++) if (u[i]) ver(u[i], FALSE);
    for (u16 i = 0; i < JEFE_BOLAS; i++) ver(s_bola[i], FALSE);
    for (u16 i = 0; i < RAYO_N; i++) ver(s_rayo[i], FALSE);
    for (u16 i = 0; i < PISTON_N; i++) ver(s_piston[i], FALSE);
    for (u16 i = 0; i < FX_N; i++) ver(fx[i].s, FALSE);
    for (u16 i = 0; i < POLVO_N; i++) ver(polvo[i].s, FALSE);
    if (escena) {
        for (u16 i = 0; i < LINEA_N; i++) ver(s_linea[i], FALSE);
        for (u16 i = 0; i < CABLES * CABLE_N; i++) ver(s_cable[i], FALSE);
    }
}

/* --- paletas ----------------------------------------------------------------------------------------------------- */
/* luz en dieciseisavos: 9 a oscuras, 16 la de siempre, 19 cuando vuelve. Los colores del HUD no cambian. */
#define HUD_COLORES 0x0AAE      /* 1, 2, 3, 5, 7, 9 y 11 */
static u16 alumbra(u16 c, u8 l)
{
    u16 r = ((c >> 1) & 7) * l, g = ((c >> 5) & 7) * l, b = ((c >> 9) & 7) * l;
    if (l < 14) { g -= g >> 3; b -= b >> 4; }           /* a oscuras queda la luz roja de la nave */
    r = (r + 8) >> 4; g = (g + 8) >> 4; b = (b + 8) >> 4;
    if (r > 7) r = 7;
    if (g > 7) g = 7;
    if (b > 7) b = 7;
    return b << 9 | g << 5 | r << 1;
}

static void poner_luz(u8 l, TransferMethod tm)
{
    static u16 p0[16], p3[16];
    luz = l;
    for (u16 i = 0; i < 16; i++) {
        p0[i] = alumbra(pal_jf_a0[i], l);
        p3[i] = HUD_COLORES >> i & 1 ? pal_jf_a3[i] : alumbra(pal_jf_a3[i], l);
    }
    PAL_setColors(0, p0, 16, tm); PAL_setColors(48, p3, 16, tm);
}

static u8 luz_de(const Jefe *q)
{
    switch (q->estado) {
    case JE_ESPERA: return 12;
    case JE_ARMA: return q->t < JEFE_LUZ_T ? 9 : q->t < JEFE_ARMA_T - JEFE_RUGE_T ? 11 : 16;
    case JE_VENCIDO: return q->t < 160 && q->t ? 19 : 17;
    default: return 16;
    }
}

/* --- plano B ------------------------------------------------------------------------------------------------------ */
static void filas_desde(u8 f, TransferMethod tm)
{
    while (filas > f) {
        filas--;
        VDP_setTileMapDataRowEx(BG_B, (const u16 *)jf_cuerpo_m + (u16)(filas * 40), base_cuerpo, filas, 0, 40, tm);
    }
}

static void celdas(const u8 *lista, u16 n)
{
    const u16 *p = (const u16 *)lista;
    for (; n--; p += 2) VDP_setTileMapXY(BG_B, p[1] + base_cuerpo, p[0] & 63, p[0] >> 6);
}

static void danar(const Jefe *q)
{
    if (filas || q->estado >= JE_CAE) return;
    if ((q->perdidas & JP_CABEZA) && !(danos & 1)) { celdas(jf_cuello, JF_CUELLO_N); danos |= 1; }
    if (q->perdidas == (JP_IZQ | JP_DER | JP_CABEZA) && (danos & 1) && !(danos & 2)) { celdas(jf_pecho, JF_PECHO_N); danos |= 2; }
}

/* se hunde en el piso: la fila que lo pasa se borra (si no, daría la vuelta al plano y saldría por arriba) */
static void hundir(const Jefe *q)
{
    static const u16 nada[40];
    for (u16 n = 0; n < 6 && quedan && (q->estado == JE_VENCIDO || quedan * 8 - 8 + JEFE_Y + q->dy > JEFE_PISO - 6); n++) {
        quedan--;
        VDP_setTileMapDataRow(BG_B, nada, quedan, 0, 40, DMA_QUEUE_COPY);
    }
}

/* línea roja: por dónde va, en px del dibujo; todo lo que queda debajo ya está armado */
static s16 linea_en(const Jefe *q)
{
    if (q->estado == JE_ESPERA || q->t < JEFE_LUZ_T) return 224;
    s16 k = q->t - JEFE_LUZ_T;
    return k >= JEFE_LINEA_T ? 0 : 216 - (s16)(mulu(k, 200) / JEFE_LINEA_T);
}

static u8 fila_de(const Jefe *q)
{
    if (q->estado == JE_VENCIDO) return 28;
    if (q->estado > JE_ARMA) return 0;
    s16 y = linea_en(q);
    return y <= 16 ? 0 : (y + 7) >> 3;
}

/* el cuerpo se corre y se inclina: el corrimiento crece de los pies a la cabeza */
static void lineas(const Jefe *q, s16 tb)
{
    VDP_setVerticalScroll(BG_A, -JEFE_Y - tb);
    VDP_setVerticalScroll(BG_B, -JEFE_Y - q->dy - tb);
    if (q->dx == h_dx && q->inclina == h_inc && q->dy == h_dy) return;
    h_dx = q->dx; h_inc = q->inclina; h_dy = q->dy;
    u32 *h = fondo_lineas(), *p = h;
    s32 paso = (s32)h_inc * 309, v = ((s32)h_dx << 16) + paso * (JEFE_SUELO + JEFE_Y + h_dy);     /* fila = línea - JEFE_Y - dy */
    s16 n = JEFE_SUELO + JEFE_Y + h_dy;
    if (n > 224) n = 224;
    for (s16 l = n; l--; v -= paso) *p++ = (u16)(v >> 16);
    for (s16 l = 224 - n; l--;) *p++ = (u16)h_dx;
    DMA_queueDma(DMA_VRAM, h, VDP_HSCROLL_TABLE, 448, 2);
}

u16 jefe_cargar(const Jefe *q, u16 idx)
{
    jefe_soltar();
    bool prendida = VDP_getEnable();
    VDP_setEnable(FALSE);
    VDP_loadTileData((const u32 *)jf_atrio_t, idx, JF_ATRIO_N, DMA);
    base_cuerpo = idx + JF_ATRIO_N;
    VDP_loadTileData((const u32 *)jf_cuerpo_t, base_cuerpo, JF_CUERPO_N, DMA);
    VDP_loadTileData((const u32 *)jf_danos_t, base_cuerpo + JF_CUERPO_N, JF_DANOS_N, DMA);
    vram = base_cuerpo + JF_CUERPO_N + JF_DANOS_N;
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    for (u16 f = 0; f < 28; f++) VDP_setTileMapDataRowEx(BG_A, (const u16 *)jf_atrio_m + f * 40, idx, f, 0, 40, DMA);
    filas = 28; danos = 0;
    filas_desde(fila_de(q), DMA);
    quedan = q->estado == JE_VENCIDO ? 0 : 28;
    if (!filas && (q->perdidas & JP_CABEZA)) {
        celdas(jf_cuello, JF_CUELLO_N); danos = 1;
        if (q->perdidas == (JP_IZQ | JP_DER | JP_CABEZA)) { celdas(jf_pecho, JF_PECHO_N); danos = 3; }
    }

    /* de delante hacia atrás */
    orbe = propio(&spr_jf_orbe);
    fijos(&spr_jf_bola, b_bola, 2); fijos(&spr_jf_boom, b_boom, 4); fijos(&spr_jf_polvo, b_polvo, 2);
    for (u16 i = 0; i < JEFE_BOLAS; i++) s_bola[i] = nuevo(&spr_jf_bola, b_bola[0], 0);
    for (u16 i = 0; i < FX_N; i++) { fx[i].s = nuevo(&spr_jf_boom, b_boom[0], 0); fx[i].t = 0; }
    visor = propio(&spr_jf_visor);
    s_rayo[0] = propio(&spr_jf_rayo);
    for (u16 i = 1; i < RAYO_N; i++) s_rayo[i] = nuevo(&spr_jf_rayo, s_rayo[0]->attribut & TILE_INDEX_MASK, 0);
    cabeza = propio(&spr_jf_cabeza);
    izq = propio(&spr_jf_izq);
    s_piston[0] = propio(&spr_jf_piston);
    for (u16 i = 1; i < PISTON_N; i++) s_piston[i] = nuevo(&spr_jf_piston, s_piston[0]->attribut & TILE_INDEX_MASK, 0);
    der = nuevo(&spr_jf_der, 0, SPR_FLAG_AUTO_VRAM_ALLOC | SPR_FLAG_AUTO_TILE_UPLOAD | SPR_FLAG_DISABLE_DELAYED_FRAME_UPDATE);
    tele[0] = propio(&spr_jf_tele);
    tele[1] = nuevo(&spr_jf_tele, tele[0]->attribut & TILE_INDEX_MASK, 0);
    if (q->estado <= JE_ARMA) {
        u16 b[1];
        fijos(&spr_jf_linea, b, 1); fijos(&spr_jf_cable, b_cable, 2);
        for (u16 i = 0; i < LINEA_N; i++) s_linea[i] = nuevo(&spr_jf_linea, b[0], 0);
        for (u16 i = 0; i < CABLES * CABLE_N; i++) s_cable[i] = nuevo(&spr_jf_cable, b_cable[0], 0);
        maniqui = nuevo(&spr_jf_maniqui, 0, SPR_FLAG_AUTO_VRAM_ALLOC | SPR_FLAG_AUTO_TILE_UPLOAD);
        escena = 1;
    }
    /* el último: si en una línea hay más de 320 px de sprites, que falte polvo y no un pedazo del jefe */
    for (u16 i = 0; i < POLVO_N; i++) { polvo[i].s = nuevo(&spr_jf_polvo, b_polvo[0], 0); polvo[i].t = 0; }
    listo = TRUE;
    fr_izq = fr_der = espera_brazo = 0;
    h_dx = 0x7FFF;
    s16 *h = (s16 *)fondo_lineas();
    memset(h, 0, 896); DMA_doDma(DMA_VRAM, h, VDP_HSCROLL_TABLE, 448, 2);
    poner_luz(luz_de(q), DMA); PAL_setPalette(PAL1, pal_jf_cuerpo, DMA); blanco = 0;
    lineas(q, 0);
    if (prendida) VDP_setEnable(TRUE);
    return vram;
}

/* --- cada cuadro -------------------------------------------------------------------------------------------------- */
static void lanza(Suelto *v, u16 n, s16 x, s16 y)
{
    u16 k = 0;
    for (u16 i = 0; i < n; i++) { if (!v[i].t) { k = i; break; } if (v[i].t > v[k].t) k = i; }      /* el más viejo */
    v[k].x = x; v[k].y = y; v[k].t = 1;
}

static void sueltos(void)
{
    for (u16 i = 0; i < FX_N; i++) {
        Suelto *v = &fx[i];
        if (!v->t) continue;
        u16 f = v->t++ >> 2;
        if (f > 3) { v->t = 0; ver(v->s, FALSE); continue; }
        elige(v->s, b_boom, f); en(v->s, v->x - 16, v->y - 16);
    }
    for (u16 i = 0; i < POLVO_N; i++) {
        Suelto *v = &polvo[i];
        if (!v->t) continue;
        if (++v->t > 20) { v->t = 0; ver(v->s, FALSE); continue; }
        elige(v->s, b_polvo, v->t >> 2 & 1); en(v->s, v->x - 16, v->y - 32 + (v->t > 10 ? v->t - 10 : 0));
    }
}

/* Lo que se desprende queda en el piso hasta que cae otra parte; todos los restos juntos solo se ven al final. En la misma
 * línea que SERA no caben más: 64 px de ella, 88 y 104 de los brazos y 48 de la cabeza son 304 de 320. */
static bool tirado(const Jefe *q, u8 k)
{
    if (!q->cae[k].vida) return FALSE;
    return k == q->ultima || q->estado == JE_VENCIDO || (q->estado == JE_CAE && q->t > 110);
}

static u8 giro(s16 ang, s16 min, s16 max) { return (ang < min ? 0 : ang > max ? max - min : ang - min) / JF_PASO; }

/* Un antebrazo nuevo por cuadro como mucho, y ninguno en el cuadro en que SERA cambia de dibujo (salvo que ya haya esperado
 * bastante): así la DMA no se pasa. El sitio va siempre con el dibujo que se ve. */
static void brazos(const Mundo *m, s16 tb)
{
    const Jefe *q = &m->jefe;
    s16 ix = 0, iy = 0, dx = 0, dy = 0, ai = q->ang_izq, ad = q->ang_der;
    bool vi = !(q->perdidas & JP_IZQ), vd = !(q->perdidas & JP_DER);
    if (q->estado == JE_ESPERA) vi = vd = FALSE;
    if (q->estado == JE_ARMA) {                                             /* llegan volando y se encajan */
        s16 f = JEFE_LUZ_T + JEFE_LINEA_T + JEFE_BRAZOS_T - q->t;
        if (f > JEFE_BRAZOS_T) vi = vd = FALSE;
        else if (f > 0) { ix = -f * 5; iy = -f * 3; dx = f * 3; dy = -f * 4; ai = -f * 4; ad = -f * 4; }
    }
    u8 ti = giro(ai, JF_IZQ_MIN, JF_IZQ_MAX), td = giro(ad, JF_DER_MIN, JF_DER_MAX);
    if (!vi) ti = JF_IZQ_CAIDO;
    if (!vd) td = JF_DER_CAIDO;
    bool sera = m->j.anim != sera_anim || m->j.cuadro != sera_cuadro;
    sera_anim = m->j.anim; sera_cuadro = m->j.cuadro;
    if ((ti != fr_izq || td != fr_der) && (!sera || espera_brazo > 1)) {
        static bool turno;
        if (ti != fr_izq && (turno || td == fr_der)) { fr_izq = ti; turno = FALSE; }
        else { fr_der = td; turno = TRUE; }
        espera_brazo = 0;
    } else if (sera) espera_brazo++;
    SPR_setFrame(izq, fr_izq); SPR_setFrame(der, fr_der);

    if (vi) {
        ix += JEFE_PX(q, JEFE_CODO_IZQ_X, JEFE_CODO_IZQ_Y); iy += JEFE_PY(q, JEFE_CODO_IZQ_Y) + tb;
        s16 ex = -(22 * q->extiende >> 8), ey = 34 * q->extiende >> 8;
        en(izq, ix + ex + jf_izq_dx[fr_izq], iy + ey + jf_izq_dy[fr_izq]);
        for (u16 i = 0; i < PISTON_N; i++) {
            if (q->extiende < 64) { ver(s_piston[i], FALSE); continue; }
            s16 k = i * 2 + 1;
            en(s_piston[i], ix + ex * k / 6 - 8, iy + ey * k / 6 - 8);
        }
    } else {
        for (u16 i = 0; i < PISTON_N; i++) ver(s_piston[i], FALSE);
        if (tirado(q, 0) && fr_izq == JF_IZQ_CAIDO) en(izq, a_px(q->cae[0].x) - JF_IZQ_CAIDO_W / 2, a_px(q->cae[0].y) - JF_IZQ_CAIDO_H + 2);
        else ver(izq, FALSE);
    }
    if (vd) {
        dx += JEFE_PX(q, JEFE_CODO_DER_X, JEFE_CODO_DER_Y); dy += JEFE_PY(q, JEFE_CODO_DER_Y) + tb;
        en(der, dx + jf_der_dx[fr_der], dy + jf_der_dy[fr_der]);
        if (q->tele_en_mano) { SPR_setFrame(tele[0], 1); en(tele[0], dx + jf_der_mx[fr_der] - 20, dy + jf_der_my[fr_der] - 18); }
    } else if (tirado(q, 1) && fr_der == JF_DER_CAIDO) en(der, a_px(q->cae[1].x) - JF_DER_CAIDO_W / 2, a_px(q->cae[1].y) - JF_DER_CAIDO_H + 2);
    else ver(der, FALSE);
}

static void rayo(const Jefe *q, u16 t)
{
    s16 x0 = JEFE_PX(q, JEFE_VISOR_X, JEFE_VISOR_Y) - 12, y0 = JEFE_PY(q, JEFE_VISOR_Y);
    bool si = q->rayo == 2 || (q->rayo && (t & 3) != 3);
    if (!si) { for (u16 i = 0; i < RAYO_N; i++) ver(s_rayo[i], FALSE); return; }
    s16 k = (s16)divs((s32)(x0 - q->rayo_x) << 8, JEFE_PISO - y0);          /* px por línea, en 1/256 */
    s16 f = (k + 8) >> 4;
    if (f < 0) f = 0;
    if (f > 14) f = 14;
    s16 y = JEFE_PISO - 16;
    for (u16 i = 0; i < RAYO_N; i++, y -= 16) {
        SPR_setAnimAndFrame(s_rayo[i], q->rayo - 1, f);
        if (y < y0 - 8) ver(s_rayo[i], FALSE);
        else en(s_rayo[i], q->rayo_x + (s16)(muls(JEFE_PISO - y, k) >> 8) - 23, y);
    }
    if (q->rayo == 2 && !(t & 3)) lanza(fx, FX_N, q->rayo_x, JEFE_PISO - 6);
}

static void dibuja_escena(const Jefe *q, u16 t)
{
    s16 y = linea_en(q);
    bool sube = q->estado == JE_ARMA && q->t >= JEFE_LUZ_T && y > 16;
    for (u16 i = 0; i < LINEA_N; i++) { if (sube) en(s_linea[i], 114 + i * 32, y + JEFE_Y - 4); else ver(s_linea[i], FALSE); }
    if (sube && !(t & 15)) lanza(fx, FX_N, 130 + (t * 37 & 127), y + JEFE_Y);
    s16 baja = q->estado == JE_ESPERA ? 0 : q->t < 38 ? q->t * 4 : 152;     /* los cables rojos bajan hasta el maniquí */
    for (u16 c = 0; c < CABLES; c++) for (u16 i = 0; i < CABLE_N; i++) {
        Sprite *s = s_cable[c * CABLE_N + i];
        s16 cy = baja - 32 * (i + 1);
        if (!baja || cy < -31 || cy + 32 > y) { ver(s, FALSE); continue; }
        elige(s, b_cable, ((t >> 3) + c) & 1); en(s, 206 + c * 11, cy + 4);
    }
    if (y > 150) en(maniqui, 206 + (q->estado == JE_ARMA && q->t > 38 ? t >> 1 & 1 : 0), JEFE_PISO - 62);
    else ver(maniqui, FALSE);
    /* los televisores del piso despegan antes que la línea y vuelan hacia la espalda: en una misma línea no caben los dos */
    static const s16 tx[2] = { 150, 262 }, ty[2] = { 200, 202 }, vx[2] = { 216, 240 };
    s16 f = q->estado == JE_ARMA ? (s16)q->t - JEFE_LUZ_T + 30 : 0;
    if (f > 0 && f < 110) SPR_setFrame(tele[0], f >> 2 & 15);
    for (u16 i = 0; i < 2; i++) {
        if (f <= 0) en(tele[i], tx[i] - 20, ty[i] - 17);
        else if (f < 100) en(tele[i], tx[i] - 20 + (s16)divs(muls(vx[i] - tx[i], f), 100), ty[i] - 17 - (s16)divs(muls(ty[i] - 60, f), 100));
        else ver(tele[i], FALSE);
    }
    if (tele[0]->frameInd != tele[1]->frameInd) SPR_setFrame(tele[1], tele[0]->frameInd);
}

void jefe_dibujar(const Mundo *m)
{
    const Jefe *q = &m->jefe;
    u16 t = m->t;
    s16 tb = q->tiembla ? (t >> 1 & 1) * 2 : 0;

    u8 l = luz_de(q);
    if (l != luz && !(t & 3)) poner_luz(luz < l ? luz + 1 : luz - 1, DMA_QUEUE);
    u8 b = q->golpe > 2 && (q->golpe < 5 || (q->golpe & 2));                /* le duele */
    if (b != blanco) {
        static const u16 todo[16] = { 0, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE, 0xEEE };
        blanco = b; PAL_setPalette(PAL1, b ? todo : pal_jf_cuerpo, DMA_QUEUE);
    }
    if (q->estado >= JE_CAE) hundir(q);
    else filas_desde(fila_de(q), DMA_QUEUE);
    danar(q);
    lineas(q, tb);

    if (escena) { if (q->estado > JE_ARMA) quitar_escena(); else dibuja_escena(q, t); }
    if (!escena) {
        /* tele[0]: el de la mano (en brazos), o el que vuela */
        if (q->tele.vida) { SPR_setFrame(tele[0], t >> 2 & 15); en(tele[0], a_px(q->tele.x) - 20, a_px(q->tele.y) - 20); }
        else ver(tele[0], FALSE);
        ver(tele[1], FALSE);
    }
    brazos(m, tb);

    u8 brillo = q->rayo || (q->estado == JE_ARMA && q->t > JEFE_ARMA_T - JEFE_RUGE_T + 4) ? 2 : q->ataque == JA_RAYO ? 1 : 0;
    if (brillo && !(q->perdidas & JP_CABEZA)) {
        SPR_setFrame(visor, brillo - 1);
        en(visor, JEFE_PX(q, JEFE_VISOR_X, JEFE_VISOR_Y) - 16, JEFE_PY(q, JEFE_VISOR_Y) - 8 + tb);
    } else ver(visor, FALSE);
    rayo(q, t);

    if (tirado(q, 2)) {
        bool piso = q->cae[2].vida == 2;
        SPR_setFrame(cabeza, piso);
        en(cabeza, a_px(q->cae[2].x) - 24, a_px(q->cae[2].y) - (piso ? JF_CABEZA_ALTO - 2 : 24));
    } else ver(cabeza, FALSE);

    /* el puñetazo levanta escombros, y la onda corre por el piso */
    if (q->onda.vida) { s16 x = a_px(q->onda.x); if (!(t & 3)) lanza(polvo, POLVO_N, x, JEFE_PISO); }
    if (q->ataque == JA_PUNO && q->ta == PUNO_AVISO + PUNO_BAJA + 1) { lanza(polvo, POLVO_N, PUNO_X + 14, JEFE_PISO); lanza(polvo, POLVO_N, PUNO_X - 16, JEFE_PISO); }
    if (q->estado == JE_CAE && q->t < JEFE_CAE_T - 30 && !(t % 6)) lanza(polvo, POLVO_N, 140 + (t * 53 & 127), JEFE_PISO);
    for (u16 i = 0; i < 3; i++) if (q->ultima == i && q->cae[i].vida == 2 && q->tiembla == 9) lanza(polvo, POLVO_N, a_px(q->cae[i].x) + 24 - i * 20, JEFE_PISO);
    if (q->boom_t) lanza(fx, FX_N, q->boom_x, q->boom_y);
    sueltos();

    if (q->orbe.vida) en(orbe, a_px(q->orbe.x) - 4, a_px(q->orbe.y) - 4 + (t >> 3 & 1));
    ver(orbe, q->orbe.vida > 60 || (q->orbe.vida & 4));
    for (u16 i = 0; i < JEFE_BOLAS; i++) {
        const JefeCosa *c = &q->bola[i];
        if (!c->vida) { ver(s_bola[i], FALSE); continue; }
        elige(s_bola[i], b_bola, ((t >> 2) + i) & 1); en(s_bola[i], a_px(c->x) - 8, a_px(c->y) - 8);
    }
}
