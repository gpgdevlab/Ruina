//! Deixa a matéria visível: ferro quente fica em brasa, molhado escurece e brilha, óleo suja, queimado vira carvão.
//! Vale para qualquer coisa que tenha `Materia` e um modelo dentro, sem precisar de modelo especial.
use bevy::prelude::*;

use crate::comando::Fase;
use crate::materia::{Materia, Regras};

/// Cópias dos materiais originais, para mudar um ídolo sem mudar todos. Só nasce quando precisa.
#[derive(Component)]
struct Pele {
    /// (original, cópia)
    mats: Vec<(Handle<StandardMaterial>, Handle<StandardMaterial>)>,
    estado: [u8; 4],
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, veste.in_set(Fase::Mostrar));
}

#[allow(clippy::type_complexity)]
fn veste(
    mut cmd: Commands,
    tempo: Res<Time>,
    regras: Res<Regras>,
    mut espera: Local<f32>,
    mut q: Query<(Entity, &Materia, Option<&mut Pele>), (With<Children>, Without<crate::felugem::Esqueleto>)>,
    filhos: Query<&Children>,
    mut malhas: Query<&mut MeshMaterial3d<StandardMaterial>>,
    mut mats: ResMut<Assets<StandardMaterial>>,
) {
    *espera -= tempo.delta_secs();
    if *espera > 0.0 {
        return;
    }
    *espera = 0.12;
    for (e, m, pele) in &mut q {
        // em degraus: só refaz o material quando a mudança dá para ver
        let grau = |x: f32, n: f32| (x.clamp(0.0, 1.0) * n).round() as u8;
        let sujo = regras.substancias.iter().zip(m.cobre).filter(|(s, _)| s.nome == "oleo" || s.nome == "fuligem").map(|x| x.1).sum::<f32>() / m.cabe();
        let agora = [grau((m.temp - 230.0) / 420.0, 14.0), grau(m.total() / m.cabe() * 1.3, 6.0), grau(sujo * 1.4, 6.0), grau(1.0 - m.resta, 8.0)];
        let Some(mut pele) = pele else {
            if agora != [0; 4] {
                cmd.entity(e).insert(copia(e, &filhos, &mut malhas, &mut mats));
            }
            continue;
        };
        if pele.estado != agora {
            pele.estado = agora;
            let [quente, molhado, sujo, queimado] = [agora[0] as f32 / 14.0, agora[1] as f32 / 6.0, agora[2] as f32 / 6.0, agora[3] as f32 / 8.0];
            for (o, c) in &pele.mats {
                let Some(o) = mats.get(o).cloned() else { continue };
                let Some(mut c) = mats.get_mut(c) else { continue };
                let k = (1.0 - 0.35 * molhado) * (1.0 - 0.6 * sujo) * (1.0 - 0.85 * queimado);
                let b = o.base_color.to_linear();
                c.base_color = LinearRgba { red: b.red * k, green: b.green * k, blue: b.blue * k, alpha: b.alpha }.into();
                c.perceptual_roughness = o.perceptual_roughness + (0.18 - o.perceptual_roughness) * molhado.max(sujo) * 0.8;
                c.emissive = if quente > 0.0 { LinearRgba::rgb(9.0, 1.7 * quente + 0.35, 0.12) * quente * quente } else { o.emissive };
            }
        }
    }
}

/// Troca os materiais do modelo por cópias só dele.
fn copia(e: Entity, filhos: &Query<&Children>, malhas: &mut Query<&mut MeshMaterial3d<StandardMaterial>>, mats: &mut Assets<StandardMaterial>) -> Pele {
    let mut v: Vec<(Handle<StandardMaterial>, Handle<StandardMaterial>)> = vec![];
    for f in filhos.iter_descendants(e) {
        let Ok(mut h) = malhas.get_mut(f) else { continue };
        let i = v.iter().position(|x| x.0 == h.0).or_else(|| {
            let c = mats.get(&h.0)?.clone();
            v.push((h.0.clone(), mats.add(c)));
            Some(v.len() - 1)
        });
        if let Some(i) = i {
            h.0 = v[i].1.clone();
        }
    }
    Pele { mats: v, estado: [0; 4] }
}
