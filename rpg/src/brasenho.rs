//! O corpo do brasenho: um lobo de carvão que ainda queima por dentro. A brasa aparece no fundo do pelo, na boca e entre os
//! dedos, e a cor dela sai da temperatura que `materia.rs` calcula: dá para ver de longe quem está aceso e quem a água apagou.
//!
//! Não há animação gravada. O passo sai do tanto que o corpo andou, cada pata planta num ponto do MUNDO e só solta quando
//! chega a vez dela (por isso não patina), e o resto são molas.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::skinning::SkinnedMeshInverseBindposes;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::cena::acaso;
use crate::comando::Fase;
use crate::couro::{arma, descanso, pele, Couro, Espinho, Osso, Tom, Volume};
use crate::fisica::Andador;
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::materia::{Materia, Regras};
use crate::matilha::{Acao, Brasenho};
use crate::molde::{casca, comprido, joelho, Mola, Molde};
use crate::ser::{pelo, Ser};

/// Ossos. As patas vêm depois do rabo, quatro ossos cada uma.
const PEITO: usize = 0;
const LOMBO: usize = 1;
const QUADRIL: usize = 2;
const PESCOCO: usize = 3;
const CABECA: usize = 4;
const QUEIXO: usize = 5;
const ORELHA: usize = 6;
/// beiço de cima: sobe quando ele rosna
const BEICO: usize = 8;
const RABO: usize = 9;
const GOMOS: usize = 5;
const PATA: usize = RABO + GOMOS;
#[cfg(test)]
const TODOS: usize = PATA + 16;
const GOMO: f32 = 0.115;

/// altura do peito, em pé
const EM_PE: f32 = 0.60;
/// línguas de brasa da nuca ao quadril
const CHAMAS: usize = 34;

/// Uma pata em descanso, do lado direito (x positivo): quadril ou ombro, joelho ou cotovelo, tornozelo, planta, ponta do dedo.
const FRENTE: [Vec3; 5] = [Vec3::new(0.105, 0.585, 0.17), Vec3::new(0.128, 0.405, 0.065), Vec3::new(0.120, 0.160, 0.135), Vec3::new(0.120, 0.042, 0.160), Vec3::new(0.122, 0.024, 0.238)];
const TRAS: [Vec3; 5] = [Vec3::new(0.092, 0.605, -0.40), Vec3::new(0.128, 0.395, -0.275), Vec3::new(0.114, 0.205, -0.470), Vec3::new(0.114, 0.042, -0.420), Vec3::new(0.116, 0.024, -0.345)];

/// Lado (−1 esquerda) e pontos de descanso da pata `i`: 0-1 dianteiras, 2-3 traseiras.
fn pata(i: usize) -> (f32, [Vec3; 5]) {
    let l = if i % 2 == 0 { -1.0 } else { 1.0 };
    (l, (if i < 2 { FRENTE } else { TRAS }).map(|p| p * Vec3::new(l, 1.0, 1.0)))
}

fn ossos() -> Vec<Osso> {
    let em = |pai: Option<usize>, x: f32, y: f32, z: f32| Osso { pai, onde: Transform::from_xyz(x, y, z) };
    let mut v = vec![em(None, 0.0, EM_PE, 0.12), em(Some(PEITO), 0.0, 0.625, -0.12), em(Some(LOMBO), 0.0, 0.605, -0.36), em(Some(PEITO), 0.0, 0.70, 0.26), em(Some(PESCOCO), 0.0, 0.885, 0.465), em(Some(CABECA), 0.0, 0.862, 0.505), em(Some(CABECA), -0.052, 0.945, 0.475), em(Some(CABECA), 0.052, 0.945, 0.475), em(Some(CABECA), 0.0, 0.870, 0.560)];
    for i in 0..GOMOS {
        v.push(Osso { pai: Some(if i == 0 { QUADRIL } else { RABO + i - 1 }), onde: rabo(i) });
    }
    for i in 0..4 {
        let (_, p) = pata(i);
        v.extend((0..4).map(|k| Osso { pai: None, onde: comprido(p[k], p[k + 1], Vec3::X) }));
    }
    v
}

fn rabo(i: usize) -> Transform {
    let d = Vec3::new(0.0, -0.30, -0.95).normalize();
    let p = Vec3::new(0.0, 0.655, -0.49) + d * GOMO * i as f32;
    comprido(p, p + d, Vec3::X)
}

/// O corpo inteiro menos o queixo, que abre e por isso é outra peça.
fn corpo() -> Couro {
    let t = |cor: f32, brasa: f32, pelo: f32| Tom { cor: Vec3::new(1.0, 0.95, 0.92) * cor, brasa, pelo };
    let v = |osso, a: [f32; 3], b: [f32; 3], ra, rb, tom| Volume::novo(osso, a.into(), b.into(), ra, rb, tom);
    let (manto, barriga, curto) = (t(1.0, 0.30, 0.085), t(0.85, 0.55, 0.055), t(0.80, 0.14, 0.030));
    let mut x = vec![
        v(PEITO, [0.0, 0.605, 0.20], [0.0, 0.62, -0.04], 0.170, 0.150, manto).largo(0.80).emenda(0.07),
        v(PEITO, [0.0, 0.475, 0.20], [0.0, 0.505, 0.02], 0.105, 0.085, barriga).largo(0.80).emenda(0.08),
        // cernelha: a corcova em cima dos ombros
        v(PEITO, [0.0, 0.735, 0.16], [0.0, 0.715, -0.04], 0.070, 0.055, manto).emenda(0.07),
        v(LOMBO, [0.0, 0.640, -0.04], [0.0, 0.640, -0.28], 0.125, 0.108, manto).largo(0.80).emenda(0.07),
        v(QUADRIL, [0.0, 0.625, -0.30], [0.0, 0.600, -0.43], 0.122, 0.105, manto).largo(0.86).emenda(0.07),
        v(PESCOCO, [0.0, 0.660, 0.23], [0.0, 0.855, 0.42], 0.128, 0.088, t(1.05, 0.38, 0.110)).largo(0.84).emenda(0.08),
        // só a nuca: a cabeça é outra malha, mais fina, e a emenda fica debaixo do pelo
        v(CABECA, [0.0, 0.900, 0.425], [0.0, 0.900, 0.455], 0.080, 0.076, t(1.0, 0.25, 0.060)).emenda(0.05),
    ];
    for i in 0..GOMOS {
        let (a, k) = (rabo(i), i as f32 / (GOMOS - 1) as f32);
        let b = a.translation + a.rotation * Vec3::Y * GOMO;
        x.push(Volume::novo(RABO + i, a.translation, b, 0.040 - 0.016 * k, 0.036 - 0.018 * k, t(0.95, 0.20 + 0.5 * k, 0.075 + 0.03 * (k * PI).sin())).emenda(0.03));
    }
    for i in 0..4 {
        let (_, p) = pata(i);
        let o = PATA + i * 4;
        let tras = i >= 2;
        let (g1, g2, g3) = if tras { (0.098, 0.052, 0.030) } else { (0.078, 0.047, 0.031) };
        x.extend([
            Volume::novo(o, p[0], p[1], g1, g2, t(0.98, 0.16, 0.052)).largo(0.72).emenda(0.055),
            Volume::novo(o + 1, p[1], p[2], g2, g3, curto).largo(0.86).emenda(0.022),
            Volume::novo(o + 2, p[2], p[3], g3 * 0.94, 0.027, t(0.50, 0.0, 0.020)).emenda(0.018),
        ]);
    }
    Couro { volumes: x, espinhos: vec![], grao: 0.0115 }
}

