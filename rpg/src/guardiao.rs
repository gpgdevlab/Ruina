//! Os Guardiões de Sal: avós de Ossara que ficaram de pé tempo demais. Parado, um deles é estátua, e estátua não faz mal a ninguém.
//!
//! O que eles castigam é a pressa. Quem corre ou rola perto deles, acorda-os; quem bate depressa no escudo leva de volta. Para
//! passar pela guarda há quatro jeitos, e nenhum é regra especial daqui: golpe forte, pelas costas, esperar o golpe dele, ou água
//! (o corpo é da matéria "sal", que a água desfaz, e escudo molhado não segura nada).
//!
//! O golpe deles continua depois do golpe: onde a clava cai nasce `Sal`, que fica ali cortando quem pisa até alguém quebrar ou molhar.
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::boneco::{Animador, Corpo};
use crate::camera::suave;
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{curva, Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{Chao, Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::{Verde, SAL};
use crate::vida::Vida;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Estatua,
    Acorda { t: f32 },
    /// vai até você, ou espera com o escudo na frente
    Guarda,
    Bate { qual: usize, t: f32, valeu: bool },
    /// a clava pesa: depois de cada golpe, um instante sem guarda
    Exposto { t: f32, dura: f32 },
    Aberto { t: f32 },
    /// ninguém mais para vigiar: volta para o lugar dele
    Volta { t: f32 },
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
    forte: bool,
}

/// De cima, em volta, e a devolução do escudo.
const BATIDAS: [Batida; 3] = [
    Batida { anim: "pesado", vel: 0.65, ativo: (1.15, 1.45), fim: 2.2, alcance: 2.5, cone: 0.6, dano: 20.0, forte: true },
    Batida { anim: "giro", vel: 0.44, ativo: (0.92, 1.42), fim: 2.0, alcance: 2.5, cone: -0.2, dano: 14.0, forte: false },
    Batida { anim: "sopapo", vel: 1.0, ativo: (0.38, 0.60), fim: 1.05, alcance: 2.0, cone: 0.4, dano: 10.0, forte: true },
];
const DEVOLVE: usize = 2;

const VIDA: f32 = 125.0;
const ESCALA: f32 = 1.30;
/// a partir desta velocidade, você está com pressa. Trotar passa; correr e rolar, não
const PRESSA: f32 = 6.0;
const OUVE: f32 = 3.6;
/// golpes no escudo até ele devolver
const PACIENCIA: f32 = 2.0;
/// quanto do que cabe nele precisa ser água para o escudo ceder
const MOLE: f32 = 0.25;
/// em que pose cada um ficou: (movimento, ponto)
const POSES: [(&str, f32); 3] = [("defende", 0.43), ("reza", 1.6), ("guarda", 0.4)];

#[derive(Component)]
pub struct Guardiao {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::guardioes`
    qual: usize,
    /// segundos até o próximo golpe
    folga: f32,
    /// golpes seguidos no escudo: cada um some em pouco mais de um segundo
    pressa: f32,
    dado: Dado,
}

/// Pede sal no chão.
#[derive(Message, Clone, Copy)]
pub struct Cresce {
    pub onde: Vec3,
    pub raio: f32,
    pub dono: Entity,
    /// segundos até começar a sair
    pub atraso: f32,
    pub dura: f32,
}

/// Um canteiro de cristais: o chão branqueia, eles saem, e ficam.
#[derive(Component)]
pub struct Sal {
    t: f32,
    raio: f32,
    dura: f32,
    dono: Entity,
    /// segundos até poder cortar de novo
    folga: f32,
    ponta: Entity,
}

/// quanto tempo o chão fica branco antes
const AVISO: f32 = 0.55;
const CORTE: f32 = 7.0;
/// canteiros ao mesmo tempo no andar
const MUITOS: usize = 24;

#[derive(Resource)]
struct Formas {
    mat: Handle<Ser>,
    chao: Handle<Mesh>,
    pontas: [Handle<Mesh>; 3],
}

pub fn plugin(app: &mut App) {
    app.add_message::<Cresce>()
        .add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, brota, sal, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, veste.in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam, mas sempre como estátua.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, casa) in povo.guardioes.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: VIDA * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(VIDA) };
        let mut ini = Inimigo::novo("guardiao", "Guardião de Sal", 0.48, 2.3, Postura::nova(80.0, 4.0));
        ini.modo = "devolve golpe apressado".into();
        ini.refaz(caiu);
        ini.manso = true;
        let mut a = Andador::novo(0.46, 2.2, Camada::Corpo);
        a.fantasma = caiu;
        let corpo = Materia::nova(r.material("sal"), 16.0, 1.4);
        let onde = s.map_or(*casa, |s| s.onde.into());
        cmd.spawn((
            Guardiao { estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Estatua }, frente: Vec3::Z, casa: *casa, qual, folga: 0.0, pressa: 0.0, dado: Dado::novo(casa.x * 2.9 + casa.z, 700 + qual as u64) },
            (Corpo { arquivo: "heroi.glb", escala: ESCALA }, Veste(crate::idolo::DE_SAL)),
            Transform::from_translation(onde),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: 0.46, meio: 1.1, no_chao: true }, a),
        ));
    }
}

impl Guardiao {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or("").into()
    }
}

type Corpos<'a> = (Entity, &'a mut Guardiao, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a Materia);

#[allow(clippy::too_many_arguments)]
fn pensa(
    tempo: Res<Time>,
    (mapa, regras, armas): (Res<Mapa>, Res<Regras>, Res<Armas>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida, &Andador), Without<Guardiao>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut cresce: MessageWriter<Cresce>,
    mut pancadas: MessageWriter<Pancada>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv, ha) = heroi.into_inner();
    let hp = ht.translation;
    let agua = regras.sub("agua");
    for (eu, mut g, mut ini, mut t, mut a, v, m) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        let po = |n: u32| Faiscas { onde: p + Vec3::Y * 1.0, dir: Vec3::Y * 0.6, quantas: n, forca: 2.4, brasa: 0.0 };
        if !v.viva() && ini.vivo() {
            // desmancha, e o que ele era fica no chão
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
            voz.write(Voz { qual: "barro", onde: p, volume: 1.3 });
            faiscas.write(po(40));
            cresce.write(Cresce { onde: p, raio: 0.8, dono: eu, atraso: 0.4, dura: 12.0 });
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let vejo = hv.viva() && dist < 12.0 && mapa.passa(p, hp, 0.0);
        let mole = m.cobre[agua] > m.cabe() * MOLE;
        g.folga -= dt;
        g.pressa = (g.pressa - dt * 0.8).max(0.0);
        let dorme = matches!(g.estado, Estado::Estatua | Estado::Volta { .. });
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if g.estado == Estado::Estatua {
                // bateram num avô que estava quieto: quem mora aqui viu
                fato.write(Fato("feriu:guardiao".into()));
            }
            if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            } else if dorme {
                g.estado = Estado::Acorda { t: 0.0 };
            } else if l.travou && l.forte {
                // o pesado leva o escudo para o lado
                g.pressa = 0.0;
                g.estado = Estado::Exposto { t: 0.0, dura: 1.0 };
            } else if l.travou {
                g.pressa += 1.0;
                if g.pressa >= PACIENCIA && g.estado == Estado::Guarda {
                    g.pressa = 0.0;
                    g.estado = Estado::Bate { qual: DEVOLVE, t: 0.0, valeu: false };
                }
            }
        }
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        match g.estado {
            Estado::Estatua => {
                let correu = vejo && dist < OUVE && ha.real.with_y(0.0).length() > PRESSA;
                if std::mem::take(&mut ini.chamado) || correu || mole || v.ferido < 0.1 {
                    g.estado = Estado::Acorda { t: 0.0 };
                }
            }
            Estado::Acorda { t: ta } => {
                if ta == 0.0 {
                    voz.write(Voz { qual: "barro", onde: p, volume: 1.0 });
                    faiscas.write(po(26));
                    fato.write(Fato("acordou:guardiao".into()));
                }
                vira = 1.5;
                g.estado = Estado::Acorda { t: ta + dt };
                if ta > 0.9 {
                    g.folga = 0.6;
                    g.estado = Estado::Guarda;
                }
            }
            Estado::Guarda => {
                // vira devagar: dar a volta nele é um dos jeitos
                vira = 2.1;
                if !hv.viva() || dist > 13.0 {
                    g.estado = Estado::Volta { t: 0.0 };
                } else if vejo && dist < 2.4 && g.folga <= 0.0 && g.frente.dot(dir) > 0.5 && fichas.0 < armas.modo().fichas {
                    fichas.0 += 1;
                    g.estado = Estado::Bate { qual: g.dado.chance(0.4) as usize, t: 0.0, valeu: false };
                } else if dist > 1.9 || !vejo {
                    let rumo = mapa.rumo(p, hp).normalize_or(dir);
                    olhar = rumo;
                    anda = rumo * if dist < 3.5 { 0.9 } else { 1.5 };
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.7 {
                    vira = 2.6;
                    anda = dir * if dist > 1.7 { 0.8 } else { 0.0 };
                }
                if !valeu && tb < b.ativo.1 {
                    ini.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && g.frente.dot(dir) > b.cone && vejo {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: p, forte: b.forte };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - dir * 0.4 + Vec3::Y * 1.2, &mut impactos) == Recebeu::Aparou;
                }
                let chega = b.ativo.0 + 0.10;
                if qual == 0 && tb - dt < chega && tb >= chega && !aparado {
                    voz.write(Voz { qual: "martelo", onde: p, volume: 0.8 });
                    pancadas.write(Pancada { onde: p + g.frente * 1.6 + Vec3::Y * 0.2, raio: 1.3, impulso: g.frente * 3.0 + Vec3::Y * 3.0, de: eu });
                    for j in 0..3 {
                        let onde = p + g.frente * (1.7 + 1.05 * j as f32);
                        if mapa.passa(p, onde, 0.2) {
                            cresce.write(Cresce { onde, raio: 0.62, dono: eu, atraso: 0.12 * j as f32, dura: 7.0 });
                        }
                    }
                }
                if qual == 1 && tb - dt < b.ativo.1 && tb >= b.ativo.1 {
                    // o que a clava varreu cai em volta
                    for j in 0..3 {
                        let onde = p + Quat::from_rotation_y((j as f32 - 1.0) * 1.1) * g.frente * 2.3;
                        if mapa.passa(p, onde, 0.2) {
                            cresce.write(Cresce { onde, raio: 0.45, dono: eu, atraso: 0.1 * j as f32, dura: 5.0 });
                        }
                    }
                }
                g.estado = Estado::Bate { qual, t: tb, valeu };
                if tb > b.fim {
                    g.folga = g.dado.de(1.3, 2.4);
                    g.estado = Estado::Exposto { t: 0.0, dura: if qual == DEVOLVE { 0.2 } else { 0.8 } };
                }
                if aparado {
                    ini.empurra = -dir * 2.0;
                    let quebrou = ini.aparado(36.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Exposto { t: 0.0, dura: 1.3 } };
                }
            }
            Estado::Exposto { t: te, dura } => g.estado = if te > dura { Estado::Guarda } else { Estado::Exposto { t: te + dt, dura } },
            Estado::Aberto { t: ta } => g.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Guarda },
            Estado::Volta { t: tv } => {
                let falta = (g.casa - p).with_y(0.0);
                olhar = if falta.length() > 0.3 { mapa.rumo(p, g.casa).normalize_or(g.frente) } else { Vec3::Z };
                vira = 3.0;
                anda = if falta.length() > 0.3 { olhar * 1.5 } else { Vec3::ZERO };
                g.estado = Estado::Volta { t: tv + dt };
                if vejo && dist < 6.0 {
                    g.estado = Estado::Guarda;
                } else if falta.length() <= 0.3 && g.frente.dot(Vec3::Z) > 0.98 || tv > 40.0 {
                    g.estado = Estado::Estatua;
                }
            }
            Estado::Cai { t: tc } => {
                g.estado = Estado::Cai { t: tc + dt };
                // o monte de sal que sobra
                let k = ((tc - 0.25) / 0.7).clamp(0.0, 1.0);
                t.scale = Vec3::new(1.0 + 0.15 * k, 1.0 - 0.72 * k, 1.0 + 0.15 * k);
            }
        }
        if mole && ini.vivo() && g.dado.chance(dt * 6.0) {
            faiscas.write(po(2));
        }
        ini.escudo = (g.estado == Estado::Guarda && !mole).then_some(g.frente);
        ini.atacando = matches!(g.estado, Estado::Bate { .. });
        ini.manso = matches!(g.estado, Estado::Estatua);
        ini.caca = ini.vivo() && !matches!(g.estado, Estado::Estatua | Estado::Volta { .. });
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra * 0.4;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<Ser>>) {
    // o chão que branqueia, e três canteiros diferentes. Tudo com raio 1
    let mut chao = Verde::default().bola(Vec3::ZERO, Vec3::new(0.86, 0.025, 0.86), SAL[0]);
    for i in 0..9 {
        let g = i as f32 * 0.7;
        let r = Vec3::new(g.cos(), 0.0, g.sin());
        chao = chao.cano(&[(r * 0.3 + Vec3::Y * 0.02, 0.05), (r * (0.92 + 0.12 * (i % 3) as f32) + Vec3::Y * 0.015, 0.01)], 4, SAL[1]);
    }
    let pontas = std::array::from_fn(|n| {
        let mut d = Dado::novo(n as f32 + 0.5, 71);
        let mut v = Verde::default();
        for i in 0..11 {
            let g = i as f32 * 2.4;
            let r = Vec3::new(g.cos(), 0.0, g.sin()) * (i as f32 / 11.0).sqrt() * 0.86;
            let alto = d.de(0.45, 0.95) * (1.15 - r.length() * 0.6);
            let grosso = 0.10 + 0.05 * alto;
            v = v.cano(&[(r - Vec3::Y * 0.05, grosso), (r * 1.10 + Vec3::Y * alto * 0.7, grosso * 0.8), (r * 1.20 + Vec3::Y * alto, 0.0)], 4, d.um(&SAL));
        }
        malhas.add(v.malha())
    });
    cmd.insert_resource(Formas { mat: mats.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.7, reflectance: 0.2, ..default() })), chao: malhas.add(chao.malha()), pontas });
}

fn brota(mut cmd: Commands, formas: Res<Formas>, mapa: Res<Mapa>, mut pedidos: MessageReader<Cresce>, q: Query<&Sal>) {
    let mut ja = q.iter().count();
    for c in pedidos.read() {
        if ja >= MUITOS {
            return;
        }
        ja += 1;
        let onde = mapa.resolve(c.onde, 0.2).with_y(0.0);
        let peca = |m: &Handle<Mesh>| (Mesh3d(m.clone()), MeshMaterial3d(formas.mat.clone()));
        let ponta = cmd.spawn((peca(&formas.pontas[ja % 3]), Transform::from_scale(Vec3::splat(0.01)), Visibility::Hidden)).id();
        cmd.spawn((Sal { t: -c.atraso, raio: c.raio, dura: c.dura, dono: c.dono, folga: 0.0, ponta }, Transform::from_translation(onde).with_scale(Vec3::splat(c.raio)).with_rotation(Quat::from_rotation_y(onde.x * 7.0 + onde.z)), Visibility::Hidden)).with_child(peca(&formas.chao)).add_child(ponta);
    }
}

/// O sal sai, corta, e continua cortando. Um golpe quebra; água desmancha.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn sal(mut cmd: Commands, tempo: Res<Time>, (regras, chao): (Res<Regras>, Res<Chao>), heroi: Single<(Entity, &mut Heroi, &Transform, &mut Vida), Without<Sal>>, mut q: Query<(Entity, &mut Sal, &mut Transform, &mut Visibility), Without<Heroi>>, mut pontas: Query<(&mut Transform, &mut Visibility), (Without<Sal>, Without<Heroi>)>, mut golpes: MessageReader<Pancada>, mut impactos: MessageWriter<Impacto>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>) {
    let (ele, mut h, ht, mut hv) = heroi.into_inner();
    let golpes: Vec<Pancada> = golpes.read().filter(|g| g.de == ele).copied().collect();
    let agua = regras.sub("agua");
    let dt = tempo.delta_secs();
    for (e, mut s, mut t, mut vis) in &mut q {
        let antes = s.t;
        s.t += dt;
        s.folga -= dt;
        let p = t.translation;
        let fim = AVISO + s.dura;
        vis.set_if_neq(if s.t > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
        let fora = s.t > AVISO && s.t < fim;
        if antes < AVISO && s.t >= AVISO {
            voz.write(Voz { qual: "vidro", onde: p, volume: 0.35 });
        }
        if fora {
            let quebra = golpes.iter().any(|g| g.onde.with_y(0.0).distance(p) < g.raio + s.raio * 0.6);
            let molhado = chao.em(p).is_some_and(|i| chao.cel[i].cobre[agua] > 0.10 * chao.lado * chao.lado);
            if quebra || molhado {
                s.t = fim;
                voz.write(Voz { qual: if quebra { "vidro" } else { "vapor" }, onde: p, volume: 0.6 });
                faiscas.write(Faiscas { onde: p + Vec3::Y * 0.3, dir: Vec3::Y * 0.7, quantas: 14, forca: 3.0, brasa: 0.0 });
            }
            let d = (ht.translation - p).with_y(0.0);
            if s.folga <= 0.0 && d.length() < s.raio + 0.12 && hv.viva() && !quebra {
                s.folga = 1.1;
                let golpe = Ataque { dano: CORTE, dir: d.normalize_or(Vec3::Z), de: p, forte: false };
                bate_no_heroi(&mut h, &mut hv, &golpe, s.dono, ht.translation + Vec3::Y * 0.5, &mut impactos);
            }
        }
        let some = 1.0 - ((s.t - fim) / 0.35).clamp(0.0, 1.0);
        t.scale = Vec3::splat(s.raio * (s.t / AVISO).clamp(0.05, 1.0)) * Vec3::new(1.0, some.max(0.02), 1.0);
        if let Ok((mut x, mut v)) = pontas.get_mut(s.ponta) {
            let k = ((s.t - AVISO) / 0.09).clamp(0.0, 1.0);
            v.set_if_neq(if k > 0.0 && some > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
            x.scale = Vec3::new(1.0, k.max(0.01), 1.0);
        }
        if s.t > fim + 0.35 {
            cmd.entity(e).despawn();
        }
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Guardiao, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        match g.estado {
            Estado::Estatua => {
                let (nome, ponto) = POSES[g.qual % POSES.len()];
                a.toca(nome, 0.5, 1.0, false);
                a.ponto(ponto);
            }
            Estado::Acorda { t } if t < 0.05 => a.toca("defende", 0.7, 0.4, false),
            Estado::Acorda { .. } => {}
            Estado::Bate { qual, t, .. } => {
                let b = &BATIDAS[qual];
                if t < 0.05 && a.atual != b.anim {
                    a.toca(b.anim, 0.14, b.vel, false);
                }
                a.ponto(b.vel * curva(t, b.ativo.0, b.ativo.1, b.fim));
            }
            Estado::Exposto { .. } => a.toca("guarda", 0.30, 0.7, true),
            Estado::Aberto { t } if t < 0.05 && a.atual != "apanha" => a.toca("apanha", 0.10, 0.4, false),
            Estado::Aberto { .. } => {}
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.3, false);
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            _ if v > 0.35 => {
                let rumo = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z)).inverse() * anda.real;
                a.anda(v, rumo.x.atan2(rumo.z), ESCALA, 0.3, tempo.delta_secs());
            }
            _ => {
                a.toca("defende", 0.25, 1.0, false);
            }
        }
    }
}

/// O que faz deles pedra: elmo de concha, escudo de laje, clava de onda petrificada e o sal que cresceu em cima.
fn veste(mut cmd: Commands, novos: Query<(&Guardiao, &Animador), Added<Animador>>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (g, a) in &novos {
        let mut d = Dado::novo(g.qual as f32 + g.casa.x, 72);
        let mut poe = |osso: &str, solto: bool, v: Verde| {
            let onde = if solto { a.osso(osso).map(|o| (o, Transform::default())) } else { a.prende(osso, Transform::IDENTITY) };
            if let Some((o, t)) = onde {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.mat.clone()), t, ChildOf(o)));
            }
        };
        let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.01), r);
        // elmo: copa, aba, e uma crista em leque, como concha
        let mut elmo = Verde::default().cano(&[aqui(1.70, 0.150), aqui(1.80, 0.148), aqui(1.92, 0.090), aqui(1.95, 0.0)], 9, PEDRA[1]).cano(&[aqui(1.755, 0.150), aqui(1.735, 0.185)], 9, BRONZE);
        for i in 0..5 {
            let u = (i as f32 - 2.0) * 0.42;
            elmo = elmo.cano(&[(Vec3::new(0.0, 1.88, -0.02), 0.030), (Vec3::new(u.sin() * 0.26, 1.90 + u.cos() * 0.24, -0.05), 0.040), (Vec3::new(u.sin() * 0.31, 1.90 + u.cos() * 0.30, -0.05), 0.0)], 4, if i % 2 == 0 { BRONZE } else { SAL[1] });
        }
        // o rosto é só sombra, com dois pontos claros
        elmo = elmo.bola(Vec3::new(0.0, 1.69, 0.095), Vec3::new(0.085, 0.075, 0.05), "120e10");
        for x in [-0.035, 0.035] {
            elmo = elmo.bola(Vec3::new(x, 1.70, 0.145), Vec3::splat(0.014), SAL[1]);
        }
        poe("head", false, elmo);
        // ombros de laje, com sal por cima
        let mut peito = Verde::default().cano(&[aqui(1.22, 0.19), aqui(1.45, 0.225), aqui(1.56, 0.12)], 8, PEDRA[0]);
        for x in [-1.0, 1.0] {
            peito = peito.bola(Vec3::new(x * 0.25, 1.52, 0.0), Vec3::new(0.15, 0.10, 0.15), PEDRA[1]);
            for i in 0..4 {
                let g = i as f32 * 1.6 + d.de(0.0, 1.0);
                let r = Vec3::new(x * 0.25 + g.cos() * 0.08, 1.57, g.sin() * 0.08);
                peito = peito.cano(&[(r, 0.035), (r + Vec3::new(x * d.de(0.02, 0.12), d.de(0.10, 0.24), d.de(-0.08, 0.02)), 0.0)], 4, d.um(&SAL));
            }
        }
        // o sinal de Ossara no peito: um sol cortado por uma linha
        peito = peito.bola(Vec3::new(0.0, 1.38, 0.20), Vec3::new(0.085, 0.085, 0.03), "f7bd6a").cano(&[(Vec3::new(-0.15, 1.38, 0.235), 0.012), (Vec3::new(0.15, 1.38, 0.235), 0.012)], 4, "120e10");
        poe("spine_03", false, peito);
        // saiote de placas
        let mut saia = Verde::default().cano(&[aqui(1.10, 0.18), aqui(1.02, 0.20)], 9, BRONZE);
        for i in 0..8 {
            let g = (i as f32 + 0.5) / 8.0 * std::f32::consts::TAU;
            let r = Vec3::new(g.cos(), 0.0, g.sin());
            let baixo = d.de(0.50, 0.68);
            saia = saia.cano(&[(r * 0.18 + Vec3::Y * 1.04, 0.075), (r * 0.27 + Vec3::Y * baixo, 0.085), (r * 0.27 + Vec3::Y * (baixo - 0.03), 0.0)], 4, PEDRA[i % 2]);
        }
        poe("pelvis", false, saia);
        // a clava: uma onda que virou pedra no meio do movimento
        let eixo = |z: f32, x: f32| Vec3::new(-0.031 + x, 0.12, z);
        let clava = Verde::default()
            .cano(&[(eixo(-0.32, 0.0), 0.022), (eixo(0.62, 0.0), 0.030)], 5, "5e4c40")
            .cano(&[(eixo(0.50, 0.0), 0.05), (eixo(0.72, -0.04), 0.13), (eixo(0.98, -0.02), 0.15), (eixo(1.16, 0.10), 0.10), (eixo(1.16, 0.26), 0.05), (eixo(1.04, 0.32), 0.0)], 7, PEDRA[1])
            .cano(&[(eixo(1.10, 0.06), 0.108), (eixo(1.18, 0.18), 0.085), (eixo(1.10, 0.30), 0.03)], 6, SAL[1]);
        poe("hand_r", true, clava);
        // o escudo: laje de camadas, alta como ele, com um pedaço faltando
        let mut escudo = Verde::default();
        for i in 0..5 {
            let y = -0.52 + 0.24 * i as f32;
            let largo = [0.24, 0.31, 0.33, 0.30, 0.20][i];
            escudo = escudo.cano(&[(eixo(y, 0.0) + Vec3::Y * 0.10, largo), (eixo(y + 0.23, 0.0) + Vec3::Y * 0.10, largo * 0.97)], 8, PEDRA[i % 2]);
        }
        poe("hand_l", true, achata(escudo));
    }
}

const PEDRA: [&str; 2] = ["a2947c", "ccbc9c"];
const BRONZE: &str = "5a8c80";

/// O escudo é feito de rodelas; achatado, vira laje.
fn achata(v: Verde) -> Verde {
    v.escala(Vec3::new(1.0, 0.22, 1.0), Vec3::new(-0.031, 0.22, 0.0))
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn todo_golpe_avisa_e_deixa_uma_brecha() {
        for b in &BATIDAS {
            assert!(b.ativo.0 >= 0.35 && b.ativo.1 > b.ativo.0 && b.fim > b.ativo.1, "{}", b.anim);
        }
        // os dois lentos dão tempo de um golpe inteiro depois que passam
        assert!(BATIDAS[..2].iter().all(|b| b.fim - b.ativo.1 > 0.5));
    }

    #[test]
    fn trotar_nao_acorda_ninguem() {
        assert!(PRESSA > 5.2 * 1.1 && PRESSA < 7.6 * 0.9);
    }
}
