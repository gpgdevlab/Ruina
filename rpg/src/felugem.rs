//! O corpo do felugem: um gato de fuligem com seis patas finas, olhos grandes, língua comprida e escova de chaminé no rabo.
//!
//! Nada aqui decide nada. Lê o que `bicho.rs` resolveu e desenha. A malha é feita em código, então cada um nasce com o seu
//! pelo, e não existe animação gravada: cada pata planta no chão e só levanta quando o corpo já foi longe demais dela.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;

use crate::bicho::{Acao, Bicho};
use crate::camera::suave;
use crate::cena::acaso;
use crate::comando::Fase;
use crate::fisica::Andador;
use crate::materia::{Materia, Regras};
use crate::som::Voz;

/// quantos corpos diferentes existem; mais que isso ninguém nota
const FEITIOS: usize = 7;
const COXA: f32 = 0.105;
const CANELA: f32 = 0.120;
/// altura do meio do corpo, em pé
const EM_PE: f32 = 0.215;
/// no espaço do corpo: onde a cabeça gira
const PESCOCO: Vec3 = Vec3::new(0.0, 0.045, 0.120);
/// no espaço da cabeça
const BOCA: Vec3 = Vec3::new(0.0, -0.036, 0.082);
/// o rabo é uma corrente
const GOMOS: usize = 6;
const GOMO: f32 = 0.048;

#[derive(Resource)]
struct Pecas {
    corpos: Vec<Handle<Mesh>>,
    cabecas: Vec<Handle<Mesh>>,
    bochecha: Handle<Mesh>,
    bigodes: Handle<Mesh>,
    orelha: Handle<Mesh>,
    dentro: Handle<Mesh>,
    coxa: Handle<Mesh>,
    canela: Handle<Mesh>,
    olho: Handle<Mesh>,
    brilho: Handle<Mesh>,
    focinho: Handle<Mesh>,
    pupila: Handle<Mesh>,
    palpebra: Handle<Mesh>,
    lingua: Handle<Mesh>,
    gomo: Handle<Mesh>,
    escova: Handle<Mesh>,
    pele: Handle<StandardMaterial>,
    vidro: Handle<StandardMaterial>,
    preto: Handle<StandardMaterial>,
    rosa: Handle<StandardMaterial>,
    luz: Handle<StandardMaterial>,
    osso: Handle<StandardMaterial>,
    risco: Handle<StandardMaterial>,
}

/// Uma pata: onde está plantada e, se estiver no ar, de onde saiu e para onde vai.
#[derive(Clone, Copy, Default)]
struct Pata {
    chao: Vec3,
    de: Vec3,
    para: Vec3,
    /// 1 = plantada
    k: f32,
}

/// Valor que persegue outro com inércia: é o que dá balanço a orelha, rabo e corpo.
#[derive(Clone, Copy, Default)]
struct Mola {
    x: f32,
    v: f32,
}

impl Mola {
    fn vai(&mut self, alvo: f32, dura: f32, freio: f32, dt: f32) -> f32 {
        // em passos pequenos: com o quadro longo, mola dura explode
        let n = (dt / 0.008).ceil().max(1.0);
        for _ in 0..n as usize {
            self.v += ((alvo - self.x) * dura - self.v * freio) * dt / n;
            self.x += self.v * dt / n;
        }
        self.x
    }
}

#[derive(Component)]
pub struct Esqueleto {
    tronco: Entity,
    cabeca: Entity,
    olhos: [Entity; 2],
    pupilas: [Entity; 2],
    palpebras: [Entity; 2],
    orelhas: [Entity; 2],
    lingua: Entity,
    rabo: [Entity; GOMOS],
    coxas: [Entity; 6],
    canelas: [Entity; 6],
    pelo: Handle<StandardMaterial>,
    patas: [Pata; 6],
    altura: Mola,
    tomba: Mola,
    empina: Mola,
    inclina: Mola,
    orelha: Mola,
    abana: Mola,
    aperta: Mola,
    arrepia: Mola,
    ergue: Mola,
    /// há quantos segundos não anda: gato parado senta
    parado: f32,
    pisca: f32,
    soluco: f32,
    /// a língua estava para fora no quadro passado?
    lambia: bool,
    olhar: Vec2,
    cor: Vec3,
    antes: Vec3,
    perna: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, (monta, move_corpo, pinta).chain().in_set(Fase::Mostrar));
}

/// Junta triângulos com cor por vértice.
#[derive(Default)]
struct Molde {
    pos: Vec<[f32; 3]>,
    nor: Vec<[f32; 3]>,
    cor: Vec<[f32; 4]>,
    idx: Vec<u32>,
}

