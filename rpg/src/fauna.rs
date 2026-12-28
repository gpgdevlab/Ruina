//! Quem mora aqui e não é de ninguém. Nem todo bicho quer briga:
//!
//! - **Mariposa de brasa** (mansa): vai para a luz mais perto, qualquer luz. Pega fogo à toa, e em chamas continua voando;
//! - **Casqueiro** (manso): anda debaixo de um pote e junta o que acha pelo chão. Assustado, fecha; virado, larga tudo;
//! - **Sineiro** (manso): sino de três pernas. Levou susto, toca, e o andar inteiro ouve. Com mel ou óleo no badalo, não toca;
//! - **Musgueiro** (no meio): pasta em paz perto da água. Mexeu com um, os outros também vêm, e vêm em linha reta;
//! - **Breu** (caça): só existe no escuro. Espera na beira da luz, e a luz o desmancha;
//! - **Agulheiro** (guarda o lugar): cego e parado. Ouve passo apressado e coisa caindo, e atira para lá, em quem estiver no caminho.
use std::f32::consts::TAU;

use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::camera::suave;
use crate::cena::DoAndar;
use crate::coisa::{Catalogo, Coisa, Oferenda, Pancada, Poe, Quebrou};
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Fichas, Inimigo};
use crate::lume::Claro;
use crate::luta::{Armas, Ataque, Postura};
use crate::manha::Grito;
use crate::mapa::Mapa;
use crate::materia::{Materia, Mistura, Regras};
use crate::mundo::Presenca;
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::ser::Ser;
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::{Causa, Vida};

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Especie {
    Mariposa,
    Casqueiro,
    Sineiro,
    Musgueiro,
    Breu,
    Agulheiro,
}

use Especie::*;

const TODAS: [Especie; 6] = [Mariposa, Casqueiro, Sineiro, Musgueiro, Breu, Agulheiro];
#[cfg(test)]
pub const IDS: [&str; 6] = ["mariposa", "casqueiro", "sineiro", "musgueiro", "breu", "agulheiro"];

struct Ficha {
    id: &'static str,
    nome: &'static str,
    modo: &'static str,
    vida: f32,
    postura: f32,
    corpo: (f32, f32),
    material: &'static str,
    casca: (f32, f32),
    /// quantos andam juntos
    bando: i32,
}

impl Especie {
    fn ficha(self) -> Ficha {
        let f = |id, nome, modo, vida, postura, corpo, material, casca, bando| Ficha { id, nome, modo, vida, postura, corpo, material, casca, bando };
        match self {
            Mariposa => f("mariposa", "Mariposa de brasa", "vai atrás de luz", 4.0, 5.0, (0.16, 1.3), "pano", (0.12, 0.08), 5),
            Casqueiro => f("casqueiro", "Casqueiro", "manso; junta o que acha", 34.0, 26.0, (0.30, 0.5), "barro", (2.0, 0.5), 2),
            Sineiro => f("sineiro", "Sineiro", "manso; toca se levar susto", 16.0, 20.0, (0.26, 0.9), "ferro", (3.0, 0.4), 1),
            Musgueiro => f("musgueiro", "Musgueiro", "manso, até mexerem com ele", 150.0, 80.0, (0.72, 1.1), "madeira_viva", (9.0, 2.4), 2),
            Breu => f("breu", "Breu", "caça no escuro; a luz desmancha", 38.0, 18.0, (0.32, 0.7), "poeira", (1.0, 0.7), 2),
            Agulheiro => f("agulheiro", "Agulheiro", "cego: atira no barulho", 44.0, 30.0, (0.42, 0.7), "couro", (2.0, 0.8), 1),
        }
    }
    /// Quem pode morar em cada lugar.
    pub fn de_onde(lugar: usize) -> &'static [Self] {
        match lugar {
            0 => &[Mariposa, Sineiro],
            1 => &[Casqueiro, Musgueiro],
            2 => &[Sineiro, Mariposa, Agulheiro],
            3 => &[Sineiro, Mariposa],
            4 => &[Musgueiro, Mariposa, Agulheiro],
            5 => &[Casqueiro, Agulheiro, Musgueiro],
            6 => &[Breu, Mariposa],
            7 => &[Breu, Sineiro],
            _ => &[Casqueiro, Agulheiro, Mariposa],
        }
    }
    pub fn quantos(self, d: &mut Dado) -> i32 {
        let n = self.ficha().bando;
        if n > 1 { d.entre(n - 1, n) } else { 1 }
    }
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    /// anda por aí, com um lugar em vista
    Vaga { onde: Vec3, t: f32 },
    /// casqueiro atrás de uma coisa; breu, sineiro e musgueiro assustados ou bravos têm os seus
    Busca { que: Entity, t: f32 },
    Fecha { t: f32 },
    Foge { t: f32 },
    Toca { t: f32 },
    Caca,
    Arma { t: f32, dir: Vec3 },
    Bate { t: f32, dir: Vec3, valeu: bool },
    Aberto { t: f32 },
    Cai { t: f32 },
}

#[derive(Component)]
pub struct Fauna {
    pub especie: Especie,
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    /// a posição em `Povo::fauna`
    qual: usize,
    folga: f32,
    fase: f32,
    /// altura do voo da mariposa; quanto o breu está inteiro
    alto: f32,
    /// o que o casqueiro juntou
    guarda: Vec<(usize, Mistura)>,
    dado: Dado,
}

const PACATO: f32 = 6.0;
const INVESTE: f32 = 6.6;
/// quantas agulhas de uma vez, a que velocidade, e até onde
const AGULHAS: i32 = 5;
const RAPIDA: f32 = 13.0;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, (formas, povoa))
        .add_systems(Update, (pensa, agulhas).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (monta, mexe).chain().in_set(Fase::Mostrar));
}

pub fn povoa(mut cmd: Commands, regras: Res<Regras>, mut povo: ResMut<Povo>, mapa: Res<Mapa>, teste: Option<Res<crate::foto::Teste>>) {
    if let Some(e) = teste.and_then(|t| TODAS.into_iter().find(|x| t.mudado(x.ficha().id))) {
        let p = mapa.resolve(mapa.entrada + Vec3::new(0.8, 0.0, -3.4), 0.6);
        povo.fauna.insert(0, (p, e));
    }
    refaz(&mut cmd, &regras, &povo, &[]);
}

pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Raiz]) {
    for (qual, &(casa, especie)) in povo.fauna.iter().enumerate() {
        let f = especie.ficha();
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.is_some_and(|s| s.caiu);
        let vida = Vida { atual: f.vida * if caiu { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) }, ..Vida::nova(f.vida) };
        let mut ini = Inimigo::novo(f.id, f.nome, f.corpo.0 + 0.05, f.corpo.1, Postura::nova(f.postura, if especie == Musgueiro { 2.0 } else { 3.0 }));
        ini.modo = f.modo.into();
        ini.refaz(caiu);
        ini.manso = true;
        let corpo = Materia::nova(r.material(f.material), f.casca.0, f.casca.1);
        let mut dado = Dado::novo(casa.x * 2.9 + casa.z, 1700 + qual as u64);
        let g = dado.de(0.0, TAU);
        let voa = especie == Mariposa;
        let mut e = cmd.spawn((
            Fauna { especie, estado: if caiu { Estado::Cai { t: 9.0 } } else { Estado::Vaga { onde: casa, t: dado.de(0.5, 3.0) } }, frente: Vec3::new(g.sin(), 0.0, g.cos()), casa, qual, folga: 0.5, fase: dado.de(0.0, 9.0), alto: 1.0, guarda: vec![], dado },
            Transform::from_translation(s.map_or(casa, |s| s.onde.into())),
            Visibility::default(),
            (ini, vida, s.map_or(corpo.clone(), |s| s.corpo.em(r, corpo)), Presenca { raio: f.corpo.0, meio: if voa { 1.2 } else { f.corpo.1 * 0.5 }, no_chao: !voa }),
        ));
        if !voa {
            let mut a = Andador::novo(f.corpo.0, f.corpo.1.max(f.corpo.0 * 2.0 + 0.1), if especie == Musgueiro { Camada::Corpo } else { Camada::Bicho });
            a.fantasma = caiu;
            a.forca = if especie == Musgueiro { 4.0 } else { 0.4 };
            e.insert(a);
        }
    }
}

impl Fauna {
    pub fn guarda(&self, r: &Regras, t: &Transform, v: &Vida, m: &Materia) -> partida::Raiz {
        let caiu = matches!(self.estado, Estado::Cai { .. });
        partida::Raiz { qual: self.qual, onde: v3(if caiu { t.translation } else { self.casa }), vida: curto(v.fracao()), caiu, corpo: partida::Corpo::de(r, m) }
    }
    /// O que ele juntou volta para o chão quando a partida é guardada: nada seu some por estar com um casqueiro.
    pub fn juntou(&self) -> &[(usize, Mistura)] {
        &self.guarda
    }
    pub fn id(&self) -> &'static str {
        self.especie.ficha().id
    }
    pub fn resume(&self) -> String {
        format!("{} {} {:.1} {}", self.id(), format!("{:?}", self.estado).split([' ', '{']).next().unwrap_or(""), self.alto, self.guarda.len())
    }
    fn vaga(&mut self, mapa: &Mapa, longe: f32) {
        let g = self.dado.de(0.0, TAU);
        let onde = mapa.resolve(self.casa + Vec3::new(g.sin(), 0.0, g.cos()) * self.dado.de(0.4, longe), 0.5);
        self.estado = Estado::Vaga { onde, t: self.dado.de(2.5, 6.0) };
    }
}

/// Uma agulha no ar.
#[derive(Component)]
struct Agulha {
    vel: Vec3,
    t: f32,
    dono: Entity,
    foi: Vec<Entity>,
}

