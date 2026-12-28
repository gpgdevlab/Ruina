//! A tela do jogo tem poucos pontos (uns 480 por 270), e cada um vira um quadradão inteiro na janela. Por isso roda em qualquer
//! placa: desenhar 130 mil pontos custa dezesseis vezes menos que os 2 milhões de uma tela Full HD.
use bevy::camera::{ImageRenderTarget, RenderTarget, ScalingMode};
use bevy::core_pipeline::prepass::{DepthPrepass, NormalPrepass};
use bevy::light::{CascadeShadowConfig, CascadeShadowConfigBuilder, DirectionalLightShadowMap, ShadowFilteringMethod};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureFormat};
use bevy::window::PrimaryWindow;

use crate::camera::CameraJogo;
use crate::cena::Lua;
use crate::pixel::PPM;

/// Linhas que a gente quer ver na tela. A conta de verdade arredonda para o quadradão caber certinho na janela.
const LINHAS: f32 = 255.0;

/// A imagem do 3D, esticada na janela inteira.
#[derive(Component)]
pub struct Quadro;

/// Quantos pontos da janela tem o lado de um ponto do jogo, e o tamanho da tela em pontos do jogo.
#[derive(Resource, Clone, Copy, PartialEq, Debug)]
pub struct Ponto {
    pub lado: u32,
    pub tela: UVec2,
}

#[derive(Resource)]
struct Tela3d(Handle<Image>);

/// Só vale lado inteiro: com 2,6 pontos por quadradão, uns sairiam maiores que os outros e o desenho tremeria.
pub fn ponto(janela: UVec2) -> Ponto {
    let lado = (janela.y as f32 / LINHAS).round().max(1.0) as u32;
    Ponto { lado, tela: janela.map(|v| v.div_ceil(lado)).max(UVec2::splat(2)) }
}

pub fn plugin(app: &mut App) {
    app.insert_resource(ponto(UVec2::new(1280, 720)))
        .insert_resource(DirectionalLightShadowMap { size: 1024 })
        .add_systems(PreStartup, tela)
        .add_systems(PostStartup, arruma)
        .add_systems(Update, sombra)
        .add_systems(PostUpdate, ajusta.before(bevy::camera::CameraUpdateSystems).before(bevy::ui::UiSystems::Prepare));
}

fn tela(mut cmd: Commands, mut imagens: ResMut<Assets<Image>>) {
    let mut img = Image::new_target_texture(2, 2, TextureFormat::Rgba8UnormSrgb, None);
    img.sampler = bevy::image::ImageSampler::nearest();
    let img = imagens.add(img);
    cmd.spawn((Camera2d, Msaa::Off, IsDefaultUiCamera));
    cmd.spawn((ImageNode::new(img.clone()), Node { position_type: PositionType::Absolute, ..default() }, GlobalZIndex(-1000), Pickable::IGNORE, Quadro));
    cmd.insert_resource(Tela3d(img));
}

fn arruma(mut cmd: Commands, cam: Single<Entity, With<CameraJogo>>) {
    cmd.entity(*cam).insert((DepthPrepass, NormalPrepass, ShadowFilteringMethod::Hardware2x2));
}

/// A lua nasce de novo a cada andar.
fn sombra(mut lua: Query<&mut CascadeShadowConfig, Added<Lua>>) {
    for mut s in &mut lua {
        *s = CascadeShadowConfigBuilder { num_cascades: 1, maximum_distance: 60.0, ..default() }.build();
    }
}

/// Deixa a imagem do tamanho certo para a janela, e a interface na mesma régua: 1 px dela é 1 ponto do jogo.
#[allow(clippy::too_many_arguments)]
fn ajusta(
    mut cmd: Commands,
    t: Res<Tela3d>,
    janela: Option<Single<&Window, With<PrimaryWindow>>>,
    mut imagens: ResMut<Assets<Image>>,
    mut atual: ResMut<Ponto>,
    mut escala: ResMut<UiScale>,
    cam: Single<(Entity, &mut Projection), With<CameraJogo>>,
    mut quadro: Single<&mut Node, With<Quadro>>,
    mut feito: Local<UVec2>,
) {
    let Some(j) = janela else { return };
    let j_tam = j.physical_size();
    // janela minimizada tem tamanho zero: fica como estava
    if j_tam.min_element() == 0 || *feito == j_tam {
        return;
    }
    *feito = j_tam;
    *atual = ponto(j_tam);
    let tam = atual.tela;
    escala.0 = atual.lado as f32 / j.scale_factor();
    (quadro.width, quadro.height) = (px(tam.x as f32), px(tam.y as f32));
    if let Some(mut img) = imagens.get_mut(&t.0) {
        img.resize(Extent3d { width: tam.x, height: tam.y, depth_or_array_layers: 1 });
    }
    let (e, mut p) = cam.into_inner();
    if let Projection::Orthographic(o) = &mut *p {
        o.scaling_mode = ScalingMode::Fixed { width: tam.x as f32 / PPM, height: tam.y as f32 / PPM };
    }
    // com escala 1, quem pergunta à câmera onde algo aparece recebe a resposta em pontos do jogo, que é a régua da interface
    cmd.entity(e).insert(RenderTarget::Image(ImageRenderTarget { handle: t.0.clone(), scale_factor: 1.0 }));
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn todo_ponto_sai_do_mesmo_tamanho_e_a_vista_quase_nao_muda() {
        for (l, a) in [(1280, 720), (1366, 768), (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160)] {
            let p = ponto(UVec2::new(l, a));
            assert!(p.tela.x * p.lado >= l && p.tela.y * p.lado >= a, "sobrou borda em {l}x{a}");
            assert!((225..=300).contains(&p.tela.y), "{l}x{a} mostra {} linhas", p.tela.y);
        }
        assert_eq!(ponto(UVec2::new(1920, 1080)), Ponto { lado: 4, tela: UVec2::new(480, 270) });
        assert!(ponto(UVec2::new(1, 1)).tela.min_element() >= 2);
    }
}
