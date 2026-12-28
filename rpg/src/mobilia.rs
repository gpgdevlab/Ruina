//! O que faz de uma sala uma casa: cama, mesa, fogão, estante, baú, e os enfeites que ninguém tira do lugar.
//!
//! Móvel é coisa como as outras (`coisa.rs`): tem peso, queima, quebra e fica guardado na partida. Aqui está só o desenho de cada um,
//! que muda com o povo que mora ali, e o que há dentro de um baú. Enfeite (tapete, varal, poço, janela) é cenário.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::andar::{Dado, Povo};
use crate::cena::DoAndar;
use crate::coisa::{Catalogo, Poe, Quebrou};
use crate::comando::Fase;
use crate::materia::Regras;
use crate::verde::Verde;

/// Os móveis, pelo id em `coisas.json`.
pub const MOVEIS: [&str; 7] = ["cama", "mesa", "banco", "fogao", "estante", "bau", "jarro"];

/// Quem cuida desta casa se importa com isto?
pub fn e_da_casa(id: &str) -> bool {
    MOVEIS.contains(&id)
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Enfeite {
    /// meia largura e meio comprimento
    Tapete(f32, f32),
    /// corda com roupa pendurada, deste comprimento
    Varal(f32),
    /// o poço da rua, com este raio
    Poco(f32),
    /// na parede do fundo: um retrato, uma janela acesa ou uma apagada
    Quadro,
    Janela(bool),
    /// capacho e dois batentes, na porta de uma casa
    Batente,
}

/// Madeira escura e clara, pano, barra do pano, e o metal ou barro de cada povo.
struct Jeito {
    pau: &'static str,
    claro: &'static str,
    pano: [&'static str; 3],
    duro: &'static str,
}

const JEITOS: [Jeito; 6] = [
    Jeito { pau: "5a3a2a", claro: "7e5638", pano: ["8f4448", "f7bd6a", "5a7a9e"], duro: "4a4454" },
    Jeito { pau: "5a4430", claro: "8a6a44", pano: ["4c7a44", "a8b85c", "d0a878"], duro: "7e5638" },
    Jeito { pau: "80705e", claro: "a2947c", pano: ["5a8c80", "f0e6cc", "b86048"], duro: "a8794a" },
    Jeito { pau: "3c3c4c", claro: "66707c", pano: ["34687c", "d6e6da", "5a7a9e"], duro: "2a2a34" },
    Jeito { pau: "424248", claro: "74747a", pano: ["90908f", "dededa", "5a5a60"], duro: "2e2e32" },
    Jeito { pau: "8c6e3c", claro: "d0a878", pano: ["8c3a34", "f0ecd8", "5a7a9e"], duro: "ccc4b0" },
];

fn em(x: f32, y: f32, z: f32) -> Vec3 {
    Vec3::new(x, y, z)
}

/// O desenho de um móvel, com o pé em zero e a frente para +Z. `None`: não é móvel.
pub fn movel(id: &str, casa: usize, semente: f32) -> Option<Verde> {
    let j = &JEITOS[casa.min(5)];
    let mut d = Dado::novo(semente, 61);
    let v = Verde::default();
    Some(match id {
        "cama" => cama(v, j, casa, &mut d),
        "mesa" => mesa(v, j, casa, &mut d),
        "banco" => match casa {
            // um toco, com a casca
            1 => v.cano(&[(Vec3::ZERO, 0.19), (Vec3::Y * 0.34, 0.17), (Vec3::Y * 0.36, 0.0)], 8, j.pau).cano(&[(Vec3::Y * 0.355, 0.14), (Vec3::Y * 0.365, 0.0)], 8, j.claro),
            // almofada
            2 => v.bola(em(0.0, 0.12, 0.0), em(0.24, 0.12, 0.24), j.pano[d.entre(0, 2) as usize]),
            _ => {
                let mut v = v.cano(&[(Vec3::Y * 0.30, 0.19), (Vec3::Y * 0.36, 0.19), (Vec3::Y * 0.361, 0.0)], 8, j.claro);
                for k in 0..if casa == 4 { 2 } else { 3 } {
                    let (s, c) = (k as f32 * 2.09).sin_cos();
                    v = v.cano(&[(em(s * 0.16, 0.0, c * 0.16), 0.025), (em(s * 0.11, 0.31, c * 0.11), 0.025)], 4, j.pau);
                }
                v
            }
        },
        "fogao" => {
            let barro = if matches!(casa, 1 | 2) { "a8794a" } else { j.duro };
            let v = v.caixa(em(0.0, 0.32, 0.0), em(0.86, 0.64, 0.62), barro).caixa(em(0.0, 0.67, 0.0), em(0.94, 0.07, 0.70), j.claro);
            // a boca, com brasa dentro
            let v = v.caixa(em(-0.12, 0.27, 0.30), em(0.40, 0.30, 0.04), "120c18").caixa(em(-0.12, 0.18, 0.325), em(0.32, 0.09, 0.02), "ff7a2a").caixa(em(-0.14, 0.20, 0.337), em(0.16, 0.05, 0.02), "f7bd6a");
            // panela no fogo, chaminé atrás
            let v = v.cano(&[(em(-0.18, 0.70, 0.04), 0.14), (em(-0.18, 0.86, 0.04), 0.17), (em(-0.18, 0.86, 0.04), 0.13), (em(-0.18, 0.80, 0.04), 0.0)], 8, "3a3040").cano(&[(em(-0.18, 0.83, 0.04), 0.13), (em(-0.18, 0.835, 0.04), 0.0)], 8, "b86048");
            v.cano(&[(em(0.26, 0.70, -0.14), 0.09), (em(0.26, 1.55, -0.18), 0.075), (em(0.26, 1.56, -0.18), 0.10), (em(0.26, 1.62, -0.18), 0.10)], 6, barro)
        }
        "estante" => {
            let mut v = v;
            for x in [-0.48, 0.48] {
                v = v.caixa(em(x, 0.66, 0.0), em(0.06, 1.32, 0.32), j.pau);
            }
            v = v.caixa(em(0.0, 0.66, -0.14), em(0.94, 1.30, 0.03), j.pau);
            let falta = if casa == 4 { d.entre(0, 3) } else { -1 };
            for p in 0..4 {
                if p == falta {
                    continue;
                }
                let y = 0.05 + p as f32 * 0.41;
                v = v.caixa(em(0.0, y, 0.0), em(0.94, 0.05, 0.32), j.claro);
                if p == 3 && !d.chance(0.6) {
                    continue;
                }
                // livro, pote, tigela: cada prateleira do seu jeito
                let mut x = -0.40;
                while x < 0.38 {
                    let cor = *d.um(&["8f4448", "5a7a9e", "d0a878", "58b48c", "c0b0ac", "b86048", "a8794a"]);
                    let cor = if casa == 4 { *d.um(&["5a5a60", "90908f", "dededa"]) } else { cor };
                    match d.entre(0, 3) {
                        0 | 1 => {
                            let (w, h) = (d.de(0.05, 0.09), d.de(0.18, 0.28));
                            v = v.caixa(em(x + w * 0.5, y + 0.025 + h * 0.5, 0.02), em(w, h, 0.20), cor);
                            x += w + 0.01;
                        }
                        2 => {
                            v = v.cano(&[(em(x + 0.08, y + 0.03, 0.02), 0.05), (em(x + 0.08, y + 0.12, 0.02), 0.08), (em(x + 0.08, y + 0.21, 0.02), 0.045), (em(x + 0.08, y + 0.24, 0.02), 0.055)], 7, cor);
                            x += 0.19;
                        }
                        _ => x += 0.13,
                    }
                }
            }
            v
        }
        "bau" => {
            let v = v.caixa(em(0.0, 0.17, 0.0), em(0.70, 0.32, 0.42), j.claro).caixa(em(0.0, 0.37, 0.0), em(0.74, 0.10, 0.46), j.pau);
            let v = [-0.24, 0.24].into_iter().fold(v, |v, x| v.caixa(em(x, 0.21, 0.0), em(0.06, 0.43, 0.48), if casa == 0 { "a8794a" } else { j.duro }));
            v.caixa(em(0.0, 0.31, 0.225), em(0.10, 0.12, 0.05), "f7bd6a")
        }
        "jarro" => {
            let barro = *d.um(&["b86048", "a8794a", j.duro]);
            let v = v.cano(&[(Vec3::ZERO, 0.11), (Vec3::Y * 0.14, 0.20), (Vec3::Y * 0.32, 0.21), (Vec3::Y * 0.44, 0.12), (Vec3::Y * 0.50, 0.14), (Vec3::Y * 0.49, 0.10), (Vec3::Y * 0.42, 0.0)], 9, barro);
            v.cano(&[(Vec3::Y * 0.30, 0.216), (Vec3::Y * 0.35, 0.208)], 9, j.pano[1])
        }
        // o que cura também muda de mão em mão, e nunca é um pote igual ao outro
        "unguento" => {
            let (barro, tampa) = (*d.um(&["a8794a", "b86048", "c0b0ac"]), *d.um(&["8f4448", "5a7a9e", "d0a878"]));
            v.cano(&[(Vec3::ZERO, 0.055), (em(0.0, 0.03, 0.0), 0.085), (em(0.0, 0.085, 0.0), 0.080), (em(0.0, 0.10, 0.0), 0.060)], 8, barro).cano(&[(em(0.0, 0.095, 0.0), 0.076), (em(0.0, 0.125, 0.0), 0.066), (em(0.0, 0.135, 0.0), 0.0)], 8, tampa).cano(&[(em(0.0, 0.045, 0.0), 0.088), (em(0.0, 0.065, 0.0), 0.088)], 8, "58b48c")
        }
        "favo" => {
            let v = v.caixa(em(0.0, 0.05, 0.0), em(0.24, 0.09, 0.18), "a8794a").caixa(em(0.0, 0.085, 0.0), em(0.20, 0.03, 0.14), "e08a50");
            let v = (0..9).fold(v, |v, k| v.bola(em(-0.07 + 0.07 * (k % 3) as f32, 0.10, -0.045 + 0.045 * (k / 3) as f32), em(0.026, 0.014, 0.018), "f7bd6a"));
            v.bola(em(0.11, 0.03, 0.08), em(0.03, 0.03, 0.03), "f7bd6a")
        }
        "cuia" => v.cano(&[(Vec3::ZERO, 0.045), (em(0.0, 0.04, 0.0), 0.095), (em(0.0, 0.11, 0.0), 0.110), (em(0.0, 0.12, 0.0), 0.095), (em(0.0, 0.10, 0.0), 0.0)], 9, "7e5638").cano(&[(em(0.0, 0.104, 0.0), 0.092), (em(0.0, 0.108, 0.0), 0.0)], 8, "4c7a44").cano(&[(em(0.0, 0.06, 0.0), 0.104), (em(0.0, 0.08, 0.0), 0.108)], 9, "d0a878"),
        _ => return None,
    })
}

/// O que cada povo passa ou bebe quando se machuca.
pub fn remedio(casa: usize) -> &'static str {
    ["unguento", "favo", "cuia", "cuia", "unguento", "favo"][casa.min(5)]
}

fn cama(v: Verde, j: &Jeito, casa: usize, d: &mut Dado) -> Verde {
    let (pano, dobra) = if d.chance(0.6) { (j.pano[0], j.pano[1]) } else { (j.pano[2], j.pano[1]) };
    let feita = d.chance(0.6);
    // o colchão, o travesseiro, e a coberta até onde alguém a deixou
    let ate = if feita { -0.42 } else { d.de(-0.1, 0.35) };
    let roupa = |v: Verde, y: f32, l: f32| {
        let v = v.caixa(em(0.0, y, 0.0), em(l, 0.16, 1.78), "f4d8c0").caixa(em(0.0, y + 0.11, -0.70), em(l * 0.62, 0.10, 0.28), "d6e6da");
        let v = v.caixa(em(0.0, y + 0.03, (0.92 + ate) * 0.5), em(l + 0.06, 0.18, 0.92 - ate), pano).caixa(em(0.0, y + 0.035, ate + 0.06), em(l + 0.07, 0.19, 0.12), dobra);
        if feita { v } else { v.caixa(em(l * 0.18, y + 0.13, ate + 0.16), em(l * 0.5, 0.10, 0.26), pano) }
    };
    match casa {
        // folha seca amontoada, com raiz em volta
        1 => {
            let mut v = v.bola(em(0.0, 0.12, 0.0), em(0.46, 0.12, 0.92), "8a6a44").bola(em(0.0, 0.17, 0.0), em(0.36, 0.14, 0.80), "a8b85c");
            for k in 0..18 {
                let (s, c) = (k as f32 / 18.0 * std::f32::consts::TAU).sin_cos();
                let p = em(s * 0.40, 0.14, c * 0.84);
                v = v.folha(p, p + em(s * 0.16, d.de(0.02, 0.12), c * 0.16), 0.16, crate::verde::FOLHAS[k % 3]);
            }
            v.bola(em(0.0, 0.28, -0.60), em(0.22, 0.09, 0.14), "d0a878").caixa(em(0.0, 0.27, 0.30), em(0.74, 0.07, 0.90), pano)
        }
        // esteira no chão e um rolo de pano
        2 => {
            let v = v.caixa(em(0.0, 0.04, 0.0), em(0.92, 0.08, 1.88), "a2947c").caixa(em(0.0, 0.10, 0.0), em(0.82, 0.08, 1.74), j.pano[1]);
            let v = (0..4).fold(v, |v, k| v.caixa(em(0.0, 0.115, -0.30 + k as f32 * 0.32), em(0.84, 0.07, 0.10), if k % 2 == 0 { pano } else { j.pano[2] }));
            v.cano(&[(em(-0.40, 0.20, -0.72), 0.0), (em(-0.38, 0.20, -0.72), 0.10), (em(0.38, 0.20, -0.72), 0.10), (em(0.40, 0.20, -0.72), 0.0)], 7, j.pano[0])
        }
        _ => {
            let mut v = v;
            // da Ruína: um pé a menos, e uma pilha de papel no lugar dele
            for (k, (x, z)) in [(-0.42, -0.90), (0.42, -0.90), (-0.42, 0.90), (0.42, 0.90)].into_iter().enumerate() {
                v = if casa == 4 && k == 3 { v.caixa(em(x - 0.02, 0.10, z - 0.04), em(0.22, 0.20, 0.18), "dededa") } else { v.caixa(em(x, 0.16, z), em(0.07, 0.32, 0.07), j.pau) };
            }
            v = v.caixa(em(0.0, 0.24, 0.0), em(0.92, 0.08, 1.86), j.claro);
            v = roupa(v, 0.34, 0.84);
            match casa {
                // cabeceira alta e um dossel de cobertor
                3 => {
                    v = v.caixa(em(0.0, 0.62, -0.93), em(0.94, 1.10, 0.06), j.pau);
                    v.caixa(em(0.0, 1.20, -0.66), em(1.02, 0.06, 0.60), j.pano[0]).caixa(em(0.0, 1.10, -0.37), em(1.02, 0.22, 0.04), j.pano[1])
                }
                // três arcos na cabeceira
                5 => (0..3).fold(v, |v, i| {
                    let r = 0.44 - 0.13 * i as f32;
                    let arco: Vec<(Vec3, f32)> = (0..=8).map(|k| (k as f32 / 8.0 * std::f32::consts::PI).sin_cos()).map(|(s, c)| (em(c * r, 0.38 + s * r * 1.2, -0.92), 0.028)).collect();
                    v.cano(&arco, 4, if i == 1 { "f0ecd8" } else { "d0a878" })
                }),
                _ => v.caixa(em(0.0, 0.44, -0.93), em(0.94, 0.52, 0.06), j.pau).caixa(em(0.0, 0.34, 0.93), em(0.94, 0.28, 0.05), j.pau),
            }
        }
    }
}

fn mesa(v: Verde, j: &Jeito, casa: usize, d: &mut Dado) -> Verde {
    let alto = if casa == 2 { 0.30 } else { 0.58 };
    let mut v = v.caixa(em(0.0, alto, 0.0), em(1.20, 0.07, 0.76), j.claro).caixa(em(0.0, alto + 0.038, 0.0), em(0.34, 0.012, 0.78), j.pano[0]);
    for (k, (x, z)) in [(-0.52, -0.30), (0.52, -0.30), (-0.52, 0.30), (0.52, 0.30)].into_iter().enumerate() {
        if casa != 4 || k != 1 {
            v = v.caixa(em(x, alto * 0.5, z), em(0.07, alto, 0.07), j.pau);
        }
    }
    let y = alto + 0.04;
    // mesa posta: pratos, uma caneca e o que sobrou do jantar
    for (x, z) in [(-0.38, 0.18), (0.38, -0.16), (0.36, 0.20)] {
        if d.chance(0.7) {
            v = v.cano(&[(em(x, y, z), 0.05), (em(x, y + 0.03, z), 0.12), (em(x, y + 0.015, z), 0.0)], 8, "d6e6da");
            if d.chance(0.5) {
                v = v.bola(em(x, y + 0.04, z), em(0.06, 0.035, 0.06), *d.um(&["b86048", "a8794a", "f7bd6a"]));
            }
        }
    }
    if casa == 5 {
        // o mapa que ainda está sendo feito
        return v.caixa(em(-0.05, y + 0.01, -0.06), em(0.62, 0.015, 0.46), "f0ecd8").cano(&[(em(-0.25, y + 0.03, -0.15), 0.010), (em(-0.02, y + 0.03, 0.02), 0.010), (em(0.18, y + 0.03, -0.12), 0.010)], 4, "8c3a34");
    }
    let x = d.de(-0.2, 0.2);
    v.cano(&[(em(x, y, -0.10), 0.07), (em(x, y + 0.16, -0.10), 0.055), (em(x, y + 0.20, -0.10), 0.075), (em(x, y + 0.18, -0.10), 0.0)], 7, j.duro)
}

/// Uma peça de roupa pendurada pela barra de cima.
fn pendurada(v: Verde, p: Vec3, d: &mut Dado, cores: &[&'static str]) -> Verde {
    let cor = *d.um(cores);
    let (torce, cai) = (d.de(-0.05, 0.05), d.de(0.50, 0.70));
    match d.entre(0, 2) {
        // camisa, de braços caídos
        0 => {
            let v = v.lencol(3, 4, |u, k| p + em((u - 0.5) * 0.40, -k * cai * 0.85, torce * k), |_, _| cor);
            [-1.0, 1.0].into_iter().fold(v, |v, x| v.cano(&[(p + em(x * 0.20, -0.02, 0.0), 0.05), (p + em(x * 0.30, -0.24, torce), 0.045), (p + em(x * 0.31, -0.40, torce), 0.045)], 4, cor))
        }
        // calça
        1 => [-1.0, 1.0].into_iter().fold(v, |v, x| v.lencol(2, 4, |u, k| p + em(x * 0.09 + (u - 0.5) * 0.15, -k * cai * 1.2, torce * k), |_, k| if k < 0.12 { "5a3a2a" } else { cor })),
        // lençol
        _ => v.lencol(5, 4, |u, k| p + em((u - 0.5) * 0.60, -k * cai * 1.25, (u * 9.0).sin() * 0.03 + torce * k), |_, k| if k > 0.86 { "f7bd6a" } else { cor }),
    }
}

fn enfeite(e: Enfeite, casa: usize, d: &mut Dado) -> Verde {
    let j = &JEITOS[casa.min(5)];
    let v = Verde::default();
    match e {
        Enfeite::Tapete(x, z) => {
            let (a, b) = (j.pano[0], j.pano[1]);
            let v = v.caixa(em(0.0, 0.008, 0.0), em(x * 2.0, 0.016, z * 2.0), b).caixa(em(0.0, 0.012, 0.0), em(x * 2.0 - 0.16, 0.020, z * 2.0 - 0.16), a);
            let v = v.caixa(em(0.0, 0.016, 0.0), em(x * 1.1, 0.022, z * 1.1), j.pano[2]);
            // franja nas pontas
            (0..(z * 10.0) as i32).fold(v, |v, k| [-1.0, 1.0].into_iter().fold(v, |v, s| v.caixa(em(s * (x + 0.05), 0.008, -z + 0.06 + k as f32 * 0.2), em(0.10, 0.012, 0.06), b)))
        }
        Enfeite::Varal(comp) => {
            let m = comp * 0.5;
            let mut v = v.cano(&[(em(-m, 0.0, 0.0), 0.05), (em(-m, 1.75, 0.0), 0.04)], 5, j.pau).cano(&[(em(m, 0.0, 0.0), 0.05), (em(m, 1.75, 0.0), 0.04)], 5, j.pau);
            let corda = |u: f32| em((u - 0.5) * comp, 1.70 - 0.16 * (u * std::f32::consts::PI).sin(), 0.0);
            v = v.cano(&(0..=6).map(|k| (corda(k as f32 / 6.0), 0.010)).collect::<Vec<_>>(), 3, "f4d8c0");
            let n = (comp / 0.72) as i32;
            for k in 0..n {
                if d.chance(0.85) {
                    v = pendurada(v, corda((k as f32 + 0.6) / (n as f32 + 0.2)), d, &["8f4448", "5a7a9e", "d6e6da", "d0a878", "58b48c", "c0b0ac", "f4d8c0"]);
                }
            }
            v
        }
        Enfeite::Poco(r) => {
            let mut v = v;
            for k in 0..9 {
                let g = k as f32 / 9.0 * std::f32::consts::TAU;
                v = v.bola(em(g.sin() * r, 0.22, g.cos() * r), em(0.24, 0.26, 0.24), if k % 2 == 0 { j.claro } else { j.duro });
            }
            v = v.cano(&[(Vec3::Y * 0.26, r * 0.95), (Vec3::Y * 0.27, 0.0)], 10, "2f5a58").cano(&[(em(0.12, 0.275, 0.05), r * 0.4), (em(0.12, 0.28, 0.05), 0.0)], 8, "8fb4c4");
            for x in [-r, r] {
                v = v.cano(&[(em(x, 0.0, 0.0), 0.06), (em(x, 1.55, 0.0), 0.05)], 5, j.pau);
            }
            // a trave, a corda enrolada e o balde
            v.cano(&[(em(-r - 0.1, 1.50, 0.0), 0.05), (em(r + 0.1, 1.50, 0.0), 0.05)], 5, j.pau).cano(&[(em(-0.14, 1.50, 0.0), 0.09), (em(0.14, 1.50, 0.0), 0.09)], 6, "d0a878").cano(&[(em(0.0, 1.45, 0.0), 0.012), (em(0.0, 0.92, 0.0), 0.012)], 3, "d0a878").cano(&[(em(0.0, 0.70, 0.0), 0.09), (em(0.0, 0.92, 0.0), 0.12)], 7, "a8794a")
        }
        Enfeite::Quadro => {
            let v = v.caixa(em(0.0, 1.30, 0.03), em(0.44, 0.54, 0.05), j.claro).caixa(em(0.0, 1.30, 0.06), em(0.34, 0.44, 0.02), if casa == 4 { "dededa" } else { "5a7a9e" });
            // alguém, de ombros largos. Na Ruína, só a moldura e o papel
            if casa == 4 { v } else { v.bola(em(0.0, 1.36, 0.07), em(0.07, 0.08, 0.02), *d.um(&["b86048", "d0a878", "7e5638"])).bola(em(0.0, 1.17, 0.07), em(0.13, 0.09, 0.02), *d.um(&["8f4448", "c0b0ac", "5a3a2a"])) }
        }
        Enfeite::Janela(_) => v.caixa(em(0.0, 1.32, 0.02), em(0.72, 0.72, 0.05), j.pau).caixa(em(0.0, 0.93, 0.07), em(0.86, 0.07, 0.16), j.claro),
        Enfeite::Batente => {
            let v = v.caixa(em(0.0, 0.010, 0.0), em(1.1, 0.02, 0.60), "a8794a").caixa(em(0.0, 0.014, 0.0), em(0.9, 0.022, 0.40), j.pano[0]);
            [-1.0, 1.0].into_iter().fold(v, |v, x| v.cano(&[(em(x * 0.72, 0.0, 0.0), 0.10), (em(x * 0.72, 0.16, 0.0), 0.14), (em(x * 0.72, 0.17, 0.0), 0.0)], 7, "b86048").bola(em(x * 0.72, 0.30, 0.0), em(0.15, 0.17, 0.15), if casa == 4 { "5a5a60" } else { "58b48c" }))
        }
    }
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, poe).add_systems(Update, abre.in_set(Fase::Mostrar));
}

/// Os enfeites do andar: uma malha só, que não se mexe, e a luz das janelas à parte.
pub fn poe(mut cmd: Commands, povo: Res<Povo>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    if povo.enfeites.is_empty() {
        return;
    }
    let (mut tudo, mut luz) = (Verde::default(), Verde::default());
    for (i, &(e, onde, giro)) in povo.enfeites.iter().enumerate() {
        let mut d = Dado::novo(onde.x * 7.1 + onde.z + i as f32, 62);
        let q = Quat::from_rotation_y(giro);
        let mut v = enfeite(e, povo.casa, &mut d);
        v.gira(q, onde);
        tudo.junta(v);
        if e == Enfeite::Janela(true) {
            let mut v = [-0.16, 0.16].into_iter().fold(Verde::default(), |v, x| [1.18, 1.48].into_iter().fold(v, |v, y| v.caixa(em(x, y, 0.05), em(0.26, 0.24, 0.02), "f7bd6a")));
            v.gira(q, onde);
            luz.junta(v);
        }
    }
    let mat = mats.add(StandardMaterial { perceptual_roughness: 1.0, reflectance: 0.0, ..default() });
    cmd.spawn((Mesh3d(malhas.add(tudo.malha())), MeshMaterial3d(mat), Transform::default(), DoAndar, crate::foto::Cenario));
    if luz.pontos().next().is_some() {
        let acesa = mats.add(StandardMaterial { base_color: Color::BLACK, emissive: LinearRgba::rgb(1.6, 0.85, 0.28), ..default() });
        cmd.spawn((Mesh3d(malhas.add(luz.malha())), MeshMaterial3d(acesa), Transform::default(), NotShadowCaster, DoAndar, crate::foto::Cenario));
    }
}

/// O que se guarda num baú. O mesmo baú tem sempre a mesma coisa dentro.
fn dentro(onde: Vec3) -> &'static str {
    let mut d = Dado::novo(onde.x.round() * 3.0 + onde.z.round(), 63);
    if d.chance(0.22) { d.um(&["prego", "guizo", "fita", "dente"]) } else { d.um(&["marmita", "unguento", "garrafa", "botija", "cuia", "unguento", "favo", "martelinho"]) }
}

