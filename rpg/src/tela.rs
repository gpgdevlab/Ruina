//! O que aparece por cima do jogo: vida e ímpeto do herói, os inimigos, o que ele diz, avisos curtos e a ajuda de controles.
use bevy::prelude::*;

use crate::arma::{Brasa, Fio, QUENTE};
use crate::bicho::{Afago, Bicho, Bichos};
use crate::bolsa::{Bolsa, ESPACOS};
use crate::build::{Aviso, Build};
use crate::caminho::Ritmo;
use crate::camera::CameraJogo;
use crate::coisa::Catalogo;
use crate::comando::Fase;
use crate::fatos::Fatos;
use crate::heroi::Heroi;
use crate::impacto::Numeros;
use crate::inimigo::Inimigo;
use crate::luta::Armas;
use crate::materia::{Materia, Regras};
use crate::memoria::{Fala, Memoria};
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
/// losango em cima de quem está na mira
#[derive(Component)]
struct Marca;
/// risco na borda da tela: alguém que ele não vê vai atacar
#[derive(Component)]
struct Seta(usize);
#[derive(Component)]
struct Avisos;
#[derive(Component)]
struct Apaga(f32);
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

pub const TINTA: Color = Color::srgb(0.96, 0.90, 0.80);
pub const OURO: Color = Color::srgb(1.0, 0.76, 0.36);
pub const FUNDO: Color = Color::srgb(0.055, 0.050, 0.070);
/// quantas barras e quantas setas existem prontas
const CAIXAS: usize = 6;
const SETAS: usize = 4;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, cria).add_systems(Update, (vida, inimigos, setas, avisos, ajuda, legenda, bolsa, estados).in_set(Fase::Mostrar));
}

const AJUDA: &str = "WASD anda · Shift corre · Mouse olha
Clique golpeia · Botão direito, golpe pesado
Espaço esquiva · Ctrl defende (na hora certa, apara)
Tab para o tempo e escolhe habilidade
Q trava a mira · X troca de arma · I abre a ficha · Esc menu
E pega, olha, faz carinho, põe a arma na brasa
Roda ou 1 a 5 escolhe · F bebe (segure: derrama) · R arremessa
N números de dano · H esconde isto";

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
    // ímpeto: duas partes, cada uma paga uma habilidade
    for i in 0..2 {
        cmd.spawn((Node { position_type: PositionType::Absolute, left: px(36 + 137 * i), bottom: px(48), width: px(133), height: px(6), ..default() }, BackgroundColor(Color::srgba(0.02, 0.02, 0.04, 0.6))))
            .with_child((Node { width: percent(0), height: percent(100), ..default() }, BackgroundColor(OURO), Parte(i)));
    }
    cmd.spawn((Text::default(), letra(&arquivos, 20.0), TextColor(TINTA.with_alpha(0.9)), TextShadow::default(), Node { position_type: PositionType::Absolute, left: px(36), bottom: px(58), ..default() }, NomeArma));
    for i in 0..CAIXAS {
        cmd.spawn((Node { position_type: PositionType::Absolute, width: px(130), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, justify_content: JustifyContent::FlexEnd, row_gap: px(2), height: px(40), ..default() }, GlobalZIndex(-1), Visibility::Hidden, Caixa(i))).with_children(|c| {
            // o texto cresce para os lados e para cima; sem isto ele espremia as barras até sumirem
            c.spawn((Text::default(), letra(&arquivos, 18.0), TextColor(TINTA), TextShadow::default(), TextLayout { justify: Justify::Center, linebreak: LineBreak::NoWrap, ..default() }, Node { flex_shrink: 0.0, ..default() }, Dentro::Nome(i)));
            for (alto, cor, qual) in [(6, Color::srgb(0.95, 0.42, 0.14), Dentro::Vida(i)), (4, OURO, Dentro::Postura(i))] {
                c.spawn((Node { width: percent(100), height: px(alto), flex_shrink: 0.0, ..default() }, BackgroundColor(Color::srgba(0.02, 0.02, 0.04, 0.6)))).with_child((Node { width: percent(100), height: percent(100), ..default() }, BackgroundColor(cor), qual));
            }
        });
    }
    cmd.spawn((
        Node { position_type: PositionType::Absolute, width: px(13), height: px(13), border: UiRect::all(px(2)), ..default() },
        UiTransform::from_rotation(Rot2::degrees(45.0)),
        BorderColor::all(TINTA),
        GlobalZIndex(-1),
        Visibility::Hidden,
        Marca,
    ));
    for i in 0..SETAS {
        cmd.spawn((Node { position_type: PositionType::Absolute, width: px(76), height: px(6), border_radius: BorderRadius::all(px(3)), ..default() }, UiTransform::default(), BackgroundColor(Color::NONE), Seta(i)));
    }
    cmd.spawn((Node { position_type: PositionType::Absolute, right: px(36), top: px(120), flex_direction: FlexDirection::Column, align_items: AlignItems::FlexEnd, row_gap: px(6), ..default() }, Avisos));
    // como ele está: molhado, com óleo, bêbado, em chamas
    cmd.spawn((Text::default(), letra(&arquivos, 19.0), TextColor(TINTA), TextShadow::default(), Node { position_type: PositionType::Absolute, left: px(36), bottom: px(82), ..default() }, Estados));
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
        Text::new(AJUDA),
        letra(&arquivos, 19.0),
        TextColor(TINTA.with_alpha(0.75)),
        TextLayout { justify: Justify::Right, ..default() },
        Node { position_type: PositionType::Absolute, right: px(36), bottom: px(30), ..default() },
        if teste.is_some() { Visibility::Hidden } else { Visibility::Visible },
        Ajuda,
    ));
}

