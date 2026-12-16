"""Zona 4, selva: estilo realista precalculado con relieve 2,5D (hojas, troncos, raíces) y niebla en capas.

Plano B, de arriba abajo y cada franja con su scroll:
  0-64     el dosel: hojas grandes colgando, cerca (0,5)
  64-112   cielo con bruma y montañas lejanas (0,1)
  112-176  la selva lejana en dos capas de niebla, con una cascada animada (0,25)
  176-256  el sotobosque: helechos, raíces y plantas alienígenas que brillan (0,5 a 0,8)
Plano A: el piso de la selva (tierra, raíces, un tronco caído que sirve de plataforma), un árbol enorme al borde,
lianas colgando y vainas alienígenas con luz."""
import numpy as np
from PIL import Image, ImageDraw
import ruido, relieve as R
from zona_cuevas import periodica, borde_p, tono

SOL = (0.35, 0.75, 0.55)
COMUN = 8


def _yx(h, w):
    return np.mgrid[0:h, 0:w].astype(float)


def hojas(h, w, n, densidad, largo, seed, P=64, ancho=0.32, caida=0.0):
    """Hojas sueltas: elipses alargadas con un ángulo propio, dibujadas con vuelta (el plano da la vuelta cada w
    px). densidad (h, w): dónde pueden nacer. Devuelve (id de hoja, máscara, ángulo de cada píxel), ya
    recortados a w, calculados sobre un lienzo con P px de margen para que el sombreado empate en el borde."""
    rng = np.random.default_rng(seed)
    p = (densidad / densidad.sum()).ravel()
    sel = rng.choice(densidad.size, n, p=p)
    ys, xs = np.divmod(sel, w)
    W = w + 2 * P
    im = Image.new("I", (W, h), 0); dr = ImageDraw.Draw(im)
    for i, (x, y) in enumerate(zip(xs, ys)):
        L = largo * rng.uniform(0.6, 1.0); A = L * ancho * rng.uniform(0.7, 1.2)
        a = rng.uniform(-np.pi, np.pi) * (1 - caida) + (np.pi / 2 + rng.uniform(-0.5, 0.5)) * caida
        t = np.linspace(0, 2 * np.pi, 14)
        px = np.cos(t) * L / 2; py = np.sin(t) * A / 2 * (1 - 0.3 * np.cos(t))     # punta más fina
        rx = px * np.cos(a) - py * np.sin(a); ry = px * np.sin(a) + py * np.cos(a)
        for dx in (-w, 0, w):
            pts = [(float(x + P + dx + u), float(y + v)) for u, v in zip(rx, ry)]
            dr.polygon(pts, fill=i + 1)
    lid = np.array(im)
    return lid, lid > 0


def sombrear_hojas(lid, m, verde, luz_col, amb, luces=(), brillo=0.35, seed=0, P=64):
    """Cada hoja es una lámina a su propia altura (las de encima tapan y sombrean a las de abajo), redondeada en
    el borde y con la nervadura marcada. Devuelve color recortado a la vuelta."""
    hh = ruido._hash(lid.astype(float), np.zeros_like(lid, float), seed)
    alto = R.domo(m, 2, 2, 3.0) + hh * 7 * m
    alb = np.asarray(verde)[None, None] * (0.6 + 0.8 * hh)[..., None]
    alb = alb * (1 + 0.25 * (ruido._hash(lid.astype(float), np.ones_like(lid, float), seed + 1) - 0.5))[..., None]
    alb[..., 0] *= 0.8 + 0.5 * ruido._hash(lid.astype(float), np.full_like(lid, 2.0, float), seed + 2)
    c = R.sombrear(alto, alb, luz=SOL, luz_col=luz_col, amb=amb, puntuales=luces, brillo=brillo, dureza=18,
                   cavidad=(4, 2.0))
    return (c[:, P:-P], m[:, P:-P]) if P else (c, m)


