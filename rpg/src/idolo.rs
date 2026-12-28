//! O Ídolo: uma imagem de VULKAR que os fiéis montaram com sucata da frota. Não é o Eco, e o jogo não diz por que ela anda.
//! A de AURETH (os velhos de Ossara dizem DURAM) é sal e pedra: o que ela quebra no chão fica cortando, e da primeira vez ela não cai.
//! A de SYLTH é vidro negro: onde há luz, cada golpe dela fica parado no ar e acontece de novo (`repetido.rs`), ela bate onde você ainda vai
//! estar, e uma vez na vida volta uns segundos atrás.
//! A de NHEVAR não tem rosto: some, leva junto um pedaço do chão, e volta pelas suas costas (`deslembrado.rs`).
//! A de ELYNDRA é a mesma ideia noutra matéria: madeira viva, com raiz. Sara molhada, pega fogo seca, e bate no chão para o chão bater em você.
use bevy::gltf::GltfMaterialName;
use bevy::prelude::*;

use crate::andar::Povo;
use crate::boneco::{Animador, Corpo};
use crate::camera::{suave, CameraJogo};
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fisica::{Andador, Camada, Movimento};
use crate::heroi::{AcaoHeroi, Heroi, Recebeu};
use crate::impacto::Impacto;
use crate::inimigo::{bate_no_heroi, Especies, Inimigo};
use crate::luta::{curva, Ataque, Postura};
use crate::raiz::PedeBroto;
use crate::ser::{Ser, Veste};
use crate::verde::{Verde, CASCA, FOLHAS, MIOLO};
use crate::som::Voz;
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::Presenca;
use crate::fatos::Fato;
use crate::guardiao::Cresce;
use crate::deslembrado::{Abre, Engana};
use crate::lume::Claro;
use crate::repetido::{Deixa, Reprisa};
use crate::partida::{self, curto, v3};
use crate::rastro::Faiscas;
use crate::vida::Vida;

#[derive(Clone, Copy, PartialEq, Debug)]
enum Estado {
    Espera,
    Persegue,
    /// golpe de martelo: 0 = de cima, 1 = giro
    Bate { qual: usize, t: f32, valeu: bool },
    Descansa { t: f32 },
    /// `dura`: apanhar em sequência prende cada vez menos
    Treme { t: f32, dura: f32 },
    /// a postura quebrou: de joelhos até ela voltar
    Aberto { t: f32 },
    /// não está em lugar nenhum
    Some { t: f32 },
    /// ia cair, e não caiu
    Fica { t: f32 },
    Cai { t: f32 },
}

struct Batida {
    anim: &'static str,
    vel: f32,
    ativo: (f32, f32),
    fim: f32,
    alcance: f32,
    /// abertura do golpe: 1 = só na frente, -1 = em volta
    cone: f32,
    dano: f32,
    forte: bool,
}

const VIDA: f32 = 300.0;
const TAM: f32 = 1.28;

/// A terceira é no chão, e cada povo tem a sua: de Elyndra saem `Broca`s até você; de Aureth, um anel de `Sal` em volta dela;
/// de Sylth, três golpes parados no ar por onde você ia passar.
const BATIDAS: [Batida; 3] = [
    Batida { anim: "pesado", vel: 0.85, ativo: (0.98, 1.22), fim: 2.0, alcance: 2.9, cone: 0.55, dano: 24.0, forte: true },
    Batida { anim: "giro", vel: 0.85, ativo: (0.80, 1.10), fim: 1.85, alcance: 2.7, cone: -0.1, dano: 16.0, forte: false },
    Batida { anim: "pesado", vel: 0.95, ativo: (0.88, 1.08), fim: 1.9, alcance: 2.4, cone: 0.55, dano: 18.0, forte: false },
];

/// `Veste` da imagem de Elyndra: as mesmas peças, de madeira.
pub const ELYNDRA: u32 = 1 << 25;

/// A de Aureth: as mesmas peças, de sal e bronze verde.
pub const AURETH: u32 = ELYNDRA + 1;
/// Um Guardião de Sal (`guardiao.rs`): corpo de gente, cor de pedra.
pub const DE_SAL: u32 = ELYNDRA + 2;
/// A de Sylth: vidro negro e prata.
pub const SYLTH: u32 = ELYNDRA + 3;
/// Um Repetido (`repetido.rs`): corpo de gente, todo de vidro.
pub const DE_VIDRO: u32 = ELYNDRA + 4;
/// A de Nhevar: ferro sem cor e osso.
pub const NHEVAR: u32 = ELYNDRA + 5;
/// Um Desviante (`desviante.rs`): estátua de Aureon.
pub const DE_MARMORE: u32 = ELYNDRA + 8;
/// Um Forjado (`forjado.rs`).
pub const DE_FERRO: u32 = ELYNDRA + 7;
/// Duelista de corda e Peregrino (`mudados.rs`).
pub const DE_CORDA: u32 = ELYNDRA + 9;
pub const PEREGRINO: u32 = ELYNDRA + 10;
/// Um Deslembrado (`deslembrado.rs`): o que sobrou de alguém, em pó.
pub const DE_PO: u32 = ELYNDRA + 6;

pub fn cor(veste: u32, material: &str) -> Option<Color> {
    let h = match (veste, material) {
        (ELYNDRA, "bronze" | "casco") => "7e5638",
        (ELYNDRA, "ferro" | "placa") => "5a4430",
        (ELYNDRA, "costela" | "aco") => "b08a5c",
        (ELYNDRA, "corda" | "latao") => "6b8f3c",
        (ELYNDRA, "brasa") => "c8e070",
        (AURETH, "bronze" | "latao") => "5a8c80",
        (AURETH, "casco" | "placa") => "a2947c",
        (AURETH, "ferro") => "80705e",
        (AURETH, "costela" | "aco" | "cera") => "ccbc9c",
        (AURETH, "corda" | "promessa") => "b08a5c",
        (AURETH, "brasa") => "f7e0a0",
        (DE_SAL, "maos" | "cabeca" | "cabelo") => "a2947c",
        (DE_SAL, "sarja" | "malha") => "80705e",
        (DE_SAL, "couro" | "couro_escuro") => "a2947c",
        (DE_SAL, _) => "ccbc9c",
        (SYLTH, "bronze" | "latao") => "a4b4bc",
        (SYLTH, "casco" | "placa") => "2c3c54",
        (SYLTH, "ferro") => "1c222c",
        (SYLTH, "costela" | "aco" | "cera") => "4a7c8c",
        (SYLTH, "corda" | "promessa") => "66707c",
        (SYLTH, "brasa") => "d6e6da",
        (DE_VIDRO, "maos" | "cabeca" | "cabelo") => "2c3c54",
        (DE_VIDRO, "sarja" | "malha") => "1c222c",
        (DE_VIDRO, "couro" | "couro_escuro") => "2a2a34",
        (DE_VIDRO, _) => "34687c",
        (NHEVAR, "bronze" | "latao") => "5a5a60",
        (NHEVAR, "casco" | "placa") => "2e2e32",
        (NHEVAR, "ferro") => "1e1e22",
        (NHEVAR, "costela" | "aco") => "acaca8",
        (NHEVAR, "corda" | "cera" | "promessa") => "424248",
        (NHEVAR, "brasa") => "dededa",
        (DE_MARMORE, "maos" | "borracha" | "malha") => "ccc4b0",
        (DE_MARMORE, "couro" | "couro_escuro") => "a89c8a",
        (DE_MARMORE, _) => "f0ecd8",
        (DE_FERRO, "maos" | "borracha" | "malha") => "3e2c4e",
        (DE_FERRO, _) => "5a4462",
        (DE_CORDA, "maos" | "borracha" | "cabeca") => "8fb4c4",
        (DE_CORDA, "couro" | "couro_escuro") => "5a7a9e",
        (DE_CORDA, "malha") => "5a7a9e",
        (DE_CORDA, _) => "d6e6da",
        (PEREGRINO, "maos") => "8fb4c4",
        (PEREGRINO, _) => "2c3c54",
        (DE_PO, "maos") => "90908f",
        (DE_PO, "sarja" | "couro" | "couro_escuro") => "424248",
        (DE_PO, _) => "74747a",
        _ => return None,
    };
    Some(Color::from(Srgba::hex(h).unwrap()))
}

