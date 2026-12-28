//! Quem mora nos andares que não são de Karvan. A gente de Selvara: elfos que embarcaram para levar a imagem de Elyndra e nunca desceram da nave. Os que estão aqui são netos dos
//! netos. Eles moram neste andar, e quem está no lugar errado é o jogador.
//!
//! Ninguém aqui é inimigo por ser quem é. Cada um tem um `animo` com o jogador, que sobe e desce pelo que ELE VIU: planta quebrada,
//! fogo, roubo, gente ferida; ou planta regada, fogo apagado, bicho acarinhado. O humor passa de um para o outro só de perto.
//! Em Ossara vale o mesmo, com outros costumes: o que se guarda é a água, não se corre perto dos velhos, e confiança se ganha ouvindo.
//! Em Nocthera o que se guarda é a luz: apagar uma lamparina na frente deles é desaforo, e acender uma é gentileza. Quem cuida delas
//! acende de novo o que você apagou.
//! Na Ruína ninguém guarda nada por muito tempo, nem raiva: longe da vista, o humor deles volta para o meio. Vale para a briga e para a amizade.
//! Daí sai o resto sozinho: dá para atravessar em paz, dá para ter a casa inteira atrás de você, e dá para ter só metade.
use bevy::prelude::*;

use crate::andar::{Dado, Papel, Povo};
use crate::balao::Diz;
use crate::boneco::{Animador, Corpo};
use crate::camera::suave;
use crate::coisa::{Catalogo, Coisa, Quebrou};
use crate::comando::Fase;
use crate::falas::{frases, historias, Sobre};
use crate::fatos::Fato;
use crate::jornada::Jornada;
use crate::lume::{Lamparina, Mexe};
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::idolo::Idolo;
use crate::impacto::{Impacto, Tipo};
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{curva, Armas, Ataque, Postura};
use crate::mapa::{Mapa, Piso};
use crate::materia::{Acontece, Materia, Regras};
use crate::mundo::{Aconteceu, Espirro, Presenca};
use crate::partida::{self, curto, v3};
use crate::ser::{Ser, Veste};
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::Vida;

/// Abaixo disto, quem briga briga e quem não briga foge.
const BASTA: f32 = -0.5;
/// Acima disto, é gente de confiança.
const AMIGO: f32 = 0.5;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Tarefa {
    /// só estar ali, olhando em volta
    Fica,
    Rega,
    Reza,
    Apaga,
    /// tira o pó de um avô, ou limpa o vidro de uma lamparina
    Cuida,
    /// acende uma lamparina
    Acende,
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// vai até `onde`, faz o que tem que fazer por `t` segundos, e escolhe outra coisa
    Vive { onde: Vec3, faz: Tarefa, t: f32 },
    /// parado, de frente para o jogador, com a arma na mão
    Avisa { t: f32 },
    Persegue,
    Bate { qual: usize, t: f32, valeu: bool },
    Recua { t: f32 },
    Treme { t: f32, dura: f32 },
    Aberto { t: f32 },
    Foge { t: f32 },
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

/// 0 e 1: lança. 2: enxada.
const BATIDAS: [Batida; 3] = [
    Batida { anim: "estoca", vel: 0.42, ativo: (0.44, 0.66), fim: 1.15, alcance: 2.5, cone: 0.75, dano: 13.0 },
    Batida { anim: "giro", vel: 0.66, ativo: (0.60, 0.98), fim: 1.55, alcance: 2.3, cone: -0.2, dano: 15.0 },
    Batida { anim: "golpe1", vel: 0.34, ativo: (0.42, 0.76), fim: 1.30, alcance: 1.9, cone: 0.35, dano: 9.0 },
];

#[derive(Component)]
pub struct Elfo {
    estado: Estado,
    frente: Vec3,
    pub papel: Papel,
    /// 1 Selvara, 2 Ossara, 3 Nocthera, 4 a Ruína, 5 Aureon, como em `andar::casa`
    povo: usize,
    /// a posição em `Povo::moradores`
    qual: usize,
    casa: Vec3,
    /// -1: quer você morto; 1: divide a comida
    pub animo: f32,
    /// quantas histórias já contou
    conta: usize,
    /// segundos até poder falar por conta própria de novo
    calado: f32,
    folga: f32,
    escala: f32,
    /// para onde está fugindo
    fuga: Vec3,
    dado: Dado,
}

/// O jogador puxou conversa com alguém.
#[derive(Message, Clone, Copy)]
pub struct Conversa(pub Entity);

pub fn plugin(app: &mut App) {
    app.add_message::<Conversa>()
        .add_systems(Startup, povoa)
        .add_systems(Update, (repara, conversa, pensa, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, veste.in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todos no lugar. Os que estão em `de` voltam como estavam.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Morador]) {
    for (qual, x) in povo.moradores.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let onde = s.map_or(x.onde, |s| s.onde.into());
        let (escala, cheia) = match x.papel {
            Papel::Vigia => (1.02, 95.0),
            Papel::Crianca => (0.66, 40.0),
            _ => (0.97, 60.0),
        };
        let mut dado = Dado::novo(x.onde.x * 3.7 + x.onde.z, 800 + qual as u64);
        let g = dado.de(0.0, std::f32::consts::TAU);
        let mut a = Andador::novo(0.32 * escala, 1.8 * escala, Camada::Corpo);
        a.fantasma = caiu;
        let vida = Vida { atual: cheia * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(cheia) };
        let e = cmd
            .spawn((
                Elfo {
                    estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Vive { onde, faz: Tarefa::Fica, t: dado.de(0.5, 3.0) } },
                    frente: Vec3::new(g.sin(), 0.0, g.cos()),
                    papel: x.papel,
                    povo: povo.casa,
                    qual,
                    casa: x.onde,
                    animo: s.map_or(if x.papel == Papel::Vigia { -0.1 } else { 0.0 }, |s| s.animo.clamp(-1.0, 1.0)),
                    conta: s.map_or(qual, |s| s.conta),
                    calado: dado.de(2.0, 8.0),
                    folga: 0.0,
                    escala,
                    fuga: x.onde,
                    dado,
                },
                Corpo { arquivo: "heroi.glb", escala },
                Veste([ELFO, OSSARA, NOCTHERA, RUINA, AUREON][povo.casa.clamp(1, 5) - 1] + (x.onde.x.to_bits() ^ x.onde.z.to_bits().rotate_left(7)) % 9973),
                Transform::from_translation(onde),
                Visibility::default(),
                a,
            ))
            .id();
        // criança não entra na conta da luta: nem mira, nem golpe, nem fogo chegam nela
        if x.papel != Papel::Crianca {
            let (id, nomes) = match povo.casa {
                5 => ("aureon", ["Vigia de Aureon", "Quem mede", "Quem reza"]),
                4 => ("sem_nome", ["Vigia da Ruína", "Quem varre", "Quem reza"]),
                3 => ("nocthera", ["Vigia de Nocthera", "Quem cuida das luzes", "Quem reza"]),
                2 => ("ossara", ["Vigia de Ossara", "Quem guarda a água", "Quem reza"]),
                _ => ("elfo", ["Vigia de Selvara", "Quem cuida das plantas", "Quem reza"]),
            };
            let nome = nomes[match x.papel {
                Papel::Vigia => 0,
                Papel::Jardineiro => 1,
                _ => 2,
            }];
            let mut ini = Inimigo::novo(id, nome, 0.36, 1.85, Postura::nova(if x.papel == Papel::Vigia { 60.0 } else { 30.0 }, 3.0));
            ini.refaz(caiu);
            ini.manso = true;
            let m = Materia::gente(r);
            cmd.entity(e).insert((ini, vida, s.map_or(m.clone(), |s| s.corpo.em(r, m)), Presenca { raio: 0.35, meio: 0.9, no_chao: true }));
        }
    }
}

impl Elfo {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: Option<&Vida>, m: Option<&Materia>) -> partida::Morador {
        partida::Morador {
            qual: self.qual,
            // no meio da briga, volta para o lugar dele: ninguém abre a partida já apanhando
            onde: v3(if matches!(self.estado, Estado::Vive { .. } | Estado::Avisa { .. } | Estado::Foge { .. } | Estado::Cai { .. }) { t.translation } else { self.casa }),
            animo: curto(self.animo),
            vida: curto(v.map_or(1.0, |v| v.fracao())),
            caiu: matches!(self.estado, Estado::Cai { .. }),
            conta: self.conta,
            corpo: m.map_or(partida::Corpo::default(), |m| partida::Corpo::de(r, m)),
        }
    }
    /// Uma linha para os roteiros de teste.
    pub fn resume(&self) -> String {
        let e = format!("{:?}", self.estado);
        format!("{:?} {:.2} {}", self.papel, self.animo, e.split([' ', '{']).next().unwrap_or(""))
    }
    fn briga(&self) -> bool {
        matches!(self.papel, Papel::Vigia | Papel::Jardineiro)
    }
    /// Dá para conversar com ele agora?
    pub fn ouve(&self) -> bool {
        self.animo > BASTA && matches!(self.estado, Estado::Vive { .. })
    }
    fn alto(&self) -> f32 {
        2.15 * self.escala
    }
    fn vira(&mut self, para: Vec3, rapidez: f32, dt: f32) {
        self.frente = self.frente.lerp(para.with_y(0.0).normalize_or(self.frente), suave(rapidez, dt)).normalize_or(self.frente);
    }
    fn diz(&mut self, eu: Entity, sobre: Sobre, v: &mut MessageWriter<Diz>) {
        self.calado = 9.0 + self.dado.de(0.0, 9.0);
        v.write(Diz { quem: eu, alto: self.alto(), texto: (*self.dado.um(frases(self.povo, sobre))).into() });
    }
}

