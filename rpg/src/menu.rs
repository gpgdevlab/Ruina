//! O menu do jogo (Esc ou Select) e a escolha de partida. Aqui só se mostra e se escolhe; quem salva e abre é `salva.rs`.
use bevy::input::mouse::AccumulatedMouseMotion;
use bevy::picking::hover::Hovered;
use bevy::prelude::*;
use bevy::text::LineHeight;
use bevy::window::{CursorOptions, PrimaryWindow};

use crate::caminho::Ritmo;
use crate::carga::Carga;
use crate::comando::{solta_mouse, Comando, Fase, Menus};
use crate::heroi::Heroi;
use crate::partida::{agora, duracao, faz_tempo, Espaco, Falha, ESPACOS};
use crate::salva::{Pedido, Salva};
use crate::som::Voz;
use crate::tela::{letra, FUNDO, OURO, TINTA};

#[derive(Clone, Copy, PartialEq, Debug, Default)]
enum Tela {
    #[default]
    Fechada,
    Pausa(usize),
    /// linha e botão escolhidos, e se já perguntou "tem certeza?"
    Partidas { i: usize, botao: usize, certeza: bool },
}

/// O "tem certeza?" aparece debaixo do mouse: sem esta espera, um clique duplo apagaria a partida.
const PENSA: f32 = 0.5;
const PAUSA: [&str; 3] = ["Continuar", "Partidas", "Salvar e sair"];

#[derive(Resource, Default)]
struct Menu {
    tela: Tela,
    lista: Vec<Espaco>,
    /// a escolha do começo: ainda não há jogo para onde voltar
    inicio: bool,
    /// há quanto tempo está nesta tela, com esta escolha
    ha: f32,
}

/// O que uma escolha manda fazer.
#[derive(Clone, Copy, PartialEq, Debug)]
enum Faz {
    Nada,
    Fecha,
    Pede(Pedido),
}

/// Os botões da linha `i` da lista de partidas.
fn botoes(lista: &[Espaco], atual: Option<usize>, i: usize) -> Vec<&'static str> {
    match lista.get(i) {
        None => vec![if atual.is_some() { "Voltar" } else { "Sair do jogo" }],
        Some(_) if atual == Some(i) => vec!["Voltar ao jogo", "Recomeçar"],
        Some(Espaco::Vazio) => vec!["Começar"],
        Some(Espaco::Cheio { .. }) => vec!["Continuar", "Recomeçar"],
        Some(Espaco::Falhou(_)) => vec!["Recomeçar"],
    }
}

/// Uma apertada de botão no menu. Fora do Bevy, para dar para testar todas as telas de uma vez.
fn anda(tela: Tela, lista: &[Espaco], atual: Option<usize>, nav: IVec2, confirma: bool, volta: bool) -> (Tela, Faz) {
    let roda = |x: usize, d: i32, n: usize| (x as i32 + d).rem_euclid(n as i32) as usize;
    match tela {
        Tela::Fechada => (tela, Faz::Nada),
        Tela::Pausa(i) => match (confirma, i) {
            _ if volta => (Tela::Fechada, Faz::Fecha),
            (true, 0) => (Tela::Fechada, Faz::Fecha),
            (true, 1) => (Tela::Partidas { i: atual.unwrap_or(0), botao: 0, certeza: false }, Faz::Nada),
            (true, _) => (tela, Faz::Pede(Pedido::Sai)),
            _ => (Tela::Pausa(roda(i, nav.y, PAUSA.len())), Faz::Nada),
        },
        Tela::Partidas { i, botao, certeza } => {
            // no começo não há para onde voltar
            if volta {
                return if certeza { (Tela::Partidas { i, botao, certeza: false }, Faz::Nada) } else if atual.is_some() { (Tela::Pausa(1), Faz::Nada) } else { (tela, Faz::Nada) };
            }
            if nav != IVec2::ZERO {
                let i = roda(i, nav.y, ESPACOS + 1);
                let n = botoes(lista, atual, i).len();
                return (Tela::Partidas { i, botao: if nav.y != 0 { 0 } else { roda(botao, nav.x, n) }, certeza: false }, Faz::Nada);
            }
            if !confirma {
                return (tela, Faz::Nada);
            }
            match botoes(lista, atual, i).get(botao).copied().unwrap_or("") {
                "Voltar" => (Tela::Pausa(1), Faz::Nada),
                "Voltar ao jogo" => (Tela::Fechada, Faz::Fecha),
                "Sair do jogo" => (tela, Faz::Pede(Pedido::Sai)),
                "Continuar" => (Tela::Fechada, Faz::Pede(Pedido::Abre(i))),
                // apagar uma partida pede duas confirmações; começar num espaço vazio, nenhuma
                "Recomeçar" if !certeza => (Tela::Partidas { i, botao, certeza: true }, Faz::Nada),
                "Recomeçar" | "Começar" => (Tela::Fechada, Faz::Pede(Pedido::Recomeca(i))),
                _ => (tela, Faz::Nada),
            }
        }
    }
}