/// Uma raiz que vai brotar do chão aqui: primeiro a terra racha, depois ela sai.
#[derive(Component)]
pub struct Broca {
    t: f32,
    dono: Entity,
    valeu: bool,
    ponta: Entity,
}

/// (quando sai, quando volta, quando some)
const BROCA: (f32, f32, f32) = (0.62, 1.15, 1.50);

#[derive(Resource)]
struct Formas {
    mat: Handle<Ser>,
    racha: Handle<Mesh>,
    ponta: Handle<Mesh>,
}

#[derive(Component)]
pub struct Idolo {
    estado: Estado,
    frente: Vec3,
    casa: Vec3,
    conta: usize,
    /// qual dos rostos do arquivo é o dele: cada imagem foi montada por gente diferente
    rosto: usize,
    /// a posição dela em `Povo::imagens`
    qual: usize,
    tamanho: f32,
    /// é ela que guarda a descida
    pub guarda: bool,
    /// de quem é a imagem, como em `andar::Imagem`
    pub deusa: usize,
    /// segundos até poder bater no chão de novo
    folga: f32,
    /// já chamou ajuda
    chamou: bool,
    /// já ficou de pé quando devia ter caído, ou já voltou no tempo
    segurou: bool,
    /// por onde ela passou nos últimos segundos: (há quanto tempo, onde)
    rastro: std::collections::VecDeque<(f32, Vec3)>,
}

/// O que acende nele: a fornalha do peito, os olhos e a boca da marreta.
#[derive(Component)]
struct Fornalha {
    /// (malha, brilho de origem): o brilho só aparece quando o material já é o dos seres
    brasas: Vec<(Entity, Option<LinearRgba>)>,
    luz: Entity,
    forca: f32,
    /// a força que os materiais mostram agora
    dita: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, (povoa, formas)).add_systems(Update, broca.in_set(Fase::Agir).in_set(Especies).after(pensa).before(Movimento)).add_systems(Update, (acende, enfeita, brilha).chain().in_set(Fase::Mostrar)).add_systems(Update, (pensa, anima).chain().in_set(Fase::Agir).in_set(Especies).after(AcaoHeroi).before(Movimento));
}

/// As imagens deste andar, de pé e à espera.
pub fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>) {
    refaz(&mut cmd, &regras, &povo, &[]);
}

/// Põe todas no lugar. As que estão em `de` voltam como estavam.
pub fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, de: &[partida::Idolo]) {
    for (qual, x) in povo.imagens.iter().enumerate() {
        let s = de.iter().find(|s| s.qual == qual);
        let caiu = s.and_then(|s| s.caiu);
        let frente = s.map_or(Vec3::Z, |s| Vec3::from(s.frente)).normalize_or(Vec3::Z);
        let k = x.tamanho;
        // a pequena é mais leve em tudo: cai antes e perde o equilíbrio antes
        let mut v = Vida::nova((VIDA * k * k).round());
        v.atual = v.cheia * if caiu.is_some() { 0.0 } else { s.map_or(1.0, |s| s.vida.clamp(0.01, 1.0)) };
        let materia = match x.deusa {
            1 => Materia::nova(r.material("madeira_viva"), 14.0, 2.5),
            2 => Materia::nova(r.material("sal"), 24.0, 2.0),
            3 => Materia::nova(r.material("obsidiana"), 22.0, 2.0),
            4 => Materia::nova(r.material("poeira"), 20.0, 2.0),
            _ => Materia::idolo(r),
        };
        let (id, nome) = [("idolo", "Imagem de Vulkar"), ("elyndra", "Imagem de Elyndra"), ("aureth", "Imagem de Aureth"), ("sylth", "Imagem de Sylth"), ("nhevar", "Imagem de Nhevar")][x.deusa.min(4)];
        let mut ini = Inimigo::novo(id, if k < 0.8 { "Imagem miúda" } else { nome }, 0.6 * k, 2.35 * k, Postura::nova(110.0 * k * k, 4.5));
        ini.refaz(caiu.is_some());
        let mut a = Andador::novo(0.6 * k, 2.4 * k, Camada::Corpo);
        a.fantasma = caiu.is_some();
        let e = cmd.spawn((
            ini,
            Idolo { estado: caiu.map_or(Estado::Espera, |t| Estado::Cai { t: t.max(1.0) }), frente, casa: x.onde, conta: 0, rosto: x.rosto, qual, tamanho: k, guarda: x.guarda, deusa: x.deusa, folga: 0.4, chamou: s.is_some_and(|s| s.vida < 0.5), segurou: s.is_some_and(|s| s.segurou), rastro: default() },
            Corpo { arquivo: "idolo.glb", escala: TAM * k },
            Transform::from_translation(s.map_or(x.onde, |s| s.onde.into())).with_rotation(Quat::from_rotation_y(frente.x.atan2(frente.z))),
            Visibility::default(),
            (v, s.map_or(materia.clone(), |s| s.corpo.em(r, materia)), Presenca { raio: 0.6 * k, meio: 1.1 * k, no_chao: true }, a),
        )).id();
        if x.deusa > 0 {
            cmd.entity(e).insert(Veste([ELYNDRA, AURETH, SYLTH, NHEVAR][x.deusa.min(4) - 1]));
        }
    }
}

impl Idolo {
    pub fn guarda(&self, r: &Regras, ini: &Inimigo, t: &Transform, v: &Vida, m: &Materia) -> partida::Idolo {
        let caiu = if let Estado::Cai { t } = self.estado { Some(curto(t)) } else { None };
        // no meio da briga, ele volta para o lugar dele: ninguém abre a partida debaixo de uma marreta
        let onde = if ini.cacando() { self.casa } else { t.translation };
        partida::Idolo { qual: self.qual, onde: v3(onde), frente: v3(self.frente), vida: curto(v.fracao()), caiu, segurou: self.segurou, corpo: partida::Corpo::de(r, m) }
    }
}

type Corpos<'a> = (Entity, &'a mut Idolo, &'a mut Inimigo, &'a mut Transform, &'a mut Andador, &'a mut Vida, &'a mut Materia, Option<&'a Animador>, &'a mut Visibility);

