//! As lamparinas da Vigília. Em Nocthera não há sol, e quem ficou preso na nave conta o tempo por elas: uma acesa quer dizer que
//! alguém passou por ali.
//!
//! Cada uma é matéria como qualquer coisa: água apaga, fogo acende. Além disso a mão alcança, e um golpe perto derruba a chama.
//! `Claro` diz onde há luz agora. Quem precisa dela são os Repetidos: sem luz, o golpe deles não deixa cópia (`repetido.rs`).
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::andar::Povo;
use crate::cena::DoAndar;
use crate::coisa::Pancada;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::heroi::{AcaoHeroi, Heroi};
use crate::inimigo::Especies;
use crate::mapa::Mapa;
use crate::materia::{Materia, Regras};
use crate::mundo::{Fornos, Presenca};
use crate::som::Voz;

/// altura da chama
const ALTO: f32 = 1.11;
/// até onde uma luz conta como luz
const ALCANCE: f32 = 4.8;

#[derive(Component)]
pub struct Lamparina {
    qual: usize,
    chama: Entity,
    luz: Entity,
    /// como estava no quadro passado
    acesa: bool,
    /// quem mexeu nela agora foi outra pessoa
    alheia: bool,
}

/// Acende ou apaga uma, com a mão.
#[derive(Message, Clone, Copy)]
pub struct Mexe {
    pub qual: Entity,
    pub acende: bool,
    /// foi a mão do jogador
    pub seu: bool,
}

/// Onde há luz agora.
#[derive(Resource, Default)]
pub struct Claro(Vec<Vec3>);

impl Claro {
    pub fn luzes(&self) -> &[Vec3] {
        &self.0
    }
    pub fn em(&self, p: Vec3, mapa: &Mapa) -> bool {
        self.0.iter().any(|l| l.distance(p.with_y(0.0)) < ALCANCE && mapa.passa(p, *l, 0.0))
    }
}

#[derive(Resource)]
struct Formas {
    poste: Handle<Mesh>,
    chama: Handle<Mesh>,
    pano: Handle<StandardMaterial>,
    brilho: Handle<StandardMaterial>,
}

pub fn plugin(app: &mut App) {
    app.init_resource::<Claro>()
        .add_message::<Mexe>()
        .add_systems(Startup, (formas, povoa).chain())
        .add_systems(Update, (mexe, cuida).chain().in_set(Fase::Agir).after(AcaoHeroi).before(Especies));
}

fn formas(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let (poste, chama) = crate::verde::lamparina();
    cmd.insert_resource(Formas {
        poste: malhas.add(poste),
        chama: malhas.add(chama),
        pano: mats.add(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() }),
        brilho: mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(5.0, 2.9, 0.9), ..default() }),
    });
}

fn povoa(mut cmd: Commands, regras: Res<Regras>, povo: Res<Povo>, formas: Res<Formas>) {
    refaz(&mut cmd, &regras, &povo, &formas, &[]);
}

/// Põe todas no lugar. `apagadas`: as que alguém deixou no escuro.
fn refaz(cmd: &mut Commands, r: &Regras, povo: &Povo, f: &Formas, apagadas: &[usize]) {
    for (qual, q) in povo.lamparinas.iter().enumerate() {
        let acesa = !apagadas.contains(&qual);
        let vis = if acesa { Visibility::Inherited } else { Visibility::Hidden };
        let chama = cmd.spawn((Mesh3d(f.chama.clone()), MeshMaterial3d(f.brilho.clone()), Transform::default(), vis, NotShadowCaster)).id();
        let luz = cmd.spawn((PointLight { color: Color::srgb(1.0, 0.68, 0.36), intensity: 460_000.0, range: 7.0, radius: 0.12, ..default() }, Transform::from_xyz(0.0, ALTO + 0.8, 0.0), vis)).id();
        let mut m = Materia::nova(r.material("pavio"), 0.3, 0.09);
        m.arde = acesa;
        cmd.spawn((
            Lamparina { qual, chama, luz, acesa, alheia: false },
            m,
            Presenca { raio: 0.14, meio: ALTO, no_chao: false },
            (Mesh3d(f.poste.clone()), MeshMaterial3d(f.pano.clone())),
            Transform::from_xyz(q.x, 0.0, q.y).with_rotation(Quat::from_rotation_y(q.x + q.y)),
            Visibility::default(),
            DoAndar,
        ))
        .add_children(&[chama, luz]);
    }
}

/// O mesmo para `salva.rs`, que não conhece as malhas daqui.
pub fn volta(w: &mut World, apagadas: Vec<usize>) {
    w.resource_scope(|w, f: Mut<Formas>| {
        w.resource_scope(|w, r: Mut<Regras>| {
            w.resource_scope(|w, povo: Mut<Povo>| {
                refaz(&mut w.commands(), &r, &povo, &f, &apagadas);
                w.flush();
            })
        })
    });
}

impl Lamparina {
    pub fn acesa(&self) -> bool {
        self.acesa
    }
    /// A posição dela em `Povo::lamparinas`, se está apagada.
    pub fn apagada(&self) -> Option<usize> {
        (!self.acesa).then_some(self.qual)
    }
}

fn mexe(mut pedidos: MessageReader<Mexe>, mut golpes: MessageReader<Pancada>, heroi: Single<Entity, With<Heroi>>, mut q: Query<(&mut Lamparina, &Transform, &mut Materia)>) {
    for p in pedidos.read() {
        if let Ok((mut l, _, mut m)) = q.get_mut(p.qual) {
            l.alheia = !p.seu;
            if p.acende {
                // a mão seca o pavio antes
                m.cobre = [0.0; crate::materia::N];
            }
            m.arde = p.acende;
        }
    }
    // o vento da lâmina apaga: no meio da briga, é o jeito
    for g in golpes.read().filter(|g| g.de == *heroi) {
        for (_, t, mut m) in &mut q {
            if m.arde && t.translation.distance(g.onde.with_y(0.0)) < g.raio + 0.25 {
                m.arde = false;
            }
        }
    }
}

/// A chama e a luz seguem a matéria, e quem está perto fica sabendo.
#[allow(clippy::too_many_arguments)]
fn cuida(fornos: Res<Fornos>, mut claro: ResMut<Claro>, heroi: Single<&Transform, With<Heroi>>, mut q: Query<(&mut Lamparina, &Materia, &Transform), Without<Heroi>>, mut vis: Query<&mut Visibility>, mut fato: MessageWriter<Fato>, mut voz: MessageWriter<Voz>) {
    claro.0.clear();
    claro.0.extend(fornos.0.iter().map(|f| f.pos.with_y(0.0)));
    for (mut l, m, t) in &mut q {
        if m.arde {
            claro.0.push(t.translation);
        }
        if m.arde == l.acesa {
            continue;
        }
        l.acesa = m.arde;
        for e in [l.chama, l.luz] {
            if let Ok(mut v) = vis.get_mut(e) {
                *v = if l.acesa { Visibility::Inherited } else { Visibility::Hidden };
            }
        }
        voz.write(Voz { qual: if l.acesa { "ponto" } else { "vapor" }, onde: t.translation, volume: 0.35 });
        if !std::mem::take(&mut l.alheia) && t.translation.distance(heroi.translation) < 2.2 {
            fato.write(Fato(if l.acesa { "acendeu:lamparina" } else { "apagou:lamparina" }.into()));
        }
    }
}
