//! O que os seres antigos viraram. Seis bichos hostis, ou quase, cada um com uma regra que se aprende olhando:
//!
//! - **Oco**: roupa de trabalho sem ninguém dentro. Continua arrumando a casa, e não quer nada com ninguém, até alguém quebrar um
//!   móvel ou levar o que é de lá. É pano: queima fácil, e molhado mal se arrasta;
//! - **Duelista**: boneco de corda. Cumprimenta antes, guarda-se e responde. Cada choque de ferro dá mais corda nele; sem luta, para;
//! - **Serpe**: anda por baixo do chão, e o que se vê é o calombo. Só apanha quando salta e erra, ou quando algo bate forte no chão;
//! - **Peregrino**: só se mexe quando ninguém está olhando. Olhado, é pedra;
//! - **Mão**: ferro velho no canto, até chegar perto. Bate, agarra, e dá peteleco no que houver por perto;
//! - **Mascarada**: três caras em volta de uma raiz. Rindo é rápida, chorando molha tudo de longe, brava bate pesado.
//!
//! O resto (fogo, água, óleo, mel) não está escrito aqui: cada corpo é de uma matéria, e as regras são as de todo mundo.
use std::f32::consts::{PI, TAU};

use avian3d::prelude::LinearVelocity;
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::boneco::{Animador, Corpo};
use crate::camera::suave;
use crate::coisa::{Catalogo, Coisa, Quebrou};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento, GRAVIDADE};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::idolo::{DE_CORDA, PEREGRINO};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::{Espirro, Presenca};
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::Vida;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Tipo {
    Oco,
    Duelista,
    Serpe,
    Peregrino,
    Mao,
    Mascarada,
}

const TODOS: [Tipo; 6] = [Tipo::Oco, Tipo::Duelista, Tipo::Serpe, Tipo::Peregrino, Tipo::Mao, Tipo::Mascarada];

/// O que não muda de um para outro do mesmo tipo.
struct Ficha {
    id: &'static str,
    nome: &'static str,
    modo: &'static str,
    vida: f32,
    postura: f32,
    /// raio e altura
    corpo: (f32, f32),
    material: &'static str,
    /// quilos que esquentam, e metros quadrados
    casca: (f32, f32),
    /// nasce quieto, e a mira não o vê
    manso: bool,
    botes: &'static [Bote],
}

/// Um golpe de perto.
struct Bote {
    anim: &'static str,
    vel: f32,
    /// quando começa e quando termina de acertar, e quando acaba
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    cone: f32,
    dano: f32,
    forte: bool,
    /// metros por segundo para a frente enquanto acerta
    avanca: f32,
    /// emenda neste, se ainda estiver perto
    segue: Option<usize>,
}

const fn bote(anim: &'static str, vel: f32, ativo: (f32, f32), fim: f32, alcance: f32, dano: f32) -> Bote {
    Bote { anim, vel, ativo, fim, alcance, cone: 0.45, dano, forte: false, avanca: 1.5, segue: None }
}

const OCO: Ficha = Ficha {
    id: "oco", nome: "Oco", modo: "é só a roupa: teme fogo, pesa molhado", vida: 40.0, postura: 24.0, corpo: (0.34, 1.7), material: "pano", casca: (1.2, 1.2), manso: true,
    botes: &[Bote { segue: Some(1), ..bote("golpe1", 0.75, (0.46, 0.66), 0.80, 1.75, 7.0) }, bote("golpe2", 0.9, (0.24, 0.46), 0.85, 1.75, 8.0)],
};
const DUELISTA: Ficha = Ficha {
    id: "duelista", nome: "Duelista de corda", modo: "cada choque dá corda; sem luta, para", vida: 66.0, postura: 42.0, corpo: (0.34, 1.8), material: "ferro", casca: (6.0, 1.2), manso: false,
    botes: &[
        Bote { cone: 0.88, avanca: 6.5, ..bote("estoca", 0.62, (0.48, 0.62), 1.15, 2.5, 13.0) },
        Bote { segue: Some(2), ..bote("golpe1", 0.85, (0.40, 0.56), 0.66, 2.0, 7.0) },
        Bote { segue: Some(3), ..bote("golpe2", 0.95, (0.20, 0.38), 0.50, 2.0, 7.0) },
        Bote { forte: true, avanca: 2.6, ..bote("golpe3", 1.0, (0.52, 0.78), 1.35, 2.3, 15.0) },
        // a resposta: curta e sem aviso comprido
        Bote { cone: 0.80, avanca: 4.0, ..bote("estoca", 0.95, (0.30, 0.42), 0.85, 2.3, 10.0) },
    ],
};
const SERPE: Ficha = Ficha { id: "serpe", nome: "Serpe", modo: "só apanha fora do chão", vida: 48.0, postura: 30.0, corpo: (0.42, 0.7), material: "couro", casca: (4.0, 1.0), manso: true, botes: &[] };
const DO_PEREGRINO: Ficha = Ficha {
    id: "peregrino", nome: "Peregrino", modo: "não anda enquanto você olha", vida: 58.0, postura: 40.0, corpo: (0.36, 1.9), material: "obsidiana", casca: (8.0, 1.4), manso: true,
    botes: &[Bote { forte: true, cone: 0.3, avanca: 2.0, ..bote("sopapo", 1.0, (0.34, 0.60), 1.10, 1.8, 19.0) }],
};
const MAO: Ficha = Ficha {
    id: "mao", nome: "Mão solta", modo: "joga o que estiver perto", vida: 92.0, postura: 58.0, corpo: (0.62, 0.8), material: "ferro", casca: (12.0, 2.0), manso: true,
    botes: &[Bote { forte: true, cone: -1.0, avanca: 0.8, ..bote("", 1.0, (0.80, 0.98), 1.75, 1.75, 20.0) }, Bote { cone: 0.7, avanca: 8.0, ..bote("", 1.0, (0.55, 0.85), 1.45, 1.6, 12.0) }],
};
const MASCARADA: Ficha = Ficha {
    id: "mascarada", nome: "Mascarada", modo: "luta como a cara que mostra", vida: 72.0, postura: 40.0, corpo: (0.40, 1.6), material: "madeira_viva", casca: (3.0, 1.0), manso: false,
    botes: &[Bote { avanca: 6.0, segue: None, ..bote("", 1.0, (0.34, 0.52), 0.80, 1.8, 7.0) }, Bote { forte: true, cone: 0.2, avanca: 1.4, ..bote("", 1.0, (0.82, 1.02), 1.60, 2.3, 19.0) }],
};

impl Tipo {
    fn ficha(self) -> &'static Ficha {
        match self {
            Tipo::Oco => &OCO,
            Tipo::Duelista => &DUELISTA,
            Tipo::Serpe => &SERPE,
            Tipo::Peregrino => &DO_PEREGRINO,
            Tipo::Mao => &MAO,
            Tipo::Mascarada => &MASCARADA,
        }
    }
    /// Quem mora em cada lugar. Os Ocos ficam nas casas, e são à parte.
    pub fn de_onde(lugar: usize) -> Self {
        [Tipo::Duelista, Tipo::Serpe, Tipo::Mao, Tipo::Mao, Tipo::Mascarada, Tipo::Serpe, Tipo::Peregrino, Tipo::Peregrino, Tipo::Duelista][lugar]
    }
    /// Usa o corpo de gente?
    fn gente(self) -> bool {
        matches!(self, Tipo::Oco | Tipo::Duelista | Tipo::Peregrino)
    }
}

#[cfg(test)]
pub const IDS: [&str; 6] = [OCO.id, DUELISTA.id, SERPE.id, DO_PEREGRINO.id, MAO.id, MASCARADA.id];

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Calmo { t: f32 },
    Caca,
    /// cumprimento, mira de peteleco, choro, ou o calombo que parou
    Prepara { t: f32 },
    /// pega o que está perto e joga
    Lanca { t: f32 },
    Golpe { k: usize, t: f32, valeu: bool },
    /// a serpe no ar
    Voa { t: f32, de: Vec3, ate: Vec3, valeu: bool },
    Respira { t: f32, dura: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Cai { t: f32 },
}

