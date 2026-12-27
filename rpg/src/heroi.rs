//! O protagonista: andar, correr, combo de três golpes, golpe pesado, esquiva, apanhar e cair.
//!
//! É uma máquina de estados: em cada momento ele está em UM `Estado`, e só esse estado decide o que pode acontecer.
//! Isso evita o clássico bug de "atacou enquanto rolava enquanto apanhava".
use bevy::prelude::*;

use crate::boneco::{Animador, Corpo};
use crate::caminho::{Dobra, Ritmo};
use crate::camera::{suave, CameraJogo};
use crate::coisa::Pancada;
use crate::comando::{Comando, Fase};
use crate::fisica::{ate_onde, Andador, Camada};
use crate::inimigo::Inimigo;
use crate::mapa::Mapa;
use crate::materia::{Chao, Efeitos, Materia, Regras, Vivo};
use crate::mundo::Presenca;
use crate::rastro::Faiscas;
use crate::vida::{Causa, Vida};
use avian3d::prelude::MoveAndSlide;

/// Tudo que define um golpe. Mexer no "peso" da luta é mexer aqui. Tempos em segundos, já contando a velocidade.
pub struct Golpe {
    pub anim: &'static str,
    pub vel: f32,
    /// janela em que a lâmina machuca
    pub ativo: (f32, f32),
    /// a partir daqui dá para emendar o próximo golpe ou esquivar
    pub solta: f32,
    pub fim: f32,
    pub avanco: f32,
    pub alcance: f32,
    pub dano: f32,
    pub tremor: f32,
}

pub const COMBO: [Golpe; 3] = [
    Golpe { anim: "golpe1", vel: 0.95, ativo: (0.12, 0.30), solta: 0.30, fim: 0.62, avanco: 0.9, alcance: 2.3, dano: 9.0, tremor: 0.35 },
    Golpe { anim: "golpe2", vel: 1.0, ativo: (0.12, 0.34), solta: 0.36, fim: 0.70, avanco: 0.9, alcance: 2.3, dano: 11.0, tremor: 0.40 },
    Golpe { anim: "golpe3", vel: 1.25, ativo: (0.42, 0.72), solta: 0.92, fim: 1.25, avanco: 1.8, alcance: 2.6, dano: 20.0, tremor: 0.70 },
];
pub const PESADO: Golpe = Golpe { anim: "pesado", vel: 1.2, ativo: (0.62, 0.86), solta: 1.10, fim: 1.45, avanco: 1.5, alcance: 2.7, dano: 30.0, tremor: 0.9 };

