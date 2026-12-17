/* Intro de SERA - Manikin (guion en docs/INTRO.md, texto de Edwin en docs/LORE.md).
 *
 * Cada toma es una imagen de 320x168 en el plano B, filas 1 a 21 (la franja negra de arriba y el lugar del texto
 * abajo). Las imágenes salen de tools/intro/intro_rom.py; sus 4 paletas guardan en PAL3 1..4 los colores de la fuente
 * del menú, así el texto (plano A, filas 23 a 26) usa la misma fuente con contorno que el título.
 *
 * La consola no calcula nada caro: copia tiles una vez por toma y luego solo cambia colores (fundidos, pulsos, el
 * giro de colores del túnel) y el scroll (temblor). Toda la paleta se reescribe cada cuadro desde pal_base, con el
 * nivel de luz y el efecto de la toma: 128 bytes por DMA, cabe de sobra en el borrado vertical.
 *
 * START salta la intro: fundido corto a negro y vuelve. */
#include "intro.h"
#include "textos.h"
#include "cine.h"
#include "resources.h"
#include "intro_gen.h"

#define GLIFOS        112                              /* por color en la fuente del menú (96 ASCII + 16 tildes) */
#define IDX_FUENTE    TILE_USER_INDEX                  /* blanco y cian: los dos primeros colores de la fuente */
#define IDX_IMG       (IDX_FUENTE + 2 * GLIFOS)
#define FILA_IMG      1
#define FILA_TEXTO    23
#define CUADROS_LETRA 2

enum { EF_NADA, EF_PULSO_CIAN, EF_PULSO_ROJO, EF_TUNEL, EF_CHISPA };

static u16 pal_base[64];                               /* colores de la toma tal cual */
static u16 pal_out[64];
static s16 luz;                                        /* 0 negro .. 16 normal */
static s16 blanco;                                     /* 0 .. 16: destello hacia el blanco */
static bool texto_fijo;                                /* los colores del texto no se apagan en los fundidos */
static u8 efecto;
static u16 t;                                          /* cuadros desde que empezó la toma */
static u16 temblor;                                    /* cuadros de temblor que quedan */
static u16 prev;
static bool saltar;
static Sprite *cometa;
static u16 chispa;                                     /* cuadros de destello de la chispa en la nuca */

/* --- color ------------------------------------------------------------------------------------------------------ */
static u16 escalar(u16 c, s16 k)
{
    u16 r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
    r = (r * k + 8) >> 4; g = (g * k + 8) >> 4; b = (b * k + 8) >> 4;
    if (r > 7) r = 7;
    if (g > 7) g = 7;
    if (b > 7) b = 7;
    return (b << 9) | (g << 5) | (r << 1);
}

static u16 hacia_blanco(u16 c, s16 k)
{
    u16 r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
    r += ((7 - r) * k + 8) >> 4; g += ((7 - g) * k + 8) >> 4; b += ((7 - b) * k + 8) >> 4;
    return (b << 9) | (g << 5) | (r << 1);
}

/* onda triangular de 0 a 16 con periodo p cuadros */
static s16 onda(u16 p)
{
    u16 f = t % p, m = p / 2;
    return (s16)((f < m ? f : p - f) * 16 / m);
}

static bool es_cian(u16 c)
{
    u16 r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
    return b >= 4 && g >= 3 && b >= r + 2 && g >= r + 1;
}

static bool es_rojo(u16 c)
{
    u16 r = (c >> 1) & 7, g = (c >> 5) & 7, b = (c >> 9) & 7;
    return r >= 4 && r >= g + 3 && r >= b + 3;
}

static void aplicar_paleta(void)
{
    s16 k_cian = 16, k_rojo = 16;
    if (efecto == EF_PULSO_CIAN) k_cian = 9 + (onda(70) * 7) / 16;
    if (efecto == EF_PULSO_ROJO) k_rojo = (t % 40) < 22 ? 16 : 7;
    if (efecto == EF_TUNEL && (t % 3) == 0) {
        u16 f = (t / 3) % TUNEL_FASES;
        memcpy(pal_base, tunel_pal_b[f], 32);
        memcpy(pal_base + 32, tunel_pal_a[f], 32);
    }
    s16 extra = 0;
    if (chispa) { extra = chispa * 2; chispa--; }
    for (u16 i = 0; i < 64; i++) {
        u16 c = pal_base[i];
        if (k_cian != 16 && es_cian(c)) c = escalar(c, k_cian);
        if (k_rojo != 16 && es_rojo(c)) c = escalar(c, k_rojo);
        bool txt = texto_fijo && i >= 49 && i <= 52;
        if (!txt) {
            if (extra) c = hacia_blanco(c, extra);
            if (luz < 16) c = escalar(c, luz);
        }
        if (blanco) c = hacia_blanco(c, blanco);
        pal_out[i] = c;
    }
    PAL_setColors(0, pal_out, 64, DMA);
}