/// Baú quebrado larga o que tinha. Queimado, não: queimou junto.
fn abre(mut q: MessageReader<Quebrou>, cat: Res<Catalogo>, regras: Res<Regras>, mut poe: MessageWriter<Poe>) {
    for x in q.read().filter(|x| !x.por_fogo && cat.tipos[x.tipo].id == "bau") {
        let tipo = cat.acha(dentro(x.onde));
        poe.write(Poe { tipo, conteudo: cat.cheio(&regras, tipo), onde: x.onde + Vec3::Y * 0.25, vel: Vec3::Y * 1.2 });
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn todo_movel_tem_desenho_e_cabe_na_caixa_dele() {
        let cat = Catalogo::carrega();
        for id in MOVEIS {
            let t = &cat.tipos[cat.acha(id)];
            assert!(t.fixo_no_mundo, "{id} não cabe no bolso");
            let [x, y, z] = t.tamanho();
            for casa in 0..6 {
                for s in 0..6 {
                    let v = movel(id, casa, s as f32).unwrap();
                    let (a, b) = v.pontos().fold((Vec3::MAX, Vec3::MIN), |(a, b), p| (a.min(p), b.max(p)));
                    assert!(a.y > -0.01 && b.y < y + 0.95 && b.x - a.x < x + 0.40 && b.z - a.z < z + 0.40, "{id} casa {casa}: {a} {b}");
                }
            }
        }
        assert!(movel("garrafa", 0, 0.0).is_none());
        (0..200).for_each(|i| _ = cat.acha(dentro(Vec3::new(i as f32, 0.0, 3.0))));
    }
}
