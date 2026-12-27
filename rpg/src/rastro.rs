//! O que se vê quando a lâmina passa e quando ela acerta: rastro de aço e faíscas.
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;
use bevy::transform::TransformSystems;

use crate::camera::suave;
use crate::heroi::{Estado, Gesto, Heroi};

/// Pede um punhado de faíscas em um ponto.
#[derive(Message)]
pub struct Faiscas {
    pub onde: Vec3,
    pub dir: Vec3,
    pub quantas: u32,
    pub forca: f32,
}

#[derive(Component)]
struct Fagulha {
    vel: Vec3,
    vida: f32,
}

#[derive(Resource)]
struct Kit {
    fagulha: (Handle<Mesh>, Handle<StandardMaterial>),
    semente: f32,
}

#[derive(Component, Default)]
struct Rastro {
    /// (pé da lâmina, ponta, idade)
    marcas: Vec<(Vec3, Vec3, f32)>,
    mao: Option<GlobalTransform>,
}

#[derive(Component)]
struct MaoDaLamina;

/// Onde a lâmina começa e termina, visto do osso da mão (medido no modelo).
const PE: Vec3 = Vec3::new(-0.031, 0.128, 0.34);
const PONTA: Vec3 = Vec3::new(-0.031, 0.170, 0.94);
const DURA: f32 = 0.13;

pub fn plugin(app: &mut App) {
    app.add_message::<Faiscas>()
        .add_systems(Startup, prepara)
        .add_systems(Update, (acha_mao, solta, voa))
        .add_systems(PostUpdate, (recolhe.after(bevy::app::AnimationSystems).before(TransformSystems::Propagate), risca.after(TransformSystems::Propagate)));
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    cmd.insert_resource(Kit {
        fagulha: (malhas.add(Cuboid::new(0.012, 0.012, 0.11)), mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(46.0, 20.0, 5.0), ..default() })),
        semente: 0.0,
    });
    let vazia = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default()).with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, vec![[0.0f32; 3]; 3]).with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 1.0, 0.0]; 3]).with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, vec![[0.0f32; 4]; 3]).with_inserted_indices(Indices::U32(vec![0, 1, 2]));
    cmd.spawn((
        Mesh3d(malhas.add(vazia)),
        MeshMaterial3d(mats.add(StandardMaterial { base_color: Color::WHITE, unlit: true, alpha_mode: AlphaMode::Add, cull_mode: None, ..default() })),
        NotShadowCaster,
        // a malha muda todo quadro e o Bevy não recalcula a caixa dela
        NoFrustumCulling,
        Rastro::default(),
    ));
}

fn acha_mao(mut cmd: Commands, novos: Query<(Entity, &Name), Added<Name>>, pais: Query<&ChildOf>, heroi: Query<(), With<Heroi>>) {
    for (e, n) in &novos {
        if n.as_str() == "hand_r" && pais.iter_ancestors(e).any(|p| heroi.contains(p)) {
            cmd.entity(e).insert(MaoDaLamina);
        }
    }
}

/// Ninguém faz carinho com a lâmina apontada para o bicho: vira o pulso e deixa ela para trás. A animação já foi aplicada
/// neste quadro e vai ser de novo no próximo, então aqui basta corrigir por cima.
fn recolhe(tempo: Res<Time>, heroi: Single<(&Heroi, &GlobalTransform)>, mao: Option<Single<(&mut Transform, &ChildOf), With<MaoDaLamina>>>, ossos: Query<&GlobalTransform>, mut k: Local<f32>) {
    let afaga = matches!(heroi.0.estado, Estado::Gesto { qual: Gesto::Carinho, .. });
    *k += (afaga as i32 as f32 - *k) * suave(9.0, tempo.delta_secs());
    let Some(mao) = mao.filter(|_| *k > 0.01) else { return };
    let (mut m, pai) = mao.into_inner();
    let Ok(braco) = ossos.get(pai.parent()) else { return };
    let frente = heroi.0.frente;
    let quer = Vec3::Y * 0.14 - frente - frente.cross(Vec3::Y) * -0.25;
    let agora = m.rotation * (PONTA - PE).normalize();
    let alvo = Quat::from_rotation_arc(agora, (braco.rotation().inverse() * quer).normalize()) * m.rotation;
    m.rotation = m.rotation.slerp(alvo, *k);
}

