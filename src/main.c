/* Manikin — entrada y bucle principal (capa de la Genesis). La lógica está en src/core/ (sin SGDK). */
#include <genesis.h>
#include "resources.h"
#include "salas.h"
#include "real.h"
#include "particulas.h"
#include "core/vitrinas_col.h"
#include "paletas_gen.h"
#include "menu_gen.h"
#include "intro.h"
#include "pausa.h"
#include "salas_gen.h"
#include "fondo.h"
#include "jefe.h"
#include "core/mundo.h"
#include "textos.h"
#include "opciones.h"
#include "musica.h"
#include "sonidos.h"
#include "citas_gen.h"
#include "core/partida.h"
#include "nivel1_gen.h"
#include "largo_gen.h"
#include "pal_n1.h"
#include "en_anim.h"

#define PANTALLA_W 320
#define PANTALLA_H 224
#define HUD_FILAS  2
#define CABLE_MAX  26
#define ELEC_N     ((ELECTRICO_X1 - ELECTRICO_X0) / 16)

static Mundo m;
static Map *mapa;
static Sprite *spr_j, *spr_d, *spr_c[CHISPA_MAX], *spr_cab[CABLE_MAX], *spr_bl[BLANCOS], *spr_ras, *spr_tom,
              *spr_el[ELEC_N];
static s32 cam_x, cam_y;
static u16 idx_hud;
static u16 intro;               /* cuadros que quedan de la entrada de la IA al cuerpo (sala de recarga) */
static u16 pal0[16];            /* paleta de la sala con sus ciclos de color */

#define INTRO_T     150
#define INTRO_DESPIERTA 34      /* cuadros finales: se incorpora */

/* --- gráficos de cada sala: tiles y mapa del plano A, paleta y fondo (zona de tools/fondos, 0 = la ciudad) ------ */
typedef struct {
    const TileSet *ts; const MapDefinition *map; const u16 *pal; u8 zona;
    const u16 *pal_agua, *fondo_agua;
    u8 real;                    /* zona realista (vitrina): paletas, agua y fondo salen de fondo_real() */
    const Fondo *fondo;         /* salas del nivel 1: su fondo y sus dos paletas (tools/nivel1) */
} SalaGfx;
#define VITRINA_GFX(n) { &ts_real_z##n, &map_real_z##n, NULL, 0, NULL, NULL, n }
static const SalaGfx sala_gfx[SALAS_N] = {
    [SALA_RECARGA]  = { &ts_real_z10, &map_real_z10, NULL, 0, NULL, NULL, 10 },   /* tienda realista */
    [SALA_PRUEBA]   = { &ts_sala, &map_sala, pal_sala, 0, NULL, NULL },
    [SALA_LIQUIDOS] = { &ts_liquidos, &map_liquidos, pal_liquidos, 5, pal_liquidos_agua, pal_cuevas_agua },
    [SALA_Z1] = VITRINA_GFX(1), [SALA_Z2] = VITRINA_GFX(2), [SALA_Z3] = VITRINA_GFX(3), [SALA_Z4] = VITRINA_GFX(4),
    [SALA_Z5] = VITRINA_GFX(5), [SALA_Z6] = VITRINA_GFX(6), [SALA_Z7] = VITRINA_GFX(7), [SALA_Z8] = VITRINA_GFX(8),
    [SALA_Z9] = VITRINA_GFX(9),
    [SALA_ATRIO]    = { &ts_real_z11, &map_real_z11, NULL, 0, NULL, NULL, 11 },   /* atrio colapsado */
    N1_GFX
};
static const char *const salas_nombre[SALA_N1_PRIMERA] = { "RECARGA", "PRUEBA", "LIQUIDOS", "Z1 COMERCIAL", "Z2 CIUDAD",
    "Z3 MILITAR", "Z4 SELVA", "Z5 CUEVAS", "Z6 INUNDADAS", "Z7 MAGMA", "Z8 NUCLEO", "Z9 NAVE", "ATRIO" };
static const char *nombre_sala(u8 id)
{
    if (id == SALA_JEFE_CENTRO) return "JEFE CENTRO";
    return sala_es_larga(id) ? largo_nombres[id - SALA_L1] : sala_es_n1(id) ? n1_nombres[id - SALA_N1_PRIMERA] : salas_nombre[id];
}

/* las salas largas (inc/largo.h) no usan sala_gfx ni MAP_*: tienen su propia ficha y su propio scroll */
static const SalaLarga *larga(void) { return sala_es_larga(m.sala_id) ? &salas_largas[m.sala_id - SALA_L1] : NULL; }
/* después de cambiar de sala: la colisión de una sala larga hay que descomprimirla antes de mover nada */
static void abrir_sala(void) { if (larga()) m.sala.bloques = largo_abrir(larga()); else largo_cerrar(); }
static u8 paleta_modo;          /* 0 automática, 1 siempre A, 2 siempre B */
static u8 paleta_actual = 0xFF;

static uint8_t leer_botones(u16 p) { return config_botones(p); }

static s32 cam_y0(void) { return cam_y < 0 ? 0 : cam_y; }

static bool en_arena(void) { return m.sala_id == SALA_JEFE_CENTRO; }

static void camara(void)
{
    if (en_arena()) { cam_x = cam_y = 0; return; }       /* una pantalla fija */
    const Jugador *j = &m.j;
    s32 px = a_px(j->x), py = a_px(j->y) - 24;
    if (j->dron.activo) { px = a_px(j->dron.x); py = a_px(j->dron.y); }   /* sigue a la cabeza */
    s32 tx = px - PANTALLA_W / 2, ty = py - PANTALLA_H / 2;
    cam_x += (tx - cam_x) / 4;
    cam_y += (ty - cam_y) / 4;
    s32 mx = m.sala.w * 8 - PANTALLA_W, my = m.sala.h * 8 - PANTALLA_H;
    if (cam_x < 0) cam_x = 0;
    if (cam_x > mx) cam_x = mx;
    if (cam_y < -HUD_FILAS * 8) cam_y = -HUD_FILAS * 8;
    if (cam_y > my) cam_y = my;
}

/* --- HUD (plano WINDOW, filas 0 y 1) ---------------------------------------------------------------------------- */
enum { HUD_FONDO = 0, HUD_ENERGIA = 1, HUD_VERDE = 10, HUD_AMARILLO = 19, HUD_ROJO = 28 };

static void barra(u16 x, u16 y, u16 base, s16 px)   /* 8 tiles = 64 px */
{
    for (u16 i = 0; i < 8; i++) {
        s16 f = px - i * 8;
        if (f < 0) f = 0;
        if (f > 8) f = 8;
        VDP_setTileMapXY(WINDOW, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, idx_hud + base + f), x + i, y);
    }
}

static s16 hud_energia = -1, hud_barra = -1, hud_base = -1;
static const char *hud_estado;
static u8 hud_obj;                          /* lo que SERA tomó y se está anunciando */
static u8 hud_apunta = 0xFF, hud_aviso = 0xFF, hud_hab = 0xFF, aviso, aviso_t;

static const char linea[] = "                                        ";   /* 40 espacios opacos */

static void hud_forzar(void) { hud_obj = 0; hud_energia = hud_barra = hud_base = -1; hud_estado = 0; hud_apunta = hud_aviso = hud_hab = 0xFF; }

static void hud_marco(void)
{
    VDP_setTextPlane(WINDOW);
    VDP_setTextPalette(PAL3);
    VDP_setTextPriority(TRUE);
    VDP_drawText(linea, 0, 0); VDP_drawText(linea, 0, 1);
    VDP_drawText("SERA", 1, 0);
    hud_forzar();
}

/* la línea de estado se arma en RAM y sube en una DMA de 80 bytes: letra por letra costaba unas 40 líneas de CPU.
 * Lleva prioridad: sin ella, las salas con humo la ponen en sombra. */
static u16 hud_fila[40];
static void fila_vacia(void) { memsetU16(hud_fila, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, TILE_FONT_INDEX), 40); }
static u16 fila_texto(const char *s, u16 x) { return texto_fila(&hud_fila[x], s, PAL3, TRUE); }
static void fila_subir(void) { DMA_queueDma(DMA_VRAM, hud_fila, VDP_WINDOW + 128, 40, 2); }

