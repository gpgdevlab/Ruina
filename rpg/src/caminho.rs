//! O Caminho. O protagonista usa sem saber: quando ele escapa de um golpe no último instante, o espaço dobra e ele sai
//! do outro lado do inimigo. Três arcos dourados (o sinal de ORYND) somem no ar atrás dele.
//!
//! Regra da casa: nada na tela explica isto. Nem nome, nem aviso, nem barra. O herói também não comenta.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

/// Alguém dobrou o Caminho entre dois pontos.
#[derive(Message)]
pub struct Dobra {
    pub de: Vec3,
    pub para: Vec3,
}

/// Tempo de tela em câmera lenta que ainda falta, em segundos reais.
#[derive(Resource, Default)]
pub struct Ritmo {
    pub lento: f32,
    /// parada curtinha quando um golpe encaixa
    pub trava: f32,
    /// escolhendo uma habilidade: o mundo quase para
    pub tatico: bool,
    /// menu na frente de tudo
    pub pausa: bool,
}

#[derive(Component)]
struct Arco {
    idade: f32,
    atraso: f32,
    mat: Handle<StandardMaterial>,
}

pub fn plugin(app: &mut App) {
    app.add_message::<Dobra>().init_resource::<Ritmo>().add_systems(Update, (abre, some, ritmo));
}

fn abre(mut cmd: Commands, mut dobras: MessageReader<Dobra>, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    for d in dobras.read() {
        let dir = (d.para - d.de).with_y(0.0).try_normalize().unwrap_or(Vec3::Z);
        for i in 0..3 {
            let k = i as f32 / 2.0;
            // metade do anel fica embaixo do chão: o que se vê é um arco
            let anel = malhas.add(Torus { minor_radius: 0.016, major_radius: 1.55 - 0.14 * k }.mesh().major_resolution(56).minor_resolution(8));
            let mat = mats.add(StandardMaterial { base_color: Color::srgba(1.0, 0.8, 0.4, 1.0), emissive: LinearRgba::BLACK, alpha_mode: AlphaMode::Add, unlit: false, ..default() });
            let p = d.de.lerp(d.para, 0.08 + 0.84 * k);
            cmd.spawn((
                Mesh3d(anel),
                MeshMaterial3d(mat.clone()),
                // o anel do Bevy nasce deitado; o quarto de volta o põe de pé, como um portal no caminho
                Transform { translation: p.with_y(0.42), rotation: Quat::from_rotation_arc(Vec3::Y, dir), scale: Vec3::ZERO },
                NotShadowCaster,
                Arco { idade: 0.0, atraso: i as f32 * 0.05, mat },
            ))
            .with_child((PointLight { color: Color::srgb(1.0, 0.75, 0.35), intensity: 0.0, range: 6.0, ..default() }, Transform::default()));
        }
    }
}

fn some(mut cmd: Commands, tempo: Res<Time<Real>>, passo: Res<Time>, mut q: Query<(Entity, &mut Arco, &mut Transform, &Children)>, mut mats: ResMut<Assets<StandardMaterial>>, mut luzes: Query<&mut PointLight>) {
    // corre no relógio de verdade, a não ser em teste, onde o relógio é o do jogo
    let dt = tempo.delta_secs().min(1.0 / 30.0).max(passo.delta_secs().min(1.0 / 30.0) * 0.5);
    for (e, mut a, mut t, filhos) in &mut q {
        a.idade += dt;
        let k = ((a.idade - a.atraso) / 1.05).clamp(0.0, 1.0);
        if k >= 1.0 {
            cmd.entity(e).despawn();
            continue;
        }
        let abre = 1.0 - (1.0 - (k * 5.0).min(1.0)).powi(3);
        let brilho = (1.0 - k).powi(2) * (k * 12.0).min(1.0);
        let giro = t.rotation;
        *t = Transform { translation: t.translation, rotation: giro, scale: Vec3::splat(abre * (1.0 + k * 0.08)) };
        if let Some(mut m) = mats.get_mut(&a.mat) {
            m.emissive = LinearRgba::rgb(20.0, 11.5, 3.2) * brilho;
            m.base_color = Color::srgba(1.0, 0.8, 0.4, brilho);
        }
        for f in filhos.iter() {
            if let Ok(mut l) = luzes.get_mut(f) {
                l.intensity = 130_000.0 * brilho;
            }
        }
    }
}

fn ritmo(mut r: ResMut<Ritmo>, real: Res<Time<Real>>, mut virt: ResMut<Time<Virtual>>) {
    let dt = real.delta_secs().min(1.0 / 20.0);
    // num menu, nem a câmera lenta corre: ela continua quando ele fecha
    if !r.pausa && !r.tatico {
        r.trava = (r.trava - dt).max(0.0);
        r.lento = (r.lento - dt).max(0.0);
    }
    let v = if r.pausa { 0.0005 } else if r.tatico { 0.045 } else if r.trava > 0.0 { 0.04 } else if r.lento > 0.0 { 0.28 } else { 1.0 };
    if virt.relative_speed() != v {
        virt.set_relative_speed(v);
    }
}
