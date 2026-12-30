/* Motor de fondos: ver inc/fondo.h. */
#include "fondo.h"
#include "fondos_gen.h"
#include "real_gen.h"

#define LINEAS 224

/* desplazamiento de cada línea como lo guarda el VDP: el plano A en la palabra alta y el B en la baja. Así se llena de a
 * 4 bytes y sube en una sola DMA; si nada cambió desde el cuadro anterior, no se llena ni se sube */
static u32 hs[LINEAS];
#define BANDAS_MAX 24
static s16 banda_v[BANDAS_MAX], hs_vs;
static bool hs_nuevo = TRUE;
static const Fondo *fz;             /* NULL: fondo simple de una sola banda */
static u16 base_b, factor_simple, vfactor;
static u16 pal_b[16];               /* paleta del fondo con los ciclos aplicados */
static u8 pal_b_cambio;

/* agua */
static s16 agua_y = -1;
static const u16 *agua0, *agua1, *norm0, *norm1;
static vu8 agua_hecha;
static u8 hint_on;
static u8 rel_on;
static u16 rel0[16], rel1[16];

/* color de CRAM aclarado para el relámpago: cada canal al doble más uno */
static u16 aclarar(u16 c)
{
    u16 r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
    r = r * 2 + 1; g = g * 2 + 1; b = b * 2 + 1;
    if (r > 7) r = 7;
    if (g > 7) g = 7;
    if (b > 7) b = 7;
    return (b << 9) | (g << 5) | (r << 1);
}

const Fondo *fondo_zona(u16 zona)
{
    if (zona < 1 || zona > FONDOS_N) return NULL;
    return &fondos[zona - 1];
}

const Fondo *fondo_real(u16 zona)
{
    if (zona < 1 || zona > REALES_N) return NULL;
    return &reales[zona - 1];
}

static u16 mapa_buf[64 * 32];
u16 *fondo_buf(void) { return mapa_buf; }

u16 fondo_cargar(const Fondo *f, u16 idx)
{
    fz = f; vfactor = 0; hs_nuevo = TRUE;
    if (f->n_bandas > BANDAS_MAX) SYS_die("FONDO: DEMASIADAS BANDAS");
    base_b = idx;
    VDP_loadTileData((const u32 *)f->b_tiles, idx, f->nb, DMA);
    const u8 *src = f->b_mapa;
    for (u16 i = 0; i < 64 * 32; i++) {
        u16 v = ((u16)src[i * 2] << 8) | src[i * 2 + 1];
        mapa_buf[i] = v + idx;          /* el índice está en los 11 bits bajos y no se desborda */
    }
    VDP_setTileMapDataRect(BG_B, mapa_buf, 0, 0, 64, 32, 64, DMA);
    memcpy(pal_b, f->pal_b, sizeof(pal_b));
    PAL_setColors(16, pal_b, 16, DMA);
    pal_b_cambio = 0;
    rel_on = 0;
    return f->nb;
}

u32 *fondo_lineas(void) { hs_nuevo = TRUE; return hs; }

void fondo_vertical(u16 factor) { vfactor = factor; }

void fondo_simple(u16 factor)
{
    fz = NULL; hs_nuevo = TRUE;
    factor_simple = factor;
}

HINTERRUPT_CALLBACK hint_agua(void)
{
    if (agua_hecha) return;
    agua_hecha = 1;
    vu32 *ctrl = (vu32 *)VDP_CTRL_PORT;
    vu32 *data = (vu32 *)VDP_DATA_PORT;
    *ctrl = VDP_WRITE_CRAM_ADDR(0);
    const u32 *a = (const u32 *)agua0;
    for (u16 i = 0; i < 8; i++) *data = a[i];
    a = (const u32 *)agua1;
    for (u16 i = 0; i < 8; i++) *data = a[i];
}

void fondo_agua(s16 y, const u16 *sala_agua, const u16 *fondo_agua, const u16 *sala, const u16 *fondo)
{
    agua_y = y;
    agua0 = sala_agua; agua1 = fondo_agua; norm0 = sala; norm1 = fondo;
}

void fondo_parar(void)
{
    SYS_disableInts();
    VDP_setHInterrupt(FALSE);
    SYS_setHIntCallback(NULL);
    SYS_enableInts();
    hint_on = 0;
}

