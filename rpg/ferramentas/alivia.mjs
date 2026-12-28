// Deixa os modelos leves para a placa de vídeo: node alivia.mjs [originais/] [assets/]   (npm i meshoptimizer)
// Roda por último, depois dos programas que geram os .glb. Um modelo já aliviado é pulado, porque enxugar duas vezes o deformaria.
//   1. tira triângulos que ninguém vê: o erro permitido é menor que um pixel na distância em que a peça costuma aparecer
//   2. templo: cada peça repetida ganha versões de longe ("nome~1", "nome~2"), que src/distancia.rs troca durante o jogo
//   3. templo: as malhas que ocupam o salão inteiro (T_*) viram trechos, para a placa pular o que está fora da câmera e da sombra
//   4. põe triângulos e vértices na ordem que a placa lê mais rápido
import { MeshoptSimplifier as M } from 'meshoptimizer/simplifier'
import { MeshoptEncoder as E } from 'meshoptimizer/encoder'
import { readFileSync, writeFileSync } from 'fs'
await M.ready; await E.ready; M.useExperimentalFeatures = true

// metros de erro por material (ou o padrão). Rosto e mãos deformam e ficam perto da câmera: quase não se mexe neles
const HEROI = { padrao: .002, cabeca: .0005, maos: .0005, olho: .0003, cabelo: .001, linha: 0, pelo: 0, borracha: .001 }
const IDOLO = { padrao: .001 }, TRECHO = 7, LONGE = [.008, .018], MAIOR = 2   // MAIOR: a maior escala com que uma peça do templo aparece
const T = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, C = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }
const [ent, sai = ent] = process.argv.slice(2).length ? process.argv.slice(2) : [new URL('../assets', import.meta.url).pathname]

function abre(f) {
  const b = readFileSync(f), n = b.readUInt32LE(12), g = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n)
  const pega = (v, o, K, q) => { const x = g.bufferViews[v], i = bin.byteOffset + (x.byteOffset ?? 0) + (o ?? 0); return new K(bin.buffer.slice(i, i + q * K.BYTES_PER_ELEMENT)) }
  const dados = g.accessors.map(a => {
    const K = T[a.componentType], c = C[a.type]; if (a.bufferView != null && g.bufferViews[a.bufferView].byteStride > c * K.BYTES_PER_ELEMENT) throw new Error('dados intercalados')
    const d = a.bufferView != null ? pega(a.bufferView, a.byteOffset, K, a.count * c) : new K(a.count * c)
    if (a.sparse) { const s = a.sparse, i = pega(s.indices.bufferView, s.indices.byteOffset, T[s.indices.componentType], s.count), v = pega(s.values.bufferView, s.values.byteOffset, K, s.count * c); i.forEach((p, k) => d.set(v.subarray(k * c, k * c + c), p * c)) }
    return { d, c, a }
  })
  return { g, dados, imagem: i => pega(i, 0, Uint8Array, g.bufferViews[i].byteLength) }
}

function fecha(f, g, dados, imagens) {
  const partes = [], vistas = []; let pos = 0
  const guarda = d => { const u = Buffer.from(d.buffer, d.byteOffset, d.byteLength), t = Buffer.alloc(Math.ceil(u.length / 4) * 4); t.set(u); vistas.push({ buffer: 0, byteOffset: pos, byteLength: u.length }); partes.push(t); pos += t.length; return vistas.length - 1 }
  const acc = dados.map(x => { const { sparse, byteOffset, ...a } = x.a; return { ...a, bufferView: guarda(x.d), count: x.d.length / x.c } })
  g.images?.forEach((im, i) => im.bufferView = guarda(imagens[i])); g.accessors = acc; g.bufferViews = vistas; g.buffers = [{ byteLength: pos }]
  let s = Buffer.from(JSON.stringify(g)); s = Buffer.concat([s, Buffer.alloc((4 - s.length % 4) % 4, 32)]); const c = Buffer.alloc(20), e = Buffer.alloc(8)
  c.write('glTF'); c.writeUInt32LE(2, 4); c.writeUInt32LE(28 + s.length + pos, 8); c.writeUInt32LE(s.length, 12); c.write('JSON', 16); e.writeUInt32LE(pos, 0); e.write('BIN\0', 4); writeFileSync(f, Buffer.concat([c, s, e, ...partes]))
}

/** Os índices de uma malha com menos triângulos. `livre` deixa fundir quinas vivas: de longe não se vê, e sem isso peça de metal não encolhe. */
function enxuga(idx, at, erro, livre) {
  if (!erro) return idx
  const pos = at.POSITION.d, n = pos.length / 3, nor = at.NORMAL.d, uv = at.TEXCOORD_0?.d, v = new Float32Array(n * 5), [a, b] = livre ? [.1, .2] : [.3, .6]
  for (let i = 0; i < n; i++) { v.set(nor.subarray(i * 3, i * 3 + 3), i * 5); if (uv) v.set(uv.subarray(i * 2, i * 2 + 2), i * 5 + 3) }
  const r = M.simplifyWithAttributes(idx, pos, 3, v, 5, [a, a, a, b, b], null, 0, erro / M.getScale(pos, 3), livre ? ['Permissive', 'Prune'] : [])[0]
  return r.length && r.length < idx.length ? r : idx
}

