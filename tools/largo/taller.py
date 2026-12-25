"""Taller de piezas para los kits de las salas largas: cada pieza es un mapa de alturas con color, que se ilumina
en 2,5D (normales, sombra proyectada, oclusión y brillo). Las piezas que se repiten se iluminan como si siguieran
por los lados, así no se nota la costura.

Todo en px de pantalla, con y hacia abajo. La luz general viene de arriba y de frente: una pieza simétrica queda
simétrica también en su luz, y sus dos mitades comparten tiles volteados."""
import os
import sys
import numpy as np

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "realista"))
import ruido  # noqa: E402

SS = 3                      # sobremuestreo


def rgb(*c): return np.array(c, float)


class Pieza:
    """w, h en px. rep_x, rep_y: la pieza se repite en ese eje."""
    def __init__(self, w, h, rep_x=False, rep_y=False, fondo=None, z=0.0):
        self.w, self.h, self.rx, self.ry = w, h, rep_x, rep_y
        H, W = h * SS, w * SS
        self.y, self.x = (np.mgrid[0:H, 0:W] + 0.5) / SS
        self.z = np.full((H, W), float(z))
        self.c = np.zeros((H, W, 3))
        self.a = np.zeros((H, W))
        self.e = np.zeros((H, W, 3))
        self.s = np.zeros((H, W))               # brillo
        self.luces = []
        if fondo is not None:
            self.c[:] = fondo; self.a[:] = 1

    # ---- ruido que respeta la repetición ----
    def ruido(self, ex, ey, oct=3, seed=0, tipo="fbm"):
        f = {"fbm": lambda x, y: ruido.fbm(x, y, oct, seed), "crestas": lambda x, y: ruido.crestas(x, y, oct, seed),
             "valor": lambda x, y: ruido.valor(x, y, seed)}[tipo]
        n = f(self.x / ex + 50, self.y / ey + 50)
        if self.rx:
            t = self.x / self.w
            n = n * (1 - t) + f((self.x - self.w) / ex + 50, self.y / ey + 50) * t
        if self.ry:
            g = f(self.x / ex + 50, (self.y - self.h) / ey + 50)
            if self.rx:
                t = self.x / self.w
                g = g * (1 - t) + f((self.x - self.w) / ex + 50, (self.y - self.h) / ey + 50) * t
            t = self.y / self.h
            n = n * (1 - t) + g * t
        return n

    # ---- formas ----
    def forma(self, m, z, col, brillo=0.0):
        """m: máscara; z: número o mapa de alturas; col: color o mapa."""
        self.z = np.where(m, z, self.z)
        self.c = np.where(m[..., None], col, self.c)
        self.a = np.where(m, 1.0, self.a)
        self.s = np.where(m, brillo, self.s)
        self.e = np.where(m[..., None], 0.0, self.e)
        return m

    def rect(self, x0, y0, x1, y1, z, col, bisel=1.0, brillo=0.0):
        m = (self.x >= x0) & (self.x < x1) & (self.y >= y0) & (self.y < y1)
        d = np.minimum(np.minimum(self.x - x0, x1 - self.x), np.minimum(self.y - y0, y1 - self.y))
        return self.forma(m, z - np.clip(bisel - d, 0, bisel) if bisel else z, col, brillo)

    def tubo_h(self, x0, x1, yc, r, z, col, brillo=0.5):
        m = (self.x >= x0) & (self.x < x1) & (np.abs(self.y - yc) < r)
        return self.forma(m, z + np.sqrt(np.clip(r * r - (self.y - yc) ** 2, 0, None)), col, brillo)

    def tubo_v(self, xc, y0, y1, r, z, col, brillo=0.5):
        m = (self.y >= y0) & (self.y < y1) & (np.abs(self.x - xc) < r)
        return self.forma(m, z + np.sqrt(np.clip(r * r - (self.x - xc) ** 2, 0, None)), col, brillo)

    def disco(self, xc, yc, r, z, col, domo=0.0, brillo=0.0):
        d = np.hypot(self.x - xc, self.y - yc)
        return self.forma(d < r, z + domo * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)), col, brillo)

    def tuercas(self, pts, z, col, r=1.4):
        for x, y in pts: self.disco(x, y, r, z, col, domo=1.2, brillo=0.4)

    def emite(self, m, col, fuerza=1.0):
        self.e = np.where(m[..., None], rgb(*col) * fuerza, self.e)

    def tinte(self, k, m=None):
        """Multiplica el color por k (número, color o mapa) dentro de la máscara."""
        k = np.asarray(k, float)
        if k.ndim == 2: k = k[..., None]
        n = self.c * k
        self.c = n if m is None else np.where(m[..., None], n, self.c)

    def mezcla(self, col, t):
        t = np.clip(t, 0, 1)[..., None]
        self.c = self.c * (1 - t) + np.asarray(col, float) * t

    def hueco(self, m):
        """Abre un hueco transparente (se ve el fondo)."""
        self.a = np.where(m, 0.0, self.a)

    def luz(self, x, y, z, col, radio): self.luces.append((x, y, z, rgb(*col), radio))

    # ---- luz ----
    def render(self, dir=(0.0, 0.62, 0.78), sol=(0.85, 0.88, 0.92), amb=(0.3, 0.32, 0.36), sombra=14, exp=1.0):
        """Devuelve (rgb, alfa) a tamaño de pantalla."""
        H, W = self.z.shape
        px, py = 24 * SS, 24 * SS
        modo_x = "wrap" if self.rx else "edge"
        modo_y = "wrap" if self.ry else "edge"
        def pad(a):
            ex = [(0, 0)] * (a.ndim - 2)
            a = np.pad(a, [(0, 0), (px, px)] + ex, mode=modo_x)
            return np.pad(a, [(py, py), (0, 0)] + ex, mode=modo_y)
        z = pad(self.z)
        gy, gx = np.gradient(z * SS)
        n = np.stack([-gx, gy, np.ones_like(z)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        L = np.asarray(dir, float); L = L / np.linalg.norm(L)
        # sombra proyectada: se camina hacia la luz (hacia arriba en la pantalla) y se mira si algo más alto tapa
        vis = np.ones_like(z)
        for k in range(1, sombra + 1):
            dy = int(round(k * SS)); alto = k * L[2] / L[1]
            dx = int(round(k * SS * L[0] / L[1]))
            q = np.roll(np.roll(z, dy, 0), -dx, 1)
            q[:dy] = z[:dy]
            vis = np.minimum(vis, 1 - np.clip((q - z - alto) / 1.5, 0, 1) * 0.8)
        # oclusión a dos escalas
        oc = np.ones_like(z)
        for r, f in ((2 * SS, 0.10), (6 * SS, 0.05)):
            oc *= np.clip(1 + (z - ruido.suave(z, r, 2)) * f, 0.35, 1.12)
        c = lambda a: a[py:py + H, px:px + W]
        n, vis, oc, zc = c(n), c(vis), c(oc), self.z
        ndl = (n @ L).clip(0)
        ilu = rgb(*amb)[None, None] * oc[..., None] + rgb(*sol)[None, None] * (ndl * vis * oc)[..., None]
        hv = L + np.array([0, 0, 1.0]); hv /= np.linalg.norm(hv)
        esp = ((n @ hv).clip(0) ** 26 * self.s * vis)[..., None] * rgb(*sol)
        for (lx, ly, lz, col, rad) in self.luces:
            d = np.stack([lx - self.x, self.y - ly, lz - zc], -1)
            dist = np.linalg.norm(d, axis=-1); l = d / dist[..., None]
            k = ((n * l).sum(-1).clip(0) / (1 + (dist / rad) ** 2) * oc)[..., None]
            ilu = ilu + col * k
            h2 = l + np.array([0, 0, 1.0]); h2 /= np.linalg.norm(h2, axis=-1, keepdims=True)
            esp = esp + col * (((n * h2).sum(-1).clip(0) ** 26) * self.s)[..., None] * k
        img = (self.c * ilu + esp + self.e) * exp
        img = img / (1 + img * 0.25)
        img = np.clip(img, 0, 1) ** (1 / 2.2)
        a = self.a
        def baja(v):
            s = v.shape[2:]
            return v.reshape((self.h, SS, self.w, SS) + s).mean((1, 3))
        al = baja(a)
        im = baja(img * a[..., None]) / np.maximum(al, 1e-6)[..., None]
        return im, al


def espejo(p):
    """Copia la mitad izquierda, volteada, sobre la derecha: la pieza queda simétrica al píxel."""
    img, al = p
    w = al.shape[1] // 2
    img, al = img.copy(), al.copy()
    img[:, -w:] = img[:, :w][:, ::-1]; al[:, -w:] = al[:, :w][:, ::-1]
    return img, al
