//! O traço do jogo: o motor desenha numa tela de 480 por 270, e esta passada troca cada ponto por uma das cores da paleta do lugar.
//!
//! O que faz parecer desenhado, e não uma foto encolhida:
//!  - paleta curta, que muda de lugar para lugar: é a cor que diz onde se está;
//!  - sombra entalhada: entre um tom e outro não há pontilhado, há riscos, como na madeira de um cordel;
//!  - contorno na cor mais escura da paleta em volta do que está de pé, e fio claro na quina virada para a luz.
use bevy::core_pipeline::prepass::ViewPrepassTextures;
use bevy::core_pipeline::tonemapping::tonemapping;
use bevy::core_pipeline::{Core3d, Core3dSystems, FullscreenShader};
use bevy::prelude::*;
use bevy::render::extract_component::{ComponentUniforms, DynamicUniformIndex, ExtractComponent, ExtractComponentPlugin, UniformComponentPlugin};
use bevy::render::render_resource::binding_types::{texture_2d, texture_depth_2d, uniform_buffer};
use bevy::render::render_resource::*;
use bevy::render::renderer::{RenderContext, ViewQuery};
use bevy::render::view::{ExtractedView, ViewTarget};
use bevy::render::{RenderApp, RenderStartup};

/// Pontos da tela do jogo. Cabe 4 vezes certinho em 1080p.
pub const TELA: UVec2 = UVec2::new(480, 270);
/// pontos por metro na horizontal
pub const PPM: f32 = 32.0;
/// quanto um metro de chão encolhe para o fundo, e quanto um metro de parede encolhe para cima
pub const FUNDO: f32 = 0.75;
pub const ALTO: f32 = 0.661_438;
pub const CORES: usize = 32;

/// A paleta do lugar e os ajustes do traço. Vai na câmera.
#[derive(Component, Clone, Copy, ExtractComponent, ShaderType)]
#[extract_app(RenderApp)]
pub struct Traco {
    /// rgb em Oklab, w = 1 nas que valem
    pub paleta: [Vec4; CORES],
    /// x: força do risco; y: quantas cores; z: quanta luz sobra em volta da pessoa; w: 1 com o contorno claro nela
    pub ajuste: Vec4,
}

impl Traco {
    pub fn novo(hex: &str) -> Self {
        let cores: Vec<Vec4> = hex.split_whitespace().map(|h| oklab(Color::from(Srgba::hex(h).unwrap_or_else(|_| panic!("cor torta na paleta: {h}"))).to_linear())).collect();
        let mut paleta = [Vec4::ZERO; CORES];
        for (p, c) in paleta.iter_mut().zip(&cores) {
            *p = *c;
        }
        Self { paleta, ajuste: Vec4::new(1.0, cores.len().min(CORES) as f32, 1.0, 0.0) }
    }
}

/// Nesta conta, distância entre cores é parecida com a que o olho vê.
fn oklab(c: LinearRgba) -> Vec4 {
    let l = (0.41222147 * c.red + 0.53633254 * c.green + 0.05144599 * c.blue).cbrt();
    let m = (0.2119035 * c.red + 0.6806995 * c.green + 0.10739696 * c.blue).cbrt();
    let s = (0.08830246 * c.red + 0.28171884 * c.green + 0.6299787 * c.blue).cbrt();
    Vec4::new(0.21045426 * l + 0.7936178 * m - 0.004072047 * s, 1.9779985 * l - 2.4285922 * m + 0.4505937 * s, 0.025904037 * l + 0.78277177 * m - 0.80867577 * s, 1.0)
}

pub fn plugin(app: &mut App) {
    app.add_plugins((ExtractComponentPlugin::<Traco>::default(), UniformComponentPlugin::<Traco>::default()));
    let Some(r) = app.get_sub_app_mut(RenderApp) else { return };
    r.add_systems(RenderStartup, prepara).add_systems(Core3d, desenha.in_set(Core3dSystems::PostProcess).before(tonemapping));
}

#[derive(Resource)]
struct Cano {
    layout: BindGroupLayoutDescriptor,
    id: CachedRenderPipelineId,
}

fn prepara(mut cmd: Commands, arquivos: Res<AssetServer>, tela: Res<FullscreenShader>, cache: Res<PipelineCache>) {
    let layout = BindGroupLayoutDescriptor::new(
        "traco",
        &BindGroupLayoutEntries::sequential(
            ShaderStages::FRAGMENT,
            (texture_2d(TextureSampleType::Float { filterable: false }), texture_depth_2d(), texture_2d(TextureSampleType::Float { filterable: false }), uniform_buffer::<Traco>(true)),
        ),
    );
    let id = cache.queue_render_pipeline(RenderPipelineDescriptor {
        label: Some("traco".into()),
        layout: vec![layout.clone()],
        vertex: tela.to_vertex_state(),
        fragment: Some(FragmentState {
            shader: arquivos.load("sombra/traco.wesl"),
            targets: vec![Some(ColorTargetState { format: TextureFormat::Rgba16Float, blend: None, write_mask: ColorWrites::ALL })],
            ..default()
        }),
        ..default()
    });
    cmd.insert_resource(Cano { layout, id });
}

fn desenha(view: ViewQuery<(&ViewTarget, &ExtractedView, &ViewPrepassTextures, &DynamicUniformIndex<Traco>)>, cano: Res<Cano>, cache: Res<PipelineCache>, dados: Res<ComponentUniforms<Traco>>, mut ctx: RenderContext) {
    let (alvo, _, antes, indice) = view.into_inner();
    let (Some(p), Some(fundo), Some(normal), Some(dados)) = (cache.get_render_pipeline(cano.id), antes.depth_only_view(), antes.normal_view(), dados.uniforms().binding()) else { return };
    let troca = alvo.post_process_write();
    let grupo = ctx.render_device().create_bind_group("traco", &cache.get_bind_group_layout(&cano.layout), &BindGroupEntries::sequential((troca.source, fundo, normal, dados)));
    let mut passada = ctx.begin_tracked_render_pass(RenderPassDescriptor {
        label: Some("traco"),
        color_attachments: &[Some(RenderPassColorAttachment { view: troca.destination, depth_slice: None, resolve_target: None, ops: Operations::default() })],
        ..default()
    });
    passada.set_render_pipeline(p);
    passada.set_bind_group(0, &grupo, &[indice.index()]);
    passada.draw(0..3, 0..1);
}
