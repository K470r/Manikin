#!/usr/bin/env python3
"""Fondo del centro comercial para la pelea con La Estrella del Escaparate, con sombreado tipo cómic (pedido de Edwin,
17 dic: el fondo anterior se veía gris y sin formas).

En vez de un render fotográfico que después se baja a pocos colores, aquí Blender solo calcula cuatro pasadas
exactas a 320 x 224 (sin suavizado: cada píxel de la Genesis es un rayo al centro del píxel):
- clase.png: qué material es cada píxel (una clase por material: columna, vitrina, letrero rosado...);
- luz.png: cuánta luz recibe (todo blanco mate, con sombras de un sol de costado y de las luces de las tiendas);
- prof.png (16 bits): distancia a la cámara, para los contornos de silueta;
- normal.png: hacia dónde mira cada superficie, para los contornos de pliegue.
`estrella_comic_fija.py` convierte eso en 3 o 4 tonos planos por clase con paletas escogidas a mano y le dibuja el
contorno oscuro.

Cámara ortográfica de frente (como un juego de plataformas): 1 m = 40 píxeles y cada múltiplo de 0,2 m cae justo en el
borde de un tile de 8 píxeles. Así las piezas que se repiten (columnas, baranda, vigas del techo, persianas) dan los
mismos tiles y la Genesis los guarda una sola vez: son piezas modulares.

Uso: python3 tools/jefes/blender_comic_fondo.py SALIDA_DIR [muestras_luz]
"""
import sys, os, math, random
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "art3d"))
import bpy
from mathutils import Vector, Matrix, Euler
import bl

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/comic"
MUESTRAS = int(sys.argv[2]) if len(sys.argv) > 2 else 48
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(5)
bl.CAJA_APLICA = True
W, H = 320, 224
Z_CENTRO = 2.1          # fila 0 = z 4,9 m; fila 196 = piso (z 0); fila 224 = z -0,7

esc = bl.nueva_escena()
F = bl.coleccion("fondo")

# ---------------------------------------------------------------- clases (una por material)
# tipo: "mate" recibe luz; "luz" brilla con su propia fuerza; "cielo" brilla según las nubes; "agujero" no se ve.
CLASES = {}


def clase(nombre, tipo="mate", fuerza=1.0, sucio=0.0, alb=0.8):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    k = len(CLASES) + 1
    CLASES[nombre] = dict(k=k, tipo=tipo, fuerza=fuerza, sucio=sucio, alb=alb, mat=m)
    return m


CIELO = clase("cielo", "cielo")
LUNA = clase("luna", "luz", 3.0)
NUBE = clase("nube", alb=0.9)
ACERO_TECHO = clase("acero_techo", sucio=0.3, alb=0.5)
BRILLO_ALTO = clase("brillo_alto", "luz", 1.0)        # reflejo en los vidrios del techo
GRIETA = clase("grieta", "luz", 0.0)                   # siempre contorno
BARANDA = clase("baranda", sucio=0.2, alb=0.6)
PASAMANOS = clase("pasamanos")
BRILLO_BAJO = clase("brillo_bajo", "luz", 1.0)        # reflejo en vitrinas y paneles de la baranda
LOSA = clase("losa", sucio=0.25, alb=0.5)
FASCIA = clase("fascia", sucio=0.2)
NEON_ROSA = clase("neon_rosa", "luz", 1.0)
NEON_CIAN = clase("neon_cian", "luz", 1.0)
NEON_AMARILLO = clase("neon_amarillo", "luz", 1.0)
NEON_VERDE = clase("neon_verde", "luz", 1.0)
LETRA_APAGADA = clase("letra_apagada")
COLUMNA = clase("columna", sucio=0.2)
MARCO = clase("marco")
ZOCALO = clase("zocalo", sucio=0.4)
INTERIOR_LUZ = clase("interior_luz")                   # tienda con la luz de emergencia prendida
INTERIOR_OSC = clase("interior_osc", alb=0.4)                   # tienda a oscuras
REPISA = clase("repisa")
CAJA_ROSA = clase("caja_rosa"); CAJA_CIAN = clase("caja_cian"); CAJA_AMARILLA = clase("caja_amarilla")
MANIQUI = clase("maniqui", alb=0.6)
PERSIANA = clase("persiana", sucio=0.5, alb=0.55)
OXIDO = clase("oxido")
LAMPARA = clase("lampara", "luz", 1.0)
PENDON = clase("pendon", sucio=0.3)
PENDON_LETRA = clase("pendon_letra")
PISO = clase("piso", alb=0.35)
PISO_BORDE = clase("piso_borde")
JUNTA = clase("junta", "luz", 0.0)
ESCALERA = clase("escalera", sucio=0.3, alb=0.55)
PELDANO = clase("peldano")
GOMA = clase("goma")
MACETA = clase("maceta", sucio=0.4)
HOJA_SECA = clase("hoja_seca")
TRONCO = clase("tronco")
ESCOMBRO = clase("escombro", sucio=0.5)
BANCA = clase("banca")
CARRO = clase("carro")
PANTALLA = clase("pantalla", "luz", 1.0)


