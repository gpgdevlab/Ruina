//! Personagens com esqueleto: carrega o `.glb`, monta o grafo de animação e oferece um `toca("nome")` simples.
use std::collections::HashMap;
use std::sync::Arc;
use std::time::Duration;

use bevy::prelude::*;
use bevy::world_serialization::WorldInstanceReady;

/// Pede um corpo: coloque isto numa entidade e o modelo nasce dentro dela.
#[derive(Component)]
pub struct Corpo {
    pub arquivo: &'static str,
    pub escala: f32,
}

/// Fica na mesma entidade do `Corpo` quando o modelo termina de carregar.
#[derive(Component)]
pub struct Animador {
    player: Entity,
    clipes: Arc<HashMap<String, (AnimationNodeIndex, f32)>>,
    pub atual: String,
}

#[derive(Component)]
struct Carregando(Handle<Gltf>);
/// Guarda o que vai ser ligado ao AnimationPlayer quando a cena nascer.
#[derive(Component)]
struct Pronto(Handle<AnimationGraph>, Arc<HashMap<String, (AnimationNodeIndex, f32)>>, Entity);

pub fn plugin(app: &mut App) {
    app.add_systems(Update, (pede, nasce));
}

fn pede(mut cmd: Commands, novos: Query<(Entity, &Corpo), Added<Corpo>>, arquivos: Res<AssetServer>) {
    for (e, c) in &novos {
        cmd.entity(e).insert(Carregando(arquivos.load(c.arquivo)));
    }
}

fn nasce(
    mut cmd: Commands,
    q: Query<(Entity, &Corpo, &Carregando)>,
    arquivos: Res<AssetServer>,
    gltfs: Res<Assets<Gltf>>,
    clipes: Res<Assets<AnimationClip>>,
    mut grafos: ResMut<Assets<AnimationGraph>>,
) {
    for (e, corpo, c) in &q {
        if !arquivos.is_loaded_with_dependencies(&c.0) {
            continue;
        }
        let Some(g) = gltfs.get(&c.0) else { continue };
        let mut grafo = AnimationGraph::new();
        let mapa = g
            .named_animations
            .iter()
            .map(|(n, h)| (n.to_string(), (grafo.add_clip(h.clone(), 1.0, grafo.root), clipes.get(h).map_or(1.0, |k| k.duration()))))
            .collect();
        let raiz = cmd
            .spawn((WorldAssetRoot(g.default_scene.clone().expect("o modelo não tem cena")), Transform::from_scale(Vec3::splat(corpo.escala)), Pronto(grafos.add(grafo), Arc::new(mapa), e), ChildOf(e)))
            .observe(liga)
            .id();
        cmd.entity(e).remove::<Carregando>();
        debug!("modelo {} nasceu em {raiz}", corpo.arquivo);
    }
}

/// A cena nasceu: acha o AnimationPlayer dentro dela e entrega ao dono.
fn liga(ev: On<WorldInstanceReady>, mut cmd: Commands, prontos: Query<&Pronto>, filhos: Query<&Children>, mut players: Query<&mut AnimationPlayer>) {
    let Ok(p) = prontos.get(ev.entity) else { return };
    for f in filhos.iter_descendants(ev.entity) {
        let Ok(mut player) = players.get_mut(f) else { continue };
        let mut t = AnimationTransitions::new();
        t.play(&mut player, p.1["parado"].0, Duration::ZERO).repeat();
        cmd.entity(f).insert((AnimationGraphHandle(p.0.clone()), t));
        cmd.entity(p.2).insert(Animador { player: f, clipes: p.1.clone(), atual: "parado".into() });
    }
}

impl Animador {
    pub fn duracao(&self, nome: &str) -> f32 {
        self.clipes.get(nome).map_or(1.0, |c| c.1)
    }

    /// Troca de movimento misturando com o anterior. Em repetição, chamar de novo não reinicia.
    pub fn toca(&mut self, q: &mut Query<(&mut AnimationPlayer, &mut AnimationTransitions)>, nome: &str, mistura: f32, velocidade: f32, repete: bool) {
        let Ok((mut player, mut trans)) = q.get_mut(self.player) else { return };
        let Some(&(no, _)) = self.clipes.get(nome) else {
            warn!("sem movimento {nome}");
            return;
        };
        if repete && self.atual == nome {
            if let Some(a) = player.animation_mut(no) {
                a.set_speed(velocidade);
            }
            return;
        }
        self.atual = nome.into();
        let a = trans.play(&mut player, no, Duration::from_secs_f32(mistura));
        a.set_speed(velocidade).rewind();
        a.set_repeat(if repete { bevy::animation::RepeatAnimation::Forever } else { bevy::animation::RepeatAnimation::Never });
    }
}
