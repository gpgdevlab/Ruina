//! A descida: de andar em andar até a nave, onde se acende a vela. Quem cai fica onde caiu, e quem vem depois é outra pessoa.
//!
//! Três coisas passam de uma pessoa para a outra, e nenhuma delas é número de força:
//!  - o corpo, no andar em que caiu, com a arma que usava e a vela que ninguém acendeu;
//!  - o felugem que andava com ela: ficou por perto, e ainda sabe o que aprendeu;
//!  - as velas já acesas na nave, que continuam acesas.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;
use serde::{Deserialize, Serialize};

use crate::andar::{Andar, Dado, Povo, Rota, LUGARES, POVOS, SORTEADOS};
use crate::boneco::{Animador, Corpo};
use crate::cena::{Casca, DoAndar, FOGO};
use crate::coisa::{cria, Catalogo, Coisa, Oferenda, Poe, PEDESTAL};
use crate::comando::{Comando, Fase};
use crate::fatos::Fato;
use crate::heroi::{Estado, Heroi};
use crate::idolo::Idolo;
use crate::lume::{Lamparina, Mexe};
use crate::elfo::{Conversa, Elfo};
use crate::inimigo::Inimigo;
use crate::mapa::Mapa;
use crate::materia::Regras;
use crate::memoria::{Fala, Memoria};
use crate::partida::{self, Partida};
use crate::pessoa::{diante_de, Pessoa, VELAS};
use crate::rastro::Faiscas;
use crate::salva::Pedido;
use crate::som::Voz;

/// Onde a partida está, e quem passou por aqui antes.
#[derive(Resource, Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Jornada {
    /// de onde saem os andares desta descida
    pub semente: f32,
    /// por que lugares ela passa
    pub rota: Rota,
    pub andar: usize,
    /// o número de quem está jogando (`pessoa.rs`)
    pub pessoa: u32,
    /// velas de quem ficou pelo caminho, que esta pessoa leva junto
    pub velas: u32,
    /// salas em que já se pisou neste andar
    pub vistas: Vec<usize>,
    /// quem ficou pelo caminho, do mais antigo ao mais novo
    pub antes: Vec<Rastro>,
    /// velas acesas na nave por todo mundo que chegou
    pub acesas: u32,
    /// o que esta gente deixou num pedestal vazio, e o que alguém tinha deixado antes de esta pessoa chegar
    pub deixou: Vec<String>,
    pub achou: Vec<String>,
}

/// O que sobrou de quem caiu.
#[derive(Serialize, Deserialize, Clone, Debug, Default, PartialEq)]
#[serde(default)]
pub struct Rastro {
    pub pessoa: u32,
    pub andar: usize,
    pub arma: String,
    /// o felugem que andava com ela
    pub bicho: Option<partida::Bicho>,
    /// já foi achado: a vela e a arma foram embora com alguém
    pub achado: bool,
}

/// quantos corpos o templo guarda: os mais antigos viram pó
const GUARDA: usize = 12;

