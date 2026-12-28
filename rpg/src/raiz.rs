//! Os Enraizados: tocos que andam. Parado, um deles é igual a uma árvore baixa do viveiro, e nem a mira o denuncia.
//!
//! Há dois tipos, e dá para ver qual é qual: o de copa lisa sara mais rápido; o de botões amarelos na copa solta brotos.
//!
//! Não há regra especial de fogo ou água: o corpo é da matéria "madeira_viva", e daqui só sai o que ele FAZ com isso. Molhado, ele sara e
//! solta brotos; ferido, procura a vala; seco, pega fogo. Derrubado em chão molhado, rebrota — a não ser que tenha queimado.
use std::f32::consts::TAU;

use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::camera::suave;
use crate::comando::Fase;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{Armas, Ataque, Postura};
use crate::mapa::{Mapa, Piso};
use crate::materia::{Chao, Materia, Regras};
use crate::molde::{comprido, joelho, Mola, Passada, Ritmo};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::ser::Ser;
use crate::som::Voz;
use crate::verde::{Verde, CASCA, FOLHAS, MIOLO};
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// raiz no chão: finge que é planta, ou sara
    Plantado { t: f32 },
    Levanta { t: f32 },
    Anda,
    /// vai se plantar ali
    Procura { onde: Vec3, t: f32 },
    Chicote { t: f32, valeu: bool },
    Brota { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto,
    Cai { t: f32 },
}

const VIDA: f32 = 80.0;
/// tamanho de um broto: tudo nele é menor na mesma conta
const BROTO: f32 = 0.42;
const PERNAS: usize = 5;
const ELOS: usize = 6;
const SOBE: f32 = 0.55;
/// quanto tempo a raiz leva para voltar a crescer
const REBROTA: f32 = 11.0;
/// brotos soltos ao mesmo tempo no andar
const MUITOS: usize = 6;

/// começo e fim do golpe, e quando ele acaba
const CHICOTE: (f32, f32, f32) = (0.62, 0.80, 1.35);

#[derive(Component)]
pub struct Raiz {
    estado: Estado,
    frente: Vec3,
    /// a posição em `Povo::raizes`; broto não tem
    qual: Option<usize>,
    tamanho: f32,
    /// segundos até poder: bater, brotar, se plantar de novo
    folga: [f32; 3],
    /// há quanto tempo está encharcado
    molhado: f32,
    fase: f32,
    /// 0 = de pé, 1 = enterrado
    funda: Mola,
    /// balanço da copa
    copa: Mola,
    pernas: [Passada; PERNAS],
    dado: Dado,
}

/// As peças do corpo: tronco (com olhos e copa), pernas de dois pedaços e os elos do chicote.
#[derive(Component)]
struct Pecas {
    tronco: Entity,
    copa: Entity,
    olhos: Entity,
    pernas: [[Entity; 2]; PERNAS],
    chicote: [Entity; ELOS],
}

#[derive(Resource)]
struct Formas {
    mat: Handle<Ser>,
    tronco: Handle<Mesh>,
    /// lisa, com botões
    copa: [Handle<Mesh>; 2],
    olhos: Handle<Mesh>,
    perna: [Handle<Mesh>; 2],
    elo: Handle<Mesh>,
}

/// Alguém pede brotos aqui.
#[derive(Message, Clone, Copy)]
pub struct PedeBroto {
    pub onde: Vec3,
    pub quantos: usize,
}

pub fn plugin(app: &mut App) {
    app.add_message::<PedeBroto>()
        .add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, brota).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (monta, mexe).chain().in_set(Fase::Mostrar));
}