#[allow(clippy::too_many_arguments)]
fn pensa(mut cmd: Commands, tempo: Res<Time>, (regras, formas, mut pede, mut cresce, mut fato): (Res<Regras>, Res<Formas>, MessageWriter<PedeBroto>, MessageWriter<Cresce>, MessageWriter<Fato>), (claro, mut deixa, mut reprisa, mut ia, mut abre, mut engana): (Res<Claro>, MessageWriter<Deixa>, MessageWriter<Reprisa>, Local<(Vec3, Vec3)>, MessageWriter<Abre>, MessageWriter<Engana>), mut faiscas: MessageWriter<Faiscas>, mut pancadas: MessageWriter<Pancada>, mut impactos: MessageWriter<Impacto>, mut voz: MessageWriter<Voz>, mut cam: Single<&mut CameraJogo>, mapa: Res<Mapa>, heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Inimigo>>, mut q: Query<Corpos>) {
    let dt = tempo.delta_secs();
    let agua = regras.sub("agua");
    let (mut h, ht, mut hv) = heroi.into_inner();
    // para onde ele está indo, de verdade: o que andou, não o que apertou
    let foi = ((ht.translation - ia.0) / dt.max(1e-4)).with_y(0.0);
    let vel = if foi.length() < 14.0 { ia.1.lerp(foi, suave(12.0, dt)) } else { Vec3::ZERO };
    *ia = (ht.translation, vel);
    for (eu, mut i, mut ini, mut t, mut a, mut v, m, anim, mut vis) in &mut q {
        // menor é mais ligeira, alcança menos e dói menos
        let k = i.tamanho;
        let passo = k.powf(-0.7);
        let dt = if matches!(i.estado, Estado::Bate { .. }) { dt * pressa(k) } else { dt };
        // não importa se foi lâmina, fogo ou água fria: sem vida, cai
        if !v.viva() && ini.vivo() && i.deusa == 2 && i.guarda && !i.segurou {
            // gerações pediram a mesma coisa a ela: que alguém ficasse
            i.segurou = true;
            v.atual = v.cheia * 0.35;
            ini.refaz(false);
            i.estado = Estado::Fica { t: 0.0 };
            i.folga = 1.0;
            fato.write(Fato("segurou:aureth".into()));
            voz.write(Voz { qual: "barro", onde: t.translation, volume: 1.4 });
            faiscas.write(Faiscas { onde: t.translation + Vec3::Y * 1.4, dir: Vec3::Y * 0.8, quantas: 60, forca: 5.0, brasa: 0.0 });
        }
        if i.deusa == 3 && ini.vivo() {
            i.rastro.iter_mut().for_each(|r| r.0 += dt);
            if i.rastro.back().is_none_or(|r| r.0 > 0.25) {
                i.rastro.push_back((0.0, t.translation));
            }
            while i.rastro.front().is_some_and(|r| r.0 > 4.0) {
                i.rastro.pop_front();
            }
            if i.guarda && !i.segurou && v.fracao() < 0.5 {
                // volta para onde estava, um pouco mais inteira, e os últimos golpes acontecem todos de novo
                i.segurou = true;
                let de = t.translation;
                t.translation = mapa.resolve(i.rastro.front().map_or(i.casa, |r| r.1), 0.5);
                v.atual = v.cheia * 0.62;
                ini.refaz(false);
                i.estado = Estado::Fica { t: 0.0 };
                i.folga = 2.5;
                reprisa.write(Reprisa(eu));
                fato.write(Fato("voltou:sylth".into()));
                for onde in [de, t.translation] {
                    voz.write(Voz { qual: "vidro", onde, volume: 1.2 });
                    faiscas.write(Faiscas { onde: onde + Vec3::Y * 1.4, dir: Vec3::Y * 0.8, quantas: 30, forca: 5.0, brasa: 0.0 });
                }
            }
        }
        if i.deusa == 4 && i.guarda && ini.vivo() && !i.segurou && v.fracao() < 0.5 {
            // agora são três. As outras duas não pesam, e não fazem sombra
            i.segurou = true;
            i.estado = Estado::Some { t: 0.0 };
            let lado = h.frente.cross(Vec3::Y);
            for x in [-1.0, 1.0] {
                engana.write(Engana { onde: ht.translation + lado * x * 3.4 + h.frente * 0.6, escala: TAM * i.tamanho });
            }
            fato.write(Fato("enganou:nhevar".into()));
        }
        if !v.viva() && ini.vivo() {
            i.estado = Estado::Cai { t: 0.0 };
            ini.caiu = true;
            a.fantasma = true;
        }
        if let Some(l) = ini.levou.take().filter(|_| ini.vivo()) {
            if l.quebrou {
                i.estado = Estado::Aberto { t: 0.0 };
            } else if !ini.aberto() && !matches!(i.estado, Estado::Fica { .. } | Estado::Some { .. }) && (l.forte || !matches!(i.estado, Estado::Bate { .. })) {
                // golpe fraco não interrompe a martelada: dá motivo para esquivar, aparar ou bater forte
                let k = ini.abala();
                if k > 0.0 {
                    i.estado = Estado::Treme { t: 0.0, dura: 0.45 * k };
                }
            }
        }
        let d = (ht.translation - t.translation).with_y(0.0);
        let dist = d.length();
        let dir = d.normalize_or(i.frente);
        let verde = i.deusa == 1;
        i.folga -= dt;
        if verde && ini.vivo() {
            // madeira molhada cresce; ardendo, não
            if !m.arde {
                v.atual = (v.atual + 7.0 * (m.cobre[agua] / m.cabe()).min(1.0) * dt).min(v.cheia);
            }
            if i.guarda && !i.chamou && v.fracao() < 0.5 {
                i.chamou = true;
                pede.write(PedeBroto { onde: t.translation, quantos: 3 });
                voz.write(Voz { qual: "madeira", onde: t.translation, volume: 1.2 });
            }
        }
        // a miúda dos altares deixa rezar em paz: só acorda com quem chega em cima
        let desperta = if i.deusa > 0 && !i.guarda { 3.0 } else { 9.0 };
        let mut anda = Vec3::ZERO;
        let mut mira = 0.0;
        let mut olhar = dir;
        let vivo = hv.viva();
        ini.aviso = None;
        match i.estado {
            Estado::Espera => {
                if (dist < desperta || v.fracao() < 0.99 && dist < 9.0) && vivo && mapa.passa(t.translation, ht.translation, 0.0) {
                    i.estado = Estado::Persegue;
                }
            }
            Estado::Persegue => {
                mira = 5.0;
                if !vivo || dist > 15.0 {
                    let volta = (i.casa - t.translation).with_y(0.0);
                    anda = mapa.rumo(t.translation, i.casa).clamp_length_max(1.3);
                    if volta.length() < 0.3 {
                        i.estado = Estado::Espera;
                    }
                } else if i.deusa == 4 && dist < 7.0 && i.folga <= 0.0 && mapa.passa(t.translation, ht.translation, 0.0) {
                    i.folga = if i.guarda { 6.5 } else { 9.0 };
                    i.estado = Estado::Some { t: 0.0 };
                } else if (verde && dist < 7.5 || i.deusa == 2 && dist < 3.6 || i.deusa == 3 && dist < 8.0 && claro.em(ht.translation, &mapa)) && i.folga <= 0.0 && mapa.passa(t.translation, ht.translation, 0.0) {
                    i.folga = if i.deusa == 2 { 7.5 } else { 5.5 };
                    i.estado = Estado::Bate { qual: 2, t: 0.0, valeu: false };
                } else if dist < 0.4 + 1.9 * k && mapa.passa(t.translation, ht.translation, 0.0) {
                    let qual = i.conta % 3 % 2;
                    i.conta += 1;
                    i.estado = Estado::Bate { qual, t: 0.0, valeu: false };
                } else {
                    let rumo = mapa.rumo(t.translation, ht.translation).normalize_or(dir);
                    anda = rumo * 1.75 * passo;
                    olhar = rumo;
                }
            }
            Estado::Bate { qual, t: tb, mut valeu } => {
                let b = &BATIDAS[qual];
                let tb = tb + dt;
                if tb < b.ativo.0 * 0.75 {
                    mira = 3.0;
                    anda = dir * if qual < 2 && dist > 0.3 + 1.4 * k { 0.9 } else { 0.0 };
                }
                if !valeu && tb < b.ativo.1 {
                    ini.aviso = Some(b.ativo.0 - tb);
                }
                let mut aparado = false;
                if !valeu && tb > b.ativo.0 && tb < b.ativo.1 && dist < 0.3 + (b.alcance - 0.3) * k && i.frente.dot(dir) > b.cone && vivo {
                    valeu = true;
                    let golpe = Ataque { dano: b.dano * (0.4 + 0.6 * k), dir, de: t.translation, forte: b.forte };
                    aparado = bate_no_heroi(&mut h, &mut hv, &golpe, eu, ht.translation - dir * 0.45 + Vec3::Y * 1.3, &mut impactos) == Recebeu::Aparou;
                }
                if qual == 2 && i.deusa == 2 && tb - dt < b.ativo.0 && tb >= b.ativo.0 {
                    // um anel em volta dela, com duas saídas. Quem recua sai; quem insiste fica preso com ela
                    let g0 = i.frente.x.atan2(i.frente.z) + 0.35;
                    for j in (0..10).filter(|j| j % 5 != 4) {
                        let g = g0 + j as f32 / 10.0 * std::f32::consts::TAU;
                        cresce.write(Cresce { onde: t.translation + Vec3::new(g.sin(), 0.0, g.cos()) * (1.2 + 1.7 * k), raio: 0.62, dono: eu, atraso: 0.03 * j as f32, dura: 8.0 });
                    }
                }
                if i.deusa == 3 && qual < 2 && tb - dt < b.ativo.1 && tb >= b.ativo.1 && claro.em(t.translation, &mapa) {
                    deixa.write(Deixa { dono: eu, frente: i.frente, alcance: 0.3 + (b.alcance - 0.3) * k, cone: b.cone, dano: b.dano * (0.4 + 0.6 * k) * 0.8, forte: b.forte, em: 1.4, onde: None });
                }
                if qual == 2 && i.deusa == 3 && tb - dt < b.ativo.0 && tb >= b.ativo.0 {
                    // onde você vai estar, se continuar assim. Quem muda de ideia escapa
                    let anda = vel.length() > 1.0;
                    for j in 0..if anda { 3 } else { 1 } {
                        let em = 0.75 + 0.30 * j as f32;
                        let onde = mapa.resolve(ht.translation + vel.clamp_length_max(5.5) * em, 0.3).with_y(0.0);
                        if claro.em(onde, &mapa) {
                            deixa.write(Deixa { dono: eu, frente: if anda { -vel.normalize() } else { dir }, alcance: 1.45, cone: -1.1, dano: 13.0 * (0.4 + 0.6 * k), forte: false, em, onde: Some(onde) });
                        }
                    }
                }
                if qual == 2 && verde && tb - dt < b.ativo.0 && tb >= b.ativo.0 {
                    // uma fila de raízes que anda até onde você está agora: quem sai do lugar, escapa
                    let ate = dist.clamp(2.2, 7.5);
                    let n = (ate / 1.15).ceil() as usize;
                    for j in 1..=n {
                        let onde = mapa.resolve(t.translation + dir * ate * j as f32 / n as f32, 0.2).with_y(0.0);
                        let peca = |m: &Handle<Mesh>| (Mesh3d(m.clone()), MeshMaterial3d(formas.mat.clone()), Transform::from_scale(Vec3::splat(0.01)));
                        let ponta = cmd.spawn((peca(&formas.ponta), Visibility::Hidden)).id();
                        cmd.spawn((Broca { t: -0.09 * j as f32, dono: eu, valeu: false, ponta }, Transform::from_translation(onde).with_rotation(Quat::from_rotation_y(j as f32 * 2.1)), Visibility::Hidden)).with_child((Mesh3d(formas.racha.clone()), MeshMaterial3d(formas.mat.clone()))).add_child(ponta);
                    }
                }
                if qual != 1 && tb - dt < b.ativo.0 + 0.08 && tb >= b.ativo.0 + 0.08 && !aparado {
                    cam.tremor = cam.tremor.max(0.6 * k);
                    voz.write(Voz { qual: "martelo", onde: t.translation, volume: 1.2 });
                    if i.deusa == 0 {
                        faiscas.write(Faiscas { onde: t.translation + i.frente * 1.9 * k + Vec3::Y * 0.1, dir: Vec3::Y * 0.9, quantas: 34, forca: 6.0, brasa: 0.5 });
                    }
                    if i.deusa == 2 && qual == 0 {
                        // o golpe acaba, o sal não
                        cresce.write(Cresce { onde: t.translation + i.frente * 2.0 * k, raio: 0.8 * k.max(0.7), dono: eu, atraso: 0.0, dura: 6.0 });
                    }
                    pancadas.write(Pancada { onde: t.translation + i.frente * 1.9 * k + Vec3::Y * 0.2, raio: 1.7 * k, impulso: i.frente * 5.0 + Vec3::Y * 4.0, de: eu });
                }
                i.estado = if tb > b.fim { Estado::Descansa { t: 0.0 } } else { Estado::Bate { qual, t: tb, valeu } };
                if aparado {
                    // a própria força volta para ele
                    ini.empurra = -dir * 3.5;
                    let quebrou = ini.aparado(38.0, eu, t.translation, &mut impactos);
                    i.estado = if quebrou { Estado::Aberto { t: 0.0 } } else { Estado::Treme { t: 0.0, dura: 1.0 } };
                }
            }
            Estado::Descansa { t: td } => {
                mira = 2.0;
                i.estado = if td + dt > 0.9 { Estado::Persegue } else { Estado::Descansa { t: td + dt } };
            }
            Estado::Treme { t: tt, dura } => i.estado = if tt + dt > dura { Estado::Persegue } else { Estado::Treme { t: tt + dt, dura } },
            Estado::Aberto { t: ta } => i.estado = if ini.aberto() { Estado::Aberto { t: ta + dt } } else { Estado::Descansa { t: 0.2 } },
            Estado::Some { t: ts } => {
                let passou = |x: f32| ts <= x && ts + dt > x;
                if passou(0.0) {
                    // o chão de onde ela saiu vai junto. Quem guarda a descida leva também o que está debaixo de você
                    for (onde, raio) in [(t.translation, 1.25 * k), (ht.translation, 0.95)].into_iter().take(1 + i.guarda as usize) {
                        abre.write(Abre { onde: mapa.resolve(onde, 0.2), raio, dono: eu, atraso: 0.0, dura: 4.5 });
                    }
                    voz.write(Voz { qual: "puf", onde: t.translation, volume: 1.0 });
                    faiscas.write(Faiscas { onde: t.translation + Vec3::Y * 1.3, dir: Vec3::Y * 0.5, quantas: 26, forca: 2.6, brasa: 0.0 });
                }
                if passou(0.7) {
                    // o pó sobe antes, onde ela vai aparecer
                    let onde = mapa.resolve(ht.translation - h.frente * 2.3, 0.6);
                    i.rastro = [(0.0, onde)].into();
                    voz.write(Voz { qual: "passo", onde, volume: 1.0 });
                    faiscas.write(Faiscas { onde: onde + Vec3::Y * 0.2, dir: Vec3::Y * 0.8, quantas: 22, forca: 2.2, brasa: 0.0 });
                }
                i.estado = Estado::Some { t: ts + dt };
                if ts + dt > 1.15 {
                    if let Some(r) = i.rastro.pop_back() {
                        t.translation = r.1;
                    }
                    i.frente = (ht.translation - t.translation).with_y(0.0).normalize_or(dir);
                    i.estado = if vivo { Estado::Bate { qual: 0, t: 0.0, valeu: false } } else { Estado::Persegue };
                }
            }
            Estado::Fica { t: tf } => i.estado = if tf > 2.0 { Estado::Persegue } else { Estado::Fica { t: tf + dt } },
            Estado::Cai { t: tc } => {
                i.estado = Estado::Cai { t: tc + dt };
            }
        }
        if i.deusa == 4 {
            let some = matches!(i.estado, Estado::Some { .. });
            (ini.manso, ini.sumido, a.fantasma) = (some, some, some || !ini.vivo());
            vis.set_if_neq(if some { Visibility::Hidden } else { Visibility::Inherited });
        }
        ini.atacando = matches!(i.estado, Estado::Bate { .. });
        ini.caca = !matches!(i.estado, Estado::Espera | Estado::Cai { .. });
        if mira > 0.0 {
            i.frente = i.frente.lerp(olhar, suave(mira, dt)).normalize_or(dir);
        }
        let engrena = if i.estado == Estado::Persegue { anim.map_or(1.0, |x| tranco(x.fase)) } else { 1.0 };
        a.quer = anda * engrena + ini.empurra;
        t.rotation = Quat::from_rotation_y(i.frente.x.atan2(i.frente.z));
    }
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<Ser>>) {
    // a terra rachada: riscos escuros saindo do meio, com um miolo levantado
    let mut racha = Verde::default().bola(Vec3::ZERO, Vec3::new(0.30, 0.07, 0.30), "3a2a1c");
    for i in 0..7 {
        let g = i as f32 * 0.9;
        let r = Vec3::new(g.cos(), 0.0, g.sin());
        racha = racha.cano(&[(r * 0.12 + Vec3::Y * 0.02, 0.05), (r * (0.50 + 0.10 * (i % 3) as f32) + Vec3::Y * 0.01, 0.008)], 4, "f7bd6a");
    }
    let mut ponta = Verde::default();
    for i in 0..4 {
        let g = i as f32 * 1.7 + 0.3;
        let r = Vec3::new(g.cos(), 0.0, g.sin());
        let alto = 1.15 - 0.17 * i as f32;
        ponta = ponta.cano(&[(r * 0.10 - Vec3::Y * 0.1, 0.10), (r * 0.17 + Vec3::Y * alto * 0.55, 0.065), (r * (0.10 + 0.07 * i as f32) + Vec3::Y * alto, 0.004)], 5, if i % 2 == 0 { CASCA } else { MIOLO });
    }
    cmd.insert_resource(Formas { mat: mats.add(crate::ser::pano(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() })), racha: malhas.add(racha.malha()), ponta: malhas.add(ponta.malha()) });
}