/* desplazamiento de la onda en 1/16 px en la línea y (px del plano) */
static s16 onda(const FondoOnda *o, u16 y, u16 t)
{
    u16 ang = (u16)(((u32)y * o->frec + (u32)t * o->vel) >> 6) & 1023;
    return (s16)(((s32)o->amp16 * sinFix16(ang)) >> 6);
}

/* n líneas con el mismo valor, desde p */
static inline u32 *llenar(u32 *p, u32 v, s16 n)
{
    /* en ensamblador: el compilador escribía cada una con su desplazamiento, 16 ciclos en vez de 12 */
    for (; n >= 8; n -= 8)
        __asm__ volatile("move.l %1,(%0)+\n\tmove.l %1,(%0)+\n\tmove.l %1,(%0)+\n\tmove.l %1,(%0)+\n\t"
                         "move.l %1,(%0)+\n\tmove.l %1,(%0)+\n\tmove.l %1,(%0)+\n\tmove.l %1,(%0)+" : "+a"(p) : "d"(v) : "memory");
    while (n-- > 0) *p++ = v;
    return p;
}

void fondo_paso(s32 cam_x, s32 cam_y, u16 sala_h, u16 t)
{
    if (cam_y < 0) cam_y = 0;
    /* plano B: el alto extra del plano (256 - 224) se reparte a lo alto de la sala */
    s16 vs_b = 0;
    if (fz && vfactor) vs_b = (s16)(((u32)(u16)cam_y * vfactor) >> 8) & 255;
    else if (sala_h > LINEAS) vs_b = (s16)((u16)((u16)cam_y << 5) / (u16)(sala_h - LINEAS));   /* salas de hasta 2048 px */
    if (fz) vs_b += fz->b_y0;
    VDP_setVerticalScroll(BG_B, vs_b);

    s16 sup = agua_y >= 0 ? (s16)(agua_y - cam_y) : 999;   /* línea de pantalla de la superficie */
    if (sup < 0) sup = 0;

    static s16 hs_a;                    /* el plano A va con la cámara */
    s16 a_x = -(s16)cam_x;
    bool ondea = sup < LINEAS || (fz && fz->n_ondas);
    if (ondea) hs_nuevo = TRUE;

    if (fz) {
        /* las bandas van seguidas y cubren las 256 filas del plano (tools/fondos y tools/largo) */
        const FondoBanda *b = fz->bandas;
        u16 nb = fz->n_bandas;
        s16 cx = (s16)cam_x;
        for (u16 k = 0; k < nb; k++, b++) {
            /* multiplicaciones de 16x16 (muls del 68000): con muchas capas, las de 32 bits costaban un cuadro */
            s16 v = -(s16)(muls(cx, b->factor) >> 8);
            if (b->deriva > 0) v -= (s16)(mulu(t, b->deriva) >> 8);
            else if (b->deriva) v -= (s16)(((s32)t * b->deriva) >> 8);
            if (v != banda_v[k]) { banda_v[k] = v; hs_nuevo = TRUE; }
        }
        if (vs_b != hs_vs) { hs_vs = vs_b; hs_nuevo = TRUE; }
        if (a_x != hs_a) { hs_a = a_x; hs_nuevo = TRUE; }
        if (hs_nuevo) {
            u32 *p = hs, *fin = hs + LINEAS;
            u32 alta = (u32)(u16)a_x << 16;
            s16 l = vs_b;                       /* fila del plano B en la línea que toca */
            do {
                b = fz->bandas;
                for (u16 k = 0; k < nb && p < fin; k++, b++) {
                    s16 n = (s16)b->y1 - l;
                    if (n <= 0) continue;
                    if (n > (s16)(fin - p)) n = (s16)(fin - p);
                    p = llenar(p, alta | (u16)banda_v[k], n);
                    l += n;
                }
                l -= 256;                       /* el plano da la vuelta */
            } while (p < fin);
        }
        s16 *hs_b = (s16 *)hs + 1;
        for (u16 k = 0; k < fz->n_ondas; k++) {
            const FondoOnda *o = &fz->ondas[k];
            if (!(o->planos & 2)) continue;
            s16 l0 = (s16)o->y0 - vs_b, l1 = (s16)o->y1 - vs_b;
            if (l0 < 0) l0 = 0;
            if (l1 > LINEAS) l1 = LINEAS;
            for (s16 l = l0; l < l1; l++) hs_b[l << 1] += onda(o, l + vs_b, t) >> 4;
        }
        /* tiles animados del plano B */
        for (u16 k = 0; k < fz->n_anims; k++) {
            const FondoAnim *a = &fz->anims[k];
            if (a->plano || !fz->anim) continue;
            /* los grandes suben en dos cuadros seguidos, media figura en cada uno: así no se juntan con los de los sprites */
            u16 paso = modu(t, a->cada), desde = 0, n = a->n_tiles;
            if (n > 32 && a->cada > 1) {
                if (paso > 1) continue;
                desde = paso ? (n + 1) >> 1 : 0; n = paso ? n >> 1 : (n + 1) >> 1;
            } else if (paso) continue;
            u16 c = modu(divu(t, a->cada), a->n_cuadros);
            const u8 *src = fz->anim + a->off + ((u32)c * a->n_tiles + desde) * 32;
            DMA_queueDma(DMA_VRAM, (void *)src, (base_b + a->base + desde) * 32, n * 16, 2);
        }
        /* ciclos de color del plano B */
        for (u16 k = 0; k < fz->n_ciclos; k++) {
            const FondoCiclo *c = &fz->ciclos[k];
            if (c->plano || modu(t, c->cada)) continue;
            pal_b[c->idx] = c->cols[modu(divu(t, c->cada), c->n)];
            pal_b_cambio = 1;
        }
    } else {
        s16 v = -(s16)(((s32)cam_x * factor_simple) >> 8);
        if (v != banda_v[0] || a_x != hs_a) { banda_v[0] = v; hs_a = a_x; hs_nuevo = TRUE; }
        if (hs_nuevo) llenar(hs, (u32)(u16)a_x << 16 | (u16)v, LINEAS);
    }

    /* bajo el agua, una onda suave en los dos planos */
    if (sup < LINEAS) {
        for (u16 l = sup + 2; l < LINEAS; l++) {
            u16 ang = (u16)((l + cam_y) * 24 + t * 6) & 1023;
            s16 d = (s16)(sinFix16(ang) >> 5);       /* ±2 px */
            s16 *h = (s16 *)&hs[l];
            h[0] += d; h[1] += d;
        }
    }
    if (hs_nuevo) DMA_queueDma(DMA_VRAM, hs, VDP_HSCROLL_TABLE, LINEAS * 2, 2);
    hs_nuevo = ondea;                   /* lo que ondula se rehace siempre: las ondas se suman a lo ya escrito */

    /* paletas: las normales en cada borrado vertical; la interrupción pone las del agua en la superficie */
    if (agua_y >= 0) {
        if (sup == 0) {                 /* toda la pantalla bajo el agua */
            if (hint_on) fondo_parar();
            PAL_setColors(0, agua0, 16, DMA_QUEUE);
            PAL_setColors(16, agua1, 16, DMA_QUEUE);
        } else {
            PAL_setColors(0, norm0, 16, DMA_QUEUE);
            PAL_setColors(16, pal_b, 16, DMA_QUEUE);
            if (sup < LINEAS) {
                SYS_disableInts();
                agua_hecha = 0;
                VDP_setHIntCounter((u8)(sup - 1));
                if (!hint_on) { SYS_setHIntCallback(hint_agua); VDP_setHInterrupt(TRUE); hint_on = 1; }
                SYS_enableInts();
            } else if (hint_on) fondo_parar();
        }
        pal_b_cambio = 0;
    } else {
        if (hint_on) fondo_parar();
        if (pal_b_cambio) { PAL_setColors(16, pal_b, 16, DMA_QUEUE); pal_b_cambio = 0; }
    }

    /* relámpago: un destello largo y otro corto poco después */
    if (fz && fz->rel_cada && norm0) {
        u16 k = t % fz->rel_cada;
        bool on = k < fz->rel_dur || (k >= fz->rel_dur + 6 && k < fz->rel_dur + 9);
        if (on && !rel_on) {
            for (u16 i = 0; i < 16; i++) { rel0[i] = aclarar(norm0[i]); rel1[i] = aclarar(pal_b[i]); }
            PAL_setColors(0, rel0, 16, DMA_QUEUE);
            PAL_setColors(16, rel1, 16, DMA_QUEUE);
            rel_on = 1;
        } else if (!on && rel_on) {
            PAL_setColors(0, norm0, 16, DMA_QUEUE);
            PAL_setColors(16, pal_b, 16, DMA_QUEUE);
            rel_on = 0;
        }
    }
}