static void hud(void)
{
    const Jugador *j = &m.j;
    char t[12];
    if (j->energia != hud_energia) {
        hud_energia = j->energia;
        sprintf(t, "%02u", j->energia);
        VDP_drawText(t, 6, 0);
        barra(9, 0, HUD_ENERGIA, (s16)j->energia * 64 / (partida.energia_max ? partida.energia_max : ENERGIA_MAX));
    }
    /* barra del cuerpo solo: solo mientras la cabeza está fuera */
    s16 bpx = j->barra_max && j->barra ? (s16)((s32)j->barra * 64 / j->barra_max) : -1;
    if (j->estado != E_SOLO && j->estado != E_DESACOPLE && j->estado != E_ASCENSO) bpx = -1;
    if (j->estado == E_DESACOPLE) bpx = 64;
    s16 base = bpx > 32 ? HUD_VERDE : bpx > 16 ? HUD_AMARILLO : HUD_ROJO;
    if (bpx != hud_barra || base != hud_base) {
        if (bpx < 0) VDP_drawText("                ", 19, 0);
        else {
            if (hud_barra < 0) VDP_drawText("CUERPO", 19, 0);
            barra(26, 0, base, bpx);
        }
        hud_barra = bpx; hud_base = base;
    }
    /* texto de estado: qué hace SERA y hacia dónde apunta */
    static u8 estado_previo = 0xFF;
    if (j->estado != estado_previo) { estado_previo = j->estado; aviso = AVISO_NADA; aviso_t = 0; }
    if (j->aviso) { aviso = j->aviso; aviso_t = 90; m.j.aviso = AVISO_NADA; }
    else if (aviso_t && !--aviso_t) aviso = AVISO_NADA;
    const char *e = jugador_nombre_estado(j);
    /* lo que SERA tomó o hizo en el nivel 1 (fragmento, celda, pedestal...): ocupa la línea mientras dura */
    u8 ob = m.aviso_t ? m.aviso_obj : 0;
    if (ob != hud_obj) {
        hud_obj = ob;
        hud_estado = NULL;                  /* al terminar, se vuelve a escribir la línea normal */
        if (ob) {
            static const Texto ta[] = { TX_N, TX_OB_CHISPA, TX_OB_BARRIDA, TX_OB_CELDA, TX_OB_FRAGMENTO, TX_OB_MAPA,
                                        TX_OB_GUARDADO, TX_OB_TERMINAL, TX_OB_SALIDA };
            char f[40];
            fila_vacia();
            if (ob == OAV_FRAGMENTO) sprintf(f, "%s %u/12", tx(TX_OB_FRAGMENTO), m.aviso_n);
            else strcpy(f, tx(ta[ob]));
            fila_texto(f, (40 - texto_largo(f)) / 2);
            fila_subir();
        }
    }
    if (ob) return;
    if (e != hud_estado || j->apunta != hud_apunta || aviso != hud_aviso || j->habilidad != hud_hab) {
        static const Texto dirs[] = { TX_FRENTE, TX_DIAG_ARR, TX_ARRIBA, TX_DIAG_ABA, TX_ABAJO };
        static const Texto avisos[] = { TX_N, TX_AV_EXPUESTO, TX_AV_LIMITE, TX_AV_TOMA, TX_AV_LEJOS };
        fila_vacia();
        fila_texto(tx_estado(e), 1);
        if (aviso) fila_texto(tx(avisos[aviso]), 15);
        else if (j->estado == E_NORMAL) {
            u16 nn = fila_texto(tx(TX_APUNTA), 15);
            fila_texto(tx(dirs[j->apunta]), 16 + nn);
        }
        /* habilidad elegida con C, a la derecha */
        const char *h = tx_estado(jugador_nombre_habilidad(j));
        fila_texto(h, 39 - texto_largo(h));
        fila_subir();
        hud_estado = e; hud_apunta = j->apunta; hud_aviso = aviso; hud_hab = j->habilidad;
    }
}

/* --- menú de prueba (START): mejoras y valores ------------------------------------------------------------------- */
enum { MI_PARED, MI_OVERCLOCK, MI_BARRIDA, MI_ESFERA, MI_DESACOPLE, MI_CABLE, MI_GUARDIA, MI_RASTREADOR, MI_PALETA,
       MI_ENERGIA, MI_VCAMINA, MI_VCORRE, MI_SALTO, MI_GRAV, MI_VDASH, MI_AUTONOMIA, MI_DEFECTO, MI_INICIO, MI_SALA,
       MI_LASTRE, MI_REFRIG, MI_DOBLE, MI_MAPA, MI_FRAG, MI_TOTAL };
static const char *const menu_nombres[MI_TOTAL] = {
    "ADHERENTES  (REBOTE)", "OVERCLOCK   (TURBO)", "BARRIDA     (ABAJO)", "ESFERA      (ABAJO X2)",
    "DESACOPLE   (C Y A)", "CABLE DE DATOS", "GUARDIA DEL CUERPO", "RASTREADOR", "PALETA",
    "ENERGIA", "VEL. CAMINAR  PX", "VEL. CORRER   PX", "SALTO (VEL)   PX", "GRAVEDAD      PX", "VEL. OVERCLOCK PX",
    "AGUANTE CUERPO  S", "TODO POR DEFECTO", "IR A (IZQ/DER)", "SALA", "LASTRE      (AGUA)",
    "REFRIGERANTE (MAGMA)", "DOBLE SALTO (GIRO)", "MAPA (PAUSA)", "FRAGMENTOS" };
