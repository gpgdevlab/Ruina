//! O que cresce: malhas de planta, raiz e cabelo feitas de três peças só (cano, folha e bola), com cor por vértice.
//! Tudo aqui é desenho: quem decide o que queima e o que bate são as regras de cada um.
use std::f32::consts::{PI, TAU};

use bevy::asset::RenderAssetUsages;
use bevy::mesh::{Indices, PrimitiveTopology};
use bevy::prelude::*;

use crate::andar::Dado;

#[derive(Default, Clone)]
pub struct Verde {
    pos: Vec<[f32; 3]>,
    nor: Vec<[f32; 3]>,
    cor: Vec<[f32; 4]>,
    idx: Vec<u32>,
}

fn tinta(h: &str) -> [f32; 4] {
    Color::from(Srgba::hex(h).unwrap_or_else(|_| panic!("cor torta: {h}"))).to_linear().to_f32_array()
}

impl Verde {
    fn v(&mut self, p: Vec3, n: Vec3, c: [f32; 4]) -> u32 {
        self.pos.push(p.to_array());
        self.nor.push(n.normalize_or(Vec3::Y).to_array());
        self.cor.push(c);
        self.pos.len() as u32 - 1
    }

    /// Cano que passa pelos pontos (lugar, grossura). As pontas ficam abertas: ponta fina não precisa de tampa.
    pub fn cano(mut self, por: &[(Vec3, f32)], lados: u32, cor: &str) -> Self {
        let c = tinta(cor);
        let ini = self.pos.len() as u32;
        let ult = por.len() - 1;
        // o lado gira o mínimo possível de um anel para o outro: assim o cano não se torce
        let mut lado = (por[1].0 - por[0].0).normalize_or(Vec3::Y).any_orthonormal_vector();
        for i in 0..=ult {
            let eixo = (por[(i + 1).min(ult)].0 - por[i.saturating_sub(1)].0).normalize_or(Vec3::Y);
            lado = (lado - eixo * lado.dot(eixo)).normalize_or(eixo.any_orthonormal_vector());
            let outro = eixo.cross(lado);
            for k in 0..lados {
                let (s, co) = (k as f32 / lados as f32 * TAU).sin_cos();
                let n = lado * co + outro * s;
                self.v(por[i].0 + n * por[i].1, n, c);
            }
        }
        for i in 0..ult as u32 {
            for k in 0..lados {
                let (a, b) = (ini + i * lados + k, ini + i * lados + (k + 1) % lados);
                self.idx.extend([a, b, a + lados, b, b + lados, a + lados]);
            }
        }
        self
    }

    /// Folha: um losango dobrado no meio, visto dos dois lados.
    pub fn folha(mut self, base: Vec3, ponta: Vec3, larga: f32, cor: &str) -> Self {
        let c = tinta(cor);
        let eixo = (ponta - base).normalize_or(Vec3::Y);
        let lado = eixo.cross(Vec3::Y).normalize_or(Vec3::X) * larga * 0.5;
        let meio = base.lerp(ponta, 0.45);
        let cima = lado.cross(eixo).normalize_or(Vec3::Y);
        let cima = if cima.y < 0.0 { -cima } else { cima };
        for (a, b, frente) in [(meio + lado, meio - lado, true), (meio - lado, meio + lado, false)] {
            // a normal aponta sempre para o céu: folha fina iluminada por baixo viraria um buraco preto
            let i = [base, a, ponta, b].map(|p| self.v(p, if frente { cima } else { cima * 0.8 + Vec3::Y * 0.2 }, c));
            self.idx.extend([i[0], i[1], i[2], i[0], i[2], i[3]]);
        }
        self
    }

    /// Bola amassada: `t` são os três raios.
    pub fn bola(mut self, c: Vec3, t: Vec3, cor: &str) -> Self {
        let tom = tinta(cor);
        let (a, b) = (8u32, 5u32);
        let ini = self.pos.len() as u32;
        for j in 0..=b {
            let (s, co) = (j as f32 / b as f32 * PI).sin_cos();
            for i in 0..a {
                let (x, z) = (i as f32 / a as f32 * TAU).sin_cos();
                let d = Vec3::new(x * s, co, z * s);
                self.v(c + d * t, d / t, tom);
            }
        }
        for j in 0..b {
            for i in 0..a {
                let (p, q) = (ini + j * a + i, ini + j * a + (i + 1) % a);
                self.idx.extend([p, p + a, q, q, p + a, q + a]);
            }
        }
        self
    }

