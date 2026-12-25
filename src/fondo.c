/* Motor de fondos: ver inc/fondo.h. */
#include "fondo.h"
#include "fondos_gen.h"
#include "real_gen.h"

#define LINEAS 224

static s16 hs_a[LINEAS], hs_b[LINEAS];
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
    fz = f; vfactor = 0;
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

void fondo_vertical(u16 factor) { vfactor = factor; }

void fondo_simple(u16 factor)
{
    fz = NULL;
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

void fondo_paso(s32 cam_x, s32 cam_y, u16 sala_h, u16 t)
{
    if (cam_y < 0) cam_y = 0;
    /* plano B: el alto extra del plano (256 - 224) se reparte a lo alto de la sala */
    s16 vs_b = 0;
    if (fz && vfactor) vs_b = (s16)(((u32)(u16)cam_y * vfactor) >> 8) & 255;
    else if (sala_h > LINEAS) vs_b = (s16)(cam_y * 32 / (sala_h - LINEAS));
    if (fz) vs_b += fz->b_y0;
    VDP_setVerticalScroll(BG_B, vs_b);

    s16 sup = agua_y >= 0 ? (s16)(agua_y - cam_y) : 999;   /* línea de pantalla de la superficie */
    if (sup < 0) sup = 0;

    if (fz) {
        for (u16 k = 0; k < fz->n_bandas; k++) {
            const FondoBanda *b = &fz->bandas[k];
            /* multiplicaciones de 16x16 (muls del 68000): con muchas capas, las de 32 bits costaban un cuadro */
            s16 v = -(s16)(((s32)(s16)cam_x * (s16)b->factor) >> 8);
            if (b->deriva > 0) v -= (s16)(((u32)t * (u16)b->deriva) >> 8);
            else if (b->deriva) v -= (s16)(((s32)t * b->deriva) >> 8);
            s16 l0 = (s16)b->y0 - vs_b, l1 = (s16)b->y1 - vs_b;
            if (l0 < 0) l0 = 0;
            if (l1 > LINEAS) l1 = LINEAS;
            if (l1 > l0) memsetU16((u16 *)&hs_b[l0], v, l1 - l0);
            if (!vfactor) continue;
            l0 = (s16)b->y0 + 256 - vs_b; l1 = (s16)b->y1 + 256 - vs_b;      /* el plano da la vuelta */
            if (l1 > LINEAS) l1 = LINEAS;
            if (l1 > l0) memsetU16((u16 *)&hs_b[l0], v, l1 - l0);
        }
        /* las filas del final del plano B (si vs_b > 0) repiten la última banda: ya están escritas */
        for (u16 k = 0; k < fz->n_ondas; k++) {
            const FondoOnda *o = &fz->ondas[k];
            if (!(o->planos & 2)) continue;
            s16 l0 = (s16)o->y0 - vs_b, l1 = (s16)o->y1 - vs_b;
            if (l0 < 0) l0 = 0;
            if (l1 > LINEAS) l1 = LINEAS;
            for (s16 l = l0; l < l1; l++) hs_b[l] += onda(o, l + vs_b, t) >> 4;
        }
        /* tiles animados del plano B */
        for (u16 k = 0; k < fz->n_anims; k++) {
            const FondoAnim *a = &fz->anims[k];
            if (a->plano || !fz->anim || (t % a->cada)) continue;
            u16 c = (t / a->cada) % a->n_cuadros;
            const u8 *src = fz->anim + a->off + (u32)c * a->n_tiles * 32;
            DMA_queueDma(DMA_VRAM, (void *)src, (base_b + a->base) * 32, a->n_tiles * 16, 2);
        }
        /* ciclos de color del plano B */
        for (u16 k = 0; k < fz->n_ciclos; k++) {
            const FondoCiclo *c = &fz->ciclos[k];
            if (c->plano || (t % c->cada)) continue;
            pal_b[c->idx] = c->cols[(t / c->cada) % c->n];
            pal_b_cambio = 1;
        }
    } else {
        s16 v = -(s16)(((s32)cam_x * factor_simple) >> 8);
        memsetU16((u16 *)hs_b, v, LINEAS);
    }

    /* plano A: la cámara; bajo el agua, una onda suave en los dos planos */
    memsetU16((u16 *)hs_a, -(s16)cam_x, LINEAS);
    if (sup < LINEAS) {
        for (u16 l = sup + 2; l < LINEAS; l++) {
            u16 ang = (u16)((l + cam_y) * 24 + t * 6) & 1023;
            s16 d = (s16)(sinFix16(ang) >> 5);       /* ±2 px */
            hs_a[l] += d; hs_b[l] += d;
        }
    }
    VDP_setHorizontalScrollLine(BG_A, 0, hs_a, LINEAS, DMA_QUEUE);
    VDP_setHorizontalScrollLine(BG_B, 0, hs_b, LINEAS, DMA_QUEUE);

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
