//! O que aparece por cima do jogo: vida do herói, vida do inimigo ferido, o que ele diz e a ajuda de controles.
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::memoria::{Fala, Memoria};
use crate::vida::Vida;

#[derive(Component)]
struct BarraHeroi;
#[derive(Component)]
struct BarraInimigo;
#[derive(Component)]
struct CheiaInimigo;
#[derive(Component)]
struct Ajuda;
#[derive(Component)]
struct Legenda;

const TINTA: Color = Color::srgb(0.96, 0.90, 0.80);

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (atualiza, ajuda, legenda));
}

/// A fonte padrão do Bevy não tem acento, então o jogo usa a própria.
pub fn letra(arquivos: &AssetServer, tamanho: f32) -> TextFont {
    TextFont { font: arquivos.load("fontes/BarlowCondensed-Medium.ttf").into(), font_size: tamanho.into(), ..default() }
}

fn cria(mut cmd: Commands, arquivos: Res<AssetServer>, teste: Option<Res<crate::foto::Teste>>) {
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
    cmd.spawn(Node { position_type: PositionType::Absolute, width: percent(100), bottom: px(74), justify_content: JustifyContent::Center, ..default() }).with_child((
        Text::default(),
        letra(&arquivos, 27.0),
        TextColor(TINTA),
        TextShadow::default(),
        TextLayout { justify: Justify::Center, ..default() },
        Node { max_width: px(780), ..default() },
        Legenda,
    ));
    cmd.spawn((
        Text::new("WASD anda · Shift corre · Mouse olha\nClique golpeia · Botão direito, golpe pesado\nEspaço esquiva · Q trava a mira · E olha de perto\nG qualidade · H esconde esta ajuda"),
        letra(&arquivos, 19.0),
        TextColor(TINTA.with_alpha(0.75)),
        TextLayout { justify: Justify::Right, ..default() },
        Node { position_type: PositionType::Absolute, right: px(36), bottom: px(30), ..default() },
        if teste.is_some() { Visibility::Hidden } else { Visibility::Visible },
        Ajuda,
    ));
}

/// A fala do herói e, quando ele está calado, o convite para olhar o que está perto.
fn legenda(fala: Res<Fala>, memoria: Res<Memoria>, controles: Query<&Gamepad>, l: Single<(&mut Text, &mut TextColor), With<Legenda>>) {
    let (mut texto, mut cor) = l.into_inner();
    let (frase, alfa) = if fala.resta > 0.0 {
        (fala.texto.to_string(), (fala.resta * 3.0).min(1.0))
    } else if let Some(i) = fala.perto {
        let tecla = if controles.is_empty() { "E" } else { "A" };
        (format!("{tecla} · olhar {}", memoria.0[i].nome), 0.6)
    } else {
        (String::new(), 0.0)
    };
    // só mexe quando muda: trocar o texto faz o Bevy refazer o desenho das letras
    if texto.0 != frase {
        texto.0 = frase;
    }
    cor.set_if_neq(TextColor(TINTA.with_alpha(alfa)));
}

fn atualiza(
    heroi: Single<&Vida, With<Heroi>>,
    mut barra: Single<&mut Node, (With<BarraHeroi>, Without<BarraInimigo>, Without<CheiaInimigo>)>,
    mut dentro: Single<&mut Node, (With<BarraInimigo>, Without<CheiaInimigo>)>,
    caixa: Single<(&mut Node, &mut Visibility), With<CheiaInimigo>>,
    cam: Single<(&Camera, &GlobalTransform, &CameraJogo)>,
    inimigos: Query<(Entity, &Inimigo, &Transform, &Vida)>,
) {
    barra.width = percent(heroi.fracao() * 100.0);
    let (c, ct, cj) = cam.into_inner();
    let (mut n, mut v) = caixa.into_inner();
    let alvo = inimigos.iter().filter(|(e, i, _, v)| i.vivo() && (v.ferido < 3.0 || cj.alvo == Some(*e))).min_by(|a, b| a.3.ferido.total_cmp(&b.3.ferido));
    let ponto = alvo.and_then(|(_, _, t, v)| c.world_to_viewport(ct, t.translation + Vec3::Y * 2.75).ok().map(|p| (p, v.fracao())));
    *v = if ponto.is_some() { Visibility::Inherited } else { Visibility::Hidden };
    if let Some((p, k)) = ponto {
        n.left = px(p.x - 65.0);
        n.top = px(p.y);
        dentro.width = percent((k * 100.0).max(0.0));
    }
}

fn ajuda(teclas: Res<ButtonInput<KeyCode>>, mut a: Single<&mut Visibility, With<Ajuda>>) {
    if teclas.just_pressed(KeyCode::KeyH) {
        a.toggle_visible_hidden();
    }
}
