/* Ver inc/humo.h. Las bocanadas nacen en una ventana o en la franja del techo, crecen, derivan y se deshacen; las que
 * la cámara deja atrás aparecen por el otro lado, así la cantidad no depende de la velocidad de SERA. */
#include "humo.h"
#include "resources.h"

#define HUD_Y   16
#define ANCHO   (320 + 64)                  /* la pantalla y una bocanada a cada lado */
#define VIDA    240

typedef struct { s16 x, y, vx, vy; u16 t; u8 viva, oscura, f; } Bocanada;     /* x, y de la sala en 1/8 px */

static const u8 cuantas[4] = { 0, 4, 8, HUMO_N };
static const HumoSala *hs;
static Sprite *spr[HUMO_N];
static Bocanada boc[HUMO_N];
static u16 base, semilla = 4231;

static u16 azar(void) { semilla = semilla * 25173 + 13849; return semilla >> 4; }

static void soltar(void)
{
    for (u16 i = 0; i < HUMO_N; i++) if (spr[i]) { SPR_releaseSprite(spr[i]); spr[i] = NULL; }
}

void humo_ocultar(void)
{
    for (u16 i = 0; i < HUMO_N; i++) if (spr[i]) SPR_setVisibility(spr[i], HIDDEN);
}

u16 humo_sala(const HumoSala *h, u16 idx)
{
    hs = h;
    soltar();
    VDP_setHilightShadow(h != NULL);
    if (!h) return 0;
    base = idx;
    for (u16 f = 0; f < 4; f++) VDP_loadTileSet(spr_humo.animations[0]->frames[f]->tileset, idx + f * 16, DMA);
    for (u16 i = 0; i < HUMO_N; i++) {
        spr[i] = SPR_addSpriteEx(&spr_humo, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, base), 0);
        if (!spr[i]) SYS_die("HUMO: SIN SPRITES");
        SPR_setDepth(spr[i], SPR_MAX_DEPTH);                /* detrás de SERA y de los demás */
        SPR_setVisibility(spr[i], HIDDEN);
        boc[i].viva = FALSE; boc[i].t = i * (VIDA / HUMO_N); boc[i].f = 0xFF;
    }
    return HUMO_TILES;
}

/* en una sala alta las zonas van de arriba abajo */
static u8 nivel_en(s16 x)
{
    const HumoZona *z = hs->zonas;
    while (x >= z->x1) z++;
    return z->nivel;
}

/* una de cada tres sale por una ventana a la vista, si hay; las demás, en cualquier parte de la franja */
static void nacer(Bocanada *b, u16 i, s16 cx, s16 y0)
{
    u16 r = azar();
    b->oscura = i % 3 == 1;                 /* contra las paredes oscuras se ve más el humo iluminado */
    b->x = 0;
    if (i % 3 == 0) {
        u16 k = r & 7;
        for (u16 n = 0; n < hs->n_bocas; n++) {
            if (++k >= hs->n_bocas) k = 0;
            s16 bx = hs->bocas[k][0];           /* sale por el alféizar y cae despacio */
            if (bx > cx - 24 && bx < cx + 344 && (!hs->alta || (hs->bocas[k][1] > y0 && hs->bocas[k][1] < y0 + 128))) { b->x = (bx - 16 + (r >> 3 & 15) - 8) << 3; b->y = (hs->bocas[k][1] - 16) << 3; break; }
        }
    }
    if (!b->x) {                            /* cada una en su tramo de la pantalla: juntas hacen un banco parejo */
        b->x = (cx - 32 + (s16)(i * (ANCHO / HUMO_N)) + (r >> 5 & 31)) << 3;
        b->y = (y0 + hs->y0 + (azar() & 31)) << 3;
    }
    b->vx = (r & 1 ? 1 : -1) * (s16)(1 + (r >> 9 & 1));
    if (b->oscura) b->vx += 1;
    b->vy = b->oscura ? 0 : 1;
    b->t = 0; b->viva = TRUE; b->f = 0xFF;
}

void humo_paso(s32 cam_x, s32 cam_y)
{
    if (!hs) return;
    s16 cx = cam_x, cy = cam_y;
    bool alta = hs->alta;
    u16 n = cuantas[nivel_en(alta ? cy + 112 : cx + 160)];
    s16 y0 = alta ? cy : 0;                 /* ahí el humo llena la franja de arriba de la pantalla, esté donde esté */
    s16 piso = (y0 + hs->y1) << 3;
    Bocanada *b = boc;
    for (u16 i = 0; i < HUMO_N; i++, b++) {
        Sprite *s = spr[i];
        u16 t = ++b->t;
        if (t >= VIDA) {
            if (i >= n) { b->t = VIDA - 1; if (b->viva) { b->viva = FALSE; SPR_setVisibility(s, HIDDEN); } continue; }
            nacer(b, i, cx, y0);
            t = 0;
        }
        if (!b->viva) continue;
        if (!(t & 1)) {
            b->x += b->vx;
            if (!(t & 3) && b->y < piso) b->y += b->vy;
        }
        s16 x = (b->x >> 3) - cx, y = (b->y >> 3) - cy;
        if (x < -32) { b->x += ANCHO << 3; x += ANCHO; }
        else if (x >= 352) { b->x -= ANCHO << 3; x -= ANCHO; }
        if (alta) {
            if (y < -32) { b->y += 160 << 3; y += 160; }
            else if (y > 128) { b->y -= 160 << 3; y -= 160; }
        }
        u8 f = (b->oscura ? 2 : 0) + (t > 40 && t < VIDA - 50);
        if (f != b->f) {
            b->f = f;
            SPR_setVRAMTileIndex(s, base + (f << 4));
            SPR_setHFlip(s, b->vx < 0);
            SPR_setVFlip(s, (i & 2) != 0);
        }
        /* la visibilidad no es automática, así que se puede escribir la posición directo; y solo se toca al cambiar */
        if (x > -32 && x < 320 && y >= HUD_Y && y < 224) {
            s->x = x + 0x80; s->y = y + 0x80;
            if (!s->visibility) SPR_setVisibility(s, VISIBLE);
        } else if (s->visibility) SPR_setVisibility(s, HIDDEN);
    }
}
