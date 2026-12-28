//! Junta teclado, mouse e controle num lugar só. O resto do jogo nunca pergunta "que tecla?", só "o que ele quer fazer?".
use bevy::input::mouse::AccumulatedMouseScroll;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};
use bevy::window::{CursorGrabMode, CursorIcon, CursorOptions, CustomCursor, CustomCursorImage, PrimaryWindow};

use crate::caminho::Ritmo;

#[derive(Resource, Default, Clone, Debug)]
pub struct Comando {
    /// x: direita da tela, y: para o fundo, tamanho até 1
    pub mover: Vec2,
    pub mira: Mira,
    pub correr: bool,
    pub golpe: bool,
    pub pesado: bool,
    pub esquiva: bool,
    pub trava: bool,
    /// pegar o que está perto ou olhar de perto alguma coisa do cenário
    pub olha: bool,
    /// beber o que está na mão
    pub usa: bool,
    /// segurando o botão de usar: derrama
    pub usando: bool,
    pub joga: bool,
    /// espaço da bolsa escolhido direto pelo número
    pub escolhe: Option<usize>,
    /// passa para o próximo (1) ou volta (-1)
    pub roda: i32,
    /// segurando a guarda
    pub defesa: bool,
    /// abre ou fecha a lista de habilidades
    pub tatico: bool,
    /// passa para a próxima arma
    pub troca: bool,
    /// abre ou fecha a folha do personagem
    pub ficha: bool,
    /// abre o menu do jogo
    pub menu: bool,
    /// menus: um passo por toque (x: direita, y: baixo)
    pub nav: IVec2,
    pub confirma: bool,
    pub volta: bool,
}

impl Comando {
    /// Um menu está na frente: o corpo dele não recebe nada.
    pub fn cala(&mut self) {
        *self = Self::default();
    }
}

/// Para onde ele aponta, separado de para onde anda.
#[derive(Default, Clone, Copy, Debug, PartialEq)]
pub enum Mira {
    /// só teclado, ou analógico direito solto: aponta para onde anda
    #[default]
    Nenhuma,
    /// o mouse, em partes da janela (0 a 1, de cima para baixo)
    Ponto(Vec2),
    /// o analógico direito
    Lado(Vec2),
}

/// Quem roda antes de quem: primeiro ler o que o jogador quer, depois agir.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub enum Fase {
    Ler,
    Agir,
    Mostrar,
}

/// O modo de teste entra logo depois daqui e troca o comando do jogador pelo do roteiro.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct Leitura;

/// Menus leem o comando aqui e, se estiverem abertos, o calam antes que o herói veja.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct Menus;

pub fn plugin(app: &mut App) {
    app.init_resource::<Comando>()
        .configure_sets(Update, (Fase::Ler, Fase::Agir, Fase::Mostrar).chain())
        .configure_sets(Update, Menus.in_set(Fase::Ler).after(Leitura))
        .add_systems(Update, (prende_mouse, le).chain().in_set(Fase::Ler).in_set(Leitura))
        .add_systems(Last, veste_mouse.before(bevy::window::CursorSystems::Update));
}

fn prende_mouse(ritmo: Res<Ritmo>, botoes: Res<ButtonInput<MouseButton>>, q: Single<(&mut CursorOptions, &Window), With<PrimaryWindow>>, mut volta: Local<bool>) {
    let (mut cursor, janela) = q.into_inner();
    // quem troca de janela quer o mouse de volta, e ao voltar para o jogo quer jogar sem ter que clicar antes
    if !janela.focused {
        if cursor.grab_mode != CursorGrabMode::None {
            *volta = true;
            solta_mouse(&mut cursor, true);
        }
        return;
    }
    if std::mem::take(&mut *volta) && !ritmo.pausa {
        solta_mouse(&mut cursor, false);
    }
    // num menu com o mouse solto, o clique é para escolher
    if botoes.just_pressed(MouseButton::Left) && cursor.grab_mode == CursorGrabMode::None && !ritmo.pausa {
        solta_mouse(&mut cursor, false);
    }
}