    /// Pano: uma folha de `nx` por `ny` quadros, vista dos dois lados. `onde(u, v)` diz o lugar e `cor(u, v)` a cor de cada quadro.
    pub fn lencol<'a>(mut self, nx: usize, ny: usize, onde: impl Fn(f32, f32) -> Vec3, cor: impl Fn(f32, f32) -> &'a str) -> Self {
        let p = |i: usize, j: usize| onde(i as f32 / nx as f32, j as f32 / ny as f32);
        for j in 0..ny {
            for i in 0..nx {
                let q = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)];
                let n = (q[2] - q[0]).cross(q[1] - q[3]).normalize_or(Vec3::Y);
                let c = tinta(cor((i as f32 + 0.5) / nx as f32, (j as f32 + 0.5) / ny as f32));
                let a = q.map(|x| self.v(x, n, c));
                self.idx.extend([a[0], a[2], a[1], a[0], a[3], a[2]]);
                // o avesso, um pouco mais escuro
                let c = [c[0] * 0.55, c[1] * 0.55, c[2] * 0.6, 1.0];
                let b = q.map(|x| self.v(x, -n, c));
                self.idx.extend([b[0], b[1], b[2], b[0], b[2], b[3]]);
            }
        }
        self
    }

    /// Caixa: `t` é o tamanho inteiro.
    pub fn caixa(mut self, c: Vec3, t: Vec3, cor: &str) -> Self {
        let tom = tinta(cor);
        let m = t * 0.5;
        for n in [Vec3::X, Vec3::NEG_X, Vec3::Y, Vec3::NEG_Y, Vec3::Z, Vec3::NEG_Z] {
            let a = if n.y.abs() > 0.5 { Vec3::X } else { Vec3::Y };
            let b = n.cross(a);
            let q = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)].map(|(i, j)| self.v(c + (n + a * i + b * j) * m, n, tom));
            self.idx.extend([q[0], q[1], q[2], q[0], q[2], q[3]]);
        }
        self
    }

    /// Vira em volta da origem e leva para lá.
    pub fn gira(&mut self, q: Quat, onde: Vec3) {
        self.pos.iter_mut().for_each(|p| *p = (q * Vec3::from(*p) + onde).into());
        self.nor.iter_mut().for_each(|n| *n = (q * Vec3::from(*n)).into());
    }

    pub fn pontos(&self) -> impl Iterator<Item = Vec3> + '_ {
        self.pos.iter().map(|p| Vec3::from(*p))
    }

    pub fn junta(&mut self, o: Self) {
        let ini = self.pos.len() as u32;
        self.pos.extend(o.pos);
        self.nor.extend(o.nor);
        self.cor.extend(o.cor);
        self.idx.extend(o.idx.iter().map(|i| i + ini));
    }

    pub fn move_pontos(&mut self, f: impl Fn(Vec3) -> Vec3) {
        self.pos.iter_mut().for_each(|p| *p = f(Vec3::from(*p)).into());
    }

    /// Estica ou achata tudo em volta de um ponto.
    pub fn escala(mut self, k: Vec3, meio: Vec3) -> Self {
        for (p, n) in self.pos.iter_mut().zip(&mut self.nor) {
            *p = ((Vec3::from(*p) - meio) * k + meio).into();
            *n = (Vec3::from(*n) / k).normalize_or(Vec3::Y).into();
        }
        self
    }

    pub fn malha(self) -> Mesh {
        Mesh::new(PrimitiveTopology::TriangleList, RenderAssetUsages::RENDER_WORLD)
            .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0f32; 2]; self.pos.len()])
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.pos)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.nor)
            .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.cor)
            .with_inserted_indices(Indices::U32(self.idx))
    }
}

pub const FOLHAS: [&str; 3] = ["4c7a44", "6a9a4c", "a8b85c"];
pub const CASCA: &str = "5a4430";
pub const MIOLO: &str = "8a6a44";

