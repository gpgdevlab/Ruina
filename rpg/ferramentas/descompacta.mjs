// Desfaz a compressão meshopt dos movimentos do Mesh2Motion: node descompacta.mjs entrada/ saida/   (npm i meshoptimizer)
import { MeshoptDecoder } from 'meshoptimizer/decoder'
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from 'fs'
const [ent, sai] = process.argv.slice(2); mkdirSync(sai, { recursive: true }); await MeshoptDecoder.ready
for (const f of readdirSync(ent).filter(f => f.endsWith('.glb'))) {
  const b = readFileSync(`${ent}/${f}`), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n), partes = []; let pos = 0
  for (const v of j.bufferViews) {
    const x = v.extensions?.EXT_meshopt_compression; let d
    if (x) { d = new Uint8Array(x.count * x.byteStride); MeshoptDecoder.decodeGltfBuffer(d, x.count, x.byteStride, bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), x.mode, x.filter); v.byteStride = x.byteStride } else d = bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength)
    const t = Buffer.alloc(Math.ceil(d.length / 4) * 4); t.set(d); delete v.extensions; v.buffer = 0; v.byteOffset = pos; v.byteLength = d.length; pos += t.length; partes.push(t)
  }
  j.buffers = [{ byteLength: pos }]; delete j.extensionsUsed; delete j.extensionsRequired; let s = Buffer.from(JSON.stringify(j)); s = Buffer.concat([s, Buffer.alloc((4 - s.length % 4) % 4, 32)])
  const c = Buffer.alloc(20), e = Buffer.alloc(8); c.write('glTF'); c.writeUInt32LE(2, 4); c.writeUInt32LE(28 + s.length + pos, 8); c.writeUInt32LE(s.length, 12); c.write('JSON', 16); e.writeUInt32LE(pos, 0); e.write('BIN\0', 4); writeFileSync(`${sai}/${f}`, Buffer.concat([c, s, e, ...partes]))
}
