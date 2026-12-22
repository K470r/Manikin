/* Editor de mundos de SERA - Manikin.
 *
 * Edita data/mundo/zona1.json (ver tools/nivel1/mundo.py): la forma de cada sala (un carácter por tile de 8 px),
 * sus puertas (conexiones entre salas con cerrojo y hueco), lo que hay en ella (enemigos, objetos, peligros) y dónde
 * aparece SERA. Corre de tres maneras:
 *   - local: python3 tools/editor/servidor.py  (guarda en el repo, traza el arte y compila con un botón)
 *   - en claude.ai: guarda en la base de datos de la página; Claude pasa lo guardado al repo y compila
 *   - archivo suelto: guarda solo en este navegador y deja copiar el JSON
 * Los recursos (arte de cada sala, sprites aprobados, muestras de bloques) salen de tools/editor/preparar.py. */
{
const PW = 40, PH = 28;                      // una pantalla en tiles
const ALTO_PUERTA = 10;
const LADOS = {izq: [-1, 0], der: [1, 0], arr: [0, -1], aba: [0, 1]};
const OPUESTO = {izq: "der", der: "izq", arr: "aba", aba: "arr"};
const HERR = [["pincel", "Pincel", "b"], ["rect", "Rectángulo", "r"], ["borrar", "Borrar", "e"],
              ["mover", "Mover", "m"], ["puerta", "Puerta", "p"], ["inicio", "Inicio", "i"]];
const AYUDA = {
  pincel: "Pincel · clic y arrastra para pintar el bloque elegido tile por tile · clic derecho borra",
  rect: "Rectángulo · clic y arrastra para llenar un rectángulo con el bloque elegido · clic derecho borra",
  borrar: "Borrar · arrastra para vaciar tiles (o un rectángulo) · también borra la cosa sobre la que hagas clic",
  mover: "Mover · arrastra enemigos, objetos, el inicio o el hueco de una puerta · clic elige para ver sus datos",
  puerta: "Puerta · clic cerca del borde de la sala donde haya otra sala al lado en el mapa: se abre el hueco en las dos",
  inicio: "Inicio · clic donde quieres que aparezca SERA al entrar con el menú de prueba (la bodega: donde empieza el juego)",
  cosa: "Colocar · clic pone lo elegido; los que caminan se apoyan solos en el piso de abajo · Esc vuelve al bloque",
};
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));

const E = {
  cat: null, mundo: null, base: "", n: 1, herr: "rect", bloque: "-", cosa: null, sel: null,
  capas: {arte: true, col: true, rej: true, cosas: true}, vista: {z: 2, ox: 10, oy: 10}, vistas: {},
  undo: [], redo: [], sucio: false, modo: "suelto", db: null, imgs: {}, avisos: [],
};
window.__editor = E;            // para la prueba sin navegador (tools/editor/prueba_editor.js)

/* ------------------------------------------------------------------ datos */
const sala = n => E.mundo.salas.find(s => s.n === n);
const tiposCosa = () => Object.fromEntries(E.cat.cosas.map(c => [c.tipo, c]));
const cerrojo = id => E.cat.cerrojos.find(c => c.id === id) || {color: "#888", nombre: id};
const W = s => s.filas[0].length, H = s => s.filas.length;
const solido = ch => ch !== "." && ch !== undefined;
function tile(s, r, c) { return r < 0 || c < 0 || r >= H(s) || c >= W(s) ? undefined : s.filas[r][c]; }
function poner(s, r, c, ch) {
  if (r < 0 || c < 0 || r >= H(s) || c >= W(s)) return;
  const f = s.filas[r]; if (f[c] === ch) return;
  s.filas[r] = f.slice(0, c) + ch + f.slice(c + 1);
}
function llenar(s, r0, r1, c0, c1, ch) {
  for (let r = Math.max(0, r0); r <= Math.min(H(s) - 1, r1); r++) {
    const a = Math.max(0, c0), b = Math.min(W(s) - 1, c1); if (b < a) continue;
    const f = s.filas[r]; s.filas[r] = f.slice(0, a) + ch.repeat(b - a + 1) + f.slice(b + 1);
  }
}
function celdas(s) { const o = new Set(); for (let i = 0; i < s.w; i++) for (let j = 0; j < s.h; j++) o.add((s.x + i) + "," + (s.y + j)); return o; }
function salaEnCelda(x, y, menos) { return E.mundo.salas.find(s => s !== menos && x >= s.x && x < s.x + s.w && y >= s.y && y < s.y + s.h); }
function ladoDe(con) {
  const a = sala(con.a), b = sala(con.b); if (!a || !b) return null;
  const [cx, cy] = con.celda, cb = celdas(b);
  for (const [l, [dx, dy]] of Object.entries(LADOS)) if (cb.has((cx + dx) + "," + (cy + dy))) return l;
  return null;
}
/* puertas de una sala en el orden de tools/nivel1/mapa.py puertas(): conexiones en orden, primero a y luego b */
function puertasDe(n) {
  const out = [];
  E.mundo.conexiones.forEach((con, i) => {
    const lado = ladoDe(con);
    if (con.a === n) { const s = sala(n); out.push({i, ext: "a", lado, sx: con.celda[0] - s.x, sy: con.celda[1] - s.y, destino: con.b, cerrojo: con.cerrojo, hueco: con.hueco_a, entra: true}); }
    if (con.b === n && lado) {
      const s = sala(n), [dx, dy] = LADOS[lado];
      out.push({i, ext: "b", lado: OPUESTO[lado], sx: con.celda[0] + dx - s.x, sy: con.celda[1] + dy - s.y, destino: con.a, cerrojo: con.cerrojo, hueco: con.hueco_b, entra: con.cerrojo !== "una_via"});
    }
  });
  return out;
}

/* ------------------------------------------------------------------ deshacer */
function guardarPaso() {
  E.undo.push(JSON.stringify(E.mundo)); if (E.undo.length > 80) E.undo.shift();
  E.redo = []; marcarSucio();
}
function deshacer() { if (!E.undo.length) return; E.redo.push(JSON.stringify(E.mundo)); E.mundo = JSON.parse(E.undo.pop()); E.sel = null; if (!sala(E.n)) E.n = E.mundo.salas[0].n; marcarSucio(); todo(); }
function rehacer() { if (!E.redo.length) return; E.undo.push(JSON.stringify(E.mundo)); E.mundo = JSON.parse(E.redo.pop()); E.sel = null; if (!sala(E.n)) E.n = E.mundo.salas[0].n; marcarSucio(); todo(); }
function marcarSucio() {
  E.sucio = true; estado("Cambios sin guardar");
  try { localStorage.setItem("manikin-editor-borrador", JSON.stringify({t: Date.now(), m: E.mundo})); } catch (e) {}
}
function estado(t, cls) { const e = $("estado"); e.textContent = t; e.className = cls || ""; }

/* ------------------------------------------------------------------ imágenes */
function img(src) {
  if (!src) return null;
  if (!E.imgs[src]) { const im = new Image(); im.onload = () => { dibujarSala(); dibujarMapa(); }; im.src = "recursos/" + src; E.imgs[src] = im; }
  const im = E.imgs[src]; return im.complete && im.naturalWidth ? im : null;
}

/* ------------------------------------------------------------------ paneles de la izquierda */
function panelIzq() {
  $("herr").innerHTML = HERR.map(([id, t]) => `<button data-h="${id}" class="${E.herr === id && !E.cosa ? "on" : ""}">${t}</button>`).join("");
  $("bloques").innerHTML = E.cat.bloques.map(b => {
    const sel = !E.cosa && b.ch === E.bloque;
    return `<button class="pieza${sel ? " sel" : ""}" data-b="${esc(b.ch)}" title="${esc(b.ayuda)}"><img src="recursos/${esc(b.muestra)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'mu'}))"><span>${esc(b.nombre)}<br><span class="sub">'${esc(b.ch)}'</span></span></button>`;
  }).join("");
  const ficha = (c, peq) => `<button class="ficha${peq ? " peq" : ""}${E.cosa === c.tipo ? " sel" : ""}" data-c="${esc(c.tipo)}" title="${esc(c.nombre)}">${c.sprite ? `<img src="recursos/${esc(c.sprite)}" alt="">` : ""}<span>${esc(corto(c.nombre))}</span></button>`;
  $("enemigos").innerHTML = E.cat.cosas.filter(c => c.grupo === "enemigo").map(c => ficha(c)).join("");
  $("objetos").innerHTML = E.cat.cosas.filter(c => c.grupo !== "enemigo").map(c => ficha(c, true)).join("");
}
const corto = n => ({"Rastreador terrestre": "R. terrestre", "Roedor de cables": "Roedor", "Maniquí poseído": "Maniquí pos.", "Vaina centinela": "Vaina",
  "Soldado de asalto": "Soldado", "Fragmento de código": "Fragmento", "Celda de energía": "Celda", "Mejora: Chispa": "Chispa", "Mejora: Barrida": "Barrida",
  "Pedestal de recarga": "Pedestal", "Directorio (mapa)": "Directorio", "Salida del nivel": "Salida", "Jefe de la zona": "Jefe", "Chorro de vapor": "Vapor"}[n] || n);

