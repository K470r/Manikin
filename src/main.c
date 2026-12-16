/* Manikin — entrada y bucle principal (capa de la Genesis). La lógica está en src/core/ (sin SGDK). */
#include <genesis.h>
#include "resources.h"
#include "paletas_gen.h"
#include "emblema_gen.h"
#include "core/jugador.h"

#define PANTALLA_W 320
#define PANTALLA_H 224
#define HUD_FILAS  2

static Sala sala;
static Jugador jug;
static Map *mapa;
static Sprite *spr_j, *spr_c[CHISPA_MAX];
static s32 cam_x, cam_y;

static uint8_t leer_botones(void)
{
    u16 p = JOY_readJoypad(JOY_1);
    uint8_t b = 0;
    if (p & BUTTON_LEFT)  b |= BTN_IZQ;
    if (p & BUTTON_RIGHT) b |= BTN_DER;
    if (p & BUTTON_UP)    b |= BTN_ARRIBA;
    if (p & BUTTON_DOWN)  b |= BTN_ABAJO;
    if (p & BUTTON_C)     b |= BTN_SALTO;
    if (p & BUTTON_B)     b |= BTN_DISPARO;
    return b;
}

static void camara(void)
{
    s32 px = a_px(jug.x), py = a_px(jug.y);
    s32 tx = px - PANTALLA_W / 2, ty = py - 24 - PANTALLA_H / 2;
    cam_x += (tx - cam_x) / 4;     /* sigue con algo de suavidad */
    cam_y += (ty - cam_y) / 4;
    s32 mx = sala.w * 8 - PANTALLA_W, my = sala.h * 8 - PANTALLA_H;
    if (cam_x < 0) cam_x = 0;
    if (cam_x > mx) cam_x = mx;
    if (cam_y < -HUD_FILAS * 8) cam_y = -HUD_FILAS * 8;
    if (cam_y > my) cam_y = my;
}

static void hud(void)
{
    VDP_setTextPlane(WINDOW);
    VDP_setTextPalette(PAL1);
    VDP_clearTextLine(0); VDP_clearTextLine(1);
    VDP_drawText("SERA", 1, 0);
    VDP_drawText("BATERIA", 7, 0);
    VDP_fillTileMapRect(WINDOW, TILE_ATTR_FULL(PAL1, TRUE, FALSE, FALSE, TILE_SYSTEM_INDEX + 10), 15, 0, 12, 1);
    VDP_drawText("SALA DE PRUEBA - ATELIER", 1, 1);
}

/* --- Título: el emblema de SERA girando (escena precalculada en el PC, tools/precalc/emblema.py) -----------------
 * Cada cuadro trae sus 144 tiles listos. Dos bancos de VRAM: en cada borrado vertical se cambia el mapa al banco que
 * se llenó en el cuadro anterior y se copia el cuadro siguiente al otro banco (4,5 KB por DMA). Así nunca se ve un
 * cuadro a medio copiar. */
#define EMB_X ((40 - EMBLEMA_TW) / 2)
#define EMB_Y 3
static u16 mapa_emb[2][EMBLEMA_TILES];

static void emblema_subir(u16 cuadro, u16 banco, TransferMethod tm)
{
    const u8 *src = emblema_tiles + (u32)cuadro * EMBLEMA_BYTES_CUADRO;
    u16 tile = TILE_USER_INDEX + banco * EMBLEMA_TILES;
    if (tm == DMA_QUEUE) DMA_queueDma(DMA_VRAM, (void *)src, tile * 32, EMBLEMA_BYTES_CUADRO / 2, 2);
    else VDP_loadTileData((const u32 *)src, tile, EMBLEMA_TILES, DMA);
}

static void titulo(void)
{
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    PAL_setPalette(PAL3, pal_emblema, DMA);
    for (u16 b = 0; b < 2; b++)
        for (u16 i = 0; i < EMBLEMA_TILES; i++)
            mapa_emb[b][i] = TILE_ATTR_FULL(PAL3, FALSE, FALSE, FALSE, TILE_USER_INDEX + b * EMBLEMA_TILES + i);

    emblema_subir(0, 0, DMA);
    VDP_setTileMapDataRect(BG_A, mapa_emb[0], EMB_X, EMB_Y, EMBLEMA_TW, EMBLEMA_TH, EMBLEMA_TW, DMA);
    emblema_subir(1, 1, DMA_QUEUE);

    VDP_setTextPlane(BG_B);
    VDP_setTextPalette(PAL1);
    VDP_drawText("SERA - MANIKIN", 13, 17);
    VDP_drawText("una IA en un maniqui", 10, 19);

    u16 cuadro = 1, banco = 1, t = 0, prev = 0xFFFF;
    while (TRUE) {
        u16 p = JOY_readJoypad(JOY_1);
        if ((p & ~prev) & BUTTON_START) break;
        prev = p;
        /* el banco "banco" ya tiene el cuadro "cuadro": mostrarlo y llenar el otro con el siguiente */
        VDP_setTileMapDataRect(BG_A, mapa_emb[banco], EMB_X, EMB_Y, EMBLEMA_TW, EMBLEMA_TH, EMBLEMA_TW, DMA_QUEUE);
        cuadro = (cuadro + 1) & (EMBLEMA_CUADROS - 1);
        banco ^= 1;
        emblema_subir(cuadro, banco, DMA_QUEUE);
        if ((t++ & 31) == 0) VDP_drawText((t & 32) ? "             " : "PULSA  START", 14, 23);
        SYS_doVBlankProcess();
    }
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
}