/// Centro do olho e para onde ele olha em descanso.
fn olho(l: f32) -> (Vec3, Quat) {
    (Vec3::new(l * 0.0450, 0.9170, 0.5500), Quat::from_rotation_y(l * 0.44) * Quat::from_rotation_x(-0.05))
}
const OLHO: f32 = 0.0195;

fn cabeca() -> Couro {
    let t = |cor: f32, brasa: f32, pelo: f32| Tom { cor: Vec3::new(1.0, 0.95, 0.92) * cor, brasa, pelo };
    let v = |osso, a: [f32; 3], b: [f32; 3], ra, rb, tom| Volume::novo(osso, a.into(), b.into(), ra, rb, tom);
    let mut x = vec![
        v(CABECA, [0.0, 0.904, 0.450], [0.0, 0.902, 0.522], 0.079, 0.066, t(0.95, 0.12, 0.038)).largo(1.02).emenda(0.04),
        // cana do nariz: desce da testa em degrau, e afina
        v(CABECA, [0.0, 0.893, 0.555], [0.0, 0.882, 0.700], 0.031, 0.0215, t(0.58, 0.0, 0.008)).largo(0.88).emenda(0.026),
        v(CABECA, [0.0, 0.889, 0.722], [0.0, 0.880, 0.728], 0.0185, 0.0160, t(0.14, 0.0, 0.0)).largo(1.20).emenda(0.008),
    ];
    let mut dentes = vec![];
    let marfim = Vec3::new(9.0, 11.5, 9.6);
    for l in [-1.0f32, 1.0] {
        let o = ORELHA + (l > 0.0) as usize;
        x.extend([
            // bochecha cheia de pelo e osso da face
            v(CABECA, [l * 0.060, 0.876, 0.455], [l * 0.042, 0.868, 0.525], 0.042, 0.026, t(1.0, 0.20, 0.050)).emenda(0.030),
            // beiço: cobre os dentes; a beirada é preta
            v(BEICO, [l * 0.0235, 0.872, 0.560], [l * 0.0140, 0.866, 0.702], 0.0215, 0.0170, t(0.50, 0.0, 0.006)).emenda(0.016),
            v(BEICO, [l * 0.0320, 0.8525, 0.545], [l * 0.0185, 0.8500, 0.706], 0.0072, 0.0068, t(0.10, 0.0, 0.0)).emenda(0.008),
            v(CABECA, [l * 0.0130, 0.881, 0.742], [l * 0.0145, 0.879, 0.745], 0.0048, 0.0048, t(0.02, 0.0, 0.0)).emenda(0.004).cava(),
        ]);
        // olho: a órbita afunda, a sobrancelha pesa por cima e as pálpebras fecham uma amêndoa inclinada para o nariz
        let (e, g) = olho(l);
        x.push(Volume::novo(CABECA, e + g * Vec3::Z * 0.010, e + g * Vec3::Z * 0.014, 0.0225, 0.0225, t(0.08, 0.0, 0.0)).emenda(0.008).cava());
        let em = |lado: f32, sobe: f32, fora: f32| {
            let (a, b) = (lado.to_radians() * l, sobe.to_radians());
            e + g * Vec3::new(a.sin() * b.cos(), b.sin(), a.cos() * b.cos()) * OLHO * fora
        };
        let (dentro, fora) = (em(-60.0, -20.0, 1.10), em(62.0, 26.0, 1.08));
        for (cima, meio, r) in [(true, em(-14.0, 33.0, 1.10), 0.0068), (false, em(4.0, -40.0, 1.06), 0.0052)] {
            let tom = t(0.09, 0.0, 0.0);
            x.push(Volume::novo(CABECA, dentro, meio, r * 0.9, r, tom).emenda(0.004));
            x.push(Volume::novo(CABECA, meio, fora, r, r * 0.8, tom).emenda(0.004));
            if cima {
                x.push(Volume::novo(CABECA, em(-44.0, 40.0, 1.36), em(50.0, 66.0, 1.38), 0.0098, 0.0110, t(0.66, 0.0, 0.009)).emenda(0.010));
            }
        }
        x.extend([
            v(o, [l * 0.050, 0.945, 0.468], [l * 0.084, 1.056, 0.434], 0.032, 0.007, t(0.80, 0.08, 0.022)).emenda(0.020),
            v(o, [l * 0.058, 0.968, 0.500], [l * 0.084, 1.040, 0.460], 0.018, 0.005, t(0.25, 0.40, 0.0)).emenda(0.008).cava(),
        ]);
        // dentes atrás do beiço: fechada, só a presa passa dele
        for i in 0..6 {
            let k = i as f32 / 5.0;
            let base = Vec3::new(l * (0.0255 - 0.0110 * k), 0.8600, 0.560 + 0.120 * k);
            dentes.push(Espinho { osso: CABECA, base, ponta: base + Vec3::new(0.0, -0.0150 - 0.003 * acaso(i as f32), 0.001), raio: 0.0052, cor: marfim, brasa: 0.0 });
        }
        let base = Vec3::new(l * 0.0150, 0.8590, 0.697);
        dentes.push(Espinho { osso: CABECA, base, ponta: base + Vec3::new(l * 0.0025, -0.0390, -0.003), raio: 0.0062, cor: marfim, brasa: 0.0 });
        for i in 0..2 {
            let base = Vec3::new(l * (0.0030 + 0.0056 * i as f32), 0.8590, 0.7125 - 0.002 * i as f32);
            dentes.push(Espinho { osso: CABECA, base, ponta: base + Vec3::NEG_Y * 0.0120, raio: 0.0034, cor: marfim, brasa: 0.0 });
        }
    }
    // o céu da boca some no escuro na frente e vira brasa no fundo
    x.push(v(CABECA, [0.0, 0.848, 0.520], [0.0, 0.846, 0.590], 0.022, 0.020, t(0.20, 0.95, 0.0)).emenda(0.006).cava());
    x.push(v(CABECA, [0.0, 0.846, 0.590], [0.0, 0.846, 0.712], 0.019, 0.012, t(0.10, 0.35, 0.0)).emenda(0.004).cava());
    Couro { volumes: x, espinhos: dentes, grao: 0.0055 }
}

