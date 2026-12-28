//! O que o herói carrega: pegar, escolher, beber, derramar e arremessar.
//!
//! Aqui não existe "poção de cura" nem "bomba de óleo". Beber é engolir uma mistura, arremessar é soltar um corpo com
//! velocidade; o que acontece depois quem decide são as regras de matéria e a física.
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::build::{Aviso, Build, Livro};
use crate::coisa::{Catalogo, Coisa, Poe, SemCorpo};
use crate::comando::{Comando, Fase};
use crate::fatos::Fato;
use crate::fisica::GRAVIDADE;
use crate::heroi::{AcaoHeroi, Estado, Gesto, Heroi};
use crate::inimigo::Inimigo;
use crate::arma::Fio;
use crate::luta::{Armas, Efeito};
use crate::materia::{tira, Chao, Materia, Mistura, Regras, Vivo};
use crate::mundo::Espirro;
use crate::rastro::Faiscas;

#[derive(Clone, Debug)]
pub struct Guardado {
    pub tipo: usize,
    pub conteudo: Mistura,
}

impl Guardado {
    pub fn litros(&self) -> f32 {
        self.conteudo.iter().sum()
    }
    /// Tira uma parte do que tem dentro.
    fn tira(&mut self, litros: f32) -> Mistura {
        crate::materia::tira(&mut self.conteudo, litros)
    }
}

pub const ESPACOS: usize = 5;
const FORCA: f32 = 9.5;

/// Quem descobre o que há para pegar roda aqui.
#[derive(SystemSet, Debug, Clone, PartialEq, Eq, Hash)]
pub struct VePerto;

#[derive(Resource, Default)]
pub struct Bolsa {
    pub espacos: [Option<Guardado>; ESPACOS],
    pub mao: usize,
    /// quantas de cada coisa de colecionar
    pub colecao: Vec<(usize, u32)>,
    /// o que dá para pegar agora
    pub perto: Option<(Entity, usize)>,
}

impl Bolsa {
    pub fn na_mao(&self) -> Option<&Guardado> {
        self.espacos[self.mao].as_ref()
    }
    /// Guarda e devolve o que precisou sair para dar lugar.
    fn guarda(&mut self, g: Guardado) -> Option<Guardado> {
        let i = if self.espacos[self.mao].is_none() { self.mao } else { self.espacos.iter().position(|e| e.is_none()).unwrap_or(self.mao) };
        self.mao = i;
        self.espacos[i].replace(g)
    }
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Bolsa>().add_systems(Update, (escolhe, procura.in_set(VePerto), pede, faz, efeitos, derrama, segura).chain().in_set(Fase::Agir).after(AcaoHeroi));
}

fn escolhe(c: Res<Comando>, mut b: ResMut<Bolsa>) {
    if let Some(i) = c.escolhe {
        b.mao = i.min(ESPACOS - 1);
    } else if c.roda != 0 {
        b.mao = (b.mao as i32 + c.roda).rem_euclid(ESPACOS as i32) as usize;
    }
}

fn procura(mut b: ResMut<Bolsa>, cat: Res<Catalogo>, heroi: Single<(&Heroi, &Transform)>, q: Query<(Entity, &Coisa, &Transform)>) {
    let (h, t) = *heroi;
    let mao = t.translation + h.frente * 0.45;
    b.perto = (h.estado == Estado::Livre)
        .then(|| q.iter().filter(|x| !cat.tipos[x.1.tipo].fixo_no_mundo && (x.2.translation.y - t.translation.y).abs() < 1.6).map(|x| (x.0, x.1.tipo, x.2.translation.xz().distance(mao.xz()))).filter(|x| x.2 < 1.0).min_by(|a, b| a.2.total_cmp(&b.2)))
        .flatten()
        .map(|x| (x.0, x.1));
}

/// Começa o gesto; o efeito só vem quando a mão chega lá.
fn pede(c: Res<Comando>, b: Res<Bolsa>, cat: Res<Catalogo>, mut h: Single<&mut Heroi>) {
    if h.estado != Estado::Livre {
        return;
    }
    let mao = b.na_mao();
    if c.olha && b.perto.is_some() {
        h.gesto(Gesto::Pega);
    } else if c.usa && mao.is_some_and(|g| cat.tipos[g.tipo].gole > 0.0 && g.litros() > 0.0) {
        h.gesto(Gesto::Bebe);
    } else if c.joga && mao.is_some() {
        h.gesto(Gesto::Joga);
    }
}

