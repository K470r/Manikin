/* Partículas con sprites. La lluvia y las brasas van en coordenadas de pantalla y se corren con la cámara (así
   parecen estar en la sala sin guardar posiciones del mundo); los pulsos de la estación van en coordenadas de la
   sala, bajando por los cables del techo hasta el tótem. */
#include "particulas.h"
#include "resources.h"
#include "core/sala.h"

#define LLUVIA_N 14
#define BRASA_N  8
#define HUD_Y    16             /* las filas del HUD: nada se dibuja encima */
#define PANT_W   320
#define PANT_H   224

enum { P_NADA, P_LLUVIA, P_BRASAS, P_MAGMA, P_PULSOS };

static Sprite *spr_ll[LLUVIA_N], *spr_br[BRASA_N];
static s16 lx[LLUVIA_N], ly[LLUVIA_N];
static s16 bx[BRASA_N], by[BRASA_N], bv[BRASA_N];     /* brasas: x, y en 1/4 px; bv, fase del vaivén */
static u8 modo;
static s32 cam_ant;
static u16 semilla = 12345;

static u16 azar(u16 n)
{
    semilla = semilla * 25173 + 13849;
    return (semilla >> 4) % n;
}

static void ver(Sprite *s, bool si) { SPR_setVisibility(s, si ? AUTO_FAST : HIDDEN); }

void particulas_init(void)
{
    for (u16 i = 0; i < LLUVIA_N; i++)
        spr_ll[i] = SPR_addSprite(&spr_lluvia, 0, 0, TILE_ATTR(PAL3, TRUE, FALSE, FALSE));
    for (u16 i = 0; i < BRASA_N; i++)
        spr_br[i] = SPR_addSprite(&spr_brasa, 0, 0, TILE_ATTR(PAL3, TRUE, FALSE, FALSE));
    particulas_ocultar();
}

/* las salas con humo necesitan estos sprites (el motor tiene 80 para todo): se sueltan y se vuelven a crear al salir */
void particulas_soltar(void)
{
    if (!spr_ll[0]) return;
    for (u16 i = 0; i < LLUVIA_N; i++) { SPR_releaseSprite(spr_ll[i]); spr_ll[i] = NULL; }
    for (u16 i = 0; i < BRASA_N; i++) { SPR_releaseSprite(spr_br[i]); spr_br[i] = NULL; }
}

void particulas_ocultar(void)
{
    if (!spr_ll[0]) return;             /* todavía no se crearon (la primera sala se elige antes) */
    for (u16 i = 0; i < LLUVIA_N; i++) ver(spr_ll[i], FALSE);
    for (u16 i = 0; i < BRASA_N; i++) ver(spr_br[i], FALSE);
}

static void brasa_nueva(u16 i, bool abajo)
{
    if (modo == P_MAGMA) bx[i] = (s16)(azar(PANT_W + 32) - 16) * 4;
    else bx[i] = (s16)azar(PANT_W) * 4;
    by[i] = (s16)(abajo ? PANT_H - 4 - azar(24) : HUD_Y + azar(PANT_H - HUD_Y)) * 4;
    bv[i] = azar(64);
}

void particulas_sala(u8 sala)
{
    particulas_ocultar();
    modo = sala == SALA_Z3 ? P_LLUVIA : sala == SALA_Z2 ? P_BRASAS : sala == SALA_Z7 ? P_MAGMA :
           sala == SALA_RECARGA ? P_PULSOS : P_NADA;
    for (u16 i = 0; i < LLUVIA_N; i++) { lx[i] = azar(PANT_W + 64) - 32; ly[i] = HUD_Y + azar(PANT_H); }
    for (u16 i = 0; i < BRASA_N; i++) brasa_nueva(i, FALSE);
    cam_ant = -1;
}

/* los cables de la estación (x en la sala) y el tramo que recorren los pulsos (y de la sala) */
static const s16 cable_x[3] = { 76, 90, 97 };
#define PULSO_Y0 18
#define PULSO_Y1 76

void particulas_paso(s32 cam_x, s32 cam_y, u32 t, bool intro)
{
    s16 dc = cam_ant < 0 ? 0 : (s16)(cam_x - cam_ant);
    cam_ant = cam_x;
    if (modo == P_LLUVIA) {
        for (u16 i = 0; i < LLUVIA_N; i++) {
            ly[i] += 7; lx[i] -= 2 + dc;
            if (ly[i] > PANT_H || lx[i] < -16 || lx[i] > PANT_W + 16) {
                ly[i] = HUD_Y - (s16)azar(24); lx[i] = (s16)azar(PANT_W + 64) - 16;
            }
            SPR_setFrame(spr_ll[i], (i + (t >> 3)) & 1);
            SPR_setPosition(spr_ll[i], lx[i], ly[i]);
            ver(spr_ll[i], ly[i] >= HUD_Y);
        }
    } else if (modo == P_BRASAS || modo == P_MAGMA) {
        u16 n = modo == P_MAGMA ? BRASA_N : 5;
        for (u16 i = 0; i < n; i++) {
            by[i] -= modo == P_MAGMA ? 3 + (i & 1) : 2;                 /* suben despacio */
            bv[i] += 1;
            s16 vaiven = ((bv[i] >> 3) & 7) < 4 ? 1 : -1;
            bx[i] += vaiven - dc * 4;
            if (by[i] < HUD_Y * 4 || bx[i] < -32 || bx[i] > (PANT_W + 32) * 4) brasa_nueva(i, TRUE);
            u16 vida = (by[i] >> 2) < 90 ? 3 : (by[i] >> 2) < 140 ? 2 : (t + i) & 1;
            SPR_setFrame(spr_br[i], vida);
            SPR_setPosition(spr_br[i], (bx[i] >> 2) - 4, (by[i] >> 2) - 4);
            ver(spr_br[i], TRUE);
        }
    } else if (modo == P_PULSOS) {
        u16 vel = intro ? 3 : 1;
        u16 tramo = PULSO_Y1 - PULSO_Y0;
        for (u16 i = 0; i < 6; i++) {
            s16 y = PULSO_Y0 + (s16)(((t * vel) + (i / 3) * (tramo / 2) + (i % 3) * 17) % (tramo + 24));
            s16 x = cable_x[i % 3];
            bool si = y <= PULSO_Y1 && y - cam_y >= HUD_Y + 4 && x - cam_x > -8 && x - cam_x < PANT_W;
            SPR_setFrame(spr_br[i], 4 + ((t >> 2) + i) % 3);
            SPR_setPosition(spr_br[i], x - cam_x - 4, y - cam_y - 4);
            ver(spr_br[i], si);
        }
    }
}
