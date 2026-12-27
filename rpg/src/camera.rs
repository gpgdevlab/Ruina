//! Câmera por cima do ombro, com trava de mira e tremor.
use bevy::anti_alias::taa::TemporalAntiAliasing;
use bevy::camera::Hdr;
use bevy::core_pipeline::tonemapping::Tonemapping;
use bevy::light::VolumetricFog;
use bevy::pbr::ScreenSpaceAmbientOcclusion;
use bevy::post_process::bloom::Bloom;
use bevy::post_process::effect_stack::Vignette;
use bevy::prelude::*;
use bevy::render::view::{ColorGrading, ColorGradingGlobal, ColorGradingSection, NoIndirectDrawing};

use crate::comando::{Comando, Fase};
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::mapa::Mapa;

#[derive(Component)]
pub struct CameraJogo {
    pub giro: f32,
    pub altura: f32,
    pub dist: f32,
    pub alvo: Option<Entity>,
    /// 0..1, some sozinho
    pub tremor: f32,
    foco: Vec3,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (trava, segue).chain().in_set(Fase::Mostrar));
}

fn cria(mut cmd: Commands, imagens: ResMut<Assets<Image>>) {
    cmd.spawn((
        Camera3d::default(),
        CameraJogo { giro: 0.0, altura: 0.12, dist: 4.3, alvo: None, tremor: 0.0, foco: Vec3::new(0.0, 1.4, 11.0) },
        Projection::Perspective(PerspectiveProjection { fov: 0.86, near: 0.1, far: 120.0, ..default() }),
        Transform::from_xyz(0.0, 2.0, 16.0),
        Hdr,
        Msaa::Off,
        TemporalAntiAliasing::default(),
        Tonemapping::TonyMcMapface,
        Bloom { intensity: 0.22, ..Bloom::NATURAL },
        ScreenSpaceAmbientOcclusion::default(),
        VolumetricFog { ambient_intensity: 0.02, ambient_color: Color::srgb(0.45, 0.55, 0.9), step_count: 40, ..default() },
        // sombra puxando para o azul e luz para o laranja: o contraste frio/quente que dá o tom de cinema
        ColorGrading {
            global: ColorGradingGlobal { post_saturation: 1.16, exposure: 0.95, ..default() },
            shadows: ColorGradingSection { lift: 0.004, contrast: 1.04, ..default() },
            midtones: ColorGradingSection { contrast: 1.06, ..default() },
            highlights: ColorGradingSection { saturation: 1.05, ..default() },
        },
        Vignette { intensity: 0.32, ..default() },
        crate::cena::luz_ambiente(imagens),
        // desenho indireto pela placa falha em alguns drivers, e com ~500 objetos não faz diferença de velocidade
        NoIndirectDrawing,
    ));
}

fn trava(comando: Res<Comando>, mut cam: Single<&mut CameraJogo>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(Entity, &Transform, &Inimigo)>) {
    if comando.trava {
        cam.alvo = if cam.alvo.is_some() {
            None
        } else {
            inimigos
                .iter()
                .filter(|(_, t, i)| i.vivo() && t.translation.distance(heroi.translation) < 14.0)
                .min_by(|a, b| a.1.translation.distance(heroi.translation).total_cmp(&b.1.translation.distance(heroi.translation)))
                .map(|x| x.0)
        };
    }
    if cam.alvo.is_some_and(|e| inimigos.get(e).map_or(true, |x| !x.2.vivo())) {
        cam.alvo = None;
    }
}

/// Aproximação suave que dá o mesmo resultado em 30 ou 144 quadros por segundo.
pub fn suave(rapidez: f32, dt: f32) -> f32 {
    1.0 - (-rapidez * dt).exp()
}

fn segue(comando: Res<Comando>, tempo: Res<Time>, real: Res<Time<Real>>, mapa: Res<Mapa>, cam: Single<(&mut CameraJogo, &mut Transform), Without<Heroi>>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<&Transform, (With<Inimigo>, Without<CameraJogo>, Without<Heroi>)>) {
    let (mut c, mut t) = cam.into_inner();
    let dt = tempo.delta_secs();
    if let Some(a) = c.alvo.and_then(|e| inimigos.get(e).ok()) {
        let d = a.translation - heroi.translation;
        let quer = (-d.x).atan2(-d.z);
        let dif = (quer - c.giro + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
        c.giro += dif * suave(6.0, dt);
        c.altura += (0.20 - c.altura) * suave(4.0, dt);
    } else {
        c.giro -= comando.olhar.x;
        c.altura = (c.altura + comando.olhar.y).clamp(-0.35, 1.05);
    }
    let quer = heroi.translation + Vec3::Y * 1.38;
    c.foco = c.foco.lerp(quer, suave(14.0, dt));
    let giro = Quat::from_euler(EulerRot::YXZ, c.giro, -c.altura, 0.0);
    // olha um pouco por cima do ombro direito, para o herói não tapar o que está na frente
    let ombro = giro * Vec3::X * 0.38;
    let mut p = c.foco + ombro + giro * Vec3::Z * c.dist;
    p.x = p.x.clamp(-mapa.larg - 0.2, mapa.larg + 0.2);
    p.z = p.z.min(mapa.z1 + 1.2);
    p.y = p.y.max(0.35);
    let s = real.elapsed_secs();
    let k = c.tremor * c.tremor * 0.10;
    let treme = Vec3::new((s * 61.0).sin(), (s * 73.0 + 1.0).sin(), (s * 53.0 + 2.0).sin()) * k;
    c.tremor = (c.tremor - real.delta_secs() * 2.6).max(0.0);
    *t = Transform::from_translation(p + treme).looking_at(c.foco + ombro, Vec3::Y);
}