/// A fala do herói e, quando ele está calado, o convite para olhar o que está perto.
#[allow(clippy::too_many_arguments)]
fn legenda(ritmo: Res<Ritmo>, fala: Res<Fala>, memoria: Res<Memoria>, bolsa: Res<Bolsa>, cat: Res<Catalogo>, (afago, naturezas): (Res<Afago>, Res<crate::natureza::Naturezas>), bichos: Res<Bichos>, bando: Query<&Bicho>, brasa: Res<Brasa>, build: Res<Build>, controles: Query<&Gamepad>, l: Single<(&mut Text, &mut TextColor), With<Legenda>>) {
    let (mut texto, mut cor) = l.into_inner();
    let tecla = if controles.is_empty() { "E" } else { "A" };
    let (frase, alfa) = if ritmo.pausa {
        (String::new(), 0.0)
    } else if fala.resta > 0.0 {
        (fala.texto.clone(), (fala.resta * 3.0).min(1.0))
    } else if let Some((_, tipo)) = bolsa.perto {
        (format!("{tecla} · pegar {}", cat.tipos[tipo].nome), 0.6)
    } else if let Some(i) = fala.perto {
        // diante da imagem, depois de olhar uma vez, dá para prometer
        let promete = memoria.0[i].nome == Memoria::IMAGEM && memoria.0[i].ouvida && build.promessa.is_none();
        (if promete { format!("{tecla} · fazer uma promessa") } else { format!("{tecla} · olhar {}", memoria.0[i].nome) }, 0.6)
    } else if let Some(b) = afago.perto.and_then(|e| bando.get(e).ok()) {
        (format!("{tecla} · carinho ({} {})", bichos.especies[b.especie].nome, naturezas.todas[b.natureza].nome), 0.6)
    } else if brasa.0.is_some() {
        (format!("{tecla} · pôr a arma na brasa"), 0.6)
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

type SoVida = (With<BarraHeroi>, Without<Parte>);

fn vida(heroi: Single<(&Vida, &Heroi)>, armas: Res<Armas>, regras: Res<Regras>, fios: Query<(&Fio, &Materia)>, mut barra: Single<&mut Node, SoVida>, mut partes: Query<(&Parte, &mut Node, &mut BackgroundColor)>, nome: Single<(&mut Text, &mut TextColor), With<NomeArma>>) {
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
    let mut texto = armas.armas[h.arma].nome.clone();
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
    let mut v: Vec<_> = inimigos.iter().filter(|(e, i, _, v)| i.vivo() && (v.ferido < 4.0 || i.aberto() || cj.alvo == Some(*e))).filter_map(|(e, i, t, v)| Some((c.world_to_viewport(ct, t.translation + Vec3::Y * (i.alto + 0.32)).ok()?, i, v, cj.alvo == Some(e)))).collect();
    // quem está na mira fica por cima
    v.sort_by_key(|x| !x.3);
    for (x, mut n, mut vis) in &mut caixas {
        let quer = if let Some((p, ..)) = v.get(x.0) {
            (n.left, n.top) = (px(p.x - 65.0), px(p.y - 36.0));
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
        (n.left, n.top) = (px(p.x - 6.5), px(p.y - 6.5));
    }
}

/// Golpe vindo de fora da tela aparece como um risco na borda, do lado de onde vem.
fn setas(cam: Single<(&Camera, &GlobalTransform), With<CameraJogo>>, heroi: Single<&Transform, With<Heroi>>, inimigos: Query<(&Inimigo, &Transform)>, mut q: Query<(&Seta, &mut Node, &mut UiTransform, &mut BackgroundColor)>) {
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
    for (s, mut n, mut giro, mut cor) in &mut q {
        let Some((d, falta)) = vem.get(s.0) else {
            cor.set_if_neq(BackgroundColor(Color::NONE));
            continue;
        };
        let p = tela * 0.5 + *d * tela * Vec2::new(0.40, 0.38);
        (n.left, n.top) = (px(p.x - 38.0), px(p.y - 3.0));
        giro.rotation = Rot2::radians(d.y.atan2(d.x) + std::f32::consts::FRAC_PI_2);
        cor.0 = Color::srgb(1.0, 0.36, 0.20).with_alpha((1.15 - falta).clamp(0.25, 1.0));
    }
}

/// Avisos curtos no canto: um ponto novo, uma prática que subiu, uma promessa que quebrou.
fn avisos(mut cmd: Commands, arquivos: Res<AssetServer>, real: Res<Time<Real>>, mut v: MessageReader<Aviso>, onde: Single<Entity, With<Avisos>>, heroi: Single<&Transform, With<Heroi>>, mut voz: MessageWriter<Voz>, mut q: Query<(Entity, &mut Apaga, &mut TextColor)>) {
    let mut soou = false;
    for a in v.read() {
        let ponto = a.0.contains("ponto");
        cmd.spawn((Text::new(a.0.clone()), letra(&arquivos, 24.0), TextColor(if ponto { OURO } else { TINTA }), TextShadow::default(), Apaga(4.5), ChildOf(*onde)));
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

fn ajuda(teclas: Res<ButtonInput<KeyCode>>, mut numeros: ResMut<Numeros>, mut a: Single<&mut Visibility, With<Ajuda>>) {
    if teclas.just_pressed(KeyCode::KeyH) {
        a.toggle_visible_hidden();
    }
    if teclas.just_pressed(KeyCode::KeyN) {
        numeros.0 = !numeros.0;
    }
}
