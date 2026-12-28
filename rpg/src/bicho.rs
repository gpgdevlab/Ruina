//! Bichos: fome, sono, medo, apego e uma língua. Ninguém escreveu o que o bando faz; aqui só está o que cada um QUER, e a
//! vontade mais forte ganha. O resto (ficar bêbado, espalhar óleo, pegar fogo, limpar o templo) sai das regras de matéria.
//!
//! O que é cada espécie fica em `assets/regras/bichos.json`. O corpo do felugem é desenhado em `felugem.rs`.
use std::collections::BTreeMap;

use bevy::prelude::*;
use serde::Deserialize;

use crate::aprende::{taxa_da_dor, Licoes, BARULHO, FOGO};
use crate::camera::suave;
use crate::cena::acaso;
use crate::coisa::{Pancada, Quebrou};
use crate::comando::{Comando, Fase};
use crate::fatos::{Fato, Fatos};
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Estado, Gesto, Heroi};
use crate::inimigo::Inimigo;
use crate::materia::{tira, Chao, Materia, Mistura, Regras, Vivo, N};
use crate::mundo::{Fornos, Presenca};
use crate::natureza::{Jeito, Naturezas};
use crate::particulas::Puf;
use crate::partida::{self, curto, rotula, sangue, v3, Corpo as Pele};
use crate::raca::Racas;
use crate::som::Voz;
use crate::vida::{Causa, Vida};

#[derive(Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Especie {
    pub id: String,
    pub nome: String,
    material: String,
    /// quilos que esquentam (o pelo), e quilos do bicho inteiro
    casca: f32,
    area: f32,
    peso: f32,
    raio: f32,
    altura: f32,
    vida: f32,
    /// três velocidades, em metros por segundo
    passo: f32,
    trote: f32,
    corrida: f32,
    /// até onde percebe comida, fogo e barulho
    visao: f32,
    /// litros por segundo que lambe
    lingua: f32,
    /// o que procura para lamber, e quanto cada litro mata a fome
    gosta: BTreeMap<String, f32>,
    alimenta: BTreeMap<String, f32>,
    /// litros de alimento que cabem, e quantos gasta por segundo
    barriga: f32,
    gasta: f32,
    /// quantos vivem juntos no máximo
    bando: usize,
    /// substância que, parada e em quantidade, vira um novo
    brota_de: Option<String>,
}

#[derive(Resource, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Bichos {
    pub especies: Vec<Especie>,
    no_templo: Vec<(String, f32, f32)>,
}

impl Bichos {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/regras/bichos.json")).expect("assets/regras/bichos.json")
    }
}

/// até onde comida sozinha compra um felugem
const CONFIA: f32 = 0.3;

/// O que faz cada partida ser outra: o temperamento de cada bicho sai daqui.
#[derive(Resource)]
pub struct Semente(pub f32);

