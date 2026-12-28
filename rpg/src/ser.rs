//! O material dos seres: herói, ídolo, brasenho e felugem. É o material comum do Bevy mais os toques de `assets/sombra/ser.wesl`,
//! para que todos pareçam pintados pela mesma mão e se destaquem do fundo.
use std::collections::HashMap;

use bevy::gltf::GltfMaterialName;
use bevy::light::NotShadowCaster;
use bevy::pbr::{ExtendedMaterial, MaterialExtension};
use bevy::prelude::*;
use bevy::render::render_resource::{AsBindGroup, ShaderType};
use bevy::shader::ShaderRef;

use crate::boneco::Corpo;
use crate::pano::Pano;

pub type Ser = ExtendedMaterial<StandardMaterial, Toque>;

#[derive(Asset, AsBindGroup, TypePath, Clone, Debug, Default)]
pub struct Toque {
    #[uniform(100)]
    pub d: Dados,
}

#[derive(ShaderType, Clone, Copy, Debug)]
pub struct Dados {
    /// luz da borda vinda de cima, e a força dela
    pub contorno: Vec4,
    /// quanto cada canal cresce na sombra; no w, o quão fina é a borda
    pub sombra: Vec4,
    /// luz própria onde o alfa do vértice é menor que 1
    pub brasa: Vec4,
}

impl Default for Dados {
    fn default() -> Self {
        Self { contorno: Vec4::new(0.45, 0.62, 1.0, 0.55), sombra: Vec4::new(0.06, 0.0, 0.10, 3.2), brasa: Vec4::ZERO }
    }
}

impl MaterialExtension for Toque {
    fn fragment_shader() -> ShaderRef {
        "sombra/ser.wesl".into()
    }
}

impl Dados {
    /// Pele de gente: a sombra fica avermelhada, como se a luz atravessasse um pouco.
    const PELE: Self = Self { contorno: Vec4::new(0.55, 0.66, 1.0, 0.42), sombra: Vec4::new(0.42, 0.06, 0.02, 3.0), brasa: Vec4::ZERO };
    const PANO: Self = Self { contorno: Vec4::new(0.45, 0.62, 1.0, 0.50), sombra: Vec4::new(0.04, 0.0, 0.14, 3.4), brasa: Vec4::ZERO };
    const PELO: Self = Self { contorno: Vec4::new(0.50, 0.64, 1.0, 0.70), sombra: Vec4::new(0.10, 0.0, 0.16, 2.4), brasa: Vec4::ZERO };
    /// O olho não ganha borda: ela apagaria a íris vista de lado.
    const OLHO: Self = Self { contorno: Vec4::ZERO, sombra: Vec4::new(0.0, 0.0, 0.0, 3.0), brasa: Vec4::ZERO };
}

pub fn pelo(base: StandardMaterial) -> Ser {
    Ser { base, extension: Toque { d: Dados::PELO } }
}

/// Materiais dos `.glb` já convertidos: dois ídolos dividem o mesmo.
#[derive(Resource, Default)]
pub struct Feitos(HashMap<AssetId<StandardMaterial>, Handle<Ser>>);

pub fn plugin(app: &mut App) {
    app.add_plugins(MaterialPlugin::<Ser>::default()).init_resource::<Feitos>().add_systems(Update, vira.after(crate::pano::roupa_do_heroi));
}

/// Troca o material comum pelo dos seres em tudo que nasceu dentro de um corpo (e nos panos que ele veste).
#[allow(clippy::type_complexity)]
fn vira(mut cmd: Commands, novos: Query<(Entity, Option<&GltfMaterialName>, &MeshMaterial3d<StandardMaterial>, Option<&Pano>), Added<MeshMaterial3d<StandardMaterial>>>, pais: Query<&ChildOf>, corpos: Query<(), With<Corpo>>, idolos: Query<(), With<crate::idolo::Idolo>>, mats: Res<Assets<StandardMaterial>>, mut seres: ResMut<Assets<Ser>>, mut feitos: ResMut<Feitos>) {
    for (e, nome, m, pano) in &novos {
        if pano.is_some_and(|p| p.vestido()) || nome.is_some() && pais.iter_ancestors(e).any(|p| corpos.contains(p)) {
            let Some(s) = feitos.converte(&m.0, nome.map_or("lenco", |n| &n.0), &mats, &mut seres) else { continue };
            cmd.entity(e).remove::<MeshMaterial3d<StandardMaterial>>().insert(MeshMaterial3d(s));
            // costura, olho e fivela ficam dentro da sombra do resto do corpo
            if nome.is_some_and(|n| ["linha", "olho", "pelo", "borracha", "latao"].contains(&n.0.as_str())) && !pais.iter_ancestors(e).any(|p| idolos.contains(p)) {
                cmd.entity(e).insert(NotShadowCaster);
            }
        }
    }
}

impl Feitos {
    pub fn converte(&mut self, h: &Handle<StandardMaterial>, nome: &str, mats: &Assets<StandardMaterial>, seres: &mut Assets<Ser>) -> Option<Handle<Ser>> {
        if let Some(s) = self.0.get(&h.id()) {
            return Some(s.clone());
        }
        let d = match nome {
            "cabeca" | "maos" => Dados::PELE,
            "olho" => Dados::OLHO,
            "cabelo" | "pelo" => Dados { contorno: Vec4::new(0.6, 0.7, 1.0, 0.8), ..Dados::PELO },
            _ => Dados::PANO,
        };
        let s = seres.add(Ser { base: mats.get(h)?.clone(), extension: Toque { d } });
        self.0.insert(h.id(), s.clone());
        Some(s)
    }
}