/// Solta o mouse para um menu, ou o prende na janela.
///
/// Nunca usar `visible = false` com ele preso: no Windows, a biblioteca de janelas tranca um cursor preso e escondido num
/// quadradinho de um ponto no meio da tela, e a mira não sai do lugar. Quem o faz sumir é `veste_mouse`.
pub fn solta_mouse(cursor: &mut CursorOptions, solta: bool) {
    cursor.grab_mode = if solta { CursorGrabMode::None } else { CursorGrabMode::Confined };
    cursor.visible = true;
}

/// A mira é desenhada pelo jogo (`tela.rs`), então o cursor preso ganha um desenho que não se vê.
fn veste_mouse(mut cmd: Commands, janela: Single<(Entity, &CursorOptions), (With<PrimaryWindow>, Changed<CursorOptions>)>, mut imagens: ResMut<Assets<Image>>, mut some: Local<Option<Handle<Image>>>) {
    let (e, cursor) = *janela;
    let handle = some.get_or_insert_with(|| {
        // quase transparente, e não de todo: com tudo zerado o Windows ignora a transparência e pinta um quadrado preto
        imagens.add(Image::new_fill(Extent3d { width: 16, height: 16, depth_or_array_layers: 1 }, TextureDimension::D2, &[0, 0, 0, 1], TextureFormat::Rgba8UnormSrgb, bevy::asset::RenderAssetUsages::MAIN_WORLD))
    });
    cmd.entity(e).insert(if cursor.grab_mode == CursorGrabMode::None { CursorIcon::default() } else { CursorIcon::Custom(CustomCursor::Image(CustomCursorImage { handle: handle.clone(), ..default() })) });
}

/// Um botão, duas ações: soltar logo é um toque, passar disso é segurar. O toque só vale ao soltar, porque antes disso
/// ainda não dá para saber qual dos dois é.
fn toque_ou_segura(apertado: bool, dt: f32, ha: &mut f32) -> (bool, bool) {
    const TOQUE: f32 = 0.25;
    let antes = *ha;
    *ha = if apertado { antes + dt } else { 0.0 };
    (!apertado && antes > 0.0 && antes <= TOQUE, *ha > TOQUE)
}