#[derive(Component)]
pub struct Mudado {
    pub tipo: Tipo,
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::mudados`
    qual: usize,
    folga: f32,
    /// segunda folga: resposta do duelista, peteleco da mão, troca de cara
    outra: f32,
    /// corda do duelista, em segundos; humor da mascarada (0, 1, 2); quanto tempo o oco não vê ninguém
    conta: f32,
    /// para onde o oco vai arrumar, onde a serpe vai cair, o que a mão vai jogar
    alvo: Vec3,
    lado: f32,
    /// está sendo olhado (peregrino)
    visto: bool,
    fase: f32,
    dado: Dado,
}

/// segundos no ar, e de aviso antes
const VOO: f32 = 0.72;
const CALOMBO: f32 = 0.78;
const CUMPRIMENTO: f32 = 1.25;
const CORDA: f32 = 13.0;
const TROCA: f32 = 7.5;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, (formas, povoa))
        .add_systems(Update, pensa.in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (anima, veste, monta, mexe).chain().in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, mut povo: ResMut<Povo>, mapa: Res<Mapa>, teste: Option<Res<crate::foto::Teste>>) {
    // `--roteiro mudado --quem serpe`: um deles logo na entrada
    if let Some(t) = teste.and_then(|t| TODOS.into_iter().find(|x| t.mudado(x.ficha().id))) {
        povo.mudados.insert(0, (mapa.resolve(mapa.entrada + Vec3::new(0.8, 0.0, -3.4), 0.6), t));
    }
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam, mas longe da briga.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, &(casa, tipo)) in povo.mudados.iter().enumerate() {
        let f = tipo.ficha();
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: f.vida * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(f.vida) };
        let mut ini = Inimigo::novo(f.id, f.nome, f.corpo.0 + 0.04, f.corpo.1, Postura::nova(f.postura, 3.0));
        ini.modo = f.modo.into();
        ini.refaz(caiu);
        ini.manso = f.manso;
        let mut a = Andador::novo(f.corpo.0, f.corpo.1.max(f.corpo.0 * 2.0 + 0.1), Camada::Corpo);
        a.fantasma = caiu;
        let corpo = Materia::nova(r.material(f.material), f.casca.0, f.casca.1);
        let mut dado = Dado::novo(casa.x * 4.7 + casa.z, 1500 + qual as u64);
        let g = dado.de(0.0, TAU);
        let quem = dado.entre(0, 40_000) as u32;
        let mut e = cmd.spawn((
            Mudado {
                tipo,
                estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Calmo { t: 0.0 } },
                frente: Vec3::new(g.sin(), 0.0, g.cos()),
                casa,
                qual,
                folga: 0.6,
                outra: dado.de(1.0, 3.0),
                conta: if tipo == Tipo::Mascarada { dado.entre(0, 2) as f32 } else { 0.0 },
                alvo: casa,
                lado: if dado.chance(0.5) { 1.0 } else { -1.0 },
                visto: false,
                fase: 0.0,
                dado,
            },
            Transform::from_translation(s.map_or(casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: f.corpo.0, meio: f.corpo.1 * 0.5, no_chao: true }, a),
        ));
        match tipo {
            Tipo::Oco => drop(e.insert((Corpo { arquivo: "heroi.glb", escala: 1.06 }, Veste(quem), crate::traje::Vazio))),
            Tipo::Duelista => drop(e.insert((Corpo { arquivo: "heroi.glb", escala: 1.10 }, Veste(DE_CORDA)))),
            Tipo::Peregrino => drop(e.insert((Corpo { arquivo: "heroi.glb", escala: 1.12 }, Veste(PEREGRINO)))),
            _ => {}
        }
    }
}

impl Mudado {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    pub fn id(&self) -> &'static str {
        self.tipo.ficha().id
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        format!("{} {}{} {:.0}", self.tipo.ficha().id, format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), if self.visto { "*" } else { "" }, self.conta)
    }
    /// Debaixo do chão?
    fn fundo(&self) -> bool {
        self.tipo == Tipo::Serpe && matches!(self.estado, Estado::Calmo { .. } | Estado::Caca | Estado::Prepara { .. })
    }
    fn descansa(&mut self, dura: f32) {
        self.estado = Estado::Respira { t: 0.0, dura };
    }
}

type Corpos<'a> = (Entity, &'a mut Mudado, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a Vida, &'a Materia);

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn pensa(
    mut cmd: Commands,
    tempo: Res<Time>,
    (mapa, armas, regras, povo, cat): (Res<Mapa>, Res<Armas>, Res<Regras>, Res<Povo>, Res<Catalogo>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Mudado>>,
    mut q: Query<Corpos, Without<Heroi>>,
    mut coisas: Query<(&Coisa, &Transform, &mut LinearVelocity), (Without<Mudado>, Without<Heroi>)>,
    (mut quebras, mut fatos): (MessageReader<Quebrou>, MessageReader<Fato>),
    (mut impactos, mut voz, mut faiscas, mut espirros): (MessageWriter<Impacto>, MessageWriter<Voz>, MessageWriter<Faiscas>, MessageWriter<Espirro>),
) {
    let dt = tempo.delta_secs();
    let s = tempo.elapsed_secs();
    let agua = regras.sub("agua");
    let (mut h, ht, mut hv) = heroi.into_inner();
    let hp = ht.translation;
    // o que ofende quem cuida de uma casa: quebrar o que é dela, ou levar
    let mut ofensas: Vec<Vec3> = quebras.read().filter(|x| crate::mobilia::e_da_casa(&cat.tipos[x.tipo].id)).map(|x| x.onde).collect();
    if fatos.read().any(|f| ["pegou:marmita", "pegou:unguento", "pegou:favo", "pegou:cuia"].contains(&f.0.as_str())) {
        ofensas.push(hp);
    }
    // apanhou um, os outros da mesma casa viram
    let gritos: Vec<Vec3> = q.iter().filter(|x| x.1.tipo == Tipo::Oco && x.2.levou.is_some()).map(|x| x.3.translation).collect();
    for (eu, mut g, mut ini, mut t, mut a, v, m) in &mut q {
        let g = &mut *g;
        let f = g.tipo.ficha();
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            let som = match g.tipo { Tipo::Oco => "puf", Tipo::Serpe => "guincho", Tipo::Mascarada => "madeira", Tipo::Peregrino => "vidro", _ => "quebra" };
            voz.write(Voz { qual: som, onde: p, volume: 0.9 });
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let vejo = hv.viva() && dist < 13.0 && mapa.passa(p, hp, 0.0);
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if g.tipo == Tipo::Duelista {
                // ferro no ferro: a mola aperta
                g.conta = (g.conta + if l.travou { 3.5 } else { 1.6 }).min(CORDA * 1.7);
            }
            if matches!(g.estado, Estado::Calmo { .. }) {
                g.estado = Estado::Caca;
                g.conta = if g.tipo == Tipo::Duelista { g.conta.max(8.0) } else { g.conta };
            }
            if g.fundo() {
                // o chão tremeu: ela sai sozinha
                g.descansa(2.6);
                cmd.write_message(Fato("arrancou:serpe".into()));
                voz.write(Voz { qual: "guincho", onde: p, volume: 0.8 });
            } else if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            } else if l.travou && g.tipo == Tipo::Duelista && g.outra <= 0.0 && !matches!(g.estado, Estado::Golpe { .. }) {
                // aparou, responde
                g.outra = g.dado.de(1.6, 3.0);
                g.estado = Estado::Golpe { k: 4, t: 0.0, valeu: false };
            } else if !ini.aberto() && !l.travou && !g.visto && (l.forte || !matches!(g.estado, Estado::Golpe { .. } | Estado::Voa { .. })) {
                let k = ini.abala();
                if k > 0.0 && !(g.tipo == Tipo::Mao && !l.forte) {
                    g.estado = Estado::Treme { t: 0.0, dura: 0.36 * k };
                }
            }
        }
        let ofendido = ofensas.iter().any(|o| o.distance(p) < 7.5 && mapa.sala_de(*o) == mapa.sala_de(p)) || gritos.iter().any(|o| o.distance(p) < 8.0);
        g.folga -= dt;
        g.outra -= dt;
        let vez = fichas.0 < armas.modo().fichas;
        let (mut anda, mut vira, mut olhar) = (Vec3::ZERO, 0.0, dir);
        let rumo = |para: Vec3| mapa.rumo(p, para).normalize_or(dir);
        let banho = (m.cobre[agua] / m.cabe()).min(1.0);
        // para quem anda por aí sem querer nada
        ini.aviso = None;
        ini.escudo = None;
        // olhado, ele é pedra: nem o golpe que já começou termina
        g.visto = g.tipo == Tipo::Peregrino && ini.vivo() && !ini.aberto() && vejo && dist < 11.0 && h.frente.dot(-dir) > 0.30;
        let dt = if g.visto { 0.0 } else { dt };
        match g.estado {
            Estado::Calmo { .. } if std::mem::take(&mut ini.chamado) && g.conta >= 0.0 => {
                (g.estado, g.folga, g.outra) = (Estado::Caca, 0.8, TROCA);
                if g.tipo == Tipo::Duelista {
                    g.conta = CORDA;
                }
            }
            Estado::Calmo { t: tc } => {
                g.estado = Estado::Calmo { t: tc + dt };
                ini.manso = f.manso || g.tipo == Tipo::Duelista && g.conta < 0.0;
                match g.tipo {
                    Tipo::Oco => {
                        // de móvel em móvel, com o serviço que há em cada um
                        let falta = (g.alvo - p).with_y(0.0).length();
                        if falta > 0.5 && tc < 9.0 {
                            olhar = rumo(g.alvo);
                            anda = olhar * 1.1 * (1.0 - 0.6 * banho);
                            vira = 5.0;
                            g.conta = 0.0;
                        } else {
                            olhar = Vec3::NEG_Z;
                            vira = 4.0;
                            g.conta += dt;
                            if g.conta > 4.5 {
                                let perto: Vec<Vec2> = povo.mobilia.iter().filter(|x| x.1.distance(g.casa.xz()) < 6.5 && x.0 != "banco").map(|x| x.1).collect();
                                let q = if perto.is_empty() { g.casa.xz() + Vec2::new(g.dado.de(-1.5, 1.5), g.dado.de(-1.0, 1.0)) } else { *g.dado.um(&perto) };
                                g.alvo = mapa.resolve(Vec3::new(q.x, 0.0, q.y + 1.05), 0.4);
                                g.estado = Estado::Calmo { t: 0.0 };
                            }
                        }
                        if ofendido {
                            g.estado = Estado::Prepara { t: 0.0 };
                            voz.write(Voz { qual: "vento", onde: p, volume: 0.7 });
                            cmd.write_message(Fato("ofendeu:oco".into()));
                        }
                    }
                    // sem corda, só outra pancada o acorda
                    Tipo::Duelista if g.conta < 0.0 => {}
                    Tipo::Duelista => {
                        if vejo && dist < 7.0 {
                            g.estado = Estado::Prepara { t: 0.0 };
                            voz.write(Voz { qual: "trina", onde: p, volume: 0.5 });
                        }
                    }
                    Tipo::Serpe => {
                        if (g.alvo - p).with_y(0.0).length() > 0.6 && tc < 6.0 {
                            olhar = rumo(g.alvo);
                            anda = olhar * 1.3;
                            vira = 4.0;
                        } else {
                            g.alvo = mapa.resolve(g.casa + Vec3::new(g.dado.de(-3.0, 3.0), 0.0, g.dado.de(-2.5, 2.5)), 0.5);
                            g.estado = Estado::Calmo { t: 0.0 };
                        }
                        if vejo && dist < 7.5 {
                            g.folga = g.dado.de(0.8, 1.6);
                            g.estado = Estado::Caca;
                        }
                    }
                    Tipo::Peregrino if vejo && dist < 9.0 => {
                        g.folga = 0.8;
                        g.estado = Estado::Caca;
                    }
                    Tipo::Mao if vejo && dist < 2.7 => {
                        g.estado = Estado::Caca;
                        g.folga = 0.9;
                        voz.write(Voz { qual: "quebra", onde: p, volume: 0.6 });
                    }
                    Tipo::Mascarada if vejo && dist < 8.5 => {
                        g.estado = Estado::Caca;
                        g.outra = TROCA;
                        voz.write(Voz { qual: "madeira", onde: p, volume: 0.6 });
                    }
                    _ => {}
                }
            }
            Estado::Caca if !hv.viva() || dist > 17.0 => {
                g.alvo = g.casa;
                g.estado = Estado::Calmo { t: 0.0 };
            }
            Estado::Caca => {
                ini.manso = false;
                vira = 7.0;
                let volta = dir.cross(Vec3::Y) * g.lado;
                // o que há de solto ao alcance, até tantos quilos
                let pedra = |peso: f32| coisas.iter().filter(|x| cat.tipos[x.0.tipo].massa < peso && x.1.translation.y < 0.9).map(|x| x.1.translation).filter(|c| c.distance(p) < 2.4).min_by(|x, y| x.distance(p).total_cmp(&y.distance(p)));
                match g.tipo {
                    Tipo::Oco => {
                        // foi embora? volta para o serviço
                        g.conta = if vejo { 0.0 } else { g.conta + dt };
                        if g.conta > 4.0 {
                            (g.alvo, g.conta) = (g.casa, 0.0);
                            g.estado = Estado::Calmo { t: 0.0 };
                        } else if vejo && dist < 1.5 && g.folga <= 0.0 && vez {
                            fichas.0 += 1;
                            g.estado = Estado::Golpe { k: 0, t: 0.0, valeu: false };
                        } else if let Some(c) = pedra(6.0).filter(|_| g.outra <= 0.0 && vejo && dist > 2.8) {
                            // longe para o tapa, perto para a louça
                            (g.alvo, g.estado) = (c, Estado::Lanca { t: 0.0 });
                        } else if dist < 1.7 && g.folga > 0.0 {
                            anda = (volta - dir * 0.4) * 1.4;
                        } else {
                            olhar = rumo(hp);
                            anda = olhar * 3.0;
                        }
                        anda *= 1.0 - 0.65 * banho;
                    }
                    Tipo::Duelista => {
                        g.conta -= dt;
                        // a guarda abre e fecha: dá para ver, e dá para esperar
                        if (s * 1.3 + g.qual as f32).sin() > -0.25 && !m.arde {
                            ini.escudo = Some(g.frente);
                        }
                        if g.conta <= 0.0 {
                            g.conta = -1.0;
                            g.estado = Estado::Calmo { t: 0.0 };
                            voz.write(Voz { qual: "trinca", onde: p, volume: 0.6 });
                            cmd.write_message(Fato("parou:duelista".into()));
                        } else if g.folga <= 0.0 && vez && vejo && dist < 3.3 {
                            fichas.0 += 1;
                            g.estado = Estado::Golpe { k: if dist > 2.0 { 0 } else { 1 }, t: 0.0, valeu: false };
                        } else {
                            if g.dado.chance(dt * 0.4) {
                                g.lado = -g.lado;
                            }
                            anda = if !vejo || dist > 3.6 { rumo(hp) * 3.2 } else if dist < 2.2 { volta * 1.2 - dir * 2.4 } else { volta * 1.9 };
                            anda *= 0.8 + g.conta / 40.0;
                        }
                    }
                    Tipo::Serpe => {
                        olhar = rumo(hp);
                        if dist < 2.6 && g.folga <= 0.0 && vez && vejo {
                            fichas.0 += 1;
                            g.estado = Estado::Prepara { t: 0.0 };
                            voz.write(Voz { qual: "barro", onde: p, volume: 0.6 });
                        } else {
                            // sem vez, dá voltas por baixo
                            anda = if dist < 2.4 { volta * 2.6 } else { olhar * 3.7 };
                        }
                    }
                    Tipo::Peregrino => {
                        if g.visto {
                            ini.escudo = Some(dir);
                            vira = 0.0;
                        } else if vejo && dist < 1.7 && g.folga <= 0.0 && vez {
                            fichas.0 += 1;
                            g.estado = Estado::Golpe { k: 0, t: 0.0, valeu: false };
                            voz.write(Voz { qual: "fino", onde: p, volume: 0.7 });
                        } else if dist > 1.2 {
                            olhar = rumo(hp);
                            anda = olhar * 5.4;
                            vira = 20.0;
                        }
                    }
                    Tipo::Mao => {
                        let pedra = pedra(12.0);
                        if let Some(c) = pedra.filter(|_| g.outra <= 0.0 && vejo && dist > 3.2) {
                            g.alvo = c;
                            g.estado = Estado::Lanca { t: 0.0 };
                        } else if g.folga <= 0.0 && vez && vejo && dist < 3.4 {
                            fichas.0 += 1;
                            g.estado = Estado::Golpe { k: (dist > 1.8) as usize, t: 0.0, valeu: false };
                            voz.write(Voz { qual: "pesado", onde: p, volume: 0.5 });
                        } else {
                            olhar = rumo(hp);
                            anda = if dist < 1.6 { volta * 1.2 } else { olhar * 2.3 };
                        }
                    }
                    Tipo::Mascarada => {
                        // a cara muda sozinha, e muda também quando ela se assusta com a própria vida
                        if g.outra <= 0.0 {
                            g.outra = TROCA * g.dado.de(0.8, 1.2);
                            g.conta = (g.conta + if g.dado.chance(0.5) { 1.0 } else { 2.0 }) % 3.0;
                            g.folga = g.folga.max(0.7);
                            voz.write(Voz { qual: "ponto", onde: p, volume: 0.7 });
                        }
                        let cara = g.conta as usize;
                        if g.folga <= 0.0 && vez && vejo && dist < [3.4, 9.0, 2.2][cara] {
                            fichas.0 += 1;
                            g.estado = if cara == 1 { Estado::Prepara { t: 0.0 } } else { Estado::Golpe { k: cara / 2, t: 0.0, valeu: false } };
                        } else {
                            let longe = [2.4, 5.5, 1.8][cara];
                            olhar = if vejo { dir } else { rumo(hp) };
                            anda = if !vejo || dist > longe + 1.0 { rumo(hp) * [3.6, 2.4, 2.0][cara] } else if dist < longe - 0.4 { volta - dir * [2.0, 2.6, 0.5][cara] } else { volta * [2.8, 1.2, 0.8][cara] };
                        }
                    }
                }
            }
            Estado::Prepara { t: tp } => {
                let tp = tp + dt;
                vira = 8.0;
                g.estado = Estado::Prepara { t: tp };
                match g.tipo {
                    // a roupa se endireita e vira para você: dá tempo de largar o que não é seu e sair
                    Tipo::Oco if tp > 0.9 => (g.estado, g.folga) = (Estado::Caca, 0.4),
                    Tipo::Duelista if tp > CUMPRIMENTO => {
                        (g.conta, g.folga, g.estado) = (CORDA, g.dado.de(0.4, 1.0), Estado::Caca);
                    }
                    Tipo::Serpe => {
                        ini.aviso = Some(CALOMBO - tp + 0.12);
                        if tp < CALOMBO * 0.7 {
                            // cai um pouco depois de onde você está
                            g.alvo = mapa.resolve(hp + dir * 1.7, 0.5);
                        }
                        olhar = (g.alvo - p).with_y(0.0).normalize_or(dir);
                        if tp > CALOMBO {
                            g.estado = Estado::Voa { t: 0.0, de: p, ate: g.alvo, valeu: false };
                            voz.write(Voz { qual: "guincho", onde: p, volume: 0.8 });
                            faiscas.write(Faiscas { onde: p, dir: Vec3::Y, quantas: 12, forca: 2.6, brasa: 0.0 });
                        }
                    }
                    Tipo::Mascarada => {
                        ini.aviso = Some(0.9 - tp);
                        if tp < 0.55 {
                            g.alvo = hp;
                        }
                        if tp > 0.9 {
                            espirros.write(Espirro { onde: g.alvo.with_y(0.25), raio: 1.25, mistura: regras.mistura("agua", 1.1), de: Some(eu) });
                            voz.write(Voz { qual: "gole", onde: g.alvo, volume: 0.8 });
                            // o choro pesa: encharca, escorrega, e apaga o que estiver aceso
                            if hv.viva() && hp.distance(g.alvo) < 1.1 {
                                bate_no_heroi(&mut h, &mut hv, &Ataque { dano: 6.0, dir, de: p, forte: false }, eu, hp + Vec3::Y, &mut impactos);
                            }
                            g.descansa(0.9);
                        }
                    }
                    _ => {}
                }
            }
            Estado::Lanca { t: tp } => {
                let tp = tp + dt;
                (vira, olhar) = (8.0, if tp < 0.3 { (g.alvo - p).with_y(0.0).normalize_or(dir) } else { dir });
                ini.aviso = Some(0.62 - tp);
                g.estado = Estado::Lanca { t: tp };
                if tp > 0.62 {
                    // o que estiver ao alcance vai, e a conta da parábola é a mesma de quem arremessa
                    if let Some((c, x, mut vel)) = coisas.iter_mut().filter(|x| x.1.translation.distance(g.alvo) < 0.8 && cat.tipos[x.0.tipo].massa < 12.0).min_by(|x, y| x.1.translation.distance(g.alvo).total_cmp(&y.1.translation.distance(g.alvo))) {
                        let falta = hp + Vec3::Y * 0.9 - x.translation;
                        let tempo = (falta.xz().length() / if cat.tipos[c.tipo].massa > 5.0 { 8.0 } else { 11.0 }).max(0.2);
                        vel.0 = falta / tempo + Vec3::Y * 0.5 * GRAVIDADE * tempo;
                        voz.write(Voz { qual: "baque", onde: p, volume: 0.9 });
                        cmd.write_message(Fato(format!("jogou:{}", f.id)));
                    }
                    g.outra = g.dado.de(3.0, 5.0);
                    g.descansa(0.7);
                }
            }
            Estado::Golpe { k, t: tg, mut valeu } => {
                let b = &f.botes[k];
                let pressa = if g.tipo == Tipo::Duelista { 0.85 + g.conta.max(0.0) / 60.0 } else { 1.0 };
                let tg = tg + dt * pressa;
                vira = if tg < b.ativo.0 * 0.7 { 8.0 } else { 0.0 };
                if tg > b.ativo.0 - 0.10 && tg < b.ativo.1 && dist > 1.0 {
                    anda = g.frente * b.avanca;
                }
                if !valeu && tg < b.ativo.1 && !g.visto {
                    ini.aviso = Some((b.ativo.0 - tg) / pressa);
                }
                let mut aparado = false;
                if !g.visto && !valeu && tg > b.ativo.0 && tg < b.ativo.1 && dist < b.alcance && g.frente.dot(dir) > b.cone && vejo {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: p, forte: b.forte };
                    let r = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - dir * 0.4 + Vec3::Y * 1.1, &mut impactos);
                    aparado = r == Recebeu::Aparou;
                    if g.tipo == Tipo::Duelista && matches!(r, Recebeu::Aparou | Recebeu::Segurou) {
                        g.conta = (g.conta + 2.0).min(CORDA * 1.7);
                    }
                }
                if g.tipo == Tipo::Mao && k == 0 && tg > b.ativo.0 && tg - dt <= b.ativo.0 {
                    faiscas.write(Faiscas { onde: p + Vec3::Y * 0.1, dir: Vec3::Y * 0.6, quantas: 20, forca: 4.0, brasa: 0.3 });
                    voz.write(Voz { qual: "martelo", onde: p, volume: 0.9 });
                }
                g.estado = Estado::Golpe { k, t: tg, valeu };
                if aparado {
                    let quebrou = ini.aparado(30.0, eu, p, &mut impactos);
                    g.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 0.8 } };
                } else if tg > b.fim {
                    match b.segue.filter(|_| dist < b.alcance + 1.0) {
                        Some(k) => g.estado = Estado::Golpe { k, t: 0.0, valeu: false },
                        None => {
                            g.folga = match g.tipo { Tipo::Duelista => g.dado.de(0.7, 1.6), Tipo::Mascarada => g.dado.de(0.5, 1.2), _ => g.dado.de(0.9, 1.8) };
                            g.estado = Estado::Caca;
                        }
                    }
                }
            }
            Estado::Voa { t: tv, de, ate, mut valeu } => {
                let tv = tv + dt;
                olhar = (ate - de).with_y(0.0).normalize_or(g.frente);
                vira = 30.0;
                anda = (ate - de).with_y(0.0) / VOO;
                // no meio do arco ela passa por cima: acerta quem está onde ela sai e onde ela desce
                let baixo = (tv / VOO * PI).sin() < 0.92;
                if !valeu && baixo && hv.viva() && dist < 0.95 {
                    valeu = true;
                    let golpe = Ataque { dano: 15.0, dir: olhar, de: p, forte: true };
                    if bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp + Vec3::Y, &mut impactos) == Recebeu::Aparou {
                        ini.aparado(999.0, eu, p, &mut impactos);
                    }
                }
                g.estado = Estado::Voa { t: tv, de, ate, valeu };
                if tv > VOO {
                    voz.write(Voz { qual: "baque", onde: p, volume: 0.6 });
                    g.descansa(if valeu { 1.1 } else { 2.1 });
                    if ini.aberto() {
                        g.estado = Estado::Aberto { t: 0.0 };
                    }
                }
            }
            Estado::Respira { t: tr, dura } => {
                ini.manso = false;
                g.estado = Estado::Respira { t: tr + dt, dura };
                if tr > dura {
                    g.folga = g.folga.max(g.dado.de(0.8, 1.8));
                    g.estado = Estado::Caca;
                }
            }
            Estado::Treme { t: tt, dura } => g.estado = if tt > dura { Estado::Caca } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => {
                if ini.aberto() {
                    g.estado = Estado::Aberto { t: ta + dt };
                } else {
                    g.descansa(0.4);
                }
            }
            Estado::Cai { t: tc } => g.estado = Estado::Cai { t: tc + dt },
        }
        let calmo = matches!(g.estado, Estado::Calmo { .. });
        ini.fundo = ini.vivo() && g.fundo();
        ini.sumido = ini.fundo;
        ini.manso |= ini.fundo;
        ini.atacando = matches!(g.estado, Estado::Golpe { .. } | Estado::Voa { .. }) || matches!(g.estado, Estado::Prepara { .. }) && matches!(g.tipo, Tipo::Serpe | Tipo::Mascarada);
        ini.caca = ini.vivo() && !calmo;
        a.fantasma = !ini.vivo() || ini.fundo || matches!(g.estado, Estado::Voa { .. });
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda * if g.visto { 0.0 } else { 1.0 } + ini.empurra;
        g.fase += a.real.with_y(0.0).length() * dt;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
}

/// Os que têm corpo de gente.
fn anima(tempo: Res<Time>, mut q: Query<(&Mudado, &mut Animador, &Andador)>) {
    for (g, mut a, anda) in &mut q {
        let v = anda.real.with_y(0.0).length();
        match g.estado {
            // olhado, nem o tecido se mexe
            _ if g.visto => {
                let nome = a.atual.clone();
                if nome.is_empty() {
                    a.toca("parado", 0.0, 0.0, true);
                }
                a.ponto(if nome == "sopapo" { 0.25 } else { 0.4 });
            }
            Estado::Golpe { k, t, .. } => {
                let b = &g.tipo.ficha().botes[k];
                if t < 0.04 || a.atual != b.anim {
                    a.toca(b.anim, 0.08, b.vel, false);
                }
                a.ponto(t * b.vel);
            }
            Estado::Prepara { t } if g.tipo == Tipo::Duelista => {
                // a lâmina em pé na frente do rosto, e uma volta de pulso
                if t < 0.05 {
                    a.toca("defende", 0.25, 0.7, false);
                }
            }
            Estado::Lanca { t } => {
                if t < 0.04 {
                    a.toca("joga", 0.12, 1.0, false);
                }
                a.ponto(t * 0.8);
            }
            Estado::Prepara { t } if t < 0.05 => a.toca("guarda", 0.3, 0.6, true),
            Estado::Prepara { .. } => {}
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
                a.anda(v, rumo.x.atan2(rumo.z), 1.1, 0.2, tempo.delta_secs());
            }
            Estado::Calmo { .. } if g.tipo == Tipo::Oco => a.toca(["martela", "reza", "pega"][(g.alvo.x.abs() * 7.0) as usize % 3], 0.3, 0.6, true),
            Estado::Calmo { .. } if g.tipo == Tipo::Duelista && g.conta < 0.0 => {
                if a.atual != "apanha" {
                    a.toca("apanha", 0.5, 0.2, false);
                }
                a.ponto(0.35);
            }
            Estado::Calmo { .. } => a.toca("parado", 0.4, 0.4, true),
            _ => a.toca("guarda", 0.2, 0.9, true),
        }
    }
}

#[derive(Resource)]
struct Formas {
    ser: Handle<Ser>,
    dorso: Handle<Mesh>,
    cabeca: Handle<Mesh>,
    calombo: Handle<Mesh>,
    palma: Handle<Mesh>,
    falange: [Handle<Mesh>; 2],
    raiz: Handle<Mesh>,
    caras: Handle<Mesh>,
    braco: Handle<Mesh>,
}

const ELOS: usize = 7;

/// As peças de quem não tem corpo de gente, na ordem em que `monta` as cria.
#[derive(Component)]
struct Pecas(Vec<Entity>);

/// A chave nas costas do duelista.
#[derive(Component)]
struct Chave(Entity);

fn em(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut seres: ResMut<Assets<Ser>>) {
    let mut faz = |v: Verde| malhas.add(v.malha());
    // serpe: escama clara embaixo, crista de sal em cima
    let elo = Verde::default().bola(em(0.0, 0.0, 0.0), em(0.20, 0.17, 0.33), "5a8c80").bola(em(0.0, -0.07, 0.0), em(0.16, 0.11, 0.30), "d0a878").folha(em(0.0, 0.12, 0.08), em(0.0, 0.34, -0.12), 0.10, "f0e6cc");
    let mut cabeca = Verde::default().bola(em(0.0, 0.02, 0.10), em(0.24, 0.17, 0.32), "5a8c80").bola(em(0.0, -0.08, 0.14), em(0.20, 0.09, 0.28), "f4d8c0");
    for x in [-1.0, 1.0] {
        cabeca = cabeca.bola(em(x * 0.15, 0.10, 0.20), em(0.05, 0.05, 0.05), "fff0b8").bola(em(x * 0.17, 0.10, 0.235), em(0.022, 0.04, 0.022), "120c18");
        cabeca = cabeca.cano(&[(em(x * 0.12, 0.12, -0.06), 0.045), (em(x * 0.24, 0.26, -0.30), 0.0)], 5, "f0e6cc").cano(&[(em(x * 0.10, -0.06, 0.38), 0.022), (em(x * 0.11, -0.17, 0.41), 0.0)], 4, "f0e6cc");
    }
    let calombo = (0..9).fold(Verde::default(), |v, i| {
        let g = i as f32 * 2.4;
        let r = 0.05 * i as f32;
        v.bola(em(g.sin() * r, 0.02, g.cos() * r), em(0.17, 0.13 - 0.008 * i as f32, 0.17), ["a2947c", "80705e", "5a4a4a"][i % 3])
    });
    // mão: chapa, rebite, e o punho arrancado de onde estava
    let mut palma = Verde::default().caixa(em(0.0, 0.0, 0.0), em(0.74, 0.24, 0.66), "4a4454").caixa(em(0.0, 0.10, 0.02), em(0.60, 0.12, 0.50), "74687c").caixa(em(0.0, 0.17, 0.02), em(0.20, 0.04, 0.34), "b86048");
    for (x, z) in [(-0.25, -0.20), (0.25, -0.20), (-0.25, 0.22), (0.25, 0.22)] {
        palma = palma.bola(em(x, 0.17, z), Vec3::splat(0.035), "d0a878");
    }
    palma = palma.cano(&[(em(0.0, 0.02, -0.30), 0.21), (em(0.0, 0.04, -0.46), 0.24), (em(0.0, 0.04, -0.56), 0.20), (em(0.0, 0.04, -0.54), 0.0)], 8, "3a3040");
    for (x, y) in [(-0.10, 0.10), (0.09, 0.02), (0.0, -0.06)] {
        palma = palma.cano(&[(em(x, y, -0.50), 0.035), (em(x * 1.6, y - 0.04, -0.74), 0.03), (em(x * 2.4, y - 0.16, -0.86), 0.0)], 5, "8f4448");
    }
    let falange = |l: f32, a: f32, b: f32| Verde::default().bola(Vec3::ZERO, Vec3::splat(a * 1.1), "d0a878").cano(&[(Vec3::Z * 0.04, a), (Vec3::Z * (l - 0.04), b), (Vec3::Z * l, b * 0.6), (Vec3::Z * (l + 0.01), 0.0)], 6, "74687c").caixa(em(0.0, a * 0.75, l * 0.5), em(a * 0.9, a * 0.5, l * 0.6), "4a4454");
    // mascarada: uma raiz torcida, e as três caras num eixo só
    let mut raiz = Verde::default();
    for i in 0..7 {
        let g = i as f32 / 7.0 * TAU;
        let r = |y: f32, r: f32, t: f32| em((g + t).sin() * r, y, (g + t).cos() * r);
        raiz = raiz.cano(&[(r(0.0, 0.46, 0.0), 0.015), (r(0.10, 0.30, 0.3), 0.05), (r(0.45, 0.15, 0.9), 0.075), (r(0.85, 0.10, 1.6), 0.06), (r(1.12, 0.05, 2.2), 0.045)], 5, if i % 2 == 0 { crate::verde::CASCA } else { crate::verde::MIOLO });
    }
    for i in 0..6 {
        let g = i as f32 * 1.1;
        raiz = raiz.folha(em(g.sin() * 0.10, 0.95, g.cos() * 0.10), em(g.sin() * 0.40, 0.80, g.cos() * 0.40), 0.16, crate::verde::FOLHAS[i % 3]);
    }
    let mut caras = Verde::default().cano(&[(em(0.0, -0.22, 0.0), 0.06), (em(0.0, 0.30, 0.0), 0.05)], 6, crate::verde::CASCA);
    for (i, (cor, luz)) in [("f7bd6a", "fff0b8"), ("8fb4c4", "d6e6da"), ("c42818", "e08a50")].into_iter().enumerate() {
        let mut c = Verde::default().bola(em(0.0, 0.04, 0.10), em(0.23, 0.29, 0.10), cor).bola(em(0.0, 0.10, 0.155), em(0.05, 0.12, 0.06), luz);
        for x in [-1.0, 1.0] {
            let olho = match i { 0 => vec![(0.05, 0.10), (0.09, 0.14), (0.14, 0.10)], 1 => vec![(0.05, 0.13), (0.09, 0.09), (0.14, 0.06)], _ => vec![(0.04, 0.06), (0.09, 0.11), (0.15, 0.17)] };
            c = c.cano(&olho.iter().map(|(a, y)| (em(x * a, *y, 0.20 - a * 0.35), 0.022)).collect::<Vec<_>>(), 4, "120c18");
            if i == 1 {
                c = c.cano(&[(em(x * 0.09, 0.06, 0.185), 0.014), (em(x * 0.10, -0.12, 0.165), 0.022)], 4, "5a7a9e");
            }
            if i == 2 {
                c = c.cano(&[(em(x * 0.12, 0.26, 0.08), 0.045), (em(x * 0.24, 0.46, 0.06), 0.0)], 5, "5a3a2a").cano(&[(em(x * 0.07, -0.13, 0.19), 0.022), (em(x * 0.07, -0.05, 0.21), 0.0)], 4, "fff0b8");
            }
        }
        let boca: Vec<(Vec3, f32)> = (0..=6).map(|k| k as f32 / 3.0 - 1.0).map(|u| (em(u * 0.11, match i { 0 => -0.15 + 0.07 * u * u, 1 => -0.11 - 0.06 * u * u, _ => -0.13 }, 0.185 - 0.03 * u * u), 0.022)).collect();
        c = c.cano(&boca, 4, "120c18");
        c.gira(Quat::from_rotation_y(i as f32 * TAU / 3.0), Vec3::ZERO);
        caras.junta(c);
    }
    let braco = Verde::default().cano(&[(Vec3::ZERO, 0.06), (em(0.0, 0.05, 0.35), 0.055), (em(0.0, -0.02, 0.75), 0.04), (em(0.0, -0.10, 1.05), 0.0)], 5, crate::verde::MIOLO).folha(em(0.0, 0.03, 0.5), em(0.12, 0.16, 0.62), 0.10, crate::verde::FOLHAS[1]);
    let f = Formas {
        ser: seres.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() })),
        dorso: faz(elo),
        cabeca: faz(cabeca),
        calombo: faz(calombo),
        palma: faz(palma),
        falange: [faz(falange(0.42, 0.105, 0.085)), faz(falange(0.40, 0.085, 0.050))],
        raiz: faz(raiz),
        caras: faz(caras),
        braco: faz(braco),
    };
    cmd.insert_resource(f);
}

fn monta(mut cmd: Commands, novos: Query<(Entity, &Mudado), Added<Mudado>>, f: Res<Formas>) {
    for (e, g) in novos.iter().filter(|x| !x.1.tipo.gente()) {
        let mut v: Vec<Entity> = vec![];
        let mut peca = |m: &Handle<Mesh>, pai: Entity| {
            v.push(cmd.spawn((Mesh3d(m.clone()), MeshMaterial3d(f.ser.clone()), Transform::default(), Visibility::default(), ChildOf(pai))).id());
            v[v.len() - 1]
        };
        match g.tipo {
            Tipo::Serpe => {
                peca(&f.calombo, e);
                peca(&f.cabeca, e);
                (1..ELOS).for_each(|_| _ = peca(&f.dorso, e));
            }
            Tipo::Mao => {
                let palma = peca(&f.palma, e);
                for _ in 0..5 {
                    let base = peca(&f.falange[0], palma);
                    peca(&f.falange[1], base);
                }
            }
            _ => {
                let raiz = peca(&f.raiz, e);
                peca(&f.caras, raiz);
                (0..2).for_each(|_| _ = peca(&f.braco, raiz));
            }
        }
        cmd.entity(e).insert(Pecas(v));
    }
}

fn mexe(tempo: Res<Time>, mut q: Query<(&Mudado, &Pecas, &Transform, &Inimigo)>, mut ts: Query<(&mut Transform, &mut Visibility), Without<Mudado>>, chaves: Query<(Entity, &Chave)>, donos: Query<&Mudado>) {
    let s = tempo.elapsed_secs();
    let dt = tempo.delta_secs();
    for (e, c) in &chaves {
        // a chave gira enquanto há corda, e quanto mais corda mais depressa
        if let (Ok((mut t, _)), Ok(g)) = (ts.get_mut(e), donos.get(c.0)) {
            if !matches!(g.estado, Estado::Calmo { .. } | Estado::Cai { .. }) {
                t.rotate_local_z(dt * (1.5 + g.conta.max(0.0) * 0.45));
            }
        }
    }
    for (g, pc, t, ini) in &mut q {
        let mut poe = |i: usize, x: Transform, vis: bool| {
            if let Ok((mut o, mut v)) = ts.get_mut(pc.0[i]) {
                *o = x;
                v.set_if_neq(if vis { Visibility::Inherited } else { Visibility::Hidden });
            }
        };
        let caido = matches!(g.estado, Estado::Cai { .. });
        match g.tipo {
            Tipo::Serpe => {
                let fundo = g.fundo();
                let brabo = matches!(g.estado, Estado::Prepara { .. });
                let k = if brabo { 1.35 + 0.18 * (s * 38.0).sin() } else { 0.85 + 0.10 * (s * 7.0).sin() };
                poe(0, Transform::from_scale(em(k, if brabo { 1.8 } else { 1.0 }, k)).with_rotation(Quat::from_rotation_y(g.fase * 2.0)), fundo);
                let volta = t.rotation.inverse();
                // onde está o elo `i`: no ar, cada um repete o caminho da cabeça um pouco depois
                let ponto = |i: f32| match g.estado {
                    Estado::Voa { t: tv, de, ate, .. } => {
                        let u = tv / VOO - i * 0.078;
                        volta * (de.lerp(ate, u) + Vec3::Y * (1.75 * (u.clamp(-0.3, 1.0) * PI).sin()) - t.translation)
                    }
                    _ => {
                        let onda = if caido { 0.12 } else { 0.16 + 0.05 * (s * 9.0).sin() };
                        em((i * 1.1 + if caido { 0.0 } else { s * 7.0 }).sin() * onda * (0.4 + i * 0.2), if caido { 0.08 } else { 0.15 + 0.10 * (s * 11.0 - i).sin().max(0.0) }, 0.5 - i * 0.27)
                    }
                };
                for i in 0..ELOS {
                    let p = ponto(i as f32);
                    let frente = ponto(i as f32 - 0.6) - p;
                    let olha = Transform::from_translation(p + ini.sacode).looking_to(-frente.normalize_or(Vec3::Z), Vec3::Y);
                    poe(1 + i, olha.with_scale(Vec3::splat(1.0 - 0.10 * (i as f32 - 1.0).max(0.0))), !fundo && p.y > -0.25);
                }
            }
            Tipo::Mao => {
                // parada, é uma mão largada de palma para cima. Andando, os dedos vão um depois do outro
                let morta = caido || matches!(g.estado, Estado::Calmo { .. });
                let (mut y, mut arfa, mut fecha) = (0.46 + 0.03 * (g.fase * 6.0).sin(), 0.0f32, 0.0f32);
                match g.estado {
                    Estado::Golpe { k: 0, t, .. } => {
                        let sobe = (t / 0.62).min(1.0);
                        let cai = ((t - 0.72) / 0.10).clamp(0.0, 1.0);
                        (y, arfa, fecha) = (0.46 + 1.05 * sobe * (1.0 - cai) - 0.26 * cai, -0.75 * sobe * (1.0 - cai), -0.9 * sobe);
                    }
                    Estado::Golpe { t, .. } => {
                        let abre = (t / 0.45).min(1.0);
                        let pega = ((t - 0.6) / 0.15).clamp(0.0, 1.0);
                        (y, arfa, fecha) = (0.46 + 0.35 * abre, -0.9 * abre * (1.0 - pega), -0.7 * abre * (1.0 - pega) + 0.9 * pega);
                    }
                    Estado::Lanca { t } => (y, arfa, fecha) = (0.62, 0.25, if t < 0.5 { 0.7 } else { -0.8 }),
                    Estado::Aberto { .. } | Estado::Treme { .. } => (y, arfa) = (0.34, 0.20 * (s * 20.0).sin()),
                    _ => {}
                }
                let corpo = if morta { Transform::from_xyz(0.0, 0.16, 0.0).with_rotation(Quat::from_rotation_z(PI)) } else { Transform::from_xyz(0.0, y, 0.0).with_rotation(Quat::from_rotation_x(arfa)) };
                poe(0, Transform { translation: corpo.translation + ini.sacode, ..corpo }, true);
                for i in 0..5 {
                    // quatro na frente e o polegar de lado
                    let (base, giro) = if i == 4 { (em(0.40, -0.02, -0.06), 1.15) } else { (em(-0.29 + 0.193 * i as f32, 0.0, 0.32), -0.20 + 0.13 * i as f32) };
                    let passo = (g.fase * 5.0 + i as f32 * 1.7).sin();
                    let solto = 0.10 * (s * 1.3 + i as f32).sin();
                    let (alto, dobra) = if morta { (0.45 + 0.1 * i as f32 % 0.3, 0.9) } else { (-0.42 + 0.22 * passo + fecha * 0.5 + solto * 0.3, 1.55 - 0.25 * passo + fecha * 0.6) };
                    // de barriga para cima, dobrar é para o outro lado
                    let sinal: f32 = if morta { -1.0 } else { 1.0 };
                    poe(1 + i * 2, Transform::from_translation(base).with_rotation(Quat::from_rotation_y(giro) * Quat::from_rotation_x(alto * if morta { 1.0 } else { 1.0 })), true);
                    poe(2 + i * 2, Transform::from_xyz(0.0, 0.0, 0.42).with_rotation(Quat::from_rotation_x(dobra * sinal.max(0.0) + if morta { 0.7 } else { 0.0 })), true);
                }
            }
            Tipo::Mascarada => {
                let cara = g.conta;
                let (mut pende, mut sobe, mut bracos) = (0.06 * (s * 2.0 + g.casa.x).sin(), 0.0, [0.4f32, 0.4]);
                match g.estado {
                    Estado::Golpe { k, t, .. } => {
                        let b = &MASCARADA.botes[k];
                        let arma = (t / b.ativo.0).min(1.0);
                        let bate = ((t - b.ativo.0) / 0.10).clamp(0.0, 1.0);
                        pende = -0.35 * arma * (1.0 - bate) + 0.55 * bate * (1.0 - (t - b.ativo.1).max(0.0));
                        let x = -1.9 * arma * (1.0 - bate) + 0.5 * bate;
                        bracos = if k == 0 { [x, 0.3] } else { [x, x] };
                    }
                    Estado::Prepara { t } => (pende, bracos, sobe) = (-0.25, [-1.5, -1.5], 0.04 * (t * 40.0).sin()),
                    Estado::Aberto { .. } => (pende, bracos) = (0.6, [0.9, 0.9]),
                    Estado::Cai { t } => (pende, bracos) = (1.45 * (t / 0.4).min(1.0), [0.9, 0.9]),
                    _ => {}
                }
                let pulo = 0.05 * (g.fase * 5.0).sin().abs();
                poe(0, Transform::from_translation(em(0.0, pulo + sobe, 0.0) + ini.sacode).with_rotation(Quat::from_rotation_x(pende)), true);
                // a cara da vez vai para a frente num estalo
                // vista de cima e de lado, a cara fica a meio caminho entre quem ela encara e quem olha
                let quer = -cara * TAU / 3.0 - 0.6 * g.frente.x.atan2(g.frente.z);
                let giro = ts.get(pc.0[1]).map_or(quer, |x| x.0.rotation.to_euler(EulerRot::YXZ).0);
                let falta = (quer - giro + PI).rem_euclid(TAU) - PI;
                let mut poe = |i: usize, x: Transform| _ = ts.get_mut(pc.0[i]).map(|mut o| *o.0 = x);
                poe(1, Transform::from_xyz(0.0, 1.32, 0.0).with_rotation(Quat::from_rotation_y(giro + falta * suave(14.0, dt)) * Quat::from_rotation_z(0.0)));
                for (i, x) in [-1.0f32, 1.0].into_iter().enumerate() {
                    poe(2 + i, Transform::from_xyz(x * 0.12, 0.92, 0.04).with_rotation(Quat::from_rotation_y(x * 0.45) * Quat::from_rotation_x(bracos[i] + 0.1 * (s * 3.0 + x).sin())));
                }
            }
            _ => {}
        }
    }
}

/// O que faz de um corpo de gente outra coisa.
fn veste(mut cmd: Commands, novos: Query<(Entity, &Mudado, &Animador), Added<Animador>>, filhos: Query<&Children>, materiais: Query<&bevy::gltf::GltfMaterialName>, f: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (e, g, a) in &novos {
        if g.tipo != Tipo::Oco {
            for x in filhos.iter_descendants(e) {
                if materiais.get(x).is_ok_and(|n| ["cabelo", "olho", "pelo", "casco", "lenco"].contains(&n.0.as_str()) || g.tipo == Tipo::Peregrino && n.0 == "cabeca") {
                    cmd.entity(x).insert(Visibility::Hidden);
                }
            }
        }
        let mut poe = |osso: &str, corpo: bool, v: Verde| {
            let lugar = if corpo { a.prende(osso, Transform::IDENTITY) } else { a.osso(osso).map(|o| (o, Transform::default())) };
            lugar.map(|(o, t)| cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(f.ser.clone()), t, ChildOf(o))).id())
        };
        let aqui = |y: f32, r: f32| (Vec3::Y * y, r);
        match g.tipo {
            // o escuro de dentro da gola
            Tipo::Oco => _ = poe("spine_03", true, Verde::default().cano(&[aqui(1.50, 0.105), aqui(1.565, 0.095), aqui(1.55, 0.0)], 8, "120c18")),
            Tipo::Duelista => {
                // rosto de chapa com uma fresta, penacho, e a lâmina fina
                let mut cara = Verde::default().bola(em(0.0, 1.74, 0.045), em(0.105, 0.135, 0.115), "8fb4c4").caixa(em(0.0, 1.76, 0.155), em(0.12, 0.022, 0.02), "120c18").caixa(em(0.0, 1.69, 0.155), em(0.018, 0.09, 0.02), "5a7a9e");
                cara = cara.cano(&[(em(0.0, 1.86, 0.04), 0.030), (em(0.0, 1.98, -0.04), 0.050), (em(0.0, 1.97, -0.20), 0.035), (em(0.0, 1.84, -0.30), 0.0)], 5, "c42818");
                poe("head", true, cara);
                poe("spine_03", true, Verde::default().cano(&[aqui(1.18, 0.150), aqui(1.34, 0.185), aqui(1.50, 0.175), aqui(1.57, 0.09)], 9, "5a7a9e").cano(&[(em(0.0, 1.34, -0.16), 0.030), (em(0.0, 1.34, -0.30), 0.026)], 6, "a8794a").bola(em(0.0, 1.40, 0.175), Vec3::splat(0.035), "f7bd6a"));
                poe("pelvis", true, Verde::default().cano(&[aqui(1.12, 0.150), aqui(0.98, 0.185), aqui(0.84, 0.235), aqui(0.85, 0.20)], 9, "8f4448"));
                poe("hand_r", false, Verde::default().cano(&[(em(-0.031, 0.12, -0.08), 0.022), (em(-0.031, 0.12, 0.08), 0.020)], 5, "5a3a2a").bola(em(-0.031, 0.12, 0.10), em(0.07, 0.07, 0.03), "f7bd6a").cano(&[(em(-0.031, 0.12, 0.10), 0.018), (em(-0.031, 0.13, 1.10), 0.004)], 4, "d6e6da"));
                // duas argolas numa haste: a chave
                let argola = |x: f32| (0..=8).map(|k| (k as f32 / 8.0 * TAU).sin_cos()).map(|(s, c)| (em(x + s * 0.075, c * 0.055, -0.40), 0.018)).collect::<Vec<_>>();
                let chave = Verde::default().cano(&[(em(0.0, 0.0, -0.26), 0.020), (em(0.0, 0.0, -0.40), 0.020)], 5, "f7bd6a").cano(&argola(-0.09), 4, "f7bd6a").cano(&argola(0.09), 4, "f7bd6a");
                if let Some((o, t)) = a.prende("spine_03", Transform::from_xyz(0.0, 1.34, 0.0)) {
                    cmd.spawn((Chave(e), Mesh3d(malhas.add(chave.malha())), MeshMaterial3d(f.ser.clone()), t, ChildOf(o)));
                }
            }
            _ => {
                // capuz sem rosto, com um risco claro; manto até o chão, com as pregas em pé
                let mut capuz = Verde::default().bola(em(0.0, 1.76, 0.0), em(0.165, 0.195, 0.175), "3c3c4c").bola(em(0.0, 1.73, 0.075), em(0.115, 0.145, 0.115), "120c18").cano(&[(em(0.0, 1.90, -0.04), 0.07), (em(0.0, 1.99, -0.16), 0.0)], 5, "3c3c4c");
                capuz = capuz.cano(&[(em(0.0, 1.82, 0.182), 0.010), (em(0.012, 1.66, 0.188), 0.012)], 4, "d6e6da");
                poe("head", true, capuz);
                poe("spine_03", true, Verde::default().cano(&[aqui(1.10, 0.200), aqui(1.32, 0.250), aqui(1.52, 0.235), aqui(1.64, 0.10)], 10, "3c3c4c").cano(&[aqui(1.13, 0.215), aqui(1.09, 0.215)], 10, "8fb4c4"));
                let mut saia = Verde::default();
                for k in 0..11 {
                    let r = Vec3::new((k as f32 / 11.0 * TAU).cos(), 0.0, (k as f32 / 11.0 * TAU).sin());
                    saia = saia.cano(&[(r * 0.13 + Vec3::Y * 1.12, 0.060), (r * 0.20 + Vec3::Y * 0.62, 0.075), (r * 0.27 + Vec3::Y * 0.10, 0.085), (r * 0.26 + Vec3::Y * 0.10, 0.0)], 5, if k % 2 == 0 { "3c3c4c" } else { "2c3c54" });
                }
                poe("pelvis", true, saia);
                // bastão de quem anda muito, com um sino que não toca
                poe("hand_l", false, Verde::default().cano(&[(em(0.031, 0.12, -0.75), 0.022), (em(0.031, 0.12, 0.85), 0.026)], 5, "5a4430").cano(&[(em(0.031, 0.05, 0.80), 0.05), (em(0.031, 0.02, 0.80), 0.06), (em(0.031, 0.03, 0.80), 0.0)], 6, "8fb4c4"));
            }
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn todo_golpe_avisa_a_tempo() {
        for t in TODOS {
            let f = t.ficha();
            let segue: Vec<usize> = f.botes.iter().filter_map(|b| b.segue).collect();
            for (k, b) in f.botes.iter().enumerate() {
                assert!(b.ativo.0 < b.ativo.1 && b.ativo.1 < b.fim, "{} {k}", f.id);
                // quem emenda já avisou no primeiro; a resposta do duelista vem de um golpe seu
                let curto = segue.contains(&k) || t == Tipo::Duelista && k == 4;
                assert!(curto || b.ativo.0 >= 0.33, "{} {k}: {} s de aviso", f.id, b.ativo.0);
            }
            crate::materia::Regras::carrega().material(f.material);
        }
        // do calombo parar até ela chegar dá para sair do lugar
        assert!(CALOMBO * 0.3 + VOO * 0.4 > 0.4);
    }
}