def cascada(h, w, x0, y0, y1, ancho, t, T=8, seed=5):
    """Cascada lejana: franjas verticales de espuma que bajan; t/T recorre un ciclo sin costura."""
    yy, xx = _yx(h, w)
    dentro = (np.abs(xx - x0) < ancho / 2 * (1 + (yy - y0) / (y1 - y0) * 0.4)) & (yy >= y0) & (yy < y1)
    fase = t / T
    def capa(tt):
        return ruido.fbm((xx - x0) / 2.2, (yy - tt * 6) / 9, 3, seed)
    n = capa(t) * (1 - fase) + capa(t - T) * fase
    espuma = ((yy - y1 + 8) / 8).clip(0, 1)
    v = (0.45 + n * 0.8).clip(0, 1) * dentro
    nube = ruido.suave((dentro & (yy > y1 - 6)).astype(float), 6, 2) * (0.6 + 0.6 * capa(t * 0.5))
    return v, (espuma * dentro + nube).clip(0, 1)


def fondo_b_capas(w=512, h=256, cuadros=8):
    yy, xx = _yx(h, w)
    P = 64
    cielo_c = np.array([0.62, 0.74, 0.7]); bruma = np.array([0.3, 0.42, 0.36])
    t = (yy / 176).clip(0, 1)[..., None]
    out = cielo_c * (1 - t) + bruma * t
    out = out * (1 + 0.08 * periodica(ruido.fbm(xx / 80, yy / 20, 4, 3)))[..., None]
    # montañas lejanas: dos siluetas azuladas que se pierden en la bruma antes de la fila 112
    for k, (base, amp, col, esc) in enumerate([(90, 28, (0.36, 0.5, 0.5), 110), (100, 18, (0.22, 0.36, 0.3), 70)]):
        perfil = borde_p(w, base, amp, esc, 300 + k)
        m = (yy > perfil[None]) & (yy < 112)
        luz = 0.85 + 0.3 * periodica(ruido.fbm(xx / 25, yy / 12, 4, 310 + k))
        col = np.array(col)[None, None] * luz[..., None]
        f = ((yy - 96) / 16).clip(0, 1)[..., None]                      # se funde en la bruma de abajo
        col = col * (1 - f) + bruma * f
        out = np.where(m[..., None], col, out)
    # selva lejana: copas redondeadas en dos capas con niebla (todo entre 112 y 176)
    for k, (base, amp, tam, niebla, n) in enumerate([(124, 6, 9, 0.45, 900), (140, 8, 14, 0.12, 700)]):
        if k == 1:   # risco de roca con la cascada, entre las dos capas de selva lejana
            anch = 30 + (ruido.fbm(yy / 10, np.zeros_like(yy), 4, 391) - 0.5) * 22
            cima = 116 + 10 * (np.abs(xx - 236) / 40) ** 2 + (ruido.fbm(xx / 8, np.zeros_like(xx), 3, 392) - .5) * 8
            risco = (np.abs(xx - 236) < anch) & (yy > cima) & (yy < 176)
            alr = R.domo(risco, 6, 2, 10) + ruido.fbm(xx / 5, yy / 9, 4, 390) * 6 * risco
            cr = R.sombrear(alr, np.ones((h, w, 3)) * np.array([0.2, 0.2, 0.17]), luz=SOL, luz_col=(0.8, 0.8, 0.6),
                            amb=(0.05, 0.07, 0.06))
            musgo = ruido.fbm(xx / 6, yy / 6, 3, 393) > 0.58
            cr = np.where(musgo[..., None], cr * np.array([0.6, 1.1, 0.5]), cr)
            out = np.where(risco[..., None], cr * 0.8 + bruma * 0.2, out)
        perfil = borde_p(w, base, amp, 40, 320 + k)
        dens = ((yy > perfil[None] - 4) & (yy < 168)).astype(float) + 1e-9
        lid, m = hojas(h, w, n, dens, tam, 330 + k, P, ancho=0.9)
        cuerpo = np.pad((yy > perfil[None] + tam * 0.6) & (yy < 176), ((0, 0), (P, P)), mode="wrap")
        m = m | cuerpo
        lid = np.where(cuerpo & (lid == 0), 99999, lid)
        c, mm = sombrear_hojas(lid, m, (0.18, 0.32, 0.12), (1.1, 1.0, 0.65), (0.05, 0.09, 0.07), seed=340 + k, P=P)

        c = c * (1 - niebla) + bruma * niebla
        out = np.where(mm[..., None], c, out)
    # sotobosque cercano (176-256): helechos y raíces
    out[176:] = np.array([0.05, 0.09, 0.04]) * (1 + 0.5 * periodica(ruido.fbm(xx / 9, yy / 9, 4, 349)))[176:, :, None]
    dens = ((yy > 182) & (yy < 250)).astype(float) * (0.3 + (yy / h)) + 1e-9
    lid, m = hojas(h, w, 2600, dens, 22, 350, P, ancho=0.28)
    m[:176] = False
    suelo = np.pad(yy >= 232, ((0, 0), (P, P)), mode="wrap")
    lid = np.where(suelo & (lid == 0), 99998, lid); m = m | suelo
    morado = (1.4, 0.4, 1.6); cian = (0.3, 1.4, 1.3)
    vainas = [(90 + P, 214, cian), (300 + P, 222, morado), (450 + P, 210, cian)]
    luces = [((x, y, 18), tuple(np.array(c) * 0.6), 60) for x, y, c in vainas]
    c, mm = sombrear_hojas(lid, m, (0.13, 0.3, 0.1), (0.6, 0.65, 0.4), (0.06, 0.1, 0.08), luces, seed=360, P=P)
    c = c * 0.9 + bruma * 0.1 * ((240 - yy) / 60).clip(0, 1)[..., None]
    out = np.where(mm[..., None], c, out)
    for x, y, col in vainas:
        x -= P
        g = (np.abs(xx - x) < 3) & (np.abs(yy - y) < 4)
        out = R.halo(out, g, np.array(col) * 0.25, 10, 1.0)
        out[g] = np.array(col) * 0.7
    # dosel (0-64): hojas grandes colgando, a contraluz
    dens = (yy < 46).astype(float) * np.exp(-yy / 18) + 1e-9
    lid, m = hojas(h, w, 1300, dens, 34, 370, P, ancho=0.3, caida=0.75)
    techo = np.pad(yy < 6, ((0, 0), (P, P)), mode="wrap")
    lid = np.where(techo & (lid == 0), 99997, lid); m = (m | techo)
    m[64:] = False
    c, mm = sombrear_hojas(lid, m, (0.16, 0.32, 0.1), (1.3, 1.25, 0.8), (0.05, 0.09, 0.05), seed=380, P=P)
    trasluz = ruido._hash(lid[:, P:-P].astype(float), np.zeros((h, w)), 381) > 0.75
    c = np.where((trasluz & mm)[..., None], c * 0.5 + np.array([0.45, 0.6, 0.15]) * 0.6, c)
    out = np.where(mm[..., None], c, out)
    base = tono(out, 0.95, 0.55)
    # cascada en la selva lejana (franja 112-176): solo esos tiles se animan
    marcos = []
    for k in range(cuadros):
        v, esp = cascada(h, w, 236, 124, 170, 16, k, cuadros)
        img = base * (1 - v[..., None] * 0.8) + np.array([0.85, 0.92, 0.95]) * v[..., None] * 0.8
        img = img * (1 - esp[..., None] * 0.6) + np.array([0.8, 0.88, 0.9]) * esp[..., None] * 0.6
        marcos.append(np.clip(img, 0, 1))
    regiones = [(112, 176, 216, 256)]
    bandas = [(0, 64, 0.5, 0.5, 0.0), (64, 112, 0.1, 0.1, 0.0), (112, 176, 0.25, 0.25, 0.0), (176, h, 0.5, 0.8, 0.0)]
    return dict(marcos=marcos, bandas=bandas, regiones=regiones)


