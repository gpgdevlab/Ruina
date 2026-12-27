//! O corpo do felugem: um gato de fuligem com seis patas finas, olhos grandes, língua comprida e escova de chaminé no rabo.
//!
//! Nada aqui decide nada. Lê o que `bicho.rs` resolveu e desenha. A malha é feita em código, então cada um nasce com o seu
//! pelo, e não existe animação gravada: cada pata planta no chão e só levanta quando o corpo já foi longe demais dela.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::skinning::SkinnedMeshInverseBindposes;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::bicho::{Acao, Bicho};
use crate::camera::suave;
use crate::cena::acaso;
use crate::comando::Fase;
use crate::couro::{descanso, pele, Couro, Espinho, Osso, Tom, Volume};
use crate::fisica::Andador;
use crate::materia::{Materia, Regras};
use crate::molde::{bola, casca, comprido, joelho, Mola, Molde};
use crate::ser::{pelo, Ser};
use crate::som::Voz;

/// quantos corpos diferentes existem; mais que isso ninguém nota
const FEITIOS: usize = 7;
const COXA: f32 = 0.105;
const CANELA: f32 = 0.120;
/// do tornozelo ao chão
const SOLA: f32 = 0.0165;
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
    queixo: Handle<Mesh>,
    boca: Handle<Mesh>,
    presa: Handle<Mesh>,
    capuz: Handle<Mesh>,
    bigodes: Handle<Mesh>,
    orelha: Handle<Mesh>,
    dentro: Handle<Mesh>,
    /// três ossos (coxa, canela, pata), uma pele só
    perna: Handle<Mesh>,
    bind: Handle<SkinnedMeshInverseBindposes>,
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
    goela: Handle<StandardMaterial>,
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

