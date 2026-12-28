//! O peso das pancadas. Quem bate só avisa `Impacto`; aqui ele vira parada no tempo, coice de câmera, clarão, tremor e número.
//!
//! Quase tudo que faz um golpe parecer pesado é o que acontece DEPOIS de ele acertar, e por isso está junto num lugar só.
use bevy::light::NotShadowCaster;
use bevy::prelude::*;

use crate::build::Treino;
use crate::caminho::Ritmo;
use crate::camera::CameraJogo;
use crate::comando::Fase;
use crate::fatos::Fato;
use crate::inimigo::Inimigo;
use crate::molde::Molde;
use crate::rastro::Faiscas;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Tipo {
    Acerta,
    /// pegou o inimigo armando o golpe
    Contra,
    /// bateu em quem está com a postura quebrada
    Aberto,
    /// parou no escudo dele
    Trava,
    Quebra,
    Mata,
    /// o herói aparou
    Apara,
    Segura,
    /// o herói levou
    Machuca,
    /// passou raspando na esquiva
    Triz,
}

#[derive(Message, Clone, Copy, Debug)]
pub struct Impacto {
    pub tipo: Tipo,
    pub onde: Vec3,
    /// para onde vai a força
    pub dir: Vec3,
    /// 0..1
    pub forca: f32,
    pub dano: f32,
    pub quem: Option<Entity>,
    /// a espécie do inimigo
    pub id: &'static str,
    /// em `Armas::armas`; nenhuma quando foi chute, guarda ou golpe de inimigo
    pub arma: Option<u8>,
}

/// Desenhado de frente para a câmera e some em décimos de segundo.
#[derive(Component)]
struct Clarao {
    idade: f32,
    dura: f32,
    tam: f32,
    gira: f32,
}

/// Número que salta de quem apanhou.
#[derive(Component)]
struct Numero {
    onde: Vec3,
    idade: f32,
    lado: f32,
}

/// Mostra os números de dano?
#[derive(Resource)]
pub struct Numeros(pub bool);

#[derive(Resource)]
struct Kit {
    estrela: Handle<Mesh>,
    anel: Handle<Mesh>,
    cores: [Handle<StandardMaterial>; 4],
}

pub fn plugin(app: &mut App) {
    app.add_message::<Impacto>()
        .insert_resource(Numeros(true))
        .add_systems(Startup, prepara)
        .add_systems(Update, (sente, conta, mostra, brilha, numeros).chain().in_set(Fase::Mostrar))
        .add_systems(Update, sacode.in_set(Fase::Mostrar).after(sente));
}

fn prepara(mut cmd: Commands, mut malhas: ResMut<Assets<Mesh>>, mut mats: ResMut<Assets<StandardMaterial>>) {
    // pontas de tamanhos diferentes: estrela regular parece ícone, não pancada
    let mut m = Molde::default();
    for (i, comp) in [1.0f32, 0.42, 0.75, 0.36, 0.92, 0.5, 0.66, 0.38].into_iter().enumerate() {
        let g = i as f32 / 8.0 * std::f32::consts::TAU + (i as f32 * 1.7).sin() * 0.16;
        let (d, l) = (Vec3::new(g.cos(), g.sin(), 0.0), Vec3::new(-g.sin(), g.cos(), 0.0));
        let (a, b, c, o) = (m.v(d * 0.10 + l * 0.055, Vec3::Z, 1.0), m.v(d * 0.10 - l * 0.055, Vec3::Z, 1.0), m.v(d * comp, Vec3::Z, 0.25), m.v(Vec3::ZERO, Vec3::Z, 1.0));
        m.idx.extend([o, b, a, a, b, c]);
    }
    let mut a = Molde::default();
    for i in 0..=40u32 {
        let g = i as f32 / 40.0 * std::f32::consts::TAU;
        let d = Vec3::new(g.cos(), g.sin(), 0.0);
        a.v(d * 0.86, Vec3::Z, 0.0);
        a.v(d, Vec3::Z, 1.0);
        if i > 0 {
            let j = i * 2;
            a.idx.extend([j - 2, j - 1, j, j, j - 1, j + 1]);
        }
    }
    let mut cor = |r: f32, g: f32, b: f32| mats.add(StandardMaterial { base_color: Color::linear_rgb(r, g, b), unlit: true, alpha_mode: AlphaMode::Add, cull_mode: None, ..default() });
    cmd.insert_resource(Kit {
        estrela: malhas.add(m.malha()),
        anel: malhas.add(a.malha()),
        // golpe comum quente, contra-golpe claro, guarda azulada, herói ferido vermelho
        cores: [cor(5.5, 2.7, 0.9), cor(8.5, 6.8, 4.2), cor(2.6, 5.2, 7.5), cor(6.0, 0.7, 0.35)],
    });
}

