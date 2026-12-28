//! Os Repetidos: figuras de vidro negro que refazem o que alguém já fez. Ninguém em Nocthera sabe se foram gente ou se vão ser.
//!
//! Sozinho, cada um repete para sempre o mesmo gesto. Quando alguém chega, passa a repetir essa pessoa: anda atrás dela, no caminho
//! exato que ela fez, com um pouco de atraso, e não faz mal nenhum. Só que ele repete tudo. Cada golpe que você dá na frente dele
//! vira um golpe que ele vai dar em você, do mesmo tipo: golpe leve volta leve, pesado volta pesado. Quem para de bater, para de
//! apanhar.
//!
//! Onde há luz (`lume.rs`), o golpe dele ainda deixa um `Vulto`: a pose fica parada no ar e bate de novo, no mesmo lugar, um pouco
//! depois. O vulto não escolhe: acerta quem estiver ali, inclusive o próprio dono. No escuro não há vulto. A imagem de Sylth usa os
//! mesmos (`idolo.rs`).
use std::collections::{HashMap, VecDeque};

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
use crate::heroi::{AcaoHeroi, Estado as DoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo, Levou};
use crate::luta::{curva, Armas, Ataque, De, Postura};
use crate::lume::Claro;
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::{Verde, VIDRO};
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// o gesto de sempre, no lugar de sempre
    Repete,
    /// anda atrás de você, `atraso` segundos no passado
    Segue { atraso: f32 },
    /// tem golpe para devolver
    Persegue,
    Bate { qual: usize, t: f32, valeu: bool },
    Descansa { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Volta,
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

/// O que ele faz com cada tipo de golpe seu: leve, pesado, habilidade.
const BATIDAS: [Batida; 3] = [
    Batida { anim: "golpe1", vel: 0.40, ativo: (0.40, 0.66), fim: 1.05, alcance: 2.0, cone: 0.35, dano: 9.0, forte: false },
    Batida { anim: "pesado", vel: 0.85, ativo: (0.88, 1.12), fim: 1.70, alcance: 2.3, cone: 0.55, dano: 18.0, forte: true },
    Batida { anim: "giro", vel: 0.62, ativo: (0.65, 1.00), fim: 1.50, alcance: 2.2, cone: -1.1, dano: 12.0, forte: false },
];

const VIDA: f32 = 62.0;
const ESCALA: f32 = 1.08;
/// de quão longe ele repara em alguém
const REPARA: f32 = 5.5;
/// golpes que ele guarda para devolver
const GUARDA: usize = 4;
/// segundos de caminho que a trilha lembra
const LEMBRA: f32 = 6.0;
/// o gesto que cada um repete quando não há ninguém
const GESTOS: [(&str, f32); 5] = [("martela", 0.55), ("pega", 0.60), ("reza", 0.60), ("bebe", 0.50), ("joga", 0.45)];

#[derive(Component)]
pub struct Repetido {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::repetidos`
    qual: usize,
    /// os golpes que ele viu e ainda não devolveu
    fila: VecDeque<usize>,
    /// segundos sem ver um golpe
    calma: f32,
    folga: f32,
    /// o movimento do herói que ele está refazendo
    copia: String,
    dado: Dado,
}

/// Por onde o herói passou, e fazendo o quê.
#[derive(Resource, Default)]
struct Trilha {
    passos: VecDeque<Passo>,
    t: f32,
    /// o golpe que começou neste quadro
    golpe: Option<usize>,
    /// (tipo, tempo) do golpe do quadro passado
    antes: Option<(De, u8, f32)>,
}

#[derive(Clone)]
struct Passo {
    t: f32,
    onde: Vec3,
    frente: Vec3,
    faz: String,
}

impl Trilha {
    /// Onde ele estava há tantos segundos.
    fn ha(&self, s: f32) -> Option<&Passo> {
        self.passos.iter().rev().find(|p| p.t <= self.t - s).or(self.passos.front())
    }
}

/// Um golpe que acabou de passar e pede para ficar.
#[derive(Message, Clone, Copy)]
pub struct Deixa {
    pub dono: Entity,
    pub frente: Vec3,
    pub alcance: f32,
    pub cone: f32,
    pub dano: f32,
    pub forte: bool,
    /// segundos até bater de novo
    pub em: f32,
    /// em outro lugar, em vez de onde o dono está
    pub onde: Option<Vec3>,
}

/// Todos os últimos golpes deste dono de novo, um depois do outro, cada um onde foi.
#[derive(Message, Clone, Copy)]
pub struct Reprisa(pub Entity);

/// A pose de um golpe parada no ar. No fim do tempo, bate; ou alguém quebra antes.
#[derive(Component)]
pub struct Vulto {
    pedido: Deixa,
    t: f32,
    bateu: bool,
    quente: bool,
    marca: Entity,
}

/// vultos ao mesmo tempo no andar
const MUITOS: usize = 14;
/// quanto tempo antes ele acende, avisando
const AVISO: f32 = 0.38;
/// a janela em que machuca
const BATE: f32 = 0.14;

#[derive(Resource)]
struct Formas {
    pano: Handle<Ser>,
    /// o vulto parado e o vulto que vai bater
    frio: Handle<StandardMaterial>,
    quente: Handle<StandardMaterial>,
    marca: Handle<StandardMaterial>,
    /// os últimos golpes de cada dono: a malha da pose e o pedido
    ultimos: HashMap<Entity, VecDeque<(Handle<Mesh>, Deixa)>>,
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Trilha>()
        .add_message::<Deixa>()
        .add_message::<Reprisa>()
        .add_systems(Startup, (formas, povoa))
        .add_systems(Update, (lembra, pensa, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, vulto.in_set(Fase::Agir).in_set(Especies).after(pensa).before(Movimento))
        .add_systems(Update, (veste, congela).in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam, mas sempre no gesto deles.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, casa) in povo.repetidos.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: VIDA * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(VIDA) };
        let mut ini = Inimigo::novo("repetido", "Repetido", 0.38, 1.95, Postura::nova(38.0, 3.0));
        ini.modo = "devolve o que você fizer".into();
        ini.refaz(caiu);
        ini.manso = true;
        let mut a = Andador::novo(0.34, 1.9, Camada::Corpo);
        a.fantasma = caiu;
        let corpo = Materia::nova(r.material("obsidiana"), 9.0, 1.5);
        let mut dado = Dado::novo(casa.x * 4.1 + casa.z, 900 + qual as u64);
        let g = dado.de(0.0, std::f32::consts::TAU);
        cmd.spawn((
            Repetido { estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Repete }, frente: Vec3::new(g.sin(), 0.0, g.cos()), casa: *casa, qual, fila: default(), calma: 0.0, folga: 0.0, copia: String::new(), dado },
            (Corpo { arquivo: "heroi.glb", escala: ESCALA }, Veste(crate::idolo::DE_VIDRO)),
            Transform::from_translation(s.map_or(*casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: 0.36, meio: 1.0, no_chao: true }, a),
        ));
    }
}

impl Repetido {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        format!("{}{}", format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), self.fila.len())
    }
}

/// O que o herói está fazendo agora, para quem vai refazer depois.
fn lembra(tempo: Res<Time>, mut tr: ResMut<Trilha>, q: Single<(&Heroi, &Transform, Option<&Animador>)>) {
    let (h, t, anim) = *q;
    let tr = &mut *tr;
    tr.t += tempo.delta_secs();
    let agora = if let DoHeroi::Golpe { q, t } = h.estado { Some((q.de, q.n, t)) } else { None };
    // golpe novo: outro da sequência, ou o mesmo que voltou ao começo
    tr.golpe = agora.filter(|a| tr.antes.is_none_or(|b| (a.0, a.1) != (b.0, b.1) || a.2 < b.2)).map(|a| match a.0 {
        De::Combo | De::Chute => 0,
        De::Pesado | De::Resposta => 1,
        De::Habilidade(_) => 2,
    });
    tr.antes = agora;
    // trocou de andar: o caminho de antes não existe mais
    if tr.passos.back().is_some_and(|p| p.onde.distance(t.translation) > 3.0) {
        tr.passos.clear();
    }
    if tr.passos.back().is_none_or(|p| tr.t - p.t > 0.08) {
        tr.passos.push_back(Passo { t: tr.t, onde: t.translation.with_y(0.0), frente: h.frente, faz: anim.map_or(String::new(), |a| a.atual.clone()) });
    }
    while tr.passos.front().is_some_and(|p| tr.t - p.t > LEMBRA) {
        tr.passos.pop_front();
    }
}

type Corpos<'a> = (Entity, &'a mut Repetido, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a Vida);

#[allow(clippy::too_many_arguments)]
fn pensa(
    tempo: Res<Time>,
    (mapa, armas, trilha, claro): (Res<Mapa>, Res<Armas>, Res<Trilha>, Res<Claro>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Repetido>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut deixa: MessageWriter<Deixa>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    let hp = ht.translation;
    // a fila indiana: cada um que chega entra atrás do último
    let mut atras = q.iter().filter_map(|x| if let Estado::Segue { atraso } = x.1.estado { Some(atraso) } else { None }).fold(0.6, f32::max);
    for (eu, mut g, mut ini, mut t, mut a, v) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            voz.write(Voz { qual: "vidro", onde: p, volume: 1.2 });
            faiscas.write(Faiscas { onde: p + Vec3::Y * 1.1, dir: Vec3::Y * 0.6, quantas: 30, forca: 4.0, brasa: 0.0 });
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let vejo = hv.viva() && dist < 11.0 && mapa.passa(p, hp, 0.0);
        g.folga -= dt;
        g.calma += dt;
        // golpe visto é golpe guardado, tenha acertado quem for
        if let Some(qual) = trilha.golpe.filter(|_| vejo && dist < 7.5 && ini.vivo()) {
            g.calma = 0.0;
            if g.fila.len() < GUARDA {
                g.fila.push_back(qual);
            }
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            g.calma = 0.0;
            if g.fila.is_empty() {
                // o que veio de onde ele não viu também conta
                g.fila.push_back(l.forte as usize);
            }
            if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            } else if !ini.aberto() && (l.forte || !matches!(g.estado, Estado::Bate { .. })) {
                let k = ini.abala();
                if k > 0.0 {
                    g.estado = Estado::Treme { t: 0.0, dura: 0.38 * k };
                }
            }
        }
        let mut anda = Vec3::ZERO;
        let mut vira = 0.0;
        let mut olhar = dir;
        ini.aviso = None;
        if matches!(g.estado, Estado::Repete | Estado::Segue { .. } | Estado::Volta) && !g.fila.is_empty() && hv.viva() {
            g.estado = Estado::Persegue;
            // o golpe volta depois, nunca junto
            g.folga = g.dado.de(0.35, 0.9);
        }
        match g.estado {
            Estado::Repete => {
                if vejo && dist < REPARA {
                    atras += 0.75;
                    g.estado = Estado::Segue { atraso: atras.min(LEMBRA - 0.5) };
                    fato.write(Fato("seguiu:repetido".into()));
                }
            }
            Estado::Segue { atraso } => {
                if !hv.viva() || dist > 15.0 {
                    g.estado = Estado::Volta;
                } else if let Some(passo) = trilha.ha(atraso) {
                    // chega perto e para, em vez de entrar em você: cada um da fila um pouco mais longe
                    let folga = 0.8 + atraso * 0.35;
                    let alvo = if passo.onde.distance(hp.with_y(0.0)) < folga { hp.with_y(0.0) - dir * folga } else { passo.onde };
                    let falta = (alvo - p).with_y(0.0);
                    if falta.length() > 1.6 {
                        // ainda não está em cima do rastro
                        olhar = mapa.rumo(p, passo.onde).normalize_or(g.frente);
                        anda = olhar * 4.6;
                    } else {
                        anda = (falta / 0.16).clamp_length_max(7.6);
                        olhar = if anda.length() > 0.6 { anda.normalize() } else { passo.frente };
                        if g.copia != passo.faz {
                            g.copia.clone_from(&passo.faz);
                        }
                    }
                    vira = 9.0;
                }
            }
            Estado::Persegue => {
                vira = 7.0;
                let alcance = g.fila.front().map_or(1.9, |q| BATIDAS[*q].alcance - 0.35);
                if !hv.viva() || dist > 15.0 || g.fila.is_empty() && g.calma > 1.6 {
                    g.fila.clear();
                    g.estado = Estado::Volta;
                } else if g.fila.is_empty() || g.folga > 0.0 {
                    // espera de perto, sem encostar
                    anda = if dist > 3.4 { mapa.rumo(p, hp).normalize_or(dir) * 3.6 } else if dist < 2.4 { -dir * 1.6 } else { dir.cross(Vec3::Y) * if g.qual % 2 == 0 { 0.9 } else { -0.9 } };
                } else if dist < alcance && vejo && fichas.0 < armas.modo().fichas {
                    fichas.0 += 1;
                    let qual = g.fila.pop_front().unwrap_or(0);
                    g.estado = Estado::Bate { qual, t: 0.0, valeu: false };
                } else if dist > alcance - 0.2 || !vejo {
                    olhar = mapa.rumo(p, hp).normalize_or(dir);
                    anda = olhar * 4.0;
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.7 {
                    vira = 6.0;
                    anda = dir * if dist > 1.5 { 1.6 } else { 0.0 };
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
                let meio = (b.ativo.0 + b.ativo.1) * 0.5;
                if tb - dt < meio && tb >= meio && !aparado && claro.em(p, &mapa) {
                    deixa.write(Deixa { dono: eu, frente: g.frente, alcance: b.alcance, cone: b.cone, dano: b.dano, forte: b.forte, em: 1.25, onde: None });
                }
                g.estado = Estado::Bate { qual, t: tb, valeu };
                if tb > b.fim {
                    g.folga = g.dado.de(0.4, 0.9);
                    g.estado = Estado::Descansa { t: 0.0 };
                }
                if aparado {
                    ini.empurra = -dir * 4.0;
                    let quebrou = ini.aparado(26.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 0.8 } };
                }
            }
            Estado::Descansa { t: td } => {
                vira = 2.0;
                // sai de cima da própria cópia, se der tempo
                anda = if td > 0.45 && dist < 3.0 { -dir * 1.9 } else { Vec3::ZERO };
                g.estado = if td > 1.0 { Estado::Persegue } else { Estado::Descansa { t: td + dt } };
            }
            Estado::Treme { t: tt, dura } => g.estado = if tt > dura { Estado::Persegue } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => g.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Descansa { t: 0.5 } },
            Estado::Volta => {
                let falta = (g.casa - p).with_y(0.0).length();
                if vejo && dist < REPARA {
                    g.estado = Estado::Repete;
                } else if falta > 0.3 {
                    olhar = mapa.rumo(p, g.casa).normalize_or(g.frente);
                    anda = olhar * 2.0;
                    vira = 6.0;
                } else {
                    g.estado = Estado::Repete;
                }
            }
            Estado::Cai { t: tc } => {
                g.estado = Estado::Cai { t: tc + dt };
                // sobra um monte de cacos
                let k = ((tc - 0.15) / 0.45).clamp(0.0, 1.0);
                t.scale = Vec3::new(1.0 + 0.2 * k, 1.0 - 0.80 * k, 1.0 + 0.2 * k);
            }
        }
        let calmo = matches!(g.estado, Estado::Repete | Estado::Segue { .. } | Estado::Volta);
        ini.atacando = matches!(g.estado, Estado::Bate { .. });
        ini.manso = calmo;
        ini.caca = ini.vivo() && !calmo;
        // quem anda no rastro de alguém não pode tapar a volta: em paz, passa-se por dentro dele
        a.fantasma = !ini.vivo() || matches!(g.estado, Estado::Segue { .. });
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra * 0.8;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
}

fn formas(mut cmd: Commands, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let mut vidro = |e: LinearRgba| mats.add(StandardMaterial { perceptual_roughness: 0.6, reflectance: 0.3, emissive: e, ..default() });
    let (frio, quente, marca) = (vidro(LinearRgba::rgb(0.03, 0.09, 0.13)), vidro(LinearRgba::rgb(0.75, 1.05, 1.10)), vidro(LinearRgba::rgb(0.18, 0.42, 0.52)));
    cmd.insert_resource(Formas { pano: seres.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.55, reflectance: 0.35, ..default() })), frio, quente, marca, ultimos: default() });
}

/// (de um osso a outro, grossura em cada ponta)
const MEMBROS: [(&str, &str, f32, f32); 14] = [
    ("pelvis", "spine_03", 0.15, 0.17),
    ("spine_03", "neck_01", 0.18, 0.08),
    ("upperarm_l", "lowerarm_l", 0.075, 0.06),
    ("lowerarm_l", "hand_l", 0.06, 0.05),
    ("upperarm_r", "lowerarm_r", 0.075, 0.06),
    ("lowerarm_r", "hand_r", 0.06, 0.05),
    ("thigh_l", "calf_l", 0.11, 0.08),
    ("calf_l", "foot_l", 0.08, 0.05),
    ("foot_l", "ball_l", 0.06, 0.05),
    ("thigh_r", "calf_r", 0.11, 0.08),
    ("calf_r", "foot_r", 0.08, 0.05),
    ("foot_r", "ball_r", 0.06, 0.05),
    ("upperarm_l", "upperarm_r", 0.10, 0.10),
    ("thigh_l", "thigh_r", 0.11, 0.11),
];

/// A pose de alguém neste instante, em vidro. Vista do corpo dele: serve em qualquer lugar.
fn pose(a: &Animador, eu: &GlobalTransform, ossos: &Query<&GlobalTransform>) -> Option<Mesh> {
    let volta = eu.affine().inverse();
    let em = |n: &str| Some(volta.transform_point3(ossos.get(a.osso(n)?).ok()?.translation()));
    // o tamanho sai do próprio corpo: a imagem é maior que gente
    let k = (em("head")?.y / 1.69).clamp(0.6, 2.0);
    let mut v = Verde::default();
    for (de, ate, x, y) in MEMBROS {
        v = v.cano(&[(em(de)?, x * k), (em(ate)?, y * k)], 5, "8fb4c4");
    }
    v = v.bola(em("head")? + Vec3::Y * 0.10 * k, Vec3::new(0.15, 0.18, 0.16) * k, "8fb4c4");
    let mao = ossos.get(a.osso("hand_r")?).ok()?;
    let fio = |z: f32| volta.transform_point3(mao.transform_point(Vec3::new(-0.031, 0.12, z)));
    Some(v.cano(&[(fio(-0.10), 0.03 * k), (fio(0.35), 0.05 * k), (fio(0.90), 0.0)], 4, "d6e6da").malha())
}

/// O contorno do que o vulto vai acertar, riscado no chão.
fn marca(alcance: f32, cone: f32) -> Mesh {
    let abre = if cone <= -1.0 { std::f32::consts::PI } else { cone.acos() };
    let n = (abre * 5.0).ceil() as i32;
    let em = |g: f32, r: f32| Vec3::new(g.sin() * r, 0.03, g.cos() * r);
    let arco: Vec<(Vec3, f32)> = (-n..=n).map(|i| (em(abre * i as f32 / n as f32, alcance), 0.025)).collect();
    let mut v = Verde::default().cano(&arco, 4, "8fb4c4");
    if cone > -1.0 {
        for s in [-1.0, 1.0] {
            v = v.cano(&[(em(s * abre, 0.45), 0.012), (em(s * abre, alcance), 0.025)], 4, "8fb4c4");
        }
    }
    v.malha()
}

/// Guarda a pose de quem acabou de bater e põe o vulto no lugar.
#[allow(clippy::too_many_arguments)]
fn congela(mut cmd: Commands, mut f: ResMut<Formas>, mapa: Res<Mapa>, mut pedidos: MessageReader<Deixa>, mut reprises: MessageReader<Reprisa>, donos: Query<(&GlobalTransform, Option<&Animador>)>, ossos: Query<&GlobalTransform>, vultos: Query<&Vulto>, mut malhas: ResMut<Assets<Mesh>>, mut voz: MessageWriter<Voz>) {
    let f = &mut *f;
    let mut ja = vultos.iter().count();
    let mut novos: Vec<(Handle<Mesh>, Deixa)> = vec![];
    for p in pedidos.read() {
        let Ok((eu, anim)) = donos.get(p.dono) else { continue };
        // sem corpo carregado (no modo sem tela), o vulto existe do mesmo jeito, só que invisível
        let malha = anim.and_then(|a| pose(a, eu, &ossos)).map_or_else(Handle::default, |m| malhas.add(m));
        let p = Deixa { onde: Some(p.onde.unwrap_or(eu.translation()).with_y(0.0)), ..*p };
        let u = f.ultimos.entry(p.dono).or_default();
        u.push_back((malha.clone(), p));
        if u.len() > 6 {
            u.pop_front();
        }
        novos.push((malha, p));
    }
    for r in reprises.read() {
        for (i, (m, p)) in f.ultimos.get(&r.0).into_iter().flatten().enumerate() {
            novos.push((m.clone(), Deixa { em: 0.75 + 0.42 * i as f32, ..*p }));
        }
    }
    // quem já foi embora não deixa malha guardada para trás
    f.ultimos.retain(|e, _| donos.contains(*e));
    for (malha, p) in novos {
        let onde = p.onde.unwrap_or_default();
        if ja >= MUITOS || !mapa.anda(mapa.quadrado(onde)) {
            continue;
        }
        ja += 1;
        voz.write(Voz { qual: "fino", onde, volume: 0.25 });
        let risco = cmd.spawn((Mesh3d(malhas.add(marca(p.alcance, p.cone))), MeshMaterial3d(f.marca.clone()), NotShadowCaster)).id();
        cmd.spawn((
            Vulto { pedido: p, t: 0.0, bateu: false, quente: false, marca: risco },
            (Mesh3d(malha), MeshMaterial3d(f.frio.clone()), NotShadowCaster),
            Transform::from_translation(onde).with_rotation(Quat::from_rotation_y(p.frente.x.atan2(p.frente.z))),
            Visibility::default(),
            DoAndar,
        ))
        .add_child(risco);
    }
}

/// O vulto espera, avisa, bate em quem estiver ali e se desfaz.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn vulto(
    mut cmd: Commands,
    tempo: Res<Time>,
    (f, mapa, claro): (Option<Res<Formas>>, Res<Mapa>, Res<Claro>),
    heroi: Single<(Entity, &mut Heroi, &Transform, &mut Vida), Without<Inimigo>>,
    mut inimigos: Query<(&mut Inimigo, &Transform, &mut Vida), Without<Heroi>>,
    mut q: Query<(Entity, &mut Vulto, &Transform, &mut MeshMaterial3d<StandardMaterial>), (Without<Heroi>, Without<Inimigo>)>,
    mut golpes: MessageReader<Pancada>,
    mut impactos: MessageWriter<Impacto>,
    mut voz: MessageWriter<Voz>,
    mut faiscas: MessageWriter<Faiscas>,
    mut fato: MessageWriter<Fato>,
) {
    let Some(f) = f else { return };
    let (ele, mut h, ht, mut hv) = heroi.into_inner();
    let golpes: Vec<Pancada> = golpes.read().filter(|g| g.de == ele).copied().collect();
    let dt = tempo.delta_secs();
    for (e, mut v, t, mut mat) in &mut q {
        v.t += dt;
        let (p, b) = (t.translation, v.pedido);
        let mut fim = v.t > b.em + BATE + 0.10;
        let mut cacos = |n: u32| {
            voz.write(Voz { qual: "vidro", onde: p, volume: 0.5 });
            faiscas.write(Faiscas { onde: p + Vec3::Y * 1.0, dir: Vec3::Y * 0.5, quantas: n, forca: 3.0, brasa: 0.0 });
        };
        if !v.bateu && golpes.iter().any(|g| g.onde.with_y(0.0).distance(p) < g.raio * 0.8) {
            cacos(12);
            fato.write(Fato("quebrou:vulto".into()));
            fim = true;
        } else if v.t < b.em && !claro.em(p, &mapa) {
            // apagaram a luz: não sobra o que bata
            fim = true;
        } else if v.t > b.em - AVISO && !v.quente {
            v.quente = true;
            mat.0 = f.quente.clone();
            if let Ok(mut m) = cmd.get_entity(v.marca) {
                m.insert(MeshMaterial3d(f.quente.clone()));
            }
        }
        if !fim && v.t >= b.em && !v.bateu {
            v.bateu = true;
            cacos(16);
            let pega = |onde: Vec3, folga: f32| {
                let d = (onde - p).with_y(0.0);
                (d.length() < b.alcance + folga && (d.length() < 0.35 || d.normalize_or_zero().dot(b.frente) > b.cone)).then(|| d.normalize_or(b.frente))
            };
            if let Some(dir) = pega(ht.translation, 0.0).filter(|_| hv.viva()) {
                let golpe = Ataque { dano: b.dano * 0.8, dir, de: p, forte: b.forte };
                bate_no_heroi(&mut h, &mut hv, &golpe, b.dono, ht.translation - dir * 0.4 + Vec3::Y * 1.2, &mut impactos);
            }
            // quem está em briga e ficou no caminho leva também, seja de quem for o golpe
            for (mut i, it, mut iv) in inimigos.iter_mut().filter(|x| x.0.alvo()) {
                let Some(dir) = pega(it.translation, i.raio * 0.5) else { continue };
                iv.tira(b.dano * 1.5, Causa::Golpe);
                let quebrou = i.postura.bate(b.dano * 1.6);
                i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 2.0 });
                i.empurra = dir * 2.0;
                if i.id == "repetido" {
                    fato.write(Fato("acertou:repetido_com_o_vulto".into()));
                }
            }
        }
        if fim {
            cmd.entity(e).despawn();
        }
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Repetido, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        let rumo = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z)).inverse() * anda.real;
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
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.6, false);
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            // atrás de você, ele faz o que você fez: rola onde você rolou, para onde você parou
            Estado::Segue { .. } if !["", "anda", "parado", "guarda", "morre"].contains(&g.copia.as_str()) => {
                if a.atual != g.copia {
                    a.toca(&g.copia, 0.12, 1.0, false);
                }
            }
            _ if v > 0.30 => a.anda(v, rumo.x.atan2(rumo.z), ESCALA, 0.2, tempo.delta_secs()),
            Estado::Repete => {
                let (gesto, vel) = GESTOS[g.qual % GESTOS.len()];
                a.toca(gesto, 0.5, vel, true);
            }
            Estado::Persegue | Estado::Descansa { .. } => a.toca("guarda", 0.2, 1.0, true),
            _ => a.toca("parado", 0.35, 0.9, true),
        }
    }
}

/// O que faz deles outra coisa: um rosto liso com um risco, lascas crescendo das costas e um facão que é só o contorno de um.
fn veste(mut cmd: Commands, novos: Query<(&Repetido, &Animador), Added<Animador>>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (g, a) in &novos {
        let mut d = Dado::novo(g.qual as f32 + g.casa.x, 92);
        let mut poe = |osso: &str, solto: bool, v: Verde| {
            let onde = if solto { a.osso(osso).map(|o| (o, Transform::default())) } else { a.prende(osso, Transform::IDENTITY) };
            if let Some((o, t)) = onde {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.pano.clone()), t, ChildOf(o)));
            }
        };
        let em = Vec3::new;
        // a cabeça é um ovo de vidro, sem rosto: só o risco claro onde os olhos estariam
        let mut cabeca = Verde::default().bola(em(0.0, 1.765, 0.02), em(0.125, 0.165, 0.135), VIDRO[1]).cano(&[(em(-0.085, 1.77, 0.105), 0.010), (em(0.0, 1.765, 0.158), 0.016), (em(0.085, 1.77, 0.105), 0.010)], 4, "d6e6da");
        // rachado de um lado
        let x = if d.chance(0.5) { 1.0 } else { -1.0 };
        cabeca = cabeca.cano(&[(em(x * 0.03, 1.93, 0.05), 0.030), (em(x * 0.10, 2.06, 0.0), 0.022), (em(x * 0.13, 2.17, -0.03), 0.0)], 4, VIDRO[2]).cano(&[(em(x * 0.09, 1.86, -0.03), 0.026), (em(x * 0.19, 1.97, -0.05), 0.0)], 4, VIDRO[0]);
        poe("head", false, cabeca);
        let mut costas = Verde::default().cano(&[(em(0.0, 1.20, 0.0), 0.155), (em(0.0, 1.42, 0.01), 0.205), (em(0.0, 1.57, 0.0), 0.10)], 7, VIDRO[0]);
        for i in 0..5 {
            let u = (i as f32 - 2.0) * 0.5 + d.de(-0.12, 0.12);
            let pe = em(u * 0.13, 1.42 - 0.05 * (i % 2) as f32, -0.14);
            let alto = d.de(0.26, 0.52) * (1.0 - 0.18 * u.abs());
            costas = costas.cano(&[(pe, 0.045), (pe + em(u * 0.10, alto * 0.6, -0.12), 0.038), (pe + em(u * 0.18, alto, -0.16), 0.0)], 4, VIDRO[1 + i % 2]);
        }
        // a ampulheta de Nocthera, com um grão parado no meio
        let c = em(0.0, 1.36, 0.205);
        costas = costas.cano(&[(c + Vec3::Y * 0.085, 0.055), (c, 0.010), (c - Vec3::Y * 0.085, 0.055)], 4, "a4b4bc").bola(c + Vec3::Z * 0.02, Vec3::splat(0.016), "f7bd6a");
        poe("spine_03", false, costas);
        // farrapos de cinza endurecida
        let mut saia = Verde::default().cano(&[(em(0.0, 1.10, 0.0), 0.165), (em(0.0, 1.02, 0.0), 0.185)], 8, "66707c");
        for i in 0..7 {
            let a = (i as f32 + d.de(0.2, 0.8)) / 7.0 * std::f32::consts::TAU;
            let r = em(a.cos(), 0.0, a.sin());
            let baixo = d.de(0.42, 0.74);
            saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.04, 0.060), (r * 0.25 + Vec3::Y * (baixo + 0.12), 0.055), (r * 0.27 + Vec3::Y * baixo, 0.0)], 4, if i % 3 == 0 { "44525e" } else { VIDRO[0] });
        }
        poe("pelvis", false, saia);
        let fio = |z: f32| em(-0.031, 0.12, z);
        poe("hand_r", true, Verde::default().cano(&[(fio(-0.12), 0.020), (fio(0.08), 0.022)], 4, VIDRO[0]).cano(&[(fio(0.06), 0.030), (fio(0.30), 0.062), (fio(0.72), 0.050), (fio(0.98), 0.0)], 4, "a4b4bc"));
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn todo_golpe_avisa_antes() {
        assert!(BATIDAS.iter().all(|b| b.ativo.0 >= 0.38 && b.ativo.1 > b.ativo.0 && b.fim > b.ativo.1));
    }

    #[test]
    fn a_trilha_devolve_onde_ele_estava() {
        let mut t = Trilha::default();
        for i in 0..40 {
            t.t = i as f32 * 0.1;
            t.passos.push_back(Passo { t: t.t, onde: Vec3::X * t.t, frente: Vec3::X, faz: String::new() });
        }
        let p = t.ha(1.5).unwrap();
        assert!((p.onde.x - (t.t - 1.5)).abs() < 0.11, "{}", p.onde.x);
        // mais longe do que ela lembra: o começo do caminho
        assert_eq!(t.ha(99.0).unwrap().onde, Vec3::ZERO);
    }
}