$("izq").addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.h) { E.herr = b.dataset.h; E.cosa = null; }
  if (b.dataset.b !== undefined) { E.bloque = b.dataset.b; E.cosa = null; if (!["pincel", "rect"].includes(E.herr)) E.herr = "rect"; }
  if (b.dataset.c) { E.cosa = b.dataset.c; }
  panelIzq(); ayuda();
});
function ayuda() { $("ayuda").textContent = E.cosa ? AYUDA.cosa + " · " + tiposCosa()[E.cosa].nombre : AYUDA[E.herr]; }

/* ------------------------------------------------------------------ la sala */
const cv = $("lienzo"), cx = cv.getContext("2d");
let drag = null, espacio = false, hover = null;

function tamLienzo(c) {
  const r = c.getBoundingClientRect(), d = devicePixelRatio || 1;
  if (c.width !== Math.round(r.width * d) || c.height !== Math.round(r.height * d)) { c.width = Math.round(r.width * d); c.height = Math.round(r.height * d); }
  return {w: r.width, h: r.height, d};
}
function encuadrar() {
  const s = sala(E.n), {w, h} = tamLienzo(cv);
  const z = Math.max(0.5, Math.min(4, Math.min((w - 20) / (W(s) * 8), (h - 20) / (H(s) * 8))));
  E.vista = {z, ox: (w - W(s) * 8 * z) / 2, oy: (h - H(s) * 8 * z) / 2};
}
function aSala(ev) {
  const r = cv.getBoundingClientRect(), v = E.vista;
  const x = (ev.clientX - r.left - v.ox) / v.z, y = (ev.clientY - r.top - v.oy) / v.z;
  return {x, y, c: Math.floor(x / 8), r: Math.floor(y / 8)};
}
function dibujarSala() {
  if (!E.mundo) return;
  const s = sala(E.n), {w, h, d} = tamLienzo(cv), v = E.vista, z = v.z, T = 8 * z;
  cx.setTransform(d, 0, 0, d, 0, 0); cx.imageSmoothingEnabled = false;
  cx.fillStyle = "#0c0d10"; cx.fillRect(0, 0, w, h);
  cx.save(); cx.translate(v.ox, v.oy);
  const ww = W(s), hh = H(s);
  cx.fillStyle = "#14161b"; cx.fillRect(0, 0, ww * T, hh * T);
  const art = E.cat.arte[s.ident], ai = art && E.capas.arte ? img(art.archivo) : null;
  const r0 = Math.max(0, Math.floor(-v.oy / T)), r1 = Math.min(hh - 1, Math.ceil((h - v.oy) / T));
  const c0 = Math.max(0, Math.floor(-v.ox / T)), c1 = Math.min(ww - 1, Math.ceil((w - v.ox) / T));
  if (ai) cx.drawImage(ai, 0, 0, Math.min(ai.width, ww * 8), Math.min(ai.height, hh * 8), 0, 0, Math.min(ai.width, ww * 8) * z, Math.min(ai.height, hh * 8) * z);
  const muestras = {};
  for (const b of E.cat.bloques) muestras[b.ch] = img(b.muestra);
  for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
    const ch = s.filas[r][c];
    const viejo = art && art.filas[r] !== undefined ? art.filas[r][c] : undefined;
    const enArte = ai && r * 8 < ai.height && c * 8 < ai.width && viejo === ch && W(s) * 8 === ai.width && H(s) * 8 === ai.height;
    if (enArte) continue;
    if (ch === ".") { if (ai && r * 8 < ai.height && c * 8 < ai.width) { cx.fillStyle = "rgba(20,22,27,.85)"; cx.fillRect(c * T, r * T, T, T); } continue; }
    const m = muestras[ch];
    if (m) cx.drawImage(m, (c % 3) * 8, (r % 3) * 8, 8, 8, c * T, r * T, T + .5, T + .5);
    else { cx.fillStyle = "#58606c"; cx.fillRect(c * T, r * T, T, T); }
    if (ai) { cx.fillStyle = "rgba(255,176,59,.28)"; cx.fillRect(c * T, r * T, T, T); }
  }
  if (E.capas.col) {
    cx.fillStyle = "rgba(255,60,60,.2)";
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) if (solido(s.filas[r][c])) cx.fillRect(c * T, r * T, T, T);
  }
  if (E.capas.rej && z >= 1.2) {
    cx.strokeStyle = "rgba(255,255,255,.08)"; cx.lineWidth = 1; cx.beginPath();
    for (let c = c0; c <= c1 + 1; c++) { cx.moveTo(c * T + .5, r0 * T); cx.lineTo(c * T + .5, (r1 + 1) * T); }
    for (let r = r0; r <= r1 + 1; r++) { cx.moveTo(c0 * T, r * T + .5); cx.lineTo((c1 + 1) * T, r * T + .5); }
    cx.stroke();
  }
  cx.strokeStyle = "rgba(255,255,255,.5)"; cx.lineWidth = 2; cx.font = "11px DejaVu Sans, sans-serif";
  for (let i = 0; i < s.w; i++) for (let j = 0; j < s.h; j++) {
    cx.strokeRect(i * PW * T, j * PH * T, PW * T, PH * T);
    cx.fillStyle = "rgba(255,255,255,.55)"; cx.fillText(`pantalla ${j * s.w + i + 1}`, i * PW * T + 6, j * PH * T + 14);
  }
  // puertas
  puertasDe(s.n).forEach(p => {
    const [a0, a1, b0, b1] = p.hueco, col = cerrojo(p.cerrojo).color;
    const sel = E.sel && E.sel.k === "puerta" && E.sel.i === p.i;
    cx.strokeStyle = col; cx.lineWidth = sel ? 4 : 3; cx.strokeRect(b0 * T, a0 * T, (b1 - b0 + 1) * T, (a1 - a0 + 1) * T);
    const dest = sala(p.destino), txt = (p.lado === "der" || p.lado === "aba" ? "→ " : "← ") + (dest ? dest.nombre : "?") + ` (${cerrojo(p.cerrojo).nombre.toLowerCase()}${p.cerrojo === "una_via" ? (p.entra ? ", se abre aquí" : ", solo desde allá") : ""})`;
    const tw = cx.measureText(txt).width;
    let tx = b0 * T + (p.lado === "der" ? -tw - 8 : p.lado === "izq" ? (b1 - b0 + 1) * T + 6 : 0), ty = p.lado === "arr" ? (a1 + 1) * T + 16 : a0 * T - 6;
    tx = Math.max(2, Math.min(ww * T - tw - 4, tx));
    cx.fillStyle = "rgba(0,0,0,.7)"; cx.fillRect(tx - 3, ty - 12, tw + 6, 16);
    cx.fillStyle = col; cx.fillText(txt, tx, ty);
  });
  // cosas
  const tipos = tiposCosa();
  if (E.capas.cosas) s.cosas.forEach((c, i) => {
    const t = tipos[c.tipo] || {w: 16, h: 16, nombre: c.tipo}, bb = cajaCosa(c, t);
    const sel = E.sel && E.sel.k === "cosa" && E.sel.i === i;
    if (c.tipo === "cable_pelado") { cx.fillStyle = "rgba(255,220,60,.85)"; cx.fillRect(c.x * z, (c.y - 4) * z, (c.extra - c.x) * z, 4 * z); }
    const im = t.sprite ? img(t.sprite) : null;
    if (im && c.tipo !== "cable_pelado") cx.drawImage(im, bb.x * z, bb.y * z, bb.w * z, bb.h * z);
    else if (!im) {
      cx.fillStyle = "rgba(64,220,230,.18)"; cx.fillRect(bb.x * z, bb.y * z, bb.w * z, bb.h * z);
      cx.fillStyle = "#bff6fa"; cx.fillText(corto(t.nombre), bb.x * z + 3, bb.y * z + 13);
    }
    if (c.tipo === "fragmento" || c.tipo === "celda") { cx.fillStyle = "#fff"; cx.fillText(String(c.extra), (bb.x + bb.w) * z + 2, bb.y * z + 10); }
    if (c.tipo === "rastreador" && c.extra === 1) { cx.fillStyle = "#ff8c28"; cx.fillText("alarma", bb.x * z, bb.y * z - 3); }
    cx.strokeStyle = sel ? "#ffb03b" : "rgba(255,255,255,.45)"; cx.lineWidth = sel ? 2 : 1;
    cx.strokeRect(bb.x * z - 2, bb.y * z - 2, bb.w * z + 4, bb.h * z + 4);
  });
  // inicio
  if (s.inicio) {
    const [x, y] = s.inicio, sel = E.sel && E.sel.k === "inicio";
    cx.fillStyle = "#40dce6"; cx.beginPath(); cx.moveTo(x * z, y * z); cx.lineTo(x * z - 9, y * z - 16); cx.lineTo(x * z + 9, y * z - 16); cx.fill();
    cx.strokeStyle = sel ? "#ffb03b" : "rgba(64,220,230,.6)"; cx.lineWidth = sel ? 2 : 1; cx.strokeRect((x - 8) * z, (y - 56) * z, 16 * z, 56 * z);
    cx.fillText("Inicio", x * z - 15, (y - 58) * z);
  }
  // lo que se está dibujando
  if (drag && drag.tipo === "rect") {
    const [ra, rb] = [Math.min(drag.r0, drag.r1), Math.max(drag.r0, drag.r1)], [ca, cb] = [Math.min(drag.c0, drag.c1), Math.max(drag.c0, drag.c1)];
    cx.fillStyle = drag.ch === "." ? "rgba(255,80,80,.3)" : "rgba(255,176,59,.35)"; cx.fillRect(ca * T, ra * T, (cb - ca + 1) * T, (rb - ra + 1) * T);
    cx.strokeStyle = "#ffb03b"; cx.lineWidth = 2; cx.strokeRect(ca * T, ra * T, (cb - ca + 1) * T, (rb - ra + 1) * T);
    cx.fillStyle = "#ffd28a"; cx.fillText(`${(E.cat.bloques.find(b => b.ch === drag.ch) || {}).nombre || ""} · ${cb - ca + 1} x ${rb - ra + 1}`, ca * T, ra * T - 5);
  } else if (hover && ["pincel", "rect", "borrar"].includes(E.herr) && !E.cosa) {
    cx.strokeStyle = "rgba(255,176,59,.8)"; cx.lineWidth = 1; cx.strokeRect(hover.c * T, hover.r * T, T, T);
  }
  cx.restore();
}
function cajaCosa(c, t) {
  if (c.tipo === "cable_pelado") return {x: c.x - 4, y: c.y - 16, w: Math.max(8, c.extra - c.x) + 8, h: 16};
  const w = t.w, h = t.h, y = t.flota ? c.y - h / 2 : c.y - h;
  return {x: c.x - w / 2, y, w, h};
}
function cosaEn(s, x, y) {
  const tipos = tiposCosa();
  for (let i = s.cosas.length - 1; i >= 0; i--) {
    const b = cajaCosa(s.cosas[i], tipos[s.cosas[i].tipo] || {w: 16, h: 16});
    if (x >= b.x - 2 && x <= b.x + b.w + 2 && y >= b.y - 2 && y <= b.y + b.h + 2) return i;
  }
  return -1;
}
function puertaEn(s, r, c) {
  for (const p of puertasDe(s.n)) { const [a0, a1, b0, b1] = p.hueco; if (r >= a0 - 1 && r <= a1 + 1 && c >= b0 - 1 && c <= b1 + 1) return p; }
  return null;
}
function pisoBajo(s, x, y) {   // y de los pies: la primera fila sólida debajo de y
  const c = Math.max(0, Math.min(W(s) - 1, Math.floor(x / 8)));
  for (let r = Math.max(0, Math.floor(y / 8)); r < H(s); r++) if (solido(s.filas[r][c])) return r * 8;
  return Math.round(y / 8) * 8;
}

