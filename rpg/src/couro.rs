//! Pele contínua para bicho feito em código. O corpo é descrito por `Volume`s (ossos com carne em volta) e o `Couro` derrete
//! todos numa superfície só, que já sai com os pesos de cada osso: a junta dobra em vez de mostrar duas peças encostadas.
//!
//! Como funciona: cada volume sabe a que distância um ponto está dele. Misturando essas distâncias com uma emenda macia
//! dá um campo; a pele é onde ele vale zero. Uma grade de cubos acha esse lugar ("surface nets") e o gradiente dá a normal.
use bevy::asset::RenderAssetUsages;
use bevy::mesh::skinning::{SkinnedMesh, SkinnedMeshInverseBindposes};
use bevy::mesh::{Indices, PrimitiveTopology, VertexAttributeValues};
use bevy::camera::primitives::Aabb;
use bevy::camera::visibility::NoAutoAabb;
use bevy::prelude::*;
use bevy::tasks::ComputeTaskPool;

use crate::cena::acaso;

/// Como a pele é num pedaço do corpo.
#[derive(Clone, Copy, Debug)]
pub struct Tom {
    pub cor: Vec3,
    /// 0..1: quanto de fogo aparece por baixo
    pub brasa: f32,
    /// comprimento do pelo, em metros (0 = pele lisa)
    pub pelo: f32,
}

#[derive(Clone, Copy, Debug)]
pub struct Volume {
    pub osso: usize,
    pub a: Vec3,
    pub b: Vec3,
    pub ra: f32,
    pub rb: f32,
    /// largura em relação à altura: peito de lobo é fundo e estreito
    pub largo: f32,
    /// quão macia é a emenda com o resto, em metros
    pub emenda: f32,
    pub tom: Tom,
    /// em vez de somar carne, tira: órbita do olho, narina, boca
    pub cava: bool,
}

/// Unha, dente, bigode: um cone duro espetado na pele.
#[derive(Clone, Copy, Debug)]
pub struct Espinho {
    pub osso: usize,
    pub base: Vec3,
    pub ponta: Vec3,
    pub raio: f32,
    pub cor: Vec3,
    pub brasa: f32,
}

pub struct Couro {
    pub volumes: Vec<Volume>,
    pub espinhos: Vec<Espinho>,
    /// lado do cubo da grade
    pub grao: f32,
}

/// Orelha: uma concha fina de varetas em leque, com o lado de dentro cavado. Na pontuda todas se juntam na ponta; na redonda
/// cada uma acaba num arco.
pub struct Concha {
    pub osso: usize,
    /// a base, do lado do meio da cabeça e do lado de fora
    pub dentro: Vec3,
    pub fora: Vec3,
    pub ponta: Vec3,
    pub redonda: f32,
    /// raio das varetas
    pub grosso: f32,
    /// para onde a concha abre; zero não cava
    pub frente: Vec3,
    pub tom: Tom,
    pub miolo: Tom,
}

impl Concha {
    pub fn volumes(&self) -> Vec<Volume> {
        let meio = self.dentro.lerp(self.fora, 0.5);
        let (lado, alto) = ((self.fora - self.dentro) * 0.62, self.ponta - meio);
        let vareta = |t: f32| {
            let q = t * 2.0 - 1.0;
            (self.dentro.lerp(self.fora, t), self.ponta.lerp(self.ponta + lado * q - alto * 0.42 * q * q, self.redonda))
        };
        let g = self.grosso;
        // na redonda as varetas acabam separadas: precisa de mais para o arco não virar serra
        let n = 5 + (6.0 * self.redonda) as usize;
        let mut v: Vec<Volume> = (0..=n).map(|i| { let (a, b) = vareta(i as f32 / n as f32); Volume::novo(self.osso, a, b, g, g * (0.48 + 0.42 * self.redonda), self.tom).emenda(g * 1.45) }).collect();
        if self.frente != Vec3::ZERO {
            let f = self.frente * g * 1.26;
            v.extend((0..4).map(|i| { let (a, b) = vareta(0.22 + 0.56 * i as f32 / 3.0); Volume::novo(self.osso, a.lerp(b, 0.06) + f, a.lerp(b, 0.82) + f * 0.80, g * 1.03, g * (0.58 + 0.26 * self.redonda), self.miolo).emenda(g * 0.65).cava() }));
        }
        v
    }
}

