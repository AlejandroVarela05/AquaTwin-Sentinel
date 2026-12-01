// Dashboard de AquaTwin Sentinel. Todos los valores vienen de la API (resultados de EPANET guardados o
// calculados en vivo). No hay cifras de simulación escritas a mano en este fichero.
import { ParkScene } from './scene3d.js';
import { initVivo } from './vivo.js';

const $ = s => document.querySelector(s);
const api = async (p, opt) => { const r = await fetch(p, opt); if (!r.ok) throw new Error(`${p}: ${r.status} ${await r.text()}`); return r.json(); };
const post = (p, b) => api(p, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) });
const fmt = (v, d = 1) => (v == null || Number.isNaN(v)) ? '—' : Number(v).toLocaleString('es-ES', { maximumFractionDigits: d, minimumFractionDigits: d });
const clock = h => `${String(Math.floor(h)).padStart(2, '0')}:${String(Math.round((h % 1) * 60) % 60).padStart(2, '0')}`;
const esc = s => String(s ?? '').replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const SL = ['TBG-A', 'TBG-B', 'TBG-C'], BR = { 'TBG-A': 'A', 'TBG-B': 'B', 'TBG-C': 'C' };
const COL = { 'TBG-A': '#e4572e', 'TBG-B': '#2e86ab', 'TBG-C': '#3bb273', P1: '#4b3f72', P2: '#f18f01' };
let NET, SCN, TS, DETAIL, scene, charts = {}, timer = null, live = null;

function err(el, e) { el.innerHTML = `<p class="st bad">Error</p> <span>${esc(e.message)}</span>`; }

// ------------------------------------------------------------------ estados por elemento
function slideState(s, q, open = true) {
  const sl = NET.slides[s];
  if (q == null) return 'sindatos';
  if (!open || q < 0.5) return 'fuera';
  return (q >= sl.Q_min && q <= sl.Q_max) ? 'normal' : 'degradado';
}
function frameFromTS(i) {
  const g = c => TS[c] ? TS[c][i] : null;
  const fl = { 'T-COL': g('Q_TOT'), 'T-ASP': g('Q_P1') + g('Q_P2'), 'PF-01': g('Q_P1') + g('Q_P2'), 'CV-P1': g('Q_P1'), 'CV-P2': g('Q_P2'),
               'BP-01': Math.max(0, g('Q_P1') + g('Q_P2') - g('Q_TOT')), 'LK-A': g('Q_fuga') };
  for (const s of SL) { const b = BR[s], q = g(`Q_${s}`); for (const l of [`VS-${b}`, `T-${b}1`, `VE-${b}`, `T-${b}2`, `VA-${b}`]) fl[l] = q; }
  fl['T-A1a'] = g('Q_TBG-A') + (g('Q_fuga') || 0); fl['VS-A'] = fl['T-A1a']; fl['T-A1b'] = g('Q_TBG-A');
  const cfg = DETAIL?.ficha?.configuracion || {}, t = g('t_h');
  const pumps = {};
  for (const p of ['P1', 'P2']) {
    const q = g(`Q_${p}`), fail = cfg.pump_fail_at?.[p];
    const failed = fail && t >= (+fail.split(':')[0] + fail.split(':')[1] / 60);
    pumps[p] = { Q: q, estado: q > 1 ? ((cfg.pump_head_factor?.[p] ?? 1) < 1 ? 'degradado' : 'normal') : (failed ? 'averiado' : 'fuera') };
  }
  const slides = {}; for (const s of SL) slides[s] = { Q: g(`Q_${s}`), estado: slideState(s, g(`Q_${s}`)) };
  return { flows: fl, slides, pumps, t };
}
function frameFromLive(r) {
  const slides = {}; for (const s of SL) { const a = r.toboganes[s]; slides[s] = { Q: a.Q_Ls, estado: slideState(s, a.Q_Ls, a.abierto) }; }
  const pumps = {}; for (const p of ['P1', 'P2']) { const b = r.bombas[p]; pumps[p] = { Q: b?.Q_Ls, estado: b?.en_marcha ? 'normal' : 'fuera' }; }
  return { flows: r.caudales_Ls, slides, pumps, t: r.instante_h };
}
function renderStates(fr) {
  const row = (id, st, v) => `<tr><td>${id}</td><td><span class="st ${st}">${{ normal: 'normal', degradado: 'degradado / fuera de ventana', averiado: 'averiado', fuera: 'fuera de servicio', sindatos: 'sin datos' }[st]}</span></td><td>${v}</td></tr>`;
  $('#states').innerHTML = `<table class="tbl"><tr><th>Elemento</th><th>Estado</th><th>Valor</th></tr>
    ${['P1', 'P2'].map(p => row(p, fr.pumps[p].estado, fr.pumps[p].Q ? fmt(fr.pumps[p].Q) + ' L/s' : '—')).join('')}
    ${SL.map(s => row(s, fr.slides[s].estado, `${fmt(fr.slides[s].Q)} L/s (ventana ${NET.slides[s].Q_min}–${NET.slides[s].Q_max})`)).join('')}
    </table><p class="note">Estado = criterios del caso, no autorización. Fuente: ${live ? 'cálculo EPANET en vivo (Laboratorio)' : `results/${SCN}/timeseries.csv`}.</p>`;
}
function showFrame(i) {
  if (!TS) return;
  const fr = frameFromTS(i); scene.update(fr); renderStates(fr); $('#clock').textContent = clock(fr.t);
}