static u8 mapa_modo;            /* lo que muestra el mapa de la pausa (prueba): nada, directorio, medio, todo */
/* lugares de cada sala para "IR A": nombre y pies (x, y) */
typedef struct { const char *nombre; s16 x, y; } Lugar;
#define LUGARES 5
static const Lugar lugares[SALAS_N][LUGARES] = {
    [SALA_RECARGA]  = { { "INICIO", 84, 200 }, { "TIENDA", 300, 176 }, { "PASILLO", 520, 200 }, { "FINAL", 700, 200 } },
    [SALA_PRUEBA]   = { { "INICIO", 64, 464 }, { "COLUMNAS", 424, 464 }, { "TUNELES", 520, 464 }, { "TOMA", 940, 464 } },
    [SALA_LIQUIDOS] = { { "INICIO", 64, 224 }, { "AGUA", 360, 432 }, { "ESCALERA", 560, 304 }, { "MAGMA", 680, 224 } },
#define VITRINA_LUGARES(n) { { "INICIO", VITRINA##n##_INICIO_X, VITRINA##n##_INICIO_Y }, \
        { "CENTRO", 256, VITRINA##n##_INICIO_Y }, { "DERECHA", 440, VITRINA##n##_INICIO_Y }, \
        { "FINAL", 480, VITRINA##n##_INICIO_Y } }
    [SALA_Z1] = VITRINA_LUGARES(1), [SALA_Z2] = VITRINA_LUGARES(2), [SALA_Z3] = VITRINA_LUGARES(3),
    [SALA_Z4] = VITRINA_LUGARES(4), [SALA_Z5] = VITRINA_LUGARES(5), [SALA_Z6] = VITRINA_LUGARES(6),
    [SALA_Z7] = VITRINA_LUGARES(7), [SALA_Z8] = VITRINA_LUGARES(8), [SALA_Z9] = VITRINA_LUGARES(9),
    [SALA_ATRIO] = { { "SOTANO", ATRIO_INICIO_X, ATRIO_INICIO_Y }, { "PLANTA BAJA", 48, 448 },
                     { "PRIMER PISO", 296, 256 }, { "ARRIBA", 48, 96 } },
    LARGO_LUGARES
    [SALA_JEFE_CENTRO] = { { "PUERTA", 290, 216 } },
};
static u8 lugar;
static const u16 bits[MI_TOTAL] = { M_ADHERENTES, M_OVERCLOCK, M_BARRIDA, M_ESFERA, M_DESACOPLE, M_CABLE,
                                    [MI_LASTRE] = M_LASTRE, [MI_REFRIG] = M_REFRIG,
                                    [MI_DOBLE] = M_DOBLE };
static void entrar_sala(u8 sala);

static void px_texto(char *t, s16 v)   /* 1/256 px -> "1.50" */
{
    s32 c = (s32)v * 100 / 256;
    sprintf(t, "%d.%02d", (int)(c / 100), (int)(c % 100));
}

static void menu_valor(u16 i, char *t)
{
    switch (i) {
    case MI_GUARDIA: sprintf(t, "%u", aj.guardia); break;
    case MI_RASTREADOR: strcpy(t, m.con_rastreador ? "SI" : "NO"); break;
    case MI_PALETA: strcpy(t, paleta_modo == 0 ? "AUTO" : paleta_modo == 1 ? "A" : "B"); break;
    case MI_ENERGIA: sprintf(t, "%u", m.j.energia); break;
    case MI_VCAMINA: px_texto(t, aj.vcamina); break;
    case MI_VCORRE: px_texto(t, aj.vcorre); break;
    case MI_SALTO: px_texto(t, aj.salto); break;
    case MI_GRAV: px_texto(t, aj.grav); break;
    case MI_VDASH: px_texto(t, aj.vdash); break;
    case MI_AUTONOMIA: { u16 d = aj.autonomia * 10 / 60; sprintf(t, "%u.%u", d / 10, d % 10); } break;
    case MI_DEFECTO: t[0] = 0; break;
    case MI_INICIO: strcpy(t, sala_es_n1(m.sala_id) || !lugares[m.sala_id][lugar].nombre ? "INICIO" : lugares[m.sala_id][lugar].nombre); break;
    case MI_SALA: strcpy(t, nombre_sala(m.sala_id)); break;
    case MI_MAPA: { static const char *const mm[4] = { "VISTAS", "DIRECT", "MEDIO", "TODO" }; strcpy(t, mm[mapa_modo]); } break;
    case MI_FRAG: { u16 n = 0; for (u16 k = 0; k < 12; k++) n += (partida.fragmentos >> k) & 1; sprintf(t, "%u/12", n); } break;
    default: strcpy(t, (aj.mejoras & bits[i]) ? "SI" : "NO");
    }
}

static void menu_cambiar(u16 i, s16 d)
{
    switch (i) {
    case MI_GUARDIA: aj.guardia = (aj.guardia + 3 + d) % 3; break;
    case MI_RASTREADOR: m.con_rastreador ^= 1; break;
    case MI_PALETA: paleta_modo = (paleta_modo + 3 + d) % 3; break;
    case MI_ENERGIA: { s16 e = m.j.energia + d * 10; if (e < 1) e = 1; if (e > ENERGIA_MAX) e = ENERGIA_MAX; m.j.energia = e; } break;
    case MI_VCAMINA: aj.vcamina += d * 32; if (aj.vcamina < 64) aj.vcamina = 64; break;
    case MI_VCORRE: aj.vcorre += d * 32; if (aj.vcorre < 64) aj.vcorre = 64; break;
    case MI_SALTO: aj.salto += d * 64; if (aj.salto < 256) aj.salto = 256; break;
    case MI_GRAV: aj.grav += d * 4; if (aj.grav < 8) aj.grav = 8; break;
    case MI_VDASH: aj.vdash += d * 64; if (aj.vdash < 256) aj.vdash = 256; break;
    case MI_AUTONOMIA: { s16 a = aj.autonomia + d * 30; if (a < 30) a = 30; if (a > 1800) a = 1800; aj.autonomia = a; } break;
    case MI_DEFECTO: ajustes_defecto(&aj); paleta_modo = 0; m.con_rastreador = m.sala_id == SALA_PRUEBA; break;
    case MI_INICIO: {           /* lleva a SERA (y su punto de reinicio) a una parte de la sala */
        u16 e = m.j.energia;
        do lugar = (lugar + LUGARES + d) % LUGARES; while (lugar > 3 && !lugares[m.sala_id][lugar].nombre);      /* el quinto casi nunca está */
        Lugar n1 = { "INICIO", m.sala.inicio_x, m.sala.inicio_y };   /* salas del nivel 1: solo su inicio */
        const Lugar *l = sala_es_n1(m.sala_id) ? &n1 : &lugares[m.sala_id][lugar];
        jugador_init(&m.j, l->x, l->y);
        m.j.energia = e;
        cam_x = l->x - PANTALLA_W / 2;
        cam_y = l->y - 24 - PANTALLA_H / 2;
        intro = 0;
    } break;
    case MI_SALA: entrar_sala((m.sala_id + SALAS_N + d) % SALAS_N); lugar = 0; break;
    case MI_MAPA:               /* el directorio da el plano; MEDIO y TODO marcan salas como vistas */
        mapa_modo = (mapa_modo + 4 + d) % 4;
        partida.mapa = mapa_modo != 0;
        if (mapa_modo == 2) partida.visitadas |= 0x008001FFUL;   /* salas 1 a 9 y las calderas (24) */
        if (mapa_modo == 3) partida.visitadas = (1UL << N1_SALAS) - 1;
        break;
    case MI_FRAG: {
        u16 n = 0; for (u16 k = 0; k < 12; k++) n += (partida.fragmentos >> k) & 1;
        n = (n + 13 + d) % 13; partida.fragmentos = (1u << n) - 1;
    } break;
    default: aj.mejoras ^= bits[i];
    }
}

#define MENU_X 3
#define MENU_Y 2
static void menu_fila(u16 i, u16 sel)
{
    char v[32], fila[48];
    menu_valor(i, v);
    v[11] = 0;                              /* que quepa en la fila (nombres de sala largos) */
    sprintf(fila, "%c %-23s %-6s", i == sel ? '>' : ' ', menu_nombres[i], v);
    VDP_drawText(fila, MENU_X, MENU_Y + i);
}

static void ocultar_sprites(void);
static void n1_ocultar(void);
static void n1_sprites(void);

static void cargar_graficos(void);

/* SERA llegó a la salida del estacionamiento: fin del nivel 1 (por ahora, del juego) */
static void fin_nivel(void)
{
    musica_callar();
    PAL_fadeOutAll(30, FALSE);
    fondo_parar();
    ocultar_sprites();
    SPR_update();
    SYS_doVBlankProcess();
    if (mapa) { MAP_release(mapa); mapa = NULL; }
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);     /* la sala deja el suyo, por líneas */
    VDP_setHilightShadow(FALSE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    PAL_setPalette(PAL3, pal_objetos, CPU);
    u16 n = 0;
    for (u16 k = 0; k < 12; k++) n += (partida.fragmentos >> k) & 1;
    char t[40];
    const char *a = tx(TX_FIN_NIVEL1);
    texto(BG_A, a, (40 - texto_largo(a)) / 2, 10, PAL3, TRUE);
    sprintf(t, "%s: %u/12", tx(TX_FIN_FRAGMENTOS), n);
    texto(BG_A, t, (40 - texto_largo(t)) / 2, 13, PAL3, TRUE);
    a = tx(TX_FIN_SIGUE);
    texto(BG_A, a, (40 - texto_largo(a)) / 2, 16, PAL3, TRUE);
    u16 pal[64];
    PAL_getColors(0, pal, 64);
    memcpy(pal + 48, pal_objetos, 32);
    PAL_fadeInAll(pal, 30, FALSE);
    u16 prev = 0xFFFF;
    for (u16 f = 0; ; f++) {
        u16 p = JOY_readJoypad(JOY_1);
        if (f > 60 && (p & ~prev) & BUTTON_START) break;
        prev = p;
        SYS_doVBlankProcess();
    }
    PAL_fadeOutAll(30, FALSE);
    SYS_reset();
}

static void menu(void)
{
    fondo_parar();
    PAL_setColors(0, pal0, 16, DMA);
    VDP_setWindowVPos(FALSE, 28);
    VDP_fillTileMapRect(WINDOW, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, idx_hud + HUD_FONDO), 0, 0, 40, 28);
    VDP_clearPlane(BG_B, TRUE);           /* las letras tienen fondo transparente: que no se vea la ciudad */
    ocultar_sprites();
    SPR_update();
    VDP_setTextPlane(WINDOW);
    VDP_drawText("MENU DE PRUEBA - SERA", 3, 1);
    for (u16 i = 0; i < MI_TOTAL; i++) menu_fila(i, 0);
    VDP_drawText("ARRIBA/ABAJO ELIGE  IZQ/DER/A/B/C CAMBIA", 0, 26);
    VDP_drawText("JUEGO: A CORRE/DISPARA B SALTA C HABIL.", 0, 27);
    VDP_drawText("START SALE", 28, 1);
    u16 sel = 0, prev = 0xFFFF;
    SYS_doVBlankProcess();
    while (TRUE) {
        u16 p = JOY_readJoypad(JOY_1), n = p & ~prev;
        prev = p;
        if (n & BUTTON_START) break;
        u16 antes = sel;
        if (n & BUTTON_UP) sel = sel ? sel - 1 : MI_TOTAL - 1;
        if (n & BUTTON_DOWN) sel = sel + 1 < MI_TOTAL ? sel + 1 : 0;
        s16 d = (n & BUTTON_LEFT) ? -1 : (n & (BUTTON_RIGHT | BUTTON_A | BUTTON_B | BUTTON_C)) ? 1 : 0;
        if (d) {
            menu_cambiar(sel, d);
            if (sel == MI_DEFECTO || sel == MI_SALA) for (u16 i = 0; i < MI_TOTAL; i++) menu_fila(i, sel);
        }
        if (antes != sel) menu_fila(antes, sel);
        menu_fila(sel, sel);
        SYS_doVBlankProcess();
    }
    VDP_clearPlane(WINDOW, TRUE);
    VDP_setWindowVPos(FALSE, HUD_FILAS);
    cargar_graficos();
    hud_marco();
}

/* --- Título: el fondo del planeta (docs/img/menu/fondo_menu.png, aprobado por Edwin) en el plano A y las letras en
 * el plano B con la fuente del menú (transparente, con contorno). Mientras dura el título no hay sprites, así que el
 * fondo puede ocupar también la VRAM que luego usan; el juego la vuelve a llenar al empezar. */
#define MENU_IDX_FUENTE TILE_USER_INDEX
#define MENU_IDX_SERA   (MENU_IDX_FUENTE + 3 * MENU_FUENTE_VARIANTE)
#define MENU_IDX_FONDO  (MENU_IDX_SERA + MENU_SERA_TW * MENU_SERA_TH)

/* claridad del fondo: 16 = tal cual (título); en opciones se baja para que se lean todas las filas */
static void menu_fondo_luz(u16 luz)
{
    u16 p[48];
    for (u16 i = 0; i < 48; i++) {
        u16 c = pal_menu[i], r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
        r = (r * luz + 8) / 16; g = (g * luz + 8) / 16; b = (b * luz + 8) / 16;
        p[i] = (b << 9) | (g << 5) | (r << 1);
    }
    PAL_setColors(0, p, 48, DMA);
}

static void menu_cargar(void)
{
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    VDP_loadTileSet(&ts_fuente_menu, MENU_IDX_FUENTE, DMA);
    VDP_loadTileSet(&ts_menu_sera, MENU_IDX_SERA, DMA);
    VDP_drawImageEx(BG_A, &img_menu, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, MENU_IDX_FONDO), 0, 0, FALSE, DMA);
    texto_fuente_menu(MENU_IDX_FUENTE);
}

enum { T_EMPEZAR, T_OPCIONES, T_OPCS };

