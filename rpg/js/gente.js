// Herói e inimigo. Os dois usam os corpos e as ações do Ruina; correr e andar foram feitos para este protótipo.
import * as T from '../lib/three.module.js';
import { GLTFLoader } from '../lib/GLTFLoader.js';
import { pinta } from './estilo.js';
import { altura, LIMITE } from './mundo.js';

const carrega = new GLTFLoader();
export const modelo = (n) => carrega.loadAsync(`modelos/${n}.glb`);
const perto = (a, b, k) => { let d = (b - a) % (Math.PI * 2); if (d > Math.PI) d -= Math.PI * 2; if (d < -Math.PI) d += Math.PI * 2; return a + d * Math.min(1, k); };

class Corpo {
  constructor(gltf, cena, solidos) {
    this.raiz = new T.Group(); this.eixo = new T.Group(); this.eixo.add(gltf.scene); this.raiz.add(this.eixo); cena.add(this.raiz);
    this.solidos = solidos; this.partes = {}; this.brilhos = []; this.giro = 0; this.pos = this.raiz.position;
    gltf.scene.traverse((o) => { if (!o.isMesh) return; const g = o.material.name.replace('g_', ''), metal = g === 'metal', luz = g === 'brilho';
      const m = new T.MeshStandardMaterial({ color: o.material.color, vertexColors: true, roughness: metal ? .32 : g === 'cabelo' ? .6 : .8, metalness: metal ? .35 : 0 });
      if (luz) { m.emissive = new T.Color('#c9a8ff'); m.emissiveIntensity = .9; }
      o.material = pinta(m, { preso: true, freq: 1.5, id: 1 }); (this.partes[g] ??= []).push(m); this.brilhos.push(m); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; });
    this.mix = new T.AnimationMixer(gltf.scene); this.acoes = {}; for (const a of gltf.animations) this.acoes[a.name] = this.mix.clipAction(a);
    this.atual = null; this.clarao = 0;
  }
  toca(n, { vez = false, vel = 1, mistura = .16, ini = 0 } = {}) {
    const a = this.acoes[n]; if (!a) return; if (this.atual === a && !vez) { a.timeScale = vel; return; }
    a.reset(); a.time = ini; a.timeScale = vel; a.setLoop(vez ? T.LoopOnce : T.LoopRepeat); a.clampWhenFinished = vez; a.play();
    if (this.atual && this.atual !== a) a.crossFadeFrom(this.atual, mistura, false); this.atual = a;
  }
  dur(n) { return this.acoes[n].getClip().duration; }
  move(dx, dz) {
    this.pos.x += dx; this.pos.z += dz;
    for (const s of this.solidos) { const x = this.pos.x - s.x, z = this.pos.z - s.z, d = Math.hypot(x, z), r = s.r + .32; if (d < r && d > .001) { this.pos.x = s.x + x / d * r; this.pos.z = s.z + z / d * r; } }
    const d = Math.hypot(this.pos.x, this.pos.z + 22); if (d > LIMITE - 14) { this.pos.x *= (LIMITE - 14) / d; this.pos.z = (this.pos.z + 22) * (LIMITE - 14) / d - 22; }
  }
  fim(dt) {
    this.pos.y += (altura(this.pos.x, this.pos.z) - this.pos.y) * Math.min(1, dt * 14); this.raiz.rotation.y = this.giro; this.mix.update(dt);
    this.clarao = Math.max(0, this.clarao - dt * 5); for (const m of this.brilhos) if (m !== this.partes.brilho?.[0]) { m.emissive.setRGB(1, .55, .4); m.emissiveIntensity = this.clarao * .8; }
  }
}

const COMBO = [ // golpe, velocidade, instante do acerto (0 a 1), alcance, dano, avanço
  ['jab', 1.25, .36, 2.0, 9, 2.2], ['cross', 1.55, .42, 2.3, 13, 3.0], ['kick_round', 1.5, .45, 2.3, 22, 3.4]];