// ------------------------------------------------------------------ escenario
async function loadScenario(sid) {
  SCN = sid; live = null;
  try {
    DETAIL = await api(`/api/scenarios/${sid}`);
  } catch (e) { err($('#kpis'), e); return; }
  const k = DETAIL.kpis;
  const card = (l, v, u, b = 'C') => `<div class="kpi"><span class="badge ${b}">${{ A: 'REAL', B: 'DERIVADO', C: 'SIMULADO', P: 'PENDIENTE' }[b]}</span><div class="l">${l}</div><div class="v">${v}<span class="u">${u}</span></div></div>`;
  $('#kpis').innerHTML = [
    card('Disponibilidad de servicio (horas·tobogán en ventana / programadas)', fmt(k.disponibilidad_servicio != null ? 100 * k.disponibilidad_servicio : null), ' %'),
    card('Energía eléctrica de la jornada', fmt(k.energia_kWh, 0), ' kWh'),
    card('Coste de energía (0,1631 €/kWh, Eurostat)', fmt(k.coste_energia_EUR, 0), ' €', 'B'),
    card('Caudal total medio (horario de apertura)', fmt(k.Q_total_medio_Ls), ' L/s'),
    card('Horas·tobogán operando fuera de ventana', fmt(k.horas_tobogan_fuera_ventana, 2), ' h'),
    card('Potencia media en marcha', fmt(k.P_elec_media_marcha_kW), ' kW'),
  ].join('');
  $('#expl').textContent = DETAIL.explicacion || 'Sin explicación.';
  $('#exports').innerHTML = `<a href="/api/export/${sid}.json">Exportar JSON</a><a href="/api/export/${sid}.csv">Exportar CSV</a><a href="/reports/MEMORIA_FINAL.pdf">Memoria PDF</a> <span class="note">Ejecutado ${esc(DETAIL.ficha.fecha_ejecucion || '')} · ${esc(DETAIL.ficha.motor || '')} · semilla ${DETAIL.ficha.semilla ?? '—'} · parámetros ${esc(DETAIL.ficha.hash_parametros || '')}</span>`;
  try { TS = await api(`/api/scenarios/${sid}/timeseries`); } catch { TS = null; }
  const rng = $('#time');
  if (TS) {
    rng.max = TS.t_h.length - 1; const i13 = TS.t_h.findIndex(t => t >= 13); rng.value = i13 > 0 ? i13 + 14 : 0; showFrame(+rng.value);
    $('#tsfile').textContent = `results/${sid}/timeseries.csv`;
  } else {
    rng.max = 0; $('#clock').textContent = 'n/d';
    const empty = { flows: {}, slides: Object.fromEntries(SL.map(s => [s, { Q: null, estado: 'sindatos' }])), pumps: { P1: { estado: 'sindatos' }, P2: { estado: 'sindatos' } } };
    scene.update(empty); renderStates(empty);
  }
  drawCharts();
}