const L: f32 = 0.36;

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<Ser>>) {
    let mut d = Dado::novo(6.0, 90);
    let y = |y: f32, r: f32| (Vec3::Y * y, r);
    // o toco: largo embaixo, rachado em cima, com um oco escuro na frente
    let mut tronco = Verde::default().cano(&[y(0.10, 0.10), y(0.22, 0.21), y(0.48, 0.18), y(0.80, 0.15), y(0.92, 0.17)], 8, CASCA).bola(Vec3::Y * 0.92, Vec3::new(0.16, 0.04, 0.16), MIOLO);
    tronco = tronco.bola(Vec3::new(0.0, 0.60, 0.125), Vec3::new(0.10, 0.13, 0.06), "1a1210");
    for i in 0..5 {
        let g = i as f32 / 5.0 * TAU + 0.4;
        let r = Vec3::new(g.cos(), 0.0, g.sin());
        tronco = tronco.cano(&[(r * 0.13 + Vec3::Y * 0.86, 0.05), (r * 0.17 + Vec3::Y * d.de(0.98, 1.08), 0.008)], 4, CASCA);
    }
    let mut copa = Verde::default();
    for i in 0..14 {
        let g = i as f32 * 2.4;
        let sobe = d.de(0.2, 1.2);
        let f = Vec3::new(g.cos(), sobe, g.sin()).normalize() * d.de(0.28, 0.44);
        copa = copa.folha(f * 0.12, f, 0.19, d.um(&FOLHAS));
    }
    let com_botoes = (0..7).fold(copa.clone(), |v, i| {
        let g = i as f32 * 0.9;
        v.bola(Vec3::new(g.cos() * 0.24, 0.20 + 0.10 * (i % 3) as f32, g.sin() * 0.24), Vec3::splat(0.062), "f7bd6a")
    });
    let olhos = Verde::default().bola(Vec3::new(-0.042, 0.63, 0.18), Vec3::splat(0.024), "fff0b8").bola(Vec3::new(0.042, 0.61, 0.18), Vec3::splat(0.024), "fff0b8");
    let perna = |a: f32, b: f32| Verde::default().cano(&[y(-0.02, a * 0.8), y(L * 0.4, a), y(L, b)], 5, CASCA);
    let mat = mats.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() }));
    // uma lasca que ninguém vê, desde a abertura: sem ela, a placa só prepara este desenho no Viveiro, e tudo pisca preto na chegada
    cmd.spawn((Mesh3d(malhas.add(Verde::default().bola(Vec3::ZERO, Vec3::splat(0.001), CASCA).malha())), MeshMaterial3d(mat.clone()), bevy::camera::visibility::NoFrustumCulling, Transform::from_xyz(0.0, -3.0, 0.0)));
    cmd.insert_resource(Formas {
        mat,
        tronco: malhas.add(tronco.malha()),
        copa: [malhas.add(copa.malha()), malhas.add(com_botoes.malha())],
        olhos: malhas.add(olhos.malha()),
        perna: [malhas.add(perna(0.085, 0.060).malha()), malhas.add(perna(0.058, 0.012).malha())],
        elo: malhas.add(Verde::default().cano(&[y(-0.04, 0.045), y(0.5, 0.052), y(1.04, 0.040)], 5, MIOLO).folha(Vec3::Y * 0.5, Vec3::new(0.10, 0.62, 0.02), 0.06, FOLHAS[1]).malha()),
    });
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam; broto solto não volta.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, onde) in povo.raizes.iter().enumerate() {
        nasce(cmd, r, *onde, Some(qual), 1.0, de.iter().find(|s| s.qual == qual));
    }
}