impl Molde {
    fn v(&mut self, p: Vec3, n: Vec3, c: f32) -> u32 {
        self.pos.push(p.to_array());
        self.nor.push(n.normalize_or(Vec3::Y).to_array());
        self.cor.push([c, c, c, 1.0]);
        self.pos.len() as u32 - 1
    }
    fn malha(self) -> Mesh {
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; self.pos.len()])
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.pos)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.nor)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.cor)
            .with_inserted_indices(Indices::U32(self.idx))
    }
    /// Torno: perfil (altura, raio) girado em volta de Y.
    fn torno(mut self, perfil: &[(f32, f32)], lados: usize, cor: f32) -> Self {
        let ini = self.pos.len() as u32;
        for (i, &(y, r)) in perfil.iter().enumerate() {
            let (a, b) = (perfil[i.saturating_sub(1)], perfil[(i + 1).min(perfil.len() - 1)]);
            let n = Vec2::new(b.0 - a.0, a.1 - b.1).normalize_or(Vec2::X);
            for k in 0..lados {
                let g = k as f32 / lados as f32 * TAU;
                self.v(Vec3::new(g.cos() * r, y, g.sin() * r), Vec3::new(g.cos() * n.x, n.y, g.sin() * n.x), cor);
            }
        }
        let l = lados as u32;
        for i in 0..perfil.len() as u32 - 1 {
            for k in 0..l {
                let (a, b) = (ini + i * l + k, ini + i * l + (k + 1) % l);
                self.idx.extend([a, a + l, b, b, a + l, b + l]);
            }
        }
        self
    }
    /// Um tufo de pelo: pirâmide torta de três lados. A luz bate nele como se fosse a bola inteira, senão vira ouriço.
    fn tufo(&mut self, base: Vec3, normal: Vec3, cai: Vec3, comp: f32, larg: f32, claro: f32) {
        let eixo = (normal + cai * 0.45).normalize_or(normal);
        let ponta = (normal * 0.55 + cai).normalize_or(eixo);
        let lado = eixo.any_orthonormal_vector();
        let outro = eixo.cross(lado);
        let (meio, fim) = (base + eixo * comp * 0.5, base + eixo * comp * 0.5 + ponta * comp * 0.55);
        let mut v = [0u32; 6];
        for k in 0..3 {
            let g = k as f32 / 3.0 * TAU;
            let d = lado * g.cos() + outro * g.sin();
            v[k] = self.v(base + d * larg, normal + d * 0.22, claro * 0.38);
            v[k + 3] = self.v(meio + d * larg * 0.62, normal + d * 0.22, claro * 0.72);
        }
        let p = self.v(fim, normal + ponta * 0.3, claro * 1.15);
        for k in 0..3 {
            let j = (k + 1) % 3;
            self.idx.extend([v[k], v[j], v[k + 3], v[j], v[j + 3], v[k + 3], v[k + 3], v[j + 3], p]);
        }
    }
}

