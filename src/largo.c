/* Salas largas: ver inc/largo.h y docs/TECNICA_MUNDOS.md.
 *
 * El plano A es un anillo de 64x32 tiles = 32x16 bloques. La ventana dibujada son los bloques que toca la pantalla y
 * uno de margen a cada lado (23 de ancho); de alto, los 16 del plano: así una columna siempre llena el plano de
 * arriba abajo y se sube en una sola DMA. */
#include "largo.h"
#include "cartucho.h"

#define VEN_W   23
#define PLANO_W 32              /* en bloques */
#define PLANO_H 16
#define COLAS   2               /* columnas y filas como mucho por cuadro */
#define CARGA   10              /* bloques fuera de la pantalla: cerca, el hito se carga; lejos, se suelta. */
#define SUELTA  14              /* Son los mismos números que usa tools/largo/exportar.py para revisar las salas. */
#define HITO_DMA 1536           /* tope de bytes de hito por cuadro */

Medida medida;

static const SalaLarga *sl;
static u16 *mapa;               /* en el montón y del tamaño justo, solo mientras se está en una sala larga: las demás */
static u8 *col;                 /* salas necesitan esa RAM para descomprimir sus tiles */
static u16 base_kit, base_hito;
static s16 vx, vy;              /* primer bloque de la ventana dibujada */

static u16 buf_col[COLAS][2][PLANO_H * 2];
static u16 buf_fil[COLAS][2][VEN_W * 2 + 2];

static s16 hito;                /* el que ocupa el lugar, o -1 */
static u16 hito_subido;         /* tiles que ya están en la VRAM */
static bool hito_listo;

void largo_cerrar(void)
{
    if (mapa) { MEM_free(mapa); mapa = NULL; col = NULL; }
}

const u8 *largo_abrir(const SalaLarga *s)
{
    if ((u32)s->bw * s->bh > LARGO_BLOQUES_MAX || s->n_hitos > LARGO_HITOS_MAX) SYS_die("SALA LARGA: NO CABE EN RAM");
    largo_cerrar();
    u16 n = s->bw * s->bh;
    mapa = MEM_alloc((u32)n * 3);
    if (!mapa) SYS_die("SALA LARGA: SIN RAM");
    col = (u8 *)&mapa[n];
    sl = s;
    cartucho_pagina(s->pagina);
    lz4w_unpack(s->mapa, (u8 *)mapa);
    lz4w_unpack(s->col, col);
    hito = -1;
    return col;
}

u16 largo_lugar_hito(void)
{
    u16 n = 0;
    for (u16 i = 0; i < sl->n_hitos; i++) if (sl->hitos[i].n > n) n = sl->hitos[i].n;
    return n;
}

u16 largo_cargar_kit(u16 idx)
{
    base_kit = idx;
    u16 *buf = fondo_buf();
    for (u16 i = 0; i < sl->n_kit; i += 128) {
        u16 n = sl->n_kit - i;
        if (n > 128) n = 128;
        lz4w_unpack(sl->kit[i >> 7], (u8 *)buf);
        DMA_doDma(DMA_VRAM, buf, (idx + i) * 32, n * 16, 2);
    }
    base_hito = idx + sl->n_kit;
    hito = -1; hito_listo = FALSE; hito_subido = 0;
    return sl->n_kit + largo_lugar_hito();
}

/* los 4 atributos de una casilla del mapa, con su volteo */
static inline void casilla(u16 c, u16 *a, u16 *b, u16 *d, u16 *e)
{
    const u16 *t = &sl->bloques[(c & 0x7FF) << 2];
    u16 f = c & 0x1800, k = base_kit;
    u16 p = t[0] + k, q = t[1] + k, r = t[2] + k, s = t[3] + k;
    if (f) {
        u16 x;
        if (f & 0x0800) { x = p; p = q; q = x; x = r; r = s; s = x; }
        if (f & 0x1000) { x = p; p = r; r = x; x = q; q = s; s = x; }
        p ^= f; q ^= f; r ^= f; s ^= f;
    }
    *a = p; *b = q; *d = r; *e = s;
}

static bool dentro_x(s16 bx) { return bx >= 0 && bx < (s16)sl->bw; }

