#include <string.h>
/* Pruebas del núcleo en el PC: física de SERA contra la sala de prueba. */
#include <stdio.h>
#include <stdlib.h>
#include "core/mundo.h"
#include "core/partida.h"

static int fallos;
#define CHECK(c, ...) do { if (!(c)) { printf("FALLA %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); fallos++; } } while (0)

static Sala sala;
static Mundo mundo;

static void pasos(Jugador *j, int n, uint8_t b) { for (int i = 0; i < n; i++) jugador_paso(j, &sala, b); }
/* empuja hacia la derecha en el aire hasta tocar la pared (o 30 cuadros) */
static void hasta_pared(Jugador *j) { for (int i = 0; i < 30 && !j->choco; i++) jugador_paso(j, &sala, BTN_DER); }

/* la colisión de una sala larga (en la Genesis la descomprime src/largo.c) */
static const uint8_t *col_larga(int id)
{
    static uint8_t buf[SALAS_N - SALA_L1][20 * 14 * 16];
    int k = id - SALA_L1;
    char ruta[512];
    snprintf(ruta, sizeof ruta, "%s/res/largo/l%d_col.bin", RAIZ, k + 1);
    FILE *f = fopen(ruta, "rb");
    if (!f) return NULL;
    size_t n = fread(buf[k], 1, sizeof buf[k], f);
    fclose(f);
    return n >= (size_t)(salas[id].w / 2) * (salas[id].h / 2) ? buf[k] : NULL;
}

/* cruza la puerta y abre la colisión si la sala es larga, como src/main.c */
static int absi_(int v) { return v < 0 ? -v : v; }

static void cruzar(Mundo *m)
{
    mundo_pasar(m);
    if (sala_es_larga(m->sala_id)) m->sala.bloques = col_larga(m->sala_id);
}

/* la caja revisada punto por punto, como se hacía antes de sala_caja: es la que manda */
static int caja_por_puntos(const Sala *s, int32_t x0, int32_t y0, int32_t x1, int32_t y1)
{
    for (int32_t y = y0; y <= y1; y++) for (int32_t x = x0; x <= x1; x++) if (sala_solida(s, x, y)) return 1;
    return 0;
}

/* Explora una sala jugando con el núcleo, de apoyo en apoyo: desde cada lugar donde SERA queda de pie prueba caminar, dejarse
 * caer y saltar quieta, andando o a la carrera, corrigiendo en el aire de varias formas y con el doble salto. Devuelve las
 * puertas a las que llegó (un bit por puerta) y lo más alto que pisó. Así se comprueba que un paso cerrado no se cruza sin
 * su habilidad por la forma de la sala, aunque el cerrojo falle. */
static uint8_t visto[2048][320];                 /* filas y columnas de 8 px donde ya se paró (explorar) */
static unsigned explorar(uint8_t id, uint16_t mejoras, int abiertas, int px, int py, int *alto)
{
    static Mundo w;
    static struct { int16_t x, y; } cola[20000];
    static const int carrera[] = { 0, 10, 40 };
    int n = 0;
    unsigned llega = 0;
    for (int i = 0; i < 2048; i++) for (int k = 0; k < 320; k++) visto[i][k] = 0;
    aj.mejoras = mejoras;
    mundo_init(&w, id); w.sala.bloques = col_larga(id);
    if (abiertas) w.sala.n_bloq = 0;            /* sin cerrojos: solo cuenta la forma de la sala */
    w.n_obj = 0;
    cola[n].x = px; cola[n++].y = py; visto[py >> 3][px >> 3] = 1;
    *alto = py;
    for (int c = 0; c < n; c++) for (int a = 0; a < 2 * (2 + 3 * 4 * 2); a++) {
        uint8_t d = a & 1 ? BTN_DER : BTN_IZQ, otro = d ^ BTN_DER ^ BTN_IZQ;
        int salto = (a >> 1) - 2, corre = salto >= 0 ? carrera[salto / 8] : 0, aire = salto & 3, doble = salto >> 2 & 1;
        if (salto >= 0 && doble && (!corre || !(mejoras & M_DOBLE))) continue;
        jugador_init(&w.j, cola[c].x, cola[c].y); w.pasar = 0; w.espera = 0;
        mundo_paso(&w, 0);
        int k = 0, sube = 0, listo = 0;
        if (salto < 0) for (; k < (a >> 1 ? 4 : 40) && !w.pasar; k++) mundo_paso(&w, d);            /* camina un poco o un rato */
        for (k = 0; k < corre && !w.pasar; k++) mundo_paso(&w, d | (corre > 10 ? BTN_DISPARO : 0));
        for (k = 0; k < 240 && !w.pasar; k++) {
            uint8_t b = 0;
            if (salto >= 0) {
                b = aire == 0 ? d : aire == 1 ? (k < 14 ? 0 : d) : aire == 2 ? (k < 26 ? d : otro) : (k < 26 ? d : 0);
                if (corre > 10 && (b & d)) b |= BTN_DISPARO;
                if (!doble) b |= BTN_SALTO;
                else if ((!k || w.j.vy < -aj.grav * 2) && !sube) b |= BTN_SALTO;          /* suelta un cuadro y pulsa en lo más alto */
                else if (!sube) sube = 1;
                else b |= BTN_SALTO;
            }
            mundo_paso(&w, b);
            if (w.j.en_suelo && k > 2) { listo = 1; break; }
        }
        for (k = 0; k < 12 && !w.pasar; k++) mundo_paso(&w, 0);                                   /* frena */
        if (w.pasar) { llega |= 1u << (w.pasar - 1); continue; }
        int x = w.j.x / SUB, y = w.j.y / SUB;
        if (!listo || !w.j.en_suelo || visto[y >> 3][x >> 3] || n >= 20000) continue;
        visto[y >> 3][x >> 3] = 1; cola[n].x = (int16_t)x; cola[n++].y = (int16_t)y;
        if (y < *alto) *alto = y;
    }
    return llega;
}

/* ¿algo del jefe le da si camina de x a meta? */
static int peligro_jefe(const Jefe *q, int x, int meta)
{
    for (int i = -1; i < JEFE_BOLAS; i++) {
        const JefeCosa *c = i < 0 ? &q->tele : &q->bola[i];
        if (!c->vida) continue;
        long cx = c->x, cy = c->y; int vy = c->vy, r = i < 0 ? 13 : 5, p = x;
        for (int t = 0; t < 90 && cy < 216 * SUB; t++) {
            cx += c->vx; cy += vy; if (i < 0) vy += 24;
            p += p < meta - 2 ? 2 : p > meta + 2 ? -2 : 0;
            if (cy / SUB > 158 - r && cx / SUB > p - 9 - r && cx / SUB < p + 9 + r) return 1;
        }
    }
    return 0;
}

/* juega contra el jefe: esquiva lo que viene y, si no, busca desde dónde darle a lo que le queda */
static uint8_t bot_jefe(const Mundo *w, int n)
{
    const Jefe *q = &w->jefe; const Jugador *j = &w->j;
    int x = j->x / SUB, b = 0, tiro = n % 14 < 2 ? BTN_DISPARO : 0;
    int salta = 0, meta = 46, recto = 0;
    if (q->rayo == 2 && q->rayo_x > x - 36 && q->rayo_x < x + 4) salta = 1;
    if (q->onda.vida && q->onda.x / SUB < x + 44 && q->onda.x / SUB > x - 12) salta = 1;
    if (q->perdidas & JP_CABEZA) {                              /* la cabeza primero: se alcanza desde el piso */
        if (!(q->perdidas & JP_IZQ)) meta = 96;
        else if (!(q->perdidas & JP_DER)) { meta = 100; recto = 1; }
        else meta = 118;
    }
    if (q->ataque == JA_PUNO && q->ta < PUNO_AVISO + 14 && meta > 60) meta = 50;
    if (!peligro_jefe(q, x, meta)) ; else for (int d = 8; d < 120; d += 8) {     /* el sitio seguro más cercano a donde quiere estar */
        if (meta - d >= 12 && !peligro_jefe(q, x, meta - d)) { meta -= d; break; }
        if (meta + d <= 126 && !peligro_jefe(q, x, meta + d)) { meta += d; break; }
    }
    if (x < meta - 4) b |= BTN_DER; else if (x > meta + 4) b |= BTN_IZQ;
    else { if (j->mira_izq) b |= BTN_DER; b |= tiro; if (!recto && n % 14 < 3) b |= BTN_ARRIBA | BTN_DER; }
    if (recto) { b |= n % 90 < 30 && j->energia ? BTN_SALTO : 0; if (!j->mira_izq) b |= tiro; }
    if (salta || (j->vy < 0 && !j->en_suelo && !recto && (w->t & 31))) b |= BTN_SALTO;
    return (uint8_t)b;
}

/* escribe las pulsaciones de una pelea ganada, una por cuadro, para jugarla en la ROM (tests/jefe.py): entra, espera la escena,
 * pelea (cada tanto se queda quieta un rato, según `descuido`), y al final sale por la puerta */
static void escribe_pelea(const char *ruta, int descuido)
{
    static Mundo w;
    FILE *f = fopen(ruta, "w");
    partida_nueva(&partida); ajustes_defecto(&aj);
    mundo_init(&w, SALA_JEFE_CENTRO);
    for (int n = 0, fin = 0; n < 9000 && !w.pasar && !w.repetir; n++) {
        const Jefe *q = &w.jefe;
        int b = 0;
        if (n >= 30 && q->estado == JE_ESPERA) b = BTN_IZQ;
        else if (q->estado == JE_PELEA) b = descuido && (n / descuido) % 4 == 3 ? 0 : bot_jefe(&w, n);
        else if (q->estado == JE_VENCIDO && ++fin > 150) b = BTN_DER;
        mundo_paso(&w, (uint8_t)b);
        fprintf(f, "%d %d %d\n", b, q->estado, w.jefe.perdidas);
    }
    fclose(f);
}

