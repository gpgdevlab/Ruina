//! O protagonista: andar, correr, lutar com três armas, defender, esquivar, apanhar e cair.
//!
//! É uma máquina de estados: em cada momento ele está em UM `Estado`, e só esse estado decide o que pode acontecer.
//! Isso evita o clássico bug de "atacou enquanto rolava enquanto apanhava".
//!
//! O que cada golpe faz está em `luta.rs` e em `assets/regras/armas.json`. Aqui fica só o corpo dele.
use bevy::prelude::*;

use crate::arma::{Fio, QUENTE};
use crate::boneco::{Animador, Corpo};
use crate::build::{Build, Ganhos, Treino, G};
use crate::caminho::{Dobra, Ritmo};
use crate::camera::{suave, CameraJogo};
use crate::coisa::Pancada;
use crate::pano::Talho;
use crate::comando::{Comando, Fase};
use crate::fisica::{ate_onde, Andador, Camada};
use crate::impacto::{Impacto, Tipo};
use crate::inimigo::Inimigo;
use crate::luta::{conta, defende, mira, passada, Armas, Ataque, De, Defesa, Efeito, Forca, Golpe, Impeto, Qual, Jeito};
use crate::mapa::Mapa;
use crate::materia::{encosta, Chao, Efeitos, Materia, Regras, Vivo};
use crate::mundo::{Espirro, Presenca};
use crate::rastro::Faiscas;
use crate::vida::{Causa, Vida};
use avian3d::prelude::MoveAndSlide;

const PASSO: f32 = 2.0;
const TROTE: f32 = 5.2;
const CORRIDA: f32 = 7.6;
/// de lado, com a mira travada
const RODEIO: f32 = 2.7;
/// quanto tempo um botão apertado cedo demais continua valendo
const VALE: f32 = 0.45;
/// parou de bater por menos que isso? a sequência continua de onde estava
const FOLGA: f32 = 0.35;
/// baixar e erguer a guarda sem parar não apara: precisa deste respiro
const RESPIRO: f32 = 0.45;
/// por quanto tempo dá para responder ao golpe aparado
const RESPOSTA: f32 = 1.1;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Estado {
    Livre,
    Golpe { q: Qual, t: f32 },
    /// guarda erguida. `t` já começa adiantado se ele acabou de baixar: guarda repetida não apara
    Defende { t: f32 },
    /// rolar tira o que está grudado nele; o passo é mais curto e mantém os olhos no inimigo
    Esquiva { t: f32, dir: Vec3, rola: bool },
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
    /// arma na brasa do fogareiro
    Forja,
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
            Gesto::Forja => ("martela", 0.85, 0.80, 1.05),
        }
    }
}

/// O que o jogador pediu e ainda não deu para fazer.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Pedido {
    Golpe,
    Pesado,
    Esquiva,
    /// posição em `Armas::habilidades`
    Habilidade(u8),
}

/// O que aconteceu com um golpe que veio nele.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Recebeu {
    Escapou,
    /// escapou no último instante
    Triz,
    Aparou,
    Segurou,
    /// levou, mas não parou o que estava fazendo
    Aguentou,
    Machucou,
}

/// O que a build, o modo de jogo e a bebida mudam na hora de apanhar. Refeito todo quadro.
#[derive(Clone, Copy, Debug)]
pub struct Ajuste {
    pub aparo: f32,
    pub triz: f32,
    pub recebe: f32,
    pub defesa: f32,
}

impl Default for Ajuste {
    fn default() -> Self {
        Self { aparo: 1.0, triz: 1.0, recebe: 1.0, defesa: 1.0 }
    }
}

#[derive(Component)]
pub struct Heroi {
    pub estado: Estado,
    /// em `Armas::armas`
    pub arma: usize,
    pub impeto: Impeto,
    pub ajuste: Ajuste,
    vel: Vec3,
    pub frente: Vec3,
    fila: Option<(Pedido, f32)>,
    /// quem o golpe procura
    mira: Option<Entity>,
    /// metros que o golpe atual anda
    anda: f32,
    /// próximo golpe da sequência, e por quanto tempo ela ainda vale
    prox: u8,
    folga: f32,
    /// o golpe atual não é interrompido por pancada fraca
    firme: bool,
    /// (quem, em qual janela do golpe)
    acertou: Vec<(Entity, usize)>,
    /// mão que está cortando agora
    pub corta: Option<u8>,
    baixou: f32,
    /// um inimigo teria acertado durante a esquiva: o Caminho dobra em volta dele
    quase: Option<(Vec3, bool)>,
    dobrou: bool,
    /// segundos em que o próximo golpe ainda é resposta a um que ele aparou
    pub resposta: f32,
    /// para onde o jogador está andando: é para lá que ele arremessa
    quer: Vec3,
    /// gesto que acabou de surtir efeito; `bolsa.rs`, `bicho.rs` e `arma.rs` leem e limpam
    pub fez: Option<Gesto>,
    /// o mesmo para habilidade que não é golpe
    pub fez_efeito: Option<Efeito>,
    /// a mão esquerda está com uma garrafa
    pub bebendo: bool,
    pub em_luta: bool,
}