fn nasce(cmd: &mut Commands, r: &Regras, onde: Vec3, qual: Option<usize>, k: f32, s: Option<&partida::Raiz>) -> Entity {
    let caiu = s.is_some_and(|s| s.caiu);
    let cheia = (VIDA * k * k).round();
    let vida = Vida { atual: cheia * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(cheia) };
    let mut ini = Inimigo::novo("raiz", if qual.is_some() { "Enraizado" } else { "Broto" }, 0.34 * k.sqrt(), 1.15 * k, Postura::nova(48.0 * k, 3.0));
    ini.modo = "sara na água, teme fogo".into();
    ini.refaz(caiu);
    ini.manso = qual.is_some();
    let mut a = Andador::novo(0.30 * k.sqrt(), 1.0 * k, if k < 0.7 { Camada::Bicho } else { Camada::Corpo });
    a.fantasma = caiu;
    let corpo = Materia::nova(r.material("madeira_viva"), 3.0 * k, 0.9 * k);
    let onde = s.map_or(onde, |s| s.onde.into());
    let mut dado = Dado::novo(onde.x * 5.1 + onde.z, 900 + qual.unwrap_or(77) as u64);
    let g = dado.de(0.0, TAU);
    let estado = match (caiu, qual) {
        (true, _) => Estado::Cai { t: 0.0 },
        (_, Some(_)) => Estado::Plantado { t: 0.0 },
        _ => Estado::Levanta { t: 0.0 },
    };
    cmd.spawn((
        Raiz { estado, frente: Vec3::new(g.sin(), 0.0, g.cos()), qual, tamanho: k, folga: [0.6, 1.5, 0.0], molhado: 0.0, fase: 0.0, funda: Mola { x: 1.0, v: 0.0 }, copa: Mola::default(), pernas: [Passada::em(onde); PERNAS], dado },
        Transform::from_translation(onde).with_scale(Vec3::splat(k)),
        Visibility::default(),
        (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: 0.34 * k, meio: 0.55 * k, no_chao: true }, a),
    ))
    .id()
}

impl Raiz {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> Option<partida::Raiz> {
        Some(partida::Raiz { qual: self.qual?, onde: v3(t.translation), vida: curto(v.fracao()), caiu: matches!(self.estado, Estado::Cai { .. }), corpo: partida::Corpo::de(r, m) })
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        let e = format!("{:?}", self.estado);
        format!("{}{} molhado {:.0}", if self.broto() { "broto " } else { "" }, e.split([' ', '{']).next().unwrap_or(""), self.molhado)
    }
    /// Solta brotos? Os outros saram mais depressa.
    fn cria(&self) -> bool {
        self.qual.is_some_and(|q| q % 2 == 1)
    }
    fn broto(&self) -> bool {
        self.qual.is_none()
    }
    /// até onde o chicote chega
    fn alcance(&self) -> f32 {
        if self.broto() { 1.15 } else { 3.1 }
    }
}

fn brota(mut cmd: Commands, regras: Res<Regras>, mapa: Res<Mapa>, mut pedidos: MessageReader<PedeBroto>, q: Query<(&Raiz, &Inimigo)>) {
    let mut ja = q.iter().filter(|x| x.0.broto() && x.1.vivo()).count();
    for p in pedidos.read() {
        for i in 0..p.quantos {
            if ja >= MUITOS {
                return;
            }
            ja += 1;
            let g = i as f32 / p.quantos as f32 * TAU + p.onde.x * 3.0;
            nasce(&mut cmd, &regras, mapa.resolve(p.onde + Vec3::new(g.cos(), 0.0, g.sin()) * 0.8, 0.2), None, BROTO, None);
        }
    }
}

type Corpos<'a> = (Entity, &'a mut Raiz, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a mut Materia);