static void titulo_textos(u16 sel)
{
    VDP_clearPlane(BG_B, TRUE);
    VDP_fillTileMapRectInc(BG_B, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, MENU_IDX_SERA),
                           (40 - MENU_SERA_TW) / 2, 19, MENU_SERA_TW, MENU_SERA_TH);
    texto_centro(BG_B, "MANIKIN", 22, PAL2, TRUE);
    static const Texto op[T_OPCS] = { TX_EMPEZAR, TX_OPCIONES };
    for (u16 i = 0; i < T_OPCS; i++) {
        u16 y = 24 + i * 2, pal = i == sel ? PAL0 : PAL1;
        const char *t = tx(op[i]);
        u16 n = texto_largo(t), x = (40 - n) / 2;
        texto(BG_B, t, x, y, pal, TRUE);
        if (i == sel) texto(BG_B, ">", x - 2, y, pal, TRUE);
    }
}

/* TRUE si empieza la partida; FALSE si la canción se acabó sin START: vuelve la intro */
static bool titulo(bool saltada)
{
    menu_cargar();
    u16 sel = T_EMPEZAR;
    titulo_textos(sel);
    u32 dura = CANCION_INTRO;
    if (saltada) { musica_una_vez(mus_titulo); cancion = vtimer; dura = CANCION_TITULO; }      /* saltó la intro: solo el final */
    PAL_fadeInAll(pal_menu, saltada ? 16 : 60, TRUE);
    u16 prev = 0xFFFF;
    bool empieza = TRUE;
    while (TRUE) {
        if (vtimer - cancion >= dura) { empieza = FALSE; break; }
        u16 p = JOY_readJoypad(JOY_1), n = p & ~prev;
        prev = p;
        if (n & (BUTTON_UP | BUTTON_DOWN)) { sel = (sel + 1) % T_OPCS; titulo_textos(sel); sonar(SON_MENU_MUEVE); }
        if (n & (BUTTON_START | BUTTON_A | BUTTON_B | BUTTON_C)) {
            sonar(SON_MENU_ACEPTA);
            if (sel == T_EMPEZAR) break;
            PAL_interruptFade();
            PAL_setColors(48, pal_menu + 48, 16, DMA);
            menu_fondo_luz(10);               /* más oscuro: las opciones ocupan toda la pantalla */
            opciones_pantalla();
            menu_fondo_luz(16);
            titulo_textos(sel);
            prev = JOY_readJoypad(JOY_1);
        }
        SYS_doVBlankProcess();
    }
    PAL_interruptFade();
    if (empieza) musica_apagar(24);
    PAL_fadeOutAll(empieza ? 16 : 45, FALSE);
    texto_fuente_menu(0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    return empieza;
}

/* --- sprites ----------------------------------------------------------------------------------------------------- */
static void ver(Sprite *s, bool si) { SPR_setVisibility(s, si ? AUTO_FAST : HIDDEN); }

static void ocultar_sprites(void)
{
    humo_ocultar(); jefe_ocultar();
    SPR_setVisibility(spr_j, HIDDEN); SPR_setVisibility(spr_d, HIDDEN);
    for (int i = 0; i < CHISPA_MAX; i++) SPR_setVisibility(spr_c[i], HIDDEN);
    if (spr_tom) {
        SPR_setVisibility(spr_tom, HIDDEN);
        for (int i = 0; i < CABLE_MAX; i++) SPR_setVisibility(spr_cab[i], HIDDEN);
    }
    if (spr_ras) {
        SPR_setVisibility(spr_ras, HIDDEN);
        for (int i = 0; i < BLANCOS; i++) SPR_setVisibility(spr_bl[i], HIDDEN);
        for (int i = 0; i < ELEC_N; i++) SPR_setVisibility(spr_el[i], HIDDEN);
    }
    particulas_ocultar();
    n1_ocultar();
}

static void poner(Sprite *s, s32 x, s32 y) { SPR_setPosition(s, x - cam_x, y - cam_y0()); }

/* objeto de la sala: no se dibuja si su parte de arriba quedaría bajo el HUD */
static void objeto(Sprite *s, bool si, s32 x, s32 y)
{
    if (y - cam_y0() < HUD_FILAS * 8) si = FALSE;
    ver(s, si);
    if (si) poner(s, x, y);
}


/* --- nivel 1: enemigos, objetos, tiros y peligros (core/objetos.h) -------------------------------------------- */
#define ORBES_MAX 3
static Sprite *spr_obj[OBJ_MAX], *spr_tir[TIRO_MAX], *spr_orb[ORBES_MAX];
static const SpriteDefinition *def_obj[OBJ_MAX];

/* Los dibujos de un enemigo se suben de a uno a su lugar de la VRAM. Si hay sitio, cada enemigo tiene el suyo; si no, los
 * iguales lo comparten y hacen lo mismo que el primero que se ve. Solo cambia uno por cuadro, para no llenar la DMA. */
typedef struct { const SpriteDefinition *d; u16 base; u8 anim, img; bool visto; } LugarEn;
static LugarEn lug[OBJ_MAX];
static u8 n_lug, lug_de[OBJ_MAX], lug_espera;       /* lug_espera: el que se quedó sin turno, va primero */
static u16 tir_base[2];                             /* tile del tiro y de la espora; 0 si no hay */

static const SpriteDefinition *def_de(u8 tipo)
{
    switch (tipo) {
    case COSA_RASTREADOR: return &spr_en_rastreador;
    case COSA_TERRESTRE:  return &spr_en_terrestre;
    case COSA_ROEDOR:     return &spr_en_roedor;
    case COSA_MANIQUI:    return &spr_en_maniqui;
    case COSA_VAINA:      return &spr_en_vaina;
    case COSA_SOLDADO:    return &spr_en_soldado;
    case COSA_CHISPA:     return &spr_ob_chispa;
    case COSA_BARRIDA:    return &spr_ob_barrida;
    case COSA_CELDA:      return &spr_ob_celda;
    case COSA_FRAGMENTO:  return &spr_ob_fragmento;
    case COSA_VAPOR:      return &spr_ob_vapor;
    case COSA_CABLE_PELADO: return &spr_ob_chispazo;
    default:              return NULL;          /* pedestal, directorio, terminal y salida son del escenario */
    }
}

/* SPR_update recorre todos los sprites que existen, también los escondidos: los del cable de datos solo se piden en
 * salas con toma, y los blancos, el rastreador y los cables eléctricos, en la sala de prueba */
static Sprite *pedir(const SpriteDefinition *d, bool prio)
{
    Sprite *s = SPR_addSprite(d, 0, 0, TILE_ATTR(PAL3, prio, FALSE, FALSE));
    if (!s) SYS_die("SALA: SIN SPRITES");
    SPR_setVisibility(s, HIDDEN);
    return s;
}

static void soltar(Sprite **s, u16 n) { for (; n; n--, s++) if (*s) { SPR_releaseSprite(*s); *s = NULL; } }

static void prueba_soltar(void)
{
    soltar(spr_cab, CABLE_MAX); soltar(&spr_tom, 1); soltar(&spr_ras, 1); soltar(spr_bl, BLANCOS); soltar(spr_el, ELEC_N);
}

static void prueba_sprites(void)
{
    bool prueba = m.sala_id == SALA_PRUEBA;
    if (m.sala.toma_y >= 0) for (int i = 0; i < CABLE_MAX; i++) spr_cab[i] = pedir(&spr_cable, TRUE);
    if (prueba) {
        spr_ras = pedir(&spr_rastreador, TRUE);
        for (int i = 0; i < BLANCOS; i++) spr_bl[i] = pedir(&spr_blanco, FALSE);
    }
    if (m.sala.toma_y >= 0) spr_tom = pedir(&spr_toma, TRUE);
    if (prueba) for (int i = 0; i < ELEC_N; i++) spr_el[i] = pedir(&spr_electrico, TRUE);
}

static void n1_soltar(void)
{
    for (int i = 0; i < OBJ_MAX; i++) if (spr_obj[i]) { SPR_releaseSprite(spr_obj[i]); spr_obj[i] = NULL; def_obj[i] = NULL; }
    for (int i = 0; i < TIRO_MAX; i++) if (spr_tir[i]) { SPR_releaseSprite(spr_tir[i]); spr_tir[i] = NULL; }
    for (int i = 0; i < ORBES_MAX; i++) if (spr_orb[i]) { SPR_releaseSprite(spr_orb[i]); spr_orb[i] = NULL; }
}

/* dueño de un grupo de sprites iguales de un solo cuadro: reserva la VRAM y sube los tiles en seguida (con la
 * subida automática, SGDK solo los sube cuando el sprite se ve, y los que comparten verían basura) */
static u16 n1_vram;              /* primer tile libre después de la sala (lo pone cargar_graficos) */

static Sprite *dueno_grupo(const SpriteDefinition *d)
{
    const TileSet *ts = d->animations[0]->frames[0]->tileset;
    if (n1_vram + ts->numTile > TILE_USER_MAX_INDEX) return NULL;
    Sprite *s = SPR_addSpriteEx(d, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, n1_vram), SPR_FLAG_AUTO_VISIBILITY);
    if (!s) return NULL;
    VDP_loadTileSet(ts, n1_vram, DMA);
    n1_vram += ts->numTile;
    SPR_setVisibility(s, HIDDEN);
    return s;
}