/// O que cada um viu, e o que isso muda. Só conta o que aconteceu perto dele e sem parede no meio.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn repara(
    tempo: Res<Time>,
    mapa: Res<Mapa>,
    (cat, regras): (Res<Catalogo>, Res<Regras>),
    heroi: Single<&Transform, With<Heroi>>,
    (mut golpes, mut quebras, mut mundo, mut fatos): (MessageReader<Impacto>, MessageReader<Quebrou>, MessageReader<Aconteceu>, MessageReader<Fato>),
    vasos: Query<(Entity, &Coisa, &Transform, &Materia)>,
    mut q: Query<(Entity, &mut Elfo, &Transform)>,
    mut diz: MessageWriter<Diz>,
    mut regados: Local<Vec<Entity>>,
    mut fogo: Local<f32>,
) {
    if q.is_empty() {
        (golpes.clear(), quebras.clear(), mundo.clear(), fatos.clear());
        return;
    }
    let h = heroi.translation;
    // (onde foi, quanto muda, de quem é a dor, o que se diz)
    let mut casos: Vec<(Vec3, f32, Option<Entity>, Sobre)> = vec![];
    for g in golpes.read().filter(|g| matches!(g.tipo, Tipo::Acerta | Tipo::Contra | Tipo::Aberto)) {
        match g.id {
            "elfo" | "ossara" | "nocthera" | "sem_nome" | "aureon" => casos.push((g.onde, -0.35, g.quem, Sobre::Bateu)),
            "elyndra" | "aureth" | "sylth" | "nhevar" => casos.push((g.onde, -0.14, None, Sobre::NaImagem)),
            _ => {}
        }
    }
    let povo = q.iter().next().map_or(0, |x| x.1.povo);
    let sal = povo == 2;
    let moita = cat.acha("moita");
    let guardam = if sal { cat.acha("moringa") } else { moita };
    for q in quebras.read().filter(|q| (q.tipo == guardam || povo == 4) && q.onde.distance(h) < 7.0) {
        casos.push((q.onde, if povo == 4 { -0.16 } else if q.por_fogo { -0.2 } else { -0.35 }, None, Sobre::Estragou));
    }
    *fogo -= tempo.delta_secs();
    for a in mundo.read() {
        match a.o {
            // fogo que começa perto de você é culpa sua, com ou sem razão
            Acontece::Pegou(_) if a.onde.distance(h) < 6.5 && *fogo <= 0.0 => {
                *fogo = 1.6;
                // num lugar de madeira é o pior que há; num de pedra, é só falta de cuidado
                casos.push((a.onde, if povo == 1 { -0.28 } else { -0.06 }, None, Sobre::Fogo));
            }
            Acontece::Apagou(_) if a.onde.distance(h) < 3.5 && *fogo <= 0.8 => {
                *fogo = 1.6;
                casos.push((a.onde, if povo == 1 { 0.18 } else { 0.05 }, None, Sobre::Apagou));
            }
            _ => {}
        }
    }
    for f in fatos.read() {
        match f.0.as_str() {
            "pegou:marmita" | "pegou:moringa" | "pegou:unguento" | "pegou:favo" | "pegou:cuia" => casos.push((h, if sal && f.0 == "pegou:moringa" { -0.30 } else { -0.22 }, None, Sobre::Levou)),
            "carinho:felugem" => casos.push((h, 0.25, None, Sobre::Carinho)),
            // com um avô acordado e bravo, ninguém culpa quem se defende. Com um quieto, sim
            "feriu:guardiao" => casos.push((h, -0.45, None, Sobre::NoAvo)),
            "caiu:guardiao" => casos.push((h, -0.20, None, Sobre::NoAvo)),
            // a primeira que se apaga ainda pode ter sido sem querer
            "apagou:lamparina" => casos.push((h, -0.17, None, Sobre::Estragou)),
            "acendeu:lamparina" => casos.push((h, 0.17, None, Sobre::Cuidou)),
            // esses não são gente deles, e nem chegam a fazer falta
            // atravessar é o que se espera de alguém. O arco de saída conta também: é lá que você está agora
            "atravessou:heroi" => casos.push((h, 0.16, None, Sobre::Cuidou)),
            "bateu:desviante" => casos.push((h, 0.0, None, Sobre::Segurou)),
            "caiu:repetido" | "caiu:deslembrado" | "caiu:desviante" => casos.push((h, 0.0, None, Sobre::NoAvo)),
            "segurou:aureth" | "voltou:sylth" | "enganou:nhevar" => casos.push((h, 0.0, None, Sobre::Segurou)),
            _ => {}
        }
    }
    // planta seca que ficou molhada com você do lado
    let agua = regras.sub("agua");
    for (e, _, t, m) in vasos.iter().filter(|v| v.1.tipo == moita) {
        let molhada = m.cobre[agua] > m.cabe() * 0.35;
        let ja = regados.contains(&e);
        if molhada && !ja {
            regados.push(e);
            if t.translation.distance(h) < 2.6 && !q.iter().any(|x| matches!(x.1.estado, Estado::Vive { faz: Tarefa::Rega | Tarefa::Apaga, .. }) && x.2.translation.distance(t.translation) < 2.6) {
                casos.push((t.translation, 0.35, None, Sobre::Cuidou));
            }
        } else if !molhada && ja {
            regados.retain(|x| *x != e);
        }
    }
    for (onde_foi, muda, vitima, sobre) in casos {
        let mut falou = false;
        for (e, mut elfo, t) in &mut q {
            if matches!(elfo.estado, Estado::Cai { .. }) {
                continue;
            }
            let meu = vitima == Some(e);
            let perto = t.translation.distance(onde_foi);
            if !meu && (perto > 9.5 || perto > 1.5 && !mapa.passa(t.translation, onde_foi, 0.0)) {
                continue;
            }
            let antes = elfo.animo;
            elfo.animo = (elfo.animo + muda * if meu { 1.8 } else { 1.0 }).clamp(-1.0, 1.0);
            // quem já está brigando não comenta; e um comentário por caso basta
            if !falou && antes > BASTA && (elfo.calado < 7.0 || muda <= 0.0) {
                falou = true;
                elfo.diz(e, sobre, &mut diz);
            }
        }
    }
    // raiva passa de um para o outro de perto, e esfria devagar quando você some
    let bravos: Vec<Vec3> = q.iter().filter(|x| x.1.animo < BASTA && !matches!(x.1.estado, Estado::Cai { .. })).map(|x| x.2.translation).collect();
    let dt = tempo.delta_secs();
    for (_, mut elfo, t) in &mut q {
        let p = t.translation;
        if elfo.povo == 4 && (p.distance(h) > 9.0 || !mapa.passa(p, h, 0.0)) {
            // ninguém na frente, ninguém na cabeça
            elfo.animo -= elfo.animo.clamp(-0.09 * dt, 0.09 * dt);
            continue;
        }
        if elfo.animo >= BASTA && elfo.animo < AMIGO && bravos.iter().any(|b| b.distance(p) < 6.0 && mapa.passa(*b, p, 0.0)) {
            elfo.animo -= 0.09 * dt;
        } else if elfo.animo < -0.3 && p.distance(h) > 13.0 {
            elfo.animo += 0.02 * dt;
        }
    }
}

fn conversa(mut pedidos: MessageReader<Conversa>, j: Res<Jornada>, heroi: Single<&Transform, With<Heroi>>, mut q: Query<(Entity, &mut Elfo, &Transform)>, mut diz: MessageWriter<Diz>, mut fato: MessageWriter<Fato>) {
    for c in pedidos.read() {
        let Ok((e, mut elfo, t)) = q.get_mut(c.0) else { continue };
        let olha = heroi.translation - t.translation;
        elfo.frente = olha.with_y(0.0).normalize_or(elfo.frente);
        if let Estado::Vive { t: falta, .. } = &mut elfo.estado {
            *falta = falta.max(3.5);
        }
        let h = historias(elfo.povo, elfo.papel);
        // quem está de cara fechada conta menos
        let ate = if elfo.animo < -0.2 { 1 } else if elfo.animo < 0.2 { h.len() - 1 } else { h.len() };
        let texto = h[elfo.conta % ate];
        elfo.conta += 1;
        // na Ruína, conversar já é muito
        if elfo.povo == 4 {
            elfo.animo = (elfo.animo + 0.22).min(1.0);
        }
        // em Ossara, quem ouve até o fim é de confiança. A mesma história duas vezes já não conta
        if elfo.povo == 2 && elfo.conta - elfo.qual <= h.len() {
            elfo.animo = (elfo.animo + 0.16).min(1.0);
        }
        elfo.calado = 12.0;
        let baixo = crate::andar::LUGARES[j.rota.lugar(j.andar + 1)];
        diz.write(Diz { quem: e, alto: elfo.alto(), texto: if texto.contains("{baixo}") { texto.replace("{baixo}", baixo).into() } else { texto.into() } });
        fato.write(Fato(["ouviu:elfo", "ouviu:ossara", "ouviu:nocthera", "ouviu:sem_nome", "ouviu:aureon"][elfo.povo.clamp(1, 5) - 1].into()));
    }
}