/// Bola de pelo. `raios`: meio-tamanhos. `cara`: onde o pelo fica curto para os olhos aparecerem.
fn bola(raios: Vec3, tufos: usize, comp: (f32, f32), larg: f32, claro: f32, cara: bool, semente: f32) -> Mesh {
    let mut m = Molde::default();
    // o miolo tapa os vãos entre os tufos
    let perfil: Vec<(f32, f32)> = (0..=10).map(|i| (-(i as f32 / 10.0 * PI).cos() * 0.94, (i as f32 / 10.0 * PI).sin() * 0.94 + 0.001)).collect();
    m = m.torno(&perfil, 16, 0.4 * claro);
    m.pos.iter_mut().for_each(|p| *p = (Vec3::from_array(*p) * raios).to_array());
    let frente = Vec3::new(0.0, 0.16, 1.0).normalize();
    for i in 0..tufos {
        // espiral de Fibonacci: espalha pontos na esfera sem amontoar nos polos
        let y = 1.0 - 2.0 * (i as f32 + 0.5) / tufos as f32;
        let g = i as f32 * 2.399_963 + semente;
        let r = (1.0 - y * y).sqrt();
        let n = Vec3::new(g.cos() * r, y, g.sin() * r);
        let s = |k: f32| acaso(i as f32 * 1.93 + semente * 7.1 + k);
        let rosto = if cara { ((n.dot(frente) - 0.58) / 0.22).clamp(0.0, 1.0) } else { 0.0 };
        // penteado para trás e para baixo; no rosto, abre em volta dos olhos
        let vento = Vec3::new(s(0.1) - 0.5, -0.45 + 0.5 * (s(0.2) - 0.5), -0.9);
        let abre = n - frente * n.dot(frente);
        let cai = vento.lerp(abre.normalize_or(vento) * 1.2, rosto);
        let cai = cai - n * cai.dot(n).max(0.0);
        let c = (comp.0 + (comp.1 - comp.0) * s(0.3).powi(2)) * (1.0 - 0.72 * rosto);
        m.tufo(n * raios * 0.92, (n / raios).normalize(), cai, c, larg * (0.8 + 0.5 * s(0.4)), (0.78 + 0.34 * s(0.5)) * claro);
    }
    m.malha()
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let s = |i: usize, k: f32| acaso(i as f32 * 2.7 + k);
    let corpos = (0..FEITIOS)
        .map(|i| {
            let raios = Vec3::new(0.102 + 0.018 * s(i, 0.1), 0.094 + 0.020 * s(i, 0.2), 0.155 + 0.022 * s(i, 0.3));
            malhas.add(bola(raios, 950, (0.032, 0.080 + 0.040 * s(i, 0.4)), 0.0118, 1.0, false, i as f32 * 3.3))
        })
        .collect();
    let cabecas = (0..FEITIOS)
        .map(|i| malhas.add(bola(Vec3::new(0.100 + 0.010 * s(i, 0.5), 0.086 + 0.006 * s(i, 0.6), 0.090), 720, (0.026, 0.058 + 0.022 * s(i, 0.7)), 0.0098, 1.0, true, i as f32 * 5.1)))
        .collect();
    // orelha: cone achatado com a ponta desfiada
    let orelha = |larg: f32, alto: f32, tufos: bool| {
        let mut m = Molde::default().torno(&[(0.0, larg), (alto * 0.45, larg * 0.78), (alto * 0.8, larg * 0.36), (alto, 0.002)], 10, 0.8);
        if tufos {
            for k in 0..16 {
                let g = k as f32 / 16.0 * TAU;
                let d = Vec3::new(g.cos(), 0.0, g.sin());
                let sobe = 0.04 + 0.5 * acaso(k as f32 * 1.7);
                m.tufo(d * larg * (0.95 - 0.7 * sobe) + Vec3::Y * alto * sobe, (d + Vec3::Y * 0.9).normalize(), Vec3::Y * 0.9, alto * 0.42, 0.009, 1.0);
            }
        }
        m.pos.iter_mut().for_each(|p| p[2] *= 0.42);
        m.malha()
    };
    let osso = |comp: f32, a: f32, b: f32, meia: f32, tom: (f32, f32)| {
        let mut p = vec![(-a * 0.8, 0.002), (0.0, a), (comp * 0.5, (a + b) * 0.46), (comp - meia * 1.2, b)];
        p.extend([(comp - meia * 0.6, b.max(meia * 0.9)), (comp, b.max(meia)), (comp + meia * 0.7, 0.001)]);
        let mut m = Molde::default().torno(&p, 7, 1.0);
        for (c, p) in m.cor.iter_mut().zip(&m.pos) {
            let k = tom.0 + (tom.1 - tom.0) * (p[1] / comp).clamp(0.0, 1.0).powi(2);
            *c = [k, k, k, 1.0];
        }
        m.malha()
    };
    let esfera = |r: f32| Sphere::new(r).mesh().ico(3).unwrap();
    cmd.insert_resource(Pecas {
        corpos,
        cabecas,
        bochecha: malhas.add(bola(Vec3::new(0.026, 0.020, 0.022), 90, (0.006, 0.012), 0.005, 1.9, false, 0.4)),
        bigodes: malhas.add({
            let mut m = Molde::default();
            for i in 0..6 {
                let (l, k) = (if i < 3 { -1.0 } else { 1.0 }, (i % 3) as f32 - 1.0);
                let (base, dir) = (Vec3::new(l * 0.030, -0.022 + k * 0.006, 0.088), Vec3::new(l, 0.16 - k * 0.20, -0.12).normalize());
                let v = [Vec3::Y, Vec3::Z, -Vec3::Y - Vec3::Z].map(|d| m.v(base + d * 0.0015, d, 1.0));
                let p = m.v(base + dir * 0.115, dir, 1.0);
                (0..3).for_each(|j| m.idx.extend([v[j], v[(j + 1) % 3], p, v[(j + 1) % 3], v[j], p]));
            }
            m.malha()
        }),
        orelha: malhas.add(orelha(0.044, 0.118, true)),
        dentro: malhas.add(orelha(0.030, 0.088, false)),
        coxa: malhas.add(osso(COXA, 0.0230, 0.0130, 0.0130, (0.75, 0.75))),
        canela: malhas.add(osso(CANELA, 0.0125, 0.0082, 0.0175, (0.75, 1.9))),
        olho: malhas.add(esfera(0.037)),
        brilho: malhas.add(esfera(0.0070)),
        focinho: malhas.add(esfera(0.0095)),
        pupila: malhas.add(esfera(0.0245)),
        // olho fechado: um arco. Achatar o olho até virar fresta dá cara de vilão
        palpebra: malhas.add({
            let mut m = Molde::default();
            let n = 9;
            for i in 0..n {
                let g = (i as f32 / (n - 1) as f32 - 0.5) * 2.3;
                let (d, grosso) = (Vec3::new(g.sin(), -g.cos(), 0.0), 0.0042 * (1.15 - (g / 1.15).abs()).max(0.15));
                let p = d * 0.030 + Vec3::Y * 0.018 - Vec3::Z * 0.014 * g.sin().powi(2);
                m.v(p - d * grosso, Vec3::Z, 1.0);
                m.v(p + d * grosso, Vec3::Z, 1.0);
                if i > 0 {
                    let j = i as u32 * 2;
                    m.idx.extend([j - 2, j - 1, j, j, j - 1, j + 1]);
                }
            }
            m.malha()
        }),
        // deitada em Z, com a base na origem
        lingua: malhas.add({
            let mut m = Molde::default().torno(&[(0.0, 0.013), (0.09, 0.018), (0.150, 0.0175), (0.168, 0.011), (0.175, 0.002)], 9, 1.0);
            for v in [&mut m.pos, &mut m.nor] {
                v.iter_mut().for_each(|p| *p = [p[0], p[2] * 0.35, p[1]]);
            }
            // trocar dois eixos vira a malha do avesso
            m.idx.chunks_exact_mut(3).for_each(|t| t.swap(1, 2));
            m.malha()
        }),
        gomo: malhas.add(bola(Vec3::new(0.017, 0.036, 0.017), 75, (0.016, 0.028), 0.0085, 1.0, false, 2.2)),
        escova: malhas.add(bola(Vec3::new(0.026, 0.052, 0.026), 130, (0.030, 0.050), 0.0105, 1.25, false, 1.7)),
        pele: mats.add(StandardMaterial { base_color: Color::srgb(0.38, 0.22, 0.20), perceptual_roughness: 0.75, ..default() }),
        // o olho guarda um pouco de luz: no escuro do templo, é a primeira coisa que se vê do bando
        vidro: mats.add(StandardMaterial { base_color: Color::srgb(0.86, 0.90, 0.46), emissive: LinearRgba::rgb(0.42, 0.46, 0.10), perceptual_roughness: 0.12, ..default() }),
        preto: mats.add(StandardMaterial { base_color: Color::srgb(0.02, 0.02, 0.03), perceptual_roughness: 0.08, ..default() }),
        osso: mats.add(StandardMaterial { base_color: Color::srgb(0.80, 0.76, 0.70), perceptual_roughness: 0.6, ..default() }),
        risco: mats.add(StandardMaterial { base_color: Color::srgb(0.72, 0.62, 0.42), perceptual_roughness: 0.9, cull_mode: None, double_sided: true, ..default() }),
        luz: mats.add(StandardMaterial { base_color: Color::WHITE, unlit: true, ..default() }),
        rosa: mats.add(StandardMaterial { base_color: Color::srgb(0.88, 0.30, 0.34), perceptual_roughness: 0.25, ..default() }),
    });
}