/// Os inimigos agem depois do herói, no mesmo quadro.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct AcaoHeroi;

pub const VIDA: f32 = 100.0;
/// (quanto dura, até quando nada o acerta)
const ROLA: (f32, f32) = (0.78, 0.52);
const DESVIA: (f32, f32) = (0.50, 0.34);
/// esquiva começada há menos que isso conta como "em cima da hora"
const TRIZ: f32 = 0.24;

impl Heroi {
    pub fn novo() -> Self {
        Self {
            estado: Estado::Livre,
            arma: 0,
            impeto: Impeto::default(),
            ajuste: Ajuste::default(),
            vel: Vec3::ZERO,
            frente: Vec3::NEG_Z,
            fila: None,
            mira: None,
            anda: 0.0,
            prox: 0,
            folga: 0.0,
            firme: false,
            acertou: vec![],
            corta: None,
            baixou: 9.0,
            quase: None,
            dobrou: false,
            resposta: 0.0,
            quer: Vec3::ZERO,
            fez: None,
            fez_efeito: None,
            bebendo: false,
            em_luta: false,
        }
    }
    pub fn invulneravel(&self) -> bool {
        match self.estado {
            // apanhando também conta: dois inimigos juntos não podem prender o jogador numa sequência sem saída
            Estado::Caido { .. } | Estado::Apanha { .. } => true,
            Estado::Esquiva { t, rola, .. } => t < if rola { ROLA.1 } else { DESVIA.1 },
            _ => false,
        }
    }
    pub fn gesto(&mut self, qual: Gesto) {
        self.estado = Estado::Gesto { qual, t: 0.0 };
        self.fila = None;
        self.fez = None;
    }
    /// Pede uma ação para assim que der.
    pub fn pede(&mut self, p: Pedido) {
        self.fila = Some((p, if matches!(p, Pedido::Habilidade(_)) { 1.2 } else { VALE }));
    }
    pub fn cortando(&self) -> bool {
        self.corta.is_some()
    }
    /// Um golpe chegou nele. Quem decide o que acontece é o que ele está fazendo agora.
    pub fn recebe(&mut self, vida: &mut Vida, a: &Ataque) -> Recebeu {
        let aj = self.ajuste;
        let dano = a.dano * aj.recebe;
        if self.invulneravel() {
            if matches!(self.estado, Estado::Esquiva { t, .. } if t < TRIZ * aj.triz) {
                self.quase = Some((a.de, a.forte));
                return Recebeu::Triz;
            }
            return Recebeu::Escapou;
        }
        if let Estado::Defende { t } = self.estado {
            match defende(t, self.frente, a.dir, aj.aparo) {
                Defesa::Apara => {
                    self.impeto.ganha(0.30);
                    self.resposta = RESPOSTA;
                    return Recebeu::Aparou;
                }
                Defesa::Segura => {
                    vida.tira(dano * aj.defesa * if a.forte { 0.5 } else { 0.25 }, Causa::Golpe);
                    self.vel = a.dir * if a.forte { 6.0 } else { 3.0 };
                    return Recebeu::Segurou;
                }
                Defesa::Falha => {}
            }
        }
        if matches!(self.estado, Estado::Golpe { .. }) && self.firme && !a.forte {
            vida.tira(dano * 0.6, Causa::Golpe);
            return Recebeu::Aguentou;
        }
        vida.tira(dano, Causa::Golpe);
        self.vel = a.dir * if a.forte { 5.0 } else { 3.5 };
        self.estado = Estado::Apanha { t: 0.0 };
        self.fila = None;
        self.prox = 0;
        self.bebendo = false;
        Recebeu::Machucou
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, nasce).add_systems(Update, (age, corta, anima).chain().in_set(Fase::Agir).in_set(AcaoHeroi));
}

pub const ESCALA: f32 = 1.12;
/// Meio do corpo e raio, para as regras de matéria.
const PRESENCA: Presenca = Presenca { raio: 0.35, meio: 0.9, no_chao: true };