struct Ponto {
    p: Vec3,
    n: Vec3,
    ossos: [u16; 4],
    pesos: [f32; 4],
    tom: Tom,
    /// para onde o pelo deita
    fluxo: Vec3,
}

impl Volume {
    pub fn novo(osso: usize, a: Vec3, b: Vec3, ra: f32, rb: f32, tom: Tom) -> Self {
        Self { osso, a, b, ra, rb, largo: 1.0, emenda: 0.03, tom, cava: false }
    }
    pub fn largo(self, largo: f32) -> Self {
        Self { largo, ..self }
    }
    pub fn emenda(self, emenda: f32) -> Self {
        Self { emenda, ..self }
    }
    pub fn cava(self) -> Self {
        Self { cava: true, ..self }
    }
    fn dist(&self, p: Vec3) -> f32 {
        // achatar o espaço em volta do eixo do volume achata a carne
        let meio = (self.a.x + self.b.x) * 0.5;
        let q = Vec3::new(meio + (p.x - meio) / self.largo, p.y, p.z);
        let ab = self.b - self.a;
        let t = ((q - self.a).dot(ab) / ab.length_squared().max(1e-9)).clamp(0.0, 1.0);
        (q.distance(self.a + ab * t) - (self.ra + (self.rb - self.ra) * t)) * self.largo.min(1.0)
    }
}

fn junta(a: f32, b: f32, k: f32) -> f32 {
    let h = (k - (a - b).abs()).max(0.0) / k;
    a.min(b) - h * h * k * 0.25
}

impl Couro {
    fn campo(&self, p: Vec3) -> f32 {
        let mut d = 1e3f32;
        for v in &self.volumes {
            // longe demais para influir na emenda
            let x = v.dist(p);
            d = if v.cava { -junta(-d, x, v.emenda) } else { junta(d, x, v.emenda) };
        }
        d
    }
    fn normal(&self, p: Vec3) -> Vec3 {
        let e = self.grao * 0.25;
        let g = |d: Vec3| self.campo(p + d * e) - self.campo(p - d * e);
        Vec3::new(g(Vec3::X), g(Vec3::Y), g(Vec3::Z)).normalize_or(Vec3::Y)
    }
    fn ponto(&self, mut p: Vec3) -> Ponto {
        let mut n = self.normal(p);
        for _ in 0..2 {
            p -= n * self.campo(p);
            n = self.normal(p);
        }
        // cada osso puxa conforme a distância da pele até a carne dele
        let mut por: Vec<(usize, f32)> = vec![];
        let (mut cor, mut brasa, mut pelo, mut fluxo, mut soma) = (Vec3::ZERO, 0.0, 0.0, Vec3::ZERO, 0.0);
        // a cor de um pedaço vaza para o vizinho; em malha fina vaza menos, senão a pálpebra pinta o rosto todo
        let mancha = (self.grao * 1.5).min(0.012);
        for v in self.volumes.iter() {
            let d = v.dist(p).abs();
            if !v.cava {
                let w = (-d / (v.emenda * 0.55)).exp();
                match por.iter_mut().find(|x| x.0 == v.osso) {
                    Some(x) => x.1 = x.1.max(w),
                    None => por.push((v.osso, w)),
                }
            }
            let w = (-d / mancha).exp();
            cor += v.tom.cor * w;
            brasa += v.tom.brasa * w;
            pelo += v.tom.pelo * w;
            fluxo += (v.b - v.a).normalize_or_zero() * w;
            soma += w;
        }
        por.sort_by(|a, b| b.1.total_cmp(&a.1));
        por.truncate(4);
        let total: f32 = por.iter().map(|x| x.1).sum::<f32>().max(1e-9);
        let mut x = Ponto { p, n, ossos: [0; 4], pesos: [0.0; 4], tom: Tom { cor: cor / soma.max(1e-9), brasa: brasa / soma.max(1e-9), pelo: pelo / soma.max(1e-9) }, fluxo: fluxo.normalize_or(Vec3::NEG_Z) };
        for (i, (o, w)) in por.into_iter().enumerate() {
            x.ossos[i] = o as u16;
            x.pesos[i] = w / total;
        }
        x
    }