for (const nome of ['heroi', 'idolo', 'templo']) {
  const { g, dados, imagem } = abre(`${ent}/${nome}.glb`); if (g.asset.extras?.aliviado) { console.log(nome, 'já estava aliviado'); continue }
  const imagens = (g.images ?? []).map(i => imagem(i.bufferView)), novos = [], muda = new Map()
  const poe = (a, d, c) => { const { bufferView, byteOffset, sparse, min, max, ...r } = a; novos.push({ a: r, d, c }); return novos.length - 1 }
  const fica = i => { if (i == null) return i; if (!muda.has(i)) { novos.push({ a: dados[i].a, d: dados[i].d, c: dados[i].c }); muda.set(i, novos.length - 1) } return muda.get(i) }
  const conta = p => dados[p.indices].d.length / 3; let antes = 0, depois = 0
  /** Uma peça nova só com os vértices que estes índices usam, na ordem boa para a placa. */
  const peca = (p, idx) => {
    const [ordem, unicos] = E.reorderMesh(idx = new Uint32Array(idx), true, true), at = {}
    const filtra = i => { const { d, c, a } = dados[i], s = new d.constructor(unicos * c); for (let k = 0; k < ordem.length; k++) if (ordem[k] !== 0xffffffff) s.set(d.subarray(k * c, k * c + c), ordem[k] * c); return [a, s, c] }
    for (const [k, i] of Object.entries(p.attributes)) {
      at[k] = poe(...filtra(i)); if (k !== 'POSITION') continue
      const s = novos[at[k]].d, min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9]; s.forEach((x, j) => { min[j % 3] = Math.min(min[j % 3], x); max[j % 3] = Math.max(max[j % 3], x) }); Object.assign(novos[at[k]].a, { min, max })
    }
    const curto = unicos < 65536, r = { ...p, attributes: at, indices: poe({ componentType: curto ? 5123 : 5125, type: 'SCALAR' }, curto ? new Uint16Array(idx) : idx, 1) }
    if (p.targets) r.targets = p.targets.map(t => Object.fromEntries(Object.entries(t).map(([k, i]) => { const x = poe(...filtra(i)); if (k === 'POSITION') { const s = novos[x].d, min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9]; s.forEach((v, j) => { min[j % 3] = Math.min(min[j % 3], v); max[j % 3] = Math.max(max[j % 3], v) }); Object.assign(novos[x].a, { min, max }) } return [k, x] })))
    return r
  }
  const dono = {}; g.nodes.forEach((n, i) => { if (n.mesh != null) (dono[n.mesh] ??= []).push(i) })
  const malhas = g.meshes; g.meshes = []
  malhas.forEach((m, mi) => {
    const at = p => Object.fromEntries(Object.entries(p.attributes).map(([k, i]) => [k, dados[i]])), ind = p => new Uint32Array(dados[p.indices].d), vezes = dono[mi]?.length ?? 1
    antes += vezes * m.primitives.reduce((s, p) => s + conta(p), 0)
    if (nome === 'templo' && m.name.startsWith('T_') && m.primitives.reduce((s, p) => s + conta(p), 0) > 700) {
      const p = m.primitives[0], idx = ind(p), pos = dados[p.attributes.POSITION].d, cel = new Map(); if (m.primitives.length > 1 || dono[mi].length > 1) throw new Error('trecho com mais de uma peça')
      for (let i = 0; i < idx.length; i += 3) { const z = (pos[idx[i] * 3 + 2] + pos[idx[i + 1] * 3 + 2] + pos[idx[i + 2] * 3 + 2]) / 3, k = Math.floor(z / TRECHO); if (!cel.has(k)) cel.set(k, []); cel.get(k).push(idx[i], idx[i + 1], idx[i + 2]) }
      ;[...cel].sort((a, b) => a[0] - b[0]).forEach(([k, v], j) => { g.meshes.push({ ...m, name: j ? `${m.name}.${j}` : m.name, primitives: [peca(p, v)] }); const no = g.nodes[dono[mi][0]]; if (!j) no.mesh = g.meshes.length - 1; else { g.nodes.push({ ...no, name: `${no.name}.${j}`, mesh: g.meshes.length - 1 }); g.scenes[0].nodes.push(g.nodes.length - 1) } })
      depois += idx.length / 3; return
    }
    const regra = { heroi: HEROI, idolo: IDOLO }[nome], erro = p => nome === 'templo' ? .002 / MAIOR : regra[g.materials[p.material]?.name] ?? regra.padrao
    const base = m.primitives.map(p => m.name.startsWith('T_') ? ind(p) : enxuga(ind(p), at(p), erro(p), nome === 'templo')); depois += vezes * base.reduce((s, x) => s + x.length / 3, 0)
    g.meshes.push({ ...m, primitives: m.primitives.map((p, i) => peca(p, base[i])) }); dono[mi]?.forEach(n => g.nodes[n].mesh = g.meshes.length - 1)
    if (nome === 'templo' && !m.name.startsWith('T_')) LONGE.forEach((e, k) => g.meshes.push({ name: `${m.name}~${k + 1}`, primitives: m.primitives.map(p => peca(p, enxuga(ind(p), at(p), e / MAIOR, true))) }))
  })
  g.skins?.forEach(s => s.inverseBindMatrices = fica(s.inverseBindMatrices)); g.animations?.forEach(a => a.samplers.forEach(s => { s.input = fica(s.input); s.output = fica(s.output) }))
  // vidro que deixa ver através dele obriga a placa a copiar a tela inteira a cada quadro; o do lampião já é transparente de outro jeito
  g.materials.forEach(m => { delete m.extensions?.KHR_materials_transmission }); g.extensionsUsed = g.extensionsUsed?.filter(x => x !== 'KHR_materials_transmission')
  g.asset.extras = { ...g.asset.extras, aliviado: true }; fecha(`${sai}/${nome}.glb`, g, novos, imagens); console.log(nome, 'triângulos', antes, '->', depois, '| nós', g.nodes.length)
}
