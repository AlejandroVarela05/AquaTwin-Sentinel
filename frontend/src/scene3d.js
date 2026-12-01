// Escena 3D del parque (geometría original con primitivas de Three.js).
// Escala: 1 unidad = 1 m. Coordenadas del modelo EPANET (x, y) -> Three (x, -y); altura = cota - 100 m.
// Solo la zona de toboganes está calculada; el resto lleva la etiqueta «entorno contextual no simulado».
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

const H0 = 100.0;                       // datum: lámina del vaso R0
const P = (xy, z = H0) => new THREE.Vector3(xy[0], z - H0, -xy[1]);
const STATE_COLOR = { normal: 0x2e7d32, degradado: 0xe08a00, averiado: 0xc62828, fuera: 0x90a4ae, sindatos: 0xbdbdbd };
const STATE_TXT = { normal: 'normal', degradado: 'degradado / fuera de ventana', averiado: 'averiado', fuera: 'fuera de servicio', sindatos: 'sin datos' };

export class ParkScene {
  constructor(el, net, onSelect) {
    this.el = el; this.net = net; this.onSelect = onSelect;
    this.pick = []; this.labels = []; this.ctxLabels = []; this.flowPaths = []; this.linkMeshes = {};
    this.low = false; this.flowScale = {};
    this.renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(el.clientWidth, el.clientHeight);
    el.appendChild(this.renderer.domElement);
    this.css = new CSS2DRenderer(); this.css.setSize(el.clientWidth, el.clientHeight);
    Object.assign(this.css.domElement.style, { position: 'absolute', top: '0', left: '0', pointerEvents: 'none' });
    el.appendChild(this.css.domElement);
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(0xcfe7f3);
    this.scene.fog = new THREE.Fog(0xcfe7f3, 180, 420);
    this.camera = new THREE.PerspectiveCamera(45, el.clientWidth / el.clientHeight, 0.5, 1000);
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true; this.controls.maxPolarAngle = Math.PI * 0.495;
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x88aa88, 1.1));
    const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(60, 90, 40); this.scene.add(sun);
    this.buildContext(); this.buildModel(); this.setView('general');
    this.ray = new THREE.Raycaster();
    this.renderer.domElement.addEventListener('pointerdown', e => this.click(e));
    window.addEventListener('resize', () => this.resize());
    this.clock = new THREE.Clock(); this.animate();
  }

  label(text, pos, cls = '', ctx = false) {
    const d = document.createElement('div'); d.className = 'lbl ' + cls; d.textContent = text;
    const o = new CSS2DObject(d); o.position.copy(pos); this.scene.add(o);
    (ctx ? this.ctxLabels : this.labels).push(o); return d;
  }

  box(w, h, d, color, pos, opts = {}) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshLambertMaterial({ color, transparent: !!opts.opacity, opacity: opts.opacity ?? 1 }));
    m.position.copy(pos); this.scene.add(m); return m;
  }

  // ---------------------------------------------------------------- entorno contextual (no simulado)
  buildContext() {
    this.ground = new THREE.Mesh(new THREE.PlaneGeometry(220, 200), new THREE.MeshLambertMaterial({ color: 0x9ccc65, transparent: true, opacity: 1 }));
    this.ground.rotation.x = -Math.PI / 2; this.ground.position.set(0, -0.02, 0); this.scene.add(this.ground);
    const deck = (x, y, w, d) => this.box(w, 0.06, d, 0xe8dcc0, P([x, y], H0 + 0.03));
    deck(0, 0, 18, 120); deck(-30, -10, 70, 6); deck(30, -10, 70, 6); deck(0, 22, 44, 26);
    const ctx = [
      ['Entrada y taquillas', [0, -58], 22, 8, 0xd7ccc8, 4],
      ['Piscina de olas', [-55, -18], 34, 24, 0x4fc3f7, 0.3],
      ['Río lento', [55, -20], 36, 26, 0x81d4fa, 0.3],
      ['Zona infantil', [-52, 32], 26, 20, 0xffcc80, 0.4],
      ['Restauración', [-22, -36], 16, 10, 0xbcaaa4, 3.5],
      ['Edificio de depuración (filtración del vaso: esquemática)', [16, -10], 12, 8, 0xb0bec5, 3.2],
      ['Aparcamiento', [0, -82], 60, 18, 0x9e9e9e, 0.05],
    ];
    for (const [name, xy, w, d, c, h] of ctx) {
      const m = this.box(w, h, d, c, P(xy, H0 + h / 2 - 0.0));
      m.userData = { id: name, type: 'contexto' }; this.pick.push(m);
      this.label(`${name} · entorno contextual no simulado`, P(xy, H0 + h + 1.5), 'ctx', true);
    }
    // anillo del río lento
    const ring = new THREE.Mesh(new THREE.TorusGeometry(11, 2.2, 8, 48), new THREE.MeshLambertMaterial({ color: 0x4fc3f7 }));
    ring.rotation.x = Math.PI / 2; ring.position.copy(P([55, -20], H0 + 0.35)); ring.scale.set(1.4, 1, 0.3); this.scene.add(ring);
    for (let i = 0; i < 26; i++) { // árboles
      const a = i / 26 * Math.PI * 2, r = 92 + (i % 3) * 4;
      const t = new THREE.Mesh(new THREE.ConeGeometry(2.2, 7, 7), new THREE.MeshLambertMaterial({ color: 0x2e7d32 }));
      t.position.set(Math.cos(a) * r, 3.5, Math.sin(a) * r * 0.85); this.scene.add(t);
    }
  }

  // ---------------------------------------------------------------- zona modelada (EPANET)
  buildModel() {
    const n = this.net.nodes;
    // vaso de llegada R0
    // lámina ligeramente por encima de la playa (0,12 m) para que se vea; borde de vaso en blanco
    const rim = this.box(31.2, 0.3, 16.2, 0xffffff, P(this.net.vaso.coords, H0 + 0.0));
    const pool = this.box(30, 0.4, 15, 0x29b6f6, P(this.net.vaso.coords, H0 - 0.05), { opacity: 0.92 });
    pool.position.y = 0.12;
    pool.userData = { id: 'R0', type: 'vaso' }; this.pick.push(pool);
    this.label('R0 · vaso de llegada (carga constante)', P(this.net.vaso.coords, H0 + 1.2));
    this.label('ZONA MODELADA EN EPANET', P([10, 34], H0 + 22), 'st-normal');
    // sala de bombas semienterrada
    this.room = this.box(14, 4, 10, 0xeceff1, P([0, 1], 97 + 2), { opacity: 0.35 });
    this.room.userData = { id: 'SALA', type: 'sala' }; this.pick.push(this.room);
    this.label('Sala de bombas (−3 m)', P([0, 1], 101.8));
    this.pumpMesh = {};
    for (const [id, p] of Object.entries(this.net.pumps)) {
      const xy = n[p.b].xy;
      const g = new THREE.Group();
      const body = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 1.3, 20), new THREE.MeshLambertMaterial({ color: 0x5c6bc0 }));
      body.rotation.z = Math.PI / 2; g.add(body);
      const motor = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 1.2, 16), new THREE.MeshLambertMaterial({ color: 0x37474f }));
      motor.rotation.z = Math.PI / 2; motor.position.x = -1.2; g.add(motor);
      g.position.copy(P(xy, 97.7)); this.scene.add(g);
      body.userData = { id, type: 'bomba' }; motor.userData = body.userData; this.pick.push(body, motor);
      this.pumpMesh[id] = { body, lbl: this.label(`${id} · ${p.model}`, P(xy, 99.4)) };
    }
    // tuberías (polilíneas por coordenadas; zanjas en L) y válvulas
    for (const l of Object.values(this.net.links)) {
      const a = n[l.a], b = n[l.b]; if (!a || !b) continue;
      const pa = P(a.xy, a.kind === 'RESERVOIR' ? 99.0 : a.z), pb = P(b.xy, b.z);
      let pts = [pa, pb];
      if (/^T-.1/.test(l.id) || l.id.startsWith('T-A1')) pts = [pa, new THREE.Vector3(pb.x, pa.y, pa.z), pb];
      if (l.type === 'TCV' || l.id.startsWith('VS-') || l.id.startsWith('VA-')) {
        const v = new THREE.Mesh(new THREE.SphereGeometry(0.45, 12, 10), new THREE.MeshLambertMaterial({ color: 0xffb300 }));
        v.position.copy(pa.clone().lerp(pb, 0.5)); v.userData = { id: l.id, type: 'válvula', desc: l.desc }; this.scene.add(v); this.pick.push(v);
        this.label(l.id, v.position.clone().add(new THREE.Vector3(0, 1, 0)));
      }
      const r = Math.max(0.12, (l.D || 150) / 1000 * 0.9);
      const curve = new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0);
      const mesh = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, r, 8, false), new THREE.MeshLambertMaterial({ color: 0x78909c }));
      mesh.userData = { id: l.id, type: 'tubería', desc: l.desc, L: l.L, D: l.D }; this.scene.add(mesh); this.pick.push(mesh);
      this.linkMeshes[l.id] = mesh; this.flowPaths.push({ id: l.id, curve, pts: null });
    }
    // torres y toboganes (geometría propia)
    this.slideMesh = {};
    const ends = { 'TBG-A': [9, 28.5], 'TBG-B': [0, 29.2], 'TBG-C': [-9, 28.5] };
    for (const [s, sl] of Object.entries(this.net.slides)) {
      const top = sl.z_nozzle - 1.0; const [tx, ty] = sl.torre;
      const tower = new THREE.Group();
      for (const dx of [-1.6, 1.6]) for (const dy of [-1.6, 1.6]) {
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.25, top - H0, 0.25), new THREE.MeshLambertMaterial({ color: 0x8d6e63 }));
        leg.position.copy(P([tx + dx, ty + dy], (top + H0) / 2)); tower.add(leg);
      }
      const plat = new THREE.Mesh(new THREE.BoxGeometry(4, 0.3, 4), new THREE.MeshLambertMaterial({ color: 0xa1887f }));
      plat.position.copy(P([tx, ty], top)); tower.add(plat); this.scene.add(tower);
      // recorrido del tobogán: espiral descendente hasta el vaso
      const [ex, ey] = ends[s]; const pts = []; const turns = s === 'TBG-B' ? 0.15 : (s === 'TBG-A' ? 1.25 : 0.6);
      for (let i = 0; i <= 40; i++) {
        const f = i / 40, ang = f * turns * Math.PI * 2, rad = (1 - f) * (s === 'TBG-B' ? 1 : 7);
        const x = tx + (ex - tx) * f + Math.cos(ang) * rad * (1 - f), y = ty + (ey - ty) * f + Math.sin(ang) * rad * (1 - f);
        const z = top + 0.2 - (top - (H0 + 0.6)) * (s === 'TBG-B' ? Math.pow(f, 0.6) : f);
        pts.push(P([x, y], z));
      }
      const curve = new THREE.CatmullRomCurve3(pts);
      const color = new THREE.Color(sl.color);
      const tube = new THREE.Mesh(new THREE.TubeGeometry(curve, 160, s === 'TBG-C' ? 0.75 : 0.5, 14, false),
        new THREE.MeshLambertMaterial({ color, transparent: true, opacity: 0.9, side: THREE.DoubleSide }));
      if (s === 'TBG-C') tube.scale.set(1, 0.55, 1);
      tube.userData = { id: s, type: 'tobogán', nombre: sl.nombre }; this.scene.add(tube); this.pick.push(tube);
      this.slideMesh[s] = { tube, color, curve, lbl: this.label(`${s} · ${sl.nombre} · ${sl.altura_salida} m`, P([tx, ty], top + 2.5)) };
      this.flowPaths.push({ id: s, curve, slide: true });
    }
    // sensores (marcadores)
    const sensors = { 'FT-TOT': ['T-COL'], 'PT-HDR': ['J-HDR'], 'PT-ASP': ['J-ASP'], 'FT-A': ['T-A2'], 'FT-B': ['T-B2'], 'FT-C': ['T-C2'], 'PT-A': ['J-A1'], 'PT-B': ['J-B1'], 'PT-C': ['J-C1'] };
    for (const [sid, [el]] of Object.entries(sensors)) {
      let pos;
      if (n[el]) pos = P(n[el].xy, n[el].z + 0.8);
      else { const l = this.net.links[el]; pos = P(n[l.a].xy, n[l.a].z).lerp(P(n[l.b].xy, n[l.b].z), 0.35).add(new THREE.Vector3(0.8, 0, 0)); }
      const m = new THREE.Mesh(new THREE.OctahedronGeometry(0.4), new THREE.MeshLambertMaterial({ color: 0x00bcd4 }));
      m.position.copy(pos); m.userData = { id: sid, type: 'sensor', elemento: el }; this.scene.add(m); this.pick.push(m);
      this.label(sid, pos.clone().add(new THREE.Vector3(0, 0.8, 0)), 'st-sindatos');
    }
    // partículas de flujo
    this.particles = new THREE.Group(); this.scene.add(this.particles); this.buildParticles();
  }

  buildParticles() {
    this.particles.clear();
    const geo = new THREE.SphereGeometry(0.16, 6, 5);
    for (const fp of this.flowPaths) {
      const k = this.low ? 0 : (fp.slide ? 14 : 5);
      fp.dots = [];
      for (let i = 0; i < k; i++) {
        const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: 0xe1f5fe }));
        m.userData.u = i / k; this.particles.add(m); fp.dots.push(m);
      }
    }
  }

  // ---------------------------------------------------------------- estado desde resultados de EPANET
  /** frame = {flows:{linkId:L/s}, slides:{TBG-x:{Q, estado}}, pumps:{P1:{Q, estado}}, linkFlowsComplete:bool} */
  update(frame) {
    this.frame = frame;
    const qd = { 'TBG-A': 28, 'TBG-B': 25, 'TBG-C': 50 };
    for (const [s, sm] of Object.entries(this.slideMesh)) {
      const st = frame.slides[s] || { estado: 'sindatos', Q: null };
      sm.tube.material.color.set(st.estado === 'normal' ? sm.color : STATE_COLOR[st.estado]);
      sm.tube.material.opacity = st.estado === 'fuera' ? 0.35 : 0.9;
      sm.lbl.className = `lbl st-${st.estado}`;
      sm.lbl.textContent = `${s} · ${st.Q == null ? 'sin datos' : st.Q.toFixed(1) + ' L/s'} · ${STATE_TXT[st.estado]}`;
      this.flowScale[s] = st.Q ? st.Q / (this.net.slides[s].Qd || qd[s]) : 0;
    }
    for (const [p, pm] of Object.entries(this.pumpMesh)) {
      const st = frame.pumps[p] || { estado: 'sindatos' };
      pm.body.material.color.set(STATE_COLOR[st.estado] ?? 0x5c6bc0);
      pm.lbl.className = `lbl st-${st.estado}`;
      pm.lbl.textContent = `${p} · ${this.net.pumps[p].model} · ${STATE_TXT[st.estado]}${st.Q ? ' · ' + st.Q.toFixed(1) + ' L/s' : ''}`;
    }
    const maxQ = 110;
    for (const [id, mesh] of Object.entries(this.linkMeshes)) {
      const q = frame.flows[id];
      if (q == null) { mesh.material.color.set(0xb0bec5); this.flowScale[id] = 0; continue; }
      const f = Math.min(1, Math.abs(q) / maxQ);
      mesh.material.color.setHSL(0.6 - 0.6 * f, 0.75, q > 0.5 ? 0.45 : 0.75);  // azul (poco caudal) -> rojo (mucho)
      this.flowScale[id] = Math.abs(q) > 0.5 ? Math.min(2, Math.abs(q) / 50) : 0;
    }
  }

  setXray(on) {
    this.ground.material.opacity = on ? 0.25 : 1; this.ground.material.transparent = true;
    this.room.material.opacity = on ? 0.15 : 0.35;
  }
  setLow(on) { this.low = on; this.renderer.setPixelRatio(on ? 0.75 : Math.min(window.devicePixelRatio, 2)); this.buildParticles(); }
  setCtxLabels(on) { for (const l of this.ctxLabels) l.visible = on; }

  setView(v) {
    const views = { general: [[70, 75, 95], [0, 0, -15]], top: [[0, 170, 1], [0, 0, -10]], pumps: [[10, 4, 14], [0, -2.5, -1]], slides: [[45, 30, 15], [10, 6, -35]] };
    const [p, t] = views[v] || views.general; this.camera.position.set(...p); this.controls.target.set(...t); this.controls.update();
    if (v === 'pumps') this.setXray(true);
  }

  click(e) {
    const r = this.renderer.domElement.getBoundingClientRect();
    const m = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this.ray.setFromCamera(m, this.camera);
    const hit = this.ray.intersectObjects(this.pick, false)[0];
    if (hit) this.onSelect(hit.object.userData);
  }

  resize() {
    const w = this.el.clientWidth, h = this.el.clientHeight; if (!w || !h) return;
    this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.renderer.setSize(w, h); this.css.setSize(w, h);
  }

  animate() {
    requestAnimationFrame(() => this.animate());
    const dt = Math.min(this.clock.getDelta(), 0.05);
    for (const fp of this.flowPaths) {
      const sp = this.flowScale[fp.id] || 0;
      for (const d of fp.dots || []) {
        d.visible = sp > 0;
        if (!d.visible) continue;
        d.userData.u = (d.userData.u + dt * 0.25 * sp) % 1;
        d.position.copy(fp.curve.getPointAt(d.userData.u));
      }
    }
    this.controls.update(); this.renderer.render(this.scene, this.camera); this.css.render(this.scene, this.camera);
  }
}
