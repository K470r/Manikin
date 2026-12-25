/* Textos del juego en español e inglés. Toda cadena que vea el jugador sale de aquí. */
#include "textos.h"

u8 idioma = IDIOMA_ES;

static const char *const TEXTOS[TX_N][IDIOMAS] = {
    [TX_TITULO]       = { "SERA - MANIKIN", "SERA - MANIKIN" },
    [TX_SUBTITULO]    = { "una IA en un maniquí", "an AI in a mannequin" },
    [TX_EMPEZAR]      = { "EMPEZAR", "START GAME" },
    [TX_OPCIONES]     = { "OPCIONES", "OPTIONS" },
    [TX_IDIOMA]       = { "IDIOMA", "LANGUAGE" },
    [TX_IDIOMA_NOMBRE] = { "ESPAÑOL", "ENGLISH" },
    [TX_BOTONES]      = { "BOTONES", "BUTTONS" },
    [TX_SALTO]        = { "SALTAR", "JUMP" },
    [TX_DISPARO]      = { "CORRER/DISPARAR", "RUN/SHOOT" },
    [TX_HABILIDAD]    = { "HABILIDAD", "ABILITY" },
    [TX_RESTABLECER]  = { "BOTONES DE FÁBRICA", "DEFAULT BUTTONS" },
    [TX_VOLVER]       = { "VOLVER", "BACK" },
    [TX_AYUDA_MOVER]  = { "ARRIBA Y ABAJO: ELEGIR", "UP AND DOWN: SELECT" },
    [TX_AYUDA_IDIOMA] = { "IZQUIERDA Y DERECHA: CAMBIAR", "LEFT AND RIGHT: CHANGE" },
    [TX_AYUDA_BOTON]  = { "PULSA EL BOTÓN NUEVO", "PRESS THE NEW BUTTON" },
    [TX_AYUDA_ELEGIR] = { "A, B O C: ACEPTAR", "A, B OR C: CONFIRM" },
    [TX_AYUDA_SALIR]  = { "START: VOLVER", "START: BACK" },
    [TX_APUNTA]       = { "APUNTA", "AIM" },
    [TX_FRENTE]       = { "FRENTE", "FORWARD" },
    [TX_DIAG_ARR]     = { "DIAG-ARR", "UP-DIAG" },
    [TX_ARRIBA]       = { "ARRIBA", "UP" },
    [TX_DIAG_ABA]     = { "DIAG-ABA", "DOWN-DIAG" },
    [TX_ABAJO]        = { "ABAJO", "DOWN" },
    [TX_AV_EXPUESTO]  = { "CUERPO EXPUESTO", "BODY EXPOSED" },
    [TX_AV_LIMITE]    = { "LÍMITE DE ALCANCE", "OUT OF RANGE" },
    [TX_AV_TOMA]      = { "TOMA LISTA B:SUBIR", "PORT READY B:CLIMB" },
    [TX_AV_LEJOS]     = { "CUERPO MUY LEJOS", "BODY TOO FAR" },
    [TX_PAUSA]        = { "PAUSA", "PAUSE" },
    [TX_MAPA]         = { "MAPA", "MAP" },
    [TX_SERA]         = { "SERA", "SERA" },
    [TX_ZONA1]        = { "ZONA 1: CENTRO COMERCIAL", "ZONE 1: SHOPPING MALL" },
    [TX_SIN_MAPA]     = { "SIN DATOS DE ESTA ZONA", "NO DATA FOR THIS AREA" },
    [TX_AQUI]         = { "SERA", "SERA" },
    [TX_PEDESTAL]     = { "RECARGA", "RECHARGE" },
    [TX_VIDA]         = { "ENERGÍA", "ENERGY" },
    [TX_HABILIDADES]  = { "HABILIDADES (C)", "ABILITIES (C)" },
    [TX_MEJORAS]      = { "MEJORAS", "UPGRADES" },
    [TX_FRAGMENTOS]   = { "FRAGMENTOS", "FRAGMENTS" },
    [TX_BLOQUEADA]    = { "- - - - -", "- - - - -" },
    [TX_AYUDA_PAUSA_MAPA] = { "B ZONA   C SERA   A OPCIONES", "B AREA   C SERA   A OPTIONS" },
    [TX_AYUDA_PAUSA_SERA] = { "B MAPA   C SERA   A OPCIONES", "B MAP   C SERA   A OPTIONS" },
    [TX_AYUDA_PAUSA_JUEGO] = { "START: VOLVER AL JUEGO", "START: BACK TO THE GAME" },
    [TX_HAB_CHISPA]   = { "CHISPA", "SPARK" },
    [TX_HAB_DRON]     = { "CABEZA DRON", "DRONE HEAD" },
    [TX_GUARDIA1]     = { "GUARDIA I", "GUARD I" },
    [TX_GUARDIA2]     = { "GUARDIA II", "GUARD II" },
    [TX_SIN_MEJORAS]  = { "TODAVÍA NINGUNA", "NONE YET" },
    [TX_OB_CHISPA]    = { "CHISPA: A DISPARA", "SPARK: A FIRES" },
    [TX_OB_BARRIDA]   = { "BARRIDA: ABAJO CORRIENDO", "SLIDE: DOWN WHILE RUNNING" },
    [TX_OB_CELDA]     = { "CELDA: MÁS ENERGÍA", "CELL: MORE ENERGY" },
    [TX_OB_FRAGMENTO] = { "FRAGMENTO", "FRAGMENT" },
    [TX_OB_MAPA]      = { "MAPA DEL CENTRO COMERCIAL", "MALL MAP" },
    [TX_OB_GUARDADO]  = { "ENERGÍA LLENA. GUARDADO", "ENERGY FULL. SAVED" },
    [TX_OB_TERMINAL]  = { "PERSIANA DEL SÓTANO ABIERTA", "BASEMENT SHUTTER OPEN" },
    [TX_OB_SALIDA]    = { "SALIDA A LA CIUDAD", "WAY OUT TO THE CITY" },
    [TX_FIN_NIVEL1]   = { "FIN DEL CENTRO COMERCIAL", "END OF THE MALL" },
    [TX_FIN_FRAGMENTOS] = { "FRAGMENTOS DE CÓDIGO", "CODE FRAGMENTS" },
    [TX_FIN_SIGUE]    = { "LA CIUDAD DESTRUIDA, PRÓXIMAMENTE", "THE RUINED CITY, COMING SOON" },
};

