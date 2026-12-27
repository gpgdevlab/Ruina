//! O que aparece por cima do jogo: vida do herói, vida do inimigo ferido, o que ele diz e a ajuda de controles.
use bevy::prelude::*;

use crate::bicho::{Afago, Bicho, Bichos};
use crate::bolsa::{Bolsa, ESPACOS};
use crate::camera::CameraJogo;
use crate::coisa::Catalogo;
use crate::comando::Fase;
use crate::fatos::Fatos;
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::materia::Regras;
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
/// quadradinho da bolsa, com o número dele
#[derive(Component)]
struct Espaco(usize);
#[derive(Component)]
struct Icone(usize);
/// barrinha de quanto resta dentro
#[derive(Component)]
struct Nivel(usize);
#[derive(Component)]
struct NomeNaMao;
#[derive(Component)]
struct Estados;

const TINTA: Color = Color::srgb(0.96, 0.90, 0.80);

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (atualiza, ajuda, legenda, bolsa, estados).in_set(Fase::Mostrar));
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
    // como ele está: molhado, com óleo, bêbado, em chamas
    cmd.spawn((Text::default(), letra(&arquivos, 19.0), TextColor(TINTA), TextShadow::default(), Node { position_type: PositionType::Absolute, left: px(36), bottom: px(50), ..default() }, Estados));
    cmd.spawn(Node { position_type: PositionType::Absolute, width: percent(100), bottom: px(28), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, row_gap: px(5), ..default() }).with_children(|c| {
        c.spawn((Text::default(), letra(&arquivos, 19.0), TextColor(TINTA.with_alpha(0.85)), TextShadow::default(), NomeNaMao));
        c.spawn(Node { column_gap: px(7), ..default() }).with_children(|c| {
            for i in 0..ESPACOS {
                c.spawn((
                    Node { width: px(50), height: px(50), border: UiRect::all(px(2)), align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..default() },
                    BackgroundColor(Color::srgba(0.02, 0.02, 0.04, 0.55)),
                    BorderColor::all(TINTA.with_alpha(0.25)),
                    Espaco(i),
                ))
                .with_children(|c| {
                    c.spawn((ImageNode::default(), Node { width: px(42), height: px(42), ..default() }, Visibility::Hidden, Icone(i)));
                    c.spawn((Node { position_type: PositionType::Absolute, left: px(3), bottom: px(2), width: px(0), height: px(3), ..default() }, BackgroundColor(TINTA), Nivel(i)));
                });
            }
        });
    });
    cmd.spawn(Node { position_type: PositionType::Absolute, width: percent(100), bottom: px(128), justify_content: JustifyContent::Center, ..default() }).with_child((
        Text::default(),
        letra(&arquivos, 27.0),
        TextColor(TINTA),
        TextShadow::default(),
        TextLayout { justify: Justify::Center, ..default() },
        Node { max_width: px(780), ..default() },
        Legenda,
    ));
    cmd.spawn((
        Text::new("WASD anda · Shift corre · Mouse olha\nClique golpeia · Botão direito, golpe pesado\nEspaço esquiva · Q trava a mira\nE pega, olha ou faz carinho · Roda ou 1 a 5 escolhe\nF bebe (segure para derramar) · R arremessa\nG qualidade · H esconde esta ajuda"),
        letra(&arquivos, 19.0),
        TextColor(TINTA.with_alpha(0.75)),
        TextLayout { justify: Justify::Right, ..default() },
        Node { position_type: PositionType::Absolute, right: px(36), bottom: px(30), ..default() },
        if teste.is_some() { Visibility::Hidden } else { Visibility::Visible },
        Ajuda,
    ));
}