impl Jornada {
    /// A primeira pessoa de uma partida nova.
    pub fn nova(semente: f32) -> Self {
        let mut j = Self { semente, pessoa: Pessoa::nova(|_| false), ..default() };
        // `--velas N`: como se N pessoas já tivessem chegado. `--direto`: começa no primeiro andar que elas abriram. `--povo K`: começa na casa do povo K
        if let Some(n) = crate::foto::Teste::numero("--velas") {
            j.acesas = n as u32;
            j.rota = Rota::nova(semente, j.acesas);
            if std::env::args().any(|a| a == "--direto") {
                j.andar = (0..SORTEADOS).find(|n| POVOS.iter().any(|p| p.1 == j.rota.lugar(*n))).unwrap_or(0);
            }
            if let Some(k) = crate::foto::Teste::numero("--povo") {
                (j.rota, j.andar) = (j.rota.com(k as usize), 2);
            }
        }
        j
    }
    pub fn quem(&self) -> Pessoa {
        Pessoa::de(self.pessoa)
    }
    pub fn lugar(&self) -> &'static str {
        LUGARES[self.rota.lugar(self.andar)]
    }
    /// De onde são os que moram aqui, quando não são de Karvan.
    fn gente(&self) -> &'static str {
        POVOS.iter().find(|p| p.1 == self.rota.lugar(self.andar)).map_or("", |p| p.2)
    }
    pub fn na_nave(&self) -> bool {
        self.andar >= SORTEADOS
    }
    /// Quanto mais fundo, mais dói. Só o golpe muda: inimigo com mais vida é a mesma briga, só que mais comprida.
    pub fn fundo(&self) -> f32 {
        1.0 + 0.15 * self.andar as f32
    }
    /// Cada andar tem o bando dele, mas sempre o mesmo para a mesma semente.
    pub fn semente_do_andar(&self) -> f32 {
        self.semente + self.andar as f32 * 13.7
    }
    /// O que deixaram antes está na entrada, à espera. Ninguém diz de quem é.
    pub fn recebe(&self, a: &mut Andar) {
        if self.andar == 0 {
            for (k, id) in self.achou.iter().enumerate() {
                let onde = a.mapa.resolve(a.mapa.entrada + Vec3::new(k as f32 * 0.5 - 0.25 * (self.achou.len() as f32 - 1.0), 0.0, -1.3), 0.3);
                a.povo.coisas.push((id.clone(), onde.xz()));
            }
        }
    }
    /// Quem está caído neste andar: (posição em `antes`, lugar). O andar é outro a cada descida, e o corpo fica onde couber.
    pub fn caidos(&self, povo: &Povo) -> Vec<(usize, Vec3)> {
        let aqui = self.antes.iter().enumerate().rev().filter(|(_, r)| r.andar == self.andar);
        aqui.zip(&povo.rastros).map(|((i, _), p)| (i, *p)).collect()
    }
    /// Este bicho agora anda com outra pessoa: não espera mais ao lado de ninguém.
    fn leva(&mut self, b: &partida::Bicho) {
        self.antes.iter_mut().filter(|r| r.bicho.as_ref().is_some_and(|x| x.nasceu == b.nasceu)).for_each(|r| r.bicho = None);
    }
}

/// Tira da partida tudo que é do andar em que ela estava: o próximo começa com o que tem.
pub fn esvazia(p: &mut Partida) {
    p.moradores.clear();
    p.raizes.clear();
    p.guardioes.clear();
    p.repetidos.clear();
    p.deslembrados.clear();
    p.forjados.clear();
    p.desviantes.clear();
    p.mudados.clear();
    p.fauna.clear();
    p.apagadas.clear();
    (p.bichos, p.matilhas, p.coisas, p.chao) = (None, None, None, None);
    p.idolos.clear();
    p.bandeiras.clear();
    if let Some(j) = &mut p.jornada {
        j.vistas.clear();
    }
}

/// Um andar para baixo. O felugem que segue a pessoa vai junto, e o fôlego volta um pouco.
pub fn desce(p: &mut Partida) {
    p.companheiro = p.bichos.as_ref().and_then(|v| v.iter().find(|b| b.apegado).cloned());
    esvazia(p);
    if let Some(j) = &mut p.jornada {
        p.companheiro.iter().for_each(|b| j.leva(b));
        j.andar += 1;
        p.semente = j.semente_do_andar();
    }
    if let Some(h) = &mut p.heroi {
        h.onde = None;
        h.vida = (h.vida + 0.25).min(1.0);
    }
}

