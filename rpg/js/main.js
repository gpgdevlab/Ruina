// Junta tudo: carrega, lê teclado, mouse, toque e controle, move a câmera e desenha.
import * as T from '../lib/three.module.js';
import { U, Revelador } from './estilo.js';
import { criaMundo, altura } from './mundo.js';
import { modelo, Heroi, Vigia } from './gente.js';

const $ = (s) => document.querySelector(s), q = new URLSearchParams(location.search), foto = q.has('foto');
const tela = $('#tela'), r = new T.WebGLRenderer({ canvas: tela, antialias: false, powerPreference: 'high-performance' });
r.shadowMap.enabled = true; r.shadowMap.type = T.PCFShadowMap; r.info.autoReset = false;
const cena = new T.Scene(), cam = new T.PerspectiveCamera(52, 1, .1, 700), rev = new Revelador(r);

const dirSol = new T.Vector3(-.62, .62, -.30).normalize();
const sol = new T.DirectionalLight('#fff', Math.PI); sol.castShadow = true; sol.shadow.mapSize.set(2048, 2048); sol.shadow.bias = -.0006; sol.shadow.normalBias = .05;
Object.assign(sol.shadow.camera, { left: -32, right: 32, top: 32, bottom: -32, near: 1, far: 140 }); cena.add(sol, sol.target);

// ---------------------------------------------------------------- estilo
function estilo(aq) { U.aq.value = aq ? 1 : 0; U.nevoa.value.set(aq ? '#d3dfe6' : '#a9cbe4'); document.body.dataset.estilo = aq ? 'aquarela' : 'cartoon'; for (const b of document.querySelectorAll('[data-est]')) b.setAttribute('aria-pressed', String((b.dataset.est === 'aquarela') === aq)); }
for (const b of document.querySelectorAll('[data-est]')) b.onclick = () => { estilo(b.dataset.est === 'aquarela'); b.blur(); };

// ---------------------------------------------------------------- entrada
const tecla = new Set(), ent = { x: 0, z: 0, ataque: false, rola: false }; let giroC = Math.PI, altC = .07, distC = 4.6;
if (q.has('giro')) giroC = +q.get('giro'); if (q.has('alt')) altC = +q.get('alt'); if (q.has('dist')) distC = +q.get('dist');
addEventListener('keydown', (e) => { if (e.repeat) return; tecla.add(e.code); if (e.code === 'Space') { ent.rola = true; e.preventDefault(); } if (e.code === 'KeyJ') ent.ataque = true; if (e.code === 'KeyT') estilo(!U.aq.value); if (e.code.startsWith('Arrow')) e.preventDefault(); $('#dica').classList.add('some'); });
addEventListener('keyup', (e) => tecla.delete(e.code)); addEventListener('blur', () => tecla.clear());
const vira = (dx, dy, k = .0042) => { giroC -= dx * k; altC = Math.min(1.1, Math.max(-.22, altC + dy * k)); };
let arr = null; const dedos = new Map();
tela.addEventListener('contextmenu', (e) => e.preventDefault());
tela.addEventListener('pointerdown', (e) => { try { tela.setPointerCapture(e.pointerId); } catch {}
  if (e.pointerType === 'mouse') { if (e.button === 0) ent.ataque = true; arr = e.pointerId; try { tela.requestPointerLock?.()?.catch?.(() => {}); } catch {} }
  else { const esq = e.clientX < innerWidth * .45; dedos.set(e.pointerId, { esq, x: e.clientX, y: e.clientY, ux: e.clientX, uy: e.clientY }); if (esq) { const a = $('#alavanca'); a.style.cssText = `left:${e.clientX}px;top:${e.clientY}px;opacity:1`; } } });
addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') { if (document.pointerLockElement || arr != null && e.buttons) vira(e.movementX, e.movementY); return; }
  const d = dedos.get(e.pointerId); if (!d) return; if (d.esq) { const x = (e.clientX - d.x) / 55, y = (e.clientY - d.y) / 55, m = Math.max(1, Math.hypot(x, y)); ent.x = x / m; ent.z = y / m; $('#alavanca i').style.transform = `translate(${ent.x * 34}px,${ent.z * 34}px)`; } else { vira(e.clientX - d.ux, e.clientY - d.uy, .0065); d.ux = e.clientX; d.uy = e.clientY; } });
