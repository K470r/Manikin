/* Menú de pausa (aprobado por Edwin el 17 dic): START abre el mapa; B pasa por las zonas vistas; C muestra la
 * pantalla de SERA (energía, habilidades, mejoras, fragmentos); A abre las opciones sin salir de la partida;
 * START vuelve al juego. En las ROM de prueba, abajo + START abre el menú de prueba.
 *
 * Planos: el marco, los paneles y las salas del mapa van en el plano A (prioridad baja); letras, íconos y el
 * retrato de SERA en el plano B con prioridad alta, encima. La ventana no se usa (las opciones tampoco la usan).
 * Los tiles van donde estaban los de la sala, que main vuelve a cargar al salir. */
#include <genesis.h>
#include "pausa.h"
#include "textos.h"
#include "opciones.h"
#include "sonidos.h"
#include "resources.h"
#include "menu_gen.h"
#include "pausa_gen.h"
#include "paletas_gen.h"
#include "core/partida.h"
#include "core/ajustes.h"

enum { P_MAPA, P_SERA };

static u16 idx_fuente, idx_ui, idx_sera;

#define UI(k) (idx_ui + (k))
static void poner(u16 k, u16 x, u16 y, bool hf, bool vf)
{
    VDP_setTileMapXY(BG_A, TILE_ATTR_FULL(PAL0, FALSE, vf, hf, UI(k)), x, y);
}
static void icono(u16 k, u16 x, u16 y)
{
    VDP_setTileMapXY(BG_B, TILE_ATTR_FULL(PAL0, TRUE, FALSE, FALSE, UI(k)), x, y);
}

/* recuadro de nueve piezas: esquina, borde de arriba, borde izquierdo y relleno (los demás se voltean) */
static void recuadro(u16 e, u16 t, u16 l, u16 f, u16 x0, u16 y0, u16 w, u16 h)
{
    u16 x1 = x0 + w - 1, y1 = y0 + h - 1;
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, UI(f)), x0 + 1, y0 + 1, w - 2, h - 2);
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, UI(t)), x0 + 1, y0, w - 2, 1);
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, TRUE, FALSE, UI(t)), x0 + 1, y1, w - 2, 1);
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, UI(l)), x0, y0 + 1, 1, h - 2);
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, TRUE, UI(l)), x1, y0 + 1, 1, h - 2);
    poner(e, x0, y0, FALSE, FALSE); poner(e, x1, y0, TRUE, FALSE);
    poner(e, x0, y1, FALSE, TRUE);  poner(e, x1, y1, TRUE, TRUE);
}
static void panel(u16 x, u16 y, u16 w, u16 h) { recuadro(PZ_PANEL_E, PZ_PANEL_T, PZ_PANEL_L, PZ_PANEL_F, x, y, w, h); }

/* fondo de rejilla, cabecera (título a la izquierda, rótulo a la derecha) y pie con la ayuda */
static void marco(Texto titulo, Texto rotulo, Texto ayuda)
{
    VDP_clearPlane(BG_B, TRUE);
    VDP_fillTileMapRect(BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, UI(PZ_FONDO)), 0, 0, 64, 32);
    for (u16 y = 0; y < 28; y += 4)
        for (u16 x = 0; x < 40; x += 4) poner(PZ_FONDO_PUNTO, x, y, FALSE, FALSE);
    panel(1, 1, 38, 3);
    texto(BG_B, tx(titulo), 3, 2, PAL2, TRUE);
    const char *r = tx(rotulo);
    texto(BG_B, r, 37 - texto_largo(r), 2, PAL1, TRUE);
    panel(1, 24, 38, 4);
    texto_centro(BG_B, tx(ayuda), 25, PAL1, TRUE);
    texto_centro(BG_B, tx(TX_AYUDA_PAUSA_JUEGO), 26, PAL1, TRUE);
}

/* --- mapa ------------------------------------------------------------------------------------------------------ */
#define CELDA 3                  /* tiles por pantalla del juego en el mapa */
#define MAPA_X 3
#define MAPA_Y 5

static bool sala_conocida(u16 n, u8 actual)
{
    return ((partida.visitadas >> n) & 1) || partida.mapa || n == sala_en_mapa(actual);
}

