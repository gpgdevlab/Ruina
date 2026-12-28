//! O corpo do brasenho: um lobo de carvão que ainda queima por dentro. A brasa aparece no fundo do pelo, na boca e entre os
//! dedos, e a cor dela sai da temperatura que `materia.rs` calcula: dá para ver de longe quem está aceso e quem a água apagou.
//!
//! Não há animação gravada. O passo sai do tanto que o corpo andou, cada pata planta num ponto do MUNDO e só solta quando
//! chega a vez dela (por isso não patina), e o resto são molas. A ordem das patas, a altura delas e o balanço das costas foram
//! medidos em clipes de raposa e cão andando, trotando e correndo.
//!
//! O que é só dele: o fogo é o motor. Aceso, o corpo é um fole, e a brasa sopra a cada salto. Apagado, ele arrasta as patas de
//! trás, anda baixo, encolhe o rabo e treme de frio.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::light::NotShadowCaster;
use bevy::mesh::skinning::SkinnedMeshInverseBindposes;
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::cena::acaso;
use crate::comando::Fase;
use crate::couro::{arma, curte, descanso, pele, Concha, Couro, Espinho, Osso, Tom, Volume};
use crate::fisica::Andador;
use crate::heroi::Heroi;
use crate::inimigo::Inimigo;
use crate::materia::{Materia, Regras};
use crate::matilha::{Acao, Brasenho, SACODE};
use crate::molde::{casca, comprido, degrau, joelho, Mola, Molde, Passada, Ritmo};
use crate::raca::{Canino, Racas};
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

/// Todas as medidas abaixo são do lobo. A raça entorta o espaço em volta delas: perna, garupa, pescoço e focinho mudam de
/// lugar juntos com a carne, os ossos, os dentes e as chamas, e nada precisa ser escrito de novo.
impl Canino {
    fn estica(&self, p: Vec3) -> Vec3 {
        let sobe = (p.y / 0.585).clamp(0.0, 1.0);
        p + Vec3::Y * sobe * (0.585 * (self.perna - 1.0) + self.garupa * degrau(0.12, -0.38, p.z))
    }
    fn no_corpo(&self, p: Vec3) -> Vec3 {
        self.estica(p) * self.porte
    }
    fn na_cabeca(&self, p: Vec3) -> Vec3 {
        const RAIZ: Vec3 = Vec3::new(0.0, 0.70, 0.26);
        const EIXO: Vec3 = Vec3::new(0.0, 0.885, 0.465);
        let mut d = p - EIXO;
        // dali para a frente é focinho
        let f = d.z - 0.080;
        if f > 0.0 {
            let k = (f / 0.05).min(1.0);
            d.z = 0.080 + f * self.focinho[0];
            d.y = -0.012 + (d.y + 0.012) * (1.0 + (self.focinho[1] - 1.0) * k);
            d.x *= 1.0 + ((self.focinho[1] * self.cranio).sqrt() - 1.0) * k + (self.cranio - 1.0) * (1.0 - k);
        } else {
            d.x *= self.cranio;
        }
        (self.estica(EIXO) + (EIXO - RAIZ) * (self.pescoco[0] - 1.0) + d * self.cabeca) * self.porte
    }
}

/// Lado (−1 esquerda) e pontos de descanso da pata `i`: 0-1 dianteiras, 2-3 traseiras.
fn pata(r: &Canino, i: usize) -> (f32, [Vec3; 5]) {
    let l = if i % 2 == 0 { -1.0 } else { 1.0 };
    let abre = if i < 2 { r.peito } else { 0.5 + 0.5 * r.cintura };
    let p = if i < 2 { FRENTE } else { TRAS };
    // a sola não estica com a perna
    let planta = p[3];
    (l, std::array::from_fn(|k| { let q = p[k] * Vec3::new(l * abre, 1.0, 1.0); if k < 3 { r.no_corpo(q) } else { let base = r.no_corpo(planta * Vec3::new(l * abre, 0.0, 1.0)); base + (q - planta * Vec3::new(l * abre, 0.0, 1.0)) * r.porte } }))
}

fn gomo(r: &Canino) -> f32 {
    GOMO * r.rabo[0] * r.porte
}

fn ossos(r: &Canino) -> Vec<Osso> {
    let em = |pai: Option<usize>, x: f32, y: f32, z: f32| Osso { pai, onde: Transform::from_translation(r.no_corpo(Vec3::new(x, y, z))) };
    let na = |x: f32, y: f32, z: f32| Osso { pai: Some(CABECA), onde: Transform::from_translation(r.na_cabeca(Vec3::new(x, y, z))) };
    let mut v = vec![em(None, 0.0, EM_PE, 0.12), em(Some(PEITO), 0.0, 0.625, -0.12), em(Some(LOMBO), 0.0, 0.605, -0.36), em(Some(PEITO), 0.0, 0.70, 0.26), na(0.0, 0.885, 0.465), na(0.0, 0.862, 0.505), na(-0.052, 0.945, 0.475), na(0.052, 0.945, 0.475), na(0.0, 0.870, 0.560)];
    v[CABECA].pai = Some(PESCOCO);
    for i in 0..GOMOS {
        v.push(Osso { pai: Some(if i == 0 { QUADRIL } else { RABO + i - 1 }), onde: rabo(r, i) });
    }
    for i in 0..4 {
        let (_, p) = pata(r, i);
        v.extend((0..4).map(|k| Osso { pai: None, onde: comprido(p[k], p[k + 1], Vec3::X) }));
    }
    v
}

fn rabo(r: &Canino, i: usize) -> Transform {
    let d = Vec3::new(0.0, -0.30, -0.95).normalize();
    let p = r.no_corpo(Vec3::new(0.0, 0.655, -0.49)) + d * gomo(r) * i as f32;
    comprido(p, p + d, Vec3::X)
}

/// Cor de um pedaço, quanto de brasa aparece por baixo, e comprimento do pelo.
fn tom(cor: f32, brasa: f32, pelo: f32) -> Tom {
    Tom { cor: Vec3::new(1.0, 0.95, 0.92) * cor, brasa, pelo }
}

