"""Ayudas comunes de las escenas de la intro: cámara que mira a un punto, sol, proyección de puntos 3D a la pantalla
y el acabado en numpy (halo de luces, viñeta, grano), con el formato de cine de la intro:

Pantalla de la Genesis 320x224. La imagen va en 320x168 (21 filas de tiles) entre una franja negra arriba (8 px) y
el texto abajo (48 px, plano de ventana). Se renderiza al doble (640x336) y se reduce.
"""
import math, os
import numpy as np

W, H = 320, 168            # imagen de la escena en la Genesis
ARRIBA = 8                 # franja negra de arriba
PANT_H = 224


def mirar(loc, objetivo, giro=0.0):
    from mathutils import Vector, Euler, Matrix
    d = Vector(objetivo) - Vector(loc)
    q = d.to_track_quat("-Z", "Y")
    if giro:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), giro)
    return q.to_euler()


def sol(bl, direccion, energia=4.0, color=(1.0, 0.95, 0.88), angulo=0.02):
    from mathutils import Vector
    d = Vector(direccion).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    return bl.luz("sol", "SUN", (0, 0, 0), rot, energia, color, tam=angulo)


def proyectar(puntos):
    """Puntos 3D del mundo -> (x, y) en píxeles del render y profundidad. Usa la cámara de la escena."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    esc = bpy.context.scene; cam = esc.camera
    rw, rh = esc.render.resolution_x, esc.render.resolution_y
    out = []
    for p in puntos:
        v = world_to_camera_view(esc, cam, Vector(p))
        out.append((v.x * rw, (1 - v.y) * rh, v.z))
    return np.array(out)


def leer_png(ruta):
    from PIL import Image
    a = np.asarray(Image.open(ruta), float) / 255.0
    return a


def a_lineal(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def a_srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def desenfoque(a, r):
    """Desenfoque gaussiano aproximado con tres cajas (sin scipy)."""
    if r <= 0: return a
    out = a.copy()
    k = max(1, int(r))
    for _ in range(3):
        for eje in (0, 1):
            c = np.cumsum(np.pad(out, [(k + 1, k) if i == eje else (0, 0) for i in range(out.ndim)], mode="edge"), axis=eje)
            sl_a = [slice(None)] * out.ndim; sl_b = [slice(None)] * out.ndim
            sl_a[eje] = slice(2 * k + 1, None); sl_b[eje] = slice(0, -(2 * k + 1))
            out = (c[tuple(sl_a)] - c[tuple(sl_b)]) / (2 * k + 1)
    return out


def halo(lin, umbral=0.8, radios=(2, 6, 16), fuerza=0.5):
    """Brillo que se derrama de las luces fuertes (en luz lineal)."""
    luz = np.clip(lin - umbral, 0, None)
    h = sum(desenfoque(luz, r) for r in radios) / len(radios)
    return lin + h * fuerza


def vineta(img, fuerza=0.35):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    return img * (1 - fuerza * np.clip(d - 0.3, 0, 1))[..., None]


def trazo(lin, x0, y0, x1, y1, color, ancho=1.0, n=None):
    """Raya aditiva de (x0,y0) a (x1,y1) que se apaga hacia (x0,y0): estela de una cápsula."""
    h, w = lin.shape[:2]
    largo = math.hypot(x1 - x0, y1 - y0)
    n = n or max(2, int(largo * 2))
    for i in range(n):
        t = i / (n - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        k = t ** 1.6
        xi, yi = int(x), int(y)
        if 0 <= xi < w and 0 <= yi < h:
            lin[yi, xi] += np.array(color) * k
            if ancho > 1:
                for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                    if 0 <= xi + dx < w and 0 <= yi + dy < h:
                        lin[yi + dy, xi + dx] += np.array(color) * k * 0.35


def estrellas(h, w, semilla=5, cantidad=900, polvo=0.0):
    rng = np.random.default_rng(semilla)
    lin = np.zeros((h, w, 3))
    ys, xs = rng.integers(0, h, cantidad), rng.integers(0, w, cantidad)
    b = rng.random(cantidad) ** 6 * 1.5 + 0.02
    tinte = rng.random(cantidad)
    col = np.stack([0.8 + 0.2 * tinte, 0.85 + 0.1 * tinte, 1.0 - 0.15 * tinte], 1)
    lin[ys, xs] += col * b[:, None]
    # algo de polvo de galaxia: banda tenue
    yy, xx = np.mgrid[0:h, 0:w]
    banda = np.exp(-((yy - 0.25 * h - 0.35 * xx * h / w) / (0.18 * h)) ** 2)
    ruido = rng.random((h // 4 + 1, w // 4 + 1)).repeat(4, 0).repeat(4, 1)[:h, :w]
    lin += (banda * (0.6 + 0.4 * desenfoque(ruido, 3)) * polvo)[..., None] * np.array([0.6, 0.55, 0.9])
    return lin


def formato_cine(img320):
    """Imagen 320x168 -> pantalla 320x224 con la franja negra de arriba y el lugar del texto abajo."""
    out = np.zeros((PANT_H, W, 3))
    out[ARRIBA:ARRIBA + H] = img320
    return out


def cielo(mundo, arriba=(0.02, 0.025, 0.05), abajo=(0.05, 0.08, 0.16), fuerza=1.0):
    """Mundo con degradado: oscuro arriba y azul del planeta abajo, para que el metal tenga qué reflejar. No se ve
    en cámara (la cámara ve negro y las estrellas van en numpy)."""
    n, l = mundo.node_tree.nodes, mundo.node_tree.links
    bg = n["Background"]
    tc = n.new("ShaderNodeTexCoord"); sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Generated"], sep.inputs[0])
    r = n.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[0].color = (*abajo, 1)
    r.color_ramp.elements[1].position = 0.6; r.color_ramp.elements[1].color = (*arriba, 1)
    l.new(sep.outputs["Z"], r.inputs["Fac"])
    lp = n.new("ShaderNodeLightPath")
    mx = n.new("ShaderNodeMixRGB")
    l.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"])
    l.new(r.outputs["Color"], mx.inputs[1]); mx.inputs[2].default_value = (0, 0, 0, 1)
    l.new(mx.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = fuerza
