//! O que está derramado no chão, visto de cima: uma imagem só para o templo inteiro, mostrada em pedaços. Só aparece o pedaço que
//! tem alguma coisa: uma camada transparente no chão todo faria a placa iluminar o piso duas vezes, mesmo limpo.
use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::light::NotShadowCaster;
use bevy::mesh::VertexAttributeValues;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::cena::{acaso, DoAndar};
use crate::comando::Fase;
use crate::materia::{Chao, Regras};

/// quantos pontos da imagem para cada quadrado de chão
const FINO: usize = 4;
/// quadrados de chão em cada lado de um pedaço
const PEDACO: usize = 16;

#[derive(Resource)]
struct Manchas {
    imagem: Handle<Image>,
    mat: Handle<StandardMaterial>,
    espera: f32,
    /// como o chão estava na última pintura
    antes: Vec<Vec4>,
}

/// Primeiro quadrado de chão que este pedaço mostra.
#[derive(Component)]
struct Pedaco(usize, usize);

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, pinta.in_set(Fase::Mostrar));
}

pub fn prepara(mut cmd: Commands, chao: Res<Chao>, mut imagens: ResMut<Assets<Image>>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let t = Extent3d { width: (chao.nx * FINO) as u32, height: (chao.nz * FINO) as u32, depth_or_array_layers: 1 };
    let mut img = Image::new_fill(t, TextureDimension::D2, &[0, 0, 0, 0], TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::default());
    img.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor { mag_filter: ImageFilterMode::Nearest, min_filter: ImageFilterMode::Nearest, ..default() });
    let imagem = imagens.add(img);
    let mat = mats.add(StandardMaterial { base_color_texture: Some(imagem.clone()), perceptual_roughness: 0.24, reflectance: 0.42, alpha_mode: AlphaMode::Blend, depth_bias: 40.0, ..default() });
    for z in (0..chao.nz).step_by(PEDACO) {
        for x in (0..chao.nx).step_by(PEDACO) {
            let (lx, lz) = (PEDACO.min(chao.nx - x), PEDACO.min(chao.nz - z));
            let (tam, de) = (Vec2::new(lx as f32, lz as f32), Vec2::new(x as f32, z as f32));
            let mut malha = Plane3d::default().mesh().size(tam.x * chao.lado, tam.y * chao.lado).build();
            if let Some(VertexAttributeValues::Float32x2(uv)) = malha.attribute_mut(Mesh::ATTRIBUTE_UV_0) {
                uv.iter_mut().for_each(|p| *p = ((de + Vec2::from(*p) * tam) / Vec2::new(chao.nx as f32, chao.nz as f32)).to_array());
            }
            let meio = chao.origem + (de + tam * 0.5) * chao.lado;
            cmd.spawn((Mesh3d(malhas.add(malha)), MeshMaterial3d(mat.clone()), Transform::from_xyz(meio.x, 0.014, meio.y), NotShadowCaster, Visibility::Hidden, Pedaco(x, z), crate::foto::Cenario, DoAndar));
        }
    }
    cmd.insert_resource(Manchas { imagem, mat, espera: 0.0, antes: vec![Vec4::ZERO; chao.nx * chao.nz] });
}

fn pinta(tempo: Res<Time>, regras: Res<Regras>, chao: Res<Chao>, mut m: ResMut<Manchas>, mut imagens: ResMut<Assets<Image>>, mut mats: ResMut<Assets<StandardMaterial>>, mut pedacos: Query<(&Pedaco, &mut Visibility)>) {
    m.espera -= tempo.delta_secs();
    if m.espera > 0.0 {
        return;
    }
    m.espera = 0.1;
    // altura de líquido em cada quadrado, com a cor da mistura já pesada pelo quanto cada substância cobre
    let area = chao.lado * chao.lado;
    let brota: std::collections::HashMap<usize, crate::materia::Mistura> = chao.nascentes.iter().copied().collect();
    let cel: Vec<Vec4> = chao
        .cel
        .iter()
        .enumerate()
        .map(|(i, c)| {
            if c.total() < 1e-6 {
                return Vec4::ZERO;
            }
            // a água da vala tem desenho próprio (`casca.wesl`): aqui só entra o que caiu nela
            let sua = brota.get(&i).copied().unwrap_or_default();
            regras.substancias.iter().zip(c.cobre.iter().zip(sua).map(|(q, s)| if s > 0.0 { 0.0 } else { *q })).map(|(s, q)| Vec4::new(s.cor[0], s.cor[1], s.cor[2], 1.0) * s.cor[3] * (q / area)).sum()
        })
        .collect();
    // mandar a imagem de novo para a placa custa: só quando dá para ver a diferença
    if cel.iter().zip(&m.antes).all(|(a, b)| (*a - *b).abs().max_element() < 0.004) {
        return;
    }
    let Some(mut img) = imagens.get_mut(&m.imagem) else { return };
    let (nx, nz) = (chao.nx, chao.nz);
    for (p, mut v) in &mut pedacos {
        // um quadrado a mais em volta: a cor de um escorre para o vizinho
        let ha = (p.1.saturating_sub(1)..(p.1 + PEDACO + 1).min(nz)).any(|z| cel[z * nx + p.0.saturating_sub(1)..z * nx + (p.0 + PEDACO + 1).min(nx)].iter().any(|c| c.w > 0.004));
        v.set_if_neq(if ha { Visibility::Inherited } else { Visibility::Hidden });
    }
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
    m.antes = cel;
}
