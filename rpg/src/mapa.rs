//! Onde dá para pisar: uma grade de quadrados de um metro. Quem desenha, quem faz parede para a física e quem pensa pelos bichos
//! leem todos daqui, então o que se vê e o que segura nunca discordam. Quem inventa a grade é `andar.rs`.
use std::collections::VecDeque;

use bevy::prelude::*;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum Piso {
    /// fora do mundo
    #[default]
    Vazio,
    Chao,
    /// grade por cima do metal derretido: dá para andar, e o que cai ali esquenta
    Canal,
    /// vala rasa por onde corre água: nunca seca
    Rego,
    Parede,
}

#[derive(Resource, Clone, Default)]
pub struct Mapa {
    pub nx: usize,
    pub nz: usize,
    /// canto do quadrado (0, 0)
    pub origem: Vec2,
    pub cel: Vec<Piso>,
    /// x, z, raio
    pub obstaculos: Vec<[f32; 3]>,
    /// o que não é do prédio, mas também não sai do lugar, ou quase não sai: pedestais e coisas pesadas. Só a rota precisa saber deles
    pub moveis: Vec<[f32; 3]>,
    /// x, y, z, força; as de força maior que 0,9 são fogareiros, e as outras são bulbos que brilham sem queimar
    pub luzes: Vec<[f32; 4]>,
    /// x, altura de cima, z, largura, comprimento
    pub bandeiras: Vec<[f32; 5]>,
    /// (canto, tamanho) de cada sala, em quadrados
    pub salas: Vec<(IVec2, IVec2)>,
    pub entrada: Vec3,
    /// por onde se desce, quando há mais embaixo
    pub boca: Option<Vec3>,
    /// que lugar é este: decide as cores e o que se acha
    pub lugar: usize,
}

const VOLTA: [IVec2; 8] = [IVec2::new(1, 0), IVec2::new(-1, 0), IVec2::new(0, 1), IVec2::new(0, -1), IVec2::new(1, 1), IVec2::new(1, -1), IVec2::new(-1, 1), IVec2::new(-1, -1)];

impl Mapa {
    pub fn piso(&self, c: IVec2) -> Piso {
        if c.x < 0 || c.y < 0 || c.x as usize >= self.nx || c.y as usize >= self.nz { Piso::Vazio } else { self.cel[c.y as usize * self.nx + c.x as usize] }
    }
    pub fn anda(&self, c: IVec2) -> bool {
        matches!(self.piso(c), Piso::Chao | Piso::Canal | Piso::Rego)
    }
    pub fn quadrado(&self, p: Vec3) -> IVec2 {
        (p.xz() - self.origem).floor().as_ivec2()
    }
    pub fn centro(&self, c: IVec2) -> Vec3 {
        let p = self.origem + c.as_vec2() + 0.5;
        Vec3::new(p.x, 0.0, p.y)
    }
    /// O quadrado de andar mais perto deste ponto.
    fn vizinho(&self, p: Vec3) -> IVec2 {
        let c = self.quadrado(p);
        if self.anda(c) {
            return c;
        }
        let todos = (0..self.nz as i32).flat_map(|z| (0..self.nx as i32).map(move |x| IVec2::new(x, z)));
        todos.filter(|c| self.anda(*c)).min_by(|a, b| self.centro(*a).distance_squared(p).total_cmp(&self.centro(*b).distance_squared(p))).unwrap_or(c)
    }