#[derive(Component)]
struct Esqueleto {
    tronco: Entity,
    cabeca: Entity,
    olhos: [Entity; 2],
    pupilas: [Entity; 2],
    palpebras: [Entity; 2],
    /// pálpebra de cima, que pesa conforme o humor
    capuzes: [Entity; 2],
    boca: Entity,
    queixo: Entity,
    orelhas: [Entity; 2],
    lingua: Entity,
    rabo: [Entity; GOMOS],
    pernas: [[Entity; 3]; 6],
    pelo: Handle<Ser>,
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

/// A perna deitada em Y, da raiz para baixo; a pata sai dela em ângulo reto, apontando para Z.
fn ossos_da_perna() -> [Osso; 3] {
    [0.0, COXA, COXA + CANELA].map(|y| Osso { pai: None, onde: Transform::from_xyz(0.0, y, 0.0) })
}

/// Perna de gato: coxa peluda, canela fina, e uma pata redonda de quatro dedos com almofadinha.
fn perna() -> Couro {
    let t = |cor: f32, pelo: f32| Tom { cor: Vec3::splat(cor), brasa: 0.0, pelo };
    let c = COXA + CANELA;
    let em = |x: f32, baixo: f32, z: f32| Vec3::new(x, c + baixo, z);
    let mut volumes = vec![
        Volume::novo(0, Vec3::new(0.0, -0.004, 0.0), Vec3::Y * COXA, 0.0280, 0.0160, t(1.0, 0.040)).emenda(0.02),
        Volume::novo(1, Vec3::Y * COXA, em(0.0, -0.014, 0.0), 0.0150, 0.0110, t(0.90, 0.015)).emenda(0.014),
        Volume::novo(2, em(0.0, -0.012, 0.001), em(0.0, -0.003, 0.015), 0.0145, 0.0165, t(0.85, 0.010)).emenda(0.010),
        // almofada, por baixo
        Volume::novo(2, em(0.0, 0.0085, 0.004), em(0.0, 0.0085, 0.012), 0.0085, 0.0085, Tom { cor: Vec3::new(9.0, 3.2, 3.0), brasa: 0.0, pelo: 0.0 }).largo(1.3).emenda(0.002),
    ];
    let mut espinhos = vec![];
    for d in 0..4 {
        let x = d as f32 - 1.5;
        let longe = if d == 1 || d == 2 { 1.0 } else { 0.70 };
        let b = em(x * 0.0082, 0.0045, 0.018 + 0.0125 * longe);
        volumes.push(Volume::novo(2, em(x * 0.0062, 0.000, 0.012), b, 0.0088, 0.0082, t(0.82, 0.005)).emenda(0.003));
        espinhos.push(Espinho { osso: 2, base: b + Vec3::new(0.0, 0.000, 0.005), ponta: b + Vec3::new(x * 0.0008, 0.0050, 0.0135), raio: 0.0022, cor: Vec3::splat(9.0), brasa: 0.0 });
    }
    Couro { volumes, espinhos, grao: 0.0040 }
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut binds: ResMut<Assets<SkinnedMeshInverseBindposes>>, mut imagens: ResMut<Assets<Image>>) {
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
    // amarelo no meio, verde-oliva para fora e um aro escuro: sem o aro o olho é uma bola de pingue-pongue
    const N: usize = 96;
    let cores: Vec<u8> = (0..N * N)
        .flat_map(|i| {
            let p = Vec2::new((i % N) as f32, (i / N) as f32) / (N - 1) as f32 * 2.0 - 1.0;
            let (r, g) = (p.length(), p.y.atan2(p.x));
            let risca = 0.90 + 0.10 * (g * 31.0 + (g * 9.0).sin() * 2.0).sin() * r;
            let c = Vec3::new(0.94, 0.88, 0.36).lerp(Vec3::new(0.56, 0.66, 0.16), (r * 1.15).powi(2).min(1.0)) * risca;
            let aro = ((0.97 - r) / 0.16).clamp(0.0, 1.0);
            // a pálpebra faz sombra em cima
            let c = c * (0.12 + 0.88 * aro) * (1.0 - 0.45 * ((-p.y - 0.15) / 0.7).clamp(0.0, 1.0));
            [c.x, c.y, c.z, 1.0].map(|c| (c * 255.0) as u8)
        })
        .collect();
    let iris = imagens.add(Image::new(Extent3d { width: N as u32, height: N as u32, depth_or_array_layers: 1 }, TextureDimension::D2, cores, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD));
    let esfera = |r: f32| Sphere::new(r).mesh().ico(3).unwrap();
    cmd.insert_resource(Pecas {
        corpos,
        cabecas,
        bochecha: malhas.add(bola(Vec3::new(0.026, 0.020, 0.022), 90, (0.006, 0.012), 0.005, 1.9, false, 0.4)),
        queixo: malhas.add(bola(Vec3::new(0.024, 0.013, 0.022), 80, (0.006, 0.012), 0.005, 1.5, false, 0.9)),
        boca: malhas.add(esfera(0.01)),
        presa: malhas.add(Molde::default().torno(&[(0.0, 0.0030), (-0.007, 0.0022), (-0.0125, 0.0002)], 7, 1.0).malha()),
        capuz: malhas.add(casca(0.037 * 1.07)),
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
        perna: malhas.add(perna().malha(15000.0, 0.17, 0.6)),
        bind: binds.add(descanso(&ossos_da_perna())),
        olho: malhas.add({
            // a íris é projetada de frente
            let m = esfera(0.037);
            let uv: Vec<[f32; 2]> = m.attribute(Mesh::ATTRIBUTE_POSITION).unwrap().as_float3().unwrap().iter().map(|p| [0.5 + p[0] / 0.076, 0.5 - p[1] / 0.076]).collect();
            m.with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
        }),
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
        vidro: mats.add(StandardMaterial { base_color_texture: Some(iris.clone()), emissive: LinearRgba::rgb(0.42, 0.42, 0.42), emissive_texture: Some(iris), perceptual_roughness: 0.12, ..default() }),
        preto: mats.add(StandardMaterial { base_color: Color::srgb(0.02, 0.02, 0.03), perceptual_roughness: 0.08, ..default() }),
        osso: mats.add(StandardMaterial { base_color: Color::srgb(0.80, 0.76, 0.70), perceptual_roughness: 0.6, ..default() }),
        risco: mats.add(StandardMaterial { base_color: Color::srgb(0.72, 0.62, 0.42), perceptual_roughness: 0.9, cull_mode: None, double_sided: true, ..default() }),
        luz: mats.add(StandardMaterial { base_color: Color::WHITE, unlit: true, ..default() }),
        goela: mats.add(StandardMaterial { base_color: Color::srgb(0.13, 0.03, 0.04), perceptual_roughness: 0.6, ..default() }),
        rosa: mats.add(StandardMaterial { base_color: Color::srgb(0.88, 0.30, 0.34), perceptual_roughness: 0.25, ..default() }),
    });
}

fn poe<M: Material>(cmd: &mut Commands, malha: &Handle<Mesh>, mat: &Handle<M>, onde: Transform, pai: Entity, sombra: bool) -> Entity {
    let mut x = cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), onde, ChildOf(pai)));
    if !sombra {
        x.insert(NotShadowCaster);
    }
    x.id()
}