/* nombres de las mejoras, en el orden de los bits M_* (core/ajustes.h) */
static const char *const MEJORAS[][2] = {
    { "ADHERENTES", "WALL GRIP" }, { "OVERCLOCK", "OVERCLOCK" }, { "BARRIDA", "SLIDE" }, { "ESFERA", "SPHERE" },
    { "DESACOPLE", "DETACH" }, { "CABLE DATOS", "DATA CABLE" }, { "LASTRE", "BALLAST" },
    { "ENFRIADOR", "COOLANT" }, { "DOBLE SALTO", "DOUBLE JUMP" }, { "CHISPA", "SPARK" },
};
const char *tx_mejora(u16 bit) { return bit < sizeof(MEJORAS) / sizeof(MEJORAS[0]) ? MEJORAS[bit][idioma] : ""; }

const char *tx(Texto t) { return TEXTOS[t][idioma]; }

/* estados de SERA: la clave es la que devuelve jugador_nombre_estado (código portable, en español) */
static const char *const ESTADOS[][2] = {
    { "OVERCLOCK", "OVERCLOCK" }, { "BARRIDA", "SLIDE" }, { "ESFERA", "SPHERE" }, { "DESACOPLE", "DETACH" },
    { "CABEZA VUELVE", "HEAD RETURNS" }, { "CABLE EN TOMA", "CABLE IN PORT" }, { "CABEZA DRON", "DRONE HEAD" },
    { "ACOPLE", "DOCKING" }, { "ASCENSO", "CLIMB" }, { "COLGADA", "HANGING" }, { "GOLPE", "HIT" },
    { "APAGADA", "SHUT DOWN" }, { "SALTO GIRO", "SPIN JUMP" }, { "SALTO", "JUMP" }, { "CAIDA", "FALL" },
    { "AGACHADA", "CROUCH" }, { "DERRAPE", "SKID" }, { "GIRA", "TURN" }, { "ATERRIZA", "LAND" },
    { "CORRE", "RUN" }, { "CAMINA", "WALK" }, { "QUIETA", "IDLE" },
    { "NINGUNA", "NONE" }, { "DRON", "DRONE" },
};

const char *tx_estado(const char *clave)
{
    if (idioma == IDIOMA_ES) return clave;
    for (u16 i = 0; i < sizeof(ESTADOS) / sizeof(ESTADOS[0]); i++)
        if (ESTADOS[i][0][0] == clave[0] && !strcmp(ESTADOS[i][0], clave)) return ESTADOS[i][1];
    return clave;
}