cv.addEventListener("contextmenu", e => e.preventDefault());
cv.addEventListener("pointerdown", e => {
  cv.setPointerCapture(e.pointerId);
  const s = sala(E.n), p = aSala(e);
  if (e.button === 1 || espacio) { drag = {tipo: "pan", x: e.clientX, y: e.clientY, ox: E.vista.ox, oy: E.vista.oy}; return; }
  const derecho = e.button === 2;
  if (E.cosa && !derecho) { colocarCosa(s, p); return; }
  const h = derecho ? (E.herr === "rect" ? "rect" : "pincel") : E.herr;
  const ch = derecho || h === "borrar" ? "." : E.bloque;
  if (h === "borrar" && !derecho) {
    const i = cosaEn(s, p.x, p.y);
    if (i >= 0) { guardarPaso(); s.cosas.splice(i, 1); E.sel = null; todo(); return; }
  }
  if (h === "pincel" || (h === "borrar" && !e.shiftKey)) { guardarPaso(); drag = {tipo: "pincel", ch}; poner(s, p.r, p.c, ch); dibujarSala(); return; }
  if (h === "rect" || h === "borrar") { drag = {tipo: "rect", ch, r0: p.r, c0: p.c, r1: p.r, c1: p.c}; dibujarSala(); return; }
  if (h === "mover") {
    const i = cosaEn(s, p.x, p.y);
    if (i >= 0) { E.sel = {k: "cosa", i}; guardarPaso(); drag = {tipo: "cosa", i, dx: s.cosas[i].x - p.x, dy: s.cosas[i].y - p.y, ex: s.cosas[i].extra - s.cosas[i].x}; todo(); return; }
    if (s.inicio && Math.abs(p.x - s.inicio[0]) < 10 && p.y < s.inicio[1] + 4 && p.y > s.inicio[1] - 58) { E.sel = {k: "inicio"}; guardarPaso(); drag = {tipo: "inicio"}; todo(); return; }
    const pu = puertaEn(s, p.r, p.c);
    if (pu) { E.sel = {k: "puerta", i: pu.i}; guardarPaso(); drag = {tipo: "puerta", p: pu, r: p.r, c: p.c}; todo(); return; }
    E.sel = null; todo(); return;
  }
  if (h === "puerta") { ponerPuerta(s, p); return; }
  if (h === "inicio") { guardarPaso(); s.inicio = [Math.round(p.x), pisoBajo(s, p.x, p.y)]; E.sel = {k: "inicio"}; todo(); }
});
cv.addEventListener("pointermove", e => {
  const s = sala(E.n), p = aSala(e);
  hover = p;
  if (!drag) { dibujarSala(); return; }
  if (drag.tipo === "pan") { E.vista.ox = drag.ox + e.clientX - drag.x; E.vista.oy = drag.oy + e.clientY - drag.y; dibujarSala(); return; }
  if (drag.tipo === "pincel") { poner(s, p.r, p.c, drag.ch); dibujarSala(); return; }
  if (drag.tipo === "rect") { drag.r1 = p.r; drag.c1 = p.c; dibujarSala(); return; }
  if (drag.tipo === "cosa") {
    const c = s.cosas[drag.i], t = tiposCosa()[c.tipo];
    c.x = Math.round((p.x + drag.dx) / 4) * 4;
    c.y = t && !t.flota ? pisoBajo(s, c.x, p.y + drag.dy - 8) : Math.round((p.y + drag.dy) / 4) * 4;
    if (c.tipo === "cable_pelado") c.extra = c.x + drag.ex;
    dibujarSala(); panelSel(); return;
  }
  if (drag.tipo === "inicio") { s.inicio = [Math.round(p.x), pisoBajo(s, p.x, p.y - 8)]; dibujarSala(); panelSel(); return; }
  if (drag.tipo === "puerta") {
    const pu = drag.p, [a0, a1, b0, b1] = pu.hueco;
    if (pu.lado === "izq" || pu.lado === "der") {
      const dr = p.r - drag.r, top = pu.sy * PH, bot = pu.sy * PH + PH - 1;
      if (dr && a0 + dr >= top && a1 + dr <= bot) { moverHueco(s, pu, [a0 + dr, a1 + dr, b0, b1]); drag.r = p.r; }
    } else {
      const dc = p.c - drag.c, izq = pu.sx * PW, der = pu.sx * PW + PW - 1;
      if (dc && b0 + dc >= izq && b1 + dc <= der) { moverHueco(s, pu, [a0, a1, b0 + dc, b1 + dc]); drag.c = p.c; }
    }
    dibujarSala(); panelSel();
  }
});
cv.addEventListener("pointerup", () => {
  if (!drag) return;
  const s = sala(E.n);
  if (drag.tipo === "rect") {
    guardarPaso();
    llenar(s, Math.min(drag.r0, drag.r1), Math.max(drag.r0, drag.r1), Math.min(drag.c0, drag.c1), Math.max(drag.c0, drag.c1), drag.ch);
  }
  drag = null; todo();
});
cv.addEventListener("pointerleave", () => { hover = null; dibujarSala(); });
cv.addEventListener("wheel", e => {
  e.preventDefault();
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top, v = E.vista;
  const z2 = Math.max(0.4, Math.min(8, v.z * (e.deltaY < 0 ? 1.15 : 1 / 1.15)));
  v.ox = mx - (mx - v.ox) * z2 / v.z; v.oy = my - (my - v.oy) * z2 / v.z; v.z = z2; dibujarSala();
}, {passive: false});

