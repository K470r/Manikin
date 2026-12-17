#!/usr/bin/env python3
"""Arma la hoja de etapas de SERA para aprobar: arriba las cinco etapas en 3D (hoja.png de blender_etapas.py) y
abajo cada una como sprite de la Genesis (64x72, 15 colores de PAL2), ampliado 3 veces.

Uso: python3 tools/sera/etapas_hoja.py DIR_RENDERS SALIDA.png
"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "jefes"))
sys.path.insert(0, os.path.join(AQUI, "..", "realista"))
import conv
from estrella2_fija import sprite_sera

NOMBRES = ["1. Despertar (tienda)", "2. Ciudad destruida", "3. Base militar", "4. Selva y cuevas",
           "5. Magma y núcleo abisal"]
NOTAS = ["Maniquí limpio, visor y núcleo cian", "Rayones, polvo y el cañón", "Placas militares sobre cables",
         "Barro, hombrera arrancada", "Quemada, sin placas, gabardina rota"]
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else "/tmp/etapas"
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(d, "hoja_etapas.png")
    hoja = Image.open(os.path.join(d, "hoja.png")).convert("RGB")
    W, Hh = hoja.size
    alto = Hh + 70 + 72 * 3 + 40
    lienzo = Image.new("RGB", (W, alto), (18, 19, 22))
    lienzo.paste(hoja, (0, 0))
    dib = ImageDraw.Draw(lienzo)
    f1 = ImageFont.truetype(FUENTE, 22); f2 = ImageFont.truetype(FUENTE, 16)
    paso = W // 5
    for i in range(5):
        cx = paso * i + paso // 2
        dib.text((cx, Hh + 10), NOMBRES[i], font=f1, fill=(230, 230, 230), anchor="mt")
        dib.text((cx, Hh + 40), NOTAS[i], font=f2, fill=(160, 165, 170), anchor="mt")
        img, msk = sprite_sera(os.path.join(d, "sprite_%d.png" % (i + 1)))
        rgb = conv.png(conv.ajustar(img))
        fondo = np.array([40, 42, 50], np.uint8)
        rgb = np.where(msk[..., None], rgb, fondo)
        sp = Image.fromarray(rgb).resize((64 * 3, 72 * 3), Image.NEAREST)
        lienzo.paste(sp, (cx - 96, Hh + 70))
    dib.text((W // 2, alto - 28), "Abajo: cada etapa como sprite de la Genesis (64x72, 15 colores), ampliado 3 veces",
             font=f2, fill=(140, 145, 150), anchor="mt")
    lienzo.save(out)
    print("listo", out)


if __name__ == "__main__":
    main()