/// A fala do herói e, quando ele está calado, o convite para olhar o que está perto.
fn legenda(fala: Res<Fala>, memoria: Res<Memoria>, bolsa: Res<Bolsa>, cat: Res<Catalogo>, afago: Res<Afago>, bichos: Res<Bichos>, bando: Query<&Bicho>, controles: Query<&Gamepad>, l: Single<(&mut Text, &mut TextColor), With<Legenda>>) {
    let (mut texto, mut cor) = l.into_inner();
    let tecla = if controles.is_empty() { "E" } else { "A" };
    let (frase, alfa) = if fala.resta > 0.0 {
        (fala.texto.clone(), (fala.resta * 3.0).min(1.0))
    } else if let Some((_, tipo)) = bolsa.perto {
        (format!("{tecla} · pegar {}", cat.tipos[tipo].nome), 0.6)
    } else if let Some(i) = fala.perto {
        (format!("{tecla} · olhar {}", memoria.0[i].nome), 0.6)
    } else if let Some(b) = afago.perto.and_then(|e| bando.get(e).ok()) {
        (format!("{tecla} · carinho ({})", bichos.especies[b.especie].nome), 0.6)
    } else {
        (String::new(), 0.0)
    };
    // só mexe quando muda: trocar o texto faz o Bevy refazer o desenho das letras
    if texto.0 != frase {
        texto.0 = frase;
    }
    cor.set_if_neq(TextColor(TINTA.with_alpha(alfa)));
}

#[allow(clippy::type_complexity)]
fn bolsa(
    b: Res<Bolsa>,
    cat: Res<Catalogo>,
    regras: Res<Regras>,
    arquivos: Res<AssetServer>,
    mut quadros: Query<(&Espaco, &mut BorderColor)>,
    mut icones: Query<(&Icone, &mut ImageNode, &mut Visibility)>,
    mut niveis: Query<(&Nivel, &mut Node, &mut BackgroundColor)>,
    mut nome: Single<&mut Text, With<NomeNaMao>>,
) {
    if !b.is_changed() {
        return;
    }
    for (e, mut c) in &mut quadros {
        *c = BorderColor::all(TINTA.with_alpha(if e.0 == b.mao { 0.95 } else { 0.22 }));
    }
    for (i, mut img, mut v) in &mut icones {
        *v = Visibility::Hidden;
        if let Some(g) = &b.espacos[i.0] {
            img.image = arquivos.load(format!("icones/{}.png", cat.tipos[g.tipo].id));
            *v = Visibility::Inherited;
        }
    }
    for (i, mut n, mut c) in &mut niveis {
        let (mut parte, mut cor) = (0.0, TINTA);
        if let Some((g, (_, cheio))) = b.espacos[i.0].as_ref().and_then(|g| Some((g, cat.tipos[g.tipo].conteudo.as_ref()?))) {
            parte = g.litros() / cheio;
            // a cor é a do que há dentro, clareada para aparecer no escuro
            if let Some((s, _)) = regras.substancias.iter().zip(g.conteudo).max_by(|a, b| a.1.total_cmp(&b.1)) {
                cor = Color::linear_rgb(s.cor[0] + 0.12, s.cor[1] + 0.15 + 0.3 * (1.0 - s.cor[3]), s.cor[2] + 0.12 + 0.6 * (1.0 - s.cor[3]));
            }
        }
        n.width = px(40.0 * parte);
        c.0 = cor;
    }
    let mut texto = b.na_mao().map_or(String::new(), |g| {
        let vazia = cat.tipos[g.tipo].conteudo.is_some() && g.litros() < 0.005;
        format!("{}{}", cat.tipos[g.tipo].nome, if vazia { " (vazia)" } else { "" })
    });
    for (tipo, n) in &b.colecao {
        texto += &format!("{}{} × {n}", if texto.is_empty() { "" } else { "   ·   " }, cat.tipos[*tipo].nome);
    }
    nome.0 = texto;
}

fn estados(f: Res<Fatos>, t: Single<(&mut Text, &mut TextColor), With<Estados>>) {
    let (mut t, mut c) = t.into_inner();
    let tem = |n: &str, min: u32| f.quantos(n) >= min;
    let v: Vec<&str> = [("em chamas", tem("agora:em_chamas", 1)), ("coberto de óleo", tem("agora:com_oleo", 25)), ("molhado", tem("agora:molhado", 25)), ("caindo de bêbado", tem("agora:bebado", 130)), ("bêbado", tem("agora:bebado", 45) && !tem("agora:bebado", 130))].iter().filter(|x| x.1).map(|x| x.0).collect();
    let novo = v.join(" · ");
    if t.0 != novo {
        t.0 = novo;
        c.0 = if tem("agora:em_chamas", 1) { Color::srgb(1.0, 0.55, 0.25) } else { TINTA };
    }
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