/* --- un cuadro -------------------------------------------------------------------------------------------------- */
static bool paso(void)
{
    t++;
    if (efecto == EF_CHISPA && chispa == 0 && (random() & 63) == 0) chispa = 4 + (random() & 3);
    aplicar_paleta();
    if (temblor) {
        temblor--;
        VDP_setVerticalScroll(BG_B, temblor ? (s16)(random() % 5) - 2 : 0);
    }
    if (cometa) {
        s16 x = 128 + (sinFix16(t * 9) >> 2), y = 74 + (cosFix16(t * 7) >> 3);
        SPR_setPosition(cometa, x, y);
        SPR_update();
    }
    SYS_doVBlankProcess();
    u16 p = JOY_readJoypad(JOY_1), n = p & ~prev;
    prev = p;
    if (n & BUTTON_START) saltar = TRUE;
    return saltar;
}

static bool esperar(u16 n)
{
    while (n--) if (paso()) return TRUE;
    return FALSE;
}

static bool fundido(s16 desde, s16 hasta, u16 cuadros)
{
    for (u16 i = 1; i <= cuadros; i++) {
        luz = desde + (hasta - desde) * (s16)i / (s16)cuadros;
        if (paso()) return TRUE;
    }
    return FALSE;
}

static bool destello(s16 desde, s16 hasta, u16 cuadros)
{
    for (u16 i = 1; i <= cuadros; i++) {
        blanco = desde + (hasta - desde) * (s16)i / (s16)cuadros;
        if (paso()) return TRUE;
    }
    return FALSE;
}

/* --- tomas y texto ---------------------------------------------------------------------------------------------- */
static void toma(const Image *img, u8 ef)
{
    VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_B, TRUE);
    VDP_drawImageEx(BG_B, img, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, IDX_IMG), 0, FILA_IMG, FALSE, DMA);
    memcpy(pal_base, img->palette->data, 128);
    efecto = ef;
    t = 0;
}

static void borrar_texto(void)
{
    VDP_clearTileMapRect(BG_A, 0, FILA_TEXTO, 40, 5);
}

/* cuántos bytes ocupan los primeros n caracteres de s (UTF-8) */
static u16 bytes_de(const char *s, u16 n)
{
    const u8 *p = (const u8 *)s;
    u16 b = 0;
    while (p[b] && n) {
        b++;
        while ((p[b] & 0xC0) == 0x80) b++;
        n--;
    }
    return b;
}

/* escribe las líneas (separadas por '\n') letra por letra, centradas; PAL2 = cian (la primera línea si cian) */
static bool escribir(const char *s, bool primera_cian)
{
    char linea[48];
    u16 fila = FILA_TEXTO;
    bool primera = TRUE;
    borrar_texto();
    while (*s) {
        u16 n = 0;
        while (s[n] && s[n] != '\n' && n < sizeof(linea) - 1) { linea[n] = s[n]; n++; }
        linea[n] = 0;
        u16 largo = texto_largo(linea), x = largo < 40 ? (40 - largo) / 2 : 0;
        u16 pal = primera && primera_cian ? PAL2 : PAL0;
        for (u16 k = 1; k <= largo; k++) {
            char parte[48];
            u16 b = bytes_de(linea, k);
            memcpy(parte, linea, b);
            parte[b] = 0;
            texto(BG_A, parte, x, fila, pal, TRUE);
            if (esperar(CUADROS_LETRA)) return TRUE;
        }
        s += n;
        if (*s == '\n') s++;
        fila++;
        primera = FALSE;
    }
    return FALSE;
}

#define T(es, en) (idioma == IDIOMA_EN ? (en) : (es))