type Corpos<'a> = (Entity, &'a mut Elfo, &'a mut Transform, &'a mut Andador, Option<&'a mut Inimigo>, Option<&'a mut Vida>, Option<&'a mut Materia>);

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn pensa(
    tempo: Res<Time>,
    (mapa, regras, cat, armas, povo): (Res<Mapa>, Res<Regras>, Res<Catalogo>, Res<Armas>, Res<Povo>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Elfo>>,
    mut q: Query<Corpos, (With<Elfo>, Without<Heroi>, Without<Idolo>)>,
    imagens: Query<(&Idolo, &Inimigo, &Transform, Entity), Without<Elfo>>,
    (vasos, luzes, mut mexe): (Query<(&Coisa, &Transform), (Without<Elfo>, Without<Heroi>)>, Query<(Entity, &Lamparina, &Transform), (Without<Elfo>, Without<Heroi>)>, MessageWriter<Mexe>),
    mut mundo: MessageReader<Aconteceu>,
    mut espirros: MessageWriter<Espirro>,
    mut impactos: MessageWriter<Impacto>,
    mut diz: MessageWriter<Diz>,
    mut voz: MessageWriter<Voz>,
    (mut fogos, mut de_pe): (Local<Vec<(Vec3, f32)>>, Local<Option<Entity>>),
) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    let hp = ht.translation;
    // o que está queimando agora, um ponto por lugar
    fogos.iter_mut().for_each(|f| f.1 -= dt);
    fogos.retain(|f| f.1 > 0.0);
    for a in mundo.read() {
        if matches!(a.o, Acontece::Arde(_, kw) if kw > 0.6) && !fogos.iter().any(|f| f.0.distance(a.onde) < 1.0) {
            fogos.push((a.onde, 0.5));
        }
    }
    if q.is_empty() {
        return;
    }
    let moita = cat.acha("moita");
    let dela = imagens.iter().find(|i| i.0.deusa > 0 && i.0.guarda);
    // ela caiu agora, na frente deles: acabou o motivo da briga
    let caiu = dela.filter(|i| !i.1.vivo() && *de_pe == Some(i.3));
    *de_pe = dela.filter(|i| i.1.vivo()).map(|i| i.3);
    let mut falou = false;
    let quem_apaga: Vec<Vec3> = q.iter().filter_map(|x| if let Estado::Vive { onde, faz: Tarefa::Apaga, .. } = x.1.estado { Some(onde) } else { None }).collect();
    for (eu, mut e, mut t, mut a, mut ini, mut vida, mut corpo) in &mut q {
        let e = &mut *e;
        let p = t.translation;
        if let (Some(i), Some(v)) = (&mut ini, &mut vida) {
            if !v.viva() && i.vivo() {
                e.estado = Estado::Cai { t: 0.0 };
                i.caiu = true;
                a.fantasma = true;
            }
            if let Some(l) = i.levou.take().filter(|_| i.vivo()) {
                if l.quebrou {
                    e.estado = Estado::Aberto { t: 0.0 };
                } else if !i.aberto() {
                    let k = i.abala();
                    if k > 0.0 {
                        e.estado = Estado::Treme { t: 0.0, dura: 0.40 * k };
                    }
                }
            }
            i.aviso = None;
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(e.frente);
        let vejo = dist < 10.0 && hv.viva() && mapa.passa(p, hp, 0.0);
        let em_chamas = corpo.as_ref().is_some_and(|m| m.arde);
        let ferido = vida.as_ref().is_some_and(|v| v.fracao() < 0.35);
        e.calado -= dt;
        e.folga -= dt;
        let livre = matches!(e.estado, Estado::Vive { .. } | Estado::Avisa { .. } | Estado::Persegue);
        // quem pega fogo larga tudo e corre para a água
        if em_chamas && !matches!(e.estado, Estado::Cai { .. } | Estado::Foge { .. }) {
            e.estado = Estado::Foge { t: 0.0 };
        } else if livre && e.animo < BASTA && vejo {
            if e.briga() && !(ferido && e.papel == Papel::Jardineiro) {
                if e.estado != Estado::Persegue {
                    e.estado = Estado::Persegue;
                    e.diz(eu, Sobre::Briga, &mut diz);
                }
            } else {
                e.estado = Estado::Foge { t: 0.0 };
                e.diz(eu, Sobre::Medo, &mut diz);
            }
        }
        if caiu.is_some_and(|i| i.2.translation.distance(p) < 13.0) && !matches!(e.estado, Estado::Cai { .. }) && !em_chamas {
            e.animo = e.animo.max(BASTA + 0.15);
            e.estado = Estado::Vive { onde: p, faz: Tarefa::Reza, t: e.dado.de(9.0, 16.0) };
            if !falou {
                falou = true;
                e.diz(eu, Sobre::Caiu, &mut diz);
            }
        }
        let mut anda = Vec3::ZERO;
        match e.estado {
            Estado::Vive { onde, faz, t: falta } => {
                let falta_andar = (onde - p).with_y(0.0).length();
                let perto_basta = if faz == Tarefa::Apaga { 1.7 } else { 0.5 };
                let mut falta = falta;
                if falta_andar > perto_basta {
                    let pressa = if faz == Tarefa::Apaga { 3.6 } else if e.papel == Papel::Crianca { 2.3 } else { 1.15 };
                    let rumo = mapa.rumo(p, onde).normalize_or(e.frente);
                    anda = rumo * pressa;
                    e.vira(rumo, 6.0, dt);
                    // não chega nunca (tem um caixote no meio): desiste
                    falta -= dt * 0.25;
                } else {
                    if matches!(faz, Tarefa::Rega | Tarefa::Apaga | Tarefa::Reza | Tarefa::Cuida | Tarefa::Acende) {
                        let luz = luzes.iter().map(|l| l.2.translation).filter(|_| e.povo == 3).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
                        let para = if let Some(l) = luz.filter(|_| matches!(faz, Tarefa::Cuida | Tarefa::Acende)) { l } else if faz == Tarefa::Cuida { p - Vec3::Z } else if faz == Tarefa::Reza { dela.map_or(e.casa - Vec3::Z, |i| i.2.translation) } else { onde };
                        e.vira(para - p, 6.0, dt);
                    }
                    let antes = falta;
                    falta -= dt;
                    // a água dele é água: molha a planta, apaga o fogo e deixa o chão liso
                    if faz == Tarefa::Rega && antes > 1.0 && falta <= 1.0 {
                        espirros.write(Espirro { onde: p + e.frente * 0.5 + Vec3::Y * 0.25, raio: 0.45, mistura: regras.mistura("agua", 0.14), de: Some(eu) });
                    } else if faz == Tarefa::Acende && antes > 0.8 && falta <= 0.8 {
                        let perto = luzes.iter().filter(|l| l.2.translation.distance(p) < 1.6).min_by(|a, b| a.2.translation.distance(p).total_cmp(&b.2.translation.distance(p)));
                        perto.into_iter().for_each(|l| _ = mexe.write(Mexe { qual: l.0, acende: true, seu: false }));
                    } else if faz == Tarefa::Apaga && antes > 0.5 && falta <= 0.5 {
                        espirros.write(Espirro { onde: onde.with_y(0.3), raio: 1.3, mistura: regras.mistura("agua", 0.9), de: Some(eu) });
                        voz.write(Voz { qual: "vapor", onde, volume: 0.5 });
                    }
                }
                let novo_fogo = fogos.iter().map(|f| f.0).filter(|f| f.distance(p) < 9.0 && mapa.passa(p, *f, 0.0)).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
                e.estado = match novo_fogo {
                    // em Ossara não se gasta água com isso
                    Some(f) if faz != Tarefa::Apaga && e.povo == 1 && e.briga() && quem_apaga.iter().filter(|x| x.distance(f) < 1.5).count() < 2 => Estado::Vive { onde: f.with_y(0.0), faz: Tarefa::Apaga, t: 1.0 },
                    Some(f) if !e.briga() && f.distance(p) < 5.0 => Estado::Foge { t: 0.0 },
                    _ if falta <= 0.0 => escolhe(e, p, &mapa, &vasos, moita, &povo.guardioes, &luzes, hp, vejo),
                    _ => Estado::Vive { onde, faz, t: falta },
                };
                // repara em quem chega
                if vejo && dist < 3.2 && anda == Vec3::ZERO && matches!(faz, Tarefa::Fica) {
                    e.vira(dir, 3.0, dt);
                    if e.calado < 0.0 {
                        let sobre = match (e.papel, e.animo) {
                            (Papel::Crianca, _) => Sobre::Crianca,
                            (_, x) if x > AMIGO => Sobre::Amigo,
                            (_, x) if x < -0.2 => Sobre::Fechado,
                            _ => Sobre::Estranho,
                        };
                        e.diz(eu, sobre, &mut diz);
                    }
                }
                // a imagem acordou por causa de você: quem jurou ficar ao lado dela escolhe um lado
                if let Some((_, i, it, _)) = dela {
                    if i.cacando() && e.papel == Papel::Vigia && vejo && it.translation.distance(p) < 9.0 && e.animo < AMIGO {
                        e.estado = Estado::Avisa { t: 0.0 };
                        e.diz(eu, Sobre::Avisa, &mut diz);
                    }
                }
            }
            Estado::Avisa { t: ta } => {
                e.vira(dir, 7.0, dt);
                e.estado = Estado::Avisa { t: ta + dt };
                if ta > 2.6 {
                    let ainda = dela.is_some_and(|i| i.1.cacando());
                    if ainda && vejo {
                        e.animo = e.animo.min(BASTA - 0.1);
                    } else {
                        e.estado = Estado::Vive { onde: e.casa, faz: Tarefa::Fica, t: 2.0 };
                    }
                }
            }
            Estado::Persegue => {
                e.vira(dir, 6.0, dt);
                let lanca = e.papel == Papel::Vigia;
                let alcance = if lanca { 2.1 } else { 1.5 };
                if !hv.viva() || dist > 14.0 || e.animo > BASTA + 0.05 {
                    e.estado = Estado::Vive { onde: e.casa, faz: Tarefa::Fica, t: 2.0 };
                } else if dist < alcance && vejo && e.folga <= 0.0 && fichas.0 < armas.modo().fichas {
                    fichas.0 += 1;
                    let qual = if !lanca { 2 } else { e.dado.chance(0.32) as usize };
                    e.estado = Estado::Bate { qual, t: 0.0, valeu: false };
                } else if dist < 3.4 && vejo {
                    // sem vez de bater, roda em volta, cada um para um lado
                    let lado = dir.cross(Vec3::Y) * if e.qual % 2 == 0 { 1.0 } else { -1.0 };
                    let longe = if e.folga > 0.0 { 2.9 } else { alcance - 0.2 };
                    anda = (lado * 0.8 + dir * (dist - longe).clamp(-1.0, 1.0) * 1.6).normalize_or_zero() * 2.0;
                } else {
                    let rumo = mapa.rumo(p, hp).normalize_or(dir);
                    e.vira(rumo, 8.0, dt);
                    anda = rumo * if lanca { 3.5 } else { 3.0 };
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.7 {
                    e.vira(dir, 5.0, dt);
                    anda = dir * if dist > 1.4 { 1.4 } else { 0.0 };
                } else if tb < b.ativo.1 {
                    anda = e.frente * 1.8;
                }
                if let (false, Some(i)) = (valeu || tb > b.ativo.1, &mut ini) {
                    i.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < b.alcance && e.frente.dot(dir) > b.cone && hv.viva() {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano, dir, de: p, forte: false };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, hp - dir * 0.4 + Vec3::Y * 1.2, &mut impactos) == Recebeu::Aparou;
                }
                e.estado = if tb > b.fim { Estado::Recua { t: 0.0 } } else { Estado::Bate { qual, t: tb, valeu } };
                if let (true, Some(i)) = (aparado, &mut ini) {
                    i.empurra = -dir * 4.0;
                    let quebrou = i.aparado(30.0, eu, p, &mut impactos);
                    e.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 0.7 } };
                }
            }
            Estado::Recua { t: tr } => {
                e.vira(dir, 6.0, dt);
                anda = if dist < 3.2 { -dir * 2.4 } else { Vec3::ZERO };
                e.estado = Estado::Recua { t: tr + dt };
                if tr > 0.55 {
                    e.folga = e.dado.de(0.5, 1.3);
                    e.estado = Estado::Persegue;
                }
            }
            Estado::Treme { t: tt, dura } => {
                e.estado = if tt + dt > dura { if e.animo < BASTA { Estado::Persegue } else { Estado::Vive { onde: p, faz: Tarefa::Fica, t: 1.0 } } } else { Estado::Treme { t: tt + dt, dura } };
            }
            Estado::Aberto { t: ta } => e.estado = if ini.as_ref().is_some_and(|i| i.aberto()) { Estado::Aberto { t: ta + dt } } else { Estado::Recua { t: 0.0 } },
            Estado::Foge { t: tf } => {
                e.estado = Estado::Foge { t: tf + dt };
                // achar a saída custa caro, e ninguém muda de ideia a cada passo
                let pensa = tf == 0.0 || (tf / 0.7) as u32 != ((tf - dt) / 0.7) as u32;
                let agua = (em_chamas && pensa).then(|| mapa.todos(Piso::Rego).map(|c| mapa.centro(c)).filter(|c| c.distance(p) < 14.0).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)))).flatten();
                let perigo = fogos.iter().map(|f| f.0).filter(|f| f.distance(p) < 5.0).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p))).unwrap_or(hp);
                if pensa {
                    e.fuga = agua.unwrap_or_else(|| {
                    // a sala mais longe do que assusta, sem passar por ele
                    let nota = |s: &Vec3| s.distance(perigo) - 0.45 * s.distance(p) - if mapa.rumo(p, *s).normalize_or_zero().dot((perigo - p).normalize_or_zero()) > 0.6 { 8.0 } else { 0.0 };
                    (0..mapa.salas.len()).map(|s| mapa.meio(s)).max_by(|a, b| nota(a).total_cmp(&nota(b))).unwrap_or(e.casa)
                });
                }
                let rumo = mapa.rumo(p, e.fuga).normalize_or_zero();
                anda = rumo * if em_chamas { 4.4 } else { 3.7 };
                e.vira(rumo, 9.0, dt);
                let calmo = !em_chamas && (tf > 2.5 && perigo.distance(p) > 8.0 || tf > 9.0);
                if calmo {
                    e.estado = Estado::Vive { onde: p, faz: Tarefa::Fica, t: 4.0 };
                }
            }
            Estado::Cai { t: tc } => e.estado = Estado::Cai { t: tc + dt },
        }
        let bravo = e.animo < BASTA && e.briga() && !matches!(e.estado, Estado::Foge { .. } | Estado::Cai { .. });
        if let Some(i) = &mut ini {
            i.atacando = matches!(e.estado, Estado::Bate { .. });
            i.caca = bravo && !matches!(e.estado, Estado::Vive { .. } | Estado::Avisa { .. });
            i.manso = !bravo;
            anda += i.empurra;
        }
        // fogo que ele mesmo apagou na roupa não fica ardendo para sempre
        if let Some(m) = &mut corpo {
            if m.arde && mapa.piso(mapa.quadrado(p)) == Piso::Rego {
                m.molha(&regras.mistura("agua", 0.6 * dt));
            }
        }
        a.quer = anda;
        t.rotation = Quat::from_rotation_y(e.frente.x.atan2(e.frente.z));
    }
}