/// Tufo de folhas em volta de um ponto.
fn tufo(mut v: Verde, d: &mut Dado, c: Vec3, raio: f32, quantas: i32) -> Verde {
    for i in 0..quantas {
        let g = i as f32 * 2.4 + d.de(-0.3, 0.3);
        let sobe = d.de(0.25, 1.1);
        let fora = Vec3::new(g.cos(), sobe, g.sin()).normalize() * raio * d.de(0.75, 1.1);
        let base = c + fora * 0.15;
        v = v.folha(base, c + fora, raio * 0.55, d.um(&FOLHAS));
    }
    v
}

/// Tronco de um metro de raio 1 na base, com raízes por fora e folhas em cima. O pé fica na origem.
pub fn tronco(semente: f32, raio: f32, alto: f32) -> Mesh {
    let mut d = Dado::novo(semente, 31);
    let torto = |d: &mut Dado, k: f32| Vec3::new(d.de(-k, k), 0.0, d.de(-k, k));
    let (a, b) = (torto(&mut d, 0.06), torto(&mut d, 0.12));
    let mut v = Verde::default().cano(&[(Vec3::ZERO, raio * 1.1), (Vec3::Y * 0.18, raio * 0.78), (a + Vec3::Y * alto * 0.6, raio * 0.62), (b + Vec3::Y * alto, raio * 0.5)], 9, CASCA);
    v = v.bola(b + Vec3::Y * alto, Vec3::new(raio * 0.5, 0.05, raio * 0.5), MIOLO);
    for i in 0..5 {
        let g = i as f32 / 5.0 * TAU + d.de(-0.4, 0.4);
        let r = Vec3::new(g.cos(), 0.0, g.sin());
        let longe = raio * d.de(1.5, 2.3);
        v = v.cano(&[(r * raio * 0.5 + Vec3::Y * 0.26, raio * 0.3), (r * raio * 1.15 + Vec3::Y * 0.08, raio * 0.22), (r * longe + Vec3::Y * 0.005, raio * 0.06)], 5, CASCA);
    }
    let topo = b + Vec3::Y * alto;
    for i in 0..3 {
        let g = i as f32 * 2.1 + d.de(0.0, 0.8);
        let c = topo + Vec3::new(g.cos(), 0.35, g.sin()) * raio * 0.9;
        v = v.cano(&[(topo - Vec3::Y * 0.08, raio * 0.22), (c, raio * 0.08)], 5, CASCA);
        v = tufo(v, &mut d, c, raio * 1.05, 8);
    }
    v.malha()
}

/// Uma planta de bom tamanho, sem o vaso. O pé fica na origem.
pub fn moita(semente: f32) -> Mesh {
    let mut d = Dado::novo(semente, 32);
    let mut v = Verde::default();
    for i in 0..3 {
        let g = i as f32 * 2.1 + d.de(0.0, 1.0);
        let c = Vec3::new(g.cos() * 0.10, d.de(0.18, 0.30), g.sin() * 0.10);
        v = v.cano(&[(Vec3::ZERO, 0.03), (c, 0.015)], 4, FOLHAS[0]);
        v = tufo(v, &mut d, c, 0.26, 7);
    }
    // uma flor ou outra, da cor do ouro
    for _ in 0..d.entre(0, 3) {
        v = v.bola(Vec3::new(d.de(-0.2, 0.2), d.de(0.34, 0.46), d.de(-0.2, 0.2)), Vec3::splat(0.045), "f7bd6a");
    }
    v.malha()
}

/// Um punhado de cristais de sal saindo do chão.
pub fn cristais(mut v: Verde, onde: Vec3, semente: f32) -> Verde {
    let mut d = Dado::novo(semente, 34);
    for i in 0..d.entre(3, 6) {
        let g = i as f32 * 1.9 + d.de(0.0, 1.0);
        let r = Vec3::new(g.cos(), 0.0, g.sin()) * d.de(0.04, 0.24);
        let alto = d.de(0.12, 0.46);
        let grosso = alto * 0.22 + 0.02;
        let p = onde + r;
        v = v.cano(&[(p, grosso), (p + r * 0.4 + Vec3::Y * alto * 0.7, grosso * 0.85), (p + r * 0.6 + Vec3::Y * alto, 0.0)], 4, d.um(&SAL));
    }
    v
}