    /// Empurra a posição para fora de paredes e obstáculos.
    pub fn resolve(&self, mut p: Vec3, raio: f32) -> Vec3 {
        p.y = 0.0;
        // duas voltas: sair de um pilar pode ter encostado na parede
        for _ in 0..2 {
            for &[x, z, r] in &self.obstaculos {
                let d = Vec2::new(p.x - x, p.z - z);
                let min = r + raio;
                if d.length_squared() < min * min {
                    let n = d.try_normalize().unwrap_or(Vec2::X);
                    (p.x, p.z) = (x + n.x * min, z + n.y * min);
                }
            }
            let c = self.vizinho(p);
            let m = self.centro(c);
            if self.quadrado(p) != c {
                p = m + (p - m).clamp(Vec3::new(-0.49, 0.0, -0.49), Vec3::new(0.49, 0.0, 0.49));
            }
            // do lado de uma parede, o corpo inteiro tem que caber
            let folga = raio.min(0.5);
            for (d, eixo) in [(IVec2::X, 0), (IVec2::NEG_X, 0), (IVec2::Y, 2), (IVec2::NEG_Y, 2)] {
                if !self.anda(c + d) {
                    let s = (d.x + d.y) as f32;
                    let limite = m[eixo] + s * (0.5 - folga);
                    p[eixo] = if s > 0.0 { p[eixo].min(limite) } else { p[eixo].max(limite) };
                }
            }
        }
        p
    }

    /// Dá para ir reto de um ponto a outro com um corpo deste raio? Com raio zero, é "dá para ver".
    pub fn passa(&self, a: Vec3, b: Vec3, raio: f32) -> bool {
        let d = (b - a).with_y(0.0);
        let n = (d.length() / 0.25).ceil().max(1.0);
        let lado = d.normalize_or_zero().cross(Vec3::Y) * raio;
        (0..=n as i32).all(|i| {
            let p = a + d * (i as f32 / n);
            [p + lado, p - lado].iter().all(|q| self.anda(self.quadrado(*q)))
        })
    }

    /// Reto e sem encostar em coluna nenhuma?
    fn livre(&self, a: Vec3, b: Vec3) -> bool {
        let (p, d) = (a.xz(), (b - a).xz());
        let longe = |o: &[f32; 3]| {
            let c = Vec2::new(o[0], o[1]) - p;
            let u = (c.dot(d) / d.length_squared().max(1e-6)).clamp(0.0, 1.0);
            (c - d * u).length() > o[2] + 0.3
        };
        self.passa(a, b, 0.3) && self.obstaculos.iter().chain(&self.moveis).all(longe)
    }

    /// Para que lado andar para chegar lá: reto se der, senão até a próxima esquina ou coluna.
    pub fn rumo(&self, de: Vec3, para: Vec3) -> Vec3 {
        let reto = (para - de).with_y(0.0);
        if self.livre(de, para) {
            return reto;
        }
        // quadrado com coluna em cima não é passagem. Se isso fechar tudo (não deveria), vale a rota que só vê parede
        let mut tapado = vec![false; self.cel.len()];
        for &[x, z, r] in self.obstaculos.iter().chain(&self.moveis) {
            let c = self.quadrado(Vec3::new(x, 0.0, z));
            for d in (-1..=1).flat_map(|z| (-1..=1).map(move |x| IVec2::new(x, z))) {
                if self.anda(c + d) && self.centro(c + d).xz().distance(Vec2::new(x, z)) < r + 0.35 {
                    tapado[(c + d).y as usize * self.nx + (c + d).x as usize] = true;
                }
            }
        }
        self.busca(de, para, &tapado).or_else(|| self.busca(de, para, &vec![false; self.cel.len()])).unwrap_or(reto)
    }

    fn busca(&self, de: Vec3, para: Vec3, tapado: &[bool]) -> Option<Vec3> {
        let (a, b) = (self.vizinho(de), self.vizinho(para));
        // enche a partir do destino: cada quadrado fica sabendo qual é o próximo no caminho para lá
        let onde = |c: IVec2| c.y as usize * self.nx + c.x as usize;
        let abre = |c: IVec2| self.anda(c) && (!tapado[onde(c)] || c == a);
        let mut prox = vec![IVec2::MIN; self.cel.len()];
        let mut fila = VecDeque::from([b]);
        prox[onde(b)] = b;
        while let Some(c) = fila.pop_front() {
            if c == a {
                break;
            }
            for d in VOLTA {
                let n = c + d;
                // na diagonal, não corta quina
                if abre(n) && prox[onde(n)] == IVec2::MIN && self.anda(c + IVec2::new(d.x, 0)) && self.anda(c + IVec2::new(0, d.y)) {
                    prox[onde(n)] = c;
                    fila.push_back(n);
                }
            }
        }
        let mut c = a;
        if prox[onde(a)] == IVec2::MIN {
            return None;
        }
        // o ponto mais adiante do caminho que ele alcança reto
        let mut melhor = prox[onde(a)];
        while c != b {
            c = prox[onde(c)];
            if !self.livre(de, self.centro(c)) {
                break;
            }
            melhor = c;
        }
        let d = (self.centro(melhor) - de).with_y(0.0);
        Some(if d.length() < 0.05 { (para - de).with_y(0.0) } else { d })
    }