fn le(
    mut c: ResMut<Comando>,
    teclas: Res<ButtonInput<KeyCode>>,
    botoes: Res<ButtonInput<MouseButton>>,
    rodinha: Res<AccumulatedMouseScroll>,
    controles: Query<&Gamepad>,
    janela: Single<(&CursorOptions, &Window), With<PrimaryWindow>>,
    (tempo, ritmo): (Res<Time<Real>>, Res<Ritmo>),
    mut com_mouse: Local<bool>,
    mut antes: Local<bool>,
    mut estava: Local<Option<Vec2>>,
    mut segurou: Local<f32>,
    mut analogico: Local<IVec2>,
) {
    let (cursor, janela) = *janela;
    // sem menu na frente o mouse vale mesmo solto: prender é conforto, e há sistema que não deixa
    let preso = cursor.grab_mode != CursorGrabMode::None || !ritmo.pausa;
    let agora = janela.cursor_position();
    let andou = agora.is_some() && *estava != agora;
    *estava = agora;
    // quem mexeu no mouse por último mira com ele; quem bate pelo teclado ou pelo controle mira andando
    if preso && (andou || botoes.get_just_pressed().next().is_some()) {
        *com_mouse = true;
    } else if teclas.any_just_pressed([KeyCode::KeyJ, KeyCode::KeyK]) || controles.iter().any(|g| g.get_just_pressed().next().is_some() || g.right_stick().length() > 0.3) {
        *com_mouse = false;
    }
    // o clique que traz a janela para a frente não pode virar golpe: só valem os de quando ela já estava
    let vale = preso && (*antes || !janela.focused);
    *antes = janela.focused;
    let eixo = |mais: [KeyCode; 2], menos: [KeyCode; 2]| teclas.any_pressed(mais) as i32 as f32 - teclas.any_pressed(menos) as i32 as f32;
    let toque = |v: [KeyCode; 2]| teclas.any_just_pressed(v) as i32;
    let mut n = Comando {
        mover: Vec2::new(eixo([KeyCode::KeyD, KeyCode::ArrowRight], [KeyCode::KeyA, KeyCode::ArrowLeft]), eixo([KeyCode::KeyW, KeyCode::ArrowUp], [KeyCode::KeyS, KeyCode::ArrowDown])),
        mira: agora.filter(|_| *com_mouse && preso).map_or(Mira::Nenhuma, |p| Mira::Ponto(p / janela.size())),
        correr: teclas.pressed(KeyCode::ShiftLeft),
        golpe: vale && botoes.just_pressed(MouseButton::Left) || teclas.just_pressed(KeyCode::KeyJ),
        pesado: vale && botoes.just_pressed(MouseButton::Right) || teclas.just_pressed(KeyCode::KeyK),
        esquiva: teclas.just_pressed(KeyCode::Space),
        trava: teclas.just_pressed(KeyCode::KeyQ),
        olha: teclas.just_pressed(KeyCode::KeyE),
        joga: teclas.just_pressed(KeyCode::KeyR),
        escolhe: [KeyCode::Digit1, KeyCode::Digit2, KeyCode::Digit3, KeyCode::Digit4, KeyCode::Digit5].iter().position(|k| teclas.just_pressed(*k)),
        roda: if preso && rodinha.delta.y != 0.0 { -rodinha.delta.y.signum() as i32 } else { 0 },
        defesa: teclas.any_pressed([KeyCode::ControlLeft, KeyCode::KeyC]) || vale && botoes.pressed(MouseButton::Back),
        tatico: teclas.just_pressed(KeyCode::Tab),
        troca: teclas.just_pressed(KeyCode::KeyX),
        ficha: teclas.just_pressed(KeyCode::KeyI),
        menu: teclas.just_pressed(KeyCode::Escape),
        nav: IVec2::new(toque([KeyCode::KeyD, KeyCode::ArrowRight]) - toque([KeyCode::KeyA, KeyCode::ArrowLeft]), toque([KeyCode::KeyS, KeyCode::ArrowDown]) - toque([KeyCode::KeyW, KeyCode::ArrowUp])),
        confirma: vale && botoes.just_pressed(MouseButton::Left) || teclas.any_just_pressed([KeyCode::KeyE, KeyCode::Enter, KeyCode::Space]),
        volta: vale && botoes.just_pressed(MouseButton::Right) || teclas.any_just_pressed([KeyCode::Escape, KeyCode::Backspace]),
        ..default()
    };
    let mut usar = teclas.pressed(KeyCode::KeyF);
    for g in &controles {
        // zona morta: analógico parado nunca marca zero exato
        let zona = |v: Vec2| if v.length() < 0.18 { Vec2::ZERO } else { v };
        n.mover += zona(g.left_stick());
        if g.right_stick().length() > 0.3 {
            n.mira = Mira::Lado(g.right_stick());
        }
        n.correr |= g.pressed(GamepadButton::RightTrigger2) || g.pressed(GamepadButton::LeftThumb);
        n.golpe |= g.just_pressed(GamepadButton::West);
        n.pesado |= g.just_pressed(GamepadButton::North);
        n.esquiva |= g.just_pressed(GamepadButton::East);
        n.olha |= g.just_pressed(GamepadButton::South);
        n.trava |= g.just_pressed(GamepadButton::RightThumb);
        usar |= g.pressed(GamepadButton::DPadUp);
        n.joga |= g.just_pressed(GamepadButton::RightTrigger);
        n.roda += g.just_pressed(GamepadButton::DPadRight) as i32 - g.just_pressed(GamepadButton::DPadLeft) as i32;
        n.defesa |= g.pressed(GamepadButton::LeftTrigger2);
        n.tatico |= g.just_pressed(GamepadButton::LeftTrigger);
        n.troca |= g.just_pressed(GamepadButton::DPadDown);
        n.ficha |= g.just_pressed(GamepadButton::Start);
        n.menu |= g.just_pressed(GamepadButton::Select);
        n.confirma |= g.just_pressed(GamepadButton::South);
        n.volta |= g.just_pressed(GamepadButton::East);
        n.nav.x += g.just_pressed(GamepadButton::DPadRight) as i32 - g.just_pressed(GamepadButton::DPadLeft) as i32;
        n.nav.y += g.just_pressed(GamepadButton::DPadDown) as i32 - g.just_pressed(GamepadButton::DPadUp) as i32;
        // o analógico inclinado também anda no menu, um passo por inclinada
        let inclina = |v: Vec2| IVec2::new((v.x > 0.6) as i32 - (v.x < -0.6) as i32, (v.y < -0.6) as i32 - (v.y > 0.6) as i32);
        let agora = inclina(g.left_stick());
        if agora != *analogico {
            n.nav += agora;
            *analogico = agora;
        }
    }
    (n.usa, n.usando) = toque_ou_segura(usar, tempo.delta_secs(), &mut segurou);
    n.mover = n.mover.clamp_length_max(1.0);
    *c = n;
}

