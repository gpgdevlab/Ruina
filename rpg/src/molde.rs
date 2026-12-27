//! Ferramentas para bicho feito em código: malha com cor por vértice, pelo, osso, perna de dois ossos e mola.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;

use crate::cena::acaso;

/// Valor que persegue outro com inércia: é o que dá balanço a orelha, rabo e corpo.
#[derive(Clone, Copy, Default)]
pub struct Mola {
    pub x: f32,
    pub v: f32,
}

impl Mola {
    pub fn vai(&mut self, alvo: f32, dura: f32, freio: f32, dt: f32) -> f32 {
        // em passos pequenos: com o quadro longo, mola dura explode
        let n = (dt / 0.008).ceil().max(1.0);
        for _ in 0..n as usize {
            self.v += ((alvo - self.x) * dura - self.v * freio) * dt / n;
            self.x += self.v * dt / n;
        }
        self.x
    }
}

/// Junta triângulos com cor por vértice.
#[derive(Default)]
pub struct Molde {
    pub pos: Vec<[f32; 3]>,
    pub nor: Vec<[f32; 3]>,
    pub cor: Vec<[f32; 4]>,
    pub idx: Vec<u32>,
}

impl Molde {
    pub fn v(&mut self, p: Vec3, n: Vec3, c: f32) -> u32 {
        self.pos.push(p.to_array());
        self.nor.push(n.normalize_or(Vec3::Y).to_array());
        self.cor.push([c, c, c, 1.0]);
        self.pos.len() as u32 - 1
    }
    pub fn malha(self) -> Mesh {
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; self.pos.len()])
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.pos)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.nor)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.cor)
            .with_inserted_indices(Indices::U32(self.idx))
    }
    /// Torno: perfil (altura, raio) girado em volta de Y.
    pub fn torno(mut self, perfil: &[(f32, f32)], lados: usize, cor: f32) -> Self {
        let ini = self.pos.len() as u32;
        for (i, &(y, r)) in perfil.iter().enumerate() {
            let (a, b) = (perfil[i.saturating_sub(1)], perfil[(i + 1).min(perfil.len() - 1)]);
            let n = Vec2::new(b.0 - a.0, a.1 - b.1).normalize_or(Vec2::X);
            for k in 0..lados {
                let g = k as f32 / lados as f32 * TAU;
                self.v(Vec3::new(g.cos() * r, y, g.sin() * r), Vec3::new(g.cos() * n.x, n.y, g.sin() * n.x), cor);
            }
        }
        let l = lados as u32;
        for i in 0..perfil.len() as u32 - 1 {
            for k in 0..l {
                let (a, b) = (ini + i * l + k, ini + i * l + (k + 1) % l);
                self.idx.extend([a, a + l, b, b, a + l, b + l]);
            }
        }
        self
    }
    /// Um tufo de pelo: pirâmide torta de três lados. A luz bate nele como se fosse a bola inteira, senão vira ouriço.
    pub fn tufo(&mut self, base: Vec3, normal: Vec3, cai: Vec3, comp: f32, larg: f32, claro: f32) {
        let eixo = (normal + cai * 0.45).normalize_or(normal);
        let ponta = (normal * 0.55 + cai).normalize_or(eixo);
        let lado = eixo.any_orthonormal_vector();
        let outro = eixo.cross(lado);
        let (meio, fim) = (base + eixo * comp * 0.5, base + eixo * comp * 0.5 + ponta * comp * 0.55);
        let mut v = [0u32; 6];
        for k in 0..3 {
            let g = k as f32 / 3.0 * TAU;
            let d = lado * g.cos() + outro * g.sin();
            v[k] = self.v(base + d * larg, normal + d * 0.22, claro * 0.38);
            v[k + 3] = self.v(meio + d * larg * 0.62, normal + d * 0.22, claro * 0.72);
        }
        let p = self.v(fim, normal + ponta * 0.3, claro * 1.15);
        for k in 0..3 {
            let j = (k + 1) % 3;
            self.idx.extend([v[k], v[j], v[k + 3], v[j], v[j + 3], v[k + 3], v[k + 3], v[j + 3], p]);
        }
    }
}