/* sprite de varios cuadros con su lugar fijo en la VRAM de la sala; SGDK sube cada cuadro al cambiar */
static Sprite *propio(const SpriteDefinition *d)
{
    if (n1_vram + d->maxNumTile > TILE_USER_MAX_INDEX) return NULL;
    Sprite *s = SPR_addSpriteEx(d, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, n1_vram),
                                SPR_FLAG_AUTO_VISIBILITY | SPR_FLAG_AUTO_TILE_UPLOAD);
    if (!s) return NULL;
    n1_vram += d->maxNumTile;
    SPR_setVisibility(s, HIDDEN);
    return s;
}

/* sprite que comparte la VRAM de otro igual */
static Sprite *compartido(const SpriteDefinition *d, Sprite *dueno)
{
    Sprite *s = SPR_addSpriteEx(d, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, dueno->attribut & TILE_INDEX_MASK),
                                SPR_FLAG_AUTO_VISIBILITY);
    if (s) SPR_setVisibility(s, HIDDEN);
    return s;
}

/* un lugar más en la VRAM para los dibujos de un enemigo; empieza con el primero de su hoja */
static bool lugar_nuevo(const SpriteDefinition *d)
{
    if (n1_vram + d->maxNumTile > TILE_USER_MAX_INDEX) return FALSE;
    lug[n_lug++] = (LugarEn){ d, n1_vram, 0, 0, FALSE };
    VDP_loadTileSet(d->animations[0]->frames[0]->tileset, n1_vram, DMA);
    n1_vram += d->maxNumTile;
    return TRUE;
}

static Sprite *en_lugar(u8 k)
{
    Sprite *s = SPR_addSpriteEx(lug[k].d, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, lug[k].base), SPR_FLAG_AUTO_VISIBILITY);
    if (s) SPR_setVisibility(s, HIDDEN);
    return s;
}

static u16 tiles_tiro(const SpriteDefinition *d)
{
    const TileSet *ts = d->animations[0]->frames[0]->tileset;
    if (n1_vram + ts->numTile > TILE_USER_MAX_INDEX) return 0;
    VDP_loadTileSet(ts, n1_vram, DMA);
    n1_vram += ts->numTile;
    return n1_vram - ts->numTile;
}

/* cuadro de una caminata de n dibujos: lo marca la distancia (1/256 px por dibujo = 1 << paso), así los pies no patinan */
static u8 pisada(const Obj *o, u8 paso, u8 n)
{
    u8 k = (u16)(o->x >> paso) % n;
    return o->dir > 0 ? k : n - 1 - k;
}

#define POSE(a, k) (((a) << 8) | (k))
/* qué dibujo le toca a un enemigo: animación << 8 | cuadro. De paso, su ancla */
static u16 pose_de(const Obj *o, u8 *ancla)
{
    u16 t = m.t, q = o->t;
    bool mue = o->estado == OE_MUERE, gol = o->golpe;
    u8 mk = q > 7;
    switch (o->tipo) {
    case COSA_RASTREADOR:
        *ancla = RASTREADOR_ANCLA_Y;
        if (mue) return POSE(RASTREADOR_MUERE, mk);
        if (gol) return POSE(RASTREADOR_GOLPE, 0);
        if (o->estado == OE_VA) return POSE(RASTREADOR_ATACA, (t >> 2) & 3);
        return POSE(RASTREADOR_VUELA, (u16)((t >> 2) + (o->x0 >> 3)) % 6);          /* no baten todos a la vez */
    case COSA_TERRESTRE:
        *ancla = TERRESTRE_ANCLA_Y;
        if (mue) return POSE(TERRESTRE_MUERE, mk);
        if (gol) return POSE(TERRESTRE_GOLPE, 0);
        if (o->estado == OE_MIRA) return POSE(TERRESTRE_ALERTA, (q >> 2) & 1);
        return POSE(TERRESTRE_CAMINA, pisada(o, 9, 8));
    case COSA_ROEDOR:
        *ancla = ROEDOR_ANCLA_Y;
        if (mue) return POSE(ROEDOR_MUERE, mk);
        if (gol) return POSE(ROEDOR_GOLPE, 0);
        if (o->estado == OE_PARA) return POSE(ROEDOR_MUERDE, (u16)(q >> 2) % 3);
        if (o->estado == OE_DISPARA) return POSE(ROEDOR_PICA, q >= 6 && q < 18);
        return POSE(ROEDOR_CORRE, pisada(o, 10, 6));
    case COSA_MANIQUI:
        *ancla = MANIQUI_ANCLA_Y;
        if (mue) return POSE(MANIQUI_MUERE, mk);
        if (gol && o->estado != OE_DISPARA) return POSE(MANIQUI_GOLPE, 0);
        switch (o->estado) {
        case OE_DUERME: return POSE(MANIQUI_QUIETO, 0);
        case OE_MIRA: case OE_PARA: return POSE(MANIQUI_QUIETO, q > 20);
        case OE_TROPIEZA: return POSE(MANIQUI_TROPIEZA, q > 12);
        case OE_DISPARA: return POSE(MANIQUI_DISPARA, q >= MANIQUI_TIRA && q < MANIQUI_TIRA + 10);
        case OE_VA: return POSE(MANIQUI_CAMINA_APUNTA, pisada(o, 10, 12));
        default: return POSE(MANIQUI_CAMINA, pisada(o, 10, 12));
        }
    case COSA_VAINA:
        *ancla = VAINA_ANCLA_Y;
        if (mue) return POSE(VAINA_MUERE, mk);
        if (gol) return POSE(VAINA_GOLPE, 0);
        if (q < 16) return POSE(VAINA_ESCUPE, q > 7);
        if (q >= VAINA_CARGA_T && q < VAINA_TIRA) return POSE(VAINA_CARGA, q >= VAINA_CARGA_T + 8);
        return POSE(VAINA_RESPIRA, (t >> 4) & 3);
    default:
        *ancla = SOLDADO_ANCLA_Y;
        if (mue) return POSE(SOLDADO_MUERE, mk);
        if (gol) return POSE(SOLDADO_GOLPE, 0);
        if (o->estado == OE_DISPARA) {                                      /* tira en 20, 30 y 40 */
            if (q < 20 || q >= 50) return POSE(SOLDADO_APUNTA, 0);
            return POSE(SOLDADO_DISPARA, (u16)(q - 20) % 10 > 4);
        }
        return POSE(SOLDADO_MARCHA, (u16)(((o->dir > 0 ? a_px(o->x) : 4096 - a_px(o->x)) * 77) >> 8) & 7);     /* 3,3 px por dibujo */
    }
}

/* pone el dibujo que toca en el lugar del enemigo; si no hay turno en este cuadro, se queda el que estaba */
static bool lug_subido;
static void vestir(u8 i, u16 pose)
{
    u8 k = lug_de[i];
    LugarEn *l = &lug[k];
    if (!l->visto) {                                                        /* el primero que se ve manda */
        l->visto = TRUE;
        if (POSE(l->anim, l->img) != pose) {
            if (lug_subido || (lug_espera != 0xFF && lug_espera != k)) { if (lug_espera == 0xFF) lug_espera = k; }
            else {
                l->anim = pose >> 8; l->img = pose & 255;
                VDP_loadTileSet(l->d->animations[l->anim]->frames[l->img]->tileset, l->base, DMA_QUEUE);
                lug_subido = TRUE; lug_espera = 0xFF;
            }
        } else if (lug_espera == k) lug_espera = 0xFF;
    }
    SPR_setAnimAndFrame(spr_obj[i], l->anim, l->img);
}

/* en una sala a oscuras, un enemigo sin prioridad se ve en sombra (humo.h). Va normal cuando toca un claro, porque los tiles
 * con luz lo taparían, y en el fogonazo de sus disparos */
static bool a_la_luz(const SalaLarga *g, const Obj *o, s16 x, s16 medio)
{
    if (o->golpe || (o->tipo == COSA_SOLDADO && o->estado == OE_DISPARA && o->t >= 20 && o->t < 46)) return TRUE;
    for (u16 i = 0; i < g->n_claros; i++) if (x + medio > g->claros[i][0] && x - medio < g->claros[i][1]) return TRUE;
    return FALSE;
}

static bool n1_hay;             /* la sala tiene cosas que dibujar */