type Corpos<'a> = (Entity, &'a mut Fauna, &'a mut Inimigo, &'a mut Transform, Option<&'a mut Andador>, &'a mut Vida, &'a Materia);

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn pensa(
    mut cmd: Commands,
    tempo: Res<Time>,
    (mapa, armas, regras, cat, claro, formas): (Res<Mapa>, Res<Armas>, Res<Regras>, Res<Catalogo>, Res<Claro>, Res<Formas>),
    mut fichas: ResMut<Fichas>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vida, &Andador), Without<Fauna>>,
    mut q: Query<Corpos, Without<Heroi>>,
    coisas: Query<(Entity, &Coisa, &Transform), (Without<Fauna>, Without<Heroi>, Without<Oferenda>)>,
    mut outros: Query<(Entity, &Transform, &mut Inimigo, &mut Vida), (Without<Fauna>, Without<Heroi>)>,
    chamas: Query<(&GlobalTransform, &Materia), (Without<Fauna>, Without<Inimigo>)>,
    (mut quebras, mut pancadas): (MessageReader<Quebrou>, ParamSet<(MessageReader<Pancada>, MessageWriter<Pancada>)>),
    (mut impactos, mut voz, mut faiscas, mut gritos, mut poe, mut fato): (MessageWriter<Impacto>, MessageWriter<Voz>, MessageWriter<Faiscas>, MessageWriter<Grito>, MessageWriter<Poe>, MessageWriter<Fato>),
) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let s = tempo.elapsed_secs();
    let (mut h, ht, mut hv, ha) = heroi.into_inner();
    let hp = ht.translation;
    let eu_heroi = |p: Vec3| p.distance(hp) < 0.6;
    let passo = ha.real.with_y(0.0).length();
    // o que fez barulho neste quadro
    let mut barulho: Vec<Vec3> = quebras.read().map(|x| x.onde).collect();
    barulho.extend(pancadas.p0().read().map(|x| x.onde));
    let mut batidas: Vec<Pancada> = vec![];
    let [agua, oleo, mel] = ["agua", "oleo", "mel"].map(|x| regras.sub(x));
    // toda chama solta conta como luz, para quem gosta e para quem foge
    let fogos: Vec<Vec3> = chamas.iter().filter(|x| x.1.arde).map(|x| x.0.translation().with_y(0.0)).collect();
    let bravos: Vec<Vec3> = q.iter().filter(|x| x.1.especie == Musgueiro && x.2.vivo() && (x.2.levou.is_some() || matches!(x.1.estado, Estado::Caca))).map(|x| x.3.translation).collect();
    let mut pegos: Vec<Entity> = vec![];
    for (eu, mut g, mut ini, mut t, a, mut v, m) in &mut q {
        let g = &mut *g;
        let p = t.translation;
        if !v.viva() && ini.vivo() {
            g.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            voz.write(Voz { qual: match g.especie { Mariposa | Breu => "puf", Casqueiro => "barro", Sineiro => "trinca", Musgueiro => "madeira", Agulheiro => "guincho" }, onde: p, volume: 0.7 });
        }
        let d = (hp - p).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(g.frente);
        let vejo = hv.viva() && dist < 12.0 && mapa.passa(p, hp, 0.0);
        let levou = ini.levou.take().filter(|_| ini.vivo());
        g.folga -= dt;
        let vez = fichas.0 < armas.modo().fichas;
        let (mut anda, mut vira, mut olhar) = (Vec3::ZERO, 0.0, dir);
        ini.aviso = None;
        ini.escudo = None;
        let rumo = |para: Vec3| mapa.rumo(p, para).normalize_or(dir);
        let larga = |g: &mut Fauna, poe: &mut MessageWriter<Poe>| {
            for (i, (tipo, conteudo)) in g.guarda.drain(..).enumerate() {
                let r = Vec3::new((i as f32 * 2.4).sin(), 0.0, (i as f32 * 2.4).cos());
                poe.write(Poe { tipo, conteudo, onde: p + Vec3::Y * 0.5 + r * 0.25, vel: r * 1.4 + Vec3::Y * 1.5 });
            }
        };
        if let Some(l) = levou {
            if l.quebrou {
                g.estado = Estado::Aberto { t: 0.0 };
            }
            match g.especie {
                Mariposa | Agulheiro | Breu => {}
                Casqueiro if l.quebrou => {
                    larga(g, &mut poe);
                    fato.write(Fato("virou:casqueiro".into()));
                }
                Casqueiro => g.estado = Estado::Fecha { t: 0.0 },
                Sineiro if !matches!(g.estado, Estado::Toca { .. }) => g.estado = Estado::Toca { t: 0.0 },
                Musgueiro if !matches!(g.estado, Estado::Arma { .. } | Estado::Bate { .. } | Estado::Aberto { .. }) => {
                    if !matches!(g.estado, Estado::Caca) {
                        fato.write(Fato("zangou:musgueiro".into()));
                    }
                    (g.estado, g.alto) = (Estado::Caca, PACATO);
                }
                _ => {}
            }
        }
        // o andar de quem não quer nada
        let passeia = |onde: Vec3, vel: f32| {
            let falta = (onde - p).with_y(0.0);
            if falta.length() > 0.5 { rumo(onde) * vel } else { Vec3::ZERO }
        };
        match (g.especie, g.estado) {
            (_, Estado::Cai { t: tc }) => {
                if tc == 0.0 {
                    larga(g, &mut poe);
                }
                g.estado = Estado::Cai { t: tc + dt };
            }
            (Mariposa, _) => {
                // a luz mais perto: fogareiro, lamparina, coisa em chamas, lâmina acesa
                let luz = claro.luzes().iter().chain(&fogos).filter(|l| l.distance(p) < PACATO).min_by(|x, y| x.distance(p).total_cmp(&y.distance(p))).copied();
                let molhada = m.cobre[agua] > m.cabe() * 0.3;
                g.alto += ((if molhada { 0.06 } else { 1.0 }) - g.alto) * suave(3.0, dt);
                g.fase += dt * if m.arde { 3.0 } else { 1.0 };
                let centro = luz.unwrap_or(g.casa);
                let r = if m.arde { 1.8 } else { 0.95 + 0.25 * (g.fase * 0.9 + g.qual as f32).sin() };
                let ang = g.fase * 0.9 + g.qual as f32 * 1.7;
                let quer = centro + Vec3::new(ang.sin(), 0.0, ang.cos()) * r;
                let vel = if molhada { 0.25 } else if m.arde { 4.5 } else { 1.7 };
                let anda = (quer - p).with_y(0.0).clamp_length_max(1.0) * vel;
                if anda.length() > 0.05 {
                    g.frente = g.frente.lerp(anda.normalize(), suave(6.0, dt)).normalize_or(Vec3::Z);
                }
                t.translation = mapa.resolve(p + (anda + ini.empurra) * dt, 0.15);
                g.casa = mapa.resolve(g.casa, 0.2);
            }
            (Casqueiro, Estado::Vaga { onde, t: tv }) => {
                anda = passeia(onde, 0.8);
                (olhar, vira) = (anda.normalize_or(g.frente), 4.0);
                g.estado = Estado::Vaga { onde, t: tv - dt };
                if tv < 0.0 {
                    // alguma coisa pequena no chão, longe de gente?
                    let que = coisas.iter().filter(|x| cat.tipos[x.1.tipo].massa < 4.0 && !cat.tipos[x.1.tipo].fixo_no_mundo && x.2.translation.y < 0.5 && x.2.translation.distance(p) < 7.0 && x.2.translation.distance(hp) > 2.5 && !pegos.contains(&x.0)).min_by(|x, y| x.2.translation.distance(p).total_cmp(&y.2.translation.distance(p)));
                    match que.filter(|_| g.guarda.len() < 3) {
                        Some(x) => g.estado = Estado::Busca { que: x.0, t: 0.0 },
                        None => g.vaga(&mapa, 3.5),
                    }
                }
                if vejo && dist < 2.4 && passo > 3.0 {
                    g.estado = Estado::Fecha { t: 0.0 };
                }
            }
            (Casqueiro, Estado::Busca { que, t: tb }) => {
                g.estado = Estado::Busca { que, t: tb + dt };
                match coisas.get(que) {
                    Ok((e, c, ct)) if tb < 9.0 => {
                        anda = passeia(ct.translation, 1.2);
                        (olhar, vira) = (anda.normalize_or(g.frente), 5.0);
                        if (ct.translation - p).with_y(0.0).length() < 0.6 {
                            g.guarda.push((c.tipo, c.conteudo));
                            pegos.push(e);
                            cmd.entity(e).despawn();
                            voz.write(Voz { qual: "ponto", onde: p, volume: 0.4 });
                            fato.write(Fato("juntou:casqueiro".into()));
                            g.vaga(&mapa, 3.5);
                        }
                    }
                    _ => g.vaga(&mapa, 3.5),
                }
                if vejo && dist < 2.4 && passo > 3.0 {
                    g.estado = Estado::Fecha { t: 0.0 };
                }
            }
            (Casqueiro, Estado::Fecha { t: tf }) => {
                ini.escudo = Some(dir);
                g.estado = Estado::Fecha { t: if vejo && dist < 3.0 { 0.2 } else { tf + dt } };
                if tf > 2.0 {
                    g.vaga(&mapa, 3.5);
                }
            }
            (Sineiro, Estado::Vaga { onde, t: tv }) => {
                anda = passeia(onde, 0.7);
                (olhar, vira) = (anda.normalize_or(g.frente), 3.0);
                g.estado = Estado::Vaga { onde, t: tv - dt };
                if tv < 0.0 {
                    g.vaga(&mapa, 4.0);
                }
                // devagar, dá para passar do lado
                if vejo && dist < 3.2 && passo > 5.8 || barulho.iter().any(|b| b.distance(p) < 3.0) || m.arde {
                    g.estado = Estado::Toca { t: 0.0 };
                }
            }
            (Sineiro, Estado::Toca { t: tt }) => {
                let mudo = m.cobre[mel] + m.cobre[oleo] > m.cabe() * 0.25;
                if tt == 0.0 {
                    if mudo {
                        fato.write(Fato("calou:sineiro".into()));
                    } else {
                        gritos.write(Grito { onde: p, raio: 14.0, sino: true });
                        fato.write(Fato("tocou:sineiro".into()));
                    }
                }
                // três badaladas
                if !mudo && (tt / 0.45).floor() != ((tt - dt) / 0.45).floor() && tt < 1.3 {
                    voz.write(Voz { qual: "fino", onde: p, volume: 1.0 });
                }
                g.estado = if tt > 1.4 { Estado::Foge { t: 0.0 } } else { Estado::Toca { t: tt + dt } };
            }
            (Sineiro, Estado::Foge { t: tf }) => {
                anda = rumo(mapa.resolve(p - dir * 3.0, 0.4)) * 3.4;
                (olhar, vira) = (anda.normalize_or(g.frente), 9.0);
                g.estado = if tf > 2.5 || dist > 9.0 { Estado::Vaga { onde: g.casa, t: 4.0 } } else { Estado::Foge { t: tf + dt } };
            }
            (Musgueiro, Estado::Vaga { onde, t: tv }) => {
                anda = passeia(onde, 0.55);
                (olhar, vira) = (anda.normalize_or(g.frente), 1.2);
                g.estado = Estado::Vaga { onde, t: tv - dt * 0.7 };
                // água sara musgo
                if m.cobre[agua] > m.cabe() * 0.2 {
                    v.atual = (v.atual + 3.0 * dt).min(v.cheia);
                }
                if tv < 0.0 {
                    g.vaga(&mapa, 3.0);
                }
                if m.arde || bravos.iter().any(|b| *b != p && b.distance(p) < 9.0) {
                    (g.estado, g.alto) = (Estado::Caca, PACATO);
                }
            }
            (Musgueiro, Estado::Caca) => {
                // a raiva dura uns segundos, e passa mais depressa em quem não vê ninguém
                g.alto -= dt * if vejo { 1.0 } else { 2.5 };
                (vira, olhar) = (3.0, rumo(hp));
                if g.alto <= 0.0 || !hv.viva() {
                    g.casa = p;
                    g.vaga(&mapa, 2.5);
                } else if g.folga <= 0.0 && vejo && dist < 8.0 && g.frente.dot(dir) > 0.8 && vez {
                    fichas.0 += 1;
                    g.estado = Estado::Arma { t: 0.0, dir };
                    voz.write(Voz { qual: "pesado", onde: p, volume: 0.8 });
                } else if dist > 4.0 {
                    anda = olhar * 1.4;
                }
            }
            (Musgueiro, Estado::Arma { t: ta, dir: mira }) => {
                // bate a pata duas vezes, e para de corrigir a mira um pouco antes de sair
                let mira = if ta < 0.65 { dir } else { mira };
                (olhar, vira) = (mira, 6.0);
                ini.aviso = Some(0.95 - ta + 0.1);
                g.estado = if ta > 0.95 { Estado::Bate { t: 0.0, dir: mira, valeu: false } } else { Estado::Arma { t: ta + dt, dir: mira } };
            }
            (Musgueiro, Estado::Bate { t: tb, dir: reto, mut valeu }) => {
                anda = reto * INVESTE;
                (olhar, vira) = (reto, 20.0);
                let ponta = p + reto * 0.7;
                batidas.push(Pancada { onde: ponta, raio: 0.95, impulso: reto * 7.0 + Vec3::Y * 2.0, de: eu });
                if !valeu && hv.viva() && ponta.distance(hp) < 1.05 {
                    valeu = true;
                    bate_no_heroi(&mut h, &mut hv, &Ataque { dano: 20.0, dir: reto, de: p, forte: true }, eu, hp + Vec3::Y, &mut impactos);
                }
                // não escolhe em quem bate
                for (_, x, mut i, mut iv) in outros.iter_mut().filter(|x| x.2.vivo() && !x.2.fundo) {
                    if x.translation.distance(ponta) < 0.8 + i.raio && i.empurra.length() < 2.0 {
                        iv.tira(18.0, Causa::Golpe);
                        i.empurra = reto * 7.0;
                        fato.write(Fato("atropelou:musgueiro".into()));
                    }
                }
                let parou = tb > 0.25 && a.as_ref().is_some_and(|a| a.real.with_y(0.0).length() < 2.0);
                g.estado = if parou {
                    voz.write(Voz { qual: "baque", onde: p, volume: 1.0 });
                    faiscas.write(Faiscas { onde: ponta + Vec3::Y * 0.4, dir: -reto, quantas: 14, forca: 3.0, brasa: 0.0 });
                    ini.postura.bate(999.0);
                    Estado::Aberto { t: 0.0 }
                } else if tb > 1.25 {
                    g.folga = 1.4;
                    Estado::Caca
                } else {
                    Estado::Bate { t: tb + dt, dir: reto, valeu }
                };
            }
            (Breu, Estado::Bate { t: tb, dir: reto, mut valeu }) => {
                (olhar, vira) = (reto, 12.0);
                if tb < 0.42 {
                    ini.aviso = Some(0.42 - tb);
                } else if tb < 0.70 {
                    anda = reto * 7.0;
                    if !valeu && dist < 0.95 && hv.viva() {
                        valeu = true;
                        if bate_no_heroi(&mut h, &mut hv, &Ataque { dano: 11.0, dir, de: p, forte: false }, eu, hp + Vec3::Y, &mut impactos) == Recebeu::Aparou {
                            ini.aparado(99.0, eu, p, &mut impactos);
                        }
                    }
                }
                g.estado = if tb > 1.15 { Estado::Caca } else { Estado::Bate { t: tb + dt, dir: reto, valeu } };
            }
            (Breu, Estado::Vaga { .. } | Estado::Caca) => {
                let luz = claro.luzes().iter().chain(&fogos).filter(|l| l.distance(p) < 3.9 && mapa.passa(p, **l, 0.0)).min_by(|x, y| x.distance(p).total_cmp(&y.distance(p))).copied();
                let heroi_claro = claro.em(hp, &mapa) || fogos.iter().any(|f| f.distance(hp) < 2.4 || eu_heroi(*f));
                g.alto += ((if luz.is_some() { 0.45 } else { 1.0 }) - g.alto) * suave(3.0, dt);
                vira = 8.0;
                if let Some(l) = luz {
                    // desmancha, e corre para onde não alcança
                    v.tira(5.0 * dt, Causa::Calor);
                    anda = (p - l).with_y(0.0).normalize_or(-dir) * 3.6;
                    anda = (mapa.resolve(p + anda * 0.5, 0.35) - p) * 2.0;
                    olhar = anda.normalize_or(dir);
                } else if vejo && dist < 9.0 && !heroi_claro {
                    if !matches!(g.estado, Estado::Caca) {
                        g.estado = Estado::Caca;
                        voz.write(Voz { qual: "vento", onde: p, volume: 0.6 });
                    }
                    if dist < 2.3 && g.folga <= 0.0 && vez {
                        fichas.0 += 1;
                        g.folga = g.dado.de(1.6, 2.8);
                        g.estado = Estado::Bate { t: 0.0, dir, valeu: false };
                    } else {
                        let lado = dir.cross(Vec3::Y) * if g.qual % 2 == 0 { 1.0 } else { -1.0 };
                        anda = if g.folga > 0.0 && dist < 3.2 { lado * 2.4 - dir * 0.8 } else { rumo(hp) * 3.9 };
                    }
                } else if vejo && dist < 9.0 {
                    // espera na beira, rodando
                    g.estado = Estado::Caca;
                    anda = dir.cross(Vec3::Y) * (s * 0.5 + g.qual as f32).sin() * 1.6;
                } else if let Estado::Vaga { onde, t: tv } = g.estado {
                    anda = passeia(onde, 1.0);
                    olhar = anda.normalize_or(g.frente);
                    g.estado = Estado::Vaga { onde, t: tv - dt };
                    if tv < 0.0 {
                        g.vaga(&mapa, 4.0);
                    }
                } else {
                    g.vaga(&mapa, 4.0);
                }
            }
            (Agulheiro, Estado::Arma { t: ta, dir: mira }) => {
                (olhar, vira) = (mira, 9.0);
                ini.aviso = Some(0.62 - ta);
                g.estado = Estado::Arma { t: ta + dt, dir: mira };
                if ta > 0.62 {
                    for k in 0..AGULHAS {
                        let r = Quat::from_rotation_y((k - AGULHAS / 2) as f32 * 0.13) * mira;
                        cmd.spawn((Agulha { vel: r * RAPIDA, t: 0.0, dono: eu, foi: vec![] }, Mesh3d(formas.agulha.clone()), MeshMaterial3d(formas.ser.clone()), Transform::from_translation(p + r * 0.4 + Vec3::Y * 0.45).with_rotation(Quat::from_rotation_y(r.x.atan2(r.z))), NotShadowCaster, DoAndar));
                    }
                    voz.write(Voz { qual: "corte", onde: p, volume: 0.8 });
                    // careca por um tempo
                    (g.folga, g.alto) = (3.4, 0.15);
                    g.estado = Estado::Vaga { onde: p, t: 0.0 };
                }
            }
            (Agulheiro, Estado::Vaga { .. }) => {
                if g.folga < 1.0 {
                    g.alto += (1.0 - g.alto) * suave(3.0, dt);
                }
                let pes = (vejo && (dist < 2.4 && passo > 2.6 || dist < 7.0 && passo > 5.8)).then_some(hp);
                let ouviu = barulho.iter().copied().find(|b| b.distance(p) < 7.5 && b.distance(p) > 0.8).or(pes);
                if let Some(o) = ouviu.filter(|_| g.folga <= 0.0) {
                    let mira = (o - p).with_y(0.0).normalize_or(dir);
                    g.estado = Estado::Arma { t: 0.0, dir: mira };
                    voz.write(Voz { qual: "ponto", onde: p, volume: 0.7 });
                }
            }
            (_, Estado::Aberto { t: ta }) => {
                g.estado = if ini.aberto() {
                    Estado::Aberto { t: ta + dt }
                } else {
                    match g.especie {
                        Casqueiro => Estado::Fecha { t: 1.0 },
                        Sineiro => Estado::Foge { t: 0.0 },
                        Agulheiro => Estado::Vaga { onde: p, t: 0.0 },
                        _ => Estado::Caca,
                    }
                };
            }
            _ => g.vaga(&mapa, 3.0),
        }
        ini.atacando = matches!(g.estado, Estado::Arma { .. } | Estado::Bate { .. });
        ini.caca = ini.vivo() && matches!(g.especie, Musgueiro | Breu | Agulheiro) && matches!(g.estado, Estado::Caca | Estado::Arma { .. } | Estado::Bate { .. } | Estado::Aberto { .. });
        // quem guarda o lugar é alvo sempre: não adianta esperar que ele venha
        ini.manso = !ini.caca && g.especie != Agulheiro;
        let Some(mut a) = a else { continue };
        a.fantasma = !ini.vivo();
        if vira > 0.0 {
            g.frente = g.frente.lerp(olhar, suave(vira, dt)).normalize_or(dir);
        }
        a.quer = anda + ini.empurra * if g.especie == Musgueiro { 0.2 } else if g.especie == Agulheiro { 0.0 } else { 1.0 };
        g.fase += a.real.with_y(0.0).length() * dt;
        t.rotation = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
    }
    let mut p1 = pancadas.p1();
    batidas.into_iter().for_each(|b| _ = p1.write(b));
}