impl Semente {
    pub fn nova() -> Self {
        Self(std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(1.0, |d| (d.as_millis() % 90_000) as f32 * 0.01))
    }
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Acao {
    Passeia(Vec3),
    Come(Vec3),
    /// limpa outro com a língua: um parente, o herói, o ídolo, o que for
    Lambe(Entity),
    SeLambe,
    Dorme(Vec3),
    Foge,
    /// vai atrás de quem gosta
    Segue,
    Carinho,
    /// caiu de bêbado
    Tomba,
    /// foi arremessado
    Voa,
    /// arrepia e enfrenta o que está ali: perigo, vizinho grudado, mão demais
    Bufa(Vec3),
    /// espreita, pula em cima e sai correndo. Quem levou o pulo pode devolver
    Brinca(Entity),
    /// chega perto de uma coisa nova e cheira
    Xereta(Vec3),
}

/// Os tempos da brincadeira, em segundos: agacha, pula, foge.
pub const ESPREITA: f32 = 0.85;
const PULO: f32 = 1.30;
const FUGIDA: f32 = 2.9;

#[derive(Component)]
pub struct Bicho {
    pub especie: usize,
    /// linha de `naturezas.json`, e o que ela deu a este aqui
    pub natureza: usize,
    pub jeito: Jeito,
    pub acao: Acao,
    /// há quantos segundos está nisso
    pub desde: f32,
    pub frente: Vec3,
    /// para onde olha
    pub olhar: Option<Vec3>,
    /// 0 = vazia, 1 = cheia
    pub barriga: f32,
    pub sono: f32,
    pub susto: f32,
    medo_de: Vec3,
    /// -1 = foge do herói, 1 = adora
    pub apego: f32,
    pub bebado: f32,
    /// filhote começa com metade do tamanho
    pub tamanho: f32,
    /// segundos seguidos de barriga cheia; fartura longa vira filhote
    fartura: f32,
    vazio: f32,
    pensa_em: f32,
    travado: f32,
    desvio: f32,
    voo: Vec3,
    /// tempo dentro da ação que tem partes: espreita, pulo, fugida; ou há quanto tempo cheira
    pub fase: f32,
    /// segundos até querer brincar, bufar ou xeretar de novo
    folego: f32,
    paz: f32,
    enjoa: f32,
    /// quem pulou nele agora há pouco
    convite: Option<Entity>,
    pub licoes: Licoes,
    /// quanto ele teme o fogo agora: o que aprendeu, menos o que a fome faz esquecer
    receio: f32,
    /// e quanto disso está sentindo aqui, neste lugar
    pub aflito: f32,
    ardia: bool,
    /// vida e comida desde a última vez que ele fez as contas do que sentiu
    vida_antes: f32,
    provou: f32,
    conta_em: f32,
    /// cafunés seguidos; quem não gosta de companhia conta
    mao: f32,
    /// anda a cada sorteio; o rosto sai de `nasceu`, que não muda
    pub semente: f32,
    pub nasceu: f32,
    /// fenótipo, em `raca.rs`
    pub raca: usize,
}

/// Quem se apegou ao herói, e quem está ao alcance da mão.
#[derive(Resource, Default)]
pub struct Afago {
    pub apegado: Option<Entity>,
    pub perto: Option<Entity>,
}

/// Tudo que um bicho sabe na hora de decidir. A decisão só olha para isto, e por isso dá para testar sem jogo nenhum.
#[derive(Default, Clone, Copy, Debug)]
struct Percebe {
    /// a melhor mancha de comida e quanto ela atrai, de 0 a 1
    comida: Option<(Vec3, f32)>,
    /// alguém sujo de coisa gostosa
    sujo: Option<(Entity, f32)>,
    /// quanto do próprio pelo está coberto
    pelo: f32,
    perigo: f32,
    em_chamas: bool,
    /// distância de quem ele adora
    dono: Option<f32>,
    ninho: Option<Vec3>,
    passeio: Vec3,
    /// perto demais de quem não gosta de companhia
    intruso: Option<Vec3>,
    /// com quem brincar, e se foi ele que chamou
    parceiro: Option<(Entity, bool)>,
    /// coisa nova por perto, e quanto ela atrai
    novidade: Option<(Vec3, f32)>,
    /// não vê nenhum parente
    so: bool,
    /// número sorteado agora, de 0 a 1
    sorte: f32,
}

impl Bicho {
    fn novo(especie: usize, semente: f32, frente: Vec3, natureza: usize, jeito: Jeito) -> Self {
        let s = |k: f32| acaso(semente * 3.7 + k);
        Self {
            especie,
            natureza,
            jeito,
            acao: Acao::Passeia(Vec3::ZERO),
            desde: 99.0,
            frente,
            olhar: None,
            barriga: 0.35 + 0.5 * s(4.5),
            sono: 0.6 * s(5.6),
            susto: 0.0,
            medo_de: Vec3::ZERO,
            apego: 0.0,
            bebado: 0.0,
            tamanho: 1.0,
            fartura: 0.0,
            vazio: 0.0,
            pensa_em: s(6.7) * 0.5,
            travado: 0.0,
            desvio: 0.0,
            voo: Vec3::ZERO,
            fase: 0.0,
            folego: 2.0 + 5.0 * s(7.8),
            paz: 0.0,
            enjoa: 3.0 * s(8.9),
            convite: None,
            licoes: Licoes::default(),
            receio: 0.0,
            aflito: 0.0,
            ardia: false,
            vida_antes: f32::INFINITY,
            provou: 0.0,
            conta_em: 0.0,
            mao: 0.0,
            semente: semente * 17.0,
            nasceu: semente * 17.0,
            raca: 0,
        }
    }
    fn sorte(&mut self) -> f32 {
        self.semente = (self.semente + 1.0) % 9973.0;
        acaso(self.semente * 0.73 + 0.19)
    }
    pub fn muda(&mut self, a: Acao) {
        if std::mem::discriminant(&a) != std::mem::discriminant(&self.acao) {
            (self.desde, self.fase) = (0.0, 0.0);
        }
        self.acao = a;
    }
    /// Está em condição de receber carinho?
    fn quer_mao(&self) -> bool {
        self.apego > -0.3 && !matches!(self.acao, Acao::Voa | Acao::Foge | Acao::Carinho)
    }
    /// A vontade mais forte ganha. Bêbado decide pior: sente menos medo.
    fn escolhe(&self, p: &Percebe) -> Acao {
        let sobrio = 1.0 - 0.7 * self.bebado.min(1.0);
        let medo = p.perigo.max(self.susto) * sobrio;
        if p.em_chamas || medo > 0.30 + 0.35 * self.jeito.coragem {
            return Acao::Foge;
        }
        // o que faria outro correr, o corajoso encara
        if self.paz <= 0.0 {
            if medo > 0.30 && self.jeito.coragem > 0.7 {
                return Acao::Bufa(self.medo_de);
            }
            if let Some(x) = p.intruso {
                return Acao::Bufa(x);
            }
        }
        // fraco de bebida cai mais vezes, e fica um tempo no chão
        if self.bebado > 1.0 && p.sorte < 0.10 * self.bebado {
            return Acao::Tomba;
        }
        let fome = 1.0 - self.barriga;
        // sozinho, procurar os outros vale mais que uma comida qualquer
        let mut v = vec![(Acao::Passeia(p.passeio), if p.so { 0.22 + 0.3 * self.jeito.grude } else { 0.16 })];
        if let Some((onde, nota)) = p.comida {
            v.push((Acao::Come(onde), (0.12 + fome) * nota * (0.75 + 0.6 * self.jeito.gula)));
        }
        if let Some((quem, nota)) = p.sujo {
            v.push((Acao::Lambe(quem), nota * (0.35 + 0.35 * self.jeito.grude + 0.3 * fome)));
        }
        v.push((Acao::SeLambe, if p.pelo > 0.06 { 0.2 + p.pelo * 0.9 } else { 0.0 }));
        if let Some(n) = p.ninho {
            v.push((Acao::Dorme(n), self.sono * self.sono * (0.7 + 0.5 * self.jeito.preguica)));
        }
        // brincar cansa: com sono ou fome de verdade, ninguém brinca
        if let Some((quem, chamou)) = p.parceiro.filter(|_| medo < 0.1 && self.sono < 0.75 && self.barriga > 0.08) {
            v.push((Acao::Brinca(quem), if chamou { 0.75 * self.jeito.arte } else { 0.9 * (self.jeito.arte - 0.35) }));
        }
        if let Some((onde, nota)) = p.novidade.filter(|_| medo < 0.2) {
            v.push((Acao::Xereta(onde), 0.55 * self.jeito.arte * nota));
        }
        if let Some(d) = p.dono.filter(|d| *d > 2.2) {
            v.push((Acao::Segue, 0.35 + (d / 9.0).min(0.5)));
        }
        // quem já está fazendo uma coisa prefere terminar
        for x in &mut v {
            if std::mem::discriminant(&x.0) == std::mem::discriminant(&self.acao) {
                // sono puxa mais, mas só enquanto há sono: descansado, a fome acorda
                x.1 += if matches!(self.acao, Acao::Dorme(_)) { 0.35 * (self.sono * 4.0).min(1.0) } else { 0.10 };
            }
        }
        v.into_iter().max_by(|a, b| a.1.total_cmp(&b.1)).map_or(Acao::Passeia(p.passeio), |x| x.0)
    }
}

/// Uma lambida que alguém vai dar neste quadro.
enum Alvo {
    Chao(Vec3),
    Corpo(Entity),
}

#[derive(Resource, Default)]
struct Linguas(Vec<(Entity, Alvo, f32)>);

/// O que um bicho faz chegar no outro.
enum Recado {
    Convite,
    Bronca,
    Queimou,
}

/// O que há em volta, juntado uma vez só para o bando inteiro.
#[derive(Resource, Default)]
struct Arredores {
    /// quadrados sujos: onde, o quanto há de cada coisa
    comida: Vec<(Vec3, Mistura)>,
    /// fogo e gente brava: onde, a que distância ficar, é coisa fixa do lugar?
    perigos: Vec<(Vec3, f32, bool)>,
    corpos: Vec<Corpo>,
    /// só o que é fogo mesmo: onde, e o raio
    fogos: Vec<(Vec3, f32)>,
    /// onde alguma coisa quebrou, e há quantos segundos
    novidades: Vec<(Vec3, f32)>,
    espera: f32,
}

struct Corpo {
    quem: Entity,
    onde: Vec3,
    raio: f32,
    cobre: Mistura,
    cabe: f32,
    bicho: bool,
    heroi: bool,
}

/// Quem lambe vê o que lambeu; `fatos` conta para o roteiro.
pub fn plugin(app: &mut App) {
    if !app.world().contains_resource::<Semente>() {
        app.insert_resource(Semente::nova());
    }
    app.insert_resource(Bichos::carrega())
        .init_resource::<Afago>()
        .init_resource::<Linguas>()
        .init_resource::<Arredores>()
        .add_systems(Startup, povoa)
        .add_systems(Update, (repara, sente, afaga, pensa, lambe).chain().in_set(Fase::Agir).after(AcaoHeroi).before(Movimento))
        .add_systems(Update, (digere, brota, conta).chain().in_set(Fase::Mostrar));
}

/// O bando que já mora no templo.
pub fn povoa(mut cmd: Commands, cat: Res<Bichos>, regras: Res<Regras>, racas: Res<Racas>, naturezas: Res<Naturezas>, semente: Res<Semente>) {
    for (i, (id, x, z)) in cat.no_templo.iter().enumerate() {
        let e = cat.especies.iter().position(|e| e.id == *id).unwrap_or_else(|| panic!("não existe o bicho {id}"));
        let s = semente.0 + i as f32 * 1.31;
        nasce(&mut cmd, &cat, &regras, e, Vec3::new(*x, 0.0, *z), s, 1.0, racas.da_vez(racas.felugem.len(), i, semente.0), (&naturezas, naturezas.da_vez(i, semente.0)), Licoes::default());
    }
}

impl Bicho {
    pub fn guarda(&self, (r, cat, racas, naturezas): (&Regras, &Bichos, &Racas, &Naturezas), onde: Vec3, v: &Vida, m: &Materia, vivo: &Vivo, apegado: bool) -> partida::Bicho {
        partida::Bicho {
            especie: cat.especies[self.especie].id.clone(),
            raca: racas.felugem[self.raca].id.clone(),
            natureza: naturezas.todas[self.natureza].nome.clone(),
            jeito: self.jeito,
            nasceu: self.nasceu,
            onde: v3(onde),
            frente: v3(self.frente),
            vida: curto(v.fracao()),
            barriga: curto(self.barriga),
            sono: curto(self.sono),
            apego: curto(self.apego),
            tamanho: curto(self.tamanho),
            fartura: curto(self.fartura),
            vazio: curto(self.vazio),
            apegado,
            licoes: self.licoes.guarda(r),
            corpo: Pele::de(r, m),
            sangue: rotula(r, &vivo.sangue),
        }
    }