function colocarCosa(s, p) {
  const t = tiposCosa()[E.cosa]; guardarPaso();
  const x = Math.round(p.x / 4) * 4;
  const c = {tipo: E.cosa, x, y: t.flota ? Math.round(p.y / 4) * 4 : pisoBajo(s, x, p.y), extra: 0};
  if (E.cosa === "cable_pelado") c.extra = x + 40;
  if (E.cosa === "fragmento" || E.cosa === "celda") {
    const usados = new Set(); E.mundo.salas.forEach(sa => sa.cosas.forEach(o => { if (o.tipo === E.cosa) usados.add(o.extra); }));
    c.extra = 1; while (usados.has(c.extra)) c.extra++;
  }
  s.cosas.push(c); E.sel = {k: "cosa", i: s.cosas.length - 1}; todo();
}

/* ------------------------------------------------------------------ puertas */
function huecoPorDefecto(s, lado, sx, sy) {
  if (lado === "izq" || lado === "der") {
    const piso = PH * sy + 25;
    let c0 = lado === "izq" ? 0 : W(s) - 2, c1 = lado === "izq" ? 1 : W(s) - 1;
    // si el muro es más grueso, el hueco lo atraviesa entero
    const fila = piso - 5;
    if (lado === "izq") while (c1 + 1 < W(s) && c1 < 8 && solido(tile(s, fila, c1 + 1))) c1++;
    else while (c0 - 1 >= 0 && c0 > W(s) - 9 && solido(tile(s, fila, c0 - 1))) c0--;
    return [piso - ALTO_PUERTA, piso - 1, c0, c1];
  }
  const c0 = PW * sx + 16, c1 = c0 + 7;
  if (lado === "arr") { let r1 = 0; while (r1 + 1 < H(s) && tile(s, r1 + 1, c0) === "#") r1++; return [0, Math.max(r1, 2), c0, c1]; }
  let r0 = H(s) - 1; while (r0 - 1 > 0 && "=#".includes(tile(s, r0 - 1, c0))) r0--;
  return [Math.min(r0, H(s) - 3), H(s) - 1, c0, c1];
}
function relleno(lado) { return lado === "aba" ? "=" : "#"; }
function moverHueco(s, pu, nuevo) {
  const con = E.mundo.conexiones[pu.i], [a0, a1, b0, b1] = pu.hueco;
  llenar(s, a0, a1, b0, b1, relleno(pu.lado));
  llenar(s, nuevo[0], nuevo[1], nuevo[2], nuevo[3], ".");
  if (pu.ext === "a") con.hueco_a = nuevo; else con.hueco_b = nuevo;
  pu.hueco = nuevo;
}
function ponerPuerta(s, p) {
  const r = Math.max(0, Math.min(H(s) - 1, p.r)), c = Math.max(0, Math.min(W(s) - 1, p.c));
  const ya = puertaEn(s, r, c); if (ya) { E.sel = {k: "puerta", i: ya.i}; todo(); return; }
  const sx = Math.floor(c / PW), sy = Math.floor(r / PH);
  const dist = {izq: c, der: W(s) - 1 - c, arr: r, aba: H(s) - 1 - r};
  const lado = Object.keys(dist).sort((a, b) => dist[a] - dist[b])[0];
  const [dx, dy] = LADOS[lado], celda = [s.x + sx, s.y + sy];
  const b = salaEnCelda(celda[0] + dx, celda[1] + dy, s);
  if (!b) { dialogo(`<p>No hay ninguna sala al ${({izq: "lado izquierdo", der: "lado derecho", arr: "lado de arriba", aba: "lado de abajo"})[lado]} de esa pantalla en el mapa.</p><p>Mueve o crea una sala ahí en el mapa de abajo y vuelve a poner la puerta.</p>`); return; }
  guardarPaso();
  const bsx = celda[0] + dx - b.x, bsy = celda[1] + dy - b.y;
  const con = {a: s.n, b: b.n, cerrojo: "libre", celda, hueco_a: huecoPorDefecto(s, lado, sx, sy), hueco_b: huecoPorDefecto(b, OPUESTO[lado], bsx, bsy)};
  E.mundo.conexiones.push(con);
  llenar(s, ...con.hueco_a, "."); llenar(b, ...con.hueco_b, ".");
  E.sel = {k: "puerta", i: E.mundo.conexiones.length - 1}; todo();
}
function borrarPuerta(i) {
  guardarPaso();
  const con = E.mundo.conexiones[i], lado = ladoDe(con), a = sala(con.a), b = sala(con.b);
  if (a) llenar(a, ...con.hueco_a, relleno(lado));
  if (b && lado) llenar(b, ...con.hueco_b, relleno(OPUESTO[lado]));
  E.mundo.conexiones.splice(i, 1); E.sel = null; todo();
}

/* ------------------------------------------------------------------ panel de lo seleccionado */
function fila(lbl, html) { return `<div class="fila"><span>${lbl}</span><div class="dos">${html}</div></div>`; }
function panelSel() {
  const s = sala(E.n), el = $("sel"), sel = E.sel;
  if (!sel) { el.innerHTML = `<p>Nada elegido. Con la herramienta Mover haz clic en un enemigo, un objeto, el inicio o una puerta para ver y cambiar sus datos.</p>`; return; }
  if (sel.k === "cosa") {
    const c = s.cosas[sel.i]; if (!c) { E.sel = null; return panelSel(); }
    const t = tiposCosa()[c.tipo] || {nombre: c.tipo};
    let extra = "";
    if (t.extra && t.extra.clase === "numero") extra = fila(esc(t.extra.nombre), `<input type="number" id="f-extra" min="1" max="${t.extra.valores}" value="${c.extra}">`);
    if (t.extra && t.extra.clase === "alarma") extra = fila("Aparece", `<select id="f-extra">${t.extra.valores.map((v, i) => `<option value="${i}"${c.extra === i ? " selected" : ""}>${esc(v)}</option>`).join("")}</select>`);
    if (t.extra && t.extra.clase === "hasta") extra = fila("Hasta x", `<input type="number" id="f-extra" step="4" value="${c.extra}">`);
    el.innerHTML = `<div class="titulo">${t.sprite ? `<img src="recursos/${esc(t.sprite)}" alt="">` : ""}<div><b>${esc(t.nombre)}</b><p>${esc(t.grupo || "")} · zona 1</p></div></div>
      ${fila("Posición", `x <input type="number" id="f-x" step="4" value="${c.x}"> y <input type="number" id="f-y" step="4" value="${c.y}">`)}
      <p>${t.flota ? "y es el centro (flota)" : "y son los pies"}</p>${extra}
      <div class="fila-b"><button id="f-borrar">Quitar de la sala</button></div>`;
    const cambia = () => { guardarPaso(); c.x = +$("f-x").value | 0; c.y = +$("f-y").value | 0; if ($("f-extra")) c.extra = +$("f-extra").value | 0; dibujarSala(); revisar(); };
    ["f-x", "f-y", "f-extra"].forEach(id => $(id) && $(id).addEventListener("change", cambia));
    $("f-borrar").onclick = () => { guardarPaso(); s.cosas.splice(sel.i, 1); E.sel = null; todo(); };
    return;
  }
  if (sel.k === "inicio") {
    el.innerHTML = `<div class="titulo"><b>Inicio de SERA</b></div>${fila("Posición", `x <input type="number" id="f-x" value="${s.inicio[0]}"> y <input type="number" id="f-y" value="${s.inicio[1]}">`)}
      <p>Donde aparece SERA si entras a esta sala con el menú de prueba (y = los pies).</p><div class="fila-b"><button id="f-borrar">Quitar</button></div>`;
    const cambia = () => { guardarPaso(); s.inicio = [+$("f-x").value | 0, +$("f-y").value | 0]; dibujarSala(); };
    $("f-x").onchange = cambia; $("f-y").onchange = cambia;
    $("f-borrar").onclick = () => { guardarPaso(); s.inicio = null; E.sel = null; todo(); };
    return;
  }
  if (sel.k === "puerta") {
    const con = E.mundo.conexiones[sel.i]; if (!con) { E.sel = null; return panelSel(); }
    const pu = puertasDe(E.n).find(p => p.i === sel.i); if (!pu) { E.sel = null; return panelSel(); }
    const nomLado = {izq: "izquierda", der: "derecha", arr: "de arriba", aba: "de abajo"}[pu.lado];
    const otra = sala(pu.destino);
    el.innerHTML = `<div class="titulo"><b>Puerta ${nomLado}</b></div>
      ${fila("Va a", `<b>${otra ? otra.n + " · " + esc(otra.nombre) : "?"}</b>`)}
      ${fila("Cerrojo", `<select id="f-cerr">${E.cat.cerrojos.map(c => `<option value="${c.id}"${c.id === con.cerrojo ? " selected" : ""}>${esc(c.nombre)}</option>`).join("")}</select>`)}
      <p>${esc(cerrojo(con.cerrojo).ayuda)}</p>
      ${con.cerrojo === "una_via" ? fila("Se abre", `<span>${pu.entra ? "desde esta sala" : "solo desde " + esc(otra ? otra.nombre : "?")}</span><button id="f-girar">Cambiar</button>`) : ""}
      ${fila("Hueco", `filas <input type="number" id="f-r0" value="${pu.hueco[0]}"> a <input type="number" id="f-r1" value="${pu.hueco[1]}">`)}
      ${fila("", `cols <input type="number" id="f-c0" value="${pu.hueco[2]}"> a <input type="number" id="f-c1" value="${pu.hueco[3]}">`)}
      <p>SERA mide 56 px de alto (7 tiles) y 16 de ancho: el hueco de lado necesita 8 filas o más.</p>
      <div class="fila-b"><button id="f-ir">Ir a ${esc(otra ? otra.nombre : "la otra sala")}</button><button id="f-borrar">Quitar puerta</button></div>`;
    $("f-cerr").onchange = () => { guardarPaso(); con.cerrojo = $("f-cerr").value; todo(); };
    if ($("f-girar")) $("f-girar").onclick = () => { girarConexion(sel.i); };
    const cambiaH = () => moverHueco(s, pu, ["f-r0", "f-r1", "f-c0", "f-c1"].map(id => +$(id).value | 0));
    ["f-r0", "f-r1", "f-c0", "f-c1"].forEach(id => $(id).addEventListener("change", () => { guardarPaso(); cambiaH(); todo(); }));
    $("f-ir").onclick = () => abrirSala(pu.destino);
    $("f-borrar").onclick = () => borrarPuerta(sel.i);
  }
}
function girarConexion(i) {
  guardarPaso();
  const con = E.mundo.conexiones[i], lado = ladoDe(con), [dx, dy] = LADOS[lado];
  E.mundo.conexiones[i] = {a: con.b, b: con.a, cerrojo: con.cerrojo, celda: [con.celda[0] + dx, con.celda[1] + dy], hueco_a: con.hueco_b, hueco_b: con.hueco_a};
  todo();
}