export class Heroi extends Corpo {
  constructor(...a) { super(...a); this.vida = 100; this.modo = 'livre'; this.t = 0; this.passo = 0; this.fila = false; this.vel = 0; this.giro = Math.PI; this.toca('idle'); }
  get intocavel() { return this.modo === 'rola' && this.t < .42 || this.modo === 'caido'; }
  ataca(alvo) { if (this.modo === 'golpe') { this.fila = true; return; } if (this.modo === 'livre') this.golpe(0, alvo); }
  golpe(i, alvo) {
    this.modo = 'golpe'; this.t = 0; this.passo = i; this.fila = false; this.bateu = false; const [n, v] = COMBO[i]; this.durG = this.dur(n) / v; this.toca(n, { vez: true, vel: v, mistura: .08 });
    if (alvo?.vivo) { const x = alvo.pos.x - this.pos.x, z = alvo.pos.z - this.pos.z; if (Math.hypot(x, z) < 4.5) this.mira = Math.atan2(x, z); else this.mira = null; } else this.mira = null;
  }
  rola(dx, dz) { if (this.modo !== 'livre' && !(this.modo === 'golpe' && this.t > this.durG * .3)) return; this.modo = 'rola'; this.t = 0; const m = Math.hypot(dx, dz); this.dir = m > .1 ? [dx / m, dz / m] : [Math.sin(this.giro), Math.cos(this.giro)]; this.toca('crouch_down', { vez: true, vel: 2.2, mistura: .07 }); }
  apanha(d, de) { if (this.intocavel || this.modo === 'morto') return false; this.vida -= d; this.clarao = 1; this.t = 0; this.giro = Math.atan2(de.x - this.pos.x, de.z - this.pos.z);
    if (this.vida <= 0) { this.vida = 0; this.modo = 'morto'; this.toca('knockdown', { vez: true }); } else { this.modo = 'dor'; this.toca('hit_high', { vez: true, vel: 1.1, mistura: .05 }); } return true; }
  /** ex, ez: para onde o jogador quer ir, já em relação à câmera, com tamanho de 0 a 1 */
  passa(dt, ex, ez, alvo, acertou) {
    this.t += dt; const m = Math.min(1, Math.hypot(ex, ez)); this.eixo.rotation.x = 0; this.eixo.position.set(0, 0, 0);
    if (this.modo === 'livre') {
      const quer = m < .12 ? 0 : m < .62 ? 2.1 : 6.1; this.vel += (quer - this.vel) * Math.min(1, dt * 10);
      if (quer) { this.giro = perto(this.giro, Math.atan2(ex, ez), dt * 11); this.move(Math.sin(this.giro) * this.vel * dt, Math.cos(this.giro) * this.vel * dt); }
      if (this.vel > 3.4) this.toca('correr', { vel: this.vel / 5.4 }); else if (this.vel > .35) this.toca('andar', { vel: this.vel / 1.55 }); else this.toca('idle', { mistura: .22 });
    } else if (this.modo === 'golpe') {
      const [, , ac, alc, dano, av] = COMBO[this.passo], k = this.t / this.durG; if (this.mira != null) this.giro = perto(this.giro, this.mira, dt * 16);
      const d = alvo?.vivo ? Math.hypot(alvo.pos.x - this.pos.x, alvo.pos.z - this.pos.z) : 9; if (k < ac && d > 1.25) this.move(Math.sin(this.giro) * av * dt, Math.cos(this.giro) * av * dt);
      if (!this.bateu && k >= ac) { this.bateu = true; if (alvo?.vivo && d < alc) { const a = Math.atan2(alvo.pos.x - this.pos.x, alvo.pos.z - this.pos.z); if (Math.cos(a - this.giro) > .3) { alvo.apanha(dano, this.pos, this.passo === 2); acertou(alvo, dano); } } }
      if (k > ac + .2 && this.fila && this.passo < 2) this.golpe(this.passo + 1, alvo); else if (k >= .92) { this.modo = 'livre'; this.vel = 0; }
    } else if (this.modo === 'rola') {
      const k = Math.min(1, this.t / .56), v = 8.6 * (1 - k * .55); this.giro = perto(this.giro, Math.atan2(...this.dir), dt * 20); this.move(this.dir[0] * v * dt, this.dir[1] * v * dt);
      const a = (k * k * (3 - 2 * k)) * Math.PI * 2, h = .62; this.eixo.rotation.x = a; this.eixo.position.set(0, h - h * Math.cos(a), -h * Math.sin(a)); if (k >= 1) { this.modo = 'livre'; this.vel = 5; }
    } else if (this.modo === 'dor') { if (this.t > .42) this.modo = 'livre'; }
    else if (this.modo === 'morto' && this.t > 3) { this.vida = 100; this.pos.set(0, altura(0, 5), 5); this.giro = Math.PI; this.modo = 'livre'; this.toca('idle'); }
    this.fim(dt);
  }
}