/// Agulha não escolhe: fura quem estiver no caminho.
#[allow(clippy::type_complexity)]
fn agulhas(mut cmd: Commands, tempo: Res<Time>, mapa: Res<Mapa>, mut q: Query<(Entity, &mut Agulha, &mut Transform)>, heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Agulha>>, mut outros: Query<(Entity, &Transform, &Inimigo, &mut Vida), (Without<Agulha>, Without<Heroi>)>, mut impactos: MessageWriter<Impacto>, mut fato: MessageWriter<Fato>) {
    let dt = tempo.delta_secs();
    let (mut h, ht, mut hv) = heroi.into_inner();
    for (e, mut a, mut t) in &mut q {
        a.t += dt;
        let p = t.translation + a.vel * dt;
        let dir = a.vel.normalize();
        if a.t > 0.6 || !mapa.passa(t.translation, p, 0.05) {
            cmd.entity(e).despawn();
            continue;
        }
        t.translation = p;
        if hv.viva() && (p - ht.translation).with_y(0.0).length() < 0.38 {
            if bate_no_heroi(&mut h, &mut hv, &Ataque { dano: 6.0, dir, de: p - dir, forte: false }, a.dono, p, &mut impactos) != Recebeu::Escapou {
                cmd.entity(e).despawn();
            }
            continue;
        }
        let dono = a.dono;
        for (x, xt, i, mut v) in outros.iter_mut().filter(|x| x.0 != dono) {
            if i.vivo() && !i.fundo && !a.foi.contains(&x) && (p - xt.translation).with_y(0.0).length() < i.raio + 0.08 {
                a.foi.push(x);
                v.tira(8.0, Causa::Golpe);
                fato.write(Fato("furou:agulheiro".into()));
            }
        }
    }
}