/// Dá corpo a quem acabou de nascer.
fn monta(mut cmd: Commands, pecas: Res<Pecas>, mut mats: ResMut<Assets<StandardMaterial>>, q: Query<(Entity, &Bicho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let s = |k: f32| acaso(b.semente * 1.17 + k);
        let pelo = mats.add(StandardMaterial { base_color: Color::srgb(0.2, 0.19, 0.2), perceptual_roughness: 0.95, reflectance: 0.25, ..default() });
        let mut poe = |malha: &Handle<Mesh>, mat: &Handle<StandardMaterial>, onde: Transform, pai: Entity, sombra: bool| {
            let mut x = cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), onde, ChildOf(pai)));
            if !sombra {
                x.insert(NotShadowCaster);
            }
            x.id()
        };
        let feitio = (s(0.1) * FEITIOS as f32) as usize % FEITIOS;
        let tronco = poe(&pecas.corpos[feitio], &pelo, Transform::from_xyz(0.0, EM_PE, 0.0), e, true);
        let cabeca = poe(&pecas.cabecas[(s(0.4) * FEITIOS as f32) as usize % FEITIOS], &pelo, Transform::from_translation(PESCOCO), tronco, true);
        let grande = 0.88 + 0.35 * s(0.2);
        let olhos = [-1.0, 1.0].map(|l| poe(&pecas.olho, &pecas.vidro, Transform::from_xyz(l * 0.043, 0.014, 0.074), cabeca, false));
        for (i, o) in olhos.iter().enumerate() {
            // o reflexo não acompanha a pupila: fica sempre do mesmo lado, como luz de janela
            poe(&pecas.brilho, &pecas.luz, Transform::from_xyz(0.011 - 0.003 * i as f32, 0.015, 0.032), *o, false);
        }
        for l in [-1.0, 1.0] {
            poe(&pecas.bochecha, &pelo, Transform::from_xyz(l * 0.017, -0.026, 0.084), cabeca, false);
        }
        poe(&pecas.focinho, &pecas.rosa, Transform::from_xyz(0.0, -0.009, 0.103).with_scale(Vec3::new(1.2, 0.8, 0.7)), cabeca, false);
        poe(&pecas.bigodes, &pecas.osso, Transform::default(), cabeca, false);
        let pupilas = [0, 1].map(|i| poe(&pecas.pupila, &pecas.preto, Transform::default(), olhos[i], false));
        let palpebras = [-1.0, 1.0].map(|l| poe(&pecas.palpebra, &pecas.risco, Transform::from_xyz(l * 0.043, 0.012, 0.104).with_rotation(Quat::from_rotation_y(l * 0.34)), cabeca, false));
        let orelhas = [-1.0, 1.0].map(|l| {
            let o = poe(&pecas.orelha, &pelo, Transform::from_xyz(l * 0.056, 0.058, -0.004).with_scale(Vec3::splat(grande)), cabeca, true);
            poe(&pecas.dentro, &pecas.pele, Transform::from_xyz(0.0, 0.010, 0.012), o, false);
            o
        });
        let lingua = poe(&pecas.lingua, &pecas.rosa, Transform::from_translation(BOCA).with_scale(Vec3::splat(0.01)), cabeca, false);
        let mut pai = tronco;
        let rabo = std::array::from_fn(|i| {
            let onde = if i == 0 { Transform::from_xyz(0.0, 0.040, -0.140) } else { Transform::from_xyz(0.0, GOMO, 0.0) };
            // o gomo é um ponto de giro; o pelo dele fica meio gomo adiante
            pai = poe(if i == GOMOS - 1 { &pecas.escova } else { &pecas.gomo }, &pelo, onde, pai, true);
            pai
        });
        let coxas = std::array::from_fn(|_| poe(&pecas.coxa, &pelo, Transform::default(), e, false));
        let canelas = std::array::from_fn(|_| poe(&pecas.canela, &pelo, Transform::default(), e, true));
        let perna = 0.92 + 0.2 * s(0.3);
        let patas = std::array::from_fn(|i| Pata { chao: t.transform_point(casa(i, 1.0)), k: 1.0, ..default() });
        cmd.entity(e).insert(Esqueleto {
            tronco,
            cabeca,
            olhos,
            pupilas,
            palpebras,
            orelhas,
            lingua,
            rabo,
            coxas,
            canelas,
            pelo,
            patas,
            altura: Mola { x: EM_PE, v: 0.0 },
            tomba: Mola::default(),
            empina: Mola::default(),
            inclina: Mola::default(),
            orelha: Mola::default(),
            abana: Mola::default(),
            aperta: Mola { x: 1.0, v: 0.0 },
            arrepia: Mola { x: 1.0, v: 0.0 },
            ergue: Mola::default(),
            parado: 0.0,
            pisca: 2.0 * s(0.6),
            soluco: 1.0,
            lambia: false,
            olhar: Vec2::ZERO,
            cor: Vec3::splat(0.05),
            antes: t.translation,
            perna,
        });
    }
}