/// A raiz avisa, sai, fica um instante e volta. Fura quem está em cima, inclusive de quem é ela: não escolhe.
fn broca(mut cmd: Commands, tempo: Res<Time>, heroi: Single<(&mut Heroi, &Transform, &mut Vida), Without<Broca>>, mut q: Query<(Entity, &mut Broca, &Transform, &mut Visibility)>, mut pontas: Query<(&mut Transform, &mut Visibility), (Without<Broca>, Without<Heroi>)>, mut impactos: MessageWriter<Impacto>, mut pancadas: MessageWriter<Pancada>, mut voz: MessageWriter<Voz>) {
    let (mut h, ht, mut hv) = heroi.into_inner();
    for (e, mut b, t, mut vis) in &mut q {
        let antes = b.t;
        b.t += tempo.delta_secs();
        vis.set_if_neq(if b.t > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
        if antes < BROCA.0 && b.t >= BROCA.0 {
            voz.write(Voz { qual: "madeira", onde: t.translation, volume: 0.6 });
            pancadas.write(Pancada { onde: t.translation, raio: 0.8, impulso: Vec3::Y * 4.0, de: b.dono });
        }
        let d = (ht.translation - t.translation).with_y(0.0);
        if !b.valeu && b.t > BROCA.0 && b.t < BROCA.0 + 0.22 && d.length() < 0.62 && hv.viva() {
            b.valeu = true;
            let golpe = Ataque { dano: 9.0, dir: d.normalize_or(Vec3::Z), de: t.translation, forte: false };
            bate_no_heroi(&mut h, &mut hv, &golpe, b.dono, ht.translation + Vec3::Y * 0.6, &mut impactos);
        }
        if let Ok((mut p, mut v)) = pontas.get_mut(b.ponta) {
            let fora = ((b.t - BROCA.0) / 0.09).clamp(0.0, 1.0) * (1.0 - ((b.t - BROCA.1) / (BROCA.2 - BROCA.1)).clamp(0.0, 1.0));
            v.set_if_neq(if fora > 0.0 { Visibility::Inherited } else { Visibility::Hidden });
            p.scale = Vec3::new(1.0, fora.max(0.01), 1.0);
        }
        if b.t > BROCA.2 {
            cmd.entity(e).despawn();
        }
    }
}

/// O que faz dela ELYNDRA: coroa de galho, sem vela nenhuma, folha nos ombros e seis raízes que ela arrasta.
fn enfeita(mut cmd: Commands, novas: Query<(&Idolo, &Animador), Added<Animador>>, formas: Res<Formas>, mut malhas: ResMut<Assets<Mesh>>) {
    for (i, a) in novas.iter().filter(|x| x.0.deusa > 0) {
        let mut poe = |osso: &str, v: Verde| {
            if let Some((o, t)) = a.prende(osso, Transform::IDENTITY) {
                cmd.spawn((Mesh3d(malhas.add(v.malha())), MeshMaterial3d(formas.mat.clone()), t, ChildOf(o)));
            }
        };
        if i.deusa > 1 {
            match i.deusa {
                2 => aureth(i, &mut poe),
                3 => sylth(i, &mut poe),
                _ => nhevar(i.rosto, &mut poe),
            }
            continue;
        }
        let mut coroa = Verde::default();
        for x in [-1.0, 1.0] {
            let p = |a: f32, b: f32, c: f32| Vec3::new(x * a, b, c);
            coroa = coroa
                .cano(&[(p(0.07, 1.84, 0.0), 0.040), (p(0.22, 2.02, -0.03), 0.032), (p(0.27, 2.26, 0.0), 0.022), (p(0.40, 2.46, 0.03), 0.004)], 5, MIOLO)
                .cano(&[(p(0.22, 2.02, -0.03), 0.026), (p(0.42, 2.10, 0.02), 0.018), (p(0.54, 2.25, 0.05), 0.004)], 4, MIOLO)
                .cano(&[(p(0.26, 2.22, 0.0), 0.020), (p(0.14, 2.42, 0.02), 0.004)], 4, MIOLO);
            for (j, q) in [p(0.40, 2.44, 0.03), p(0.53, 2.23, 0.05), p(0.14, 2.40, 0.02), p(0.27, 2.24, 0.0)].into_iter().enumerate() {
                let g = j as f32 * 2.0 + i.rosto as f32;
                coroa = coroa.folha(q, q + Vec3::new(g.cos() * 0.13, 0.08, g.sin() * 0.13), 0.10, FOLHAS[j % FOLHAS.len()]).folha(q, q + Vec3::new(-g.cos() * 0.12, 0.03, -g.sin() * 0.12), 0.09, FOLHAS[(j + 1) % FOLHAS.len()]);
            }
        }
        poe("head", coroa);
        let mut ombro = Verde::default();
        for j in 0..10 {
            let g = j as f32 / 10.0 * std::f32::consts::TAU;
            let q = Vec3::new(g.cos() * 0.24, 1.52, g.sin() * 0.16 - 0.02);
            ombro = ombro.folha(q, q + Vec3::new(g.cos() * 0.20, -0.12, g.sin() * 0.20), 0.15, FOLHAS[j % FOLHAS.len()]);
        }
        poe("spine_03", ombro);
        let mut saia = Verde::default();
        for j in 0..6 {
            let g = (j as f32 + 0.5) / 6.0 * std::f32::consts::TAU;
            let r = Vec3::new(g.cos(), 0.0, g.sin());
            let lado = r.cross(Vec3::Y);
            saia = saia.cano(&[(r * 0.15 + Vec3::Y * 1.02, 0.065), (r * 0.32 + lado * 0.06 + Vec3::Y * 0.62, 0.055), (r * 0.36 - lado * 0.05 + Vec3::Y * 0.25, 0.040), (r * 0.56 + Vec3::Y * 0.05, 0.010)], 5, if j % 2 == 0 { CASCA } else { MIOLO });
        }
        poe("pelvis", saia);
    }
}

/// O que faz dela AURETH: o sol cortado por uma linha atrás da cabeça, ombros de concha, e o sal que cresceu nela.
fn aureth(i: &Idolo, poe: &mut impl FnMut(&str, Verde)) {
    use crate::verde::SAL;
    let em = Vec3::new;
    let meio = em(0.0, 2.02, -0.16);
    let disco: Vec<(Vec3, f32)> = (0..=14).map(|k| {
        let g = k as f32 / 14.0 * std::f32::consts::TAU;
        (meio + em(g.sin(), g.cos(), 0.0) * 0.36, 0.045)
    }).collect();
    let mut sol = Verde::default().cano(&disco, 5, "f7bd6a").cano(&[(meio - Vec3::X * 0.66, 0.012), (meio - Vec3::X * 0.30, 0.034), (meio + Vec3::X * 0.30, 0.034), (meio + Vec3::X * 0.66, 0.012)], 5, "f0e6cc");
    for k in 0..12 {
        let g = (k as f32 + 0.5) / 12.0 * std::f32::consts::TAU;
        let r = em(g.sin(), g.cos(), 0.0);
        sol = sol.cano(&[(meio + r * 0.40, 0.035), (meio + r * if k % 2 == 0 { 0.60 } else { 0.50 }, 0.0)], 4, if k % 2 == 0 { "f7bd6a" } else { "5a8c80" });
    }
    poe("head", sol);
    let mut ombro = Verde::default();
    for x in [-1.0, 1.0] {
        // concha: gomos em leque
        for k in 0..5 {
            let g = (k as f32 - 2.0) * 0.45;
            let base = em(x * 0.18, 1.52, 0.0);
            ombro = ombro.cano(&[(base, 0.05), (base + em(x * 0.16 * g.cos(), 0.08, 0.20 * g.sin()), 0.060), (base + em(x * 0.27 * g.cos(), 0.02, 0.30 * g.sin()), 0.02)], 5, if k % 2 == 0 { "f0e6cc" } else { "a2947c" });
        }
        for k in 0..3 {
            let g = k as f32 * 2.0 + i.rosto as f32;
            let p = em(x * 0.24 + g.cos() * 0.07, 1.60, g.sin() * 0.08);
            ombro = ombro.cano(&[(p, 0.045), (p + em(x * 0.08, 0.20 + 0.08 * k as f32, -0.02), 0.0)], 4, SAL[k % SAL.len()]);
        }
    }
    poe("spine_03", ombro);
    let mut saia = Verde::default();
    for j in 0..9 {
        let g = (j as f32 + 0.5) / 9.0 * std::f32::consts::TAU;
        let r = em(g.cos(), 0.0, g.sin());
        // ondas que pararam no meio: descem, abrem e enrolam na ponta
        saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.04, 0.075), (r * 0.27 + Vec3::Y * 0.60, 0.085), (r * 0.42 + Vec3::Y * 0.18, 0.075), (r * 0.56 + Vec3::Y * 0.20, 0.045), (r * 0.55 + Vec3::Y * 0.30, 0.0)], 5, ["a2947c", "ccbc9c", "5a8c80"][j % 3]);
    }
    poe("pelvis", saia);
}