def construir(nombre, pase):
    c = CLASES[nombre]; m = c["mat"]
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    sal = n.new("ShaderNodeOutputMaterial")
    if pase == "clase":
        e = n.new("ShaderNodeEmission"); v = c["k"] * 4 / 255.0
        e.inputs["Color"].default_value = (v, v, v, 1); e.inputs["Strength"].default_value = 1.0
        l.new(e.outputs[0], sal.inputs["Surface"]); return
    if pase == "prof":
        cd = n.new("ShaderNodeCameraData"); dv = n.new("ShaderNodeMath"); dv.operation = "DIVIDE"
        dv.inputs[1].default_value = 128.0
        l.new(cd.outputs["View Z Depth"], dv.inputs[0])
        e = n.new("ShaderNodeEmission"); l.new(dv.outputs[0], e.inputs["Color"])
        l.new(e.outputs[0], sal.inputs["Surface"]); return
    if pase == "normal":
        g = n.new("ShaderNodeNewGeometry")
        mp = n.new("ShaderNodeVectorMath"); mp.operation = "MULTIPLY_ADD"
        mp.inputs[1].default_value = (0.5, 0.5, 0.5); mp.inputs[2].default_value = (0.5, 0.5, 0.5)
        l.new(g.outputs["Normal"], mp.inputs[0])
        e = n.new("ShaderNodeEmission"); l.new(mp.outputs[0], e.inputs["Color"])
        l.new(e.outputs[0], sal.inputs["Surface"]); return
    # pase de luz
    if c["tipo"] == "luz":
        e = n.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = c["fuerza"]
        l.new(e.outputs[0], sal.inputs["Surface"]); return
    if c["tipo"] == "cielo":
        # cielo de noche en franjas horizontales (más claro abajo): filas parejas = tiles repetidos
        g = n.new("ShaderNodeNewGeometry")
        sp = n.new("ShaderNodeSeparateXYZ"); l.new(g.outputs["Position"], sp.inputs[0])
        ra = bl.rampa(n, (1, 1, 1), (0, 0, 0), 3.0, 5.0)
        mr = n.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 3.0; mr.inputs["From Max"].default_value = 5.0
        mr.inputs["To Min"].default_value = 1.0; mr.inputs["To Max"].default_value = 0.0
        l.new(sp.outputs["Z"], mr.inputs["Value"]); l.new(mr.outputs["Result"], ra.inputs["Fac"])
        ra.color_ramp.elements[0].position = 0.0; ra.color_ramp.elements[1].position = 1.0
        ra.color_ramp.elements[0].color = (0, 0, 0, 1); ra.color_ramp.elements[1].color = (1, 1, 1, 1)
        e = n.new("ShaderNodeEmission"); l.new(ra.outputs["Color"], e.inputs["Color"])
        l.new(e.outputs[0], sal.inputs["Surface"]); return
    b = n.new("ShaderNodeBsdfDiffuse"); b.inputs["Roughness"].default_value = 1.0
    if c["sucio"] > 0:
        # manchas de mugre con borde duro: al bajar a 3 tonos quedan como manchas de cómic
        g = n.new("ShaderNodeNewGeometry")
        r = bl.ruido(n, 1.6, 6, g.outputs["Position"], l, 0.5)
        a = c["alb"]
        ra = bl.rampa(n, (a, a, a), (a * (1 - 0.55 * c["sucio"]),) * 3, 0.56, 0.62)
        l.new(r.outputs["Fac"], ra.inputs["Fac"])
        l.new(ra.outputs["Color"], b.inputs["Color"])
    else:
        b.inputs["Color"].default_value = (c["alb"], c["alb"], c["alb"], 1)
    l.new(b.outputs[0], sal.inputs["Surface"])


