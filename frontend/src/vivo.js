// Pestaña «0 · En vivo»: el gemelo conectado al activo (simulado) por MQTT.
// Suscripción por Server-Sent Events a /api/vivo/stream; histórico por /api/vivo/historico/{tag};
// lazo de retorno: el OPERADOR aplica la recomendación (token en sessionStorage, nunca en el código).
// No hay cifras de proceso escritas aquí: todo llega del gemelo.
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const f = (v, d = 2) => (v == null || Number.isNaN(+v)) ? '—' : Number(v).toLocaleString('es-ES', { maximumFractionDigits: d, minimumFractionDigits: d });
const QCLS = { GOOD: 'ok', UNCERTAIN: 'warn', BAD: 'bad' };
const SL = ['TBG-A', 'TBG-B', 'TBG-C'];
let ctx, es, chSerie, chHist, last = null, sigueEn3D = false;

function token(rol) {
  const k = `aquatwin_token_${rol}`;
  let t = sessionStorage.getItem(k);
  if (!t) { t = prompt(`Token del rol ${rol} (config/secretos/credenciales.env, API_TOKEN_${rol}):`); if (t) sessionStorage.setItem(k, t.trim()); }
  return t;
}
async function postAuth(path, body, rol = 'OPERADOR') {
  const t = token(rol); if (!t) throw new Error('Operación cancelada: sin token');
  const r = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${t}` }, body: JSON.stringify(body || {}) });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 || r.status === 403) sessionStorage.removeItem(`aquatwin_token_${rol}`);
  if (!r.ok) throw new Error(j.detail || r.status);
  return j;
}

const _ultimo = {};
function pinta(sel, html) {  // actualiza un bloque solo si su HTML ha cambiado; devuelve true si lo redibuja
  if (_ultimo[sel] === html) return false;
  _ultimo[sel] = html; $(sel).innerHTML = html; return true;
}

function frame3D(d) {
  const v = k => d.tags[k] && d.tags[k].q !== 'BAD' ? d.tags[k].v : null;
  const fl = { 'T-COL': v('FT-TOT') };
  const slides = {}, pumps = {};
  for (const s of SL) {
    const b = s.slice(-1), q = v(`FT-${b}`), abierta = v(`ZS-VA-${b}`) === 1;
    for (const l of [`VS-${b}`, `T-${b}1`, `VE-${b}`, `T-${b}2`, `VA-${b}`]) fl[l] = q;
    const m = d.estimaciones?.margen_ventana_Ls?.[s];
    const st = q == null ? 'sindatos' : (!abierta || q < 0.5) ? 'fuera' : (m && m.margen < 0 ? 'degradado' : 'normal');
    slides[s] = { Q: q, estado: st };
  }
  for (const p of ['P1', 'P2']) {
    const run = v(`YS-${p}`) === 1, trip = v(`XA-${p}`) === 1;
    const deg = d.diagnostico?.estado === 'degradacion_bomba_P1' && p === 'P1';
    pumps[p] = { Q: null, estado: trip ? 'averiado' : run ? (deg ? 'degradado' : 'normal') : 'fuera' };
  }
  return { flows: fl, slides, pumps, t: null };
}

function pintar(d) {
  last = d;
  const on = d.activo.estado === 'online', con = d.conector.conectado;
  $('#vivo-status').innerHTML = `
    <span class="st ${con ? 'ok' : 'bad'}">Conector MQTT ${con ? 'conectado' : 'DESCONECTADO'}</span>
    <span class="st ${on ? 'ok' : 'bad'}">Activo ${esc(d.activo.estado)}${d.activo.motivo ? ' · ' + esc(d.activo.motivo) : ''}</span>
    <span class="st ${d.modelo.estado === 'calibrado' ? 'ok' : 'warn'}">Modelo ${d.modelo.estado === 'calibrado' ? 'CALIBRADO' : 'NOMINAL (sin calibrar)'}</span>
    <span class="note">${d.conector.mensajes_recibidos} mensajes · ${d.conector.mensajes_perdidos_por_secuencia} perdidos por secuencia · ${esc(d.t)} UTC</span>`;
  const cat = ctx.cat;
  $('#vivo-tags').innerHTML = `<div class="scroll"><table class="tbl"><tr><th>Tag</th><th>Descripción</th><th>V</th><th>Unidad</th><th>Q</th><th>Motivo</th><th>Edad [s]</th><th>Esperado (modelo)</th><th>Residuo [σ]</th></tr>${cat.tags.map(t => {
    const a = d.tags[t.id] || {}, r = d.residuos?.[t.id];
    return `<tr><td><b>${t.id}</b></td><td>${esc(t.descripcion)}</td><td>${typeof a.v === 'number' ? f(a.v, t.tipo === 'digital' ? 0 : 2) : '—'}</td><td>${esc(t.unidad)}</td>
    <td><span class="st ${QCLS[a.q] || 'sindatos'}">${a.q || 'SIN DATO'}</span></td><td>${esc(a.motivo || '')}</td><td>${f(a.edad_s, 1)}</td>
    <td>${d.esperado?.[t.id] != null ? f(d.esperado[t.id]) : ''}</td><td>${r?.ewma != null ? f(r.ewma) : ''}</td></tr>`; }).join('')}</table></div>`;
  const dg = d.diagnostico || {};
  const est = d.estimaciones || {};
  let h = `<p><span class="st ${dg.estado === 'normal' ? 'ok' : ['sin_datos_fiables', 'disparo_bomba', 'fuga_ramal_A'].includes(dg.estado) ? 'bad' : 'warn'}">${esc(dg.estado)}</span> ${esc(dg.texto || '')}</p>`;
  if (dg.estadistico != null) h += `<p class="note">Estadístico EWMA máx. ${f(dg.estadistico)} σ · umbral ${f(dg.umbral)} σ${dg.similitudes ? ' · similitud con firmas: ' + Object.entries(dg.similitudes).map(([k, v]) => `${k} ${f(v)}`).join(', ') : ''}</p>`;
  if (est.fuga) h += `<p><b>Fuga estimada por el modelo:</b> ${f(est.fuga.caudal_fuga_estimado_Ls, 1)} L/s (área equivalente ${est.fuga.area_equivalente_cm2} cm²). <span class="note">${esc(est.fuga.metodo)}</span></p>`;
  if (est.P1) h += `<p><b>Altura relativa estimada de P1:</b> ${f(est.P1.altura_relativa_P1)} <span class="note">${esc(est.P1.nota)}</span></p>`;
  if (est.punto_P1) h += `<p class="note">Punto de trabajo de P1 según el modelo${est.punto_P1.con_fuga_estimada ? ' con la fuga estimada' : ''}: ${f(est.punto_P1.Q_Ls, 1)} L/s · ${f(est.punto_P1.H_m)} m (dato que ningún sensor mide directamente).</p>`;
  if (est.margen_ventana_Ls) h += `<table class="tbl"><tr><th>Tobogán</th><th>Q medido</th><th>Ventana</th><th>Margen</th></tr>${Object.entries(est.margen_ventana_Ls).map(([s, m]) => `<tr><td>${s}</td><td>${f(m.Q_Ls)} L/s</td><td>${m.min}–${m.max}</td><td><span class="st ${!m.fiable ? 'sindatos' : m.margen >= 0 ? 'ok' : 'bad'}">${f(m.margen)} L/s</span></td></tr>`).join('')}</table>`;
  pinta('#vivo-diag', h);
  pinta('#vivo-alertas', d.alertas.length ? d.alertas.map(a => `<div class="alerta ${a.activa ? '' : 'resuelta'}"><span class="st ${a.severidad === 'CRÍTICA' ? 'bad' : a.severidad === 'ALTA' ? 'warn' : 'fuera'}">${esc(a.severidad)}</span> <b>${esc(a.destinatario)}</b> · ${esc(a.texto)} <span class="note">${esc(a.t)}</span></div>`).join('') : '<p class="note">Sin alertas.</p>');
  const r = d.recomendacion;
  let rh = '<p class="note">Sin recomendación vigente: el gemelo solo propone cuando hay un disparo de bomba o una fuga diagnosticada.</p>';
  if (r) {
    rh = `<p><span class="st ${['aplicada', 'vigente'].includes(r.estado) ? 'ok' : r.estado === 'propuesta' ? 'warn' : 'bad'}">${esc(r.estado)}</span> Para: <b>${esc(r.destinatario)}</b> · evento ${esc(r.evento)} · ${r.n_opciones} opciones evaluadas con EPANET en ${f(r.segundos_calculo, 1)} s</p>
      <p class="reco">${esc(r.resumen)}</p>`;
    if (r.opcion) rh += `<p class="note">Caudales previstos: ${Object.entries(r.opcion.caudales_Ls).map(([k, v]) => `${k} ${f(v, 1)} L/s`).join(' · ')} · ${f(r.opcion.P_elec_kW, 1)} kW</p>`;
    if (r.estado === 'propuesta' && r.comando) rh += `<div class="row"><button class="primary" id="vivo-aplicar">Aplicar en el activo (rol OPERADOR)</button></div>`;
    if (r.respuesta_activo) rh += `<p class="note">Respuesta del activo: ${esc(r.respuesta_activo)}</p>`;
    if (r.estado === 'vigente' || r.nota) rh += `<p class="note">${esc(r.nota || 'La configuración actual ya es la recomendada: no hay nada que aplicar.')}</p>`;
    if (r.motivo_suspension) rh += `<p class="st bad">Suspendida: ${esc(r.motivo_suspension)}</p>`;
    rh += `<p class="note">${esc(r.aviso || '')}</p>`;
  }
  const trip = ['P1', 'P2'].filter(p => d.tags[`XA-${p}`]?.v === 1);
  if (trip.length) rh += `<div class="row"><label><input type="checkbox" id="vivo-campo"> Un técnico ha revisado ${trip[0]} en campo</label><button id="vivo-rearmar">Rearmar ${trip[0]}</button></div>`;
  rh += d.comandos.length ? `<h4>Últimos comandos</h4>${d.comandos.slice().reverse().map(c => `<div class="note">${esc(c.comando.t)} · ${esc(c.comando.accion)} · ${esc(c.comando.usuario)} → <b>${esc(c.estado)}</b> ${esc(c.respuesta?.motivo || '')}</div>`).join('')}` : '';
  // Solo se redibuja si el contenido cambia: si no, un botón o la casilla de confirmación se sustituirían cada segundo
  // mientras el operador intenta pulsarlos (fallo detectado al grabar la demo).
  if (pinta('#vivo-reco', rh)) {
    const ap = $('#vivo-aplicar'); if (ap) ap.onclick = async () => { ap.disabled = true; try { await postAuth(`/api/vivo/recomendacion/${r.id}/aplicar`); } catch (e) { alert(e.message); ap.disabled = false; } };
    const rb = $('#vivo-rearmar'); if (rb) rb.onclick = async () => { try { await postAuth('/api/vivo/comandos', { accion: 'rearmar', bomba: trip[0], confirmado_en_campo: $('#vivo-campo').checked }); } catch (e) { alert(e.message); } };
  }
  // serie
  const s = d.serie || [];
  const lab = s.map(x => x.t.slice(11, 19));
  const ds = [];
  for (const [k, c] of [['FT-A', '#e4572e'], ['FT-B', '#2e86ab'], ['FT-C', '#3bb273']]) {
    ds.push({ label: `${k} medido`, data: s.map(x => x[k]), borderColor: c, pointRadius: 0, borderWidth: 1.5 });
    ds.push({ label: `${k} modelo`, data: s.map(x => x[`esp_${k}`]), borderColor: c, borderDash: [5, 4], pointRadius: 0, borderWidth: 1 });
  }
  ds.push({ label: 'estadístico EWMA [σ]', data: s.map(x => x.stat), borderColor: '#555', pointRadius: 0, borderWidth: 1, yAxisID: 'y2' });
  if (!chSerie) chSerie = new Chart($('#vivo-chserie'), { type: 'line', data: { labels: lab, datasets: ds }, options: { animation: false, scales: { y: { title: { display: true, text: 'Caudal [L/s]' } }, y2: { position: 'right', title: { display: true, text: 'σ' }, grid: { display: false } } }, plugins: { legend: { labels: { boxWidth: 10, font: { size: 10 } } } } } });
  else { chSerie.data.labels = lab; chSerie.data.datasets.forEach((x, i) => x.data = ds[i].data); chSerie.update('none'); }
  if (sigueEn3D && ctx.scene) ctx.scene.update(frame3D(d));
}

async function historico() {
  const tag = $('#vivo-histtag').value, min = +$('#vivo-histmin').value || 10;
  const desde = new Date(Date.now() - min * 60000).toISOString();
  const r = await fetch(`/api/vivo/historico/${encodeURIComponent(tag)}?desde=${encodeURIComponent(desde)}&limite=20000`).then(x => x.json());
  const L = r.lecturas || [];
  const data = { labels: L.map(l => l.t.slice(11, 19)), datasets: [{ label: `${tag} [${r.unidad}]`, data: L.map(l => l.v), borderColor: '#0b6e99', pointRadius: L.map(l => l.q === 'GOOD' ? 0 : 3), pointBackgroundColor: L.map(l => l.q === 'BAD' ? '#b71c1c' : '#b26a00'), borderWidth: 1.2 }] };
  if (chHist) chHist.destroy();
  chHist = new Chart($('#vivo-chhist'), { type: 'line', data, options: { animation: false, plugins: { legend: { labels: { font: { size: 10 } } } } } });
  const n = L.length, malas = L.filter(l => l.q !== 'GOOD').length, retr = L.filter(l => l.retrasado).length;
  $('#vivo-histnote').textContent = `${n} lecturas del histórico (SQLite, data/lake/historico.sqlite) · ${malas} con calidad distinta de GOOD (puntos marcados) · ${retr} reenviadas tras un corte.`;
}

export async function initVivo(c) {
  ctx = c;
  ctx.cat = await fetch('/api/vivo/catalogo').then(r => r.json());
  $('#vivo-histtag').innerHTML = ctx.cat.tags.filter(t => t.clase === 'medidas').map(t => `<option>${t.id}</option>`).join('');
  $('#vivo-histbtn').onclick = () => historico().catch(e => alert(e.message));
  $('#vivo-3d').onchange = e => { sigueEn3D = e.target.checked; ctx.onLive3D?.(sigueEn3D); if (sigueEn3D && last) ctx.scene.update(frame3D(last)); };
  const conectar = () => {
    es = new EventSource('/api/vivo/stream');
    es.onmessage = ev => { try { pintar(JSON.parse(ev.data)); } catch (e) { console.error(e); } };
    es.onerror = () => {
      $('#vivo-status').innerHTML = '<span class="st bad">Sin conexión con el gemelo en vivo</span> <span class="note">¿Está arrancado con scripts/arrancar_todo.sh? Reintentando…</span>';
    };
  };
  const h = await fetch('/api/health').then(r => r.json());
  if (!h.gemelo_vivo) {
    $('#vivo-status').innerHTML = '<span class="st warn">Gemelo en vivo no arrancado</span> <span class="note">La API está en modo análisis (solo escenarios). Para el flujo en vivo: <code>./scripts/arrancar_todo.sh</code>.</span>';
    return false;
  }
  conectar();
  return true;
}
