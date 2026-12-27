// O lugar: uma clareira em Selvara, muito depois da queda. Tudo aqui é gerado por código, sem arquivo de cenário.
import * as T from '../lib/three.module.js';
import { mergeGeometries } from '../lib/BufferGeometryUtils.js';
import { pinta, ceu } from './estilo.js';

let semente = 20;
const al = (a = 0, b = 1) => { semente = (semente * 16807) % 2147483647; return a + (b - a) * (semente / 2147483647); };
const h2 = (x, z) => { const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return s - Math.floor(s); };
const rd = (x, z) => { const i = Math.floor(x), j = Math.floor(z); let u = x - i, v = z - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
  return (h2(i, j) * (1 - u) + h2(i + 1, j) * u) * (1 - v) + (h2(i, j + 1) * (1 - u) + h2(i + 1, j + 1) * u) * v; };
const passo = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

const trilha = (z) => Math.sin(z * .055) * 3.2 * passo(4, -14, z);           // x do caminho em cada z
const ARVORE = { x: trilha(-66), z: -66 };
export const LIMITE = 74;
export function altura(x, z) {
  const longe = Math.abs(x - trilha(z)), d = Math.hypot(x, z);
  let y = (rd(x * .045 + 9, z * .045) - .5) * 5 + (rd(x * .13, z * .13 + 5) - .5) * 1.1;
  y *= passo(3, 20, longe) * .85 + .10; y += passo(16, 60, longe) * 5.5 + passo(70, 125, d) * 9;
  return y + passo(24, 7, Math.hypot(x - ARVORE.x, z - ARVORE.z)) * 1.6;
}

const cor = (g, hex, var_ = 0) => { const c = new T.Color(hex), n = g.attributes.position.count, a = new Float32Array(n * 3), k = 1 + al(-var_, var_); for (let i = 0; i < n; i++) a.set([c.r * k, c.g * k, c.b * k], i * 3); g.setAttribute('color', new T.BufferAttribute(a, 3)); return g; };
const poe = (g, x, y, z, rx = 0, ry = 0, rz = 0, s = 1) => g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(x, y, z), new T.Quaternion().setFromEuler(new T.Euler(rx, ry, rz, 'YXZ')), typeof s === 'number' ? new T.Vector3(s, s, s) : new T.Vector3(...s)));
const lasca = (g, q) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const k = Math.round(p.getX(i) * 40) * 1.7 + Math.round(p.getY(i) * 40) * 3.1 + Math.round(p.getZ(i) * 40) * 5.3; p.setXYZ(i, p.getX(i) + (h2(k, 1) - .5) * q, p.getY(i) + (h2(k, 2) - .5) * q, p.getZ(i) + (h2(k, 3) - .5) * q); } g.computeVertexNormals(); return g; };
const bloco = (w, h, d, q = .09) => lasca(new T.BoxGeometry(w, h, d, Math.max(1, Math.round(w * 1.6)), Math.max(1, Math.round(h * 1.6)), Math.max(1, Math.round(d * 1.6))), q);
/** tubo com raio variável por uma lista de pontos [x,y,z,raio] */
function tubo(pts, lados = 9, passos = 22) {
  const c = new T.CatmullRomCurve3(pts.map(p => new T.Vector3(p[0], p[1], p[2]))), g = new T.TubeGeometry(c, passos, 1, lados), p = g.attributes.position, v = new T.Vector3(), o = new T.Vector3();
  for (let i = 0; i <= passos; i++) { const t = i / passos * (pts.length - 1), k = Math.min(pts.length - 2, t | 0), r = pts[k][3] + (pts[k + 1][3] - pts[k][3]) * (t - k); c.getPointAt(i / passos, o);
    for (let j = 0; j <= lados; j++) { const n = i * (lados + 1) + j; v.fromBufferAttribute(p, n).sub(o).multiplyScalar(r * (1 + .16 * Math.sin(j * 2.5 + i * .35))).add(o); p.setXYZ(n, v.x, v.y, v.z); } }
  g.computeVertexNormals(); return g;
}