#[allow(clippy::too_many_arguments)]
fn faz(
    mut cmd: Commands,
    mut b: ResMut<Bolsa>,
    cat: Res<Catalogo>,
    regras: Res<Regras>,
    heroi: Single<(&mut Heroi, &Transform, &mut Vivo, &mut Materia)>,
    cam: Single<&CameraJogo>,
    coisas: Query<(&Coisa, &Transform)>,
    inimigos: Query<(&Transform, &Inimigo)>,
    armas: Res<Armas>,
    livro: Res<Livro>,
    mut build: ResMut<Build>,
    mut avisa: MessageWriter<Aviso>,
    mut alvo: Local<Option<Entity>>,
    mut poe: MessageWriter<Poe>,
    mut fato: MessageWriter<Fato>,
) {
    let (mut h, t, mut vivo, mut corpo) = heroi.into_inner();
    // lembra do que ele foi pegar, porque durante o gesto o "perto" se apaga
    if matches!(h.estado, Estado::Livre) {
        *alvo = b.perto.map(|x| x.0);
    }
    // carinho é com `bicho.rs`, forja é com `arma.rs`
    let Some(g) = h.fez.take_if(|g| !matches!(g, Gesto::Carinho | Gesto::Forja)) else { return };
    let mao = t.translation + h.frente * 0.55 + Vec3::Y * 1.35;
    match g {
        Gesto::Pega => {
            let Some((e, (c, onde))) = alvo.and_then(|e| Some((e, coisas.get(e).ok()?))) else { return };
            if onde.translation.distance(t.translation) > 2.4 {
                return;
            }
            fato.write(Fato(format!("pegou:{}", cat.tipos[c.tipo].id)));
            let tipo = &cat.tipos[c.tipo];
            if let Some(a) = &tipo.arma {
                let i = armas.acha(a);
                if !build.armas.contains(&i) {
                    build.armas.push(i);
                }
                // quem pega uma arma quer ver a arma
                h.arma = i;
                avisa.write(Aviso(format!("{} · X troca de arma", tipo.nome)));
            } else if let Some(i) = livro.amuletos.iter().position(|a| tipo.amuleto && a.id == tipo.id) {
                build.achados.push(i);
                if build.usa.len() < livro.espacos {
                    build.usa.push(i);
                }
                avisa.write(Aviso(format!("{} · I abre a folha", tipo.nome)));
            } else if tipo.melhora {
                build.pecas += 1;
                avisa.write(Aviso("Peça trabalhada · use num fogareiro".into()));
            } else if tipo.coleciona {
                match b.colecao.iter_mut().find(|x| x.0 == c.tipo) {
                    Some(x) => x.1 += 1,
                    None => b.colecao.push((c.tipo, 1)),
                }
            } else if let Some(sai) = b.guarda(Guardado { tipo: c.tipo, conteudo: c.conteudo }) {
                poe.write(Poe { tipo: sai.tipo, conteudo: sai.conteudo, onde: onde.translation + Vec3::Y * 0.25, vel: Vec3::ZERO });
            }
            cmd.entity(e).despawn();
        }
        Gesto::Bebe => {
            let i = b.mao;
            let Some(g) = &mut b.espacos[i] else { return };
            let gole = g.tira(cat.tipos[g.tipo].gole);
            // o que cura pela pele não se bebe: passa
            let mut passa = gole;
            let mut bebe = gole;
            for (i, s) in regras.substancias.iter().enumerate() {
                if s.pele > 0.0 { bebe[i] = 0.0 } else { passa[i] = 0.0 }
                if gole[i] > 0.001 {
                    fato.write(Fato(format!("{}:{}", if s.pele > 0.0 { "passou" } else { "bebeu" }, s.nome)));
                }
            }
            corpo.molha(&passa);
            vivo.engole(&bebe);
        }
        Gesto::Carinho | Gesto::Forja => {}
        Gesto::Joga => {
            let i = b.mao;
            let Some(g) = b.espacos[i].take() else { return };
            // mirando em alguém, a conta da parábola é do jogo; sem mira, vai para a frente
            let mira = cam.alvo.and_then(|e| inimigos.get(e).ok()).filter(|x| x.1.vivo()).map(|x| x.0.translation + Vec3::Y * 1.2)
                // com o mouse, cai onde ele aponta
                .or(cam.ponto.map(|p| t.translation + (p - t.translation).clamp_length_max(9.0)));
            let vel = match mira {
                Some(p) => {
                    let d = p - mao;
                    let tempo = (d.xz().length() / (FORCA * 1.1)).max(0.12);
                    d / tempo + Vec3::Y * 0.5 * GRAVIDADE * tempo
                }
                None => Quat::from_euler(EulerRot::YXZ, cam.giro, 0.19, 0.0) * Vec3::NEG_Z * FORCA,
            };
            fato.write(Fato(format!("jogou:{}", cat.tipos[g.tipo].id)));
            poe.write(Poe { tipo: g.tipo, conteudo: g.conteudo, onde: mao, vel });
        }
    }
}

/// litros que cada um gasta
const BANHO: f32 = 0.16;
const SOPRO: f32 = 0.18;

impl Bolsa {
    /// Dá para fazer isto com o que está na mão?
    pub fn serve(&self, e: Efeito, regras: &Regras) -> bool {
        let tem = |g: &Guardado| match e {
            Efeito::Nada => true,
            Efeito::Banha => g.litros() > 0.02,
            Efeito::Sopro => g.conteudo[regras.sub("aguardente")] > 0.05,
        };
        e == Efeito::Nada || self.na_mao().is_some_and(tem)
    }
}

