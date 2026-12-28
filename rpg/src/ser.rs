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
use crate::heroi::Heroi;
use crate::pano::Pano;
use crate::pessoa::Pessoa;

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
    /// luz própria onde o alfa do vértice é menor que 1; no w, 1 em quem o jogador controla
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

/// A cor de uma parte do corpo de quem veste isto.
fn tinta(v: Veste, material: &str) -> Option<Color> {
    if v.0 >= crate::idolo::ELYNDRA { crate::idolo::cor(v.0, material) } else if v.0 >= crate::elfo::ELFO { crate::elfo::cor(v.0, material) } else { crate::traje::Traje::de(v.0).cor(material).or_else(|| Pessoa::de(v.0).cor(material)) }
}

pub fn pano(base: StandardMaterial) -> Ser {
    Ser { base, extension: Toque { d: Dados::PANO } }
}

/// O mesmo pano, em quem joga ou em outra pessoa.
pub fn veste(base: StandardMaterial, eu: bool) -> Ser {
    let mut s = pano(base);
    s.extension.d.brasa.w = eu as i32 as f32;
    s
}

/// Bandeira: pega a luz em degraus como todo mundo, sem a borda clara de quem é vivo.
pub fn tecido(base: StandardMaterial) -> Ser {
    Ser { base, extension: Toque { d: Dados { contorno: Vec4::ZERO, ..Dados::PANO } } }
}

pub fn pelo(base: StandardMaterial) -> Ser {
    Ser { base, extension: Toque { d: Dados::PELO } }
}

/// Quem é a pessoa deste corpo (`pessoa.rs`): dela saem a cor da pele, do cabelo e da roupa.
#[derive(Component, Clone, Copy, PartialEq, Debug)]
pub struct Veste(pub u32);

/// Como o material era no `.glb`, para vestir outra pessoa no mesmo corpo.
#[derive(Component)]
struct Original(Handle<StandardMaterial>, String);

/// Materiais dos `.glb` já convertidos: dois ídolos dividem o mesmo, e a mesma pessoa também.
#[derive(Resource, Default)]
struct Feitos(HashMap<(AssetId<StandardMaterial>, Option<u32>, bool), Handle<Ser>>);

pub fn plugin(app: &mut App) {
    app.add_plugins(MaterialPlugin::<Ser>::default()).init_resource::<Feitos>().add_systems(Update, (vira, troca).chain().after(crate::pano::roupa_do_heroi));
}

/// Troca o material comum pelo dos seres em tudo que nasceu dentro de um corpo (e nos panos que ele veste).
#[allow(clippy::type_complexity, clippy::too_many_arguments)]
fn vira(
    mut cmd: Commands,
    novos: Query<(Entity, Option<&GltfMaterialName>, &MeshMaterial3d<StandardMaterial>, Option<&Pano>), Added<MeshMaterial3d<StandardMaterial>>>,
    pais: Query<&ChildOf>,
    corpos: Query<Option<&Veste>, With<Corpo>>,
    heroi: Query<&Veste, With<Heroi>>,
    idolos: Query<(), With<crate::idolo::Idolo>>,
    mut feitos: ResMut<Feitos>,
    mats: Res<Assets<StandardMaterial>>,
    mut seres: ResMut<Assets<Ser>>,
) {
    for (e, nome, m, pano) in &novos {
        let veste = if pano.is_some_and(|p| p.vestido()) {
            heroi.iter().next().copied()
        } else if let (Some(_), Some(v)) = (nome, pais.iter_ancestors(e).find_map(|p| corpos.get(p).ok())) {
            v.copied()
        } else {
            continue;
        };
        let nome = nome.map_or("lenco", |n| &n.0);
        let eu = pano.is_some() || pais.iter_ancestors(e).any(|p| heroi.contains(p));
        let Some(s) = feitos.converte(&m.0, nome, veste, eu, &mats, &mut seres) else { continue };
        cmd.entity(e).remove::<MeshMaterial3d<StandardMaterial>>().insert((MeshMaterial3d(s), Original(m.0.clone(), nome.into())));
        if let Some(v) = veste.filter(|_| nome == "cabelo") {
            cmd.entity(e).insert(cabelo(v));
        }
        // costura, olho e fivela ficam dentro da sombra do resto do corpo
        if ["linha", "olho", "pelo", "borracha", "latao"].contains(&nome) && !pais.iter_ancestors(e).any(|p| idolos.contains(p)) {
            cmd.entity(e).insert(NotShadowCaster);
        }
    }
}