/// O corpo inteiro menos o queixo, que abre e por isso é outra peça.
fn corpo(r: &Canino) -> Couro {
    let t = |cor: f32, brasa: f32, pelo: f32| tom(cor, brasa, pelo * r.pelo);
    let k = r.porte;
    let v = |osso, a: [f32; 3], b: [f32; 3], ra: f32, rb: f32, tom| Volume::novo(osso, r.no_corpo(a.into()), r.no_corpo(b.into()), ra * k, rb * k, tom);
    let (manto, barriga, curto) = (t(1.0, 0.30, 0.080), t(0.85 * r.barriga, 0.55, 0.052), t(0.80, 0.14, 0.030));
    let (p, c, g) = (r.peito, r.cintura, r.pescoco[1]);
    // cintura fina fica mais perto das costas: barriga de galgo sobe
    let sobe = 0.035 * (1.0 - c).max(0.0);
    let mut x = vec![
        v(PEITO, [0.0, 0.605, 0.18], [0.0, 0.62, -0.04], 0.165 * p, 0.146 * (p + c) * 0.5, manto).largo(0.78).emenda(0.07),
        // quilha: o fundo do peito, entre as pernas da frente
        v(PEITO, [0.0, 0.530, 0.13], [0.0, 0.545, 0.00], 0.080 * p, 0.076 * (p + c) * 0.5, barriga).largo(0.74).emenda(0.08),
        // e dali a barriga sobe devagar até a virilha, em vez de acabar num degrau
        v(LOMBO, [0.0, 0.560 + sobe, -0.02], [0.0, 0.590 + sobe, -0.26], 0.080 * c, 0.070 * c, barriga).largo(0.80).emenda(0.08),
        // cernelha: a corcova em cima dos ombros
        v(PEITO, [0.0, 0.735, 0.16], [0.0, 0.715, -0.04], 0.070 * p, 0.055, manto).emenda(0.07),
        v(LOMBO, [0.0, 0.640 + sobe, -0.04], [0.0, 0.640 + sobe, -0.28], 0.122 * c, 0.106 * c, manto).largo(0.80).emenda(0.07),
        v(QUADRIL, [0.0, 0.625 + sobe * 0.5, -0.30], [0.0, 0.600, -0.43], 0.120 * (0.4 + 0.6 * c), 0.104 * (0.4 + 0.6 * c), manto).largo(0.86).emenda(0.07),
        // o peito visto de frente: pelo que desce da garganta até entre as patas
        v(PEITO, [0.0, 0.690, 0.280], [0.0, 0.550, 0.215], 0.070 * p, 0.060 * p, tom(1.05 * r.barriga, 0.20, 0.085 * r.gola)).largo(0.95).emenda(0.07),
        Volume::novo(PESCOCO, r.no_corpo(Vec3::new(0.0, 0.665, 0.215)), r.na_cabeca(Vec3::new(0.0, 0.862, 0.415)), 0.122 * k * (0.35 * p + 0.65 * g), 0.084 * k * (0.5 * r.cabeca + 0.5 * g), tom(1.05, 0.38, 0.100 * r.gola)).largo(0.84).emenda(0.08),
        // só a nuca: a cabeça é outra malha, mais fina, e a emenda fica debaixo do pelo
        Volume::novo(CABECA, r.na_cabeca(Vec3::new(0.0, 0.900, 0.425)), r.na_cabeca(Vec3::new(0.0, 0.900, 0.455)), 0.078 * k * r.cabeca, 0.073 * k * r.cabeca, tom(1.0, 0.25, 0.055 * r.gola.max(r.pelo).min(1.2))).largo(r.cranio).emenda(0.05),
    ];
    for i in 0..GOMOS {
        let (a, q) = (rabo(r, i), i as f32 / (GOMOS - 1) as f32);
        let b = a.translation + a.rotation * Vec3::Y * gomo(r);
        x.push(Volume::novo(RABO + i, a.translation, b, (0.036 - 0.014 * q) * k, (0.032 - 0.016 * q) * k, tom(0.95 + (r.mascara.max(1.0) - 1.0) * (q - 0.6).max(0.0) * 2.0, 0.20 + 0.5 * q, (0.072 + 0.035 * (q * PI).sin()) * r.rabo[1])).emenda(0.03));
    }
    for i in 0..4 {
        let (_, p) = pata(r, i);
        let o = PATA + i * 4;
        let tras = i >= 2;
        let g = r.osso * k;
        let (g1, g2, g3) = if tras { (0.096 * (0.35 + 0.65 * r.osso) * k, 0.050 * g, 0.030 * g) } else { (0.078 * (0.35 + 0.65 * r.osso) * k, 0.046 * g, 0.031 * g) };
        x.extend([
            Volume::novo(o, p[0], p[1], g1, g2, t(0.98, 0.16, 0.050)).largo(0.72).emenda(0.055),
            Volume::novo(o + 1, p[1], p[1].lerp(p[2], 0.55), g2, g2 * 0.45 + g3 * 0.55, curto).largo(0.86).emenda(0.022),
            Volume::novo(o + 1, p[1].lerp(p[2], 0.60), p[2], g2 * 0.42 + g3 * 0.58, g3, t(0.80 * r.luva, 0.10, 0.026)).largo(0.90).emenda(0.022),
            Volume::novo(o + 2, p[2], p[3], g3 * 0.94, 0.027 * g, t(0.60 * r.luva, 0.0, 0.020)).emenda(0.018),
        ]);
    }
    Couro { volumes: x, espinhos: vec![], grao: 0.0115 }
}

/// Centro do olho e para onde ele olha em descanso.
fn olho(r: &Canino, l: f32) -> (Vec3, Quat) {
    (r.na_cabeca(Vec3::new(l * 0.0455, 0.9180, 0.5440)), Quat::from_rotation_y(l * 0.44) * Quat::from_rotation_x(-0.05))
}
const OLHO: f32 = 0.0200;