/// O que fazer agora que não há nada urgente.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn escolhe(e: &mut Elfo, p: Vec3, mapa: &Mapa, vasos: &Query<(&Coisa, &Transform), (Without<Elfo>, Without<Heroi>)>, moita: usize, avos: &[Vec3], luzes: &Query<(Entity, &Lamparina, &Transform), (Without<Elfo>, Without<Heroi>)>, hp: Vec3, vejo: bool) -> Estado {
    let volta = |e: &mut Elfo, de: Vec3, raio: f32| {
        let (g, r) = (e.dado.de(0.0, std::f32::consts::TAU), e.dado.de(0.4, 1.0) * raio);
        mapa.resolve(de + Vec3::new(g.cos() * r, 0.0, g.sin() * r), 0.4)
    };
    match e.papel {
        Papel::Jardineiro if e.povo == 2 && e.dado.chance(0.6) => {
            let perto: Vec<Vec3> = avos.iter().filter(|v| v.distance(e.casa) < 18.0).copied().collect();
            if perto.is_empty() {
                return Estado::Vive { onde: volta(e, e.casa, 3.0), faz: Tarefa::Fica, t: 3.0 };
            }
            // de frente para ele: é assim que se fala com os velhos
            let v = *e.dado.um(&perto);
            let onde = mapa.resolve(v + Vec3::new(e.dado.de(-0.4, 0.4), 0.0, 1.05), 0.35);
            Estado::Vive { onde, faz: Tarefa::Cuida, t: e.dado.de(5.0, 9.0) }
        }
        Papel::Jardineiro if e.povo == 3 && e.dado.chance(0.8) => {
            // a apagada mais perto vem antes de tudo; com todas acesas, vai limpar o vidro de uma
            let chega = |e: &mut Elfo, l: Vec3| mapa.resolve(l + (p - l).with_y(0.0).normalize_or(Vec3::Z).lerp(Vec3::Z, 0.3 + 0.2 * e.dado.f()).normalize_or(Vec3::Z) * 0.75, 0.35);
            let escura = luzes.iter().filter(|l| !l.1.acesa() && l.2.translation.distance(e.casa) < 24.0).map(|l| l.2.translation).min_by(|a, b| a.distance(p).total_cmp(&b.distance(p)));
            if let Some(l) = escura {
                return Estado::Vive { onde: chega(e, l), faz: Tarefa::Acende, t: 2.4 };
            }
            let perto: Vec<Vec3> = luzes.iter().map(|l| l.2.translation).filter(|l| l.distance(e.casa) < 14.0).collect();
            if perto.is_empty() {
                return Estado::Vive { onde: volta(e, e.casa, 3.0), faz: Tarefa::Fica, t: 3.0 };
            }
            let l = *e.dado.um(&perto);
            Estado::Vive { onde: chega(e, l), faz: Tarefa::Cuida, t: e.dado.de(3.0, 6.0) }
        }
        // varre um canto, e depois varre de novo
        // mede um pedaço de chão, anota, e mede de novo
        Papel::Jardineiro if e.povo == 5 && e.dado.chance(0.8) => Estado::Vive { onde: volta(e, e.casa, 5.5), faz: Tarefa::Cuida, t: e.dado.de(3.0, 5.0) },
        Papel::Jardineiro if e.povo == 4 && e.dado.chance(0.8) => Estado::Vive { onde: volta(e, e.casa, 4.5), faz: Tarefa::Cuida, t: e.dado.de(3.0, 6.0) },
        Papel::Jardineiro if e.povo == 1 && e.dado.chance(0.6) => {
            let perto: Vec<Vec3> = vasos.iter().filter(|v| v.0.tipo == moita && v.1.translation.distance(e.casa) < 11.0).map(|v| v.1.translation.with_y(0.0)).collect();
            if perto.is_empty() {
                return Estado::Vive { onde: volta(e, e.casa, 3.0), faz: Tarefa::Fica, t: 3.0 };
            }
            let v = *e.dado.um(&perto);
            // para do lado da planta, não em cima dela
            let onde = mapa.resolve(v + (p - v).with_y(0.0).normalize_or(Vec3::Z) * 0.75, 0.35);
            e.frente = (v - onde).normalize_or(e.frente);
            Estado::Vive { onde, faz: Tarefa::Rega, t: e.dado.de(2.0, 3.0) }
        }
        Papel::Reza if e.dado.chance(0.75) => Estado::Vive { onde: e.casa, faz: Tarefa::Reza, t: e.dado.de(6.0, 14.0) },
        // curiosa: chega perto, mas não muito
        Papel::Crianca if vejo && e.animo > -0.2 && hp.distance(p) > 2.6 => Estado::Vive { onde: mapa.resolve(hp + (p - hp).normalize_or(Vec3::Z) * 2.0, 0.3), faz: Tarefa::Fica, t: e.dado.de(1.0, 2.5) },
        Papel::Crianca => Estado::Vive { onde: volta(e, e.casa, 4.0), faz: Tarefa::Fica, t: e.dado.de(0.5, 2.5) },
        Papel::Vigia => Estado::Vive { onde: volta(e, e.casa, 2.2), faz: Tarefa::Fica, t: e.dado.de(4.0, 9.0) },
        _ => Estado::Vive { onde: volta(e, e.casa, 2.8), faz: Tarefa::Fica, t: e.dado.de(3.0, 7.0) },
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Elfo, &mut Animador, &Andador)>) {
    for (e, mut a, anda) in &mut q {
        let v = anda.real.length();
        match e.estado {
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
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.2, false);
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            Estado::Cai { .. } => {}
            _ if v > 0.25 => {
                let rumo = Quat::from_rotation_y(e.frente.x.atan2(e.frente.z)).inverse() * anda.real;
                a.anda(v, rumo.x.atan2(rumo.z), e.escala, 0.2, tempo.delta_secs());
            }
            Estado::Vive { faz: Tarefa::Reza, .. } => a.toca("reza", 0.4, 0.7, true),
            Estado::Vive { faz: Tarefa::Cuida, .. } => a.toca("pega", 0.3, 0.6, true),
            Estado::Vive { faz: Tarefa::Rega | Tarefa::Apaga | Tarefa::Acende, t, .. } if t < 1.4 => a.toca("pega", 0.25, 0.8, true),
            Estado::Avisa { .. } | Estado::Persegue | Estado::Recua { .. } => a.toca("guarda", 0.2, 1.0, true),
            _ => a.toca("parado", 0.35, 0.9, true),
        }
    }
}