/// Começa outra pessoa. `caiu`: a de antes ficou pelo caminho; senão, ela chegou e foi embora.
pub fn passa(p: &mut Partida, caiu: bool, semente: f32) {
    let mut j = p.jornada.take().unwrap_or_default();
    if caiu {
        let bicho = p.bichos.as_ref().and_then(|v| v.iter().find(|b| b.apegado).cloned());
        bicho.iter().for_each(|b| j.leva(b));
        let arma = p.heroi.as_ref().map_or(String::new(), |h| h.arma.clone());
        j.antes.push(Rastro { pessoa: j.pessoa, andar: j.andar, arma, bicho, achado: false });
        let sobra = j.antes.len().saturating_sub(GUARDA);
        j.antes.drain(..sobra);
    }
    let pessoa = Pessoa::nova(|n| n == j.pessoa || j.antes.iter().any(|r| r.pessoa == n));
    let nova = Jornada { semente, rota: Rota::nova(semente, j.acesas), pessoa, antes: j.antes, acesas: j.acesas, achou: j.deixou, ..default() };
    // da vida de antes só ficam os ajustes de quem joga, o tempo e o que está no templo
    *p = Partida { versao: p.versao, tempo: p.tempo, quando: p.quando, ajustes: p.ajustes.take(), semente: nova.semente_do_andar(), jornada: Some(nova), ..default() };
}

/// O que está ao alcance da mão e não é coisa nem bicho.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Perto {
    Boca,
    /// alguém que ficou, pela posição em `Jornada::antes`
    Corpo(usize),
    Altar,
    /// alguém que mora aqui, disposto a conversar
    Gente(Entity),
    /// uma lamparina, e se ela está acesa
    Luz(Entity, bool),
}

#[derive(Resource, Default)]
pub struct Lugar {
    pub perto: Option<Perto>,
    /// a descida deste andar está livre?
    pub aberta: bool,
    /// a cena do fim: segundos desde que a primeira vela acendeu
    fim: Option<f32>,
    /// o nome do lugar e de quem chega, na tela por uns segundos
    pub titulo: (String, String, f32),
}

/// A tampa da descida: some quando quem a guarda cai.
#[derive(Component)]
struct Tampa;
#[derive(Component)]
struct LuzDaBoca;
/// Quem ficou pelo caminho.
#[derive(Component)]
pub struct Caido;

pub fn plugin(app: &mut App) {
    // o andar tem que existir antes de todo o resto: chão, parede, bicho e coisa saem dele
    let teste = app.world().get_resource::<crate::foto::Teste>().map(|t| (t.andar(), t.semente));
    let mut j = Jornada::nova(teste.map_or_else(|| crate::bicho::Semente::nova().0, |t| t.1));
    if let Some((andar, _)) = teste {
        (j.andar, j.pessoa) = (andar, crate::foto::Teste::numero("--pessoa").map_or(7, |n| n as u32));
        // `--pessoa N` escolhe quem joga. E, para fotografar quem ficou sem ter que morrer antes
        if j.andar > 0 {
            j.antes.push(Rastro { pessoa: 3, andar, arma: "martelo".into(), ..default() });
        }
    }
    // no teste, o bando sai da semente pura: os roteiros antigos contam com isso
    let bando = if teste.is_some() { j.semente } else { j.semente_do_andar() };
    let mut a = Andar::de(j.semente, j.andar, j.rota, &Catalogo::carrega());
    j.recebe(&mut a);
    app.insert_resource(crate::bicho::Semente(bando))
        .insert_resource(Memoria::de(&j.quem(), &a.povo))
        .insert_resource(j)
        .insert_resource(a.mapa)
        .insert_resource(a.povo)
        .init_resource::<Lugar>()
        .add_systems(Startup, monta)
        .add_systems(Update, (alcanca, usa, termina).chain().in_set(Fase::Agir).after(crate::bolsa::VePerto))
        .add_systems(Update, (tampa, uma_so, deita, vistas, titulo, tomba).in_set(Fase::Mostrar));
}