export function criaMundo(cena, sol, colosso) {
  const solidos = [];                                   // círculos que barram quem anda: {x, z, r}
  const malha = (g, m, sombra = true) => { const o = new T.Mesh(g, m); o.castShadow = sombra; o.receiveShadow = true; cena.add(o); return o; };
  const P = (o, k) => pinta(new T.MeshStandardMaterial({ roughness: .9, metalness: 0, ...o }), k);
  const pedra = P({ vertexColors: true }, { musgo: 1, freq: .7 }), madeira = P({ vertexColors: true }, { musgo: .72, freq: 1.2 });
  cena.add(ceu(sol));

  // ---- chão: a cor vem do quanto o ponto está perto da trilha e da inclinação
  { const g = new T.PlaneGeometry(360, 360, 220, 220).rotateX(-Math.PI / 2), p = g.attributes.position, c = new Float32Array(p.count * 3), a = new T.Color();
    for (let i = 0; i < p.count; i++) { const k = p.getX(i), l = p.getZ(i), x = Math.sign(k) * Math.pow(Math.abs(k) / 180, 1.35) * 180, z = Math.sign(l) * Math.pow(Math.abs(l) / 180, 1.35) * 180; p.setXYZ(i, x, altura(x, z), z);
      const t = passo(2.3, 1.0, Math.abs(x - trilha(z)) + (rd(x * .9, z * .9) - .5) * 1.6) * passo(-64, -56, z), v = rd(x * .11 + 3, z * .11);
      a.set('#5f7a2c').lerp(new T.Color('#8f9a3c'), v).lerp(new T.Color('#3f6b3a'), passo(.55, .9, rd(x * .05, z * .05 + 8)) * .7).lerp(new T.Color('#b08a58'), t); c.set([a.r, a.g, a.b], i * 3); }
    g.setAttribute('color', new T.BufferAttribute(c, 3)); g.computeVertexNormals(); malha(g, P({ vertexColors: true }, { freq: .45 }), false); }

  // ---- montanhas: três recortes, cada um mais lavado que o outro
  for (const [raio, alt, tom, s] of [[175, 34, '#6d86a0', 1], [240, 62, '#7f97b6', 9], [320, 100, '#94a8c8', 21]]) {
    const n = 180, pos = [], idx = []; for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, u = Math.cos(a) * 5, w = Math.sin(a) * 5; let y = rd(u + s, w) * .6 + rd(u * 2.7 + s, w * 2.7) * .28 + rd(u * 8 + s, w * 8) * .12; y = Math.pow(y, 1.7) * alt * 1.6;
      pos.push(Math.cos(a) * raio, -12, Math.sin(a) * raio, Math.cos(a) * raio, y, Math.sin(a) * raio); if (i < n) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); malha(g, P({ color: tom, side: T.DoubleSide }, { freq: .06 }), false).receiveShadow = false; }

  // ---- folhas: cada copa é uma nuvem de cartões que usam a normal da copa inteira, por isso a luz fica macia
  const folhas = []; const copa = (x, y, z, r, tom, dens = 1) => { const n = (r * r * 62 * dens) | 0; for (let i = 0; i < n; i++) { const u = al(-1, 1), a = al(0, 6.283), s = Math.sqrt(1 - u * u), k = r * (.72 + .34 * Math.sqrt(al())), nx = s * Math.cos(a), nz = s * Math.sin(a); folhas.push([x + nx * k, y + u * k * .78, z + nz * k, nx, u, nz, tom, Math.min(1.5, .42 + r * .13), al(.78, 1.18) * (1 + u * .22)]); } };
  const lenha = [];
  const arvore = (x, z, e, tom) => { const y = altura(x, z), inc = al(-.5, .5) * e; solidos.push({ x, z, r: .45 * e });
    lenha.push(cor(tubo([[x - .35 * e, y - .3, z + .2 * e, .62 * e], [x, y + .7 * e, z, .34 * e], [x + inc * .4, y + 2.2 * e, z, .26 * e], [x + inc, y + 4 * e, z + inc * .3, .12 * e]], 8, 12), '#6b4a3a', .15));
    for (const s of [-1, 1]) lenha.push(cor(tubo([[x + inc * .4, y + 2.1 * e, z, .16 * e], [x + s * 1.0 * e, y + 3.1 * e, z + s * .4 * e, .09 * e], [x + s * 1.7 * e, y + 3.7 * e, z + s * .6 * e, .04 * e]], 6, 8), '#6b4a3a', .15));
    for (let i = 0; i < 6; i++) { const a = i * 1.05 + al(), k = i ? 1.35 * e : 0; copa(x + inc + Math.cos(a) * k, y + (4.3 + (i ? al(-.6, .5) : .8)) * e, z + Math.sin(a) * k, al(1.0, 1.45) * e, tom); } };
  for (const [x, z, e, t] of [[-9.5, -4, 1.35, '#6f9a34'], [10.5, -12, 1.15, '#d98a34'], [-13, -22, 1.5, '#4f8a3e'], [15, -27, 1.4, '#7fa23a'], [-19, 6, 1.5, '#5a8f3a'], [19, 3, 1.3, '#8aa63c'], [-22, -40, 1.7, '#cf7a3a'], [24, -44, 1.6, '#4f8a4a'], [12, 20, 1.4, '#6f9a34'], [-9, 23, 1.3, '#d9a03a'], [31, -14, 1.7, '#6b9638'], [-33, -14, 1.8, '#5d9040'], [36, -60, 1.8, '#7a9c3c'], [-38, -58, 1.9, '#5d9040']]) arvore(x, z, e, t);

  // ---- a árvore de seis raízes (sinal de ELYNDRA). Uma das raízes está seca: "um dos rios secou faz tempo"
  { const { x, z } = ARVORE, y = altura(x, z), v = '#7a5646';
    lenha.push(cor(tubo([[x, y - 1, z, 3.6], [x + .3, y + 5, z, 2.5], [x - .9, y + 12, z - .4, 2.0], [x + .7, y + 20, z, 1.5], [x, y + 27, z, .7]], 14, 40), v));
    for (let i = 0; i < 6; i++) { const a = i / 6 * 6.283 + .52, c = Math.cos(a), s = Math.sin(a), seca = i === 1, R = 15 + (i % 2) * 2, chao = (k) => altura(x + c * k, z + s * k);
      lenha.push(cor(tubo([[x + c * 1.2, y + 6.4, z + s * 1.2, 1.1], [x + c * 4.4, y + 4.4, z + s * 4.4, 1.2], [x + c * 8, chao(8) + 2.2, z + s * 8, .95], [x + c * (R - 3), chao(R - 3) + .5, z + s * (R - 3), .7], [x + c * R + s, chao(R) - .8, z + s * R - c, .28]], 9, 30), seca ? '#cfc6bd' : v));
      for (const k of [2, 5, 8, 11]) solidos.push({ x: x + c * k, z: z + s * k, r: 1.3 });
      const g = a + .4, w = 8.5 + (i % 2) * 2.5, alt = 21 + (i % 3) * 3; lenha.push(cor(tubo([[x, y + 14 + i * 1.3, z, 1.1], [x + Math.cos(g) * w * .5, y + alt - 2, z + Math.sin(g) * w * .5, .65], [x + Math.cos(g) * w, y + alt + 1.5, z + Math.sin(g) * w, .22]], 8, 16), v));
      if (!seca) for (let j = 0; j < 4; j++) copa(x + Math.cos(g + al(-.5, .5)) * w * al(.55, 1.25), y + alt + al(-.5, 4), z + Math.sin(g + al(-.5, .5)) * w * al(.55, 1.25), al(3, 4.3), ['#e2a6b4', '#d98aa6', '#eec2b8'][j % 3], .36); }
    copa(x, y + 30, z, 5.4, '#eec2b8', .4); copa(x + 2, y + 26, z + 4, 4.6, '#d98aa6', .4); }

  { const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute([-.5, 0, 0, 0, -.32, .08, .5, 0, 0, 0, .32, .08], 3)); g.setAttribute('normal', new T.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    const im = new T.InstancedMesh(g, P({ side: T.DoubleSide, roughness: 1 }, { nBolha: true, vento: .05, folha: true, freq: .8, id: 0 }), folhas.length), nb = new Float32Array(folhas.length * 3), M = new T.Matrix4(), q = new T.Quaternion(), c = new T.Color();
    folhas.forEach((f, i) => { q.setFromEuler(new T.Euler(al(-1.2, 1.2), al(0, 6.3), al(-1, 1))); M.compose(new T.Vector3(f[0], f[1], f[2]), q, new T.Vector3(f[7], f[7], f[7])); im.setMatrixAt(i, M); nb.set([f[3], f[4], f[5]], i * 3); c.set(f[6]).multiplyScalar(f[8]); im.setColorAt(i, c); });
    g.setAttribute('nb', new T.InstancedBufferAttribute(nb, 3)); im.castShadow = im.receiveShadow = true; im.frustumCulled = false; cena.add(im); }
  malha(mergeGeometries(lenha.map(g => g.toNonIndexed ? (g.index ? g.toNonIndexed() : g) : g)), madeira);

  // ---- ruínas: os três arcos (sinal de ORYND), colunas e blocos caídos
  const pd = []; const pb = (g, tom, ...m) => pd.push(cor(poe(g.index ? g.toNonIndexed() : g, ...m), tom, .13));
  const tons = ['#b9ad9c', '#a89c90', '#c7bba6', '#9d95a0'], tom = () => tons[al(0, 4) | 0];
  const arco = (z, vao, alt, inteiro) => { const cx = trilha(z), giro = Math.atan2(trilha(z - 1) - trilha(z + 1), 2) * -1, c = Math.cos(giro), s = Math.sin(giro), em = (lx) => [cx + lx * c, z - lx * s];
    for (const l of [-1, 1]) { const [px, pz] = em(l * (vao + .6)), y = Math.min(altura(px, pz), altura(cx, z)) - .3; solidos.push({ x: px, z: pz, r: 1.0 }); pb(bloco(1.9, .7, 2.0), tom(), px, y + .4, pz, 0, giro); let k = y + .75; while (k < y + alt) { const h = al(.6, .95); pb(bloco(1.28 + al(-.08, .08), h, 1.4), tom(), px, k + h / 2, pz, 0, giro + al(-.05, .05)); k += h + .02; } pb(bloco(1.7, .4, 1.75), tom(), px, k + .2, pz, 0, giro); }
    const by = altura(cx, z) + alt + .75, n = 13; for (let i = 0; i < n; i++) { if (i / n > inteiro && i / n < inteiro + .3) continue; const a = Math.PI * (i + .5) / n, lx = Math.cos(a) * (vao + .55), [px, pz] = em(lx); pb(bloco(1.15, .95 * vao / 2.4, 1.25), tom(), px, by + Math.sin(a) * (vao + .55), pz, 0, giro, a, 1); } };
  arco(-15, 2.7, 3.6, .30); arco(-27, 3.1, 4.4, 9); arco(-40, 3.6, 5.2, .52);
  const coluna = (x, z, h, q = 0) => { const y = altura(x, z); solidos.push({ x, z, r: .75 }); pb(bloco(1.5, .4, 1.5), tom(), x, y + .1, z, 0, al(0, 1)); let k = y + .3; while (k < y + h) { const t = al(.7, 1.1); pb(lasca(new T.CylinderGeometry(.5, .54, t, 10, 2), .07), tom(), x + al(-.04, .04), k + t / 2, z, 0, al(0, 3)); k += t; } if (q) { const a = al(0, 6); pb(lasca(new T.CylinderGeometry(.5, .5, q, 10, 3), .08), tom(), x + 1.5 * Math.cos(a), altura(x + 1.5, z) + .35, z + 1.5 * Math.sin(a), Math.PI / 2, a, 0); } };
  coluna(5.6, -5, 3.6, 2.2); coluna(-5.4, -9.5, 1.6, 2.6); coluna(7.2, -18, 4.6); coluna(-7, -31, 3.8, 2); coluna(8, -34, 2.2, 2.4); coluna(-6, 6, .9, 1.8);
  for (let i = 0; i < 34; i++) { const z = al(-56, 12), l = al() < .5 ? -1 : 1, x = trilha(z) + l * al(3, 11), s = al(.35, 1.05); pb(bloco(s * 1.4, s, s, .12), tom(), x, altura(x, z) + s * .15, z, al(-.4, .4), al(0, 3), al(-.4, .4)); }
  for (let i = 0; i < 26; i++) { const z = 7 - i * 2.35 + al(-.5, .5), x = trilha(z) + al(-.75, .75); pb(bloco(al(.9, 1.5), .16, al(.8, 1.2), .07), tom(), x, altura(x, z) + .02, z, 0, al(0, 3)); }
  malha(mergeGeometries(pd), pedra);

  // ---- o Colosso de Ferro, parado de vez e coberto de mato: ninguém sabe mais o que é
  if (colosso) { colosso.traverse(o => { if (o.isMesh) { o.material = P({ vertexColors: true, color: '#c9c4bd' }, { musgo: 1.12, freq: .8 }); o.castShadow = o.receiveShadow = true; } }); const x = 17, z = -37; colosso.position.set(x, altura(x, z) - 1.2, z); colosso.scale.multiplyScalar(5.2); colosso.rotation.set(.04, -.75, -.07); cena.add(colosso); solidos.push({ x, z, r: 4 }); }

  // ---- pedaços da cidade ainda presos no céu
  const ilhas = []; for (const [x, y, z, r] of [[-50, 31, -112, 10], [47, 37, -138, 13], [-88, 46, -150, 14], [92, 30, -86, 8], [-92, 40, -30, 11], [22, 50, -190, 10]]) {
    const g = [], rocha = new T.IcosahedronGeometry(1, 4), p = rocha.attributes.position; for (let i = 0; i < p.count; i++) { let a = p.getX(i), b = p.getY(i), c = p.getZ(i); const n = rd(a * 2.4 + r, c * 2.4 + b * 2) - .5, l = 1 + n * .5; b = b > 0 ? b * .16 : b * (1.15 + rd(a * 5 + r, c * 5) * .9) * (1 - .25 * Math.hypot(a, c)); p.setXYZ(i, a * l, b, c * l); } rocha.computeVertexNormals(); g.push(cor(poe(rocha, 0, 0, 0, 0, 0, 0, r), '#a3968f'));
    for (let i = 0; i < 9; i++) { const a = al(0, 6.3), k = al(0, .62) * r, h = al(.25, 1.0) * r, w = al(.07, .13) * r; g.push(cor(poe(lasca(new T.CylinderGeometry(w * .85, w, h, 8, 3), w * .15), Math.cos(a) * k, h / 2 + r * .08, Math.sin(a) * k, al(-.12, .12), 0, al(-.12, .12)), tom())); if (al() < .6) g.push(cor(poe(new T.ConeGeometry(w * 1.25, w * 2.6, 8), Math.cos(a) * k, h + r * .08 + w * 1.1, Math.sin(a) * k), '#7d6fa8')); }
    const o = malha(mergeGeometries(g.map(k => k.index ? k.toNonIndexed() : k)), pedra, false); o.position.set(x, y, z); o.userData = { y, f: al(0, 6) }; ilhas.push(o); }

  // ---- cristais roxos: o que sobrou do Cristal-Mãe brota sozinho
  const cr = []; for (const [x, z, e] of [[6.2, -21.5, 1.1], [-6.5, -36, 1.4], [11.8, -33, 1.7], [-4.6, -11.2, .7]]) { for (let i = 0; i < 6; i++) { const a = i * 1.05, h = al(.7, 1.9) * e; cr.push(poe(new T.CylinderGeometry(0, .2 * e, h, 5, 1).toNonIndexed(), x + Math.cos(a) * .32 * e, altura(x, z) + h * .38, z + Math.sin(a) * .32 * e, Math.sin(a) * .45, 0, -Math.cos(a) * .45)); } const l = new T.PointLight('#a45cff', 16 * e, 7 * e, 1.6); l.position.set(x, altura(x, z) + 1.1, z); cena.add(l); solidos.push({ x, z, r: .6 * e }); }
  { const g = mergeGeometries(cr); g.computeVertexNormals(); malha(g, P({ color: '#8a4fe0', emissive: '#7a35e8', emissiveIntensity: 1.1, roughness: .25, flatShading: true }, { freq: 1.6 })); }

  // ---- grama em ladrilhos, para o navegador só desenhar os que a câmera vê
  const folha = (() => { const pos = [], nor = [], c = []; for (let i = 0; i < 6; i++) { const a = i * 1.047 + .3, r = .13 + (i % 3) * .05, x = Math.cos(a) * r, z = Math.sin(a) * r, h = .34 + (i * 37 % 10) * .03, w = .034, px = -Math.sin(a * 1.7) * w, pz = Math.cos(a * 1.7) * w, dx = Math.cos(a) * .15, dz = Math.sin(a) * .15;
      const A = [x - px, 0, z - pz], B = [x + px, 0, z + pz], C = [x + dx * .35 - px * .7, h * .55, z + dz * .35 - pz * .7], D = [x + dx * .35 + px * .7, h * .55, z + dz * .35 + pz * .7], E = [x + dx, h, z + dz];
      for (const [v, k] of [[A, .62], [B, .62], [D, .92], [A, .62], [D, .92], [C, .92], [C, .92], [D, .92], [E, 1.22]]) { pos.push(...v); nor.push(0, 1, 0); c.push(k, k, k * .95); } }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(nor, 3)); g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); return g; })();
  const mg = P({ vertexColors: true, side: T.DoubleSide, roughness: 1 }, { vento: .035, freq: .45, id: 0 }), flor = new T.IcosahedronGeometry(.055, 0), mf = P({ roughness: 1 }, { vento: .03, id: 0 }), M = new T.Matrix4(), q = new T.Quaternion(), c = new T.Color(), L = 13;
  for (let i = -4; i < 4; i++) for (let j = -6; j < 3; j++) { const n = Math.abs(i + .5) < 3 && j > -4 ? 860 : 480, lista = [], fl = [];
    for (let k = 0; k < n; k++) { const x = (i + al()) * L, z = (j + al()) * L, t = Math.abs(x - trilha(z)); if (t < 1.35 + rd(x, z) * 1.1 && z > -58) continue; const y = altura(x, z), v = rd(x * .11 + 3, z * .11); q.setFromAxisAngle(new T.Vector3(0, 1, 0), al(0, 6.3)); const s = al(.62, 1.15) * (.7 + rd(x * .3, z * .3) * .75);
      M.compose(new T.Vector3(x, y - .03, z), q, new T.Vector3(s, s, s)); c.set('#6f8d33').lerp(new T.Color('#a9ab48'), v).lerp(new T.Color('#3f7a44'), passo(.55, .9, rd(x * .05, z * .05 + 8)) * .7).multiplyScalar(al(.85, 1.15)); lista.push([M.clone(), c.clone()]);
      if (rd(x * .16 + 40, z * .16) > .62 && al() < .34) { const f = al(.9, 1.7); M.compose(new T.Vector3(x + .1, y + .3 * s + .06, z), q, new T.Vector3(f, f * .7, f)); fl.push([M.clone(), new T.Color(['#f6efe2', '#f0a23c', '#b277dd', '#e8637a'][rd(x * .07, z * .07 + 60) * 4 | 0])]); } }
    for (const [l, g, m] of [[lista, folha, mg], [fl, flor, mf]]) { if (!l.length) continue; const im = new T.InstancedMesh(g, m, l.length); l.forEach((e, k) => { im.setMatrixAt(k, e[0]); im.setColorAt(k, e[1]); }); im.receiveShadow = true; im.computeBoundingSphere(); cena.add(im); } }

  return { solidos, anima: (t) => { for (const o of ilhas) o.position.y = o.userData.y + Math.sin(t * .25 + o.userData.f) * 1.2; } };
}