fn nasce(mut cmd: Commands, mapa: Res<Mapa>, regras: Res<Regras>, j: Res<crate::jornada::Jornada>) {
    cmd.spawn((
        (Heroi::novo(), crate::ser::Veste(j.pessoa)),
        Corpo { arquivo: "heroi.glb", escala: ESCALA },
        Transform::from_translation(mapa.entrada),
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

/// O que ele enxerga na hora de escolher um golpe.
struct Volta<'a> {
    armas: &'a Armas,
    /// para onde ele anda (zero = parado): é para onde a esquiva vai
    anda: Vec3,
    /// para onde vai o golpe: a mira, se houver uma; senão, para onde ele anda
    quer: Vec3,
    /// a última direção que ele apontou
    olha: Vec3,
    /// (quem, distância até ele, raio dele)
    alvos: Vec<(Entity, Vec3, f32)>,
    travado: Option<usize>,
    /// quanto a arma alcança a mais
    longe: f32,
}

impl Volta<'_> {
    fn procura(&self, alcance: f32) -> Option<usize> {
        let pos: Vec<Vec3> = self.alvos.iter().map(|a| a.1).collect();
        mira(self.quer, self.olha, self.travado, &pos, alcance)
    }
    fn alvo(&self, e: Option<Entity>) -> Option<Vec3> {
        self.alvos.iter().find(|a| Some(a.0) == e).map(|a| a.1)
    }
}

impl Heroi {
    /// Faz o que está na fila. Devolve se começou alguma coisa.
    fn atende(&mut self, v: &Volta) -> bool {
        let Some((p, _)) = self.fila.take() else { return false };
        let arma = self.arma as u8;
        let q = match p {
            Pedido::Esquiva => return self.comeca_esquiva(v),
            // acabou de aparar com uma arma que responde: é agora
            Pedido::Golpe if self.resposta > 0.0 && v.armas.armas[self.arma].jeito == Jeito::Resposta => {
                self.resposta = 0.0;
                Qual { arma, de: De::Resposta, n: 0 }
            }
            // com a guarda erguida, o golpe é um chute: abre espaço
            Pedido::Golpe if matches!(self.estado, Estado::Defende { .. }) => Qual { arma, de: De::Chute, n: 0 },
            Pedido::Golpe => Qual { arma, de: De::Combo, n: if self.folga > 0.0 { self.prox } else { 0 } },
            Pedido::Pesado => Qual { arma, de: De::Pesado, n: 0 },
            Pedido::Habilidade(h) => {
                if !self.impeto.gasta(v.armas.habilidades[h as usize].custo) {
                    return false;
                }
                Qual { arma, de: De::Habilidade(h), n: 0 }
            }
        };
        self.comeca_golpe(q, v);
        true
    }
    fn comeca_golpe(&mut self, q: Qual, v: &Volta) {
        let g = v.armas.golpe(q);
        // assistência: escolhe em quem bater, vira para ele e completa um pouco do caminho
        let alvo = v.procura(g.alcance * v.longe + g.avanco + 1.6);
        self.mira = alvo.map(|i| v.alvos[i].0);
        self.anda = passada(g.avanco, alvo.map(|i| v.alvos[i].1.length() - v.alvos[i].2 - if q.de == De::Chute { 0.60 } else { v.armas.armas[self.arma].fica }));
        if let Some(d) = alvo.map(|i| v.alvos[i].1).or(v.quer.try_normalize()) {
            self.frente = vira(self.frente, d.normalize_or(self.frente), 0.7);
        }
        self.acertou.clear();
        self.firme = g.firme;
        (self.prox, self.folga) = if q.de == De::Combo { ((q.n + 1) % v.armas.armas[self.arma].combo.len() as u8, 99.0) } else { (0, 0.0) };
        self.bebendo = matches!(q.de, De::Habilidade(h) if v.armas.habilidades[h as usize].efeito != Efeito::Nada);
        self.estado = Estado::Golpe { q, t: 0.0 };
    }
    fn comeca_esquiva(&mut self, v: &Volta) -> bool {
        let alvo = v.travado.map(|i| v.alvos[i].1.normalize_or(self.frente));
        let (dir, rola) = match (v.anda.try_normalize(), alvo) {
            // com a mira travada, ele sai de lado sem tirar os olhos do inimigo
            (Some(d), Some(a)) if d.dot(a) < 0.5 => {
                self.frente = a;
                (d, false)
            }
            (Some(d), _) => (d, true),
            // sem direção no meio da luta: um passo para trás
            (None, _) if self.em_luta => (-self.frente, false),
            _ => (self.frente, true),
        };
        if rola {
            self.frente = dir;
        }
        self.dobrou = false;
        self.quase = None;
        self.bebendo = false;
        // esquivar no meio da sequência não a perde
        self.folga = if self.prox > 0 { ROLA.0 + FOLGA } else { 0.0 };
        self.estado = Estado::Esquiva { t: 0.0, dir, rola };
        true
    }
    fn livre(&mut self) {
        self.estado = Estado::Livre;
        self.bebendo = false;
        self.folga = self.folga.min(FOLGA);
    }
}

#[allow(clippy::too_many_arguments)]
fn age(
    comando: Res<Comando>,
    tempo: Res<Time>,
    regras: Res<Regras>,
    armas: Res<Armas>,
    ganhos: Res<Ganhos>,
    build: Res<Build>,
    mut chao: ResMut<Chao>,
    fisica: MoveAndSlide,
    mut ritmo: ResMut<Ritmo>,
    mut dobras: MessageWriter<Dobra>,
    mut fato: MessageWriter<crate::fatos::Fato>,
    cam: Single<&CameraJogo>,
    q: Single<(&mut Heroi, &mut Transform, &mut Andador, &mut Vida, &mut Materia, &Vivo), Without<Inimigo>>,
    inimigos: Query<(Entity, &Transform, &Inimigo)>,
    j: Res<crate::jornada::Jornada>,
) {
    let (mut h, mut t, mut anda, mut vida, mut corpo, vivo) = q.into_inner();
    let h = &mut *h;
    let dt = tempo.delta_secs();
    let Efeitos { embriaguez, .. } = vivo.efeitos(&regras);
    // quem está bêbado sente menos
    let modo = armas.modo();
    h.ajuste = Ajuste { aparo: modo.janela * ganhos.de(G::Aparo) * armas.armas[h.arma].aparo, triz: modo.janela * ganhos.de(G::Triz), recebe: j.fundo() * modo.recebe * ganhos.de(G::Recebe) * (1.0 - 0.25 * embriaguez.min(1.0)), defesa: ganhos.de(G::Defesa) };
    let cheia = VIDA * ganhos.de(G::Vida);
    if (vida.cheia - cheia).abs() > 0.01 {
        vida.atual *= cheia / vida.cheia;
        vida.cheia = cheia;
    }
    if !vida.viva() && !matches!(h.estado, Estado::Caido { .. }) {
        h.estado = Estado::Caido { t: 0.0 };
        h.fila = None;
        h.bebendo = false;
        h.impeto = Impeto::default();
    }
    // bêbado não anda reto: a direção que ele toma balança em volta da que o jogador pediu
    let s = tempo.elapsed_secs();
    let tonto = Quat::from_rotation_y(((s * 1.7).sin() + (s * 2.9 + 1.0).sin() * 0.6) * 0.42 * embriaguez.min(1.8));
    let quer = tonto * Vec3::new(comando.mover.x, 0.0, -comando.mover.y);
    let alvos: Vec<(Entity, Vec3, f32)> = inimigos.iter().filter(|(_, _, i)| i.alvo()).map(|(e, x, i)| (e, (x.translation - t.translation).with_y(0.0), i.raio)).filter(|a| a.1.length() < 16.0).collect();
    h.em_luta = inimigos.iter().any(|(_, x, i)| i.cacando() && x.translation.distance(t.translation) < 9.0);
    let volta = Volta { armas: &armas, anda: quer, quer: if cam.aponta { tonto * cam.olha() } else { quer }, olha: cam.olha(), travado: cam.alvo.and_then(|e| alvos.iter().position(|a| a.0 == e)), alvos, longe: ganhos.de(G::Alcance) };
    h.quer = quer;

    // o último botão apertado vale por um instante: apertar um pouco cedo não pode ser punido
    if comando.esquiva {
        h.pede(Pedido::Esquiva);
    } else if comando.pesado {
        h.pede(Pedido::Pesado);
    } else if comando.golpe {
        h.pede(Pedido::Golpe);
    } else if let Some(f) = &mut h.fila {
        f.1 -= dt;
        if f.1 <= 0.0 {
            h.fila = None;
        }
    }
    h.folga -= dt;
    h.resposta -= dt;
    h.baixou += dt;
    h.corta = None;
    let leve = ganhos.de(G::Passo);
    let (esquiva, antes) = (matches!(h.fila, Some((Pedido::Esquiva, _))), h.estado);
    // baixa a guarda e ergue de novo sem parar? defende, mas não apara
    let guarda = |h: &mut Heroi| h.estado = Estado::Defende { t: if h.baixou < RESPIRO { 9.0 } else { 0.0 } };
    let troca = |h: &mut Heroi| {
        if comando.troca && build.armas.len() > 1 {
            let i = build.armas.iter().position(|a| *a == h.arma).unwrap_or(0);
            h.arma = build.armas[(i + 1) % build.armas.len()];
            (h.prox, h.folga) = (0, 0.0);
        }
    };
    match h.estado {
        Estado::Livre => {
            troca(h);
            // mira travada e sem correr: anda de lado, de frente para ele
            let rodeia = volta.travado.map(|i| volta.alvos[i].1).filter(|d| d.length() < 6.0 && !comando.correr);
            let teto = if comando.correr { CORRIDA } else if comando.mover.length() < 0.55 { PASSO } else if rodeia.is_some() { RODEIO } else { TROTE };
            let alvo = quer.normalize_or_zero() * teto * leve * (comando.mover.length() > 0.05) as i32 as f32;
            // arranca rápido e freia mais rápido ainda: resposta imediata sem parecer patins
            let k = if alvo == Vec3::ZERO { 14.0 } else { 9.0 };
            h.vel = h.vel.lerp(alvo, suave(k, dt));
            if let Some(d) = rodeia.or((quer != Vec3::ZERO).then_some(quer)) {
                h.frente = vira(h.frente, d, suave(12.0, dt));
            }
            if !h.atende(&volta) && comando.defesa {
                guarda(h);
            }
        }
        Estado::Defende { t: td } => {
            h.vel *= 1.0 - suave(9.0, dt);
            // a guarda acompanha quem está mais perto na direção pedida
            if let Some(d) = volta.procura(5.0).map(|i| volta.alvos[i].1).or((quer != Vec3::ZERO).then_some(quer)) {
                h.frente = vira(h.frente, d, suave(12.0, dt));
            }
            h.estado = Estado::Defende { t: td + dt };
            if h.atende(&volta) {
                h.baixou = 0.0;
            } else if !comando.defesa {
                h.baixou = 0.0;
                h.livre();
            } else {
                troca(h);
            }
        }
        Estado::Golpe { q, t: tg } => {
            let g = armas.golpe(q);
            // arma mais leve de mão: o tempo do golpe inteiro anda mais depressa
            let vivaz = ganhos.de(G::Rapido);
            let dt = dt * vivaz;
            let tg = tg + dt;
            let abre = g.bate.first().map_or(g.solta, |b| b.0);
            let fecha = g.bate.last().map_or(g.solta, |b| b.1);
            // o avanço cresce e some junto com o golpe
            let k = (tg / fecha).clamp(0.0, 1.0);
            h.vel = if tg < fecha { h.frente * h.anda / fecha * (k * std::f32::consts::PI).sin() * 1.57 * vivaz } else { Vec3::ZERO };
            if let Some(d) = volta.alvo(h.mira) {
                if tg < abre {
                    h.frente = vira(h.frente, d, suave(14.0, dt));
                }
            }
            h.corta = g.bate.iter().find(|b| b.2 != 9 && tg > b.0 - 0.05 && tg < b.1 + 0.03).map(|b| b.2);
            if let De::Habilidade(i) = q.de {
                let e = armas.habilidades[i as usize].efeito;
                if e != Efeito::Nada && tg >= g.solta * 0.75 && tg - dt < g.solta * 0.75 {
                    h.fez_efeito = Some(e);
                }
            }
            h.estado = Estado::Golpe { q, t: tg };
            if tg >= g.solta {
                if let Some(x) = armas.seguinte(q).filter(|_| !esquiva) {
                    h.comeca_golpe(x, &volta);
                } else {
                    troca(h);
                    if !h.atende(&volta) {
                        if comando.defesa {
                            guarda(h);
                            h.folga = FOLGA;
                        } else if tg >= g.fim || quer != Vec3::ZERO && tg > g.solta + 0.06 {
                            h.livre();
                        }
                    }
                }
            } else if tg < abre * 0.85 && !g.firme {
                // ainda armando: dá para desistir
                if esquiva {
                    h.atende(&volta);
                } else if comando.defesa {
                    guarda(h);
                }
            }
        }
        Estado::Esquiva { t: te, dir, rola } => {
            let te = te + dt;
            let dura = if rola { ROLA.0 } else { DESVIA.0 };
            let k = (te / dura).clamp(0.0, 1.0);
            h.vel = dir * leve * if rola { 8.2 } else { 7.0 } * (1.0 - k).powf(0.8);
            h.estado = Estado::Esquiva { t: te, dir, rola };
            if te >= dura {
                h.livre();
            }
            if te >= dura * 0.78 {
                h.atende(&volta);
            }
            let quase = h.quase.take();
            // mordida e golpe leve só dão um respiro. O Caminho se dobra quando o golpe era de derrubar: ele cobra uma lembrança,
            // e uma matilha inteira não pode levar todas numa briga só
            if let Some((_, false)) = quase {
                h.impeto.ganha(0.20);
                ritmo.lento = ritmo.lento.max(0.30);
            }
            if let (Some((ini, true)), false) = (quase, h.dobrou) {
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
                h.impeto.ganha(0.35);
                h.livre();
                ritmo.lento = 0.55;
                dobras.write(Dobra { de, para });
                let volta = Volta { anda: Vec3::ZERO, quer: Vec3::ZERO, olha: h.frente, travado: None, alvos: volta.alvos.iter().map(|a| (a.0, a.1 + de - para, a.2)).collect(), armas: &armas, longe: 1.0 };
                h.atende(&volta);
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
                let mira = volta.procura(9.0).map_or(volta.olha, |i| volta.alvos[i].1);
                h.frente = vira(h.frente, mira, suave(14.0, dt));
            }
            h.estado = if tg + dt > fim { Estado::Livre } else { Estado::Gesto { qual, t: tg + dt } };
            if esquiva {
                h.atende(&volta);
            }
        }
        Estado::Apanha { t: ta } => {
            h.vel *= 1.0 - suave(8.0, dt);
            h.estado = Estado::Apanha { t: ta + dt };
            // sair rolando do tropeço é sempre possível; bater, só depois de se recompor
            if ta + dt > 0.42 {
                h.livre();
            } else if ta > 0.26 && esquiva {
                h.atende(&volta);
            }
        }
        Estado::Caido { t: tc } => {
            h.vel *= 1.0 - suave(6.0, dt);
            // cai atravessado na tela: de comprido, visto de cima, um corpo deitado parece alguém em pé
            let lado = Vec3::X * if h.frente.x < 0.0 { -1.0 } else { 1.0 };
            h.frente = vira(h.frente, lado, suave(7.0, dt));
            // quem cai não levanta: `jornada.rs` traz outra pessoa
            h.estado = Estado::Caido { t: tc + dt };
        }
    }
    if let (Estado::Esquiva { rola, t: te, .. }, true) = (h.estado, std::mem::discriminant(&antes) != std::mem::discriminant(&h.estado)) {
        if te == 0.0 {
            fato.write(crate::fatos::Fato("esquivou".into()));
            if rola {
                rola_no_chao(&mut corpo, &mut chao, t.translation);
            }
        }
    }
    if matches!((antes, h.estado), (a, Estado::Golpe { q: Qual { de: De::Resposta, .. }, t }) if t == 0.0 && a != h.estado) {
        fato.write(crate::fatos::Fato("respondeu".into()));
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

/// Quem está ao alcance deste golpe?
fn alcanca(g: &Golpe, longe: f32, frente: Vec3, d: Vec3, raio: f32) -> bool {
    d.length() < g.alcance * longe + raio && d.normalize_or(frente).dot(frente) > g.cone
}

/// A lâmina encosta em alguém?
#[allow(clippy::too_many_arguments)]
fn corta(
    tempo: Res<Time>,
    armas: Res<Armas>,
    regras: Res<Regras>,
    ganhos: Res<Ganhos>,
    mut chao: ResMut<Chao>,
    mut faiscas: MessageWriter<Faiscas>,
    mut pancadas: MessageWriter<Pancada>,
    mut impactos: MessageWriter<Impacto>,
    mut espirros: MessageWriter<Espirro>,
    (mut treino, mut talhos): (MessageWriter<Treino>, MessageWriter<Talho>),
    q: Single<(Entity, &mut Heroi, &Transform)>,
    mut fios: Query<(&Fio, &mut Materia), Without<Inimigo>>,
    mut inimigos: Query<(Entity, &Transform, &mut Inimigo, &mut Vida, &mut Materia), Without<Fio>>,
) {
    let (eu, mut h, t) = q.into_inner();
    let Estado::Golpe { q, t: tg } = h.estado else { return };
    let g = armas.golpe(q);
    let (frente, dt) = (h.frente, tempo.delta_secs() * ganhos.de(G::Rapido));
    let (longe, empurra) = (ganhos.de(G::Alcance), ganhos.de(G::Empurra));
    let jeito = armas.armas[h.arma].jeito;
    let joga = h.quer.try_normalize().unwrap_or(frente);
    let passou = |x: f32| tg >= x && tg - dt < x;
    let forca = Forca { dano: ganhos.de(G::Dano), postura: ganhos.de(G::Postura), contra: ganhos.de(G::Contra), aberto: ganhos.de(G::Aberto) };
    let lado = frente.cross(Vec3::Y);
    let puxa = (frente * 0.6 + lado * g.lado.0 + Vec3::Y * g.lado.1).normalize_or(frente);
    let Some(primeira) = g.bate.first() else { return };
    if passou(primeira.0) {
        // a lâmina também leva o que estiver solto pela frente
        pancadas.write(Pancada { onde: t.translation + frente * 1.1 + Vec3::Y * 0.5, raio: 1.25, impulso: (frente + Vec3::Y * 0.25) * (g.dano * 0.36).min(11.0), de: eu });
    }
    let acerta = |g: &Golpe, parte: f32, e: Entity, x: &Transform, i: &mut Inimigo, v: &mut Vida, impactos: &mut MessageWriter<Impacto>| {
        let dir = (x.translation - t.translation).with_y(0.0).normalize_or(frente);
        let mut c = conta(g, &forca, &i.postura, i.vai_bater(0.6));
        // na resposta a hora certa já passou: ele a aproveitou aparando
        if q.de == De::Resposta && !c.contra {
            c.contra = true;
            c.dano *= forca.contra;
        }
        let parte = parte * jeito.vale((x.translation - t.translation).with_y(0.0).length() - i.raio, g.alcance);
        c.dano *= parte;
        c.postura *= parte;
        // escudo: o golpe leve quase não entra, e o pesado entra pelo braço
        let travou = i.trava(dir);
        if travou {
            c.dano *= if g.forte { 0.35 } else { 0.10 };
            c.postura *= if g.forte { 1.0 } else { 0.25 };
        }
        let aberto = i.aberto();
        let quebrou = i.apanha(v, &c, g, dir);
        i.empurra *= empurra;
        if g.empurra < 0.0 && !travou {
            // fisgado: vem até ficar ao alcance da mão, e nem um palmo a mais
            let falta = (x.translation - t.translation).with_y(0.0).length() - i.raio - 0.9;
            i.empurra = -dir * falta.max(0.0) * 7.0;
        }
        if g.joga > 0.0 && v.viva() && crate::arremesso::agarra(i) {
            i.voa = Some(crate::arremesso::Voa::nova(joga * g.joga * empurra.sqrt()));
        }
        let onde = x.translation - dir * i.raio * 0.8 + Vec3::Y * i.alto * 0.6;
        let arma = matches!(q.de, De::Combo | De::Pesado | De::Resposta | De::Habilidade(_)).then_some(q.arma);
        let tipo = if travou { Tipo::Trava } else if c.contra { Tipo::Contra } else if aberto { Tipo::Aberto } else { Tipo::Acerta };
        let i = Impacto { tipo, onde, dir: (dir + puxa).normalize_or(dir), forca: g.tremor * parte, dano: c.dano, quem: Some(e), id: i.id, arma };
        impactos.write(i);
        if !v.viva() {
            impactos.write(Impacto { tipo: Tipo::Mata, ..i });
        } else if quebrou {
            impactos.write(Impacto { tipo: Tipo::Quebra, ..i });
        }
        c.dano
    };
    let mut ganho = 0.0;
    for (j, &(a, b, mao)) in g.bate.iter().enumerate() {
        // chute não corta
        if mao < 9 && armas.armas[h.arma].fio && passou(a) {
            // duas lâminas juntas cruzam
            let rumos = if mao == 2 { vec![Vec2::new(0.8, -0.6), Vec2::new(-0.8, -0.6)] } else { vec![Vec2::new(g.lado.0, g.lado.1)] };
            talhos.write_batch(rumos.into_iter().map(|rumo| Talho { de: t.translation, frente, alcance: g.alcance * longe * 0.75, cone: g.cone, rumo }));
        }
        // a janela conta mesmo que caia inteira entre dois quadros
        if tg < a || tg - dt > b {
            continue;
        }
        for (e, x, mut i, mut v, mut m) in &mut inimigos {
            let d = (x.translation - t.translation).with_y(0.0);
            if !i.vivo() || i.fundo || !v.viva() || h.acertou.contains(&(e, j)) || !alcanca(g, longe, frente, d, i.raio) {
                continue;
            }
            h.acertou.push((e, j));
            acerta(g, 1.0, e, x, &mut i, &mut v, &mut impactos);
            ganho += g.dano;
            let dir = d.normalize_or(frente);
            let onde = x.translation - dir * i.raio * 0.8 + Vec3::Y * i.alto * 0.6;
            faiscas.write(Faiscas { onde, dir: Vec3::Y * 0.3 - frente * 0.4, quantas: 6 + (24.0 * g.tremor) as u32, forca: 5.0, brasa: 0.0 });
            // o que está na lâmina fica no inimigo, e o que está no inimigo suja a lâmina
            for (f, mut fio) in &mut fios {
                if f.arma == h.arma && (mao == 2 || f.mao == mao) {
                    if fio.temp > QUENTE || fio.arde {
                        treino.write(Treino { que: "fogo".into(), quanto: 2.5 });
                    }
                    let sobra = encosta(&regras, &mut fio, &mut m, g.passa * ganhos.de(G::Passa));
                    chao.derrama(x.translation, 0.3, &sobra);
                }
            }
            if g.espirra {
                let sai = m.cobre.map(|q| q * 0.7);
                m.cobre.iter_mut().zip(&sai).for_each(|(a, b)| *a -= b);
                espirros.write(Espirro { onde: x.translation + dir * 0.7, raio: 1.9, mistura: sai, de: Some(e) });
            }
        }
    }
    // o golpe chega no chão perto do fim da janela
    if let Some(n) = g.chao.filter(|_| passou(primeira.0 + (primeira.1 - primeira.0) * 0.55)) {
        let onde = t.translation + frente * 1.5;
        faiscas.write(Faiscas { onde: onde + Vec3::Y * 0.05, dir: Vec3::Y * 0.7, quantas: n.faiscas, forca: 4.0 + n.raio, brasa: n.brasa });
        if n.raio > 0.0 {
            pancadas.write(Pancada { onde, raio: n.raio + 0.3, impulso: Vec3::Y * 4.0, de: eu });
            for (e, x, mut i, mut v, _) in &mut inimigos {
                let longe = x.translation.distance(onde) > n.raio + i.raio;
                if !longe && i.vivo() && v.viva() && !h.acertou.iter().any(|a| a.0 == e) {
                    h.acertou.push((e, 0));
                    acerta(g, 0.6, e, x, &mut i, &mut v, &mut impactos);
                    ganho += g.dano * 0.6;
                }
            }
        }
    }
    // habilidade já gastou a barra: ela não se paga sozinha
    if !matches!(q.de, De::Habilidade(_)) {
        let arma = &armas.armas[h.arma];
        h.impeto.ganha(ganho * 0.01 * arma.impeto * ganhos.de(G::Impeto));
    }
}

fn anima(tempo: Res<Time>, armas: Res<Armas>, q: Single<(&Heroi, &mut Animador, &Andador)>, mut antes: Local<Option<Estado>>) {
    let (h, mut a, anda) = q.into_inner();
    // cada golpe ou esquiva novo reinicia o movimento, mesmo que seja o mesmo de antes
    let novo = match (*antes, h.estado) {
        (Some(Estado::Golpe { q: x, t: ta }), Estado::Golpe { q: y, t: tb }) => x != y || tb < ta,
        (Some(Estado::Esquiva { t: ta, .. }), Estado::Esquiva { t: tb, .. }) => tb < ta,
        (Some(Estado::Apanha { t: ta }), Estado::Apanha { t: tb }) => tb < ta,
        (Some(x), y) => std::mem::discriminant(&x) != std::mem::discriminant(&y),
        (None, _) => true,
    };
    // sair de um golpe para a corrida pede mais tempo do que trocar de passo
    let volta = if matches!(*antes, Some(Estado::Golpe { .. } | Estado::Gesto { .. })) { 0.26 } else { 0.18 };
    *antes = Some(h.estado);
    match h.estado {
        Estado::Livre => {
            // a parede segurou? então ele não está correndo de verdade, e a animação precisa saber disso
            let v = h.vel.length().min(anda.real.length() + 0.1);
            if v < 0.35 {
                a.toca(if h.em_luta { "guarda" } else { "parado" }, volta, 1.0, true);
                return;
            }
            let rumo = Quat::from_rotation_y(h.frente.x.atan2(h.frente.z)).inverse() * h.vel;
            a.anda(v, rumo.x.atan2(rumo.z), 1.0, volta, tempo.delta_secs());
        }
        Estado::Defende { .. } if novo => a.toca(&armas.armas[h.arma].guarda, 0.06, 1.3, false),
        Estado::Golpe { q, t } => {
            let g = armas.golpe(q);
            if novo {
                a.toca(&g.anim, 0.07, g.vel, false);
            }
            a.ponto(g.quadro(t));
        }
        Estado::Esquiva { dir, rola, .. } if novo => {
            let lado = dir.dot(h.frente.cross(Vec3::Y));
            let (nome, dura) = match () {
                _ if rola => ("rolar", ROLA.0),
                _ if lado.abs() < 0.6 => ("recua", DESVIA.0),
                _ => (if lado > 0.0 { "desvia_d" } else { "desvia_e" }, DESVIA.0),
            };
            let v = a.duracao(nome) / (dura + 0.12);
            a.toca(nome, 0.06, v, false);
        }
        Estado::Gesto { qual, .. } if novo => a.toca(qual.dados().0, 0.12, qual.dados().1, false),
        Estado::Apanha { .. } if novo => a.toca("apanha", 0.04, 1.0, false),
        Estado::Caido { .. } if novo => a.toca("morre", 0.10, 1.4, false),
        _ => {}
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn vem(dano: f32, forte: bool) -> Ataque {
        Ataque { dano, dir: Vec3::Z, de: Vec3::NEG_Z * 2.0, forte }
    }
    fn com(estado: Estado) -> (Heroi, Vida) {
        (Heroi { estado, ..Heroi::novo() }, Vida::nova(100.0))
    }

    #[test]
    fn o_que_ele_faz_decide_o_que_o_golpe_faz() {
        let casos = [
            (Estado::Livre, Recebeu::Machucou, 80.0),
            (Estado::Defende { t: 0.1 }, Recebeu::Aparou, 100.0),
            (Estado::Defende { t: 1.0 }, Recebeu::Segurou, 95.0),
            (Estado::Esquiva { t: 0.1, dir: Vec3::X, rola: true }, Recebeu::Triz, 100.0),
            (Estado::Esquiva { t: 0.4, dir: Vec3::X, rola: true }, Recebeu::Escapou, 100.0),
            (Estado::Esquiva { t: 0.4, dir: Vec3::X, rola: false }, Recebeu::Machucou, 80.0),
            (Estado::Apanha { t: 0.1 }, Recebeu::Escapou, 100.0),
        ];
        for (estado, quer, sobra) in casos {
            let (mut h, mut v) = com(estado);
            assert_eq!(h.recebe(&mut v, &vem(20.0, false)), quer, "{estado:?}");
            assert_eq!(v.atual, sobra, "{estado:?}");
        }
    }

    #[test]
    fn guarda_nao_cobre_as_costas() {
        let (mut h, mut v) = com(Estado::Defende { t: 0.05 });
        h.frente = Vec3::Z;
        assert_eq!(h.recebe(&mut v, &vem(20.0, false)), Recebeu::Machucou);
    }

    #[test]
    fn golpe_firme_so_para_com_pancada_forte() {
        let estado = Estado::Golpe { q: Qual { arma: 0, de: De::Pesado, n: 0 }, t: 0.3 };
        for (forte, quer) in [(false, Recebeu::Aguentou), (true, Recebeu::Machucou)] {
            let (mut h, mut v) = com(estado);
            h.firme = true;
            assert_eq!(h.recebe(&mut v, &vem(20.0, forte)), quer);
            assert_eq!(h.estado == estado, !forte);
        }
    }
}