/// As quatro patas: malha à parte porque dedo pede grade mais fina que o resto. Carvão por fora, e brasa no vão entre os dedos.
fn patas() -> Couro {
    let (mut volumes, mut espinhos) = (vec![], vec![]);
    let carvao = |cor: f32| Tom { cor: Vec3::new(1.0, 0.96, 0.95) * cor, brasa: 0.0, pelo: 0.0 };
    for i in 0..4 {
        let (l, p) = pata(i);
        let (o, m) = (PATA + i * 4, p[3]);
        // a da frente é maior: é ela que segura a presa
        let g = if i < 2 { 1.12 } else { 1.0 };
        let em = |x: f32, y: f32, z: f32| m + Vec3::new(x, y, z) * g;
        volumes.extend([
            Volume::novo(o + 2, m.lerp(p[2], 0.55), em(0.0, 0.004, 0.002), 0.024, 0.030 * g, Tom { pelo: 0.026, ..carvao(0.60) }).emenda(0.020),
            // peito da pata, coberto de pelo até o meio dos dedos
            Volume::novo(o + 3, em(0.0, 0.002, 0.000), em(0.0, -0.004, 0.030), 0.034 * g, 0.027 * g, Tom { pelo: 0.022, ..carvao(0.50) }).largo(1.22).emenda(0.020),
            // almofada: brasa pura, só se vê pela fresta e quando a pata levanta
            Volume::novo(o + 3, em(0.0, -0.018, 0.000), em(0.0, -0.018, 0.046), 0.022 * g, 0.018 * g, Tom { brasa: 1.0, ..carvao(0.20) }).largo(1.6).emenda(0.004),
        ]);
        for d in 0..4 {
            let x = d as f32 - 1.5;
            // os dois do meio vão à frente; os de fora ficam para trás e abertos
            let (longe, abre) = if d == 1 || d == 2 { (1.0, 0.0155) } else { (0.62, 0.0215) };
            let (a, b) = (em(x * abre * 0.8, -0.004, 0.022), em(x * abre * 1.12, -0.0195, 0.034 + 0.030 * longe));
            // curto e gordo, mais grosso na ponta do que na raiz
            volumes.push(Volume::novo(o + 3, a, a.lerp(b, 0.62) + Vec3::Y * 0.007, 0.0150 * g, 0.0170 * g, Tom { pelo: 0.012, ..carvao(0.46) }).emenda(0.007));
            volumes.push(Volume::novo(o + 3, a.lerp(b, 0.62) + Vec3::Y * 0.004, b, 0.0165 * g, 0.0158 * g, carvao(0.34)).emenda(0.006));
            let dir = Vec3::new(x * 0.10, -0.42, 1.0).normalize();
            espinhos.push(Espinho { osso: o + 3, base: b + dir * 0.010 + Vec3::Y * 0.004, ponta: b + dir * 0.036 * g, raio: 0.0068, cor: Vec3::new(1.1, 1.3, 1.2), brasa: 0.0 });
        }
        if i < 2 {
            // o quinto dedo, que não chega no chão
            let b = m.lerp(p[2], 0.42) + Vec3::new(-l * 0.026, 0.0, 0.004);
            volumes.push(Volume::novo(o + 2, b + Vec3::new(l * 0.010, 0.010, 0.0), b, 0.012, 0.010, Tom { pelo: 0.018, ..carvao(0.50) }).emenda(0.006));
            espinhos.push(Espinho { osso: o + 2, base: b, ponta: b + Vec3::new(-l * 0.004, -0.018, 0.014), raio: 0.0050, cor: Vec3::new(1.1, 1.3, 1.2), brasa: 0.0 });
        }
    }
    Couro { volumes, espinhos, grao: 0.0056 }
}

fn queixo() -> Couro {
    let t = |cor: f32, brasa: f32, pelo: f32| Tom { cor: Vec3::new(1.0, 0.95, 0.92) * cor, brasa, pelo };
    let v = |a: [f32; 3], b: [f32; 3], ra, rb, tom| Volume::novo(0, a.into(), b.into(), ra, rb, tom);
    let mut volumes = vec![
        v([0.0, 0.846, 0.490], [0.0, 0.832, 0.560], 0.031, 0.024, t(0.60, 0.05, 0.020)).largo(1.05).emenda(0.02),
        v([0.0, 0.832, 0.560], [0.0, 0.833, 0.690], 0.024, 0.0150, t(0.46, 0.0, 0.008)).emenda(0.02),
    ];
    let mut espinhos = vec![];
    let marfim = Vec3::new(9.0, 11.5, 9.6);
    for l in [-1.0f32, 1.0] {
        volumes.push(v([l * 0.0230, 0.8460, 0.545], [l * 0.0105, 0.8450, 0.698], 0.0062, 0.0056, t(0.10, 0.0, 0.0)).emenda(0.006));
        for i in 0..5 {
            let k = i as f32 / 4.0;
            let base = Vec3::new(l * (0.0195 - 0.0080 * k), 0.8430, 0.560 + 0.110 * k);
            espinhos.push(Espinho { osso: 0, base, ponta: base + Vec3::new(0.0, 0.0140, 0.001), raio: 0.0046, cor: marfim, brasa: 0.0 });
        }
        let base = Vec3::new(l * 0.0100, 0.8430, 0.692);
        espinhos.push(Espinho { osso: 0, base, ponta: base + Vec3::new(l * 0.0030, 0.0270, 0.002), raio: 0.0054, cor: marfim, brasa: 0.0 });
    }
    // o leito da boca, e nele a língua, que também queima
    volumes.push(v([0.0, 0.856, 0.520], [0.0, 0.852, 0.690], 0.0190, 0.0095, t(0.10, 0.45, 0.0)).emenda(0.004).cava());
    volumes.push(v([0.0, 0.842, 0.530], [0.0, 0.8415, 0.672], 0.0120, 0.0085, t(0.30, 0.80, 0.0)).largo(1.25).emenda(0.004));
    Couro { volumes, espinhos, grao: 0.0052 }
}

/// O olho visto de frente: pupila em fenda, íris de brasa que escurece na borda, o resto quase preto.
fn iris() -> Vec<u8> {
    const N: usize = 96;
    (0..N * N)
        .flat_map(|i| {
            let p = Vec2::new((i % N) as f32, (i / N) as f32) / (N - 1) as f32 * 2.0 - 1.0;
            let (r, g) = (p.length(), p.y.atan2(p.x));
            let risca = 0.75 + 0.25 * (g * 23.0 + (g * 7.0).sin() * 2.0).sin();
            let miolo = 1.0 - degrau(0.50, 0.66, r);
            let fenda = degrau(0.10, 0.17, (p / Vec2::new(1.0, 3.2)).length().max(p.x.abs()) * if p.y.abs() < 0.42 { 1.0 } else { 1.0 + (p.y.abs() - 0.42) * 6.0 });
            let k = miolo * fenda * risca;
            // amarelo perto da pupila, vermelho na borda
            let c = Vec3::new(1.0, 0.70, 0.16).lerp(Vec3::new(0.80, 0.16, 0.02), degrau(0.15, 0.58, r)) * k + Vec3::new(0.020, 0.010, 0.010);
            [c.x, c.y, c.z, 1.0].map(|c| (c.clamp(0.0, 1.0) * 255.0) as u8)
        })
        .collect()
}

#[derive(Resource)]
struct Pecas {
    corpo: Handle<Mesh>,
    patas: Handle<Mesh>,
    cabeca: Handle<Mesh>,
    casca: Handle<Mesh>,
    iris: Handle<Image>,
    queixo: Handle<Mesh>,
    bind: Handle<SkinnedMeshInverseBindposes>,
    bind_queixo: Handle<SkinnedMeshInverseBindposes>,
    chifre: Handle<Mesh>,
    olho: Handle<Mesh>,
    chama: Handle<Mesh>,
    osso: Handle<StandardMaterial>,
    degrade: Handle<Image>,
}

/// Uma pata no mundo: onde está (ou estava) plantada e se está no ar.
#[derive(Clone, Copy, Default)]
struct Pata {
    chao: Vec3,
    de: Vec3,
    no_ar: bool,
    /// passo solto, dado parado para se ajeitar: 0..1
    solto: f32,
}