const PASSO: f32 = 2.0;
const TROTE: f32 = 5.2;
const CORRIDA: f32 = 7.6;
const ESQUIVA: f32 = 0.78;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Estado {
    Livre,
    /// índice no combo (3 = pesado)
    Golpe { n: usize, t: f32 },
    Esquiva { t: f32, dir: Vec3 },
    Apanha { t: f32 },
    Caido { t: f32 },
    /// mexendo com a mão livre
    Gesto { qual: Gesto, t: f32 },
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Gesto {
    Pega,
    Bebe,
    Joga,
    Carinho,
}

impl Gesto {
    /// (movimento, velocidade, quando a mão faz o que foi fazer, quando acaba)
    fn dados(self) -> (&'static str, f32, f32, f32) {
        match self {
            Gesto::Pega => ("pega", 1.9, 0.38, 0.80),
            Gesto::Bebe => ("bebe", 1.3, 0.75, 1.25),
            Gesto::Joga => ("joga", 1.8, 0.55, 0.90),
            // o mesmo agachar de quem pega algo do chão, sem pressa
            Gesto::Carinho => ("pega", 0.95, 0.75, 1.60),
        }
    }
}

#[derive(Component)]
pub struct Heroi {
    pub estado: Estado,
    vel: Vec3,
    pub frente: Vec3,
    fila: Option<usize>,
    acertou: Vec<Entity>,
    /// um inimigo teria acertado durante a esquiva: o Caminho dobra em volta dele
    quase: Option<Vec3>,
    dobrou: bool,
    /// gesto que acabou de surtir efeito; `bolsa.rs` lê e limpa
    pub fez: Option<Gesto>,
}

/// Os inimigos agem depois do herói, no mesmo quadro.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct AcaoHeroi;

pub const VIDA: f32 = 100.0;

impl Heroi {
    pub fn invulneravel(&self) -> bool {
        // apanhando também conta: dois inimigos juntos não podem prender o jogador numa sequência sem saída
        matches!(self.estado, Estado::Caido { .. } | Estado::Apanha { .. }) || matches!(self.estado, Estado::Esquiva { t, .. } if t < 0.52)
    }
    /// Um golpe passou por ele durante a esquiva. Só conta se ele esquivou em cima da hora: cedo demais é só uma esquiva comum.
    pub fn por_um_triz(&mut self, inimigo: Vec3) {
        if matches!(self.estado, Estado::Esquiva { t, .. } if t < 0.24) {
            self.quase = Some(inimigo);
        }
    }
    pub fn gesto(&mut self, qual: Gesto) {
        self.estado = Estado::Gesto { qual, t: 0.0 };
        self.fila = None;
        self.fez = None;
    }
    pub fn cortando(&self) -> bool {
        matches!(self.estado, Estado::Golpe { n, t } if t > golpe(n).ativo.0 - 0.05 && t < golpe(n).ativo.1 + 0.03)
    }
    /// Quem está bêbado sente menos: `alivio` vai de 0 a 1.
    pub fn apanha(&mut self, vida: &mut Vida, dano: f32, alivio: f32, de: Vec3) {
        let dano = dano * (1.0 - 0.25 * alivio.min(1.0));
        vida.tira(dano, Causa::Golpe);
        self.vel = de * 3.5;
        self.estado = Estado::Apanha { t: 0.0 };
        self.fila = None;
    }
}

pub fn golpe(n: usize) -> &'static Golpe {
    static P: Golpe = PESADO;
    static C: [Golpe; 3] = COMBO;
    C.get(n).unwrap_or(&P)
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, nasce).add_systems(Update, (age, corta, anima).chain().in_set(Fase::Agir).in_set(AcaoHeroi));
}

/// Meio do corpo e raio, para as regras de matéria.
const PRESENCA: Presenca = Presenca { raio: 0.35, meio: 0.9, no_chao: true };

fn nasce(mut cmd: Commands, mapa: Res<Mapa>, regras: Res<Regras>) {
    cmd.spawn((
        Heroi { estado: Estado::Livre, vel: Vec3::ZERO, frente: Vec3::NEG_Z, fila: None, acertou: vec![], quase: None, dobrou: false, fez: None },
        Corpo { arquivo: "heroi.glb", escala: 1.0 },
        Transform::from_xyz(0.0, 0.0, mapa.z1 - 3.0),
        Visibility::default(),
        (Vida::nova(VIDA), Materia::gente(&regras), Vivo::novo(70.0, 0.0), PRESENCA, Andador::novo(0.35, 1.75, Camada::Heroi)),
    ));
}