/// O que só existe por causa da descida: boca, pedestais, corpos e o altar.
#[allow(clippy::too_many_arguments)]
pub fn monta(mut cmd: Commands, j: Res<Jornada>, mapa: Res<Mapa>, povo: Res<Povo>, mut lugar: ResMut<Lugar>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut cascas: ResMut<Assets<Casca>>) {
    *lugar = Lugar { titulo: (j.lugar().into(), if j.andar == 0 { j.quem().apresenta() } else { j.gente().into() }, 4.0), ..default() };
    let caixa = malhas.add(Cuboid::from_length(1.0));
    let mut tinta = |c: [f32; 3], brilha: f32| mats.add(StandardMaterial { base_color: Color::srgb(c[0], c[1], c[2]), emissive: LinearRgba::rgb(c[0], c[1] * 0.5, c[2] * 0.2) * brilha, perceptual_roughness: 0.9, ..default() });
    let (tranca, ferro, breu, brasa, cera, chama) = (tinta([0.44, 0.38, 0.46], 0.0), tinta([0.26, 0.22, 0.28], 0.0), tinta([0.0, 0.0, 0.0], 0.0), tinta([1.0, 0.5, 0.2], 3.0), tinta([0.86, 0.76, 0.58], 0.0), tinta([1.0, 0.85, 0.5], 14.0));
    let bloco = |cmd: &mut Commands, p: Vec3, t: Vec3, m: &Handle<StandardMaterial>| cmd.spawn((Mesh3d(caixa.clone()), MeshMaterial3d(m.clone()), Transform::from_translation(p).with_scale(t), DoAndar)).id();
    let pedra = cascas.add(crate::cena::pedra(mapa.lugar));
    let talha = |cmd: &mut Commands, p: Vec3, t: Vec3| cmd.spawn((Mesh3d(caixa.clone()), MeshMaterial3d(pedra.clone()), Transform::from_translation(p).with_scale(t), DoAndar)).id();
    if let Some(b) = mapa.boca {
        // um buraco com degraus descendo para o escuro
        bloco(&mut cmd, b + Vec3::Y * 0.012, Vec3::new(1.7, 0.01, 1.7), &breu);
        for k in 0..4 {
            let f = k as f32;
            let e = talha(&mut cmd, b + Vec3::new(0.0, 0.02 + 0.002 * f, 0.62 - 0.32 * f), Vec3::new(1.5 - 0.1 * f, 0.01, 0.14));
            cmd.entity(e).insert(NotShadowCaster);
        }
        for (d, t) in [(Vec3::X, Vec3::new(0.26, 0.22, 2.2)), (Vec3::NEG_X, Vec3::new(0.26, 0.22, 2.2)), (Vec3::Z, Vec3::new(2.2, 0.22, 0.26)), (Vec3::NEG_Z, Vec3::new(2.2, 0.22, 0.26))] {
            talha(&mut cmd, b + d * 0.98 + Vec3::Y * 0.11, t);
        }
        cmd.spawn((PointLight { color: FOGO, intensity: 0.0, range: 5.0, ..default() }, Transform::from_translation(b + Vec3::Y * 1.0), LuzDaBoca, DoAndar));
        // duas folhas de ferro com brasa na fresta, e duas trancas por cima
        for (p, t, m) in [
            (Vec3::new(-0.45, 0.10, 0.0), Vec3::new(0.82, 0.10, 1.75), &ferro),
            (Vec3::new(0.45, 0.10, 0.0), Vec3::new(0.82, 0.10, 1.75), &ferro),
            (Vec3::new(0.0, 0.06, 0.0), Vec3::new(0.10, 0.06, 1.75), &brasa),
            (Vec3::new(0.0, 0.20, -0.45), Vec3::new(1.80, 0.12, 0.17), &tranca),
            (Vec3::new(0.0, 0.20, 0.45), Vec3::new(1.80, 0.12, 0.17), &tranca),
        ] {
            let e = bloco(&mut cmd, b + p, t, m);
            cmd.entity(e).insert(Tampa);
        }
    }
    for (_, p) in &povo.oferendas {
        let e = talha(&mut cmd, *p + Vec3::Y * PEDESTAL * 0.5, Vec3::new(0.62, PEDESTAL, 0.62));
        cmd.entity(e).insert((avian3d::prelude::RigidBody::Static, avian3d::prelude::Collider::cuboid(1.0, 1.0, 1.0)));
        bloco(&mut cmd, *p + Vec3::Y * (PEDESTAL + 0.02), Vec3::new(0.74, 0.06, 0.74), &ferro);
    }
    for (i, p) in j.caidos(&povo) {
        // atravessado na tela, como caiu
        let g = if i % 2 == 0 { 1.0 } else { -1.0 } * (std::f32::consts::FRAC_PI_2 + (i as f32 * 2.3).sin() * 0.35);
        cmd.spawn((Caido, crate::ser::Veste(j.antes[i].pessoa), Corpo { arquivo: "heroi.glb", escala: crate::heroi::ESCALA }, Transform::from_translation(p).with_rotation(Quat::from_rotation_y(g)), Visibility::default(), DoAndar));
    }
    if j.na_nave() {
        // o altar: três degraus, a imagem grande no fundo e uma vela para cada um que chegou
        let fundo = Vec3::new(0.0, 0.0, mapa.centro(IVec2::new(0, 4)).z - 0.5);
        for k in 0..3 {
            let f = k as f32;
            talha(&mut cmd, fundo + Vec3::new(0.0, 0.12 + 0.22 * f, 0.75 - 0.25 * f), Vec3::new(7.0 - 1.2 * f, 0.24 + 0.02 * f, 1.5 - 0.5 * f));
        }
        cmd.spawn((Corpo { arquivo: "idolo.glb", escala: 1.35 }, Transform::from_translation(fundo + Vec3::new(0.0, 0.62, 0.25)), Visibility::default(), DoAndar));
        let mut d = Dado::novo(3.0, 5);
        // as que já ardiam antes de qualquer um destes chegar
        for _ in 0..(9 + j.acesas).min(60) {
            let k = d.entre(0, 2) as f32;
            let p = fundo + Vec3::new((d.f() - 0.5) * (6.4 - 1.2 * k), 0.25 + 0.23 * k, 1.38 - 0.50 * k - 0.12 * d.f());
            let h = 0.12 + 0.16 * d.f();
            bloco(&mut cmd, p + Vec3::Y * h * 0.5, Vec3::new(0.07, h, 0.07), &cera);
            let e = bloco(&mut cmd, p + Vec3::Y * (h + 0.05), Vec3::new(0.05, 0.09, 0.05), &chama);
            cmd.entity(e).insert(NotShadowCaster);
        }
        cmd.spawn((PointLight { color: FOGO, intensity: 120_000.0 + 6_000.0 * j.acesas.min(20) as f32, range: 8.0, ..default() }, Transform::from_translation(fundo + Vec3::new(0.0, 1.8, 2.0)), DoAndar));
    }
}