/// Habilidades que mexem com o que ele carrega. Nenhuma cria fogo: molham, e quem decide o resto são as regras de matéria.
#[allow(clippy::too_many_arguments)]
fn efeitos(mut b: ResMut<Bolsa>, regras: Res<Regras>, mut chao: ResMut<Chao>, heroi: Single<(Entity, &mut Heroi, &Transform)>, mut fios: Query<(&Fio, &mut Materia)>, mut espirros: MessageWriter<Espirro>, mut faiscas: MessageWriter<Faiscas>, mut fato: MessageWriter<Fato>) {
    let (eu, mut h, t) = heroi.into_inner();
    let Some(e) = h.fez_efeito.take() else { return };
    if !b.serve(e, &regras) {
        return;
    }
    let i = b.mao;
    let Some(g) = &mut b.espacos[i] else { return };
    let meu = |f: &Fio| f.arma == h.arma;
    match e {
        Efeito::Nada => {}
        Efeito::Banha => {
            let n = fios.iter().filter(|f| meu(f.0)).count().max(1) as f32;
            for (_, mut m) in fios.iter_mut().filter(|f| meu(f.0)) {
                let sobra = m.molha(&g.tira(BANHO / n));
                chao.derrama(t.translation + h.frente * 0.5, 0.2, &sobra);
            }
            fato.write(Fato("banhou".into()));
        }
        Efeito::Sopro => {
            let mut boca = [0.0; crate::materia::N];
            let k = regras.sub("aguardente");
            boca[k] = g.conteudo[k].min(SOPRO);
            g.conteudo[k] -= boca[k];
            // a arma quente na frente da boca acende o sopro inteiro
            let acende = fios.iter().any(|f| meu(f.0) && (f.1.arde || f.1.temp > regras.substancias[k].arde_em));
            for j in 1..=4 {
                let onde = t.translation + h.frente * (0.4 + 0.75 * j as f32) + Vec3::Y * 0.9;
                espirros.write(Espirro { onde, raio: 0.45 + 0.18 * j as f32, mistura: tira(&mut boca, SOPRO / 4.0), de: Some(eu) });
                if acende {
                    faiscas.write(Faiscas { onde, dir: h.frente, quantas: 5, forca: 3.0, brasa: 0.4 });
                }
            }
            fato.write(Fato("soprou".into()));
        }
    }
}

/// Segurar o botão vai deixando um fio no chão. Um rastro de óleo é um pavio; um de aguardente, um convite.
fn derrama(tempo: Res<Time>, c: Res<Comando>, mut b: ResMut<Bolsa>, mut chao: ResMut<Chao>, heroi: Single<(&Heroi, &Transform)>) {
    let (h, t) = *heroi;
    let i = b.mao;
    let Some(g) = &mut b.espacos[i] else { return };
    if c.usando && h.estado == Estado::Livre && g.litros() > 0.0 {
        let m = g.tira(0.45 * tempo.delta_secs());
        chao.derrama(t.translation + h.frente * 0.5, 0.16, &m);
    }
}

/// O que ele está bebendo ou vai arremessar aparece na mão esquerda enquanto dura o gesto.
fn segura(mut cmd: Commands, b: Res<Bolsa>, cat: Res<Catalogo>, heroi: Single<(Entity, &Heroi)>, ossos: Query<(Entity, &Name)>, pais: Query<&ChildOf>, mut na_mao: Local<Option<Entity>>) {
    let (eu, h) = *heroi;
    let quer = match h.estado {
        Estado::Gesto { qual: Gesto::Bebe | Gesto::Joga, .. } => b.na_mao().map(|g| g.tipo),
        // banhar a arma e soprar também são com a garrafa
        _ if h.bebendo => b.na_mao().map(|g| g.tipo),
        _ => None,
    };
    match (quer, *na_mao) {
        (Some(tipo), None) => {
            let Some((osso, _)) = ossos.iter().find(|(e, n)| n.as_str() == "hand_l" && pais.iter_ancestors(*e).any(|p| p == eu)) else { return };
            // na palma, com o fundo para o lado do dedo mínimo
            let onde = Transform::from_xyz(0.0, 0.10, 0.045).with_rotation(Quat::from_rotation_z(1.45));
            *na_mao = Some(cmd.spawn((SemCorpo::coisa(&cat, tipo), onde, Visibility::default(), ChildOf(osso))).id());
        }
        (None, Some(e)) => {
            cmd.entity(e).despawn();
            *na_mao = None;
        }
        _ => {}
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn bolsa_cheia_troca_em_vez_de_perder() {
        let mut b = Bolsa::default();
        for i in 0..ESPACOS {
            assert!(b.guarda(Guardado { tipo: i, conteudo: Default::default() }).is_none());
        }
        b.mao = 2;
        assert_eq!(b.guarda(Guardado { tipo: 9, conteudo: Default::default() }).unwrap().tipo, 2);
        assert_eq!(b.na_mao().unwrap().tipo, 9);
    }
}