function lineChart(id, datasets, ylab, xs, extra = {}) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), { type: 'line', data: { labels: xs, datasets },
    options: { animation: false, responsive: true, interaction: { mode: 'index', intersect: false }, elements: { point: { radius: 0 } },
      scales: { x: { title: { display: true, text: extra.xlab || 'Hora' }, ticks: { maxTicksLimit: 13 } }, y: { title: { display: true, text: ylab } } },
      plugins: { legend: { labels: { boxWidth: 12 } } }, ...extra.opts } });
}
function drawCharts() {
  if (!TS) { for (const c of ['#chFlows', '#chPress']) if (charts[c]) charts[c].destroy(); return; }
  const xs = TS.hora;
  const ds = SL.map(s => ({ label: `${s} [L/s] (simulado)`, data: TS[`Q_${s}`], borderColor: COL[s], borderWidth: 2 }))
    .concat(SL.map(s => ({ label: `Q mín ${s} (${NET.slides[s].Q_min} L/s)`, data: xs.map(() => NET.slides[s].Q_min), borderColor: COL[s], borderDash: [5, 4], borderWidth: 1 })));
  lineChart('#chFlows', ds, 'Caudal [L/s]', xs);
  lineChart('#chPress', [
    { label: 'Presión colector PT-HDR [m]', data: TS.P_HDR_m, borderColor: '#0b6e99', yAxisID: 'y' },
    { label: 'Potencia P1 [kW]', data: TS.Pel_P1_kW, borderColor: COL.P1, yAxisID: 'y1' },
    { label: 'Potencia P2 [kW]', data: TS.Pel_P2_kW, borderColor: COL.P2, yAxisID: 'y1' }], 'Presión [m c.a.]', xs,
    { opts: { scales: { y: { title: { display: true, text: 'Presión [m]' } }, y1: { position: 'right', title: { display: true, text: 'Potencia [kW]' }, grid: { drawOnChartArea: false } } } } });
  const i = +$('#time').value;
  const pts = ['P1', 'P2'].filter(p => TS[`Q_${p}`][i] > 1).map(p => ({ label: `Punto ${p} (EPANET ${clock(TS.t_h[i])})`, data: [{ x: TS[`Q_${p}`][i], y: TS[`H_${p}_m`][i] }], backgroundColor: COL[p], pointRadius: 8, showLine: false }));
  if (charts['#chQH']) charts['#chQH'].destroy();
  charts['#chQH'] = new Chart($('#chQH'), { type: 'scatter', data: { datasets: [
    ...['P1', 'P2'].map(p => ({ label: `${p} · ${NET.pumps[p].model} (catálogo)`, data: NET.pumps[p].curve_q.map((q, j) => ({ x: q, y: NET.pumps[p].curve_h[j] })), showLine: true, borderColor: COL[p], pointRadius: 3 })), ...pts] },
    options: { animation: false, scales: { x: { title: { display: true, text: 'Q [L/s]' } }, y: { title: { display: true, text: 'H [m]' } } } } });
}

// ------------------------------------------------------------------ vista 2D accesible
function draw2D(flows = {}) {
  const n = NET.nodes, W = 560, Hh = 420, xs = Object.values(n).map(v => v.xy[0]), ys = Object.values(n).map(v => v.xy[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs) - 6, Math.max(...xs) + 6, Math.min(...ys) - 6, Math.max(...ys) + 6];
  const X = x => (x - x0) / (x1 - x0) * W, Y = y => Hh - (y - y0) / (y1 - y0) * Hh;
  let s = `<svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="Esquema 2D de la red hidráulica" style="width:100%;background:#fbfdff;border:1px solid #dde">`;
  for (const l of Object.values(NET.links)) {
    const a = n[l.a], b = n[l.b]; const q = flows[l.id];
    s += `<line x1="${X(a.xy[0])}" y1="${Y(a.xy[1])}" x2="${X(b.xy[0])}" y2="${Y(b.xy[1])}" stroke="${q > 0.5 ? '#0b6e99' : '#b0bec5'}" stroke-width="${Math.max(1.5, (l.D || 100) / 60)}"><title>${l.id}: ${esc(l.desc)} · ${q != null ? fmt(q) + ' L/s' : 'sin dato'}</title></line>`;
  }
  for (const v of Object.values(n)) {
    const shape = v.kind === 'RESERVOIR' ? `<rect x="${X(v.xy[0]) - 8}" y="${Y(v.xy[1]) - 6}" width="16" height="12" fill="#29b6f6"/>` : `<circle cx="${X(v.xy[0])}" cy="${Y(v.xy[1])}" r="3" fill="${v.id.startsWith('N-') ? '#e4572e' : '#455a64'}"/>`;
    s += `${shape}<text x="${X(v.xy[0]) + 4}" y="${Y(v.xy[1]) - 4}">${v.id}${v.id.startsWith('N-') ? ` (${v.z} m)` : ''}</text>`;
  }
  for (const p of Object.values(NET.pumps)) s += `<text x="${X(n[p.b].xy[0]) - 6}" y="${Y(n[p.b].xy[1]) + 14}" font-weight="700">${p.id}</text>`;
  $('#svg2d').innerHTML = s + '</svg><p class="note">Planta esquemática (x, y del modelo, m). Etiquetas de cota en las toberas. Pasa el ratón por una tubería para ver su caudal.</p>';
}

