//! O templo: modelo, luzes, névoa e brasas no ar.
use bevy::asset::RenderAssetUsages;
use bevy::light::{CascadeShadowConfigBuilder, FogVolume, GeneratedEnvironmentMapLight, NotShadowCaster, VolumetricLight};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat, TextureViewDescriptor, TextureViewDimension};

use crate::mapa::Mapa;

#[derive(Component)]
struct Fogo {
    base: f32,
    fase: f32,
}

#[derive(Component)]
struct Brasa {
    semente: f32,
}

pub const FOGO: Color = Color::srgb(1.0, 0.64, 0.36);
const LUA: Color = Color::srgb(0.62, 0.78, 1.0);

pub fn plugin(app: &mut App) {
    app.insert_resource(ClearColor(Color::srgb(0.055, 0.075, 0.15)))
        .insert_resource(GlobalAmbientLight { color: Color::srgb(0.66, 0.74, 0.95), brightness: 130.0, ..default() })
        .add_systems(Startup, monta)
        .add_systems(Update, (tremula, sobe));
}

fn monta(mut cmd: Commands, arquivos: Res<AssetServer>, mapa: Res<Mapa>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    cmd.spawn((WorldAssetRoot(arquivos.load(GltfAssetLabel::Scene(0).from_asset("templo.glb"))), crate::foto::Cenario));
    // a lua só entra pelos rasgos do casco: a sombra do próprio casco recorta os feixes
    cmd.spawn((
        DirectionalLight { color: LUA, illuminance: 16000.0, shadow_maps_enabled: true, ..default() },
        VolumetricLight,
        CascadeShadowConfigBuilder { num_cascades: 3, first_cascade_far_bound: 7.0, maximum_distance: 48.0, ..default() }.build(),
        Transform::from_xyz(7.0, 16.0, 3.0).looking_at(Vec3::new(0.0, 0.0, -3.0), Vec3::Y),
    ));
    // a fornalha do altar, que recorta tudo em contraluz
    cmd.spawn((
        SpotLight { color: FOGO, intensity: 2_600_000.0, range: 46.0, radius: 0.4, inner_angle: 0.35, outer_angle: 1.0, shadow_maps_enabled: true, ..default() },
        Transform::from_xyz(0.0, 6.4, mapa.z0 - 2.6).looking_at(Vec3::new(0.0, 0.6, 4.0), Vec3::Y),
        Fogo { base: 2_600_000.0, fase: 0.3 },
    ));
    // clarão que banha o sinal na parede do fundo
    cmd.spawn((PointLight { color: FOGO, intensity: 900_000.0, range: 14.0, radius: 0.5, ..default() }, Transform::from_xyz(0.0, 4.2, mapa.z0 - 3.4), Fogo { base: 900_000.0, fase: 2.0 }));
    for (i, &[x, y, z, k]) in mapa.luzes.iter().enumerate() {
        let base = 170_000.0 * k;
        cmd.spawn((PointLight { color: FOGO, intensity: base, range: 11.0, radius: 0.12, ..default() }, Transform::from_xyz(x, y, z), Fogo { base, fase: i as f32 * 1.7 }));
    }
    // o metal que corre no canal ilumina por baixo
    for i in 0..7 {
        cmd.spawn((PointLight { color: Color::srgb(1.0, 0.55, 0.26), intensity: 60_000.0, range: 7.0, radius: 0.6, ..default() }, Transform::from_xyz(0.0, 0.25, mapa.z0 + 3.0 + i as f32 * 5.6)));
    }
    cmd.spawn((FogVolume { fog_color: Color::srgb(0.60, 0.62, 0.78), density_factor: 0.016, absorption: 0.12, scattering: 0.40, scattering_asymmetry: 0.55, ..default() }, Transform::from_xyz(0.0, 5.0, -5.0).with_scale(Vec3::new(15.0, 12.0, 46.0))));
    // brasas soltas
    let malha = malhas.add(Sphere::new(0.012).mesh().ico(0).unwrap());
    let mat = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(26.0, 7.5, 1.4), ..default() });
    for i in 0..220 {
        cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(mat.clone()), Transform::default(), NotShadowCaster, Brasa { semente: i as f32 }, crate::foto::Cenario));
    }
}

fn tremula(tempo: Res<Time>, mut pontos: Query<(&Fogo, &mut PointLight)>, mut focos: Query<(&Fogo, &mut SpotLight)>) {
    let t = tempo.elapsed_secs();
    let k = |f: &Fogo| f.base * (1.0 + 0.10 * (t * 7.3 + f.fase).sin() + 0.07 * (t * 13.1 + f.fase * 2.3).sin() + 0.05 * (t * 2.1 + f.fase).sin());
    pontos.iter_mut().for_each(|(f, mut l)| l.intensity = k(f));
    focos.iter_mut().for_each(|(f, mut l)| l.intensity = k(f));
}