def caja(c, med, mat, rot=(0, 0, 0)):
    return bl.caja("p", c, med, mat, F, rot=rot)


def tubo(a, b, r, mat, lados=24):
    return bl.tubo("t", a, b, r, mat, F, lados=lados)


def texto(cuerpo, loc, tam, mat, alto=0.012):
    cu = bpy.data.curves.new("txt", "FONT")
    cu.body = cuerpo; cu.size = tam; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = alto
    try:
        cu.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    except Exception:
        pass
    ob = bpy.data.objects.new("txt", cu); F.objects.link(ob)
    ob.matrix_world = Matrix.LocRotScale(Vector(loc), Euler((math.pi / 2, 0, 0)), Vector((1, 1, 1)))
    cu.materials.append(mat)
    return ob


# ---------------------------------------------------------------- piezas modulares
PERIODO = 2.8                         # columna (0,4 m) + local (2,4 m) = 112 píxeles = 14 tiles
COLUMNAS = [-4.0, -1.2, 1.6, 4.4]
Y_FRENTE = 3.0                        # plano de las vitrinas
Z_TECHO_LOCAL = 2.4                   # alto de los locales (96 px)
Z_LOSA = (2.85, 3.1)                  # borde del entrepiso


def techo():
    """Fachada de vidrio del atrio (filas 0 a 72): cielo de tormenta detrás, vigas de acero cada 1,6 m (64 px),
    vidrios con reflejos y algunos rotos."""
    caja((0, 60, 2), (200, 1, 60), CIELO)
    luna = bl.esfera("luna", (-3.25, 58, 4.45), 0.3, LUNA, F)
    # nubes de tormenta: bultos aplastados, pocos y grandes (de cómic)
    for cx, cz, w in ((-1.2, 4.55, 1.6), (2.2, 3.75, 1.8), (-3.9, 3.45, 1.2)):
        for k in range(3):
            bl.esfera("nube", (cx + (k - 1) * w * 0.3, 50, cz + 0.08 * (k % 2)), w * 0.14, NUBE, F,
                      esc=(1.8, 0.6, 0.6 + 0.3 * (k % 2)))
    for x in [-6.4 + 1.6 * k for k in range(9)]:
        caja((x, 10, 4.4), (0.2, 0.3, 3.0), ACERO_TECHO)                        # parante (8 px)
    for z in (3.75, 4.55):
        caja((0, 10, z), (20, 0.3, 0.1), ACERO_TECHO)                            # travesaño
    caja((0, 10, 4.95), (20, 0.3, 0.2), ACERO_TECHO)
    for x in [-6.4 + 1.6 * k for k in range(9)]:
        for z0 in (3.25, 4.05):
            # reflejo: dos rayas diagonales por vidrio, iguales en todos los vidrios (un solo juego de tiles)
            for dx, w in ((0.35, 0.06), (0.55, 0.03)):
                caja((x + dx + 0.4, 9.8, z0 + 0.3), (w, 0.01, 0.55), BRILLO_ALTO, rot=(0, -0.6, 0))
    # vidrios rotos: grietas en estrella
    for cx, cz in ((-2.0, 4.35), (3.5, 3.55)):
        for a in range(7):
            ang = a * 0.9 + rnd.uniform(-0.2, 0.2); L = rnd.uniform(0.25, 0.5)
            caja((cx + math.cos(ang) * L / 2, 9.7, cz + math.sin(ang) * L / 2), (L, 0.01, 0.035), GRIETA, rot=(0, -ang, 0))
    # lámparas colgantes (una sola pieza repetida cada 2,8 m)
    for x in COLUMNAS[:-1]:
        x += 1.4
        tubo((x, 6, 4.9), (x, 6, 4.25), 0.01, GOMA, 8)
        tubo((x, 6, 4.25), (x, 6, 4.12), 0.16, ACERO_TECHO)
        caja((x, 5.95, 4.08), (0.26, 0.01, 0.04), LAMPARA)
    # pendón de ofertas colgando del techo (rasgado en la punta)
    pd = caja((3.1, 5.0, 4.15), (1.2, 0.04, 1.3), PENDON)
    md = pd.modifiers.new("sub", "SUBSURF"); md.levels = 4; md.subdivision_type = "SIMPLE"
    tx = bpy.data.textures.new("pliegue", "CLOUDS"); tx.noise_scale = 0.4
    md2 = pd.modifiers.new("pliegue", "DISPLACE"); md2.texture = tx; md2.strength = 0.06; md2.direction = "Y"
    texto("OFERTAS", (3.1, 4.8, 4.6), 0.24, PENDON_LETRA, alto=0.03)
    texto("70%", (3.1, 4.8, 4.22), 0.44, PENDON_LETRA, alto=0.03)
    for x in (2.6, 3.6):
        tubo((x, 5.0, 4.66), (x, 5.0, 4.95), 0.015, GOMA, 6)


