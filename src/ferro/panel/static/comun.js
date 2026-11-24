const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function navegacion(actual) {
  const items = [['/', 'Reglas'], ['/ejecutar', 'Ejecutar'], ['/historial', 'Historial'], ['/ajustes', 'Ajustes']];
  $('nav').innerHTML = items.map(([href, t]) => `<a href="${href}"${href === actual ? ' aria-current="page"' : ''}>${t}${href === '/historial' ? '<span id="n-pend"></span>' : ''}</a>`).join('');
  fetch('/api/pendientes').then((r) => (r.ok ? r.json() : null)).then((d) => {
    if (d && d.total && $('n-pend')) { $('n-pend').className = 'contador'; $('n-pend').textContent = d.total; $('n-pend').setAttribute('aria-label', `${d.total} para revisar`); }
  }).catch(() => {});
}

const textoError = (d) => (typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x.msg || JSON.stringify(x)).join('; ') : d && d.message ? d.message : JSON.stringify(d));

async function api(ruta, opciones) {
  const res = await fetch(ruta, opciones);
  const cuerpo = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(cuerpo.detail ? textoError(cuerpo.detail) : `Error ${res.status}`);
  return cuerpo;
}

const esqueleto = (texto, filas = ['t', 'm', 'c']) => `<div class="esq" role="status" aria-label="${esc(texto)}">${filas.map((f) => `<i class="${f}"></i>`).join('')}</div>`;
const cargando = (texto) => esqueleto(texto);

async function conCarga(boton, texto, tarea) {
  const original = boton.innerHTML;
  boton.disabled = true;
  boton.setAttribute('aria-busy', 'true');
  boton.innerHTML = `<span class="spinner" aria-hidden="true"></span>${esc(texto)}`;
  try { return await tarea(); }
  finally { boton.innerHTML = original; boton.removeAttribute('aria-busy'); boton.disabled = false; }
}

const post = (ruta, datos) => api(ruta, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(datos) });
const nombreCategoria = (c) => (c ? c.charAt(0).toUpperCase() + c.slice(1) : '');
const duracion = (s) => (s == null ? '' : s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);

const aRegex = (patron) => patron.startsWith('~')
  ? new RegExp(patron.slice(1), 'giu')
  : new RegExp(`(?<![\\p{L}\\p{N}])(?:${patron})(?![\\p{L}\\p{N}])`, 'giu');

async function reglasCompiladas() {
  try {
    const { palabras } = await api('/api/palabras');
    return (await post('/api/compilar', { palabras })).reglas;
  } catch (e) { return []; }
}

function golpes(texto, reglas) {
  const lista = [];
  for (const r of reglas) {
    let re;
    try { re = aRegex(r.patron); } catch (e) { continue; }
    for (const m of texto.matchAll(re)) if (m[0]) lista.push({ ini: m.index, fin: m.index + m[0].length, txt: m[0] });
  }
  return lista.sort((a, b) => a.ini - b.ini || b.fin - a.fin);
}

function resaltar(texto, reglas) {
  let html = '', pos = 0;
  const palabras = [];
  for (const g of golpes(texto, reglas)) {
    if (g.ini < pos) continue;
    html += esc(texto.slice(pos, g.ini)) + `<mark>${esc(texto.slice(g.ini, g.fin))}</mark>`;
    pos = g.fin; palabras.push(g.txt.toLowerCase());
  }
  return { html: html + esc(texto.slice(pos)), palabras: [...new Set(palabras)] };
}
