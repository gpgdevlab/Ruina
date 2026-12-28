//! O desenho das armas que nasceram neste jogo, da peça que as melhora, e o que cada melhoria faz além de números.
//!
//! O modelo já está no espaço do osso da mão, como as de `armas.glb`: o punho em (∓0,031; 0,12; 0) e a lâmina para +Z.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::arma::Fio;
use crate::build::{Build, Dom, Ganhos, Livro, G};
use crate::comando::Fase;
use crate::heroi::{AcaoHeroi, Estado, Heroi};
use crate::impacto::{Impacto, Tipo};
use crate::inimigo::{Especies, Inimigo, Levou};
use crate::luta::{Armas, De};
use crate::manha::Grito;
use crate::materia::{Materia, Regras};
use crate::rastro::Faiscas;
use crate::som::Voz;
use crate::verde::Verde;
use crate::vida::{Causa, Vida};

fn em(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}

/// `no_chao`: deitada, com o meio na origem. Senão, na mão. `None`: não é daqui.
pub fn forma(id: &str, no_chao: bool) -> Option<Verde> {
    let mut v = match id {
        "arpao" => arpao(),
        "sabre" => sabre(),
        "punho_d" => punho(-0.031),
        "punho_e" => punho(0.031),
        "punhos" => {
            let (mut a, mut b) = (punho(-0.031), punho(0.031));
            a.gira(Quat::from_rotation_y(0.4), em(-0.13, -0.10, 0.0));
            b.gira(Quat::from_rotation_y(-0.5), em(0.13, -0.10, 0.02));
            a.junta(b);
            return Some(a);
        }
        "peca" => return Some(peca()),
        _ => return None,
    };
    if no_chao {
        // o meio do comprimento vai para a origem, e a lâmina aponta para +X, um pouco em pé para se ver de cima
        let meio = if id == "arpao" { 0.28 } else { 0.38 };
        v.gira(Quat::IDENTITY, em(0.031, -0.12, -meio));
        v.gira(Quat::from_rotation_y(std::f32::consts::FRAC_PI_2) * Quat::from_rotation_z(0.9), Vec3::ZERO);
    }
    Some(v)
}

fn arpao() -> Verde {
    let p = |z: f32| em(-0.031, 0.12, z);
    let mut v = Verde::default()
        .cano(&[(p(-0.70), 0.0), (p(-0.69), 0.026), (p(0.90), 0.024)], 6, "a8794a")
        .cano(&[(p(-0.10), 0.032), (p(0.10), 0.032)], 6, "5a3a2a")
        .cano(&[(p(-0.70), 0.036), (p(-0.62), 0.036)], 6, "5a7a9e")
        // o ferro: um cone comprido com duas farpas viradas para trás
        .cano(&[(p(0.84), 0.036), (p(0.96), 0.044), (p(1.02), 0.036), (p(1.26), 0.0)], 6, "d6e6da")
        .cano(&[(p(0.76), 0.040), (p(0.84), 0.040)], 6, "8f4448");
    for s in [-1.0, 1.0] {
        v = v.cano(&[(p(1.06) + em(0.0, 0.0, 0.0), 0.026), (p(0.92) + Vec3::Y * s * 0.10, 0.0)], 4, "d6e6da");
        // a corda que sobrou amarrada
        v = v.cano(&[(p(0.78), 0.012), (p(0.66) + Vec3::Y * s * 0.05, 0.010)], 3, "f7bd6a");
    }
    v
}

fn sabre() -> Verde {
    let p = |z: f32, y: f32| em(-0.031, 0.12 + y, z);
    let mut v = Verde::default().cano(&[(p(-0.09, 0.0), 0.024), (p(0.09, 0.0), 0.022)], 6, "8f4448");
    // a lâmina, em pedaços, sobe um pouco para a ponta
    for k in 0..7 {
        let z = 0.17 + k as f32 * 0.10;
        let sobe = 0.055 * (k as f32 / 6.0).powi(2);
        v = v.caixa(p(z, sobe), em(0.016, if k == 6 { 0.030 } else { 0.052 }, 0.104), "d6e6da").caixa(p(z, sobe - 0.022), em(0.020, 0.014, 0.104), "8fb4c4");
    }
    // guarda em concha, e a chave de dar corda no fim do cabo
    v.caixa(p(0.105, 0.0), em(0.09, 0.15, 0.022), "f7bd6a")
        .cano(&[(p(0.09, -0.07), 0.012), (p(0.0, -0.085), 0.012), (p(-0.08, -0.03), 0.012)], 4, "f7bd6a")
        .cano(&[(p(-0.09, 0.0), 0.010), (p(-0.15, 0.0), 0.010)], 4, "a8794a")
        .caixa(p(-0.17, 0.035), em(0.014, 0.05, 0.05), "f7bd6a")
        .caixa(p(-0.17, -0.035), em(0.014, 0.05, 0.05), "f7bd6a")
}

