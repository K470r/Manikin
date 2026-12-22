"""Traza el arte de todas las salas del nivel 1 en paralelo y lo deja en la caché (/tmp/nivel1/<n>.npz), para que
exportar.py (sin --rapido) solo arme. Uso: python3 render_todo.py [procesos] [salas...]"""
import sys, os
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def uno(n):
    import time, salas, arte
    t = time.time()
    s = getattr(salas, f"s{n}")(); s.abrir_puertas()
    arte.plano_a(s)
    return n, time.time() - t


if __name__ == "__main__":
    from mapa import SALAS
    proc = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    lista = [int(x) for x in sys.argv[2:]] or sorted(SALAS, key=lambda n: -SALAS[n][4] * SALAS[n][5])
    with Pool(proc) as p:
        for n, t in p.imap_unordered(uno, lista):
            print(f"sala {n}: {t:.0f} s", flush=True)