// ------------------------------------------------------------------ selección en 3D
async function select(u) {
  const box = $('#info');
  if (u.type === 'contexto') { box.innerHTML = `<b>${esc(u.id)}</b><br><span class="badge P">ENTORNO CONTEXTUAL NO SIMULADO</span><p>Elemento visual para situar la zona modelada. No tiene cálculo hidráulico.</p>`; return; }
  const fr = live ? frameFromLive(live) : (TS ? frameFromTS(+$('#time').value) : null);
  let h = `<b>${esc(u.id)}</b> · ${esc(u.type)}<br>`;
  if (u.type === 'tobogán') {
    const s = NET.slides[u.id];
    h += `<table>${[['Tipo', s.nombre], ['Referencia', s.referencia_tipo], ['Altura de salida', s.altura_salida + ' m'], ['Q mínimo / diseño / máximo', `${s.Q_min} / ${s.Q_diseno} / ${s.Q_max} L/s`], ['Cota de tobera', s.z_nozzle + ' m'], ['Ramal', `DN${s.D_mm} · zanja ${fmt(s.trench_m)} m · montante ${fmt(s.riser_m)} m`], ['Caudal actual', fr ? fmt(fr.slides[u.id].Q) + ' L/s' : '—']].map(r => `<tr><th>${r[0]}</th><td>${esc(r[1])}</td></tr>`).join('')}</table><p class="note">Fuentes por parámetro en «7 · Fuentes» (data_id D-TB${BR[u.id]}-xx).</p>`;
  } else if (u.type === 'bomba') {
    const p = NET.pumps[u.id];
    h += `<table><tr><th>Modelo</th><td>${p.model} (Lowara e-NSC, 4 polos)</td></tr><tr><th>Q<sub>BEP</sub></th><td>${p.Q_bep} L/s</td></tr><tr><th>η máx.</th><td>${fmt(100 * p.eta_max)} %</td></tr><tr><th>Caudal actual</th><td>${fr ? fmt(fr.pumps[u.id].Q) + ' L/s · ' + fr.pumps[u.id].estado : '—'}</td></tr></table><span class="badge A">CURVA: REAL DOCUMENTADO</span> <span class="note">Catálogo e-NSC 50 Hz, pág. 43 (tabla) y 104/109 (curvas).</span>`;
  } else if (u.type === 'tubería' || u.type === 'válvula') {
    const l = NET.links[u.id];
    h += `${esc(l?.desc || u.desc || '')}<br>${l?.L ? `L = ${fmt(l.L)} m · D = ${l.D} mm · ε = ${l.eps} mm · K = ${l.K}` : ''}<br>Caudal: ${fr ? fmt(fr.flows[u.id]) + ' L/s' : '—'}`;
  } else if (u.type === 'sensor') {
    h += `Sensor virtual sobre <b>${esc(u.elemento)}</b>. Lecturas SINTÉTICAS (EPANET + ruido). <span class="badge C">SIMULADO</span>`;
  } else h += 'Zona modelada.';
  box.innerHTML = h;
}