fn punho(x: f32) -> Verde {
    let c = em(x, 0.10, 0.03);
    let mut v = Verde::default()
        .caixa(c, em(0.17, 0.16, 0.20), "5a7a9e")
        .caixa(c + em(0.0, 0.085, -0.02), em(0.14, 0.02, 0.15), "8fb4c4")
        // o punho da manga, dobrado
        .cano(&[(c + em(0.0, 0.0, -0.10), 0.09), (c + em(0.0, 0.0, -0.25), 0.105), (c + em(0.0, 0.0, -0.26), 0.0)], 7, "7e5638")
        .cano(&[(c + em(0.0, 0.0, -0.13), 0.102), (c + em(0.0, 0.0, -0.17), 0.106)], 7, "f7bd6a");
    for k in 0..3 {
        v = v.caixa(c + em((k as f32 - 1.0) * 0.055, 0.02, 0.115), em(0.042, 0.075, 0.05), "d6e6da");
    }
    v
}

fn peca() -> Verde {
    let mut v = Verde::default().cano(&[(Vec3::Y * -0.03, 0.0), (Vec3::Y * -0.03, 0.085), (Vec3::Y * 0.03, 0.085), (Vec3::Y * 0.03, 0.035), (Vec3::Y * 0.01, 0.035), (Vec3::Y * 0.01, 0.0)], 10, "f7bd6a");
    for k in 0..6 {
        let (s, c) = (k as f32 * std::f32::consts::TAU / 6.0).sin_cos();
        v = v.cano(&[(em(s * 0.07, 0.0, c * 0.07), 0.030), (em(s * 0.12, 0.0, c * 0.12), 0.022), (em(s * 0.121, 0.0, c * 0.121), 0.0)], 4, "e08a50");
    }
    v
}

#[derive(Component)]
struct Anel;

/// graus a que o miolo de brasa mantém a arma
const MIOLO: f32 = 360.0;

pub fn plugin(app: &mut App) {
    app.add_systems(Update, dons.in_set(Fase::Agir).after(AcaoHeroi).before(Especies)).add_systems(Update, enfeita.in_set(Fase::Mostrar));
}

