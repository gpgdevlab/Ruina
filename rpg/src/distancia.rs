//! Peça simples de longe, peça inteira de perto. As versões simples vêm prontas no `templo.glb` (`ferramentas/alivia.mjs`), com o
//! nome da peça mais "~1" e "~2". Aqui só se escolhe qual aparece, e quem é miúdo demais para valer uma sombra.
use std::collections::HashMap;

use bevy::gltf::{Gltf, GltfMesh, GltfMeshName};
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::qualidade::{Linhas, Qualidade};

/// A partir de quantos metros cada versão simples entra, numa tela de 720 linhas. Mais linhas mostram mais detalhe e empurram isso.
const TROCA: [f32; 2] = [8.0, 18.0];
/// O mesmo para o pelo dos bichos, que é fino: deixa de se ver bem antes.
const PELO: [f32; 2] = [4.2, 10.0];
/// Quem aparece aos montes ou é fino como barbante: a sombra não se vê, e desenhá-la custa como a de qualquer outro.
const MIUDOS: [&str; 6] = ["RetopoFlow.001", "T_corda", "T_vela", "T_cera", "T_brasa", "Mesh.002"];

#[derive(Resource)]
struct Templo(Handle<Gltf>);

/// Para cada peça inteira, as três versões dela.
#[derive(Resource, Default)]
struct Versoes(HashMap<AssetId<Mesh>, [Handle<Mesh>; 3]>);

#[derive(Component)]
pub struct Peca {
    versoes: [Handle<Mesh>; 3],
    limites: [f32; 2],
    qual: usize,
}

impl Peca {
    /// Bicho peludo. Nasce na versão do meio, que serve a quase toda distância. Bicho maior tem pelo maior, que se vê de mais longe.
    pub fn bicho(versoes: &[Handle<Mesh>; 3], tamanho: f32) -> (Self, Mesh3d) {
        (Self { versoes: versoes.clone(), limites: PELO.map(|d| d * tamanho.sqrt()), qual: 1 }, Mesh3d(versoes[1].clone()))
    }
}

#[derive(Component)]
struct Miudo;

pub fn plugin(app: &mut App) {
    app.init_resource::<Versoes>()
        .add_systems(Startup, |mut cmd: Commands, arquivos: Res<AssetServer>| cmd.insert_resource(Templo(arquivos.load("templo.glb"))))
        .add_systems(Update, (junta.run_if(resource_exists::<Templo>), marca, troca, poupa_sombra).chain());
}

fn junta(mut cmd: Commands, t: Res<Templo>, gltfs: Res<Assets<Gltf>>, malhas: Res<Assets<GltfMesh>>, mut v: ResMut<Versoes>) {
    let Some(g) = gltfs.get(&t.0) else { return };
    for (nome, h) in &g.named_meshes {
        let longe = |k: usize| g.named_meshes.get(format!("{nome}~{k}").as_str()).and_then(|h| malhas.get(h));
        let (Some(perto), Some(a), Some(b)) = (malhas.get(h), longe(1), longe(2)) else { continue };
        for ((p, a), b) in perto.primitives.iter().zip(&a.primitives).zip(&b.primitives) {
            v.0.insert(p.mesh.id(), [p.mesh.clone(), a.mesh.clone(), b.mesh.clone()]);
        }
    }
    cmd.remove_resource::<Templo>();
}

/// O templo nasce depois do mapa de versões ou antes dele: por isso olha todo mundo até achar, e só quem ainda não foi visto.
#[allow(clippy::type_complexity)]
fn marca(mut cmd: Commands, v: Res<Versoes>, q: Query<(Entity, &Mesh3d, &GltfMeshName), (Without<Peca>, Without<Miudo>)>, novos: Query<(), Added<GltfMeshName>>) {
    if !v.is_changed() && novos.is_empty() {
        return;
    }
    for (e, h, nome) in &q {
        if let Some(versoes) = v.0.get(&h.0.id()) {
            cmd.entity(e).insert(Peca { versoes: versoes.clone(), limites: TROCA, qual: 0 });
        }
        if MIUDOS.iter().any(|m| nome.0 == *m || nome.0.strip_prefix(m).is_some_and(|r| r.starts_with('.'))) {
            cmd.entity(e).insert(Miudo);
        }
    }
}

/// Qual versão serve a esta distância. A folga evita que a peça fique trocando com a câmera parada bem no limite.
fn versao(d: f32, linhas: f32, limites: [f32; 2], agora: usize) -> usize {
    let limite = |i: usize| limites[i] * linhas / 720.0 * if agora > i { 0.93 } else { 1.07 };
    if d > limite(1) { 2 } else if d > limite(0) { 1 } else { 0 }
}

fn troca(linhas: Res<Linhas>, cam: Single<&GlobalTransform, With<CameraJogo>>, mut q: Query<(&GlobalTransform, &mut Peca, &mut Mesh3d)>, mut vez: Local<usize>) {
    // um quarto das peças por quadro: ninguém corre tão rápido que se note
    *vez = (*vez + 1) % 4;
    let olho = cam.translation();
    for (t, mut p, mut m) in q.iter_mut().skip(*vez).step_by(4) {
        let k = versao(t.translation().distance(olho), linhas.0, p.limites, p.qual);
        if k != p.qual {
            p.qual = k;
            m.0 = p.versoes[k].clone();
        }
    }
}

fn poupa_sombra(mut cmd: Commands, q: Res<Qualidade>, todos: Query<Entity, With<Miudo>>, novos: Query<Entity, Added<Miudo>>) {
    let faz = q.nivel().sombra_dos_miudos;
    let mut aplica = |e: Entity| if faz { cmd.entity(e).remove::<NotShadowCaster>(); } else { cmd.entity(e).insert(NotShadowCaster); };
    if q.is_changed() {
        todos.iter().for_each(&mut aplica);
    } else {
        novos.iter().for_each(aplica);
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn longe_simplifica_e_tela_grande_adia() {
        assert_eq!([2.0, 10.0, 25.0].map(|d| versao(d, 720.0, TROCA, 0)), [0, 1, 2]);
        // 1440 linhas mostram o dobro do detalhe
        assert_eq!([2.0, 10.0, 25.0].map(|d| versao(d, 1440.0, TROCA, 0)), [0, 0, 1]);
    }

    #[test]
    fn parado_no_limite_nao_fica_piscando() {
        for agora in 0..3 {
            let k = versao(8.0, 720.0, TROCA, agora);
            assert_eq!(versao(8.0, 720.0, TROCA, k), k);
            assert_eq!(versao(8.2, 720.0, TROCA, k), k);
        }
    }
}