#[derive(Component)]
struct Esqueleto {
    ossos: Vec<Entity>,
    /// posição de descanso de cada osso, no espaço do bicho
    base: Vec<Transform>,
    chamas: Vec<(Entity, Vec3)>,
    pelo: Handle<Ser>,
    brasa: Handle<StandardMaterial>,
    vidro: Handle<StandardMaterial>,
    olhos: [Entity; 2],
    palpebras: [Entity; 2],
    luz: Entity,
    /// voltas de passo já dadas
    passo: f32,
    patas: [Pata; 4],
    altura: Mola,
    empina: Mola,
    tomba: Mola,
    baixa: Mola,
    abre: Mola,
    curva: Mola,
    olha: (Mola, Mola),
    orelha: Mola,
    rosna: Mola,
    /// pontas do rabo no mundo: agora e no quadro anterior
    rabo: [(Vec3, Vec3); GOMOS],
    vel: Vec3,
    antes: (Vec3, Vec3),
    calor: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, (monta, move_corpo, acende).chain().in_set(Fase::Mostrar));
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut imagens: ResMut<Assets<Image>>, mut binds: ResMut<Assets<SkinnedMeshInverseBindposes>>) {
    // língua de brasa: chapa fina em S, com o miolo mais claro que a ponta
    let chama = {
        let mut m = Molde::default();
        for lado in [1.0f32, -1.0] {
            let n = 8;
            for i in 0..=n {
                let k = i as f32 / n as f32;
                let larg = 0.021 * (1.0 - k).powf(0.8) * (1.0 + 1.1 * (k * PI).sin());
                let meio = Vec3::new(0.0, k * 0.20, -0.13 * k * k - 0.018 * (k * PI * 1.6).sin());
                for (z, f) in [(-larg, 0.75), (0.0, 1.0), (larg, 0.75)] {
                    let grosso = if z == 0.0 { 0.011 * (1.0 - k) } else { 0.0 };
                    m.v(meio + Vec3::new(lado * grosso, 0.0, z), Vec3::new(lado, 0.2, z * 6.0), f);
                }
                if i > 0 {
                    let b = m.pos.len() as u32 - 6;
                    for j in 0..2 {
                        let (p, q, r, s) = (b + j, b + j + 1, b + j + 3, b + j + 4);
                        m.idx.extend(if lado < 0.0 { [p, q, r, q, s, r] } else { [p, r, q, q, r, s] });
                    }
                }
            }
        }
        // o degradê vai pela altura da língua
        let uv: Vec<[f32; 2]> = m.pos.iter().map(|p| [0.5, p[1] / 0.20]).collect();
        m.malha().with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
    };
    // chifre de carvão, curvo para trás e cheio de anéis
    let chifre = {
        let n = 22;
        let perfil: Vec<(f32, f32)> = (0..=n).map(|i| { let k = i as f32 / n as f32; (k * 0.20, 0.021 * (1.0 - k).powf(0.75) * (1.0 + 0.10 * (k * 44.0).sin() * (1.0 - k)) + 0.0008) }).collect();
        let mut m = Molde::default().torno(&perfil, 10, 1.0);
        m.pos.iter_mut().for_each(|p| p[2] -= 3.6 * p[1] * p[1]);
        m.cor.iter_mut().zip(&m.pos).for_each(|(c, p)| *c = { let k = 0.35 + 0.65 * (p[1] / 0.20).clamp(0.0, 1.0); [k, k, k, 1.0] });
        m.malha()
    };
    // brasa: raiz amarela, meio laranja, ponta de carvão quase apagado
    let cores: Vec<u8> = (0..32).flat_map(|i| {
        let k = i as f32 / 31.0;
        [1.0 - 0.80 * k.powf(2.2), (1.0 - k).powf(1.7) * 0.74 + 0.05, (1.0 - k).powf(5.0) * 0.20, 1.0].map(|c| (c * 255.0) as u8)
    }).collect();
    let degrade = imagens.add(Image::new(Extent3d { width: 1, height: 32, depth_or_array_layers: 1 }, TextureDimension::D2, cores, TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD));
    let iris = imagens.add(Image::new(Extent3d { width: 96, height: 96, depth_or_array_layers: 1 }, TextureDimension::D2, iris(), TextureFormat::Rgba8UnormSrgb, RenderAssetUsages::RENDER_WORLD));
    let todos = ossos();
    cmd.insert_resource(Pecas {
        degrade,
        corpo: malhas.add(corpo().malha(8200.0, 0.150, 4.1)),
        patas: malhas.add(patas().malha(26000.0, 0.17, 0.7)),
        cabeca: malhas.add(cabeca().malha(15000.0, 0.155, 2.3)),
        casca: malhas.add(casca(OLHO * 1.045)),
        iris,
        queixo: malhas.add(queixo().malha(15000.0, 0.18, 1.3)),
        bind: binds.add(descanso(&todos)),
        bind_queixo: binds.add(descanso(&todos[QUEIXO..=QUEIXO])),
        chifre: malhas.add(chifre),
        olho: malhas.add({
            // a íris é projetada de frente
            let m = Sphere::new(OLHO).mesh().ico(4).unwrap();
            let uv: Vec<[f32; 2]> = m.attribute(Mesh::ATTRIBUTE_POSITION).unwrap().as_float3().unwrap().iter().map(|p| if p[2] > 0.0 { [0.5 + p[0] / OLHO * 0.5, 0.5 - p[1] / OLHO * 0.5] } else { [0.0, 0.0] }).collect();
            m.with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
        }),
        chama: malhas.add(chama),
        osso: mats.add(StandardMaterial { base_color: Color::srgb(0.62, 0.53, 0.42), perceptual_roughness: 0.55, cull_mode: None, ..default() }),
    });
}

/// Onde nasce a língua `i`: (osso, lugar no espaço do bicho). Da nuca ao quadril em três fileiras: tufo, e não serra.
fn chama(i: usize) -> (usize, Vec3) {
    let k = i as f32 / (CHAMAS - 1) as f32;
    let lado = ((i % 3) as f32 - 1.0) * 0.030 + 0.012 * (acaso(i as f32 * 3.3) - 0.5);
    let z = 0.450 - 0.86 * k;
    // o dorso visto de lado
    let y = match z {
        z if z > 0.16 => 0.800 + (z - 0.16) * 0.55,
        z if z > -0.06 => 0.755 + (z + 0.06) * 0.20,
        z => 0.735 + (z + 0.06) * 0.05,
    };
    let osso = if z > 0.40 { CABECA } else if z > 0.20 { PESCOCO } else if z > -0.05 { PEITO } else if z > -0.30 { LOMBO } else { QUADRIL };
    (osso, Vec3::new(lado, y - 14.0 * lado * lado, z))
}

