//! Onde dá para pisar. O `templo.json` sai da mesma ferramenta que gera o cenário, então os dois nunca discordam.
use bevy::prelude::*;
use serde::Deserialize;

#[derive(Resource, Deserialize)]
pub struct Mapa {
    pub larg: f32,
    pub z0: f32,
    pub z1: f32,
    /// x, z, raio
    pub obstaculos: Vec<[f32; 3]>,
    /// x, y, z, força
    pub luzes: Vec<[f32; 4]>,
    /// x, altura de cima, z, largura, comprimento
    pub bandeiras: Vec<[f32; 5]>,
    /// x0, x1, z0, z1 da grade por cima do metal derretido
    pub canal: [f32; 4],
}

impl Mapa {
    pub fn carrega() -> Self {
        serde_json::from_str(include_str!("../assets/templo.json")).expect("templo.json inválido: rode ferramentas/templo.py")
    }
    /// Empurra a posição para fora de paredes e obstáculos.
    pub fn resolve(&self, mut p: Vec3, raio: f32) -> Vec3 {
        for &[x, z, r] in &self.obstaculos {
            let d = Vec2::new(p.x - x, p.z - z);
            let min = r + raio;
            if d.length_squared() < min * min {
                let n = d.try_normalize().unwrap_or(Vec2::X);
                p.x = x + n.x * min;
                p.z = z + n.y * min;
            }
        }
        p.x = p.x.clamp(-self.larg + raio, self.larg - raio);
        p.z = p.z.clamp(self.z0 + raio, self.z1 - raio);
        p.y = 0.0;
        p
    }
}

pub fn plugin(app: &mut App) {
    let mapa = Mapa::carrega();
    app.insert_resource(mapa);
}