/// Uma onda que virou pedra no meio do movimento. O pé fica na origem, e a crista passa um pouco do raio.
pub fn onda(semente: f32, raio: f32) -> Mesh {
    let mut d = Dado::novo(semente, 35);
    let g = d.de(-0.7, 0.7);
    let (r, lado) = (Vec3::new(g.sin(), 0.0, g.cos()), Vec3::new(g.cos(), 0.0, -g.sin()));
    let mut v = Verde::default().cano(&[(Vec3::ZERO, raio * 1.15), (Vec3::Y * 0.16, raio * 1.0), (Vec3::Y * 0.30, raio * 0.75)], 9, "80705e");
    for i in 0..4 {
        let u = (i as f32 - 1.5) * 0.46;
        let alto = d.de(1.05, 1.35) * (1.0 - u * u * 0.35);
        let p = |f: f32, y: f32| lado * u * raio + r * f * raio + Vec3::Y * y * alto;
        let grosso = raio * 0.42;
        v = v
            .cano(&[(p(-0.45, 0.10), grosso), (p(-0.40, 0.50), grosso * 0.92), (p(-0.10, 0.86), grosso * 0.75), (p(0.40, 1.0), grosso * 0.55), (p(0.85, 0.88), grosso * 0.36), (p(0.95, 0.70), 0.0)], 6, if i % 2 == 0 { "a2947c" } else { "80705e" })
            .cano(&[(p(0.10, 0.98), grosso * 0.58), (p(0.62, 1.00), grosso * 0.46), (p(0.98, 0.80), grosso * 0.22), (p(0.96, 0.66), 0.0)], 5, "f0e6cc");
    }
    v.malha()
}

/// Uma lasca de vidro negro em pé e outra, de ponta para baixo, parada no ar em cima dela. Ninguém pendurou.
pub fn lasca(semente: f32, raio: f32) -> Mesh {
    let mut d = Dado::novo(semente, 36);
    let mut v = Verde::default();
    let torto = |d: &mut Dado| Vec3::new(d.de(-0.10, 0.10), 0.0, d.de(-0.10, 0.10));
    for i in 0..4 {
        let g = i as f32 * 1.7 + d.de(0.0, 0.6);
        let p = Vec3::new(g.cos(), 0.0, g.sin()) * if i == 0 { 0.0 } else { raio * 0.62 };
        let alto = if i == 0 { d.de(0.80, 1.05) } else { d.de(0.25, 0.60) };
        let grosso = raio * if i == 0 { 0.74 } else { 0.44 };
        let topo = p * 1.2 + torto(&mut d) + Vec3::Y * alto;
        v = v.cano(&[(p, grosso), (p.lerp(topo, 0.65), grosso * 0.80), (topo, 0.0)], 5, d.um(&VIDRO));
    }
    let meio = torto(&mut d) + Vec3::Y * d.de(1.30, 1.42);
    v.cano(&[(meio, 0.0), (meio + Vec3::Y * 0.28, raio * 0.50), (meio + Vec3::Y * 0.52, raio * 0.62), (meio + Vec3::Y * 0.60, 0.0)], 5, VIDRO[1])
        .cano(&[(meio + Vec3::new(raio * 0.7, 0.18, 0.1), 0.0), (meio + Vec3::new(raio * 0.75, 0.32, 0.1), raio * 0.16), (meio + Vec3::new(raio * 0.75, 0.44, 0.1), 0.0)], 4, VIDRO[2])
        .malha()
}

/// Cinza que o vento de lugar nenhum juntou na beira da parede.
pub fn cinza(v: Verde, onde: Vec3, semente: f32) -> Verde {
    let mut d = Dado::novo(semente, 37);
    let v = v.bola(onde, Vec3::new(d.de(0.22, 0.42), d.de(0.05, 0.13), d.de(0.14, 0.24)), "c0b0ac");
    let q = onde + Vec3::new(d.de(-0.25, 0.25), 0.0, d.de(-0.05, 0.10));
    if d.chance(0.35) { v.cano(&[(q, 0.05), (q + Vec3::new(d.de(-0.08, 0.08), d.de(0.16, 0.34), 0.02), 0.0)], 4, d.um(&VIDRO)) } else { v.bola(q, Vec3::new(0.16, 0.05, 0.12), "66707c") }
}

