//! Três níveis de qualidade. A tecla G troca; se o jogo ficar lento, ele mesmo desce um nível.
use bevy::anti_alias::taa::TemporalAntiAliasing;
use bevy::light::{DirectionalLightShadowMap, VolumetricFog};
use bevy::pbr::ScreenSpaceAmbientOcclusion;
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::carga::Carga;

#[derive(Resource, Clone, Copy, PartialEq, Debug)]
pub enum Qualidade {
    Alta,
    Media,
    Baixa,
}

#[derive(Resource, Default)]
struct Medidor {
    media: f32,
    ruim: f32,
    manual: bool,
}

pub fn plugin(app: &mut App) {
    app.insert_resource(Qualidade::Alta).init_resource::<Medidor>().insert_resource(DirectionalLightShadowMap { size: 2048 }).add_systems(Update, (mede, aplica.run_if(resource_changed::<Qualidade>)).chain());
}

pub fn nevoa(passos: u32) -> VolumetricFog {
    VolumetricFog { ambient_intensity: 0.03, ambient_color: Color::srgb(0.55, 0.62, 0.85), step_count: passos, jitter: if passos > 32 { 0.4 } else { 0.0 }, ..default() }
}

fn mede(teclas: Res<ButtonInput<KeyCode>>, tempo: Res<Time<Real>>, carga: Res<Carga>, mut m: ResMut<Medidor>, mut q: ResMut<Qualidade>, teste: Option<Res<crate::foto::Teste>>) {
    if teclas.just_pressed(KeyCode::KeyG) {
        m.manual = true;
        *q = match *q {
            Qualidade::Alta => Qualidade::Media,
            Qualidade::Media => Qualidade::Baixa,
            Qualidade::Baixa => Qualidade::Alta,
        };
    }
    // no modo de teste o render é por software: lento de propósito
    if !carga.pronto || m.manual || teste.is_some() {
        return;
    }
    let dt = tempo.delta_secs();
    m.media += (dt - m.media) * 0.05;
    m.ruim = if m.media > 1.0 / 42.0 { m.ruim + dt } else { 0.0 };
    // só desce depois de 3 s seguidos abaixo de 42 quadros, para não reagir a um engasgo
    if m.ruim > 3.0 && *q != Qualidade::Baixa {
        *q = if *q == Qualidade::Alta { Qualidade::Media } else { Qualidade::Baixa };
        m.ruim = 0.0;
        info!("qualidade desceu para {:?}", *q);
    }
}

fn aplica(mut cmd: Commands, q: Res<Qualidade>, cam: Single<Entity, With<CameraJogo>>, mut sombra: ResMut<DirectionalLightShadowMap>) {
    let mut c = cmd.entity(*cam);
    match *q {
        Qualidade::Alta => {
            c.insert((ScreenSpaceAmbientOcclusion::default(), nevoa(44), TemporalAntiAliasing::default()));
            sombra.size = 2048;
        }
        Qualidade::Media => {
            c.remove::<ScreenSpaceAmbientOcclusion>().insert((nevoa(20), TemporalAntiAliasing::default()));
            sombra.size = 2048;
        }
        Qualidade::Baixa => {
            c.remove::<(ScreenSpaceAmbientOcclusion, VolumetricFog, TemporalAntiAliasing)>();
            sombra.size = 1024;
        }
    }
}
