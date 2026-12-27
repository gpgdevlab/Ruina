//! RPG de ação no universo de Ruina, muito depois de Ruina: ninguém lembra o que aconteceu.
//!
//! Cada módulo é um plugin do Bevy. Quem for ler do zero: comece por `heroi.rs`.
// no Windows, a versão final abre sem a janela preta do terminal
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod boneco;
mod caminho;
mod camera;
mod carga;
mod cena;
mod coisa;
mod comando;
mod fisica;
mod foto;
mod heroi;
mod inimigo;
mod lenco;
mod mapa;
mod materia;
mod memoria;
mod mundo;
mod qualidade;
mod rastro;
mod som;
mod tela;
mod vida;

use bevy::app::ScheduleRunnerPlugin;
use bevy::prelude::*;
use bevy::render::RenderPlugin;
use bevy::render::settings::WgpuSettings;
use bevy::window::{PresentMode, WindowResolution};
use bevy::winit::WinitPlugin;

fn main() {
    let teste = foto::Teste::dos_argumentos();
    let mut app = App::new();
    let base = DefaultPlugins.set(WindowPlugin {
        primary_window: Some(Window {
            title: "Ruina RPG (nome provisório)".into(),
            resolution: WindowResolution::new(1280, 720),
            present_mode: if teste.is_some() { PresentMode::AutoNoVsync } else { PresentMode::AutoVsync },
            ..default()
        }),
        ..default()
    });
    if teste.as_ref().is_some_and(|t| t.sem_tela) {
        // só a lógica: sem placa de vídeo nem janela, roda dezenas de vezes mais rápido que o tempo real
        let sem_placa = RenderPlugin { render_creation: WgpuSettings { backends: None, ..default() }.into(), ..default() };
        app.add_plugins((base.set(sem_placa).disable::<WinitPlugin>(), ScheduleRunnerPlugin::run_loop(std::time::Duration::ZERO)));
    } else {
        app.add_plugins(base);
    }
    app.add_plugins((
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
        carga::plugin,
        qualidade::plugin,
        rastro::plugin,
        som::plugin,
        memoria::plugin,
    ))
    .add_plugins((mundo::plugin, fisica::plugin, vida::plugin, coisa::plugin));
    if let Some(t) = teste {
        app.add_plugins(t);
    }
    app.run();
}
