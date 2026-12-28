//! Brasenhos: caçam em matilha, com a crina em brasa. Cercam, revezam o bote e acendem o que estiver derramado onde pousam.
//!
//! A brasa é matéria como outra qualquer. Água apaga, e brasenho apagado morde fraco, larga a caça e procura um fogareiro para
//! se acender de novo. Nada disso é exceção escrita aqui: a temperatura vem de `materia.rs`, este arquivo só reage a ela.
use std::f32::consts::{PI, TAU};

use bevy::prelude::*;

use crate::andar::{Povo, Toca};
use crate::aprende::{taxa_da_dor, Licoes, BOTE};
use crate::camera::suave;
use crate::cena::acaso;
use crate::coisa::{Catalogo, Poe, Quebrou};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{encosta, sacode, Chao, Materia, Regras};
use crate::mundo::{Fornos, Presenca};
use crate::natureza::{Jeito, Naturezas};
use crate::particulas::Respinga;
use crate::partida::{self, curto, v3, Corpo};
use crate::raca::Racas;
use crate::rastro::Faiscas;
use crate::som::Voz;
use crate::vida::Vida;

const VIDA: f32 = 74.0;
/// temperatura da crina de um brasenho inteiro
pub const BRASA: f32 = 520.0;
/// abaixo disso a crina é carvão
const APAGA: f32 = 160.0;
/// segundos agachado antes do bote: é o que dá para ver e responder
const ARMA: f32 = 0.45;
/// quanto dura a sacudida de quem está molhado
pub const SACODE: f32 = 0.85;
const VOO: f32 = 0.42;
/// por mais perto que ele salte, a mordida não fecha antes disso
const MINIMO: f32 = 0.14;
/// distância em que a matilha roda em volta dele
const RODA: f32 = 3.3;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Acao {
    Ronda { para: Vec3, espera: f32 },
    Cerca,
    /// `finta`: agacha igual, mas não vai pular
    Arma { t: f32, finta: bool },
    Bote { t: f32, dir: Vec3, passo: f32, valeu: bool },
    /// viu a lâmina vindo e pulou para trás
    Recua { t: f32 },
    /// acabou de morder: sai de perto
    Volta { t: f32 },
    Treme { t: f32, dura: f32 },
    /// tomou uma pancada forte e saiu do chão
    Voa { t: f32 },
    /// postura quebrada: de lado no chão
    Aberto,
    /// apagado, atrás de fogo
    Foge,
    /// joga a água longe, como cachorro: reacender molhado é têmpera, e a crina trinca
    Sacode { t: f32 },
    Acende { t: f32 },
    Cai { t: f32 },
}

#[derive(Component)]
pub struct Brasenho {
    pub acao: Acao,
    pub frente: Vec3,
    pub semente: f32,
    /// fenótipo, em `raca.rs`
    pub raca: usize,
    natureza: usize,
    pub jeito: Jeito,
    /// ferido e sem coragem: fica longe, e só morde encurralado
    pub acuado: bool,
    licoes: Licoes,
    vida_antes: f32,
    /// a última investida foi de mentira
    fingiu: bool,
    /// a crina ainda está acesa?
    pub aceso: bool,
    /// de qual matilha do andar ele é, e o lugar dele na roda
    grupo: usize,
    vaga: usize,
    /// segundos até querer morder de novo
    fome: f32,
    /// já decidiu o que fazer sobre este golpe do herói?
    notou: bool,
}

/// A natureza virada em caçada. Tudo que é 0,5 dá o brasenho comum.
#[derive(Clone, Copy, PartialEq, Debug)]
struct Modo {
    /// a que distância ele roda
    raio: f32,
    /// chance de pular para trás quando vê a lâmina vindo
    assusta: f32,
    /// quanto espera entre uma mordida e outra, e que chance tem de a próxima ser fingida
    intervalo: f32,
    finta: f32,
    corre: f32,
    /// quanto quer os outros longe dele
    espaco: f32,
}

