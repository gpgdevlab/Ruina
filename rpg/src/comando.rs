//! Junta teclado, mouse e controle num lugar só. O resto do jogo nunca pergunta "que tecla?", só "o que ele quer fazer?".
use bevy::input::mouse::AccumulatedMouseMotion;
use bevy::prelude::*;
use bevy::window::{CursorGrabMode, CursorOptions, PrimaryWindow};

#[derive(Resource, Default, Clone, Debug)]
pub struct Comando {
    /// x: direita, y: frente (do ponto de vista da câmera), tamanho até 1
    pub mover: Vec2,
    pub olhar: Vec2,
    pub correr: bool,
    pub golpe: bool,
    pub pesado: bool,
    pub esquiva: bool,
    pub trava: bool,
    /// olhar de perto alguma coisa do cenário
    pub olha: bool,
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

pub fn plugin(app: &mut App) {
    app.init_resource::<Comando>()
        .configure_sets(Update, (Fase::Ler, Fase::Agir, Fase::Mostrar).chain())
        .add_systems(Update, (prende_mouse, le).chain().in_set(Fase::Ler).in_set(Leitura));
}

fn prende_mouse(botoes: Res<ButtonInput<MouseButton>>, teclas: Res<ButtonInput<KeyCode>>, mut cursor: Single<&mut CursorOptions, With<PrimaryWindow>>) {
    if botoes.just_pressed(MouseButton::Left) && cursor.grab_mode == CursorGrabMode::None {
        cursor.grab_mode = CursorGrabMode::Locked;
        cursor.visible = false;
    }
    if teclas.just_pressed(KeyCode::Escape) {
        cursor.grab_mode = CursorGrabMode::None;
        cursor.visible = true;
    }
}

fn le(
    mut c: ResMut<Comando>,
    teclas: Res<ButtonInput<KeyCode>>,
    botoes: Res<ButtonInput<MouseButton>>,
    mouse: Res<AccumulatedMouseMotion>,
    controles: Query<&Gamepad>,
    cursor: Single<&CursorOptions, With<PrimaryWindow>>,
    tempo: Res<Time<Real>>,
    mut antes: Local<bool>,
) {
    let preso = cursor.grab_mode != CursorGrabMode::None;
    // o clique que prende o mouse não pode virar golpe: só valem os cliques de quando ele já estava preso
    let vale = preso && *antes;
    *antes = preso;
    let eixo = |mais: [KeyCode; 2], menos: [KeyCode; 2]| teclas.any_pressed(mais) as i32 as f32 - teclas.any_pressed(menos) as i32 as f32;
    let mut n = Comando {
        mover: Vec2::new(eixo([KeyCode::KeyD, KeyCode::ArrowRight], [KeyCode::KeyA, KeyCode::ArrowLeft]), eixo([KeyCode::KeyW, KeyCode::ArrowUp], [KeyCode::KeyS, KeyCode::ArrowDown])),
        olhar: if preso { mouse.delta * 0.0024 } else { Vec2::ZERO },
        correr: teclas.pressed(KeyCode::ShiftLeft),
        golpe: vale && botoes.just_pressed(MouseButton::Left) || teclas.just_pressed(KeyCode::KeyJ),
        pesado: vale && botoes.just_pressed(MouseButton::Right) || teclas.just_pressed(KeyCode::KeyK),
        esquiva: teclas.just_pressed(KeyCode::Space),
        trava: teclas.any_just_pressed([KeyCode::KeyQ, KeyCode::Tab]),
        olha: teclas.just_pressed(KeyCode::KeyE),
    };
    for g in &controles {
        // zona morta: analógico parado nunca marca zero exato
        let zona = |v: Vec2| if v.length() < 0.18 { Vec2::ZERO } else { v };
        n.mover += zona(g.left_stick());
        n.olhar += zona(g.right_stick()) * Vec2::new(1.0, -1.0) * 3.0 * tempo.delta_secs();
        n.correr |= g.pressed(GamepadButton::RightTrigger2) || g.pressed(GamepadButton::LeftThumb);
        n.golpe |= g.just_pressed(GamepadButton::West);
        n.pesado |= g.just_pressed(GamepadButton::North);
        n.esquiva |= g.just_pressed(GamepadButton::East);
        n.olha |= g.just_pressed(GamepadButton::South);
        n.trava |= g.just_pressed(GamepadButton::RightThumb);
    }
    n.mover = n.mover.clamp_length_max(1.0);
    *c = n;
}
