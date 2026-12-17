/* Opciones: idioma (español o inglés) y botones de correr/disparar, saltar y elegir habilidad. */
#include "opciones.h"
#include "textos.h"
#include "core/jugador.h"

Config cfg;

static const u16 FISICO[FISICOS] = { BUTTON_A, BUTTON_B, BUTTON_C, BUTTON_X, BUTTON_Y, BUTTON_Z };
static const char *const FISICO_NOMBRE[FISICOS] = { "A", "B", "C", "X", "Y", "Z" };

void config_defecto(void)
{
    cfg.boton[ACC_DISPARO] = FIS_A;
    cfg.boton[ACC_SALTO] = FIS_B;
    cfg.boton[ACC_HABILIDAD] = FIS_C;
}

/* Mientras la ROM no pase de 2 MB, la SRAM está siempre en $200000 y no hace falta el registro $A130F1
 * (Genesis Plus GX se cuelga si se escribe ahí con el encabezado "SEGA SSF"). Cuando la ROM pase de 2 MB la SRAM
 * comparte la ventana con la ROM: entonces hay que activar el registro y correr este código desde la RAM.
 * Ver docs/NOTAS.md. */
#define ROM_GRANDE 0
static void sram_on(bool escribir) { if (ROM_GRANDE) { if (escribir) SRAM_enable(); else SRAM_enableRO(); } }
static void sram_off(void) { if (ROM_GRANDE) SRAM_disable(); }

/* SRAM: "SERA", versión, idioma, 3 botones, suma */
#define SRAM_OPC   0
#define SRAM_VER   2          /* 2: controles nuevos (A, B, C); lo guardado antes vuelve a fábrica */
#define SRAM_LARGO 10

static u8 suma(const u8 *b, u16 n) { u8 s = 0x5A; for (u16 i = 0; i < n; i++) s = (u8)((s << 1 | s >> 7) ^ b[i]); return s; }

static void serializar(u8 *b)
{
    b[0] = 'S'; b[1] = 'E'; b[2] = 'R'; b[3] = 'A'; b[4] = SRAM_VER; b[5] = cfg.idioma;
    for (u16 i = 0; i < ACCIONES; i++) b[6 + i] = cfg.boton[i];
    b[9] = suma(b, 9);
}

void config_cargar(void)
{
    cfg.idioma = IDIOMA_ES;
    config_defecto();
    u8 b[SRAM_LARGO];
    sram_on(FALSE);
    for (u16 i = 0; i < SRAM_LARGO; i++) b[i] = SRAM_readByte(SRAM_OPC + i);
    sram_off();
    bool ok = b[0] == 'S' && b[1] == 'E' && b[2] == 'R' && b[3] == 'A' && b[4] == SRAM_VER && b[9] == suma(b, 9)
              && b[5] < IDIOMAS;
    for (u16 i = 0; ok && i < ACCIONES; i++) {
        if (b[6 + i] >= FISICOS) ok = FALSE;
        for (u16 k = 0; k < i; k++) if (b[6 + k] == b[6 + i]) ok = FALSE;
    }
    if (ok) {
        cfg.idioma = b[5];
        for (u16 i = 0; i < ACCIONES; i++) cfg.boton[i] = b[6 + i];
    }
    idioma = cfg.idioma;
}

void config_guardar(void)
{
    u8 b[SRAM_LARGO];
    cfg.idioma = idioma;
    serializar(b);
    sram_on(TRUE);
    for (u16 i = 0; i < SRAM_LARGO; i++) SRAM_writeByte(SRAM_OPC + i, b[i]);
    sram_off();
}

u8 config_botones(u16 p)
{
    u8 b = 0;
    if (p & BUTTON_LEFT)  b |= BTN_IZQ;
    if (p & BUTTON_RIGHT) b |= BTN_DER;
    if (p & BUTTON_UP)    b |= BTN_ARRIBA;
    if (p & BUTTON_DOWN)  b |= BTN_ABAJO;
    if (p & FISICO[cfg.boton[ACC_SALTO]])     b |= BTN_SALTO;
    if (p & FISICO[cfg.boton[ACC_DISPARO]])   b |= BTN_DISPARO;
    if (p & FISICO[cfg.boton[ACC_HABILIDAD]]) b |= BTN_ESP;
    return b;
}

/* --- pantalla ----------------------------------------------------------------------------------------------------
 * Va sobre el fondo del planeta con la fuente del menú (textos.c): PAL0 la fila elegida (blanco), PAL1 el resto (gris),
 * PAL2 los títulos (cian). */
enum { F_IDIOMA, F_BOTON0, F_BOTON1, F_BOTON2, F_FABRICA, F_VOLVER, FILAS };
static const u16 FILA_Y[FILAS] = { 7, 11, 13, 15, 18, 21 };
#define COL_NOMBRE 6
#define COL_VALOR  26

