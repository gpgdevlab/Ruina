//! O que se vê quando a lâmina passa e quando ela acerta: rastro de aço e faíscas.
use bevy::asset::RenderAssetUsages;
use bevy::camera::visibility::NoFrustumCulling;
use bevy::light::NotShadowCaster;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;
use bevy::transform::TransformSystems;

use crate::arma::Fio;
use crate::heroi::Heroi;
use crate::luta::Armas;
use crate::materia::Materia;

/// Pede um punhado de faíscas em um ponto.
#[derive(Message)]
pub struct Faiscas {
    pub onde: Vec3,
    pub dir: Vec3,
    pub quantas: u32,
    pub forca: f32,
    /// segundos que ainda acende o que estiver no chão; menos de 0,16 conta como 0,16
    pub brasa: f32,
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

#[derive(Component)]
struct Rastro {
    mao: u8,
    /// (pé da lâmina, ponta, idade)
    marcas: Vec<(Vec3, Vec3, f32)>,
    antes: Option<GlobalTransform>,
}

const DURA: f32 = 0.13;

pub fn plugin(app: &mut App) {
    app.add_message::<Faiscas>()
        .add_systems(Startup, prepara)
        .add_systems(Update, (solta, voa))
        .add_systems(PostUpdate, risca.after(TransformSystems::Propagate));
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    cmd.insert_resource(Kit {
        fagulha: (malhas.add(Cuboid::new(0.012, 0.012, 0.11)), mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(46.0, 20.0, 5.0), ..default() })),
        semente: 0.0,
    });
    for mao in 0..2 {
        let vazia = Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::default()).with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, vec![[0.0f32; 3]; 3]).with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0f32, 1.0, 0.0]; 3]).with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, vec![[0.0f32; 4]; 3]).with_inserted_indices(Indices::U32(vec![0, 1, 2]));
        cmd.spawn((
            Mesh3d(malhas.add(vazia)),
            MeshMaterial3d(mats.add(StandardMaterial { base_color: Color::WHITE, unlit: true, alpha_mode: AlphaMode::Add, cull_mode: None, ..default() })),
            NotShadowCaster,
            // a malha muda todo quadro e o Bevy não recalcula a caixa dela
            NoFrustumCulling,
            Rastro { mao, marcas: vec![], antes: None },
        ));
    }
}

fn risca(tempo: Res<Time>, armas: Res<Armas>, heroi: Single<&Heroi>, fios: Query<(&Fio, &GlobalTransform, &Materia)>, mut rastros: Query<(&mut Rastro, &Mesh3d)>, mut malhas: ResMut<Assets<Mesh>>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    for (mut r, malha) in &mut rastros {
        let tinha = !r.marcas.is_empty();
        r.marcas.iter_mut().for_each(|m| m.2 += dt);
        r.marcas.retain(|m| m.2 < DURA);
        // arma quente deixa um rastro da cor dela
        let mut brasa = 0.0;
        let corta = heroi.corta.is_some_and(|m| m == 2 || m == r.mao);
        match fios.iter().find(|f| f.0.arma == heroi.arma && f.0.mao == r.mao).filter(|_| corta) {
            Some((f, agora, m)) => {
                brasa = ((m.temp - 150.0) / 350.0).clamp(0.0, 1.0).max(m.arde as i32 as f32);
                let fio = &armas.armas[f.arma].maos[f.mao as usize];
                // num golpe rápido a mão anda muito entre dois quadros: completa o caminho no meio para o arco sair redondo
                let antes = r.antes.unwrap_or(*agora);
                let (_, qa, pa) = antes.to_scale_rotation_translation();
                let (_, qb, pb) = agora.to_scale_rotation_translation();
                for i in 1..=6 {
                    let k = i as f32 / 6.0;
                    let (q, p) = (qa.slerp(qb, k), pa.lerp(pb, k));
                    r.marcas.push((p + q * fio.pe, p + q * fio.ponta, dt * (1.0 - k)));
                }
                r.antes = Some(*agora);
            }
            None => r.antes = None,
        }
        if tinha || !r.marcas.is_empty() {
            desenha(&r.marcas, brasa, malha, &mut malhas);
        }
    }
}

fn desenha(marcas: &[(Vec3, Vec3, f32)], brasa: f32, malha: &Mesh3d, malhas: &mut Assets<Mesh>) {
    let Some(mut m) = malhas.get_mut(&malha.0) else { return };
    let (mut pos, mut cor, mut idx) = (vec![], vec![], vec![]);
    let cor_da_ponta = Vec3::new(1.5, 1.7, 1.9).lerp(Vec3::new(5.0, 1.9, 0.45), brasa);
    for (i, (a, b, idade)) in marcas.iter().enumerate() {
        let k = (1.0 - idade / DURA).max(0.0).powi(2);
        // quase todo o brilho fica na ponta: o rastro sai como um risco em arco, e não como um leque branco
        pos.extend([a.to_array(), a.lerp(*b, 0.68).to_array(), b.to_array()]);
        let c = cor_da_ponta * k;
        cor.extend([[0.0, 0.0, 0.0, 1.0], [c.x * 0.09, c.y * 0.09, c.z * 0.09, 1.0], [c.x, c.y, c.z, 1.0]]);
        if i > 0 {
            let j = i as u32 * 3;
            for j in [j, j + 1] {
                idx.extend([j - 3, j - 2, j, j, j - 2, j + 1]);
            }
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