/// `Veste` daqui para cima é gente de Selvara, e não alguém de `pessoa.rs`.
pub const ELFO: u32 = 1 << 24;
const PELES: [&str; 5] = ["f4d8c0", "e8c4a0", "d8b088", "b08a5c", "8c6a48"];
const CABELOS: [&str; 6] = ["f0ecd8", "e8c878", "b86048", "2e2430", "7e5638", "c0b0ac"];
/// (túnica, barra e cinto)
const TUNICAS: [(&str, &str); 7] = [("3c5a8c", "e8c878"), ("4a7a4c", "f7bd6a"), ("d6cfa8", "4a7a4c"), ("6a4a86", "d6e6da"), ("3f8c80", "f7bd6a"), ("8a2c50", "e8c878"), ("c8a04c", "5a3a2a")];

/// `Veste` da gente de Ossara.
const OSSARA: u32 = ELFO + (1 << 20);
const PELES_O: [&str; 4] = ["8c6a48", "7e5638", "5a4430", "b08a5c"];
const CABELOS_O: [&str; 4] = ["2e2430", "3a2a1c", "c0b0ac", "5a4430"];
const TUNICAS_O: [(&str, &str); 6] = [("d8caa8", "5a8c80"), ("a2947c", "7e5638"), ("4c5a68", "ccbc9c"), ("b08a5c", "2c4a48"), ("5a8c80", "f0e6cc"), ("7e5638", "f7bd6a")];

/// `Veste` da gente de Nocthera.
const NOCTHERA: u32 = ELFO + (2 << 20);
const PELES_N: [&str; 4] = ["d6cfd8", "c0b0ac", "b0a0a8", "8c7c84"];
const CABELOS_N: [&str; 4] = ["f0ecd8", "2e2430", "a4b4bc", "c0b0ac"];
const TUNICAS_N: [(&str, &str); 6] = [("2c3c54", "a4b4bc"), ("44525e", "f7bd6a"), ("1c222c", "8fb4c4"), ("6a4a86", "a4b4bc"), ("34687c", "d6e6da"), ("66707c", "2c3c54")];

/// `Veste` da gente da Ruína: nenhuma cor na roupa de ninguém.
const RUINA: u32 = ELFO + (3 << 20);
const PELES_R: [&str; 4] = ["c6c6c0", "acaca8", "90908f", "74747a"];
const CABELOS_R: [&str; 3] = ["26242a", "dededa", "5a5a60"];
const TUNICAS_R: [(&str, &str); 4] = [("424248", "acaca8"), ("5a5a60", "26242a"), ("2e2e32", "74747a"), ("90908f", "424248")];

/// `Veste` da gente de Aureon.
const AUREON: u32 = ELFO + (4 << 20);
const PELES_A: [&str; 4] = ["8a5a3c", "a8794a", "d0a878", "6a4030"];
const CABELOS_A: [&str; 4] = ["2e2430", "f0ecd8", "5a3a2a", "a89c8a"];
const TUNICAS_A: [(&str, &str); 5] = [("f0ecd8", "323d62"), ("ccc4b0", "d0a878"), ("323d62", "d0a878"), ("4a5680", "f0ecd8"), ("a89c8a", "8c6e3c")];

struct Jeito {
    pele: &'static str,
    cabelo: &'static str,
    tunica: (&'static str, &'static str),
}

fn jeito(n: u32) -> Jeito {
    let mut d = Dado::novo((n - ELFO) as f32 + 0.5, 78);
    if n >= AUREON {
        return Jeito { pele: d.um(&PELES_A), cabelo: d.um(&CABELOS_A), tunica: *d.um(&TUNICAS_A) };
    }
    if n >= RUINA {
        return Jeito { pele: d.um(&PELES_R), cabelo: d.um(&CABELOS_R), tunica: *d.um(&TUNICAS_R) };
    }
    if n >= NOCTHERA {
        return Jeito { pele: d.um(&PELES_N), cabelo: d.um(&CABELOS_N), tunica: *d.um(&TUNICAS_N) };
    }
    if n >= OSSARA {
        return Jeito { pele: d.um(&PELES_O), cabelo: d.um(&CABELOS_O), tunica: *d.um(&TUNICAS_O) };
    }
    Jeito { pele: d.um(&PELES), cabelo: d.um(&CABELOS), tunica: *d.um(&TUNICAS) }
}

/// A cor de cada parte do corpo, como em `Pessoa::cor`.
pub fn cor(n: u32, material: &str) -> Option<Color> {
    let j = jeito(n);
    let h = match material {
        "maos" | "cabeca" => j.pele,
        "cabelo" => j.cabelo,
        "sarja" | "malha" => j.tunica.0,
        "lenco" | "latao" | "casco" => j.tunica.1,
        "couro" | "couro_escuro" => "5a4430",
        _ => return None,
    };
    Some(Color::from(Srgba::hex(h).unwrap()))
}