fn cabeca(r: &Canino) -> Couro {
    let k = r.cabeca * r.porte;
    let (fa, m, pelo) = (r.focinho[1], r.mascara, r.pelo.clamp(0.35, 1.2));
    let v = |osso, a: [f32; 3], b: [f32; 3], ra: f32, rb: f32, tom| Volume::novo(osso, r.na_cabeca(a.into()), r.na_cabeca(b.into()), ra * k, rb * k, tom);
    let mut x = vec![
        v(CABECA, [0.0, 0.902, 0.448], [0.0, 0.902, 0.512], 0.076, 0.064, tom(0.95, 0.12, 0.034 * pelo)).largo(1.06 * r.cranio).emenda(0.04),
        // testa: um lobo tem um degrau entre ela e o focinho. Sem o degrau, de lado, ele vira lagarto
        v(CABECA, [0.0, 0.932, 0.470], [0.0, 0.930, 0.516], 0.050, 0.040, tom(0.95, 0.06, 0.022 * pelo)).largo(1.25 * r.cranio).emenda(0.030),
        // cana do nariz
        v(CABECA, [0.0, 0.898, 0.545], [0.0, 0.886, 0.692], 0.0370 * fa, 0.0240 * fa, tom(0.62 * m.min(1.0), 0.0, 0.015)).largo(0.92).emenda(0.026),
        v(CABECA, [0.0, 0.893, 0.714], [0.0, 0.883, 0.720], 0.0185 * fa.sqrt(), 0.0160 * fa.sqrt(), tom(0.14, 0.0, 0.0)).largo(1.22).emenda(0.008),
    ];
    let mut dentes = vec![];
    let marfim = Vec3::new(9.0, 11.5, 9.6) / Vec3::from_array(r.tom);
    for l in [-1.0f32, 1.0] {
        let o = ORELHA + (l > 0.0) as usize;
        x.extend([
            // bochecha: o pelo sai para trás e para fora, e faz o contorno do rosto
            v(CABECA, [l * 0.046, 0.872, 0.520], [l * 0.066, 0.872, 0.440], 0.030, 0.043 * r.mandibula.sqrt(), tom(1.0 * m.max(0.6), 0.16, 0.046 * r.gola.clamp(0.4, 1.2))).emenda(0.030),
            // beiço: cobre os dentes; a beirada é preta
            v(BEICO, [l * 0.0250, 0.871, 0.556], [l * 0.0150, 0.8665, 0.696], 0.0240 * fa, 0.0180 * fa, tom(0.56 * m, 0.0, 0.013)).emenda(0.016),
            v(BEICO, [l * 0.0330, 0.8520, 0.545], [l * 0.0195, 0.8495, 0.700], 0.0072, 0.0068, tom(0.10, 0.0, 0.0)).emenda(0.008),
            v(CABECA, [l * 0.0135, 0.884, 0.736], [l * 0.0150, 0.882, 0.739], 0.0050, 0.0050, tom(0.02, 0.0, 0.0)).emenda(0.004).cava(),
        ]);
        // olho: a órbita afunda, a sobrancelha pesa por cima e as pálpebras fecham uma amêndoa inclinada para o nariz
        let (e, g) = olho(r, l);
        x.push(Volume::novo(CABECA, e + g * Vec3::Z * 0.010 * k, e + g * Vec3::Z * 0.014 * k, 0.0230 * k, 0.0230 * k, tom(0.08, 0.0, 0.0)).emenda(0.008).cava());
        let em = |lado: f32, sobe: f32, fora: f32| {
            let (a, b) = (lado.to_radians() * l, sobe.to_radians());
            e + g * Vec3::new(a.sin() * b.cos(), b.sin(), a.cos() * b.cos()) * OLHO * k * fora
        };
        let (dentro, fora) = (em(-60.0, -20.0, 1.10), em(62.0, 26.0, 1.08));
        for (cima, meio, g) in [(true, em(-14.0, 33.0, 1.10), 0.0068), (false, em(4.0, -40.0, 1.06), 0.0052)] {
            let t = tom(0.09, 0.0, 0.0);
            x.push(Volume::novo(CABECA, dentro, meio, g * 0.9 * k, g * k, t).emenda(0.004));
            x.push(Volume::novo(CABECA, meio, fora, g * k, g * 0.8 * k, t).emenda(0.004));
            if cima {
                x.push(Volume::novo(CABECA, em(-44.0, 40.0, 1.36), em(50.0, 66.0, 1.38), 0.0095 * k, 0.0100 * k, tom(0.66 * m.max(1.0), 0.0, 0.009)).emenda(0.010));
            }
        }
        let [alto, larg, redonda] = r.orelha;
        let (dentro, fora) = (Vec3::new(l * 0.027, 0.955, 0.478), Vec3::new(l * (0.038 + 0.036 * larg), 0.948 - 0.018 * larg, 0.458));
        let em_pe = Vec3::new(l * (0.056 + 0.024 * larg), 0.950 + 0.128 * alto, 0.436);
        // caída, ela dobra logo depois da raiz e pende ao lado do rosto
        let pende = Vec3::new(l * (0.092 + 0.018 * larg), 0.950 - 0.070 * alto, 0.500);
        let ponta = em_pe.lerp(pende, r.caida);
        let frente = if r.caida < 0.6 { Vec3::new(l * 0.25, 0.0, 1.0) } else { Vec3::ZERO };
        x.extend(Concha { osso: o, dentro: r.na_cabeca(dentro), fora: r.na_cabeca(fora), ponta: r.na_cabeca(ponta), redonda, grosso: 0.0100 * k, frente, tom: tom(0.80 * if m < 1.0 { m } else { 1.0 }, 0.05, 0.018 * pelo), miolo: tom(0.25, 0.40, 0.0) }.volumes());
        // dentes atrás do beiço: fechada, só a presa passa dele
        let mut dente = |a: Vec3, d: Vec3, raio: f32| dentes.push(Espinho { osso: CABECA, base: r.na_cabeca(a), ponta: r.na_cabeca(a) + d * k, raio: raio * k, cor: marfim, brasa: 0.0 });
        for i in 0..6 {
            let q = i as f32 / 5.0;
            dente(Vec3::new(l * (0.0262 - 0.0110 * q), 0.8590, 0.560 + 0.116 * q), Vec3::new(0.0, -0.0150 - 0.003 * acaso(i as f32), 0.001), 0.0052);
        }
        dente(Vec3::new(l * 0.0158, 0.8580, 0.692), Vec3::new(l * 0.0025, -0.0390, -0.003), 0.0062);
        for i in 0..2 {
            dente(Vec3::new(l * (0.0030 + 0.0056 * i as f32), 0.8580, 0.7075 - 0.002 * i as f32), Vec3::NEG_Y * 0.0120, 0.0034);
        }
    }
    // o céu da boca some no escuro na frente e vira brasa no fundo
    x.push(v(CABECA, [0.0, 0.848, 0.520], [0.0, 0.846, 0.590], 0.022, 0.020, tom(0.20, 0.95, 0.0)).emenda(0.006).cava());
    x.push(v(CABECA, [0.0, 0.846, 0.590], [0.0, 0.846, 0.706], 0.019, 0.012, tom(0.10, 0.35, 0.0)).emenda(0.004).cava());
    Couro { volumes: x, espinhos: dentes, grao: 0.0055 }
}