    fn superficie(&self) -> (Vec<Ponto>, Vec<u32>) {
        let (mut lo, mut hi) = (Vec3::MAX, Vec3::MIN);
        for v in self.volumes.iter().filter(|v| !v.cava) {
            let r = Vec3::splat(v.ra.max(v.rb) * v.largo.max(1.0) + self.grao * 2.0);
            lo = lo.min(v.a - r).min(v.b - r);
            hi = hi.max(v.a + r).max(v.b + r);
        }
        let n = ((hi - lo) / self.grao).ceil().as_uvec3() + UVec3::ONE;
        let onde = |x: u32, y: u32, z: u32| lo + Vec3::new(x as f32, y as f32, z as f32) * self.grao;
        let i = |x: u32, y: u32, z: u32| (x + n.x * (y + n.y * z)) as usize;
        let mut c = vec![0.0f32; (n.x * n.y * n.z) as usize];
        // a maior parte da grade está longe da pele: blocos inteiros se resolvem com uma conta só
        const B: u32 = 5;
        for z in (0..n.z).step_by(B as usize) {
            for y in (0..n.y).step_by(B as usize) {
                for x in (0..n.x).step_by(B as usize) {
                    let meio = self.campo(onde(x, y, z) + Vec3::splat((B - 1) as f32 * 0.5 * self.grao));
                    let longe = meio.abs() > B as f32 * self.grao * 1.6;
                    for k in z..(z + B).min(n.z) {
                        for j in y..(y + B).min(n.y) {
                            for h in x..(x + B).min(n.x) {
                                c[i(h, j, k)] = if longe { meio } else { self.campo(onde(h, j, k)) };
                            }
                        }
                    }
                }
            }
        }
        // um ponto por cubo cortado pela pele, no meio dos cortes das arestas
        let mut qual = vec![u32::MAX; c.len()];
        let (mut pts, mut idx) = (vec![], vec![]);
        for z in 0..n.z - 1 {
            for y in 0..n.y - 1 {
                for x in 0..n.x - 1 {
                    let (mut s, mut k) = (Vec3::ZERO, 0.0);
                    for q in 0..8u32 {
                        for eixo in 0..3 {
                            if q >> eixo & 1 == 1 {
                                continue;
                            }
                            let r = q | 1 << eixo;
                            let em = |q: u32| (x + (q & 1), y + (q >> 1 & 1), z + (q >> 2 & 1));
                            let ((a, b, d), (e, f, g)) = (em(q), em(r));
                            let (u, v) = (c[i(a, b, d)], c[i(e, f, g)]);
                            if (u < 0.0) != (v < 0.0) {
                                s += onde(a, b, d).lerp(onde(e, f, g), u / (u - v));
                                k += 1.0;
                            }
                        }
                    }
                    if k > 0.0 {
                        qual[i(x, y, z)] = pts.len() as u32;
                        pts.push(self.ponto(s / k));
                    }
                }
            }
        }
        // cada aresta cortada liga os quatro cubos em volta dela
        for z in 1..n.z - 1 {
            for y in 1..n.y - 1 {
                for x in 1..n.x - 1 {
                    let u = c[i(x, y, z)];
                    for (v, q) in [
                        (c[i(x + 1, y, z)], [i(x, y - 1, z - 1), i(x, y, z - 1), i(x, y, z), i(x, y - 1, z)]),
                        (c[i(x, y + 1, z)], [i(x - 1, y, z - 1), i(x - 1, y, z), i(x, y, z), i(x, y, z - 1)]),
                        (c[i(x, y, z + 1)], [i(x - 1, y - 1, z), i(x, y - 1, z), i(x, y, z), i(x - 1, y, z)]),
                    ] {
                        if (u < 0.0) == (v < 0.0) {
                            continue;
                        }
                        let q = q.map(|k| qual[k]);
                        if q.contains(&u32::MAX) {
                            continue;
                        }
                        idx.extend(if u < 0.0 { [q[0], q[1], q[2], q[0], q[2], q[3]] } else { [q[0], q[2], q[1], q[0], q[3], q[2]] });
                    }
                }
            }
        }
        (pts, idx)
    }