impl Modo {
    fn de(j: &Jeito) -> Self {
        let d = |x: f32| x - 0.5;
        Self {
            raio: RODA - 1.5 * d(j.coragem),
            assusta: (0.45 - 0.85 * d(j.coragem)).clamp(0.05, 0.85),
            intervalo: (1.0 - 0.85 * d(j.gula)) * (1.0 + 0.25 * d(j.preguica)),
            finta: ((j.arte - 0.6) * 1.7).max(0.0),
            corre: 1.0 - 0.35 * d(j.preguica),
            espaco: 1.1 - 0.9 * d(j.grude),
        }
    }
    /// Quem teve o bote aparado desconfia: demora mais e finge mais. Quem acertou toma gosto.
    fn aprendido(mut self, l: &Licoes) -> Self {
        let (medo, gosto) = (l.medo(BOTE), l.valor(BOTE).max(0.0));
        self.finta = (self.finta + 0.45 * medo).min(0.75);
        self.intervalo *= 1.0 + 0.5 * medo - 0.2 * gosto;
        self
    }
}

/// O que uma matilha sabe junto.
#[derive(Default, Clone)]
struct Matilha {
    toca: Vec3,
    quantos: usize,
    caidos: usize,
    caca: bool,
    /// a roda gira devagar, e às vezes troca de lado
    giro: f32,
    lado: f32,
    /// segundos desde que o último caiu
    vazia: f32,
    deu_dente: bool,
}

/// As matilhas do andar. Uma não sabe da outra.
#[derive(Resource, Default)]
pub struct Matilhas(Vec<Matilha>);

pub fn plugin(app: &mut App) {
    app.init_resource::<Matilhas>().add_systems(Startup, nasce).add_systems(Update, (junta, pensa).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento));
}

impl Matilha {
    fn nova(t: &Toca) -> Self {
        Self { toca: t.onde, quantos: t.quantos.max(1), lado: 1.0, ..default() }
    }
    /// Onde dorme o da vaga tal.
    fn cama(&self, mapa: &Mapa, vaga: usize) -> Vec3 {
        let g = vaga as f32 / self.quantos as f32 * TAU;
        mapa.resolve(self.toca + Vec3::new(g.cos(), 0.0, g.sin()) * 1.1, 0.4)
    }
}

impl Matilhas {
    pub fn guarda<'a>(&self, (r, racas, naturezas, mapa): (&Regras, &Racas, &Naturezas, &Mapa), q: impl Iterator<Item = (&'a Brasenho, &'a Inimigo, &'a Transform, &'a Vida, &'a Materia)>) -> Vec<partida::Matilha> {
        let mut todas: Vec<_> = self.0.iter().map(|m| partida::Matilha { lobos: vec![], deu_dente: m.deu_dente }).collect();
        let mut v: Vec<_> = q.collect();
        v.sort_by_key(|x| (x.0.grupo, x.0.vaga));
        for (b, i, t, v, m) in v {
            todas[b.grupo].lobos.push(partida::Lobo {
                raca: racas.brasenho[b.raca].id.clone(),
                natureza: naturezas.todas[b.natureza].nome.clone(),
                jeito: b.jeito,
                // no meio da caçada eles voltam para a toca: ninguém abre a partida cercado
                onde: v3(if i.cacando() { self.0[b.grupo].cama(mapa, b.vaga) } else { t.translation }),
                frente: v3(b.frente),
                vida: curto(v.fracao()),
                aceso: b.aceso,
                licoes: b.licoes.guarda(r),
                corpo: Corpo::de(r, m),
            });
        }
        todas
    }

    pub fn refaz(&mut self, cmd: &mut Commands, (r, racas, naturezas): (&Regras, &Racas, &Naturezas), povo: &Povo, s: &[partida::Matilha]) {
        self.0 = povo.tocas.iter().zip(s).map(|(t, s)| Matilha { caidos: s.lobos.iter().filter(|x| x.vida <= 0.0).count(), deu_dente: s.deu_dente, ..Matilha::nova(t) }).collect();
        let todos = s.iter().take(self.0.len()).enumerate().flat_map(|(g, m)| m.lobos.iter().enumerate().map(move |(v, x)| (g, v, x)));
        for (grupo, vaga, x) in todos {
            let raca = racas.brasenho.iter().position(|y| y.id == x.raca).unwrap_or(0);
            let caiu = x.vida <= 0.0;
            poe(cmd, r, naturezas, (grupo, vaga), x.onde.into(), raca, naturezas.acha(&x.natureza), |b, i, v, m, a| {
                (b.jeito, b.licoes, b.aceso) = (x.jeito, Licoes::refaz(r, &x.licoes), x.aceso);
                b.frente = Vec3::from(x.frente).normalize_or(Vec3::Z);
                v.atual *= x.vida.clamp(0.0, 1.0);
                b.vida_antes = v.atual;
                *m = x.corpo.em(r, m.clone());
                if caiu {
                    b.acao = Acao::Cai { t: 9.0 };
                    m.repouso = 40.0;
                    a.fantasma = true;
                }
                i.refaz(caiu);
            });
        }
    }
}

