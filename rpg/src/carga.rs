//! Tela de carregamento. Além de ler os arquivos, a placa de vídeo precisa compilar os materiais;
//! sem esperar isso, o jogo começaria com pedaços do templo invisíveis.
use std::sync::atomic::{AtomicUsize, Ordering};

use bevy::light::{EnvironmentMapLight, GeneratedEnvironmentMapLight};
use bevy::pbr::generate::{GeneratorBindGroups, GeneratorPipelines};
use bevy::prelude::*;
use bevy::render::render_resource::PipelineCache;
use bevy::render::{Render, RenderApp, RenderSystems};

use crate::boneco::{Animador, Corpo};

/// O render do Bevy roda em outro "mundo", então o número atravessa por uma variável atômica.
static FILA: AtomicUsize = AtomicUsize::new(usize::MAX);
/// Quadros desenhados desde que o filtro do mapa de reflexos ficou pronto para rodar.
static REFLEXO: AtomicUsize = AtomicUsize::new(0);

#[derive(Resource, Default)]
pub struct Carga {
    pub pronto: bool,
    calmo: u32,
}

#[derive(Component)]
struct Cortina;

pub fn plugin(app: &mut App) {
    app.init_resource::<Carga>().add_systems(Startup, cortina).add_systems(Update, (espera, firma_reflexo.run_if(any_with_component::<GeneratedEnvironmentMapLight>)));
    if let Some(r) = app.get_sub_app_mut(RenderApp) {
        r.add_systems(Render, |c: Res<PipelineCache>| FILA.store(c.waiting_pipelines().count(), Ordering::Relaxed)).add_systems(Render, conta_reflexo.after(RenderSystems::Render));
    }
}

/// O Bevy refaz o filtro dos reflexos a cada quadro, mesmo com a imagem parada. A nossa nunca muda: depois de pronta, para.
fn firma_reflexo(mut cmd: Commands, q: Query<Entity, (With<GeneratedEnvironmentMapLight>, With<EnvironmentMapLight>)>) {
    // alguns quadros de folga: o desenho anda um atrás da lógica
    if REFLEXO.load(Ordering::Relaxed) > 8 {
        q.iter().for_each(|e| _ = cmd.entity(e).remove::<GeneratedEnvironmentMapLight>());
    }
}

fn conta_reflexo(c: Res<PipelineCache>, p: Option<Res<GeneratorPipelines>>, q: Query<(), With<GeneratorBindGroups>>) {
    let pronto = p.is_some_and(|p| [p.downsample_first, p.downsample_second, p.copy, p.radiance, p.irradiance].iter().all(|&i| c.get_compute_pipeline(i).is_some()));
    if pronto && !q.is_empty() {
        REFLEXO.fetch_add(1, Ordering::Relaxed);
    }
}

fn cortina(mut cmd: Commands, mut tempo: ResMut<Time<Virtual>>, arquivos: Res<AssetServer>) {
    tempo.pause();
    cmd.spawn((Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..default() }, BackgroundColor(Color::srgb(0.012, 0.012, 0.02)), GlobalZIndex(10), Cortina))
        .with_child((Text::new("Acendendo a fornalha..."), crate::tela::letra(&arquivos, 22.0), TextColor(Color::srgb(0.95, 0.55, 0.25))));
}

fn espera(mut cmd: Commands, mut c: ResMut<Carga>, mut tempo: ResMut<Time<Virtual>>, arquivos: Res<AssetServer>, cenas: Query<&WorldAssetRoot>, corpos: Query<Has<Animador>, With<Corpo>>, cortina: Query<Entity, With<Cortina>>, teste: Option<Res<crate::foto::Teste>>) {
    if c.pronto {
        return;
    }
    let tudo = corpos.iter().all(|x| x) && cenas.iter().all(|x| arquivos.is_loaded_with_dependencies(&x.0)) && (FILA.load(Ordering::Relaxed) == 0 || teste.as_ref().is_some_and(|t| t.sem_tela));
    // a fila pode zerar por um instante entre uma leva e outra: só vale se ficar calma por vários quadros
    c.calmo = if tudo { c.calmo + 1 } else { 0 };
    if c.calmo > 5 {
        c.pronto = true;
        tempo.unpause();
        cortina.iter().for_each(|e| cmd.entity(e).despawn());
    }
}