/// Número "aleatório" fixo por brasa: assim não é preciso guardar estado nenhum.
pub fn acaso(n: f32) -> f32 {
    (n * 127.1).sin().mul_add(43758.547, 0.0).rem_euclid(1.0)
}

fn sobe(tempo: Res<Time>, mapa: Res<Mapa>, mut q: Query<(&Brasa, &mut Transform)>) {
    let t = tempo.elapsed_secs();
    for (b, mut tr) in &mut q {
        let s = b.semente;
        let vida = 5.0 + acaso(s) * 5.0;
        let k = (t / vida + acaso(s + 0.5)).fract();
        let volta = (t / vida + acaso(s + 0.5)).floor();
        let x = (acaso(s + volta * 3.1) - 0.5) * 4.4;
        let z = mapa.z0 + acaso(s * 1.7 + volta) * (mapa.z1 - mapa.z0);
        tr.translation = Vec3::new(x + (t * 0.9 + s).sin() * 0.35 + k * 0.5, k * 6.5 - 0.3, z + (t * 0.7 + s * 2.0).cos() * 0.35);
        tr.scale = Vec3::splat((1.0 - k) * (0.5 + acaso(s + 9.0)) + 0.001);
    }
}

/// Mapa de reflexos pintado por conta: é o que faz o metal parecer metal. Quente no altar, frio no alto.
pub fn luz_ambiente(mut imagens: ResMut<Assets<Image>>) -> GeneratedEnvironmentMapLight {
    const N: u32 = 64;
    let mut dados = Vec::with_capacity((N * N * 6 * 8) as usize);
    for face in 0..6 {
        for y in 0..N {
            for x in 0..N {
                let (u, v) = ((x as f32 + 0.5) / N as f32 * 2.0 - 1.0, (y as f32 + 0.5) / N as f32 * 2.0 - 1.0);
                let d = match face {
                    0 => Vec3::new(1.0, -v, -u),
                    1 => Vec3::new(-1.0, -v, u),
                    2 => Vec3::new(u, 1.0, v),
                    3 => Vec3::new(u, -1.0, -v),
                    4 => Vec3::new(u, -v, 1.0),
                    _ => Vec3::new(-u, -v, -1.0),
                }
                .normalize();
                let mut c = Vec3::new(0.030, 0.038, 0.070).lerp(Vec3::new(0.05, 0.075, 0.16), d.y * 0.5 + 0.5);
                let perto = |dir: Vec3, larg: f32| ((d.dot(dir.normalize()) - 1.0) / larg).exp();
                c += Vec3::new(3.0, 1.45, 0.55) * perto(Vec3::new(0.0, 0.18, -1.0), 0.05);
                c += Vec3::new(0.8, 0.40, 0.17) * perto(Vec3::new(0.0, -1.0, -0.2), 0.12);
                c += Vec3::new(0.55, 0.9, 1.9) * perto(Vec3::new(0.45, 0.9, 0.25), 0.03);
                c += Vec3::new(0.35, 0.55, 1.1) * perto(Vec3::new(-0.5, 0.7, 0.7), 0.05);
                for s in [-1.0, 1.0] {
                    c += Vec3::new(1.2, 0.62, 0.28) * (perto(Vec3::new(s, 0.05, -0.8), 0.015) + perto(Vec3::new(s, 0.05, 0.5), 0.015));
                }
                for k in [c.x, c.y, c.z, 1.0] {
                    dados.extend_from_slice(&meio(k).to_le_bytes());
                }
            }
        }
    }
    let mut img = Image::new(Extent3d { width: N, height: N, depth_or_array_layers: 6 }, TextureDimension::D2, dados, TextureFormat::Rgba16Float, RenderAssetUsages::RENDER_WORLD);
    img.texture_view_descriptor = Some(TextureViewDescriptor { dimension: Some(TextureViewDimension::Cube), ..default() });
    GeneratedEnvironmentMapLight { environment_map: imagens.add(img), intensity: 1500.0, ..default() }
}

/// f32 para meio-float (16 bits), só para valores positivos comuns.
fn meio(v: f32) -> u16 {
    let b = v.max(0.0).to_bits();
    let e = ((b >> 23) & 0xff) as i32 - 112;
    if e <= 0 { 0 } else { ((e as u16) << 10) | ((b >> 13) & 0x3ff) as u16 }
}