/// As matilhas de um andar novo.
pub fn nasce(mut cmd: Commands, mut m: ResMut<Matilhas>, regras: Res<Regras>, racas: Res<Racas>, naturezas: Res<Naturezas>, semente: Res<crate::bicho::Semente>, mapa: Res<Mapa>, povo: Res<Povo>) {
    m.0 = povo.tocas.iter().map(Matilha::nova).collect();
    for (grupo, vaga) in m.0.iter().enumerate().flat_map(|(g, x)| (0..x.quantos).map(move |v| (g, v))) {
        let i = grupo * 5 + vaga;
        let qual = naturezas.da_vez(i, semente.0 + 9.0);
        poe(&mut cmd, &regras, &naturezas, (grupo, vaga), m.0[grupo].cama(&mapa, vaga), racas.da_vez(racas.brasenho.len(), i, semente.0 + 4.0), qual, |b, _, _, _, _| b.jeito = naturezas.jeito(qual, semente.0 + i as f32 * 2.3));
    }
}

/// Um brasenho. `ajusta` mexe nele antes de ele entrar no mundo.
#[allow(clippy::too_many_arguments)]
fn poe(cmd: &mut Commands, regras: &Regras, naturezas: &Naturezas, (grupo, vaga): (usize, usize), onde: Vec3, raca: usize, qual: usize, ajusta: impl FnOnce(&mut Brasenho, &mut Inimigo, &mut Vida, &mut Materia, &mut Andador)) {
    let mut ini = Inimigo::novo("brasenho", &format!("Brasenho {}", naturezas.todas[qual].nome), 0.42, 0.95, Postura::nova(42.0, 3.0));
    ini.modo = naturezas.caca(qual);
    let i = grupo * 5 + vaga;
    let g = vaga as f32 * 2.1;
    let mut b = Brasenho { acao: Acao::Ronda { para: onde, espera: g }, frente: Vec3::new(g.sin(), 0.0, g.cos()), semente: i as f32 * 17.3 + 2.0, raca, natureza: qual, jeito: Jeito::COMUM, acuado: false, fingiu: false, licoes: Licoes::default(), vida_antes: VIDA, aceso: true, grupo, vaga, fome: 0.6 + 0.8 * i as f32, notou: false };
    let (mut v, mut m, mut a) = (Vida::nova(VIDA), Materia::crina(regras, BRASA), Andador::novo(0.36, 0.95, Camada::Corpo));
    ajusta(&mut b, &mut ini, &mut v, &mut m, &mut a);
    let t = Transform::from_translation(onde).with_rotation(Quat::from_rotation_y(b.frente.x.atan2(b.frente.z)));
    cmd.spawn((ini, b, t, Visibility::default(), (v, m, Presenca { raio: 0.28, meio: 0.42, no_chao: true }, a)));
}

