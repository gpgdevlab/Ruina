//! O que aparece por cima do jogo: vida e ímpeto do herói, os inimigos, o que ele diz, avisos curtos e a ajuda de controles.
use bevy::asset::RenderAssetUsages;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::text::{FontSmoothing, LineHeight};

use crate::arma::{Brasa, Fio, QUENTE};
use crate::bicho::{Afago, Bicho, Bichos};
use crate::bolsa::{Bolsa, ESPACOS};
use crate::build::{Aviso, Build};
use crate::caminho::Ritmo;
use crate::camera::CameraJogo;
use crate::coisa::Catalogo;
use crate::comando::{Comando, Fase, Mira};
use crate::fatos::Fatos;
use crate::heroi::Heroi;
use crate::impacto::Numeros;
use crate::inimigo::Inimigo;
use crate::jornada::{Jornada, Lugar, Perto};
use crate::luta::Armas;
use crate::mapa::{Mapa, Piso};
use crate::materia::{Materia, Regras};
use crate::memoria::{Fala, Memoria};
use crate::pessoa::IMAGEM;
use crate::qualidade::Ponto;
use crate::som::Voz;
use crate::tatico::Tatico;
use crate::vida::Vida;

#[derive(Component)]
struct BarraHeroi;
/// as duas partes do ímpeto
#[derive(Component)]
struct Parte(usize);
#[derive(Component)]
struct NomeArma;
/// caixa de um inimigo: nome, vida e postura
#[derive(Component)]
struct Caixa(usize);
#[derive(Component)]
enum Dentro {
    Nome(usize),
    Vida(usize),
    Postura(usize),
}
/// cantos em volta de quem está na mira
#[derive(Component)]
struct Marca;
/// exclamação na borda da tela: alguém que ele não vê vai atacar
#[derive(Component)]
struct Seta(usize);
#[derive(Component)]
struct Avisos;
#[derive(Component)]
struct Apaga(f32);
/// some sozinha depois de tantos segundos
#[derive(Component)]
struct Ajuda(f32);
/// linha da ajuda que só aparece quando se pede
#[derive(Component)]
struct Extra;
#[derive(Component)]
struct Mirinha;
#[derive(Component)]
struct Mapinha;
#[derive(Component)]
struct Faixa;
#[derive(Component)]
struct Titulo(usize);
#[derive(Component)]
struct Velas;
#[derive(Component)]
struct NumeroVelas;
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

pub const TINTA: Color = Color::srgb(0.96, 0.90, 0.80);
pub const OURO: Color = Color::srgb(1.0, 0.76, 0.36);
pub const FUNDO: Color = Color::srgb(0.055, 0.050, 0.070);
/// quantas barras e quantas setas existem prontas
const CAIXAS: usize = 6;
const SETAS: usize = 4;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (vida, inimigos, setas, avisos, ajuda, legenda, bolsa, estados, mirinha, titulo, destaca, mapinha).in_set(Fase::Mostrar));
}

/// O que se precisa saber no primeiro minuto. O resto só aparece com H.
const ESSENCIAL: usize = 6;
const AJUDA: [(&str, &str); 14] = [
    ("WASD", "anda"),
    ("Mouse", "mira"),
    ("Clique", "golpeia"),
    ("Espaço", "esquiva"),
    ("E", "pega, olha, desce"),
    ("Tab", "para o tempo na luta"),
    ("Shift", "corre"),
    ("Direito", "golpe pesado"),
    ("Ctrl", "defende, e na hora certa apara"),
    ("F", "bebe; segurando, derrama"),
    ("R", "arremessa"),
    ("Roda", "escolhe o que está na mão"),
    ("Q  X  I", "trava a mira, troca de arma, ficha"),
    ("N  Esc", "números de dano, menu"),
];

/// Letra de quadradinhos, com acento. Só fica inteira em múltiplos de 11: abaixo disso não se lê, no meio disso ela entorta.
pub const LETRA: f32 = 11.0;

pub fn letra(arquivos: &AssetServer, tamanho: f32) -> TextFont {
    TextFont { font: arquivos.load("fontes/templo.ttf").into(), font_size: tamanho.into(), font_smoothing: FontSmoothing::None, ..default() }
}