// ------------------------------------------------------------------ pestañas auxiliares
const table = (rows, cols, fmtc = {}) => `<div class="scroll"><table class="tbl"><tr>${cols.map(c => `<th>${c[1]}</th>`).join('')}</tr>${rows.map(r => `<tr>${cols.map(c => `<td>${fmtc[c[0]] ? fmtc[c[0]](r[c[0]], r) : esc(r[c[0]])}</td>`).join('')}</tr>`).join('')}</table></div>`;
const stCls = s => ({ APLICABLE_VERIFICADO: 'ok', APLICABLE_NO_VERIFICADO: 'warn', CONDICIONADO: 'warn', REQUIERE_INSPECCION_REAL: 'bad', NORMA_NO_ACCESIBLE: 'bad', FUERA_DEL_ALCANCE: 'fuera', NO_APLICABLE_MOTIVADO: 'fuera' }[s] || 'sindatos');

async function loadAux() {
  api('/api/legal').then(r => $('#legaltable').innerHTML = table(r, [['norma', 'Norma'], ['articulo_apartado', 'Art./apdo.'], ['texto_o_parafrasis_fiel', 'Texto o paráfrasis fiel'], ['aplicabilidad_y_motivo', 'Aplicabilidad'], ['umbral_y_unidades', 'Umbral'], ['prueba', 'Prueba'], ['estado', 'Estado'], ['fuente_verificada', 'Fuente']],
    { estado: v => `<span class="st ${stCls(v)}">${v}</span>` })).catch(e => err($('#legaltable'), e));
  api('/api/params').then(r => $('#paramtable').innerHTML = table(r, [['ruta', 'Parámetro'], ['valor', 'Valor'], ['unidad', 'Unidad'], ['clase', 'Clase'], ['fuente_id', 'Fuente'], ['nota', 'Nota']],
    { clase: v => `<span class="badge ${v}">${{ A: 'REAL DOCUMENTADO', B: 'DERIVADO', C: 'HIPÓTESIS' }[v]}</span>`, valor: v => esc(JSON.stringify(v)) })).catch(e => err($('#paramtable'), e));
  api('/api/sources').then(r => $('#srctable').innerHTML = r.length ? table(r, [['fuente_id', 'ID'], ['titulo', 'Título'], ['autor_institucion', 'Autor/institución'], ['fecha_consulta', 'Consulta'], ['url', 'URL']], { url: v => `<a href="${esc(v)}" target="_blank" rel="noopener">enlace</a>` }) : '<p>FUENTES.csv no generado.</p>').catch(e => err($('#srctable'), e));
  api('/api/ai').then(r => {
    const rows = [];
    for (const cfg of ['completa', 'minima']) for (const [m, v] of Object.entries(r[cfg])) {
      const t = v.prueba; rows.push({ cfg, m, F1: t.F1, P: t.precision, R: t.recall, FA: t.falsas_alarmas_por_100h, ND: t.tasa_no_detectados, D: t.retardo_mediano_min, DG: t.diagnostico_acierto });
    }
    const mv = x => x ? `${fmt(x.media, 3)} ± ${fmt(x.desv, 3)}` : '—';
    $('#aitable').innerHTML = table(rows, [['cfg', 'Sensores'], ['m', 'Modelo'], ['F1', 'F1'], ['P', 'Precisión'], ['R', 'Recall'], ['FA', 'Falsas alarmas /100 h'], ['ND', 'Fallos no detectados'], ['D', 'Retardo mediano [min]'], ['DG', 'Acierto diagnóstico']],
      { F1: mv, P: mv, R: mv, FA: mv, ND: mv, D: mv, DG: mv });
  }).catch(e => err($('#aitable'), e));
  $('#s01img').src = '/results/S01/S01_alarmas.png'; $('#s01img2').src = '/results/S01/S01_caudales_dias.png';
  $('#sensortable').innerHTML = table([
    { id: 'FT-TOT', el: 'T-COL', t: 'Caudalímetro electromagnético', a: '0,5 % lectura + 0,1 L/s', f: '1 min' }, { id: 'FT-A/B/C', el: 'Montantes T-x2', t: 'Caudalímetro electromagnético', a: '0,5 % + 0,1 L/s', f: '1 min' },
    { id: 'PT-ASP / PT-HDR', el: 'J-ASP / J-HDR', t: 'Transmisor de presión', a: '0,05 / 0,08 m', f: '1 min' }, { id: 'PT-A/B/C', el: 'J-x1 (aguas abajo de VE-x)', t: 'Transmisor de presión', a: '0,08 m', f: '1 min' },
    { id: 'JT-P1/P2', el: 'Cuadro de bombas', t: 'Analizador de red', a: '1 % lectura', f: '1 min' }, { id: 'AQ-CL/PH/TUR', el: 'Circuito de filtración', t: 'Calidad del agua (solo alarmas)', a: 'sintético AR(1)', f: '1 min' }],
    [['id', 'Sensor'], ['el', 'Ubicación (ID del modelo)'], ['t', 'Tipo'], ['a', 'Precisión supuesta (hipótesis C)'], ['f', 'Periodo']]);
  api('/api/analysis/economia').then(e => {
    const rows = Object.entries(e.alternativas).map(([k, v]) => ({ k, capex: v.capex_EUR ? `${fmt(v.capex_EUR[0], 0)}–${fmt(v.capex_EUR[1], 0)} €` : '—', res: v.resultado || v.nota || (v.ahorro_EUR != null ? `Ahorro ${fmt(v.ahorro_kWh, 0)} kWh/temporada (${fmt(v.ahorro_EUR, 0)} €); VAN 10 años ${v.VAN_EUR.map(x => fmt(x, 0)).join(' a ')} €` : (v.disponibilidad_dia_fallo != null ? `Disponibilidad el día del fallo de P1: ${fmt(100 * v.disponibilidad_dia_fallo)} %` : '')) }));
    $('#ecotable').innerHTML = table(rows, [['k', 'Alternativa'], ['capex', 'CAPEX (hipótesis C)'], ['res', 'Resultado medido']]) + `<p class="note">${esc(e.aviso)}</p>`;
  }).catch(e => err($('#ecotable'), e));
  api('/api/analysis/sensibilidad').then(s => $('#sentable').innerHTML = table(s.tabla, [['parametro', 'Parámetro'], ['valor', 'Valor'], ['Q_base_TBG-A', 'Q A'], ['Q_base_TBG-B', 'Q B'], ['Q_base_TBG-C', 'Q C'], ['mejor_opcion_P2', 'Mejor opción con P2'], ['n_admisibles_P2', 'Nº admisibles']])).catch(e => err($('#sentable'), e));
  api('/api/analysis/verificacion').then(v => $('#verif').innerHTML = table([
    { k: 'Máx. diferencia de pérdida por tramo (manual vs EPANET)', v: fmt(v.max_dif_perdida_tramo_m, 4) + ' m' },
    { k: 'Máx. error de continuidad en nudos', v: v.max_error_continuidad_Ls + ' L/s' },
    { k: 'P1: H EPANET / H curva manual', v: `${v.bomba_P1.H_epanet_m} / ${v.bomba_P1.H_curva_manual_m} m` },
    { k: 'Residuo ecuación de energía (ramal B)', v: v.ecuacion_energia_ramal_B.residuo_m + ' m' },
    { k: 'Energía S00: AquaTwin / EPANET', v: `${v.energia_dia_S00.aquatwin_kWh} / ${v.energia_dia_S00.epanet_kWh_aprox} kWh` }], [['k', 'Comprobación'], ['v', 'Resultado']])).catch(e => err($('#verif'), e));
}