def entrepiso():
    """Borde del entrepiso (filas 72 a 82) y baranda de vidrio (filas 40 a 72), en módulos de 0,8 m (32 px)."""
    caja((0, 2.0, sum(Z_LOSA) / 2), (20, 0.3, Z_LOSA[1] - Z_LOSA[0]), LOSA)
    caja((0, 1.84, Z_LOSA[0] + 0.03), (20, 0.02, 0.04), JUNTA)                       # buña del borde
    for k in range(-12, 13):
        x = 0.8 * k
        caja((x, 2.0, 3.5), (0.05, 0.05, 0.8), BARANDA)                               # poste (2 px)
        for dx, w in ((0.2, 0.05), (0.32, 0.02)):
            caja((x + 0.4 + dx - 0.2, 2.02, 3.5), (w, 0.01, 0.55), BRILLO_BAJO, rot=(0, -0.55, 0))
        caja((x + 0.4, 2.0, 3.16), (0.8, 0.03, 0.04), BARANDA)                        # zócalo de la baranda
    tubo((-10, 1.98, 3.92), (10, 1.98, 3.92), 0.045, PASAMANOS)


LOCALES = [  # (centro x, letrero, clase del neón, prendido, interior con luz, persiana baja en m)
    (-2.6, "JUGUETES", NEON_AMARILLO, True, True, 0.0),
    (0.2, "MODA", NEON_ROSA, True, True, 0.0),
    (3.0, "CAFE", NEON_VERDE, True, False, 1.35),
]


def maniqui(x, y, giro=0.0, brazo=0.0):
    """Maniquí de vitrina, liso (los de verdad de la tienda)."""
    M = Matrix.Translation((x, y, 0.35)) @ Matrix.Rotation(giro, 4, "Z")
    ps = [bl.esfera("cab", (0, 0, 1.6), 0.1, MANIQUI, F, esc=(0.85, 0.95, 1.15)),
          bl.esfera("torso", (0, 0, 1.28), 0.2, MANIQUI, F, esc=(1.0, 0.6, 1.25)),
          bl.esfera("cadera", (0, 0, 0.95), 0.17, MANIQUI, F, esc=(1.05, 0.7, 0.8)),
          bl.tubo("cuello", (0, 0, 1.43), (0, 0, 1.55), 0.04, MANIQUI, F)]
    for s in (-1, 1):
        ps.append(bl.tubo("pierna", (s * 0.08, 0, 0.92), (s * 0.09, 0.02, 0.06), 0.065, MANIQUI, F, r2=0.04))
        ang = brazo if s > 0 else 0.0
        ps.append(bl.tubo("brazo", (s * 0.21, 0, 1.42), (s * (0.27 + 0.3 * ang), 0.05, 0.95 + 0.4 * ang), 0.045, MANIQUI, F, r2=0.03))
    ps.append(bl.tubo("vara", (0, 0.05, -0.0), (0, 0.05, 0.9), 0.012, MARCO, F))
    bl.actualizar()
    for o in ps: o.matrix_world = M @ o.matrix_world


