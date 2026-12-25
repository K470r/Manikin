# Recursos de Manikin. Los PNG salen de tools/art/gen_provisional.py; las paletas reales están en inc/paletas_gen.h.
TILESET ts_sala    "gfx/sala_prueba.png" BEST ALL
MAP     map_sala   "gfx/sala_prueba.png" ts_sala BEST 0
IMAGE   img_ciudad "gfx/ciudad.png" BEST ALL
SPRITE  spr_sera   "sprite/sera.png" 8 9 NONE 0
SPRITE  spr_chispa "sprite/chispa.png" 1 1 NONE 3
SPRITE  spr_dron       "sprite/dron.png" 2 2 FAST 0
SPRITE  spr_cable      "sprite/cable.png" 1 1 NONE 0
SPRITE  spr_blanco     "sprite/blanco.png" 2 2 NONE 0
SPRITE  spr_rastreador "sprite/rastreador.png" 2 2 NONE 0
SPRITE  spr_toma       "sprite/toma.png" 2 1 NONE 0
SPRITE  spr_electrico  "sprite/electrico.png" 2 1 NONE 0
# Nivel 1: los 6 enemigos aprobados (imagen fija, tools/enemigos/sprites_juego.py) y los objetos
# (tools/objetos/sprites_objetos.py), todos en PAL3 del nivel 1 (inc/pal_n1.h).
SPRITE  spr_en_rastreador "sprite/en_rastreador.png" 9 7 NONE 0
SPRITE  spr_en_terrestre  "sprite/en_terrestre.png" 9 7 NONE 0
SPRITE  spr_en_roedor     "sprite/en_roedor.png" 9 5 NONE 0
SPRITE  spr_en_maniqui    "sprite/en_maniqui.png" 5 8 NONE 0
SPRITE  spr_en_vaina      "sprite/en_vaina.png" 6 7 NONE 0
SPRITE  spr_en_soldado    "sprite/en_soldado.png" 8 11 NONE 0
SPRITE  spr_ob_fragmento  "sprite/ob_fragmento.png" 2 2 NONE 0
SPRITE  spr_ob_celda      "sprite/ob_celda.png" 2 3 NONE 0
SPRITE  spr_ob_chispa     "sprite/ob_chispa.png" 2 2 NONE 0
SPRITE  spr_ob_barrida    "sprite/ob_barrida.png" 2 2 NONE 0
SPRITE  spr_ob_orbe       "sprite/ob_orbe.png" 1 1 NONE 0
SPRITE  spr_ob_tiro       "sprite/ob_tiro.png" 1 1 NONE 0
SPRITE  spr_ob_espora     "sprite/ob_espora.png" 1 1 NONE 0
SPRITE  spr_ob_vapor      "sprite/ob_vapor.png" 2 8 NONE 0
SPRITE  spr_ob_chispazo   "sprite/ob_chispazo.png" 2 2 NONE 0
TILESET ts_hud         "gfx/hud.png" NONE NONE
TILESET ts_fuente      "gfx/fuente.png" NONE NONE
SPRITE  spr_lluvia     "sprite/lluvia.png" 1 4 NONE 0
SPRITE  spr_brasa      "sprite/brasa.png" 1 1 NONE 0
SPRITE  spr_humo       "sprite/humo.png" 4 4 NONE 0 NONE NONE
TILESET ts_acentos     "gfx/acentos.png" NONE NONE
# Pantalla de título y de opciones: fondo del planeta aprobado por Edwin (17 dic), sin cambios, y la fuente del menú.
# Los hace tools/menu/menu_res.py desde docs/img/menu/fondo_menu.png.
IMAGE   img_menu       "gfx/menu_fondo.png" NONE ALL
TILESET ts_fuente_menu "gfx/fuente_menu.png" NONE NONE
TILESET ts_menu_sera   "gfx/menu_sera.png" NONE NONE
TILESET ts_pausa_ui    "gfx/pausa_ui.png" NONE NONE
TILESET ts_pausa_sera  "gfx/pausa_sera.png" NONE NONE