/// Lugar da pata em repouso, no espaço do bicho. 0-2 esquerda, 3-5 direita, da frente para trás.
fn casa(i: usize, abre: f32) -> Vec3 {
    let l = if i < 3 { -1.0 } else { 1.0 };
    let f = 1.0 - (i % 3) as f32;
    Vec3::new(l * 0.078 * abre, 0.0, f * 0.108 * abre + 0.005)
}

/// Onde a pata sai do corpo.
fn quadril(i: usize) -> Vec3 {
    let l = if i < 3 { -1.0 } else { 1.0 };
    let f = 1.0 - (i % 3) as f32;
    Vec3::new(l * (0.066 - 0.006 * f.abs()), -0.035, f * 0.095)
}

/// Joelho de uma perna de dois ossos. `dobra` é para que lado ele aponta.
fn joelho(a: Vec3, b: Vec3, l1: f32, l2: f32, dobra: Vec3) -> (Vec3, Vec3) {
    let d = b - a;
    let c = d.length().clamp((l1 - l2).abs() + 0.005, l1 + l2 - 0.002);
    let eixo = d.normalize_or(Vec3::NEG_Y);
    let x = (l1 * l1 - l2 * l2 + c * c) / (2.0 * c);
    let h = (l1 * l1 - x * x).max(0.0).sqrt();
    let fora = (dobra - eixo * dobra.dot(eixo)).normalize_or(Vec3::Y);
    (a + eixo * x + fora * h, a + eixo * c)
}

fn deita(de: Vec3, para: Vec3) -> Transform {
    Transform::from_translation(de).with_rotation(Quat::from_rotation_arc(Vec3::Y, (para - de).normalize_or(Vec3::Y)))
}

