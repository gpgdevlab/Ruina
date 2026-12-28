//! Os Desviantes: mármore, ouro velho, e uma esfera de aros girando no lugar da cabeça. Não lutam de perto. Lutam com o espaço.
//!
//! - o bote é uma linha reta que atravessa a sala, riscada no chão antes. Quem estiver nela leva, seja quem for;
//! - quando dá, a linha começa num arco e termina em outro (`passagem.rs`): ele corre para um lado e vem do outro;
//! - apertado, troca de lugar com um companheiro, ou com você;
//! - o que voa na direção dele muda de ideia e volta para quem jogou. Só um por vez: o segundo, logo atrás, acerta.
//!
//! O que os vence é o que vence qualquer coisa que corre em linha reta: a parede. Quem bate nela, ou numa coluna, fica aberto. Não há
//! regra escrita para óleo no chão, mas ele também escorrega.
//!
//! Na última sala três deles guardam a descida, em volta de um pedestal sem nada em cima.
use bevy::gltf::GltfMaterialName;
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use avian3d::prelude::LinearVelocity;

use crate::andar::{Dado, Povo};
use crate::boneco::{Animador, Corpo};
use crate::camera::suave;
use crate::cena::DoAndar;
use crate::coisa::{Coisa, Pancada};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento, GRAVIDADE};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo, Levou};
use crate::luta::{Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::passagem::{Risca, Troca};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Vaga { onde: Vec3, t: f32 },
    Caca,
    /// a linha já está no chão. `porta`: por onde ela entra e por onde sai
    Mira { t: f32, dir: Vec3, longe: f32, porta: Option<(Vec3, Vec3)> },
    Corre { t: f32, dir: Vec3, falta: f32, valeu: bool },
    /// vai trocar de lugar com o que estiver em `com`
    Muda { t: f32, com: Vec3 },
    Respira { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Cai { t: f32 },
}

const VIDA: f32 = 64.0;
const ESCALA: f32 = 1.10;
const DANO: f32 = 15.0;
/// metros por segundo no bote
const BOTE: f32 = 13.5;
/// quanto tempo a linha fica no chão antes, e até quando ela ainda acompanha você
const MIRA: f32 = 0.86;
const TRAVA: f32 = 0.44;
/// metade da largura do bote
const LARGO: f32 = 0.78;
/// quanto ele passa do lugar onde você estava
const SOBRA: f32 = 2.4;
/// segundos de aviso antes de uma troca, e o raio do que vai junto
const MUDA: f32 = 0.80;
const RODA: f32 = 0.95;
/// de quão perto ele vira o que vem voando, e quanto demora até poder de novo
const VIRA: f32 = 1.9;
const CANSA: f32 = 2.6;

#[derive(Component)]
pub struct Desviante {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::desviantes`
    qual: usize,
    /// um dos que ficam em volta do pedestal
    pub guarda: bool,
    folga: f32,
    muda: f32,
    desvio: f32,
    /// segundos seguidos com alguém colado nele
    apertado: f32,
    /// onde estava no quadro passado
    antes: Vec3,
    /// quem este bote já acertou
    pegou: Vec<Entity>,
    dado: Dado,
}

/// Marcas no chão de um Desviante: 0 e 1 são as linhas do bote; 2 e 3, os aros da troca.
#[derive(Component)]
struct Sinal {
    dono: Entity,
    qual: usize,
}

/// Um aro da esfera: gira em volta deste eixo.
#[derive(Component)]
struct Gira {
    dono: Entity,
    eixo: Vec3,
}

#[derive(Resource)]
struct Formas {
    linha: Handle<Mesh>,
    aro: Handle<Mesh>,
    ouro: Handle<StandardMaterial>,
    pedra: Handle<Ser>,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, atropela, desvia, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (veste, sinais, gira).in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam, mas longe da briga.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, &(casa, guarda)) in povo.desviantes.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let cheia = VIDA * if guarda { 1.2 } else { 1.0 };
        let vida = Vida { atual: cheia * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(cheia) };
        let mut ini = Inimigo::novo("desviante", if guarda { "Desviante do Pedestal" } else { "Desviante" }, 0.38, 2.0, Postura::nova(40.0, 3.0));
        ini.modo = "corre reto, e não para em parede".into();
        ini.refaz(caiu);
        let mut a = Andador::novo(0.34, 1.9, Camada::Corpo);
        a.fantasma = caiu;
        let corpo = Materia::nova(r.material("marmore"), 9.0, 1.5);
        let mut dado = Dado::novo(casa.x * 3.3 + casa.z, 980 + qual as u64);
        let g = dado.de(0.0, std::f32::consts::TAU);
        // os do pedestal olham para fora dele
        let frente = povo.vazio.filter(|_| guarda).map_or(Vec3::new(g.sin(), 0.0, g.cos()), |p| (casa - p).with_y(0.0).normalize_or(Vec3::Z));
        cmd.spawn((
            Desviante {
                estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Vaga { onde: casa, t: 1.0 } },
                frente,
                casa,
                qual,
                guarda,
                folga: 1.0,
                muda: dado.de(2.0, 5.0),
                desvio: 0.0,
                apertado: 0.0,
                antes: casa,
                pegou: vec![],
                dado,
            },
            (Corpo { arquivo: "heroi.glb", escala: ESCALA * if guarda { 1.08 } else { 1.0 } }, Veste(crate::idolo::DE_MARMORE)),
            Transform::from_translation(s.map_or(casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: 0.36, meio: 1.0, no_chao: true }, a),
        ));
    }
}

impl Desviante {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        let porta = matches!(self.estado, Estado::Mira { porta: Some(_), .. });
        format!("{}{}", format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), if porta { "+" } else { "" })
    }
}

/// Um arco ao lado dele e outro ao lado de você, com a mesma direção: a linha entra por um e sai pelo outro, passando por `hp`.
fn porta(mapa: &Mapa, p: Vec3, hp: Vec3, lados: [Vec3; 2]) -> Option<(Vec3, Vec3, Vec3)> {
    lados.into_iter().find_map(|l| {
        let (a, b) = (p + l * 1.2, hp - l * 3.2);
        let cabe = mapa.passa(p, a + l * 0.6, 0.4) && mapa.passa(b - l * 0.3, hp + l * 0.8, 0.4) && a.distance(b) > 1.8;
        cabe.then_some((l, a.with_y(0.0), b.with_y(0.0)))
    })
}

/// Do ponto `p` até o trecho de `a` a `b`, no chão.
fn longe_do_trecho(p: Vec3, a: Vec3, b: Vec3) -> f32 {
    let (p, a, b) = (p.xz(), a.xz(), b.xz());
    let ab = b - a;
    let k = if ab.length_squared() > 1e-6 { ((p - a).dot(ab) / ab.length_squared()).clamp(0.0, 1.0) } else { 0.0 };
    p.distance(a + ab * k)
}

type Corpos<'a> = (Entity, &'a mut Desviante, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a Vida);

#[allow(clippy::too_many_arguments)]
fn pensa(
    tempo: Res<Time>,
    (mapa, armas): (Res<Mapa>, Res<Armas>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Desviante>>,
    mut q: Query<Corpos, Without<Heroi>>,
    (mut risca, mut troca): (MessageWriter<Risca>, MessageWriter<Troca>),
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    let hp = ht.translation;
    // um do pedestal acordou: os três acordam
    let alarme = q.iter().any(|x| x.1.guarda && x.2.vivo() && !matches!(x.1.estado, Estado::Vaga { .. }));
    let vivos: Vec<(Entity, Vec3)> = q.iter().filter(|x| x.2.vivo()).map(|x| (x.0, x.3.translation)).collect();
    // duas trocas ao mesmo tempo no mesmo lugar embaralham tudo, até para quem assiste
    let mut trocando = q.iter().any(|x| matches!(x.1.estado, Estado::Muda { .. }));
    for (eu, mut g, mut ini, mut t, mut a, v) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            voz.write(Voz { qual: "quebra", onde: p, volume: 0.9 });
            faiscas.write(Faiscas { onde: p + Vec3::Y * 1.6, dir: Vec3::Y * 0.5, quantas: 22, forca: 3.2, brasa: 0.0 });
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if matches!(g.estado, Estado::Vaga { .. }) {
                g.estado = Estado::Caca;
            }
            if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            } else if !ini.aberto() && !matches!(g.estado, Estado::Corre { .. }) && (l.forte || !matches!(g.estado, Estado::Muda { .. })) {
                let k = ini.abala();
                if k > 0.0 {
                    g.estado = Estado::Treme { t: 0.0, dura: 0.38 * k };
                }
            }
        }
        let vejo = hv.viva() && mapa.passa(p, hp, 0.0);
        g.folga -= dt;
        g.muda -= dt;
        g.desvio -= dt;
        g.apertado = if dist < 2.1 { g.apertado + dt } else { 0.0 };
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        match g.estado {
            Estado::Vaga { onde, t: tv } => {
                let falta = (onde - p).with_y(0.0).length();
                if falta > 0.4 {
                    olhar = mapa.rumo(p, onde).normalize_or(g.frente);
                    anda = olhar * 1.2;
                    vira = 5.0;
                }
                g.estado = Estado::Vaga { onde, t: tv - dt };
                if tv < 0.0 {
                    let r = g.dado.de(0.0, std::f32::consts::TAU);
                    let raio = if g.guarda { 0.0 } else { g.dado.de(0.8, 3.0) };
                    g.estado = Estado::Vaga { onde: mapa.resolve(g.casa + Vec3::new(r.sin(), 0.0, r.cos()) * raio, 0.4), t: g.dado.de(2.0, 5.0) };
                }
                let repara = if g.guarda { 5.0 } else { 8.0 };
                if std::mem::take(&mut ini.chamado) || vejo && dist < repara || g.guarda && alarme && hv.viva() && dist < 12.0 {
                    g.estado = Estado::Caca;
                    g.folga = g.dado.de(0.5, 1.0) + 0.7 * (g.qual % 3) as f32;
                    voz.write(Voz { qual: "fino", onde: p, volume: 0.5 });
                }
            }
            Estado::Caca if !hv.viva() || dist > 16.0 => g.estado = Estado::Vaga { onde: g.casa, t: 4.0 },
            Estado::Caca => {
                vira = 7.0;
                let vez = fichas.0 < armas.modo().fichas;
                if g.apertado > 0.9 && g.muda <= 0.0 && !trocando {
                    // com um companheiro longe dali, se houver. Senão, com você mesmo, que cai onde ele estava
                    let outro = vivos.iter().filter(|x| x.0 != eu && x.1.distance(p) > 3.0 && x.1.distance(p) < 12.0).max_by(|a, b| a.1.distance(p).total_cmp(&b.1.distance(p)));
                    trocando = true;
                    g.estado = Estado::Muda { t: 0.0, com: outro.map_or(hp, |x| x.1).with_y(0.0) };
                    voz.write(Voz { qual: "fino", onde: p, volume: 0.6 });
                } else if g.folga <= 0.0 && vez && vejo && dist > 1.6 && dist < 9.0 {
                    fichas.0 += 1;
                    let l = dir.cross(Vec3::Y) * if g.dado.chance(0.5) { 1.0 } else { -1.0 };
                    let passa = if g.dado.chance(0.45) { porta(&mapa, p, hp, [l, -l]) } else { None };
                    g.pegou.clear();
                    g.estado = match passa {
                        Some((l, de, ate)) => {
                            risca.write(Risca { de, ate, dir: l, dura: 5.0 });
                            Estado::Mira { t: 0.0, dir: l, longe: 1.2 + 3.2 + SOBRA, porta: Some((de, ate)) }
                        }
                        None => Estado::Mira { t: 0.0, dir, longe: dist + SOBRA, porta: None },
                    };
                    voz.write(Voz { qual: "vento", onde: p, volume: 0.4 });
                } else {
                    // roda em volta, de longe. Sem ver você, vem ver
                    let lado = dir.cross(Vec3::Y) * if g.qual % 2 == 0 { 1.5 } else { -1.5 };
                    anda = if !vejo || dist > 6.5 { mapa.rumo(p, hp).normalize_or(dir) * 3.2 } else if dist < 3.6 { lado - dir * 2.0 } else { lado };
                    if !vejo {
                        olhar = anda.normalize_or(dir);
                    }
                }
            }
            Estado::Mira { t: tm, dir: mut para, mut longe, porta } => {
                let tm = tm + dt;
                if porta.is_none() && tm < TRAVA {
                    (para, longe) = (dir, dist + SOBRA);
                }
                olhar = para;
                vira = 14.0;
                ini.aviso = Some(MIRA - tm);
                g.estado = Estado::Mira { t: tm, dir: para, longe, porta };
                if tm > MIRA {
                    voz.write(Voz { qual: "vento", onde: p, volume: 0.9 });
                    g.estado = Estado::Corre { t: 0.0, dir: para, falta: longe, valeu: false };
                }
            }
            Estado::Corre { t: tc, dir: para, falta, mut valeu } => {
                olhar = para;
                vira = 30.0;
                anda = para * BOTE;
                // atravessou um arco no quadro passado? o trecho é só o de cá
                let de = if g.antes.distance(p) < 1.6 { g.antes } else { p };
                let falta = falta - de.distance(p);
                let mut aparado = false;
                if !valeu && hv.viva() && longe_do_trecho(hp, de, p + para * 0.5) < LARGO {
                    valeu = true;
                    let golpe = Ataque { dano: DANO, dir: para, de: p, forte: true };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - para * 0.4 + Vec3::Y * 1.2, &mut impactos) == Recebeu::Aparou;
                }
                g.estado = Estado::Corre { t: tc + dt, dir: para, falta, valeu };
                if aparado {
                    let quebrou = ini.aparado(30.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 0.9 } };
                } else if tc > 0.10 && a.real.length() < BOTE * 0.45 && !mapa.passa(p, p + para * 1.0, 0.2) || tc > 0.10 && a.real.length() < BOTE * 0.25 {
                    // parede, coluna, pedestal: tanto faz
                    voz.write(Voz { qual: "baque", onde: p, volume: 1.0 });
                    faiscas.write(Faiscas { onde: p + para * 0.4 + Vec3::Y * 1.2, dir: -para, quantas: 18, forca: 3.0, brasa: 0.0 });
                    fato.write(Fato("bateu:desviante".into()));
                    ini.postura.bate(999.0);
                    ini.empurra = -para * 2.5;
                    g.estado = Estado::Aberto { t: 0.0 };
                } else if falta <= 0.0 || tc > 1.4 {
                    g.estado = Estado::Respira { t: 0.0 };
                }
            }
            Estado::Muda { t: tm, com } => {
                vira = 6.0;
                // o outro lugar também acompanha quem está nele, até o meio do aviso
                let com = if tm < MUDA * 0.5 { vivos.iter().map(|x| x.1).chain([hp]).filter(|x| x.distance(com) < 1.5).min_by(|a, b| a.distance(com).total_cmp(&b.distance(com))).unwrap_or(com).with_y(0.0) } else { com };
                g.estado = Estado::Muda { t: tm + dt, com };
                if tm > MUDA {
                    troca.write(Troca { a: p.with_y(0.0), b: com, raio: RODA });
                    g.muda = g.dado.de(5.0, 8.0);
                    g.folga = g.folga.max(0.5);
                    g.apertado = 0.0;
                    g.estado = Estado::Caca;
                }
            }
            Estado::Respira { t: tr } => {
                vira = if tr > 0.5 { 5.0 } else { 0.0 };
                g.estado = Estado::Respira { t: tr + dt };
                if tr > 0.95 {
                    g.folga = g.dado.de(1.1, 2.2);
                    g.estado = Estado::Caca;
                }
            }
            Estado::Treme { t: tt, dura } => g.estado = if tt > dura { Estado::Caca } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => g.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Respira { t: 0.4 } },
            Estado::Cai { t: tc } => g.estado = Estado::Cai { t: tc + dt },
        }
        g.antes = p;
        ini.atacando = matches!(g.estado, Estado::Mira { .. } | Estado::Corre { .. });
        ini.caca = ini.vivo() && !matches!(g.estado, Estado::Vaga { .. });
        // no bote ninguém o segura no corpo: só o que é do lugar
        a.fantasma = !ini.vivo() || matches!(g.estado, Estado::Corre { .. });
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
}

/// Quem mais estava na linha: outro bicho, outro Desviante, um caixote. Ninguém combinou nada com eles.
fn atropela(mut q: Query<(Entity, &mut Desviante, &Transform)>, mut todos: Query<(Entity, &mut Inimigo, &Transform, &mut Vida)>, mut empurra: MessageWriter<Pancada>, mut fato: MessageWriter<Fato>) {
    for (eu, mut g, t) in &mut q {
        let Estado::Corre { dir, .. } = g.estado else { continue };
        let p = t.translation;
        empurra.write(Pancada { onde: p + dir * 0.5 + Vec3::Y * 0.4, raio: 0.9, impulso: dir * 1.6, de: eu });
        for (e, mut i, _, mut v) in todos.iter_mut().filter(|x| x.0 != eu && x.1.alvo() && x.2.translation.distance(p) < LARGO + 0.1) {
            if g.pegou.contains(&e) {
                continue;
            }
            g.pegou.push(e);
            v.tira(DANO * 1.4, Causa::Golpe);
            let quebrou = i.postura.bate(DANO * 1.6);
            i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 3.0 });
            i.empurra = dir * 4.0;
            if i.id == "desviante" {
                fato.write(Fato("atropelou:desviante".into()));
            }
        }
    }
}

/// O que vem voando volta para quem jogou.
fn desvia(heroi: Single<&Transform, With<Heroi>>, mut q: Query<(&mut Desviante, &Transform, &Inimigo), Without<Heroi>>, mut coisas: Query<(&Transform, &mut LinearVelocity), (With<Coisa>, Without<Desviante>, Without<Heroi>)>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>, mut fato: MessageWriter<Fato>) {
    for (mut g, t, ini) in q.iter_mut().filter(|x| x.0.desvio <= 0.0 && x.2.vivo()) {
        if ini.aberto() || !matches!(g.estado, Estado::Vaga { .. } | Estado::Caca | Estado::Respira { .. }) {
            continue;
        }
        for (ct, mut v) in &mut coisas {
            let d = ct.translation - t.translation;
            if v.0.xz().length() < 4.0 || d.xz().length() > VIRA || d.xz().dot(v.0.xz()) > 0.0 || d.y > 2.6 {
                continue;
            }
            let falta = heroi.translation + Vec3::Y * 0.9 - ct.translation;
            let tempo = (falta.xz().length() / v.0.xz().length().max(6.0)).max(0.15);
            v.0 = falta / tempo + Vec3::Y * 0.5 * GRAVIDADE * tempo;
            g.desvio = CANSA;
            voz.write(Voz { qual: "ponto", onde: ct.translation, volume: 0.5 });
            faiscas.write(Faiscas { onde: ct.translation, dir: Vec3::Y, quantas: 10, forca: 2.2, brasa: 0.0 });
            fato.write(Fato("desviou:coisa".into()));
            break;
        }
    }
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut seres: ResMut<Assets<Ser>>) {
    let aro = Torus { minor_radius: 0.040, major_radius: RODA - 0.06 }.mesh().major_resolution(28).minor_resolution(4).build();
    cmd.insert_resource(Formas {
        linha: malhas.add(Cuboid::new(0.10, 0.02, 1.0)),
        aro: malhas.add(aro),
        ouro: mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(2.2, 1.15, 0.30), ..default() }),
        pedra: seres.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.8, reflectance: 0.2, ..default() })),
    });
}

/// A linha cresce do pé dele até onde o bote acaba, e engrossa quando não vira mais.
fn sinais(mut cmd: Commands, q: Query<(&Desviante, &Transform)>, mut marcas: Query<(Entity, &Sinal, &mut Transform, &mut Visibility), Without<Desviante>>) {
    for (e, s, mut t, mut vis) in &mut marcas {
        let Ok((g, dt)) = q.get(s.dono) else {
            cmd.entity(e).despawn();
            continue;
        };
        let p = dt.translation.with_y(0.0);
        let trecho = |de: Vec3, dir: Vec3, longe: f32, k: f32, fixa: bool| {
            Transform::from_translation(de + dir * longe * k * 0.5 + Vec3::Y * 0.03).with_rotation(Quat::from_rotation_y(dir.x.atan2(dir.z))).with_scale(Vec3::new(if fixa { 1.8 } else { 0.8 }, 1.0, (longe * k).max(0.01)))
        };
        let onde = match (g.estado, s.qual) {
            (Estado::Mira { t, dir, longe, porta: None }, 0) => Some(trecho(p, dir, longe, (t / TRAVA).min(1.0), t > TRAVA)),
            (Estado::Mira { t, dir, porta: Some(_), .. }, 0) => Some(trecho(p, dir, 1.2, (t / 0.2).min(1.0), t > TRAVA)),
            (Estado::Mira { t, dir, longe, porta: Some((_, ate)) }, 1) => Some(trecho(ate, dir, longe - 1.2, ((t - 0.2) / 0.3).clamp(0.0, 1.0), t > TRAVA)),
            (Estado::Muda { t, com }, 2 | 3) => Some(Transform::from_translation(if s.qual == 2 { p } else { com } + Vec3::Y * 0.04).with_scale(Vec3::splat(1.6 - 0.6 * (t / MUDA).min(1.0)))),
            _ => None,
        };
        vis.set_if_neq(if onde.is_some() { Visibility::Inherited } else { Visibility::Hidden });
        if let Some(x) = onde {
            *t = x;
        }
    }
}

/// A esfera diz o que ele vai fazer: devagar quando está à toa, depressa antes do bote, parada quando ele está aberto.
fn gira(tempo: Res<Time>, q: Query<&Desviante>, mut aros: Query<(&Gira, &mut Transform)>) {
    for (r, mut t) in &mut aros {
        let Ok(g) = q.get(r.dono) else { continue };
        let vel = match g.estado {
            Estado::Vaga { .. } => 0.8,
            Estado::Mira { .. } | Estado::Muda { .. } => 13.0,
            Estado::Aberto { .. } | Estado::Cai { .. } => 0.0,
            _ => 2.6,
        };
        t.rotate_local(Quat::from_scaled_axis(r.eixo * vel * tempo.delta_secs()));
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Desviante, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        match g.estado {
            // a ponta para trás, e depois para a frente até o fim da linha
            Estado::Mira { t, .. } => {
                if a.atual != "estoca" {
                    a.toca("estoca", 0.14, 1.0, false);
                }
                a.ponto(0.20 * (t / 0.3).min(1.0));
            }
            Estado::Corre { t, .. } => {
                if a.atual != "estoca" {
                    a.toca("estoca", 0.05, 1.0, false);
                }
                a.ponto(0.20 + 0.14 * (t / 0.10).min(1.0));
            }
            Estado::Muda { t, .. } if t < 0.05 => a.toca("defende", 0.2, 0.6, false),
            Estado::Muda { .. } => {}
            Estado::Treme { t, .. } if t < 0.03 => a.toca("apanha", 0.05, 0.9, false),
            Estado::Treme { .. } => {}
            Estado::Aberto { t } if t < 0.05 && a.atual != "apanha" => a.toca("apanha", 0.08, 0.35, false),
            Estado::Aberto { .. } => {}
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.1, false);
                if t > 1.4 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            _ if v > 0.3 => {
                let rumo = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z)).inverse() * anda.real;
                a.anda(v, rumo.x.atan2(rumo.z), ESCALA, 0.2, tempo.delta_secs());
            }
            Estado::Vaga { .. } => a.toca("parado", 0.4, 0.8, true),
            _ => a.toca("guarda", 0.2, 0.9, true),
        }
    }
}

/// Do mais escuro ao que pega luz.
const MARMORE: [&str; 3] = ["a89c8a", "ccc4b0", "f0ecd8"];
const OURO: &str = "d0a878";

/// Estátua sem cabeça, com um instrumento de navegar no lugar dela, e um compasso do tamanho de uma lança na mão.
fn veste(mut cmd: Commands, novos: Query<(Entity, &Desviante, &Animador), Added<Animador>>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    let em = Vec3::new;
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    for (e, g, a) in &novos {
        for f in filhos.iter_descendants(e) {
            if materiais.get(f).is_ok_and(|n| ["cabeca", "cabelo", "olho", "pelo", "casco", "latao", "lenco"].contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
        }
        for qual in 0..4 {
            let malha = if qual < 2 { &formas.linha } else { &formas.aro };
            cmd.spawn((Sinal { dono: e, qual }, Mesh3d(malha.clone()), MeshMaterial3d(formas.ouro.clone()), Transform::default(), Visibility::Hidden, NotShadowCaster, DoAndar));
        }
        let mut poe = |osso: &str, onde: Option<Transform>, v: Verde| {
            let lugar = if let Some(x) = onde { a.prende(osso, x) } else { a.osso(osso).map(|o| (o, Transform::default())) };
            lugar.map(|(o, t)| cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.pedra.clone()), t, ChildOf(o))).id())
        };
        let fica = Some(Transform::IDENTITY);
        // pescoço quebrado, com um pino de ouro segurando a esfera
        poe("head", fica, Verde::default().cano(&[aqui(1.54, 0.085), aqui(1.62, 0.075), aqui(1.63, 0.0)], 7, MARMORE[1]).cano(&[aqui(1.60, 0.022), aqui(1.72, 0.018)], 4, OURO).bola(Vec3::Y * 1.86, Vec3::splat(0.070), if g.guarda { "fff0b8" } else { "f7bd6a" }));
        // três aros, cada um num eixo. Os do pedestal têm mais um, por fora
        let mut aros = vec![];
        for (i, (r, eixo)) in [(0.225, Vec3::X), (0.190, Vec3::Z), (0.155, Vec3::new(0.7, 0.7, 0.0)), (0.275, Vec3::new(0.3, 0.0, 0.95))].into_iter().enumerate().take(3 + g.guarda as usize) {
            // o aro fica no plano que contém o eixo: é girando nele que se vê ele girar
            let (u, w) = (eixo.normalize(), eixo.normalize().any_orthonormal_vector());
            let linha: Vec<(Vec3, f32)> = (0..=16).map(|k| {
                let g = k as f32 / 16.0 * std::f32::consts::TAU;
                ((u * g.cos() + w * g.sin()) * r, 0.020)
            }).collect();
            let v = Verde::default().cano(&linha, 4, if i == 1 { MARMORE[2] } else { OURO });
            aros.extend(poe("head", Some(Transform::from_xyz(0.0, 1.86, 0.0)), v).map(|x| (x, u)));
        }
        // manto de pedra num ombro só, com a dobra de ouro
        let mut peito = Verde::default().cano(&[aqui(1.12, 0.160), aqui(1.30, 0.190), aqui(1.50, 0.195), aqui(1.58, 0.10)], 9, MARMORE[2]);
        peito = peito.cano(&[(em(-0.20, 1.12, 0.10), 0.050), (em(0.0, 1.34, 0.20), 0.055), (em(0.20, 1.55, 0.08), 0.060), (em(0.22, 1.56, -0.10), 0.055), (em(0.0, 1.36, -0.20), 0.050), (em(-0.20, 1.12, -0.10), 0.045)], 5, MARMORE[1]);
        peito = peito.bola(em(0.20, 1.56, 0.06), Vec3::splat(0.050), OURO);
        // três arcos pequenos no peito, um dentro do outro
        for (i, r) in [0.085, 0.058, 0.031].into_iter().enumerate() {
            let linha: Vec<(Vec3, f32)> = (0..=6).map(|k| {
                let g = std::f32::consts::PI * k as f32 / 6.0;
                (em(-0.06 - g.cos() * r, 1.38 + g.sin() * r, 0.200 + 0.006 * i as f32), 0.010)
            }).collect();
            peito = peito.cano(&linha, 4, OURO);
        }
        poe("spine_03", fica, peito);
        // a saia é uma coluna: caneluras até o tornozelo, com lascas faltando
        let mut d = Dado::novo(g.casa.x + g.qual as f32, 93);
        let mut saia = Verde::default().cano(&[aqui(1.13, 0.185), aqui(1.06, 0.195)], 10, OURO);
        for k in 0..9 {
            let gira = k as f32 / 9.0 * std::f32::consts::TAU;
            let r = em(gira.cos(), 0.0, gira.sin());
            let pe = if d.chance(0.25) { d.de(0.40, 0.65) } else { 0.20 };
            saia = saia.cano(&[(r * 0.12 + Vec3::Y * 1.07, 0.070), (r * 0.18 + Vec3::Y * 0.65, 0.078), (r * 0.23 + Vec3::Y * pe, 0.082), (r * 0.22 + Vec3::Y * pe, 0.0)], 5, MARMORE[1 + k % 2]);
        }
        poe("pelvis", fica, saia);
        // compasso: duas pernas que se juntam na mão, e a de cima é a que fura
        let eixo = |z: f32, y: f32| em(-0.031, 0.12 + y, z);
        let arma = Verde::default().cano(&[(eixo(-0.30, 0.0), 0.020), (eixo(0.10, 0.0), 0.024)], 5, MARMORE[0]).bola(eixo(-0.32, 0.0), Vec3::splat(0.045), OURO).cano(&[(eixo(0.06, 0.0), 0.034), (eixo(0.80, 0.03), 0.026), (eixo(1.10, 0.04), 0.022)], 5, OURO).cano(&[(eixo(1.06, 0.04), 0.040), (eixo(1.48, 0.05), 0.0)], 4, "d6e6da").cano(&[(eixo(0.06, 0.0), 0.030), (eixo(0.55, -0.17), 0.020), (eixo(0.88, -0.26), 0.0)], 4, OURO).cano(&[(eixo(0.42, 0.01), 0.013), (eixo(0.44, -0.13), 0.013)], 4, MARMORE[2]);
        poe("hand_r", None, arma);
        for (x, eixo) in aros {
            cmd.entity(x).insert(Gira { dono: e, eixo });
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;
    use crate::andar::{Andar, Rota, CAIS};

    #[test]
    fn a_linha_para_de_seguir_a_tempo_de_sair_dela() {
        // andando de lado, dá para sair da linha entre ela travar e o bote chegar
        assert!((MIRA - TRAVA) * 5.2 > LARGO + 0.3);
    }

    #[test]
    fn a_linha_que_passa_pelos_arcos_passa_por_voce() {
        let cat = crate::coisa::Catalogo::carrega();
        let mut achou = 0;
        for s in 0..20 {
            let a = Andar::de(s as f32 * 3.7, 2, Rota([0, CAIS, 1]), &cat);
            for (p, _) in &a.povo.desviantes {
                let hp = a.mapa.resolve(*p + Vec3::new(3.0, 0.0, 1.0), 0.4);
                let Some((l, de, ate)) = porta(&a.mapa, *p, hp, [Vec3::Z, Vec3::NEG_Z]) else { continue };
                achou += 1;
                assert!(longe_do_trecho(hp, ate, ate + l * (3.2 + SOBRA)) < 0.05);
                assert!(a.mapa.anda(a.mapa.quadrado(de)) && a.mapa.anda(a.mapa.quadrado(ate)));
            }
        }
        assert!(achou > 10, "{achou}");
    }

    #[test]
    fn distancia_ao_trecho() {
        assert!((longe_do_trecho(Vec3::new(1.0, 0.0, 5.0), Vec3::ZERO, Vec3::Z * 9.0) - 1.0).abs() < 1e-4);
        assert!((longe_do_trecho(Vec3::Z * 12.0, Vec3::ZERO, Vec3::Z * 9.0) - 3.0).abs() < 1e-4);
    }
}
