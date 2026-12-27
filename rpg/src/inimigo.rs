//! O Ídolo: uma imagem de VULKAR que os fiéis montaram com sucata da frota. Não é o Eco, e o jogo não diz por que ela anda.
use bevy::prelude::*;

use crate::boneco::{Animador, Corpo};
use crate::camera::{suave, CameraJogo};
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi};
use crate::materia::{Materia, Regras, Vivo};
use crate::mundo::Presenca;
use crate::rastro::Faiscas;
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Espera,
    Persegue,
    /// golpe de martelo: 0 = de cima, 1 = giro
    Bate { qual: usize, t: f32, valeu: bool },
    Descansa { t: f32 },
    Treme { t: f32 },
    Cai { t: f32 },
}

struct Batida {
    anim: &'static str,
    vel: f32,
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    /// abertura do golpe: 1 = só na frente, -1 = em volta
    cone: f32,
    dano: f32,
}

const BATIDAS: [Batida; 2] = [
    Batida { anim: "pesado", vel: 0.85, ativo: (0.98, 1.22), fim: 2.0, alcance: 2.9, cone: 0.55, dano: 24.0 },
    Batida { anim: "giro", vel: 0.85, ativo: (0.80, 1.10), fim: 1.85, alcance: 2.7, cone: -0.1, dano: 16.0 },
];

#[derive(Component)]
pub struct Inimigo {
    pub raio: f32,
    estado: Estado,
    frente: Vec3,
    empurra: Vec3,
    casa: Vec3,
    conta: usize,
}

impl Inimigo {
    pub fn vivo(&self) -> bool {
        !matches!(self.estado, Estado::Cai { .. })
    }
    /// Está atrás do jogador?
    pub fn cacando(&self) -> bool {
        !matches!(self.estado, Estado::Espera | Estado::Cai { .. })
    }
    /// O golpe acerta daqui a menos de `antes` segundos? (usado no modo de teste)
    pub fn vai_bater(&self, antes: f32) -> bool {
        matches!(self.estado, Estado::Bate { qual, t, valeu: false } if t > BATIDAS[qual].ativo.0 - antes && t < BATIDAS[qual].ativo.1)
    }
    /// o martelo já encostou no chão neste golpe?
    pub fn no_chao(&self) -> bool {
        matches!(self.estado, Estado::Bate { qual: 0, t, .. } if t >= BATIDAS[0].ativo.0 + 0.08)
    }
    pub fn apanha(&mut self, vida: &mut Vida, dano: f32, dir: Vec3, forte: bool) {
        vida.tira(dano, Causa::Golpe);
        self.empurra = dir * if forte { 4.5 } else { 1.6 };
        if forte || !matches!(self.estado, Estado::Bate { .. }) {
            // golpe fraco não interrompe a martelada: dá motivo para esquivar
            self.estado = Estado::Treme { t: 0.0 };
        }
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, nasce).add_systems(Update, (pensa, anima).chain().in_set(Fase::Agir).after(AcaoHeroi).before(Movimento));
}

fn nasce(mut cmd: Commands, regras: Res<Regras>) {
    for p in [Vec3::new(1.4, 0.0, -3.0), Vec3::new(-1.6, 0.0, -14.5)] {
        cmd.spawn((
            Inimigo { raio: 0.6, estado: Estado::Espera, frente: Vec3::Z, empurra: Vec3::ZERO, casa: p, conta: 0 },
            Corpo { arquivo: "idolo.glb", escala: 1.28 },
            Transform::from_translation(p),
            Visibility::default(),
            (Vida::nova(130.0), Materia::idolo(&regras), Presenca { raio: 0.6, meio: 1.1, no_chao: true }, Andador::novo(0.6, 2.4, Camada::Corpo)),
        ));
    }
}

type Corpos<'a> = (Entity, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a mut Materia);