/* columna de bloques bx: 16 bloques desde la fila vy, puestos ya en el orden del plano */
static void armar_columna(s16 bx, u16 *c0, u16 *c1)
{
    const u16 *m = &mapa[(u16)vy * sl->bw + (u16)bx];
    u16 w = sl->bw, bh = sl->bh;
    for (u16 i = 0, by = vy; i < PLANO_H; i++, by++) {
        u16 p = (by & (PLANO_H - 1)) << 1;
        if (by >= bh) { c0[p] = c1[p] = c0[p + 1] = c1[p + 1] = base_kit; continue; }
        casilla(*m, &c0[p], &c1[p], &c0[p + 1], &c1[p + 1]);
        m += w;
    }
    if (!hito_listo) return;
    const HitoLargo *h = &sl->hitos[hito];
    s16 x = bx - h->bx;
    if (x < 0 || x >= h->bw) return;
    const u16 *s = h->celdas + (x << 1);
    u16 paso = h->bw << 1;
    for (s16 r = 0; r < h->bh; r++) {
        s16 by = h->by + r;
        bool si = by >= vy && by < vy + PLANO_H;
        for (u16 k = 0; k < 2; k++, s += paso) {
            if (!si) continue;
            u16 p = ((by & (PLANO_H - 1)) << 1) + k;
            if (s[0]) c0[p] = s[0] + base_hito;
            if (s[1]) c1[p] = s[1] + base_hito;
        }
    }
}

/* fila de bloques by: los de la ventana, en orden de pantalla */
static void armar_fila(s16 by, u16 *f0, u16 *f1)
{
    const u16 *m = &mapa[(u16)by * sl->bw + (u16)(vx < 0 ? 0 : vx)];
    for (s16 i = 0, bx = vx; i < VEN_W; i++, bx++, f0 += 2, f1 += 2) {
        if (!dentro_x(bx)) { f0[0] = f0[1] = f1[0] = f1[1] = base_kit; continue; }
        casilla(*m++, &f0[0], &f0[1], &f1[0], &f1[1]);
    }
    if (!hito_listo) return;
    const HitoLargo *h = &sl->hitos[hito];
    s16 y = by - h->by;
    if (y < 0 || y >= h->bh) return;
    f0 -= VEN_W * 2; f1 -= VEN_W * 2;
    const u16 *s0 = h->celdas + (u16)y * 2 * (h->bw << 1), *s1 = s0 + (h->bw << 1);
    s16 p = (h->bx - vx) << 1;
    for (u16 k = 0; k < h->bw << 1; k++, p++) {
        if (p < 0 || p >= VEN_W * 2) continue;
        if (s0[k]) f0[p] = s0[k] + base_hito;
        if (s1[k]) f1[p] = s1[k] + base_hito;
    }
}

/* las dos filas de tiles, partidas donde el plano da la vuelta */
static void subir_fila(s16 by, u16 *f0, u16 *f1, TransferMethod tm)
{
    u16 x = (vx & (PLANO_W - 1)) << 1, y = (by & (PLANO_H - 1)) << 1, n = VEN_W * 2, n1 = 64 - x;
    if (n1 > n) n1 = n;
    u16 v = VDP_BG_A + (y << 7);
    DMA_transfer(tm, DMA_VRAM, f0, v + (x << 1), n1, 2);
    DMA_transfer(tm, DMA_VRAM, f1, v + 128 + (x << 1), n1, 2);
    if (n1 < n) {
        DMA_transfer(tm, DMA_VRAM, f0 + n1, v, n - n1, 2);
        DMA_transfer(tm, DMA_VRAM, f1 + n1, v + 128, n - n1, 2);
    }
}

static void ventana(s32 cam_x, s32 cam_y, s16 *x, s16 *y)
{
    *x = (s16)(cam_x >> 4) - 1;
    s16 v = (s16)(cam_y >> 4), tope = (s16)sl->bh - PLANO_H;
    if (tope < 0) tope = 0;
    *y = v > tope ? tope : v;
}

static void todo(void)
{
    for (s16 r = 0; r < PLANO_H; r++) {
        s16 by = vy + r;
        if (by >= (s16)sl->bh) break;
        armar_fila(by, buf_fil[0][0], buf_fil[0][1]);
        subir_fila(by, buf_fil[0][0], buf_fil[0][1], DMA);
    }
}