int main(void)
{
    if (getenv("PELEA")) { escribe_pelea(getenv("PELEA"), atoi(getenv("DESCUIDO") ? getenv("DESCUIDO") : "0")); return 0; }
    Jugador j;
    ajustes_defecto(&aj);
    mundo_init(&mundo, SALA_PRUEBA);
    sala = mundo.sala;
    /* cae y se posa en el piso de abajo (fila 58 -> y = 464) */
    jugador_init(&j, 40, 400);
    for (int i = 0; i < 120; i++) jugador_paso(&j, &sala, 0);
    CHECK(j.en_suelo, "no llegó al suelo");
    CHECK((j.y >> 8) == 464, "pies en %ld, se esperaba 464", (long)(j.y >> 8));

    /* camina y, con A sostenido, corre a velocidad máxima */
    int32_t x0 = j.x;
    for (int i = 0; i < 10; i++) jugador_paso(&j, &sala, BTN_DER);
    CHECK(j.vx == aj.vcamina && j.anim == ANIM_CAMINA, "no camina: vx=%d anim=%d", j.vx, j.anim);
    for (int i = 0; i < 60; i++) jugador_paso(&j, &sala, BTN_DER | BTN_DISPARO);
    CHECK(j.vx == aj.vcorre, "vx=%d", j.vx);
    CHECK(j.x > x0 + 100 * SUB, "avanzó poco: %ld px", (long)((j.x - x0) >> 8));
    CHECK(j.anim == ANIM_CORRE, "anim=%d", j.anim);

    /* salto completo: sube unos 80 px */
    for (int i = 0; i < 30; i++) jugador_paso(&j, &sala, 0);
    int32_t suelo = j.y, alto = j.y;
    jugador_paso(&j, &sala, BTN_SALTO);
    for (int i = 0; i < 80; i++) { jugador_paso(&j, &sala, BTN_SALTO); if (j.y < alto) alto = j.y; }
    int32_t h = (suelo - alto) >> 8;
    CHECK(h >= 96 && h <= 118, "salto de %ld px", (long)h);
    CHECK(j.en_suelo && j.y == suelo, "no volvió al suelo");

    /* un salto normal aterriza suave; una caída más alta que un salto aterriza pesado */
    jugador_paso(&j, &sala, 0);
    {
        int suave = 0, pesado = 0;
        jugador_paso(&j, &sala, BTN_SALTO);
        for (int i = 0; i < 80; i++) { jugador_paso(&j, &sala, BTN_SALTO); suave |= j.anim == ANIM_ATERRIZA_SUAVE; pesado |= j.anim == ANIM_ATERRIZA; }
        CHECK(suave && !pesado, "salto: suave %d, pesado %d", suave, pesado);
        int32_t x = j.x >> 8;
        jugador_init(&j, x, 464 - 160); pesado = 0;
        for (int i = 0; i < 80; i++) { jugador_paso(&j, &sala, 0); pesado |= j.anim == ANIM_ATERRIZA; }
        CHECK(pesado, "no se vio el aterrizaje pesado");
        jugador_init(&j, x, 464);
    }

    /* salto corto: soltar el botón enseguida */
    alto = j.y;
    jugador_paso(&j, &sala, BTN_SALTO);
    for (int i = 0; i < 60; i++) { jugador_paso(&j, &sala, i < 3 ? BTN_SALTO : 0); if (j.y < alto) alto = j.y; }
    CHECK(((suelo - alto) >> 8) < 30, "salto corto de %ld px", (long)((suelo - alto) >> 8));

    /* el bloque del hueco de barrida (x = 560) detiene a SERA de pie */
    jugador_init(&j, 500, 464);
    for (int i = 0; i < 200; i++) jugador_paso(&j, &sala, BTN_DER);
    CHECK((j.x >> 8) + J_ANCHO / 2 <= 560 && (j.x >> 8) > 530, "atravesó el bloque: x=%ld", (long)(j.x >> 8));

    /* la Chispa sale y muere al chocar o al acabarse */
    jugador_init(&j, 100, 464);
    for (int i = 0; i < 5; i++) jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_DISPARO);
    CHECK(j.chispa[0].vida, "no disparó");
    for (int i = 0; i < CHISPA_VIDA + 1; i++) jugador_paso(&j, &sala, 0);
    CHECK(!j.chispa[0].vida, "la chispa no se apagó");

    /* agacharse baja la caja y no camina */
    jugador_init(&j, 100, 464);
    for (int i = 0; i < 5; i++) jugador_paso(&j, &sala, 0);
    for (int i = 0; i < 10; i++) jugador_paso(&j, &sala, BTN_ABAJO);
    CHECK(j.agachado && j.anim == ANIM_AGACHADO, "no se agachó (anim %d)", j.anim);
    jugador_paso(&j, &sala, 0);
    CHECK(!j.agachado, "no se levantó");

    /* apuntar arriba: la chispa sube desde la boca del cañón; en diagonal sube y avanza
       (en x=200, lejos de la plataforma de la fila 50) */
    jugador_init(&j, 200, 464);
    for (int i = 0; i < 5; i++) jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_ARRIBA);
    jugador_paso(&j, &sala, BTN_ARRIBA | BTN_DISPARO);
    CHECK(j.anim == ANIM_APUNTA_ARRIBA, "anim %d", j.anim);
    CHECK(j.chispa[0].vida && j.chispa[0].vy < 0 && j.chispa[0].vx == 0, "chispa arriba mal: vx=%d vy=%d",
          j.chispa[0].vx, j.chispa[0].vy);
    CHECK(j.chispa[0].y < j.y - 40 * SUB, "la chispa no salió por encima de la cabeza");
    for (int i = 0; i < 12; i++) jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_ARRIBA | BTN_DER | BTN_DISPARO);
    { int k = j.chispa[1].vida ? 1 : 0; CHECK(j.chispa[k].vida && j.chispa[k].vy < 0 && j.chispa[k].vx > 0, "chispa diagonal mal: vx=%d vy=%d", j.chispa[k].vx, j.chispa[k].vy); }

    /* animaciones de paso: arrancar, frenar tras correr, despegar y aterrizar */
    {
        int vio_arranca = 0, vio_frena = 0, vio_despega = 0, vio_aterriza = 0, quieto = 0;
        jugador_init(&j, 100, 464); pasos(&j, 20, 0);
        for (int i = 0; i < 8; i++) { jugador_paso(&j, &sala, BTN_DER); vio_arranca |= j.anim == ANIM_ARRANCA; }
        pasos(&j, 60, BTN_DER | BTN_DISPARO);
        for (int i = 0; i < 40; i++) { jugador_paso(&j, &sala, 0); vio_frena |= j.anim == ANIM_FRENA; }
        quieto = j.anim == ANIM_QUIETO;
        for (int i = 0; i < 6; i++) { jugador_paso(&j, &sala, BTN_SALTO); vio_despega |= j.anim == ANIM_DESPEGA; }
        for (int i = 0; i < 60; i++) { jugador_paso(&j, &sala, 0); vio_aterriza |= j.anim == ANIM_ATERRIZA_SUAVE; }
        CHECK(vio_arranca && vio_frena && quieto, "arrancar %d, frenar %d, quieta al final %d", vio_arranca, vio_frena, quieto);
        CHECK(vio_despega && vio_aterriza, "despegar %d, aterrizar %d", vio_despega, vio_aterriza);
        /* disparar corta la animación de paso: el brazo apunta enseguida */
        jugador_init(&j, 100, 464); pasos(&j, 20, 0);
        jugador_paso(&j, &sala, BTN_DER);
        jugador_paso(&j, &sala, BTN_DER | BTN_DISPARO);
        CHECK(j.anim == ANIM_CAMINA_TIRA, "disparar no cortó la animación de paso (anim %d)", j.anim);
    }

    /* pedido de Edwin (29 dic): apuntando, caminando agarra el cañón con las dos manos (CAMINA_*) y corriendo no (CORRE_*).
     * Disparar a toques mientras camina no la pasa ni un cuadro a la pose de correr */
    {
        static const uint8_t dir_[3] = { 0, BTN_ARRIBA, BTN_ABAJO };
        static const uint8_t camina_[3] = { ANIM_CAMINA_APUNTA, ANIM_CAMINA_DIAG_ARR, ANIM_CAMINA_DIAG_ABA };
        static const uint8_t tira_[3] = { ANIM_CAMINA_TIRA, ANIM_CAMINA_TIRA_ARR, ANIM_CAMINA_TIRA_ABA };     /* el culatazo */
        static const uint8_t corre_[3] = { ANIM_CORRE_APUNTA, ANIM_CORRE_DIAG_ARR, ANIM_CORRE_DIAG_ABA };
        static const uint8_t corre_tira_[3] = { ANIM_CORRE_TIRA, ANIM_CORRE_TIRA_ARR, ANIM_CORRE_TIRA_ABA };
        for (int k = 0; k < 3; k++) {
            int mal = 0;
            jugador_init(&j, 100, 464); pasos(&j, 20, 0); pasos(&j, 20, BTN_DER);
            for (int i = 0; i < 40; i++) {
                jugador_paso(&j, &sala, (uint8_t)(BTN_DER | dir_[k] | (i % 12 < 5 ? BTN_DISPARO : 0)));
                mal += j.anim != camina_[k] && j.anim != tira_[k];
            }
            CHECK(!mal, "caminando y disparando (dirección %d): %d cuadros con otra pose (última %d)", k, mal, j.anim);
            jugador_init(&j, 100, 464); pasos(&j, 20, 0); pasos(&j, 50, BTN_DER | BTN_DISPARO);
            jugador_paso(&j, &sala, BTN_DER); jugador_paso(&j, &sala, (uint8_t)(BTN_DER | BTN_DISPARO | dir_[k]));
            CHECK(j.anim == corre_tira_[k], "corriendo y disparando (dirección %d): anim %d", k, j.anim);
            for (int i = 0; i < 4; i++) jugador_paso(&j, &sala, (uint8_t)(BTN_DER | BTN_DISPARO | dir_[k]));
            CHECK(j.anim == corre_[k], "corriendo, después del culatazo (dirección %d): anim %d", k, j.anim);
        }
    }

    /* el culatazo (pedido de Edwin, 29 dic): golpe, vuelta y reposo en cada disparo; la bala sale de la boca en reposo y SERA no
     * se mueve de su sitio. En el aire, también al cortar el salto giratorio */
    {
        static const struct { uint8_t b, a; } tiro_[5] = { { 0, ANIM_APUNTA }, { BTN_ARRIBA, ANIM_APUNTA_ARRIBA }, { BTN_ABAJO, ANIM_AGACHADO_APUNTA },
            { BTN_DER | BTN_ARRIBA, ANIM_CAMINA_DIAG_ARR }, { BTN_DER, ANIM_CAMINA_APUNTA } };
        for (int k = 0; k < 5; k++) {
            int golpe = 0, vuelta = 0;
            jugador_init(&j, 100, 464); pasos(&j, 20, 0); pasos(&j, 12, tiro_[k].b);
            int32_t x = j.x, anda = tiro_[k].b & BTN_DER;
            for (int i = 0; i < 12; i++) {
                jugador_paso(&j, &sala, (uint8_t)(tiro_[k].b | (i ? 0 : BTN_DISPARO)));
                if (!i) {
                    const Chispa *q = &j.chispa[0];
                    int c = anda ? j.cuadro : 0, my = (int)((q->y - q->vy * 3 / 2 - j.y) >> 8);     /* ya dio un paso */
                    CHECK(q->vida && absi_(my - sera_mano[tiro_[k].a][c][1]) <= 3, "culatazo %d: la bala sale a %d", k, my);
                }
                int g = anda ? j.anim >= ANIM_CAMINA_TIRA : j.anim == tiro_[k].a && j.cuadro == 1;
                golpe += g; vuelta += !g && j.anim == tiro_[k].a && j.cuadro == 2 && !anda;
            }
            CHECK(golpe == J_RETRO - 3 && (anda || vuelta == 3) && !j.retro, "culatazo %d: golpe %d, vuelta %d", k, golpe, vuelta);
            CHECK(anda || j.x == x, "culatazo %d: SERA se movió", k);
        }
        jugador_init(&j, 100, 464); pasos(&j, 20, 0); pasos(&j, 20, BTN_DER); pasos(&j, 10, BTN_DER | BTN_SALTO);
        CHECK(j.anim == ANIM_SALTO_GIRO, "no salió girando (anim %d)", j.anim);
        jugador_paso(&j, &sala, BTN_DER | BTN_SALTO | BTN_DISPARO);
        CHECK(!j.en_suelo && j.anim == ANIM_APUNTA && j.cuadro == 1 && j.chispa[0].vida, "disparo en el giro: anim %d, cuadro %d", j.anim, j.cuadro);
    }

    /* salto giratorio (regla del 17 dic): saltar moviéndose, a la carrera o caminando, da vueltas; desde quieta sale
     * sentada; mantener A en el aire no corta el giro, un disparo nuevo sí; un disparo hecho en el suelo justo antes
     * de saltar tampoco lo corta */
    {
        int giro_corriendo = 0, giro_caminando = 0, giro_quieta = 0, cortado = 0, sostenido = 1, tras_tiro = 0;
        jugador_init(&j, 100, 464); pasos(&j, 20, 0);
        pasos(&j, 50, BTN_DER | BTN_DISPARO);
        for (int i = 0; i < 10; i++) {
            jugador_paso(&j, &sala, BTN_DER | BTN_SALTO | BTN_DISPARO);
            giro_corriendo |= j.anim == ANIM_SALTO_GIRO;
            if (i > 2) sostenido &= j.gira_aire && j.anim == ANIM_SALTO_GIRO;
        }
        jugador_paso(&j, &sala, BTN_DER | BTN_SALTO);
        jugador_paso(&j, &sala, BTN_DER | BTN_SALTO | BTN_DISPARO);
        cortado = !j.gira_aire && j.anim != ANIM_SALTO_GIRO;
        pasos(&j, 80, 0);
        jugador_init(&j, 100, 464); pasos(&j, 20, 0);
        pasos(&j, 3, BTN_DER);
        for (int i = 0; i < 10; i++) { jugador_paso(&j, &sala, BTN_DER | BTN_SALTO); giro_caminando |= j.anim == ANIM_SALTO_GIRO; }
        pasos(&j, 80, 0);
        jugador_init(&j, 100, 464); pasos(&j, 40, 0);
        for (int i = 0; i < 10; i++) { jugador_paso(&j, &sala, BTN_SALTO); giro_quieta |= j.anim == ANIM_SALTO_GIRO; }
        pasos(&j, 80, 0);
        jugador_init(&j, 100, 464); pasos(&j, 20, 0);
        pasos(&j, 3, BTN_DER);
        jugador_paso(&j, &sala, BTN_DER | BTN_DISPARO);          /* dispara en el suelo y salta enseguida */
        for (int i = 0; i < 10; i++) { jugador_paso(&j, &sala, BTN_DER | BTN_SALTO); tras_tiro |= j.anim == ANIM_SALTO_GIRO; }
        pasos(&j, 80, 0);
        CHECK(giro_corriendo && giro_caminando && !giro_quieta && cortado && sostenido && tras_tiro,
              "giro corriendo %d, caminando %d, quieta %d, disparo nuevo lo corta %d, A sostenido no %d, tras tiro %d",
              giro_corriendo, giro_caminando, giro_quieta, cortado, sostenido, tras_tiro);
    }

    /* girar: al cambiar de dirección en el suelo se ve la animación de giro */
    jugador_init(&j, 300, 464);
    for (int i = 0; i < 5; i++) jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_IZQ);
    CHECK(j.mira_izq && j.anim == ANIM_GIRA, "no giró (anim %d)", j.anim);

    /* correr: los cuadros de la carrera avanzan con la distancia */
    for (int i = 0; i < 40; i++) jugador_paso(&j, &sala, BTN_IZQ | BTN_DISPARO);
    CHECK(j.anim == ANIM_CORRE, "anim %d", j.anim);

    /* apuntar abajo en el aire: la chispa baja recto */
    jugador_init(&j, 200, 464);
    pasos(&j, 5, 0);
    jugador_paso(&j, &sala, BTN_SALTO);
    pasos(&j, 10, BTN_SALTO);
    jugador_paso(&j, &sala, BTN_SALTO | BTN_ABAJO);
    jugador_paso(&j, &sala, BTN_SALTO | BTN_ABAJO | BTN_DISPARO);
    CHECK(j.anim == ANIM_APUNTA_ABAJO, "no apunta abajo (anim %d)", j.anim);
    { int k = -1; for (int i = 0; i < CHISPA_MAX; i++) if (j.chispa[i].vida) k = i;
      CHECK(k >= 0 && j.chispa[k].vx == 0 && j.chispa[k].vy > 0, "chispa abajo mal"); }

    /* soltar A justo al saltar no corta el impulso: la carrera sigue en el aire */
    {
        jugador_init(&j, 40, 464); pasos(&j, 20, 0);
        pasos(&j, J_ARRANQUE + 30, BTN_DER | BTN_DISPARO);
        CHECK(j.vx == aj.vcorre, "no corre antes del salto: vx=%d", j.vx);
        jugador_paso(&j, &sala, BTN_DER | BTN_SALTO); pasos(&j, 5, BTN_DER | BTN_SALTO);
        CHECK(!j.en_suelo && j.vx == aj.vcorre && j.gira_aire, "perdió la carrera al soltar A: vx=%d", j.vx);
    }
    /* rebote en la pared: entre las columnas (x = 400..447). Solo girando: junto a la pared de la derecha se pulsa
     * izquierda y salto a la vez. El giro se simula (en este hueco no da para echar a correr). */
    {
        /* llega girando a la pared de la derecha: el giro no se corta al tocarla */
        jugador_init(&j, 420, 340);
        pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, 0);   /* sale del suelo (o ya estaba en el aire) */
        j.gira_aire = 1;
        hasta_pared(&j);
        CHECK(j.choco == 1 && j.gira_aire && j.anim == ANIM_SALTO_GIRO, "tocar la pared cortó el giro (choco %d)", j.choco);
        jugador_paso(&j, &sala, BTN_IZQ | BTN_SALTO);
        CHECK(j.vx < 0 && j.vy < 0 && j.mira_izq && j.gira_aire, "rebote mal: vx=%d vy=%d", j.vx, j.vy);
        int32_t yp = j.y;
        pasos(&j, 8, BTN_DER | BTN_SALTO);          /* bloqueo: sigue hacia la izquierda aunque se empuje a la derecha */
        CHECK(j.vx < 0 && j.y < yp, "el bloqueo no funcionó: vx=%d", j.vx);
        CHECK(j.anim == ANIM_SALTO_GIRO, "dejó de girar tras el rebote (anim %d)", j.anim);
    }
    {
        /* casi a la vez: primero el salto y a los 3 cuadros la dirección contraria también vale */
        jugador_init(&j, 420, 340); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, 0);
        j.gira_aire = 1; hasta_pared(&j);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(j.vy > 0, "rebotó solo con el salto: vy=%d", j.vy);
        jugador_paso(&j, &sala, BTN_SALTO | BTN_IZQ);
        CHECK(j.vx < 0 && j.vy < 0, "no rebotó con la dirección justo después del salto: vx=%d vy=%d", j.vx, j.vy);
    }
    {
        /* demasiado separados (más de J_REBOTE_VENT cuadros) no vale */
        jugador_init(&j, 420, 340); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, 0);
        j.gira_aire = 1; hasta_pared(&j);
        for (int i = 0; i < J_REBOTE_VENT + 3; i++) jugador_paso(&j, &sala, BTN_SALTO);
        jugador_paso(&j, &sala, BTN_SALTO | BTN_IZQ);
        CHECK(!(j.vx < 0 && j.vy < 0), "rebotó con el salto pulsado hace mucho");
    }
    {
        /* sin girar (salto normal) no rebota, y ya no se pega a la pared */
        jugador_init(&j, 420, 340); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, 0);
        j.gira_aire = 0; hasta_pared(&j);
        CHECK(j.vy > 0, "se quedó pegada: vy=%d", j.vy);
        jugador_paso(&j, &sala, BTN_IZQ | BTN_SALTO);
        CHECK(!(j.vy < 0), "rebotó sin girar: vy=%d", j.vy);
    }
    {
        /* sin la mejora no rebota */
        aj.mejoras &= ~M_ADHERENTES;
        jugador_init(&j, 420, 340); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO); jugador_paso(&j, &sala, 0);
        j.gira_aire = 1; hasta_pared(&j);
        jugador_paso(&j, &sala, BTN_IZQ | BTN_SALTO);
        CHECK(!(j.vy < 0), "rebotó sin la mejora");
        aj.mejoras = M_TODAS;
    }

    {
        /* doble salto: solo girando y justo al empezar a caer; uno por salto */
        int16_t g = aj.grav;
        jugador_init(&j, 100, 464); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        j.gira_aire = 1;
        int guarda = 0;
        while (j.vy < -g * (J_DOBLE_ANTES + 2) && guarda++ < 200) jugador_paso(&j, &sala, BTN_SALTO);
        jugador_paso(&j, &sala, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(j.vy < 0, "pulsar antes de tiempo dio doble salto");
        jugador_init(&j, 100, 464); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        j.gira_aire = 1;
        guarda = 0;
        while (j.vy < 0 && guarda++ < 200) jugador_paso(&j, &sala, BTN_SALTO);
        int32_t yc = j.y;
        jugador_paso(&j, &sala, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(j.vy < -g * 20 && j.doble_usado, "no hubo doble salto al empezar a caer: vy=%d", j.vy);
        guarda = 0;
        while (j.vy < 0 && guarda++ < 200) jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(yc - j.y > 60 * SUB, "doble salto corto: %ld px", (long)((yc - j.y) >> 8));
        jugador_paso(&j, &sala, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(j.vy >= 0, "tercer salto en el aire");
        /* sin girar no hay doble salto */
        jugador_init(&j, 100, 464); pasos(&j, 3, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        j.gira_aire = 0;
        guarda = 0;
        while (j.vy < 0 && guarda++ < 200) jugador_paso(&j, &sala, BTN_SALTO);
        jugador_paso(&j, &sala, 0);
        jugador_paso(&j, &sala, BTN_SALTO);
        CHECK(j.vy >= 0, "doble salto sin girar");
    }

    /* correr: solo con A sostenido; caminando nunca sale el overclock */
    jugador_init(&j, 100, 464);
    pasos(&j, 5, 0);
    pasos(&j, 60, BTN_DER);
    CHECK(j.vx <= aj.vcamina && j.estado == E_NORMAL, "sin A no debería correr (vx %d)", j.vx);
    /* overclock: sale solo tras correr J_TURBO cuadros con A sostenido; avanza muy rápido y vuelve a correr */
    jugador_init(&j, 100, 464);
    pasos(&j, 5, 0);
    int guarda_t = 0;
    while (j.estado != E_DASH && guarda_t++ < J_TURBO + 40) jugador_paso(&j, &sala, BTN_DER | BTN_DISPARO);
    CHECK(j.estado == E_DASH && guarda_t >= J_TURBO, "el turbo no dio overclock (estado %d, %d cuadros)", j.estado, guarda_t);
    int32_t xd = j.x;
    pasos(&j, 5, BTN_DER | BTN_DISPARO);
    CHECK(j.anim == ANIM_DASH, "no se ve el overclock");
    pasos(&j, J_DASH_T, BTN_DER | BTN_DISPARO);
    CHECK(j.estado == E_NORMAL && (j.x - xd > 60 * SUB || j.choco), "overclock corto: %ld px", (long)((j.x - xd) >> 8));

    /* C cambia de habilidad: NINGUNA -> DRON -> NINGUNA; con DRON, A no dispara */
    jugador_init(&j, 100, 464); pasos(&j, 3, 0);
    jugador_paso(&j, &sala, BTN_ESP);
    CHECK(j.habilidad == HAB_DRON, "C no eligió el dron");
    jugador_paso(&j, &sala, 0); jugador_paso(&j, &sala, BTN_ESP);
    CHECK(j.habilidad == HAB_NINGUNA, "C no volvió a NINGUNA");

    /* barrida: abajo mientras corre pasa bajo el bloque de x = 560..671 (hueco de 24 px) */
    jugador_init(&j, 470, 464);
    pasos(&j, 5, 0);
    pasos(&j, J_ARRANQUE + 2, BTN_DER | BTN_DISPARO);
    jugador_paso(&j, &sala, BTN_DER | BTN_DISPARO | BTN_ABAJO);
    CHECK(j.estado == E_BARRIDA && jugador_alto(&j) == J_ALTO_BAR, "no barre");
    pasos(&j, 120, 0);
    CHECK((j.x >> 8) > 672 && j.estado == E_NORMAL, "no cruzó el hueco de barrida: x=%ld estado %d", (long)(j.x >> 8), j.estado);

    /* esfera: dos toques de abajo; cruza el hueco de 16 px (x = 720..815); arriba la abre */
    jugador_init(&j, 690, 464);
    pasos(&j, 5, 0);
    jugador_paso(&j, &sala, BTN_ABAJO); jugador_paso(&j, &sala, 0); jugador_paso(&j, &sala, BTN_ABAJO);
    CHECK(j.estado == E_BOLA && j.anim == ANIM_BOLA, "no se cerró la esfera (estado %d)", j.estado);
    pasos(&j, 120, BTN_DER);
    CHECK((j.x >> 8) > 816, "la esfera no cruzó: x=%ld", (long)(j.x >> 8));
    jugador_paso(&j, &sala, BTN_ARRIBA);
    CHECK(j.estado == E_NORMAL, "no se abrió la esfera");
    jugador_init(&j, 760, 464);                   /* dentro del hueco no se abre */
    j.estado = E_BOLA; pasos(&j, 3, 0); jugador_paso(&j, &sala, BTN_ARRIBA);
    CHECK(j.estado == E_BOLA, "se abrió dentro del hueco");

    /* cabeza dron: C la elige y A la suelta; vuela, tiene alcance, la barra baja; A o C la traen de vuelta */
    jugador_init(&j, 200, 464);
    pasos(&j, 5, 0);
    aj.guardia = 0;
    jugador_paso(&j, &sala, BTN_ESP); jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_DISPARO);
    CHECK(j.estado == E_DESACOPLE, "no se soltó la cabeza");
    pasos(&j, J_DESACOPLE_T + 1, 0);
    CHECK(j.estado == E_SOLO && j.dron.activo && j.anim == ANIM_INERTE, "no quedó el cuerpo solo (estado %d)", j.estado);
    uint16_t b0 = j.barra;
    pasos(&j, 120, BTN_DER);
    CHECK(j.barra < b0 && j.barra > 0, "la barra no baja");
    { int32_t dx = (j.dron.x - j.x) >> 8; CHECK(dx > 80 && dx <= 129, "alcance del dron: %ld", (long)dx); }
    CHECK(j.x >> 8 == 200, "el cuerpo se movió");
    jugador_paso(&j, &sala, BTN_ESP);
    pasos(&j, 60, 0);
    CHECK(j.estado == E_NORMAL && !j.dron.activo, "la cabeza no volvió (estado %d)", j.estado);
    /* si la barra se vacía, vuelve sola y el cuerpo pierde energía */
    jugador_paso(&j, &sala, BTN_DISPARO);
    pasos(&j, J_DESACOPLE_T + 1, 0);
    pasos(&j, aj.autonomia + 60, 0);
    CHECK(j.estado == E_NORMAL && j.energia == ENERGIA_MAX - 20, "barra vacía: estado %d energía %d", j.estado, j.energia);
    /* Guardia alarga la barra y el alcance */
    aj.guardia = 2;
    jugador_paso(&j, &sala, BTN_DISPARO);
    pasos(&j, J_DESACOPLE_T + 1, 0);
    CHECK(j.barra_max == aj.autonomia * 7 / 2 && j.alcance == 400, "guardia II: barra %d alcance %d", j.barra_max, j.alcance);
    jugador_paso(&j, &sala, BTN_ESP); pasos(&j, 60, 0);

    /* cable de datos: la cabeza se engancha a la toma, el cuerpo sube, queda colgada y avanza por el riel */
    jugador_init(&j, 940, 464);
    pasos(&j, 5, 0);
    jugador_paso(&j, &sala, BTN_ESP); jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_DISPARO);
    pasos(&j, J_DESACOPLE_T + 1, 0);
    for (int i = 0; i < 200 && !j.dron.conectado; i++) {
        int32_t dx = sala.toma_x - (j.dron.x >> 8);
        jugador_paso(&j, &sala, BTN_ARRIBA | (dx > 2 ? BTN_DER : dx < -2 ? BTN_IZQ : 0));
    }
    CHECK(j.dron.conectado, "la cabeza no se enganchó: dron en %ld,%ld", (long)(j.dron.x >> 8), (long)(j.dron.y >> 8));
    jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_SALTO);
    CHECK(j.estado == E_ASCENSO, "no sube por el cable (estado %d)", j.estado);
    pasos(&j, 120, 0);
    CHECK(j.estado == E_COLGADO && (j.x >> 8) == sala.toma_x && !j.dron.activo, "no quedó colgada (estado %d)", j.estado);
    pasos(&j, 300, BTN_DER);
    CHECK((j.x >> 8) == sala.riel_x1, "el riel no llega al final: x=%ld", (long)(j.x >> 8));
    jugador_paso(&j, &sala, BTN_ABAJO);
    pasos(&j, 120, 0);
    CHECK(j.estado == E_NORMAL && j.en_suelo, "no se soltó del riel");

    /* daño: el rastreador golpea, empuja y deja invulnerable; Guardia II dispara sola */
    aj.guardia = 0;
    mundo_init(&mundo, SALA_PRUEBA);
    mundo.j.x = 470 * SUB; mundo.j.y = 464 * SUB + 0xFF; mundo.j.en_suelo = 1;
    { int golpe = 0; for (int i = 0; i < 120 && !golpe; i++) { mundo_paso(&mundo, 0); golpe = mundo.j.estado == E_GOLPE; }
      CHECK(golpe && mundo.j.energia == ENERGIA_MAX - 12 && mundo.j.invuln, "el rastreador no golpeó (energía %d)", mundo.j.energia); }
    for (int i = 0; i < 120; i++) mundo_paso(&mundo, 0);
    aj.guardia = 2;
    mundo_init(&mundo, SALA_PRUEBA);
    mundo.j.x = 400 * SUB; mundo.j.y = 464 * SUB + 0xFF;
    for (int i = 0; i < 5; i++) mundo_paso(&mundo, 0);
    mundo_paso(&mundo, BTN_ESP); mundo_paso(&mundo, 0); mundo_paso(&mundo, BTN_DISPARO);
    for (int i = 0; i < 200 && mundo.ras.vida; i++) mundo_paso(&mundo, BTN_IZQ);
    CHECK(!mundo.ras.vida, "Guardia II no rompió al rastreador");
    aj.guardia = 0;

    /* piso eléctrico: quema */
    mundo_init(&mundo, SALA_PRUEBA);
    mundo.con_rastreador = 0;
    mundo.j.x = 1000 * SUB; mundo.j.y = 440 * SUB;
    for (int i = 0; i < 30; i++) mundo_paso(&mundo, 0);
    CHECK(mundo.j.energia < ENERGIA_MAX, "el piso eléctrico no quema");

    /* sin energía se apaga y reinicia en el punto de partida */
    mundo_init(&mundo, SALA_PRUEBA);
    mundo.j.energia = 5; mundo.j.x = 1000 * SUB; mundo.j.y = 440 * SUB;
    for (int i = 0; i < 30; i++) mundo_paso(&mundo, 0);
    CHECK(mundo.j.estado == E_APAGADO, "no se apagó (estado %d, energía %d)", mundo.j.estado, mundo.j.energia);
    for (int i = 0; i < J_APAGADO_T + 5; i++) mundo_paso(&mundo, 0);
    CHECK(mundo.j.estado == E_NORMAL && mundo.j.energia == ENERGIA_MAX && (mundo.j.x >> 8) == 64, "no reinició");

    /* blancos: tres chispas rompen el del piso y reaparece */
    mundo_init(&mundo, SALA_PRUEBA);
    mundo.con_rastreador = 0;
    mundo.j.x = 120 * SUB; mundo.j.y = 464 * SUB + 0xFF;
    for (int i = 0; i < 5; i++) mundo_paso(&mundo, 0);
    for (int i = 0; i < 6; i++) { mundo_paso(&mundo, BTN_ABAJO | BTN_DISPARO); for (int k = 0; k < 14; k++) mundo_paso(&mundo, BTN_ABAJO); }
    CHECK(!mundo.blanco[0].vida, "el blanco no se rompió (vida %d)", mundo.blanco[0].vida);
    for (int i = 0; i < 130; i++) mundo_paso(&mundo, 0);
    CHECK(mundo.blanco[0].vida == 3, "el blanco no reapareció");

    /* agua sin Lastre: camina más lento y salta más bajo; con Lastre se mueve normal */
    {
        static Mundo w;
        ajustes_defecto(&aj);
        mundo_init(&w, SALA_LIQUIDOS);
        Jugador *q = &w.j;
        q->x = 360 * SUB; q->y = 300 * SUB;
        for (int i = 0; i < 90; i++) mundo_paso(&w, 0);
        CHECK(q->en_suelo && (q->y >> 8) == 432, "no llegó al fondo de la pileta (y %ld)", (long)(q->y >> 8));
        CHECK(q->medio == LIQ_AGUA && q->lento, "no está en el agua (medio %d)", q->medio);
        for (int i = 0; i < 12; i++) mundo_paso(&w, BTN_DER);
        CHECK(q->vx > 0 && q->vx < aj.vcamina * 6 / 10, "en el agua camina a %d", q->vx);
        for (int i = 0; i < 20; i++) mundo_paso(&w, 0);
        int32_t y0 = q->y, alto = q->y;
        int caida = 0;
        mundo_paso(&w, BTN_SALTO);
        for (int i = 0; i < 120; i++) {
            mundo_paso(&w, BTN_SALTO);
            if (q->y < alto) alto = q->y;
            if (q->vy > caida) caida = q->vy;
        }
        int32_t h = (y0 - alto) >> 8;
        CHECK(h >= 60 && h <= 90, "salto en el agua de %ld px (afuera ~107)", (long)h);
        CHECK(caida <= AGUA_CAIDA, "cae a %d en el agua", caida);
        aj.mejoras |= M_LASTRE;
        for (int i = 0; i < 12; i++) mundo_paso(&w, BTN_IZQ);
        CHECK(!q->lento && q->vx == -aj.vcamina, "con Lastre camina a %d", q->vx);
        aj.mejoras &= ~M_LASTRE;
        /* sale de la pileta por la escalera de la derecha (escalones de 32 px); sin doble salto, que ahora saldría en
         * cada salto caminando y lo sacaría por arriba */
        aj.mejoras &= ~M_DOBLE;
        q->x = 430 * SUB; q->y = 432 * SUB; q->vx = 0;
        for (int i = 0; i < 300; i++) mundo_paso(&w, (i % 40) < 2 ? BTN_DER | BTN_SALTO : (i % 40) < 30 ? BTN_DER | BTN_SALTO : BTN_DER);
        CHECK((q->y >> 8) <= 240, "no salió de la pileta (x %ld, y %ld)", (long)(q->x >> 8), (long)(q->y >> 8));
        aj.mejoras |= M_DOBLE;
    }

    /* magma sin Refrigerante: frena y quema; se puede salir de la fosa saltando */
    {
        static Mundo w;
        ajustes_defecto(&aj);
        mundo_init(&w, SALA_LIQUIDOS);
        Jugador *q = &w.j;
        q->x = 790 * SUB; q->y = 264 * SUB;
        for (int i = 0; i < 100; i++) mundo_paso(&w, 0);
        CHECK(q->medio == LIQ_MAGMA && q->lento, "no está en el magma (medio %d)", q->medio);
        CHECK(q->energia < ENERGIA_MAX - 15 && q->energia > ENERGIA_MAX - 25, "energía en el magma: %d", q->energia);
        q->x = 845 * SUB; q->energia = ENERGIA_MAX;
        for (int i = 0; i < 90; i++) mundo_paso(&w, BTN_DER | BTN_SALTO);
        CHECK((q->y >> 8) == 224 && (q->x >> 8) > 864, "no salió de la fosa (x %ld, y %ld)", (long)(q->x >> 8), (long)(q->y >> 8));
        aj.mejoras |= M_REFRIG;
        q->x = 790 * SUB; q->y = 264 * SUB; q->energia = ENERGIA_MAX;
        for (int i = 0; i < 100; i++) mundo_paso(&w, 0);
        CHECK(q->energia == ENERGIA_MAX && !q->lento, "con Refrigerante el magma dañó o frenó");
        aj.mejoras &= ~M_REFRIG;
    }

    /* nivel 1: de la bodega de recarga se sale a la derecha al piso de ventas y de ahí al atrio; las puertas de la
       luz están cerradas hasta vencer al jefe y las de una vía se abren al pasar */
    {
        static Mundo w;
        partida_nueva(&partida);
        mundo_init(&w, SALA_N1_BODEGA);
        Jugador *q = &w.j;
        for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
        CHECK(q->en_suelo, "en la bodega no llega al piso");
        int n;
        for (n = 0; n < 900 && !w.pasar; n++) mundo_paso(&w, BTN_DER | BTN_DISPARO | ((n & 63) < 30 ? BTN_SALTO : 0));
        CHECK(w.pasar, "no salió de la bodega por la derecha (x %ld)", (long)(q->x >> 8));
        cruzar(&w);
        CHECK(w.sala_id == SALA_VENTAS_L, "llegó a la sala %d", w.sala_id);
        CHECK((q->x >> 8) < 40 && q->energia == ENERGIA_MAX, "llegada al piso de ventas: x %ld", (long)(q->x >> 8));
        for (n = 0; n < 3000 && !w.pasar; n++) mundo_paso(&w, BTN_DER | (n % 60 < 26 ? BTN_SALTO : 0));
        if (!(w.pasar && w.sala.puertas[w.pasar - 1].destino == SALA_ATRIO_L))
            printf("ventas: x %ld y %ld estado %d pasar %d vx %d arr %d n %d\n", (long)(q->x >> 8), (long)(q->y >> 8), q->estado, w.pasar, q->vx, q->arranque, n);
        CHECK(w.pasar && w.sala.puertas[w.pasar - 1].destino == SALA_ATRIO_L, "no llegó a la puerta del atrio");
        cruzar(&w);
        CHECK(w.sala_id == SALA_ATRIO_L, "llegó a la sala %d", w.sala_id);
        for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
        CHECK(q->en_suelo && (q->y >> 8) == 1096, "en el atrio no quedó en la planta baja (y %ld)", (long)(q->y >> 8));
        /* la escotilla del sótano (a la rampa) es de la luz: cerrada */
        int cerradas = 0;
        for (int i = 0; i < w.sala.n_puertas; i++)
            if (w.sala.puertas[i].cerrojo == CERR_LUZ) cerradas += mundo_puerta_cerrada(&w, i);
        CHECK(cerradas == 1 && w.sala.n_bloq >= 1, "atrio: %d puertas de luz cerradas, %d bloqueos", cerradas, w.sala.n_bloq);
        partida.jefe1 = 1; mundo_bloqueos(&w);
        CHECK(!mundo_puerta_cerrada(&w, 7), "tras el jefe la escotilla sigue cerrada");
        /* una vía: de la ferretería a la escalera; desde la escalera no se abre hasta pasar */
        mundo_init(&w, SALA_ESCALERA_L);
        int una = -1;
        for (int i = 0; i < w.sala.n_puertas; i++) if (w.sala.puertas[i].destino == SALA_FERRETERIA_L) una = i;
        CHECK(una >= 0 && mundo_puerta_cerrada(&w, una), "la puerta de la escalera a la ferretería no está cerrada");
        mundo_init(&w, SALA_FERRETERIA_L);
        for (int i = 0; i < w.sala.n_puertas; i++) if (w.sala.puertas[i].destino == SALA_ESCALERA_L) w.pasar = i + 1;
        cruzar(&w);
        CHECK(w.sala_id == SALA_ESCALERA_L && !mundo_puerta_cerrada(&w, una), "pasó y la una vía siguió cerrada");
        w.n_obj = 0;                                    /* aquí se mira la puerta, no a los roedores */
        for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
        CHECK(q->en_suelo && (q->y >> 8) == 872, "en la escalera no quedó en el descanso (y %ld)", (long)(q->y >> 8));
        /* sin la Chispa no dispara */
        aj.mejoras &= ~M_CHISPA;
        for (int i = 0; i < 20; i++) mundo_paso(&w, i == 2 ? BTN_DISPARO : 0);
        CHECK(!q->chispa[0].vida, "disparó sin la Chispa");
        aj.mejoras |= M_CHISPA;
    }

    /* nivel 1: objetos y enemigos (src/core/objetos.c) */
    {
        static Mundo w;
        uint16_t mej = aj.mejoras;
        partida_nueva(&partida);
        /* fragmento 1 al fondo del ducto: al tocarlo queda en la partida y no vuelve a salir */
        mundo_init(&w, SALA_N1_DUCTO);
        int f = -1;
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_FRAGMENTO) f = i;
        CHECK(f >= 0, "el ducto no tiene fragmento");
        if (f >= 0) {
            w.j.x = w.obj[f].x; w.j.y = w.obj[f].y;
            mundo_paso(&w, 0);
            CHECK(partida.fragmentos & 1, "tocó el fragmento 1 y no lo tomó");
            CHECK(w.aviso_obj == OAV_FRAGMENTO && w.aviso_n == 1 && w.aviso_t, "no avisó el fragmento");
            mundo_init(&w, SALA_N1_DUCTO);
            int otra = 0;
            for (int i = 0; i < w.n_obj; i++) otra |= w.obj[i].tipo == COSA_FRAGMENTO;
            CHECK(!otra, "el fragmento volvió a salir");
        }
        /* la Chispa de electrónica: da la mejora y entra el rastreador de la alarma */
        aj.mejoras = 0;
        mundo_init(&w, SALA_N1_ELECTRONICA);
        int c = -1, r = -1;
        for (int i = 0; i < w.n_obj; i++) {
            if (w.obj[i].tipo == COSA_CHISPA) c = i;
            if (w.obj[i].tipo == COSA_RASTREADOR) r = i;
        }
        CHECK(c >= 0 && r >= 0 && !w.obj[r].activo, "electrónica: falta la Chispa o el rastreador ya está");
        if (c >= 0 && r >= 0) {
            w.j.x = w.obj[c].x; w.j.y = w.obj[c].y;
            mundo_paso(&w, 0);
            CHECK((aj.mejoras & M_CHISPA) && w.obj[r].activo && w.alarma, "la Chispa no dio la mejora o no entró el rastreador");
        }
        /* los voladores, los roedores y el terrestre hacen la misma ronda esté donde esté SERA; el maniquí y el soldado van por ella */
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++) {
            static int32_t rx[900], ry[900];
            mundo_init(&w, s);
            for (int i = 0, n_obj = w.n_obj; i < n_obj; i++) {
                int tipo = 0, x0 = 0, x1 = 0, distinto = 0, fuera = 0, vueltas = 0, ida[2][2] = { { 9999, 0 }, { 9999, 0 } };
                for (int caso = 0; caso < 4; caso++) {              /* lejos, pegada por la izquierda, por la derecha, y plantada en medio de su camino */
                    mundo_init(&w, s); if (sala_es_larga(s)) w.sala.bloques = col_larga(s);
                    w.obj[0] = w.obj[i]; w.n_obj = 1;
                    Obj *o = &w.obj[0]; tipo = o->tipo; o->activo = 1; o->extra = 0;
                    if (tipo != COSA_RASTREADOR && tipo != COSA_ROEDOR && tipo != COSA_TERRESTRE) break;
                    x0 = o->x0; x1 = o->x1;
                    int dir = o->dir;
                    for (int n = 0; n < 900; n++) {
                        w.j.estado = E_NORMAL; w.j.energia = 90; w.pasar = 0;
                        w.j.x = o->x + (caso == 0 ? 390 : caso == 1 ? -70 : 70) * SUB; w.j.y = o->y;
                        if (caso == 3) w.j.x = (x0 + x1) / 2 * SUB;
                        objetos_paso(&w); w.t++;
                        int x = o->x / SUB;
                        if (caso == 0) { rx[n] = o->x; ry[n] = o->y; }
                        else if (caso < 3 && tipo != COSA_TERRESTRE && (rx[n] != o->x || ry[n] != o->y)) distinto = 1;
                        if (x < x0 - 4 || x > x1 + 4) fuera = 1;
                        if (caso == 0 || caso == 3) { int *q = ida[caso == 3]; if (x < q[0]) q[0] = x; if (x > q[1]) q[1] = x; }
                        if (o->dir != dir) { vueltas++; dir = o->dir; }
                    }
                }
                if (tipo != COSA_RASTREADOR && tipo != COSA_ROEDOR && tipo != COSA_TERRESTRE) continue;
                CHECK(absi_(ida[0][0] - ida[1][0]) < 5 && absi_(ida[0][1] - ida[1][1]) < 5, "sala %d, enemigo %d: con SERA en medio va de %d a %d, no de %d a %d", s, tipo, ida[1][0], ida[1][1], ida[0][0], ida[0][1]);
                CHECK(!distinto && !fuera && vueltas >= 6, "sala %d, enemigo %d: %s%s, %d vueltas", s, tipo, distinto ? "cambia de camino por SERA " : "", fuera ? "se sale de su ronda" : "", vueltas);
            }
        }
        mundo_init(&w, SALA_N1_ESTACIONAMIENTO);
        for (int lado = -1; lado <= 1; lado += 2) {                 /* el soldado: de 210 px se acerca, y guarda distancia */
            mundo_init(&w, SALA_N1_ESTACIONAMIENTO);
            int sol = 0;
            while (w.obj[sol].tipo != COSA_SOLDADO) sol++;
            w.obj[0] = w.obj[sol]; w.n_obj = 1; w.obj[0].dir = lado; w.obj[0].x = 560 * SUB;      /* sin autos cerca */
            int32_t jx = w.obj[0].x + lado * 210 * SUB, jy = w.obj[0].y;
            for (int n = 0; n < 700; n++) { w.j.estado = E_NORMAL; w.j.energia = 90; w.j.x = jx; w.j.y = jy; objetos_paso(&w); w.t++; }
            int d = absi_((int)((w.obj[0].x - jx) / SUB));
            CHECK(d >= 80 && d < 100, "el soldado no va por SERA: quedó a %d px", d);
        }
        /* el soldado dispara si ve a SERA, y el tiro le quita energía */
        aj.mejoras = mej;
        mundo_init(&w, SALA_N1_ESTACIONAMIENTO);
        int sol = -1;
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_SOLDADO) { sol = i; break; }
        CHECK(sol >= 0, "el estacionamiento no tiene soldados");
        if (sol >= 0) {
            w.j.x = w.obj[sol].x + 150 * SUB; w.j.y = w.obj[sol].y; w.j.x0 = w.j.x; w.j.y0 = w.j.y;
            uint8_t e0 = w.j.energia; int tiros = 0;
            for (int i = 0; i < 240; i++) { mundo_paso(&w, 0); for (int k = 0; k < TIRO_MAX; k++) tiros += w.tiro[k].vida == 149; }
            CHECK(tiros >= 3 && w.j.energia < e0, "el soldado no disparó (%d tiros) o no hizo daño (%d -> %d)", tiros, e0, w.j.energia);
            /* tres disparos de la Chispa no lo tumban; ocho sí */
            mundo_init(&w, SALA_N1_ESTACIONAMIENTO);
            for (int k = 0; k < 8; k++) {
                w.j.chispa[0].vida = 10; w.j.chispa[0].x = w.obj[sol].x; w.j.chispa[0].y = w.obj[sol].y - 40 * SUB;
                w.j.x = w.obj[sol].x + 300 * SUB;
                mundo_paso(&w, 0);
                if (k == 2) CHECK(w.obj[sol].activo && w.obj[sol].vida == 5, "soldado tras 3 disparos: vida %d", w.obj[sol].vida);
            }
            for (int i = 0; i < 30; i++) mundo_paso(&w, 0);
            CHECK(!w.obj[sol].activo || w.obj[sol].tipo != COSA_SOLDADO, "ocho disparos no tumbaron al soldado");
        }
        /* el maniquí torpe: al chocar con algo se queda parado antes de darse vuelta */
        mundo_init(&w, SALA_N1_JUGUETES);
        int man = -1;
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_MANIQUI) { man = i; break; }
        CHECK(man >= 0, "juguetes sin maniquí");
        if (man >= 0) {
            int paradas = 0;                    /* SERA apagada: el maniquí no la ve */
            for (int i = 0; i < 1500; i++) {
                w.j.estado = E_APAGADO; w.j.t_estado = 0; w.j.x = w.obj[man].x;
                mundo_paso(&w, 0); paradas += w.obj[man].estado == 1 && w.obj[man].t == 1;
            }
            CHECK(paradas >= 1, "el maniquí nunca se detuvo al chocar");
        }
        /* piso de ventas largo: en la primera pasada no hay maniquíes; con la Chispa hay dos, quietos hasta que SERA se acerca */
        aj.mejoras = 0;
        mundo_init(&w, SALA_VENTAS_L); w.sala.bloques = col_larga(SALA_VENTAS_L);
        for (int i = 0; i < w.n_obj; i++) CHECK(w.obj[i].tipo != COSA_MANIQUI, "ventas: hay maniquíes sin tener la Chispa");
        aj.mejoras = M_CHISPA;
        mundo_init(&w, SALA_VENTAS_L); w.sala.bloques = col_larga(SALA_VENTAS_L);
        int cuantos = 0; man = -1;
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_MANIQUI) { cuantos++; if (man < 0) man = i; }
        CHECK(cuantos == 2, "ventas con la Chispa: %d maniquíes, no 2", cuantos);
        if (man >= 0) {
            int32_t x0 = w.obj[man].x;
            for (int i = 0; i < 300; i++) mundo_paso(&w, 0);
            CHECK(w.obj[man].x == x0 && w.obj[man].estado == 7, "el maniquí de ventas se movió sin que SERA estuviera cerca");
            for (int k = 0; k < 2; k++) CHECK(!sala_solida(&w.sala, a_px(w.obj[man + k].x), a_px(w.obj[man + k].y) - 30) && sala_solida(&w.sala, a_px(w.obj[man + k].x), a_px(w.obj[man + k].y)), "el maniquí %d no está de pie en el piso", k);
            w.j.x = x0 - 100 * SUB; w.j.y = w.obj[man].y;
            uint8_t e0 = w.j.energia;
            for (int i = 0; i < 240; i++) mundo_paso(&w, 0);
            CHECK(w.obj[man].x != x0 && w.j.energia < e0, "el maniquí de ventas no despertó al acercarse SERA");
            /* con SERA lejos pero a la vista, se planta y le tira */
            mundo_init(&w, SALA_VENTAS_L); w.sala.bloques = col_larga(SALA_VENTAS_L);
            w.obj[man].estado = OE_VA; w.obj[man].dir = -1; w.j.y = w.obj[man].y;
            int tiros = 0, quieto = 1;
            for (int i = 0; i < 400; i++) {
                w.j.x = w.obj[man].x - 150 * SUB; w.j.energia = 90;
                int32_t antes = w.obj[man].x; int estaba = w.obj[man].estado;
                mundo_paso(&w, 0);
                if (estaba == OE_DISPARA && w.obj[man].estado == OE_DISPARA) quieto &= w.obj[man].x == antes;
                for (int k = 0; k < TIRO_MAX; k++) tiros += w.tiro[k].vida == 149;
            }
            CHECK(tiros >= 1 && tiros <= 4 && quieto, "el maniquí tiró %d veces en 400 cuadros%s", tiros, quieto ? "" : " y se movió al tirar");
        }
        /* el atrio: los roedores no se caen de su losa y los rastreadores no salen del pozo si no ven a SERA */
        mundo_init(&w, SALA_ATRIO_L); w.sala.bloques = col_larga(SALA_ATRIO_L);
        CHECK(w.n_obj == 4, "el atrio tiene %d enemigos, no 4", w.n_obj);
        for (int i = 0; i < 2000; i++) {
            w.j.x = 60 * SUB; w.j.y = 1096 * SUB;
            mundo_paso(&w, 0);
            for (int k = 0; k < w.n_obj; k++) {
                const Obj *o = &w.obj[k];
                int32_t x = a_px(o->x), y = a_px(o->y);
                if (o->tipo == COSA_ROEDOR ? y != o->y0 || x < 280 || x > 360 : x < 200 || x > 440 || absi_(y - o->y0) > 50) { CHECK(0, "el enemigo %d del atrio se fue a (%d,%d)", k, (int)x, (int)y); i = 2000; break; }
            }
        }
        aj.mejoras = mej;
        /* el pedestal recarga y guarda; la salida termina el nivel */
        mundo_init(&w, SALA_N1_ANTESALA);
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_PEDESTAL) { w.j.x = w.obj[i].x; w.j.y = w.obj[i].y; }
        w.j.energia = 10;
        for (int i = 0; i < 30; i++) mundo_paso(&w, 0);
        CHECK(w.guardar && w.j.energia == partida.energia_max && partida.sala_guardado == SALA_N1_ANTESALA, "el pedestal no recargó o no guardó");
        mundo_init(&w, SALA_N1_SALIDA);
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_SALIDA) { w.j.x = w.obj[i].x; w.j.y = w.obj[i].y; }
        mundo_paso(&w, 0);
        CHECK(w.fin, "la salida no terminó el nivel");
        aj.mejoras = mej;
        partida_nueva(&partida);
    }

    /* sala_caja da lo mismo que mirar todos los puntos, en todas las salas y también en los bordes */
    {
        static const int altos[] = { 56, 40, 24, 16, 1 };
        unsigned azar = 12345;
        int solidas = 0, libres = 0;
        for (int id = 0; id < SALAS_N; id++) {
            Sala s = salas[id];
            s.n_bloq = 0;
            if (sala_es_larga(id)) s.bloques = col_larga(id);
            CHECK(s.bloques || s.col, "sala %d sin colisión", id);
            if (!s.bloques && !s.col) continue;
            for (int k = 0; k < 6000; k++) {
                azar = azar * 1103515245u + 12345u; int32_t x = (int32_t)((azar >> 8) % (unsigned)(s.w * 8 + 40)) - 20;
                azar = azar * 1103515245u + 12345u; int32_t y = (int32_t)((azar >> 8) % (unsigned)(s.h * 8 + 80)) - 10;
                int h = altos[k % 5], a = sala_caja(&s, x - 8, y - h, x + 7, y - 1), b = caja_por_puntos(&s, x - 8, y - h, x + 7, y - 1);
                if (b) solidas++; else libres++;
                if (a != b) { CHECK(0, "sala_caja: sala %d (%d,%d) alto %d: %d y debía ser %d", id, x, y, h, a, b); break; }
            }
        }
        CHECK(solidas > 5000 && libres > 5000, "la prueba de sala_caja no probó de todo: %d y %d", solidas, libres);
    }
    /* la primera sala en largo: se despierta sobre el pedestal, se puede llegar a pie y saltando hasta la persiana y la
       puerta da al piso de ventas en largo */
    {
        static Mundo w;
        partida_nueva(&partida);
        CHECK(partida.sala_guardado == SALA_INICIO && SALA_INICIO == SALA_L3, "el juego no empieza en la bodega larga");
        partida.sala_guardado = 0;
        mundo_init(&w, SALA_L3);
        w.sala.bloques = col_larga(SALA_L3);
        CHECK(!w.guardar, "guardó antes de tiempo");
        CHECK(w.sala.w == 200 && w.sala.h == 28, "la bodega larga no es de 5x1 pantallas: %dx%d tiles", w.sala.w, w.sala.h);
        for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
        CHECK(w.j.en_suelo && w.j.y / SUB == 200, "SERA no despierta sobre el pedestal (y=%d)", (int)(w.j.y / SUB));
        int n = 0;
        while (!w.pasar && n < 2000) { mundo_paso(&w, BTN_DER | (n % 60 < 26 ? BTN_SALTO : 0)); n++; }
        CHECK(w.pasar, "no se llega a la salida de la bodega larga (x=%d)", (int)(w.j.x / SUB));
        if (w.pasar) {
            cruzar(&w);
            CHECK(w.sala_id == SALA_VENTAS_L, "la bodega larga llevó a la sala %d", w.sala_id);
            /* es la sala 1 del juego: queda vista en el mapa, guarda en su pedestal y del piso de ventas se vuelve a ella */
            CHECK((partida.visitadas & 1) && partida.sala_guardado == SALA_INICIO, "la primera sala no quedó vista o guardada");
            for (n = 0; n < 200 && !w.pasar; n++) mundo_paso(&w, BTN_IZQ);
            CHECK(w.pasar, "del piso de ventas no se vuelve");
            cruzar(&w);
            CHECK(w.sala_id == SALA_INICIO && w.j.x / SUB > 1500, "al volver llegó a la sala %d, x %d", w.sala_id, (int)(w.j.x / SUB));
        }
    }
    /* el piso de ventas en largo: las cinco puertas de la sala 3, el altillo, el cable y la tubería */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        mundo_init(&w, SALA_VENTAS_L); w.sala.bloques = col_larga(SALA_VENTAS_L);
        const Sala *v = &salas[SALA_N1_VENTAS];
        CHECK(w.sala.n_puertas == v->n_puertas, "ventas en largo tiene %d puertas", w.sala.n_puertas);
        for (int i = 0; i < v->n_puertas; i++) {
            const Puerta *p = &w.sala.puertas[i], *q = &v->puertas[i];
            CHECK(p->lado == q->lado && p->cerrojo == q->cerrojo && p->destino == q->destino && p->pareja == q->pareja &&
                  p->entra == q->entra && p->bit == q->bit, "la puerta %d de ventas en largo no es la de la sala 3", i);
        }
        int n = 0, quemo = 0;
        while (!w.pasar && n < 3000) { mundo_paso(&w, BTN_DER | (n % 60 < 26 ? BTN_SALTO : 0)); n++; }
        CHECK(w.pasar == 4, "no se llega al atrio (puerta %d, x=%d)", w.pasar, (int)(w.j.x / SUB));
        mundo_init(&w, SALA_VENTAS_L); w.sala.bloques = col_larga(SALA_VENTAS_L);
        for (n = 0; n < 900 && w.j.x / SUB < 1230; n++) {        /* caminando: el cable quema; el piso no se abre sin la esfera */
            int e = w.j.energia;
            int x = w.j.x / SUB, salta = (x > 300 && x < 340) || (x > 880 && x < 1010) || (x > 1160 && x < 1200);
            mundo_paso(&w, BTN_DER | (salta ? BTN_SALTO : 0));
            if (w.j.energia < e) { quemo = 1; CHECK(x > 780 && x < 890, "SERA se quemó lejos del cable (x=%d)", x); }
            CHECK(w.j.y / SUB <= 201, "SERA se hundió en el piso (x=%d)", x);
        }
        CHECK(quemo, "el cable pelado no quema");
        w.j.x = 510 * SUB; w.j.y = 112 * SUB; w.j.vx = w.j.vy = 0; w.pasar = 0;         /* en el altillo, bajo la escotilla */
        for (n = 0; n < 60; n++) mundo_paso(&w, n < 20 ? 0 : BTN_SALTO);
        CHECK(!w.pasar, "la escotilla se abrió sin la Chispa");
        partida.puertas |= 1u << w.sala.puertas[1].bit; mundo_bloqueos(&w);
        for (n = 0; n < 120 && !w.pasar; n++) mundo_paso(&w, n < 50 ? 0 : BTN_SALTO);
        CHECK(w.pasar == 2, "por la escotilla abierta no se sale (puerta %d, y=%d)", w.pasar, (int)(w.j.y / SUB));
        aj.mejoras |= M_ESFERA; w.pasar = 0; mundo_bloqueos(&w);
        w.j.x = 1152 * SUB; w.j.y = 190 * SUB; w.j.vx = w.j.vy = 0;
        for (n = 0; n < 90 && !w.pasar; n++) mundo_paso(&w, 0);
        CHECK(w.pasar == 5, "por la tubería no se cae (puerta %d, y=%d)", w.pasar, (int)(w.j.y / SUB));
        /* desde cada sala vecina se llega por su puerta, sin quedar metida en nada, y la puerta de vuelta da a ella */
        int vecinas = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                if (salas[s].puertas[i].destino != SALA_VENTAS_L || s == SALA_N1_VENTAS || s == SALA_N1_BODEGA || s == SALA_N1_ATRIO || s == SALA_N1_ELECTRONICA) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w); vecinas++;
                const Puerta *p = &w.sala.puertas[salas[s].puertas[i].pareja];
                CHECK(w.sala_id == SALA_VENTAS_L && p->destino == s, "de la sala %d se llega a la %d y se vuelve a la %d", s, w.sala_id, p->destino);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(!sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega metida en algo (%d,%d)", s, x, y);
            }
        CHECK(vecinas == 5, "llevan al piso de ventas %d puertas, no 5", vecinas);
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++)
                CHECK(salas[s].puertas[i].destino != SALA_N1_VENTAS && salas[s].puertas[i].destino != SALA_N1_BODEGA && salas[s].puertas[i].destino != SALA_N1_ATRIO,
                      "la sala %d todavía lleva a una sala vieja", s);
        partida = antes; aj.mejoras = mejoras;
    }
    /* electrónica en largo: la Chispa se toma cruzando el hueco de un salto, entra el rastreador, y por el hueco se cae a ventas */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        int alto;
        unsigned a = explorar(SALA_ELECTRONICA_L, 0, 0, 900, 200, &alto);
        CHECK(a == 3 && alto == 112, "en electrónica llega a las puertas %x y pisa a %d", a, alto);
        aj.mejoras = 0;
        for (int corre = 0; corre < 2; corre++) for (int lado = 0; lado < 2; lado++) {      /* de los dos lados, caminando o corriendo */
            aj.mejoras = 0;
            mundo_init(&w, SALA_ELECTRONICA_L); w.sala.bloques = col_larga(SALA_ELECTRONICA_L);
            int ras = -1;
            for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_RASTREADOR) ras = i;
            CHECK(ras >= 0 && !w.obj[ras].activo, "el rastreador está antes de la alarma");
            uint8_t d = lado ? BTN_DER : BTN_IZQ;
            w.j.x = (lado ? 230 : 410) * SUB; w.j.y = 200 * SUB;
            for (int n = 0; n < 160 && !w.pasar; n++) {
                int x = w.j.x / SUB, borde = lado ? x > 272 : x < 368;
                mundo_paso(&w, (n > 2 ? d : 0) | (corre ? BTN_DISPARO : 0) | (borde ? BTN_SALTO : 0));
                if (w.j.en_suelo && (lado ? x > 370 : x < 270)) break;
            }
            CHECK((aj.mejoras & M_CHISPA) && !w.pasar, "saltando el hueco (%s, %s) no toma la Chispa o se cae (puerta %d, x=%d)",
                  lado ? "a la derecha" : "a la izquierda", corre ? "corriendo" : "caminando", w.pasar, (int)(w.j.x / SUB));
            CHECK(w.obj[ras].activo && w.alarma, "al tomar la Chispa no entra el rastreador");
            int xa = 999, xb = 0;                       /* su ronda va de donde entra hasta donde estaba la Chispa */
            for (int n = 0; n < 700; n++) {
                mundo_paso(&w, 0);
                int x = w.obj[ras].x / SUB;
                if (x < xa) xa = x;
                if (x > xb) xb = x;
            }
            CHECK(xa >= 316 && xa <= 330 && xb >= 556 && xb <= 572, "el rastreador de la alarma ronda de %d a %d", xa, xb);
        }
        w.j.x = 320 * SUB; w.j.y = 180 * SUB; w.j.vx = w.j.vy = 0; w.pasar = 0;
        for (int n = 0; n < 90 && !w.pasar; n++) mundo_paso(&w, 0);
        CHECK(w.pasar == 1, "por el hueco no se cae (puerta %d)", w.pasar);
        cruzar(&w);
        CHECK(w.sala_id == SALA_VENTAS_L && w.j.x / SUB > 900 && w.j.x / SUB < 1020, "cayó en la sala %d, x=%d", w.sala_id, (int)(w.j.x / SUB));
        for (int n = 0; n < 150; n++) mundo_paso(&w, 0);
        CHECK(!w.pasar && w.j.en_suelo, "no queda de pie en el piso de ventas");
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++)
                CHECK(salas[s].puertas[i].destino != SALA_N1_ELECTRONICA, "la sala %d todavía lleva a la electrónica vieja", s);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el atrio en largo: las ocho puertas de la sala 6. Sin habilidades se llega a las seis libres y a ninguna parte más;
       la galería alta y la joyería piden el doble salto por su altura, no solo por el cerrojo */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        mundo_init(&w, SALA_ATRIO_L);
        const Sala *v = &salas[SALA_N1_ATRIO];
        CHECK(w.sala.w == 80 && w.sala.h == 140 && w.sala.n_puertas == v->n_puertas, "el atrio en largo: %dx%d, %d puertas", w.sala.w, w.sala.h, w.sala.n_puertas);
        for (int i = 0; i < v->n_puertas; i++) {
            const Puerta *p = &w.sala.puertas[i], *q = &v->puertas[i];
            CHECK(p->lado == q->lado && p->cerrojo == q->cerrojo && p->destino == q->destino && p->pareja == q->pareja, "la puerta %d del atrio en largo no es la de la sala 6", i);
        }
        int alto;
        unsigned libres = 1 | 2 | 4 | 16 | 32 | 64, joya = 8, rampa = 128;
        unsigned a = explorar(SALA_ATRIO_L, 0, 0, 60, 1096, &alto);
        CHECK(a == libres && alto == 648, "sin habilidades llega a las puertas %x y pisa a %d", a, alto);
        partida.jefe1 = 1;
        a = explorar(SALA_ATRIO_L, M_CHISPA | M_BARRIDA, 1, 60, 1096, &alto);
        CHECK(a == (libres | rampa) && alto == 648, "sin doble salto y sin cerrojos llega a %x y pisa a %d", a, alto);
        partida.jefe1 = 0;
        a = explorar(SALA_ATRIO_L, M_CHISPA | M_BARRIDA | M_DOBLE, 0, 60, 1096, &alto);
        CHECK(a == (libres | joya) && alto < 200, "con el doble salto llega a %x y pisa a %d", a, alto);
        a = explorar(SALA_ATRIO_L, 0, 0, 580, 648, &alto);
        CHECK(a == libres, "desde el patio, arriba, llega a %x", a);
        /* las siete salas vecinas llegan por sus ocho puertas, sin quedar metidas en nada, y la de vuelta da a ellas */
        partida.jefe1 = 1; aj.mejoras = M_DOBLE;
        int vecinas = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                if (salas[s].puertas[i].destino != SALA_ATRIO_L || s == SALA_N1_VENTAS || s == SALA_N1_ATRIO || s == SALA_N1_ELECTRONICA || s == SALA_N1_PATIO || s == SALA_N1_PASILLO || s == SALA_N1_JUGUETES || s == SALA_N1_RAMPA) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w); vecinas++;
                int k = salas[s].puertas[i].pareja;
                CHECK(w.sala_id == SALA_ATRIO_L && w.sala.puertas[k].destino == s, "de la sala %d se llega a la %d por la puerta %d", s, w.sala_id, k);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(!sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega metida en algo (%d,%d)", s, x, y);
                CHECK(partida.visitadas & (1u << (SALA_N1_ATRIO - SALA_N1_PRIMERA)), "el atrio no quedó visto en el mapa");
                for (int n = 0; n < 150 && !w.pasar; n++) mundo_paso(&w, k == 7 ? BTN_IZQ : 0);     /* de la rampa se sale hacia un lado */
                CHECK(!w.pasar && w.j.en_suelo, "de la sala %d no queda de pie en el atrio", s);
            }
        CHECK(vecinas == 8, "llevan al atrio %d puertas, no 8", vecinas);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el patio de comidas en largo: se sube y se cruza sin habilidades; la reja de seguridad pide la luz; el rastreador
       llama tres oleadas de roedores, siempre desde fuera de la pantalla */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        mundo_init(&w, SALA_PATIO_L);
        const Sala *v = &salas[SALA_N1_PATIO];
        CHECK(w.sala.w == 120 && w.sala.h == 56 && w.sala.n_puertas == v->n_puertas, "el patio en largo: %dx%d, %d puertas", w.sala.w, w.sala.h, w.sala.n_puertas);
        int alto;
        static const int desde[][2] = { { 60, 200 }, { 60, 424 }, { 880, 424 }, { 900, 200 } };
        for (int k = 0; k < 4; k++) {
            unsigned a = explorar(SALA_PATIO_L, 0, 0, desde[k][0], desde[k][1], &alto);
            CHECK(a == 7 && alto == 200, "en el patio, desde %d,%d llega a las puertas %x y pisa a %d", desde[k][0], desde[k][1], a, alto);
        }
        partida.jefe1 = 1;
        CHECK(explorar(SALA_PATIO_L, 0, 0, 60, 424, &alto) == 15, "con la luz no se abre la reja de seguridad");
        partida.jefe1 = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_PATIO, "la sala %d todavía lleva al patio viejo", s);
                if (salas[s].puertas[i].destino != SALA_PATIO_L) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(w.sala_id == SALA_PATIO_L && !sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega mal al patio (%d,%d)", s, x, y);
                for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
                CHECK(!w.pasar && w.j.en_suelo, "de la sala %d no queda de pie en el patio", s);
            }
        mundo_init(&w, SALA_PATIO_L); w.sala.bloques = col_larga(SALA_PATIO_L);
        {                                                    /* agachada, SERA tumba a un roedor de un disparo */
            mundo_init(&w, SALA_PATIO_L); w.sala.bloques = col_larga(SALA_PATIO_L); aj.mejoras = M_CHISPA;
            jugador_init(&w.j, 640, 424); w.n_obj = 1;
            Obj *o = &w.obj[0]; o->tipo = COSA_ROEDOR; o->vida = 1; o->extra = 0; o->x = 760 * SUB; o->y = 424 * SUB; o->dir = -1; o->estado = OE_ANDA; o->t = 0;
            mundo_paso(&w, BTN_DER);
            for (int n = 0; n < 70 && o->estado != OE_MUERE; n++) mundo_paso(&w, BTN_ABAJO | (n > 12 && n % 10 == 0 ? BTN_DISPARO : 0));
            CHECK(o->estado == OE_MUERE, "agachada no le da al roedor (energía %d)", w.j.energia);
            aj.mejoras = 0;
        }
        int solos = 0;
        for (int x = 40; x <= 920; x += 8) for (int y = 120; y <= 424; y += 8) {     /* esté donde esté SERA, entran de pie en un piso y sin quedar metidos en nada */
            mundo_init(&w, SALA_PATIO_L); w.sala.bloques = col_larga(SALA_PATIO_L);
            if (sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1)) continue;
            jugador_init(&w.j, x, y);
            int dos = 0, ve = 0;
            for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo == COSA_RASTREADOR) w.obj[i].x = w.j.x;
            mundo_paso(&w, 0);
            for (int i = 0; i < w.n_obj; i++) {
                Obj *o = &w.obj[i];
                if (o->tipo == COSA_RASTREADOR) ve = o->estado == OE_VA;
                if (o->tipo != COSA_ROEDOR || !o->activo) continue;
                int rx = o->x / SUB, ry = o->y / SUB; dos++;
                CHECK((ry == 200 || ry == 424) && !sala_caja(&w.sala, rx - 16, ry - 16, rx + 16, ry - 1), "con SERA en %d,%d el roedor entra en %d,%d", x, y, rx, ry);
            }
            if (ve && !dos) solos++;
        }
        CHECK(!solos, "hay %d lugares donde llama y no entra ninguno", solos);
        mundo_init(&w, SALA_PATIO_L); w.sala.bloques = col_larga(SALA_PATIO_L);
        jugador_init(&w.j, 480, 400);
        int ras = -1, sale = 0, cerca = 0, llega = 999; uint8_t vivo[OBJ_MAX] = { 0 };
        for (int i = 0; i < w.n_obj; i++) {
            if (w.obj[i].tipo == COSA_RASTREADOR) ras = i;
            if (w.obj[i].tipo == COSA_ROEDOR) CHECK(!w.obj[i].activo, "un roedor sale antes de que lo llamen");
        }
        for (int n = 0; n < 2400; n++) {
            w.j.energia = 99;
            mundo_paso(&w, 0);
            for (int i = 0; i < w.n_obj; i++) {
                Obj *o = &w.obj[i];
                if (o->tipo != COSA_ROEDOR) continue;
                int d = absi_((int)((o->x - w.j.x) / SUB));
                if (o->activo && !vivo[i]) { sale++; if (d < 176) cerca++; }
                if (o->activo && d < llega) llega = d;
                vivo[i] = o->activo;
                if (o->activo && n % 300 == 299) o->activo = 0;                       /* como si SERA los tumbara; el que sigue vivo no se repite */
            }
        }
        CHECK(ras >= 0 && w.obj[ras].oleadas == OLEADAS && sale >= OLEADAS && sale <= 2 * OLEADAS, "salieron %d roedores en %d oleadas", sale, w.obj[ras].oleadas);
        CHECK(!cerca && llega < 80, "roedores que salen a la vista: %d; el que más se acercó, a %d px", cerca, llega);
        partida = antes; aj.mejoras = mejoras;
    }
    /* la escalera en largo: se sube y se baja entera sin habilidades; el cine pide la luz y la azotea solo se abre desde afuera */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        partida.puertas |= 1u << 2;                     /* la de la ferretería, que se abre al pasar */
        int alto;
        static const int desde[][2] = { { 40, 872 }, { 40, 1320 }, { 280, 1320 }, { 280, 200 }, { 280, 648 } };
        for (int k = 0; k < 5; k++) {
            unsigned a = explorar(SALA_ESCALERA_L, 0, 0, desde[k][0], desde[k][1], &alto);
            CHECK(a == 0x23 && alto == 200, "en la escalera, desde %d,%d llega a las puertas %x y pisa a %d", desde[k][0], desde[k][1], a, alto);
        }
        partida.jefe1 = 1;
        unsigned a = explorar(SALA_ESCALERA_L, 0, 0, 40, 872, &alto);
        CHECK(a == 0x3B, "con la luz, en la escalera llega a las puertas %x", a);
        partida.jefe1 = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_ESCALERA, "la sala %d todavía lleva a la escalera vieja", s);
                if (salas[s].puertas[i].destino != SALA_ESCALERA_L) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(w.sala_id == SALA_ESCALERA_L && !sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega mal a la escalera (%d,%d)", s, x, y);
                w.n_obj = 0;
                for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
                CHECK(!w.pasar && w.j.en_suelo && w.j.y / SUB == y, "de la sala %d no queda de pie en la escalera", s);
            }
        partida = antes; aj.mejoras = mejoras;
    }
    /* el pasillo en largo: de punta a punta en los dos sentidos, sin habilidades, y por arriba hasta los letreros caídos */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        int alto;
        for (int k = 0; k < 2; k++) {
            unsigned a = explorar(SALA_PASILLO_L, 0, 0, k ? 60 : 2500, 200, &alto);
            CHECK(a == 3 && alto == 96, "en el pasillo llega a las puertas %x y pisa a %d", a, alto);
        }
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_PASILLO, "la sala %d todavía lleva al pasillo viejo", s);
                if (salas[s].puertas[i].destino != SALA_PASILLO_L) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(w.sala_id == SALA_PASILLO_L && !sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega mal al pasillo (%d,%d)", s, x, y);
                w.n_obj = 0;
                for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
                CHECK(!w.pasar && w.j.en_suelo && w.j.y / SUB == y, "de la sala %d no queda de pie en el pasillo", s);
            }
        partida = antes; aj.mejoras = mejoras;
    }
    /* juguetes en largo: se cruza en los dos sentidos sin habilidades, la persiana pide la Barrida y el piso roto cae a electrónica */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        int alto;
        static const int16_t desde[][2] = { { 1540, 424 }, { 60, 424 }, { 700, 424 }, { 1100, 424 }, { 1220, 424 }, { 380, 424 }, { 1500, 200 }, { 120, 200 } };
        for (unsigned k = 0; k < sizeof desde / sizeof *desde; k++) {
            unsigned a = explorar(SALA_JUGUETES_L, 0, 0, desde[k][0], desde[k][1], &alto);
            CHECK(a == 5 && alto == 200, "en juguetes, desde %d,%d llega a las puertas %x y pisa a %d", desde[k][0], desde[k][1], a, alto);
            for (int b = 0; b < 2; b++) {               /* y a los dos lados del vacío, abajo */
                static const int16_t meta[] = { 60, 1540 };
                CHECK(visto[424 >> 3][meta[b] >> 3] || visto[424 >> 3][(meta[b] >> 3) + 1] || visto[424 >> 3][(meta[b] >> 3) - 1], "en juguetes, desde %d,%d no llega abajo a %d", desde[k][0], desde[k][1], meta[b]);
            }
        }
        /* la persiana: de pie no pasa; con la Barrida, sí */
        for (int b = 0; b < 2; b++) {
            aj.mejoras = b ? M_CHISPA | M_BARRIDA : M_CHISPA;
            mundo_init(&w, SALA_JUGUETES_L); w.sala.bloques = col_larga(SALA_JUGUETES_L); w.n_obj = 0;
            jugador_init(&w.j, 180, 424);
            for (int n = 0; n < 200 && !w.pasar; n++) mundo_paso(&w, BTN_IZQ | BTN_DISPARO | (n == 34 ? BTN_ABAJO : 0));
            CHECK(w.pasar == (b ? 2 : 0), "la persiana de juguetes %s la Barrida: pasa por %d", b ? "con" : "sin", w.pasar);
        }
        aj.mejoras = 0;
        /* el atajo: cae dentro de electrónica, y de allá no se vuelve */
        for (int lado = -1; lado <= 1; lado++) {
            mundo_init(&w, SALA_JUGUETES_L); w.sala.bloques = col_larga(SALA_JUGUETES_L); w.n_obj = 0;
            w.pasar = 3; cruzar(&w); w.n_obj = 0;
            int x = w.j.x / SUB, y = w.j.y / SUB, k = 0;
            CHECK(w.sala_id == SALA_ELECTRONICA_L && !sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "el atajo de juguetes llega mal a electrónica (%d,%d)", x, y);
            for (; k < 200 && !w.pasar && !w.j.en_suelo; k++) mundo_paso(&w, lado < 0 ? BTN_IZQ : lado ? BTN_DER : 0);
            CHECK(lado ? w.j.en_suelo && !w.pasar : w.pasar == 1, "cayendo hacia %d: suelo %d, puerta %d, x %d", lado, w.j.en_suelo, w.pasar, (int)(w.j.x / SUB));
        }
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_JUGUETES, "la sala %d todavía lleva a los juguetes viejos", s);
                if (salas[s].puertas[i].destino != SALA_JUGUETES_L || salas[s].puertas[i].lado == LADO_ARR) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w); w.n_obj = 0;
                int y = w.j.y / SUB;
                for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
                CHECK(w.sala_id == SALA_JUGUETES_L && !w.pasar && w.j.en_suelo && w.j.y / SUB == y, "de la sala %d no queda de pie en juguetes", s);
            }
        partida = antes; aj.mejoras = mejoras;
    }
    /* antesala en largo: por la persiana se vuelve a juguetes solo con la Barrida; la puerta roja da a la vitrina; el pedestal guarda */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida);
        for (int b = 0; b < 2; b++) {
            aj.mejoras = b ? M_CHISPA | M_BARRIDA : M_CHISPA;
            mundo_init(&w, SALA_ANTESALA_L); w.sala.bloques = col_larga(SALA_ANTESALA_L);
            jugador_init(&w.j, 150, 200);
            for (int n = 0; n < 200 && !w.pasar; n++) mundo_paso(&w, BTN_DER | BTN_DISPARO | (n == 32 ? BTN_ABAJO : 0));
            CHECK(w.pasar == (b ? 1 : 0), "la persiana de la antesala %s la Barrida: pasa por %d (x %d)", b ? "con" : "sin", w.pasar, (int)(w.j.x / SUB));
        }
        mundo_init(&w, SALA_ANTESALA_L); w.sala.bloques = col_larga(SALA_ANTESALA_L);
        for (int n = 0; n < 300 && !w.pasar; n++) mundo_paso(&w, BTN_IZQ);
        CHECK(w.pasar == 2, "la puerta roja de la antesala no pasa (%d)", w.pasar);
        cruzar(&w); CHECK(w.sala_id == SALA_JEFE_CENTRO, "la puerta roja lleva a la sala %d", w.sala_id);
        w.pasar = 1; cruzar(&w); CHECK(w.sala_id == SALA_ANTESALA_L && w.j.x < 80 * SUB, "de la vitrina no se vuelve a la antesala");
        mundo_init(&w, SALA_ANTESALA_L); w.sala.bloques = col_larga(SALA_ANTESALA_L);
        jugador_init(&w.j, 160, 200); w.j.energia = 10;
        for (int i = 0; i < 30; i++) mundo_paso(&w, 0);
        CHECK(w.guardar && w.j.energia == partida.energia_max && partida.sala_guardado == SALA_ANTESALA_L, "el pedestal de la antesala no recargó o no guardó");
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) CHECK(salas[s].puertas[i].destino != SALA_N1_ANTESALA, "la sala %d todavía lleva a la antesala vieja", s);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el jefe del centro comercial (core/jefe.h): se arma entre SERA y la salida, cada ataque se esquiva, pierde sus partes, cae y
     * vuelve la luz; si SERA cae, la pelea empieza otra vez */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = M_CHISPA | M_BARRIDA;
        Jefe *q = &w.jefe;
        mundo_init(&w, SALA_JEFE_CENTRO);
        for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
        CHECK(q->estado == JE_ESPERA && w.j.en_suelo && w.j.y / SUB == 216, "en la vitrina no queda de pie o el jefe no espera");
        for (int n = 0; n < 200 && q->estado == JE_ESPERA; n++) mundo_paso(&w, BTN_IZQ);
        CHECK(q->estado == JE_ARMA && w.j.x < 80 * SUB, "el jefe no se arma cuando SERA cruza");
        int t = 0;
        while (q->estado == JE_ARMA && t < 999) { mundo_paso(&w, BTN_DER | BTN_SALTO); t++; }
        CHECK(t == JEFE_ARMA_T && w.j.x < 80 * SUB && w.j.energia == ENERGIA_MAX, "la escena dura %d o SERA se movió (x %d)", t, (int)(w.j.x / SUB));
        for (int n = 0; n < 90; n++) mundo_paso(&w, BTN_DER);
        CHECK(!w.pasar && w.j.x <= 128 * SUB, "SERA pasa a través del jefe (x %d)", (int)(w.j.x / SUB));
        /* sin moverse, cada ataque pega; con el salto (o apartarse del televisor) a tiempo, no */
        for (int a = JA_RAYO; a <= JA_TELE; a++) for (int salta = 0; salta < 2; salta++) {
            mundo_init(&w, SALA_JEFE_CENTRO); jugador_init(&w.j, 60, 216);
            q->estado = JE_PELEA; q->ataque = a; q->ta = 0;
            int pega = 0;
            for (int n = 0; n < 170; n++) {
                int x = w.j.x / SUB, b = 0;
                if (salta) {
                    if (q->rayo == 2 && q->rayo_x > x - 34 && q->rayo_x < x) b |= BTN_SALTO;
                    if (q->onda.vida && q->onda.x / SUB < x + 40 && q->onda.x / SUB > x - 10) b |= BTN_SALTO;
                    if (a == JA_TELE && q->tele.vida && x > 16) b |= BTN_IZQ;      /* apunta a donde estaba ella al lanzarlo */
                }
                mundo_paso(&w, b);
                if (w.j.energia < ENERGIA_MAX) pega = 1;
                if (q->ataque == JA_GUARDIA) q->ta = 0;         /* uno solo */
            }
            CHECK(pega == !salta, "el ataque %d %s", a, salta ? "no se puede esquivar" : "no pega a quien no se mueve");
        }
        /* la pelea entera, como la jugaría una persona: apunta a lo que queda, salta lo que viene */
        for (int semilla = 1; semilla <= 12; semilla++) {
            mundo_init(&w, SALA_JEFE_CENTRO); jugador_init(&w.j, 60, 216);
            q->estado = JE_PELEA; q->semilla = (uint16_t)(semilla * 977);
            int n = 0, orden[4], no = 0, per = 0, minima = ENERGIA_MAX;
            for (; n < 60 * 60 * 5 && q->estado == JE_PELEA && !w.repetir; n++) {
                mundo_paso(&w, bot_jefe(&w, n));
                if (q->perdidas != per) { orden[no++ & 3] = n / 60; per = q->perdidas; }
                if (w.j.energia < minima) minima = w.j.energia;
            }
            CHECK(q->estado == JE_CAE, "semilla %d: la pelea no se gana (energía %d, partes %d, %d s)", semilla, w.j.energia, q->perdidas, n / 60);
            if (getenv("VER")) printf("jefe, semilla %d: %d s, energía mínima %d, partes a los %d, %d y %d s\n", semilla, n / 60, minima, orden[0], orden[1], orden[2]);
        }
        for (int n = 0; n < JEFE_CAE_T + 5; n++) mundo_paso(&w, 0);
        CHECK(q->estado == JE_VENCIDO && partida.jefe1 == 1, "el jefe no termina de caer o no vuelve la luz");
        for (int n = 0; n < 200 && !w.pasar; n++) mundo_paso(&w, BTN_DER);
        CHECK(w.pasar == 1, "vencido el jefe no se puede salir");
        mundo_init(&w, SALA_JEFE_CENTRO);
        for (int n = 0; n < 200; n++) mundo_paso(&w, BTN_IZQ);
        CHECK(q->estado == JE_VENCIDO, "el jefe vuelve después de vencido");
        /* SERA cae: vuelve a la puerta con la energía llena y la escena es más corta */
        partida.jefe1 = 0;
        mundo_init(&w, SALA_JEFE_CENTRO); w.j.x = 60 * SUB; q->estado = JE_PELEA; w.j.energia = 1;
        for (int n = 0; n < 60 * 30 && !w.repetir; n++) mundo_paso(&w, 0);
        CHECK(w.repetir, "SERA cae y la pelea no vuelve a empezar");
        mundo_repetir(&w);
        CHECK(!w.repetir && q->estado == JE_ESPERA && w.j.energia == partida.energia_max && w.j.x > 200 * SUB, "mal repetida la pelea");
        for (int n = 0; n < 200 && q->estado == JE_ESPERA; n++) mundo_paso(&w, BTN_IZQ);
        for (t = 0; q->estado == JE_ARMA && t < 999; t++) mundo_paso(&w, 0);
        CHECK(t < JEFE_ARMA_T * 6 / 10, "al repetir, la escena no es más corta (%d)", t);
        partida = antes; aj.mejoras = mejoras;
    }
    /* la rampa: SERA la baja y la sube pisando siempre la pendiente, sin saltitos ni escalones; se cae y se vuelve por la compuerta */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = M_CHISPA;
        for (int corre = 0; corre < 2; corre++) {
            uint8_t a = corre ? BTN_DISPARO : 0;
            mundo_init(&w, SALA_RAMPA_L); w.sala.bloques = col_larga(SALA_RAMPA_L); w.n_obj = 0;
            jugador_init(&w.j, 104, 136);
            for (int ida = 0; ida < 2; ida++) {
                int n = 0, aire = 0, brusco = 0, fuera = 0, y = a_px(w.j.y);
                for (; n < 400 && (ida ? a_px(w.j.x) > 100 : a_px(w.j.x) < 560); n++) {
                    mundo_paso(&w, (ida ? BTN_IZQ : BTN_DER) | a);
                    int x = a_px(w.j.x), y1 = a_px(w.j.y), d = x - 152, linea = 136 + (d < 0 ? 0 : d > 320 ? 320 : d) / 5;
                    aire += !w.j.en_suelo; brusco += abs(y1 - y) > 2; fuera += y1 != linea; y = y1;
                }
                CHECK(n < 400 && !aire && !brusco && !fuera, "%s la rampa %s: %d cuadros, %d en el aire, %d saltos, %d fuera de la pendiente",
                      ida ? "subiendo" : "bajando", corre ? "corriendo" : "caminando", n, aire, brusco, fuera);
            }
        }
        /* parada en plena pendiente no resbala; saltar y caer en cualquier punto la deja apoyada sobre la línea */
        for (int x = 150; x < 480; x += 7) {
            mundo_init(&w, SALA_RAMPA_L); w.sala.bloques = col_larga(SALA_RAMPA_L); w.n_obj = 0;
            jugador_init(&w.j, x, 130);
            for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
            int d = x - 152, linea = 136 + (d < 0 ? 0 : d > 320 ? 320 : d) / 5;
            CHECK(w.j.en_suelo && a_px(w.j.x) == x && a_px(w.j.y) == linea, "en x=%d queda en %d,%d y la rampa está en %d", x, a_px(w.j.x), a_px(w.j.y), linea);
            for (int i = 0; i < 90; i++) mundo_paso(&w, i < 20 ? BTN_SALTO | (x & 1 ? BTN_IZQ : BTN_DER) : 0);
            d = a_px(w.j.x) - 152; linea = 136 + (d < 0 ? 0 : d > 320 ? 320 : d) / 5;
            CHECK(w.j.en_suelo && a_px(w.j.y) == linea, "tras saltar desde %d cae en %d,%d y la rampa está en %d", x, a_px(w.j.x), a_px(w.j.y), linea);
        }
        /* la compuerta pide la luz (el jefe) y se vuelve al atrio con un salto; la persiana pide la terminal */
        for (int luz = 0; luz < 2; luz++) {
            partida.jefe1 = partida.terminal = luz;
            mundo_init(&w, SALA_RAMPA_L); w.sala.bloques = col_larga(SALA_RAMPA_L); w.n_obj = 0;
            jugador_init(&w.j, 104, 136);
            for (int i = 0; i < 60 && !w.pasar; i++) mundo_paso(&w, i > 9 && i < 40 ? BTN_SALTO : 0);
            CHECK(w.pasar == (luz ? 1 : 0), "la compuerta %s luz: pasa por %d", luz ? "con" : "sin", w.pasar);
            if (luz) { cruzar(&w); CHECK(w.sala_id == SALA_ATRIO_L, "la compuerta lleva a la sala %d", w.sala_id); }
            mundo_init(&w, SALA_RAMPA_L); w.sala.bloques = col_larga(SALA_RAMPA_L); w.n_obj = 0;
            jugador_init(&w.j, 500, 200);
            for (int i = 0; i < 200 && !w.pasar; i++) mundo_paso(&w, BTN_DER);
            CHECK(w.pasar == (luz ? 2 : 0), "la persiana %s terminal: pasa por %d", luz ? "con" : "sin", w.pasar);
        }
        /* del atrio se cae al descanso, y ningún golpe en los primeros 4 segundos sin moverse */
        mundo_init(&w, SALA_ATRIO_L); w.sala.bloques = col_larga(SALA_ATRIO_L); jugador_init(&w.j, 512, 1096);
        for (int i = 0; i < 200 && !w.pasar; i++) mundo_paso(&w, 0);
        cruzar(&w); CHECK(w.sala_id == SALA_RAMPA_L, "la compuerta del atrio lleva a la sala %d", w.sala_id);
        int e = w.j.energia;
        for (int i = 0; i < 240; i++) mundo_paso(&w, 0);
        CHECK(w.sala_id == SALA_RAMPA_L && !w.pasar && w.j.en_suelo && a_px(w.j.y) == 136 && w.j.energia == e, "al caer del atrio: x %d, y %d, energía %d de %d", a_px(w.j.x), a_px(w.j.y), w.j.energia, e);
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) CHECK(salas[s].puertas[i].destino != SALA_N1_RAMPA, "la sala %d todavía lleva a la rampa vieja", s);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el estacionamiento en largo: se cruza en los dos sentidos sin habilidades; las tres puertas; los carros cubren */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = 0;
        for (int vuelta = 0; vuelta < 2; vuelta++) {
            partida.terminal = 1;
            mundo_init(&w, SALA_ESTACIONA_L); w.sala.bloques = col_larga(SALA_ESTACIONA_L); w.n_obj = 0;
            jugador_init(&w.j, vuelta ? 2500 : 60, 200);
            int n = 0, quieta = 0, x = 0;
            for (; n < 3000 && !w.pasar; n++) {
                quieta = a_px(w.j.x) == x ? quieta + 1 : 0; x = a_px(w.j.x);
                mundo_paso(&w, (vuelta ? BTN_IZQ : BTN_DER) | (quieta > 3 && w.j.en_suelo ? BTN_SALTO : w.j.en_suelo ? 0 : BTN_SALTO));
            }
            CHECK(w.pasar == (vuelta ? 1 : 2), "estacionamiento, %s: sale por %d en %d cuadros (x %d)", vuelta ? "de vuelta" : "de ida", w.pasar, n, a_px(w.j.x));
            if (w.pasar) { cruzar(&w); CHECK(w.sala_id == (vuelta ? SALA_RAMPA_L : SALA_SALIDA_L), "del estacionamiento se llega a la sala %d", w.sala_id); }
        }
        /* se llega apoyada desde las tres vecinas */
        partida.terminal = 1;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++) for (int i = 0; i < salas[s].n_puertas; i++) {
            CHECK(salas[s].puertas[i].destino != SALA_N1_ESTACIONAMIENTO, "la sala %d todavía lleva al estacionamiento viejo", s);
            if (salas[s].puertas[i].destino != SALA_ESTACIONA_L) continue;
            mundo_init(&w, s); w.pasar = i + 1; cruzar(&w); w.n_obj = 0;
            for (int n = 0; n < 120 && !w.pasar; n++) mundo_paso(&w, salas[s].puertas[i].pareja == 2 ? BTN_DER : 0);
            CHECK(w.sala_id == SALA_ESTACIONA_L && !w.pasar && w.j.en_suelo, "de la sala %d no queda de pie en el estacionamiento (x %d, y %d)", s, a_px(w.j.x), a_px(w.j.y));
        }
        /* la escotilla del montacargas está cerrada: el soldado le pasa por encima */
        {
            mundo_init(&w, SALA_ESTACIONA_L); w.sala.bloques = col_larga(SALA_ESTACIONA_L);
            int cruza = 0;
            for (int n = 0; n < 1200; n++) { w.j.estado = E_APAGADO; w.j.t_estado = 0; w.j.x = w.obj[1].x; mundo_paso(&w, 0); cruza |= a_px(w.obj[1].x) < 1090; }
            CHECK(cruza && a_px(w.obj[1].y) == 200, "el soldado no cruza la escotilla (x %d, y %d)", a_px(w.obj[1].x), a_px(w.obj[1].y));
        }
        /* agachada detrás de un carro ningún soldado la ve; de pie sobre el capó, sí */
        for (int alto = 0; alto < 2; alto++) {
            mundo_init(&w, SALA_ESTACIONA_L); w.sala.bloques = col_larga(SALA_ESTACIONA_L);
            jugador_init(&w.j, alto ? 690 : 540, alto ? 168 : 200);
            int e = w.j.energia, tiros = 0;
            for (int n = 0; n < 900; n++) { mundo_paso(&w, alto ? 0 : BTN_ABAJO); for (int i = 0; i < TIRO_MAX; i++) tiros += w.tiro[i].vida != 0; }
            CHECK(alto ? tiros > 0 && w.j.energia < e : !tiros && w.j.energia == e, "%s: %d tiros, energía %d de %d", alto ? "sobre el capó" : "detrás del carro", tiros, w.j.energia, e);
        }
        partida = antes; aj.mejoras = mejoras;
    }
    /* la salida en largo: se sube la rampa pisándola, se salta el carro y al llegar a la barricada termina el nivel; y se puede volver */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = 0; partida.terminal = 1;
        mundo_init(&w, SALA_SALIDA_L); w.sala.bloques = col_larga(SALA_SALIDA_L);
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo != COSA_SALIDA) w.obj[i].activo = 0;
        jugador_init(&w.j, 60, 200);
        int aire = 0, quieta = 0, x = 0, n = 0;
        for (; n < 1500 && !w.fin; n++) {
            quieta = a_px(w.j.x) == x ? quieta + 1 : 0; x = a_px(w.j.x);
            mundo_paso(&w, BTN_DER | (x > 640 && (quieta > 3 || !w.j.en_suelo) ? BTN_SALTO : 0));
            if (x > 70 && x < 640) aire += !w.j.en_suelo;
        }
        CHECK(w.fin && !aire, "salida: fin %d en %d cuadros, x %d, %d en el aire al subir", w.fin, n, a_px(w.j.x), aire);
        w.fin = 0; w.obj[0].activo = 0; jugador_init(&w.j, 640, 136); aire = 0;
        for (n = 0; n < 900 && !w.pasar; n++) { mundo_paso(&w, BTN_IZQ); aire += !w.j.en_suelo; }
        CHECK(w.pasar == 1 && !aire, "salida, de vuelta: puerta %d, x %d, %d en el aire", w.pasar, a_px(w.j.x), aire);
        if (w.pasar) { cruzar(&w); CHECK(w.sala_id == SALA_ESTACIONA_L, "de la salida se vuelve a la sala %d", w.sala_id); }
        partida = antes; aj.mejoras = mejoras;
    }
    /* la oficina en largo: se llega del patio con la luz, la terminal abre la persiana del sótano, el pedestal guarda, la puerta
     * blindada sigue cerrada sin Guardia, y se vuelve al patio */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); partida.jefe1 = 1;
        mundo_init(&w, SALA_OFICINA_L); w.sala.bloques = col_larga(SALA_OFICINA_L);
        jugador_init(&w.j, 36, 200); w.j.energia = 10;
        for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
        CHECK(!partida.terminal && !w.guardar, "la oficina, sin moverse, ya abrió o guardó");
        for (int n = 0; n < 400; n++) mundo_paso(&w, a_px(w.j.x) < 66 || w.guardar ? BTN_DER : 0);
        CHECK(w.guardar && partida.sala_guardado == SALA_OFICINA_L && w.j.energia == partida.energia_max, "el pedestal de la oficina no recargó o no guardó");
        CHECK(partida.terminal && !w.pasar && w.sala_id == SALA_OFICINA_L, "oficina: terminal %d, puerta %d, x %d", partida.terminal, w.pasar, a_px(w.j.x));
        for (int n = 0; n < 400 && !w.pasar; n++) mundo_paso(&w, BTN_IZQ);
        CHECK(w.pasar == 1, "de la oficina no se vuelve (%d)", w.pasar);
        if (w.pasar) { cruzar(&w); CHECK(w.sala_id == SALA_PATIO_L, "de la oficina se vuelve a la sala %d", w.sala_id); }
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) CHECK(s == SALA_N1_OFICINA || salas[s].puertas[i].destino != SALA_N1_OFICINA, "la sala %d todavía lleva a la oficina vieja", s);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el cine en largo: con la luz se pasa de la cabina al vestíbulo y se vuelve a subir por las gradas sin habilidades; al ducto,
     * solo con la Barrida; desde cada puerta se queda de pie y nadie la golpea al entrar */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); partida.jefe1 = 1; aj.mejoras = partida.mejoras;
        static const int desde[][2] = { { 60, 200 }, { 60, 424 }, { 480, 320 }, { 640, 424 }, { 900, 424 } };
        int alto;
        for (int k = 0; k < 5; k++) {
            unsigned a = explorar(SALA_CINE_L, 0, 0, desde[k][0], desde[k][1], &alto);
            CHECK(a == 0x3, "en el cine, desde %d,%d llega a las puertas %x", desde[k][0], desde[k][1], a);
        }
        for (int b = 0; b < 2; b++) {
            aj.mejoras = b ? M_CHISPA | M_BARRIDA : M_CHISPA;
            mundo_init(&w, SALA_CINE_L); w.sala.bloques = col_larga(SALA_CINE_L); w.n_obj = 0;
            jugador_init(&w.j, 780, 424);
            for (int n = 0; n < 240 && !w.pasar; n++) mundo_paso(&w, BTN_DER | BTN_DISPARO | (n == 40 ? BTN_ABAJO : 0));
            CHECK(w.pasar == (b ? 3 : 0), "la persiana del cine %s la Barrida: pasa por %d (x %d)", b ? "con" : "sin", w.pasar, a_px(w.j.x));
        }
        aj.mejoras = M_CHISPA | M_BARRIDA;
        int llegan = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_CINE, "la sala %d todavía lleva al cine viejo", s);
                if (salas[s].puertas[i].destino != SALA_CINE_L || !sala_es_juego(s)) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w); w.sala.bloques = col_larga(SALA_CINE_L);
                int y = a_px(w.j.y), e = w.j.energia; llegan++;
                for (int n = 0; n < 90; n++) mundo_paso(&w, 0);
                CHECK(w.sala_id == SALA_CINE_L && !w.pasar && w.j.en_suelo && a_px(w.j.y) == y, "de la sala %d no queda de pie en el cine", s);
                CHECK(w.j.energia == e, "de la sala %d, la golpean al entrar al cine", s);
            }
        CHECK(llegan >= 3, "al cine llegan %d puertas", llegan);
        partida = antes; aj.mejoras = mejoras;
    }
    /* el ducto del cine en largo: sin la Barrida no se pasa de la primera cámara; con ella se llega a la rejilla de la ciudad y se
     * vuelve al cine; al entrar, ningún roedor la golpea */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); partida.jefe1 = 1;
        int alto, lejos = 0;
        explorar(SALA_DUCTO_CINE_L, M_CHISPA, 0, 60, 200, &alto);
        for (int f = 0; f < 28; f++) for (int c = 0; c < 120; c++) if (visto[f][c] && c > lejos) lejos = c;
        CHECK(lejos < 24, "en el ducto del cine, sin la Barrida llega a x = %d", lejos * 8);
        aj.mejoras = M_CHISPA | M_BARRIDA;
        static const int baja[][2] = { { 192, 320 }, { 560, 688 }, { 0, 16 } };
        for (int vuelve = 0; vuelve < 2; vuelve++) {
            mundo_init(&w, SALA_DUCTO_CINE_L); w.sala.bloques = col_larga(SALA_DUCTO_CINE_L); w.n_obj = 0;
            jugador_init(&w.j, vuelve ? 930 : 60, 200);
            int n = 0, der = !vuelve;
            for (; n < 1500 && !w.pasar && (vuelve || a_px(w.j.x) < 920); n++) {
                int x = a_px(w.j.x), y = a_px(w.j.y); uint8_t b = (der ? BTN_DER : BTN_IZQ) | BTN_DISPARO;
                for (int k = 0; k < 3; k++) { int falta = der ? baja[k][0] - x : x - baja[k][1]; if (falta > 8 && falta < 24 && (n & 1)) b |= BTN_ABAJO; }
                if (y > 136 && (der ? x > 372 && x < 416 : x > 800 && x < 850)) b |= BTN_SALTO;
                mundo_paso(&w, b);
            }
            CHECK(vuelve ? w.pasar == 1 : a_px(w.j.x) >= 920, "con la Barrida, el ducto del cine %s: se queda en %d,%d", vuelve ? "de vuelta" : "de ida", a_px(w.j.x), a_px(w.j.y));
        }
        mundo_init(&w, SALA_CINE_L); w.pasar = 3; cruzar(&w); w.sala.bloques = col_larga(SALA_DUCTO_CINE_L);
        int e = w.j.energia;
        for (int n = 0; n < 240; n++) mundo_paso(&w, 0);
        CHECK(w.sala_id == SALA_DUCTO_CINE_L && !w.pasar && w.j.en_suelo && a_px(w.j.y) == 200 && w.j.energia == e, "del cine al ducto llega mal o la golpean (sala %d, energía %d)", w.sala_id, w.j.energia);
        partida = antes; aj.mejoras = mejoras;
    }
    /* nadie dispara sin ver a SERA: delante y sin nada sólido en medio */
    {
        static Mundo w;
        static uint8_t muro[160 * 14];
        uint16_t mejoras = aj.mejoras; aj.mejoras |= M_CHISPA;
        /* la vaina del pasillo que mira a la derecha: por delante escupe, por detrás nunca, y a través de una pared tampoco */
        for (int caso = 0; caso < 3; caso++) {
            mundo_init(&w, SALA_PASILLO_L); w.sala.bloques = col_larga(SALA_PASILLO_L);
            int v = 0; while (w.obj[v].tipo != COSA_VAINA) v++;
            CHECK(w.obj[v].dir == 1, "la primera vaina del pasillo no mira a la derecha");
            w.obj[0] = w.obj[v]; w.n_obj = 1;
            int vx = w.obj[0].x / SUB, tiros = 0;
            if (caso == 2) {
                memcpy(muro, w.sala.bloques, sizeof muro);
                for (int f = 0; f < 14; f++) muro[f * 160 + (vx + 56) / 16] = 15;
                w.sala.bloques = muro;
            }
            for (int n = 0; n < 900; n++) {
                w.j.x = (vx + (caso == 1 ? -100 : 100)) * SUB; w.j.y = 200 * SUB; w.j.energia = 99;
                mundo_paso(&w, 0);
                for (int i = 0; i < TIRO_MAX; i++) tiros += w.tiro[i].vida >= 149;
            }
            CHECK(caso ? !tiros : tiros >= 5, "vaina con SERA %s: %d tiros", caso == 0 ? "delante" : caso == 1 ? "detrás" : "tras una pared", tiros);
        }
        /* en todas las salas, con SERA pasando y saltando entre los enemigos: cada tiro sale hacia ella y con la vista libre */
        int total = 0;
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int e = 0; e < salas[s].n_cosas; e++) {
                const Cosa *c = &salas[s].cosas[e];
                if (c->tipo != COSA_VAINA && c->tipo != COSA_SOLDADO && c->tipo != COSA_MANIQUI) continue;
                mundo_init(&w, s); if (sala_es_larga(s)) w.sala.bloques = col_larga(s);
                w.j.x = c->x * SUB; w.j.y = c->y * SUB;
                for (int q = 0; q < 90 && sala_caja(&w.sala, c->x - J_ANCHO / 2, w.j.y / SUB - J_ALTO, c->x + J_ANCHO / 2 - 1, w.j.y / SUB - 1); q++) w.j.y -= SUB;
                for (int n = 0; n < 1500 && !w.pasar; n++) {
                    uint8_t antes[TIRO_MAX];
                    for (int i = 0; i < TIRO_MAX; i++) antes[i] = w.tiro[i].vida;
                    int jx = w.j.x / SUB, jy = w.j.y / SUB, h = jugador_alto(&w.j);
                    w.j.energia = 99;
                    mundo_paso(&w, (n / 110 & 1 ? BTN_IZQ : BTN_DER) | (n % 70 < 24 ? BTN_SALTO : 0));
                    for (int i = 0; i < TIRO_MAX; i++) {
                        const Tiro *t = &w.tiro[i];
                        if (!t->vida || t->vida <= antes[i]) continue;
                        total++;
                        int tx = (t->x - t->vx) / SUB, ty = (t->y - t->vy) / SUB, libre = 0;
                        CHECK((t->vx > 0) == (w.j.x > t->x - t->vx - 34 * SUB * (t->vx > 0 ? 1 : -1)), "sala %d: un tiro sale de espaldas a SERA", s);
                        for (int ojo = -28; ojo <= 0 && !libre; ojo += 2)
                            for (int p = 0; p < 2 && !libre; p++) {
                                int by = p ? jy - h + 6 : jy - h / 2, k = 0;
                                while (k < 64 && !sala_solida(&w.sala, tx + (jx - tx) * k / 64, ty + ojo + (by - ty - ojo) * k / 64)) k++;
                                libre = k == 64;
                            }
                        CHECK(libre, "sala %d: un tiro desde %d,%d a SERA en %d,%d con algo en medio", s, tx, ty, jx, jy);
                    }
                }
            }
        CHECK(total > 60, "los enemigos casi no disparan: %d tiros en todas las salas", total);
        printf("tiros revisados: %d\n", total);
        aj.mejoras = mejoras;
    }
    /* al entrar a una sala larga por cualquier puerta, dos segundos quieta sin que nada la toque. De las salas viejas no lo
     * cumplen 2, 7, 21, 22 y 24: se arregla al rehacerlas en largo */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        for (int s = 0; s < SALAS_N; s++) for (int i = 0; sala_es_juego(s) && i < salas[s].n_puertas; i++) {
            partida_nueva(&partida); aj.mejoras = M_CHISPA;
            mundo_init(&w, s); w.pasar = i + 1; cruzar(&w);
            int id = w.sala_id, e0 = w.j.energia, golpe = -1;
            if (!sala_es_larga(id)) continue;
            for (int n = 0; n < 120 && golpe < 0 && !w.pasar; n++) { mundo_paso(&w, 0); if (w.j.energia < e0) golpe = n; }
            CHECK(golpe < 0, "de la sala %d a la %d (puerta %d): la golpean a los %d cuadros", s, id, i, golpe);
        }
        partida = antes; aj.mejoras = mejoras;
    }
    /* la ferretería en largo: sin la Barrida no se llega a la salida de emergencia; se toma en el banco, y con ella se pasa por
       debajo del estante caído, de ida y de vuelta */
    {
        static Mundo w;
        Partida antes = partida; uint16_t mejoras = aj.mejoras;
        partida_nueva(&partida); aj.mejoras = partida.mejoras;
        int alto;
        for (int k = 0; k < 2; k++) {
            unsigned a = explorar(SALA_FERRETERIA_L, k ? M_CHISPA | M_DOBLE : 0, k, 60, 200, &alto);
            CHECK(a == 1 && alto == 96, "en la ferretería, sin la Barrida%s llega a las puertas %x y pisa a %d", k ? " y con doble salto" : "", a, alto);
        }
        aj.mejoras = 0;
        mundo_init(&w, SALA_FERRETERIA_L); w.sala.bloques = col_larga(SALA_FERRETERIA_L);
        for (int i = 0; i < w.n_obj; i++) if (w.obj[i].tipo != COSA_BARRIDA) w.obj[i].activo = 0;
        jugador_init(&w.j, 1160, 200);
        for (int n = 0; n < 160; n++) mundo_paso(&w, (n < 20 || (n > 30 && w.j.x / SUB < 1222) ? BTN_DER : 0) | (n > 24 && n < 34 ? BTN_SALTO : 0));     /* se sube y camina hasta ella */
        CHECK(aj.mejoras & M_BARRIDA, "saltando al banco no toma la Barrida (x=%d y=%d)", (int)(w.j.x / SUB), (int)(w.j.y / SUB));
        for (int vuelta = 0; vuelta < 2; vuelta++) for (int con = 0; con < 2; con++) {
            uint8_t d = vuelta ? BTN_IZQ : BTN_DER;
            aj.mejoras = con ? M_BARRIDA : 0;
            mundo_init(&w, SALA_FERRETERIA_L); w.sala.bloques = col_larga(SALA_FERRETERIA_L); w.n_obj = 0;
            jugador_init(&w.j, vuelta ? 1530 : 1272, 200);
            for (int n = 0; n < 260; n++) {
                int x = w.j.x / SUB, ya = vuelta ? x < 1446 : x > 1306;
                mundo_paso(&w, d | BTN_DISPARO | (ya && n % 2 ? BTN_ABAJO : 0));
                if (w.pasar || (vuelta && w.j.x / SUB < 1300)) break;
            }
            int x = w.j.x / SUB, paso = vuelta ? x < 1320 : x > 1432;
            CHECK(paso == con, "%s la Barrida, %s: queda en x=%d", con ? "con" : "sin", vuelta ? "de vuelta" : "de ida", x);
        }
        for (int s = SALA_N1_PRIMERA; s < SALAS_N; s++)
            for (int i = 0; i < salas[s].n_puertas; i++) {
                CHECK(salas[s].puertas[i].destino != SALA_N1_FERRETERIA, "la sala %d todavía lleva a la ferretería vieja", s);
                if (salas[s].puertas[i].destino != SALA_FERRETERIA_L) continue;
                mundo_init(&w, s); w.pasar = i + 1; cruzar(&w);
                int x = w.j.x / SUB, y = w.j.y / SUB;
                CHECK(w.sala_id == SALA_FERRETERIA_L && !sala_caja(&w.sala, x - J_ANCHO / 2, y - J_ALTO, x + J_ANCHO / 2 - 1, y - 1), "de la sala %d llega mal a la ferretería (%d,%d)", s, x, y);
                for (int n = 0; n < 60; n++) mundo_paso(&w, 0);
                CHECK(!w.pasar && w.j.en_suelo && w.j.y / SUB == 200, "de la sala %d no queda de pie en la ferretería", s);
            }
        partida = antes; aj.mejoras = mejoras;
    }
    /* salas largas: SERA camina hasta la puerta, cruza, llega apoyada y puede volver */
    {
        static Mundo w;
        mundo_init(&w, SALA_L1);
        w.sala.bloques = col_larga(SALA_L1);
        CHECK(w.sala.w == 320 && w.sala.h == 56, "la sala de prueba no es de 8x2 pantallas: %dx%d tiles", w.sala.w, w.sala.h);
        for (int i = 0; i < 60; i++) mundo_paso(&w, 0);
        CHECK(w.j.en_suelo, "SERA no se apoya en la sala larga");
        w.j.x = (320 * 8 - 60) * SUB;
        uint32_t vis = partida.visitadas;
        int n = 0;
        while (!w.pasar && n < 200) { mundo_paso(&w, BTN_DER); n++; }
        CHECK(w.pasar, "la puerta de la sala larga no se activó (x=%d)", (int)(w.j.x / SUB));
        if (w.pasar) {
            cruzar(&w);
            CHECK(w.sala_id == SALA_L2, "la puerta llevó a la sala %d", w.sala_id);
            w.sala.bloques = col_larga(SALA_L2);
            CHECK(partida.visitadas == vis, "una sala larga marcó el mapa del nivel 1");
            CHECK(!sala_caja(&w.sala, w.j.x / SUB - 8, w.j.y / SUB - 56, w.j.x / SUB + 7, w.j.y / SUB - 1), "SERA llegó dentro de la pared");
            for (int i = 0; i < 20; i++) mundo_paso(&w, 0);
            CHECK(!w.pasar && w.j.en_suelo, "al llegar a la sala de bombas no quedó apoyada");
            for (n = 0; !w.pasar && n < 200; n++) mundo_paso(&w, BTN_IZQ);
            CHECK(w.pasar, "no se puede volver a la estación");
        }
    }

    if (fallos) { printf("%d fallas\n", fallos); return 1; }
    printf("todo bien\n");
    return 0;
}