/// Um viu, todos viram.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn junta(tempo: Res<Time>, cat: Res<Catalogo>, mapa: Res<Mapa>, heroi: Single<(&Transform, &Vida), (With<Heroi>, Without<Brasenho>)>, mut todas: ResMut<Matilhas>, mut q: Query<(&mut Brasenho, &Inimigo, &Transform, &Vida)>, mut quebras: MessageReader<Quebrou>, mut poe: MessageWriter<Poe>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    let (h, hv) = *heroi;
    // barulho longe: o curioso larga a toca e vai ver. Uma garrafa jogada separa a matilha
    for x in quebras.read() {
        for (mut b, ..) in q.iter_mut().filter(|y| y.0.jeito.arte > 0.65 && y.1.vivo() && y.2.translation.distance(x.onde) < 16.0) {
            if matches!(b.acao, Acao::Ronda { .. }) {
                b.acao = Acao::Ronda { para: mapa.resolve(x.onde.with_y(0.0), 0.5), espera: 4.0 };
            }
        }
    }
    let agora = tempo.elapsed_secs();
    for (g, m) in todas.0.iter_mut().enumerate() {
        // caiu um: quem gosta dos outros vem para cima, quem tem medo abre distância
        let caidos = q.iter().filter(|x| x.0.grupo == g && !x.1.vivo()).count();
        if caidos > m.caidos {
            for (mut b, _, t, ..) in q.iter_mut().filter(|y| y.0.grupo == g && y.1.vivo()) {
                if b.jeito.grude > 0.7 {
                    b.fome = 0.0;
                    voz.write(Voz { qual: "uiva", onde: t.translation, volume: 0.7 });
                } else if b.jeito.coragem < 0.3 && b.acao == Acao::Cerca {
                    b.acao = Acao::Volta { t: 0.0 };
                    b.fome += 1.5;
                }
            }
        }
        m.caidos = caidos;
        let vivos = || q.iter().filter(|x| x.0.grupo == g && x.1.vivo());
        let dist = |p: Vec3| p.distance(h.translation);
        let perto = vivos().map(|x| dist(x.2.translation)).fold(f32::INFINITY, f32::min);
        // quem não o vê não sabe dele: parede esconde
        let viu = vivos().any(|x| dist(x.2.translation) < 7.0 && mapa.passa(x.2.translation, h.translation, 0.0));
        let apanhou = vivos().any(|x| x.3.ferido < 0.2);
        // ouviram alguém chamar
        let ouviu = vivos().any(|x| x.1.chamado);
        let era = m.caca;
        m.caca = hv.viva() && (if era { perto < 15.0 } else { viu } || apanhou || ouviu && perto < 15.0);
        if m.caca && !era {
            voz.write(Voz { qual: "uiva", onde: m.toca, volume: 1.3 });
            m.lado = if acaso(agora + g as f32) > 0.5 { 1.0 } else { -1.0 };
        }
        if acaso((agora * 0.4).floor() * 0.77 + g as f32) > 0.85 {
            m.lado = -m.lado;
        }
        m.giro += m.lado * 0.45 * dt;
        m.vazia = if perto < f32::INFINITY { 0.0 } else { m.vazia + dt };
        if !m.deu_dente && m.vazia > 1.0 {
            m.deu_dente = true;
            // só a maior deixa: senão o andar vira uma coleção de dentes
            if let Some(x) = q.iter().find(|x| x.0.grupo == g).filter(|_| m.quantos >= 3) {
                poe.write(Poe { tipo: cat.acha("dente"), conteudo: Default::default(), onde: x.2.translation + Vec3::Y * 0.4, vel: Vec3::ZERO });
            }
        }
    }
}

/// Tem água no caminho? Brasenho nasce sabendo olhar um passo à frente. Quem já se apagou olha mais longe e mais para os lados.
fn poca(chao: &Chao, regras: &Regras, p: Vec3, rumo: Vec3, medo: f32) -> bool {
    let longe = if medo > 0.2 { &[(0.6, 0.0), (0.7, 0.6), (0.7, -0.6), (1.2, 0.0)][..] } else { &[(0.6, 0.0)][..] };
    longe.iter().any(|(d, g)| molhado(chao, regras, p + Quat::from_rotation_y(*g) * rumo * *d))
}

/// Tem água empoçada aqui?
fn molhado(chao: &Chao, regras: &Regras, p: Vec3) -> bool {
    let agua = regras.sub("agua");
    chao.em(p).is_some_and(|i| chao.cel[i].cobre[agua] > 0.0015)
}

type Corpos<'a> = (Entity, &'a mut Brasenho, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a Vida, &'a mut Materia);