/// O que faz deles elfos: cabelo comprido, orelha pontuda, túnica até o pé e o que carregam. Tudo desenhado na pose de descanso
/// do esqueleto (de pé, braços abertos, olhando para +Z) e preso no osso certo.
fn veste(mut cmd: Commands, novos: Query<(Entity, &Elfo, &Veste, &Animador), Added<Animador>>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<Ser>>, mut mat: Local<Option<Handle<Ser>>>) {
    for (_, e, v, a) in &novos {
        let j = jeito(v.0);
        let mut d = Dado::novo(v.0 as f32, 79);
        let (pano, barra) = j.tunica;
        let mat = mat.get_or_insert_with(|| mats.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.95, reflectance: 0.05, ..default() }))).clone();
        let mut poe = |osso: &str, onde: Transform, v: Verde| {
            if let Some((o, t)) = a.prende(osso, onde) {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(mat.clone()), t, ChildOf(o)));
            }
        };
        if e.povo > 1 {
            match e.povo {
                2 => ossara(e.papel, &j, &mut d, &mut poe),
                3 => nocthera(e.papel, &j, &mut d, &mut poe),
                5 => aureon(e.papel, &j, &mut d, &mut poe),
                _ => ruina(e.papel, &j, &mut d, &mut poe),
            }
            let arma = match e.povo {
                2 => ferramenta(e.papel),
                3 => alabarda(e.papel),
                5 => compasso(e.papel),
                _ => vassoura(e.papel),
            };
            if let (Some(o), Some(arma)) = (a.osso("hand_r"), arma) {
                cmd.spawn((Mesh3d(malhas.add(arma.malha())), MeshMaterial3d(mat.clone()), ChildOf(o)));
            }
            continue;
        }
        // orelhas
        let mut c = Verde::default();
        for x in [-1.0, 1.0] {
            c = c.cano(&[(Vec3::new(x * 0.075, 1.755, 0.03), 0.030), (Vec3::new(x * 0.14, 1.79, 0.0), 0.022), (Vec3::new(x * 0.225, 1.86, -0.045), 0.004)], 5, j.pele);
        }
        // cabelo: mechas que caem da nuca até a cintura, abrindo um pouco
        let comp = if e.papel == Papel::Crianca { d.de(0.10, 0.22) } else { d.de(0.55, 0.92) };
        for i in 0..7 {
            let u = i as f32 / 3.0 - 1.0;
            let sai = Vec3::new(u * 0.085, 1.90 - 0.03 * u * u, -0.02 - 0.05 * (1.0 - u * u));
            let nuca = Vec3::new(u * 0.115, 1.72, -0.055 - 0.05 * (1.0 - u * u));
            let fim = Vec3::new(u * 0.17 + d.de(-0.02, 0.02), 1.72 - comp * d.de(0.88, 1.0), -0.17 - 0.03 * (1.0 - u * u));
            c = c.cano(&[(sai, 0.030), (nuca, 0.046), (nuca.lerp(fim, 0.55) - Vec3::Z * 0.03, 0.046), (fim, 0.012)], 5, j.cabelo);
        }
        // uma trança com folha, ou uma tiara: ninguém se penteia igual
        c = if d.chance(0.5) { c.folha(Vec3::new(0.09, 1.87, 0.05), Vec3::new(0.19, 1.98, 0.02), 0.09, crate::verde::FOLHAS[1]) } else { c.cano(&[(Vec3::new(-0.10, 1.85, 0.05), 0.012), (Vec3::new(0.0, 1.875, 0.15), 0.016), (Vec3::new(0.10, 1.85, 0.05), 0.012)], 4, barra) };
        poe("head", Transform::IDENTITY, c);
        // túnica: da cintura até o tornozelo, com a barra de outra cor, aberta o bastante para o passo caber
        let largo = if e.papel == Papel::Vigia { 0.30 } else { 0.34 };
        let pe = if e.papel == Papel::Vigia { 0.42 } else { 0.14 };
        let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
        let saia = Verde::default()
            .cano(&[aqui(1.10, 0.155), aqui(0.90, 0.195), aqui(pe + 0.10, largo)], 10, pano)
            .cano(&[aqui(pe + 0.10, largo + 0.005), aqui(pe, largo + 0.015)], 10, barra)
            .cano(&[aqui(1.12, 0.168), aqui(1.05, 0.180)], 10, barra);
        poe("pelvis", Transform::IDENTITY, saia);
        let mut peito = Verde::default();
        if e.papel == Papel::Vigia {
            // ombreiras de casca e um manto curto nas costas
            for x in [-1.0, 1.0] {
                peito = peito.bola(Vec3::new(x * 0.215, 1.53, 0.0), Vec3::new(0.115, 0.075, 0.12), crate::verde::MIOLO).folha(Vec3::new(x * 0.16, 1.56, 0.0), Vec3::new(x * 0.36, 1.50, -0.02), 0.13, crate::verde::FOLHAS[0]);
            }
            for i in 0..3 {
                let u = i as f32 - 1.0;
                peito = peito.cano(&[(Vec3::new(u * 0.10, 1.50, -0.15), 0.07), (Vec3::new(u * 0.13, 1.15, -0.20), 0.08), (Vec3::new(u * 0.16, 0.78, -0.27), 0.05)], 5, pano);
            }
        } else if e.papel == Papel::Reza {
            // estola clara caindo na frente
            for x in [-0.08, 0.08] {
                peito = peito.cano(&[(Vec3::new(x, 1.54, 0.07), 0.035), (Vec3::new(x * 1.1, 1.30, 0.15), 0.035), (Vec3::new(x * 1.2, 1.02, 0.17), 0.030)], 4, barra);
            }
        } else {
            peito = peito.cano(&[aqui(1.56, 0.10), aqui(1.49, 0.17)], 9, barra);
        }
        poe("spine_03", Transform::IDENTITY, peito);
        // a mão fecha em volta do eixo Z dela, como em `armas.json`
        let cabo = |a: f32, b: f32| [(Vec3::new(-0.031, 0.12, a), 0.016), (Vec3::new(-0.031, 0.12, b), 0.016)];
        let arma = match e.papel {
            Papel::Vigia => Verde::default().cano(&cabo(-0.75, 0.95), 5, crate::verde::MIOLO).cano(&[(Vec3::new(-0.031, 0.12, 0.92), 0.012), (Vec3::new(-0.031, 0.12, 1.02), 0.055), (Vec3::new(-0.031, 0.12, 1.30), 0.002)], 4, "d6e6da").folha(Vec3::new(-0.031, 0.12, 0.90), Vec3::new(-0.031, 0.26, 0.76), 0.10, crate::verde::FOLHAS[1]),
            Papel::Jardineiro => Verde::default().cano(&cabo(-0.45, 0.75), 5, crate::verde::MIOLO).cano(&[(Vec3::new(-0.031, 0.10, 0.74), 0.030), (Vec3::new(-0.031, 0.22, 0.77), 0.045), (Vec3::new(-0.031, 0.32, 0.72), 0.030)], 4, "8fb4c4"),
            _ => continue,
        };
        if let Some(o) = a.osso("hand_r") {
            cmd.spawn((Mesh3d(malhas.add(arma.malha())), MeshMaterial3d(mat.clone()), ChildOf(o)));
        }
    }
}

/// Gente de sol forte: pano enrolado na cabeça com a ponta solta, manto aberto na frente, concha e bronze velho.
fn ossara(papel: Papel, j: &Jeito, d: &mut Dado, poe: &mut impl FnMut(&str, Transform, Verde)) {
    let (pano, barra) = j.tunica;
    let em = |x: f32, y: f32, z: f32| Vec3::new(x, y, z);
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    let mut c = Verde::default();
    if papel == Papel::Crianca {
        // cabelo preso no alto, com um osso de peixe
        c = c.bola(em(0.0, 1.95, -0.03), Vec3::new(0.055, 0.075, 0.055), j.cabelo).cano(&[(em(-0.11, 1.93, -0.03), 0.010), (em(0.11, 1.97, -0.03), 0.010)], 4, "f0e6cc");
    } else {
        // três voltas de pano, cada uma um pouco torta
        for i in 0..3 {
            let (y, r) = (1.80 + 0.045 * i as f32, 0.128 - 0.012 * i as f32);
            let torto = d.de(-0.02, 0.02);
            let volta: Vec<(Vec3, f32)> = (0..=8).map(|k| {
                let g = k as f32 / 8.0 * std::f32::consts::TAU;
                (em(g.sin() * r, y + g.sin() * torto, g.cos() * r + 0.005), 0.036)
            }).collect();
            c = c.cano(&volta, 5, if i == 1 { barra } else { pano });
        }
        c = c.bola(em(0.0, 1.90, 0.0), Vec3::new(0.10, 0.05, 0.10), pano);
        // a ponta que cai pelas costas
        let x = if d.chance(0.5) { 0.07 } else { -0.07 };
        c = c.cano(&[(em(x, 1.82, -0.11), 0.040), (em(x * 1.3, 1.60, -0.17), 0.048), (em(x * 1.6, 1.30, -0.21), 0.042), (em(x * 1.6, 1.16, -0.22), 0.010)], 5, barra);
    }
    if papel == Papel::Vigia {
        // véu no rosto: sal no olho cega
        c = c.cano(&[(em(0.0, 1.70, 0.045), 0.098), (em(0.0, 1.60, 0.045), 0.120), (em(0.0, 1.50, 0.05), 0.085)], 8, barra);
    }
    poe("head", Transform::IDENTITY, c);
    // túnica reta até o joelho, faixa na cintura e uma barra
    let (pe, largo) = if papel == Papel::Vigia { (0.52, 0.25) } else { (0.36, 0.28) };
    let mut saia = Verde::default()
        .cano(&[aqui(1.12, 0.160), aqui(0.92, 0.185), aqui(pe + 0.07, largo)], 10, pano)
        .cano(&[aqui(pe + 0.07, largo + 0.004), aqui(pe, largo + 0.012)], 10, barra)
        .cano(&[aqui(1.13, 0.170), aqui(1.03, 0.180)], 10, barra);
    // manto por trás, até o calcanhar, aberto na frente
    for i in 0..5 {
        let g = (i as f32 - 2.0) * 0.52;
        let r = em(g.sin(), 0.0, -g.cos());
        saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.10, 0.075), (r * 0.25 + Vec3::Y * 0.70, 0.090), (r * 0.34 + Vec3::Y * d.de(0.16, 0.24), 0.060)], 4, if i % 2 == 0 { pano } else { barra });
    }
    // cabaça de água na cintura: ninguém anda sem
    saia = saia.bola(em(0.20, 0.98, 0.08), Vec3::new(0.055, 0.075, 0.055), "7e5638").bola(em(0.20, 1.06, 0.08), Vec3::splat(0.030), "7e5638");
    poe("pelvis", Transform::IDENTITY, saia);
    let mut peito = Verde::default().cano(&[aqui(1.57, 0.10), aqui(1.50, 0.185), aqui(1.38, 0.205)], 9, pano);
    if papel == Papel::Reza {
        // o sinal de Ossara: um sol cortado por uma linha
        peito = peito.bola(em(0.0, 1.36, 0.19), Vec3::new(0.080, 0.080, 0.025), "f7bd6a").cano(&[(em(-0.13, 1.36, 0.218), 0.011), (em(0.13, 1.36, 0.218), 0.011)], 4, "3a2a1c");
    } else {
        // colar de concha
        for k in 0..5 {
            let g = (k as f32 - 2.0) * 0.40;
            peito = peito.bola(em(g.sin() * 0.17, 1.49 - 0.07 * g.cos(), g.cos() * 0.17 + 0.02), Vec3::new(0.026, 0.032, 0.018), if k % 2 == 0 { "f0e6cc" } else { "5a8c80" });
        }
    }
    poe("spine_03", Transform::IDENTITY, peito);
}

