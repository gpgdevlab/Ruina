//! Os sons. Este módulo só observa o que aconteceu no jogo e toca: a luta não sabe que existe áudio.
use std::collections::HashMap;

use bevy::audio::Volume;
use bevy::prelude::*;

use crate::caminho::Dobra;
use crate::camera::CameraJogo;
use crate::carga::Carga;
use crate::cena::acaso;
use crate::comando::Fase;
use crate::heroi::{Estado, Heroi};
use crate::inimigo::Inimigo;

#[derive(Resource)]
struct Sons(HashMap<&'static str, Vec<Handle<AudioSource>>>);

pub fn plugin(app: &mut App) {
    app.add_systems(Startup, carrega).add_systems(Update, (ambiente, do_heroi, dos_inimigos).in_set(Fase::Mostrar));
}

fn carrega(mut cmd: Commands, arquivos: Res<AssetServer>) {
    let mut m = HashMap::new();
    for (nome, n) in [("corte", 3), ("acerto", 3), ("passo", 4), ("pesado", 2)] {
        m.insert(nome, (1..=n).map(|i| arquivos.load(format!("sons/{nome}{i}.ogg"))).collect());
    }
    for nome in ["martelo", "rola", "dor", "cai", "caminho", "ambiente"] {
        m.insert(nome, vec![arquivos.load(format!("sons/{nome}.ogg"))]);
    }
    cmd.insert_resource(Sons(m));
}

impl Sons {
    fn toca(&self, cmd: &mut Commands, nome: &str, volume: f32, semente: f32) {
        let v = &self.0[nome];
        let som = v[(acaso(semente) * v.len() as f32) as usize % v.len()].clone();
        // um pouco mais grave ou mais agudo a cada vez: repetição idêntica cansa rápido
        let ajuste = PlaybackSettings::DESPAWN.with_volume(Volume::Linear(volume)).with_speed(0.93 + 0.14 * acaso(semente + 0.3));
        cmd.spawn((AudioPlayer::new(som), ajuste));
    }
}

fn ambiente(mut cmd: Commands, sons: Res<Sons>, carga: Res<Carga>, mut feito: Local<bool>) {
    if carga.pronto && !*feito {
        *feito = true;
        cmd.spawn((AudioPlayer::new(sons.0["ambiente"][0].clone()), PlaybackSettings::LOOP.with_volume(Volume::Linear(0.55))));
    }
}

#[derive(Default)]
struct Antes {
    estado: Option<Estado>,
    cortando: bool,
    pos: Vec3,
    andou: f32,
}

fn do_heroi(mut cmd: Commands, sons: Res<Sons>, real: Res<Time<Real>>, q: Single<(&Heroi, &Transform)>, mut dobras: MessageReader<Dobra>, mut a: Local<Antes>) {
    let (h, t) = *q;
    let s = real.elapsed_secs();
    let passo = t.translation.distance(a.pos);
    a.pos = t.translation;
    // um passo a cada tanto de chão, só andando; salto grande é teleporte, não passo
    if h.estado == Estado::Livre && passo < 0.6 {
        a.andou += passo;
        if a.andou > 1.45 {
            a.andou = 0.0;
            sons.toca(&mut cmd, "passo", 0.5, s);
        }
    }
    if h.cortando() && !a.cortando {
        sons.toca(&mut cmd, "corte", 0.6, s);
    }
    a.cortando = h.cortando();
    let mudou = a.estado.is_none_or(|x| std::mem::discriminant(&x) != std::mem::discriminant(&h.estado));
    match h.estado {
        Estado::Esquiva { .. } if mudou => sons.toca(&mut cmd, "rola", 0.6, s),
        Estado::Apanha { .. } | Estado::Caido { .. } if mudou => sons.toca(&mut cmd, "dor", 0.9, s),
        _ => {}
    }
    a.estado = Some(h.estado);
    for _ in dobras.read() {
        sons.toca(&mut cmd, "caminho", 0.8, 0.5);
    }
}

fn dos_inimigos(mut cmd: Commands, sons: Res<Sons>, real: Res<Time<Real>>, cam: Single<&Transform, With<CameraJogo>>, q: Query<(Entity, &Inimigo, &Transform, &crate::vida::Vida)>, mut antes: Local<HashMap<Entity, (f32, bool, bool, Vec3, f32)>>) {
    let s = real.elapsed_secs();
    for (e, i, t, vida) in &q {
        let (ferido, vivo, chao, pos, andou) = antes.entry(e).or_insert((99.0, true, false, t.translation, 0.0));
        // mais longe, mais baixo
        let v = 1.0 / (1.0 + (t.translation.distance(cam.translation) / 6.0).powi(2));
        if vida.ferido < *ferido && vida.causa == crate::vida::Causa::Golpe {
            sons.toca(&mut cmd, "acerto", 0.9, s);
        }
        if *vivo && !i.vivo() {
            sons.toca(&mut cmd, "cai", v, s);
        }
        if i.no_chao() && !*chao {
            sons.toca(&mut cmd, "martelo", v * 1.2, s);
        }
        *andou += t.translation.distance(*pos);
        if *andou > 0.85 {
            *andou = 0.0;
            sons.toca(&mut cmd, "pesado", v * 0.8, s);
        }
        (*ferido, *vivo, *chao, *pos) = (vida.ferido, i.vivo(), i.no_chao(), t.translation);
    }
}