def sala_a(w=512, h=224):
    yy, xx = _yx(h, w)
    x = xx[0]
    piso = 194 + (ruido.fbm(x / 40, np.zeros(w), 3, 401) - 0.5) * 6
    tierra = yy > piso[None]
    # plataformas delgadas (8 px, la cara de arriba en una fila de tiles): un tronco caído y una rama más arriba;
    # la colisión de tools/realista/exportar.py (PLATAFORMAS) usa estas mismas medidas
    tronco = (yy >= 144) & (yy < 152) & (xx > 280) & (xx < 470)
    tronco &= (np.hypot((xx - 466) / 4, (yy - 148) / 4) < 1) | (xx < 466)
    tronco |= (yy >= 152) & (yy < 156) & (xx > 290) & (xx < 455) & (ruido.fbm(xx / 7, np.zeros_like(xx), 2, 410)
                                                                    > 0.45)   # corteza que cuelga
    curva = ((xx - 204) / 52.0) ** 2 * 2
    rama = (yy >= 104 + curva) & (yy < 110 + curva) & (xx > 150) & (xx < 258)
    tronco |= rama
    arbol = xx < 54 + (ruido.fbm(yy / 30, np.zeros_like(yy), 3, 402) - 0.5) * 16 + np.exp((yy - h) / 20) * 40
    raices = np.zeros((h, w), bool)
    rng = np.random.default_rng(403)
    for i in range(9):
        x0 = rng.uniform(20, 60); ang = rng.uniform(0.2, 1.2)
        L = rng.uniform(60, 160)
        t = np.linspace(0, 1, 60)
        px = x0 + t * L * np.cos(ang * 0.6); py = piso[int(x0)] - 30 * (1 - t) ** 2 + t * 4
        for a, b, r in zip(px, py, (1 - t) * 7 + 2):
            raices |= np.hypot(xx - a, yy - b) < r
    lianas = np.zeros((h, w), bool)
    for i in range(7):
        x0 = rng.uniform(60, 500); L = rng.uniform(40, 120)
        cx = x0 + np.sin(yy / 20 + i) * 3
        lianas |= (np.abs(xx - cx) < 1.6) & (yy < L)
    m = tierra | tronco | arbol | raices | lianas
    alto = R.domo(m, 6, 3, 14)
    alto += R.domo(tronco, 3, 2, 5) + R.domo(arbol, 14, 3, 24) + R.domo(raices, 3, 2, 6)
    corteza = ruido.fbm(xx / 3, yy / 30, 3, 404)
    alto += (corteza * 4 * (tronco | arbol | raices)) + ruido.fbm(xx / 6, yy / 6, 3, 405) * 3 * tierra
    alb = np.zeros((h, w, 3))
    alb[tierra] = (0.16, 0.11, 0.07)
    musgo = ruido.fbm(xx / 12, yy / 12, 4, 406)
    madera = np.array([0.24, 0.17, 0.11])[None, None] * (0.7 + 0.6 * corteza[..., None])
    alb = np.where((tronco | arbol | raices)[..., None], madera, alb)
    verde = (musgo > 0.55) & (tronco | arbol | tierra) & (yy < piso[None] + 6)
    alb = np.where(verde[..., None], np.array([0.15, 0.3, 0.08]) * (0.6 + musgo[..., None]), alb)
    alb = np.where(lianas[..., None], np.array([0.12, 0.22, 0.08]), alb)
    # helechos al frente y hojas del borde (con la misma función de hojas, sin vuelta)
    dens = ((yy > 176) & (yy < 206)).astype(float) * ((xx < 270) | (xx > 480)) + 1e-9
    lid, mh = hojas(h, w, 500, dens, 20, 407, 0, ancho=0.26)
    cian = (0.3, 1.4, 1.3); morado = (1.4, 0.4, 1.6)
    luces = [((360, 118, 30), cian, 70), ((150, 180, 30), morado, 60), ((260, 40, 80), (1.2, 1.1, 0.7), 140)]
    c = R.sombrear(alto, alb, luz=SOL, luz_col=(0.85, 0.8, 0.55), amb=(0.05, 0.07, 0.06), puntuales=luces,
                   brillo=0.15, dureza=20)
    hh = ruido._hash(lid.astype(float), np.zeros_like(lid, float), 409)
    ah = R.domo(mh, 2, 2, 3.0) + hh * 7 * mh
    albh = np.array([0.14, 0.32, 0.1])[None, None] * (0.6 + 0.8 * hh)[..., None]
    chh = R.sombrear(ah, albh, luz=SOL, luz_col=(0.9, 0.85, 0.55), amb=(0.05, 0.08, 0.05), puntuales=luces,
                     brillo=0.3, dureza=18)
    c = np.where(mh[..., None], chh, c)
    m = m | mh
    # vainas alienígenas
    for (x0, y0, col) in ((360, 136, cian), (150, 186, morado)):
        v = np.hypot((xx - x0) / 5, (yy - y0) / 8) < 1
        c = R.halo(c, v, np.array(col) * 0.3, 12, 1.0)
        c[v] = np.array(col) * 0.75
        m |= v
    return tono(c * m[..., None], 1.3, 0.5), m.astype(float)