#[derive(Component)]
struct Raiz;
/// Dá para clicar: qual linha e qual botão.
#[derive(Component)]
struct Alvo(usize, usize);
/// "salvo", no canto.
#[derive(Component)]
struct Selo(f32);
/// Preto que some: a troca de partida acontece atrás dele.
#[derive(Component)]
pub struct Cortina(f32);

pub fn plugin(app: &mut App) {
    app.init_resource::<Menu>().add_systems(Startup, selo).add_systems(Update, (escolhe.in_set(Menus).before(crate::ficha::escolhe).before(crate::tatico::escolhe), (desenha, mostra_selo, some).in_set(Fase::Mostrar)));
}

#[allow(clippy::too_many_arguments)]
fn escolhe(
    tempo: Res<Time<Real>>,
    mut c: ResMut<Comando>,
    mut m: ResMut<Menu>,
    mut ritmo: ResMut<Ritmo>,
    mut salva: ResMut<Salva>,
    mut pedido: ResMut<Pedido>,
    carga: Res<Carga>,
    teste: Option<Res<crate::foto::Teste>>,
    cursor: Option<Single<&mut CursorOptions, With<PrimaryWindow>>>,
    (alvos, cliques, movimento): (Query<(&Hovered, &Alvo)>, Res<ButtonInput<MouseButton>>, Res<AccumulatedMouseMotion>),
    heroi: Single<&Transform, With<Heroi>>,
    mut voz: MessageWriter<Voz>,
) {
    let antes = m.tela;
    m.ha += tempo.delta_secs();
    let mut toca = |qual, volume| {
        voz.write(Voz { qual, onde: heroi.translation, volume });
    };
    if m.tela == Tela::Fechada {
        // sem partida nenhuma não há jogo: escolhe antes de qualquer coisa (e de novo, se a escolhida não abrir)
        if carga.pronto && salva.espaco.is_none() && *pedido == Pedido::Nada && teste.is_none_or(|t| t.abertura()) {
            m.lista = salva.pasta.lista();
            m.inicio = true;
            m.tela = Tela::Partidas { i: ultima(&m.lista), botao: 0, certeza: false };
        } else if c.menu && !ritmo.pausa && !ritmo.tatico && carga.pronto {
            // quem abre o menu muitas vezes vai embora: aproveita para salvar
            salva.pede(0.0);
            m.tela = Tela::Pausa(0);
            toca("menu", 0.8);
        } else {
            return;
        }
    } else {
        let mut confirma = c.confirma;
        // passar por cima escolhe, clicar confirma. Mouse parado não conta: senão ele brigaria com quem usa o teclado
        let clicou = cliques.just_pressed(MouseButton::Left);
        if let Some((_, a)) = alvos.iter().find(|x| x.0.0).filter(|_| clicou || movimento.delta != Vec2::ZERO) {
            let nova = match m.tela {
                Tela::Pausa(_) => Tela::Pausa(a.0),
                Tela::Partidas { i, botao, .. } if (i, botao) != (a.0, a.1) => Tela::Partidas { i: a.0, botao: a.1, certeza: false },
                t => t,
            };
            if m.tela != nova {
                m.tela = nova;
            }
            confirma |= clicou;
        }
        confirma &= !matches!(m.tela, Tela::Partidas { certeza: true, .. }) || m.ha > PENSA;
        let atual = salva.espaco;
        let (nova, faz) = anda(m.tela, &m.lista, atual, c.nav, confirma, c.volta || c.menu);
        if matches!((m.tela, nova), (Tela::Pausa(_), Tela::Partidas { .. })) {
            m.lista = salva.pasta.lista();
        }
        if nova != antes || faz != Faz::Nada {
            toca(if confirma { "escolhe" } else { "menu" }, 0.8);
        }
        if m.tela != nova {
            m.tela = nova;
        }
        if let Faz::Pede(p) = faz {
            *pedido = p;
        }
    }
    if m.tela != antes {
        m.ha = 0.0;
    }
    let aberto = m.tela != Tela::Fechada;
    if !aberto {
        m.inicio = false;
    }
    if (antes != Tela::Fechada) != aberto {
        ritmo.pausa = aberto;
        if let Some(mut x) = cursor {
            solta_mouse(&mut x, aberto);
        }
    }
    c.cala();
}