int main(bool hardReset)
{
    (void)hardReset;
    JOY_init();
    VDP_setScreenWidth320();
    SPR_init();

    PAL_setPalette(PAL0, pal_sala, DMA);
    PAL_setPalette(PAL1, pal_ciudad, DMA);
    PAL_setPalette(PAL2, pal_sera, DMA);
    PAL_setPalette(PAL3, pal_sera, DMA);

    titulo();

    /* VRAM: tiles de la sala y luego los de la ciudad; comprobar que caben antes de seguir */
    u16 idx = TILE_USER_INDEX;
    u16 t_sala = ts_sala.numTile, t_ciudad = img_ciudad.tileset->numTile;
    if (idx + t_sala + t_ciudad > TILE_USER_MAX_INDEX) {
        char m[40];
        sprintf(m, "VRAM: %u+%u > %u", t_sala, t_ciudad, TILE_USER_MAX_INDEX - idx);
        SYS_die(m);
    }
    VDP_loadTileSet(&ts_sala, idx, DMA);
    mapa = MAP_create(&map_sala, BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, idx));
    idx += t_sala;
    VDP_drawImageEx(BG_B, &img_ciudad, TILE_ATTR_FULL(PAL1, FALSE, FALSE, FALSE, idx), 0, 0, FALSE, TRUE);
    idx += t_ciudad;

    VDP_setWindowVPos(FALSE, HUD_FILAS);
    hud();

    sala.col = &sala_prueba_col[0][0];
    sala.w = SALA_PRUEBA_W;
    sala.h = SALA_PRUEBA_H;
    jugador_init(&jug, 64, 440);
    cam_x = 0; cam_y = sala.h * 8 - PANTALLA_H;

    spr_j = SPR_addSprite(&spr_sera, 0, 0, TILE_ATTR(PAL2, TRUE, FALSE, FALSE));
    for (int i = 0; i < CHISPA_MAX; i++) {
        spr_c[i] = SPR_addSprite(&spr_chispa, 0, 0, TILE_ATTR(PAL2, TRUE, FALSE, FALSE));
        SPR_setVisibility(spr_c[i], HIDDEN);
    }

    u16 prev_a = 0, danada = 0;
    while (TRUE) {
        /* A (prueba): alterna la paleta A (normal) y la B (dañado) de SERA */
        u16 pa = JOY_readJoypad(JOY_1) & BUTTON_A;
        if (pa && !prev_a) { danada ^= 1; PAL_setPalette(PAL2, danada ? pal_sera_danada : pal_sera, DMA_QUEUE); }
        prev_a = pa;
        jugador_paso(&jug, &sala, leer_botones());
        camara();

        MAP_scrollTo(mapa, cam_x, cam_y < 0 ? 0 : cam_y);
        VDP_setHorizontalScroll(BG_B, -(cam_x >> 2));
        VDP_setVerticalScroll(BG_B, (cam_y >> 3) - 16);

        s16 sx = (a_px(jug.x)) - cam_x - SERA_OX, sy = (a_px(jug.y)) - (cam_y < 0 ? 0 : cam_y) - SERA_OY;
        SPR_setPosition(spr_j, sx, sy);
        SPR_setAnimAndFrame(spr_j, jug.anim, jug.cuadro);
        SPR_setHFlip(spr_j, jug.mira_izq);
        for (int i = 0; i < CHISPA_MAX; i++) {
            Chispa *c = &jug.chispa[i];
            if (c->vida) {
                SPR_setVisibility(spr_c[i], VISIBLE);
                SPR_setPosition(spr_c[i], a_px(c->x) - cam_x - 4, a_px(c->y) - (cam_y < 0 ? 0 : cam_y) - 4);
            } else SPR_setVisibility(spr_c[i], HIDDEN);
        }
        SPR_update();
        SYS_doVBlankProcess();
    }
    return 0;
}