/// As letras são altas, mas quase todas usam só o meio: linha apertada junta melhor o que é da mesma frase.
pub const LINHA: LineHeight = LineHeight::Px(12.0);
pub const SOMBRA: TextShadow = TextShadow { offset: Vec2::ONE, color: Color::srgb(0.04, 0.03, 0.07) };
/// Fundo escuro das barras.
const VAZIO: Color = Color::srgba(0.05, 0.03, 0.08, 0.85);

fn cria(mut cmd: Commands, arquivos: Res<AssetServer>, teste: Option<Res<crate::foto::Teste>>) {
    let solto = |n: Node| Node { position_type: PositionType::Absolute, ..n };
    let fonte = letra(&arquivos, LETRA);
    let texto = |cor: Color| (Text::default(), fonte.clone(), LINHA, TextColor(cor), SOMBRA);
    cmd.spawn((solto(Node { left: px(8), bottom: px(8), width: px(80), height: px(6), border: UiRect::all(px(1)), ..default() }), BackgroundColor(VAZIO), BorderColor::all(Color::srgb(0.05, 0.03, 0.08))))
        .with_child((Node { width: percent(100), height: percent(100), ..default() }, BackgroundColor(Color::srgb(0.345, 0.706, 0.549)), BarraHeroi));
    // ímpeto: duas partes, cada uma paga uma habilidade
    for i in 0..2 {
        cmd.spawn((solto(Node { left: px(8 + 41 * i), bottom: px(15), width: px(39), height: px(4), border: UiRect::all(px(1)), ..default() }), BackgroundColor(VAZIO), BorderColor::all(Color::srgb(0.05, 0.03, 0.08))))
            .with_child((Node { width: percent(0), height: percent(100), ..default() }, BackgroundColor(OURO), Parte(i)));
    }
    cmd.spawn((texto(TINTA), solto(Node { left: px(8), bottom: px(21), ..default() }), NomeArma));
    // como ele está: molhado, com óleo, bêbado, em chamas
    cmd.spawn((texto(TINTA), solto(Node { left: px(8), bottom: px(33), ..default() }), Estados));
    for i in 0..CAIXAS {
        cmd.spawn((solto(Node { width: px(60), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, justify_content: JustifyContent::FlexEnd, height: px(24), ..default() }), GlobalZIndex(-2), Visibility::Hidden, Caixa(i))).with_children(|c| {
            // o texto cresce para os lados e para cima; sem isto ele espremia as barras até sumirem
            c.spawn((texto(TINTA), TextLayout { justify: Justify::Center, linebreak: LineBreak::NoWrap, ..default() }, Node { flex_shrink: 0.0, margin: UiRect::bottom(px(1)), ..default() }, Dentro::Nome(i)));
            for (alto, cor, qual) in [(4, Color::srgb(1.0, 0.29, 0.11), Dentro::Vida(i)), (3, OURO, Dentro::Postura(i))] {
                c.spawn((Node { width: px(32), height: px(alto), border: UiRect { bottom: px(1), left: px(1), right: px(1), top: px(if alto == 4 { 1 } else { 0 }) }, flex_shrink: 0.0, ..default() }, BackgroundColor(VAZIO), BorderColor::all(Color::srgb(0.05, 0.03, 0.08))))
                    .with_child((Node { width: percent(100), height: percent(100), ..default() }, BackgroundColor(cor), qual));
            }
        });
    }
    let desenho = |n: &str| ImageNode::new(arquivos.load(format!("icones/{n}.png")));
    cmd.spawn((desenho("alvo"), solto(Node { width: px(17), height: px(13), ..default() }), GlobalZIndex(-1), Visibility::Hidden, Marca));
    cmd.spawn((desenho("mira"), solto(Node { width: px(11), height: px(11), ..default() }), GlobalZIndex(8), Pickable::IGNORE, Visibility::Hidden, Mirinha));
    for i in 0..SETAS {
        cmd.spawn((desenho("aviso"), solto(Node { width: px(5), height: px(9), ..default() }), Visibility::Hidden, Seta(i)));
    }
    cmd.spawn((solto(Node { right: px(8), top: px(72), flex_direction: FlexDirection::Column, align_items: AlignItems::FlexEnd, row_gap: px(2), ..default() }), Avisos));
    cmd.spawn(solto(Node { width: percent(100), bottom: px(6), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, row_gap: px(2), ..default() })).with_children(|c| {
        c.spawn((texto(TINTA), NomeNaMao));
        c.spawn(Node { column_gap: px(2), ..default() }).with_children(|c| {
            for i in 0..ESPACOS {
                c.spawn((Node { width: px(22), height: px(22), border: UiRect::all(px(1)), align_items: AlignItems::Center, justify_content: JustifyContent::Center, ..default() }, BackgroundColor(VAZIO.with_alpha(0.6)), BorderColor::all(TINTA.with_alpha(0.25)), Espaco(i))).with_children(|c| {
                    c.spawn((ImageNode::default(), Node { width: px(18), height: px(18), ..default() }, Visibility::Hidden, Icone(i)));
                    c.spawn((solto(Node { left: px(1), bottom: px(1), width: px(0), height: px(1), ..default() }), BackgroundColor(TINTA), Nivel(i)));
                });
            }
        });
    });
    cmd.spawn(solto(Node { width: percent(100), bottom: px(50), justify_content: JustifyContent::Center, ..default() })).with_child((texto(TINTA), TextLayout { justify: Justify::Center, ..default() }, Node { max_width: px(300), ..default() }, Legenda));
    // o nome do lugar, ao chegar
    cmd.spawn((solto(Node { width: percent(100), top: px(8), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, row_gap: px(1), ..default() }), Faixa)).with_children(|c| {
        c.spawn((Text::default(), letra(&arquivos, LETRA * 2.0), TextColor(OURO.with_alpha(0.0)), SOMBRA, Titulo(0)));
        c.spawn((texto(TINTA.with_alpha(0.0)), Titulo(1)));
    });
    // velas de quem ficou pelo caminho
    cmd.spawn((solto(Node { left: px(8), top: px(8), column_gap: px(3), align_items: AlignItems::Center, ..default() }), Visibility::Hidden, Velas)).with_children(|c| {
        c.spawn((desenho("vela"), Node { width: px(5), height: px(9), ..default() }));
        c.spawn((texto(TINTA), NumeroVelas));
    });
    cmd.spawn((solto(Node { right: px(8), top: px(8), ..default() }), ImageNode::default(), Visibility::Hidden, Mapinha));
    let mostra = |sim| if sim && teste.is_none() { Visibility::Inherited } else { Visibility::Hidden };
    cmd.spawn((solto(Node { left: px(8), top: px(24), flex_direction: FlexDirection::Column, padding: UiRect::all(px(6)), row_gap: px(1), ..default() }), BackgroundColor(FUNDO.with_alpha(0.82)), mostra(true), Ajuda(25.0))).with_children(|c| {
        for (i, (tecla, faz)) in AJUDA.into_iter().enumerate() {
            let linha = c.spawn(Node { display: if i < ESSENCIAL { Display::Flex } else { Display::None }, ..default() }).with_children(|c| {
                c.spawn((Text::new(tecla), fonte.clone(), LINHA, TextColor(OURO), Node { width: px(48), ..default() }));
                c.spawn((Text::new(faz), fonte.clone(), LINHA, TextColor(TINTA)));
            }).id();
            if i >= ESSENCIAL {
                c.commands().entity(linha).insert(Extra);
            }
        }
        c.spawn((Text::new("H mostra tudo e esconde"), fonte.clone(), LINHA, TextColor(TINTA.with_alpha(0.6)), Node { margin: UiRect::top(px(3)), ..default() }));
    });
}