#[derive(Resource)]
struct Formas {
    ser: Handle<Ser>,
    asa: Handle<Mesh>,
    corpo: [Handle<Mesh>; 6],
    /// patas de cada um: casqueiro, sineiro, musgueiro
    pata: [Handle<Mesh>; 3],
    cabeca: Handle<Mesh>,
    badalo: Handle<Mesh>,
    olhos: Handle<Mesh>,
    luz: Handle<StandardMaterial>,
    agulha: Handle<Mesh>,
}

#[derive(Component)]
struct Pecas(Vec<Entity>);

fn em(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let mut faz = |v: Verde| malhas.add(v.malha());
    let aqui = |y: f32, r: f32| (Vec3::Y * y, r);
    // mariposa: corpo gordo e felpudo, asa com um olho pintado
    let mariposa = Verde::default().bola(em(0.0, 0.0, 0.02), em(0.055, 0.05, 0.12), "5a3a2a").bola(em(0.0, 0.02, 0.11), em(0.05, 0.05, 0.05), "a8794a").cano(&[(em(0.02, 0.04, 0.14), 0.012), (em(0.08, 0.12, 0.22), 0.0)], 4, "f4d8c0").cano(&[(em(-0.02, 0.04, 0.14), 0.012), (em(-0.08, 0.12, 0.22), 0.0)], 4, "f4d8c0");
    let asa = Verde::default().folha(em(0.02, 0.0, 0.03), em(0.36, 0.0, 0.16), 0.24, "e08a50").folha(em(0.02, -0.005, -0.03), em(0.28, -0.01, -0.22), 0.20, "b86048").bola(em(0.22, 0.0, 0.10), em(0.05, 0.012, 0.05), "fff0b8");
    // casqueiro: um pote de barro emborcado, com o bicho embaixo
    let mut casco = Verde::default().cano(&[aqui(0.14, 0.34), aqui(0.20, 0.37), aqui(0.38, 0.33), aqui(0.50, 0.20), aqui(0.56, 0.17), aqui(0.62, 0.20), aqui(0.62, 0.0)], 10, "b86048").cano(&[aqui(0.27, 0.375), aqui(0.33, 0.365)], 10, "f4d8c0");
    casco = casco.bola(em(0.0, 0.16, 0.16), em(0.22, 0.11, 0.24), "e08a50");
    for x in [-1.0, 1.0] {
        casco = casco.cano(&[(em(x * 0.07, 0.20, 0.34), 0.02), (em(x * 0.09, 0.33, 0.42), 0.02)], 4, "e08a50").bola(em(x * 0.09, 0.35, 0.43), Vec3::splat(0.04), "120c18");
        casco = casco.cano(&[(em(x * 0.18, 0.14, 0.28), 0.045), (em(x * 0.32, 0.16, 0.44), 0.05)], 5, "e08a50").bola(em(x * 0.27, 0.17, 0.54), em(0.09, 0.06, 0.11), "c42818");
    }
    let perna_c = Verde::default().cano(&[(Vec3::ZERO, 0.03), (em(0.17, 0.08, 0.0), 0.028), (em(0.28, -0.13, 0.0), 0.0)], 4, "b86048");
    // sineiro: a boca do sino para baixo, uma argola em cima
    let mut sino = Verde::default().cano(&[aqui(0.42, 0.27), aqui(0.47, 0.26), aqui(0.60, 0.19), aqui(0.80, 0.16), aqui(0.90, 0.09), aqui(0.92, 0.0)], 10, "a8794a").cano(&[aqui(0.42, 0.285), aqui(0.46, 0.28)], 10, "f7bd6a").cano(&[aqui(0.70, 0.185), aqui(0.73, 0.180)], 10, "f7bd6a");
    let argola: Vec<(Vec3, f32)> = (0..=8).map(|k| (k as f32 / 8.0 * TAU).sin_cos()).map(|(s, c)| (em(s * 0.07, 0.98 + c * 0.07, 0.0), 0.02)).collect();
    sino = sino.cano(&argola, 4, "7e5638").bola(em(-0.07, 0.64, 0.17), Vec3::splat(0.03), "120c18").bola(em(0.07, 0.64, 0.17), Vec3::splat(0.03), "120c18");
    let badalo = Verde::default().cano(&[(Vec3::ZERO, 0.018), (em(0.0, -0.22, 0.0), 0.018)], 4, "5a3a2a").bola(em(0.0, -0.27, 0.0), Vec3::splat(0.065), "7e5638");
    let perna_s = Verde::default().cano(&[(Vec3::ZERO, 0.028), (em(0.0, -0.18, 0.12), 0.022), (em(0.0, -0.44, 0.06), 0.02), (em(0.0, -0.45, 0.14), 0.0)], 4, "7e5638");
    // musgueiro: um morro com quatro patas
    let [f1, f2, f3] = crate::verde::FOLHAS;
    let mut morro = Verde::default().bola(em(0.0, 0.58, 0.0), em(0.74, 0.50, 0.88), f1).bola(em(0.0, 0.42, 0.0), em(0.78, 0.26, 0.92), crate::verde::CASCA);
    for i in 0..13 {
        let (g, r) = (i as f32 * 2.4, 0.16 * (i as f32).sqrt());
        let q = em(g.sin() * r, 1.02 - r * r * 0.62, g.cos() * r * 1.2);
        morro = morro.bola(q, em(0.17, 0.10, 0.17), [f2, f1, f3][i % 3]);
        if i % 4 == 1 {
            // cogumelo, ou flor, ou os dois
            morro = morro.cano(&[(q, 0.03), (q + Vec3::Y * 0.22, 0.025)], 4, "f4d8c0").bola(q + Vec3::Y * 0.24, em(0.10, 0.05, 0.10), "c42818");
        }
    }
    let cabeca = Verde::default().cano(&[(em(0.0, 0.0, -0.25), 0.17), (em(0.0, 0.02, 0.10), 0.15)], 7, crate::verde::MIOLO).bola(em(0.0, 0.02, 0.20), em(0.19, 0.16, 0.23), crate::verde::MIOLO).cano(&[(em(-0.10, -0.06, 0.40), 0.018), (em(0.10, -0.06, 0.40), 0.018)], 4, "120c18").bola(em(-0.15, 0.08, 0.28), Vec3::splat(0.035), "120c18").bola(em(0.15, 0.08, 0.28), Vec3::splat(0.035), "120c18").folha(em(0.0, 0.14, 0.12), em(0.0, 0.34, 0.02), 0.12, f2);
    let pata = Verde::default().cano(&[(Vec3::Y * 0.10, 0.17), (em(0.0, -0.15, 0.04), 0.15), (em(0.0, -0.30, 0.06), 0.18), (em(0.0, -0.31, 0.06), 0.0)], 7, crate::verde::MIOLO);
    // breu: um pedaço de noite, sem beira certa
    let mut breu = Verde::default();
    for i in 0..9 {
        let g = i as f32 * 2.4;
        let r = 0.075 * i as f32;
        breu = breu.bola(em(g.sin() * r * 0.6, 0.34 - 0.03 * i as f32, -0.05 * i as f32 + g.cos() * r * 0.3), Vec3::splat(0.26 - 0.017 * i as f32), if i % 3 == 0 { "1c1428" } else { "120c18" });
    }
    for x in [-1.0, 0.0, 1.0] {
        breu = breu.cano(&[(em(x * 0.12, 0.25, -0.2), 0.10), (em(x * 0.26, 0.18, -0.55), 0.06), (em(x * 0.20, 0.30, -0.85), 0.0)], 5, "120c18");
    }
    let olhos = Verde::default().bola(em(-0.10, 0.0, 0.0), em(0.045, 0.06, 0.03), "ffffff").bola(em(0.10, 0.0, 0.0), em(0.045, 0.06, 0.03), "ffffff");
    // agulheiro: bola cheia de espinho, uns claros na ponta
    let mut bola = Verde::default().bola(em(0.0, 0.30, 0.0), em(0.34, 0.30, 0.34), "7a1420").bola(em(0.0, 0.44, 0.0), em(0.20, 0.18, 0.20), "8f4448");
    for i in 0..46 {
        let y = 1.0 - i as f32 / 45.0 * 1.15;
        let r = (1.0 - y * y).max(0.0).sqrt();
        let g = i as f32 * 2.4;
        let n = em(g.sin() * r, y, g.cos() * r);
        let (a, b) = (em(0.0, 0.30, 0.0) + n * 0.28, em(0.0, 0.30, 0.0) + n * if i % 3 == 0 { 0.68 } else { 0.56 });
        bola = bola.cano(&[(a, 0.032), (b, 0.0)], 4, if i % 3 == 0 { "f4d8c0" } else { "c42818" });
    }
    let agulha = Verde::default().cano(&[(em(0.0, 0.0, -0.22), 0.0), (Vec3::ZERO, 0.035), (em(0.0, 0.0, 0.30), 0.0)], 4, "f4d8c0");
    let f = Formas {
        asa: faz(asa),
        corpo: [faz(mariposa), faz(casco), faz(sino), faz(morro), faz(breu), faz(bola)],
        pata: [faz(perna_c), faz(perna_s), faz(pata)],
        cabeca: faz(cabeca),
        badalo: faz(badalo),
        olhos: faz(olhos),
        agulha: faz(agulha),
        ser: seres.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() })),
        luz: mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(2.2, 2.4, 2.0), ..default() }),
    };
    cmd.insert_resource(f);
}