/* ------------------------------------------------------------------ panel de la sala */
function identDe(nombre, n) {
  let id = nombre.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase().replace(/[^A-Z0-9]+/g, "_").replace(/^_|_$/g, "") || "SALA" + n;
  if (/^[0-9]/.test(id)) id = "S" + id;
  let k = id, i = 2; while (E.mundo.salas.some(s => s.ident === k && s.n !== n)) k = id + "_" + i++;
  return k;
}
function panelSala() {
  const s = sala(E.n), temas = E.cat.temas.filter(t => (t.n !== 1 && t.n !== 6) || t.n === s.tema);
  $("props-sala").innerHTML = `
    ${fila("Nombre", `<input type="text" id="s-nombre" value="${esc(s.nombre)}">`)}
    ${fila("En el código", `<span class="sub">SALA_N1_${esc(s.ident)}</span>`)}
    ${fila("Tamaño", `<input type="number" id="s-w" min="1" max="8" value="${s.w}"> x <input type="number" id="s-h" min="1" max="8" value="${s.h}"> pantallas`)}
    ${fila("Aspecto", `<select id="s-tema">${temas.map(t => `<option value="${t.n}"${t.n === s.tema ? " selected" : ""}>como ${esc(t.nombre)}</option>`).join("")}</select>`)}
    ${fila("Oscura", `<input type="checkbox" id="s-osc"${s.oscura ? " checked" : ""}>`)}
    <div class="fila-b"><button id="s-borrar">Borrar sala</button></div>`;
  $("s-nombre").onchange = () => { guardarPaso(); s.nombre = $("s-nombre").value.trim() || s.nombre; if (s.n > 25 || s.nuevo) s.ident = identDe(s.nombre, s.n); todo(); };
  $("s-tema").onchange = () => { guardarPaso(); s.tema = +$("s-tema").value; todo(); };
  $("s-osc").onchange = () => { guardarPaso(); s.oscura = $("s-osc").checked; todo(); };
  const tam = () => { const w = Math.max(1, Math.min(8, +$("s-w").value | 0)), h = Math.max(1, Math.min(8, +$("s-h").value | 0)); if (w !== s.w || h !== s.h) { guardarPaso(); redimensionar(s, w, h); encuadrar(); todo(); } };
  $("s-w").onchange = tam; $("s-h").onchange = tam;
  $("s-borrar").onclick = () => borrarSala(s.n);
}
function casco(filas, w, h) {
  const o = [];
  for (let r = 0; r < h; r++) {
    if (r < 3) o.push("#".repeat(w)); else if (r >= h - 3) o.push("=".repeat(w)); else o.push("##" + ".".repeat(w - 4) + "##");
  }
  return o;
}
function redimensionar(s, w, h) {
  const W0 = W(s), H0 = H(s), W1 = w * PW, H1 = h * PH, nueva = casco(null, W1, H1);
  for (let r = 0; r < Math.min(H0, H1); r++) nueva[r] = s.filas[r].slice(0, Math.min(W0, W1)) + nueva[r].slice(Math.min(W0, W1));
  // si creció, quita el muro o el piso viejo que quedó por dentro
  if (W1 > W0) for (let r = 3; r < Math.min(H0, H1) - 3; r++) nueva[r] = nueva[r].slice(0, W0 - 2) + nueva[r].slice(W0 - 2, W0).replace(/#/g, ".") + nueva[r].slice(W0);
  if (H1 > H0) for (let r = H0 - 3; r < H0; r++) nueva[r] = nueva[r].slice(0, 2) + nueva[r].slice(2, W1 - 2).replace(/=/g, ".") + nueva[r].slice(W1 - 2);
  s.filas = nueva; s.w = w; s.h = h;
  s.cosas = s.cosas.filter(c => c.x < W1 * 8 && c.y <= H1 * 8);
  if (s.inicio && (s.inicio[0] >= W1 * 8 || s.inicio[1] > H1 * 8)) s.inicio = null;
  E.mundo.conexiones = E.mundo.conexiones.filter(c => {
    const hu = c.a === s.n ? c.hueco_a : c.b === s.n ? c.hueco_b : null;
    return !hu || (hu[1] < H1 && hu[3] < W1);
  });
}
function nuevaSala() {
  guardarPaso();
  const n = Math.max(...E.mundo.salas.map(s => s.n)) + 1;
  let x = 0, y = Math.max(...E.mundo.salas.map(s => s.y + s.h));
  const base = sala(E.n), tema = base && base.tema !== 1 && base.tema !== 6 ? base.tema : 3;
  const s = {n, nombre: "Sala nueva " + n, ident: "", x, y, w: 1, h: 1, tema, oscura: false, inicio: null, filas: casco(null, PW, PH), cosas: [], nuevo: true};
  s.ident = identDe(s.nombre, n);
  E.mundo.salas.push(s); E.sel = null; abrirSala(n);
}
function borrarSala(n) {
  if (E.mundo.salas.length <= 1) return;
  const s = sala(n);
  dialogo(`<p>¿Borrar la sala ${n} · ${esc(s.nombre)} con sus ${s.cosas.length} cosas y sus puertas? Las salas que siguen se renumeran. Se puede deshacer.</p>`, () => {
    guardarPaso();
    E.mundo.conexiones = E.mundo.conexiones.filter(c => c.a !== n && c.b !== n);
    E.mundo.afuera = (E.mundo.afuera || []).filter(a => a.sala !== n);
    E.mundo.salas = E.mundo.salas.filter(x => x.n !== n);
    const re = k => k > n ? k - 1 : k;
    E.mundo.salas.forEach(x => x.n = re(x.n));
    E.mundo.conexiones.forEach(c => { c.a = re(c.a); c.b = re(c.b); });
    (E.mundo.afuera || []).forEach(a => a.sala = re(a.sala));
    E.n = Math.min(n, E.mundo.salas.length); E.sel = null; encuadrar(); todo();
  }, "Borrar");
}

/* ------------------------------------------------------------------ mapa de la zona */
const mv = $("mapa"), mx = mv.getContext("2d");
let mdrag = null, M = {cw: 60, ch: 42, ox: 10, oy: 10};
function dibujarMapa() {
  if (!E.mundo) return;
  const {w, h, d} = tamLienzo(mv);
  mx.setTransform(d, 0, 0, d, 0, 0); mx.clearRect(0, 0, w, h);
  const xs = E.mundo.salas.map(s => s.x + s.w), ys = E.mundo.salas.map(s => s.y + s.h);
  const gw = Math.max(...xs, 1) + 1, gh = Math.max(...ys, 1) + 1;
  M.cw = Math.max(26, Math.min(96, (w - 20) / gw)); M.ch = Math.min(M.cw * 0.7, (h - 20) / gh); M.cw = Math.min(M.cw, M.ch / 0.7);
  M.ox = 10; M.oy = 10;
  mx.font = "11px DejaVu Sans, sans-serif";
  const choque = solapes();
  E.mundo.salas.forEach(s => {
    const x0 = M.ox + s.x * M.cw, y0 = M.oy + s.y * M.ch, sel = s.n === E.n;
    mx.fillStyle = sel ? "#3a5c78" : choque.has(s.n) ? "#5a2a2a" : "#2c313b"; mx.fillRect(x0 + 2, y0 + 2, s.w * M.cw - 4, s.h * M.ch - 4);
    mx.strokeStyle = sel ? "#ffb03b" : "#404652"; mx.lineWidth = sel ? 2 : 1; mx.strokeRect(x0 + 2, y0 + 2, s.w * M.cw - 4, s.h * M.ch - 4);
    mx.strokeStyle = "#343a46"; mx.lineWidth = 1; mx.beginPath();
    for (let k = 1; k < s.w; k++) { mx.moveTo(x0 + k * M.cw, y0 + 4); mx.lineTo(x0 + k * M.cw, y0 + s.h * M.ch - 4); }
    for (let k = 1; k < s.h; k++) { mx.moveTo(x0 + 4, y0 + k * M.ch); mx.lineTo(x0 + s.w * M.cw - 4, y0 + k * M.ch); }
    mx.stroke();
    mx.save(); mx.beginPath(); mx.rect(x0 + 3, y0 + 3, s.w * M.cw - 6, s.h * M.ch - 6); mx.clip();
    mx.fillStyle = sel ? "#ffb03b" : "#969eac"; mx.fillText(String(s.n), x0 + 6, y0 + 15);
    mx.fillStyle = "#e2e6ec";
    if (M.ch > 34) envolver(mx, s.nombre, x0 + 6, y0 + 28, s.w * M.cw - 12, 12, Math.floor((s.h * M.ch - 24) / 12));
    if (E.cat.arte[s.ident] && E.cat.arte[s.ident].filas.join("") !== s.filas.join("")) { mx.fillStyle = "#ffb03b"; mx.fillText("●", x0 + s.w * M.cw - 16, y0 + 15); }
    mx.restore();
  });
  E.mundo.conexiones.forEach(con => {
    const lado = ladoDe(con); const [cx0, cy0] = con.celda;
    let px, py;
    if (lado) { const [dx, dy] = LADOS[lado]; px = M.ox + (cx0 + .5 + dx * .5) * M.cw; py = M.oy + (cy0 + .5 + dy * .5) * M.ch; }
    else { px = M.ox + (cx0 + .5) * M.cw; py = M.oy + (cy0 + .5) * M.ch; }
    mx.fillStyle = lado ? cerrojo(con.cerrojo).color : "#ff3030"; mx.strokeStyle = "#000";
    mx.beginPath(); mx.arc(px, py, lado ? 5 : 7, 0, 7); mx.fill(); mx.stroke();
    if (!lado) { mx.fillStyle = "#fff"; mx.fillText("!", px - 2, py + 4); }
  });
  (E.mundo.afuera || []).forEach(a => {
    const [dx, dy] = LADOS[a.lado], px = M.ox + (a.celda[0] + .5 + dx * .5) * M.cw, py = M.oy + (a.celda[1] + .5 + dy * .5) * M.ch;
    mx.fillStyle = "#969eac"; mx.beginPath(); mx.moveTo(px + dx * 10, py + dy * 10); mx.lineTo(px - dy * 6, py + dx * 6); mx.lineTo(px + dy * 6, py - dx * 6); mx.fill();
  });
  if (mdrag && mdrag.mov) { const s = sala(mdrag.n); mx.strokeStyle = "#ffb03b"; mx.setLineDash([4, 3]); mx.strokeRect(M.ox + mdrag.nx * M.cw + 2, M.oy + mdrag.ny * M.ch + 2, s.w * M.cw - 4, s.h * M.ch - 4); mx.setLineDash([]); }
}
function envolver(c, txt, x, y, w, lh, max) {
  const pal = txt.split(" "); let l = "", k = 0;
  for (const p of pal) { if (c.measureText(l + " " + p).width > w && l) { c.fillText(l, x, y + k * lh); k++; l = p; if (k >= max) return; } else l = (l + " " + p).trim(); }
  if (k < max) c.fillText(l, x, y + k * lh);
}
function solapes() {
  const vistas = new Map(), o = new Set();
  E.mundo.salas.forEach(s => celdas(s).forEach(k => { if (vistas.has(k)) { o.add(s.n); o.add(vistas.get(k)); } else vistas.set(k, s.n); }));
  return o;
}
function enMapa(e) { const r = mv.getBoundingClientRect(); return {x: Math.floor((e.clientX - r.left - M.ox) / M.cw), y: Math.floor((e.clientY - r.top - M.oy) / M.ch), px: e.clientX, py: e.clientY}; }
mv.addEventListener("pointerdown", e => {
  const p = enMapa(e), s = salaEnCelda(p.x, p.y); if (!s) return;
  mv.setPointerCapture(e.pointerId);
  if (s.n !== E.n) abrirSala(s.n);
  mdrag = {n: s.n, dx: p.x - s.x, dy: p.y - s.y, nx: s.x, ny: s.y, mov: false, px: e.clientX, py: e.clientY};
});
mv.addEventListener("pointermove", e => {
  if (!mdrag) return; const p = enMapa(e);
  if (Math.abs(e.clientX - mdrag.px) + Math.abs(e.clientY - mdrag.py) > 6) mdrag.mov = true;
  mdrag.nx = Math.max(0, p.x - mdrag.dx); mdrag.ny = Math.max(0, p.y - mdrag.dy); dibujarMapa();
});
mv.addEventListener("pointerup", () => {
  if (!mdrag) return; const s = sala(mdrag.n);
  if (mdrag.mov && (mdrag.nx !== s.x || mdrag.ny !== s.y)) {
    guardarPaso(); const dx = mdrag.nx - s.x, dy = mdrag.ny - s.y; s.x = mdrag.nx; s.y = mdrag.ny;
    E.mundo.conexiones.forEach(c => { if (c.a === s.n) c.celda = [c.celda[0] + dx, c.celda[1] + dy]; });
    (E.mundo.afuera || []).forEach(a => { if (a.sala === s.n) a.celda = [a.celda[0] + dx, a.celda[1] + dy]; });
  }
  mdrag = null; todo();
});
function leyenda() {
  $("leyenda").innerHTML = "<b class='sub'>Cerrojos</b>" + E.cat.cerrojos.map(c => `<div title="${esc(c.ayuda)}"><i style="background:${c.color}"></i>${esc(c.nombre)}</div>`).join("") +
    `<div><i style="background:#ff3030"></i>puerta rota</div><div><span style="color:#ffb03b">●</span> arte sin trazar</div>`;
}

/* ------------------------------------------------------------------ límites y revisión */
function limites() {
  const s = sala(E.n), tipos = tiposCosa(), art = E.cat.arte[s.ident];
  const cambiada = !art || art.filas.join("") !== s.filas.join("") || s.tema !== s.n;
  const pres = E.cat.presupuesto;
  let max = 0;
  for (let y = 0; y < H(s) * 8; y += 4) {
    let k = 3;                                   // SERA ocupa unos 3 sprites de 32 px en una línea
    s.cosas.forEach(c => { const t = tipos[c.tipo]; if (!t || !t.sprite) return; const b = cajaCosa(c, t); if (y >= b.y && y < b.y + b.h) k += Math.ceil(b.w / 32); });
    max = Math.max(max, k);
  }
  const en = s.cosas.filter(c => (tipos[c.tipo] || {}).grupo === "enemigo").length;
  const barra = (t, v, m, txt) => `<div class="barra-l"><div class="t"><span>${t}</span><span class="sub">${txt || v + " / " + m}</span></div><div class="b"><i style="width:${Math.min(100, 100 * v / m)}%;background:${v > m ? "#ff6a6a" : v > m * .85 ? "#e6c85a" : "#78c878"}"></i></div></div>`;
  $("limites").innerHTML =
    (cambiada ? `<div class="barra-l"><div class="t"><span>Tiles del plano A</span><span class="av">se sabe al trazar</span></div><p class="sub">Máximo ${pres.plano_a} (${pres.plano_a_con_fondo} si hay fondo detrás).</p></div>`
              : barra("Tiles del plano A", art.tiles, pres.plano_a)) +
    barra("Sprites en una línea", max, pres.sprites_linea) + barra("Enemigos en la sala", en, pres.enemigos);
}
function revisar() {
  const avisos = [], tipos = tiposCosa();
  const ch = solapes(); if (ch.size) avisos.push(["mal", `Salas encimadas en el mapa: ${[...ch].join(", ")}`]);
  E.mundo.conexiones.forEach(c => {
    const a = sala(c.a), b = sala(c.b);
    if (!a || !b) { avisos.push(["mal", "Una puerta apunta a una sala que ya no existe"]); return; }
    if (!celdas(a).has(c.celda.join(",")) || !ladoDe(c)) avisos.push(["mal", `La puerta entre ${a.nombre} y ${b.nombre} quedó sin sala al lado: muévelas para que se toquen o quita la puerta`]);
    [[a, c.hueco_a], [b, c.hueco_b]].forEach(([s, hu]) => {
      const lado = s === a ? ladoDe(c) : ladoDe(c) && OPUESTO[ladoDe(c)];
      if ((lado === "izq" || lado === "der") && hu[1] - hu[0] + 1 < 8) avisos.push(["av", `${s.nombre}: el hueco de la puerta mide ${hu[1] - hu[0] + 1} filas y SERA necesita 8 de pie`]);
    });
  });
  const frag = {}, celda = {};
  E.mundo.salas.forEach(s => {
    s.cosas.forEach(c => {
      const t = tipos[c.tipo];
      if (c.tipo === "fragmento") (frag[c.extra] = frag[c.extra] || []).push(s.nombre);
      if (c.tipo === "celda") (celda[c.extra] = celda[c.extra] || []).push(s.nombre);
      if (c.x < 0 || c.x >= W(s) * 8 || c.y < 0 || c.y > H(s) * 8) avisos.push(["mal", `${s.nombre}: ${t ? t.nombre : c.tipo} quedó fuera de la sala`]);
      else if (t && t.sprite && c.tipo !== "cable_pelado") {
        const b = cajaCosa(c, t), r = Math.floor((b.y + b.h / 2) / 8), col = Math.floor(c.x / 8);
        if (solido(tile(s, r, col))) avisos.push(["av", `${s.nombre}: ${t.nombre} está metido en un bloque sólido`]);
      }
    });
    if (s.inicio && solido(tile(s, Math.floor((s.inicio[1] - 8) / 8), Math.floor(s.inicio[0] / 8)))) avisos.push(["av", `${s.nombre}: el inicio de SERA está dentro de un bloque`]);
  });
  Object.entries(frag).forEach(([k, l]) => { if (l.length > 1) avisos.push(["mal", `El fragmento ${k} está repetido (${l.join(", ")})`]); });
  Object.entries(celda).forEach(([k, l]) => { if (l.length > 1) avisos.push(["mal", `La celda ${k} está repetida (${l.join(", ")})`]); });
  if (!E.mundo.salas.some(s => s.ident === "BODEGA")) avisos.push(["mal", "Falta la Bodega de recarga: ahí empieza el juego"]);
  const sinArte = E.mundo.salas.filter(s => !E.cat.arte[s.ident] || E.cat.arte[s.ident].filas.join("") !== s.filas.join("") || s.tema !== s.n);
  const nf = Object.keys(frag).length;
  avisos.push([nf === 12 ? "ok" : "av", `${nf} de 12 fragmentos puestos en la zona`]);
  if (sinArte.length) avisos.push(["av", `Arte sin trazar en ${sinArte.length} sala${sinArte.length > 1 ? "s" : ""}: ${sinArte.map(s => s.n).join(", ")} (se traza al compilar)`]);
  if (!avisos.some(a => a[0] === "mal")) avisos.unshift(["ok", "Todas las puertas tienen sala al otro lado"]);
  E.avisos = avisos;
  $("revision").innerHTML = avisos.map(([c, t]) => `<li class="${c}">${c === "ok" ? "✓" : c === "mal" ? "✕" : "!"} ${esc(t)}</li>`).join("");
}

/* ------------------------------------------------------------------ todo junto */
function cabecera() {
  const s = sala(E.n);
  $("titulo-sala").textContent = `Sala ${s.n} · ${s.nombre}`;
  $("info-sala").textContent = `${s.w} x ${s.h} pantallas · ${W(s)} x ${H(s)} tiles · ${s.cosas.length} cosas · ${puertasDe(s.n).length} puertas`;
  $("titulo-mapa").textContent = `Mapa de la zona ${E.mundo.zona} · ${E.mundo.salas.length} salas, ${E.mundo.salas.reduce((a, s) => a + s.w * s.h, 0)} pantallas`;
  $("capas").innerHTML = [["arte", "Arte"], ["col", "Colisión"], ["rej", "Rejilla"], ["cosas", "Cosas"]].map(([k, t]) => `<button data-capa="${k}" class="${E.capas[k] ? "on" : ""}">${E.capas[k] ? "✓ " : ""}${t}</button>`).join("");
}
$("capas").addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; E.capas[b.dataset.capa] = !E.capas[b.dataset.capa]; cabecera(); dibujarSala(); });
function todo() { cabecera(); panelIzq(); panelSel(); panelSala(); limites(); revisar(); dibujarSala(); dibujarMapa(); ayuda(); $("b-deshacer").disabled = !E.undo.length; $("b-rehacer").disabled = !E.redo.length; }
function abrirSala(n) { E.vistas[E.n] = {...E.vista}; E.n = n; E.sel = null; if (E.vistas[n]) E.vista = {...E.vistas[n]}; else encuadrar(); todo(); }