    /// O bicho em três versões, da mais peluda para a mais simples (`distancia.rs` escolhe). `densidade`: tufos por metro quadrado
    /// de pele. `largo`: largura do tufo em relação ao comprimento.
    pub fn malhas(&self, densidade: f32, largo: f32, semente: f32) -> [Mesh; 3] {
        let pele = self.superficie();
        std::array::from_fn(|i| self.malha(&pele, densidade, largo, semente, &PELAGENS[i]))
    }

    fn malha(&self, (pts, faces): &(Vec<Ponto>, Vec<u32>), densidade: f32, largo: f32, semente: f32, jeito: &Pelagem) -> Mesh {
        let mut idx = faces.clone();
        let (densidade, largo) = (densidade * jeito.quantos, largo * jeito.largo);
        let (mut pos, mut nor, mut cor, mut ossos, mut pesos) = (vec![], vec![], vec![], vec![], vec![]);
        let mut espinhos: Vec<u32> = vec![];
        let mut poe = |p: Vec3, n: Vec3, c: Vec3, brasa: f32, de: &Ponto| {
            pos.push(p.to_array());
            nor.push(n.normalize_or(Vec3::Y).to_array());
            cor.push([c.x, c.y, c.z, 1.0 - brasa]);
            ossos.push(de.ossos);
            pesos.push(de.pesos);
            pos.len() as u32 - 1
        };
        for x in pts {
            // embaixo do pelo é escuro: só se vê pelas frestas
            let k = if x.tom.pelo > 0.004 { jeito.pele } else { 1.0 };
            poe(x.p, x.n, x.tom.cor * k, x.tom.brasa, x);
        }
        for x in &self.espinhos {
            let (eixo, comp) = (x.ponta - x.base).normalize_and_length();
            let (a, b) = eixo.any_orthonormal_pair();
            let de = Ponto { p: x.base, n: eixo, ossos: [x.osso as u16, 0, 0, 0], pesos: [1.0, 0.0, 0.0, 0.0], tom: Tom { cor: x.cor, brasa: x.brasa, pelo: 0.0 }, fluxo: eixo };
            let ponta = poe(x.ponta, eixo, x.cor, x.brasa, &de);
            let roda: Vec<u32> = (0..6).map(|k| { let g = k as f32 / 6.0 * std::f32::consts::TAU; let d = a * g.cos() + b * g.sin(); poe(x.base - eixo * comp * 0.15 + d * x.raio, d, x.cor * 0.7, x.brasa, &de) }).collect();
            espinhos.extend((0..6).flat_map(|k| [roda[k], roda[(k + 1) % 6], ponta]));
        }
        let mut sobra = 0.0;
        let faces = idx.len() / 3;
        for f in 0..faces {
            let t = [0, 1, 2].map(|k| &pts[idx[f * 3 + k] as usize]);
            let area = (t[1].p - t[0].p).cross(t[2].p - t[0].p).length() * 0.5;
            // pelo comprido dá o contorno do bicho (rabo, crina): na versão simples ele rareia menos
            let peso = if jeito.pontos == 7 { 1.0 } else { ((t[0].tom.pelo + t[1].tom.pelo + t[2].tom.pelo) / 0.105).clamp(0.7, 2.2) };
            sobra += area * densidade * peso;
            while sobra > 0.0 {
                sobra -= 1.0;
                let muda = f as f32 * 0.713 + sobra * 91.7 + semente;
                let s = |k: f32| acaso(muda + k);
                let (mut u, mut v) = (s(0.1), s(0.2));
                if u + v > 1.0 {
                    (u, v) = (1.0 - u, 1.0 - v);
                }
                let w = 1.0 - u - v;
                let comp = (t[0].tom.pelo * w + t[1].tom.pelo * u + t[2].tom.pelo * v) * (0.6 + 0.9 * s(0.3).powi(2));
                if comp < 0.004 {
                    continue;
                }
                let p = t[0].p * w + t[1].p * u + t[2].p * v;
                let n = (t[0].n * w + t[1].n * u + t[2].n * v).normalize_or(Vec3::Y);
                let c = (t[0].tom.cor * w + t[1].tom.cor * u + t[2].tom.cor * v) * (0.80 + 0.34 * s(0.4));
                let fogo = t[0].tom.brasa * w + t[1].tom.brasa * u + t[2].tom.brasa * v;
                // deita na direção do corpo, com um pouco de peso e um pouco de desalinho
                let torto = Vec3::new(s(0.5) - 0.5, s(0.6) - 0.5, s(0.7) - 0.5) * 0.45;
                // na ponta de um volume (o peito, visto de frente) a direção do corpo sai da pele: ali o pelo só cai
                let de_ponta = n.dot(t[0].fluxo).powi(2);
                let cai = t[0].fluxo * (1.0 - de_ponta) + Vec3::NEG_Y * (0.35 + 0.9 * de_ponta) + torto;
                let cai = (cai - n * cai.dot(n)).normalize_or(Vec3::NEG_Y);
                let larg = comp * largo * (0.8 + 0.5 * s(0.8));
                // tufo chato e curvo: duas fileiras de base larga e uma ponta. A luz bate nele como se fosse o corpo
                let lado = n.cross(cai);
                let (e1, e2) = ((n * 0.62 + cai * 0.78).normalize(), (n * 0.12 + cai).normalize());
                let meio = p + e1 * comp * 0.48;
                let fim = meio + e2 * comp * 0.58;
                let raiz = p - n * comp * 0.05;
                if jeito.pontos < 7 {
                    // de longe um tufo é uma lasca: raiz larga, às vezes uma dobra no meio, e a ponta
                    let (a, b) = (poe(raiz - lado * larg, n, c * jeito.pele, fogo, t[0]), poe(raiz + lado * larg, n, c * jeito.pele, fogo, t[0]));
                    if jeito.pontos == 3 {
                        let q = poe(fim, n, c * 1.05, 0.0, t[0]);
                        idx.extend([a, q, b]);
                    } else {
                        let (d, e) = (poe(meio - lado * larg * 0.72, n, c * 0.85, fogo * 0.26, t[0]), poe(meio + lado * larg * 0.72, n, c * 0.85, fogo * 0.26, t[0]));
                        let q = poe(fim, n + cai * 0.25, c * 1.18, 0.0, t[0]);
                        idx.extend([a, d, b, b, d, e, d, q, e]);
                    }
                    continue;
                }
                let q = [
                    poe(raiz - lado * larg, n - lado * 0.45, c * 0.34, fogo, t[0]),
                    poe(raiz + n * larg * 0.5, n, c * 0.42, fogo, t[0]),
                    poe(raiz + lado * larg, n + lado * 0.45, c * 0.34, fogo, t[0]),
                    poe(meio - lado * larg * 0.72, n - lado * 0.5, c * 0.78, fogo * 0.30, t[0]),
                    poe(meio + e1.cross(lado) * -larg * 0.35, n, c * 0.92, fogo * 0.22, t[0]),
                    poe(meio + lado * larg * 0.72, n + lado * 0.5, c * 0.78, fogo * 0.30, t[0]),
                    poe(fim, n + cai * 0.25, c * 1.22, 0.0, t[0]),
                ];
                for (a, b, c, d) in [(0, 1, 3, 4), (1, 2, 4, 5)] {
                    idx.extend([q[a], q[c], q[b], q[b], q[c], q[d]]);
                }
                idx.extend([q[3], q[6], q[4], q[4], q[6], q[5]]);
            }
        }
        idx.extend(espinhos);
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; pos.len()])
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, pos)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, nor)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, cor)
            .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_INDEX, VertexAttributeValues::Uint16x4(ossos))
            .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT, pesos)
            .with_inserted_indices(Indices::U32(idx))
    }
}