/* --- dibujo ------------------------------------------------------------------------------------------------------
 * ASCII va a la fuente de SGDK (TILE_FONT_INDEX). Las letras con tilde están en res/gfx/acentos.png, en este orden:
 * á é í ó ú ñ Á É Í Ó Ú Ñ ¿ ¡ ü Ü */
static u16 idx_acentos;
void texto_acentos(u16 idx) { idx_acentos = idx; }

static const u8 UTF8_C3[] = { 0xA1, 0xA9, 0xAD, 0xB3, 0xBA, 0xB1, 0x81, 0x89, 0x8D, 0x93, 0x9A, 0x91 };

/* Fuente del menú (res/gfx/fuente_menu.png, tools/menu/menu_res.py): transparente, con contorno negro, en tres colores
 * de la paleta 3 para leerse sobre el fondo del planeta. Mientras está puesta, el argumento pal de las funciones de
 * abajo elige el color: PAL0 blanco (la fila elegida), PAL2 cian (títulos), PAL1 gris (el resto). */
#define MENU_GLIFOS 112                               /* 96 ASCII + 16 con tilde, por color */
static u16 menu_base;                                 /* 0: fuente normal */
void texto_fuente_menu(u16 idx) { menu_base = idx; }

/* lee un carácter de *s y devuelve su glifo: 0-95 ASCII desde el espacio, 96-111 las letras con tilde */
static u16 glifo(const char **s)
{
    const u8 *p = (const u8 *)*s;
    u8 c = *p++;
    u16 g = 0;                                        /* espacio */
    if (c >= 32 && c < 127) g = c - 32;
    else if (c == 0xC3) {
        u8 d = *p++;
        for (u16 i = 0; i < sizeof(UTF8_C3); i++) if (UTF8_C3[i] == d) g = 96 + i;
        if (d == 0xBC) g = 96 + 14;
        if (d == 0x9C) g = 96 + 15;
    } else if (c == 0xC2) {
        u8 d = *p++;
        if (d == 0xBF) g = 96 + 12;
        if (d == 0xA1) g = 96 + 13;
    } else while ((*p & 0xC0) == 0x80) p++;          /* otro carácter de varios bytes: un espacio */
    *s = (const char *)p;
    return g;
}

/* tile y atributo de un glifo con la fuente que esté puesta */
static u16 atributo(u16 g, u16 pal, bool prio)
{
    if (menu_base) {
        u16 v = pal == PAL0 ? 0 : pal == PAL2 ? 1 : 2;
        return TILE_ATTR_FULL(PAL3, prio, FALSE, FALSE, menu_base + v * MENU_GLIFOS + g);
    }
    return TILE_ATTR_FULL(pal, prio, FALSE, FALSE, g < 96 ? TILE_FONT_INDEX + g : idx_acentos + g - 96);
}

u16 texto(VDPPlane plano, const char *s, u16 x, u16 y, u16 pal, bool prio)
{
    u16 n = 0;
    while (*s) {
        VDP_setTileMapXY(plano, atributo(glifo(&s), pal, prio), x + n, y);
        n++;
    }
    return n;
}

u16 texto_fila(u16 *fila, const char *s, u16 pal, bool prio)
{
    u16 *f = fila, a = TILE_ATTR_FULL(pal, prio, FALSE, FALSE, TILE_FONT_INDEX);
    u8 c;
    while ((c = *(const u8 *)s))
        if (c < 127 && !menu_base) { *f++ = a + (c > 32 ? c - 32 : 0); s++; }      /* casi todo: sin pasar por glifo() */
        else *f++ = atributo(glifo(&s), pal, prio);
    return f - fila;
}

u16 texto_largo(const char *s)
{
    u16 n = 0;
    while (*s) { if (*(const u8 *)s < 127) s++; else glifo(&s); n++; }
    return n;
}

void texto_centro(VDPPlane plano, const char *s, u16 y, u16 pal, bool prio)
{
    u16 n = texto_largo(s);
    texto(plano, s, n < 40 ? (40 - n) / 2 : 0, y, pal, prio);
}

void texto_borrar(VDPPlane plano, u16 x, u16 y, u16 n, u16 pal, bool prio)
{
    VDP_fillTileMapRect(plano, atributo(0, pal, prio), x, y, n, 1);
}
