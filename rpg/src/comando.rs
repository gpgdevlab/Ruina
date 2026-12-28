//! Junta teclado, mouse e controle num lugar só. O resto do jogo nunca pergunta "que tecla?", só "o que ele quer fazer?".
use bevy::input::mouse::{AccumulatedMouseMotion, AccumulatedMouseScroll};
use bevy::prelude::*;
use bevy::window::{CursorGrabMode, CursorOptions, PrimaryWindow};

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
        .add_systems(Update, (prende_mouse, le).chain().in_set(Fase::Ler).in_set(Leitura));
}

fn prende_mouse(ritmo: Res<Ritmo>, botoes: Res<ButtonInput<MouseButton>>, mut cursor: Single<&mut CursorOptions, With<PrimaryWindow>>) {
    // num menu com o mouse solto, o clique é para escolher
    if botoes.just_pressed(MouseButton::Left) && cursor.grab_mode == CursorGrabMode::None && !ritmo.pausa {
        solta_mouse(&mut cursor, false);
    }
}

/// Solta o mouse para um menu, ou o prende na janela: escondido, porque a mira é desenhada pelo jogo (`tela.rs`).
pub fn solta_mouse(cursor: &mut CursorOptions, solta: bool) {
    cursor.grab_mode = if solta { CursorGrabMode::None } else { CursorGrabMode::Confined };
    cursor.visible = solta;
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
    mouse: Res<AccumulatedMouseMotion>,
    rodinha: Res<AccumulatedMouseScroll>,
    controles: Query<&Gamepad>,
    janela: Single<(&CursorOptions, &Window), With<PrimaryWindow>>,
    tempo: Res<Time<Real>>,
    mut com_mouse: Local<bool>,
    mut antes: Local<bool>,
    mut segurou: Local<f32>,
    mut analogico: Local<IVec2>,
) {
    let (cursor, janela) = *janela;
    let preso = cursor.grab_mode != CursorGrabMode::None;
    // quem mexeu no mouse por último mira com ele; quem bate pelo teclado ou pelo controle mira andando
    if preso && (mouse.delta.length() > 2.0 || botoes.get_just_pressed().next().is_some()) {
        *com_mouse = true;
    } else if teclas.any_just_pressed([KeyCode::KeyJ, KeyCode::KeyK]) || controles.iter().any(|g| g.get_just_pressed().next().is_some() || g.right_stick().length() > 0.3) {
        *com_mouse = false;
    }
    // o clique que prende o mouse não pode virar golpe: só valem os cliques de quando ele já estava preso
    let vale = preso && *antes;
    *antes = preso;
    let eixo = |mais: [KeyCode; 2], menos: [KeyCode; 2]| teclas.any_pressed(mais) as i32 as f32 - teclas.any_pressed(menos) as i32 as f32;
    let toque = |v: [KeyCode; 2]| teclas.any_just_pressed(v) as i32;
    let mut n = Comando {
        mover: Vec2::new(eixo([KeyCode::KeyD, KeyCode::ArrowRight], [KeyCode::KeyA, KeyCode::ArrowLeft]), eixo([KeyCode::KeyW, KeyCode::ArrowUp], [KeyCode::KeyS, KeyCode::ArrowDown])),
        mira: janela.cursor_position().filter(|_| *com_mouse && preso).map_or(Mira::Nenhuma, |p| Mira::Ponto(p / janela.size())),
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
    use super::toque_ou_segura;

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