/// A que foi jogada por último.
fn ultima(lista: &[Espaco]) -> usize {
    let quando = |e: &Espaco| if let Espaco::Cheio { quando, .. } = e { *quando } else { 0 };
    (0..lista.len()).max_by_key(|i| (quando(&lista[*i]), usize::MAX - i)).unwrap_or(0)
}

fn desenha(mut cmd: Commands, m: Res<Menu>, salva: Res<Salva>, arquivos: Res<AssetServer>, controles: Query<&Gamepad>, velho: Query<Entity, With<Raiz>>, mut antes: Local<(Tela, bool)>) {
    // `Salva` muda todo quadro; redesenhar só importa quando muda o que se lê
    let agora_ = (m.tela, salva.falha.is_some());
    if *antes == agora_ {
        return;
    }
    *antes = agora_;
    velho.iter().for_each(|e| cmd.entity(e).despawn());
    if m.tela == Tela::Fechada {
        return;
    }
    let texto = |s: String, tam: f32, cor: Color| (Text::new(s), letra(&arquivos, tam), LineHeight::Px(tam + 1.0), TextColor(cor));
    let fraca = TINTA.with_alpha(0.62);
    let caixa = |eu: bool| (BackgroundColor(FUNDO.with_alpha(if eu { 1.0 } else { 0.7 })), BorderColor::all(if eu { OURO } else { TINTA.with_alpha(0.14) }));
    let (ok, volta) = if controles.is_empty() { ("E", "Esc") } else { ("A", "B") };
    cmd.spawn((
        Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), flex_direction: FlexDirection::Column, justify_content: JustifyContent::Center, align_items: AlignItems::Center, row_gap: px(4), ..default() },
        BackgroundColor(Color::srgba(0.02, 0.02, 0.035, if m.inicio { 0.96 } else { 0.88 })),
        GlobalZIndex(12),
        Raiz,
    ))
    .with_children(|c| match m.tela {
        Tela::Fechada => {}
        Tela::Pausa(i) => {
            for (k, nome) in PAUSA.iter().enumerate() {
                let nome = if k == 2 && salva.falha.is_some() { "Sair sem salvar" } else { nome };
                c.spawn((Hovered::default(), Alvo(k, 0), Node { width: px(120), padding: UiRect::axes(px(6), px(4)), border: UiRect::all(px(1)), justify_content: JustifyContent::Center, ..default() }, caixa(k == i))).with_child(texto(nome.to_string(), 11.0, if k == i { TINTA } else { fraca }));
            }
            let (pe, cor) = match (&salva.falha, salva.espaco) {
                (Some(e), _) => (format!("Não consegui salvar: {e}"), Color::srgb(0.94, 0.50, 0.36)),
                (None, Some(e)) => (format!("Partida {} · {} de jogo · o jogo salva sozinho", e + 1, duracao(salva.tempo)), fraca),
                (None, None) => ("Esta partida não está sendo salva".into(), fraca),
            };
            c.spawn((texto(pe, 11.0, cor), Node { margin: UiRect::top(px(4)), ..default() }));
        }
        Tela::Partidas { i, botao, certeza } => {
            c.spawn((texto("Partidas".into(), 22.0, OURO), Node { margin: UiRect::bottom(px(2)), ..default() }));
            let hoje = agora();
            for k in 0..=ESPACOS {
                let eu = k == i;
                let atual = salva.espaco == Some(k);
                let nomes = botoes(&m.lista, salva.espaco, k);
                let botao_ = |c: &mut ChildSpawnerCommands, b: usize, nome: &str| {
                    let aqui = eu && b == botao;
                    let nome = if aqui && certeza { "Recomeçar mesmo?" } else { nome };
                    let cor = if aqui && certeza { Color::srgb(0.94, 0.50, 0.36) } else if aqui { TINTA } else { fraca };
                    c.spawn((Hovered::default(), Alvo(k, b), Node { padding: UiRect::axes(px(4), px(2)), border: UiRect::all(px(1)), ..default() }, BackgroundColor(Color::NONE), BorderColor::all(if aqui { cor } else { Color::NONE }))).with_child(texto(nome.into(), 11.0, cor));
                };
                let Some(e) = m.lista.get(k) else {
                    c.spawn(Node { margin: UiRect::top(px(3)), ..default() }).with_children(|c| botao_(c, 0, nomes[0]));
                    continue;
                };
                let (nome, conta) = match e {
                    Espaco::Vazio => ("Vazio".to_string(), String::new()),
                    Espaco::Cheio { tempo, quando, resumo } => (format!("{} · {}", duracao(if atual { salva.tempo } else { *tempo }), if atual { "jogando agora".into() } else { faz_tempo(*quando, hoje) }), resumo.clone()),
                    Espaco::Falhou(Falha::Nova) => ("Feita numa versão mais nova do jogo".into(), "Atualize o jogo para continuar esta.".into()),
                    Espaco::Falhou(Falha::Ruim(_)) => ("Arquivo danificado".into(), "Nem a cópia de reserva abriu.".into()),
                };
                c.spawn((Node { width: px(390), min_height: px(34), padding: UiRect::axes(px(6), px(3)), border: UiRect::all(px(1)), align_items: AlignItems::Center, column_gap: px(6), ..default() }, caixa(eu))).with_children(|c| {
                    c.spawn((texto((k + 1).to_string(), 22.0, if eu { OURO } else { fraca }), Node { width: px(14), ..default() }));
                    c.spawn(Node { flex_grow: 1.0, flex_direction: FlexDirection::Column, row_gap: px(1), ..default() }).with_children(|c| {
                        c.spawn(texto(nome, 11.0, if eu { TINTA } else { fraca }));
                        if !conta.is_empty() {
                            c.spawn(texto(conta, 11.0, fraca));
                        }
                    });
                    nomes.iter().enumerate().for_each(|(b, n)| botao_(c, b, n));
                });
            }
            let pe = if certeza { format!("Isto apaga a partida {}. {ok} de novo para confirmar, {volta} para desistir.", i + 1) } else if salva.espaco.is_some() { format!("{ok} escolhe · {volta} volta") } else { format!("{ok} escolhe") };
            c.spawn((texto(pe, 11.0, if certeza { OURO } else { fraca }), Node { margin: UiRect::top(px(3)), ..default() }));
        }
    });
}

