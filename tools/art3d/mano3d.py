"""Mano de SERA con dedos articulados, para los primeros planos del prólogo (los dedos se mueven uno por uno, SERA
se mira las manos). Es la misma mano negra del sprite y de sera3d.py, pero con cada falange como pieza dura de cantos
achaflanados, rótulas negras en los nudillos, la placa del dorso en gris grafito y el haz de cables de la muñeca a la
vista. En las tomas lejanas sigue la mano en bloques de sera3d.py.

Marco local de la mano: u = de la muñeca a los dedos, w = hacia el lado del pulgar, n = hacia donde mira la palma.
Los dedos se doblan girando de u hacia n.

Uso (lo llama sera3d.crear con detalle=True):
    objs = mano3d.crear(col, MUN, u, w, n, mats, curva, nombre)
    curva = {"indice": (a1, a2, a3), "medio": ..., "anular": ..., "menique": ..., "pulgar": (abre, a1, a2)} en grados
"""
import math
import numpy as np
import bl

# (nombre, lugar a lo ancho del nudillo, retroceso del nudillo, largos de las tres falanges, ancho)
DEDOS = [("indice", 0.026, 0.004, (0.040, 0.026, 0.021), 0.0165),
         ("medio", 0.009, 0.0, (0.045, 0.029, 0.023), 0.0175),
         ("anular", -0.009, 0.003, (0.042, 0.027, 0.022), 0.0165),
         ("menique", -0.026, 0.011, (0.033, 0.021, 0.018), 0.0145)]
CURVA_ABIERTA = {"indice": (6, 8, 6), "medio": (8, 10, 6), "anular": (10, 12, 8), "menique": (12, 14, 10),
                 "pulgar": (35, 10, 10)}
CURVA_PUNO = {"indice": (85, 95, 60), "medio": (88, 95, 60), "anular": (90, 95, 60), "menique": (92, 95, 60),
              "pulgar": (20, 40, 40)}


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _girar(v, eje, ang):
    """Gira v alrededor de eje (unitario) un ángulo en radianes (Rodrigues)."""
    v = np.asarray(v, float); k = _n(eje)
    return v * math.cos(ang) + np.cross(k, v) * math.sin(ang) + k * k.dot(v) * (1 - math.cos(ang))


