//! Brasenhos: caçam em matilha, com a crina em brasa. Cercam, revezam o bote e acendem o que estiver derramado onde pousam.
//!
//! A brasa é matéria como outra qualquer. Água apaga, e brasenho apagado morde fraco, larga a caça e procura um fogareiro para
//! se acender de novo. Nada disso é exceção escrita aqui: a temperatura vem de `materia.rs`, este arquivo só reage a ela.
use std::f32::consts::{PI, TAU};

use bevy::prelude::*;

use crate::camera::{suave, CameraJogo};
use crate::cena::acaso;
use crate::coisa::{Catalogo, Poe};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::luta::{Armas, Ataque, Postura};
use crate::mapa::Mapa;
use crate::materia::{encosta, Chao, Materia, Regras};
use crate::mundo::{Fornos, Presenca};
use crate::rastro::Faiscas;
use crate::som::Voz;
use crate::vida::Vida;

const VIDA: f32 = 74.0;
const QUANTOS: usize = 3;
const TOCA: Vec3 = Vec3::new(-3.5, 0.0, -9.0);
/// temperatura da crina de um brasenho inteiro
pub const BRASA: f32 = 520.0;
/// abaixo disso a crina é carvão
const APAGA: f32 = 160.0;
/// segundos agachado antes do bote: é o que dá para ver e responder
const ARMA: f32 = 0.45;
const VOO: f32 = 0.42;
/// por mais perto que ele salte, a mordida não fecha antes disso
const MINIMO: f32 = 0.14;
/// distância em que a matilha roda em volta dele
const RODA: f32 = 3.3;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Acao {
    Ronda { para: Vec3, espera: f32 },
    Cerca,
    Arma { t: f32 },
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
    /// a crina ainda está acesa?
    pub aceso: bool,
    /// lugar dele na roda
    vaga: usize,
    /// segundos até querer morder de novo
    fome: f32,
    /// já decidiu o que fazer sobre este golpe do herói?
    notou: bool,
}

/// O que a matilha sabe junto.
#[derive(Resource, Default)]
struct Matilha {
    caca: bool,
    /// a roda gira devagar, e às vezes troca de lado
    giro: f32,
    lado: f32,
    renasce: f32,
    deu_dente: bool,
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Matilha>().add_systems(Startup, nasce).add_systems(Update, (junta, pensa).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento));
}

fn nasce(mut cmd: Commands, regras: Res<Regras>, racas: Res<crate::raca::Racas>, semente: Res<crate::bicho::Semente>, mapa: Res<Mapa>) {
    for i in 0..QUANTOS {
        let g = i as f32 / QUANTOS as f32 * TAU;
        let onde = mapa.resolve(TOCA + Vec3::new(g.cos(), 0.0, g.sin()) * 1.1, 0.4);
        cmd.spawn((
            Inimigo::novo("brasenho", "Brasenho", 0.42, 0.95, Postura::nova(42.0, 3.0)),
            Brasenho { acao: Acao::Ronda { para: onde, espera: g }, frente: Vec3::new(g.sin(), 0.0, g.cos()), semente: i as f32 * 17.3 + 2.0, raca: racas.da_vez(racas.brasenho.len(), i, semente.0 + 4.0), aceso: true, vaga: i, fome: 0.6 + 0.8 * i as f32, notou: false },
            Transform::from_translation(onde),
            Visibility::default(),
            (Vida::nova(VIDA), Materia::crina(&regras, BRASA), Presenca { raio: 0.28, meio: 0.42, no_chao: true }, Andador::novo(0.36, 0.95, Camada::Corpo)),
        ));
    }
}

