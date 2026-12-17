# Recursos de Manikin. Los PNG salen de tools/art/gen_provisional.py; las paletas reales están en inc/paletas_gen.h.
TILESET ts_sala    "gfx/sala_prueba.png" BEST ALL
MAP     map_sala   "gfx/sala_prueba.png" ts_sala BEST 0
IMAGE   img_ciudad "gfx/ciudad.png" BEST ALL
SPRITE  spr_sera   "sprite/sera.png" 8 9 FAST 0
SPRITE  spr_chispa "sprite/chispa.png" 1 1 NONE 3
SPRITE  spr_dron       "sprite/dron.png" 2 2 FAST 0
SPRITE  spr_cable      "sprite/cable.png" 1 1 NONE 0
SPRITE  spr_blanco     "sprite/blanco.png" 2 2 NONE 0
SPRITE  spr_rastreador "sprite/rastreador.png" 2 2 NONE 0
SPRITE  spr_toma       "sprite/toma.png" 2 1 NONE 0
SPRITE  spr_electrico  "sprite/electrico.png" 2 1 NONE 0
TILESET ts_hud         "gfx/hud.png" NONE NONE
TILESET ts_fuente      "gfx/fuente.png" NONE NONE
SPRITE  spr_lluvia     "sprite/lluvia.png" 1 4 NONE 0
SPRITE  spr_brasa      "sprite/brasa.png" 1 1 NONE 0
TILESET ts_acentos     "gfx/acentos.png" NONE NONE
# Pantalla de título y de opciones: fondo del planeta aprobado por Edwin (17 dic), sin cambios, y la fuente del menú.
# Los hace tools/menu/menu_res.py desde docs/img/menu/fondo_menu.png.
IMAGE   img_menu       "gfx/menu_fondo.png" NONE ALL
TILESET ts_fuente_menu "gfx/fuente_menu.png" NONE NONE
TILESET ts_menu_sera   "gfx/menu_sera.png" NONE NONE
TILESET ts_pausa_ui    "gfx/pausa_ui.png" NONE NONE
TILESET ts_pausa_sera  "gfx/pausa_sera.png" NONE NONE
