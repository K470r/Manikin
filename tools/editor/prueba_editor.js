// Prueba del editor de mundos sin navegador: carga index.html en jsdom (con un lienzo falso), pinta, coloca un
// enemigo, crea una sala, la mueve en el mapa, le pone una puerta, deshace/rehace y guarda. Deja el mundo resultante
// en el archivo que se dé, para revisarlo con Python.
// Uso: NODE_PATH=<carpeta con jsdom> node tools/editor/prueba_editor.js salida.json
const fs = require("fs"), path = require("path");
const {JSDOM} = require("jsdom");
const AQUI = __dirname;
const html = fs.readFileSync(path.join(AQUI, "index.html"), "utf8")
  .replace('<link rel="stylesheet" href="editor.css">', "").replace('<script src="editor.js"></script>', "");
const dom = new JSDOM(html, {url: "https://editor.local/", runScripts: "outside-only", pretendToBeVisual: true});
const w = dom.window;
w.fetch = async (u) => {
  const p = new URL(u, "https://editor.local/").pathname.slice(1);
  if (p.startsWith("api/")) return {ok: false, status: 404, headers: {get: () => "text/plain"}, text: async () => ""};
  const f = path.join(AQUI, p); if (!fs.existsSync(f)) return {ok: false, status: 404, headers: {get: () => ""}};
  const b = fs.readFileSync(f);
  return {ok: true, status: 200, headers: {get: () => p.endsWith(".json") ? "application/json" : ""}, json: async () => JSON.parse(b), text: async () => b.toString(), blob: async () => b};
};
const llamadas = {};
const ctx = new Proxy({}, {get: (t, k) => k === "measureText" ? (s => ({width: String(s).length * 6})) : (k in t ? t[k] : (...a) => { llamadas[k] = (llamadas[k] || 0) + 1; }), set: (t, k, v) => { t[k] = v; return true; }});
w.HTMLCanvasElement.prototype.getContext = () => ctx;
w.HTMLElement.prototype.getBoundingClientRect = function () { return this.id === "mapa" ? {left: 0, top: 500, width: 900, height: 300} : {left: 0, top: 0, width: 1000, height: 400}; };
w.HTMLElement.prototype.setPointerCapture = () => {};
w.Image = class { constructor() { this.complete = true; this.naturalWidth = 0; } set src(v) { this._s = v; } };
w.devicePixelRatio = 1;
if (!w.Blob.prototype.text) w.Blob.prototype.text = function () { return new Promise(r => { const fr = new w.FileReader(); fr.onload = () => r(fr.result); fr.readAsText(this); }); };
w.eval(fs.readFileSync(path.join(AQUI, "editor.js"), "utf8") );
const esperar = ms => new Promise(r => setTimeout(r, ms));
const $ = id => w.document.getElementById(id);
const ev = (el, tipo, x, y, extra = {}) => { const e = new w.MouseEvent(tipo, {bubbles: true, clientX: x, clientY: y, button: extra.button || 0}); Object.defineProperty(e, "pointerId", {value: 1}); el.dispatchEvent(e); };
const enSala = (E, px, py) => [E.vista.ox + px * E.vista.z, E.vista.oy + py * E.vista.z];
function ok(c, msj) { if (!c) { console.error("FALLA:", msj); process.exitCode = 1; } else console.log("ok:", msj); }