def local(cx, nombre, neon, prendido, luz_int, persiana):
    x0, x1 = cx - 1.2, cx + 1.2
    # letrero: fascia oscura con letras de neón (o apagadas)
    caja((cx, 2.95, 2.62), (2.4, 0.1, 0.44), FASCIA)
    texto(nombre, (cx, 2.88, 2.62), 0.3, neon if prendido else LETRA_APAGADA)
    # marco de la vitrina (izquierda, 1,4 m) y de la entrada (derecha, 0,8 m)
    caja((cx, Y_FRENTE, 2.36), (2.4, 0.12, 0.08), MARCO)
    for x in (x0 + 0.04, x0 + 1.44, x1 - 0.04):
        caja((x, Y_FRENTE, 1.2), (0.08, 0.12, 2.4), MARCO)
    caja((x0 + 0.74, Y_FRENTE - 0.02, 0.2), (1.4, 0.16, 0.4), ZOCALO)                 # zócalo de mármol
    caja((x0 + 0.74, Y_FRENTE, 0.42), (1.4, 0.12, 0.04), MARCO)
    for dx, w in ((0.25, 0.05), (0.4, 0.03)):                                          # reflejo de la vitrina
        caja((x0 + 0.5 + dx, Y_FRENTE - 0.05, 1.7), (w, 0.01, 0.9), BRILLO_BAJO, rot=(0, -0.5, 0))
    # interior: pared del fondo, repisas con cajas y maniquíes en la vitrina
    fondo_int = INTERIOR_LUZ if luz_int else INTERIOR_OSC
    caja((cx, 4.4, 1.2), (2.4, 0.1, 2.4), fondo_int)
    for z in (1.0, 1.6):
        caja((x0 + 1.84, 4.2, z), (0.7, 0.3, 0.04), REPISA)
        for k in range(2):
            t = 0.16 + 0.06 * k
            caja((x0 + 1.66 + 0.34 * k, 4.2, z + t / 2 + 0.02), (t, 0.2, t), (CAJA_ROSA, CAJA_CIAN, CAJA_AMARILLA)[(k + int(z * 3)) % 3])
    if nombre == "MODA" or nombre == "JUGUETES":
        maniqui(x0 + 0.45, 3.6, 0.3, 0.0)
        maniqui(x0 + 1.05, 3.7, -0.4, 0.8)
    if nombre == "ELECTRO":
        # televisores de la vitrina: uno prendido con estática
        for k, (dx, z, on) in enumerate(((0.4, 1.0, True), (1.0, 1.0, False), (0.7, 1.6, False))):
            caja((x0 + dx, 3.5, z), (0.5, 0.35, 0.38), MARCO)
            caja((x0 + dx, 3.31, z), (0.42, 0.01, 0.3), PANTALLA if on else INTERIOR_OSC)
    # persiana metálica de la entrada (lamas de 0,1 m = 4 px)
    if persiana > 0:
        for k in range(int(persiana / 0.1)):
            caja((x1 - 0.42, Y_FRENTE - 0.08, 2.3 - k * 0.1 - 0.05), (0.76, 0.03, 0.085), PERSIANA)
        caja((x1 - 0.42, Y_FRENTE - 0.1, 2.3 - persiana - 0.02), (0.78, 0.05, 0.05), OXIDO)
    if luz_int:
        bl.luz("int", "POINT", (cx - 0.3, 3.9, 2.25), (0, 0, 0), 45 if nombre == "MODA" else 30, (1, 1, 1), tam=0.1)


def columnas():
    for x in COLUMNAS:
        tubo((x, 2.6, 0.3), (x, 2.6, Z_LOSA[0]), 0.18, COLUMNA, 32)
        caja((x, 2.6, 0.15), (0.44, 0.44, 0.3), ZOCALO)                                # base
        caja((x, 2.6, Z_LOSA[0] - 0.08), (0.44, 0.44, 0.16), COLUMNA)                  # capitel
        caja((x, 2.38, 0.31), (0.44, 0.01, 0.02), JUNTA)


def piso():
    """Frente del piso (filas 196 a 224): baldosas de mármol de 0,8 m con junta y canto pulido."""
    caja((0, 0.0, -0.35), (20, 2.0, 0.7), PISO)
    caja((0, -1.01, -0.03), (20, 0.02, 0.06), PISO_BORDE)
    for k in range(-13, 14):
        caja((0.8 * k + 0.0125, -1.01, -0.4), (0.03, 0.02, 0.6), JUNTA)
    caja((0, -1.01, -0.3), (20, 0.02, 0.03), JUNTA)


def escalera():
    """Escalera mecánica detenida a la derecha, de perfil: sube del piso al entrepiso."""
    a, b = Vector((1.75, 1.2, 0.0)), Vector((4.8, 1.2, Z_LOSA[1]))
    d = b - a; ang = math.atan2(d.z, d.x); L = d.length
    cen = (a + b) / 2
    caja(tuple(cen + Vector((0.1, 0, -0.32))), (L + 0.3, 1.0, 0.36), ESCALERA, rot=(0, -ang, 0))
    n = int((b.x - a.x) / 0.2)
    for k in range(n):
        x = a.x + 0.2 * k
        z = a.z + (x - a.x) * math.tan(ang)
        caja((x + 0.1, 1.2, z + 0.06), (0.2, 0.9, 0.12), PELDANO)
    caja(tuple(cen + Vector((0, 0.7, 0.9))), (L + 0.2, 0.1, 0.08), GOMA, rot=(0, -ang, 0))          # pasamanos
    caja(tuple(cen + Vector((0, 0.7, 0.45))), (L, 0.04, 0.8), ESCALERA, rot=(0, -ang, 0))           # baranda lateral