/// Tempo parado, coice e tremor.
fn sente(mut v: MessageReader<Impacto>, mut ritmo: ResMut<Ritmo>, mut cam: Single<&mut CameraJogo>, mut inimigos: Query<&mut Inimigo>, mut faiscas: MessageWriter<Faiscas>) {
    for i in v.read() {
        // (parada, câmera lenta, coice, tremor)
        let f = i.forca;
        let (para, lento, coice, treme) = match i.tipo {
            Tipo::Acerta => (0.030 + 0.065 * f, 0.0, 0.05 + 0.13 * f, 0.55 * f),
            Tipo::Aberto => (0.045 + 0.075 * f, 0.0, 0.08 + 0.15 * f, 0.7 * f),
            Tipo::Trava => (0.05 + 0.04 * f, 0.0, 0.10, 0.35),
            Tipo::Contra => (0.085 + 0.06 * f, 0.0, 0.12 + 0.14 * f, 0.3 + 0.5 * f),
            Tipo::Quebra => (0.15, 0.40, 0.20, 0.8),
            Tipo::Mata => (0.10 + 0.05 * f, 0.22, 0.16, 0.7),
            Tipo::Apara => (0.11, 0.22, 0.10, 0.4),
            Tipo::Segura => (0.04, 0.0, 0.10, 0.45),
            Tipo::Machuca => (0.07, 0.0, 0.16, 0.9),
            Tipo::Triz => (0.0, 0.0, 0.0, 0.0),
        };
        ritmo.trava = ritmo.trava.max(para);
        ritmo.lento = ritmo.lento.max(lento);
        cam.tremor = cam.tremor.max(treme);
        cam.coice(i.dir * coice);
        if let Some(mut e) = i.quem.and_then(|e| inimigos.get_mut(e).ok()) {
            if !matches!(i.tipo, Tipo::Machuca | Tipo::Triz) {
                e.sacode = (i.dir + Vec3::X * 0.2) * (0.05 + 0.07 * f);
            }
        }
        if matches!(i.tipo, Tipo::Apara | Tipo::Segura | Tipo::Trava) {
            faiscas.write(Faiscas { onde: i.onde, dir: Vec3::Y * 0.4 - i.dir * 0.5, quantas: if i.tipo == Tipo::Apara { 26 } else { 9 }, forca: 5.0, brasa: 0.0 });
        }
    }
}

/// O que conta para o roteiro e para o treino dele.
fn conta(armas: Res<crate::luta::Armas>, mut v: MessageReader<Impacto>, mut fato: MessageWriter<Fato>, mut treino: MessageWriter<Treino>) {
    let mut diz = |x: &str| {
        fato.write(Fato(x.into()));
    };
    let mut treina = |que: &str, quanto| {
        treino.write(Treino { que: que.into(), quanto });
    };
    for i in v.read() {
        match i.tipo {
            Tipo::Acerta | Tipo::Aberto | Tipo::Contra => {
                if let Some(a) = i.arma {
                    let id = &armas.armas[a as usize].id;
                    diz(&format!("bateu:{id}"));
                    treina(id, i.dano * 0.22);
                }
                if i.tipo == Tipo::Contra {
                    diz("contra");
                }
            }
            Tipo::Quebra => diz(&format!("abriu:{}", i.id)),
            Tipo::Apara => {
                diz("aparou");
                treina("guarda", 12.0);
            }
            Tipo::Segura => {
                diz("defendeu");
                treina("guarda", 4.0);
            }
            Tipo::Trava => diz("travou"),
            Tipo::Triz => treina("esquiva", 14.0),
            Tipo::Mata | Tipo::Machuca => {}
        }
    }
}

