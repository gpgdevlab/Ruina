//! O que os outros dizem: uma frase curta em cima da cabeça de quem fala. A do herói continua na legenda de baixo.
use bevy::prelude::*;

use crate::camera::CameraJogo;
use crate::comando::Fase;
use crate::caminho::Ritmo;
use crate::tela::{letra, LETRA, LINHA, SOMBRA};

#[derive(Message, Clone)]
pub struct Diz {
    pub quem: Entity,
    /// altura da cabeça, em metros
    pub alto: f32,
    pub texto: std::borrow::Cow<'static, str>,
}

const QUANTOS: usize = 4;
const LARGO: f32 = 150.0;

/// (quem, altura, segundos que faltam)
#[derive(Component)]
struct Balao(Option<(Entity, f32, f32)>);

pub fn plugin(app: &mut App) {
    app.add_message::<Diz>().add_systems(Startup, cria).add_systems(Update, mostra.in_set(Fase::Mostrar));
}

fn cria(mut cmd: Commands, arquivos: Res<AssetServer>) {
    for _ in 0..QUANTOS {
        cmd.spawn((
            Node { position_type: PositionType::Absolute, width: px(LARGO), height: px(60), flex_direction: FlexDirection::Column, align_items: AlignItems::Center, justify_content: JustifyContent::FlexEnd, ..default() },
            GlobalZIndex(-1),
            Visibility::Hidden,
            Balao(None),
        ))
        .with_children(|c| {
            c.spawn((Node { padding: UiRect::axes(px(4), px(1)), ..default() }, BackgroundColor(Color::srgba(0.05, 0.03, 0.08, 0.78))))
                .with_child((Text::default(), letra(&arquivos, LETRA), LINHA, TextColor(Color::srgb(0.84, 0.90, 0.85)), SOMBRA, TextLayout { justify: Justify::Center, ..default() }, Node { max_width: px(LARGO - 8.0), ..default() }));
        });
    }
}

#[allow(clippy::type_complexity)]
fn mostra(tempo: Res<Time>, ritmo: Res<Ritmo>, mut novas: MessageReader<Diz>, cam: Single<(&Camera, &GlobalTransform), With<CameraJogo>>, onde: Query<&Transform, Without<Balao>>, mut q: Query<(&mut Balao, &mut Node, &mut Visibility, &Children)>, filhos: Query<&Children, Without<Balao>>, mut textos: Query<&mut Text>) {
    for d in novas.read() {
        // cada um tem um balão só; sem vaga, sai o que já está acabando
        let Some((mut b, _, _, dentro)) = q.iter_mut().min_by(|a, b| {
            let nota = |x: &Balao| x.0.map_or(-1.0, |y| if y.0 == d.quem { -2.0 } else { y.2 });
            nota(&a.0).total_cmp(&nota(&b.0))
        }) else { return };
        b.0 = Some((d.quem, d.alto, 1.6 + d.texto.chars().count() as f32 * 0.055));
        let texto = dentro.iter().next().and_then(|e| filhos.get(e).ok()?.iter().next());
        if let Some(mut t) = texto.and_then(|e| textos.get_mut(e).ok()) {
            t.0 = d.texto.to_string();
        }
    }
    let (c, ct) = *cam;
    for (mut b, mut n, mut v, _) in &mut q {
        let mut quer = Visibility::Hidden;
        if let Some((e, alto, resta)) = b.0 {
            let resta = resta - tempo.delta_secs();
            b.0 = (resta > 0.0 && onde.contains(e)).then_some((e, alto, resta));
            if let Some(p) = onde.get(e).ok().filter(|_| b.0.is_some() && !ritmo.pausa).and_then(|t| c.world_to_viewport(ct, t.translation + Vec3::Y * alto).ok()) {
                (n.left, n.top) = (px((p.x - LARGO * 0.5).round()), px((p.y - 62.0).round()));
                quer = Visibility::Inherited;
            }
        }
        v.set_if_neq(quer);
    }
}