const solta = (e) => { if (e.pointerType === 'mouse') arr = null; const d = dedos.get(e.pointerId); if (d?.esq) { ent.x = ent.z = 0; $('#alavanca').style.opacity = 0; $('#alavanca i').style.transform = ''; } dedos.delete(e.pointerId); };
addEventListener('pointerup', solta); addEventListener('pointercancel', solta);
addEventListener('wheel', (e) => { distC = Math.min(9, Math.max(2.4, distC + e.deltaY * .004)); }, { passive: true });
$('#bate').onpointerdown = () => { ent.ataque = true; }; $('#esquiva').onpointerdown = () => { ent.rola = true; };
let antes = [];
function controle(dt) { const g = [...(navigator.getGamepads?.() ?? [])].find(Boolean); if (!g) return [0, 0]; const z = (v) => Math.abs(v) < .16 ? 0 : v, b = g.buttons.map(k => k.pressed); vira(z(g.axes[2]) * dt * 620, z(g.axes[3]) * dt * 420); if (b[2] && !antes[2] || b[7] && !antes[7]) ent.ataque = true; if (b[1] && !antes[1] || b[0] && !antes[0]) ent.rola = true; if (b[3] && !antes[3]) estilo(!U.aq.value); antes = b; return [z(g.axes[0]), z(g.axes[1])]; }

// ---------------------------------------------------------------- tamanho: baixa a resolução sozinho se a máquina não der conta
let escala = foto ? 1 : Math.min(1, 1500 / Math.max(innerWidth, 1)), media = 16;
function ajusta() { const w = innerWidth, h = innerHeight; rev.tamanho(Math.max(2, Math.round(w * escala)), Math.max(2, Math.round(h * escala))); cam.aspect = w / h; cam.fov = w < h ? 68 : 55; cam.updateProjectionMatrix(); }
addEventListener('resize', ajusta);