/// Gente de um lugar sem sol: camada sobre camada, gola alta forrada, capuz com ponta e uma lua de metal no peito.
fn nocthera(papel: Papel, j: &Jeito, d: &mut Dado, poe: &mut impl FnMut(&str, Transform, Verde)) {
    let (pano, barra) = j.tunica;
    let em = |x: f32, y: f32, z: f32| Vec3::new(x, y, z);
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    let mut c = Verde::default();
    if papel == Papel::Crianca {
        // touca comprida com um pompom, que balança quando corre
        let x = if d.chance(0.5) { 1.0 } else { -1.0 };
        c = c.cano(&[(em(0.0, 1.80, 0.0), 0.135), (em(0.0, 1.90, -0.01), 0.120), (em(x * 0.06, 2.04, -0.05), 0.070), (em(x * 0.17, 2.06, -0.08), 0.030)], 8, pano).cano(&[(em(0.0, 1.79, 0.005), 0.145), (em(0.0, 1.83, 0.005), 0.142)], 8, barra).bola(em(x * 0.20, 2.04, -0.08), Vec3::splat(0.050), "f0ecd8");
    } else {
        // capuz: fecha atrás e em cima, e deixa o rosto na sombra
        c = c.cano(&[(em(0.0, 1.58, -0.05), 0.155), (em(0.0, 1.74, -0.045), 0.150), (em(0.0, 1.88, -0.05), 0.125), (em(0.0, 1.99, -0.10), 0.060), (em(0.0, 2.05, -0.17), 0.0)], 9, pano);
        let aba: Vec<(Vec3, f32)> = (0..=8).map(|k| {
            let g = (k as f32 / 8.0 - 0.5) * 4.4;
            (em(g.sin() * 0.135, 1.755 + g.cos() * 0.165, 0.075 - 0.03 * g.cos()), 0.026)
        }).collect();
        c = c.cano(&aba, 5, barra);
        // uma mecha que escapa
        let x = d.de(-0.06, 0.06);
        c = c.cano(&[(em(x, 1.88, 0.10), 0.026), (em(x * 1.8, 1.79, 0.145), 0.018), (em(x * 2.2, 1.72, 0.14), 0.0)], 4, j.cabelo);
    }
    if papel == Papel::Vigia {
        // uma tira escura nos olhos: quem olha para a lua a noite inteira aprende a usar
        c = c.cano(&[(em(-0.11, 1.765, 0.07), 0.024), (em(0.0, 1.765, 0.145), 0.026), (em(0.11, 1.765, 0.07), 0.024)], 4, "10131a");
    }
    poe("head", Transform::IDENTITY, c);
    // casaco comprido em três camadas, cada uma mais curta que a de baixo
    let pe = if papel == Papel::Vigia { 0.34 } else { 0.18 };
    let mut saia = Verde::default()
        .cano(&[aqui(1.10, 0.160), aqui(0.80, 0.210), aqui(pe, 0.300)], 9, "2a2a34")
        .cano(&[aqui(1.12, 0.168), aqui(0.86, 0.225), aqui(pe + 0.22, 0.285)], 9, pano)
        .cano(&[aqui(pe + 0.24, 0.288), aqui(pe + 0.18, 0.298)], 9, barra)
        .cano(&[aqui(1.13, 0.176), aqui(1.04, 0.190)], 9, "2a2a34");
    // lanterninha na cintura, sempre acesa
    if papel != Papel::Crianca {
        saia = saia.cano(&[(em(-0.21, 1.02, 0.08), 0.010), (em(-0.25, 0.92, 0.10), 0.010)], 4, "a8794a").bola(em(-0.25, 0.85, 0.10), Vec3::new(0.040, 0.055, 0.040), "f7bd6a").cano(&[(em(-0.25, 0.91, 0.10), 0.045), (em(-0.25, 0.94, 0.10), 0.0)], 5, "a8794a");
    }
    poe("pelvis", Transform::IDENTITY, saia);
    // pelerine e gola de pelo
    let mut peito = Verde::default().cano(&[aqui(1.60, 0.115), aqui(1.50, 0.215), aqui(1.30, 0.262)], 9, pano).cano(&[aqui(1.32, 0.262), aqui(1.27, 0.270)], 9, barra);
    for k in 0..7 {
        let g = k as f32 / 7.0 * std::f32::consts::TAU;
        peito = peito.bola(em(g.sin() * 0.125, 1.585, g.cos() * 0.125), Vec3::new(0.055, 0.045, 0.055), if papel == Papel::Reza { "f0ecd8" } else { "a4b4bc" });
    }
    if papel == Papel::Reza {
        // a ampulheta deles, com um grão no meio
        let q = em(0.0, 1.40, 0.255);
        peito = peito.cano(&[(q + Vec3::Y * 0.075, 0.055), (q, 0.010), (q - Vec3::Y * 0.075, 0.055)], 4, "d6e6da").bola(q + Vec3::Z * 0.02, Vec3::splat(0.018), "f7bd6a");
    } else if papel != Papel::Crianca {
        // lua crescente
        let lua: Vec<(Vec3, f32)> = (0..=6).map(|k| {
            let u = k as f32 / 6.0 - 0.5;
            let g = u * 3.9;
            (em(-g.cos() * 0.052, 1.42 + g.sin() * 0.062, 0.262), 0.020 * (1.0 - 3.2 * u * u).max(0.05))
        }).collect();
        peito = peito.cano(&lua, 4, "f0ecd8");
    }
    poe("spine_03", Transform::IDENTITY, peito);
}

/// Gente que mora com o pó: véu inteiro na cabeça, túnica lisa, e o aro que não fecha pendurado no pescoço. Cada roupa tem um pedaço a menos.
fn ruina(papel: Papel, j: &Jeito, d: &mut Dado, poe: &mut impl FnMut(&str, Transform, Verde)) {
    let (pano, barra) = j.tunica;
    let em = |x: f32, y: f32, z: f32| Vec3::new(x, y, z);
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    let mut c = Verde::default();
    if papel == Papel::Crianca {
        // um saco de pano na cabeça, com dois furos e uma orelha só
        c = c.cano(&[(em(0.0, 1.62, 0.01), 0.150), (em(0.0, 1.78, 0.01), 0.158), (em(0.0, 1.92, 0.0), 0.120), (em(0.0, 1.97, 0.0), 0.0)], 9, pano);
        for x in [-0.052, 0.052] {
            c = c.bola(em(x, 1.78, 0.150), Vec3::new(0.026, 0.032, 0.020), "08080a");
        }
        c = c.cano(&[(em(0.08, 1.92, 0.0), 0.045), (em(0.14, 2.06, 0.0), 0.0)], 5, barra);
    } else {
        // véu que cai até o ombro, aberto no rosto
        c = c.cano(&[(em(0.0, 1.95, -0.02), 0.0), (em(0.0, 1.93, -0.02), 0.075), (em(0.0, 1.84, -0.03), 0.138), (em(0.0, 1.66, -0.055), 0.150), (em(0.0, 1.50, -0.06), 0.185)], 9, pano);
        c = c.cano(&[(em(-0.125, 1.80, 0.055), 0.018), (em(0.0, 1.855, 0.125), 0.020), (em(0.125, 1.80, 0.055), 0.018)], 5, barra);
    }
    if papel == Papel::Vigia {
        // tampa o rosto: assim ninguém precisa dizer quem é
        c = c.cano(&[(em(0.0, 1.76, 0.035), 0.108), (em(0.0, 1.64, 0.035), 0.100)], 8, "26242a");
    }
    poe("head", Transform::IDENTITY, c);
    let pe = if papel == Papel::Vigia { 0.40 } else { 0.12 };
    let mut saia = Verde::default().cano(&[aqui(1.12, 0.160), aqui(0.80, 0.200), aqui(pe + 0.10, 0.265)], 9, pano).cano(&[aqui(1.13, 0.170), aqui(1.05, 0.180)], 9, barra);
    // a barra dá a volta quase toda
    let abre = d.de(0.0, std::f32::consts::TAU);
    let volta: Vec<(Vec3, f32)> = (0..=9).map(|k| {
        let g = abre + k as f32 / 9.0 * 5.0;
        (em(g.sin() * 0.255, pe + 0.09, g.cos() * 0.255), 0.040)
    }).collect();
    saia = saia.cano(&volta, 4, barra);
    poe("pelvis", Transform::IDENTITY, saia);
    let mut peito = Verde::default().cano(&[aqui(1.57, 0.09), aqui(1.50, 0.190), aqui(1.30, 0.215)], 9, pano);
    if papel != Papel::Crianca {
        let c = em(0.0, 1.37, 0.215);
        let r = if papel == Papel::Reza { 0.085 } else { 0.055 };
        let aro: Vec<(Vec3, f32)> = (0..=9).map(|k| {
            let g = 0.5 + k as f32 / 9.0 * 5.2;
            (c + em(g.sin() * r, g.cos() * r, 0.0), 0.014)
        }).collect();
        peito = peito.cano(&aro, 4, "dededa");
    }
    poe("spine_03", Transform::IDENTITY, peito);
}