/// O que faz dela SYLTH: a ampulheta que parou, no lugar da coroa, e lascas de vidro que cresceram para cima e para baixo.
fn sylth(i: &Idolo, poe: &mut impl FnMut(&str, Verde)) {
    use crate::verde::VIDRO;
    let em = Vec3::new;
    let c = em(0.0, 2.24, -0.04);
    // dois sinos de vidro claro, tampa em cima e embaixo, três colunas, e o grão no meio do ar
    let mut a = Verde::default()
        .cano(&[(c - Vec3::Y * 0.30, 0.19), (c - Vec3::Y * 0.20, 0.17), (c - Vec3::Y * 0.02, 0.022)], 8, "8fb4c4")
        .cano(&[(c + Vec3::Y * 0.02, 0.022), (c + Vec3::Y * 0.20, 0.17), (c + Vec3::Y * 0.30, 0.19)], 8, "8fb4c4")
        .cano(&[(c + Vec3::Y * 0.18, 0.13), (c + Vec3::Y * 0.27, 0.165)], 8, "d6e6da")
        .bola(c + Vec3::Z * 0.05, Vec3::splat(0.035), "f7bd6a");
    for y in [-0.32, 0.32] {
        a = a.cano(&[(c + Vec3::Y * (y - 0.03), 0.23), (c + Vec3::Y * (y + 0.03), 0.23)], 8, VIDRO[1]);
    }
    for j in 0..3 {
        let g = j as f32 / 3.0 * std::f32::consts::TAU + 0.5;
        let r = em(g.sin(), 0.0, g.cos()) * 0.205;
        a = a.cano(&[(c + r - Vec3::Y * 0.30, 0.020), (c + r + Vec3::Y * 0.30, 0.020)], 4, "a4b4bc");
    }
    // a lua crescente, deitada atrás
    let lua: Vec<(Vec3, f32)> = (0..=10).map(|k| {
        let u = k as f32 / 10.0 - 0.5;
        let g = u * 4.2;
        (em(g.sin() * 0.50, 2.18 - g.cos() * 0.44, -0.20), 0.062 * (1.0 - 3.6 * u * u).max(0.06))
    }).collect();
    poe("head", a.cano(&lua, 5, "f0ecd8"));
    let mut ombro = Verde::default();
    for x in [-1.0, 1.0] {
        for k in 0..4 {
            let g = k as f32 * 1.6 + i.rosto as f32;
            let p = em(x * (0.22 + 0.05 * k as f32), 1.56 - 0.02 * k as f32, g.sin() * 0.08);
            ombro = ombro.cano(&[(p, 0.055), (p + em(x * 0.05, 0.16 + 0.05 * (k % 3) as f32, -0.02), 0.042), (p + em(x * 0.12, 0.34 + 0.09 * (k % 3) as f32, -0.05), 0.0)], 5, VIDRO[k % 3]);
        }
    }
    poe("spine_03", ombro);
    let mut saia = Verde::default();
    for j in 0..10 {
        let g = (j as f32 + 0.5) / 10.0 * std::f32::consts::TAU;
        let r = em(g.cos(), 0.0, g.sin());
        // pingentes: apontam para o chão e não encostam nele
        let baixo = if j % 2 == 0 { 0.20 } else { 0.46 };
        saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.05, 0.070), (r * 0.28 + Vec3::Y * 0.74, 0.080), (r * 0.36 + Vec3::Y * baixo, 0.0)], 5, [VIDRO[1], VIDRO[0], "4a7c8c"][j % 3]);
    }
    poe("pelvis", saia);
}