// ------------------------------------------------------------------ laboratorio
function labRequest() {
  const f = new FormData($('#labform'));
  return { modo: f.get('modo'), p1: f.has('p1'), p2: f.has('p2'), p2_modelo: f.get('p2_modelo'), toboganes: Object.fromEntries(SL.map(s => [s, f.has(s)])),
    factor_altura_p1: +f.get('factor_altura_p1'), velocidad_p1: +f.get('velocidad_p1'), fuga_cm2: +f.get('fuga_cm2'), aislar_ramal_A: f.has('aislar_ramal_A'),
    prefiltro_factor: +f.get('prefiltro_factor'), fallo_p1_hora: f.get('fallo_p1_hora') || null, arranque_p2_hora: f.get('arranque_p2_hora') || null };
}
async function runLab(ev) {
  ev?.preventDefault(); const out = $('#labout'); out.textContent = 'Calculando con EPANET…';
  try {
    const r = await post('/api/simulate', labRequest()); live = r;
    const fr = frameFromLive(r); scene.update(fr); renderStates(fr); draw2D(r.caudales_Ls);
    out.innerHTML = `<p><span class="badge C">SIMULADO</span> Instante ${clock(r.instante_h)} · ${esc(r.meta.motor)} · ${esc(r.aviso)}</p>` + table(SL.map(s => ({ s, ...r.toboganes[s] })), [['s', 'Tobogán'], ['Q_Ls', 'Q [L/s]'], ['Q_min', 'Q mín'], ['Q_max', 'Q máx'], ['cumple_criterios_del_caso', 'Cumple criterios del caso']], { cumple_criterios_del_caso: (v, r2) => r2.abierto ? `<span class="st ${v ? 'ok' : 'bad'}">${v ? 'sí' : 'no'}</span>` : '<span class="st fuera">cerrado</span>' })
      + table(Object.entries(r.bombas).map(([k, v]) => ({ k, ...v })), [['k', 'Bomba'], ['Q_Ls', 'Q [L/s]'], ['H_m', 'H [m]'], ['eta', 'η bomba'], ['P_elec_kW', 'P eléctrica [kW]']])
      + (r.kpis ? `<p>Jornada: disponibilidad ${fmt(100 * r.kpis.disponibilidad_servicio)} %, energía ${fmt(r.kpis.energia_kWh, 0)} kWh, fuera de ventana ${fmt(r.kpis.horas_tobogan_fuera_ventana, 2)} h·tobogán${r.kpis.fuga_volumen_m3 ? `, fuga ${fmt(r.kpis.fuga_volumen_m3, 0)} m³` : ''}.</p>` : '')
      + (r.avisos.length ? `<p class="note">Avisos EPANET: ${esc(r.avisos.join(' | '))}</p>` : '<p class="note">EPANET sin avisos.</p>');
    if (r.serie) lineChart('#chLab', SL.map(s => ({ label: `${s} [L/s]`, data: r.serie[`Q_${s}`], borderColor: COL[s] })), 'Caudal [L/s]', r.serie.t_h.map(clock));
    else if (charts['#chLab']) charts['#chLab'].destroy();
  } catch (e) { err(out, e); }
}

