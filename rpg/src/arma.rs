//! As armas de verdade: o modelo preso na mão, com a matéria dele. O que está na lâmina (óleo, água, brasa) segue as mesmas
//! regras de qualquer outra coisa do mundo, e é assim que ela molha, esquenta e pega fogo sem ninguém ter programado isso.
use bevy::prelude::*;
use bevy::transform::TransformSystems;

use crate::bicho::{Afago, Bicho};
use crate::bolsa::Bolsa;
use crate::build::{Agora, Build, Treino};
use crate::coisa::SemCorpo;
use crate::comando::{Comando, Fase};
use crate::fatos::Fato;
use crate::heroi::{AcaoHeroi, Estado, Gesto, Heroi};
use crate::luta::Armas;
use crate::materia::{Chao, Materia, Regras};
use crate::memoria::Fala;
use crate::mundo::{Fornos, Presenca, Preso, TIQUE};
use crate::rastro::Faiscas;
use crate::som::Voz;
use crate::vida::Vida;

/// Uma arma (ou uma das duas lâminas). `mao`: 0 direita, 1 esquerda.
#[derive(Component)]
pub struct Fio {
    pub arma: usize,
    pub mao: u8,
}

/// O osso de cada mão do herói.
#[derive(Component)]
pub struct Mao(pub u8);

/// a partir daqui a arma conta como quente
pub const QUENTE: f32 = 200.0;
/// quilojoules de cada vez que ela vai na brasa: uma basta para o facão, o martelo pede duas ou três
const FORNADA: f32 = 260.0;
/// tamanho da arma para as regras de matéria
const PRESENCA: Presenca = Presenca { raio: 0.17, meio: 0.0, no_chao: true };

pub fn plugin(app: &mut App) {
    app.insert_resource(Armas::carrega())
        .init_resource::<Brasa>()
        .add_systems(Update, (acha_maos, pendura, forja, guarda, esfria, nota).chain().in_set(Fase::Agir).after(AcaoHeroi))
        .add_systems(PostUpdate, onde_esta.after(TransformSystems::Propagate));
}

fn acha_maos(mut cmd: Commands, novos: Query<(Entity, &Name), Added<Name>>, pais: Query<&ChildOf>, heroi: Query<(), With<Heroi>>) {
    for (e, n) in &novos {
        let mao = match n.as_str() {
            "hand_r" => 0,
            "hand_l" => 1,
            _ => continue,
        };
        if pais.iter_ancestors(e).any(|p| heroi.contains(p)) {
            cmd.entity(e).insert(Mao(mao));
        }
    }
}

/// Toda arma que ele tem existe o tempo todo, escondida ou não: é o que faz a que ele guardou quente ainda estar morna depois.
fn pendura(mut cmd: Commands, build: Res<Build>, armas: Res<Armas>, regras: Res<Regras>, maos: Query<(Entity, &Mao)>, heroi: Single<Entity, With<Heroi>>, fios: Query<&Fio>) {
    for &a in &build.armas {
        if maos.iter().count() < 2 || fios.iter().any(|f| f.arma == a) {
            continue;
        }
        let x = &armas.armas[a];
        for (i, m) in x.maos.iter().enumerate() {
            let Some((osso, _)) = maos.iter().find(|o| o.1.0 == i as u8) else { continue };
            cmd.spawn((
                Fio { arma: a, mao: i as u8 },
                Materia::nova(regras.material(&x.material), x.massa, x.area),
                Preso { onde: Vec3::NEG_Y * 50.0, dono: *heroi },
                SemCorpo::arma(&m.no),
                Transform::default(),
                Visibility::Hidden,
                ChildOf(osso),
            ));
        }
    }
}

/// Só a arma em uso aparece e toca no mundo.
fn guarda(mut cmd: Commands, h: Single<&Heroi>, mut q: Query<(Entity, &Fio, &mut Visibility, Has<Presenca>)>) {
    // com a mão ocupada (beber, arremessar), a lâmina da esquerda sai da frente
    let ocupada = matches!(h.estado, Estado::Gesto { qual: Gesto::Bebe | Gesto::Joga | Gesto::Pega | Gesto::Carinho, .. }) || h.bebendo;
    for (e, f, mut v, tem) in &mut q {
        let usa = f.arma == h.arma;
        v.set_if_neq(if usa && !(ocupada && f.mao == 1) { Visibility::Inherited } else { Visibility::Hidden });
        match (usa, tem) {
            (true, false) => drop(cmd.entity(e).insert(PRESENCA)),
            (false, true) => drop(cmd.entity(e).remove::<Presenca>()),
            _ => {}
        }
    }
}

