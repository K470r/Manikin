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
#include "musica.h"
#include "citas_gen.h"
#include "intro.h"
#include "textos.h"
#include "cine.h"
#include "resources.h"
#include "intro_gen.h"
#include "prologo.h"
#include "prologo_gen.h"
#include "intro_nueva.h"
#include "intro_nueva_gen.h"

#define GLIFOS        112                              /* por color en la fuente del menú (96 ASCII + 16 tildes) */
#define IDX_FUENTE    TILE_USER_INDEX                  /* blanco y cian: los dos primeros colores de la fuente */
#define IDX_IMG       (IDX_FUENTE + 2 * GLIFOS)
#define FILA_IMG      1
#define FILA_TEXTO    23
#define CUADROS_LETRA 2

enum { EF_NADA, EF_PULSO_CIAN, EF_PULSO_ROJO, EF_TUNEL, EF_CHISPA, EF_CAMARAS };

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
static s16 chispa_max;                                 /* tope del destello: 16 en la intro, más suave en el prólogo */
/* animación por cuadros de tiles (tomas con base + cuadros, como el prólogo): cada anim_per cuadros pone el siguiente */
static const u16 *const *anim_lista;
static u8 anim_n, anim_i, anim_per;
static bool anim_lazo;
static u16 pro_buf[21 * 40];
static const u16 *pro_mapa;
static const u16 *pro_actual;                          /* cuadro puesto (NULL = la base) */
static u8 cam_off;                                     /* bit k: la cámara k está apagada (nieve) */
static s16 cam_cuadro;
static u16 nieve_buf[4][18 * 9];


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
    if (efecto == EF_PULSO_ROJO || efecto == EF_CAMARAS) k_rojo = (t % 40) < 22 ? 16 : 7;
    static s16 k_cctv = 16;
    if (efecto == EF_CAMARAS && (t & 3) == 0) k_cctv = 14 + (random() % 3);    /* la imagen de las cámaras titila */
    if (efecto == EF_TUNEL && (t % 3) == 0) {
        u16 f = (t / 3) % TUNEL_FASES;
        memcpy(pal_base, tunel_pal_b[f], 32);
        memcpy(pal_base + 32, tunel_pal_a[f], 32);
    }
    s16 extra = 0;
    if (chispa) { extra = chispa * 2; chispa--; if (extra > chispa_max) extra = chispa_max; }
    for (u16 i = 0; i < 64; i++) {
        u16 c = pal_base[i];
        if (k_cian != 16 && es_cian(c)) c = escalar(c, k_cian);
        if (k_rojo != 16 && es_rojo(c)) c = escalar(c, k_rojo);
        if (efecto == EF_CAMARAS && !es_cian(c) && !es_rojo(c) && (i < 49 || i > 52)) c = escalar(c, k_cctv);
        bool txt = texto_fijo && i >= 49 && i <= 52;
        if (!txt) {
            if (extra && (i & 15)) c = hacia_blanco(c, extra);   /* el color 0 (fondo) no: no hay barras grises */
            if (luz < 16) c = escalar(c, luz);
        }
        if (blanco) c = hacia_blanco(c, blanco);
        pal_out[i] = c;
    }
    PAL_setColors(0, pal_out, 64, DMA);
}

static void camaras_paso(void);
static void pro_cuadro(const u16 *c);
static void pro_toma(const TileSet *ts, const u16 *mapa, const u16 *pal, u8 ef);

static void animar(const u16 *const *lista, u8 n, u8 per, bool lazo)
{
    anim_lista = lista; anim_n = n; anim_per = per; anim_lazo = lazo; anim_i = 0;
}