async function runDecide(ev) {
  ev.preventDefault(); const f = new FormData($('#decform')); const out = $('#decout'); out.textContent = 'Evaluando opciones con EPANET…';
  try {
    const r = await post('/api/decide', { bombas_disponibles: ['P1', 'P2'].filter(p => f.has(p)), ramales_aislados: f.has('aislarA') ? ['A'] : [], fuga_cm2: +f.get('fuga'), factor_altura_p1: +f.get('hf'), sensores_ok: f.has('sensores'), variador_p1: f.has('vfd') });
    const o = r.opcion;
    out.innerHTML = `<p><b>${esc(r.decision)}</b></p>` + (o ? `<p>Bombas ${o.bombas.join('+')}, toboganes ${o.toboganes_abiertos.join(', ')}${o.reequilibrado ? ' (reequilibrando válvulas)' : ''}, ${fmt(o.P_elec_kW)} kW, velocidad ${o.velocidad_rel}.</p>` : `<p>${esc(r.motivo || '')}</p>`) + `<p class="note">${esc(r.aviso || '')} Opciones evaluadas: ${r.n_opciones_evaluadas ?? 0}.</p>`;
    $('#dectable').innerHTML = table(r.opciones || [], [['bombas', 'Bombas'], ['toboganes_abiertos', 'Abiertos'], ['reequilibrado', 'Reequilibrado'], ['velocidad_rel', 'Velocidad'], ['caudales_Ls', 'Caudales [L/s]'], ['P_elec_kW', 'P [kW]'], ['admisible', 'Admisible'], ['motivos_rechazo', 'Motivos de rechazo']],
      { bombas: v => v.join('+'), toboganes_abiertos: v => v.join(', '), caudales_Ls: v => SL.map(s => `${s.slice(-1)}: ${fmt(v[s])}`).join(' · '), admisible: v => `<span class="st ${v ? 'ok' : 'bad'}">${v ? 'sí' : 'no'}</span>`, motivos_rechazo: v => esc(v.join('; ')), reequilibrado: v => v ? 'sí' : 'no' });
  } catch (e) { err(out, e); }
}