/* ------------------------------------------------------------------ guardar, trazar, compilar, probar */
function dialogo(html, ok, txtOk) {
  $("dlg-txt").innerHTML = html; $("dialogo").hidden = false;
  const b = $("dlg-ok"); b.textContent = txtOk || "Entendido";
  const fila = b.parentNode; [...fila.querySelectorAll(".cancelar")].forEach(x => x.remove());
  if (ok) { const c = document.createElement("button"); c.className = "cancelar"; c.textContent = "Cancelar"; c.onclick = () => $("dialogo").hidden = true; fila.prepend(c); }
  b.onclick = () => { $("dialogo").hidden = true; if (ok) ok(); };
  b.focus();
}
const texto = () => JSON.stringify(E.mundo, null, 1);
async function guardar() {
  E.mundo.salas.forEach(s => delete s.nuevo);
  if (E.modo === "local") {
    const r = await fetch("api/mundo", {method: "PUT", headers: {"Content-Type": "application/json"}, body: texto()});
    if (!r.ok) throw new Error(await r.text());
  } else if (E.modo === "claude") {
    await E.db.doc("mundos/zona1").set({json: JSON.stringify(E.mundo), guardado: Date.now(), salas: E.mundo.salas.length});
  } else {
    localStorage.setItem("manikin-editor-guardado", JSON.stringify({t: Date.now(), m: E.mundo}));
  }
  E.sucio = false; estado("Guardado " + new Date().toLocaleTimeString().slice(0, 5), "ok");
}
async function guardarConAviso() { try { await guardar(); return true; } catch (e) { estado("No se pudo guardar", "mal"); dialogo(`<p>No se pudo guardar: ${esc(e.message || e)}</p><p>Copia el mundo para no perderlo:</p><div class="fila-b"><button id="dlg-copiar">Copiar el JSON</button></div>`); const b = $("dlg-copiar"); if (b) b.onclick = () => navigator.clipboard.writeText(texto()).catch(() => {}); return false; } }
$("b-guardar").onclick = guardarConAviso;