(async () => {
  for (let i = 0; i < 50 && !w.__editor.mundo; i++) await esperar(50);
  const E = w.__editor; await esperar(100);
  ok(E.mundo.salas.length === 25, "carga las 25 salas del nivel 1");
  ok($("titulo-sala").textContent.startsWith("Sala 1"), "abre la sala 1");
  // ir a la ferretería desde el mapa
  const cel = n => { const s = E.mundo.salas.find(x => x.n === n); return [10 + (s.x + .5) * E_M().cw, 500 + 10 + (s.y + .5) * E_M().ch]; };
  function E_M() { const w0 = 900 - 20, gw = Math.max(...E.mundo.salas.map(s => s.x + s.w)) + 1, gh = Math.max(...E.mundo.salas.map(s => s.y + s.h)) + 1; let cw = Math.max(26, Math.min(96, w0 / gw)); const ch = Math.min(cw * .7, (300 - 20) / gh); cw = Math.min(cw, ch / .7); return {cw, ch}; }
  let [mx, my] = cel(12); ev($("mapa"), "pointerdown", mx, my); ev($("mapa"), "pointerup", mx, my);
  ok(E.n === 12, "clic en el mapa abre la ferretería");
  // pintar una plataforma con el rectángulo
  w.document.querySelector('[data-b="-"]').click();
  let s = E.mundo.salas.find(x => x.n === 12);
  const antes = s.filas[9];
  let [x0, y0] = enSala(E, 56 * 8 + 4, 9 * 8 + 4), [x1, y1] = enSala(E, 66 * 8 + 4, 9 * 8 + 4);
  ev($("lienzo"), "pointerdown", x0, y0); ev($("lienzo"), "pointermove", x1, y1); ev($("lienzo"), "pointerup", x1, y1);
  ok(s.filas[9].slice(56, 67) === "-".repeat(11) && s.filas[9] !== antes, "el rectángulo pinta 11 tiles de plataforma");
  ok($("revision").textContent.includes("Arte sin trazar"), "avisa que la sala cambió y falta trazar el arte");
  // deshacer y rehacer
  w.document.getElementById("b-deshacer").click(); s = E.mundo.salas.find(x => x.n === 12);
  ok(s.filas[9] === antes, "deshacer quita la plataforma");
  w.document.getElementById("b-rehacer").click(); s = E.mundo.salas.find(x => x.n === 12);
  ok(s.filas[9].slice(56, 67) === "-".repeat(11), "rehacer la vuelve a poner");
  // colocar un roedor: cae al piso de abajo
  w.document.querySelector('[data-c="roedor"]').click();
  const nc = s.cosas.length; [x0, y0] = enSala(E, 100, 120);
  ev($("lienzo"), "pointerdown", x0, y0); ev($("lienzo"), "pointerup", x0, y0);
  ok(s.cosas.length === nc + 1 && s.cosas[nc].tipo === "roedor" && s.cosas[nc].y === 200, "el roedor se apoya en el piso (y = 200)");
  // fragmento nuevo toma el siguiente número libre
  w.document.querySelector('[data-c="fragmento"]').click(); ev($("lienzo"), "pointerdown", x0, y0); ev($("lienzo"), "pointerup", x0, y0);
  const usados = E.mundo.salas.flatMap(x => x.cosas.filter(c => c.tipo === "fragmento").map(c => c.extra));
  ok(new Set(usados).size === usados.length, "el fragmento nuevo no repite número (" + usados.join(",") + ")");
  w.dispatchEvent(new w.KeyboardEvent("keydown", {key: "Escape"}));
  // sala nueva, al mapa debajo de las calderas, con puerta arriba
  $("b-nueva").click();
  const nueva = E.mundo.salas[E.mundo.salas.length - 1];
  ok(nueva.n === 26 && E.n === 26 && nueva.filas.length === 28 && nueva.filas[0].length === 40, "Nueva sala crea la 26 de una pantalla");
  [mx, my] = cel(26); const destino = [10 + .5 * E_M().cw, 500 + 10 + 5.5 * E_M().ch];
  ev($("mapa"), "pointerdown", mx, my); ev($("mapa"), "pointermove", destino[0], destino[1]); ev($("mapa"), "pointerup", destino[0], destino[1]);
  ok(nueva.x === 0 && nueva.y === 5, "arrastrar en el mapa la deja en (0, 5), bajo las calderas");
  w.dispatchEvent(new w.KeyboardEvent("keydown", {key: "p"}));
  const nconn = E.mundo.conexiones.length; [x0, y0] = enSala(E, 20 * 8, 8);
  ev($("lienzo"), "pointerdown", x0, y0); ev($("lienzo"), "pointerup", x0, y0);
  const con = E.mundo.conexiones[E.mundo.conexiones.length - 1];
  ok(E.mundo.conexiones.length === nconn + 1 && con.a === 26 && con.b === 24, "la herramienta Puerta enlaza la sala nueva con las calderas");
  const cal = E.mundo.salas.find(x => x.n === 24);
  ok(nueva.filas[0].slice(16, 24) === "........" && cal.filas[27].slice(16, 24) === "........", "abre el hueco en las dos salas");
  $("f-cerr").value = "esfera"; $("f-cerr").dispatchEvent(new w.Event("change"));
  ok(con.cerrojo === "esfera", "el cerrojo se cambia desde el panel");
  // nombre de la sala → identificador
  $("s-nombre").value = "Túnel de mantenimiento"; $("s-nombre").dispatchEvent(new w.Event("change"));
  ok(nueva.ident === "TUNEL_DE_MANTENIMIENTO", "el nombre da el identificador SALA_N1_TUNEL_DE_MANTENIMIENTO");
  // tamaño
  $("s-w").value = "2"; $("s-w").dispatchEvent(new w.Event("change"));
  ok(nueva.filas[0].length === 80 && E.mundo.conexiones.includes(con), "la sala crece a 2 pantallas y conserva la puerta");
  // guardar (sin servidor ni base de datos: queda en el navegador)
  $("b-guardar").click(); await esperar(50);
  const g = JSON.parse(w.localStorage.getItem("manikin-editor-guardado"));
  ok(g && g.m.salas.length === 26, "Guardar deja el mundo con 26 salas");
  fs.writeFileSync(process.argv[2] || "/tmp/mundo_prueba.json", JSON.stringify(g.m));
  // bajar mis salas: un archivo con fecha en el nombre y el mundo entero
  let bajado = null;
  w.URL.createObjectURL = b => { bajado = b; return "blob:x"; }; w.URL.revokeObjectURL = () => {};
  w.HTMLAnchorElement.prototype.click = function () { bajado = {nombre: this.download, blob: bajado}; };
  $("b-bajar").click(); await esperar(50);
  ok(bajado && /^manikin-salas-zona1-\d{4}-\d\d-\d\d-\d{4}\.json$/.test(bajado.nombre), "Bajar mis salas da " + (bajado && bajado.nombre));
  const txt = await bajado.blob.text();
  ok(JSON.parse(txt).salas.length === 26, "el archivo bajado trae las 26 salas");
  // cargar salas: el archivo original del repo (25 salas), con aviso antes de cambiar
  const orig = fs.readFileSync(path.join(AQUI, "recursos", "zona1.json"), "utf8");
  const file = new w.File([orig], "salas.json", {type: "application/json"});
  Object.defineProperty($("archivo"), "files", {value: [file], configurable: true});
  $("archivo").dispatchEvent(new w.Event("change")); await esperar(100);
  ok(!$("dialogo").hidden && $("dlg-txt").textContent.includes("26 salas"), "pregunta antes de cambiar las salas");
  $("dlg-ok").click();
  ok(E.mundo.salas.length === 25, "Cargar salas vuelve a las 25 del archivo");
  $("b-deshacer").click();
  ok(E.mundo.salas.length === 26, "y se puede deshacer");
  const malo = new w.File(["{\"hola\": 1}"], "malo.json");
  Object.defineProperty($("archivo"), "files", {value: [malo], configurable: true});
  $("archivo").dispatchEvent(new w.Event("change")); await esperar(100);
  ok($("dlg-txt").textContent.includes("No pude abrir") && E.mundo.salas.length === 26, "un archivo que no es de salas no cambia nada");
  ok(llamadas.drawImage || llamadas.fillRect, "dibuja en el lienzo");
  console.log(process.exitCode ? "HAY FALLAS" : "TODO BIEN");
})().catch(e => { console.error(e); process.exit(1); });