/// A cruzinha do mouse. O cursor do sistema fica escondido: ele teria outro tamanho e outro traço.
fn mirinha(comando: Res<Comando>, ponto: Res<Ponto>, ritmo: Res<Ritmo>, q: Single<(&mut Node, &mut Visibility), With<Mirinha>>) {
    let (mut n, mut v) = q.into_inner();
    let Mira::Ponto(p) = comando.mira else {
        v.set_if_neq(Visibility::Hidden);
        return;
    };
    v.set_if_neq(if ritmo.pausa { Visibility::Hidden } else { Visibility::Inherited });
    let p = (p * ponto.tela.as_vec2()).floor();
    (n.left, n.top) = (px(p.x - 5.0), px(p.y - 5.0));
}

/// Quando a briga aperta, a pessoa ganha um contorno claro; quando ela cai, tudo em volta escurece.
fn destaca(tempo: Res<Time>, heroi: Single<(&Heroi, &Transform)>, inimigos: Query<(&Transform, &crate::inimigo::Inimigo)>, mut traco: Single<&mut crate::pixel::Traco>, mut fica: Local<f32>) {
    let (h, t) = *heroi;
    let em_volta = inimigos.iter().filter(|(x, i)| i.vivo() && i.cacando() && x.translation.distance(t.translation) < 3.2).count();
    // sai um pouco depois de precisar, para não piscar
    *fica = if em_volta >= 2 { 0.8 } else { (*fica - tempo.delta_secs()).max(0.0) };
    let luz = if let crate::heroi::Estado::Caido { t } = h.estado { 1.0 - 0.62 * ((t - 0.3) / 1.2).clamp(0.0, 1.0) } else { 1.0 };
    let quer = (luz, (*fica > 0.0) as i32 as f32);
    if (traco.ajuste.z, traco.ajuste.w) != quer {
        (traco.ajuste.z, traco.ajuste.w) = quer;
    }
}