/* al entrar a una sala del nivel 1: un sprite por cosa que se ve; los enemigos iguales comparten los tiles */
static void n1_sprites(void)
{
    n1_soltar();
    if (en_arena()) { n1_hay = FALSE; return; }
    bool con = sala_es_n1(m.sala_id) || (sala_es_larga(m.sala_id) && sala_es_juego(m.sala_id) && m.sala_id != SALA_INICIO);      /* en la bodega larga no hay nada que dibujar */
    n1_hay = con;
    PAL_setPalette(PAL3, con ? pal_n1_obj : pal_objetos, DMA);
    if (!con) return;
    bool espora = FALSE, bala = FALSE;
    n_lug = 0; lug_espera = 0xFF;
    for (u8 i = 0; i < m.n_obj; i++) {
        u8 tipo = m.obj[i].tipo;
        const SpriteDefinition *d = def_de(tipo);
        if (tipo == COSA_VAINA) espora = TRUE;
        if (tipo == COSA_SOLDADO || tipo == COSA_MANIQUI) bala = TRUE;
        if (!d) continue;
        if (tipo > COSA_SOLDADO) spr_obj[i] = propio(d);
        else {                                                              /* primero, un lugar por clase */
            u8 k = 0;
            while (k < n_lug && lug[k].d != d) k++;
            if (k == n_lug && !lugar_nuevo(d)) continue;
            spr_obj[i] = en_lugar(k); lug_de[i] = k;
        }
        def_obj[i] = spr_obj[i] ? d : NULL;
    }
    tir_base[0] = bala ? tiles_tiro(&spr_ob_tiro) : 0;
    tir_base[1] = espora ? tiles_tiro(&spr_ob_espora) : 0;
    if (tir_base[0] || tir_base[1]) for (int i = 0; i < TIRO_MAX; i++) {
        spr_tir[i] = SPR_addSpriteEx(&spr_ob_tiro, 0, 0, TILE_ATTR_FULL(PAL3, TRUE, FALSE, FALSE, tir_base[tir_base[0] ? 0 : 1]), 0);
        if (spr_tir[i]) SPR_setVisibility(spr_tir[i], HIDDEN);
    }
    spr_orb[0] = dueno_grupo(&spr_ob_orbe);
    if (spr_orb[0]) { for (int i = 1; i < ORBES_MAX; i++) spr_orb[i] = compartido(&spr_ob_orbe, spr_orb[0]); }
    /* con lo que sobra, un lugar propio para cada enemigo repetido */
    for (u8 i = 1; i < m.n_obj; i++) {
        if (!spr_obj[i] || m.obj[i].tipo > COSA_SOLDADO) continue;
        u8 k = 0;
        while (k < i && !(spr_obj[k] && m.obj[k].tipo <= COSA_SOLDADO && lug_de[k] == lug_de[i])) k++;
        if (k == i || !lugar_nuevo(def_obj[i])) continue;
        lug_de[i] = n_lug - 1;
        SPR_setVRAMTileIndex(spr_obj[i], lug[lug_de[i]].base);
    }
}

static void n1_ocultar(void)
{
    for (int i = 0; i < OBJ_MAX; i++) if (spr_obj[i]) SPR_setVisibility(spr_obj[i], HIDDEN);
    for (int i = 0; i < TIRO_MAX; i++) if (spr_tir[i]) SPR_setVisibility(spr_tir[i], HIDDEN);
    for (int i = 0; i < ORBES_MAX; i++) if (spr_orb[i]) SPR_setVisibility(spr_orb[i], HIDDEN);
}

static void n1_dibujar(void)
{
    u8 orbes = 0;
    const SalaLarga *g = larga();
    if (g && !g->n_claros) g = NULL;
    lug_subido = FALSE;
    if (lug_espera != 0xFF && !lug[lug_espera].visto) lug_espera = 0xFF;    /* el que esperaba ya no se ve */
    for (u8 k = 0; k < n_lug; k++) lug[k].visto = FALSE;
    for (u8 i = 0; i < OBJ_MAX; i++) {
        const Obj *o = &m.obj[i];
        bool activo = i < m.n_obj && o->activo;
        if (activo && o->tipo == OBJ_ORBE) {
            if (orbes < ORBES_MAX && spr_orb[orbes]) {
                Sprite *s = spr_orb[orbes++];
                objeto(s, !(o->t > 300 && (o->t & 4)), a_px(o->x) - 4, a_px(o->y) - 4);
            }
            continue;
        }
        Sprite *s = spr_obj[i];
        if (!s) continue;
        if (!activo || def_obj[i] != def_de(o->tipo)) { SPR_setVisibility(s, HIDDEN); continue; }
        s16 w = def_obj[i]->w, h = def_obj[i]->h;
        s32 x = a_px(o->x), y = a_px(o->y);
        bool si = TRUE;
        if (o->tipo <= COSA_SOLDADO) {
            s16 px = x - cam_x;
            if (px < -64 || px > PANTALLA_W + 64 || y - cam_y < -16 || y - cam_y > PANTALLA_H + 96) { SPR_setVisibility(s, HIDDEN); continue; }
            u8 ancla;
            vestir(i, pose_de(o, &ancla));
            y -= ancla;
            SPR_setHFlip(s, o->dir < 0);
            if (g) SPR_setPriority(s, a_la_luz(g, o, x, w / 2));
            if (o->estado == OE_MUERE ? (o->t > 9 && (m.t & 2)) : (o->golpe & 2)) si = FALSE;      /* parpadea */
        } else switch (o->tipo) {
        case COSA_VAPOR: si = o->estado; y -= h; SPR_setFrame(s, (m.t >> 2) & 1); break;
        case COSA_CABLE_PELADO:                                             /* chispazos sueltos a lo largo del cable */
            x = o->x0 + ((m.t * 37) % (o->x1 - o->x0 > 0 ? o->x1 - o->x0 : 1)); y -= h;
            si = (m.t & 15) < 5; SPR_setFrame(s, (m.t >> 4) & 1); break;
        case COSA_FRAGMENTO: case COSA_CHISPA:
            y -= h + 4 + ((m.t >> 4) & 1); SPR_setFrame(s, (m.t >> 3) & 1); break;
        case COSA_CELDA: case COSA_BARRIDA: y -= h + 2 + ((m.t >> 4) & 1); break;
        default: y -= h; break;
        }
        /* solo se oculta si queda entero bajo el HUD */
        if (si && y + h - cam_y0() < HUD_FILAS * 8 + 8) si = FALSE;
        ver(s, si);
        if (si) poner(s, x - w / 2, y);
    }
    for (int i = 0; i < TIRO_MAX; i++) {
        if (!spr_tir[i]) continue;
        const Tiro *t = &m.tiro[i];
        objeto(spr_tir[i], t->vida, a_px(t->x) - 4, a_px(t->y) - 4);
        if (t->vida) {
            SPR_setHFlip(spr_tir[i], t->vx < 0);
            if (tir_base[t->espora]) SPR_setVRAMTileIndex(spr_tir[i], tir_base[t->espora]);
        }
    }
    for (int i = orbes; i < ORBES_MAX; i++) if (spr_orb[i]) SPR_setVisibility(spr_orb[i], HIDDEN);
}

/* lo que solo hay en la sala de prueba */
static void prueba_dibujar(void)
{
    for (int i = 0; i < BLANCOS; i++) {
        const Blanco *b = &m.blanco[i];
        objeto(spr_bl[i], (b->vida || b->reaparece > 90), b->x - 8, b->y - 8);
        SPR_setFrame(spr_bl[i], !b->vida ? 2 : b->golpe ? 1 : 0);
    }
    const Rastreador *r = &m.ras;
    objeto(spr_ras, r->activo && (r->vida || r->reaparece > 220) && !(r->golpe & 2), a_px(r->x) - 8,
           r->y + ((m.t >> 3) & 1) - 8);
    SPR_setFrame(spr_ras, (m.t >> 1) & 1);
    SPR_setHFlip(spr_ras, r->dir < 0);
    for (int i = 0; i < ELEC_N; i++) {
        objeto(spr_el[i], TRUE, ELECTRICO_X0 + i * 16, PISO_Y - 8);
        SPR_setFrame(spr_el[i], ((m.t >> 2) + i) & 1);
    }
}