/// Bola de pelo. `raios`: meio-tamanhos. `cara`: onde o pelo fica curto para os olhos aparecerem.
pub fn bola(raios: Vec3, tufos: usize, comp: (f32, f32), larg: f32, claro: f32, cara: bool, semente: f32) -> Mesh {
    let mut m = Molde::default();
    // o miolo tapa os vãos entre os tufos
    let perfil: Vec<(f32, f32)> = (0..=10).map(|i| (-(i as f32 / 10.0 * PI).cos() * 0.94, (i as f32 / 10.0 * PI).sin() * 0.94 + 0.001)).collect();
    m = m.torno(&perfil, 16, 0.4 * claro);
    m.pos.iter_mut().for_each(|p| *p = (Vec3::from_array(*p) * raios).to_array());
    let frente = Vec3::new(0.0, 0.16, 1.0).normalize();
    for i in 0..tufos {
        // espiral de Fibonacci: espalha pontos na esfera sem amontoar nos polos
        let y = 1.0 - 2.0 * (i as f32 + 0.5) / tufos as f32;
        let g = i as f32 * 2.399_963 + semente;
        let r = (1.0 - y * y).sqrt();
        let n = Vec3::new(g.cos() * r, y, g.sin() * r);
        let s = |k: f32| acaso(i as f32 * 1.93 + semente * 7.1 + k);
        let rosto = if cara { ((n.dot(frente) - 0.58) / 0.22).clamp(0.0, 1.0) } else { 0.0 };
        // penteado para trás e para baixo; no rosto, abre em volta dos olhos
        let vento = Vec3::new(s(0.1) - 0.5, -0.45 + 0.5 * (s(0.2) - 0.5), -0.9);
        let abre = n - frente * n.dot(frente);
        let cai = vento.lerp(abre.normalize_or(vento) * 1.2, rosto);
        let cai = cai - n * cai.dot(n).max(0.0);
        let c = (comp.0 + (comp.1 - comp.0) * s(0.3).powi(2)) * (1.0 - 0.72 * rosto);
        m.tufo(n * raios * 0.92, (n / raios).normalize(), cai, c, larg * (0.8 + 0.5 * s(0.4)), (0.78 + 0.34 * s(0.5)) * claro);
    }
    m.malha()
}

/// Meia esfera virada para cima: a pálpebra que desce.
pub fn casca(r: f32) -> Mesh {
    let mut m = Molde::default();
    let (a, b) = (16, 7);
    for j in 0..=b {
        let f = j as f32 / b as f32 * PI * 0.5;
        for i in 0..=a {
            let g = i as f32 / a as f32 * TAU;
            let d = Vec3::new(g.cos() * f.cos(), f.sin(), g.sin() * f.cos());
            m.v(d * r, d, 1.0);
            if i > 0 && j > 0 {
                let q = m.pos.len() as u32 - 1;
                let w = a + 1;
                m.idx.extend([q, q - 1, q - w, q - 1, q - w - 1, q - w]);
            }
        }
    }
    m.malha()
}

/// Joelho de uma perna de dois ossos. `dobra` é para que lado ele aponta.
pub fn joelho(a: Vec3, b: Vec3, l1: f32, l2: f32, dobra: Vec3) -> (Vec3, Vec3) {
    let d = b - a;
    let c = d.length().clamp((l1 - l2).abs() + 0.005, l1 + l2 - 0.002);
    let eixo = d.normalize_or(Vec3::NEG_Y);
    let x = (l1 * l1 - l2 * l2 + c * c) / (2.0 * c);
    let h = (l1 * l1 - x * x).max(0.0).sqrt();
    let fora = (dobra - eixo * dobra.dot(eixo)).normalize_or(Vec3::Y);
    (a + eixo * x + fora * h, a + eixo * c)
}

/// Osso comprido: Y corre por ele e X fica sempre para a direita do corpo. Sem isso, a perna torceria ao passar pela vertical.
pub fn comprido(de: Vec3, ate: Vec3, direita: Vec3) -> Transform {
    let y = (ate - de).normalize_or(Vec3::NEG_Y);
    let z = direita.cross(y).normalize_or(Vec3::Z);
    Transform::from_translation(de).with_rotation(Quat::from_mat3(&Mat3::from_cols(y.cross(z), y, z)))
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn mola_para_no_alvo_mesmo_com_quadro_longo() {
        let mut m = Mola::default();
        for _ in 0..60 {
            m.vai(1.0, 300.0, 15.0, 0.1);
        }
        assert!((m.x - 1.0).abs() < 0.01, "{}", m.x);
    }
}
