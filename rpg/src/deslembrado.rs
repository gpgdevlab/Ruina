//! Os Deslembrados: o que restou de alguém de quem ninguém falou mais. Falta um pedaço em cada um, e eles só estão ali enquanto
//! alguém olha.
//!
//! "Olhar" é estar virado para ele, perto e sem parede no meio. Olhado, ele aparece, anda devagar e hesita. Sem ninguém olhando, some
//! e vem depressa, pelas costas. O pó do chão conta: cada passo dele deixa pegada, visto ou não. Só que, quando some, às vezes deixa
//! também um rastro que não é de ninguém.
//!
//! Para não ficar rodando atrás deles há um jeito que não é regra daqui: o que está sujo aparece. Água, óleo, caldo, fogo: qualquer
//! coisa que cubra o corpo dele cobre no escuro também.
//!
//! Moram aqui ainda duas coisas que a imagem de Nhevar usa (`idolo.rs`): o `Vao`, um pedaço de chão que deixa de existir por uns
//! segundos, e a `Miragem`, uma imagem que anda, ergue a marreta e não pesa nada. Miragem não faz sombra.
use bevy::gltf::GltfMaterialName;
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::boneco::{Animador, Corpo};
use crate::camera::suave;
use crate::cena::DoAndar;
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo, Levou};
use crate::luta::{curva, Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::{Verde, PO};
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// anda por ali, sem querer nada
    Vaga { onde: Vec3, t: f32 },
    Caca,
    Bate { qual: usize, t: f32, valeu: bool },
    Recua { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Cai { t: f32 },
}

struct Batida {
    anim: &'static str,
    vel: f32,
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    cone: f32,
    dano: f32,
}

/// Uma estocada comprida e um giro. As duas começam devagar: quem ataca pelas costas tem que dar tempo de virar.
const BATIDAS: [Batida; 2] = [
    Batida { anim: "estoca", vel: 0.40, ativo: (0.58, 0.80), fim: 1.30, alcance: 2.2, cone: 0.70, dano: 13.0 },
    Batida { anim: "giro", vel: 0.62, ativo: (0.70, 1.05), fim: 1.60, alcance: 2.1, cone: -0.3, dano: 11.0 },
];

const VIDA: f32 = 54.0;
const ESCALA: f32 = 1.04;
/// quanto se precisa estar virado para ele
const OLHAR: f32 = 0.40;
const LONGE: f32 = 9.5;
/// quanto do que cabe nele precisa estar sujo para não sumir mais
const SUJO: f32 = 0.12;

#[derive(Component)]
pub struct Deslembrado {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::deslembrados`
    qual: usize,
    folga: f32,
    /// segundos desde que alguém o viu
    longe: f32,
    /// segundos seguidos debaixo do olhar
    visto: f32,
    /// segundos em que ele some mesmo com alguém olhando
    some: f32,
    /// segundos em que ele aparece mesmo sem ninguém olhar
    mostra: f32,
    aparece: bool,
    /// metros desde a última pegada, e de que pé é a próxima
    passo: (f32, f32),
    dado: Dado,
}

/// Uma pegada no pó.
#[derive(Component)]
struct Pegada(f32);
const DURA_PEGADA: f32 = 2.6;

/// Pegadas de ninguém: anda reto por um tempo e acaba.
#[derive(Component)]
struct Falso {
    dir: Vec3,
    t: f32,
    passo: (f32, f32),
}

/// Pede que um pedaço do chão deixe de existir.
#[derive(Message, Clone, Copy)]
pub struct Abre {
    pub onde: Vec3,
    pub raio: f32,
    pub dono: Entity,
    pub atraso: f32,
    pub dura: f32,
}

#[derive(Component)]
pub struct Vao {
    t: f32,
    raio: f32,
    dura: f32,
    dono: Entity,
    folga: f32,
    fundo: Entity,
}
/// quanto tempo o chão treme antes
const AVISO: f32 = 0.65;
/// vãos ao mesmo tempo no andar
const MUITOS: usize = 14;

/// Pede uma imagem que não é.
#[derive(Message, Clone, Copy)]
pub struct Engana {
    pub onde: Vec3,
    pub escala: f32,
}

#[derive(Component)]
pub struct Miragem {
    t: f32,
    frente: Vec3,
    /// no meio de um golpe: há quanto tempo
    bate: Option<f32>,
    folga: f32,
}

#[derive(Resource)]
struct Formas {
    ser: Handle<Ser>,
    chao: Handle<StandardMaterial>,
    breu: Handle<StandardMaterial>,
    pe: Handle<Mesh>,
    beira: Handle<Mesh>,
    fundo: Handle<Mesh>,
}

pub fn plugin(app: &mut App) {
    app.add_message::<Abre>()
        .add_message::<Engana>()
        .add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, abre, vao, miragem, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (veste, finge, pegadas).in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam, mas longe da briga.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, casa) in povo.deslembrados.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: VIDA * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(VIDA) };
        let mut ini = Inimigo::novo("deslembrado", "Deslembrado", 0.36, 1.85, Postura::nova(34.0, 3.0));
        ini.modo = "some quando você vira as costas".into();
        ini.refaz(caiu);
        let mut a = Andador::novo(0.32, 1.8, Camada::Corpo);
        a.fantasma = caiu;
        let corpo = Materia::nova(r.material("poeira"), 7.0, 1.5);
        let mut dado = Dado::novo(casa.x * 2.9 + casa.z, 950 + qual as u64);
        let g = dado.de(0.0, std::f32::consts::TAU);
        cmd.spawn((
            Deslembrado {
                estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Vaga { onde: *casa, t: 1.0 } },
                frente: Vec3::new(g.sin(), 0.0, g.cos()),
                casa: *casa,
                qual,
                folga: 1.0,
                longe: 9.0,
                visto: 0.0,
                some: 0.0,
                mostra: 0.0,
                aparece: true,
                passo: (0.0, 1.0),
                dado,
            },
            (Corpo { arquivo: "heroi.glb", escala: ESCALA }, Veste(crate::idolo::DE_PO)),
            Transform::from_translation(s.map_or(*casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: 0.35, meio: 0.95, no_chao: true }, a),
        ));
    }
}

impl Deslembrado {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        format!("{}{}", format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), if self.aparece { "" } else { "?" })
    }
}

/// Alguém virado para `frente`, em `de`, enxerga isto?
fn olha(frente: Vec3, de: Vec3, para: Vec3) -> bool {
    let d = (para - de).with_y(0.0);
    d.length() < LONGE && d.normalize_or(frente).dot(frente) > OLHAR
}

/// Soma o que andou e devolve onde pôr a pegada, quando for a hora.
fn pisa(passo: &mut (f32, f32), p: Vec3, andou: Vec3) -> Option<Transform> {
    passo.0 += andou.length();
    (passo.0 > 0.48).then(|| {
        *passo = (0.0, -passo.1);
        let dir = andou.normalize_or(Vec3::Z);
        Transform::from_translation(p.with_y(0.012) + dir.cross(Vec3::Y) * 0.11 * passo.1).with_rotation(Quat::from_rotation_y(dir.x.atan2(dir.z)))
    })
}

type Corpos<'a> = (Entity, &'a mut Deslembrado, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a Vida, &'a Materia, &'a mut Visibility);

#[allow(clippy::too_many_arguments)]
fn pensa(
    mut cmd: Commands,
    tempo: Res<Time>,
    (mapa, armas, formas): (Res<Mapa>, Res<Armas>, Option<Res<Formas>>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Deslembrado>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    let hp = ht.translation;
    for (eu, mut g, mut ini, mut t, mut a, v, m, mut vis) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
            voz.write(Voz { qual: "puf", onde: p, volume: 0.9 });
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            g.mostra = 1.6;
            g.some = 0.0;
            if !g.aparece {
                fato.write(Fato("achou:deslembrado".into()));
            }
            if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            } else if !ini.aberto() {
                let k = ini.abala();
                if k > 0.0 {
                    g.estado = Estado::Treme { t: 0.0, dura: 0.40 * k };
                }
            }
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let livre = mapa.passa(p, hp, 0.0);
        let olhado = hv.viva() && livre && olha(h.frente, hp, p);
        let sujo = m.arde || m.total() > m.cabe() * SUJO;
        g.folga -= dt;
        g.some -= dt;
        g.mostra -= dt;
        g.longe = if olhado { 0.0 } else { g.longe + dt };
        g.visto = if olhado { g.visto + dt } else { 0.0 };
        let preso = matches!(g.estado, Estado::Bate { .. } | Estado::Treme { .. } | Estado::Aberto { .. } | Estado::Cai { .. });
        let aparece = sujo || preso || g.mostra > 0.0 || g.longe < 0.35 && g.some <= 0.0;
        if aparece != g.aparece {
            g.aparece = aparece;
            faiscas.write(Faiscas { onde: p + Vec3::Y * 0.9, dir: Vec3::Y * 0.4, quantas: 7, forca: 1.4, brasa: 0.0 });
            if dist < 9.0 {
                voz.write(Voz { qual: "puf", onde: p, volume: 0.25 });
            }
            if !aparece && g.dado.chance(0.5) {
                let r = g.dado.de(0.0, std::f32::consts::TAU);
                cmd.spawn((Falso { dir: Vec3::new(r.sin(), 0.0, r.cos()), t: g.dado.de(1.2, 2.2), passo: (0.0, 1.0) }, Transform::from_translation(p), DoAndar));
            }
        }
        vis.set_if_neq(if aparece { Visibility::Inherited } else { Visibility::Hidden });
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        match g.estado {
            Estado::Vaga { onde, t: tv } => {
                let falta = (onde - p).with_y(0.0).length();
                if falta > 0.4 {
                    olhar = mapa.rumo(p, onde).normalize_or(g.frente);
                    anda = olhar * 0.9;
                    vira = 4.0;
                }
                g.estado = Estado::Vaga { onde, t: tv - dt };
                if tv < 0.0 {
                    let r = g.dado.de(0.0, std::f32::consts::TAU);
                    g.estado = Estado::Vaga { onde: mapa.resolve(g.casa + Vec3::new(r.sin(), 0.0, r.cos()) * g.dado.de(0.5, 3.0), 0.4), t: g.dado.de(2.0, 5.0) };
                }
                if std::mem::take(&mut ini.chamado) || hv.viva() && livre && dist < 7.5 {
                    g.estado = Estado::Caca;
                    g.folga = g.dado.de(0.8, 2.0);
                }
            }
            Estado::Caca if !hv.viva() || dist > 15.0 => g.estado = Estado::Vaga { onde: g.casa, t: 4.0 },
            Estado::Caca => {
                vira = 7.0;
                let pronto = g.folga <= 0.0 && dist < 1.95 && livre && fichas.0 < armas.modo().fichas;
                if aparece && !sujo && g.visto > 2.2 && dist < 6.0 {
                    // olhado demais: não está mais ali
                    g.some = 1.5;
                    let lado = dir.cross(Vec3::Y) * if g.dado.chance(0.5) { 1.0 } else { -1.0 };
                    t.translation = mapa.resolve(p + lado * g.dado.de(1.5, 2.5) - dir * g.dado.de(0.0, 1.5), 0.4);
                } else if pronto && (!olhado || g.visto > 0.8) {
                    fichas.0 += 1;
                    g.estado = Estado::Bate { qual: g.dado.chance(0.35) as usize, t: 0.0, valeu: false };
                } else if olhado && g.some <= 0.0 {
                    // debaixo do olhar, quase não sai do lugar
                    anda = if dist > 3.2 { mapa.rumo(p, hp).normalize_or(dir) * 1.3 } else { dir.cross(Vec3::Y) * if g.qual % 2 == 0 { 0.9 } else { -0.9 } - dir * if dist < 2.0 { 0.8 } else { 0.0 } };
                } else {
                    // para as costas dele, dando a volta
                    let costas = mapa.resolve(hp - h.frente * 1.5, 0.3);
                    let falta = costas - p;
                    if falta.with_y(0.0).length() > 0.3 {
                        olhar = mapa.rumo(p, costas).normalize_or(dir);
                        anda = olhar * 3.5;
                    }
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.7 {
                    vira = 4.5;
                    anda = dir * if dist > 1.5 { 1.2 } else { 0.0 };
                }
                if !valeu && tb < b.ativo.1 {
                    ini.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && g.frente.dot(dir) > b.cone && hv.viva() {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: p, forte: false };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - dir * 0.4 + Vec3::Y * 1.2, &mut impactos) == Recebeu::Aparou;
                }
                g.estado = if tb > b.fim { Estado::Recua { t: 0.0 } } else { Estado::Bate { qual, t: tb, valeu } };
                if aparado {
                    ini.empurra = -dir * 4.0;
                    let quebrou = ini.aparado(28.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 0.8 } };
                }
            }
            Estado::Recua { t: tr } => {
                vira = 4.0;
                anda = if dist < 3.6 { -dir * 2.0 } else { Vec3::ZERO };
                g.estado = Estado::Recua { t: tr + dt };
                if tr > 0.7 {
                    g.folga = g.dado.de(0.9, 1.9);
                    g.some = if g.dado.chance(0.5) { 1.3 } else { 0.0 };
                    g.estado = Estado::Caca;
                }
            }
            Estado::Treme { t: tt, dura } => g.estado = if tt > dura { Estado::Caca } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => g.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Recua { t: 0.0 } },
            Estado::Cai { t: tc } => {
                g.estado = Estado::Cai { t: tc + dt };
                // vira um montinho, e o montinho também acaba
                let k = ((tc - 0.4) / 1.4).clamp(0.0, 1.0);
                t.scale = Vec3::new(1.0 + 0.15 * k, 1.0 - 0.97 * k, 1.0 + 0.15 * k);
            }
        }
        ini.atacando = matches!(g.estado, Estado::Bate { .. });
        ini.caca = ini.vivo() && !matches!(g.estado, Estado::Vaga { .. });
        // quem não aparece não prende a mira nem mostra a vida. Mas está ali: golpe que chegar, chega
        ini.manso = !g.aparece;
        ini.sumido = !g.aparece;
        a.fantasma = !ini.vivo() || !g.aparece;
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
        if let (Some(onde), Some(f)) = (pisa(&mut g.passo, p, a.real.with_y(0.0) * dt), &formas) {
            cmd.spawn((Pegada(0.0), Mesh3d(f.pe.clone()), MeshMaterial3d(f.chao.clone()), onde, NotShadowCaster, DoAndar));
            if !g.aparece && dist < 8.0 {
                voz.write(Voz { qual: "passo", onde: p, volume: 0.30 });
            }
        }
    }
}

/// As pegadas somem devagar, e as de ninguém aparecem.
fn pegadas(mut cmd: Commands, tempo: Res<Time>, formas: Option<Res<Formas>>, mapa: Res<Mapa>, mut q: Query<(Entity, &mut Pegada, &mut Transform)>, mut falsos: Query<(Entity, &mut Falso, &mut Transform), Without<Pegada>>) {
    let dt = tempo.delta_secs();
    for (e, mut p, mut t) in &mut q {
        p.0 += dt;
        if p.0 > DURA_PEGADA {
            cmd.entity(e).despawn();
        } else if p.0 > DURA_PEGADA - 0.6 {
            t.scale = Vec3::splat((DURA_PEGADA - p.0) / 0.6);
        }
    }
    let Some(f) = formas else { return };
    for (e, mut x, mut t) in &mut falsos {
        x.t -= dt;
        let vai = x.dir * 2.4 * dt;
        let novo = t.translation + vai;
        if x.t < 0.0 || !mapa.anda(mapa.quadrado(novo)) {
            cmd.entity(e).despawn();
            continue;
        }
        t.translation = novo;
        if let Some(onde) = pisa(&mut x.passo, novo, vai) {
            cmd.spawn((Pegada(0.0), Mesh3d(f.pe.clone()), MeshMaterial3d(f.chao.clone()), onde, NotShadowCaster, DoAndar));
        }
    }
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut seres: ResMut<Assets<Ser>>) {
    let fosco = StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() };
    // rastro fundo: a sola e o calcanhar, mais escuros que o pó
    let pe = Verde::default().bola(Vec3::new(0.0, 0.0, 0.05), Vec3::new(0.085, 0.006, 0.125), "26242a").bola(Vec3::new(0.0, 0.0, -0.13), Vec3::new(0.062, 0.006, 0.062), "26242a");
    // a beira do que sumiu: lascas de chão que ainda não decidiram cair
    let mut beira = Verde::default();
    for i in 0..13 {
        let g = i as f32 / 13.0 * std::f32::consts::TAU;
        let r = Vec3::new(g.sin(), 0.0, g.cos());
        let k = 0.94 + 0.08 * (i % 3) as f32;
        beira = beira.cano(&[(r * k, 0.10), (r * (k - 0.02) + Vec3::Y * 0.05, 0.07)], 4, PO[i % 3]);
    }
    let fundo = Verde::default().cano(&[(Vec3::Y * 0.010, 0.0), (Vec3::Y * 0.010, 0.97), (Vec3::Y * 0.006, 0.97)], 13, "ffffff");
    cmd.insert_resource(Formas {
        ser: seres.add(crate::ser::pano(fosco.clone())),
        chao: mats.add(fosco),
        breu: mats.add(StandardMaterial { base_color: Color::BLACK, unlit: true, ..default() }),
        pe: malhas.add(pe.malha()),
        beira: malhas.add(beira.malha()),
        fundo: malhas.add(fundo.malha()),
    });
}

fn abre(mut cmd: Commands, formas: Res<Formas>, mapa: Res<Mapa>, mut pedidos: MessageReader<Abre>, ja: Query<&Vao>) {
    for (n, p) in pedidos.read().enumerate() {
        if ja.iter().count() + n >= MUITOS || !mapa.anda(mapa.quadrado(p.onde)) {
            continue;
        }
        let fundo = cmd.spawn((Mesh3d(formas.fundo.clone()), MeshMaterial3d(formas.breu.clone()), Transform::from_scale(Vec3::splat(0.01)), Visibility::Hidden, NotShadowCaster)).id();
        cmd.spawn((
            Vao { t: -p.atraso, raio: p.raio, dura: p.dura, dono: p.dono, folga: 0.0, fundo },
            Mesh3d(formas.beira.clone()),
            MeshMaterial3d(formas.ser.clone()),
            Transform::from_translation(p.onde.with_y(0.0)).with_scale(Vec3::splat(p.raio)),
            Visibility::Hidden,
            DoAndar,
        ))
        .add_child(fundo);
    }
}

/// O chão treme, some, e volta. Quem estiver em cima cai e é devolvido na beira: rolar por cima passa.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn vao(
    mut cmd: Commands,
    tempo: Res<Time>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), (Without<Vao>, Without<Inimigo>)>,
    mut q: Query<(Entity, &mut Vao, &mut Transform, &mut Visibility)>,
    mut fundos: Query<(&mut Transform, &mut Visibility), (Without<Vao>, Without<Heroi>, Without<Inimigo>)>,
    mut inimigos: Query<(Entity, &mut Inimigo, &Transform, &mut Vida), (Without<Heroi>, Without<Vao>)>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    for (e, mut v, mut t, mut vis) in &mut q {
        let antes = v.t;
        v.t += dt;
        v.folga -= dt;
        vis.set_if_neq(if v.t > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
        if v.t < AVISO {
            // treme cada vez mais
            let k = (v.t / AVISO).max(0.0);
            t.rotation = Quat::from_rotation_y((v.t * 60.0).sin() * 0.05 * k);
        }
        if antes < AVISO && v.t >= AVISO {
            voz.write(Voz { qual: "baque", onde: t.translation, volume: 0.6 });
        }
        let fim = AVISO + v.dura;
        let aberto = ((v.t - AVISO) / 0.12).clamp(0.0, 1.0) * ((fim - v.t) / 0.35).clamp(0.0, 1.0);
        if let Ok((mut f, mut fv)) = fundos.get_mut(v.fundo) {
            f.scale = Vec3::new(aberto.max(0.01), 1.0, aberto.max(0.01));
            fv.set_if_neq(if aberto > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
        }
        if aberto > 0.8 && v.folga <= 0.0 {
            let dentro = |p: Vec3| {
                let d = (p - t.translation).with_y(0.0);
                (d.length() < v.raio * 0.80).then(|| d.normalize_or(Vec3::Z))
            };
            let mut caiu = false;
            if let Some(dir) = dentro(ht.translation).filter(|_| hv.viva()) {
                let golpe = Ataque { dano: 10.0, dir, de: t.translation, forte: true };
                caiu |= !matches!(bate_no_heroi(&mut h, &mut hv, &golpe, v.dono, ht.translation + Vec3::Y * 0.5, &mut impactos), Recebeu::Triz | Recebeu::Escapou);
            }
            for (x, mut i, it, mut iv) in inimigos.iter_mut().filter(|x| x.0 != v.dono && x.1.vivo()) {
                let Some(dir) = dentro(it.translation) else { continue };
                iv.tira(16.0, Causa::Golpe);
                let quebrou = i.postura.bate(26.0);
                i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 5.0 });
                i.empurra = dir * 5.0;
                caiu = true;
                fato.write(Fato("caiu_no_vao:alguem".into()));
                _ = x;
            }
            if caiu {
                v.folga = 0.7;
            }
        }
        if v.t > fim {
            cmd.entity(e).despawn();
        }
    }
}

/// Anda até você, ergue a marreta e nada acontece. Um golpe desmancha, e o tempo também.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn miragem(mut cmd: Commands, tempo: Res<Time>, mapa: Res<Mapa>, heroi: Single<(Entity, &Transform), (With<Heroi>, Without<Miragem>)>, mut pedidos: MessageReader<Engana>, mut golpes: MessageReader<Pancada>, mut q: Query<(Entity, &mut Miragem, &mut Transform, Option<&mut Animador>)>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>) {
    let dt = tempo.delta_secs();
    for p in pedidos.read() {
        cmd.spawn((
            Miragem { t: 0.0, frente: Vec3::Z, bate: None, folga: 0.8 },
            (Corpo { arquivo: "idolo.glb", escala: p.escala }, Veste(crate::idolo::NHEVAR)),
            Transform::from_translation(mapa.resolve(p.onde, 0.4)),
            Visibility::default(),
            DoAndar,
        ));
    }
    let (eu, ht) = *heroi;
    let golpes: Vec<Pancada> = golpes.read().filter(|g| g.de == eu).copied().collect();
    for (e, mut m, mut t, anim) in &mut q {
        m.t += dt;
        m.folga -= dt;
        let d = (ht.translation - t.translation).with_y(0.0);
        let dir = d.normalize_or(m.frente);
        if m.t > 14.0 || golpes.iter().any(|g| g.onde.with_y(0.0).distance(t.translation) < g.raio) {
            voz.write(Voz { qual: "puf", onde: t.translation, volume: 0.8 });
            faiscas.write(Faiscas { onde: t.translation + Vec3::Y * 1.3, dir: Vec3::Y * 0.5, quantas: 24, forca: 2.6, brasa: 0.0 });
            cmd.entity(e).despawn();
            continue;
        }
        let k = 1.0 - (-4.0 * dt).exp();
        m.frente = m.frente.lerp(dir, if m.bate.is_some_and(|b| b > 0.7) { 0.0 } else { k }).normalize_or(dir);
        t.rotation = Quat::from_rotation_y(m.frente.x.atan2(m.frente.z));
        let mut v = 0.0;
        m.bate = m.bate.map(|b| b + dt).filter(|b| *b < 2.0);
        if m.bate.is_none() {
            if d.length() < 2.1 && m.folga <= 0.0 {
                m.bate = Some(0.0);
                m.folga = 2.9;
            } else if d.length() > 1.8 {
                v = 1.7;
                let vai = mapa.rumo(t.translation, ht.translation).normalize_or(dir) * v * dt;
                t.translation = mapa.resolve(t.translation + vai, 0.4);
            }
        }
        let Some(mut a) = anim else { continue };
        match m.bate {
            Some(b) => {
                if a.atual != "pesado" {
                    a.toca("pesado", 0.14, 0.85, false);
                }
                a.ponto(0.85 * curva(b, 0.98, 1.22, 2.0));
            }
            None if v > 0.0 => a.anda(v, 0.0, 1.1, 0.3, dt),
            None => a.toca("parado", 0.35, 0.8, true),
        }
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Deslembrado, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        match g.estado {
            Estado::Bate { qual, t, .. } => {
                let b = &BATIDAS[qual];
                if t < 0.05 && a.atual != b.anim {
                    a.toca(b.anim, 0.10, b.vel, false);
                }
                a.ponto(b.vel * curva(t, b.ativo.0, b.ativo.1, b.fim));
            }
            Estado::Treme { t, .. } if t < 0.03 => a.toca("apanha", 0.05, 1.0, false),
            Estado::Treme { .. } => {}
            Estado::Aberto { t } if t < 0.05 && a.atual != "apanha" => a.toca("apanha", 0.10, 0.4, false),
            Estado::Aberto { .. } => {}
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.4, false);
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            _ if v > 0.25 => {
                let rumo = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z)).inverse() * anda.real;
                a.anda(v, rumo.x.atan2(rumo.z), ESCALA, 0.2, tempo.delta_secs());
            }
            Estado::Caca | Estado::Recua { .. } => a.toca("guarda", 0.2, 0.9, true),
            _ => a.toca("parado", 0.35, 0.7, true),
        }
    }
}

/// O que falta em cada um. A cabeça, sempre: no lugar dela há um aro que não fecha.
fn veste(mut cmd: Commands, novos: Query<(Entity, &Deslembrado, &Animador), Added<Animador>>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (e, g, a) in &novos {
        let mut d = Dado::novo(g.qual as f32 + g.casa.z, 93);
        let falta: &[&str] = [&["maos"][..], &["sarja", "couro", "couro_escuro", "borracha"], &["malha", "lenco"]][(g.qual + (d.f() * 3.0) as usize) % 3];
        for f in filhos.iter_descendants(e) {
            if materiais.get(f).is_ok_and(|n| ["cabeca", "cabelo", "olho", "pelo", "casco", "latao"].contains(&n.0.as_str()) || falta.contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
        }
        let mut poe = |osso: &str, solto: bool, v: Verde| {
            let onde = if solto { a.osso(osso).map(|o| (o, Transform::default())) } else { a.prende(osso, Transform::IDENTITY) };
            if let Some((o, t)) = onde {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.ser.clone()), t, ChildOf(o)));
            }
        };
        let em = Vec3::new;
        // o aro, com o vão de um lado
        let c = em(0.0, 1.80, 0.0);
        let abre = d.de(0.5, 1.1);
        let vira = d.de(-0.8, 0.8);
        let aro: Vec<(Vec3, f32)> = (0..=12).map(|k| {
            let g = vira + abre * 0.5 + k as f32 / 12.0 * (std::f32::consts::TAU - abre);
            (c + em(g.sin(), g.cos(), 0.0) * 0.135, 0.026)
        }).collect();
        let mut cabeca = Verde::default().cano(&aro, 5, "d6cfd8");
        // farelo parado no ar, onde seria o rosto
        for k in 0..4 {
            let g = k as f32 * 1.9 + vira;
            cabeca = cabeca.bola(c + em(g.sin() * 0.055, g.cos() * 0.06, 0.02 * k as f32), Vec3::splat(0.014 + 0.005 * (k % 2) as f32), PO[k % 3]);
        }
        poe("head", false, cabeca);
        // um pano por cima do que ainda há, rasgado embaixo
        let mut pano = Verde::default().cano(&[(em(0.0, 1.58, 0.0), 0.085), (em(0.0, 1.52, 0.0), 0.190), (em(0.0, 1.32, 0.0), 0.225)], 9, PO[1]);
        for k in 0..8 {
            let g = (k as f32 + d.de(0.2, 0.8)) / 8.0 * std::f32::consts::TAU;
            let r = em(g.sin(), 0.0, g.cos());
            let y = d.de(0.80, 1.18);
            pano = pano.cano(&[(r * 0.20 + Vec3::Y * 1.36, 0.070), (r * 0.235 + Vec3::Y * (y + 0.12), 0.060), (r * 0.25 + Vec3::Y * y, 0.0)], 4, PO[k % 3]);
        }
        poe("spine_03", false, pano);
        let fio = |z: f32| em(-0.031, 0.12, z);
        poe("hand_r", true, Verde::default().cano(&[(fio(-0.30), 0.014), (fio(0.72), 0.014)], 4, "4a464e").cano(&[(fio(0.70), 0.034), (fio(0.86), 0.044), (fio(1.14), 0.0)], 4, "d6cfd8"));
    }
}

/// A miragem é igual à imagem em tudo, menos na sombra.
fn finge(mut cmd: Commands, novas: Query<(Entity, &Animador), (With<Miragem>, Added<Animador>)>, nomes: Query<&Name>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>, malhas_de: Query<(), With<Mesh3d>>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (e, a) in &novas {
        for f in filhos.iter_descendants(e) {
            if nomes.get(f).is_ok_and(|n| n.starts_with("rosto")) || materiais.get(f).is_ok_and(|n| ["vela", "cera", "promessa"].contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
            if malhas_de.contains(f) {
                cmd.entity(f).insert(NotShadowCaster);
            }
        }
        crate::idolo::nhevar(0, &mut |osso: &str, v: Verde| {
            if let Some((o, t)) = a.prende(osso, Transform::IDENTITY) {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.ser.clone()), t, ChildOf(o), NotShadowCaster));
            }
        });
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn ataque_pelas_costas_avisa_mais() {
        assert!(BATIDAS.iter().all(|b| b.ativo.0 >= 0.55 && b.ativo.1 > b.ativo.0 && b.fim > b.ativo.1));
    }

    #[test]
    fn so_se_ve_o_que_esta_na_frente() {
        assert!(olha(Vec3::X, Vec3::ZERO, Vec3::X * 4.0));
        assert!(olha(Vec3::X, Vec3::ZERO, Vec3::new(3.0, 0.0, 3.0)));
        assert!(!olha(Vec3::X, Vec3::ZERO, Vec3::NEG_X * 2.0));
        assert!(!olha(Vec3::X, Vec3::ZERO, Vec3::X * 12.0));
    }

    #[test]
    fn pegada_a_cada_passo_um_pe_de_cada_vez() {
        let mut passo = (0.0, 1.0);
        let v: Vec<f32> = (0..100).filter_map(|i| pisa(&mut passo, Vec3::Z * i as f32 * 0.05, Vec3::Z * 0.05)).map(|t| t.translation.x).collect();
        assert!((8..=11).contains(&v.len()), "{}", v.len());
        assert!(v.windows(2).all(|w| w[0] * w[1] < 0.0));
    }
}