/// A gente de Aureon: manto de um ombro só, chapéu de aba larga de quem anda no sol, e um mapa enrolado nas costas.
fn aureon(papel: Papel, j: &Jeito, d: &mut Dado, poe: &mut impl FnMut(&str, Transform, Verde)) {
    let (pano, barra) = j.tunica;
    let em = |x: f32, y: f32, z: f32| Vec3::new(x, y, z);
    let aqui = |y: f32, r: f32| (Vec3::new(0.0, y, 0.0), r);
    let mut c = Verde::default();
    if papel == Papel::Crianca {
        // um barco de papel na cabeça
        c = c.folha(em(-0.24, 1.98, 0.0), em(0.24, 1.98, 0.0), 0.22, "f0ecd8").cano(&[(em(0.0, 1.88, 0.0), 0.130), (em(0.0, 2.12, 0.0), 0.0)], 4, "f0ecd8");
    } else if papel == Papel::Reza {
        // véu preso por um aro que não encosta na cabeça
        c = c.cano(&[(em(0.0, 1.95, -0.02), 0.0), (em(0.0, 1.92, -0.02), 0.085), (em(0.0, 1.82, -0.04), 0.140), (em(0.0, 1.58, -0.07), 0.165)], 9, pano);
        let aro: Vec<(Vec3, f32)> = (0..=12).map(|k| {
            let (s, co) = (k as f32 / 12.0 * std::f32::consts::TAU).sin_cos();
            (em(co * 0.19, 1.98 + s * 0.05, s * 0.19), 0.014)
        }).collect();
        c = c.cano(&aro, 4, "d0a878");
    } else {
        // cabelo preso, e a aba por cima
        c = c.bola(em(0.0, 1.76, -0.13), Vec3::splat(0.070), j.cabelo).cano(&[(em(0.0, 1.875, 0.0), 0.255), (em(0.0, 1.905, 0.0), 0.250), (em(0.0, 1.92, 0.0), 0.120), (em(0.0, 2.01, 0.0), 0.095), (em(0.0, 2.02, 0.0), 0.0)], 10, if papel == Papel::Vigia { barra } else { pano }).cano(&[(em(0.0, 1.915, 0.0), 0.126), (em(0.0, 1.945, 0.0), 0.122)], 10, "d0a878");
    }
    poe("head", Transform::IDENTITY, c);
    // saia de pregas retas
    let pe = if papel == Papel::Vigia { 0.45 } else { 0.14 };
    let mut saia = Verde::default().cano(&[aqui(1.12, 0.165), aqui(1.05, 0.180)], 9, barra);
    for k in 0..9 {
        let (s, co) = ((k as f32 + 0.5) / 9.0 * std::f32::consts::TAU).sin_cos();
        let r = em(co, 0.0, s);
        saia = saia.cano(&[(r * 0.12 + Vec3::Y * 1.06, 0.062), (r * 0.20 + Vec3::Y * (pe + 0.06), 0.085), (r * 0.20 + Vec3::Y * pe, 0.085), (r * 0.18 + Vec3::Y * pe, 0.0)], 5, if k % 4 == 1 { barra } else { pano });
    }
    poe("pelvis", Transform::IDENTITY, saia);
    // o manto cruza o peito e fica preso num ombro
    let lado = if d.chance(0.5) { 1.0 } else { -1.0 };
    let mut peito = Verde::default().cano(&[aqui(1.12, 0.165), aqui(1.35, 0.205), aqui(1.52, 0.180), aqui(1.58, 0.09)], 9, pano);
    peito = peito.cano(&[(em(-lado * 0.18, 1.14, 0.08), 0.050), (em(0.0, 1.34, 0.19), 0.058), (em(lado * 0.19, 1.55, 0.05), 0.062), (em(lado * 0.10, 1.40, -0.18), 0.060), (em(-lado * 0.10, 1.10, -0.20), 0.055)], 5, barra).bola(em(lado * 0.18, 1.56, 0.08), Vec3::splat(0.036), "f7bd6a");
    if matches!(papel, Papel::Jardineiro | Papel::Vigia) {
        // o mapa, sempre à mão
        peito = peito.cano(&[(em(-0.24, 1.20, -0.24), 0.0), (em(-0.24, 1.20, -0.24), 0.048), (em(0.24, 1.52, -0.24), 0.048), (em(0.24, 1.52, -0.24), 0.0)], 6, "f0ecd8").cano(&[(em(-0.02, 1.345, -0.24), 0.054), (em(0.03, 1.378, -0.24), 0.054)], 6, "8c3a34");
    }
    poe("spine_03", Transform::IDENTITY, peito);
}

/// O que a gente de Aureon leva na mão: a lança de duas pontas dos guardas da ponte, ou o compasso de medir chão.
fn compasso(p: Papel) -> Option<Verde> {
    let em = |z: f32, y: f32| Vec3::new(-0.031, 0.12 + y, z);
    match p {
        Papel::Vigia => Some(Verde::default().cano(&[(em(-0.80, 0.0), 0.016), (em(0.95, 0.0), 0.016)], 5, "f0ecd8").cano(&[(em(0.90, 0.0), 0.034), (em(1.00, 0.0), 0.046), (em(1.32, 0.0), 0.0)], 4, "d0a878").cano(&[(em(-0.78, 0.0), 0.034), (em(-1.02, 0.0), 0.0)], 4, "d0a878")),
        Papel::Jardineiro => Some(Verde::default().bola(em(0.10, 0.0), Vec3::splat(0.036), "d0a878").cano(&[(em(0.10, 0.0), 0.018), (em(0.80, 0.10), 0.014), (em(0.92, 0.12), 0.0)], 4, "d0a878").cano(&[(em(0.10, 0.0), 0.018), (em(0.80, -0.16), 0.014), (em(0.92, -0.19), 0.0)], 4, "8c6e3c")),
        _ => None,
    }
}

/// O que a gente da Ruína leva na mão: uma lança partida e amarrada, ou a vassoura.
fn vassoura(p: Papel) -> Option<Verde> {
    let em = |z: f32, y: f32| Vec3::new(-0.031, 0.12 + y, z);
    let cabo = |a: f32, b: f32| Verde::default().cano(&[(em(a, 0.0), 0.016), (em(b, 0.0), 0.016)], 5, "74747a");
    match p {
        Papel::Vigia => Some(cabo(-0.70, 0.40).cano(&[(em(0.32, 0.03), 0.016), (em(0.92, 0.05), 0.016)], 5, "90908f").cano(&[(em(0.30, 0.015), 0.034), (em(0.42, 0.015), 0.034)], 5, "dededa").cano(&[(em(0.90, 0.05), 0.030), (em(1.00, 0.05), 0.050), (em(1.26, 0.05), 0.0)], 4, "c6c6c0")),
        Papel::Jardineiro => {
            let mut v = cabo(-0.50, 0.80).cano(&[(em(0.76, 0.0), 0.030), (em(0.84, 0.0), 0.034)], 5, "424248");
            for k in 0..5 {
                let x = (k as f32 - 2.0) * 0.035;
                v = v.cano(&[(em(0.82, 0.0) + Vec3::X * x * 0.5, 0.020), (em(1.08, 0.0) + Vec3::X * x * 2.2, 0.016)], 4, if k % 2 == 0 { "acaca8" } else { "90908f" });
            }
            Some(v)
        }
        _ => None,
    }
}

/// O que a gente de Nocthera leva na mão: alabarda de vidro, ou a vara comprida de acender pavio.
fn alabarda(p: Papel) -> Option<Verde> {
    let em = |z: f32, y: f32| Vec3::new(-0.031, 0.12 + y, z);
    let cabo = |a: f32, b: f32| Verde::default().cano(&[(em(a, 0.0), 0.016), (em(b, 0.0), 0.016)], 5, "2a2a34");
    match p {
        Papel::Vigia => Some(cabo(-0.75, 0.98).cano(&[(em(0.96, 0.0), 0.030), (em(1.06, 0.0), 0.045), (em(1.34, 0.0), 0.0)], 4, "8fb4c4").cano(&[(em(0.92, 0.02), 0.020), (em(0.94, 0.12), 0.055), (em(0.90, 0.24), 0.040), (em(0.80, 0.30), 0.0)], 4, "a4b4bc")),
        Papel::Jardineiro => Some(cabo(-0.45, 0.95).cano(&[(em(0.94, 0.0), 0.012), (em(1.02, 0.05), 0.012), (em(1.02, 0.12), 0.012)], 4, "a8794a").bola(em(1.03, 0.15), Vec3::splat(0.030), "f7bd6a")),
        _ => None,
    }
}

/// O que a gente de Ossara leva na mão: lança com ponta de sal, ou o rodo de juntar sal.
fn ferramenta(p: Papel) -> Option<Verde> {
    let em = |z: f32, y: f32| Vec3::new(-0.031, 0.12 + y, z);
    let cabo = |a: f32, b: f32| Verde::default().cano(&[(em(a, 0.0), 0.016), (em(b, 0.0), 0.016)], 5, "7e5638");
    match p {
        Papel::Vigia => Some(cabo(-0.75, 0.95).cano(&[(em(0.90, 0.0), 0.030), (em(0.98, 0.0), 0.030)], 5, "5a8c80").cano(&[(em(0.96, 0.0), 0.030), (em(1.06, 0.0), 0.060), (em(1.36, 0.0), 0.0)], 4, "f0e6cc")),
        Papel::Jardineiro => Some(cabo(-0.45, 0.85).cano(&[(em(0.86, 0.0) - Vec3::X * 0.24, 0.030), (em(0.86, 0.0) + Vec3::X * 0.24, 0.030)], 4, "a2947c")),
        _ => None,
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn o_golpe_deles_avisa_antes() {
        assert!(BATIDAS.iter().all(|b| b.ativo.0 >= 0.4 && b.ativo.1 > b.ativo.0 && b.fim > b.ativo.1));
    }
}