// ------------------------------------------------------------------ AquaBot
async function ask(q) {
  const log = $('#chatlog');
  log.insertAdjacentHTML('beforeend', `<div class="msg u">${esc(q)} <span class="note">(${SCN})</span></div>`);
  try {
    const r = await post('/api/aquabot', { pregunta: q, escenario: SCN });
    $('#botmode').textContent = `· modo: ${r.modo}`;
    log.insertAdjacentHTML('beforeend', `<div class="msg b">${esc(r.respuesta_llm || r.respuesta)}<div class="ref">[${r.estado}] ${esc(r.referencias.join(' · '))}</div></div>`);
  } catch (e) { log.insertAdjacentHTML('beforeend', `<div class="msg b">Error: ${esc(e.message)}</div>`); }
  log.scrollTop = log.scrollHeight;
}

// ------------------------------------------------------------------ arranque
async function main() {
  document.querySelectorAll('nav.tabs button').forEach(b => b.onclick = () => {
    document.querySelectorAll('nav.tabs button').forEach(x => x.classList.toggle('on', x === b));
    document.querySelectorAll('.tab').forEach(t => t.classList.toggle('on', t.id === 'tab-' + b.dataset.tab));
    if (b.dataset.tab === 'general') setTimeout(() => scene.resize(), 30);
    if (b.dataset.tab === 'vivo') document.body.dataset.tab = 'vivo';
    if (b.dataset.tab === 'hidraulica') drawCharts();
  });
  try {
    const [h, net, scs] = await Promise.all([api('/api/health'), api('/api/network'), api('/api/scenarios')]);
    $('#engine').textContent = `motor: ${h.motor}`; NET = net;
    for (const s of Object.values(NET.slides)) s.Qd = s.Q_diseno;
    $('#scenario').innerHTML = scs.map(s => `<option value="${s.id}" ${s.ejecutado ? '' : 'disabled'}>${s.id} · ${esc((s.pregunta || '').slice(0, 70))}</option>`).join('');
  } catch (e) { document.body.insertAdjacentHTML('afterbegin', `<p class="st bad">No se pudo conectar con la API: ${esc(e.message)}</p>`); return; }
  scene = new ParkScene($('#scene'), NET, select);
  window.__aquatwin = { scene, get live() { return live; } };
  document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => scene.setView(b.dataset.view));
  $('#xray').onchange = e => scene.setXray(e.target.checked); $('#lowfx').onchange = e => scene.setLow(e.target.checked);
  $('#ctxlabels').onchange = e => scene.setCtxLabels(e.target.checked);
  $('#time').oninput = e => { live = null; showFrame(+e.target.value); };
  $('#play').onclick = () => {
    if (timer) { clearInterval(timer); timer = null; $('#play').textContent = '▶'; return; }
    $('#play').textContent = '❚❚'; live = null;
    timer = setInterval(() => { const r = $('#time'); r.value = (+r.value + 1) % (+r.max + 1); showFrame(+r.value); }, 120);
  };
  $('#reset').onclick = () => { const i = TS ? TS.t_h.findIndex(t => t >= 10) : 0; $('#time').value = i; live = null; showFrame(i); };
  $('#scenario').onchange = e => loadScenario(e.target.value);
  $('#labform').onsubmit = runLab; $('#labreset').onclick = () => { $('#labform').reset(); runLab(); };
  $('#decform').onsubmit = runDecide;
  $('#chatform').onsubmit = e => { e.preventDefault(); const q = $('#chatin').value.trim(); if (q) { ask(q); $('#chatin').value = ''; } };
  api('/api/aquabot/preguntas').then(qs => $('#quick').innerHTML = qs.map(q => `<button type="button">${esc(q)}</button>`).join('')).then(() =>
    document.querySelectorAll('#quick button').forEach(b => b.onclick = () => ask(b.textContent)));
  await loadScenario('S00'); draw2D(); loadAux();
  initVivo({ scene, onLive3D: on => { live = on ? 'mqtt' : null; if (!on && TS) showFrame(+$('#time').value); } }).catch(e => err($('#vivo-status'), e));
  const qs = new URLSearchParams(location.search);
  if (qs.get('s')) { $('#scenario').value = qs.get('s'); await loadScenario(qs.get('s')); }
  if (qs.get('t')) { $('#time').value = qs.get('t'); showFrame(+qs.get('t')); }
  if (qs.get('view')) scene.setView(qs.get('view'));
  if (qs.get('tab')) document.querySelector(`nav.tabs button[data-tab="${qs.get('tab')}"]`)?.click();
  document.body.dataset.ready = '1';
}
main();