/// O que faz dela NHEVAR: nenhum rosto, um aro enorme que não fecha, e pedaços dela parados no ar, perto de onde deviam estar.
pub fn nhevar(rosto: usize, poe: &mut dyn FnMut(&str, Verde)) {
    use crate::verde::PO;
    let em = Vec3::new;
    let c = em(0.0, 1.98, -0.10);
    let vira = 0.35 + rosto as f32 * 1.1;
    let aro = |r: f32, grosso: f32, de: f32, ate: f32| -> Vec<(Vec3, f32)> {
        (0..=16).map(|k| {
            let g = vira + de + (ate - de) * k as f32 / 16.0;
            (c + em(g.sin(), g.cos(), 0.0) * r, grosso)
        }).collect()
    };
    let mut a = Verde::default().cano(&aro(0.52, 0.055, 0.45, 5.85), 5, "dededa").cano(&aro(0.40, 0.024, 0.8, 5.4), 4, "5a5a60");
    // o pedaço que falta do aro, um pouco mais longe, em farelo
    for k in 0..5 {
        let g = vira - 0.30 + k as f32 * 0.15;
        a = a.bola(c + em(g.sin(), g.cos(), 0.0) * (0.60 + 0.05 * (k % 2) as f32), Vec3::splat(0.022 + 0.010 * (k % 3) as f32), PO[k % 3]);
    }
    // onde havia rosto, uma tigela vazia
    a = a.cano(&[(em(0.0, 1.76, 0.02), 0.0), (em(0.0, 1.76, 0.10), 0.105), (em(0.0, 1.76, 0.15), 0.125), (em(0.0, 1.76, 0.13), 0.09), (em(0.0, 1.76, 0.06), 0.0)], 9, "08080a");
    poe("head", a);
    let mut ombro = Verde::default();
    for x in [-1.0f32, 1.0] {
        // de um lado, a ombreira inteira; do outro, só os pedaços
        if x > 0.0 {
            ombro = ombro.cano(&[(em(0.14, 1.60, 0.0), 0.10), (em(0.30, 1.56, 0.0), 0.15), (em(0.42, 1.44, 0.0), 0.07)], 7, "424248");
        }
        for k in 0..4 {
            let g = k as f32 * 1.7 + x;
            ombro = ombro.bola(em(x * (0.34 + 0.05 * k as f32), 1.62 + 0.07 * (k % 2) as f32, g.sin() * 0.12), em(0.055, 0.035, 0.045), PO[(k + 1) % 3]);
        }
    }
    poe("spine_03", ombro);
    let mut saia = Verde::default();
    for j in 0..9 {
        let g = (j as f32 + 0.5) / 9.0 * std::f32::consts::TAU;
        let r = em(g.cos(), 0.0, g.sin());
        // tiras que param no meio e continuam mais embaixo
        saia = saia.cano(&[(r * 0.17 + Vec3::Y * 1.05, 0.070), (r * 0.27 + Vec3::Y * 0.78, 0.075), (r * 0.29 + Vec3::Y * 0.70, 0.0)], 4, ["2e2e32", "424248", "74747a"][j % 3]);
        if j % 2 == 0 {
            saia = saia.cano(&[(r * 0.33 + Vec3::Y * 0.52, 0.0), (r * 0.34 + Vec3::Y * 0.46, 0.070), (r * 0.38 + Vec3::Y * 0.22, 0.055), (r * 0.39 + Vec3::Y * 0.12, 0.0)], 4, "424248");
        }
    }
    poe("pelvis", saia);
}