/// Como o pelo muda com a distância. Um tufo tem uns 5 mm de largura: a quatro metros já é menor que um ponto da tela, e a placa
/// gastaria o mesmo que gasta de perto. Menos tufos e mais largos cobrem a mesma pele.
struct Pelagem {
    quantos: f32,
    largo: f32,
    /// vértices por tufo
    pontos: u8,
    /// quão clara é a pele por baixo: quanto menos pelo, mais ela aparece
    pele: f32,
}

const PELAGENS: [Pelagem; 3] = [Pelagem { quantos: 1.0, largo: 1.0, pontos: 7, pele: 0.42 }, Pelagem { quantos: 0.28, largo: 2.0, pontos: 5, pele: 0.52 }, Pelagem { quantos: 0.08, largo: 3.4, pontos: 3, pele: 0.74 }];

/// Esqueleto de um bicho: onde cada osso fica parado e em quem ele se prende.
pub struct Osso {
    /// None: preso na raiz do bicho
    pub pai: Option<usize>,
    /// no espaço do bicho
    pub onde: Transform,
}

/// Matrizes que levam a pele da pose de descanso para o espaço de cada osso.
pub fn descanso(ossos: &[Osso]) -> SkinnedMeshInverseBindposes {
    ossos.iter().map(|o| o.onde.to_matrix().inverse()).collect::<Vec<_>>().into()
}