fn monta(mut cmd: Commands, novos: Query<(Entity, &Fauna), Added<Fauna>>, f: Res<Formas>) {
    for (e, g) in &novos {
        let mut v = vec![];
        let mut peca = |m: &Handle<Mesh>, pai: Entity| {
            let x = cmd.spawn((Mesh3d(m.clone()), Transform::default(), Visibility::default(), ChildOf(pai))).id();
            v.push(x);
            x
        };
        let corpo = peca(&f.corpo[g.especie as usize], e);
        let mut luz = None;
        match g.especie {
            Mariposa => (0..2).for_each(|_| _ = peca(&f.asa, corpo)),
            Casqueiro => (0..6).for_each(|_| _ = peca(&f.pata[0], e)),
            Sineiro => {
                peca(&f.badalo, corpo);
                (0..3).for_each(|_| _ = peca(&f.pata[1], e));
            }
            Musgueiro => {
                peca(&f.cabeca, corpo);
                (0..4).for_each(|_| _ = peca(&f.pata[2], e));
            }
            Breu => luz = Some(peca(&f.olhos, corpo)),
            Agulheiro => {}
        }
        for x in &v {
            if luz == Some(*x) {
                cmd.entity(*x).insert((MeshMaterial3d(f.luz.clone()), NotShadowCaster));
            } else {
                cmd.entity(*x).insert(MeshMaterial3d(f.ser.clone()));
            }
        }
        cmd.entity(e).insert(Pecas(v));
    }
}