#[allow(clippy::too_many_arguments)]
fn pensa(
    tempo: Res<Time>,
    regras: Res<Regras>,
    armas: Res<Armas>,
    mut chao: ResMut<Chao>,
    fornos: Res<Fornos>,
    mapa: Res<Mapa>,
    todas: Res<Matilhas>,
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida, &mut Materia), Without<Inimigo>>,
    mut q: Query<Corpos>,
    (mut faiscas, mut respingos): (MessageWriter<Faiscas>, MessageWriter<Respinga>),
    mut impactos: MessageWriter<Impacto>,
    mut fato: MessageWriter<Fato>,
    mut voz: MessageWriter<Voz>,
) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let (mut h, ht, mut hv, mut hm) = heroi.into_inner();
    let encharcado = hm.cobre[regras.sub("agua")] > hm.cabe() * 0.25;
    let outros: Vec<(Entity, Vec3, usize)> = q.iter().filter(|x| x.2.vivo()).map(|x| (x.0, x.3.translation, x.1.grupo)).collect();
    let agua = regras.sub("agua");
    // apagou agora: os que estão olhando aprendem com ele
    let apagou: Vec<Vec3> = q.iter().filter(|x| x.1.aceso && x.6.temp < APAGA && x.2.vivo()).map(|x| x.3.translation).collect();
    let aberto: Vec<(Entity, usize)> = q.iter().filter(|x| x.2.vivo() && x.2.aberto()).map(|x| (x.0, x.1.grupo)).collect();
    for (eu, mut b, mut ini, mut t, mut a, v, mut corpo) in &mut q {
        let aqui = t.translation;
        let m = &todas.0[b.grupo];
        let vivos = outros.iter().filter(|x| x.2 == b.grupo).count().max(1);
        let d = (ht.translation - aqui).with_y(0.0);
        let (dist, dir) = (d.length(), d.normalize_or(b.frente));
        let s = tempo.elapsed_secs() + b.semente;
        // o que doeu, e o que estava em volta quando doeu
        let taxa = taxa_da_dor(b.jeito.coragem);
        b.licoes.nota(agua, corpo.cobre[agua] / corpo.cabe() * 2.0);
        let dor = (b.vida_antes - v.atual) / v.cheia;
        b.vida_antes = v.atual;
        if dor > 0.01 {
            b.licoes.sente(-(dor * 3.0).min(1.0), taxa);
        }
        b.licoes.passa(dt);
        if apagou.iter().any(|p| (0.1..9.0).contains(&p.distance(aqui))) {
            b.licoes.viu(agua, taxa * 0.5);
        }
        let modo = Modo::de(&b.jeito).aprendido(&b.licoes);
        b.acuado = ini.vivo() && b.jeito.coragem < 0.3 && v.fracao() < 0.45;
        let mut muda = |acao| b.acao = acao;

        if !v.viva() && ini.vivo() {
            muda(Acao::Cai { t: 0.0 });
            ini.caiu = true;
            a.fantasma = true;
            corpo.repouso = 40.0;
            voz.write(Voz { qual: "ganido", onde: aqui, volume: 0.5 });
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if l.quebrou {
                muda(Acao::Aberto);
                voz.write(Voz { qual: "ganido", onde: aqui, volume: 0.5 });
            } else if !ini.aberto() {
                if l.forte {
                    muda(Acao::Voa { t: 0.0 });
                    a.salta(1.4 + l.empurra * 0.22);
                } else if !matches!(b.acao, Acao::Voa { .. }) {
                    let k = ini.abala();
                    if k > 0.0 {
                        b.acao = Acao::Treme { t: 0.0, dura: 0.34 * k };
                    }
                }
            }
        }
        // a água apagou, ou o fogo acendeu de novo
        if b.aceso && corpo.temp < APAGA && ini.vivo() {
            b.aceso = false;
            corpo.repouso = 40.0;
            if dist < crate::fatos::LONGE {
                fato.write(Fato("apagou:brasenho".into()));
            }
            voz.write(Voz { qual: "ganido", onde: aqui, volume: 0.5 });
        } else if !b.aceso && corpo.temp > 420.0 {
            b.aceso = true;
            corpo.repouso = BRASA;
            fato.write(Fato("acendeu:brasenho".into()));
        }
        // ocupado com outro, o herói é convite
        b.fome -= dt * if encharcado { 0.4 } else if h.cortando() { 2.2 } else { 1.0 };
        // companheiro no chão: quem é de grude não espera a vez
        if b.jeito.grude > 0.7 && aberto.iter().any(|x| x.0 != eu && x.1 == b.grupo) {
            b.fome -= dt * 3.0;
        }
        let vem_golpe = h.cortando() && dist < 2.5 && h.frente.dot(-dir) > 0.4;
        let assusta = vem_golpe && !b.notou && acaso(s * 3.1) < modo.assusta;
        b.notou = vem_golpe;

        let mut anda = Vec3::ZERO;
        let mut vira = 8.0;
        let mut olhar = dir;
        // quanto falta para os dentes chegarem, voando a tanto
        let encosta_em = 0.75 + ini.raio;
        let chega = |passo: f32| ((dist - encosta_em) / passo).max(0.0);
        let salto = ((dist + 0.5) / VOO).clamp(4.5, 10.5);
        ini.aviso = None;
        match b.acao {
            Acao::Ronda { para, espera } => {
                let falta = (para - aqui).with_y(0.0);
                olhar = falta.normalize_or(b.frente);
                vira = 4.0;
                let mut novo = (para, espera - dt);
                if falta.length() > 0.4 {
                    olhar = mapa.rumo(aqui, para).normalize_or(olhar);
                    anda = olhar * 1.1;
                    // travou em alguma coisa? desiste e escolhe outro canto
                    novo.1 = espera.max(0.8) - if a.real.length() < 0.2 { dt * 2.0 } else { 0.0 };
                }
                if novo.1 <= 0.0 {
                    let g = acaso(s) * TAU;
                    novo = (mapa.resolve(m.toca + Vec3::new(g.cos(), 0.0, g.sin()) * (0.6 + 2.2 * acaso(s + 0.5)), 0.5), 1.0 + 3.0 * acaso(s + 0.2));
                }
                b.acao = if m.caca { Acao::Cerca } else { Acao::Ronda { para: novo.0, espera: novo.1 } };
            }
            Acao::Cerca => {
                if !m.caca {
                    b.acao = Acao::Ronda { para: aqui, espera: 0.5 };
                } else if !b.aceso {
                    b.acao = Acao::Foge;
                } else if assusta {
                    b.acao = Acao::Recua { t: 0.0 };
                    a.salta(1.3);
                } else {
                    let raio = modo.raio + if encharcado { 1.3 } else { 0.0 } + if b.acuado { 2.2 } else { 0.0 } + 0.35 * (s * 0.9).sin();
                    let g = m.giro + b.vaga as f32 / vivos as f32 * TAU;
                    let mut lugar = mapa.resolve(ht.translation + Vec3::new(g.cos(), 0.0, g.sin()) * raio, 0.5);
                    // a roda não atravessa parede: num corredor, ela vira uma fila
                    let vejo = mapa.passa(aqui, ht.translation, 0.0);
                    if !mapa.passa(ht.translation, lugar, 0.2) {
                        lugar = aqui + if vejo && dist < raio { -dir } else { Vec3::ZERO };
                    }
                    let falta = if vejo { (lugar - aqui).with_y(0.0) } else { mapa.rumo(aqui, ht.translation) };
                    anda = falta.clamp_length_max(1.0) * modo.corre * if dist > 6.0 { 6.2 } else { 3.4 };
                    // atravessar por cima dele não é cercar: contorna
                    if dist < 1.9 && anda.dot(dir) > 0.0 {
                        anda = (anda - dir * anda.dot(dir)) - dir * 1.6;
                    }
                    if dist > 6.0 {
                        olhar = anda.normalize_or(dir);
                    }
                    if b.fome < 0.0 && vejo && dist < 4.6 && dist > 1.2 && fichas.0 < armas.modo().fichas {
                        fichas.0 += 1;
                        // duas mentiras seguidas não: a segunda é de verdade, e é essa que pega quem relaxou
                        let finta = !b.fingiu && acaso(s * 2.7) < modo.finta;
                        b.fingiu = finta;
                        b.acao = Acao::Arma { t: 0.0, finta };
                        voz.write(Voz { qual: "rosna", onde: aqui, volume: 0.5 });
                    }
                }
            }
            Acao::Arma { t: ta, finta } => {
                let ta = ta + dt;
                vira = 9.0;
                anda = -dir * 0.8;
                // o aviso na tela nunca mente: na finta ele não aparece, e o rabo do bicho entrega
                ini.aviso = (!finta).then(|| ARMA - ta + chega(salto).max(MINIMO));
                b.acao = Acao::Arma { t: ta, finta };
                if finta && ta > ARMA * 0.9 {
                    b.fome = 0.35;
                    b.acao = Acao::Volta { t: 0.40 };
                    fato.write(Fato("fingiu:brasenho".into()));
                } else if ta > ARMA {
                    // mira um pouco além dele: quem desvia de lado o vê passar
                    b.acao = Acao::Bote { t: 0.0, dir, passo: salto, valeu: false };
                    b.licoes.nota(BOTE, 1.0);
                    a.salta(2.7);
                    voz.write(Voz { qual: "morde", onde: aqui, volume: 0.45 });
                }
            }
            Acao::Bote { t: tb, dir: rumo, passo, mut valeu } => {
                let tb = tb + dt;
                olhar = rumo;
                anda = rumo * passo;
                if !valeu {
                    ini.aviso = Some(chega(passo).max(MINIMO - tb));
                }
                let mut aparado = false;
                if !valeu && tb > MINIMO && dist < encosta_em && hv.viva() {
                    valeu = true;
                    let golpe = Ataque { dano: if b.aceso { 11.0 } else { 6.0 }, dir: rumo, de: aqui, forte: false };
                    let r = bate_no_heroi(&mut h, &mut hv, &golpe, eu, ht.translation - rumo * 0.4 + Vec3::Y * 1.0, &mut impactos);
                    b.licoes.nota(BOTE, 1.0);
                    b.licoes.sente(match r {
                        Recebeu::Machucou | Recebeu::Aguentou => 0.7,
                        Recebeu::Aparou => -1.0,
                        _ => -0.3,
                    }, taxa * 0.7);
                    if matches!(r, Recebeu::Machucou | Recebeu::Aguentou) {
                        // a mordida troca o que cada um tem por cima: calor, óleo, fogo
                        encosta(&regras, &mut corpo, &mut hm, 1.0);
                    }
                    aparado = r == Recebeu::Aparou;
                }
                b.acao = if tb > VOO { Acao::Volta { t: 0.0 } } else { Acao::Bote { t: tb, dir: rumo, passo, valeu } };
                if tb > VOO && b.aceso {
                    // pousa soltando brasa: em chão seco não é nada, em cima de óleo é um incêndio
                    faiscas.write(Faiscas { onde: aqui + Vec3::Y * 0.1, dir: Vec3::Y * 0.6 + rumo * 0.5, quantas: 9, forca: 3.5, brasa: 0.45 });
                }
                if aparado {
                    ini.empurra = -rumo * 6.0;
                    a.salta(2.2);
                    b.acao = if ini.aparado(26.0, eu, aqui, &mut impactos) { Acao::Aberto } else { Acao::Voa { t: 0.0 } };
                }
                if !matches!(b.acao, Acao::Bote { .. }) {
                    b.fome = (1.5 + 2.2 * acaso(s * 1.3)) * modo.intervalo;
                }
            }
            Acao::Recua { t: tr } => {
                anda = -dir * 5.6 * (1.0 - tr * 1.6);
                // quem recuou volta mordendo, se a vez for dele
                b.fome -= dt * 2.0;
                b.acao = if tr + dt > 0.36 { Acao::Cerca } else { Acao::Recua { t: tr + dt } };
            }
            Acao::Volta { t: tv } => {
                // sai pelo lado, sem dar as costas
                let lado = dir.cross(Vec3::Y) * if b.vaga % 2 == 0 { 1.0 } else { -1.0 };
                anda = (lado - dir * 1.2).normalize() * 3.2 * (1.0 - tv).max(0.2);
                b.acao = if tv + dt > 0.75 { Acao::Cerca } else { Acao::Volta { t: tv + dt } };
            }
            Acao::Treme { t: tt, dura } => b.acao = if tt + dt > dura { Acao::Cerca } else { Acao::Treme { t: tt + dt, dura } },
            Acao::Voa { t: tv } => {
                vira = 0.0;
                b.acao = if tv > 0.25 && a.no_chao && tv > 0.55 { Acao::Volta { t: 0.3 } } else { Acao::Voa { t: tv + dt } };
            }
            Acao::Aberto => {
                vira = 0.0;
                if !ini.aberto() {
                    b.acao = Acao::Volta { t: 0.0 };
                }
            }
            Acao::Foge => {
                let forno = fornos.0.iter().map(|f| f.pos.with_y(0.0)).min_by(|x, y| x.distance(aqui).total_cmp(&y.distance(aqui)));
                match forno {
                    _ if b.aceso => b.acao = Acao::Cerca,
                    // chegando perto do fogo, primeiro se livra da água. Com poça em volta do fogareiro ele não se acende: dá para usar isso
                    Some(f) if corpo.cobre[agua] > 0.006 && (f.distance(aqui) < 1.15 || f.distance(aqui) < 2.4 && !molhado(&chao, &regras, aqui)) => b.acao = Acao::Sacode { t: 0.0 },
                    Some(f) if f.distance(aqui) < 1.15 => b.acao = Acao::Acende { t: 0.0 },
                    Some(f) => {
                        anda = mapa.rumo(aqui, f).normalize_or(dir) * 4.6;
                        olhar = anda.normalize();
                    }
                    None => b.acao = Acao::Volta { t: 0.0 },
                }
            }
            Acao::Sacode { t: ts } => {
                vira = 0.0;
                let sai = sacode(&regras, &mut corpo.cobre, dt);
                chao.derrama(aqui, 0.9, &sai);
                // umas gotas por quadro, enquanto ainda sai alguma coisa
                if sai[agua] > 1e-4 {
                    respingos.write(Respinga { onde: aqui + Vec3::Y * 0.6 - b.frente * (ts - 0.4), qual: agua, quantas: 4 });
                }
                b.acao = if ts + dt > SACODE { Acao::Foge } else { Acao::Sacode { t: ts + dt } };
            }
            Acao::Acende { t: ta } => {
                if let Some(f) = fornos.0.iter().map(|f| f.pos.with_y(0.0)).min_by(|x, y| x.distance(aqui).total_cmp(&y.distance(aqui))) {
                    olhar = (f - aqui).normalize_or(b.frente);
                }
                b.acao = Acao::Acende { t: ta + dt };
                if ta > 1.5 {
                    corpo.forja(&regras, 400.0);
                    voz.write(Voz { qual: "acende", onde: aqui, volume: 0.9 });
                    faiscas.write(Faiscas { onde: aqui + Vec3::Y * 0.8, dir: Vec3::Y, quantas: 26, forca: 4.0, brasa: 0.0 });
                    b.acao = Acao::Volta { t: 0.4 };
                }
            }
            Acao::Cai { t: tc } => {
                vira = 0.0;
                b.acao = Acao::Cai { t: tc + dt };
            }
        }
        // água no caminho: contorna, a não ser que já esteja no ar ou sem nada a perder
        let pisa = !matches!(b.acao, Acao::Bote { .. } | Acao::Voa { .. } | Acao::Foge | Acao::Sacode { .. } | Acao::Cai { .. });
        let medo = b.licoes.medo(agua);
        // apagado ele corre para o fogo sem olhar por onde; escaldado, olha
        let cuida = pisa && b.aceso || b.acao == Acao::Foge && medo > 0.2;
        if cuida && anda.length() > 0.3 && poca(&chao, &regras, aqui, anda.normalize(), medo) {
            let desvia = [0.9, -0.9, 1.7, -1.7].map(|g| Quat::from_rotation_y(g) * anda);
            anda = *desvia.iter().find(|x| !poca(&chao, &regras, aqui, x.normalize(), medo)).unwrap_or(&(-anda * 0.5));
        }
        // um não pisa no outro
        for (_, p, _) in outros.iter().filter(|x| x.0 != eu) {
            let longe = (aqui - *p).with_y(0.0);
            // na toca todos se apertam igual; caçando, o solitário abre espaço
            let espaco = if m.caca { modo.espaco } else { 1.1 };
            if longe.length() < espaco && pisa {
                anda += longe.normalize_or(Vec3::X) * (espaco - longe.length()) * 3.0;
            }
        }
        ini.atacando = matches!(b.acao, Acao::Arma { .. } | Acao::Bote { .. });
        ini.caca = m.caca && !matches!(b.acao, Acao::Cai { .. });
        if vira > 0.0 {
            // gira pelo caminho curto, sem passar por dentro
            let (x, y) = (b.frente.x.atan2(b.frente.z), olhar.x.atan2(olhar.z));
            let g = x + ((y - x + PI).rem_euclid(TAU) - PI) * suave(vira, dt);
            b.frente = Vec3::new(g.sin(), 0.0, g.cos());
        }
        a.quer = if ini.caiu { ini.empurra * 0.5 } else { anda + ini.empurra };
        t.rotation = Quat::from_rotation_y(b.frente.x.atan2(b.frente.z));
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Os números da luta foram acertados com o brasenho comum. Natureza espalha em volta disso, sem deixar a matilha mais forte.
    #[test]
    fn a_natureza_espalha_mas_nao_muda_a_media() {
        let comum = Modo::de(&Jeito::COMUM);
        assert_eq!(comum, Modo { raio: RODA, assusta: 0.45, intervalo: 1.0, finta: 0.0, corre: 1.0, espaco: 1.1 });
        let n = Naturezas::carrega();
        let todos: Vec<Modo> = (0..n.todas.len()).map(|i| Modo::de(&n.jeito(i, i as f32 * 1.7))).collect();
        let media = |f: fn(&Modo) -> f32| todos.iter().map(f).sum::<f32>() / todos.len() as f32;
        assert!((media(|m| m.raio) - RODA).abs() < 0.1 && (media(|m| m.intervalo) - 1.0).abs() < 0.06 && (media(|m| m.corre) - 1.0).abs() < 0.03);
        for m in &todos {
            // longe demais ele nunca morderia; perto demais, ficaria dentro do herói
            assert!((2.4..4.1).contains(&m.raio) && (0.5..1.6).contains(&m.intervalo) && m.finta < 0.7, "{m:?}");
        }
    }
}
