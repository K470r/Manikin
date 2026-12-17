#!/usr/bin/env python3
"""Hoja de las imágenes fijas de la intro (versión Genesis), para que Edwin las apruebe antes de animar.
Uso: python3 tools/intro/hoja_intro.py SALIDA.png"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "img", "intro")
TOMAS = [("esc1_orbita_genesis.png", "1. La llegada de la extinción"),
         ("esc2_servidores_genesis.png", "2. El despertar en la oscuridad"),
         ("esc3_puerto_genesis.png", "3. El error humano: el puerto"),
         ("esc3_haz_genesis.png", "3. El error humano: el haz"),
         ("esc4_corte_genesis_1.png", "4. Descenso al núcleo: las cuevas"),
         ("esc4_corte_genesis_2.png", "4. Descenso al núcleo: el núcleo"),
         ("esc5_tunel_genesis.png", "5. La huida por el cable"),
         ("esc6_amplia_genesis.png", "6. El maniquí despierta: la tienda"),
         ("esc6_cerca_genesis.png", "6. El maniquí despierta: la chispa")]
E = 2; CW, CH = 320 * E, 168 * E; ET = 34
fn = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f = ImageFont.truetype(fn, 22) if os.path.exists(fn) else ImageFont.load_default()
hoja = Image.new("RGB", (3 * CW + 4 * 12, 3 * (CH + ET) + 4 * 12), (14, 15, 18))
d = ImageDraw.Draw(hoja)
for i, (arch, txt) in enumerate(TOMAS):
    im = Image.open(os.path.join(D, arch)).convert("RGB")
    if im.size[1] == 224:
        im = im.crop((0, 8, 320, 176))
    im = im.resize((CW, CH), Image.NEAREST)
    x, y = 12 + (i % 3) * (CW + 12), 12 + (i // 3) * (CH + ET + 12)
    hoja.paste(im, (x, y + ET)); d.text((x, y + 4), txt, fill=(220, 225, 235), font=f)
hoja.save(sys.argv[1] if len(sys.argv) > 1 else "/tmp/hoja_intro.png")