/// Cria as entidades dos ossos dentro de `dono`, na pose de descanso.
pub fn arma(cmd: &mut Commands, dono: Entity, ossos: &[Osso]) -> Vec<Entity> {
    let mut v: Vec<Entity> = vec![];
    for o in ossos {
        let (pai, local) = match o.pai {
            Some(p) => (v[p], Transform::from_matrix(ossos[p].onde.to_matrix().inverse() * o.onde.to_matrix())),
            None => (dono, o.onde),
        };
        v.push(cmd.spawn((local, Visibility::default(), ChildOf(pai))).id());
    }
    v
}

/// O que a entidade da pele precisa ter. Ela não some quando o osso sai do lugar: a caixa dela é a do descanso.
/// Uma parte do corpo. `alcance`: a caixa, em volta da raiz do bicho, de onde o corpo não sai em movimento nenhum. Quem está fora da
/// câmera não é desenhado, e o Bevy não tem como adivinhar essa caixa: quem mexe os ossos somos nós.
pub fn pele(malha: &[Handle<Mesh>; 3], bind: Handle<SkinnedMeshInverseBindposes>, ossos: Vec<Entity>, alcance: f32) -> impl Bundle {
    let caixa = Aabb::from_min_max(Vec3::new(-alcance, -alcance * 0.5, -alcance), Vec3::splat(alcance));
    (crate::distancia::Peca::bicho(malha, alcance), SkinnedMesh { inverse_bindposes: bind, joints: ossos }, caixa, NoAutoAabb, Transform::default())
}

/// Fabrica os couros de vários bichos ao mesmo tempo, um em cada núcleo do processador. São centenas de milhares de fios.
pub fn curte(malhas: &mut Assets<Mesh>, couros: Vec<(Couro, [f32; 3])>) -> std::vec::IntoIter<[Handle<Mesh>; 3]> {
    let feitas = ComputeTaskPool::get().scope(|s| couros.iter().for_each(|(c, [densidade, largo, semente])| s.spawn(async move { c.malhas(*densidade, *largo, *semente) })));
    feitas.into_iter().map(|m| m.map(|m| malhas.add(m))).collect::<Vec<_>>().into_iter()
}

#[cfg(test)]
mod testes {
    use super::*;