/// Um viu, todos viram. Caiu a matilha inteira, outra aparece depois, longe dos olhos dele.
#[allow(clippy::too_many_arguments)]
fn junta(tempo: Res<Time>, cat: Res<Catalogo>, regras: Res<Regras>, mapa: Res<Mapa>, heroi: Single<(&Transform, &Vida), (With<Heroi>, Without<Brasenho>)>, mut m: ResMut<Matilha>, mut q: Query<(&mut Brasenho, &mut Inimigo, &mut Transform, &mut Vida, &mut Materia, &mut Andador)>, mut poe: MessageWriter<Poe>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    let (h, hv) = *heroi;
    let perto = q.iter().filter(|x| x.1.vivo()).map(|x| x.2.translation.distance(h.translation)).fold(f32::INFINITY, f32::min);
    let apanhou = q.iter().any(|x| x.1.vivo() && x.3.ferido < 0.2);
    let era = m.caca;
    m.caca = hv.viva() && (perto < if era { 15.0 } else { 7.0 } || apanhou);
    if m.caca && !era {
        voz.write(Voz { qual: "uiva", onde: TOCA, volume: 1.3 });
        m.lado = if acaso(tempo.elapsed_secs()) > 0.5 { 1.0 } else { -1.0 };
    }
    if acaso((tempo.elapsed_secs() * 0.4).floor() * 0.77) > 0.85 {
        m.lado = -m.lado;
    }
    m.giro += m.lado * 0.45 * dt;
    if perto < f32::INFINITY {
        m.renasce = 60.0;
        return;
    }
    if !m.deu_dente && m.renasce < 59.0 {
        m.deu_dente = true;
        if let Some(x) = q.iter().next() {
            poe.write(Poe { tipo: cat.acha("dente"), conteudo: Default::default(), onde: x.2.translation + Vec3::Y * 0.4, vel: Vec3::ZERO });
        }
    }
    m.renasce -= dt;
    if m.renasce < 0.0 && h.translation.distance(TOCA) > 8.0 {
        for (mut b, mut i, mut t, mut v, mut c, mut a) in &mut q {
            let g = b.vaga as f32 * 2.1;
            t.translation = mapa.resolve(TOCA + Vec3::new(g.cos(), 0.0, g.sin()) * 1.1, 0.4);
            (*v, *c, a.fantasma) = (Vida::nova(VIDA), Materia::crina(&regras, BRASA), false);
            (i.caiu, i.postura) = (false, Postura::nova(i.postura.cheia, i.postura.dura));
            (b.acao, b.aceso) = (Acao::Ronda { para: t.translation, espera: g }, true);
        }
    }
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
    chao: Res<Chao>,
    fornos: Res<Fornos>,
    mapa: Res<Mapa>,
    m: Res<Matilha>,
    mut fichas: ResMut<Fichas>,
    cam: Single<&CameraJogo>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida, &mut Materia), Without<Inimigo>>,
    mut q: Query<Corpos>,
    mut faiscas: MessageWriter<Faiscas>,
    mut impactos: MessageWriter<Impacto>,
    mut fato: MessageWriter<Fato>,
    mut voz: MessageWriter<Voz>,
) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let (mut h, ht, mut hv, mut hm) = heroi.into_inner();
    let olha = Quat::from_rotation_y(cam.giro) * Vec3::NEG_Z;
    let encharcado = hm.cobre[regras.sub("agua")] > hm.cabe() * 0.25;
    let outros: Vec<(Entity, Vec3)> = q.iter().filter(|x| x.2.vivo()).map(|x| (x.0, x.3.translation)).collect();
    let vivos = outros.len().max(1);
    for (eu, mut b, mut ini, mut t, mut a, v, mut corpo) in &mut q {
        let aqui = t.translation;
        let d = (ht.translation - aqui).with_y(0.0);
        let (dist, dir) = (d.length(), d.normalize_or(b.frente));
        let s = tempo.elapsed_secs() + b.semente;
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
            fato.write(Fato("apagou:brasenho".into()));
            voz.write(Voz { qual: "ganido", onde: aqui, volume: 0.5 });
        } else if !b.aceso && corpo.temp > 420.0 {
            b.aceso = true;
            corpo.repouso = BRASA;
            fato.write(Fato("acendeu:brasenho".into()));
        }
        // ocupado com outro, o herói é convite
        b.fome -= dt * if encharcado { 0.4 } else if h.cortando() { 2.2 } else { 1.0 };
        let vem_golpe = h.cortando() && dist < 2.5 && h.frente.dot(-dir) > 0.4;
        let assusta = vem_golpe && !b.notou && acaso(s * 3.1) < 0.45;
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
                    anda = olhar * 1.1;
                    // travou em alguma coisa? desiste e escolhe outro canto
                    novo.1 = espera.max(0.8) - if a.real.length() < 0.2 { dt * 2.0 } else { 0.0 };
                }
                if novo.1 <= 0.0 {
                    let g = acaso(s) * TAU;
                    novo = (mapa.resolve(TOCA + Vec3::new(g.cos(), 0.0, g.sin()) * (0.6 + 2.2 * acaso(s + 0.5)), 0.5), 1.0 + 3.0 * acaso(s + 0.2));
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
                    let raio = RODA + if encharcado { 1.3 } else { 0.0 } + 0.35 * (s * 0.9).sin();
                    let g = m.giro + b.vaga as f32 / vivos as f32 * TAU;
                    let lugar = mapa.resolve(ht.translation + Vec3::new(g.cos(), 0.0, g.sin()) * raio, 0.5);
                    let falta = (lugar - aqui).with_y(0.0);
                    anda = falta.clamp_length_max(1.0) * if dist > 6.0 { 6.2 } else { 3.4 };
                    // atravessar por cima dele não é cercar: contorna
                    if dist < 1.9 && anda.dot(dir) > 0.0 {
                        anda = (anda - dir * anda.dot(dir)) - dir * 1.6;
                    }
                    if dist > 6.0 {
                        olhar = anda.normalize_or(dir);
                    }
                    // quem está fora da tela espera mais: levar mordida sem ver não é desafio, é azar
                    let visto = (-dir).dot(olha) > 0.35;
                    if !visto {
                        b.fome += dt * 0.55;
                    }
                    if b.fome < 0.0 && dist < 4.6 && dist > 1.2 && fichas.0 < armas.modo().fichas {
                        fichas.0 += 1;
                        b.acao = Acao::Arma { t: 0.0 };
                        voz.write(Voz { qual: "rosna", onde: aqui, volume: 0.5 });
                    }
                }
            }
            Acao::Arma { t: ta } => {
                let ta = ta + dt;
                vira = 9.0;
                anda = -dir * 0.8;
                ini.aviso = Some(ARMA - ta + chega(salto).max(MINIMO));
                b.acao = Acao::Arma { t: ta };
                if ta > ARMA {
                    // mira um pouco além dele: quem desvia de lado o vê passar
                    b.acao = Acao::Bote { t: 0.0, dir, passo: salto, valeu: false };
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
                    b.fome = 1.5 + 2.2 * acaso(s * 1.3);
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
                    Some(f) if f.distance(aqui) < 1.15 => b.acao = Acao::Acende { t: 0.0 },
                    Some(f) => {
                        anda = (f - aqui).normalize_or(dir) * 4.6;
                        olhar = anda.normalize();
                    }
                    None => b.acao = Acao::Volta { t: 0.0 },
                }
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
        let pisa = !matches!(b.acao, Acao::Bote { .. } | Acao::Voa { .. } | Acao::Foge | Acao::Cai { .. });
        if pisa && b.aceso && anda.length() > 0.3 && molhado(&chao, &regras, aqui + anda.normalize() * 0.6) {
            let desvia = [0.9, -0.9, 1.7, -1.7].map(|g| Quat::from_rotation_y(g) * anda);
            anda = *desvia.iter().find(|x| !molhado(&chao, &regras, aqui + x.normalize() * 0.6)).unwrap_or(&(-anda * 0.5));
        }
        // um não pisa no outro
        for (_, p) in outros.iter().filter(|x| x.0 != eu) {
            let longe = (aqui - *p).with_y(0.0);
            if longe.length() < 1.1 && pisa {
                anda += longe.normalize_or(Vec3::X) * (1.1 - longe.length()) * 3.0;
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