    pub fn sala_de(&self, p: Vec3) -> Option<usize> {
        let c = self.quadrado(p);
        self.salas.iter().position(|(o, t)| c.x >= o.x && c.y >= o.y && c.x < o.x + t.x && c.y < o.y + t.y)
    }
    pub fn meio(&self, sala: usize) -> Vec3 {
        let (o, t) = self.salas[sala];
        let p = self.origem + o.as_vec2() + t.as_vec2() * 0.5;
        Vec3::new(p.x, 0.0, p.y)
    }
    /// Todos os quadrados de um tipo.
    pub fn todos(&self, qual: Piso) -> impl Iterator<Item = IVec2> + '_ {
        self.cel.iter().enumerate().filter(move |x| *x.1 == qual).map(|(i, _)| IVec2::new((i % self.nx) as i32, (i / self.nx) as i32))
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    /// Duas salas de 4 por 4 ligadas por um corredor que faz curva.
    fn curva() -> Mapa {
        let d = [
            "############",
            "#....#######",
            "#....#######",
            "#........###",
            "#....###.###",
            "########.###",
            "######....##",
            "######....##",
            "######....##",
            "############",
        ];
        let cel = d.iter().flat_map(|l| l.chars().map(|c| if c == '.' { Piso::Chao } else { Piso::Parede })).collect();
        Mapa { nx: 12, nz: d.len(), cel, ..default() }
    }

    /// Quem ia reto para uma coluna ficava andando contra ela para sempre.
    #[test]
    fn coluna_no_meio_do_rumo_se_contorna() {
        for (x, z) in [(3.0, 2.0), (3.0, 2.1), (3.0, 1.9), (2.9, 1.4)] {
            let mut m = curva();
            m.obstaculos.push([x, z, 0.35]);
            let (mut p, fim) = (Vec3::new(1.4, 0.0, 2.0), Vec3::new(4.6, 0.0, 2.0));
            for _ in 0..200 {
                p = m.resolve(p + m.rumo(p, fim).clamp_length_max(1.0) * 0.05, 0.3);
            }
            assert!(p.distance(fim) < 0.25, "coluna em {x} {z}: parou em {p}");
        }
    }

    #[test]
    fn quem_segue_o_rumo_chega() {
        let m = curva();
        let (mut p, fim) = (Vec3::new(1.5, 0.0, 1.5), Vec3::new(9.5, 0.0, 8.5));
        assert!(!m.passa(p, fim, 0.0));
        for _ in 0..600 {
            p += m.rumo(p, fim).clamp_length_max(1.0) * 0.05;
            assert!(m.anda(m.quadrado(p)), "atravessou parede em {p}");
        }
        assert!(p.distance(fim) < 0.2, "parou em {p}");
    }

    #[test]
    fn resolve_sempre_poe_no_chao() {
        let m = curva();
        for i in 0..400 {
            let p = Vec3::new((i % 20) as f32 * 0.9 - 3.0, 2.0, (i / 20) as f32 * 0.9 - 4.0);
            let q = m.resolve(p, 0.4);
            assert!(m.anda(m.quadrado(q)), "{p} virou {q}");
            for lado in [Vec3::X, Vec3::NEG_X, Vec3::Z, Vec3::NEG_Z] {
                assert!(m.anda(m.quadrado(q + lado * 0.39)), "{q} ficou dentro da parede");
            }
        }
        let dentro = Vec3::new(3.0, 0.0, 2.5);
        assert_eq!(m.resolve(dentro, 0.4), dentro);
    }
}
