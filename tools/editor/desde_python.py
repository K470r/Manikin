#!/usr/bin/env python3
"""Saca data/mundo/zona1.json de las definiciones en Python del nivel 1 (tools/nivel1/mapa.py y salas.py).
Se corrió una vez el 22 dic para pasar el nivel 1 al editor de mundos; desde entonces manda el JSON.
Uso: python3 tools/editor/desde_python.py [salida.json]"""
import os, sys, json
os.environ["MANIKIN_SALAS_PY"] = "1"
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "nivel1"))
import mapa, salas as S

def main():
    ss = S.todas_py()
    pu = mapa.puertas()
    out = {"version": 1, "zona": 1, "nombre": "Centro comercial", "pantalla": [mapa.PW, mapa.PH], "salas": [],
           "conexiones": [], "afuera": []}
    for n in sorted(ss):
        s = ss[n]
        out["salas"].append({
            "n": n, "nombre": s.nombre, "ident": s.ident, "x": s.gx, "y": s.gy, "w": s.pw, "h": s.ph, "tema": n,
            "oscura": bool(s.oscura), "inicio": list(s.inicio) if s.inicio else None,
            "filas": ["".join(r) for r in s.g],
            "cosas": [{"tipo": t, "x": int(x), "y": int(y), "extra": int(e)} for (t, x, y, e) in s.cosas]})
    # el hueco de cada puerta, en el orden de puertas(): conexiones en orden, primero a y luego b
    idx = {n: 0 for n in ss}
    for a, b, cerr, celda in mapa.CONEXIONES:
        ia, ib = idx[a], idx[b]; idx[a] += 1; idx[b] += 1
        ha = [int(v) for v in ss[a].hueco(ia, pu[a][ia])]
        hb = [int(v) for v in ss[b].hueco(ib, pu[b][ib])]
        out["conexiones"].append({"a": a, "b": b, "cerrojo": cerr, "celda": list(celda), "hueco_a": ha, "hueco_b": hb})
    for n, celda, lado, a in mapa.AFUERA:
        out["afuera"].append({"sala": n, "celda": list(celda), "lado": lado, "a": a})
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "mundo", "zona1.json")
    with open(dest, "w", encoding="utf-8") as f:
        f.write(escribir(out))
    print("escrito", dest, len(out["salas"]), "salas")


def escribir(m):
    """JSON legible: una fila de tiles por línea, para que los cambios se vean bien en git."""
    import re
    txt = json.dumps(m, ensure_ascii=False, indent=1)
    # listas cortas de números en una sola línea
    txt = re.sub(r"\[\s*(-?\d+),\s*(-?\d+)\s*\]", r"[\1, \2]", txt)
    txt = re.sub(r"\[\s*(-?\d+),\s*(-?\d+),\s*(-?\d+),\s*(-?\d+)\s*\]", r"[\1, \2, \3, \4]", txt)
    txt = re.sub(r'\{\s*"tipo": ("[^"]+"),\s*"x": (-?\d+),\s*"y": (-?\d+),\s*"extra": (-?\d+)\s*\}',
                 r'{"tipo": \1, "x": \2, "y": \3, "extra": \4}', txt)
    return txt + "\n"


if __name__ == "__main__":
    main()
