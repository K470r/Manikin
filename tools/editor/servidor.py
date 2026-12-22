#!/usr/bin/env python3
"""Abre el editor de mundos en tu navegador, con el repo detrás: Guardar escribe data/mundo/zona1.json, Trazar arte y
Compilar ROM corren tools/editor/compilar.py y Probar baja out/rom.bin.
Uso (desde la raíz del repo): python3 tools/editor/servidor.py [puerto]   → http://127.0.0.1:8765/
Solo escucha en tu propia máquina (127.0.0.1)."""
import os, sys, json, threading, subprocess, webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

AQUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, AQUI)
from compilar import guardar_json

TRABAJO = {"corriendo": False, "ok": None, "log": ""}


def correr(args):
    TRABAJO.update(corriendo=True, ok=None, log="")
    p = subprocess.Popen([sys.executable, os.path.join(AQUI, "compilar.py")] + args, cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for linea in p.stdout:
        TRABAJO["log"] = (TRABAJO["log"] + linea)[-20000:]
    TRABAJO.update(corriendo=False, ok=p.wait() == 0)


class Manejador(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=AQUI, **k)

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def _txt(self, t, code):
        b = t.encode(); self.send_response(code); self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path.startswith("/api/mundo"):
            with open(os.path.join(ROOT, "data", "mundo", "zona1.json"), encoding="utf-8") as f: return self._json(json.load(f))
        if self.path.startswith("/api/estado"): return self._json(TRABAJO)
        if self.path.startswith("/api/rom"):
            rom = os.path.join(ROOT, "out", "rom.bin")
            if not os.path.exists(rom): return self._txt("Todavía no hay ROM: compila primero.", 404)
            b = open(rom, "rb").read()
            self.send_response(200); self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", 'attachment; filename="manikin.bin"')
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        return super().do_GET()

    def do_PUT(self):
        if not self.path.startswith("/api/mundo"): return self._txt("no", 404)
        try:
            n = int(self.headers.get("Content-Length", 0)); guardar_json(json.loads(self.rfile.read(n)))
        except Exception as e: return self._txt(f"No se guardó: {e}", 400)
        return self._json({"ok": True})

    def do_POST(self):
        if TRABAJO["corriendo"]: return self._txt("Ya hay un trabajo corriendo.", 409)
        args = {"/api/trazar": ["--solo-arte"], "/api/compilar": []}.get(self.path)
        if args is None: return self._txt("no", 404)
        threading.Thread(target=correr, args=(args,), daemon=True).start()
        return self._json({"ok": True})

    def log_message(self, *a): pass


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    if not os.path.isdir(os.path.join(AQUI, "recursos")):
        subprocess.run([sys.executable, os.path.join(AQUI, "preparar.py")], cwd=ROOT, check=True)
    srv = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    url = f"http://127.0.0.1:{puerto}/"
    print("Editor de mundos en", url, "(Ctrl+C para cerrar)")
    try: webbrowser.open(url)
    except Exception: pass
    srv.serve_forever()


if __name__ == "__main__":
    main()
