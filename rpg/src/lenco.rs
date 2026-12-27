//! A ponta do lenço balança com física própria: quatro ossos pendurados um no outro.
use bevy::prelude::*;
use bevy::transform::TransformSystems;

#[derive(Component, Default)]
struct Fita {
    ossos: Vec<Entity>,
    pontas: Vec<Vec3>,
    antes: Vec<Vec3>,
}

pub fn plugin(app: &mut App) {
    app.add_systems(Update, acha).add_systems(PostUpdate, balanca.after(TransformSystems::Propagate));
}

fn acha(mut cmd: Commands, novos: Query<(Entity, &Name, &ChildOf), Added<Name>>, filhos: Query<&Children>) {
    for (e, n, pai) in &novos {
        if n.as_str() == "pano_1" {
            let mut ossos = vec![e];
            while let Some(&f) = filhos.get(*ossos.last().unwrap()).ok().and_then(|c| c.first()) {
                ossos.push(f);
            }
            cmd.entity(pai.parent()).insert(Fita { ossos, ..default() });
        }
    }
}

/// Roda depois que o Bevy já calculou onde cada osso está: aqui só se corrige o giro dos ossos do pano.
fn balanca(tempo: Res<Time>, mut fitas: Query<(Entity, &mut Fita)>, mut ossos: Query<(&Transform, &mut GlobalTransform)>) {
    const COMP: f32 = 0.115;
    let dt = tempo.delta_secs().clamp(0.0, 1.0 / 30.0);
    if dt == 0.0 {
        return;
    }
    for (peito, mut fita) in &mut fitas {
        let Ok((_, base)) = ossos.get(peito).map(|(a, b)| (*a, *b)) else { continue };
        let mut pai = base;
        let fita = &mut *fita;
        for i in 0..fita.ossos.len() {
            let Ok((local, _)) = ossos.get(fita.ossos[i]) else { break };
            let descanso = pai.mul_transform(*local);
            let (esc, giro, pos) = descanso.to_scale_rotation_translation();
            let dir = giro * Vec3::Y;
            let comp = COMP * esc.y;
            if fita.pontas.len() <= i {
                fita.pontas.push(pos + dir * comp);
                fita.antes.push(pos + dir * comp);
            }
            let p = fita.pontas[i];
            // o herói se teleporta quando o Caminho dobra: aí o pano recomeça em vez de esticar pela sala
            if p.distance(pos) > 1.2 {
                fita.pontas[i] = pos + dir * comp;
                fita.antes[i] = fita.pontas[i];
            }
            let p = fita.pontas[i];
            let vel = (p - fita.antes[i]) * 0.90;
            let t = tempo.elapsed_secs();
            let vento = Vec3::new((t * 1.9 + i as f32 * 0.8).sin() * 0.7, 0.0, (t * 1.3).cos() * 0.5);
            let mut n = p + vel + (Vec3::NEG_Y * 7.0 + vento) * dt * dt;
            n = n.lerp(pos + dir * comp, 1.0 - (-5.0 * dt).exp());
            // não entra nas costas: o lado de fora é o Z do osso em descanso
            let fora = (base.rotation() * Vec3::NEG_Z).normalize();
            let fundo = (n - pos).dot(fora);
            if fundo < 0.0 {
                n -= fora * fundo;
            }
            let d = (n - pos).try_normalize().unwrap_or(dir);
            fita.antes[i] = p;
            fita.pontas[i] = pos + d * comp;
            let novo = GlobalTransform::from(Transform { translation: pos, rotation: Quat::from_rotation_arc(dir, d) * giro, scale: esc });
            if let Ok((_, mut g)) = ossos.get_mut(fita.ossos[i]) {
                *g = novo;
            }
            pai = novo;
        }
    }
}