/// As quatro patas: malha à parte porque dedo pede grade mais fina que o resto. Carvão por fora, e brasa no vão entre os dedos.
fn patas(r: &Canino) -> Couro {
    let (mut volumes, mut espinhos) = (vec![], vec![]);
    let carvao = |cor: f32, pelo: f32| Tom { cor: Vec3::new(1.0, 0.96, 0.95) * cor * r.luva.max(0.5), brasa: 0.0, pelo: pelo * r.pelo.clamp(0.4, 1.1) };
    let unha = Vec3::new(1.1, 1.3, 1.2);
    for i in 0..4 {
        let (l, p) = pata(r, i);
        let (o, m) = (PATA + i * 4, p[3]);
        // a da frente é maior: é ela que segura a presa
        let g = if i < 2 { 1.12 } else { 1.0 } * r.porte * (0.5 + 0.5 * r.osso);
        let em = |x: f32, y: f32, z: f32| m + Vec3::new(x, y, z) * g;
        let mut poe = |osso: usize, a: Vec3, b: Vec3, ra: f32, rb: f32, t: Tom, largo: f32, emenda: f32| volumes.push(Volume::novo(osso, a, b, ra * g, rb * g, t).largo(largo).emenda(emenda));
        poe(o + 2, m.lerp(p[2], 0.55), em(0.0, 0.004, 0.002), 0.023, 0.030, carvao(0.60, 0.026), 1.0, 0.020);
        // peito da pata, coberto de pelo até o meio dos dedos
        poe(o + 3, em(0.0, 0.002, 0.000), em(0.0, -0.004, 0.030), 0.034, 0.027, carvao(0.50, 0.022), 1.22, 0.020);
        // almofada: brasa pura, só se vê pela fresta e quando a pata levanta
        poe(o + 3, em(0.0, -0.018, 0.000), em(0.0, -0.018, 0.046), 0.022, 0.018, Tom { brasa: 1.0, ..carvao(0.20, 0.0) }, 1.6, 0.004);
        for d in 0..4 {
            let x = d as f32 - 1.5;
            // os dois do meio vão à frente; os de fora ficam para trás e abertos
            let (longe, abre) = if d == 1 || d == 2 { (1.0, 0.0155) } else { (0.62, 0.0215) };
            let (a, b) = (em(x * abre * 0.8, -0.004, 0.022), em(x * abre * 1.12, -0.0195, 0.034 + 0.030 * longe));
            // curto e gordo, mais grosso na ponta do que na raiz
            poe(o + 3, a, a.lerp(b, 0.62) + Vec3::Y * 0.007 * g, 0.0150, 0.0170, carvao(0.46, 0.012), 1.0, 0.007);
            poe(o + 3, a.lerp(b, 0.62) + Vec3::Y * 0.004 * g, b, 0.0165, 0.0158, carvao(0.34, 0.0), 1.0, 0.006);
            let dir = Vec3::new(x * 0.10, -0.42, 1.0).normalize();
            espinhos.push(Espinho { osso: o + 3, base: b + (dir * 0.010 + Vec3::Y * 0.004) * g, ponta: b + dir * 0.036 * g, raio: 0.0068 * g, cor: unha, brasa: 0.0 });
        }
        if i < 2 {
            // o quinto dedo, que não chega no chão
            let b = m.lerp(p[2], 0.42) + Vec3::new(-l * 0.026, 0.0, 0.004) * g;
            poe(o + 2, b + Vec3::new(l * 0.010, 0.010, 0.0) * g, b, 0.012, 0.010, carvao(0.50, 0.018), 1.0, 0.006);
            espinhos.push(Espinho { osso: o + 2, base: b, ponta: b + Vec3::new(-l * 0.004, -0.018, 0.014) * g, raio: 0.0050 * g, cor: unha, brasa: 0.0 });
        }
    }
    Couro { volumes, espinhos, grao: 0.0056 }
}

fn queixo(r: &Canino) -> Couro {
    let (k, j, m) = (r.cabeca * r.porte, r.mandibula, r.mascara);
    let v = |a: [f32; 3], b: [f32; 3], ra: f32, rb: f32, t: Tom| Volume::novo(0, r.na_cabeca(a.into()), r.na_cabeca(b.into()), ra * k, rb * k, t);
    let mut volumes = vec![
        v([0.0, 0.846, 0.490], [0.0, 0.832, 0.560], 0.032 * j, 0.025 * j, tom(0.60 * m, 0.05, 0.020)).largo(1.05).emenda(0.02),
        v([0.0, 0.832, 0.560], [0.0, 0.833, 0.684], 0.025 * j, 0.0160 * j, tom(0.50 * m, 0.0, 0.012)).emenda(0.02),
    ];
    let mut espinhos = vec![];
    let marfim = Vec3::new(9.0, 11.5, 9.6) / Vec3::from_array(r.tom);
    let mut dente = |a: Vec3, d: Vec3, raio: f32| espinhos.push(Espinho { osso: 0, base: r.na_cabeca(a), ponta: r.na_cabeca(a) + d * k, raio: raio * k, cor: marfim, brasa: 0.0 });
    for l in [-1.0f32, 1.0] {
        volumes.push(v([l * 0.0235, 0.8460, 0.545], [l * 0.0112, 0.8450, 0.692], 0.0062, 0.0056, tom(0.10, 0.0, 0.0)).emenda(0.006));
        for i in 0..5 {
            let q = i as f32 / 4.0;
            dente(Vec3::new(l * (0.0200 - 0.0080 * q), 0.8430, 0.560 + 0.106 * q), Vec3::new(0.0, 0.0140, 0.001), 0.0046);
        }
        // no focinho curto e pesado a presa de baixo passa do beiço
        dente(Vec3::new(l * 0.0105, 0.8430, 0.686), Vec3::new(l * 0.0030, 0.0270 * j.max(1.0), 0.002), 0.0054);
    }
    // o leito da boca, e nele a língua, que também queima
    volumes.push(v([0.0, 0.856, 0.520], [0.0, 0.852, 0.684], 0.0190, 0.0095, tom(0.10, 0.45, 0.0)).emenda(0.004).cava());
    volumes.push(v([0.0, 0.842, 0.530], [0.0, 0.8415, 0.668], 0.0120, 0.0085, tom(0.30, 0.80, 0.0)).largo(1.25).emenda(0.004));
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
    racas: Vec<Feito>,
    casca: Handle<Mesh>,
    iris: Handle<Image>,
    chifre: Handle<Mesh>,
    olho: Handle<Mesh>,
    chama: Handle<Mesh>,
    osso: Handle<StandardMaterial>,
    degrade: Handle<Image>,
}

/// Uma raça já esculpida.
struct Feito {
    corpo: [Handle<Mesh>; 3],
    patas: [Handle<Mesh>; 3],
    cabeca: [Handle<Mesh>; 3],
    queixo: [Handle<Mesh>; 3],
    bind: Handle<SkinnedMeshInverseBindposes>,
    bind_queixo: Handle<SkinnedMeshInverseBindposes>,
}

#[derive(Component)]
struct Esqueleto {
    raca: Canino,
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
    patas: [Passada; 4],
    /// lado e medidas de cada perna desta raça
    pernas: [(f32, [Vec3; 5]); 4],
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
    /// o fole: 1 no fim do salto, quando o corpo abre e o ar entra na brasa; −1 com ele encolhido
    sopro: f32,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, prepara).add_systems(Update, (monta, move_corpo, acende).chain().in_set(Fase::Mostrar));
}

