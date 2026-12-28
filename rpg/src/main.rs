//! Roguelike no universo de Ruina, muito depois de Ruina: ninguém lembra o que aconteceu.
//!
//! Cada módulo é um plugin do Bevy. Quem for ler do zero: comece por `heroi.rs`.
// no Windows, a versão final abre sem a janela preta do terminal
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod andar;
mod aparencia;
mod aprende;
mod arma;
mod arremesso;
mod balao;
mod bicho;
mod bolsa;
mod boneco;
mod brasenho;
mod build;
mod camera;
mod caminho;
mod carga;
mod cena;
mod coisa;
mod comando;
mod couro;
mod elfo;
mod falas;
mod fatos;
mod felugem;
mod ficha;
mod fisica;
mod foto;
mod guardiao;
mod deslembrado;
mod desviante;
mod fauna;
mod ferro;
mod manha;
mod mudados;
mod forjado;
mod lume;
mod repetido;
mod heroi;
mod idolo;
mod impacto;
mod inimigo;
mod jornada;
mod lenco;
mod luta;
mod manchas;
mod mapa;
mod materia;
mod matilha;
mod medidor;
mod memoria;
mod menu;
mod mobilia;
mod molde;
mod mundo;
mod natureza;
mod pano;
mod particulas;
mod partida;
mod passagem;
mod pessoa;
mod pista;
mod pixel;
mod postura;
mod qualidade;
mod raca;
mod raiz;
mod rastro;
mod salva;
mod ser;
mod som;
mod tatico;
mod tela;
mod textura;
mod traje;
mod verde;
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
    // imagem ampliada continua feita de quadradinhos
    let base = DefaultPlugins.set(ImagePlugin::default_nearest()).set(WindowPlugin {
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
    app.insert_resource(raca::Racas::carrega()).insert_resource(natureza::Naturezas::carrega());
    // antes do resto: o teste escolhe a semente da partida
    if let Some(t) = teste {
        app.add_plugins(t);
    }
    app.add_plugins((
        comando::plugin,
        jornada::plugin,
        boneco::plugin,
        cena::plugin,
        camera::plugin,
        heroi::plugin,
        caminho::plugin,
        lenco::plugin,
        tela::plugin,
        carga::plugin,
        (pixel::plugin, qualidade::plugin, textura::plugin),
        rastro::plugin,
        som::plugin,
        memoria::plugin,
    ))
    .add_plugins((mundo::plugin, fisica::plugin, vida::plugin, coisa::plugin, bolsa::plugin, fatos::plugin, particulas::plugin, manchas::plugin, aparencia::plugin, (pano::plugin, traje::plugin, mobilia::plugin), bicho::plugin, felugem::plugin))
    .add_plugins((arma::plugin, build::plugin, impacto::plugin, idolo::plugin, inimigo::plugin, matilha::plugin, brasenho::plugin, tatico::plugin, ficha::plugin, salva::plugin, menu::plugin, medidor::plugin, ser::plugin, postura::plugin))
    .add_plugins((balao::plugin, elfo::plugin, raiz::plugin, guardiao::plugin, lume::plugin, repetido::plugin, deslembrado::plugin, forjado::plugin, desviante::plugin, mudados::plugin, fauna::plugin, manha::plugin, passagem::plugin, pista::plugin))
    .add_plugins((arremesso::plugin, ferro::plugin));
    app.run();
}