#[allow(clippy::too_many_arguments)]
fn pensa(
    mut cmd: Commands,
    tempo: Res<Time>,
    (mapa, regras, chao, armas): (Res<Mapa>, Res<Regras>, Res<Chao>, Res<Armas>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Raiz>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut pede: MessageWriter<PedeBroto>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    let agua = regras.sub("agua");
    for (eu, mut x, mut ini, mut t, mut a, mut v, mut m) in &mut q {
        let x = &mut *x;
        let k = x.tamanho;
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            x.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
            voz.write(Voz { qual: "madeira", onde: p, volume: 0.9 * k });
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            x.copa.v += 5.0;
            if l.quebrou {
                x.estado = Estado::Aberto;
            } else if !ini.aberto() && (l.forte || !matches!(x.estado, Estado::Chicote { .. })) {
                let s = ini.abala();
                if s > 0.0 {
                    x.estado = Estado::Treme { t: 0.0, dura: 0.38 * s };
                }
            }
        }
        x.folga.iter_mut().for_each(|f| *f -= dt);
        // o que a água faz com ele
        let banho = (m.cobre[agua] / m.cabe()).min(1.0);
        x.molhado = if banho > 0.35 && !m.arde { x.molhado + dt } else { (x.molhado - dt * 2.0).max(0.0) };
        let plantado = matches!(x.estado, Estado::Plantado { .. });
        if ini.vivo() && !m.arde {
            let sara = (7.0 * banho + if plantado { 4.5 } else { 0.0 }) * k * if x.cria() { 0.6 } else { 1.3 };
            v.atual = (v.atual + sara * dt).min(v.cheia);
        }
        let d = (ht.translation - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(x.frente);
        let vejo = hv.viva() && dist < 11.0 && mapa.passa(p, ht.translation, 0.0);
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        match x.estado {
            Estado::Plantado { t: tp } => {
                x.estado = Estado::Plantado { t: tp + dt };
                let inteiro = v.fracao() > 0.95;
                // de susto, de perto: ou então quando já sarou e ainda tem quem pegar
                let acorda = vejo && (dist < 2.7 || !ini.manso && inteiro && dist < 8.0);
                if acorda && (inteiro || tp > 1.2) || m.arde || v.ferido < 0.1 || std::mem::take(&mut ini.chamado) {
                    x.estado = Estado::Levanta { t: 0.0 };
                    voz.write(Voz { qual: "madeira", onde: p, volume: 0.8 * k });
                }
                // ninguém veio: volta a ser árvore
                if inteiro && tp > 6.0 && !vejo {
                    ini.manso = true;
                }
            }
            Estado::Levanta { t: tl } => {
                ini.manso = false;
                vira = 7.0;
                x.estado = if tl > SOBE { Estado::Anda } else { Estado::Levanta { t: tl + dt } };
            }
            Estado::Anda => {
                vira = 5.0;
                let ferido = v.fracao() < 0.45 && !x.broto();
                if !hv.viva() || dist > 15.0 {
                    x.estado = if x.broto() { Estado::Anda } else { Estado::Plantado { t: 0.0 } };
                } else if ferido && x.folga[2] <= 0.0 && !m.arde {
                    // a vala mais perto, se houver uma; senão, ali mesmo
                    let vala = mapa.todos(Piso::Rego).map(|c| mapa.centro(c)).filter(|c| c.distance(p) < 9.0).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
                    x.folga[2] = 14.0;
                    x.estado = Estado::Procura { onde: vala.unwrap_or(p - dir * 3.0), t: 0.0 };
                } else if x.cria() && x.folga[1] <= 0.0 && vejo {
                    // na água, a ninhada seguinte vem antes
                    x.folga[1] = if x.molhado > 1.0 { 6.0 } else { 10.0 };
                    x.estado = Estado::Brota { t: 0.0 };
                } else if vejo && dist < x.alcance() - 0.3 * k && x.folga[0] <= 0.0 && (x.broto() || fichas.0 < armas.modo().fichas) {
                    fichas.0 += 1;
                    x.estado = Estado::Chicote { t: 0.0, valeu: false };
                    voz.write(Voz { qual: "madeira", onde: p, volume: 0.4 * k });
                } else if x.folga[0] > 0.0 && dist < x.alcance() * 0.8 && vejo {
                    let lado = dir.cross(Vec3::Y) * if eu.index_u32() % 2 == 0 { 1.0 } else { -1.0 };
                    anda = (lado - dir * 0.3) * if x.broto() { 1.9 } else { 0.9 };
                } else {
                    let rumo = mapa.rumo(p, ht.translation).normalize_or(dir);
                    olhar = rumo;
                    anda = rumo * if x.broto() { 3.1 } else { 1.7 };
                }
            }
            Estado::Procura { onde, t: tp } => {
                let rumo = mapa.rumo(p, onde);
                olhar = rumo.normalize_or(dir);
                vira = 7.0;
                anda = olhar * 2.6;
                x.estado = Estado::Procura { onde, t: tp + dt };
                if onde.distance(p) < 0.5 || tp > 4.0 {
                    x.estado = Estado::Plantado { t: 0.0 };
                    voz.write(Voz { qual: "barro", onde: p, volume: 0.4 });
                }
            }
            Estado::Chicote { t: tc, mut valeu } => {
                let pressa = if x.broto() { 1.5 } else { 1.0 };
                let tc = tc + dt * pressa;
                vira = if tc < CHICOTE.0 * 0.75 { 6.0 } else { 0.0 };
                if x.broto() && tc > CHICOTE.0 && tc < CHICOTE.1 {
                    // o broto não tem chicote: ele se joga
                    anda = x.frente * 5.0;
                }
                if !valeu && tc < CHICOTE.1 {
                    ini.aviso = Some((CHICOTE.0 - tc) / pressa);
                }
                let mut aparado = false;
                if !valeu && tc > CHICOTE.0 && tc < CHICOTE.1 && dist < x.alcance() + 0.2 && x.frente.dot(dir) > 0.86 && vejo {
                    valeu = true;
                    let golpe = Ataque { dano: if x.broto() { 4.0 } else { 12.0 }, dir, de: p, forte: false };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, ht.translation - dir * 0.4 + Vec3::Y * 1.1, &mut impactos) == Recebeu::Aparou;
                }
                x.estado = Estado::Chicote { t: tc, valeu };
                if tc > CHICOTE.2 {
                    x.folga[0] = x.dado.de(0.7, 1.7);
                    x.estado = Estado::Anda;
                }
                if aparado {
                    let quebrou = ini.aparado(34.0, eu, p, &mut impactos);
                    x.estado = if quebrou { Estado::Aberto } else { Estado::Treme { t: 0.0, dura: 0.8 } };
                }
            }
            Estado::Brota { t: tb } => {
                x.copa.v += dt * 30.0 * (tb * 40.0).sin();
                x.estado = Estado::Brota { t: tb + dt };
                if tb > 0.9 {
                    pede.write(PedeBroto { onde: p, quantos: 2 });
                    voz.write(Voz { qual: "puf", onde: p, volume: 0.7 });
                    x.estado = Estado::Anda;
                }
            }
            Estado::Treme { t: tt, dura } => x.estado = if tt > dura { Estado::Anda } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto => {
                if !ini.aberto() {
                    x.estado = Estado::Anda;
                }
            }
            Estado::Cai { t: tc } => {
                // só rebrota quem morreu inteiro, em chão molhado. Fogo depois de morto também resolve
                let umido = chao.em(p).is_some_and(|i| chao.cel[i].cobre[agua] > 0.10 * chao.lado * chao.lado);
                let volta = umido && !x.broto() && v.causa == Causa::Golpe && m.resta > 0.6 && !m.arde;
                x.estado = Estado::Cai { t: if volta { tc + dt } else { (tc + dt).min(REBROTA * 0.5) } };
                if volta && tc > REBROTA {
                    v.atual = v.cheia * 0.45;
                    ini.refaz(false);
                    a.fantasma = false;
                    x.estado = Estado::Levanta { t: 0.0 };
                    voz.write(Voz { qual: "madeira", onde: p, volume: 0.8 });
                }
                if x.broto() && tc > REBROTA * 0.4 {
                    cmd.entity(eu).despawn();
                }
            }
        }
        // o que queimou até o fim vira carvão de vez
        if m.resta <= 0.0 {
            m.arde = false;
            v.tira(999.0, Causa::Calor);
        }
        ini.atacando = matches!(x.estado, Estado::Chicote { .. }) && !x.broto();
        ini.caca = ini.vivo() && !matches!(x.estado, Estado::Plantado { .. }) && !ini.manso;
        if vira > 0.0 {
            x.frente = x.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra;
        t.rotation = Quat::from_rotation_y(x.frente.x.atan2(x.frente.z));
    }
}

fn monta(mut cmd: Commands, novos: Query<(Entity, &Raiz), Added<Raiz>>, f: Res<Formas>) {
    for (e, x) in &novos {
        let mut peca = |m: &Handle<Mesh>, pai: Entity| cmd.spawn((Mesh3d(m.clone()), MeshMaterial3d(f.mat.clone()), Transform::default(), Visibility::default(), ChildOf(pai))).id();
        let tronco = peca(&f.tronco, e);
        let copa = peca(&f.copa[x.cria() as usize], tronco);
        let olhos = peca(&f.olhos, tronco);
        let pernas = std::array::from_fn(|_| [peca(&f.perna[0], e), peca(&f.perna[1], e)]);
        let chicote = std::array::from_fn(|_| peca(&f.elo, e));
        cmd.entity(e).insert(Pecas { tronco, copa, olhos, pernas, chicote });
    }
}

fn mexe(tempo: Res<Time>, mut q: Query<(&mut Raiz, &Pecas, &Transform, &Andador, &Inimigo)>, mut ts: Query<(&mut Transform, &mut Visibility), Without<Raiz>>) {
    let dt = tempo.delta_secs();
    let s = tempo.elapsed_secs();
    for (mut x, pc, t, a, ini) in &mut q {
        let x = &mut *x;
        let k = x.tamanho;
        let caido = matches!(x.estado, Estado::Cai { .. });
        let deitado = matches!(x.estado, Estado::Plantado { .. });
        let quer = match x.estado {
            Estado::Plantado { .. } => 1.0,
            Estado::Aberto => 0.7,
            Estado::Cai { .. } => 1.4,
            _ => 0.0,
        };
        let funda = x.funda.vai(quer, 90.0, 13.0, dt);
        let vel = a.real.with_y(0.0);
        let v = vel.length();
        x.copa.vai(0.0, 160.0, 7.0, dt);
        let ciclo = 0.62 * k;
        x.fase = (x.fase + v * dt / ciclo).fract();
        let volta = t.rotation.inverse();
        let dentro = |p: Vec3| volta * (p - t.translation) / k;
        // o corpo pende para onde vai, e sacode a cada passo
        let pende = volta * vel / k * 0.05;
        let golpe = if let Estado::Chicote { t, .. } = x.estado { t } else { -1.0 };
        let arma = if golpe >= 0.0 { if golpe < CHICOTE.0 { -0.30 * (golpe / CHICOTE.0) } else { 0.34 * (1.0 - (golpe - CHICOTE.0) / (CHICOTE.2 - CHICOTE.0)) } } else { 0.0 };
        let y = -0.13 * funda.min(1.0) + 0.02 * (x.fase * TAU * 2.0).sin() * (v * 0.6).min(1.0);
        if let Ok((mut o, _)) = ts.get_mut(pc.tronco) {
            // caído, ele tomba para trás e racha
            let tomba = if caido { (funda / 1.4).clamp(0.0, 1.0) * -1.35 } else { 0.0 };
            o.translation = Vec3::new(ini.sacode.x, y + if caido { 0.06 } else { 0.0 }, ini.sacode.z);
            o.rotation = Quat::from_euler(EulerRot::XYZ, pende.z + arma + tomba, 0.05 * (s * 1.1 + t.translation.x).sin(), -pende.x + 0.05 * x.copa.x);
        }
        if let Ok((mut o, mut vis)) = ts.get_mut(pc.copa) {
            // rebrotando, a folha volta antes do resto
            let folha = if let Estado::Cai { t } = x.estado { (t / REBROTA - 0.55).max(0.0) * 1.2 } else { 1.0 };
            vis.set_if_neq(if folha > 0.02 { Visibility::Inherited } else { Visibility::Hidden });
            *o = Transform::from_xyz(0.0, 0.92, 0.0).with_scale(Vec3::splat(folha.max(0.01))).with_rotation(Quat::from_euler(EulerRot::XYZ, 0.10 * x.copa.x + 0.03 * (s * 1.7).sin(), 0.0, 0.03 * (s * 1.3 + t.translation.z).cos()));
        }
        if let Ok((_, mut vis)) = ts.get_mut(pc.olhos) {
            // de olho fechado, é só mais uma árvore
            vis.set_if_neq(if deitado || caido { Visibility::Hidden } else { Visibility::Inherited });
        }
        let abre = 0.50 + 0.16 * funda;
        let r = Ritmo { vel, ciclo, apoio: 0.62, chao: t.translation.y, folga: 0.10 * k, ajeita: 0.16, dt };
        for i in 0..PERNAS {
            let g = (i as f32 + 0.5) / PERNAS as f32 * TAU;
            let fora = Vec3::new(g.sin(), 0.0, g.cos());
            let casa = t.translation + t.rotation * fora * abre * k;
            let (onde, voo) = x.pernas[i].anda(casa, (x.fase + i as f32 * 0.4).fract(), v < 0.12, true, &r);
            let pe = dentro(onde) + Vec3::Y * 0.12 * (voo.abs() * std::f32::consts::PI).sin();
            let quadril = fora * 0.15 + Vec3::Y * (0.30 + y);
            let (j, fim) = joelho(quadril, pe, L, L, Vec3::Y + fora * 0.4);
            for (e, o) in pc.pernas[i].iter().zip([comprido(quadril, j, Vec3::X), comprido(j, fim, Vec3::X)]) {
                if let Ok((mut q, _)) = ts.get_mut(*e) {
                    *q = o;
                }
            }
        }
        // o chicote: enrola para trás enquanto arma, estica de uma vez, e volta para dentro
        let (mostra, estica) = match golpe {
            g if g < 0.0 || x.broto() => (false, 0.0),
            g if g < CHICOTE.0 => (true, 0.0),
            g if g < CHICOTE.1 => (true, ((g - CHICOTE.0) / 0.09).min(1.0)),
            g => (true, 1.0 - ((g - CHICOTE.1) / (CHICOTE.2 - CHICOTE.1)).min(1.0)),
        };
        let sobe = if golpe < CHICOTE.0 { (golpe / CHICOTE.0).clamp(0.0, 1.0) } else { 1.0 };
        let ponto = |u: f32| {
            let preso = Vec3::new(0.0, 0.62 + y, 0.10);
            let enrola = preso + Vec3::new(0.16 * (u * 5.0).sin(), 0.95 * u * sobe, -0.55 * u * u * sobe);
            let reto = preso + Vec3::new(0.05 * (u * 9.0 + s * 20.0).sin(), 0.10 * (u * 3.1).sin() - 0.25 * u, 2.95 * u);
            enrola.lerp(reto, estica)
        };
        for (i, e) in pc.chicote.iter().enumerate() {
            let Ok((mut o, mut vis)) = ts.get_mut(*e) else { continue };
            vis.set_if_neq(if mostra { Visibility::Inherited } else { Visibility::Hidden });
            if mostra {
                let (p, q) = (ponto(i as f32 / ELOS as f32), ponto((i + 1) as f32 / ELOS as f32));
                let fino = 1.15 - 0.80 * i as f32 / ELOS as f32;
                *o = comprido(p, q, Vec3::X).with_scale(Vec3::new(fino, p.distance(q), fino));
            }
        }
    }
}