fn prepara(mut cmd: Commands, racas: Res<Racas>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>, mut imagens: ResMut<Assets<Image>>, mut binds: ResMut<Assets<SkinnedMeshInverseBindposes>>) {
    // todas as raças de uma vez, no carregamento: feito quando a primeira aparece, o jogo travaria no meio da luta
    let couros = racas.brasenho.iter().flat_map(|r| {
        // pelo curto precisa de mais fios para cobrir a mesma pele
        let cheio = (1.0 / r.pelo).clamp(0.9, 2.4);
        [(corpo(r), [8200.0 * cheio, 0.150, 4.1]), (patas(r), [26000.0, 0.17, 0.7]), (cabeca(r), [36000.0 * cheio.min(1.5), 0.200, 2.3]), (queixo(r), [36000.0, 0.20, 1.3])]
    });
    let mut m = curte(&mut malhas, couros.collect());
    let mut proxima = || m.next().expect("quatro couros por raça");
    let feitos = racas
        .brasenho
        .iter()
        .map(|r| {
            let todos = ossos(r);
            Feito { corpo: proxima(), patas: proxima(), cabeca: proxima(), queixo: proxima(), bind: binds.add(descanso(&todos)), bind_queixo: binds.add(descanso(&todos[QUEIXO..=QUEIXO])) }
        })
        .collect();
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
    cmd.insert_resource(Pecas {
        racas: feitos,
        degrade,
        casca: malhas.add(casca(OLHO * 1.045)),
        iris,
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
fn chama(r: &Canino, i: usize) -> (usize, Vec3) {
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
    // costas mais gordas ou mais finas mudam a altura do dorso
    let grosso = match osso { CABECA => 0.0, PESCOCO => 0.10 * (r.pescoco[1] - 1.0), PEITO => 0.07 * (r.peito - 1.0), _ => 0.11 * (r.cintura - 1.0).max(-0.25) };
    let p = Vec3::new(lado, y + grosso - 14.0 * lado * lado, z);
    (osso, if osso == CABECA { r.na_cabeca(p) } else if osso == PESCOCO { r.no_corpo(p).lerp(r.na_cabeca(p), degrau(0.22, 0.42, z)) } else { r.no_corpo(p) })
}

#[allow(clippy::too_many_arguments)]
fn monta(mut cmd: Commands, pecas: Res<Pecas>, racas: Res<Racas>, mut seres: ResMut<Assets<Ser>>, mut mats: ResMut<Assets<StandardMaterial>>, q: Query<(Entity, &Brasenho, &Transform), Without<Esqueleto>>) {
    for (e, b, t) in &q {
        let r = &racas.brasenho[b.raca];
        let f = &pecas.racas[b.raca];
        let pelo = seres.add(pelo(StandardMaterial { base_color: Color::linear_rgb(0.042, 0.027, 0.025), perceptual_roughness: 0.82, reflectance: 0.35, cull_mode: None, ..default() }));
        let brasa = mats.add(StandardMaterial { base_color: Color::linear_rgb(0.05, 0.02, 0.015), emissive: LinearRgba::BLACK, emissive_texture: Some(pecas.degrade.clone()), perceptual_roughness: 0.9, cull_mode: None, ..default() });
        let todos = ossos(r);
        let base: Vec<Transform> = todos.iter().map(|o| o.onde).collect();
        let v = arma(&mut cmd, e, &todos);
        cmd.spawn((pele(&f.corpo, f.bind.clone(), v.clone(), 1.9), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(&f.cabeca, f.bind.clone(), v.clone(), 1.9), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(&f.patas, f.bind.clone(), v.clone(), 1.9), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        cmd.spawn((pele(&f.queixo, f.bind_queixo.clone(), vec![v[QUEIXO]], 1.9), MeshMaterial3d(pelo.clone()), ChildOf(e)));
        let em = |osso: usize, p: Vec3| p - base[osso].translation;
        let vidro = mats.add(StandardMaterial { base_color_texture: Some(pecas.iris.clone()), base_color: Color::linear_rgb(0.5, 0.5, 0.5), emissive_texture: Some(pecas.iris.clone()), perceptual_roughness: 0.10, reflectance: 0.6, ..default() });
        let mut olhos = [Entity::PLACEHOLDER; 2];
        let mut palpebras = olhos;
        for (i, l) in [-1.0f32, 1.0].into_iter().enumerate() {
            let (p, g) = olho(r, l);
            let onde = Transform::from_translation(em(CABECA, p)).with_rotation(g).with_scale(Vec3::splat(r.cabeca * r.porte));
            olhos[i] = cmd.spawn((Mesh3d(pecas.olho.clone()), MeshMaterial3d(vidro.clone()), onde, NotShadowCaster, ChildOf(v[CABECA]))).id();
            palpebras[i] = cmd.spawn((Mesh3d(pecas.casca.clone()), MeshMaterial3d(pelo.clone()), onde, NotShadowCaster, ChildOf(v[CABECA]))).id();
            let gira = Quat::from_rotation_z(-l * 0.42) * Quat::from_rotation_x(-0.70);
            if r.chifre > 0.0 {
                // chifre grande é mais grosso do que comprido
                let tam = Vec3::new(r.chifre, r.chifre.sqrt(), r.chifre) * r.cabeca * r.porte;
                cmd.spawn((Mesh3d(pecas.chifre.clone()), MeshMaterial3d(pecas.osso.clone()), Transform::from_translation(em(CABECA, r.na_cabeca(Vec3::new(l * 0.030, 0.966, 0.492)))).with_rotation(gira).with_scale(tam), ChildOf(v[CABECA])));
            }
        }
        let mut chamas: Vec<(Entity, Vec3)> = (0..CHAMAS)
            .map(|i| {
                let (osso, p) = chama(r, i);
                (cmd.spawn((Mesh3d(pecas.chama.clone()), MeshMaterial3d(brasa.clone()), Transform::from_translation(em(osso, p)), NotShadowCaster, ChildOf(v[osso]))).id(), p)
            })
            .collect();
        // a ponta do rabo é um tição
        for i in 0..5 {
            let ponta = Vec3::new(0.010 * (i as f32 * 2.4).cos(), gomo(r) * 0.72, 0.010 * (i as f32 * 2.4).sin());
            chamas.push((cmd.spawn((Mesh3d(pecas.chama.clone()), MeshMaterial3d(brasa.clone()), Transform::from_translation(ponta), NotShadowCaster, ChildOf(v[RABO + GOMOS - 1]))).id(), Vec3::NAN));
        }
        let luz = cmd.spawn((PointLight { color: Color::srgb(1.0, 0.45, 0.14), intensity: 0.0, range: 4.5, ..default() }, Transform::from_xyz(0.0, 1.05, -0.05), ChildOf(e))).id();
        cmd.entity(e).try_insert((crate::aparencia::Propria, Esqueleto {
            raca: r.clone(),
            sopro: 0.0,
            ossos: v,
            patas: std::array::from_fn(|i| Passada::em(t.transform_point(pata(r, i).1[3]).with_y(t.translation.y))),
            pernas: std::array::from_fn(|i| pata(r, i)),
            rabo: std::array::from_fn(|i| { let x = rabo(r, i); let p = t.transform_point(x.translation + x.rotation * Vec3::Y * gomo(r)); (p, p) }),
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
            altura: Mola { x: r.no_corpo(Vec3::Y * EM_PE).y, v: 0.0 },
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

/// Em que parte do ciclo cada pata está, por andadura (frente esquerda, frente direita, trás esquerda, trás direita).
/// No passo a de trás pisa e a da frente do MESMO lado vem logo depois: é a ordem de cão e raposa. A ordem cruzada é de macaco.
/// As contas de uma andadura para a outra são curtas: trocar de passo não embaralha as pernas.
const PASSO: [f32; 4] = [0.80, 0.30, 0.00, 0.50];
const TROTE: [f32; 4] = [0.50, 0.00, 0.00, 0.50];
const GALOPE: [f32; 4] = [0.50, -0.36, 0.02, 0.14];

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
        let em_pe = e.raca.no_corpo(Vec3::Y * EM_PE).y;
        e.vel = e.vel.lerp(if teleporte { Vec3::ZERO } else { andou / dt }, 1.0 - (-18.0 * dt).exp());
        let vel = e.vel.length();
        let caido = matches!(b.acao, Acao::Cai { .. });
        let (trota, galopa) = (degrau(1.0, 1.7, vel), degrau(3.2, 4.6, vel));
        // uma passada completa cobre mais chão quanto mais rápido ele vai
        let vivo = e.calor.clamp(0.0, 1.0);
        // sem fogo ele é bicho de carvão frio: tudo pesa
        let frio = if caido { 0.0 } else { 1.0 - vivo };
        let ciclo = (0.55 + 0.17 * vel + 0.25 * galopa) * (0.4 + 0.6 * e.raca.perna * e.raca.porte) * (1.0 - 0.15 * frio);
        let apoio = 0.64 - 0.11 * trota - 0.21 * galopa + 0.08 * frio;
        if vel > 0.12 {
            e.passo += vel * dt / ciclo;
        }

        // o que o corpo inteiro faz em cada ação: altura, empinar, tombar, cabeça baixa, boca, orelha para trás
        let (alto, empina, tomba, baixa, abre, orelha) = match b.acao {
            Acao::Ronda { .. } => (0.0, 0.0, 0.0, 0.55 + 0.25 * (s * 0.5).sin(), 0.06, 0.0),
            Acao::Cerca => (-0.13, 0.03, 0.0, 0.92 + 0.05 * (s * 2.0).sin(), 0.22, 0.5),
            // agacha a frente e ergue o quadril: é o aviso
            Acao::Arma { t, .. } => (-0.15 * (t * 6.0).min(1.0), 0.30, 0.0, 0.70, 0.55, 1.0),
            Acao::Bote { t, .. } => (0.05, -0.55 + 1.7 * t, 0.0, -0.15, 1.0 - 1.6 * (t - 0.30).max(0.0), 1.0),
            Acao::Recua { .. } => (-0.12, -0.16, 0.0, 0.45, 0.6, 0.8),
            Acao::Volta { .. } => (-0.03, 0.0, 0.0, 0.30, 0.3, 0.2),
            Acao::Treme { .. } => (-0.08, -0.12, 0.10, -0.2, 0.6, 0.9),
            Acao::Voa { t } => (-0.05, -0.5, 1.2 * (1.0 - (t * 1.6 - 0.4).abs()).max(0.0), -0.4, 0.8, 0.6),
            Acao::Aberto => (-0.41, 0.0, 1.30, 0.0, 0.5 + 0.2 * (s * 9.0).sin(), 0.7),
            Acao::Foge => (-0.06, 0.0, 0.0, 0.2, 0.4, 1.0),
            Acao::Sacode { .. } => (-0.05, 0.04, 0.0, 0.62, 0.12, 0.35),
            Acao::Acende { .. } => (-0.02, -0.1, 0.0, 0.40, 0.7, 0.0),
            Acao::Cai { .. } => (-0.44, 0.0, 1.50, 0.1, 0.25, 0.3),
        };
        // a natureza no corpo: cabeça e rabo do corajoso ficam altos, os do medroso se escondem
        let j = b.jeito;
        let finge = matches!(b.acao, Acao::Arma { finta: true, .. });
        let (medroso, valente) = ((0.5 - j.coragem).max(0.0) * 2.0, (j.coragem - 0.5).max(0.0) * 2.0);
        let livre = matches!(b.acao, Acao::Ronda { .. } | Acao::Cerca | Acao::Volta { .. }) as i32 as f32;
        let alto = alto - livre * (0.030 * medroso + if b.acuado { 0.05 } else { 0.0 }) + livre * 0.020 * valente;
        let baixa = baixa + livre * (0.22 * medroso - 0.24 * valente + 0.20 * (j.preguica - 0.5).max(0.0));
        let orelha = orelha + livre * 0.5 * medroso;
        // o esfomeado anda de boca aberta
        let abre = abre + livre * 0.28 * (j.gula - 0.5).max(0.0);
        // pancada nova: o corpo cede para onde foi empurrado antes de a mola trazer de volta
        if matches!(b.acao, Acao::Treme { t, .. } if t <= dt * 1.5) {
            let d = volta * ini.sacode.normalize_or_zero();
            e.curva.v += d.x * 9.0;
            e.tomba.v -= d.x * 6.0;
            e.empina.v += d.z * 4.0;
        }
        // a volta do passo, de 0 a 1 vira ângulo; `em(x)` vale 1 quando a volta está em x
        let em = |x: f32| (TAU * (e.passo - x)).cos();
        // passo e trote: o corpo sobe duas vezes por volta, no instante em que as patas trocam
        let bate = (2.0 * TAU * (e.passo - 0.03)).cos() * (0.004 + 0.010 * trota) * (vel / 0.8).min(1.0) * (1.0 - galopa) * (1.0 - 0.6 * frio);
        // galope: garupa e ombros sobem em horas diferentes, e é isso que balança as costas
        let (ombro, garupa) = (0.062 * em(0.18) * galopa, 0.050 * em(0.42) * galopa);
        // com fogo dentro o corpo é um fole: encolhido prende o ar, esticado sopra a brasa
        let dobra = em(0.47) * 0.27 * galopa * (0.6 + 0.4 * vivo);
        let respira = if caido { 0.0 } else { (s * (2.6 + 3.0 * abre + 2.0 * frio)).sin() };
        e.sopro = if galopa > 0.05 { -em(0.47) * galopa } else { 0.35 * respira };
        let (dura, freio) = (230.0 - 90.0 * frio, 20.0 - 2.0 * frio);
        let y = e.altura.vai(em_pe + (alto - 0.055 * frio) * e.raca.porte + bate + (ombro + garupa) * 0.5 + 0.007 * respira, dura, freio, dt);
        let empina = e.empina.vai(empina, 170.0, 16.0, dt) - (ombro - garupa) / 0.48;
        let lado = if (b.semente * 3.0) as i32 % 2 == 0 { 1.0 } else { -1.0 };
        // inclina para dentro da curva, como moto
        let tomba = e.tomba.vai(tomba * lado - (virou * vel * 0.018).clamp(-0.30, 0.30), 110.0, 13.0, dt);
        let baixa = e.baixa.vai(baixa + 0.38 * frio + 0.14 * trota * (1.0 - galopa), 90.0, 13.0, dt);
        let abre = e.abre.vai(abre, 260.0, 20.0, dt).max(0.0);
        let curva = e.curva.vai((virou * 0.10).clamp(-0.45, 0.45), 120.0, 15.0, dt);
        let orelha = e.orelha.vai(orelha + 0.6 * ((s * 0.9).sin() > 0.985) as i32 as f32, 240.0, 16.0, dt);
        let firme = 1.0 - (tomba.abs() - 0.35).clamp(0.0, 0.5) * 2.0;

        // ---- espinha: tudo no espaço do bicho; no fim vira local
        let mut g = e.base.clone();
        // frio treme em ondas: o corpo inteiro, rápido e miúdo
        let calafrio = frio * (0.35 + 0.65 * degrau(0.1, 0.8, (s * 1.7).sin()));
        let treme = volta * ini.sacode * (s * 95.0).sin() + Vec3::new((s * 63.0).sin(), 0.5 * (s * 71.0).sin(), 0.0) * 0.0045 * calafrio;
        let gira = Quat::from_rotation_z(tomba) * Quat::from_rotation_x(empina);
        // gira em volta do meio do tronco, não do peito
        let eixo = Vec3::new(0.0, y, -0.10) + treme;
        let no_corpo = |p: Vec3| eixo + gira * (p - Vec3::new(0.0, em_pe, -0.10));
        // no passo e no trote, ombro e quadril gingam ao contrário. Frio, a garupa balança mais: as patas de trás vêm arrastadas
        let ginga = (TAU * (e.passo - 0.12)).sin() * (0.10 + 0.06 * frio) * (vel / 1.2).min(1.0) * (1.0 - galopa);
        // sacudida de cachorro: começa na cabeça e corre até o rabo, que é o último a parar
        let sacode = |atraso: f32, quanto: f32| match b.acao {
            Acao::Sacode { t } => {
                let k = t - atraso;
                quanto * degrau(0.0, 0.10, k) * (1.0 - degrau(SACODE - 0.30, SACODE - 0.10, k)) * (TAU * 4.6 * k).sin()
            }
            _ => 0.0,
        };
        let torce = [sacode(0.0, 0.75), sacode(0.03, 0.55), sacode(0.06, 0.38), sacode(0.09, 0.42), sacode(0.12, 0.46)];
        let r = gira * Quat::from_rotation_y(curva * 0.5 + ginga * 0.6) * Quat::from_rotation_x(dobra * 0.45) * Quat::from_rotation_z(torce[2]);
        g[PEITO] = Transform::from_translation(no_corpo(e.base[PEITO].translation)).with_rotation(r);
        let segue = |g: &[Transform], pai: usize, i: usize, r: Quat| {
            let p = g[pai];
            Transform::from_translation(p.translation + p.rotation * (e.base[i].translation - e.base[pai].translation)).with_rotation(p.rotation * r)
        };
        g[LOMBO] = segue(&g, PEITO, LOMBO, Quat::from_rotation_y(-curva * 0.7 - ginga * 0.6) * Quat::from_rotation_x(-dobra * 0.9) * Quat::from_rotation_z(torce[3] - torce[2]));
        g[QUADRIL] = segue(&g, LOMBO, QUADRIL, Quat::from_rotation_y(-curva * 0.7 - ginga * 0.6) * Quat::from_rotation_x(-dobra * 0.9) * Quat::from_rotation_z(torce[4] - torce[3]));

        // ---- cabeça: o pescoço abaixa e a cabeça continua no nível, virada para quem ele caça
        let caca = !matches!(b.acao, Acao::Ronda { .. } | Acao::Foge | Acao::Sacode { .. } | Acao::Acende { .. } | Acao::Aberto | Acao::Voa { .. }) && !caido;
        let alvo = if caca { volta * (heroi.translation + Vec3::Y * 1.25 - t.translation) } else { Vec3::new((s * 0.7).sin() * 1.2, 0.5, 3.0) };
        let d = alvo - Vec3::new(0.0, 0.8, 0.45);
        let (quer_y, quer_x) = (d.x.atan2(d.z.max(0.05)).clamp(-1.15, 1.15), (-d.y).atan2(d.xz().length()).clamp(-0.55, 0.60));
        let olha = (e.olha.0.vai(quer_y * firme, 120.0, 16.0, dt), e.olha.1.vai(quer_x * firme, 120.0, 16.0, dt));
        let nuca = baixa * 0.62 - empina * 0.55 + (2.0 * TAU * (e.passo - 0.10)).cos() * 0.05 * (vel / 2.0).min(1.0) + 0.05 * calafrio * (s * 58.0).sin();
        g[PESCOCO] = segue(&g, PEITO, PESCOCO, Quat::from_rotation_y(olha.0 * 0.42 - curva * 0.3) * Quat::from_rotation_x(nuca) * Quat::from_rotation_z(torce[1] - torce[2] - tomba * 0.35 * firme));
        g[CABECA] = segue(&g, PESCOCO, CABECA, Quat::IDENTITY);
        let nivel = Quat::from_rotation_y(olha.0 * 0.95) * Quat::from_rotation_x(0.10 + olha.1 + 0.10 * abre * -1.0) * Quat::from_rotation_z(torce[0]);
        let mole = g[PESCOCO].rotation * Quat::from_rotation_x(0.35) * Quat::from_rotation_z(0.25 * lado);
        g[CABECA].rotation = mole.slerp(nivel, firme);
        g[QUEIXO] = segue(&g, CABECA, QUEIXO, Quat::from_rotation_x(abre * 0.60));
        // rosnando o beiço sobe e treme, e os dentes aparecem
        let rosna = match b.acao {
            // quem finge não mostra os dentes
            Acao::Arma { finta: true, .. } => 0.0,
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
            // ninguém se sacode de olho aberto
            Acao::Sacode { .. } => 0.95,
            Acao::Arma { .. } | Acao::Bote { .. } | Acao::Cerca => 0.12,
            _ => 0.05 + 0.30 * frio,
        };
        let pesa = pisca.max(pesa);
        for i in 0..2 {
            let (p, g0) = olho(&e.raca, i as f32 * 2.0 - 1.0);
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
            g[ORELHA + l] = segue(&g, CABECA, ORELHA + l, Quat::from_rotation_x(-0.75 * orelha) * Quat::from_rotation_z(-x * 0.35 * orelha - sacode(0.05, 0.8)));
        }

        // ---- rabo: corrente que quer uma pose mas tem inércia própria
        let raiz = segue(&g, QUADRIL, RABO, Quat::IDENTITY);
        let ergue = match b.acao {
            Acao::Arma { .. } | Acao::Bote { .. } | Acao::Cerca => 0.55,
            Acao::Foge => -0.75,
            _ => 0.15,
        } + 0.35 * galopa - 0.75 * frio + livre * (0.35 * valente - 0.75 * medroso) + if finge { 0.35 } else { 0.0 };
        let comp = gomo(&e.raca);
        // brincalhão abana; e na finta o rabo entrega
        let arte = (j.arte - 0.5).max(0.0) * 2.0;
        let abana = if finge { 0.75 * (s * 15.0).sin() } else if matches!(b.acao, Acao::Sacode { .. }) { sacode(0.16, 0.7) } else { (s * (2.6 + 2.0 * arte)).sin() * (0.14 * arte + if matches!(b.acao, Acao::Cerca | Acao::Arma { .. }) { 0.10 } else { 0.24 }) };
        let mut base = t.transform_point(raiz.translation);
        let mut dir = t.rotation * g[QUADRIL].rotation * Quat::from_rotation_y(abana) * Quat::from_rotation_x(ergue) * Vec3::new(0.0, -0.30, -0.95).normalize();
        let direita = t.rotation * g[QUADRIL].rotation * Vec3::X;
        for i in 0..GOMOS {
            let (mut p, antes) = e.rabo[i];
            if teleporte || p.distance(base) > 1.0 {
                p = base + dir * comp;
                e.rabo[i].1 = p;
            }
            let quer = base + dir * comp;
            let mut n = p + (p - if teleporte { p } else { antes }) * (-17.0 * dt).exp() + Vec3::NEG_Y * if caido { 9.0 } else { 1.6 } * dt * dt;
            n = n.lerp(quer, 1.0 - (-(if caido { 2.0 } else { 16.0 - i as f32 * 1.6 }) * dt).exp());
            n.y = n.y.max(t.translation.y + 0.04);
            n = base + (n - base).normalize_or(dir) * comp;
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
        let mut livre = !e.patas.iter().any(|p| p.solto > 0.0);
        let ritmo = Ritmo { vel: e.vel, ciclo, apoio, chao: t.translation.y, folga: 0.10, ajeita: 0.20, dt };
        for i in 0..4 {
            let (l, p) = e.pernas[i];
            let tras = i >= 2;
            let tronco = if tras { QUADRIL } else { PEITO };
            let h = g[tronco].translation + g[tronco].rotation * (p[0] - e.base[tronco].translation);
            let f = &mut e.patas[i];
            // onde ela ficaria se ele parasse agora
            let casa = t.translation + t.rotation * Vec3::new(p[3].x * if matches!(b.acao, Acao::Arma { .. }) { 1.35 } else { 1.05 }, 0.0, p[3].z);
            let (onde, pisa);
            let mut dedo = 0.0;
            if no_ar {
                // no ar ou caído: a frente estica, a traseira empurra
                let mexe = 0.05 * (s * 7.0 * (!caido) as i32 as f32 + i as f32 * 2.0).sin();
                let puxa = match b.acao {
                    Acao::Bote { t, .. } => Vec3::new(0.0, -0.36 - 0.12 * t, if tras { -0.40 + 1.0 * t } else { 0.42 - 0.55 * t }),
                    _ => Vec3::new(l * 0.02, -0.47, if tras { -0.10 } else { 0.10 } + mexe + if i % 2 == 0 { 0.06 } else { -0.05 }),
                };
                onde = h + gira * puxa * e.raca.perna * e.raca.porte;
                dedo = 0.7;
                pisa = -0.4;
                *f = Passada { no_ar: true, ..Passada::em(t.transform_point(onde)) };
            } else {
                let fase = (e.passo + PASSO[i] * (1.0 - trota) + TROTE[i] * trota * (1.0 - galopa) + GALOPE[i] * trota * galopa).rem_euclid(1.0);
                let (lugar, voo) = f.anda(casa, fase, parado, livre, &ritmo);
                livre &= f.solto <= 0.0;
                let arco = if voo < 0.0 { (-voo * PI).sin() } else { (voo.powf(0.8) * PI).sin() };
                // as da frente sobem mais no trote; no galope as quatro dobram até o meio da perna. Frio, as de trás mal saem do chão
                let alto = if voo < 0.0 { 0.05 } else if tras { (0.040 - 0.006 * trota + 0.17 * galopa) * (1.0 - 0.80 * frio) } else { (0.046 + 0.018 * trota + 0.17 * galopa) * (1.0 - 0.45 * frio) };
                onde = volta * (lugar - t.translation) + Vec3::Y * (p[3].y + arco * alto * e.raca.porte);
                if voo > 0.0 {
                    dedo = arco * 0.9;
                    // frio, a ponta dos dedos de trás raspa no chão
                    pisa = -arco * if tras { 1.0 - 1.5 * frio } else { 1.0 };
                } else {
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
        // a crina só levanta quando é para valer
        let arrepia = matches!(b.acao, Acao::Arma { finta: false, .. } | Acao::Bote { .. }) as i32 as f32;
        for (i, (c, p)) in e.chamas.iter().enumerate() {
            let k = i as f32;
            let no_rabo = p.is_nan();
            let onda = (s * 7.0 - k * 0.55).sin() * (0.04 + 0.13 * vivo) + (s * 13.0 + k * 1.7).sin() * 0.05 * vivo;
            let tam = (0.55 + 0.70 * acaso(k * 7.7) + 0.35 * (1.0 - k / CHAMAS as f32)) * (0.50 + 0.50 * vivo + 0.30 * arrepia + 0.10 * (s * 11.0 + k * 2.3).sin() * vivo + 0.22 * e.sopro * vivo) * e.raca.crina;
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
        // a brasa sobe e desce com o fole do corpo
        let brilho = e.calor * (1.0 + 0.07 * ((tempo.elapsed_secs() + b.semente) * 7.0).sin() + 0.16 * e.sopro);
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
            let c = (Vec3::new(0.042, 0.027, 0.025) * Vec3::from_array(e.raca.tom)).lerp(soma / peso.max(1e-6), (peso / m.cabe() * 0.8).min(0.6));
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
        for r in &Racas::carrega().brasenho {
            assert_eq!(ossos(r).len(), TODOS);
            assert!([corpo(r), cabeca(r), patas(r)].iter().flat_map(|c| &c.volumes).all(|v| v.osso < TODOS));
            for i in 0..4 {
                let (_, p) = pata(r, i);
                // sobra perna para dobrar: em pé ela não pode estar esticada
                let (l1, l2) = (p[0].distance(p[1]), p[1].distance(p[2]));
                assert!(p[0].distance(p[2]) < (l1 + l2) * 0.985, "{}: pata {i} esticada", r.id);
                assert!(p[4].y < 0.03, "{}: pata {i} fora do chão", r.id);
            }
        }
    }

    /// Medido em raposa e cão: depois da pata de trás, a próxima a pisar é a da frente do mesmo lado.
    #[test]
    fn no_passo_a_da_frente_segue_a_de_tras_do_mesmo_lado() {
        let pisa = PASSO.map(|x| (-x).rem_euclid(1.0));
        for (tras, frente) in [(2, 0), (3, 1)] {
            let depois = (pisa[frente] - pisa[tras]).rem_euclid(1.0);
            assert!((0.05..0.25).contains(&depois), "{depois}");
        }
    }

    #[test]
    fn trocar_de_andadura_nao_embaralha_as_pernas() {
        for i in 0..4 {
            assert!((PASSO[i] - TROTE[i]).abs() <= 0.31 && (TROTE[i] - GALOPE[i]).abs() <= 0.37);
        }
    }
}
