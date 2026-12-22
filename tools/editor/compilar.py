#!/usr/bin/env python3
"""Del mundo del editor a la ROM, en un paso: guarda el JSON (si se da uno), traza el arte de las salas que cambiaron
(las demás salen de la caché), exporta las salas, rehace el mapa de la pausa, compila con SGDK y deja los recursos del
editor al día.

Uso: python3 tools/editor/compilar.py [--json mundo.json] [--solo-arte] [--pruebas]
  --json      un mundo bajado del editor (por ejemplo lo guardado en la página de claude.ai)
  --solo-arte traza y exporta, sin compilar
  --pruebas   corre tests/run_all.sh al final
La ROM queda en out/rom.bin."""
import os, sys, json, subprocess, argparse

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "nivel1"))


def paso(titulo, cmd, env=None):
    print(f"== {titulo}", flush=True)
    r = subprocess.run(cmd, cwd=ROOT, env=env, stdout=sys.stdout, stderr=subprocess.STDOUT)
    if r.returncode:
        print(f"!! falló: {titulo} (código {r.returncode})", flush=True)
        sys.exit(r.returncode)


def guardar_json(m):
    from mundo import escribir
    salas = sorted(m["salas"], key=lambda s: s["n"])
    assert [s["n"] for s in salas] == list(range(1, len(salas) + 1)), "las salas deben ir numeradas de 1 en adelante"
    for s in salas:
        w = len(s["filas"][0])
        assert len(s["filas"]) >= s["h"] * 28 and w >= s["w"] * 40, f"sala {s['n']}: la cuadrícula es menor que sus pantallas"
        assert all(len(f) == w for f in s["filas"]), f"sala {s['n']}: filas de distinto largo"
        s.pop("nuevo", None)
    m["salas"] = salas
    with open(os.path.join(ROOT, "data", "mundo", "zona1.json"), "w", encoding="utf-8") as f:
        f.write(escribir(m))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json"); ap.add_argument("--solo-arte", action="store_true"); ap.add_argument("--pruebas", action="store_true")
    a = ap.parse_args()
    if a.json:
        with open(a.json, encoding="utf-8") as f: guardar_json(json.load(f))
        print("== mundo guardado en data/mundo/zona1.json", flush=True)
    py = [sys.executable, "-W", "ignore"]
    paso("trazar el arte de las salas que cambiaron", py + ["tools/nivel1/render_todo.py", str(os.cpu_count() or 2)])
    paso("exportar las salas", py + ["tools/nivel1/exportar.py"])
    paso("mapa de la pausa", py + ["tools/pausa/pausa_res.py"])
    if not a.solo_arte:
        env = dict(os.environ)
        env.setdefault("GDK", os.path.join(ROOT, "third_party", "SGDK"))
        env["PATH"] = os.path.join(ROOT, "third_party", "bin") + os.pathsep + env.get("PATH", "")
        paso("compilar la ROM", ["make", "-j4"], env)
        if a.pruebas: paso("pruebas", ["bash", "tests/run_all.sh"], env)
    paso("recursos del editor", py + ["tools/editor/preparar.py"])
    print("listo" + ("" if a.solo_arte else ": out/rom.bin"), flush=True)


if __name__ == "__main__":
    main()