/// O quanto o golpe de uma imagem deste tamanho é mais rápido que o da grande.
fn pressa(k: f32) -> f32 {
    k.powf(-0.5)
}

impl Idolo {
    /// Quanto a cabeça dele obedece ao olhar: no meio de um golpe, o corpo inteiro é da marreta.
    pub fn atento(&self) -> f32 {
        match self.estado {
            Estado::Espera | Estado::Persegue | Estado::Descansa { .. } => 1.0,
            Estado::Bate { .. } => 0.5,
            _ => 0.0,
        }
    }
}

/// Ele não anda, ele engrena: cada passo é um tranco e uma parada. A média no tempo continua 1 (há um teste
/// para isso), então ele chega na mesma hora de antes.
fn tranco(fase: f32) -> f32 {
    let u = (fase * 2.0).fract();
    // o pé toca em u = 0: ali ele trava, e solta o peso no meio do passo
    0.45 + 1.772 * (u * std::f32::consts::PI).sin().powi(2)
}

/// Quando o modelo chega: cada ídolo ganha brasas só dele e fica com um rosto só.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn acende(mut cmd: Commands, nomes: Query<&Name>, novos: Query<(Entity, &Idolo, &Animador), Added<Animador>>, filhos: Query<&Children>, materiais: Query<&GltfMaterialName>) {
    for (e, i, a) in &novos {
        let mut brasas = vec![];
        for f in filhos.iter_descendants(e) {
            if let Some(r) = nomes.get(f).ok().and_then(|n| n.strip_prefix("rosto")) {
                if i.deusa == 4 || !r.starts_with(&i.rosto.to_string()) {
                    cmd.entity(f).insert(Visibility::Hidden);
                }
            }
            // vela e promessa são de quem pede ao ferro; aqui o pedido é planta
            if i.deusa == 2 && materiais.get(f).is_ok_and(|n| n.0 == "vela") || i.deusa > 2 && materiais.get(f).is_ok_and(|n| ["vela", "cera"].contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
            if i.deusa == 1 && materiais.get(f).is_ok_and(|n| ["cera", "vela", "promessa"].contains(&n.0.as_str())) {
                cmd.entity(f).insert(Visibility::Hidden);
            }
            if materiais.get(f).is_ok_and(|n| n.0 == "brasa") {
                brasas.push((f, None));
            }
        }
        let luz = cmd.spawn((PointLight { color: [Color::srgb(1.0, 0.45, 0.14), Color::srgb(0.55, 1.0, 0.35), Color::srgb(1.0, 0.86, 0.56), Color::srgb(0.62, 0.90, 1.0), Color::srgb(0.95, 0.95, 1.0)][i.deusa.min(4)], range: 4.5, intensity: 0.0, radius: 0.12, ..default() }, Transform::from_xyz(0.0, 0.12, 0.45), Visibility::default())).id();
        if let Some(p) = a.osso("spine_03") {
            cmd.entity(p).add_child(luz);
        }
        cmd.entity(e).insert(Fornalha { brasas, luz, forca: 0.0, dita: 0.0 });
    }
}