    fn bicho() -> Couro {
        let t = Tom { cor: Vec3::ONE, brasa: 0.0, pelo: 0.0 };
        Couro {
            grao: 0.02,
            espinhos: vec![],
            volumes: vec![
                Volume::novo(0, Vec3::ZERO, Vec3::Z * 0.4, 0.12, 0.09, t).largo(0.8),
                Volume::novo(1, Vec3::new(0.0, 0.0, 0.4), Vec3::new(0.0, 0.2, 0.6), 0.07, 0.05, t),
                Volume::novo(1, Vec3::new(0.0, 0.2, 0.68), Vec3::new(0.0, 0.2, 0.7), 0.03, 0.03, t).cava(),
            ],
        }
    }

    #[test]
    fn a_pele_e_fechada_e_vira_para_fora() {
        let (p, i) = bicho().superficie();
        assert!(p.len() > 300);
        // cada aresta aparece uma vez em cada sentido: não há furo nem face solta
        let mut arestas = std::collections::HashMap::new();
        for t in i.chunks_exact(3) {
            for k in 0..3 {
                *arestas.entry((t[k], t[(k + 1) % 3])).or_insert(0) += 1;
            }
        }
        assert!(arestas.iter().all(|((a, b), n)| *n == 1 && arestas.get(&(*b, *a)) == Some(&1)));
        let volume: f32 = i.chunks_exact(3).map(|t| { let [a, b, c] = [t[0], t[1], t[2]].map(|k| p[k as usize].p); a.dot(b.cross(c)) / 6.0 }).sum();
        assert!(volume > 0.01, "{volume}");
        let certas = i.chunks_exact(3).filter(|t| { let [a, b, c] = [t[0], t[1], t[2]].map(|k| &p[k as usize]); (b.p - a.p).cross(c.p - a.p).dot(a.n) >= 0.0 }).count();
        assert!(certas * 100 > i.len() / 3 * 97);
    }

    /// Pelo do avesso só aparece na silhueta: visto de frente, o bicho fica careca.
    #[test]
    fn o_pelo_vira_para_fora() {
        let mut c = bicho();
        c.volumes.iter_mut().for_each(|v| v.tom.pelo = 0.03);
        let careca = c.superficie().1.len();
        for (m, pouco) in c.malhas(4000.0, 0.2, 0.5).iter().zip([3000, 500, 40]) {
        let p = m.attribute(Mesh::ATTRIBUTE_POSITION).unwrap().as_float3().unwrap();
        let n = m.attribute(Mesh::ATTRIBUTE_NORMAL).unwrap().as_float3().unwrap();
        let i: Vec<usize> = m.indices().unwrap().iter().skip(careca).collect();
        assert!(i.len() > pouco, "{} de {pouco}", i.len());
        let certas = i.chunks_exact(3).filter(|t| { let [a, b, c] = [t[0], t[1], t[2]].map(|k| Vec3::from(p[k])); (b - a).cross(c - a).dot(Vec3::from(n[t[1]])) > 0.0 }).count();
        assert!(certas * 100 > i.len() / 3 * 95, "{certas} de {}", i.len() / 3);
        }
    }

    #[test]
    fn cada_versao_pesa_bem_menos_que_a_anterior() {
        let mut c = bicho();
        c.volumes.iter_mut().for_each(|v| v.tom.pelo = 0.03);
        let careca = c.superficie().0.len();
        let n = c.malhas(20000.0, 0.2, 0.5).map(|m| m.count_vertices() - careca);
        assert!(n[1] * 4 < n[0] && n[2] * 5 < n[1], "{n:?}");
    }

    #[test]
    fn a_junta_divide_o_peso_entre_os_dois_ossos() {
        let (p, _) = bicho().superficie();
        assert!(p.iter().all(|x| (x.pesos.iter().sum::<f32>() - 1.0).abs() < 1e-3));
        let na_junta = p.iter().filter(|x| x.pesos[0] < 0.8).count();
        assert!(na_junta > 10 && na_junta < p.len() / 2, "{na_junta} de {}", p.len());
        // a ponta de trás é só do primeiro osso
        assert!(p.iter().filter(|x| x.p.z < -0.05).all(|x| x.ossos[0] == 0 && x.pesos[0] > 0.95));
    }
}