#[allow(clippy::too_many_arguments)]
fn alcanca(gente: Query<(Entity, &Elfo, &Transform)>, luzes: Query<(Entity, &Lamparina, &Transform)>, mut l: ResMut<Lugar>, j: Res<Jornada>, mapa: Res<Mapa>, povo: Res<Povo>, heroi: Single<(&Heroi, &Transform)>, inimigos: Query<&Inimigo>, bolsa: Res<crate::bolsa::Bolsa>, memoria: Res<Memoria>) {
    let (h, t) = *heroi;
    let p = t.translation;
    l.perto = None;
    if h.estado != Estado::Livre || inimigos.iter().any(|i| i.cacando()) || bolsa.perto.is_some() || l.fim.is_some() {
        return;
    }
    if l.aberta && mapa.boca.is_some_and(|b| b.distance(p) < 1.7) {
        l.perto = Some(Perto::Boca);
    } else if let Some((i, _)) = j.caidos(&povo).into_iter().find(|(i, c)| !j.antes[*i].achado && c.distance(p) < 1.5) {
        l.perto = Some(Perto::Corpo(i));
    } else if j.na_nave() && memoria.0[VELAS].pontos.iter().any(|(q, r)| q.distance(p.xz()) < *r) {
        l.perto = Some(Perto::Altar);
    } else if let Some(x) = gente.iter().filter(|x| x.1.ouve() && x.2.translation.distance(p) < 1.7).min_by(|a, b| a.2.translation.distance(p).total_cmp(&b.2.translation.distance(p))) {
        l.perto = Some(Perto::Gente(x.0));
    } else if let Some(x) = luzes.iter().filter(|x| x.2.translation.distance(p) < 1.2).min_by(|a, b| a.2.translation.distance(p).total_cmp(&b.2.translation.distance(p))) {
        l.perto = Some(Perto::Luz(x.0, x.1.acesa()));
    }
}