static void dibujar(void)
{
    const Jugador *j = &m.j;
    /* SERA parpadea mientras es invulnerable (no el cuerpo solo, que no se mueve) */
    bool parpadeo = j->invuln && (j->invuln & 4) && j->estado != E_APAGADO;
    ver(spr_j, !parpadeo);
    poner(spr_j, a_px(j->x) - SERA_OX, a_px(j->y) - SERA_OY);
    if (intro) SPR_setAnimAndFrame(spr_j, ANIM_APAGADO, intro > INTRO_DESPIERTA ? 1 : 0);
    else SPR_setAnimAndFrame(spr_j, j->anim, j->cuadro);
    SPR_setHFlip(spr_j, j->mira_izq);

    /* cabeza dron: vuela (dos cuadros del propulsor), gira (2..5), quieta al volver (5), enganchada (6) */
    const Dron *d = &j->dron;
    ver(spr_d, d->activo && !(d->al_limite && (m.t & 4)));
    if (d->activo) {
        u16 c = d->conectado ? 6 : d->vuelta ? 2 + ((DRON_VUELTA - d->vuelta) * 4 / DRON_VUELTA) % 4
              : d->volviendo ? 5 : (m.t >> 2) & 1;
        poner(spr_d, a_px(d->x) - 8, a_px(d->y) - 8);
        SPR_setFrame(spr_d, c);
        SPR_setHFlip(spr_d, d->mira_izq);
    }

    /* cable de datos: de la toma al cuello (enganchada) o a las manos (subiendo) */
    u16 nc = 0;
    if (spr_tom && ((d->activo && d->conectado) || j->estado == E_ASCENSO)) {
        s32 x0 = m.sala.toma_x, y0 = m.sala.toma_y + 12;
        s32 x1 = a_px(j->x), y1 = a_px(j->y) - (j->estado == E_ASCENSO ? J_COLGADO - 2 : J_CUELLO);
        s32 dx = x1 - x0; if (dx < 0) dx = -dx;
        if (dx > J_CABLE_DX) { x1 = x0; y1 = y0 + 24; }       /* el cuerpo está lejos: solo un rayo corto */
        s32 largo = y1 - y0;
        nc = largo > 0 ? (largo + 7) / 8 : 0;
        if (nc > CABLE_MAX) nc = CABLE_MAX;
        for (u16 i = 0; i < nc; i++) {
            if (y0 + i * 8 - cam_y0() < HUD_FILAS * 8) { ver(spr_cab[i], FALSE); continue; }
            poner(spr_cab[i], x0 + (x1 - x0) * i / (nc ? nc : 1) - 4, y0 + i * 8);
            SPR_setFrame(spr_cab[i], ((m.t >> 2) + i) & 1);
            ver(spr_cab[i], TRUE);
        }
    }
    if (spr_tom) {
        for (u16 i = nc; i < CABLE_MAX; i++) ver(spr_cab[i], FALSE);
        objeto(spr_tom, TRUE, m.sala.toma_x - 8, m.sala.toma_y);
        SPR_setFrame(spr_tom, d->activo && d->conectado ? 1 : (m.t >> 5) & 1);
    }

    for (int i = 0; i < CHISPA_MAX; i++) {
        const Chispa *c = &j->chispa[i];
        ver(spr_c[i], c->vida);
        if (!c->vida) continue;
        poner(spr_c[i], a_px(c->x) - 4, a_px(c->y) - 4);
        SPR_setAnim(spr_c[i], !c->vy ? 0 : c->vx ? 1 : 2);             /* horizontal, diagonal o vertical: hacia donde va */
        SPR_setHFlip(spr_c[i], c->vx < 0); SPR_setVFlip(spr_c[i], c->vy > 0);
    }
    if (spr_ras) prueba_dibujar();

    if (n1_hay) n1_dibujar();
    if (en_arena()) jefe_dibujar(&m);

    /* paleta de SERA: B (dañado) con poca energía, o la que se eligió en el menú */
    u8 pal = paleta_modo ? paleta_modo - 1 : (intro || j->energia <= ENERGIA_MAX / 3 || j->estado == E_APAGADO);
    if (pal != paleta_actual) { paleta_actual = pal; PAL_setPalette(PAL2, pal ? pal_sera_danada : pal_sera, DMA_QUEUE); }
}

/* --- medidas del cuadro (inc/largo.h): en todas las salas, para comparar las largas con las de siempre ------------ */
static u32 med_vt;
static u16 linea_v(void);

static void medir_sala(u16 kit, u16 fondo, u16 lugar_hito)
{
    u16 carga = medida.carga, subidas = medida.hito_subidas;
    s16 h = medida.hito_estado;
    memset(&medida, 0, sizeof(medida));
    medida.carga = carga;
    if (lugar_hito) { medida.hito_estado = h; medida.hito_subidas = subidas ? 1 : 0; } else medida.hito_estado = -1;
    medida.vram_kit = kit; medida.vram_fondo = fondo; medida.vram_hito = lugar_hito;
    medida.vram_fin = n1_vram; medida.vram_tope = TILE_USER_MAX_INDEX;
    medida.ram_libre = MEM_getFree();
    med_vt = 0;
}

/* líneas desde que empezó el borrado vertical (la 224). El contador V repite 229 a 234: el error es de 6 como mucho */
static u16 linea_v(void)
{
    u16 v = GET_VCOUNTER;
    return v < 224 ? v + 38 : v <= 234 ? v - 224 : v - 218;
}

/* Perfil: make EXTRA_FLAGS=-DPERFIL (después de make clean) y python3 tests/perfil.py. Dice en qué línea terminó cada
 * etapa: la suma de todos los cuadros, y la fila del peor. Sin PERFIL no queda nada en la ROM. */
#ifdef PERFIL
#define ETAPAS 10
typedef struct { u16 n, peor; u16 fila[ETAPAS], fila_peor[ETAPAS]; u32 suma[ETAPAS]; } Perfil;
Perfil perfil;
#define MARCA(i) (perfil.fila[i] = linea_v() + (vtimer != med_vt ? 262 : 0))
static void perfil_cuadro(void)
{
    if (!med_vt) return;
    if (!medida.cuadros) memset(&perfil.n, 0, sizeof(perfil));
    else for (u16 i = 0; i < ETAPAS; i++) perfil.suma[i] += perfil.fila[i];
    if (medida.cuadros) perfil.n++;
    if (medida.cuadros && perfil.fila[ETAPAS - 1] > perfil.peor) { perfil.peor = perfil.fila[ETAPAS - 1]; memcpy(perfil.fila_peor, perfil.fila, sizeof(perfil.fila)); }
}
#else
#define MARCA(i)
#define perfil_cuadro()
#endif

/* fin del cuadro: lo que hay en la cola de DMA y el tiempo que se usó; espera el borrado vertical */
static void cerrar_cuadro(void)
{
    MARCA(9); perfil_cuadro();
    u32 vt = vtimer;
    u16 dma = DMA_getQueueTransferSize(), tr = linea_v();
    if (med_vt) {
        if (vt > med_vt) tr += (u16)(vt - med_vt) * 262;    /* el trabajo pasó de un cuadro */
        medida.trabajo_suma += tr;
        if (tr > medida.trabajo_max) medida.trabajo_max = tr;
        medida.dma_suma += dma;
        if (dma > medida.dma_max) medida.dma_max = dma;
        medida.cuadros++;
    }
    SYS_doVBlankProcess();
    u16 fin = linea_v() + 224;
    vt = vtimer;
    if (med_vt) {
        if (fin > medida.fin_dma_max) medida.fin_dma_max = fin;
        medida.perdidos += (u16)(vt - med_vt) - 1;
    }
    med_vt = vt;
}

/* VRAM: HUD (fijo, al principio), luego los tiles de la sala (plano A) y los del fondo (plano B) */
static void cargar_graficos(void)
{
    const SalaGfx *g = &sala_gfx[m.sala_id];
    const SalaLarga *l = larga();
    u16 idx = idx_hud + ts_hud.numTile + ts_acentos.numTile;
    if (mapa) { MAP_release(mapa); mapa = NULL; }
    jefe_soltar();
    if (en_arena()) {
        n1_vram = idx;
        n1_sprites(); prueba_soltar(); humo_sala(NULL, 0);
        fondo_agua(-1, NULL, NULL, NULL, NULL);
        n1_vram = jefe_cargar(&m.jefe, idx);
        medir_sala(478, 367, 0);
        return;
    }
    bool prendida = VDP_getEnable();
    if (l) {
        VDP_setEnable(FALSE);               /* con la pantalla apagada la DMA rinde mucho más */
        idx += largo_cargar_kit(idx);
    } else {
        if (!VDP_loadTileSet(g->ts, idx, DMA)) SYS_die("SALA: SIN RAM PARA SUS TILES");
        mapa = MAP_create(g->map, BG_A, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, idx));
        idx += g->ts->numTile;
    }
    const Fondo *f = l ? l->fondo : g->fondo ? g->fondo : g->real ? fondo_real(g->real) : fondo_zona(g->zona);
    memcpy(pal0, (l || g->real || g->fondo) ? f->pal_a : g->pal, sizeof(pal0));
    PAL_setColors(0, pal0, 16, DMA);
    VDP_clearPlane(BG_B, TRUE);
    u16 nb;
    if (f) { nb = fondo_cargar(f, idx); if (l) fondo_vertical(l->fondo_v); }
    else {
        nb = img_ciudad.tileset->numTile;
        PAL_setPalette(PAL1, pal_ciudad, DMA);
        VDP_drawImageEx(BG_B, &img_ciudad, TILE_ATTR_FULL(PAL1, FALSE, FALSE, FALSE, idx), 0, 0, FALSE, TRUE);
        fondo_simple(64);
    }
    if (idx + nb > TILE_USER_MAX_INDEX) {
        char t[40];
        sprintf(t, "VRAM SALA %u: %u > %u", m.sala_id, idx + nb, TILE_USER_MAX_INDEX);
        SYS_die(t);
    }
    n1_vram = idx + nb;
    n1_soltar(); prueba_soltar();
    n1_vram += humo_sala(l ? l->humo : NULL, n1_vram);
    if (n1_vram > TILE_USER_MAX_INDEX) SYS_die("HUMO: SIN VRAM");
    s16 agua = -1;
    for (u16 i = 0; i < m.sala.n_liq; i++) if (m.sala.liq[i].tipo == LIQ_AGUA) agua = m.sala.liq[i].y;
    const u16 *pa = g->fondo ? NULL : g->real ? f->agua_a : g->pal_agua, *fa = g->real ? f->agua_b : g->fondo_agua;
    fondo_agua(pa ? agua : -1, pa, fa, pal0, f ? f->pal_b : pal_ciudad);
    if (l) {
        VDP_setVerticalScroll(BG_A, cam_y0());
        largo_dibujar_todo(cam_x, cam_y0());
        if (prendida) VDP_setEnable(TRUE);
    } else MAP_scrollToEx(mapa, cam_x, cam_y0(), TRUE);
    n1_sprites(); prueba_sprites();
    medir_sala(l ? l->n_kit : g->ts->numTile, nb, l ? largo_lugar_hito() : 0);
}

