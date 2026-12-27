//! RPG de ação no universo de Ruina, muito depois de Ruina: ninguém lembra o que aconteceu.
//!
//! Cada módulo é um plugin do Bevy. Quem for ler do zero: comece por `heroi.rs`.
mod boneco;
mod caminho;
mod camera;
mod cena;
mod comando;
mod foto;
mod heroi;
mod inimigo;
mod lenco;
mod mapa;
mod tela;

use bevy::prelude::*;
use bevy::window::{PresentMode, WindowResolution};

fn main() {
    let teste = foto::Teste::dos_argumentos();
    let mut app = App::new();
    app.add_plugins(DefaultPlugins.set(WindowPlugin {
        primary_window: Some(Window {
            title: "Ruina RPG (nome provisório)".into(),
            resolution: WindowResolution::new(1280, 720),
            present_mode: if teste.is_some() { PresentMode::AutoNoVsync } else { PresentMode::AutoVsync },
            ..default()
        }),
        ..default()
    }))
    .add_plugins((
        mapa::plugin,
        comando::plugin,
        boneco::plugin,
        cena::plugin,
        camera::plugin,
        heroi::plugin,
        inimigo::plugin,
        caminho::plugin,
        lenco::plugin,
        tela::plugin,
    ));
    if let Some(t) = teste {
        app.add_plugins(t);
    }
    app.run();
}