fn selo(mut cmd: Commands, arquivos: Res<AssetServer>) {
    cmd.spawn((Text::new("salvo"), letra(&arquivos, 11.0), TextColor(TINTA.with_alpha(0.0)), Node { position_type: PositionType::Absolute, right: px(8), bottom: px(8), ..default() }, GlobalZIndex(13), Selo(0.0)));
}

/// Aparece quando a gravação chegou no disco, não quando foi pedida.
fn mostra_selo(tempo: Res<Time<Real>>, salva: Res<Salva>, q: Single<(&mut Selo, &mut TextColor)>, mut gravando: Local<bool>) {
    let (mut s, mut cor) = q.into_inner();
    let agora = salva.gravando();
    if std::mem::replace(&mut *gravando, agora) && !agora && salva.falha.is_none() {
        s.0 = 1.6;
    }
    if s.0 > 0.0 {
        s.0 -= tempo.delta_secs();
        cor.0 = TINTA.with_alpha((s.0.clamp(0.0, 0.5)) * 1.1);
    }
}

pub fn clareia(mut cmd: Commands, velha: Query<Entity, With<Cortina>>) {
    velha.iter().for_each(|e| cmd.entity(e).despawn());
    cmd.spawn((Node { position_type: PositionType::Absolute, width: percent(100), height: percent(100), ..default() }, BackgroundColor(Color::BLACK), GlobalZIndex(9), Cortina(1.0)));
}