/// O fogo dele conta o que vem: respira enquanto dorme, sobe quando a marreta sobe, some quando ele cai.
fn brilha(tempo: Res<Time>, mut q: Query<(&Idolo, &mut Fornalha)>, mut malhas: Query<&mut MeshMaterial3d<Ser>>, mut mats: ResMut<Assets<Ser>>, mut luzes: Query<&mut PointLight>) {
    let t = tempo.elapsed_secs();
    for (i, mut f) in &mut q {
        let treme = (t * 17.0).sin() * (t * 11.3 + 1.0).sin();
        let (quer, pressa) = match i.estado {
            Estado::Espera => (0.42 + 0.14 * (t * 1.3 + i.rosto as f32 * 2.0).sin(), 2.0),
            Estado::Persegue | Estado::Descansa { .. } => (0.95 + 0.08 * treme, 5.0),
            Estado::Bate { qual, t, .. } => {
                let a = BATIDAS[qual].ativo;
                if t < a.1 { (1.0 + 1.2 * (t / a.0).min(1.0).powi(2), 14.0) } else { (0.6, 5.0) }
            }
            Estado::Treme { .. } => (1.5, 20.0),
            Estado::Aberto { .. } => (0.22 + 0.16 * treme.abs(), 9.0),
            Estado::Fica { .. } => (2.0, 6.0),
            Estado::Some { .. } => (0.0, 20.0),
            Estado::Cai { .. } => (0.0, 1.1),
        };
        f.forca += (quer - f.forca) * suave(pressa, tempo.delta_secs());
        let forca = f.forca;
        // cada troca de material é um envio para a placa: só quando dá para ver
        let muda = (forca - f.dita).abs() > 0.015;
        if muda {
            f.dita = forca;
        }
        for (e, cor) in &mut f.brasas {
            if !muda && cor.is_some() {
                continue;
            }
            let Ok(mut h) = malhas.get_mut(*e) else { continue };
            // na primeira vez, uma cópia só dele: senão os dois ídolos pulsam juntos
            if cor.is_none() {
                let Some(m) = mats.get(&h.0).cloned() else { continue };
                let e = m.base.emissive;
                *cor = Some(match i.deusa {
                    1 => LinearRgba::rgb(e.red * 0.30, e.red * 0.62, e.red * 0.10),
                    2 => LinearRgba::rgb(e.red * 0.62, e.red * 0.50, e.red * 0.26),
                    3 => LinearRgba::rgb(e.red * 0.24, e.red * 0.46, e.red * 0.56),
                    4 => LinearRgba::rgb(e.red * 0.26, e.red * 0.26, e.red * 0.28),
                    _ => e,
                });
                h.0 = mats.add(m);
            }
            if let (Some(mut m), Some(cor)) = (mats.get_mut(&h.0), *cor) {
                // laranja é o normal; branco de tão quente é aviso de pancada
                m.base.emissive = cor * forca * forca * 0.30;
            }
        }
        if let Ok(mut l) = luzes.get_mut(f.luz) {
            l.intensity = 26_000.0 * f.forca;
        }
    }
}

fn anima(tempo: Res<Time>, mut q: Query<(&Idolo, &mut Animador, &Andador)>) {
    for (i, mut a, anda) in &mut q {
        match i.estado {
            Estado::Persegue if anda.real.length() > 0.12 => {
                let rumo = Quat::from_rotation_y(i.frente.x.atan2(i.frente.z)).inverse() * anda.real;
                a.anda(anda.real.length(), rumo.x.atan2(rumo.z) * 0.5, TAM * i.tamanho, 0.30, tempo.delta_secs());
            }
            Estado::Espera | Estado::Descansa { .. } | Estado::Persegue => a.toca("parado", 0.35, 0.8, true),
            Estado::Bate { qual, t, .. } => {
                let b = &BATIDAS[qual];
                if t < 0.05 && a.atual != b.anim {
                    a.toca(b.anim, 0.14, b.vel, false);
                }
                a.ponto(b.vel * curva(t, b.ativo.0, b.ativo.1, b.fim));
            }
            Estado::Treme { t, .. } if t < 0.03 => a.toca("apanha", 0.05, 0.9, false),
            Estado::Aberto { t } if t < 0.05 && a.atual != "ajoelha" => a.toca("ajoelha", 0.12, 1.7, false),
            Estado::Fica { t } if t < 0.05 && a.atual != "ajoelha" => a.toca("ajoelha", 0.12, 1.7, false),
            Estado::Fica { t } if t > 1.2 => a.toca("parado", 0.6, 0.8, true),
            Estado::Cai { t } if a.atual != "morre" => {
                a.toca("morre", if t < 0.05 { 0.1 } else { 0.0 }, 1.1, false);
                // já estava no chão quando a partida abriu
                if t > 0.9 {
                    a.ponto(f32::MAX);
                }
            }
            _ => {}
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn andar_aos_trancos_nao_atrasa_ninguem() {
        let (mut fase, mut t) = (0.0, 0.0);
        while fase < 10.0 {
            fase += tranco(fase) * 0.001;
            t += 0.001;
        }
        assert!((t - 10.0f32).abs() < 0.1, "{t}");
    }
}