fn monta(mut cmd: Commands, pecas: Res<Pecas>, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>, q: Query<(Entity, &Brasenho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let pelo = seres.add(pelo(StandardMaterial { base_color: Color::linear_rgb(0.042, 0.027, 0.025), perceptual_roughness: 0.82, reflectance: 0.35, cull_mode: None, ..default() }));
        let brasa = mats.add(StandardMaterial { base_color: Color::linear_rgb(0.05, 0.02, 0.015), emissive: LinearRgba::BLACK, emissive_texture: Some(pecas.degrade.clone()), perceptual_roughness: 0.9, cull_mode: None, ..default() });
        let todos = ossos();
        let base: Vec<Transform> = todos.iter().map(|o| o.onde).collect();
        let v = arma(&mut cmd, e, &todos);
        cmd.spawn((pele(pecas.corpo.clone(), pecas.bind.clone(), v.clone()), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(pecas.cabeca.clone(), pecas.bind.clone(), v.clone()), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(pecas.patas.clone(), pecas.bind.clone(), v.clone()), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(pecas.queixo.clone(), pecas.bind_queixo.clone(), vec![v[QUEIXO]]), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        let em = |osso: usize, p: Vec3| p - base[osso].translation;
        let vidro = mats.add(StandardMaterial { base_color_texture: Some(pecas.iris.clone()), base_color: Color::linear_rgb(0.5, 0.5, 0.5), emissive_texture: Some(pecas.iris.clone()), perceptual_roughness: 0.10, reflectance: 0.6, ..default() });
        let mut olhos = [Entity::PLACEHOLDER; 2];
        let mut palpebras = olhos;
        for (i, l) in [-1.0f32, 1.0].into_iter().enumerate() {
            let (p, g) = olho(l);
            let onde = Transform::from_translation(em(CABECA, p)).with_rotation(g);
            olhos[i] = cmd.spawn((Mesh3d(pecas.olho.clone()), MeshMaterial3d(vidro.clone()), onde, NotShadowCaster, ChildOf(v[CABECA]))).id();
            palpebras[i] = cmd.spawn((Mesh3d(pecas.casca.clone()), MeshMaterial3d(pelo.clone()), onde, NotShadowCaster, ChildOf(v[CABECA]))).id();
            let gira = Quat::from_rotation_z(-l * 0.42) * Quat::from_rotation_x(-0.70);
            cmd.spawn((Mesh3d(pecas.chifre.clone()), MeshMaterial3d(pecas.osso.clone()), Transform::from_translation(em(CABECA, Vec3::new(l * 0.030, 0.958, 0.490))).with_rotation(gira), ChildOf(v[CABECA])));
        }
        let mut chamas: Vec<(Entity, Vec3)> = (0..CHAMAS)
            .map(|i| {
                let (osso, p) = chama(i);
                (cmd.spawn((Mesh3d(pecas.chama.clone()), MeshMaterial3d(brasa.clone()), Transform::from_translation(em(osso, p)), NotShadowCaster, ChildOf(v[osso]))).id(), p)
            })
            .collect();
        // a ponta do rabo é um tição
        for i in 0..5 {
            let ponta = Vec3::new(0.010 * (i as f32 * 2.4).cos(), GOMO * 0.72, 0.010 * (i as f32 * 2.4).sin());
            chamas.push((cmd.spawn((Mesh3d(pecas.chama.clone()), MeshMaterial3d(brasa.clone()), Transform::from_translation(ponta), NotShadowCaster, ChildOf(v[RABO + GOMOS - 1]))).id(), Vec3::NAN));
        }
        let luz = cmd.spawn((PointLight { color: Color::srgb(1.0, 0.45, 0.14), intensity: 0.0, range: 4.5, ..default() }, Transform::from_xyz(0.0, 1.05, -0.05), ChildOf(e))).id();
        cmd.entity(e).insert((crate::aparencia::Propria, Esqueleto {
            ossos: v,
            patas: std::array::from_fn(|i| { let p = t.transform_point(pata(i).1[3]).with_y(t.translation.y); Pata { chao: p, de: p, no_ar: false, solto: 0.0 } }),
            rabo: std::array::from_fn(|i| { let r = rabo(i); let p = t.transform_point(r.translation + r.rotation * Vec3::Y * GOMO); (p, p) }),
            base,
            chamas,
            pelo,
            brasa,
            vidro,
            olhos,
            palpebras,
            rosna: Mola::default(),
            luz,
            passo: acaso(b.semente),
            altura: Mola { x: EM_PE, v: 0.0 },
            empina: Mola::default(),
            tomba: Mola::default(),
            baixa: Mola::default(),
            abre: Mola::default(),
            curva: Mola::default(),
            olha: Default::default(),
            orelha: Mola::default(),
            vel: Vec3::ZERO,
            antes: (t.translation, b.frente),
            calor: -1.0,
        }));
    }
}

/// Em que parte do ciclo cada pata está, por andadura. As contas entre elas são curtas: trocar de passo não embaralha as pernas.
const PASSO: [f32; 4] = [0.25, 0.75, 0.00, 0.50];
const TROTE: [f32; 4] = [0.25, 0.75, -0.25, 0.25];
const GALOPE: [f32; 4] = [0.25, 0.39, -0.23, -0.11];

/// 0 até `a`, 1 depois de `b`, macio no meio.
fn degrau(a: f32, b: f32, x: f32) -> f32 {
    let k = ((x - a) / (b - a)).clamp(0.0, 1.0);
    k * k * (3.0 - 2.0 * k)
}

fn move_corpo(tempo: Res<Time>, heroi: Single<&Transform, With<Heroi>>, mut q: Query<(&Brasenho, &Inimigo, &Transform, &Andador, &mut Esqueleto), Without<Heroi>>, mut pecas: Query<&mut Transform, (Without<Brasenho>, Without<Heroi>)>) {
    let dt = tempo.delta_secs();
    if dt == 0.0 {
        return;
    }
    for (b, ini, t, a, mut e) in &mut q {
        let e = &mut *e;
        let s = tempo.elapsed_secs() + b.semente;
        let andou = (t.translation - e.antes.0).with_y(0.0);
        let teleporte = andou.length() > 0.8;
        let virou = e.antes.1.cross(b.frente).y.clamp(-0.5, 0.5) / dt;
        e.antes = (t.translation, b.frente);
        let volta = t.rotation.inverse();
        e.vel = e.vel.lerp(if teleporte { Vec3::ZERO } else { andou / dt }, 1.0 - (-18.0 * dt).exp());
        let vel = e.vel.length();
        let (trota, galopa) = (degrau(1.0, 1.7, vel), degrau(3.2, 4.6, vel));
        // uma passada completa cobre mais chão quanto mais rápido ele vai
        let ciclo = 0.55 + 0.17 * vel + 0.25 * galopa;
        let apoio = 0.64 - 0.12 * trota - 0.16 * galopa;
        if vel > 0.12 {
            e.passo += vel * dt / ciclo;
        }

        // o que o corpo inteiro faz em cada ação: altura, empinar, tombar, cabeça baixa, boca, orelha para trás
        let caido = matches!(b.acao, Acao::Cai { .. });
        let (alto, empina, tomba, baixa, abre, orelha) = match b.acao {
            Acao::Ronda { .. } => (0.0, 0.0, 0.0, 0.55 + 0.25 * (s * 0.5).sin(), 0.06, 0.0),
            Acao::Cerca => (-0.06, 0.02, 0.0, 0.62 + 0.05 * (s * 2.0).sin(), 0.22, 0.5),
            // agacha a frente e ergue o quadril: é o aviso
            Acao::Arma { t } => (-0.15 * (t * 6.0).min(1.0), 0.30, 0.0, 0.70, 0.55, 1.0),
            Acao::Bote { t, .. } => (0.05, -0.55 + 1.7 * t, 0.0, -0.15, 1.0 - 1.6 * (t - 0.30).max(0.0), 1.0),
            Acao::Recua { .. } => (-0.12, -0.16, 0.0, 0.45, 0.6, 0.8),
            Acao::Volta { .. } => (-0.03, 0.0, 0.0, 0.30, 0.3, 0.2),
            Acao::Treme { .. } => (-0.08, -0.12, 0.10, -0.2, 0.6, 0.9),
            Acao::Voa { t } => (-0.05, -0.5, 1.2 * (1.0 - (t * 1.6 - 0.4).abs()).max(0.0), -0.4, 0.8, 0.6),
            Acao::Aberto => (-0.41, 0.0, 1.30, 0.0, 0.5 + 0.2 * (s * 9.0).sin(), 0.7),
            Acao::Foge => (-0.06, 0.0, 0.0, 0.2, 0.4, 1.0),
            Acao::Acende { .. } => (-0.02, -0.1, 0.0, 0.40, 0.7, 0.0),
            Acao::Cai { .. } => (-0.44, 0.0, 1.50, 0.1, 0.25, 0.3),
        };
        // pancada nova: o corpo cede para onde foi empurrado antes de a mola trazer de volta
        if matches!(b.acao, Acao::Treme { t, .. } if t <= dt * 1.5) {
            let d = volta * ini.sacode.normalize_or_zero();
            e.curva.v += d.x * 9.0;
            e.tomba.v -= d.x * 6.0;
            e.empina.v += d.z * 4.0;
        }
        let volta_do_passo = e.passo * TAU;
        let bate = (volta_do_passo * 2.0).sin() * 0.016 * (vel / 1.5).min(1.0) * (1.0 - galopa) + (volta_do_passo + 0.6).sin() * 0.055 * galopa;
        let respira = if caido { 0.0 } else { 0.007 * (s * (2.6 + 3.0 * abre)).sin() };
        let y = e.altura.vai(EM_PE + alto + bate + respira, 230.0, 20.0, dt);
        let empina = e.empina.vai(empina + (volta_do_passo + 1.5).cos() * 0.15 * galopa, 170.0, 16.0, dt);
        let lado = if (b.semente * 3.0) as i32 % 2 == 0 { 1.0 } else { -1.0 };
        // inclina para dentro da curva, como moto
        let tomba = e.tomba.vai(tomba * lado - (virou * vel * 0.018).clamp(-0.30, 0.30), 110.0, 13.0, dt);
        let baixa = e.baixa.vai(baixa, 90.0, 13.0, dt);
        let abre = e.abre.vai(abre, 260.0, 20.0, dt).max(0.0);
        let curva = e.curva.vai((virou * 0.10).clamp(-0.45, 0.45), 120.0, 15.0, dt);
        let orelha = e.orelha.vai(orelha + 0.6 * ((s * 0.9).sin() > 0.985) as i32 as f32, 240.0, 16.0, dt);
        let em_pe = 1.0 - (tomba.abs() - 0.35).clamp(0.0, 0.5) * 2.0;

        // ---- espinha: tudo no espaço do bicho; no fim vira local
        let mut g = e.base.clone();
        let treme = volta * ini.sacode * (s * 95.0).sin();
        let gira = Quat::from_rotation_z(tomba) * Quat::from_rotation_x(empina);
        // gira em volta do meio do tronco, não do peito
        let eixo = Vec3::new(0.0, y, -0.10) + treme;
        let no_corpo = |p: Vec3| eixo + gira * (p - Vec3::new(0.0, EM_PE, -0.10));
        // galope: a espinha fecha com as patas juntas embaixo e abre no salto
        let dobra = (volta_do_passo + 2.4).sin() * 0.26 * galopa;
        // no passo e no trote, ombro e quadril gingam ao contrário
        let ginga = (volta_do_passo + 0.8).sin() * 0.10 * (vel / 1.2).min(1.0) * (1.0 - galopa);
        let r = gira * Quat::from_rotation_y(curva * 0.5 + ginga * 0.6) * Quat::from_rotation_x(dobra * 0.45);
        g[PEITO] = Transform::from_translation(no_corpo(e.base[PEITO].translation)).with_rotation(r);
        let segue = |g: &[Transform], pai: usize, i: usize, r: Quat| {
            let p = g[pai];
            Transform::from_translation(p.translation + p.rotation * (e.base[i].translation - e.base[pai].translation)).with_rotation(p.rotation * r)
        };
        g[LOMBO] = segue(&g, PEITO, LOMBO, Quat::from_rotation_y(-curva * 0.7 - ginga * 0.6) * Quat::from_rotation_x(-dobra * 0.9));
        g[QUADRIL] = segue(&g, LOMBO, QUADRIL, Quat::from_rotation_y(-curva * 0.7 - ginga * 0.6) * Quat::from_rotation_x(-dobra * 0.9));

        // ---- cabeça: o pescoço abaixa e a cabeça continua no nível, virada para quem ele caça
        let caca = !matches!(b.acao, Acao::Ronda { .. } | Acao::Foge | Acao::Acende { .. } | Acao::Aberto | Acao::Voa { .. }) && !caido;
        let alvo = if caca { volta * (heroi.translation + Vec3::Y * 1.25 - t.translation) } else { Vec3::new((s * 0.7).sin() * 1.2, 0.5, 3.0) };
        let d = alvo - Vec3::new(0.0, 0.8, 0.45);
        let (quer_y, quer_x) = (d.x.atan2(d.z.max(0.05)).clamp(-1.15, 1.15), (-d.y).atan2(d.xz().length()).clamp(-0.55, 0.60));
        let olha = (e.olha.0.vai(quer_y * em_pe, 120.0, 16.0, dt), e.olha.1.vai(quer_x * em_pe, 120.0, 16.0, dt));
        let nuca = baixa * 0.62 - empina * 0.55 + (volta_do_passo * 2.0 + 0.5).sin() * 0.05 * (vel / 2.0).min(1.0);
        g[PESCOCO] = segue(&g, PEITO, PESCOCO, Quat::from_rotation_y(olha.0 * 0.42 - curva * 0.3) * Quat::from_rotation_x(nuca) * Quat::from_rotation_z(-tomba * 0.35 * em_pe));
        g[CABECA] = segue(&g, PESCOCO, CABECA, Quat::IDENTITY);
        let nivel = Quat::from_rotation_y(olha.0 * 0.95) * Quat::from_rotation_x(0.10 + olha.1 + 0.10 * abre * -1.0);
        let mole = g[PESCOCO].rotation * Quat::from_rotation_x(0.35) * Quat::from_rotation_z(0.25 * lado);
        g[CABECA].rotation = mole.slerp(nivel, em_pe);
        g[QUEIXO] = segue(&g, CABECA, QUEIXO, Quat::from_rotation_x(abre * 0.60));
        // rosnando o beiço sobe e treme, e os dentes aparecem
        let rosna = match b.acao {
            Acao::Arma { .. } | Acao::Bote { .. } => 1.0,
            Acao::Cerca => 0.55 + 0.45 * (s * 0.9).sin(),
            Acao::Recua { .. } | Acao::Treme { .. } => 0.8,
            _ => 0.0,
        };
        let rosna = e.rosna.vai(rosna, 180.0, 18.0, dt).max(0.0);
        g[BEICO] = segue(&g, CABECA, BEICO, Quat::from_rotation_x(-0.05 * rosna));
        let sobe = g[CABECA].rotation * Vec3::Y * 0.0105 * rosna * (1.0 + 0.12 * (s * 38.0).sin());
        g[BEICO].translation += sobe;

        // olhos: vão na frente da cabeça até o alvo; a pálpebra diz o humor
        let visto = g[CABECA].rotation.inverse() * (alvo - g[CABECA].translation);
        let pisca = if caido { 1.0 } else { (1.0 - ((s * 0.31).fract() * 3.2 - 0.12).abs() / 0.10).max(0.0) };
        let pesa = match b.acao {
            Acao::Cai { t } => (t * 1.5).min(1.0),
            Acao::Treme { .. } | Acao::Voa { .. } | Acao::Foge => -0.25,
            Acao::Aberto => 0.45,
            Acao::Arma { .. } | Acao::Bote { .. } | Acao::Cerca => 0.12,
            _ => 0.05,
        };
        let pesa = pisca.max(pesa);
        for i in 0..2 {
            let (p, g0) = olho(i as f32 * 2.0 - 1.0);
            let d = g0.inverse() * (visto - (p - e.base[CABECA].translation)).normalize_or(Vec3::Z);
            let (y, x) = (d.x.atan2(d.z.max(0.2)).clamp(-0.42, 0.42), (-d.y).atan2(d.z.max(0.2)).clamp(-0.28, 0.28));
            if let Ok(mut o) = pecas.get_mut(e.olhos[i]) {
                o.rotation = g0 * Quat::from_rotation_y(y) * Quat::from_rotation_x(x);
            }
            if let Ok(mut o) = pecas.get_mut(e.palpebras[i]) {
                // aberta fica escondida atrás da sobrancelha; fechada chega na pálpebra de baixo
                o.rotation = g0 * Quat::from_rotation_z((i as f32 * 2.0 - 1.0) * 0.30) * Quat::from_rotation_x(-0.80 + 1.45 * pesa);
            }
        }
        for l in 0..2 {
            let x = if l == 0 { -1.0 } else { 1.0 };
            g[ORELHA + l] = segue(&g, CABECA, ORELHA + l, Quat::from_rotation_x(-0.75 * orelha) * Quat::from_rotation_z(-x * 0.35 * orelha));
        }

        // ---- rabo: corrente que quer uma pose mas tem inércia própria
        let raiz = segue(&g, QUADRIL, RABO, Quat::IDENTITY);
        let ergue = match b.acao {
            Acao::Arma { .. } | Acao::Bote { .. } | Acao::Cerca => 0.55,
            Acao::Foge => -0.75,
            _ => 0.15,
        } + 0.35 * galopa;
        let abana = (s * 2.6).sin() * if matches!(b.acao, Acao::Cerca | Acao::Arma { .. }) { 0.10 } else { 0.24 };
        let mut base = t.transform_point(raiz.translation);
        let mut dir = t.rotation * g[QUADRIL].rotation * Quat::from_rotation_y(abana) * Quat::from_rotation_x(ergue) * Vec3::new(0.0, -0.30, -0.95).normalize();
        let direita = t.rotation * g[QUADRIL].rotation * Vec3::X;
        for i in 0..GOMOS {
            let (mut p, antes) = e.rabo[i];
            if teleporte || p.distance(base) > 1.0 {
                p = base + dir * GOMO;
                e.rabo[i].1 = p;
            }
            let quer = base + dir * GOMO;
            let mut n = p + (p - if teleporte { p } else { antes }) * (-17.0 * dt).exp() + Vec3::NEG_Y * if caido { 9.0 } else { 1.6 } * dt * dt;
            n = n.lerp(quer, 1.0 - (-(if caido { 2.0 } else { 16.0 - i as f32 * 1.6 }) * dt).exp());
            n.y = n.y.max(t.translation.y + 0.04);
            n = base + (n - base).normalize_or(dir) * GOMO;
            e.rabo[i] = (n, p);
            let mut o = comprido(volta * (base - t.translation), volta * (n - t.translation), volta * direita);
            o.scale = Vec3::ONE;
            g[RABO + i] = o;
            // a próxima parte segue esta, curvando um pouco para cima
            dir = ((n - base).normalize_or(dir) + Vec3::Y * 0.10).normalize();
            base = n;
        }

        // ---- patas
        let no_ar = !a.no_chao && t.translation.y > 0.04 || tomba.abs() > 0.7;
        let parado = vel <= 0.12;
        let alguem_solto = e.patas.iter().any(|p| p.solto > 0.0);
        for i in 0..4 {
            let (l, p) = pata(i);
            let tras = i >= 2;
            let tronco = if tras { QUADRIL } else { PEITO };
            let h = g[tronco].translation + g[tronco].rotation * (p[0] - e.base[tronco].translation);
            let f = &mut e.patas[i];
            // onde ela ficaria se ele parasse agora
            let casa = t.translation + t.rotation * Vec3::new(p[3].x * if matches!(b.acao, Acao::Arma { .. }) { 1.35 } else { 1.05 }, 0.0, p[3].z);
            let mut onde;
            let (mut pisa, mut dedo) = (0.0, 0.0);
            if no_ar {
                // no ar ou caído: a frente estica, a traseira empurra
                let mexe = 0.05 * (s * 7.0 * (!caido) as i32 as f32 + i as f32 * 2.0).sin();
                let puxa = match b.acao {
                    Acao::Bote { t, .. } => Vec3::new(0.0, -0.36 - 0.12 * t, if tras { -0.40 + 1.0 * t } else { 0.42 - 0.55 * t }),
                    _ => Vec3::new(l * 0.02, -0.47, if tras { -0.10 } else { 0.10 } + mexe + if i % 2 == 0 { 0.06 } else { -0.05 }),
                };
                onde = h + gira * puxa;
                dedo = 0.7;
                pisa = -0.4;
                *f = Pata { chao: t.transform_point(onde), de: t.transform_point(onde), no_ar: true, solto: 0.0 };
            } else {
                let chao = t.translation.y;
                let fase = (e.passo + PASSO[i] * (1.0 - trota) + TROTE[i] * trota * (1.0 - galopa) + GALOPE[i] * trota * galopa).rem_euclid(1.0);
                let sobe;
                if parado && f.solto <= 0.0 && !f.no_ar && f.chao.distance(casa) > 0.10 && !alguem_solto {
                    f.solto = 1e-3;
                    f.de = f.chao;
                }
                if f.solto > 0.0 || parado && f.no_ar {
                    // passo de quem está parado e quer se ajeitar
                    f.solto = (f.solto + dt / 0.20).min(1.0);
                    let k = f.solto;
                    onde = f.de.lerp(casa, degrau(0.0, 1.0, k));
                    sobe = (k * PI).sin() * 0.05;
                    f.no_ar = false;
                    if k >= 1.0 {
                        f.solto = 0.0;
                        f.chao = casa.with_y(chao);
                    }
                } else if parado || fase < apoio {
                    if f.no_ar {
                        f.no_ar = false;
                        f.chao = (casa + e.vel * apoio * ciclo / vel.max(0.2) * 0.5).with_y(chao);
                    }
                    // ficou para trás demais (empurrão, curva fechada): escorrega o que faltar
                    let sobra = f.chao - casa;
                    f.chao = casa + sobra.clamp_length_max(0.16 + ciclo * apoio * 0.62);
                    onde = f.chao;
                    sobe = 0.0;
                } else {
                    if !f.no_ar {
                        f.no_ar = true;
                        f.de = f.chao;
                    }
                    let k = (fase - apoio) / (1.0 - apoio);
                    let vai = casa + e.vel * apoio * ciclo / vel.max(0.2) * 0.5;
                    onde = f.de.lerp(vai, degrau(-0.05, 1.0, k));
                    f.chao = onde;
                    sobe = (k.powf(0.8) * PI).sin() * (0.045 + 0.022 * vel);
                    dedo = (k * PI).sin() * 0.9;
                    pisa = -(k * PI).sin();
                }
                onde = volta * (onde.with_y(chao) - t.translation) + Vec3::Y * (p[3].y + sobe);
                if pisa == 0.0 {
                    // fim do apoio: o calcanhar sobe antes de a pata sair
                    pisa = ((h.z - onde.z) * 1.5).clamp(0.0, 0.8);
                }
            }
            // tornozelo: em pé fica quase em cima da planta; no ar a pata dobra para trás
            let direita = g[tronco].rotation * Vec3::X;
            let osso = p[2] - p[3];
            let giro = if tras { pisa * if pisa > 0.0 { 0.75 } else { -0.55 } } else { pisa * if pisa > 0.0 { 0.65 } else { 1.15 } };
            let corpo = if no_ar { gira } else { Quat::IDENTITY };
            let tornozelo = onde + corpo * Quat::from_rotation_x(giro) * osso;
            let (l1, l2) = (p[0].distance(p[1]), p[1].distance(p[2]));
            // cotovelo para trás na frente, joelho para a frente atrás
            let (j, fim) = joelho(h, tornozelo, l1, l2, g[tronco].rotation * Vec3::new(l * 0.22, 0.0, if tras { 1.0 } else { -1.0 }));
            let planta = onde + (fim - tornozelo);
            let o = PATA + i * 4;
            g[o] = comprido(h, j, direita);
            g[o + 1] = comprido(j, fim, direita);
            g[o + 2] = comprido(fim, planta, direita);
            g[o + 3] = comprido(planta, planta + corpo * Quat::from_rotation_x(dedo) * (p[4] - p[3]), direita);
        }

        // ---- grava: cada osso em relação ao pai
        for (i, &o) in e.ossos.iter().enumerate() {
            let pai = match i {
                PEITO => None,
                LOMBO | PESCOCO => Some(PEITO),
                QUADRIL => Some(LOMBO),
                CABECA => Some(PESCOCO),
                QUEIXO => Some(CABECA),
                RABO => Some(QUADRIL),
                i if i < RABO => Some(CABECA),
                i if i < PATA => Some(i - 1),
                _ => None,
            };
            let Ok(mut x) = pecas.get_mut(o) else { continue };
            *x = match pai {
                Some(p) => {
                    let v = g[p].rotation.inverse();
                    Transform { translation: v * (g[i].translation - g[p].translation), rotation: v * g[i].rotation, scale: Vec3::ONE }
                }
                None => g[i],
            };
        }

        // a crina deita para trás na corrida, arrepia antes do bote e chicoteia quando ele vira
        let arrepia = matches!(b.acao, Acao::Arma { .. } | Acao::Bote { .. }) as i32 as f32;
        let vivo = e.calor.clamp(0.0, 1.0);
        for (i, (c, p)) in e.chamas.iter().enumerate() {
            let k = i as f32;
            let no_rabo = p.is_nan();
            let onda = (s * 7.0 - k * 0.55).sin() * (0.04 + 0.13 * vivo) + (s * 13.0 + k * 1.7).sin() * 0.05 * vivo;
            let tam = (0.55 + 0.70 * acaso(k * 7.7) + 0.35 * (1.0 - k / CHAMAS as f32)) * (0.55 + 0.45 * vivo + 0.30 * arrepia + 0.10 * (s * 11.0 + k * 2.3).sin() * vivo);
            let Ok(mut x) = pecas.get_mut(*c) else { continue };
            if no_rabo {
                x.rotation = Quat::from_rotation_y(k * 2.4) * Quat::from_rotation_x(0.35 + onda);
                x.scale = Vec3::splat(tam * 0.95);
            } else {
                let fila = (i % 3) as f32 - 1.0;
                x.rotation = Quat::from_rotation_x(-0.55 - 0.40 * galopa + 0.45 * arrepia + onda) * Quat::from_rotation_z(-0.40 * fila + 0.12 * (k * 2.6).sin() + curva * 0.5);
                x.scale = Vec3::new(tam, tam * (1.0 + 0.25 * vivo), tam);
            }
        }
    }
}

/// Cor de ferro quente: do carvão ao vermelho, do vermelho ao laranja.
pub fn incandescente(temp: f32) -> LinearRgba {
    let k = ((temp - 180.0) / 380.0).clamp(0.0, 1.6);
    LinearRgba::rgb(9.0 * k.powf(1.5), 5.4 * k.powf(2.3), 0.5 * k.powf(3.5))
}

fn acende(tempo: Res<Time>, regras: Res<Regras>, mut q: Query<(&Brasenho, &Materia, &mut Esqueleto)>, mut mats: ResMut<Assets<StandardMaterial>>, mut seres: ResMut<Assets<Ser>>, mut luzes: Query<&mut PointLight>) {
    for (b, m, mut e) in &mut q {
        let quer = ((m.temp - 160.0) / 360.0).clamp(0.0, 1.0) * if matches!(b.acao, Acao::Cai { t } if t > 0.4) { 0.25 } else { 1.0 };
        let antes = e.calor;
        e.calor += (quer - e.calor) * (1.0 - (-6.0 * tempo.delta_secs()).exp());
        let brilho = e.calor * (1.0 + 0.10 * ((tempo.elapsed_secs() + b.semente) * 7.0).sin());
        if let Ok(mut l) = luzes.get_mut(e.luz) {
            l.intensity = 26_000.0 * brilho.max(0.0);
        }
        // material só quando muda de verdade: cada troca custa um envio para a placa
        if (antes - e.calor).abs() < 0.002 && antes >= 0.0 && (tempo.elapsed_secs() * 10.0) as u32 % 3 != 0 {
            continue;
        }
        if let Some(mut x) = mats.get_mut(&e.brasa) {
            x.emissive = incandescente(160.0 + 380.0 * brilho);
        }
        if let Some(mut x) = mats.get_mut(&e.vidro) {
            // apagado ainda enxerga: sobra um fundo de brasa no olho
            x.emissive = LinearRgba::rgb(5.0, 5.0, 5.0) * (0.06 + 1.1 * brilho.max(0.0)) * if matches!(b.acao, Acao::Cai { .. }) { 0.1 } else { 1.0 };
        }
        if let Some(mut x) = seres.get_mut(&e.pelo) {
            // o que o cobre tinge o pelo
            let (mut soma, mut peso) = (Vec3::ZERO, 0.0);
            for (s, q) in regras.substancias.iter().zip(m.cobre) {
                soma += Vec3::from_array(s.tinge) * q;
                peso += q;
            }
            let c = Vec3::new(0.042, 0.027, 0.025).lerp(soma / peso.max(1e-6), (peso / m.cabe() * 0.8).min(0.6));
            x.base.base_color = Color::linear_rgb(c.x, c.y, c.z);
            x.base.perceptual_roughness = 0.82 - 0.45 * (peso / m.cabe()).min(1.0);
            // a brasa de dentro respira devagar e é mais vermelha que a da crina
            let f = incandescente(120.0 + 330.0 * brilho);
            x.extension.d.brasa = Vec4::new(f.red, f.green * 0.50, f.blue, 0.0) * 0.38;
        }
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn a_crina_so_brilha_quente() {
        assert_eq!(incandescente(40.0).red, 0.0);
        assert!(incandescente(520.0).red > 5.0 && incandescente(520.0).red > incandescente(300.0).red * 4.0);
    }

    #[test]
    fn o_esqueleto_tem_todos_os_ossos_e_as_patas_chegam_no_chao() {
        let o = ossos();
        assert_eq!(o.len(), TODOS);
        assert!([corpo(), cabeca(), patas()].iter().flat_map(|c| &c.volumes).all(|v| v.osso < TODOS));
        for i in 0..4 {
            let (_, p) = pata(i);
            // sobra perna para dobrar: em pé ela não pode estar esticada
            let (l1, l2) = (p[0].distance(p[1]), p[1].distance(p[2]));
            assert!(p[0].distance(p[2]) < (l1 + l2) * 0.985, "pata {i} esticada");
            assert!(p[4].y < 0.03);
        }
    }

    #[test]
    fn trocar_de_andadura_nao_embaralha_as_pernas() {
        for i in 0..4 {
            assert!((PASSO[i] - TROTE[i]).abs() <= 0.26 && (TROTE[i] - GALOPE[i]).abs() <= 0.37);
        }
    }
}