fn some(mut cmd: Commands, tempo: Res<Time<Real>>, carga: Res<Carga>, mut q: Query<(Entity, &mut Cortina, &mut BackgroundColor)>) {
    for (e, mut c, mut cor) in q.iter_mut().filter(|_| carga.pronto) {
        // o primeiro quadro depois da troca é lento; não pode comer a cortina inteira
        c.0 -= tempo.delta_secs().min(1.0 / 30.0) / 0.9;
        cor.0 = Color::srgba(0.0, 0.0, 0.0, (c.0 * 1.6).clamp(0.0, 1.0));
        if c.0 <= 0.0 {
            cmd.entity(e).despawn();
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn cheio(quando: u64) -> Espaco {
        Espaco::Cheio { tempo: 60.0, quando, resumo: String::new() }
    }
    fn aperta(t: Tela, l: &[Espaco], atual: Option<usize>, teclas: &str) -> (Tela, Faz) {
        teclas.chars().fold((t, Faz::Nada), |(t, _), x| {
            let nav = match x { 'c' => IVec2::NEG_Y, 'b' => IVec2::Y, 'd' => IVec2::X, 'e' => IVec2::NEG_X, _ => IVec2::ZERO };
            anda(t, l, atual, nav, x == '!', x == '<')
        })
    }

    #[test]
    fn apagar_uma_partida_pede_duas_confirmacoes() {
        let l = [cheio(5), Espaco::Vazio, Espaco::Falhou(Falha::Nova)];
        let t = Tela::Partidas { i: 0, botao: 0, certeza: false };
        assert_eq!(aperta(t, &l, None, "!").1, Faz::Pede(Pedido::Abre(0)));
        assert_eq!(aperta(t, &l, None, "d!").1, Faz::Nada);
        assert_eq!(aperta(t, &l, None, "d!!").1, Faz::Pede(Pedido::Recomeca(0)));
        // mudar de ideia ou de linha no meio cancela
        assert_eq!(aperta(t, &l, None, "d!<!").1, Faz::Nada);
        assert_eq!(aperta(t, &l, None, "d!bcd!").1, Faz::Nada);
        // vazio não tem o que apagar; o que não abre tem
        assert_eq!(aperta(t, &l, None, "b!").1, Faz::Pede(Pedido::Recomeca(1)));
        assert_eq!(aperta(t, &l, None, "bb!").1, Faz::Nada);
    }

    /// Abrir de novo a partida que está aberta seria um jeito de voltar no tempo.
    #[test]
    fn a_partida_de_agora_nao_recarrega() {
        let l = [cheio(5), cheio(9), Espaco::Vazio];
        for teclas in ["b!!", "b!d!!", "b!bd!!", "!", "b!b!", "bb!"] {
            assert_ne!(aperta(Tela::Pausa(0), &l, Some(0), teclas).1, Faz::Pede(Pedido::Abre(0)), "{teclas}");
        }
        assert_eq!(aperta(Tela::Pausa(0), &l, Some(0), "b!!"), (Tela::Fechada, Faz::Fecha));
        assert_eq!(aperta(Tela::Pausa(0), &l, Some(0), "b!b!").1, Faz::Pede(Pedido::Abre(1)));
    }

    /// De qualquer tela, com qualquer sequência, o cursor aponta para um botão que existe.
    #[test]
    fn o_cursor_nunca_sai_do_menu() {
        let l = [cheio(5), Espaco::Vazio, Espaco::Falhou(Falha::Ruim(String::new()))];
        for atual in [None, Some(0), Some(1)] {
            let mut t = Tela::Partidas { i: 0, botao: 0, certeza: false };
            for k in 0..600usize {
                let x = ["c", "b", "d", "e", "!", "<"][(k * 7 + k / 6 + k * k / 11) % 6];
                let (nova, _) = aperta(t, &l, atual, x);
                t = if nova == Tela::Fechada { Tela::Pausa(1) } else { nova };
                match t {
                    Tela::Partidas { i, botao, .. } => assert!(botao < botoes(&l, atual, i).len(), "{t:?}"),
                    Tela::Pausa(i) => assert!(i < PAUSA.len()),
                    Tela::Fechada => {}
                }
            }
        }
        assert_eq!(aperta(Tela::Partidas { i: 0, botao: 0, certeza: false }, &l, None, "<").0, Tela::Partidas { i: 0, botao: 0, certeza: false }, "no começo não há para onde voltar");
    }

    #[test]
    fn comeca_na_ultima_jogada() {
        assert_eq!(ultima(&[cheio(5), cheio(9), Espaco::Vazio]), 1);
        assert_eq!(ultima(&[Espaco::Vazio, Espaco::Falhou(Falha::Nova), cheio(2)]), 2);
    }
}