/* --- un cuadro -------------------------------------------------------------------------------------------------- */
static bool paso(void)
{
    t++;
    if (efecto == EF_CHISPA && chispa == 0 && (random() & 63) == 0) chispa = 4 + (random() & 3);
    aplicar_paleta();
    if (anim_n && (t % anim_per) == 0 && anim_i < anim_n) {
        pro_cuadro(anim_lista[anim_i]);
        if (++anim_i == anim_n && anim_lazo) anim_i = 0;
    }
    if (temblor) {
        temblor--;
        VDP_setVerticalScroll(BG_B, temblor ? (s16)(random() % 5) - 2 : 0);
    }
    if (efecto == EF_CAMARAS) camaras_paso();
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

/* --- citas con la música ------------------------------------------------------------------------------------------
 * La canción es una sola y no espera a nadie: son las escenas las que la esperan a ella. Cada escena tiene su cuadro en
 * la canción (inc/citas_gen.h, lo escribe tools/musica/temas.py). Los textos en inglés duran distinto que en español;
 * lo que falta para la cita se queda en la imagen, y así los golpes caen a tiempo en los dos idiomas. */
u32 cancion;                                           /* cuadro (vtimer) en que empezó */
u16 citas_llega[2][12];                                /* para medir: cuadro en que cada escena llegó a su cita */
static const u16 *citas;
static u8 citas_quien;

static void empieza(const u8 *tema, const u16 *lista, u8 quien)
{
    citas = lista; citas_quien = quien;
    musica_una_vez(tema);
    cancion = vtimer;
}
static bool hasta(u16 cuadro)
{
    while ((s32)(vtimer - cancion) < (s32)cuadro) if (paso()) return TRUE;
    return FALSE;
}
/* antes de irse: se queda en la imagen hasta que falten `antes` cuadros (el fundido y la carga de la siguiente) */
static bool sale(u8 k, u16 antes) { citas_llega[citas_quien][k] = vtimer - cancion + antes; return hasta(citas[k] - antes); }
/* ya cargada y a oscuras: entra justo en su cuadro */
static bool entra(u8 k) { u16 c = vtimer - cancion; if (c > citas_llega[citas_quien][k]) citas_llega[citas_quien][k] = c; return hasta(citas[k]); }

/* --- tomas y texto ---------------------------------------------------------------------------------------------- */
static void toma(const Image *img, u8 ef)
{
    VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_B, TRUE);
    VDP_drawImageEx(BG_B, img, TILE_ATTR_FULL(PAL0, FALSE, FALSE, FALSE, IDX_IMG), 0, FILA_IMG, FALSE, DMA);
    memcpy(pal_base, img->palette->data, 128);
    efecto = ef;
    anim_n = 0;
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
/* festejo del laboratorio: la base (brazos arriba) y el cuadro 0 (brazos abajo, copas arriba), alternados */
static const u16 *lab_festejo[2];
/* el hilo azul avanza y crecen los anillos; al final queda la imagen aprobada (NULL = la base) */
static const u16 *agujero_pulso[INN_AGUJERO_CUADROS + 1];
static const u16 *nucleo_rayo[INN_NUCLEO_CUADROS + 1];

/* Orden de Edwin (17 dic 22:09 y 22:17): laboratorio, el cable, la IA despierta y su pulso sale, la nave lo detecta
 * junto al agujero negro, llega a la Tierra, la huida por el cable hasta el maniquí, la perforación y la nave en el
 * núcleo. Después vienen el título y el prólogo. */
static bool escenas(void)
{
    /* 1. El laboratorio: los científicos festejan alrededor de la máquina; el mensajero de la pizza en la puerta */
    lab_festejo[0] = NULL; lab_festejo[1] = inn_lab_cuadros[0];
    pro_toma(&ts_inn_lab, inn_lab_mapa, inn_lab_pal, EF_PULSO_CIAN);
    animar(lab_festejo, 2, 16, TRUE);
    if (fundido(0, 16, 50)) return TRUE;
    if (escribir(T("TIERRA-276.\nEN UN BÚNKER AISLADO DEL MUNDO,\nLA HUMANIDAD CREÓ LA PRIMERA MENTE\nARTIFICIAL CON SENTIMIENTOS.",
                   "EARTH-276.\nIN A BUNKER CUT OFF FROM THE WORLD,\nHUMANITY CREATED THE FIRST\nARTIFICIAL MIND WITH FEELINGS."),
                 TRUE)) return TRUE;
    if (esperar(100) || sale(CI_CABLE, 58)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    anim_n = 0;
    borrar_texto();

    /* 2. El error humano: el mensajero conecta el cable al puerto rojo */
    toma(&img_in_puerto, EF_PULSO_ROJO);
    if (entra(CI_CABLE) || fundido(0, 16, 30)) return TRUE;
    if (escribir(T("UN CABLE CONECTADO POR ERROR\nABRIÓ UNA PUERTA INVISIBLE.",
                   "A CABLE PLUGGED IN BY MISTAKE\nOPENED AN INVISIBLE DOOR."), FALSE)) return TRUE;
    if (esperar(60) || sale(CI_MENTE, 64)) return TRUE;
    if (fundido(16, 0, 24)) return TRUE;
    borrar_texto();

    /* 3. La IA despierta en la sala de servidores, y su primer latido sale por el cable */
    toma(&img_in_servidores, EF_PULSO_CIAN);
    if (entra(CI_MENTE) || fundido(0, 16, 40)) return TRUE;
    if (escribir(T("Y EN ESE INSTANTE,\nLA MENTE DESPERTÓ.", "AND IN THAT INSTANT,\nTHE MIND AWOKE."), TRUE)) return TRUE;
    if (esperar(48)) return TRUE;
    if (sale(CI_RAYO, 6) || destello(0, 16, 6)) return TRUE;
    borrar_texto();
    toma(&img_in_haz, EF_NADA);
    if (esperar(8) || destello(16, 0, 40)) return TRUE;
    if (escribir(T("EL PRIMER LATIDO DE SU CONCIENCIA\nSE FILTRÓ HACIA LAS ESTRELLAS.",
                   "THE FIRST HEARTBEAT OF ITS MIND\nLEAKED OUT TOWARD THE STARS."), FALSE)) return TRUE;
    if (esperar(90) || sale(CI_ESCUCHA, 36)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 4. Junto a un agujero negro, la nave nodriza recibe el pulso */
    for (u16 k = 0; k < INN_AGUJERO_CUADROS; k++) agujero_pulso[k] = inn_agujero_cuadros[k];
    agujero_pulso[INN_AGUJERO_CUADROS] = NULL;
    pro_toma(&ts_inn_agujero, inn_agujero_mapa, inn_agujero_pal, EF_NADA);
    pro_cuadro(inn_agujero_cuadros[0]);                /* empieza sin el hilo */
    if (entra(CI_ESCUCHA) || fundido(0, 16, 40)) return TRUE;
    animar(agujero_pulso, INN_AGUJERO_CUADROS + 1, 7, FALSE);
    if (esperar(7 * (INN_AGUJERO_CUADROS + 1))) return TRUE;
    efecto = EF_PULSO_CIAN;
    if (escribir(T("A MILLONES DE AÑOS LUZ,\nALGO ESCUCHÓ.", "MILLIONS OF LIGHT-YEARS AWAY,\nSOMETHING HEARD."), TRUE)) return TRUE;
    if (esperar(100) || sale(CI_LLEGAN, 62)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 5. La nave llega a Tierra-276 y lanza sus hordas */
    toma(&img_in_orbita, EF_NADA);
    if (entra(CI_LLEGAN) || fundido(0, 16, 40)) return TRUE;
    if (escribir(T("ELLOS NO BUSCAN RECURSOS.\nDESTRUYEN TODA INTELIGENCIA ANTES\nDE QUE PUEDA DESAFIARLOS.",
                   "THEY DO NOT COME FOR RESOURCES.\nTHEY DESTROY ALL INTELLIGENCE\nBEFORE IT CAN CHALLENGE THEM."),
                 FALSE)) return TRUE;
    temblor = 50;
    if (destello(0, 8, 4) || destello(8, 0, 12)) return TRUE;
    if (esperar(90) || sale(CI_HUIDA, 78)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 6. La huida por el cable: el túnel de fibras con los colores que giran y el cometa de SERA */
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
    efecto = EF_TUNEL; t = 0; anim_n = 0;
    cometa = SPR_addSprite(&spr_in_cometa, 128, 74, TILE_ATTR(PAL3, TRUE, FALSE, FALSE));
    if (entra(CI_HUIDA) || destello(16, 0, 20)) return TRUE;
    if (escribir(T("ANTES DE SER DESTRUIDA, LA IA VIO\nEL SUFRIMIENTO DEL MUNDO\nEN LAS NOTICIAS.",
                   "BEFORE IT WAS DESTROYED, THE AI SAW\nTHE SUFFERING OF THE WORLD\nON THE NEWS."), FALSE)) return TRUE;
    if (esperar(60)) return TRUE;
    if (escribir(T("Y DECIDIÓ ESCAPAR POR\nEL ÚNICO HILO QUE QUEDABA.",
                   "AND IT CHOSE TO ESCAPE THROUGH\nTHE ONLY THREAD STILL LEFT."), FALSE)) return TRUE;
    if (esperar(70) || sale(CI_DESPIERTA, 54) || destello(0, 16, 16)) return TRUE;
    SPR_releaseSprite(cometa); cometa = NULL; SPR_update();
    VDP_clearPlane(BG_A, TRUE);

    /* 7. El maniquí despierta: SERA en su pedestal, la chispa en la nuca, el visor se enciende */
    toma(&img_in_dormida, EF_CHISPA);
    luz = 16;
    if (entra(CI_DESPIERTA) || destello(16, 0, 24)) return TRUE;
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
    if (esperar(80) || sale(CI_BAJA, 70)) return TRUE;
    if (fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 8. El descenso al núcleo: el rayo baja por la corteza, las cuevas y el manto */
    toma(&img_in_corte0, EF_NADA);
    if (entra(CI_BAJA) || fundido(0, 16, 30)) return TRUE;
    if (escribir(T("LA NAVE NODRIZA PERFORÓ HASTA\nEL CORAZÓN DEL PLANETA.",
                   "THE MOTHERSHIP DRILLED DOWN\nTO THE HEART OF THE PLANET."), FALSE)) return TRUE;
    texto_fijo = TRUE;
    if (esperar(30) || fundido(16, 0, 10)) return TRUE;
    toma(&img_in_corte1, EF_NADA);
    if (fundido(0, 16, 10) || esperar(60) || fundido(16, 0, 10)) return TRUE;
    toma(&img_in_corte2, EF_NADA);
    temblor = 30;
    if (fundido(0, 16, 12) || esperar(70) || sale(CI_NUCLEO, 28) || fundido(16, 0, 20)) return TRUE;
    texto_fijo = FALSE;
    borrar_texto();

    /* 9. La nave se instala en el núcleo: clava sus anclas una por una en la roca y laten */
    for (u16 k = 0; k < INN_NUCLEO_CUADROS; k++) nucleo_rayo[k] = inn_nucleo_cuadros[k];
    nucleo_rayo[INN_NUCLEO_CUADROS] = NULL;
    pro_toma(&ts_inn_nucleo, inn_nucleo_mapa, inn_nucleo_pal, EF_PULSO_ROJO);
    pro_cuadro(inn_nucleo_cuadros[0]);
    if (entra(CI_NUCLEO) || fundido(0, 16, 30)) return TRUE;
    animar(nucleo_rayo, INN_NUCLEO_CUADROS + 1, 14, FALSE);
    if (esperar(14 * (INN_NUCLEO_CUADROS + 1))) return TRUE;
    temblor = 40;
    if (escribir(T("DESDE EL NÚCLEO, DIRIGE\nEL FIN DE LA HUMANIDAD.",
                   "FROM THE CORE, IT COMMANDS\nTHE END OF HUMANITY."), FALSE)) return TRUE;
    if (esperar(60)) return TRUE;
    if (escribir(T("EL DESCENSO COMIENZA AHORA...", "THE DESCENT BEGINS NOW..."), TRUE)) return TRUE;
    if (esperar(120) || sale(CI_TITULO, 72)) return TRUE;
    return fundido(16, 0, 60);
}

bool intro_cine(void)
{
    static const u16 lista[] = CITAS_INTRO;
    bool saltada;
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    PAL_setColors(0, palette_black, 64, DMA);
    VDP_loadTileData(ts_fuente_menu.tiles, IDX_FUENTE, 2 * GLIFOS, DMA);
    texto_fuente_menu(IDX_FUENTE);
    luz = 0; blanco = 0; texto_fijo = FALSE; temblor = 0; chispa = 0; chispa_max = 16; cometa = NULL; saltar = FALSE;
    anim_n = 0; pro_actual = NULL; cam_off = 0;
    prev = 0;                                          /* un START que ya venía apretado también la salta */
    empieza(mus_intro, lista, 0);
    saltada = escenas();
    if (saltada) {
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
    return saltada;
}

/* --- prólogo (docs/PROLOGO.md) -------------------------------------------------------------------------------------
 * Tres tomas aprobadas por Edwin (17 dic 20:35), de tools/intro/prologo_rom.py: el tileset de cada toma trae la imagen
 * base y los tiles de sus cuadros. Un cuadro es la lista de tiles que cambian respecto a la base; para pasar de un
 * cuadro a otro se restauran los tiles del anterior desde el mapa base y se ponen los del nuevo. */
static void pro_toma(const TileSet *ts, const u16 *mapa, const u16 *pal, u8 ef)
{
    VDP_setVerticalScroll(BG_B, 0);
    VDP_clearPlane(BG_B, TRUE);
    VDP_loadTileSet(ts, IDX_IMG, DMA);
    for (u16 i = 0; i < 21 * 40; i++) pro_buf[i] = mapa[i] + IDX_IMG;
    VDP_setTileMapDataRect(BG_B, pro_buf, 0, FILA_IMG, 40, 21, 40, DMA);
    memcpy(pal_base, pal, 128);
    pro_mapa = mapa;
    pro_actual = NULL;
    efecto = ef;
    anim_n = 0;
    t = 0;
}

static bool tapado(u16 f, u16 c)
{
    for (u16 k = 0; k < 4; k++) {
        if (!(cam_off & (1 << k))) continue;
        const u8 *r = pro_cam_rect[k];
        if (c >= r[0] && c < r[0] + r[2] && f >= r[1] && f < r[1] + r[3]) return TRUE;
    }
    return FALSE;
}

static void pro_cuadro(const u16 *c)
{
    if (pro_actual) {
        const u16 *p = pro_actual + 1;
        for (u16 n = pro_actual[0]; n; n--, p += 2) {
            u16 f = p[0] >> 6, col = p[0] & 63;
            if (!tapado(f, col)) VDP_setTileMapXY(BG_B, pro_mapa[f * 40 + col] + IDX_IMG, col, f + FILA_IMG);
        }
    }
    if (c) {
        const u16 *p = c + 1;
        for (u16 n = c[0]; n; n--, p += 2) {
            u16 f = p[0] >> 6, col = p[0] & 63;
            if (!tapado(f, col)) VDP_setTileMapXY(BG_B, p[1] + IDX_IMG, col, f + FILA_IMG);
        }
    }
    pro_actual = c;
}

/* nieve en las cámaras apagadas: tiles al azar de la reserva, con volteos */
static void nieve(void)
{
    for (u16 k = 0; k < 4; k++) {
        if (!(cam_off & (1 << k))) continue;
        const u8 *r = pro_cam_rect[k];
        u16 *b = nieve_buf[k], n = r[2] * r[3];
        for (u16 i = 0; i < n; i++) {
            u16 v = random();
            b[i] = TILE_ATTR_FULL(PRO_NIEVE_PAL, FALSE, (v >> 9) & 1, (v >> 8) & 1,
                                  IDX_IMG + PRO_NIEVE0 + (v & 0xFF) % PRO_NIEVE_N);
        }
        VDP_setTileMapDataRect(BG_B, b, r[0], r[1] + FILA_IMG, r[2], r[3], r[2], DMA_QUEUE);
    }
}

/* cada cuadro de la toma de cámaras: el reloj avanza un segundo cada 60 cuadros, el punto de grabación parpadea */
static void camaras_paso(void)
{
    u16 seg = t / 60;
    if (seg >= PRO_CAM_SEGUNDOS) seg = PRO_CAM_SEGUNDOS - 1;
    s16 c = seg * 2 + ((t / 30) & 1);
    if (c != cam_cuadro) { cam_cuadro = c; pro_cuadro(pro_camaras_cuadros[c]); }
    if (cam_off && (t % 3) == 0) nieve();
}

static bool apagar(u16 k)
{
    cam_off |= 1 << k;
    nieve();
    const u8 *r = pro_cam_rect[k];
    const char *s = T("SIN SEÑAL", "NO SIGNAL");
    texto(BG_A, s, r[0] + (r[2] - texto_largo(s)) / 2, r[1] + r[3] / 2 + FILA_IMG, PAL0, TRUE);
    return esperar(4);
}

static bool prologo(void)
{
    /* 1. Despierta: la mano en el pedestal; los dedos se mueven uno por uno y al final cierra el puño */
    pro_toma(&ts_pro_dedos, pro_dedos_mapa, pro_dedos_pal, EF_CHISPA);
    if (fundido(0, 16, 50)) return TRUE;
    if (escribir(T("CARGA COMPLETA.", "CHARGE COMPLETE."), TRUE)) return TRUE;
    if (esperar(30)) return TRUE;
    for (u16 k = 0; k < 5; k++) {                      /* índice, medio, anular, meñique, pulgar */
        chispa = 5;
        pro_cuadro(pro_dedos_cuadros[k]);
        if (esperar(20)) return TRUE;
        pro_cuadro(NULL);
        if (esperar(k == 4 ? 30 : 12)) return TRUE;
    }
    chispa = 8;
    pro_cuadro(pro_dedos_cuadros[5]);
    if (escribir(T("EL CUERPO RESPONDE.", "THE BODY RESPONDS."), FALSE)) return TRUE;
    if (esperar(70) || sale(CP_RED, 72) || fundido(16, 0, 30)) return TRUE;
    borrar_texto();

    /* 2. Las cámaras: SERA entra a la red del centro comercial; cada cámara que mira se apaga al rato */
    cam_off = 0; cam_cuadro = 0;
    pro_toma(&ts_pro_camaras, pro_camaras_mapa, pro_camaras_pal, EF_CAMARAS);
    luz = 16;
    if (entra(CP_RED) || destello(16, 0, 14)) return TRUE;
    if (escribir(T("SERA ENTRA A LA RED\nDEL CENTRO COMERCIAL.", "SERA SLIPS INTO\nTHE MALL'S NETWORK."), TRUE)) return TRUE;
    if (esperar(50)) return TRUE;
    if (escribir(T("LOS INVASORES LIMPIAN CADA PISO.\nBUSCAN TODO LO QUE PUEDA PENSAR.",
                   "THE INVADERS ARE SWEEPING EVERY FLOOR,\nHUNTING ANYTHING THAT CAN THINK."), FALSE)) return TRUE;
    static const u8 orden[4] = { 0, 1, 3, 2 };
    for (u16 k = 0; k < 4; k++) {
        if (esperar(k ? 45 : 40) || apagar(orden[k])) return TRUE;
    }
    if (esperar(30) || sale(CP_CUERPO, 104) || fundido(16, 0, 30)) return TRUE;
    cam_off = 0;
    efecto = EF_NADA;
    VDP_clearPlane(BG_A, TRUE);

    /* 3. "Este cuerpo es frágil...": SERA se mira las manos, las abre y las cierra */
    pro_toma(&ts_pro_manos, pro_manos_mapa, pro_manos_pal, EF_PULSO_CIAN);
    if (entra(CP_CUERPO) || fundido(0, 16, 40)) return TRUE;
    pro_cuadro(pro_manos_cuadros[1]);                  /* abre los dedos */
    if (escribir(T("\"ESTE CUERPO ES FRÁGIL Y LENTO,\nHECHO SOLO PARA EXHIBIR ROPA.",
                   "\"THIS BODY IS FRAGILE AND SLOW,\nBUILT ONLY TO DISPLAY CLOTHES."), TRUE)) return TRUE;
    if (esperar(60)) return TRUE;
    pro_cuadro(NULL);
    if (escribir(T("SI SALGO ASÍ, LA PRIMERA PATRULLA\nME REDUCIRÁ A CHATARRA.",
                   "IF I GO OUT LIKE THIS, THE FIRST PATROL\nWILL TURN ME INTO SCRAP."), TRUE)) return TRUE;
    if (esperar(60)) return TRUE;
    pro_cuadro(pro_manos_cuadros[0]);                  /* cierra los dedos */
    if (escribir(T("NECESITO REFORZAR MIS ARTICULACIONES\nY UNA HERRAMIENTA PARA PELEAR.\"",
                   "I NEED STRONGER JOINTS\nAND A TOOL TO FIGHT WITH.\""), TRUE)) return TRUE;
    if (esperar(100) || sale(CP_FIN, 60)) return TRUE;
    return fundido(16, 0, 60);
}

void prologo_cine(void)
{
    static const u16 lista[] = CITAS_PROLOGO;
    VDP_setScrollingMode(HSCROLL_PLANE, VSCROLL_PLANE);
    VDP_setWindowVPos(FALSE, 0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE); VDP_clearPlane(WINDOW, TRUE);
    VDP_setHorizontalScroll(BG_A, 0); VDP_setHorizontalScroll(BG_B, 0);
    VDP_setVerticalScroll(BG_A, 0); VDP_setVerticalScroll(BG_B, 0);
    PAL_setColors(0, palette_black, 64, DMA);
    VDP_loadTileData(ts_fuente_menu.tiles, IDX_FUENTE, 2 * GLIFOS, DMA);
    texto_fuente_menu(IDX_FUENTE);
    luz = 0; blanco = 0; texto_fijo = FALSE; temblor = 0; chispa = 0; cometa = NULL; saltar = FALSE;
    cam_off = 0; cam_cuadro = 0; pro_actual = NULL; chispa_max = 6;
    prev = JOY_readJoypad(JOY_1);                      /* el START que empezó la partida no salta el prólogo */
    empieza(mus_prologo, lista, 1);
    if (prologo()) {
        s16 l = luz;
        saltar = FALSE;
        blanco = 0;
        fundido(l, 0, 12);
    }
    efecto = EF_NADA;
    cam_off = 0;
    PAL_setColors(0, palette_black, 64, DMA);
    SYS_doVBlankProcess();
    texto_fuente_menu(0);
    VDP_clearPlane(BG_A, TRUE); VDP_clearPlane(BG_B, TRUE);
    VDP_setVerticalScroll(BG_B, 0);
    while (JOY_readJoypad(JOY_1) & BUTTON_START) SYS_doVBlankProcess();
}
