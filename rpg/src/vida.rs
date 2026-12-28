//! Vida de qualquer coisa que possa morrer, e de que ela morreu.
use bevy::prelude::*;

use crate::build::{Ganhos, G};
use crate::heroi::Heroi;
use crate::materia::{Materia, Regras, Vivo};

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum Causa {
    #[default]
    Golpe,
    Calor,
}

#[derive(Component, Debug)]
pub struct Vida {
    pub atual: f32,
    pub cheia: f32,
    /// o último jeito como se machucou: o roteiro usa para saber COMO alguém caiu
    pub causa: Causa,
    /// segundos desde o último machucado
    pub ferido: f32,
}

impl Vida {
    pub fn nova(cheia: f32) -> Self {
        Self { atual: cheia, cheia, causa: Causa::Golpe, ferido: 99.0 }
    }
    pub fn tira(&mut self, quanto: f32, causa: Causa) {
        if quanto > 0.0 {
            self.atual = (self.atual - quanto).max(0.0);
            self.causa = causa;
            self.ferido = 0.0;
        }
    }
    pub fn viva(&self) -> bool {
        self.atual > 0.0
    }
    pub fn fracao(&self) -> f32 {
        self.atual / self.cheia
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, (corpo_sente, passa).in_set(crate::comando::Fase::Ler));
}

/// O que a matéria sofreu (fogo, água fria no ferro quente) e o que foi engolido viram vida a menos ou a mais.
fn corpo_sente(regras: Res<Regras>, tempo: Res<Time>, ganhos: Res<Ganhos>, mut q: Query<(&mut Vida, &mut Materia, Option<&Vivo>, Has<Heroi>)>) {
    for (mut v, mut m, vivo, heroi) in &mut q {
        let dano = std::mem::take(&mut m.bypass_change_detection().dano) * if heroi { ganhos.de(G::Calor) } else { 1.0 };
        if v.viva() {
            v.tira(dano, Causa::Calor);
            if let Some(x) = vivo {
                let pele = if m.arde { 0.0 } else { Vivo::absorve(&regras, m.bypass_change_detection(), tempo.delta_secs()) };
                v.atual = (v.atual + x.efeitos(&regras).cura * tempo.delta_secs() + pele).min(v.cheia);
            }
        }
    }
}

fn passa(tempo: Res<Time>, mut q: Query<&mut Vida>) {
    q.iter_mut().for_each(|mut v| v.ferido += tempo.delta_secs());
}