/// Cada melhoria deixa um anel da cor dela perto do cabo; cabo comprido é comprido mesmo.
#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn enfeita(mut cmd: Commands, build: Res<Build>, livro: Res<Livro>, armas: Res<Armas>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, novos: Query<(), Added<Fio>>, velhos: Query<Entity, With<Anel>>, mut fios: Query<(Entity, &Fio, &mut Transform)>) {
    if !build.is_changed() && novos.is_empty() {
        return;
    }
    let quer: usize = fios.iter().map(|f| build.melhorias(&armas.armas[f.1.arma].id).len()).sum();
    if quer == velhos.iter().count() && novos.is_empty() {
        return;
    }
    velhos.iter().for_each(|e| cmd.entity(e).despawn());
    for (e, f, mut t) in &mut fios {
        let a = &armas.armas[f.arma];
        let m = &a.maos[f.mao as usize];
        let tem = build.melhorias(&a.id);
        t.scale.z = if tem.iter().any(|i| livro.melhorias[*i].id == "cabo") { 1.16 } else { 1.0 };
        for (k, i) in tem.iter().enumerate() {
            let onde = m.pe.with_z(m.pe.z - 0.03 + k as f32 * 0.075);
            let r = if a.id == "punhos" { 0.115 } else { 0.058 };
            let v = Verde::default().cano(&[(onde - Vec3::Z * 0.02, r), (onde + Vec3::Z * 0.02, r)], 6, &livro.melhorias[*i].cor);
            let mat = mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() });
            cmd.spawn((Anel, Mesh3d(malhas.add(v.malha())), MeshMaterial3d(mat), Transform::default(), NotShadowCaster, ChildOf(e)));
        }
    }
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn dons(
    tempo: Res<Time>,
    (build, livro, armas, regras, ganhos): (Res<Build>, Res<Livro>, Res<Armas>, Res<Regras>, Res<Ganhos>),
    heroi: Single<(&Heroi, &Transform, &mut Vida), Without<Inimigo>>,
    mut fios: Query<(&Fio, &mut Materia)>,
    mut inimigos: Query<(&Transform, &mut Inimigo, &mut Vida)>,
    mut impactos: MessageReader<Impacto>,
    (mut gritos, mut faiscas, mut voz): (MessageWriter<Grito>, MessageWriter<Faiscas>, MessageWriter<Voz>),
) {
    let dt = tempo.delta_secs();
    let (h, ht, mut hv) = heroi.into_inner();
    let a = &armas.armas[h.arma];
    let tem = |d: Dom| build.tem(&livro, &a.id, d);
    let agua = regras.sub("agua");
    for (f, mut m) in &mut fios {
        // o miolo não apaga nem guardado nas costas; molhado, espera secar
        if build.tem(&livro, &armas.armas[f.arma].id, Dom::Brasa) && m.temp < MIOLO && m.cobre[agua] < 0.004 {
            m.temp = (m.temp + 110.0 * dt).min(MIOLO);
        }
        if f.arma == h.arma && f.mao == 0 && hv.viva() && m.cobre[agua] > 0.0005 && tem(Dom::Broto) {
            hv.atual = (hv.atual + 1.8 * dt).min(hv.cheia);
            m.cobre[agua] = (m.cobre[agua] - 0.0012 * dt).max(0.0);
        }
    }
    for i in impactos.read() {
        match i.tipo {
            Tipo::Mata if hv.viva() && i.quem.is_some() && tem(Dom::Bebe) => hv.atual = (hv.atual + 7.0).min(hv.cheia),
            Tipo::Apara if tem(Dom::Espinho) => {
                let Some((t, mut ini, mut v)) = i.quem.and_then(|e| inimigos.get_mut(e).ok()) else { continue };
                v.tira(14.0, Causa::Golpe);
                ini.postura.bate(10.0);
                faiscas.write(Faiscas { onde: t.translation + Vec3::Y * ini.alto * 0.6, dir: Vec3::Y, quantas: 14, forca: 4.0, brasa: 0.0 });
            }
            _ => {}
        }
    }
    if let Estado::Golpe { q, t } = h.estado {
        let hora = armas.golpe(q).bate.first().map_or(9.0, |b| b.0);
        if q.de == De::Pesado && t >= hora && t - dt * ganhos.de(G::Rapido) < hora && dt > 0.0 && tem(Dom::Badalo) {
            let onde = ht.translation;
            gritos.write(Grito { onde, raio: 16.0, sino: true });
            voz.write(Voz { qual: "promessa", onde, volume: 0.9 });
            for (t, mut i, v) in &mut inimigos {
                if i.vivo() && v.viva() && !i.manso && t.translation.distance(onde) < 3.6 {
                    let quebrou = i.postura.bate(20.0);
                    i.levou = Some(Levou { forte: true, quebrou, travou: false, empurra: 1.0 });
                }
            }
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn toda_arma_sem_modelo_em_arquivo_tem_desenho_aqui() {
        let armas = Armas::carrega();
        let de_arquivo = ["facao", "martelo", "lamina_d", "lamina_e"];
        for m in armas.armas.iter().flat_map(|a| &a.maos).filter(|m| !de_arquivo.contains(&m.no.as_str())) {
            let v = forma(&m.no, false).unwrap_or_else(|| panic!("{} sem desenho", m.no));
            // a parte que corta precisa estar dentro do desenho
            let z = v.pontos().fold((9.0f32, -9.0f32), |a, p| (a.0.min(p.z), a.1.max(p.z)));
            assert!(m.pe.z >= z.0 && m.ponta.z <= z.1 + 0.02, "{}: {z:?}", m.no);
        }
        for a in &armas.armas[3..] {
            assert!(forma(&a.id, true).is_some(), "{} largada no chão não aparece", a.id);
        }
    }
}