/* bajar las salas a un archivo y volver a cargarlas */
function nombreArchivo() {
  const d = new Date(), p = n => String(n).padStart(2, "0");
  return `manikin-salas-zona${E.mundo.zona || 1}-${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}.json`;
}
$("b-bajar").onclick = async () => {
  const nombre = nombreArchivo(), blob = new Blob([texto()], {type: "application/json"});
  try {
    const dl = E.claude && E.claude.use ? await E.claude.use("downloads") : null;
    if (dl) await dl.save({filename: nombre, data: blob});
    else { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = nombre; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
    estado("Bajé " + nombre, "ok");
  } catch (e) {
    dialogo(`<p>Tu navegador no dejó bajar el archivo. Copia las salas y pégalas en un archivo de texto (.json):</p><div class="fila-b"><button id="dlg-copiar">Copiar las salas</button></div>`);
    const b = $("dlg-copiar"); if (b) b.onclick = () => navigator.clipboard.writeText(texto()).then(() => estado("Salas copiadas", "ok")).catch(() => {});
  }
};
function revisarArchivo(m) {
  if (!m || !Array.isArray(m.salas) || !m.salas.length || !Array.isArray(m.conexiones)) throw new Error("no es un archivo de salas del editor");
  m.salas.forEach(s => {
    if (!Array.isArray(s.filas) || !s.filas.length || !Array.isArray(s.cosas) || typeof s.n !== "number") throw new Error(`la sala ${s.n || "?"} está incompleta`);
    const w = s.filas[0].length; if (s.filas.some(f => typeof f !== "string" || f.length !== w)) throw new Error(`la sala ${s.n} tiene filas de distinto largo`);
  });
  return m;
}
$("b-cargar").onclick = () => { $("archivo").value = ""; $("archivo").click(); };
$("archivo").addEventListener("change", async () => {
  const f = $("archivo").files[0]; if (!f) return;
  let m;
  try { m = revisarArchivo(JSON.parse(await f.text())); }
  catch (e) { dialogo(`<p>No pude abrir ${esc(f.name)}: ${esc(e.message)}.</p>`); return; }
  dialogo(`<p>¿Cambiar las ${E.mundo.salas.length} salas que tienes abiertas por las ${m.salas.length} de <b>${esc(f.name)}</b>?</p><p>Se puede deshacer, y no queda guardado en la página hasta que pulses Guardar.</p>`, () => {
    guardarPaso(); E.mundo = m; E.n = m.salas[0].n; E.sel = null; encuadrar(); todo();
    estado("Cargué " + f.name + " · falta Guardar", "av");
  }, "Cambiar");
});
$("b-deshacer").onclick = deshacer; $("b-rehacer").onclick = rehacer; $("b-nueva").onclick = nuevaSala;

const MSJ_CLAUDE = `<p><b>Guardado en la página.</b> Para trazar el arte y compilar, escríbeme en el chat de Manikin algo como <b>"compila lo del editor"</b>. Paso tus salas al repo, trazo el arte de las que cambiaste (unos 50 s por sala), armo la ROM y la dejo aquí: después la bajas con <b>Probar en el emulador</b>.</p>`;
async function trabajo(ruta, titulo) {
  if (!(await guardarConAviso())) return;
  if (E.modo === "claude") { dialogo(MSJ_CLAUDE); return; }
  if (E.modo !== "local") { dialogo(`<p>Este editor está abierto como archivo suelto: guarda solo en este navegador. Para compilar, ábrelo con <b>python3 tools/editor/servidor.py</b> desde el repo, o copia el JSON y pásamelo.</p><div class="fila-b"><button id="dlg-copiar">Copiar el JSON</button></div>`); const b = $("dlg-copiar"); if (b) b.onclick = () => navigator.clipboard.writeText(texto()).catch(() => {}); return; }
  const r = await fetch(ruta, {method: "POST"}); if (!r.ok) { dialogo(`<p>No arrancó: ${esc(await r.text())}</p>`); return; }
  dialogo(`<p><b>${titulo}</b></p><pre id="dlg-log">arrancando…</pre>`, null, "Cerrar");
  const t = setInterval(async () => {
    try {
      const j = await (await fetch("api/estado")).json(); const pre = $("dlg-log"); if (pre) { pre.textContent = j.log || ""; pre.scrollTop = 1e9; }
      if (!j.corriendo) { clearInterval(t); estado(j.ok ? titulo + ": listo" : titulo + ": falló", j.ok ? "ok" : "mal"); if (j.ok) cargarCatalogo().then(todo); }
    } catch (e) { clearInterval(t); }
  }, 1500);
}
$("b-trazar").onclick = () => trabajo("api/trazar", "Trazando el arte de las salas que cambiaron");
$("b-compilar").onclick = () => trabajo("api/compilar", "Compilando la ROM");
$("b-probar").onclick = async () => {
  if (E.modo === "local") { const a = document.createElement("a"); a.href = "api/rom"; a.download = "manikin.bin"; a.click(); dialogo("<p>Bajé la última ROM compilada (manikin.bin). Ábrela con tu emulador. Si cambiaste algo después, compila primero.</p>"); return; }
  try {
    const r = await fetch("rom.bin"); if (!r.ok) throw new Error("sin ROM");
    const blob = await r.blob(), dl = E.claude && await E.claude.use("downloads");
    if (!dl) throw new Error("sin descargas");
    await dl.save({filename: "manikin.bin", data: blob});
  } catch (e) { dialogo(E.modo === "claude" ? "<p>Todavía no hay una ROM con tus cambios en esta página, o tu navegador no dejó bajarla.</p>" + MSJ_CLAUDE : "<p>Aquí no hay ROM: abre el editor con python3 tools/editor/servidor.py para compilar y probar.</p>"); }
};

/* ------------------------------------------------------------------ teclado */
addEventListener("keydown", e => {
  if (e.target && e.target.matches && e.target.matches("input,select,textarea")) return;
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? rehacer() : deshacer(); return; }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") { e.preventDefault(); rehacer(); return; }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); guardarConAviso(); return; }
  if (e.key === " ") { espacio = true; e.preventDefault(); return; }
  if (e.key === "Escape") { E.cosa = null; E.sel = null; todo(); return; }
  if ((e.key === "Delete" || e.key === "Backspace") && E.sel) {
    const s = sala(E.n);
    if (E.sel.k === "cosa") { guardarPaso(); s.cosas.splice(E.sel.i, 1); E.sel = null; todo(); }
    else if (E.sel.k === "puerta") borrarPuerta(E.sel.i);
    else if (E.sel.k === "inicio") { guardarPaso(); s.inicio = null; E.sel = null; todo(); }
    return;
  }
  const h = HERR.find(x => x[2] === e.key.toLowerCase()); if (h) { E.herr = h[0]; E.cosa = null; panelIzq(); ayuda(); }
  if (e.key === "0") { encuadrar(); dibujarSala(); }
});
addEventListener("keyup", e => { if (e.key === " ") espacio = false; });
addEventListener("resize", () => { dibujarSala(); dibujarMapa(); });
addEventListener("beforeunload", e => { if (E.sucio && E.modo !== "suelto") { e.preventDefault(); e.returnValue = ""; } });

