//! Tela de carregamento. Além de ler os arquivos, a placa de vídeo precisa compilar os materiais;
//! sem esperar isso, o jogo começaria com pedaços do templo invisíveis.
use std::sync::atomic::{AtomicUsize, Ordering};

use bevy::prelude::*;
use bevy::render::render_resource::PipelineCache;
use bevy::render::{Render, RenderApp};

use crate::boneco::{Animador, Corpo};

/// O render do Bevy roda em outro "mundo", então o número atravessa por uma variável atômica.
static FILA: AtomicUsize = AtomicUsize::new(usize::MAX);

#[derive(Resource, Default)]
pub struct Carga {
    pub pronto: bool,
    calmo: u32,
}

#[derive(Component)]
struct Cortina;

pub fn plugin(app: &mut App) {
    app.init_resource::<Carga>().add_systems(Startup, cortina).add_systems(Update, espera);
    if let Some(r) = app.get_sub_app_mut(RenderApp) {
        r.add_systems(Render, |c: Res<PipelineCache>| FILA.store(c.waiting_pipelines().count(), Ordering::Relaxed));
    }
}

fn cortina(mut cmd: Commands, mut tempo: ResMut<Time<Virtual>>, arquivos: Res<AssetServer>) {
    tempo.pause();
    cmd.spawn((Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..default() }, BackgroundColor(Color::srgb(0.012, 0.012, 0.02)), GlobalZIndex(10), Cortina))
        .with_child((Text::new("Acendendo a fornalha..."), crate::tela::letra(&arquivos, 26.0), TextColor(Color::srgb(0.95, 0.55, 0.25))));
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