#[allow(clippy::too_many_arguments)]
fn move_corpo(tempo: Res<Time>, mut q: Query<(&Bicho, &Materia, &Transform, &Andador, &mut Esqueleto)>, mut pecas: Query<&mut Transform, Without<Bicho>>, mut mostra: Query<&mut Visibility, Without<Bicho>>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let agora = tempo.elapsed_secs();
    for (b, m, t, a, mut e) in &mut q {
        let e = &mut *e;
        let s = agora + b.semente;
        let vel = (t.translation - e.antes) / dt;
        // foi posto em outro lugar de uma vez: as patas vão junto
        if t.translation.distance(e.antes) > 0.8 {
            e.patas.iter_mut().enumerate().for_each(|(i, p)| *p = Pata { chao: t.transform_point(casa(i, 1.0)), k: 1.0, ..default() });
        }
        e.antes = t.translation;
        let rapidez = vel.with_y(0.0).length();
        let deitado = matches!(b.acao, Acao::Dorme(_)) && b.desde > 12.0;
        let tombado = b.acao == Acao::Tomba && b.desde > 0.15;
        let no_ar = b.acao == Acao::Voa;
        let lambe = b.olhar.is_some() && rapidez < 0.35 && matches!(b.acao, Acao::Come(_) | Acao::Lambe(_));
        let se_lambe = b.acao == Acao::SeLambe;
        let carinho = b.acao == Acao::Carinho;
        let bebado = b.bebado.min(1.8);
        let tam = b.tamanho * (0.75 + 0.25 * m.resta);

        // corpo: altura, inclinação e o aperto de quem pousa ou se encolhe
        e.soluco -= dt * if bebado > 0.6 { 1.0 } else { 0.0 };
        if e.soluco < 0.0 {
            e.soluco = 1.6 + 2.6 * acaso(s * 0.37);
            e.altura.v += 1.5;
            voz.write(Voz { qual: "soluco", onde: t.translation, volume: 0.55 });
        }
        let respira = (s * if deitado { 1.5 } else { 3.2 }).sin();
        let trota = (s * 21.0).sin() * 0.012 * (rapidez / 2.5).min(1.0);
        e.parado = if rapidez < 0.10 { e.parado + dt } else { 0.0 };
        let sentado = e.parado > 1.1 && matches!(b.acao, Acao::Passeia(_) | Acao::Segue | Acao::Carinho | Acao::SeLambe);
        let alvo = if deitado { 0.088 } else if tombado { 0.105 } else if sentado { 0.168 } else if lambe && b.olhar.is_some_and(|o| o.y < 0.1) { 0.182 } else if carinho { 0.21 + 0.02 * (s * 5.0).sin() } else { EM_PE };
        let y = e.altura.vai(alvo + trota + respira * 0.004, 190.0, 16.0, dt);
        let bate = if no_ar { 1.18 } else { 1.0 - (vel.y * 0.02).clamp(-0.2, 0.2) };
        let aperta = e.aperta.vai(if deitado { 0.80 } else { bate } + respira * 0.012, 260.0, 14.0, dt);
        let tomba = e.tomba.vai(if tombado { PI * 0.94 } else { 0.0 }, 70.0, 9.0, dt);
        let olha_baixo = b.olhar.map_or(0.0, |o| ((t.translation.y + y - o.y) / o.xz().distance(t.translation.xz()).max(0.25)).atan().clamp(-0.9, 0.7));
        let mergulha = if lambe { olha_baixo * 0.45 + 0.10 * (s * 13.0).sin() } else { olha_baixo * 0.35 };
        let empina = e.empina.vai(mergulha + rapidez * 0.02 - if sentado { 0.50 } else { 0.0 }, 120.0, 14.0, dt);
        let balanca = (s * 2.1).sin() * 0.26 * bebado + if carinho { 0.14 * (s * 3.0).sin() } else { 0.0 };
        let inclina = e.inclina.vai(balanca, 60.0, 9.0, dt);
        let arrepio = e.arrepia.vai(1.0 + 0.24 * b.susto.max(m.arde as i32 as f32), 300.0, 15.0, dt);
        let volta = t.rotation.inverse();
        let mut corpo = Transform::default();
        if let Ok(mut x) = pecas.get_mut(e.tronco) {
            x.translation = Vec3::Y * y * tam;
            x.rotation = Quat::from_rotation_z(tomba + inclina) * Quat::from_rotation_x(empina);
            let largo = arrepio / aperta.max(0.3).sqrt();
            x.scale = Vec3::new(largo, aperta * arrepio, largo) * tam;
            corpo = *x;
        }

        // olhos: olham para o que interessa, piscam, e a pupila conta o humor
        e.pisca -= dt;
        if e.pisca < -0.13 {
            e.pisca = 1.5 + 4.0 * acaso(s * 0.71);
        }
        let mira = b.olhar.map_or(Vec2::new((s * 0.7).sin() * 0.5, 0.1), |o| {
            let l = t.rotation.inverse() * (o - t.translation - Vec3::Y * y);
            Vec2::new(l.x / l.length().max(0.1), l.y / l.length().max(0.1))
        });
        e.olhar = e.olhar.lerp(mira.clamp_length_max(0.8), suave(9.0, dt));
        // a cabeça gira sozinha: fica no nível quando o corpo inclina, e vai atrás do que ele olha
        let mut cabeca = Transform::default();
        if let Ok(mut x) = pecas.get_mut(e.cabeca) {
            let lado = (s * 0.8).sin().signum();
            let (vira, baixa, rola) = if se_lambe {
                (1.25 * lado, 0.75 + 0.10 * (s * 9.0).sin(), 0.3 * lado)
            } else if deitado {
                (0.5, 0.16, 0.25)
            } else if tombado {
                (0.3 * (s * 0.9).sin(), -0.3, 0.3)
            } else if lambe {
                (e.olhar.x * 0.5, 0.16 + 0.10 * (s * 13.0).sin(), 0.0)
            } else {
                // cafuné: empurra a cabeça para cima, contra a mão
                (e.olhar.x * 1.1, -empina * 0.85 - e.olhar.y * 0.7 - if carinho { 0.25 } else { 0.0 }, if carinho { 0.35 * (s * 2.6).sin() } else { 0.16 * bebado * (s * 1.7).sin() })
            };
            let quer = Quat::from_rotation_y(vira) * Quat::from_rotation_x(baixa) * Quat::from_rotation_z(rola);
            x.rotation = x.rotation.slerp(quer, suave(10.0, dt));
            x.translation = PESCOCO + x.rotation * Vec3::new(0.0, 0.024, 0.055);
            cabeca = *x;
        }
        let fechado = deitado || carinho && b.desde > 0.5 || se_lambe && (s * 1.3).sin() > 0.0;
        let abre = if e.pisca < 0.0 { 0.12 } else { (0.92 + 0.30 * b.susto - 0.38 * (bebado * 0.6).min(1.0)).min(1.2) };
        for i in 0..2 {
            let l = i as f32 * 2.0 - 1.0;
            if let Ok(mut x) = pecas.get_mut(e.olhos[i]) {
                let k = 1.0 - (-28.0 * dt).exp();
                x.scale = Vec3::new(1.06, x.scale.y + (abre - x.scale.y) * k, 0.62);
                // o canto de fora mais alto: olho de gato
                x.rotation = Quat::from_rotation_y(l * 0.34) * Quat::from_rotation_x(-0.10) * Quat::from_rotation_z(l * 0.24);
            }
            // dormindo o arco é para baixo; no cafuné, para cima
            for (peca, ve) in [(e.olhos[i], !fechado), (e.palpebras[i], fechado)] {
                if let Ok(mut x) = mostra.get_mut(peca) {
                    x.set_if_neq(if ve { Visibility::Inherited } else { Visibility::Hidden });
                }
            }
            if let Ok(mut x) = pecas.get_mut(e.palpebras[i]) {
                x.rotation = Quat::from_rotation_y(l * 0.34) * Quat::from_rotation_z(if carinho { PI } else { 0.0 });
            }
            if let Ok(mut x) = pecas.get_mut(e.pupilas[i]) {
                // bêbado, cada olho vai para um lado
                let vesgo = Vec2::new(-l * 0.35, 0.25 * l * (s * 1.1).sin()) * (bebado * 0.7).min(1.0);
                let o = (e.olhar + vesgo).clamp_length_max(0.75);
                x.translation = Vec3::new(o.x * 0.017, o.y * 0.014, 0.0215);
                // fenda de gato: abre com medo ou interesse
                let larga = 0.34 + 0.55 * b.susto + 0.28 * (b.olhar.is_some() as i32 as f32) + 0.2 * (bebado * 0.7).min(1.0);
                x.scale = Vec3::new(larga.min(1.0), 1.0, 0.85);
            }
        }

        // orelhas e rabo
        let murcha = if deitado || bebado > 0.7 { 0.9 } else { 0.0 } + b.susto * 1.0;
        let o = e.orelha.vai(murcha + (s * 9.0).sin().powi(20) * 0.4, 150.0, 11.0, dt);
        for i in 0..2 {
            let l = i as f32 * 2.0 - 1.0;
            if let Ok(mut x) = pecas.get_mut(e.orelhas[i]) {
                x.rotation = Quat::from_rotation_z(-l * (0.24 + o * 0.75)) * Quat::from_rotation_y(l * 0.25) * Quat::from_rotation_x(-0.08 - o * 0.5);
            }
        }
        let feliz = b.apego.max(0.0) * matches!(b.acao, Acao::Segue | Acao::Carinho | Acao::Lambe(_)) as i32 as f32;
        let abana = e.abana.vai((s * (2.2 + 9.0 * feliz)).sin() * (0.16 + 0.4 * feliz) - inclina * 0.8, 90.0, 9.0, dt);
        // rabo: em pé quando gosta de quem está perto, atrás quando anda, em volta do corpo quando dorme
        let ergue = e.ergue.vai(if deitado { 0.0 } else if feliz > 0.2 || b.susto > 0.4 { 1.0 } else { 0.35 }, 60.0, 11.0, dt);
        for i in 0..GOMOS {
            let Ok(mut x) = pecas.get_mut(e.rabo[i]) else { continue };
            let onda = abana * 0.55 + 0.10 * (s * 2.6 - i as f32 * 0.7).sin();
            let (cima, lado) = if deitado { (0.0, 0.62) } else if i == 0 { (-1.55 + 1.25 * ergue - empina, onda) } else { (0.24 - 0.20 * ergue + if i > 3 { 0.18 } else { 0.0 }, onda) };
            let cima = if deitado && i == 0 { -1.62 } else { cima };
            x.rotation = x.rotation.slerp(Quat::from_rotation_z(lado) * Quat::from_rotation_x(cima), suave(12.0, dt));
            // rabo de gato assustado dobra de grossura; só o primeiro gomo escala, os outros herdam
            if i == 0 {
                x.scale = Vec3::new(1.0 + 1.1 * b.susto, 1.0, 1.0 + 1.1 * b.susto);
            }
        }

        // língua: estica, passa e recolhe
        if let Ok(mut x) = pecas.get_mut(e.lingua) {
            let ciclo = (s * if se_lambe { 9.0 } else { 13.0 }).sin();
            // uma lambida, um som: na hora em que a língua chega
            let toca = (lambe || se_lambe) && ciclo > 0.8;
            if toca && !e.lambia {
                voz.write(Voz { qual: "lambida", onde: t.translation, volume: 0.22 });
            }
            e.lambia = toca;
            let fora = if lambe || se_lambe { 0.62 + 0.38 * ciclo } else if tombado { 0.55 } else if bebado > 0.8 { 0.35 } else { 0.0 };
            // aponta para o que está lambendo e estica até lá
            let mut mira = if tombado { Vec3::new(0.7, -0.2, 0.6) } else if se_lambe { Vec3::new(0.0, -0.6, 0.8) } else { Vec3::new(0.0, -0.7, 0.7) };
            let mut alcance = 1.0;
            if let Some(o) = b.olhar.filter(|_| lambe) {
                let l = (corpo.compute_affine() * cabeca.compute_affine()).inverse().transform_point3(volta * (o - t.translation)) - BOCA;
                (mira, alcance) = (l + Vec3::new(0.0, 0.035 * ciclo, 0.0), (l.length() / 0.175).clamp(0.6, 2.1));
            }
            let k = x.scale.z + (fora * alcance - x.scale.z) * suave(26.0, dt);
            let g = k.min(1.0).sqrt().max(0.01);
            x.scale = Vec3::new(g, g, k.max(0.01));
            x.rotation = x.rotation.slerp(Quat::from_rotation_arc(Vec3::Z, mira.normalize_or(Vec3::Z)), suave(20.0, dt));
        }

        // patas
        let abre = if deitado { 0.62 } else if lambe { 1.10 } else { 1.0 } * (0.55 + 0.45 * tam);
        let deforma = Quat::from_rotation_z(tomba + inclina * 0.5) * Quat::from_rotation_x(empina * 0.4);
        let dura = (0.15 - 0.022 * rapidez).clamp(0.045, 0.15);
        let anda = [0, 1].map(|g| (0..6).any(|i| (i + i / 3) % 2 == g && e.patas[i].k < 0.6));
        for i in 0..6 {
            let grupo = (i + i / 3) % 2;
            let solta = no_ar || tombado || tomba.abs() > 0.8;
            let lar = t.translation + t.rotation * casa(i, abre);
            let p = &mut e.patas[i];
            if solta {
                // no ar ou de barriga para cima: as patas pedalam
                let g = s * 9.0 + i as f32 * 1.7;
                let q = quadril(i) * tam + Vec3::new(quadril(i).x * 0.4, -0.15 + 0.03 * g.sin(), 0.05 * g.cos()) * tam;
                p.chao = t.translation + t.rotation * (Vec3::Y * y * tam + deforma * q);
                p.k = 1.0;
            } else if p.k < 1.0 {
                p.k = (p.k + dt / dura).min(1.0);
                // o alvo continua andando enquanto a pata está no ar
                p.para = p.para.lerp(lar + vel.with_y(0.0) * dura * 0.9, 0.5);
                p.chao = p.de.lerp(p.para, p.k) + Vec3::Y * (p.k * PI).sin() * (0.045 + 0.012 * rapidez) * tam;
            } else {
                let longe = p.chao.xz().distance(lar.xz());
                let limite = (0.055 + 0.018 * rapidez) * (0.5 + 0.5 * tam);
                // três patas de cada vez; se uma ficou longe demais, vai de qualquer jeito
                if longe > limite && !anda[1 - grupo] || longe > 0.24 {
                    let torto = Vec3::new(acaso(s + i as f32) - 0.5, 0.0, acaso(s * 1.3 + i as f32) - 0.5) * 0.12 * bebado;
                    (p.de, p.para, p.k) = (p.chao.with_y(t.translation.y), lar + vel.with_y(0.0) * dura + torto, 0.0);
                } else {
                    p.chao.y = t.translation.y;
                }
            }
            let (l1, l2) = (COXA * e.perna * tam, CANELA * e.perna * tam);
            let h = Vec3::Y * y * tam + deforma * (quadril(i) * tam);
            let f = volta * (p.chao - t.translation);
            // cotovelo para trás na frente, joelho para a frente atrás: é isso que lê como gato
            let vira = [-1.0, 0.7, 1.0][i % 3];
            let fora = if solta { deforma * Vec3::new(quadril(i).x * 5.0, 0.5, vira) } else { Vec3::new(quadril(i).x * 3.5, 0.2, vira) };
            let (j, f) = joelho(h, f, l1, l2, fora);
            let grossa = e.perna * tam;
            if let Ok(mut x) = pecas.get_mut(e.coxas[i]) {
                *x = deita(h, j).with_scale(Vec3::splat(grossa));
            }
            if let Ok(mut x) = pecas.get_mut(e.canelas[i]) {
                *x = deita(j, f).with_scale(Vec3::splat(grossa));
            }
        }
        let _ = a;
    }
}