fn vira(atual: Vec3, quer: Vec3, k: f32) -> Vec3 {
    let a = atual.x.atan2(atual.z);
    let b = quer.x.atan2(quer.z);
    let d = (b - a + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
    let r = a + d * k;
    Vec3::new(r.sin(), 0.0, r.cos())
}

#[allow(clippy::too_many_arguments)]
fn age(
    comando: Res<Comando>,
    tempo: Res<Time>,
    mapa: Res<Mapa>,
    regras: Res<Regras>,
    mut chao: ResMut<Chao>,
    fisica: MoveAndSlide,
    mut ritmo: ResMut<Ritmo>,
    mut dobras: MessageWriter<Dobra>,
    cam: Single<&CameraJogo>,
    q: Single<(&mut Heroi, &mut Transform, &mut Andador, &mut Vida, &mut Materia, &mut Vivo), Without<Inimigo>>,
    inimigos: Query<(&Transform, &Inimigo)>,
) {
    let (mut h, mut t, mut anda, mut vida, mut corpo, mut vivo) = q.into_inner();
    let dt = tempo.delta_secs();
    let Efeitos { embriaguez, .. } = vivo.efeitos(&regras);
    if !vida.viva() && !matches!(h.estado, Estado::Caido { .. }) {
        h.estado = Estado::Caido { t: 0.0 };
        h.fila = None;
    }
    let giro = Quat::from_rotation_y(cam.giro);
    // bêbado não anda reto: a direção que ele toma balança em volta da que o jogador pediu
    let s = tempo.elapsed_secs();
    let tonto = Quat::from_rotation_y(((s * 1.7).sin() + (s * 2.9 + 1.0).sin() * 0.6) * 0.42 * embriaguez.min(1.8));
    let quer = tonto * giro * Vec3::new(comando.mover.x, 0.0, -comando.mover.y);
    // mira macia: golpe sem direção procura o inimigo mais perto
    let perto = inimigos
        .iter()
        .filter(|(_, i)| i.vivo())
        .map(|(x, _)| x.translation - t.translation)
        .filter(|d| d.length() < 4.2)
        .min_by(|a, b| a.length().total_cmp(&b.length()));

    let pedido = if comando.pesado { Some(3) } else if comando.golpe { Some(0) } else { None };
    match h.estado {
        Estado::Livre => {
            let teto = if comando.correr { CORRIDA } else if comando.mover.length() < 0.55 { PASSO } else { TROTE };
            let alvo = quer.normalize_or_zero() * teto * (comando.mover.length() > 0.05) as i32 as f32;
            // arranca rápido e freia mais rápido ainda: resposta imediata sem parecer patins
            let k = if alvo == Vec3::ZERO { 14.0 } else { 9.0 };
            h.vel = h.vel.lerp(alvo, suave(k, dt));
            if quer != Vec3::ZERO {
                h.frente = vira(h.frente, quer, suave(12.0, dt));
            }
            if comando.esquiva {
                comeca_esquiva(&mut h, quer);
                rola_no_chao(&mut corpo, &mut chao, t.translation);
            } else if let Some(n) = pedido.or(h.fila.take()) {
                // a fila guarda o golpe pedido durante a esquiva
                comeca_golpe(&mut h, n, quer, perto);
            }
        }
        Estado::Golpe { n, t: tg } => {
            let g = golpe(n);
            let tg = tg + dt;
            // o avanço cresce e some junto com o golpe; para em cima do inimigo em vez de atravessar
            let k = (tg / g.ativo.1).clamp(0.0, 1.0);
            let encostado = perto.is_some_and(|d| d.length() < 1.45);
            let v = if tg < g.ativo.1 && !encostado { g.avanco / g.ativo.1 * (k * std::f32::consts::PI).sin() * 1.57 } else { 0.0 };
            h.vel = h.frente * v;
            if let Some(d) = perto {
                if tg < g.ativo.0 {
                    h.frente = vira(h.frente, d.with_y(0.0).normalize_or(h.frente), suave(14.0, dt));
                }
            }
            if let Some(p) = pedido {
                h.fila = Some(if p == 3 { 3 } else { (n + 1) % 3 });
            }
            h.estado = Estado::Golpe { n, t: tg };
            if tg >= g.solta {
                if comando.esquiva {
                    comeca_esquiva(&mut h, quer);
                    rola_no_chao(&mut corpo, &mut chao, t.translation);
                } else if let Some(p) = h.fila.take() {
                    comeca_golpe(&mut h, p, quer, perto);
                } else if tg >= g.fim || quer != Vec3::ZERO && tg > g.solta + 0.06 {
                    h.estado = Estado::Livre;
                }
            } else if comando.esquiva && tg < g.ativo.0 {
                comeca_esquiva(&mut h, quer);
            }
        }
        Estado::Esquiva { t: te, dir } => {
            let te = te + dt;
            let k = (te / ESQUIVA).clamp(0.0, 1.0);
            h.vel = dir * 8.2 * (1.0 - k).powf(0.8);
            h.estado = if te >= ESQUIVA { Estado::Livre } else { Estado::Esquiva { t: te, dir } };
            if let Some(p) = pedido {
                h.fila = Some(p);
            }
            if let (Some(ini), false) = (h.quase.take(), h.dobrou) {
                // ele devia ter levado o golpe. O Caminho dobra e ele aparece do outro lado, sem perceber nada
                let atraves = (ini - t.translation).with_y(0.0).normalize_or(dir);
                let de = t.translation;
                // se houver parede atrás do inimigo, sai por um dos lados dele
                let lados = [0.0, 1.57, -1.57].map(|a| ate_onde(&fisica, ini, Quat::from_rotation_y(a) * atraves * 2.1, 0.35));
                let para = *lados.iter().find(|p| p.distance(ini) > 1.6).unwrap_or(&de);
                t.translation = para;
                h.frente = (ini - para).with_y(0.0).normalize_or(-atraves);
                h.vel = Vec3::ZERO;
                h.dobrou = true;
                h.estado = Estado::Livre;
                ritmo.lento = 0.55;
                dobras.write(Dobra { de, para });
                if let Some(p) = h.fila.take() {
                    comeca_golpe(&mut h, p, Vec3::ZERO, Some(ini - para));
                }
            }
        }
        Estado::Gesto { qual, t: tg } => {
            let (_, _, efeito, fim) = qual.dados();
            // bebendo ainda dá para andar devagar; o resto pede o corpo parado
            let alvo = if qual == Gesto::Bebe { quer * PASSO * 0.7 } else { Vec3::ZERO };
            h.vel = h.vel.lerp(alvo, suave(12.0, dt));
            if tg < efeito && tg + dt >= efeito {
                h.fez = Some(qual);
            }
            if qual == Gesto::Joga && tg < efeito {
                let mira = perto.unwrap_or(giro * Vec3::NEG_Z);
                h.frente = vira(h.frente, mira, suave(14.0, dt));
            }
            h.estado = if tg + dt > fim { Estado::Livre } else { Estado::Gesto { qual, t: tg + dt } };
            if comando.esquiva {
                comeca_esquiva(&mut h, quer);
                rola_no_chao(&mut corpo, &mut chao, t.translation);
            }
        }
        Estado::Apanha { t: ta } => {
            h.vel *= 1.0 - suave(8.0, dt);
            h.estado = if ta + dt > 0.42 { Estado::Livre } else { Estado::Apanha { t: ta + dt } };
        }
        Estado::Caido { t: tc } => {
            h.vel *= 1.0 - suave(6.0, dt);
            if tc + dt > 4.2 {
                *vida = Vida::nova(VIDA);
                *corpo = Materia::gente(&regras);
                *vivo = Vivo::novo(70.0, 0.0);
                h.estado = Estado::Livre;
                t.translation = Vec3::new(0.0, 0.0, mapa.z1 - 3.0);
            } else {
                h.estado = Estado::Caido { t: tc + dt };
            }
        }
    }
    // só diz para onde quer ir; paredes, degraus e gente no caminho são problema de `fisica.rs`
    anda.quer = h.vel;
    t.rotation = Quat::from_rotation_y(h.frente.x.atan2(h.frente.z));
}

/// Rolar esfrega no chão boa parte do que está grudado no corpo: é o jeito de se livrar de óleo em chamas.
fn rola_no_chao(corpo: &mut Materia, chao: &mut Chao, onde: Vec3) {
    let sai = corpo.cobre.map(|q| q * 0.45);
    corpo.cobre.iter_mut().zip(&sai).for_each(|(a, b)| *a -= b);
    chao.derrama(onde, 0.5, &sai);
}

fn comeca_esquiva(h: &mut Heroi, quer: Vec3) {
    let dir = quer.try_normalize().unwrap_or(h.frente);
    h.frente = dir;
    h.dobrou = false;
    h.quase = None;
    h.fila = None;
    h.estado = Estado::Esquiva { t: 0.0, dir };
}

fn comeca_golpe(h: &mut Heroi, n: usize, quer: Vec3, perto: Option<Vec3>) {
    if let Some(d) = perto.or(quer.try_normalize()) {
        h.frente = vira(h.frente, d.with_y(0.0).normalize_or(h.frente), 0.7);
    }
    h.acertou.clear();
    h.fila = None;
    h.estado = Estado::Golpe { n, t: 0.0 };
}

/// A lâmina encosta em alguém?
#[allow(clippy::too_many_arguments)]
fn corta(tempo: Res<Time>, mut ritmo: ResMut<Ritmo>, mut faiscas: MessageWriter<Faiscas>, mut pancadas: MessageWriter<Pancada>, mut cam: Single<&mut CameraJogo>, q: Single<(Entity, &mut Heroi, &Transform)>, mut inimigos: Query<(Entity, &Transform, &mut Inimigo, &mut Vida)>) {
    let (eu, mut h, t) = q.into_inner();
    let Estado::Golpe { n, t: tg } = h.estado else { return };
    let g = golpe(n);
    if tg < g.ativo.0 || tg > g.ativo.1 {
        return;
    }
    let frente = h.frente;
    let dt = tempo.delta_secs();
    if tg - dt < g.ativo.0 {
        // a lâmina também leva o que estiver solto pela frente
        pancadas.write(Pancada { onde: t.translation + frente * 1.1 + Vec3::Y * 0.5, raio: 1.25, impulso: (frente + Vec3::Y * 0.25) * g.dano * 0.36, de: eu });
        if n == 3 {
            // o pesado termina no chão de chapa, e chapa com aço solta faísca
            faiscas.write(Faiscas { onde: t.translation + frente * 1.5 + Vec3::Y * 0.05, dir: Vec3::Y * 0.7, quantas: 10, forca: 4.0 });
        }
    }
    for (e, x, mut i, mut v) in &mut inimigos {
        let d = (x.translation - t.translation).with_y(0.0);
        if i.vivo() && !h.acertou.contains(&e) && d.length() < g.alcance + i.raio && d.normalize_or(frente).dot(frente) > 0.25 {
            h.acertou.push(e);
            i.apanha(&mut v, g.dano, d.normalize_or(frente), n >= 2);
            faiscas.write(Faiscas { onde: x.translation - d.normalize_or(frente) * i.raio * 0.8 + Vec3::Y * 1.45, dir: Vec3::Y * 0.3 - frente * 0.4, quantas: 14 + 14 * (n >= 2) as u32, forca: 5.0 });
            ritmo.trava = 0.05 + 0.05 * g.tremor;
            cam.tremor = cam.tremor.max(g.tremor);
        }
    }
}

fn anima(q: Single<(&Heroi, &mut Animador, &Andador)>, mut players: Query<(&mut AnimationPlayer, &mut AnimationTransitions)>, mut antes: Local<Option<Estado>>) {
    let (h, mut a, anda) = q.into_inner();
    // cada golpe ou esquiva novo reinicia o movimento, mesmo que seja o mesmo de antes
    let novo = match (*antes, h.estado) {
        (Some(Estado::Golpe { n: x, t: ta }), Estado::Golpe { n: y, t: tb }) => x != y || tb < ta,
        (Some(Estado::Esquiva { t: ta, .. }), Estado::Esquiva { t: tb, .. }) => tb < ta,
        (Some(Estado::Apanha { t: ta }), Estado::Apanha { t: tb }) => tb < ta,
        (Some(x), y) => std::mem::discriminant(&x) != std::mem::discriminant(&y),
        (None, _) => true,
    };
    *antes = Some(h.estado);
    match h.estado {
        Estado::Livre => {
            // a parede segurou? então ele não está correndo de verdade, e a animação precisa saber disso
            let v = h.vel.length().min(anda.real.length() + 0.1);
            let (nome, vel) = match v {
                v if v < 0.25 => ("parado", 1.0),
                v if v < 3.0 => ("andar", (v / 1.35).clamp(0.6, 1.8)),
                v if v < 6.4 => ("correr", (v / 4.6).clamp(0.7, 1.4)),
                _ => ("disparar", (v / 6.6).clamp(0.8, 1.4)),
            };
            a.toca(&mut players, nome, 0.16, vel, true);
        }
        Estado::Golpe { n, .. } if novo => a.toca(&mut players, golpe(n).anim, 0.07, golpe(n).vel, false),
        Estado::Esquiva { .. } if novo => {
            let v = a.duracao("rolar") / (ESQUIVA + 0.12);
            a.toca(&mut players, "rolar", 0.06, v, false);
        }
        Estado::Gesto { qual, .. } if novo => a.toca(&mut players, qual.dados().0, 0.10, qual.dados().1, false),
        Estado::Apanha { .. } if novo => a.toca(&mut players, "apanha", 0.04, 1.0, false),
        Estado::Caido { .. } if novo => a.toca(&mut players, "morre", 0.10, 1.4, false),
        _ => {}
    }
}