static void camara_a_sera(void);

static void entrar_sala(u8 sala)
{
    musica_sala(sala);
    /* las salas de prueba y las vitrinas son para probar: ahí SERA tiene las mejoras de prueba */
    if (!sala_es_juego(sala)) { Ajustes d; ajustes_defecto(&d); aj.mejoras = d.mejoras; }
    mundo_init(&m, sala);
    sonidos_sala(&m);
    abrir_sala();
    m.con_rastreador = sala == SALA_PRUEBA;
    cam_x = a_px(m.j.x) - PANTALLA_W / 2;
    cam_y = m.sala.h * 8 - PANTALLA_H;
    if (cam_x < 0) cam_x = 0;
    if (cam_x > m.sala.w * 8 - PANTALLA_W) cam_x = m.sala.w * 8 - PANTALLA_W;
    intro = (sala == SALA_RECARGA || sala == SALA_N1_BODEGA || sala == SALA_INICIO) ? INTRO_T : 0;
    if (larga() && !intro) camara_a_sera();     /* en una sala alta, bajar hasta SERA costaría cuadros */
    particulas_sala(sala);
}

/* cámara sobre SERA, sin pasarse de la sala (al llegar por una puerta) */
static void camara_a_sera(void)
{
    cam_x = a_px(m.j.x) - PANTALLA_W / 2;
    cam_y = a_px(m.j.y) - 24 - PANTALLA_H / 2;
    s32 mx = m.sala.w * 8 - PANTALLA_W, my = m.sala.h * 8 - PANTALLA_H;
    if (cam_x > mx) cam_x = mx;
    if (cam_x < 0) cam_x = 0;
    if (cam_y > my) cam_y = my;
    if (cam_y < -HUD_FILAS * 8) cam_y = -HUD_FILAS * 8;
}

/* SERA cruzó una puerta: fundido a negro, se carga la sala de al lado y vuelve la imagen */
static void pasar_sala(void)        /* o SERA cayó ante el jefe y la pelea vuelve a empezar */
{
    u16 pal[64];
    PAL_getColors(0, pal, 64);
    PAL_fadeOutAll(6, FALSE);
    VDP_setEnable(FALSE);
    u32 t0 = vtimer;
    if (m.repetir) mundo_repetir(&m); else mundo_pasar(&m);
    musica_sala(m.sala_id);
    sonidos_sala(&m);
    abrir_sala();
    m.con_rastreador = 0;
    intro = 0;
    camara_a_sera();
    cargar_graficos();
    particulas_sala(m.sala_id);
    ocultar_sprites();
    SPR_update();
    SYS_doVBlankProcess();
    PAL_getColors(0, pal, 32); PAL_getColors(48, pal + 48, 16);     /* las de la sala nueva; la de SERA sigue igual */
    PAL_setColors(0, palette_black, 64, CPU);
    VDP_setEnable(TRUE);
    medida.carga = vtimer - t0;
    med_vt = 0;
    PAL_fadeIn(0, 63, pal, 6, FALSE);
}

/* ciclos de color de la sala (PAL0): pulso del cable de la estación, el magma */
static void ciclos_sala(void)
{
    if (m.sala_id == SALA_LIQUIDOS) {
        u16 f = (m.t >> 3) % 3;
        for (u16 i = 0; i < 3; i++) pal0[13 + i] = liquidos_magma[f][i];
    } else return;
    PAL_setColors(0, pal0, 16, DMA_QUEUE);
}

/* START: menú de pausa. Usa la VRAM de la sala; al volver se cargan otra vez la sala, el fondo y el HUD. Abajo +
 * START dentro de la pausa abre el menú de prueba (ROM de prueba). */
static void abrir_pausa(void)
{
    fondo_parar();
    ocultar_sprites();
    SPR_update();
    humo_sala(NULL, 0);                   /* la pausa se ve con sus colores de siempre */
    u8 r = pausa(&m, idx_hud + ts_hud.numTile + ts_acentos.numTile);
    PAL_setPalette(PAL3, pal_objetos, DMA);
    paleta_actual = 0xFF;                 /* SERA vuelve a su paleta (normal o dañada) en el próximo cuadro */
    if (r == PAUSA_PRUEBA) { menu(); return; }
    VDP_setWindowVPos(FALSE, HUD_FILAS);
    cargar_graficos();
    hud_marco();
}

int main(bool hardReset)
{
    (void)hardReset;
    JOY_init();
    VDP_setScreenWidth320();
    /* VRAM de sprites: SERA 72 + chispas 4 + dron 4 + cable 26 + blancos 16 + rastreador 4 + toma 2 + piso eléctrico 16
       = 144 tiles; 240 deja sitio para lluvia y brasas y da a las salas realistas los tiles que necesitan. Los enemigos del nivel 1 van
       en la VRAM de la sala, después de sus tiles (n1_vram), que en el nivel 1 sobra */
    SPR_initEx(240);

    config_cargar();
    VDP_loadFont(&ts_fuente, DMA);         /* letras con fondo opaco (colores 1 y 5) para título, menús y HUD */
    while (!titulo(intro_cine())) ;        /* si nadie da START, la intro vuelve a empezar con su canción */
    prologo_cine();
    PAL_setPalette(PAL0, pal_sala, DMA);
    PAL_setPalette(PAL1, pal_ciudad, DMA);
    PAL_setPalette(PAL2, pal_sera, DMA);
    PAL_setPalette(PAL3, pal_objetos, DMA);

    VDP_setScrollingMode(HSCROLL_LINE, VSCROLL_PLANE);
    idx_hud = TILE_USER_INDEX;
    VDP_loadTileSet(&ts_hud, idx_hud, DMA);
    VDP_loadTileSet(&ts_acentos, idx_hud + ts_hud.numTile, DMA);
    texto_acentos(idx_hud + ts_hud.numTile);

    ajustes_defecto(&aj);
    partida_nueva(&partida);
    aj.mejoras = partida.mejoras;     /* partida nueva: SERA empieza sin mejoras; el menú de prueba las prende */
    /* orden = prioridad entre sprites: el primero se dibuja encima. Van antes de cargar la sala: el humo se pone detrás */
    for (int i = 0; i < CHISPA_MAX; i++) spr_c[i] = SPR_addSprite(&spr_chispa, 0, 0, TILE_ATTR(PAL2, TRUE, FALSE, FALSE));
    spr_d = SPR_addSprite(&spr_dron, 0, 0, TILE_ATTR(PAL2, TRUE, FALSE, FALSE));
    spr_j = SPR_addSprite(&spr_sera, 0, 0, TILE_ATTR(PAL2, TRUE, FALSE, FALSE));

    entrar_sala(SALA_INICIO);        /* el juego empieza donde la IA entra al cuerpo: el pedestal de la bodega */
    cargar_graficos();

    VDP_setWindowVPos(FALSE, HUD_FILAS);
    hud_marco();

    ocultar_sprites();

    u16 prev = 0xFFFF;     /* el START del título no abre el menú */
    while (TRUE) {
        MARCA(0);
        u16 p = JOY_readJoypad(JOY_1);
        if ((p & ~prev) & BUTTON_START) { sonar(SON_PAUSA); abrir_pausa(); prev = 0xFFFF; continue; }
        prev = p;
        if (intro) { intro--; m.t++; }  /* la IA entra al cuerpo: SERA no se mueve todavía */
        else mundo_paso(&m, leer_botones(p));
        if (m.pasar || m.repetir) { if (m.pasar) sonar(SON_PUERTA); pasar_sala(); continue; }
        if (m.fin && !m.aviso_t) fin_nivel();
        MARCA(1);
        camara();
        sonidos_paso(&m, cam_x, cam_y0());

        if (en_arena()) musica_jefe(m.jefe.estado);                               /* todo su scroll lo pone jefe_dibujar */
        else if (mapa) MAP_scrollTo(mapa, cam_x, cam_y0());
        else { largo_scroll(cam_x, cam_y0()); VDP_setVerticalScrollVSync(BG_A, cam_y0()); }
        MARCA(2);
        if (!en_arena()) fondo_paso(cam_x, cam_y0(), m.sala.h * 8, m.t);
        MARCA(3);
        ciclos_sala();
        particulas_paso(cam_x, cam_y0(), m.t, intro != 0);
        MARCA(4);
        humo_paso(cam_x, cam_y0());
        MARCA(5);

        dibujar();
        MARCA(6);
        /* salas largas: escribir la línea del HUD cuesta unas 40 líneas y puede coincidir con un cuadro nuevo de SERA; si
           ya es tarde, espera a un cuadro más libre (8 como mucho) */
        static u8 hud_espera = 0;
        bool ahora = !larga() || linea_v() < 160 || ++hud_espera > 8;
        if (ahora) hud_espera = 0;
        SYS_disableInts();              /* el HUD escribe en la VRAM por la CPU: que no lo corte la línea del agua */
        if (ahora) hud();
        SYS_enableInts();
        MARCA(7);
        SPR_update();
        MARCA(8);
        if (larga()) largo_hitos(cam_x, cam_y0());      /* con la DMA que sobró */
        cerrar_cuadro();
    }
    return 0;
}