#[allow(clippy::too_many_arguments)]
fn usa(
    mut cmd: Commands,
    c: Res<Comando>,
    mut l: ResMut<Lugar>,
    mut j: ResMut<Jornada>,
    mut pedido: ResMut<Pedido>,
    mut fala: ResMut<Fala>,
    memoria: Res<Memoria>,
    (cat, regras, povo): (Res<Catalogo>, Res<Regras>, Res<Povo>),
    heroi: Single<&Transform, With<Heroi>>,
    mut fato: MessageWriter<Fato>,
    mut voz: MessageWriter<Voz>,
    mut faiscas: MessageWriter<Faiscas>,
    (mut conversa, mut mexe): (MessageWriter<Conversa>, MessageWriter<Mexe>),
) {
    let Some(perto) = l.perto.filter(|_| c.olha && *pedido == Pedido::Nada) else { return };
    match perto {
        Perto::Boca => {
            fato.write(Fato("desceu".into()));
            voz.write(Voz { qual: "promessa", onde: heroi.translation, volume: 0.7 });
            *pedido = Pedido::Desce;
        }
        Perto::Corpo(i) => {
            let Some((_, onde)) = j.caidos(&povo).into_iter().find(|x| x.0 == i) else { return };
            let quem = Pessoa::de(j.antes[i].pessoa);
            fala.diz(diante_de(&quem, i));
            j.antes[i].achado = true;
            j.velas += 1;
            fato.write(Fato("achou:alguem".into()));
            voz.write(Voz { qual: "ponto", onde, volume: 0.5 });
            // a arma e o que havia no bolso ficam no chão, ao lado
            let traz = [j.antes[i].arma.as_str()].into_iter().chain(quem.oficio.traz.iter().copied()).filter_map(|id| cat.tipos.iter().position(|t| t.id == id)).take(2).collect::<Vec<_>>();
            for (k, tipo) in traz.into_iter().enumerate() {
                let lado = Vec3::new(0.7 - 1.4 * k as f32, 0.4, 0.35);
                cria(&mut cmd, &cat, &regras, &Poe { tipo, conteudo: cat.cheio(&regras, tipo), onde: onde + lado, vel: Vec3::ZERO });
            }
        }
        Perto::Gente(e) => drop(conversa.write(Conversa(e))),
        Perto::Luz(qual, acesa) => drop(mexe.write(Mexe { qual, acende: !acesa, seu: true })),
        Perto::Altar => {
            let gasto = memoria.0[VELAS].gasto;
            fala.diz(j.quem().acende(gasto));
            fala.resta += 3.0;
            l.fim = Some(0.0);
            fato.write(Fato("acendeu:vela".into()));
            voz.write(Voz { qual: "acende", onde: heroi.translation, volume: 0.9 });
            faiscas.write(Faiscas { onde: heroi.translation + Vec3::new(0.0, 1.0, -0.8), dir: Vec3::Y, quantas: 16, forca: 2.0, brasa: 0.0 });
        }
    }
}

/// Depois da vela dela, as de quem não chegou, uma por uma. Então a tela escurece, e quem vem é outra pessoa.
fn termina(tempo: Res<Time>, mut l: ResMut<Lugar>, j: Res<Jornada>, mut pedido: ResMut<Pedido>, heroi: Single<&Transform, With<Heroi>>, mut voz: MessageWriter<Voz>, mut faiscas: MessageWriter<Faiscas>) {
    let Some(t) = l.fim else { return };
    let agora = t + tempo.delta_secs();
    l.fim = Some(agora);
    const ENTRE: f32 = 0.9;
    let quantas = |t: f32| (((t - 2.0) / ENTRE).floor().max(-1.0) + 1.0) as u32;
    if quantas(agora) > quantas(t) && quantas(agora) <= j.velas {
        let k = quantas(agora) as f32;
        voz.write(Voz { qual: "acende", onde: heroi.translation, volume: 0.6 });
        faiscas.write(Faiscas { onde: heroi.translation + Vec3::new((k * 1.7).sin() * 1.6, 0.9, -0.9), dir: Vec3::Y, quantas: 12, forca: 1.8, brasa: 0.0 });
    }
    if agora > 6.0 + j.velas as f32 * ENTRE && *pedido == Pedido::Nada {
        *pedido = Pedido::Chega;
    }
}

