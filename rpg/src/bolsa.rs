//! O que o herói carrega: pegar, escolher, beber, derramar e arremessar.
//!
//! Aqui não existe "poção de cura" nem "bomba de óleo". Beber é engolir uma mistura, arremessar é soltar um corpo com
//! velocidade; o que acontece depois quem decide são as regras de matéria e a física.
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::coisa::{Catalogo, Coisa, Poe, SemCorpo};
use crate::comando::{Comando, Fase};
use crate::fatos::Fato;
use crate::fisica::GRAVIDADE;
use crate::heroi::{AcaoHeroi, Estado, Gesto, Heroi};
use crate::inimigo::Inimigo;
use crate::materia::{Chao, Mistura, Regras, Vivo};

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
        let k = (litros / self.litros().max(1e-6)).min(1.0);
        let sai = self.conteudo.map(|q| q * k);
        self.conteudo = self.conteudo.map(|q| q * (1.0 - k));
        sai
    }
}

pub const ESPACOS: usize = 5;
const FORCA: f32 = 9.5;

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
    app.init_resource::<Bolsa>().add_systems(Update, (escolhe, procura, pede, faz, derrama, segura).chain().in_set(Fase::Agir).after(AcaoHeroi));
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
    heroi: Single<(&mut Heroi, &Transform, &mut Vivo)>,
    cam: Single<&CameraJogo>,
    coisas: Query<(&Coisa, &Transform)>,
    inimigos: Query<(&Transform, &Inimigo)>,
    mut alvo: Local<Option<Entity>>,
    mut poe: MessageWriter<Poe>,
    mut fato: MessageWriter<Fato>,
) {
    let (mut h, t, mut vivo) = heroi.into_inner();
    // lembra do que ele foi pegar, porque durante o gesto o "perto" se apaga
    if matches!(h.estado, Estado::Livre) {
        *alvo = b.perto.map(|x| x.0);
    }
    let Some(g) = h.fez.take() else { return };
    let mao = t.translation + h.frente * 0.55 + Vec3::Y * 1.35;
    match g {
        Gesto::Pega => {
            let Some((e, (c, onde))) = alvo.and_then(|e| Some((e, coisas.get(e).ok()?))) else { return };
            if onde.translation.distance(t.translation) > 2.4 {
                return;
            }
            fato.write(Fato(format!("pegou:{}", cat.tipos[c.tipo].id)));
            if cat.tipos[c.tipo].coleciona {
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
            vivo.engole(&gole);
            for (s, _) in regras.substancias.iter().zip(gole).filter(|(_, q)| *q > 0.001) {
                fato.write(Fato(format!("bebeu:{}", s.nome)));
            }
        }
        Gesto::Joga => {
            let i = b.mao;
            let Some(g) = b.espacos[i].take() else { return };
            // mirando num ídolo, a conta da parábola é do jogo; sem mira, vai para onde a câmera olha
            let mira = cam.alvo.and_then(|e| inimigos.get(e).ok()).filter(|x| x.1.vivo()).map(|x| x.0.translation + Vec3::Y * 1.2);
            let vel = match mira {
                Some(p) => {
                    let d = p - mao;
                    let tempo = (d.xz().length() / (FORCA * 1.1)).max(0.12);
                    d / tempo + Vec3::Y * 0.5 * GRAVIDADE * tempo
                }
                None => Quat::from_euler(EulerRot::YXZ, cam.giro, (0.32 - cam.altura * 1.1).clamp(-1.2, 0.8), 0.0) * Vec3::NEG_Z * FORCA,
            };
            fato.write(Fato(format!("jogou:{}", cat.tipos[g.tipo].id)));
            poe.write(Poe { tipo: g.tipo, conteudo: g.conteudo, onde: mao, vel });
        }
    }
}

/// Segurar o botão com algo que não se bebe vai deixando um fio no chão. Um rastro de óleo é um pavio.
fn derrama(tempo: Res<Time>, c: Res<Comando>, cat: Res<Catalogo>, mut b: ResMut<Bolsa>, mut chao: ResMut<Chao>, heroi: Single<(&Heroi, &Transform)>) {
    let (h, t) = *heroi;
    let i = b.mao;
    let Some(g) = &mut b.espacos[i] else { return };
    if c.usando && h.estado == Estado::Livre && cat.tipos[g.tipo].gole == 0.0 && g.litros() > 0.0 {
        let m = g.tira(0.45 * tempo.delta_secs());
        chao.derrama(t.translation + h.frente * 0.5, 0.16, &m);
    }
}

/// O que ele está bebendo ou vai arremessar aparece na mão esquerda enquanto dura o gesto.
fn segura(mut cmd: Commands, b: Res<Bolsa>, heroi: Single<(Entity, &Heroi)>, ossos: Query<(Entity, &Name)>, pais: Query<&ChildOf>, mut na_mao: Local<Option<Entity>>) {
    let (eu, h) = *heroi;
    let quer = match h.estado {
        Estado::Gesto { qual: Gesto::Bebe | Gesto::Joga, .. } => b.na_mao().map(|g| g.tipo),
        _ => None,
    };
    match (quer, *na_mao) {
        (Some(tipo), None) => {
            let Some((osso, _)) = ossos.iter().find(|(e, n)| n.as_str() == "hand_l" && pais.iter_ancestors(*e).any(|p| p == eu)) else { return };
            // na palma, com o fundo para o lado do dedo mínimo
            let onde = Transform::from_xyz(0.0, 0.10, 0.045).with_rotation(Quat::from_rotation_z(1.45));
            *na_mao = Some(cmd.spawn((SemCorpo(tipo), onde, Visibility::default(), ChildOf(osso))).id());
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