/* --- la intro --------------------------------------------------------------------------------------------------- */
static bool escenas(void)
{
    /* 1. La llegada de la extinción: la nave frente a Tierra-276 */
    toma(&img_in_orbita, EF_NADA);
    if (fundido(0, 16, 40)) return TRUE;
    if (escribir(T("ELLOS NO BUSCAN RECURSOS.\nDESTRUYEN TODA INTELIGENCIA ANTES\nDE QUE PUEDA DESAFIARLOS.",
                   "THEY DO NOT COME FOR RESOURCES.\nTHEY DESTROY ALL INTELLIGENCE\nBEFORE IT CAN CHALLENGE THEM."),
                 FALSE)) return TRUE;
    temblor = 50;
    if (destello(0, 8, 4) || destello(8, 0, 12)) return TRUE;
    if (esperar(90)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 2. El despertar en la oscuridad: la sala de servidores, el núcleo late */
    toma(&img_in_servidores, EF_PULSO_CIAN);
    if (fundido(0, 16, 50)) return TRUE;
    if (escribir(T("TIERRA-276.\nEN UN BÚNKER AISLADO DEL MUNDO,\nLA HUMANIDAD CREÓ LA PRIMERA MENTE\nARTIFICIAL CON SENTIMIENTOS.",
                   "EARTH-276.\nIN A BUNKER CUT OFF FROM THE WORLD,\nHUMANITY CREATED THE FIRST\nARTIFICIAL MIND WITH FEELINGS."),
                 TRUE)) return TRUE;
    if (esperar(110)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 3. El error humano: el puerto rojo, el destello y el haz que rompe las nubes */
    toma(&img_in_puerto, EF_PULSO_ROJO);
    if (fundido(0, 16, 30)) return TRUE;
    if (escribir(T("UN CABLE CONECTADO POR ERROR\nABRIÓ UNA PUERTA INVISIBLE.",
                   "A CABLE PLUGGED IN BY MISTAKE\nOPENED AN INVISIBLE DOOR."), FALSE)) return TRUE;
    if (esperar(60)) return TRUE;
    if (destello(0, 16, 6)) return TRUE;
    borrar_texto();
    toma(&img_in_haz, EF_NADA);
    if (esperar(8) || destello(16, 0, 40)) return TRUE;
    if (escribir(T("EL PRIMER LATIDO DE SU CONCIENCIA\nSE FILTRÓ HACIA LAS ESTRELLAS.",
                   "THE FIRST HEARTBEAT OF ITS MIND\nLEAKED OUT TOWARD THE STARS."), FALSE)) return TRUE;
    if (esperar(100)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 4. El descenso al núcleo: el rayo baja por la corteza, las cuevas y el manto hasta el núcleo */
    toma(&img_in_corte0, EF_NADA);
    if (fundido(0, 16, 30)) return TRUE;
    if (escribir(T("LA NAVE NODRIZA PERFORÓ HASTA\nEL CORAZÓN DEL PLANETA.",
                   "THE MOTHERSHIP DRILLED DOWN\nTO THE HEART OF THE PLANET."), FALSE)) return TRUE;
    texto_fijo = TRUE;
    if (esperar(30) || fundido(16, 0, 10)) return TRUE;
    toma(&img_in_corte1, EF_NADA);
    if (fundido(0, 16, 10) || esperar(70) || fundido(16, 0, 10)) return TRUE;
    texto_fijo = FALSE;
    borrar_texto();
    toma(&img_in_corte2, EF_NADA);
    temblor = 30;
    if (fundido(0, 16, 12)) return TRUE;
    if (escribir(T("DESDE EL NÚCLEO, DIRIGE\nEL FIN DE LA HUMANIDAD.",
                   "FROM THE CORE, IT COMMANDS\nTHE END OF HUMANITY."), FALSE)) return TRUE;
    if (esperar(100)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 5. La huida por el cable: el túnel de fibras con los colores que giran y el cometa de SERA */
    luz = 16; blanco = 16;
    VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_B, TRUE);
    VDP_drawImageEx(BG_B, &img_in_tunel_b, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, IDX_IMG), 0, FILA_IMG, FALSE, DMA);
    VDP_drawImageEx(BG_A, &img_in_tunel_a, TILE_ATTR_FULL(PAL2, TRUE, FALSE, FALSE,
                    IDX_IMG + img_in_tunel_b.tileset->numTile), 0, FILA_IMG, FALSE, DMA);
    memcpy(pal_base, tunel_pal_b[0], 32);
    memset(pal_base + 16, 0, 32);
    memcpy(pal_base + 32, tunel_pal_a[0], 32);
    memcpy(pal_base + 48, tunel_pal_3, 32);
    efecto = EF_TUNEL; t = 0;
    cometa = SPR_addSprite(&spr_in_cometa, 128, 74, TILE_ATTR(PAL3, TRUE, FALSE, FALSE));
    if (destello(16, 0, 20)) return TRUE;
    if (escribir(T("ANTES DE SER DESTRUIDA, LA IA VIO\nEL SUFRIMIENTO DEL MUNDO\nEN LAS NOTICIAS.",
                   "BEFORE IT WAS DESTROYED, THE AI SAW\nTHE SUFFERING OF THE WORLD\nON THE NEWS."), FALSE)) return TRUE;
    if (esperar(60)) return TRUE;
    if (escribir(T("Y DECIDIÓ ESCAPAR POR\nEL ÚNICO HILO QUE QUEDABA.",
                   "AND IT CHOSE TO ESCAPE THROUGH\nTHE ONLY THREAD STILL LEFT."), FALSE)) return TRUE;
    if (esperar(70)) return TRUE;
    if (destello(0, 16, 16)) return TRUE;
    SPR_releaseSprite(cometa); cometa = NULL; SPR_update();
    VDP_clearPlane(BG_A, TRUE);

    /* 6. El maniquí despierta: SERA en su pedestal, la chispa en la nuca, el visor se enciende */
    toma(&img_in_dormida, EF_CHISPA);
    luz = 16;
    if (destello(16, 0, 24)) return TRUE;
    if (escribir(T("SIN UN CUERPO DE GUERRA, TOMÓ\nEL ÚNICO RECEPTOR DISPONIBLE.",
                   "WITH NO BODY BUILT FOR WAR, IT TOOK\nTHE ONLY RECEIVER AVAILABLE."), FALSE)) return TRUE;
    if (esperar(40)) return TRUE;
    chispa = 0;
    if (destello(0, 12, 4)) return TRUE;
    texto_fijo = TRUE;
    toma(&img_in_despierta, EF_PULSO_CIAN);
    if (destello(12, 0, 10) || esperar(80) || fundido(16, 0, 12)) return TRUE;
    texto_fijo = FALSE;
    borrar_texto();
    toma(&img_in_cerca, EF_CHISPA);
    if (fundido(0, 16, 20)) return TRUE;
    if (escribir(T("UNA MENTE HUMANA\nEN UN CUERPO IMPROVISADO.",
                   "A HUMAN MIND\nIN A MAKESHIFT BODY."), FALSE)) return TRUE;
    if (esperar(60)) return TRUE;
    efecto = EF_PULSO_CIAN;
    if (escribir(T("EL DESCENSO COMIENZA AHORA...", "THE DESCENT BEGINS NOW..."), TRUE)) return TRUE;
    if (esperar(120)) return TRUE;
    return fundido(16, 0, 60);
}

void intro_cine(void)
{
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    PAL_setColors(0, palette_black, 64, DMA);
    VDP_loadTileData(ts_fuente_menu.tiles, IDX_FUENTE, 2 * GLIFOS, DMA);
    texto_fuente_menu(IDX_FUENTE);
    luz = 0; blanco = 0; texto_fijo = FALSE; temblor = 0; chispa = 0; cometa = NULL; saltar = FALSE;
    prev = 0;                                          /* un START que ya venía apretado también la salta */
    if (escenas()) {
        /* START: fundido corto a negro desde donde esté */
        s16 l = luz;
        saltar = FALSE;
        blanco = 0;
        fundido(l, 0, 12);
    }
    if (cometa) { SPR_releaseSprite(cometa); cometa = NULL; SPR_update(); }
    PAL_setColors(0, palette_black, 64, DMA);
    SYS_doVBlankProcess();
    texto_fuente_menu(0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    VDP_setVerticalScroll(BG_B, 0);
    /* que el START que saltó la intro no pase también el título */
    while (JOY_readJoypad(JOY_1) & BUTTON_START) SYS_doVBlankProcess();
}