    /// O mesmo bicho de antes. `None` se a espécie não existe mais.
    pub fn volta(cmd: &mut Commands, (r, cat, racas, naturezas): (&Regras, &Bichos, &Racas, &Naturezas), s: &partida::Bicho) -> Option<Entity> {
        let especie = cat.especies.iter().position(|e| e.id == s.especie)?;
        let e = &cat.especies[especie];
        let raca = racas.felugem.iter().position(|x| x.id == s.raca).unwrap_or(0);
        let id = nasce(cmd, cat, r, especie, s.onde.into(), s.nasceu / 17.0, s.tamanho.clamp(0.1, 1.0), raca, (naturezas, naturezas.acha(&s.natureza)), Licoes::refaz(r, &s.licoes));
        let mut b = Self::novo(especie, s.nasceu / 17.0, Vec3::from(s.frente).normalize_or(Vec3::Z), naturezas.acha(&s.natureza), s.jeito);
        (b.nasceu, b.raca, b.tamanho, b.licoes) = (s.nasceu, raca, s.tamanho.clamp(0.1, 1.0), Licoes::refaz(r, &s.licoes));
        (b.barriga, b.sono, b.apego, b.fartura, b.vazio) = (s.barriga, s.sono, s.apego, s.fartura, s.vazio);
        let mut v = Vida::nova(e.vida);
        v.atual *= s.vida.clamp(0.01, 1.0);
        cmd.entity(id).insert((b, v, s.corpo.em(r, Materia::viva(r.material(&e.material), e.casca, e.area)), sangue(r, e.peso, &s.sangue)));
        Some(id)
    }
}

#[allow(clippy::too_many_arguments)]
fn nasce(cmd: &mut Commands, cat: &Bichos, regras: &Regras, especie: usize, onde: Vec3, semente: f32, tamanho: f32, raca: usize, (naturezas, natureza): (&Naturezas, usize), licoes: Licoes) -> Entity {
    let e = &cat.especies[especie];
    let giro = acaso(semente) * std::f32::consts::TAU;
    let mut b = Bicho::novo(especie, semente, Vec3::new(giro.sin(), 0.0, giro.cos()), natureza, naturezas.jeito(natureza, semente));
    (b.tamanho, b.raca, b.licoes) = (tamanho, raca, licoes);
    let mut a = Andador::novo(e.raio, e.altura, Camada::Bicho);
    a.forca = 0.25;
    cmd.spawn((
        b,
        a,
        Transform::from_translation(onde),
        Visibility::default(),
        (Vida::nova(e.vida), Materia::viva(regras.material(&e.material), e.casca, e.area), Vivo::novo(e.peso, 0.0), Presenca { raio: e.raio, meio: 0.2, no_chao: true }),
    ))
    .id()
}

/// Olha em volta uma vez por todos: varrer o chão é caro, e o bando inteiro vê o mesmo chão.
#[allow(clippy::type_complexity)]
fn repara(tempo: Res<Time>, chao: Res<Chao>, fornos: Res<Fornos>, mut a: ResMut<Arredores>, q: Query<(Entity, &Transform, &Presenca, &Materia, Has<Bicho>, Has<Heroi>, Option<&Inimigo>, Option<&crate::mundo::Preso>)>) {
    let a = &mut *a;
    a.corpos.clear();
    for (quem, t, p, m, bicho, heroi, _, preso) in &q {
        // bandeira lá no alto não é problema de quem anda no chão
        if t.translation.y < 0.6 && preso.is_none() {
            a.corpos.push(Corpo { quem, onde: t.translation, raio: p.raio, cobre: m.cobre, cabe: m.cabe(), bicho, heroi });
        }
    }
    a.novidades.iter_mut().for_each(|n| n.1 += tempo.delta_secs());
    a.novidades.retain(|n| n.1 < 14.0);
    a.espera -= tempo.delta_secs();
    if a.espera > 0.0 {
        return;
    }
    a.espera = 0.25;
    a.comida.clear();
    a.perigos.clear();
    a.perigos.extend(fornos.0.iter().map(|f| (f.pos.with_y(0.0), f.raio + 0.5, true)));
    a.fogos.clear();
    a.fogos.extend(fornos.0.iter().map(|f| (f.pos.with_y(0.0), f.raio)));
    for (i, c) in chao.cel.iter().enumerate() {
        let onde = chao.centro(i);
        if c.arde {
            // muito quadrado aceso junto é um fogo só
            if !a.perigos.iter().any(|p| p.0.distance(onde) < 0.45) {
                a.perigos.push((onde, 0.75, false));
                a.fogos.push((onde, 0.25));
            }
        } else if c.total() > 0.0008 && c.temp < 60.0 && !chao.solido[i] {
            a.comida.push((onde, c.cobre));
        }
    }
    for (_, t, p, m, bicho, heroi, inimigo, preso) in &q {
        // a arma na mão fica onde a mão estiver
        let t = preso.map_or(*t, |x| Transform::from_translation(x.onde));
        if m.arde && t.translation.y < 1.2 {
            a.perigos.push((t.translation.with_y(0.0), p.raio + 0.7, false));
            a.fogos.push((t.translation.with_y(0.0), p.raio));
        } else if inimigo.is_some_and(|i| i.cacando()) || !bicho && !heroi && m.temp > 150.0 {
            a.perigos.push((t.translation.with_y(0.0), p.raio + 1.0, false));
        }
    }
}

/// Susto, pancada e o que foi engolido.
#[allow(clippy::too_many_arguments)]
fn sente(tempo: Res<Time>, regras: Res<Regras>, cat: Res<Bichos>, mut arredores: ResMut<Arredores>, mut golpes: MessageReader<Pancada>, mut quebras: MessageReader<Quebrou>, heroi: Single<Entity, With<Heroi>>, mut q: Query<(&mut Bicho, &Transform, &mut Andador, &mut Vida, &Vivo)>, mut fato: MessageWriter<Fato>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    let golpes: Vec<Pancada> = golpes.read().copied().collect();
    let barulhos: Vec<Vec3> = quebras.read().map(|x| x.onde).collect();
    arredores.novidades.extend(barulhos.iter().map(|p| (p.with_y(0.0), 0.0)));
    for (mut b, t, mut a, mut v, vivo) in &mut q {
        let e = &cat.especies[b.especie];
        b.bebado = vivo.efeitos(&regras).embriaguez;
        // de meio em meio segundo ele faz as contas do que sentiu, e quem estava por perto leva a culpa ou o crédito
        b.licoes.passa(dt);
        b.conta_em -= dt;
        if b.conta_em <= 0.0 {
            b.conta_em = 0.5;
            let dor = ((b.vida_antes - v.atual) / v.cheia * 10.0).max(if b.ardia { 0.8 } else { 0.0 }).clamp(0.0, 1.0);
            (b.vida_antes, b.provou) = (v.atual, (b.provou / e.barriga * 12.0).min(0.6));
            let (arte, comida) = (b.jeito.arte, std::mem::take(&mut b.provou));
            if dor > 0.05 {
                let taxa = taxa_da_dor(b.jeito.coragem);
                b.licoes.sente(-dor, taxa);
            } else if comida > 0.0 {
                b.licoes.sente(comida, 0.10);
            } else if b.bebado > 0.25 && b.acao != Acao::Tomba {
                // tontura é boa para quem gosta de farra
                b.licoes.sente(0.4 * arte, 0.06);
            }
        }
        b.desde += dt;
        b.susto = (b.susto - dt * 0.22).max(0.0);
        b.tamanho = (b.tamanho + dt / 180.0).min(1.0);
        (b.folego, b.paz, b.enjoa) = (b.folego - dt, b.paz - dt, b.enjoa - dt);
        b.mao = (b.mao - dt / 12.0).max(0.0);
        for g in &golpes {
            let d = t.translation + Vec3::Y * 0.2 - g.onde;
            if d.length() < g.raio + e.raio {
                let forca = g.impulso.length();
                v.tira(forca * 0.9, Causa::Golpe);
                b.voo = (g.impulso.with_y(0.0) + d.with_y(0.0).normalize_or(Vec3::X) * forca * 0.4) * 0.6;
                a.salta(2.2 + forca * 0.25);
                b.muda(Acao::Voa);
                b.desde = 0.0;
                (b.susto, b.medo_de) = (1.0, g.onde);
                voz.write(Voz { qual: "guincho", onde: t.translation, volume: 0.9 });
                if g.de == *heroi {
                    b.apego = (b.apego - 0.6).max(-1.0);
                    fato.write(Fato(format!("feriu:{}", e.id)));
                }
            } else if d.length() < e.visao * 0.6 {
                // quem viu também não esquece
                if g.de == *heroi && b.susto < 0.2 {
                    b.apego = (b.apego - 0.03).max(-1.0);
                }
                let s = b.susto + 0.5 * (1.0 - 0.6 * b.jeito.coragem);
                (b.susto, b.medo_de) = (s.min(1.0), g.onde);
            }
        }
        for p in barulhos.iter().filter(|p| p.distance(t.translation) < e.visao * 0.5) {
            // barulho que nunca dá em nada vai deixando de assustar
            b.licoes.nota(BARULHO, 1.0);
            let s = b.susto + 0.45 * (1.0 - 0.6 * b.jeito.coragem) * (0.3 + 1.4 * b.licoes.medo(BARULHO));
            (b.susto, b.medo_de) = (s.min(1.0), *p);
        }
    }
}

/// O mesmo botão de pegar faz carinho em quem estiver ao alcance. Objeto e lembrança ainda não ouvida vêm antes: eles não andam, o bicho sim.
#[allow(clippy::too_many_arguments)]
fn afaga(c: Res<Comando>, bolsa: Res<crate::bolsa::Bolsa>, fala: Res<crate::memoria::Fala>, memoria: Res<crate::memoria::Memoria>, cat: Res<Bichos>, inimigos: Query<&Inimigo>, heroi: Single<(&mut Heroi, &Transform, &mut Materia)>, mut a: ResMut<Afago>, mut q: Query<(Entity, &mut Bicho, &Transform, &mut Materia), Without<Heroi>>, mut com: Local<Option<Entity>>, mut fato: MessageWriter<Fato>, mut voz: MessageWriter<Voz>) {
    let (mut h, t, mut mao) = heroi.into_inner();
    let calmo = h.estado == Estado::Livre && bolsa.perto.is_none() && !fala.perto.is_some_and(|i| !memoria.0[i].ouvida) && !inimigos.iter().any(|i| i.cacando());
    a.perto = calmo
        .then(|| q.iter().filter(|x| x.1.quer_mao() && !x.3.arde).map(|x| (x.0, x.2.translation.distance(t.translation + h.frente * 0.4))).filter(|x| x.1 < 1.15).min_by(|x, y| x.1.total_cmp(&y.1)))
        .flatten()
        .map(|x| x.0);
    if let (true, Some(e)) = (c.olha, a.perto) {
        h.gesto(Gesto::Carinho);
        *com = Some(e);
        if let Ok((_, mut b, bt, _)) = q.get_mut(e) {
            let d = (bt.translation - t.translation).with_y(0.0).normalize_or(h.frente);
            h.frente = d;
            b.frente = -d;
            b.muda(Acao::Carinho);
        }
    }
    let Some(e) = *com else { return };
    if !matches!(h.estado, Estado::Gesto { qual: Gesto::Carinho, .. }) {
        *com = None;
        return;
    }
    if h.fez.take_if(|g| *g == Gesto::Carinho).is_none() {
        return;
    }
    let Ok((_, mut b, bt, mut pelo)) = q.get_mut(e) else { return };
    let especie = &cat.especies[b.especie].id;
    b.apego = (b.apego + 0.22).min(1.0);
    b.susto = 0.0;
    b.mao += 1.0;
    // quem não gosta de companhia aceita um cafuné, e avisa no segundo
    if b.jeito.grude < 0.35 && b.mao > 1.4 {
        b.muda(Acao::Bufa(t.translation));
        fato.write(Fato(format!("bufou:{especie}")));
        return;
    }
    voz.write(Voz { qual: "ronrona", onde: bt.translation, volume: 0.9 });
    fato.write(Fato(format!("carinho:{especie}")));
    // o que está no pelo passa para a mão
    let sai = tira(&mut pelo.cobre, 0.012);
    mao.molha(&sai);
    if b.apego > 0.55 && a.apegado.is_none() {
        a.apegado = Some(e);
        fato.write(Fato(format!("apegou:{especie}")));
        voz.write(Voz { qual: "trina", onde: bt.translation, volume: 1.0 });
    }
}

#[allow(clippy::too_many_arguments)]
fn pensa(tempo: Res<Time>, cat: Res<Bichos>, regras: Res<Regras>, arredores: Res<Arredores>, fornos: Res<Fornos>, afago: Res<Afago>, heroi: Single<(&Heroi, &Transform, &Andador), Without<Bicho>>, mut linguas: ResMut<Linguas>, mut q: Query<(Entity, &mut Bicho, &mut Transform, &mut Andador, &mut Vivo, &Materia)>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    let (h, ht, ha) = *heroi;
    let pressa = ha.real.with_y(0.0).length();
    // o que um faz com o outro, entregue depois que todos decidiram: (para quem, de quem, onde, o quê)
    let mut recados: Vec<(Entity, Entity, Vec3, Recado)> = vec![];
    let outros: Vec<(Entity, Vec3, bool)> = q.iter().map(|(e, b, t, ..)| (e, t.translation, matches!(b.acao, Acao::Dorme(_)) && b.desde > 3.0)).collect();
    let gosto: Vec<(Mistura, Mistura)> = cat.especies.iter().map(|e| (regras.vetor(&e.gosta), regras.vetor(&e.alimenta))).collect();
    for (eu, mut b, mut t, mut a, mut vivo, m) in &mut q {
        let e = &cat.especies[b.especie];
        let (gosta, alimenta) = &gosto[b.especie];
        let p = t.translation;
        // o que desceu pela garganta vira barriga
        let engoliu = std::mem::take(&mut vivo.engoliu);
        let comeu: f32 = engoliu.iter().zip(alimenta).map(|(q, k)| q * k).sum();
        b.provou += comeu;
        // o que está na boca, no pelo e em volta entra no rastro
        let tudo: f32 = engoliu.iter().sum::<f32>().max(1e-9);
        for i in 0..N {
            b.licoes.nota(i, (engoliu[i] / tudo).max(m.cobre[i] / m.cabe() * 1.5));
        }
        if b.bebado > 0.25 {
            let k = b.bebado;
            b.licoes.nota(regras.sub("aguardente"), k);
        }
        let rente = arredores.fogos.iter().map(|f| 1.0 - (f.0.distance(p) - f.1) / 1.1).fold(0.0, f32::max).min(1.0);
        b.licoes.nota(FOGO, if m.arde { 1.0 } else { rente });
        let fome = 1.0 - b.barriga;
        b.receio = b.licoes.medo(FOGO) * (1.15 - 0.5 * b.jeito.coragem) * (1.0 - 0.6 * fome * fome);
        b.aflito += (b.receio * rente - b.aflito) * suave(4.0, dt);
        if m.arde && !b.ardia {
            // quem viu também aprende
            recados.extend(outros.iter().filter(|o| o.0 != eu && !o.2 && o.1.distance(p) < e.visao * 0.8).map(|o| (o.0, eu, p, Recado::Queimou)));
        }
        b.ardia = m.arde;
        b.barriga = (b.barriga + (comeu - e.gasta * dt) / e.barriga).clamp(0.0, 1.0);
        // comer em paz perto de alguém é como a confiança volta. Só até certo ponto: gostar mesmo, só com carinho
        if b.apego < CONFIA && ht.translation.distance(p) < 5.0 {
            b.apego = (b.apego + comeu * 4.0).min(CONFIA);
        }
        b.fartura = if b.barriga > 0.5 { b.fartura + dt } else { (b.fartura - dt * 0.5).max(0.0) };
        b.vazio = if b.barriga <= 0.0 { b.vazio + dt } else { 0.0 };
        // o preguiçoso cansa antes e demora mais para descansar
        let mole = 0.6 + 0.8 * b.jeito.preguica;
        b.sono = (b.sono + if matches!(b.acao, Acao::Dorme(_)) && b.desde > 2.0 { -dt / (22.0 * mole) } else { dt / 95.0 * mole }).clamp(0.0, 1.0);

        // 1. o que ele percebe, e o que decide
        b.pensa_em -= dt;
        let preso = matches!(b.acao, Acao::Voa) || matches!(b.acao, Acao::Carinho) && matches!(h.estado, Estado::Gesto { qual: Gesto::Carinho, .. }) || matches!(b.acao, Acao::Tomba) && b.desde < 4.0 + 3.0 * b.jeito.preguica || matches!(b.acao, Acao::Bufa(_)) && b.desde < 0.95 || matches!(b.acao, Acao::Brinca(_)) && b.fase > 0.0 && b.fase < FUGIDA && b.susto < 0.6;
        if b.pensa_em <= 0.0 && !preso || m.arde && b.acao != Acao::Foge {
            b.pensa_em = 0.35 + 0.3 * b.sorte();
            let percebe = olha(eu, &mut b, p, e, gosta, m, &arredores, &fornos, &outros, afago.apegado == Some(eu), h.estado == Estado::Livre, ht.translation, pressa);
            let nova = b.escolhe(&percebe);
            if nova == Acao::Foge && b.acao != Acao::Foge {
                voz.write(Voz { qual: "guincho", onde: p, volume: 0.6 });
            }
            if matches!(nova, Acao::Bufa(_)) && !matches!(b.acao, Acao::Bufa(_)) {
                voz.write(Voz { qual: "rosna", onde: p, volume: 0.22 });
            }
            if nova == Acao::Tomba && b.acao != Acao::Tomba {
                // o tombo é a conta da farra
                let (ruim, taxa) = (-0.9 * (1.15 - b.jeito.arte), taxa_da_dor(b.jeito.coragem));
                b.licoes.sente(ruim, taxa);
            }
            b.muda(nova);
        }

        // 2. transforma a decisão em passo
        let corpo = |x: Entity| arredores.corpos.iter().find(|c| c.quem == x);
        let boca = p + b.frente * (e.raio + 0.06);
        let (mut alvo, mut vel): (Option<Vec3>, f32) = (None, 0.0);
        vivo.lambe = 0.0;
        b.olhar = None;
        match b.acao {
            Acao::Passeia(x) => {
                (alvo, vel) = (Some(x), e.passo);
                if x.distance(p) < 0.4 {
                    vel = 0.0;
                }
            }
            Acao::Come(x) => {
                b.olhar = Some(x);
                if x.xz().distance(boca.xz()) < 0.17 {
                    linguas.0.push((eu, Alvo::Chao(x), e.lingua * dt));
                } else {
                    let d = x.distance(p);
                    (alvo, vel) = (Some(x), if d > 2.5 { e.trote } else { e.passo });
                    // comida embaixo da barriga: dá um passo para trás em vez de girar em cima dela
                    if d < e.raio {
                        b.frente = vira(b.frente, x - p, suave(6.0, dt));
                        (alvo, vel) = (Some(p - b.frente), e.passo * 0.6);
                    }
                }
            }
            Acao::Lambe(x) => match corpo(x) {
                Some(c) => {
                    let falta = c.onde.xz().distance(p.xz()) - c.raio.min(0.42) - e.raio;
                    b.olhar = Some(c.onde + Vec3::Y * 0.3);
                    if falta < 0.10 {
                        b.frente = vira(b.frente, c.onde - p, suave(8.0, dt));
                        linguas.0.push((eu, Alvo::Corpo(x), e.lingua * dt));
                    } else {
                        (alvo, vel) = (Some(c.onde), if falta > 1.5 { e.trote } else { e.passo });
                    }
                }
                None => b.pensa_em = 0.0,
            },
            Acao::SeLambe => vivo.lambe = e.lingua,
            Acao::Dorme(x) => {
                if x.distance(p) > 0.35 && b.desde < 12.0 {
                    (alvo, vel) = (Some(x), e.passo);
                } else {
                    b.desde = b.desde.max(12.0);
                }
            }
            Acao::Foge => {
                // em chamas ele corre para a água que estiver vendo; se não houver, corre
                let agua = m.arde.then(|| arredores.comida.iter().filter(|c| c.1[regras.sub("agua")] > 0.004 && c.0.distance(p) < e.visao).min_by(|x, y| x.0.distance(p).total_cmp(&y.0.distance(p)))).flatten().map(|c| c.0);
                let foge = (p - b.medo_de).with_y(0.0).normalize_or(b.frente);
                let zonzo = if m.arde { (tempo.elapsed_secs() * 3.1 + b.semente).sin() * 1.3 } else { 0.0 };
                (alvo, vel) = (Some(agua.unwrap_or(p + Quat::from_rotation_y(zonzo) * foge * 2.0)), e.corrida * if m.arde { 0.85 } else { 0.65 });
            }
            Acao::Segue => {
                let x = ht.translation - h.frente * 1.0;
                let d = x.distance(p);
                b.olhar = Some(ht.translation + Vec3::Y * 1.2);
                (alvo, vel) = (Some(x), if d > 4.0 { e.corrida } else if d > 1.8 { e.trote } else if d > 0.7 { e.passo } else { 0.0 });
            }
            Acao::Carinho => {
                b.olhar = Some(ht.translation + Vec3::Y);
                if !matches!(h.estado, Estado::Gesto { .. }) {
                    b.pensa_em = 0.0;
                }
            }
            Acao::Tomba => {}
            Acao::Bufa(x) => {
                b.olhar = Some(x + Vec3::Y * 0.25);
                b.frente = vira(b.frente, x - p, suave(12.0, dt));
                let antes = b.desde - dt;
                if antes < 0.35 && b.desde >= 0.35 {
                    recados.extend(outros.iter().filter(|o| o.0 != eu && o.1.distance(p) < 0.75).map(|o| (o.0, eu, p, Recado::Bronca)));
                }
                if b.desde > 0.95 {
                    // deu o recado, vai para o outro lado
                    b.paz = 4.0 + 3.0 * b.jeito.grude;
                    let longe = p + (p - x).with_y(0.0).normalize_or(b.frente) * 1.6;
                    b.muda(Acao::Passeia(longe));
                    b.pensa_em = 1.0;
                }
            }
            Acao::Brinca(x) => match outros.iter().find(|o| o.0 == x && !o.2) {
                Some(&(_, onde, _)) => {
                    let d = (onde - p).with_y(0.0);
                    b.olhar = Some(onde + Vec3::Y * 0.15);
                    if b.fase > FUGIDA || b.fase == 0.0 && b.desde > 6.0 {
                        // acabou, ou o outro não parou quieto: deixa para depois
                        b.folego = b.folego.max(4.0);
                        b.muda(Acao::Passeia(p));
                        b.pensa_em = 0.0;
                    } else if b.fase == 0.0 && d.length() > 1.7 {
                        (alvo, vel) = (Some(onde), e.trote);
                    } else {
                        let antes = b.fase;
                        b.fase += dt;
                        if b.fase < ESPREITA {
                            b.frente = vira(b.frente, d, suave(12.0, dt));
                        } else if antes < ESPREITA {
                            b.voo = d.normalize_or(b.frente) * (d.length() / 0.40).clamp(1.5, 4.4);
                            b.frente = vira(b.frente, d, 1.0);
                            a.salta(2.1);
                        } else if antes < PULO && b.fase >= PULO {
                            if d.length() < 0.60 {
                                recados.push((x, eu, p, Recado::Convite));
                                voz.write(Voz { qual: "trina", onde: p, volume: 0.45 });
                            }
                            // arteiro quer outra logo; brincar cansa um pouco
                            b.folego = 11.0 + 14.0 * (1.0 - b.jeito.arte);
                            b.sono = (b.sono + 0.04).min(1.0);
                        } else if b.fase > PULO {
                            (alvo, vel) = (Some(p - d.normalize_or(-b.frente) * 2.0), e.corrida * 0.60);
                        }
                    }
                }
                None => b.muda(Acao::Passeia(p)),
            },
            Acao::Xereta(x) => {
                let falta = x.xz().distance(p.xz()) - if x.distance(ht.translation.with_y(0.0)) < 0.3 { 0.95 } else { 0.38 };
                b.olhar = Some(if falta > 0.5 { x + Vec3::Y * 0.6 } else { x });
                if x.distance(ht.translation.with_y(0.0)) < 0.3 {
                    b.olhar = Some(x + Vec3::Y * 1.3);
                }
                if falta > 0.0 {
                    // chega devagar, e o medroso mais ainda
                    (alvo, vel) = (Some(x), e.passo * (0.6 + 0.5 * b.jeito.coragem));
                } else {
                    b.fase += dt;
                    b.frente = vira(b.frente, x - p, suave(6.0, dt));
                    if b.fase > 1.2 + 2.2 * b.jeito.arte {
                        b.enjoa = 16.0 - 10.0 * b.jeito.arte;
                        b.muda(Acao::Passeia(p));
                        b.pensa_em = 0.0;
                    }
                }
            }
            Acao::Voa => {
                if a.no_chao && b.desde > 0.15 {
                    b.muda(Acao::Foge);
                    b.pensa_em = 1.2;
                }
            }
        }

        // o preguiçoso não tem pressa de nada, a não ser de fugir
        if b.acao != Acao::Foge {
            vel *= 1.0 + 0.45 * (0.5 - b.jeito.preguica);
        }

        // 3. anda para lá, abrindo espaço de fogo, de gente brava e dos outros
        let mut quer = Vec3::ZERO;
        if let Some(x) = alvo.filter(|_| vel > 0.0) {
            let sobrio = 1.0 - 0.75 * b.bebado.min(1.0);
            let mut dir = (x - p).with_y(0.0).normalize_or(b.frente);
            for (f, r, _) in &arredores.perigos {
                let d = (p - *f).with_y(0.0);
                let falta = 1.0 - d.length() / (r + 0.35 + 0.8 * b.receio);
                if falta > 0.0 && !(m.arde && d.length() < 0.5) {
                    // empurra para longe e para o lado, senão ele para na frente do obstáculo
                    let n = d.normalize_or(b.frente);
                    let lado = Vec3::new(-n.z, 0.0, n.x) * if n.cross(dir).y > 0.0 { -1.0 } else { 1.0 };
                    dir += (n * 2.6 + lado * 1.4) * falta * sobrio;
                }
            }
            for (o, op, _) in outros.iter().filter(|o| o.0 != eu) {
                let d = (p - *op).with_y(0.0);
                if d.length() < 0.44 && b.acao != Acao::Lambe(*o) && b.acao != Acao::Brinca(*o) {
                    dir += d.normalize_or(b.frente) * (1.0 - d.length() / 0.44) * 1.2;
                }
            }
            let s = tempo.elapsed_secs() + b.semente;
            let torto = ((s * 2.3).sin() + (s * 3.7).sin() * 0.7) * 0.75 * b.bebado.min(1.6) + b.desvio;
            dir = Quat::from_rotation_y(torto) * dir.normalize_or(b.frente);
            b.frente = vira(b.frente, dir, suave(if vel > e.trote { 14.0 } else { 7.0 }, dt));
            // vira antes de acelerar: bicho não anda de lado
            quer = b.frente * vel * (0.35 + 0.65 * b.frente.dot(dir).max(0.0)) * (1.0 - 0.25 * b.bebado.min(1.0)) * (0.7 + 0.3 * b.tamanho);
            // bateu em alguma coisa? tenta por um lado
            b.travado = if a.real.length() < quer.length() * 0.3 { b.travado + dt } else { (b.travado - dt * 2.0).max(0.0) };
            if b.travado > 0.5 {
                b.travado = 0.0;
                b.desvio = if b.sorte() > 0.5 { 1.3 } else { -1.3 };
            }
        }
        b.desvio *= 1.0 - suave(1.1, dt);
        let pulando = matches!(b.acao, Acao::Brinca(_)) && (ESPREITA..PULO).contains(&b.fase);
        a.quer = if b.acao == Acao::Voa || pulando { b.voo } else { a.quer.lerp(quer, suave(10.0, dt)) };
        t.rotation = Quat::from_rotation_y(b.frente.x.atan2(b.frente.z));
    }
    for (quem, de, onde, qual) in recados {
        let Ok((_, mut b, ..)) = q.get_mut(quem) else { continue };
        match qual {
            Recado::Convite => b.convite = Some(de),
            Recado::Bronca => (b.susto, b.medo_de) = ((b.susto + 0.28).min(1.0), onde),
            Recado::Queimou => {
                let taxa = taxa_da_dor(b.jeito.coragem) * (0.15 + 0.35 * b.jeito.grude);
                b.licoes.viu(FOGO, taxa);
            }
        }
        b.pensa_em = b.pensa_em.min(0.1);
    }
}

fn vira(atual: Vec3, quer: Vec3, k: f32) -> Vec3 {
    let (a, b) = (atual.x.atan2(atual.z), quer.x.atan2(quer.z));
    let d = (b - a + std::f32::consts::PI).rem_euclid(std::f32::consts::TAU) - std::f32::consts::PI;
    let r = a + d * k;
    Vec3::new(r.sin(), 0.0, r.cos())
}

/// Junta o que este bicho, deste lugar, consegue perceber.
#[allow(clippy::too_many_arguments)]
fn olha(eu: Entity, b: &mut Bicho, p: Vec3, e: &Especie, gosta: &Mistura, m: &Materia, a: &Arredores, fornos: &Fornos, outros: &[(Entity, Vec3, bool)], dono: bool, h_livre: bool, onde_h: Vec3, pressa: f32) -> Percebe {
    // gosto de nascença, mudado pelo que cada coisa já fez com ele
    let gosta: Mistura = std::array::from_fn(|i| gosta[i] * (1.0 + b.licoes.valor(i)).max(0.05));
    let quanto = |c: &Mistura| c.iter().zip(gosta).map(|(q, k)| q * k).sum::<f32>();
    let rente = |x: Vec3| a.fogos.iter().map(|f| 1.0 - (f.0.distance(x) - f.1) / 1.5).fold(0.0, f32::max).min(1.0);
    let quente = |x: Vec3| a.perigos.iter().any(|f| f.0.distance(x) < f.1);
    let ocupado = |x: Vec3| outros.iter().any(|o| o.0 != eu && o.1.distance(x) < 0.35);
    // o bando é quem ele vê; se não vê ninguém, é o parente mais próximo, que ele acha pelo cheiro
    let vizinhos: Vec<Vec3> = outros.iter().filter(|o| o.0 != eu && o.1.distance(p) < e.visao).map(|o| o.1).collect();
    let so = vizinhos.is_empty() && outros.len() > 1;
    let bando = if vizinhos.is_empty() { outros.iter().filter(|o| o.0 != eu).map(|o| o.1).min_by(|x, y| x.distance(p).total_cmp(&y.distance(p))).unwrap_or(p) } else { vizinhos.iter().sum::<Vec3>() / vizinhos.len() as f32 };
    let comida = a
        .comida
        .iter()
        // guloso fareja de mais longe
        .filter(|c| c.0.distance(p) < e.visao * (0.75 + 0.5 * b.jeito.gula))
        .map(|c| (c.0, (quanto(&c.1) * 110.0).min(1.0) / (1.0 + 0.22 * c.0.distance(p) + 0.25 * b.jeito.grude * c.0.distance(bando)) * if ocupado(c.0) { 0.35 } else { 1.0 } * if b.receio > 0.05 { 1.0 - (b.receio * rente(c.0)).min(1.0) } else { 1.0 }))
        .filter(|c| c.1 > 0.03)
        // o cheiro mais forte primeiro; só confere se está quente demais em quem ganhou
        .fold(None, |m: Option<(Vec3, f32)>, c| if m.is_none_or(|m| c.1 > m.1) && (b.bebado > 0.8 || !quente(c.0)) { Some(c) } else { m });
    let sujo = a
        .corpos
        .iter()
        .filter(|c| c.quem != eu && c.onde.distance(p) < e.visao * 0.7 && (c.bicho || c.heroi || !quente(c.onde)))
        // de quem não gosta ele não chega perto; de quem corre, não adianta
        .filter(|c| !c.heroi || b.apego > -0.15 && h_livre)
        .map(|c| {
            let laco = if c.bicho { 1.25 } else if c.heroi { 0.8 + b.apego.max(0.0) } else { 0.7 };
            (c.quem, (quanto(&c.cobre) / c.cabe * 3.5).min(1.0) * laco / (1.0 + 0.3 * c.onde.distance(p)))
        })
        .filter(|c| c.1 > 0.06)
        .max_by(|x, y| x.1.total_cmp(&y.1));
    let mut perigo: f32 = 0.0;
    for (f, r, _) in a.perigos.iter().filter(|x| !x.2) {
        let k = (1.25 - f.distance(p) / (r * 1.7)).clamp(0.0, 1.0);
        if k > perigo && f.distance(p) > 0.02 {
            (perigo, b.medo_de) = (k, *f);
        }
    }
    // o herói de quem ele tem medo também é um perigo
    let d = onde_h.distance(p);
    if b.apego < -0.25 && d < 3.2 {
        let k = (1.2 - d / 3.2) * -b.apego * 1.4;
        if k > perigo {
            (perigo, b.medo_de) = (k, onde_h);
        }
    }
    // e gente correndo para cima dele, mesmo sem querer mal
    if pressa > 4.0 && b.apego < 0.3 && d < 3.0 {
        let k = 0.60 * (1.0 - d / 4.5);
        if k > perigo {
            (perigo, b.medo_de) = (k, onde_h);
        }
    }
    // quem não gosta de companhia tem um limite, e comendo o limite é maior
    let sozinho = b.jeito.grude < 0.35;
    let limite = if matches!(b.acao, Acao::Come(_)) { 0.62 } else { 0.48 };
    let intruso = outros.iter().filter(|o| sozinho && o.0 != eu && !o.2 && o.1.distance(p) < limite).map(|o| o.1).next();
    // brinca com quem estiver acordado e perto; o convite de quem acabou de pular vem antes
    // brincar do lado do fogo ninguém proíbe; quem já se queimou é que não quer
    let acordado = |x: Entity| outros.iter().any(|o| o.0 == x && !o.2 && (b.receio < 0.25 || rente(o.1) < 0.3));
    let parceiro = b.convite.take().filter(|x| acordado(*x)).map(|x| (x, true)).or_else(|| {
        let perto = outros.iter().filter(|o| b.folego <= 0.0 && o.0 != eu && acordado(o.0) && o.1.distance(p) < 4.0).min_by(|x, y| x.1.distance(p).total_cmp(&y.1.distance(p)));
        perto.map(|o| (o.0, false))
    });
    let parceiro = match b.acao {
        Acao::Brinca(x) if b.fase < FUGIDA && acordado(x) => Some((x, true)),
        _ => parceiro,
    };
    // novidade: o que quebrou agora há pouco, e uma pessoa parada
    let gente = (b.apego > -0.15 && h_livre && pressa < 0.5).then_some((onde_h.with_y(0.0), 0.0));
    let novidade = a.novidades.iter().copied().chain(gente).filter(|x| b.enjoa <= 0.0 && x.0.distance(p) < e.visao && !quente(x.0)).map(|x| (x.0, (1.0 - x.1 / 20.0) / (1.0 + 0.10 * x.0.distance(p)))).max_by(|x, y| x.1.total_cmp(&y.1));
    // dorme encostado em quem já dorme; sozinho, perto de um fogareiro, na distância em que o calor é bom
    let ninho = outros.iter().filter(|o| !sozinho && o.0 != eu && o.2 && o.1.distance(p) < e.visao).min_by(|x, y| x.1.distance(p).total_cmp(&y.1.distance(p))).map(|o| o.1 + (p - o.1).with_y(0.0).normalize_or(Vec3::X) * 0.36).or_else(|| {
        let f = fornos.0.iter().min_by(|x, y| x.pos.distance(p).total_cmp(&y.pos.distance(p)))?;
        let f = f.pos.with_y(0.0);
        Some(f + (p - f).with_y(0.0).normalize_or(Vec3::Z) * (1.7 + 0.9 * b.receio))
    });
    let (g, r) = (b.sorte() * std::f32::consts::TAU, 1.0 + 2.5 * b.sorte());
    // passeia puxado para onde está o bando
    let mut passeio = p.lerp(bando, if so { 0.8 } else { 0.25 + 0.5 * b.jeito.grude }) + Vec3::new(g.sin(), 0.0, g.cos()) * if so { 0.5 } else { r };
    // e continua o passeio que já começou
    if let Acao::Passeia(x) = b.acao {
        if x.distance(p) > 0.45 && x != Vec3::ZERO || b.sorte() < 0.6 {
            passeio = x;
        }
    }
    Percebe { comida, sujo, pelo: m.total() / m.cabe(), perigo, em_chamas: m.arde, dono: (dono || b.jeito.grude > 0.8 && b.apego > 0.15 && d < 7.0).then_some(d), ninho, passeio, intruso, parceiro, novidade, so, sorte: b.sorte() }
}

/// As línguas todas de uma vez: tira de um lugar, põe na garganta de outro.
fn lambe(mut linguas: ResMut<Linguas>, mut chao: ResMut<Chao>, mut corpos: Query<(&mut Materia, Option<&mut Vivo>, Option<&mut Bicho>, Has<Heroi>, Has<Inimigo>)>, mut fato: MessageWriter<Fato>, mut vistos: Local<Vec<(Entity, Entity)>>, tempo: Res<Time>) {
    for (quem, alvo, litros) in linguas.0.drain(..) {
        let mut m = [0.0; N];
        match alvo {
            Alvo::Chao(p) => {
                let v = chao.perto(p, 0.16);
                for &i in &v {
                    let sai = tira(&mut chao.cel[i].cobre, litros / v.len() as f32);
                    m.iter_mut().zip(sai).for_each(|(a, b)| *a += b);
                }
            }
            Alvo::Corpo(e) => {
                let Ok((mut c, _, _, heroi, inimigo)) = corpos.get_mut(e) else { continue };
                m = tira(&mut c.cobre, litros);
                if (heroi || inimigo) && !vistos.contains(&(quem, e)) {
                    vistos.push((quem, e));
                    fato.write(Fato(format!("lambeu:{}", if heroi { "heroi" } else { "idolo" })));
                }
                if heroi {
                    if let Ok((_, _, Some(mut b), ..)) = corpos.get_mut(quem) {
                        b.apego = (b.apego + 0.02 * tempo.delta_secs()).min(1.0);
                    }
                }
            }
        }
        if let Ok((mut pelo, Some(mut vivo), ..)) = corpos.get_mut(quem) {
            vivo.lambeu(&mut pelo, &m);
        }
    }
}

/// Pelo cresce de volta, barriga cheia vira filhote, e quem não aguenta mais vira fuligem.
#[allow(clippy::too_many_arguments)]
#[allow(clippy::too_many_arguments)]
fn digere(mut cmd: Commands, tempo: Res<Time>, cat: Res<Bichos>, regras: Res<Regras>, racas: Res<Racas>, naturezas: Res<Naturezas>, mut chao: ResMut<Chao>, mut afago: ResMut<Afago>, mut q: Query<(Entity, &mut Bicho, &Transform, &mut Materia, &mut Vida)>, mut fato: MessageWriter<Fato>, mut puf: MessageWriter<Puf>, mut voz: MessageWriter<Voz>) {
    let dt = tempo.delta_secs();
    let mut quantos = q.iter().count();
    for (eu, mut b, t, mut m, mut v) in &mut q {
        let e = &cat.especies[b.especie];
        if !m.arde && m.resta < 1.0 {
            m.resta = (m.resta + dt / 45.0).min(1.0);
        }
        if b.vazio > 100.0 {
            v.tira(dt * 0.5, Causa::Golpe);
        } else if b.barriga > 0.3 && v.viva() {
            v.atual = (v.atual + dt * 0.25).min(v.cheia);
        }
        if b.fartura > 60.0 && b.tamanho >= 1.0 && quantos < e.bando {
            quantos += 1;
            b.fartura = 0.0;
            b.barriga *= 0.45;
            let s = b.semente + b.sorte() * 31.0;
            nasce(&mut cmd, &cat, &regras, b.especie, t.translation - b.frente * 0.35, s, 0.45, racas.filhote(racas.felugem.len(), &[b.raca], acaso(s)), (&naturezas, naturezas.herda(Some(b.natureza), acaso(s + 0.4))), b.licoes.ensina());
            fato.write(Fato(format!("nasceu:{}", e.id)));
            puf.write(Puf { onde: t.translation - b.frente * 0.3 + Vec3::Y * 0.15, tam: 0.35, quantos: 8 });
            voz.write(Voz { qual: "trina", onde: t.translation, volume: 0.8 });
        }
        if !v.viva() || t.translation.y < -5.0 {
            // a conta fecha: o que ele comeu e o que levava no pelo voltam para o chão
            let mut volta = m.cobre;
            volta[regras.sub("fuligem")] += 0.02 + b.barriga * e.barriga;
            chao.derrama(t.translation, 0.35, &volta);
            fato.write(Fato(format!("virou_fuligem:{}", e.id)));
            if afago.apegado == Some(eu) {
                afago.apegado = None;
                fato.write(Fato(format!("perdeu:{}", e.id)));
            }
            puf.write(Puf { onde: t.translation + Vec3::Y * 0.2, tam: 0.6, quantos: 26 });
            voz.write(Voz { qual: "puf", onde: t.translation, volume: 0.9 });
            cmd.entity(eu).despawn();
        }
    }
}

/// Fuligem que se junta num canto sossegado um dia se mexe. Ninguém sabe por quê, e por isso o bando nunca acaba de vez.
#[allow(clippy::too_many_arguments)]
#[allow(clippy::too_many_arguments)]
fn brota(mut cmd: Commands, tempo: Res<Time>, cat: Res<Bichos>, regras: Res<Regras>, racas: Res<Racas>, naturezas: Res<Naturezas>, semente: Res<Semente>, mut chao: ResMut<Chao>, heroi: Single<&Transform, With<Heroi>>, q: Query<(&Bicho, &Transform)>, mut espera: Local<f32>, mut fato: MessageWriter<Fato>, mut puf: MessageWriter<Puf>) {
    *espera += tempo.delta_secs();
    if *espera < 6.0 {
        return;
    }
    *espera = 0.0;
    for (i, e) in cat.especies.iter().enumerate() {
        let Some(de) = &e.brota_de else { continue };
        if q.iter().filter(|x| x.0.especie == i).count() >= e.bando / 3 {
            continue;
        }
        let s = regras.sub(de);
        let sozinho = |p: Vec3| heroi.translation.distance(p) > 3.0 && !q.iter().any(|x| x.1.translation.distance(p) < 1.5);
        let monte = |k: usize| chao.perto(chao.centro(k), 0.45).iter().map(|&j| chao.cel[j].cobre[s]).sum::<f32>();
        let melhor = (0..chao.cel.len()).filter(|&k| chao.cel[k].cobre[s] > 0.002 && !chao.cel[k].arde && sozinho(chao.centro(k))).max_by(|a, b| chao.cel[*a].cobre[s].total_cmp(&chao.cel[*b].cobre[s]));
        let Some(k) = melhor.filter(|&k| monte(k) > 0.03) else { continue };
        let onde = chao.centro(k);
        let mut falta = 0.02;
        for j in chao.perto(onde, 0.45) {
            let usa = chao.cel[j].cobre[s].min(falta);
            chao.cel[j].cobre[s] -= usa;
            falta -= usa;
        }
        let bando: Vec<usize> = q.iter().filter(|x| x.0.especie == i).map(|x| x.0.raca).collect();
        let sorte = semente.0 + tempo.elapsed_secs() * 0.77;
        nasce(&mut cmd, &cat, &regras, i, onde, sorte, 0.45, racas.filhote(racas.felugem.len(), &bando, acaso(sorte)), (&naturezas, naturezas.herda(None, acaso(sorte + 0.4))), Licoes::default());
        puf.write(Puf { onde: onde + Vec3::Y * 0.1, tam: 0.4, quantos: 12 });
        fato.write(Fato(format!("brotou:{}", e.id)));
    }
}

/// O bando também vira fato, para o roteiro poder perguntar por ele.
fn conta(cat: Res<Bichos>, heroi: Single<&Transform, With<Heroi>>, q: Query<(&Bicho, &Transform)>, mut f: ResMut<Fatos>, mut fato: MessageWriter<Fato>) {
    f.0.insert("agora:bando".into(), q.iter().count() as u32);
    f.0.insert("agora:bando_bebado".into(), q.iter().filter(|b| b.0.bebado > 0.5).count() as u32);
    for (b, _) in q.iter().filter(|x| x.1.translation.distance(heroi.translation) < 4.0) {
        let nome = format!("viu:{}", cat.especies[b.especie].id);
        if f.quantos(&nome) == 0 {
            fato.write(Fato(nome));
            break;
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;
    use crate::natureza::Impulso;

    fn com(coragem: f32) -> Bicho {
        de(Jeito::COMUM.com(Impulso::Coragem, coragem))
    }

    fn de(jeito: Jeito) -> Bicho {
        let mut b = Bicho::novo(0, 1.0, Vec3::Z, 0, jeito);
        (b.barriga, b.sono) = (0.5, 0.0);
        b
    }

    /// O sistema só existe se der para ver: em cada impulso há uma situação em que o alto e o baixo fazem coisas diferentes.
    #[test]
    fn cada_impulso_muda_o_que_ele_faz() {
        let outro = Entity::from_raw_u32(7).unwrap();
        let p = Percebe { sorte: 0.9, passeio: Vec3::NEG_X, ..default() };
        let medo = Percebe { perigo: 0.45, ..p };
        let casos = [
            (Impulso::Coragem, medo),
            (Impulso::Gula, Percebe { comida: Some((Vec3::X, 0.40)), ..p }),
            (Impulso::Grude, Percebe { sujo: Some((outro, 0.36)), ..p }),
            (Impulso::Preguica, Percebe { ninho: Some(Vec3::Z), ..p }),
            (Impulso::Arte, Percebe { parceiro: Some((outro, false)), ..p }),
            (Impulso::Arte, Percebe { novidade: Some((Vec3::Z, 0.8)), ..p }),
        ];
        for (i, p) in casos {
            let faz = |x: f32| {
                let mut b = de(Jeito::COMUM.com(i, x));
                b.sono = 0.52;
                std::mem::discriminant(&b.escolhe(&p))
            };
            assert_ne!(faz(0.9), faz(0.12), "{i:?}");
        }
        // o corajoso não só fica: ele encara
        assert!(matches!(com(0.9).escolhe(&medo), Acao::Bufa(_)));
    }

    /// Ninguém proíbe brincar do lado do fogo. Quem se queimou é que não quer mais, e quem só ouviu falar ainda arrisca.
    #[test]
    fn queimado_nao_brinca_do_lado_do_fogo() {
        let (eu, outro) = (Entity::from_raw_u32(1).unwrap(), Entity::from_raw_u32(2).unwrap());
        let cat = Bichos::carrega();
        let (r, fornos) = (Regras::carrega(), Fornos::default());
        let e = &cat.especies[0];
        let arredores = Arredores { fogos: vec![(Vec3::X, 0.35)], ..default() };
        let outros = [(eu, Vec3::ZERO, false), (outro, Vec3::X * 0.7, false)];
        let m = Materia::viva(r.material(&e.material), e.casca, e.area);
        let mut b = de(Jeito::COMUM.com(Impulso::Arte, 0.9));
        b.folego = 0.0;
        let quer = |b: &mut Bicho| olha(eu, b, Vec3::ZERO, e, &r.vetor(&e.gosta), &m, &arredores, &fornos, &outros, false, true, Vec3::X * 50.0, 0.0).parceiro.is_some();
        assert!(quer(&mut b));
        b.licoes.nota(FOGO, 1.0);
        b.licoes.sente(-1.0, taxa_da_dor(b.jeito.coragem));
        b.receio = b.licoes.medo(FOGO);
        assert!(!quer(&mut b));
    }

    /// Pulo de quem não gosta de brincar morre ali; entre dois arteiros, vira briga de mentira. Nos dois casos acaba.
    #[test]
    fn brincadeira_so_pega_em_quem_quer() {
        let p = Percebe { sorte: 0.9, parceiro: Some((Entity::from_raw_u32(7).unwrap(), true)), ..default() };
        let aceita = |arte: f32| matches!(de(Jeito::COMUM.com(Impulso::Arte, arte)).escolhe(&p), Acao::Brinca(_));
        assert!(aceita(0.9) && aceita(0.5) && !aceita(0.12));
        // com sono, nem o arteiro
        let mut b = de(Jeito::COMUM.com(Impulso::Arte, 0.9));
        b.sono = 0.9;
        assert!(!matches!(b.escolhe(&p), Acao::Brinca(_)));
    }

    #[test]
    fn a_vontade_mais_forte_ganha() {
        let mancha = Percebe { comida: Some((Vec3::X, 0.4)), sorte: 0.9, ninho: Some(Vec3::Z), ..default() };
        let mut b = com(0.5);
        b.barriga = 0.1;
        assert_eq!(b.escolhe(&mancha), Acao::Come(Vec3::X));
        // de barriga cheia e com sono, a mesma mancha não interessa
        (b.barriga, b.sono) = (0.95, 0.9);
        assert_eq!(b.escolhe(&mancha), Acao::Dorme(Vec3::Z));
        // dormiu, passou o sono, a fome voltou: acorda
        (b.acao, b.barriga, b.sono) = (Acao::Dorme(Vec3::Z), 0.0, 0.0);
        assert_eq!(b.escolhe(&mancha), Acao::Come(Vec3::X));
    }

    #[test]
    fn o_mesmo_susto_cada_um_leva_de_um_jeito() {
        let p = Percebe { perigo: 0.45, sorte: 0.9, ..default() };
        assert_eq!(com(0.1).escolhe(&p), Acao::Foge);
        assert_ne!(com(0.9).escolhe(&p), Acao::Foge);
        // bebida dá coragem até no medroso, mas não quando é ele que está pegando fogo
        let mut b = com(0.1);
        b.bebado = 0.9;
        assert_ne!(b.escolhe(&p), Acao::Foge);
        assert_eq!(b.escolhe(&Percebe { em_chamas: true, ..p }), Acao::Foge);
    }

    /// Nome errado no JSON só apareceria como bicho que não come. E o templo precisa dar comida para o bando que mora nele.
    #[test]
    fn o_templo_sustenta_o_bando() {
        let (r, b) = (Regras::carrega(), Bichos::carrega());
        for (id, ..) in &b.no_templo {
            assert!(b.especies.iter().any(|e| e.id == *id), "não existe o bicho {id}");
        }
        for e in &b.especies {
            r.material(&e.material);
            (r.vetor(&e.gosta), r.vetor(&e.alimenta), r.sub(e.brota_de.as_deref().unwrap_or("agua")));
            assert!(e.passo < e.trote && e.trote < e.corrida);
        }
        let fogareiros = Fornos::do_mapa(&crate::mapa::Mapa::carrega()).0.len() as f32;
        let gasta: f32 = b.no_templo.iter().map(|(id, ..)| b.especies.iter().find(|e| e.id == *id).unwrap().gasta).sum();
        assert!(fogareiros * Fornos::FUMA > gasta, "{} < {gasta}", fogareiros * Fornos::FUMA);
    }
}
