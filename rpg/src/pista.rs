//! Pistas dos povos que ainda não abriram: num canto de um andar qualquer, alguma coisa que não é dali.
//!
//! Folha nascendo entre lajes, sal arrumado em volta de um vaso, lamparina apagada, pegadas que param no meio, três arcos do tamanho
//! de uma mão. O povo que a próxima vela abre deixa rastro sempre; os outros, às vezes. Quem já abriu não precisa mais de pista.
//!
//! São só vistas: não têm corpo, não entram no save e saem de um dado só delas, para não mudar o resto do andar.
use bevy::prelude::*;

use crate::andar::{Dado, Povo, POVOS, SORTEADOS};
use crate::cena::DoAndar;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::heroi::Heroi;
use crate::jornada::Jornada;
use crate::mapa::{Mapa, Piso};
use crate::verde::Verde;

/// De que povo é (1 Selvara … 5 Aureon), e se alguém já parou para olhar.
#[derive(Component)]
pub struct Pista(u32, bool);

/// De quão perto se repara nela.
const PERTO: f32 = 1.5;

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, poe).add_systems(Update, repara.in_set(Fase::Mostrar));
}

/// Quais pistas este andar tem, e onde. Sempre no pé de uma parede do norte, que é a que se vê inteira.
fn sorteia(mapa: &Mapa, povo: &Povo, j: &Jornada) -> Vec<(u32, Vec3)> {
    if j.andar >= SORTEADOS {
        return vec![];
    }
    let d = &mut Dado::novo(j.semente, 7000 + j.andar as u64);
    let longe = |p: Vec3, q: Vec3, r: f32| p.xz().distance(q.xz()) > r;
    let mut lugares: Vec<Vec3> = mapa
        .todos(Piso::Chao)
        .filter(|c| mapa.piso(*c + IVec2::NEG_Y) == Piso::Parede && [IVec2::X, IVec2::NEG_X, IVec2::Y].iter().all(|v| mapa.piso(*c + *v) == Piso::Chao))
        .map(|c| mapa.centro(c))
        .filter(|p| mapa.resolve(*p, 0.4).distance(*p) < 0.05 && longe(*p, mapa.entrada, 3.0) && mapa.boca.is_none_or(|b| longe(*p, b, 2.5)))
        .filter(|p| povo.coisas.iter().all(|c| p.xz().distance(c.1) > 0.9) && povo.imagens.iter().all(|i| longe(*p, i.onde, 2.0)))
        .collect();
    let mut sai = vec![];
    let fechados = POVOS.iter().map(|p| p.0).filter(|v| *v > j.acesas);
    for (i, v) in fechados.enumerate() {
        if lugares.is_empty() || sai.len() == 2 {
            break;
        }
        if i == 0 || d.chance(0.22) {
            let p = lugares.swap_remove(d.entre(0, lugares.len() as i32 - 1) as usize);
            lugares.retain(|q| longe(*q, p, 5.0));
            sai.push((v, p));
        }
    }
    sai
}

pub fn poe(mut cmd: Commands, mapa: Res<Mapa>, povo: Res<Povo>, j: Res<Jornada>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    let quais = sorteia(&mapa, &povo, &j);
    if quais.is_empty() {
        return;
    }
    let mat = mats.add(StandardMaterial { perceptual_roughness: 0.9, reflectance: 0.1, ..default() });
    for (v, p) in quais {
        let d = &mut Dado::novo(p.x * 5.1 + p.z, 7100);
        cmd.spawn((Pista(v, false), Mesh3d(malhas.add(desenha(v, d).malha())), MeshMaterial3d(mat.clone()), Transform::from_translation(p), DoAndar, crate::foto::Cenario));
    }
}