/* ------------------------------------------------------------------ arranque */
async function cargarCatalogo() { E.cat = await (await fetch("recursos/catalogo.json", {cache: "no-store"})).json(); E.imgs = {}; }
async function arrancar() {
  estado("Cargando…");
  await cargarCatalogo();
  $("zona").innerHTML = E.cat.zonas.map(z => `<option value="${z.n}"${z.activa ? "" : " disabled"}>Zona ${z.n} · ${esc(z.nombre)}${z.activa ? "" : " (sin salas aún)"}</option>`).join("");
  // ¿servidor local?
  try { const r = await fetch("api/mundo", {cache: "no-store"}); if (r.ok && (r.headers.get("content-type") || "").includes("json")) { E.mundo = await r.json(); E.modo = "local"; } } catch (e) {}
  if (!E.mundo) E.mundo = await (await fetch("recursos/zona1.json", {cache: "no-store"})).json();
  E.base = JSON.stringify(E.mundo);
  E.n = E.mundo.salas[0].n;
  leyenda(); encuadrar(); todo();
  estado(E.modo === "local" ? "Abierto desde el repo" : "Listo");
  if (E.modo === "local") return;
  // en claude.ai: lo guardado en la página manda sobre lo del repo
  E.claude = window.claude || null;
  const db = window.claude && window.claude.use ? await window.claude.use("db").catch(() => null) : null;
  if (db) {
    E.db = db; E.modo = "claude";
    try {
      const snap = await db.doc("mundos/zona1").get();
      if (snap.exists) {
        const d = snap.data(), m = JSON.parse(d.json);
        if (JSON.stringify(m) !== E.base && !E.undo.length) {
          E.mundo = m; if (!sala(E.n)) E.n = E.mundo.salas[0].n; encuadrar(); todo();
          estado("Abrí lo que guardaste el " + new Date(d.guardado).toLocaleString().slice(0, 16));
        } else estado("Al día con el repo");
      } else estado("Listo · se guarda en esta página");
    } catch (e) { estado("No pude leer lo guardado en la página", "av"); }
  } else {
    try { const g = JSON.parse(localStorage.getItem("manikin-editor-guardado") || "null"); if (g) { E.mundo = g.m; E.n = E.mundo.salas[0].n; encuadrar(); todo(); estado("Abrí lo guardado en este navegador"); } } catch (e) {}
  }
}
arrancar().catch(e => { estado("No cargó: " + e.message, "mal"); console.error(e); });
}
