//! O que aparece por cima do jogo: vida do herói, vida do inimigo ferido e a ajuda de controles.
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::heroi::{Heroi, VIDA};
use crate::inimigo::Inimigo;

#[derive(Component)]
struct BarraHeroi;
#[derive(Component)]
struct BarraInimigo;
#[derive(Component)]
struct CheiaInimigo;
#[derive(Component)]
struct Ajuda;

const TINTA: Color = Color::srgb(0.96, 0.90, 0.80);

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (atualiza, ajuda));
}

fn cria(mut cmd: Commands) {
    cmd.spawn((
        Node { position_type: PositionType::Absolute, left: px(36), bottom: px(34), width: px(270), height: px(9), border: UiRect::all(px(1)), ..default() },
        BackgroundColor(Color::srgba(0.02, 0.02, 0.04, 0.6)),
        BorderColor::all(TINTA.with_alpha(0.45)),
    ))
    .with_child((Node { width: percent(100), height: percent(100), ..default() }, BackgroundColor(Color::srgb(0.20, 0.72, 0.68)), BarraHeroi));
    cmd.spawn((
        Node { position_type: PositionType::Absolute, width: px(130), height: px(6), ..default() },
        BackgroundColor(Color::srgba(0.02, 0.02, 0.04, 0.6)),
        Visibility::Hidden,
        CheiaInimigo,
    ))
    .with_child((Node { width: percent(100), height: percent(100), ..default() }, BackgroundColor(Color::srgb(0.95, 0.42, 0.14)), BarraInimigo));
    cmd.spawn((
        Text::new("WASD anda   SHIFT corre   MOUSE olha\nCLIQUE golpe   BOTAO DIREITO golpe pesado\nESPACO esquiva   Q trava a mira   H esconde a ajuda"),
        TextFont { font_size: 13.0.into(), ..default() },
        TextColor(TINTA.with_alpha(0.75)),
        TextLayout { justify: Justify::Right, ..default() },
        Node { position_type: PositionType::Absolute, right: px(36), bottom: px(30), ..default() },
        Ajuda,
    ));
}

fn atualiza(
    heroi: Single<&Heroi>,
    mut barra: Single<&mut Node, (With<BarraHeroi>, Without<BarraInimigo>, Without<CheiaInimigo>)>,
    mut dentro: Single<&mut Node, (With<BarraInimigo>, Without<CheiaInimigo>)>,
    caixa: Single<(&mut Node, &mut Visibility), With<CheiaInimigo>>,
    cam: Single<(&Camera, &GlobalTransform, &CameraJogo)>,
    inimigos: Query<(Entity, &Inimigo, &Transform)>,
) {
    barra.width = percent((heroi.vida / VIDA * 100.0).max(0.0));
    let (c, ct, cj) = cam.into_inner();
    let (mut n, mut v) = caixa.into_inner();
    let alvo = inimigos.iter().filter(|(e, i, _)| i.vivo() && (i.ferido < 3.0 || cj.alvo == Some(*e))).min_by(|a, b| a.1.ferido.total_cmp(&b.1.ferido));
    let ponto = alvo.and_then(|(_, i, t)| c.world_to_viewport(ct, t.translation + Vec3::Y * 2.75).ok().map(|p| (p, i.vida / i.cheia)));
    *v = if ponto.is_some() { Visibility::Inherited } else { Visibility::Hidden };
    if let Some((p, k)) = ponto {
        n.left = px(p.x - 65.0);
        n.top = px(p.y);
        dentro.width = percent((k * 100.0).max(0.0));
    }
}

fn ajuda(teclas: Res<ButtonInput<KeyCode>>, mut a: Single<&mut Visibility, With<Ajuda>>) {
    if teclas.just_pressed(KeyCode::KeyH) || std::env::var("SEM_AJUDA").is_ok() && a.is_changed() {
        a.toggle_visible_hidden();
    }
}