#[cfg(test)]
mod testes {
    use super::*;

    fn mesa() -> (App, Entity) {
        let mut app = App::new();
        app.init_resource::<Ritmo>().init_resource::<ButtonInput<KeyCode>>().init_resource::<ButtonInput<MouseButton>>().init_resource::<AccumulatedMouseScroll>().init_resource::<Time<Real>>().init_resource::<Assets<Image>>();
        plugin(&mut app);
        let j = app.world_mut().spawn((Window { focused: true, ..default() }, CursorOptions::default(), PrimaryWindow)).id();
        app.update();
        (app, j)
    }
    fn aponta(app: &mut App, j: Entity, onde: Vec2) -> Mira {
        app.world_mut().get_mut::<Window>(j).unwrap().set_cursor_position(Some(onde));
        app.update();
        app.world().resource::<Comando>().mira
    }
    fn clica(app: &mut App) -> bool {
        app.world_mut().resource_mut::<ButtonInput<MouseButton>>().press(MouseButton::Left);
        app.update();
        let golpe = app.world().resource::<Comando>().golpe;
        let mut b = app.world_mut().resource_mut::<ButtonInput<MouseButton>>();
        b.release(MouseButton::Left);
        b.clear();
        golpe
    }

    #[test]
    fn a_mira_vai_aonde_o_mouse_vai() {
        let (mut app, j) = mesa();
        let tam = app.world().get::<Window>(j).unwrap().size();
        // sem ter clicado em nada, e andando bem devagar
        for x in [300.0, 300.5, 301.0] {
            assert_eq!(aponta(&mut app, j, Vec2::new(x, 200.0)), Mira::Ponto(Vec2::new(x, 200.0) / tam));
        }
        assert!(clica(&mut app), "o primeiro clique já é golpe");
        assert_eq!(aponta(&mut app, j, Vec2::new(900.0, 100.0)), Mira::Ponto(Vec2::new(900.0, 100.0) / tam));
    }

    #[test]
    fn preso_nunca_fica_escondido() {
        // é a mistura que tranca o cursor no meio da tela no Windows
        let (mut app, j) = mesa();
        clica(&mut app);
        let c = app.world().get::<CursorOptions>(j).unwrap();
        assert!(c.grab_mode == CursorGrabMode::Confined && c.visible);
        assert!(matches!(app.world().get::<CursorIcon>(j), Some(CursorIcon::Custom(_))), "quem some é o desenho dele");
    }

    #[test]
    fn trocar_de_janela_devolve_o_mouse_e_voltar_o_prende() {
        let (mut app, j) = mesa();
        clica(&mut app);
        app.world_mut().get_mut::<Window>(j).unwrap().focused = false;
        app.update();
        assert_eq!(app.world().get::<CursorOptions>(j).unwrap().grab_mode, CursorGrabMode::None);
        app.world_mut().get_mut::<Window>(j).unwrap().focused = true;
        assert!(!clica(&mut app), "o clique que traz a janela de volta não bate em ninguém");
        assert_eq!(app.world().get::<CursorOptions>(j).unwrap().grab_mode, CursorGrabMode::Confined);
    }

    /// Aperta por `quadros` quadros, solta, e conta quantos toques e quantos quadros segurando saíram.
    fn aperta(quadros: usize) -> (usize, usize) {
        let mut ha = 0.0;
        let saiu: Vec<_> = (0..quadros + 3).map(|i| toque_ou_segura(i < quadros, 1.0 / 60.0, &mut ha)).collect();
        (saiu.iter().filter(|x| x.0).count(), saiu.iter().filter(|x| x.1).count())
    }

    #[test]
    fn beber_e_derramar_nunca_acontecem_juntos() {
        assert_eq!(aperta(1), (1, 0));
        assert_eq!(aperta(10), (1, 0));
        let (toques, segurando) = aperta(60);
        assert_eq!(toques, 0);
        assert!(segurando > 40);
    }
}
