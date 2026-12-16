/* Pruebas del núcleo en el PC: física de SERA contra la sala de prueba. */
#include <stdio.h>
#include <stdlib.h>
#include "core/jugador.h"

static int fallos;
#define CHECK(c, ...) do { if (!(c)) { printf("FALLA %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); fallos++; } } while (0)

static Sala sala = { &sala_prueba_col[0][0], SALA_PRUEBA_W, SALA_PRUEBA_H };

int main(void)
{
    Jugador j;
    /* cae y se posa en el piso de abajo (fila 58 -> y = 464) */
    jugador_init(&j, 40, 400);
    for (int i = 0; i < 120; i++) jugador_paso(&j, &sala, 0);
    CHECK(j.en_suelo, "no llegó al suelo");
    CHECK((j.y >> 8) == 464, "pies en %ld, se esperaba 464", (long)(j.y >> 8));

    /* camina a la derecha a velocidad máxima */
    int32_t x0 = j.x;
    for (int i = 0; i < 60; i++) jugador_paso(&j, &sala, BTN_DER);
    CHECK(j.vx == J_VMAX, "vx=%d", j.vx);
    CHECK(j.x > x0 + 100 * SUB, "avanzó poco: %ld px", (long)((j.x - x0) >> 8));
    CHECK(j.anim == ANIM_CORRE, "anim=%d", j.anim);

    /* salto completo: sube unos 80 px */
    for (int i = 0; i < 30; i++) jugador_paso(&j, &sala, 0);
    int32_t suelo = j.y, alto = j.y;
    jugador_paso(&j, &sala, BTN_SALTO);
    for (int i = 0; i < 80; i++) { jugador_paso(&j, &sala, BTN_SALTO); if (j.y < alto) alto = j.y; }
    int32_t h = (suelo - alto) >> 8;
    CHECK(h >= 72 && h <= 90, "salto de %ld px", (long)h);
    CHECK(j.en_suelo && j.y == suelo, "no volvió al suelo");

    /* salto corto: soltar el botón enseguida */
    alto = j.y;
    jugador_paso(&j, &sala, BTN_SALTO);
    for (int i = 0; i < 60; i++) { jugador_paso(&j, &sala, i < 3 ? BTN_SALTO : 0); if (j.y < alto) alto = j.y; }
    CHECK(((suelo - alto) >> 8) < 30, "salto corto de %ld px", (long)((suelo - alto) >> 8));

    /* la columna en x=56..57 (448..463 px) detiene al jugador */
    jugador_init(&j, 400, 464);
    for (int i = 0; i < 200; i++) jugador_paso(&j, &sala, BTN_DER);
    CHECK((j.x >> 8) + J_ANCHO / 2 <= 448 && (j.x >> 8) > 420, "atravesó la columna: x=%ld", (long)(j.x >> 8));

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

    /* apuntar arriba: la chispa sube desde la mano; en diagonal sube y avanza */
    jugador_init(&j, 100, 464);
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

    /* girar: al cambiar de dirección en el suelo se ve la animación de giro */
    jugador_init(&j, 300, 464);
    for (int i = 0; i < 5; i++) jugador_paso(&j, &sala, 0);
    jugador_paso(&j, &sala, BTN_IZQ);
    CHECK(j.mira_izq && j.anim == ANIM_GIRA, "no giró (anim %d)", j.anim);

    /* correr: los cuadros de la carrera avanzan con la distancia */
    for (int i = 0; i < 40; i++) jugador_paso(&j, &sala, BTN_IZQ);
    CHECK(j.anim == ANIM_CORRE, "anim %d", j.anim);

    if (fallos) { printf("%d fallas\n", fallos); return 1; }
    printf("todo bien\n");
    return 0;
}