/// Quem caiu dá lugar a outra pessoa. O tempo de queda fica para se ver o que aconteceu.
/// Quem cai ainda fica um tempo na tela, com o nome. Depois começa outra pessoa.
fn tomba(heroi: Single<&Heroi>, j: Res<Jornada>, mut l: ResMut<Lugar>, mut pedido: ResMut<Pedido>, teste: Option<Res<crate::foto::Teste>>) {
    if let Estado::Caido { t } = heroi.estado {
        let ficou = format!("{} ficou aqui", j.quem().nome);
        if t > 0.9 && l.titulo.0 != ficou {
            l.titulo = (ficou, j.lugar().into(), 4.0);
        }
        if t > 5.0 && *pedido == Pedido::Nada && teste.is_none_or(|t| t.jornada()) {
            *pedido = Pedido::Morre;
        }
    }
}

/// A descida abre quando a imagem que a guarda cai.
fn tampa(mut cmd: Commands, mut l: ResMut<Lugar>, mapa: Res<Mapa>, guardas: Query<(&Idolo, &Inimigo)>, estatuas: Query<(&crate::desviante::Desviante, &Inimigo)>, mut tampas: Query<(Entity, &mut Transform), With<Tampa>>, mut luz: Query<&mut PointLight, With<LuzDaBoca>>, tempo: Res<Time>, mut voz: MessageWriter<Voz>) {
    let Some(b) = mapa.boca else { return };
    let mut quem = guardas.iter().filter(|x| x.0.guarda).map(|x| x.1.vivo()).chain(estatuas.iter().filter(|x| x.0.guarda).map(|x| x.1.vivo())).peekable();
    let livre = quem.peek().is_some() && quem.all(|vivo| !vivo);
    if livre && !l.aberta {
        l.aberta = true;
        voz.write(Voz { qual: "quebra", onde: b, volume: 0.9 });
    }
    if l.aberta {
        // escorrega para o lado, pesada
        for (e, mut t) in &mut tampas {
            t.translation.x += tempo.delta_secs() * 1.1;
            if t.translation.x > b.x + 2.0 {
                cmd.entity(e).despawn();
            }
        }
        luz.iter_mut().for_each(|mut l| l.intensity = (l.intensity + tempo.delta_secs() * 60_000.0).min(110_000.0));
    }
}

/// Levou uma oferenda? As outras duas se desfazem.
fn uma_so(mut cmd: Commands, povo: Res<Povo>, q: Query<(Entity, &Transform), (With<Oferenda>, With<Coisa>)>, mut faiscas: MessageWriter<Faiscas>, mut antes: Local<usize>) {
    let n = q.iter().count();
    if n < *antes && n > 0 && *antes <= povo.oferendas.len() {
        for (e, t) in &q {
            faiscas.write(Faiscas { onde: t.translation, dir: Vec3::Y, quantas: 14, forca: 2.4, brasa: 0.0 });
            cmd.entity(e).despawn();
        }
    }
    *antes = n;
}

/// Quem ficou está deitado desde antes de alguém chegar.
fn deita(mut q: Query<&mut Animador, (With<Caido>, Added<Animador>)>) {
    for mut a in &mut q {
        a.toca("morre", 0.0, 1.0, false);
        a.ponto(f32::MAX);
    }
}

fn vistas(mapa: Res<Mapa>, mut j: ResMut<Jornada>, heroi: Single<&Transform, With<Heroi>>) {
    if let Some(s) = mapa.sala_de(heroi.translation).filter(|s| !j.vistas.contains(s)) {
        j.vistas.push(s);
    }
}