fn mostra(mut cmd: Commands, kit: Res<Kit>, liga: Res<Numeros>, arquivos: Res<AssetServer>, mut v: MessageReader<Impacto>, mut n: Local<f32>) {
    for i in v.read() {
        *n += 1.0;
        let (cor, tam, anel) = match i.tipo {
            Tipo::Acerta => (0, 0.34 + 0.55 * i.forca, false),
            Tipo::Aberto => (0, 0.55 + 0.6 * i.forca, false),
            Tipo::Contra => (1, 0.7 + 0.5 * i.forca, true),
            Tipo::Quebra => (1, 1.5, true),
            Tipo::Mata => (0, 1.1, true),
            Tipo::Apara => (2, 1.0, true),
            Tipo::Segura | Tipo::Trava => (2, 0.45, false),
            Tipo::Machuca => (3, 0.6 + 0.4 * i.forca, false),
            Tipo::Triz => continue,
        };
        let mut poe = |malha: &Handle<Mesh>, tam, dura| {
            cmd.spawn((Mesh3d(malha.clone()), MeshMaterial3d(kit.cores[cor].clone()), Transform::from_translation(i.onde).with_scale(Vec3::ZERO), NotShadowCaster, Clarao { idade: 0.0, dura, tam, gira: *n * 2.4 }));
        };
        poe(&kit.estrela, tam, 0.11);
        if anel {
            poe(&kit.anel, tam * 0.62, 0.16);
        }
        if liga.0 && i.dano >= 1.0 && matches!(i.tipo, Tipo::Acerta | Tipo::Aberto | Tipo::Contra) {
            let (tam, cor) = match i.tipo {
                Tipo::Acerta => (11.0, Color::srgb(0.98, 0.93, 0.84)),
                Tipo::Aberto => (22.0, Color::srgb(1.0, 0.72, 0.30)),
                _ => (22.0, Color::srgb(1.0, 0.95, 0.62)),
            };
            cmd.spawn((
                Text::new(format!("{:.0}", i.dano)),
                crate::tela::letra(&arquivos, tam),
                TextColor(cor),
                crate::tela::SOMBRA,
                Node { position_type: PositionType::Absolute, ..default() },
                Numero { onde: i.onde + Vec3::Y * 0.25, idade: 0.0, lado: crate::cena::acaso(*n) - 0.5 },
            ));
        }
    }
}

/// Abre num instante e fecha devagar. Corre no relógio do jogo: na parada do golpe, o clarão para junto.
fn brilha(mut cmd: Commands, tempo: Res<Time>, cam: Single<&Transform, (With<CameraJogo>, Without<Clarao>)>, mut q: Query<(Entity, &mut Clarao, &mut Transform)>) {
    for (e, mut c, mut t) in &mut q {
        c.idade += tempo.delta_secs();
        let k = c.idade / c.dura;
        if k >= 1.0 {
            cmd.entity(e).despawn();
            continue;
        }
        // já nasce grande: o quadro da parada é o que o olho guarda
        let abre = 0.72 + 0.28 * (k * 4.0).min(1.0);
        t.rotation = cam.rotation * Quat::from_rotation_z(c.gira);
        t.scale = Vec3::splat(c.tam * abre * (1.0 - k * k).max(0.01));
    }
}

fn numeros(mut cmd: Commands, tempo: Res<Time>, cam: Single<(&Camera, &GlobalTransform), With<crate::camera::CameraJogo>>, mut q: Query<(Entity, &mut Numero, &mut Node, &mut TextColor)>) {
    let (c, ct) = *cam;
    for (e, mut n, mut no, mut cor) in &mut q {
        n.idade += tempo.delta_secs();
        let k = n.idade / 0.75;
        if k >= 1.0 {
            cmd.entity(e).despawn();
            continue;
        }
        // sobe rápido e freia
        let sobe = 1.0 - (1.0 - k).powi(3);
        match c.world_to_viewport(ct, n.onde) {
            Ok(p) => {
                no.left = px((p.x + n.lado * 26.0 * sobe - 4.0).round());
                no.top = px((p.y - 20.0 * sobe - 6.0).round());
                cor.0.set_alpha((3.0 * (1.0 - k)).min(1.0));
            }
            Err(_) => cor.0.set_alpha(0.0),
        }
    }
}

/// Quem apanhou vibra durante a parada. Mexe só no modelo, não no corpo.
fn sacode(real: Res<Time<Real>>, q: Query<(&Inimigo, &Children, &Transform)>, mut modelos: Query<&mut Transform, (With<WorldAssetRoot>, Without<Inimigo>)>) {
    let s = real.elapsed_secs();
    for (i, filhos, t) in &q {
        for f in filhos.iter() {
            if let Ok(mut m) = modelos.get_mut(f) {
                let quer = t.rotation.inverse() * i.sacode * (s * 95.0).sin();
                if m.translation != quer {
                    m.translation = quer;
                }
            }
        }
    }
}