export class Vigia extends Corpo {
  constructor(g, c, s, x, z) { super(g, c, s); this.casa = [x, z]; this.renasce(); }
  get vivo() { return this.vida > 0; }
  renasce() { this.vida = 90; this.modo = 'ronda'; this.t = 0; this.pausa = 0; this.pos.set(this.casa[0], altura(...this.casa), this.casa[1]); this.raiz.scale.setScalar(1.06); this.toca('idle'); }
  apanha(d, de, forte) { if (!this.vivo) return; this.vida = Math.max(0, this.vida - d); this.clarao = 1; const x = this.pos.x - de.x, z = this.pos.z - de.z, m = Math.hypot(x, z) || 1, e = forte ? .55 : .18; this.move(x / m * e, z / m * e);
    if (!this.vida) { this.modo = 'cai'; this.t = 0; this.toca('knockdown', { vez: true, mistura: .06 }); return; }
    if (this.modo !== 'golpe' || forte) { this.modo = 'dor'; this.t = 0; this.toca(forte ? 'hit_low' : 'hit_high', { vez: true, mistura: .05 }); } }
  passa(dt, h, feriu) {
    this.t += dt; this.pausa -= dt; const x = h.pos.x - this.pos.x, z = h.pos.z - this.pos.z, d = Math.hypot(x, z), a = Math.atan2(x, z);
    if (this.modo === 'ronda') { if (d < 11 && h.vida > 0) { this.modo = 'caca'; } this.toca('idle'); }
    else if (this.modo === 'caca') { this.giro = perto(this.giro, a, dt * 5); if (d > 20 || h.vida <= 0) { this.modo = 'ronda'; }
      else if (d > 1.9) { this.toca('walk_fwd', { vel: 1.25 }); this.move(Math.sin(a) * 2.3 * dt, Math.cos(a) * 2.3 * dt); } else { this.toca('idle'); if (this.pausa < 0) { this.modo = 'golpe'; this.t = 0; this.bateu = false; this.toca('cross', { vez: true, vel: .62, mistura: .18 }); } } }
    else if (this.modo === 'golpe') { const D = this.dur('cross') / .62, k = this.t / D; if (k < .32) this.giro = perto(this.giro, a, dt * 4); this.clarao = Math.max(this.clarao, k < .38 ? k * .9 : 0);      // clareia antes de bater: é o aviso para esquivar
      if (!this.bateu && k > .44) { this.bateu = true; if (d < 2.35 && Math.cos(a - this.giro) > .4 && h.apanha(16, this.pos)) feriu(); } if (k >= 1) { this.modo = 'caca'; this.pausa = .9; } }
    else if (this.modo === 'dor') { if (this.t > .45) { this.modo = 'caca'; this.pausa = Math.max(this.pausa, .25); } }
    else if (this.modo === 'cai') { if (this.t > 2) this.raiz.scale.setScalar(Math.max(.001, 1.06 * (1 - (this.t - 2) * 1.6))); if (this.t > 7) this.renasce(); }
    this.fim(dt);
  }
}