def utileria():
    # maceta con palmera seca a la izquierda, detrás de SERA
    tubo((-3.8, 1.6, 0.0), (-3.8, 1.6, 0.5), 0.3, MACETA, 32)
    bl.cable("tronco", [(-3.8, 1.6, 0.45), (-3.78, 1.6, 1.0), (-3.72, 1.6, 1.6), (-3.68, 1.6, 1.95)], 0.05, TRONCO, F)
    for k in range(5):
        a = -0.3 + k * 0.85 + rnd.uniform(-0.1, 0.1)
        caida = 0.25 + 0.35 * (k % 3) / 2
        p0 = Vector((-3.68, 1.6, 1.95))
        p1 = p0 + Vector((math.cos(a) * 0.3, -0.05, 0.2 * math.sin(a) + 0.05))
        p2 = p0 + Vector((math.cos(a) * 0.55, -0.1, -caida))
        bl.cable("hoja", [tuple(p0), tuple(p1), tuple(p2)], 0.035, HOJA_SECA, F)
    # carrito de compras volcado y escombros
    caja((-1.8, 0.2, 0.05), (0.6, 0.4, 0.1), ESCOMBRO, rot=(0, 0.2, 0))
    caja((-1.55, 0.0, 0.08), (0.3, 0.3, 0.16), ESCOMBRO, rot=(0, -0.4, 0.3))
    for k in range(5):
        caja((-3.9 + k * 0.17, -0.3, 0.03), (0.1, 0.1, 0.06), ESCOMBRO, rot=(0, rnd.uniform(-1, 1), 0))
    # banca rota a la derecha, delante de la escalera
    caja((3.6, 0.4, 0.42), (1.2, 0.45, 0.06), BANCA)
    caja((3.6, 0.62, 0.68), (1.2, 0.05, 0.4), BANCA, rot=(0.1, 0, 0.03))
    for x in (3.15, 4.05):
        caja((x, 0.4, 0.2), (0.06, 0.4, 0.4), MARCO)


techo(); entrepiso()
for l_ in LOCALES: local(*l_)
columnas(); piso(); escalera(); utileria()

# ---------------------------------------------------------------- luces del pase de luz (solo cuentan las sombras)
DIR_SOL = Vector((1.0, 0.9, -1.3)).normalized()       # de arriba a la izquierda y un poco de frente
sol = bl.luz("sol", "SUN", (0, 0, 10), Vector((0, 0, -1)).rotation_difference(DIR_SOL).to_euler(), 2.2, (1, 1, 1), tam=0.02)
mundo = bpy.data.worlds.new("mundo"); esc.world = mundo; mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
mundo.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.12

cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = W / 40.0; cam_d.sensor_fit = "HORIZONTAL"
cam_d.clip_end = 200
cam = bpy.data.objects.new("cam", cam_d); esc.collection.objects.link(cam)
cam.matrix_world = Matrix.LocRotScale(Vector((0, -30, Z_CENTRO)), Euler((math.pi / 2, 0, 0)), Vector((1, 1, 1)))
esc.camera = cam

bl.configurar_render(MUESTRAS, W, H, exposicion=0.0, look="None")
esc.cycles.filter_width = 0.01            # sin suavizado: cada píxel es un rayo al centro
esc.cycles.max_bounces = 3
esc.render.image_settings.color_depth = "16"


def pase(nombre, muestras, vista):
    for c in CLASES: construir(c, nombre)
    esc.cycles.samples = muestras
    esc.cycles.use_denoising = muestras > 4
    try:
        esc.view_settings.view_transform = vista
    except TypeError:
        esc.view_settings.view_transform = "Standard"
    esc.view_settings.look = "None"
    bl.render(os.path.join(OUT, nombre + ".png"))


pase("clase", 1, "Raw")
pase("prof", 1, "Raw")
pase("normal", 1, "Raw")
pase("luz", MUESTRAS, "Standard")
with open(os.path.join(OUT, "clases.txt"), "w") as f:
    for c, v in CLASES.items(): f.write("%d %s %s\n" % (v["k"], c, v["tipo"]))
print("listo", OUT)