/// O cabelo do modelo é um só. Gente de fora tem o seu próprio penteado (`traje.rs`).
fn cabelo(v: Veste) -> Visibility {
    if v.0 == crate::idolo::DE_SAL || v.0 < crate::elfo::ELFO { Visibility::Hidden } else { Visibility::Inherited }
}

/// Chegou outra pessoa: o corpo é o mesmo modelo, com outra pele e outra roupa.
#[allow(clippy::type_complexity)]
fn troca(mut cmd: Commands, novas: Query<(Entity, &Veste, Has<Heroi>), Changed<Veste>>, partes: Query<(Entity, &Original, Has<Pano>)>, pais: Query<&ChildOf>, mut feitos: ResMut<Feitos>, mats: Res<Assets<StandardMaterial>>, mut seres: ResMut<Assets<Ser>>) {
    for (dono, v, e_heroi) in &novas {
        // as cópias que `aparencia.rs` fez eram da roupa de antes
        cmd.entity(dono).remove::<crate::aparencia::Pele<Ser>>();
        for (e, o, pano) in partes.iter().filter(|x| if x.2 { e_heroi } else { pais.iter_ancestors(x.0).any(|p| p == dono) }) {
            if let Some(s) = feitos.converte(&o.0, &o.1, Some(*v), e_heroi, &mats, &mut seres) {
                cmd.entity(e).insert(MeshMaterial3d(s));
            }
            if o.1 == "cabelo" && !pano {
                cmd.entity(e).insert(cabelo(*v));
            }
        }
    }
}

impl Feitos {
    fn converte(&mut self, h: &Handle<StandardMaterial>, nome: &str, veste: Option<Veste>, eu: bool, mats: &Assets<StandardMaterial>, seres: &mut Assets<Ser>) -> Option<Handle<Ser>> {
        let chave = (h.id(), veste.map(|v| v.0), eu);
        if let Some(s) = self.0.get(&chave) {
            return Some(s.clone());
        }
        let mut d = match nome {
            "cabeca" | "maos" => Dados::PELE,
            "olho" => Dados::OLHO,
            "cabelo" | "pelo" => Dados { contorno: Vec4::new(0.6, 0.7, 1.0, 0.8), ..Dados::PELO },
            _ => Dados::PANO,
        };
        d.brasa.w = eu as i32 as f32;
        let mut base = mats.get(h)?.clone();
        // relevo, reflexo e sujeira fina viram chuvisco quando a pessoa inteira cabe em 40 pontos: fica só a cor
        (base.normal_map_texture, base.occlusion_texture, base.metallic_roughness_texture) = (None, None, None);
        (base.metallic, base.perceptual_roughness, base.reflectance) = (0.0, 0.9, 0.1);
        if let Some(c) = veste.and_then(|v| tinta(v, nome)) {
            let c = c.to_linear();
            // o rosto e a mão guardam o desenho do modelo, e só mudam de tom: divide pela cor média que a imagem deles já tem
            let media = match nome {
                "cabeca" => [0.269, 0.099, 0.051],
                "maos" => [0.182, 0.071, 0.037],
                _ => {
                    base.base_color_texture = None;
                    [1.0; 3]
                }
            };
            base.base_color = Color::linear_rgb(c.red / media[0], c.green / media[1], c.blue / media[2]);
        }
        let s = seres.add(Ser { base, extension: Toque { d } });
        self.0.insert(chave, s.clone());
        Some(s)
    }
}