/// Dá corpo a quem acabou de nascer.
fn monta(mut cmd: Commands, pecas: Res<Pecas>, mut seres: ResMut<Assets<Ser>>, q: Query<(Entity, &Bicho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let s = |k: f32| acaso(b.semente * 1.17 + k);
        let pelo = seres.add(pelo(StandardMaterial { base_color: Color::srgb(0.2, 0.19, 0.2), perceptual_roughness: 0.95, reflectance: 0.25, ..default() }));
        let feitio = (s(0.1) * FEITIOS as f32) as usize % FEITIOS;
        let tronco = poe(&mut cmd, &pecas.corpos[feitio], &pelo, Transform::from_xyz(0.0, EM_PE, 0.0), e, true);
        let cabeca = poe(&mut cmd, &pecas.cabecas[(s(0.4) * FEITIOS as f32) as usize % FEITIOS], &pelo, Transform::from_translation(PESCOCO), tronco, true);
        let grande = 0.88 + 0.35 * s(0.2);
        let olhos = [-1.0, 1.0].map(|l| poe(&mut cmd, &pecas.olho, &pecas.vidro, Transform::from_xyz(l * 0.043, 0.014, 0.074), cabeca, false));
        for (i, o) in olhos.iter().enumerate() {
            // o reflexo não acompanha a pupila: fica sempre do mesmo lado, como luz de janela
            poe(&mut cmd, &pecas.brilho, &pecas.luz, Transform::from_xyz(0.011 - 0.003 * i as f32, 0.015, 0.032), *o, false);
        }
        for l in [-1.0, 1.0] {
            poe(&mut cmd, &pecas.bochecha, &pelo, Transform::from_xyz(l * 0.017, -0.026, 0.084), cabeca, false);
        }
        let capuzes = olhos.map(|o| poe(&mut cmd, &pecas.capuz, &pelo, Transform::default(), o, false));
        let boca = poe(&mut cmd, &pecas.boca, &pecas.goela, Transform::from_xyz(0.0, -0.0400, 0.090), cabeca, false);
        let queixo = poe(&mut cmd, &pecas.queixo, &pelo, Transform::from_xyz(0.0, -0.052, 0.078), cabeca, false);
        for l in [-1.0, 1.0] {
            poe(&mut cmd, &pecas.presa, &pecas.osso, Transform::from_xyz(l * 0.0115, -0.0385, 0.1050), cabeca, false);
        }
        poe(&mut cmd, &pecas.focinho, &pecas.rosa, Transform::from_xyz(0.0, -0.009, 0.103).with_scale(Vec3::new(1.2, 0.8, 0.7)), cabeca, false);
        poe(&mut cmd, &pecas.bigodes, &pecas.osso, Transform::default(), cabeca, false);
        let pupilas = [0, 1].map(|i| poe(&mut cmd, &pecas.pupila, &pecas.preto, Transform::default(), olhos[i], false));
        let palpebras = [-1.0, 1.0].map(|l| poe(&mut cmd, &pecas.palpebra, &pecas.risco, Transform::from_xyz(l * 0.043, 0.012, 0.104).with_rotation(Quat::from_rotation_y(l * 0.34)), cabeca, false));
        let orelhas = [-1.0, 1.0].map(|l| {
            let o = poe(&mut cmd, &pecas.orelha, &pelo, Transform::from_xyz(l * 0.056, 0.058, -0.004).with_scale(Vec3::splat(grande)), cabeca, true);
            poe(&mut cmd, &pecas.dentro, &pecas.pele, Transform::from_xyz(0.0, 0.010, 0.012), o, false);
            o
        });
        let lingua = poe(&mut cmd, &pecas.lingua, &pecas.rosa, Transform::from_translation(BOCA).with_scale(Vec3::splat(0.01)), cabeca, false);
        let mut pai = tronco;
        let rabo = std::array::from_fn(|i| {
            let onde = if i == 0 { Transform::from_xyz(0.0, 0.040, -0.140) } else { Transform::from_xyz(0.0, GOMO, 0.0) };
            // o gomo é um ponto de giro; o pelo dele fica meio gomo adiante
            pai = poe(&mut cmd, if i == GOMOS - 1 { &pecas.escova } else { &pecas.gomo }, &pelo, onde, pai, true);
            pai
        });
        let pernas = std::array::from_fn(|_| {
            let o: [Entity; 3] = std::array::from_fn(|_| cmd.spawn((Transform::default(), Visibility::default(), ChildOf(e))).id());
            cmd.spawn((pele(pecas.perna.clone(), pecas.bind.clone(), o.to_vec()), MeshMaterial3d(pelo.clone()), ChildOf(e)));
            o
        });
        let perna = 0.92 + 0.2 * s(0.3);
        let patas = std::array::from_fn(|i| Pata { chao: t.transform_point(casa(i, 1.0)), k: 1.0, ..default() });
        cmd.entity(e).insert((crate::aparencia::Propria, Esqueleto {
            tronco,
            cabeca,
            olhos,
            pupilas,
            palpebras,
            capuzes,
            boca,
            queixo,
            orelhas,
            lingua,
            rabo,
            pernas,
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
        }));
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
            if let Ok(mut x) = pecas.get_mut(e.capuzes[i]) {
                // assustado arregala; bêbado ou no colo, pesa. Mais baixa do lado do nariz, como gato
                let pesa = 0.30 - 0.55 * b.susto + 0.45 * (bebado * 0.7).min(1.0) + 0.25 * (carinho as i32 as f32);
                x.rotation = x.rotation.slerp(Quat::from_rotation_z(l * 0.16) * Quat::from_rotation_x(-0.92 + pesa.max(-0.25)), suave(14.0, dt));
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
        {
            let ciclo = (s * if se_lambe { 9.0 } else { 13.0 }).sin();
            // uma lambida, um som: na hora em que a língua chega
            let toca = (lambe || se_lambe) && ciclo > 0.8;
            if toca && !e.lambia {
                voz.write(Voz { qual: "lambida", onde: t.translation, volume: 0.22 });
            }
            e.lambia = toca;
            // boca: fechada é um risco; abre para lamber, no susto e no soluço
            let abre = if lambe || se_lambe { 0.55 } else { 0.10 + 0.9 * b.susto.min(1.0) + if e.altura.v > 0.6 && bebado > 0.6 { 0.6 } else { 0.0 } };
            if let Ok([mut boca, mut queixo]) = pecas.get_many_mut([e.boca, e.queixo]) {
                let k = suave(18.0, dt);
                boca.scale = boca.scale.lerp(Vec3::new(1.7, 0.45 + 1.1 * abre, 1.5), k);
                boca.translation.y = -0.0385 - 0.006 * abre;
                queixo.translation.y += (-0.0500 - 0.013 * abre - queixo.translation.y) * k;
            }
            let fora = if lambe || se_lambe { 0.62 + 0.38 * ciclo } else if tombado { 0.55 } else if bebado > 0.8 { 0.35 } else { 0.0 };
            let Ok(mut x) = pecas.get_mut(e.lingua) else { continue };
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
            // a sola fica abaixo do tornozelo
            let f = volta * (p.chao - t.translation) + if solta { Vec3::ZERO } else { Vec3::Y * SOLA * e.perna * tam };
            // cotovelo para trás na frente, joelho para a frente atrás: é isso que lê como gato
            let vira = [-1.0, 0.7, 1.0][i % 3];
            let fora = if solta { deforma * Vec3::new(quadril(i).x * 5.0, 0.5, vira) } else { Vec3::new(quadril(i).x * 3.5, 0.2, vira) };
            let (j, f) = joelho(h, f, l1, l2, fora);
            let grossa = e.perna * tam;
            let de_lado = if solta { deforma * Vec3::NEG_X } else { Vec3::NEG_X };
            // no ar a pata pende; no chão ela é chata, e o calcanhar sobe quando o corpo passa dela
            let dedo = if solta { 0.9 } else if p.k < 1.0 { (p.k * PI).sin() * 0.9 } else { ((h.z - f.z) * 3.0).clamp(0.0, 0.5) };
            let pata = if solta { deforma } else { Quat::IDENTITY } * Quat::from_rotation_x(dedo) * Quat::from_rotation_x(PI) * Quat::from_rotation_y(PI);
            let ossos = [comprido(h, j, de_lado), comprido(j, f, de_lado), Transform::from_translation(f).with_rotation(pata)];
            for (o, x) in e.pernas[i].iter().zip(ossos) {
                if let Ok(mut y) = pecas.get_mut(*o) {
                    *y = x.with_scale(Vec3::splat(grossa));
                }
            }
        }
        let _ = a;
    }
}

/// A cor diz o que ele tem dentro e fora: cinza-claro é fome, preto é barriga cheia de fuligem, e o que molha o pelo tinge.
fn pinta(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<(&Bicho, &Materia, &mut Esqueleto)>, mut seres: ResMut<Assets<Ser>>, mut espera: Local<f32>) {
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
        let Some(mut x) = seres.get_mut(&e.pelo) else { continue };
        let x = &mut x.base;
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
}