/// A parede fica em -Z, a meio metro da origem.
fn desenha(v: u32, d: &mut Dado) -> Verde {
    let em = Vec3::new;
    let mut m = Verde::default();
    match v {
        1 => {
            // a laje levantou, e veio folha
            for k in 0..13 {
                let g = k as f32 * 0.7 + d.de(-0.2, 0.2);
                let pe = em(d.de(-0.25, 0.25), 0.0, -0.22 + d.de(-0.1, 0.1));
                let ponta = pe + em(g.cos() * d.de(0.18, 0.36), d.de(0.16, 0.42), g.sin().abs() * d.de(0.05, 0.25));
                m = m.folha(pe, ponta, 0.17, if k % 3 == 0 { "8fb4c4" } else { "58b48c" });
            }
            for x in [-0.12, 0.10] {
                let topo = em(x + d.de(-0.05, 0.05), d.de(0.44, 0.60), -0.20);
                m = m.cano(&[(em(x, 0.0, -0.22), 0.026), (topo, 0.022)], 4, "58b48c").bola(topo, Vec3::splat(0.065), "f7bd6a");
            }
        }
        2 => {
            // alguém arrumou isto: um vaso virado para a parede, e o sal em volta, em ordem
            m = m.cano(&[(em(0.0, 0.0, -0.18), 0.13), (em(0.0, 0.17, -0.18), 0.19), (em(0.0, 0.25, -0.18), 0.14), (em(0.0, 0.29, -0.18), 0.17), (em(0.0, 0.28, -0.18), 0.0)], 10, "b86048");
            for k in 0..9 {
                let g = std::f32::consts::PI * k as f32 / 8.0;
                let alto = if k % 2 == 0 { 0.15 } else { 0.08 };
                let p = em(g.cos() * 0.46, 0.0, -0.18 + g.sin() * 0.40);
                m = m.cano(&[(p, 0.045), (p + Vec3::Y * alto * 0.7, 0.038), (p + Vec3::Y * alto, 0.0)], 4, "f4d8c0");
            }
        }
        3 => {
            // lamparina caída, com o vidro inteiro e nada dentro
            m = m.cano(&[(em(-0.34, 0.05, -0.20), 0.045), (em(0.18, 0.06, -0.10), 0.042)], 5, "a8794a").cano(&[(em(-0.36, 0.05, -0.20), 0.12), (em(-0.30, 0.05, -0.195), 0.12)], 8, "7e5638");
            m = m.bola(em(0.30, 0.12, -0.08), Vec3::splat(0.17), "8fb4c4").bola(em(0.26, 0.22, -0.02), Vec3::splat(0.05), "d6e6da");
            // e os cacos de uma que quebrou
            for _ in 0..5 {
                let p = em(d.de(-0.2, 0.45), 0.0, d.de(0.08, 0.30));
                m = m.cano(&[(p, 0.05), (p + em(d.de(-0.03, 0.03), d.de(0.08, 0.16), 0.0), 0.0)], 3, "8fb4c4");
            }
        }
        4 => {
            // pó, e pegadas que saem da parede e param
            for _ in 0..12 {
                m = m.bola(em(d.de(-0.35, 0.35), 0.0, -0.36 + d.de(0.0, 0.22)), em(d.de(0.05, 0.12), d.de(0.015, 0.05), d.de(0.05, 0.10)), "c0b0ac");
            }
            for k in 0..5 {
                let lado = if k % 2 == 0 { 0.09 } else { -0.09 };
                m = m.bola(em(lado, 0.005, -0.10 + k as f32 * 0.30), em(0.055, 0.012, 0.12), "c0b0ac");
            }
        }
        _ => {
            // três arcos, um atrás do outro, e um pedaço rasgado de mapa
            for i in 0..3 {
                let (z, r) = (0.02 - 0.14 * i as f32, 0.12 + 0.03 * i as f32);
                let mut linha = vec![(em(-r, 0.0, z), 0.022)];
                linha.extend((0..=6).map(|k| {
                    let g = std::f32::consts::PI * k as f32 / 6.0;
                    (em(-g.cos() * r, 0.16 + g.sin() * r, z), 0.022)
                }));
                linha.push((em(r, 0.0, z), 0.022));
                m = m.cano(&linha, 4, if i == 1 { "d0a878" } else { "d6e6da" });
            }
            m = m.folha(em(0.24, 0.012, 0.22), em(0.52, 0.014, 0.10), 0.16, "f4d8c0");
        }
    }
    m
}

fn repara(heroi: Single<&Transform, With<Heroi>>, mut q: Query<(&mut Pista, &Transform)>, mut fato: MessageWriter<Fato>) {
    for (mut p, _) in q.iter_mut().filter(|x| !x.0.1 && x.1.translation.distance(heroi.translation) < PERTO) {
        p.1 = true;
        fato.write(Fato(format!("viu:pista_{}", p.0)));
    }
}

#[cfg(test)]
mod testes {
    use super::*;
    use crate::andar::{Andar, Rota};

    fn andar(semente: f32, n: usize, acesas: u32) -> Vec<(u32, Vec3)> {
        let j = Jornada { semente, andar: n, rota: Rota::nova(semente, acesas), acesas, ..default() };
        let a = Andar::de(semente, n, j.rota, &crate::coisa::Catalogo::carrega());
        sorteia(&a.mapa, &a.povo, &j)
    }

    #[test]
    fn so_quem_ainda_nao_abriu_deixa_pista() {
        let mut com = 0;
        for s in 0..12 {
            for acesas in 0..7 {
                for n in 0..3 {
                    let p = andar(s as f32 * 7.3, n, acesas);
                    assert!(p.len() <= 2 && p.iter().all(|x| x.0 > acesas && x.0 <= 5));
                    // o próximo a abrir é sempre o primeiro da lista
                    assert!(p.first().is_none_or(|x| x.0 == acesas + 1));
                    com += (acesas < 5 && !p.is_empty()) as u32;
                }
            }
        }
        // quase todo andar tem parede livre para uma
        assert!(com > 12 * 5 * 3 * 8 / 10, "{com}");
    }

    #[test]
    fn a_mesma_descida_tem_as_mesmas_pistas_e_a_nave_nao_tem() {
        assert_eq!(andar(9.0, 1, 0), andar(9.0, 1, 0));
        assert!(andar(9.0, SORTEADOS, 0).is_empty());
    }
}