/// A cor diz o que ele tem dentro e fora: cinza-claro é fome, preto é barriga cheia de fuligem, e o que molha o pelo tinge.
fn pinta(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<(&Bicho, &Materia, &mut Esqueleto)>, mut mats: ResMut<Assets<StandardMaterial>>, mut espera: Local<f32>) {
    *espera -= tempo.delta_secs();
    if *espera > 0.0 {
        return;
    }
    *espera = 0.1;
    let (faminto, cheio) = (Vec3::new(0.092, 0.080, 0.088), Vec3::new(0.011, 0.009, 0.016));
    for (b, m, mut e) in &mut q {
        let base = faminto.lerp(cheio, b.barriga.powf(0.6));
        let (mut soma, mut peso, mut liquido) = (Vec3::ZERO, 0.0, 0.0);
        for (s, q) in regras.substancias.iter().zip(m.cobre) {
            soma += Vec3::from_array(s.tinge) * q;
            peso += q;
            liquido += if s.nome == "fuligem" { 0.0 } else { q };
        }
        let quanto = (peso / m.cabe() * 1.6).min(0.88);
        let mut quer = if peso > 1e-5 { base.lerp(soma / peso, quanto) } else { base };
        // chamuscado fica da cor de carvão velho
        quer = quer.lerp(Vec3::new(0.10, 0.055, 0.045), (1.0 - m.resta) * 0.8);
        if e.cor.distance(quer) < 0.004 {
            continue;
        }
        e.cor = e.cor.lerp(quer, 0.35);
        let Some(mut x) = mats.get_mut(&e.pelo) else { continue };
        x.base_color = Color::linear_rgb(e.cor.x, e.cor.y, e.cor.z);
        x.perceptual_roughness = 0.95 - 0.65 * (liquido / m.cabe() * 1.6).min(1.0);
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn a_perna_nunca_estica_nem_encolhe() {
        for i in 0..200 {
            let s = |k: f32| acaso(i as f32 + k) * 0.6 - 0.3;
            let (a, b) = (Vec3::new(s(0.1), 0.25, s(0.2)), Vec3::new(s(0.3), 0.0, s(0.4)));
            let (j, f) = joelho(a, b, COXA, CANELA, Vec3::Y);
            assert!((a.distance(j) - COXA).abs() < 1e-3 && (j.distance(f) - CANELA).abs() < 1e-3, "{a} {b} -> {j} {f}");
        }
    }

    #[test]
    fn mola_para_no_alvo_mesmo_com_quadro_longo() {
        let mut m = Mola::default();
        for _ in 0..60 {
            m.vai(1.0, 300.0, 15.0, 0.1);
        }
        assert!((m.x - 1.0).abs() < 0.01, "{}", m.x);
    }
}