fn risca(tempo: Res<Time>, heroi: Single<&Heroi>, mao: Option<Single<&GlobalTransform, With<MaoDaLamina>>>, rastro: Single<(&mut Rastro, &Mesh3d)>, mut malhas: ResMut<Assets<Mesh>>) {
    let Some(mao) = mao else { return };
    let (mut r, malha) = rastro.into_inner();
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let agora = **mao;
    r.marcas.iter_mut().for_each(|m| m.2 += dt);
    r.marcas.retain(|m| m.2 < DURA);
    if heroi.cortando() {
        // num golpe rápido a mão anda muito entre dois quadros: completa o caminho no meio para o arco sair redondo
        let antes = r.mao.unwrap_or(agora);
        let (_, qa, pa) = antes.to_scale_rotation_translation();
        let (_, qb, pb) = agora.to_scale_rotation_translation();
        for i in 1..=6 {
            let k = i as f32 / 6.0;
            let (q, p) = (qa.slerp(qb, k), pa.lerp(pb, k));
            r.marcas.push((p + q * PE, p + q * PONTA, dt * (1.0 - k)));
        }
        r.mao = Some(agora);
    } else {
        r.mao = None;
    }
    let Some(mut m) = malhas.get_mut(&malha.0) else { return };
    let (mut pos, mut cor, mut idx) = (vec![], vec![], vec![]);
    for (i, (a, b, idade)) in r.marcas.iter().enumerate() {
        let k = (1.0 - idade / DURA).max(0.0).powi(2);
        pos.extend([a.to_array(), b.to_array()]);
        cor.extend([[0.05 * k, 0.09 * k, 0.12 * k, 1.0], [1.5 * k, 1.7 * k, 1.9 * k, 1.0]]);
        if i > 0 {
            let j = i as u32 * 2;
            idx.extend([j - 2, j - 1, j, j, j - 1, j + 1]);
        }
    }
    if idx.is_empty() {
        pos = vec![[0.0; 3]; 3];
        cor = vec![[0.0; 4]; 3];
        idx = vec![0, 1, 2];
    }
    m.insert_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 1.0, 0.0]; pos.len()]);
    m.insert_attribute(Mesh::ATTRIBUTE_POSITION, pos);
    m.insert_attribute(Mesh::ATTRIBUTE_COLOR, cor);
    m.insert_indices(Indices::U32(idx));
}

fn solta(mut cmd: Commands, mut kit: ResMut<Kit>, mut pedidos: MessageReader<Faiscas>) {
    for p in pedidos.read() {
        for _ in 0..p.quantas {
            kit.semente += 1.0;
            let s = kit.semente;
            let a = |n: f32| crate::cena::acaso(s * 1.37 + n) * 2.0 - 1.0;
            let vel = (p.dir * 0.8 + Vec3::new(a(0.1), a(0.2) * 0.8 + 0.5, a(0.3))) * p.forca * (0.5 + 0.5 * a(0.4).abs());
            cmd.spawn((Mesh3d(kit.fagulha.0.clone()), MeshMaterial3d(kit.fagulha.1.clone()), Transform::from_translation(p.onde), NotShadowCaster, Fagulha { vel, vida: 0.25 + 0.35 * a(0.5).abs() }));
        }
    }
}

fn voa(mut cmd: Commands, tempo: Res<Time>, mut q: Query<(Entity, &mut Fagulha, &mut Transform)>) {
    let dt = tempo.delta_secs();
    for (e, mut f, mut t) in &mut q {
        f.vida -= dt;
        if f.vida <= 0.0 {
            cmd.entity(e).despawn();
            continue;
        }
        f.vel.y -= 13.0 * dt;
        let mut p = t.translation + f.vel * dt;
        if p.y < 0.02 {
            p.y = 0.02;
            f.vel *= Vec3::new(0.6, -0.4, 0.6);
        }
        let v = f.vel;
        *t = Transform::from_translation(p).looking_to(v.normalize_or(Vec3::Z), Vec3::Y).with_scale(Vec3::new(1.0, 1.0, 0.4 + v.length() * 0.22) * (f.vida * 5.0).min(1.0));
    }
}