/// A arma nas costas está fora do mundo, mas o tempo passa para ela também.
fn esfria(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<&mut Materia, (With<Fio>, Without<Presenca>)>, mut resto: Local<f32>) {
    *resto = (*resto + tempo.delta_secs()).min(TIQUE * 3.0);
    while *resto >= TIQUE {
        *resto -= TIQUE;
        q.iter_mut().for_each(|mut m| drop(m.passo(&regras, 0.0, false, TIQUE)));
    }
}

/// O fogareiro ao alcance da arma, se houver.
#[derive(Resource, Default)]
pub struct Brasa(pub Option<Vec3>);

/// Pôr a arma na brasa. É o mesmo botão de pegar e olhar: se houver outra coisa ao alcance, ela vem primeiro.
#[allow(clippy::too_many_arguments)]
fn forja(c: Res<Comando>, (regras, build, armas): (Res<Regras>, Res<Build>, Res<Armas>), fornos: Res<Fornos>, bolsa: Res<Bolsa>, fala: Res<Fala>, afago: Res<Afago>, mut b: ResMut<Brasa>, heroi: Single<(&mut Heroi, &Transform)>, mut fios: Query<(&Fio, &mut Materia)>, mut fato: MessageWriter<Fato>, mut treino: MessageWriter<Treino>, mut faiscas: MessageWriter<Faiscas>, mut voz: MessageWriter<Voz>) {
    let (mut h, t) = heroi.into_inner();
    let perto = fornos.0.iter().map(|f| f.pos).find(|p| p.xz().distance(t.translation.xz()) < 1.5);
    let fria = fios.iter().any(|(f, m)| f.arma == h.arma && m.temp < 480.0);
    // com uma peça no bolso, a forja vem antes de olhar para o fogo e lembrar de alguma coisa
    let melhora = build.pode_melhorar(&armas.armas[h.arma].id);
    let mao_livre = h.estado == Estado::Livre && bolsa.perto.is_none() && (melhora || fala.perto.is_none()) && afago.perto.is_none();
    let vale = perto.filter(|_| mao_livre && (fria || melhora));
    if b.0 != vale {
        b.0 = vale;
    }
    if let (true, Some(p)) = (c.olha, vale) {
        h.frente = (p - t.translation).with_y(0.0).normalize_or(h.frente);
        h.gesto(Gesto::Forja);
    }
    if h.fez.take_if(|g| *g == Gesto::Forja).is_some() {
        for (_, mut m) in fios.iter_mut().filter(|f| f.0.arma == h.arma) {
            m.forja(&regras, FORNADA);
        }
        fato.write(Fato("forjou".into()));
        treino.write(Treino { que: "fogo".into(), quanto: 8.0 });
        let onde = t.translation + h.frente * 0.9 + Vec3::Y * 1.0;
        faiscas.write(Faiscas { onde, dir: Vec3::Y, quantas: 18, forca: 3.0, brasa: 0.0 });
        voz.write(Voz { qual: "acende", onde, volume: 0.7 });
    }
}

/// Como as coisas estão agora: alguns ganhos da build dependem disso.
#[allow(clippy::too_many_arguments)]
fn nota(mut a: ResMut<Agora>, armas: Res<Armas>, fornos: Res<Fornos>, chao: Res<Chao>, afago: Res<Afago>, h: Single<(&Heroi, &Vida, &Transform)>, q: Query<(&Fio, &Materia)>, coisas: Query<(&Materia, &GlobalTransform), (With<Presenca>, Without<Heroi>)>, bichos: Query<&Transform, With<Bicho>>) {
    let (h, v, t) = *h;
    let aqui = t.translation;
    let novo = Agora {
        quente: q.iter().any(|(f, m)| f.arma == h.arma && (m.temp > QUENTE || m.arde)),
        fogo: fornos.0.iter().any(|f| f.pos.xz().distance(aqui.xz()) < 3.0) || chao.perto(aqui, 3.0).into_iter().any(|i| chao.cel[i].arde) || coisas.iter().any(|(m, t)| m.arde && t.translation().distance(aqui) < 3.5),
        pouca_vida: v.fracao() < 0.35,
        bando: afago.apegado.and_then(|e| bichos.get(e).ok()).is_some_and(|b| b.translation.distance(aqui) < 8.0),
        arma: armas.armas[h.arma].id.clone(),
    };
    a.set_if_neq(novo);
}

/// O meio da parte que corta, no mundo.
fn onde_esta(armas: Res<Armas>, mut q: Query<(&Fio, &GlobalTransform, &mut Preso)>) {
    for (f, t, mut p) in &mut q {
        let m = &armas.armas[f.arma].maos[f.mao as usize];
        p.onde = t.transform_point(m.pe.lerp(m.ponta, 0.6));
    }
}