/// O poste e o vidro de uma lamparina. Devolve também só a chama, que some quando ela apaga.
pub fn lamparina() -> (Mesh, Mesh) {
    let y = |y: f32, r: f32| (Vec3::Y * y, r);
    let poste = Verde::default()
        .cano(&[y(0.0, 0.20), y(0.06, 0.18), y(0.10, 0.05)], 7, VIDRO[0])
        .cano(&[y(0.08, 0.035), y(0.92, 0.030)], 5, "66707c")
        .cano(&[y(0.88, 0.05), y(0.94, 0.15), y(0.97, 0.15), y(0.98, 0.0)], 7, "a8794a")
        .cano(&[y(1.26, 0.15), y(1.30, 0.13), y(1.42, 0.02), y(1.46, 0.0)], 7, "a8794a")
        .cano(&[(Vec3::new(0.12, 0.96, 0.0), 0.012), (Vec3::new(0.12, 1.28, 0.0), 0.012)], 4, "a8794a")
        .cano(&[(Vec3::new(-0.12, 0.96, 0.0), 0.012), (Vec3::new(-0.12, 1.28, 0.0), 0.012)], 4, "a8794a");
    (poste.malha(), Verde::default().bola(Vec3::Y * 1.11, Vec3::new(0.085, 0.13, 0.085), "ffffff").malha())
}

/// Uma coluna a que falta o meio. A parte de cima não caiu.
pub fn falha(semente: f32, raio: f32) -> Mesh {
    let mut d = Dado::novo(semente, 38);
    let base = d.de(0.16, 0.42);
    let topo = base + d.de(0.62, 0.80);
    let torto = |d: &mut Dado, y: f32| Vec3::new(d.de(-0.03, 0.03), y, d.de(-0.03, 0.03));
    let (a, b) = (torto(&mut d, base), torto(&mut d, topo));
    let mut v = Verde::default()
        .cano(&[(Vec3::ZERO, raio * 1.12), (Vec3::Y * 0.12, raio * 1.12), (Vec3::Y * 0.13, raio * 0.90), (a, raio * 0.88), (a + Vec3::Y * 0.02, 0.0)], 9, "4a464e")
        .cano(&[(b, 0.0), (b + Vec3::Y * 0.02, raio * 0.86), (b + Vec3::Y * 0.42, raio * 0.88), (b + Vec3::Y * 0.44, raio * 1.10), (b + Vec3::Y * 0.56, raio * 1.10), (b + Vec3::Y * 0.57, 0.0)], 9, "4a464e");
    // farelo parado no meio do que falta
    for _ in 0..9 {
        let p = Vec3::new(d.de(-0.8, 0.8) * raio, d.de(base + 0.06, topo - 0.02), d.de(-0.8, 0.8) * raio);
        v = v.bola(p, Vec3::splat(d.de(0.02, 0.05)), d.um(&PO));
    }
    v.malha()
}

/// Coluna canelada de Aureon, quebrada em alguma altura.
pub fn fuste(semente: f32, raio: f32) -> Mesh {
    let mut d = Dado::novo(semente, 39);
    let alto = d.de(0.9, 1.7);
    let mut v = Verde::default().cano(&[(Vec3::ZERO, raio * 1.2), (Vec3::Y * 0.14, raio * 1.2), (Vec3::Y * 0.15, raio * 0.9)], 10, "ccc4b0").cano(&[(Vec3::Y * 0.15, raio * 1.02), (Vec3::Y * 0.21, raio * 1.02)], 10, "d0a878");
    for k in 0..9 {
        let (s, c) = (k as f32 / 9.0 * TAU).sin_cos();
        let r = Vec3::new(s, 0.0, c) * raio * 0.72;
        // cada canelura quebrou numa altura
        let y = alto - d.de(0.0, 0.28);
        v = v.cano(&[(r + Vec3::Y * 0.16, raio * 0.30), (r + Vec3::Y * y, raio * 0.27), (r * 0.8 + Vec3::Y * (y + 0.03), 0.0)], 5, if k % 2 == 0 { "f0ecd8" } else { "ccc4b0" });
    }
    v.cano(&[(Vec3::Y * 0.2, raio * 0.75), (Vec3::Y * (alto - 0.26), raio * 0.75), (Vec3::Y * (alto - 0.25), 0.0)], 8, "a89c8a").malha()
}