fn titulo(tempo: Res<Time>, mut l: ResMut<Lugar>) {
    if l.titulo.2 > 0.0 {
        l.titulo.2 -= tempo.delta_secs();
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    fn no_meio() -> Partida {
        let bicho = |apegado, nasceu| partida::Bicho { apegado, nasceu, ..default() };
        Partida {
            tempo: 90.0,
            jornada: Some(Jornada { semente: 4.0, andar: 2, pessoa: 11, velas: 2, vistas: vec![0, 1], acesas: 3, ..default() }),
            heroi: Some(partida::Heroi { onde: Some([1.0, 0.0, 2.0]), vida: 0.3, arma: "martelo".into(), ..default() }),
            bichos: Some(vec![bicho(false, 1.0), bicho(true, 2.0)]),
            coisas: Some(vec![]),
            fatos: [("caiu:brasenho".to_string(), 3)].into(),
            ajustes: Some(partida::Ajustes { luta: "Facil".into(), numeros: true }),
            ..default()
        }
    }

    #[test]
    fn o_que_se_deixa_no_pedestal_espera_a_proxima_pessoa_na_entrada() {
        let mut p = no_meio();
        p.jornada.as_mut().unwrap().deixou = vec!["garrafa".into(), "moringa".into()];
        passa(&mut p, true, 5.0);
        let j = p.jornada.unwrap();
        assert!(j.deixou.is_empty() && j.achou.len() == 2);
        let cat = Catalogo::carrega();
        let andar = |n| Andar::de(j.semente, n, j.rota, &cat);
        let (mut a, antes) = (andar(0), andar(0).povo.coisas.len());
        j.recebe(&mut a);
        assert_eq!(a.povo.coisas.len(), antes + 2);
        assert!(a.povo.coisas[antes..].iter().all(|(_, q)| q.distance(a.mapa.entrada.xz()) < 2.5));
        // só no primeiro andar
        let j = Jornada { andar: 1, ..j };
        let (mut b, antes) = (andar(1), andar(1).povo.coisas.len());
        j.recebe(&mut b);
        assert_eq!(b.povo.coisas.len(), antes);
    }

    #[test]
    fn quem_segue_desce_junto_e_o_resto_fica() {
        let mut p = no_meio();
        desce(&mut p);
        let j = p.jornada.as_ref().unwrap();
        assert_eq!((j.andar, j.pessoa, j.velas, j.vistas.len()), (3, 11, 2, 0));
        assert_eq!(p.companheiro.as_ref().unwrap().nasceu, 2.0);
        assert!(p.bichos.is_none() && p.coisas.is_none(), "o andar novo tem o que é dele");
        assert_eq!(p.fatos["caiu:brasenho"], 3);
        let h = p.heroi.unwrap();
        assert!(h.onde.is_none() && (h.vida - 0.55).abs() < 1e-5);
    }

    #[test]
    fn quem_cai_deixa_rastro_e_comeca_outra_pessoa() {
        let mut p = no_meio();
        passa(&mut p, true, 8.0);
        let j = p.jornada.as_ref().unwrap();
        assert!(j.pessoa != 11 && j.andar == 0 && j.velas == 0 && j.semente == 8.0 && j.acesas == 3);
        let r = &j.antes[0];
        assert_eq!((r.pessoa, r.andar, r.arma.as_str(), r.achado), (11, 2, "martelo", false));
        assert_eq!(r.bicho.as_ref().unwrap().nasceu, 2.0);
        assert!(p.heroi.is_none() && p.fatos.is_empty() && p.build.is_none(), "a pessoa nova começa do zero");
        assert!(p.ajustes.unwrap().numeros && p.tempo == 90.0);
    }

    #[test]
    fn quem_chega_nao_deixa_corpo_e_o_templo_nao_enche() {
        let mut p = no_meio();
        passa(&mut p, false, 8.0);
        assert!(p.jornada.as_ref().unwrap().antes.is_empty());
        for k in 0..30 {
            passa(&mut p, true, k as f32);
        }
        assert_eq!(p.jornada.unwrap().antes.len(), GUARDA);
    }
}