fn titulo(l: Res<Lugar>, j: Res<Jornada>, ritmo: Res<Ritmo>, heroi: Single<&Heroi>, mut faixa: Single<&mut Node, With<Faixa>>, mut q: Query<(&Titulo, &mut Text, &mut TextColor, &mut Visibility), Without<Velas>>, velas: Single<&mut Visibility, With<Velas>>, mut n: Single<&mut Text, (With<NumeroVelas>, Without<Titulo>)>) {
    // quem caiu merece o meio da tela. Um lugar, não: fica lá no alto, e some se a briga começar
    let caiu = matches!(heroi.estado, crate::heroi::Estado::Caido { .. });
    let topo = px(if caiu { 46.0 } else { 8.0 });
    if faixa.top != topo {
        faixa.top = topo;
    }
    let k = if ritmo.pausa || ritmo.tatico || heroi.em_luta && !caiu { 0.0 } else { (l.titulo.2.min(1.0) * (4.0 - l.titulo.2).max(0.0)).clamp(0.0, 1.0) };
    for (t, mut texto, mut cor, mut v) in &mut q {
        // a sombra da letra não acompanha a cor: some junto com o texto
        v.set_if_neq(if k > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
        let quer = if t.0 == 0 { &l.titulo.0 } else { &l.titulo.1 };
        if texto.0 != *quer {
            texto.0.clone_from(quer);
        }
        // aparece aos degraus, como o resto do jogo
        cor.set_if_neq(TextColor(if t.0 == 0 { OURO } else { TINTA }.with_alpha((k * 4.0).ceil() / 4.0)));
    }
    velas.into_inner().set_if_neq(if j.velas > 0 { Visibility::Inherited } else { Visibility::Hidden });
    let quer = j.velas.to_string();
    if n.0 != quer {
        n.0 = quer;
    }
}

/// Um ponto por quadrado, só das salas em que já se pisou (e um pedaço de corredor em volta).
fn mapinha(tempo: Res<Time<Real>>, mapa: Res<Mapa>, j: Res<Jornada>, lugar: Res<Lugar>, heroi: Single<&Transform, With<Heroi>>, mut imagens: ResMut<Assets<Image>>, q: Single<(&mut ImageNode, &mut Visibility), With<Mapinha>>, mut espera: Local<f32>) {
    *espera -= tempo.delta_secs();
    let (mut no, mut v) = q.into_inner();
    v.set_if_neq(if j.na_nave() { Visibility::Hidden } else { Visibility::Inherited });
    if *espera > 0.0 || j.na_nave() {
        return;
    }
    *espera = 0.15;
    let (nx, nz) = (mapa.nx as i32, mapa.nz as i32);
    let mut p = vec![0u8; (nx * nz * 4) as usize];
    let mut poe = |c: IVec2, cor: [u8; 4]| {
        if c.x >= 0 && c.y >= 0 && c.x < nx && c.y < nz {
            let o = ((c.y * nx + c.x) * 4) as usize;
            p[o..o + 4].copy_from_slice(&cor);
        }
    };
    for (i, (canto, tam)) in j.vistas.iter().filter_map(|i| Some((i, mapa.salas.get(*i)?))) {
        let aqui = mapa.sala_de(heroi.translation) == Some(*i);
        for c in (-4..tam.y + 4).flat_map(|z| (-4..tam.x + 4).map(move |x| IVec2::new(x, z) + *canto)) {
            if mapa.anda(c) && mapa.sala_de(mapa.centro(c)).is_none_or(|s| s == *i) {
                poe(c, if mapa.piso(c) == Piso::Canal { [196, 80, 40, 230] } else if mapa.piso(c) == Piso::Rego { [63, 140, 128, 230] } else if aqui { [147, 128, 138, 230] } else { [90, 74, 96, 230] });
            }
        }
    }
    if let Some(b) = mapa.boca.filter(|b| mapa.sala_de(*b).is_some_and(|s| j.vistas.contains(&s))) {
        let c = mapa.quadrado(b);
        (0..9).for_each(|k| poe(c + IVec2::new(k % 3 - 1, k / 3 - 1), if lugar.aberta { [255, 186, 90, 255] } else { [196, 40, 24, 255] }));
    }
    let h = mapa.quadrado(heroi.translation);
    (0..4).for_each(|k| poe(h + IVec2::new(k % 2, k / 2), [255, 240, 184, 255]));
    let t = Extent3d { width: nx as u32, height: nz as u32, depth_or_array_layers: 1 };
    let nova = Image::new(t, TextureDimension::D2, p, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD);
    no.image = imagens.add(nova);
}

/// A fala do herói e, quando ele está calado, o convite para olhar o que está perto.
#[allow(clippy::too_many_arguments)]
fn legenda(ritmo: Res<Ritmo>, lugar: Res<Lugar>, fala: Res<Fala>, memoria: Res<Memoria>, bolsa: Res<Bolsa>, cat: Res<Catalogo>, (afago, naturezas, armas, h): (Res<Afago>, Res<crate::natureza::Naturezas>, Res<Armas>, Single<&Heroi>), bichos: Res<Bichos>, bando: Query<&Bicho>, brasa: Res<Brasa>, build: Res<Build>, controles: Query<&Gamepad>, l: Single<(&mut Text, &mut TextColor), With<Legenda>>) {
    let (mut texto, mut cor) = l.into_inner();
    let tecla = if controles.is_empty() { "E" } else { "A" };
    let (frase, alfa) = if ritmo.pausa {
        (String::new(), 0.0)
    } else if fala.resta > 0.0 {
        (fala.texto.clone(), (fala.resta * 3.0).min(1.0))
    } else if let Some((_, tipo)) = bolsa.perto {
        (format!("{tecla} · pegar {}", cat.tipos[tipo].nome), 0.8)
    } else if let Some(p) = lugar.perto {
        let faz = match p {
            Perto::Boca => "descer",
            Perto::Corpo(_) => "chegar perto",
            Perto::Altar => "acender a vela",
            Perto::Gente(_) => "falar",
            Perto::Luz(_, true) => "apagar a luz",
            Perto::Luz(_, false) => "acender a luz",
        };
        (format!("{tecla} · {faz}"), 0.8)
    } else if brasa.0.is_some() && build.pode_melhorar(&armas.armas[h.arma].id) {
        (format!("{tecla} · melhorar: {}", armas.armas[h.arma].nome), 0.8)
    } else if let Some(i) = fala.perto {
        // diante da imagem, depois de olhar uma vez, dá para prometer
        let promete = i == IMAGEM && memoria.0[i].ouvida && build.promessa.is_none();
        (if promete { format!("{tecla} · fazer uma promessa") } else { format!("{tecla} · olhar {}", memoria.0[i].nome) }, 0.8)
    } else if let Some(b) = afago.perto.and_then(|e| bando.get(e).ok()) {
        (format!("{tecla} · carinho ({} {})", bichos.especies[b.especie].nome, naturezas.todas[b.natureza].nome), 0.8)
    } else if brasa.0.is_some() {
        (format!("{tecla} · pôr a arma na brasa"), 0.8)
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
        n.width = px((18.0 * parte).round());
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

type SoVida = (With<BarraHeroi>, Without<Parte>);

fn vida(heroi: Single<(&Vida, &Heroi)>, build: Res<Build>, armas: Res<Armas>, regras: Res<Regras>, fios: Query<(&Fio, &Materia)>, mut barra: Single<&mut Node, SoVida>, mut partes: Query<(&Parte, &mut Node, &mut BackgroundColor)>, nome: Single<(&mut Text, &mut TextColor), With<NomeArma>>) {
    let (v, h) = *heroi;
    let quer = percent(v.fracao() * 100.0);
    if barra.width != quer {
        barra.width = quer;
    }
    for (p, mut n, mut c) in &mut partes {
        let k = (h.impeto.0 - p.0 as f32).clamp(0.0, 1.0);
        n.width = percent(k * 100.0);
        // só fica dourada quando dá para gastar
        c.set_if_neq(BackgroundColor(if k >= 1.0 { OURO } else { OURO.with_alpha(0.45) }));
    }
    // a arma e o que há nela: é isso que vai passar para quem apanhar
    let (mut t, mut cor) = nome.into_inner();
    let arma = &armas.armas[h.arma];
    let mut texto = arma.nome.clone();
    let mais = build.melhorias(&arma.id).len();
    if mais > 0 {
        texto += &format!(" +{mais}");
    }
    let mut tinta = TINTA.with_alpha(0.9);
    if let Some((_, m)) = fios.iter().find(|f| f.0.arma == h.arma) {
        let cobre = regras.substancias.iter().zip(m.cobre).max_by(|a, b| a.1.total_cmp(&b.1)).filter(|x| x.1 > 0.004);
        if m.arde {
            (texto, tinta) = (texto + " · em chamas", Color::srgb(1.0, 0.55, 0.25));
        } else if m.temp > QUENTE {
            (texto, tinta) = (texto + " · em brasa", Color::srgb(1.0, 0.62, 0.30));
        } else if let Some((s, _)) = cobre {
            texto += &format!(" · com {}", s.nome);
        }
    }
    if h.resposta > 0.0 && arma.jeito == crate::luta::Jeito::Resposta {
        (texto, tinta) = ("responda!".into(), OURO);
    }
    if t.0 != texto {
        t.0 = texto;
    }
    cor.set_if_neq(TextColor(tinta));
}

/// Vida e postura em cima de cada um que está na briga, e a marca de quem está na mira.
#[allow(clippy::type_complexity)]
fn inimigos(
    tatico: Res<Tatico>,
    real: Res<Time<Real>>,
    cam: Single<(&Camera, &GlobalTransform, &CameraJogo)>,
    inimigos: Query<(Entity, &Inimigo, &Transform, &Vida)>,
    mut caixas: Query<(&Caixa, &mut Node, &mut Visibility), (Without<Dentro>, Without<Marca>)>,
    mut dentro: Query<(&Dentro, &mut Node, Option<&mut Text>, Option<&mut BackgroundColor>), Without<Marca>>,
    marca: Single<(&mut Node, &mut Visibility), With<Marca>>,
) {
    let (c, ct, cj) = *cam;
    let mut v: Vec<_> = inimigos.iter().filter(|(e, i, _, v)| i.vivo() && !i.sumido && (v.ferido < 4.0 || i.aberto() || cj.alvo == Some(*e))).filter_map(|(e, i, t, v)| Some((c.world_to_viewport(ct, t.translation + Vec3::Y * (i.alto + 0.32)).ok()?, i, v, cj.alvo == Some(e)))).collect();
    // quem está na mira fica por cima
    v.sort_by_key(|x| !x.3);
    for (x, mut n, mut vis) in &mut caixas {
        let quer = if let Some((p, ..)) = v.get(x.0) {
            (n.left, n.top) = (px(p.x.round() - 30.0), px(p.y.round() - 20.0));
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
        vis.set_if_neq(quer);
    }
    for (d, mut n, texto, cor) in &mut dentro {
        let (Dentro::Nome(i) | Dentro::Vida(i) | Dentro::Postura(i)) = d;
        let Some((_, ini, vida, na_mira)) = v.get(*i) else { continue };
        match d {
            Dentro::Nome(_) => {
                // com o tempo parado dá para ler o jeito de quem está na mira
                let quer = match (*na_mira, tatico.aberto) {
                    (true, true) if !ini.modo.is_empty() => format!("{}\n{}", ini.nome, ini.modo),
                    (true, _) | (_, true) => ini.nome.clone(),
                    _ => String::new(),
                };
                if let Some(mut t) = texto.filter(|t| t.0 != quer) {
                    t.0 = quer;
                }
            }
            Dentro::Vida(_) => n.width = percent(vida.fracao().max(0.0) * 100.0),
            Dentro::Postura(_) => {
                n.width = percent(ini.postura.fracao() * 100.0);
                if let Some(mut c) = cor {
                    // aberto pisca: é a hora de bater
                    let pisca = if ini.aberto() && (real.elapsed_secs() * 5.0) as u32 % 2 == 0 { TINTA } else { OURO };
                    c.set_if_neq(BackgroundColor(pisca));
                }
            }
        }
    }
    let (mut n, mut vis) = marca.into_inner();
    let alvo = cj.alvo.and_then(|e| inimigos.get(e).ok()).filter(|x| x.1.vivo()).and_then(|(_, i, t, _)| c.world_to_viewport(ct, t.translation + Vec3::Y * i.alto * 0.55).ok());
    vis.set_if_neq(if alvo.is_some() { Visibility::Inherited } else { Visibility::Hidden });
    if let Some(p) = alvo {
        (n.left, n.top) = (px(p.x.round() - 8.0), px(p.y.round() - 6.0));
    }
}

/// Golpe vindo de fora da tela aparece como uma exclamação na borda, do lado de onde vem.
fn setas(cam: Single<(&Camera, &GlobalTransform), With<CameraJogo>>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(&Inimigo, &Transform)>, mut q: Query<(&Seta, &mut Node, &mut Visibility)>) {
    let (c, ct) = *cam;
    let Some(tela) = c.logical_viewport_size() else { return };
    let vem: Vec<(Vec2, f32)> = inimigos
        .iter()
        .filter_map(|(i, t)| {
            let falta = i.aviso.filter(|_| i.vivo())?;
            let na_tela = c.world_to_viewport(ct, t.translation + Vec3::Y * i.alto * 0.6).is_ok_and(|p| p.x > 0.0 && p.y > 0.0 && p.x < tela.x && p.y < tela.y);
            let d = ct.affine().inverse().transform_vector3(t.translation - heroi.translation);
            (!na_tela).then(|| (Vec2::new(d.x, d.z).normalize_or(Vec2::Y), falta))
        })
        .collect();
    for (s, mut n, mut v) in &mut q {
        let Some((d, falta)) = vem.get(s.0) else {
            v.set_if_neq(Visibility::Hidden);
            continue;
        };
        let p = (tela * 0.5 + *d * tela * Vec2::new(0.42, 0.38)).round();
        (n.left, n.top) = (px(p.x - 2.0), px(p.y - 4.0));
        // quanto mais perto do golpe, mais rápido pisca
        v.set_if_neq(if *falta < 0.35 || (falta * 8.0) as u32 % 2 == 0 { Visibility::Inherited } else { Visibility::Hidden });
    }
}

/// Avisos curtos no canto: um ponto novo, uma prática que subiu, uma promessa que quebrou.
fn avisos(mut cmd: Commands, arquivos: Res<AssetServer>, real: Res<Time<Real>>, mut v: MessageReader<Aviso>, onde: Single<Entity, With<Avisos>>, heroi: Single<&Transform, With<Heroi>>, mut voz: MessageWriter<Voz>, mut q: Query<(Entity, &mut Apaga, &mut TextColor)>) {
    let mut soou = false;
    for a in v.read() {
        let ponto = a.0.contains("ponto");
        cmd.spawn((Text::new(a.0.clone()), letra(&arquivos, LETRA), LINHA, TextColor(if ponto { OURO } else { TINTA }), SOMBRA, Apaga(4.5), ChildOf(*onde)));
        if ponto && !soou {
            soou = true;
            voz.write(Voz { qual: "ponto", onde: heroi.translation, volume: 0.7 });
        }
    }
    for (e, mut s, mut c) in &mut q {
        s.0 -= real.delta_secs();
        if s.0 <= 0.0 {
            cmd.entity(e).despawn();
        } else if s.0 < 1.0 {
            c.0.set_alpha(s.0);
        }
    }
}

fn ajuda(tempo: Res<Time>, teclas: Res<ButtonInput<KeyCode>>, mut numeros: ResMut<Numeros>, a: Single<(&mut Visibility, &mut Ajuda)>, mut extras: Query<&mut Node, With<Extra>>) {
    let (mut v, mut a) = a.into_inner();
    let antes = a.0;
    a.0 -= tempo.delta_secs();
    if teclas.just_pressed(KeyCode::KeyH) {
        let inteira = *v != Visibility::Hidden && extras.iter().any(|n| n.display == Display::Flex);
        *v = if inteira { Visibility::Hidden } else { Visibility::Inherited };
        extras.iter_mut().for_each(|mut n| n.display = Display::Flex);
        a.0 = 0.0;
    } else if antes > 0.0 && a.0 <= 0.0 {
        *v = Visibility::Hidden;
    }
    if teclas.just_pressed(KeyCode::KeyN) {
        numeros.0 = !numeros.0;
    }
}
