//! O que está derramado no chão, visto de cima: uma imagem só, esticada sobre o templo inteiro.
use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::light::NotShadowCaster;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::cena::acaso;
use crate::comando::Fase;
use crate::materia::{Chao, Regras};

/// quantos pontos da imagem para cada quadrado de chão
const FINO: usize = 4;

#[derive(Resource)]
struct Manchas {
    imagem: Handle<Image>,
    mat: Handle<StandardMaterial>,
    espera: f32,
    havia: bool,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, pinta.in_set(Fase::Mostrar));
}

fn prepara(mut cmd: Commands, chao: Res<Chao>, mut imagens: ResMut<Assets<Image>>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let t = Extent3d { width: (chao.nx * FINO) as u32, height: (chao.nz * FINO) as u32, depth_or_array_layers: 1 };
    let mut img = Image::new_fill(t, TextureDimension::D2, &[0, 0, 0, 0], TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::default());
    img.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor { mag_filter: ImageFilterMode::Linear, min_filter: ImageFilterMode::Linear, ..default() });
    let imagem = imagens.add(img);
    let tam = Vec2::new(chao.nx as f32, chao.nz as f32) * chao.lado;
    let meio = chao.origem + tam * 0.5;
    let mat = mats.add(StandardMaterial { base_color_texture: Some(imagem.clone()), perceptual_roughness: 0.24, reflectance: 0.42, alpha_mode: AlphaMode::Blend, depth_bias: 40.0, ..default() });
    cmd.spawn((Mesh3d(malhas.add(Plane3d::default().mesh().size(tam.x, tam.y))), MeshMaterial3d(mat.clone()), Transform::from_xyz(meio.x, 0.014, meio.y), NotShadowCaster, crate::foto::Cenario));
    cmd.insert_resource(Manchas { imagem, mat, espera: 0.0, havia: false });
}

fn pinta(tempo: Res<Time>, regras: Res<Regras>, chao: Res<Chao>, mut m: ResMut<Manchas>, mut imagens: ResMut<Assets<Image>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    m.espera -= tempo.delta_secs();
    if m.espera > 0.0 {
        return;
    }
    m.espera = 0.1;
    // altura de líquido em cada quadrado, com a cor da mistura já pesada pelo quanto cada substância cobre
    let area = chao.lado * chao.lado;
    let cel: Vec<Vec4> = chao
        .cel
        .iter()
        .map(|c| {
            if c.total() < 1e-6 {
                return Vec4::ZERO;
            }
            regras.substancias.iter().zip(c.cobre).map(|(s, q)| Vec4::new(s.cor[0], s.cor[1], s.cor[2], 1.0) * s.cor[3] * (q / area)).sum()
        })
        .collect();
    let ha = cel.iter().any(|c| c.w > 0.004);
    if !ha && !m.havia {
        return;
    }
    m.havia = ha;
    let Some(mut img) = imagens.get_mut(&m.imagem) else { return };
    let (nx, nz) = (chao.nx, chao.nz);
    let Some(dados) = img.data.as_mut() else { return };
    let pega = |x: i32, z: i32| if x < 0 || z < 0 || x >= nx as i32 || z >= nz as i32 { Vec4::ZERO } else { cel[z as usize * nx + x as usize] };
    for z in 0..nz * FINO {
        for x in 0..nx * FINO {
            let (fx, fz) = ((x as f32 + 0.5) / FINO as f32 - 0.5, (z as f32 + 0.5) / FINO as f32 - 0.5);
            let (ix, iz) = (fx.floor() as i32, fz.floor() as i32);
            let (a, b, c, d) = (pega(ix, iz), pega(ix + 1, iz), pega(ix, iz + 1), pega(ix + 1, iz + 1));
            let o = (z * nx * FINO + x) * 4;
            if a.w + b.w + c.w + d.w < 0.004 {
                dados[o..o + 4].fill(0);
                continue;
            }
            let v = a.lerp(b, fx.fract().rem_euclid(1.0)).lerp(c.lerp(d, fx.fract().rem_euclid(1.0)), fz.fract().rem_euclid(1.0));
            // o corte seco faz a poça ter beira, e o ruído tira dela a cara de quadriculado
            let torto = acaso((x / 2) as f32 * 0.71 + (z / 2) as f32 * 3.17) * 0.035;
            let k = ((v.w + torto - 0.075) / 0.05).clamp(0.0, 1.0);
            let cor = v.truncate() / v.w.max(1e-5);
            let s = Color::linear_rgb(cor.x, cor.y, cor.z).to_srgba();
            let cobre = k * (0.45 + 0.55 * (v.w / 0.5).min(1.0));
            dados[o] = (s.red * 255.0) as u8;
            dados[o + 1] = (s.green * 255.0) as u8;
            dados[o + 2] = (s.blue * 255.0) as u8;
            dados[o + 3] = (cobre * 235.0) as u8;
        }
    }
    // mexer no material avisa o Bevy de que a imagem dele mudou
    let _ = mats.get_mut(&m.mat);
}
