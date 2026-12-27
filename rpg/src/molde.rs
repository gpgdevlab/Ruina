//! Ferramentas para bicho feito em código: malha com cor por vértice, pelo, osso, perna de dois ossos e mola.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;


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
}

/// 0 até `a`, 1 depois de `b`, macio no meio.
pub fn degrau(a: f32, b: f32, x: f32) -> f32 {
    let k = ((x - a) / (b - a)).clamp(0.0, 1.0);
    k * k * (3.0 - 2.0 * k)
}

/// Uma pata que planta num ponto do MUNDO e só solta quando chega a vez dela: por isso não patina.
#[derive(Clone, Copy, Default, Debug)]
pub struct Passada {
    pub chao: Vec3,
    pub de: Vec3,
    pub no_ar: bool,
    /// passinho de quem está parado e quer se ajeitar, 0..1
    pub solto: f32,
}

/// O que as patas de um bicho têm em comum neste quadro.
#[derive(Clone, Copy, Debug)]
pub struct Ritmo {
    pub vel: Vec3,
    /// metros andados numa volta completa das patas
    pub ciclo: f32,
    /// parte da volta em que a pata fica no chão
    pub apoio: f32,
    /// altura do chão
    pub chao: f32,
    /// parado, a que distância do lugar certo ela resolve se mexer
    pub folga: f32,
    /// quanto dura esse passinho
    pub ajeita: f32,
    pub dt: f32,
}

impl Passada {
    pub fn em(p: Vec3) -> Self {
        Self { chao: p, de: p, ..default() }
    }

    /// `casa`: onde a pata ficaria se ele parasse agora. `fase` menor que o apoio é no chão. `livre`: nenhuma outra está se ajeitando.
    /// Devolve onde ela está (na altura do chão) e quanto do voo já passou: 0 é plantada; negativo é o passinho de ajeitar.
    pub fn anda(&mut self, casa: Vec3, fase: f32, parado: bool, livre: bool, r: &Ritmo) -> (Vec3, f32) {
        // pisa à frente da casa: o meio do apoio cai debaixo do corpo
        let adiante = casa + r.vel * (r.apoio * r.ciclo * 0.5 / r.vel.length().max(0.2));
        if parado && self.solto <= 0.0 && (self.no_ar || livre && self.chao.with_y(casa.y).distance(casa) > r.folga) {
            (self.solto, self.de, self.no_ar) = (1e-3, self.chao, false);
        }
        if self.solto > 0.0 {
            self.solto = (self.solto + r.dt / r.ajeita).min(1.0);
            let k = self.solto;
            let onde = self.de.lerp(casa, degrau(0.0, 1.0, k)).with_y(r.chao);
            if k >= 1.0 {
                (self.solto, self.chao) = (0.0, onde);
            }
            return (onde, -k);
        }
        if parado || fase < r.apoio {
            if self.no_ar {
                (self.no_ar, self.chao) = (false, adiante);
            }
            // ficou para trás demais (empurrão, curva fechada): escorrega o que faltar
            self.chao = (casa + (self.chao - casa).clamp_length_max(r.folga * 1.6 + r.ciclo * r.apoio * 0.62)).with_y(r.chao);
            return (self.chao, 0.0);
        }
        if !self.no_ar {
            (self.no_ar, self.de) = (true, self.chao);
        }
        let k = (fase - r.apoio) / (1.0 - r.apoio);
        self.chao = self.de.lerp(adiante, degrau(-0.05, 1.0, k)).with_y(r.chao);
        (self.chao, k.max(1e-3))
    }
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
            // escura, e quase preta na beirada: clara, olho fechado parece olho branco
            m.v(d * r, d, 0.12 + 0.34 * (f * 5.0).min(1.0));
            if i > 0 && j > 0 {
                let q = m.pos.len() as u32 - 1;
                let w = a + 1;
                m.idx.extend([q, q - w, q - 1, q - 1, q - w, q - w - 1]);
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
    /// Do avesso, a placa de vídeo joga fora o lado de fora, e o bicho dorme de olho aberto.
    #[test]
    fn a_palpebra_vira_para_fora() {
        let m = casca(1.0);
        let p = m.attribute(Mesh::ATTRIBUTE_POSITION).unwrap().as_float3().unwrap();
        let idx: Vec<usize> = m.indices().unwrap().iter().collect();
        for t in idx.chunks_exact(3) {
            let [a, b, c] = [t[0], t[1], t[2]].map(|i| Vec3::from(p[i]));
            let n = (b - a).cross(c - a);
            assert!(n.length() < 1e-6 || n.dot(a + b + c) > 0.0, "{a} {b} {c}");
        }
    }

    #[test]
    fn a_pata_no_chao_nao_patina() {
        let r = Ritmo { vel: Vec3::Z, ciclo: 0.5, apoio: 0.6, chao: 0.0, folga: 0.1, ajeita: 0.2, dt: 0.01 };
        let (mut p, mut x, mut fase, mut antes) = (Passada::em(Vec3::ZERO), 0.0f32, 0.0f32, (Vec3::ZERO, 1.0));
        for i in 0..400 {
            x += r.dt;
            fase = (fase + r.dt / r.ciclo).fract();
            let (onde, voo) = p.anda(Vec3::Z * x, fase, false, true, &r);
            assert!(i < 60 || voo != 0.0 || antes.1 != 0.0 || onde.distance(antes.0) < 1e-4, "escorregou no quadro {i}");
            assert!((onde.z - x).abs() < 0.35);
            antes = (onde, voo);
        }
    }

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