static void fila(u16 f, u16 sel, bool esperando)
{
    u16 pal = f == sel ? PAL0 : PAL1, y = FILA_Y[f];
    texto_borrar(BG_B, 3, y, 34, pal, TRUE);
    texto(BG_B, f == sel ? ">" : " ", 3, y, pal, TRUE);
    static const Texto nombre[FILAS] = { TX_IDIOMA, TX_DISPARO, TX_SALTO, TX_HABILIDAD, TX_RESTABLECER, TX_VOLVER };
    texto(BG_B, tx(nombre[f]), COL_NOMBRE, y, pal, TRUE);
    if (f == F_IDIOMA) {
        const char *v = tx(TX_IDIOMA_NOMBRE);
        texto(BG_B, "<", COL_VALOR - 2, y, pal, TRUE);
        u16 n = texto(BG_B, v, COL_VALOR, y, pal, TRUE);
        texto(BG_B, ">", COL_VALOR + n + 1, y, pal, TRUE);
    } else if (f >= F_BOTON0 && f <= F_BOTON2) {
        texto(BG_B, esperando && f == sel ? "?" : FISICO_NOMBRE[cfg.boton[f - F_BOTON0]], COL_VALOR, y, pal, TRUE);
    }
}

static void ayuda(u16 sel, bool esperando)
{
    for (u16 y = 24; y < 27; y++) texto_borrar(BG_B, 0, y, 40, PAL1, TRUE);
    if (esperando) { texto_centro(BG_B, tx(TX_AYUDA_BOTON), 24, PAL0, TRUE); return; }
    texto_centro(BG_B, tx(TX_AYUDA_MOVER), 24, PAL1, TRUE);
    texto_centro(BG_B, tx(sel == F_IDIOMA ? TX_AYUDA_IDIOMA : TX_AYUDA_ELEGIR), 25, PAL1, TRUE);
    texto_centro(BG_B, tx(TX_AYUDA_SALIR), 26, PAL1, TRUE);
}

static void todo(u16 sel, bool esperando)
{
    VDP_clearPlane(BG_B, TRUE);
    texto_centro(BG_B, tx(TX_OPCIONES), 3, PAL2, TRUE);
    for (u16 f = 0; f < FILAS; f++) fila(f, sel, esperando);
    texto(BG_B, tx(TX_BOTONES), 3, 9, PAL2, TRUE);
    ayuda(sel, esperando);
}

void opciones_pantalla(void)
{
    u16 sel = 0, prev = JOY_readJoypad(JOY_1);
    bool esperando = FALSE;
    todo(sel, esperando);
    while (TRUE) {
        SYS_doVBlankProcess();
        u16 p = JOY_readJoypad(JOY_1), n = p & ~prev;
        prev = p;
        if (!n) continue;
        if (esperando) {
            /* el botón que se pulse pasa a esa acción; si otra lo tenía, se cambian */
            for (u16 k = 0; k < FISICOS; k++) {
                if (!(n & FISICO[k])) continue;
                u16 a = sel - F_BOTON0;
                for (u16 o = 0; o < ACCIONES; o++) if (cfg.boton[o] == k) cfg.boton[o] = cfg.boton[a];
                cfg.boton[a] = k;
                esperando = FALSE;
                break;
            }
            if (n & BUTTON_START) esperando = FALSE;
            if (!esperando) { for (u16 f = F_BOTON0; f <= F_BOTON2; f++) fila(f, sel, FALSE); ayuda(sel, FALSE); }
            continue;
        }
        if (n & BUTTON_START) break;
        u16 antes = sel;
        if (n & BUTTON_UP) sel = sel ? sel - 1 : FILAS - 1;
        if (n & BUTTON_DOWN) sel = sel + 1 < FILAS ? sel + 1 : 0;
        bool acepta = (n & (BUTTON_A | BUTTON_B | BUTTON_C)) != 0;
        if (sel == F_IDIOMA && (acepta || (n & (BUTTON_LEFT | BUTTON_RIGHT)))) {
            idioma = (idioma + 1) % IDIOMAS;
            todo(sel, FALSE);
            continue;
        }
        if (acepta) {
            if (sel == F_VOLVER) break;
            if (sel == F_FABRICA) { config_defecto(); todo(sel, FALSE); continue; }
            if (sel >= F_BOTON0 && sel <= F_BOTON2) { esperando = TRUE; fila(sel, sel, TRUE); ayuda(sel, TRUE); continue; }
        }
        if (antes != sel) { fila(antes, sel, FALSE); fila(sel, sel, FALSE); ayuda(sel, FALSE); }
    }
    config_guardar();
    VDP_clearPlane(BG_B, TRUE);
}
