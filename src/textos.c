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
    [TX_SALTO]        = { "SALTO", "JUMP" },
    [TX_DISPARO]      = { "DISPARO", "SHOOT" },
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
    [TX_AV_TOMA]      = { "TOMA LISTA C:SUBIR", "PORT READY C:CLIMB" },
    [TX_AV_LEJOS]     = { "CUERPO MUY LEJOS", "BODY TOO FAR" },
};

const char *tx(Texto t) { return TEXTOS[t][idioma]; }

/* estados de SERA: la clave es la que devuelve jugador_nombre_estado (código portable, en español) */
static const char *const ESTADOS[][2] = {
    { "OVERCLOCK", "OVERCLOCK" }, { "BARRIDA", "SLIDE" }, { "ESFERA", "SPHERE" }, { "DESACOPLE", "DETACH" },
    { "CABEZA VUELVE", "HEAD RETURNS" }, { "CABLE EN TOMA", "CABLE IN PORT" }, { "CABEZA DRON", "DRONE HEAD" },
    { "ACOPLE", "DOCKING" }, { "ASCENSO", "CLIMB" }, { "COLGADA", "HANGING" }, { "GOLPE", "HIT" },
    { "APAGADA", "SHUT DOWN" }, { "SALTO GIRO", "SPIN JUMP" }, { "SALTO", "JUMP" }, { "CAIDA", "FALL" },
    { "AGACHADA", "CROUCH" }, { "DERRAPE", "SKID" }, { "GIRA", "TURN" }, { "ATERRIZA", "LAND" },
    { "CORRE", "RUN" }, { "CAMINA", "WALK" }, { "QUIETA", "IDLE" },
};

const char *tx_estado(const char *clave)
{
    if (idioma == IDIOMA_ES) return clave;
    for (u16 i = 0; i < sizeof(ESTADOS) / sizeof(ESTADOS[0]); i++)
        if (!strcmp(ESTADOS[i][0], clave)) return ESTADOS[i][1];
    return clave;
}

/* --- dibujo ------------------------------------------------------------------------------------------------------
 * ASCII va a la fuente de SGDK (TILE_FONT_INDEX). Las letras con tilde están en res/gfx/acentos.png, en este orden:
 * á é í ó ú ñ Á É Í Ó Ú Ñ ¿ ¡ ü Ü */
static u16 idx_acentos;
void texto_acentos(u16 idx) { idx_acentos = idx; }

static const u8 UTF8_C3[] = { 0xA1, 0xA9, 0xAD, 0xB3, 0xBA, 0xB1, 0x81, 0x89, 0x8D, 0x93, 0x9A, 0x91 };

/* lee un carácter de *s y devuelve su tile (o el del espacio si no lo conoce) */
static u16 siguiente(const char **s)
{
    const u8 *p = (const u8 *)*s;
    u8 c = *p++;
    u16 t = TILE_FONT_INDEX;                          /* espacio */
    if (c >= 32 && c < 127) t = TILE_FONT_INDEX + c - 32;
    else if (c == 0xC3) {
        u8 d = *p++;
        for (u16 i = 0; i < sizeof(UTF8_C3); i++) if (UTF8_C3[i] == d) t = idx_acentos + i;
        if (d == 0xBC) t = idx_acentos + 14;
        if (d == 0x9C) t = idx_acentos + 15;
    } else if (c == 0xC2) {
        u8 d = *p++;
        if (d == 0xBF) t = idx_acentos + 12;
        if (d == 0xA1) t = idx_acentos + 13;
    } else while ((*p & 0xC0) == 0x80) p++;          /* otro carácter de varios bytes: un espacio */
    *s = (const char *)p;
    return t;
}

u16 texto(VDPPlane plano, const char *s, u16 x, u16 y, u16 pal, bool prio)
{
    u16 n = 0;
    while (*s) {
        u16 t = siguiente(&s);
        VDP_setTileMapXY(plano, TILE_ATTR_FULL(pal, prio, FALSE, FALSE, t), x + n, y);
        n++;
    }
    return n;
}

u16 texto_largo(const char *s)
{
    u16 n = 0;
    while (*s) { siguiente(&s); n++; }
    return n;
}

void texto_centro(VDPPlane plano, const char *s, u16 y, u16 pal, bool prio)
{
    u16 n = texto_largo(s);
    texto(plano, s, n < 40 ? (40 - n) / 2 : 0, y, pal, prio);
}

void texto_borrar(VDPPlane plano, u16 x, u16 y, u16 n, u16 pal, bool prio)
{
    VDP_fillTileMapRect(plano, TILE_ATTR_FULL(pal, prio, FALSE, FALSE, TILE_FONT_INDEX), x, y, n, 1);
}