// ---------------------------------------------------------------- começo
async function comeca() {
  estilo(q.get('estilo') !== 'cartoon');
  let n = 0; const barra = (p) => p.then((v) => { $('#barra i').style.width = `${++n / 4 * 100}%`; return v; });
  const [gh, gv, gc] = await Promise.all([barra(modelo('heroi')), barra(modelo('vigia')), barra(modelo('colosso'))]);
  await new Promise(f => setTimeout(f, 30)); const mundo = criaMundo(cena, dirSol, gc.scene); await barra(Promise.resolve());
  const heroi = new Heroi(gh, cena, mundo.solidos), vigia = new Vigia(gv, cena, mundo.solidos, .6, -20.5);
  heroi.pos.set(+(q.get('x') ?? 0), 0, +(q.get('z') ?? 5)); heroi.pos.y = altura(heroi.pos.x, heroi.pos.z); if (q.has('hg')) heroi.giro = +q.get('hg');

  // aparência: a base de um criador de personagem é isto aqui, cor por grupo de peça
  const CORES = { pele: ['#8a5a3c', '#5b3423', '#c98f68', '#efc7a4'], cabelo: ['#2a2024', '#7a3b22', '#d8b06a', '#d9dbe6'], roupa: ['#2f7f86', '#c4622c', '#7a3f8f', '#5f7f35'] };
  const veste = (g, c) => { for (const m of heroi.partes[g] ?? []) m.color.set(c); };
  for (const [g, l] of Object.entries(CORES)) { const d = $(`#cores [data-g=${g}]`); l.forEach((c, i) => { const b = document.createElement('button'); b.style.background = c; b.setAttribute('aria-label', `${g} ${i + 1}`); b.setAttribute('aria-pressed', String(!i)); b.onclick = () => { veste(g, c); d.querySelectorAll('button').forEach(o => o.setAttribute('aria-pressed', String(o === b))); b.blur(); }; d.append(b); }); veste(g, l[0]); }

  const olha = new T.Vector3(), alvoC = new T.Vector3(), v = new T.Vector3(); let dano = 0, trava = 0, tremor = 0, t0 = performance.now(), quadros = 0, tempo = 0, dist = distC;
  olha.set(heroi.pos.x, heroi.pos.y + 1.45, heroi.pos.z); ajusta();
  const passaTudo = (dt) => {
    tempo += dt; U.tempo.value = tempo; const [gx, gz] = controle(dt);
    let x = ent.x + gx + (tecla.has('KeyD') || tecla.has('ArrowRight') ? 1 : 0) - (tecla.has('KeyA') || tecla.has('ArrowLeft') ? 1 : 0), z = ent.z + gz + (tecla.has('KeyS') || tecla.has('ArrowDown') ? 1 : 0) - (tecla.has('KeyW') || tecla.has('ArrowUp') ? 1 : 0);
    const m = Math.hypot(x, z); if (m > 1) { x /= m; z /= m; } if (tecla.has('ShiftLeft') || tecla.has('ShiftRight')) { x *= .5; z *= .5; }
    const s = Math.sin(giroC), c = Math.cos(giroC), ex = -x * c - z * s, ez = x * s - z * c;        // da tela para o mundo
    if (ent.ataque) heroi.ataca(vigia); if (ent.rola) heroi.rola(ex, ez); ent.ataque = ent.rola = false;
    const pd = trava > 0 ? dt * .08 : dt; trava -= dt;                                               // congela um instante no acerto, para o golpe pesar
    heroi.passa(pd, ex, ez, vigia, () => { trava = .07; tremor = .12; }); vigia.passa(pd, heroi, () => { dano = 1; tremor = .25; });
    if (vigia.vivo) { const a = heroi.pos.x - vigia.pos.x, b = heroi.pos.z - vigia.pos.z, d = Math.hypot(a, b); if (d < .85 && d > .01 && heroi.modo !== 'rola') heroi.move(a / d * (.85 - d), b / d * (.85 - d)); }
    mundo.anima(tempo); U.pes.value.copy(heroi.pos); dano = Math.max(0, dano - dt * 2.2); tremor = Math.max(0, tremor - dt); rev.u.dano.value = dano;
    if (ent.x && !gx) giroC -= ent.x * dt * .9;                                                       // no toque, a câmera acompanha a curva
    v.set(heroi.pos.x, heroi.pos.y + 1.45, heroi.pos.z); olha.lerp(v, Math.min(1, dt * 12));
    // câmera não atravessa coluna: se um obstáculo corta a linha herói-câmera, ela chega mais perto
    const ca = Math.cos(altC), rx = -Math.sin(giroC), rz = -Math.cos(giroC); let livre = distC;
    for (const o of mundo.solidos) { const ox = o.x - olha.x, oz = o.z - olha.z, ao = ox * rx + oz * rz, la = Math.abs(ox * rz - oz * rx), R = o.r + .35; if (ao > 0 && ao < livre + R && la < R) livre = Math.min(livre, Math.max(1.5, ao - Math.sqrt(R * R - la * la))); }
    dist += (livre - dist) * Math.min(1, dt * (livre < dist ? 18 : 4));
    alvoC.set(olha.x - Math.sin(giroC) * ca * dist - Math.cos(giroC) * .45, olha.y + Math.sin(altC) * dist, olha.z - Math.cos(giroC) * ca * dist + Math.sin(giroC) * .45);
    alvoC.y = Math.max(alvoC.y, altura(alvoC.x, alvoC.z) + .35); cam.position.copy(alvoC); if (tremor) cam.position.add(v.set(Math.sin(tempo * 91), Math.sin(tempo * 113), 0).multiplyScalar(tremor * .16)); cam.lookAt(olha.x - Math.cos(giroC) * .45, olha.y + .12, olha.z + Math.sin(giroC) * .45);
    sol.target.position.set(heroi.pos.x + Math.sin(giroC) * 16, heroi.pos.y, heroi.pos.z + Math.cos(giroC) * 16); sol.position.copy(sol.target.position).addScaledVector(dirSol, 70);
    $('#vida i').style.width = `${heroi.vida}%`; const av = $('#alvo'); v.set(vigia.pos.x, vigia.pos.y + 2.55, vigia.pos.z).project(cam); const ve = vigia.vivo && vigia.modo !== 'ronda' && v.z < 1 && vigia.pos.distanceTo(heroi.pos) < 11; av.style.opacity = ve ? 1 : 0; if (ve) { av.style.transform = `translate(${(v.x * .5 + .5) * innerWidth}px,${(.5 - v.y * .5) * innerHeight}px) translate(-50%,-50%)`; av.firstElementChild.style.width = `${vigia.vida / .9}%`; }
  };
  const desenha = () => { r.info.reset(); rev.revela(cena, cam); };
  window.jogo = { heroi, vigia, r, tecla, ent, passaTudo, desenha, estilo, camera: (g, a, d) => { giroC = g; altC = a; distC = d; }, get giroC() { return giroC; } };
  $('#carga').classList.add('some'); setTimeout(() => $('#dica').classList.add('some'), 14000);
  if (foto) { const n = +(q.get('quadros') ?? 20); for (let i = 0; i < n; i++) passaTudo(1 / 30); desenha(); window.pronto = true; return; }
  passaTudo(.016); window.pronto = true;
  r.setAnimationLoop((t) => { const dt = Math.min(.05, (t - t0) / 1000); media += (t - t0 - media) * .05; t0 = t; passaTudo(Math.max(dt, .001)); desenha();
    if (++quadros % 90 === 0 && document.visibilityState === 'visible') { const e = escala; if (media > 24 && escala > .45) escala *= .85; else if (media < 12 && escala < 1) escala = Math.min(1, escala * 1.08); if (e !== escala) ajusta(); } });
}
comeca().catch((e) => { console.error(e); $('#carga p').textContent = 'Não abriu: ' + (e?.message ?? e); });