#[allow(clippy::too_many_arguments)]
fn pensa(tempo: Res<Time>, regras: Res<Regras>, mut faiscas: MessageWriter<Faiscas>, mut pancadas: MessageWriter<Pancada>, mut cam: Single<&mut CameraJogo>, heroi: Single<(&mut Heroi, &Transform, &mut Vida, &Vivo), Without<Inimigo>>, mut q: Query<Corpos>) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv, sangue) = heroi.into_inner();
    for (eu, mut i, mut t, mut a, mut v, mut corpo) in &mut q {
        // não importa se foi lâmina, fogo ou água fria: sem vida, cai
        if !v.viva() && i.vivo() {
            i.estado = Estado::Cai { t: 0.0 };
            a.fantasma = true;
        }
        let d = (ht.translation - t.translation).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(i.frente);
        let mut anda = Vec3::ZERO;
        let mut mira = 0.0;
        let vivo = hv.viva();
        match i.estado {
            Estado::Espera => {
                if dist < 9.0 && vivo {
                    i.estado = Estado::Persegue;
                }
            }
            Estado::Persegue => {
                mira = 5.0;
                if !vivo || dist > 15.0 {
                    let volta = (i.casa - t.translation).with_y(0.0);
                    anda = volta.clamp_length_max(1.3);
                    if volta.length() < 0.3 {
                        i.estado = Estado::Espera;
                    }
                } else if dist < 2.3 {
                    let qual = i.conta % 3 % 2;
                    i.conta += 1;
                    i.estado = Estado::Bate { qual, t: 0.0, valeu: false };
                } else {
                    anda = dir * 1.75;
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.75 {
                    mira = 3.0;
                    anda = dir * if dist > 1.7 { 0.9 } else { 0.0 };
                }
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && i.frente.dot(dir) > b.cone && vivo {
                    valeu = true;
                    if h.invulneravel() {
                        h.por_um_triz(t.translation);
                    } else {
                        h.apanha(&mut hv, b.dano, sangue.efeitos(&regras).embriaguez, dir);
                        cam.tremor = 0.9;
                    }
                }
                if qual == 0 && tb - dt < b.ativo.0 + 0.08 && tb >= b.ativo.0 + 0.08 {
                    cam.tremor = cam.tremor.max(0.6);
                    faiscas.write(Faiscas { onde: t.translation + i.frente * 1.9 + Vec3::Y * 0.1, dir: Vec3::Y * 0.9, quantas: 34, forca: 6.0 });
                    pancadas.write(Pancada { onde: t.translation + i.frente * 1.9 + Vec3::Y * 0.2, raio: 1.7, impulso: i.frente * 5.0 + Vec3::Y * 4.0, de: eu });
                }
                i.estado = if tb > b.fim { Estado::Descansa { t: 0.0 } } else { Estado::Bate { qual, t: tb, valeu } };
            }
            Estado::Descansa { t: td } => {
                mira = 2.0;
                i.estado = if td + dt > 0.9 { Estado::Persegue } else { Estado::Descansa { t: td + dt } };
            }
            Estado::Treme { t: tt } => i.estado = if tt + dt > 0.45 { Estado::Persegue } else { Estado::Treme { t: tt + dt } },
            Estado::Cai { t: tc } => {
                i.estado = Estado::Cai { t: tc + dt };
                // cena de teste: ele se remonta, mas só depois de dar tempo de explorar o templo com calma
                if tc > 45.0 && dist > 7.0 {
                    *v = Vida::nova(v.cheia);
                    *corpo = Materia::idolo(&regras);
                    a.fantasma = false;
                    i.estado = Estado::Espera;
                    t.translation = i.casa;
                }
            }
        }
        if mira > 0.0 {
            i.frente = i.frente.lerp(dir, suave(mira, dt)).normalize_or(dir);
        }
        i.empurra *= 1.0 - suave(7.0, dt);
        a.quer = anda + i.empurra;
        t.rotation = Quat::from_rotation_y(i.frente.x.atan2(i.frente.z));
    }
}

fn anima(mut q: Query<(&Inimigo, &mut Animador)>, mut players: Query<(&mut AnimationPlayer, &mut AnimationTransitions)>) {
    for (i, mut a) in &mut q {
        match i.estado {
            Estado::Espera | Estado::Descansa { .. } => a.toca(&mut players, "parado", 0.25, 0.8, true),
            Estado::Persegue => a.toca(&mut players, "andar", 0.25, 0.95, true),
            Estado::Bate { qual, t, .. } if t < 0.05 && a.atual != BATIDAS[qual].anim => a.toca(&mut players, BATIDAS[qual].anim, 0.12, BATIDAS[qual].vel, false),
            Estado::Treme { t } if t < 0.03 => a.toca(&mut players, "apanha", 0.05, 0.9, false),
            Estado::Cai { t } if t < 0.05 && a.atual != "morre" => a.toca(&mut players, "morre", 0.1, 1.1, false),
            _ => {}
        }
    }
}