static void pantalla_mapa(const Mundo *m)
{
    marco(TX_MAPA, TX_ZONA1, TX_AYUDA_PAUSA_MAPA);
    panel(1, 4, 38, 20);
    if (!sala_es_juego(m->sala_id)) {       /* salas de prueba: no son parte del mapa */
        texto_centro(BG_B, tx(TX_SIN_MAPA), 13, PAL1, TRUE);
        return;
    }
    for (u16 n = 0; n < N1_SALAS; n++) {
        if (!sala_conocida(n, m->sala_id)) continue;
        const SalaMapa *s = &n1_mapa[n];
        bool vista = ((partida.visitadas >> n) & 1) || n == sala_en_mapa(m->sala_id);
        u16 b = vista ? PZ_SALA_E : PZ_DESC_E;  /* E, T, L, F, TP, LP en ese orden */
        recuadro(b, b + 1, b + 2, b + 3, MAPA_X + s->x * CELDA, MAPA_Y + s->y * CELDA, s->w * CELDA, s->h * CELDA);
    }
    for (u16 i = 0; i < N1_PUERTAS; i++) {
        const PuertaMapa *p = &n1_puertas_mapa[i];
        if (!sala_conocida(p->sala, m->sala_id)) continue;
        bool vista = ((partida.visitadas >> p->sala) & 1) || p->sala == sala_en_mapa(m->sala_id);
        u16 tp = vista ? PZ_SALA_TP : PZ_DESC_TP, lp = vista ? PZ_SALA_LP : PZ_DESC_LP;
        u16 x = MAPA_X + p->x * CELDA, y = MAPA_Y + p->y * CELDA;
        switch (p->lado) {
        case 0: poner(lp, x, y + 1, FALSE, FALSE); break;
        case 1: poner(lp, x + CELDA - 1, y + 1, TRUE, FALSE); break;
        case 2: poner(tp, x + 1, y, FALSE, FALSE); break;
        default: poner(tp, x + 1, y + CELDA - 1, FALSE, TRUE); break;
        }
    }
    for (u16 n = 0; n < N1_SALAS; n++)
        if (n1_mapa[n].pedestal && sala_conocida(n, m->sala_id))
            icono(PZ_PEDESTAL, MAPA_X + n1_mapa[n].x * CELDA + 1, MAPA_Y + n1_mapa[n].y * CELDA + 1);
    /* SERA: la pantalla de la sala en la que está */
    const SalaMapa *s = &n1_mapa[sala_en_mapa(m->sala_id)];
    s16 cx = a_px(m->j.x) / 320, cy = (a_px(m->j.y) - 1) / 224;
    if (sala_es_larga(m->sala_id)) cx = cx * s->w / (m->sala.w / 40);     /* mide más pantallas que su lugar en el mapa */
    if (cx < 0) cx = 0;
    if (cx >= s->w) cx = s->w - 1;
    if (cy < 0) cy = 0;
    if (cy >= s->h) cy = s->h - 1;
    u16 mx = MAPA_X + (s->x + cx) * CELDA + 1, my = MAPA_Y + (s->y + cy) * CELDA + 1;
    if (s->pedestal && cx == 0 && cy == 0) mx++;      /* no tapar el pedestal */
    icono(PZ_MARCA, mx, my);
    /* leyenda abajo a la izquierda, donde el mapa está vacío */
    icono(PZ_PEDESTAL, 3, 21); texto(BG_B, tx(TX_PEDESTAL), 5, 21, PAL1, TRUE);
    icono(PZ_MARCA, 3, 22);    texto(BG_B, tx(TX_AQUI), 5, 22, PAL1, TRUE);
}

/* --- pantalla de SERA ------------------------------------------------------------------------------------------ */
static void numero(char *t, u16 a, u16 b) { sprintf(t, "%u/%u", a, b); }