/// Um instrumento de navegar que cresceu do chão: haste torta, aros, e no meio uma fruta redonda.
pub fn astrolabio(mut v: Verde, onde: Vec3, semente: f32) -> Verde {
    let mut d = Dado::novo(semente, 40);
    let alto = d.de(0.35, 0.95);
    let r = d.de(0.12, 0.20);
    let topo = onde + Vec3::new(d.de(-0.1, 0.1), alto, d.de(0.0, 0.08));
    v = v.bola(onde, Vec3::new(0.16, 0.06, 0.12), "5c4c34").cano(&[(onde, 0.026), (onde.lerp(topo, 0.5) + Vec3::X * d.de(-0.06, 0.06), 0.020), (topo, 0.016)], 4, "8c6e3c");
    let c = topo + Vec3::Y * r;
    for i in 0..2 {
        let g = d.de(0.0, PI) + i as f32 * 1.4;
        let (u, w) = (Vec3::new(g.sin(), 0.25, g.cos()).normalize(), Vec3::Y);
        let w = (w - u * w.dot(u)).normalize();
        let aro: Vec<(Vec3, f32)> = (0..=10).map(|k| {
            let (s, co) = (k as f32 / 10.0 * TAU).sin_cos();
            (c + (u * co + w * s) * r, 0.018)
        }).collect();
        v = v.cano(&aro, 4, if i == 0 { "d0a878" } else { "a8794a" });
    }
    let fruta: &str = d.um(&["58b48c", "e08a50", "8fb4c4", "f0ecd8"]);
    v.bola(c, Vec3::splat(r * 0.38), fruta)
}

/// O pó da Ruína, do mais claro ao mais escuro.
pub const PO: [&str; 3] = ["acaca8", "74747a", "4a464e"];
/// O vidro negro de Nocthera, do mais escuro ao que pega luz.
pub const VIDRO: [&str; 3] = ["1c222c", "2c3c54", "4a7c8c"];
pub const SAL: [&str; 3] = ["ccbc9c", "f0e6cc", "a2947c"];

/// O vaso dela, com a boca para cima e o pé na origem.
pub fn vaso() -> Mesh {
    Verde::default().cano(&[(Vec3::ZERO, 0.0), (Vec3::ZERO, 0.12), (Vec3::Y * 0.16, 0.17), (Vec3::Y * 0.22, 0.15), (Vec3::Y * 0.25, 0.18), (Vec3::Y * 0.24, 0.0)], 10, "a86a44").malha()
}

/// Haste curva com um bulbo pendurado: a luz de quem não quer fogo perto. Devolve a haste e o bulbo, que brilha.
pub fn bulbo(semente: f32) -> (Mesh, Mesh, Vec3) {
    let mut d = Dado::novo(semente, 33);
    let g = d.de(0.0, TAU);
    let r = Vec3::new(g.cos(), 0.0, g.sin());
    let ponta = r * 0.26 + Vec3::Y * 1.12;
    let mut v = Verde::default().cano(&[(Vec3::ZERO, 0.09), (Vec3::Y * 0.5 - r * 0.05, 0.05), (Vec3::Y * 1.2, 0.04), (r * 0.16 + Vec3::Y * 1.36, 0.035), (ponta + Vec3::Y * 0.14, 0.02)], 6, FOLHAS[0]);
    for i in 0..6 {
        let g = i as f32 / 6.0 * TAU + d.de(-0.2, 0.2);
        let f = Vec3::new(g.cos(), 0.0, g.sin());
        v = v.folha(f * 0.06, f * d.de(0.40, 0.58) + Vec3::Y * d.de(0.12, 0.34), 0.20, d.um(&FOLHAS));
    }
    (v.malha(), Verde::default().bola(ponta, Vec3::new(0.15, 0.19, 0.15), "ffffff").malha(), ponta)
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Triângulo virado para dentro some na tela: a face e a normal têm que concordar.
    #[test]
    fn cano_e_bola_viram_para_fora() {
        for (v, nome) in [(Verde::default().cano(&[(Vec3::ZERO, 0.2), (Vec3::Y, 0.2)], 6, "ffffff"), "cano"), (Verde::default().bola(Vec3::ZERO, Vec3::ONE, "ffffff"), "bola")] {
            for t in v.idx.chunks_exact(3) {
                let [a, b, c] = [t[0], t[1], t[2]].map(|i| Vec3::from(v.pos[i as usize]));
                let n = (b - a).cross(c - a);
                assert!(n.length() < 1e-5 || n.dot(Vec3::from(v.nor[t[0] as usize])) > 0.0, "{nome} do avesso");
            }
        }
    }
}