void largo_scroll(s32 cam_x, s32 cam_y)
{
    s16 nx, ny;
    ventana(cam_x, cam_y, &nx, &ny);
    s16 dx = nx - vx, dy = ny - vy;
    if (dx > COLAS || dx < -COLAS || dy > COLAS || dy < -COLAS) {   /* un salto de la cámara: todo de nuevo */
        vx = nx; vy = ny; medida.redibujos++;
        todo();
        return;
    }
    /* primero las filas: se arman con la ventana ya corrida, y las columnas nuevas se arman enteras después */
    vx = nx; vy = ny;
    for (u16 k = 0; dy; k++) {
        s16 by = dy > 0 ? vy + PLANO_H - dy : vy - dy - 1;
        dy += dy > 0 ? -1 : 1;
        if (by < 0 || by >= (s16)sl->bh) continue;
        armar_fila(by, buf_fil[k][0], buf_fil[k][1]);
        subir_fila(by, buf_fil[k][0], buf_fil[k][1], DMA_QUEUE);
    }
    for (u16 k = 0; dx; k++) {
        s16 bx = dx > 0 ? vx + VEN_W - dx : vx - dx - 1;
        dx += dx > 0 ? -1 : 1;
        if (!dentro_x(bx)) continue;
        armar_columna(bx, buf_col[k][0], buf_col[k][1]);
        u16 v = VDP_BG_A + ((bx & (PLANO_W - 1)) << 2);
        DMA_queueDma(DMA_VRAM, buf_col[k][0], v, PLANO_H * 2, 128);
        DMA_queueDma(DMA_VRAM, buf_col[k][1], v + 2, PLANO_H * 2, 128);
    }
}

/* --- hitos ------------------------------------------------------------------------------------------------------- */
static bool cerca(const HitoLargo *h, s32 cam_x, s32 cam_y, s16 margen)
{
    s16 x = (s16)(cam_x >> 4), y = (s16)(cam_y >> 4);
    return h->bx + h->bw > x - margen && h->bx < x + 21 + margen &&
           h->by + h->bh > y - margen && h->by < y + 15 + margen;
}

static s16 buscar(s32 cam_x, s32 cam_y)
{
    for (u16 i = 0; i < sl->n_hitos; i++) if (cerca(&sl->hitos[i], cam_x, cam_y, CARGA)) return i;
    return -1;
}

/* el hito quedó completo con parte ya dibujada: se vuelven a dibujar sus filas */
static void mostrar(void)
{
    const HitoLargo *h = &sl->hitos[hito];
    for (s16 r = 0; r < h->bh; r++) {
        s16 by = h->by + r;
        if (by < vy || by >= vy + PLANO_H) continue;
        armar_fila(by, buf_fil[0][0], buf_fil[0][1]);
        subir_fila(by, buf_fil[0][0], buf_fil[0][1], DMA_QUEUE_COPY);
    }
}

void largo_hitos(s32 cam_x, s32 cam_y)
{
    if (hito >= 0 && !cerca(&sl->hitos[hito], cam_x, cam_y, SUELTA)) {
        hito = -1; hito_listo = FALSE; medida.hito_sueltas++;
    }
    if (hito < 0) {
        hito = buscar(cam_x, cam_y);
        hito_subido = 0; hito_listo = FALSE;
        medida.hito_estado = hito;
        if (hito < 0) return;
    }
    if (hito_listo) return;
    const HitoLargo *h = &sl->hitos[hito];
    if (hito_subido < h->n) {
        s16 sobra = (s16)DMA_getMaxTransferSize() - (s16)DMA_getQueueTransferSize() - 256;
        if (sobra > HITO_DMA) sobra = HITO_DMA;
        u16 n = sobra < 32 ? 0 : (u16)sobra >> 5;
        if (n > h->n - hito_subido) n = h->n - hito_subido;
        if (n) DMA_queueDma(DMA_VRAM, (void *)(h->tiles + hito_subido * 8), (base_hito + hito_subido) * 32, n * 16, 2);
        hito_subido += n;
        return;                             /* se muestra en el cuadro siguiente, cuando ya subió el último trozo */
    }
    hito_listo = TRUE;
    medida.hito_subidas++;
    if (h->bx + h->bw > vx && h->bx < vx + VEN_W && h->by + h->bh > vy && h->by < vy + PLANO_H) {
        if (cerca(h, cam_x, cam_y, 0)) medida.hito_tarde++;
        mostrar();
    }
}

void largo_dibujar_todo(s32 cam_x, s32 cam_y)
{
    ventana(cam_x, cam_y, &vx, &vy);
    hito = buscar(cam_x, cam_y);
    hito_listo = FALSE;
    if (hito >= 0) {
        const HitoLargo *h = &sl->hitos[hito];
        DMA_doDma(DMA_VRAM, (void *)h->tiles, base_hito * 32, h->n * 16, 2);
        hito_subido = h->n; hito_listo = TRUE;
        medida.hito_subidas++;
    }
    medida.hito_estado = hito;
    todo();
}