static void pantalla_sera(const Mundo *m)
{
    char t[12];
    marco(TX_SERA, TX_PAUSA, TX_AYUDA_PAUSA_SERA);
    panel(1, 4, 12, 20);
    panel(13, 4, 26, 20);
    VDP_fillTileMapRectInc(BG_B, TILE_ATTR_FULL(PAL2, TRUE, FALSE, FALSE, idx_sera),
                           1 + (12 - PAUSA_SERA_TW) / 2, 5 + (18 - PAUSA_SERA_TH) / 2, PAUSA_SERA_TW, PAUSA_SERA_TH);

    /* energía */
    u16 e = m->j.energia, emax = partida.energia_max ? partida.energia_max : ENERGIA_MAX;
    texto(BG_B, tx(TX_VIDA), 14, 5, PAL2, TRUE);
    u16 llenos = (e * 10 + emax - 1) / emax;
    for (u16 i = 0; i < 10; i++) icono(i < llenos ? PZ_BARRA_SI : PZ_BARRA_NO, 14 + i, 6);
    numero(t, e, emax);
    texto(BG_B, t, 25, 6, PAL0, TRUE);

    /* habilidades (C las elige en el juego); las que faltan se ven como casillas vacías */
    texto(BG_B, tx(TX_HABILIDADES), 14, 8, PAL2, TRUE);
    static const Texto hab[2] = { TX_HAB_CHISPA, TX_HAB_DRON };
    const bool tiene[2] = { (aj.mejoras & M_CHISPA) != 0, (aj.mejoras & M_DESACOPLE) != 0 };
    for (u16 i = 0; i < 6; i++) {
        u16 x = 14 + (i & 1) * 12, y = 9 + i / 2;
        bool si = i < 2 && tiene[i];
        icono(si ? PZ_PUNTO_SI : PZ_PUNTO_NO, x, y);
        u16 pal = si && m->j.habilidad == i ? PAL0 : PAL1;
        texto(BG_B, si ? tx(hab[i]) : tx(TX_BLOQUEADA), x + 1, y, pal, TRUE);
    }

    /* mejoras que ya tiene (la Chispa está arriba, con las habilidades) */
    texto(BG_B, tx(TX_MEJORAS), 14, 13, PAL2, TRUE);
    u16 k = 0;
    for (u16 b = 0; b < 16 && k < 12; b++) {
        u16 bit = 1u << b;
        if (bit > M_TODAS || bit == M_CHISPA || !(aj.mejoras & bit)) continue;
        u16 x = 15 + (k & 1) * 12, y = 14 + k / 2;     /* sin viñeta: los nombres largos llenan la columna */
        texto(BG_B, tx_mejora(b), x, y, PAL1, TRUE);
        k++;
    }
    for (u16 gd = 1; gd <= aj.guardia && k < 12; gd++, k++) {
        u16 x = 15 + (k & 1) * 12, y = 14 + k / 2;
        texto(BG_B, tx(gd == 1 ? TX_GUARDIA1 : TX_GUARDIA2), x, y, PAL1, TRUE);
    }
    if (!k) texto(BG_B, tx(TX_SIN_MEJORAS), 15, 14, PAL1, TRUE);

    /* fragmentos de código: 12 casillas */
    u16 nf = 0;
    for (u16 i = 0; i < 12; i++) if ((partida.fragmentos >> i) & 1) nf++;
    texto(BG_B, tx(TX_FRAGMENTOS), 14, 20, PAL2, TRUE);
    numero(t, nf, 12);
    texto(BG_B, t, 37 - texto_largo(t), 20, PAL0, TRUE);
    for (u16 i = 0; i < 12; i++) icono((partida.fragmentos >> i) & 1 ? PZ_FRAG_SI : PZ_FRAG_NO, 14 + i * 2, 21);
}

/* --- bucle ----------------------------------------------------------------------------------------------------- */
static void dibujar(u16 cual, const Mundo *m)
{
    if (cual == P_MAPA) pantalla_mapa(m); else pantalla_sera(m);
}

static void paletas(void)
{
    PAL_setColors(0, pal_pausa, 16, DMA);
    PAL_setPalette(PAL2, pal_sera, DMA);
    PAL_setColors(48, pal_menu + 48, 16, DMA);      /* colores de la fuente del menú */
}

u8 pausa(const Mundo *m, u16 vram)
{
    idx_fuente = vram;
    idx_ui = idx_fuente + 3 * MENU_FUENTE_VARIANTE;
    idx_sera = idx_ui + PZ_TOTAL;
    VDP_setWindowVPos(FALSE, 0);
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    VDP_loadTileSet(&ts_fuente_menu, idx_fuente, DMA);
    VDP_loadTileSet(&ts_pausa_ui, idx_ui, DMA);
    VDP_loadTileSet(&ts_pausa_sera, idx_sera, DMA);
    texto_fuente_menu(idx_fuente);
    paletas();

    u16 cual = P_MAPA, prev = JOY_readJoypad(JOY_1), t = 0;
    u8 salida = PAUSA_JUEGO;
    dibujar(cual, m);
    while (TRUE) {
        SYS_doVBlankProcess();
        t++;
        /* la marca de SERA en el mapa parpadea entre blanco y cian */
        PAL_setColor(PAL_PAUSA_MARCA, (t & 16) ? 0x0EE6 : 0x0EEE);
        u16 p = JOY_readJoypad(JOY_1), n = p & ~prev;
        prev = p;
        if (n & (BUTTON_A | BUTTON_B | BUTTON_C)) sonar(SON_MENU_MUEVE);
        if (n & BUTTON_START) { sonar(SON_PAUSA); salida = (p & BUTTON_DOWN) ? PAUSA_PRUEBA : PAUSA_JUEGO; break; }
        if (n & BUTTON_C) { if (cual != P_SERA) { cual = P_SERA; dibujar(cual, m); } }
        else if (n & BUTTON_B) { cual = P_MAPA; dibujar(cual, m); }   /* en el mapa: siguiente zona vista (hoy, la 1) */
        else if (n & BUTTON_A) {
            marco(TX_OPCIONES, TX_PAUSA, TX_AYUDA_PAUSA_JUEGO);
            VDP_clearPlane(BG_B, TRUE);
            panel(1, 1, 38, 27);
            opciones_pantalla();
            paletas();
            dibujar(cual, m);
            prev = JOY_readJoypad(JOY_1);
        }
    }
    texto_fuente_menu(0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE);
    return salida;
}