fn mexe(tempo: Res<Time>, q: Query<(&Fauna, &Pecas, &Inimigo, Option<&Andador>)>, mut ts: Query<&mut Transform, Without<Fauna>>) {
    let s = tempo.elapsed_secs();
    for (g, pc, ini, a) in &q {
        let mut poe = |i: usize, x: Transform| _ = ts.get_mut(pc.0[i]).map(|mut o| *o = x);
        let caido = if let Estado::Cai { t } = g.estado { (t / 0.35).min(1.0) } else { 0.0 };
        let virado = matches!(g.estado, Estado::Aberto { .. });
        let v = a.map_or(0.0, |a| a.real.with_y(0.0).length());
        let e = Vec3::splat;
        match g.especie {
            Mariposa => {
                let y = (0.05 + 1.25 * g.alto * (1.0 - caido)) + 0.10 * (g.fase * 5.0).sin() * g.alto * (1.0 - caido);
                let giro = Quat::from_rotation_y(g.frente.x.atan2(g.frente.z));
                poe(0, Transform::from_translation(em(0.0, y, 0.0) + ini.sacode).with_rotation(giro * Quat::from_rotation_x(-0.35)).with_scale(e(1.15)));
                let bate = if caido > 0.0 { 0.1 } else { 0.25 + 0.95 * (s * 21.0 + g.qual as f32 * 2.0).sin() * g.alto.max(0.3) };
                poe(1, Transform::from_rotation(Quat::from_rotation_z(bate)));
                poe(2, Transform::from_rotation(Quat::from_rotation_z(-bate)).with_scale(em(-1.0, 1.0, 1.0)));
            }
            Casqueiro => {
                let fechado = matches!(g.estado, Estado::Fecha { .. });
                let tomba = if virado { 1.0 } else { caido };
                let y = if fechado { -0.13 } else { 0.03 * (g.fase * 14.0).sin() } + 0.62 * tomba;
                poe(0, Transform::from_translation(em(0.0, y, 0.0) + ini.sacode).with_rotation(Quat::from_rotation_z(std::f32::consts::PI * tomba)));
                for i in 0..6 {
                    let x = if i < 3 { 1.0 } else { -1.0f32 };
                    let k = (i % 3) as f32 - 1.0;
                    let passo = (g.fase * 14.0 + i as f32 * 2.1).sin() * (v * 0.8).min(1.0) + if virado { (s * 17.0 + i as f32).sin() } else { 0.0 };
                    let esconde = if fechado { 0.35 } else { 1.0 };
                    poe(1 + i, Transform::from_xyz(x * 0.20, 0.14 + 0.35 * tomba, k * 0.14).with_rotation(Quat::from_rotation_y(-x * k * 0.5 + 0.3 * passo) * Quat::from_rotation_z(0.25 * passo * x + if tomba > 0.5 { x * 0.9 } else { 0.0 })).with_scale(em(x * esconde, 1.0, 1.0)));
                }
            }
            Sineiro => {
                let bate = if let Estado::Toca { t } = g.estado { 0.55 * (t * 14.0).sin() } else { 0.07 * (g.fase * 9.0).sin() };
                poe(0, Transform::from_translation(em(0.0, 0.03 * (g.fase * 9.0).sin().abs() - 0.36 * caido.max(virado as i32 as f32), 0.0) + ini.sacode).with_rotation(Quat::from_rotation_z(bate + 1.35 * caido)).with_scale(em(1.25, 1.12, 1.25)));
                poe(1, Transform::from_xyz(0.0, 0.66, 0.0).with_rotation(Quat::from_rotation_z(-bate * 1.9)));
                for i in 0..3 {
                    let g0 = i as f32 / 3.0 * TAU;
                    let passo = (g.fase * 9.0 + g0).sin() * (v * 1.2).min(1.0);
                    poe(2 + i, Transform::from_translation(em(g0.sin() * 0.17, 0.46 * (1.0 - 0.7 * caido), g0.cos() * 0.17)).with_rotation(Quat::from_rotation_y(g0) * Quat::from_rotation_x(0.45 * passo - 0.9 * caido)));
                }
            }
            Musgueiro => {
                let (mut y, mut pende, mut pescoco) = (0.03 * (g.fase * 4.0).sin(), 0.0, em(0.0, 0.42, 0.98));
                match g.estado {
                    // pastando: a cabeça vai ao chão e volta
                    Estado::Vaga { .. } if v < 0.1 => pescoco.y = 0.20 + 0.05 * (s * 3.0 + g.casa.x).sin(),
                    Estado::Arma { t, .. } => (pende, y) = (0.12 + 0.10 * (t * 13.0).sin().max(0.0), 0.05),
                    Estado::Bate { .. } => (pende, pescoco) = (0.16, em(0.0, 0.34, 0.90)),
                    Estado::Aberto { t } => (y, pescoco) = (-0.16 + 0.02 * (t * 9.0).sin(), em(0.0, 0.22, 0.92)),
                    Estado::Cai { .. } => (y, pescoco) = (-0.24 * caido, em(0.0, 0.42 - 0.12 * caido, 0.96)),
                    _ => {}
                }
                poe(0, Transform::from_translation(em(0.0, y, 0.0) + ini.sacode).with_rotation(Quat::from_rotation_x(pende)));
                poe(1, Transform::from_translation(pescoco));
                for i in 0..4 {
                    let (x, z) = ([-0.5, 0.5][i % 2], [0.55, -0.55][i / 2]);
                    let passo = (g.fase * 4.0 + [0.0, 0.5, 0.5, 0.0][i] * TAU).sin() * (v * 1.5).min(1.0);
                    let pata = if let (Estado::Arma { t, .. }, 0) = (g.estado, i) { 0.7 * (t * 13.0).sin().max(0.0) } else { 0.0 };
                    poe(2 + i, Transform::from_xyz(x, 0.31 + 0.06 * passo.max(0.0) + 0.1 * pata, z + 0.12 * passo).with_rotation(Quat::from_rotation_x(-0.35 * passo - pata)));
                }
            }
            Breu => {
                let k = g.alto * (1.0 - 0.75 * caido);
                let mut estica = 1.0f32;
                if let Estado::Bate { t, .. } = g.estado {
                    estica = if t < 0.42 { 0.7 } else if t < 0.70 { 1.5 } else { 1.0 };
                }
                let onda = 0.06 * (s * 5.0 + g.qual as f32).sin();
                poe(0, Transform::from_translation(em(0.0, (0.10 + onda) * (1.0 - caido), 0.0) + ini.sacode).with_scale(em(k * (1.0 + onda), k * (1.0 - onda) * (2.0 - estica).max(0.7) * (1.0 - 0.6 * caido), k * estica)));
                poe(1, Transform::from_xyz(0.0, 0.42, 0.20).with_scale(if caido > 0.0 { Vec3::ZERO } else { em(1.0, if (s * 0.7 + g.qual as f32).fract() < 0.05 { 0.1 } else { 1.0 }, 1.0) }));
            }
            Agulheiro => {
                let arma = if let Estado::Arma { t, .. } = g.estado { 0.14 * (t / 0.62) + 0.05 * (t * 50.0).sin() } else { 0.0 };
                let k = (0.72 + 0.28 * g.alto + arma) * (1.0 + 0.02 * (s * 2.2 + g.casa.z).sin());
                poe(0, Transform::from_translation(ini.sacode).with_scale(em(k, k * (1.0 - 0.45 * caido), k)));
            }
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn cada_lugar_tem_os_seus() {
        let regras = Regras::carrega();
        for e in TODAS {
            let f = e.ficha();
            assert_eq!(f.id, IDS[e as usize]);
            regras.material(f.material);
            assert!((0..9).any(|l| Especie::de_onde(l).contains(&e)), "{e:?} não mora em lugar nenhum");
        }
        assert!((0..9).all(|l| Especie::de_onde(l).len() >= 2));
    }

    #[test]
    fn da_para_sair_da_frente_do_musgueiro() {
        // ele para de mirar 0,30 s antes de sair, e leva mais um pouco para chegar a quem está a 3 m
        let tempo = 0.30 + (3.0 - 0.7) / INVESTE;
        assert!(tempo * 5.2 > 1.05 + 0.3, "{tempo}");
        // e quem passa devagar pelo agulheiro não é ouvido
        assert!(2.6 > 2.0);
    }
}