def crear(col, MUN, u, w, n, mats, curva=None, nombre="mano", escala=1.0):
    """mats: dict con 'negro' (rótulas), 'grafito' (falanges y dorso), 'goma' (cables), 'cian' (luz del dorso o None)."""
    import sera3d
    curva = dict(CURVA_ABIERTA, **(curva or {}))
    MUN = np.asarray(MUN, float); u = _n(u); w = _n(w); n = _n(n)
    e = escala
    objs = []
    o = objs.append
    m_n, m_g, m_k = mats["negro"], mats["grafito"], mats["goma"]

    # muñeca: rótula y tres cables que entran a la palma
    # muñeca: bisagra ancha y un aro, no una bola
    o(sera3d.bisagra(nombre + "_muneca", MUN, w, 0.014 * e, 0.06 * e, m_n, col))
    o(bl.tubo(nombre + "_aro", tuple(MUN - u * 0.012 * e), tuple(MUN + u * 0.004 * e), 0.022 * e, m_n, col, lados=12))
    for k, dw in enumerate((-0.014, 0.0, 0.014)):
        a = MUN - u * 0.01 * e + w * dw * e - n * 0.012 * e
        b = MUN + u * 0.03 * e + w * dw * 0.8 * e - n * 0.006 * e
        o(bl.cable(f"{nombre}_cable{k}", [tuple(a), tuple((a + b) / 2 - n * 0.004 * e), tuple(b)], 0.0045 * e, m_k, col))

    # palma: bloque más ancho hacia los nudillos, con la placa del dorso encima (lado -n)
    P0 = MUN + u * 0.012 * e
    P1 = MUN + u * 0.088 * e
    o(sera3d.bloque(nombre + "_palma", P0, P1, [(0, 0.058 * e, 0.026 * e), (0.6, 0.074 * e, 0.03 * e), (1, 0.072 * e, 0.026 * e)],
                    m_n, col, frente=n, bisel=0.006 * e))
    # dorso: dos placas superpuestas, como las de los dedos
    o(sera3d.bloque(nombre + "_dorso", P0 + u * 0.008 * e - n * 0.014 * e, P1 - u * 0.006 * e - n * 0.014 * e,
                    [(0, 0.05 * e, 0.008 * e), (0.7, 0.068 * e, 0.009 * e), (1, 0.066 * e, 0.008 * e)],
                    m_g, col, frente=n, bisel=0.004 * e))
    o(sera3d.bloque(nombre + "_dorso2", P0 + u * 0.02 * e - n * 0.019 * e + w * 0.006 * e, P0 + u * 0.05 * e - n * 0.019 * e + w * 0.006 * e,
                    [(0, 0.03 * e, 0.004 * e), (1, 0.036 * e, 0.004 * e)], m_g, col, frente=n, bisel=0.003 * e))
    if mats.get("cian") is not None:    # luz de estado en el dorso
        o(sera3d.bloque(nombre + "_led", P0 + u * 0.03 * e - n * 0.0235 * e - w * 0.018 * e,
                        P0 + u * 0.042 * e - n * 0.0235 * e - w * 0.018 * e, [(0, 0.008 * e, 0.002 * e), (1, 0.008 * e, 0.002 * e)],
                        mats["cian"], col, frente=n, bisel=0.001 * e, seg=1))

    puntas = {}
    # dedos: tres falanges con rótula en cada nudillo
    for nom, dw, atras, largos, ancho in DEDOS:
        p = P1 + w * dw * e - u * atras * e - n * 0.002 * e
        d = u.copy()
        eje = _n(np.cross(u, n))      # girar d alrededor de este eje lleva u hacia n
        for k, (L, ang) in enumerate(zip(largos, curva[nom])):
            # nudillo: bisagra negra a lo ancho del dedo (no una bola)
            o(sera3d.bisagra(f"{nombre}_{nom}_n{k}", p, eje, (0.0062 - 0.0007 * k) * e, ancho * 1.02 * e, m_n, col))
            d = _girar(d, eje, math.radians(ang))
            nn = _n(np.cross(d, eje))
            if nn.dot(n) < 0: nn = -nn
            a = p + d * 0.004 * e
            b = p + d * (L - 0.003) * e
            an = ancho * (1 - 0.1 * k) * e
            sec = [(0, an * 0.92, an * 0.95), (0.5, an, an), (1, an * 0.86, an * 0.84)]
            if k == 2:    # yema achaflanada
                sec = [(0, an * 0.92, an * 0.95), (0.6, an * 0.9, an * 0.92), (1, an * 0.6, an * 0.55)]
            o(sera3d.bloque(f"{nombre}_{nom}_f{k}", a, b, sec, m_g, col, frente=nn, bisel=0.0016 * e, seg=2))
            # placa del dorso de cada falange (relieve, rompe la silueta lisa)
            o(sera3d.bloque(f"{nombre}_{nom}_p{k}", a + d * 0.003 * e - nn * an * 0.5, b - d * 0.004 * e - nn * an * 0.5,
                            [(0, an * 0.7, 0.0025 * e), (1, an * 0.6, 0.0025 * e)], m_n, col, frente=nn, bisel=0.001 * e, seg=1))
            p = p + d * L * e
        puntas[nom] = p

    # pulgar: metacarpo desde la base de la palma hacia el lado w, luego dos falanges que se doblan hacia n
    abre, a1, a2 = (math.radians(v) for v in curva["pulgar"])
    base = MUN + u * 0.022 * e + w * 0.03 * e + n * 0.004 * e
    d = _n(u * math.cos(abre) + w * math.sin(abre) + n * 0.35)
    o(sera3d.bisagra(nombre + "_pulgar_b", base, u, 0.008 * e, 0.02 * e, m_n, col))
    o(sera3d.bloque(nombre + "_pulgar_m", base + d * 0.006 * e, base + d * 0.028 * e,
                    [(0, 0.022 * e, 0.02 * e), (1, 0.019 * e, 0.018 * e)], m_g, col, frente=n, bisel=0.003 * e))
    p = base + d * 0.031 * e
    eje = _n(np.cross(d, n)) if abs(d.dot(n)) < 0.95 else w
    for k, (L, ang) in enumerate(((0.027, a1), (0.021, a2))):
        o(sera3d.bisagra(f"{nombre}_pulgar_n{k}", p, eje, 0.0062 * e, 0.018 * e, m_n, col))
        d = _girar(d, eje, ang)
        a = p + d * 0.004 * e; b = p + d * (L - 0.003) * e
        an = 0.0175 * (1 - 0.12 * k) * e
        o(sera3d.bloque(f"{nombre}_pulgar_f{k}", a, b, [(0, an, an), (0.6, an, an), (1, an * 0.7, an * 0.6)], m_g, col,
                        frente=n, bisel=0.0028 * e))
        p = p + d * L * e
    puntas["pulgar"] = p
    return objs, puntas
